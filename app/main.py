from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    UploadFile,
    File
)
from starlette.concurrency import run_in_threadpool
from qdrant_client import models

from app.config import APP_NAME, APP_VERSION, COLLECTION_NAME

from app.schemas import (
    SearchRequest,
    SearchResponse,
    SearchResult,
    DocumentsResponse,
    DocumentInfo,
    HealthResponse,
    BatchSearchRequest,
    BatchSearchResponse
)

from app.search import (
    initialize_resources,
    semantic_search,
    list_documents
)

from app.ingestion import (
    ingest_document,
    delete_document
)

from app.security import verify_api_key


SUPPORTED_TYPES = {".pdf", ".docx", ".txt"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    model, client = await run_in_threadpool(
        initialize_resources
    )

    app.state.model = model
    app.state.client = client

    yield

    client.close()


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="Semantic Document Search API",
    lifespan=lifespan
)


@app.get(
    "/health",
    response_model=HealthResponse,
    dependencies=[Depends(verify_api_key)]
)
async def health_check():

    model_loaded = hasattr(app.state, "model")
    database_connected = False

    if hasattr(app.state, "client"):
        try:
            database_connected = (
                app.state.client.collection_exists(
                    COLLECTION_NAME
                )
            )
        except Exception:
            database_connected = False

    return HealthResponse(
        status=(
            "healthy"
            if model_loaded and database_connected
            else "unhealthy"
        ),
        model_loaded=model_loaded,
        database_connected=database_connected
    )


@app.post(
    "/search",
    response_model=SearchResponse,
    dependencies=[Depends(verify_api_key)]
)
async def search_documents(request: SearchRequest):

    try:
        results = await run_in_threadpool(
            semantic_search,
            app.state.client,
            app.state.model,
            request
        )

        return SearchResponse(
            results=[
                SearchResult(**result)
                for result in results
            ]
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(error)}"
        )


# BONUS: Batch Search Endpoint
@app.post(
    "/search/batch",
    response_model=BatchSearchResponse,
    dependencies=[Depends(verify_api_key)]
)
async def batch_search_documents(
    request: BatchSearchRequest
):

    try:
        batch_results = []

        for search_request in request.requests:

            results = await run_in_threadpool(
                semantic_search,
                app.state.client,
                app.state.model,
                search_request
            )

            batch_results.append(
                SearchResponse(
                    results=[
                        SearchResult(**result)
                        for result in results
                    ]
                )
            )

        return BatchSearchResponse(
            results=batch_results
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Batch search failed: {str(error)}"
        )


@app.get(
    "/documents",
    response_model=DocumentsResponse,
    dependencies=[Depends(verify_api_key)]
)
async def get_documents():

    try:
        documents = await run_in_threadpool(
            list_documents,
            app.state.client
        )

        return DocumentsResponse(
            documents=[
                DocumentInfo(**document)
                for document in documents
            ],
            total_documents=len(documents)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Could not list documents: {str(error)}"
        )


@app.post(
    "/documents",
    dependencies=[Depends(verify_api_key)]
)
async def upload_document(file: UploadFile = File(...)):

    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    if not filename or extension not in SUPPORTED_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type. Upload PDF, DOCX or TXT."
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    try:
        with TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir) / filename
            temp_path.write_bytes(content)

            chunks_count = await run_in_threadpool(
                ingest_document,
                app.state.client,
                app.state.model,
                temp_path,
                filename
            )

        return {
            "message": "Document uploaded and indexed successfully",
            "source": filename,
            "chunks": chunks_count
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Document indexing failed due to a processing or storage error."
        )

    finally:
        await file.close()


@app.delete(
    "/documents/{source}",
    dependencies=[Depends(verify_api_key)]
)
async def remove_document(source: str):

    try:
        count_result = app.state.client.count(
            collection_name=COLLECTION_NAME,
            count_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="source_file",
                        match=models.MatchValue(value=source)
                    )
                ]
            ),
            exact=True
        )

        if count_result.count == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Document '{source}' was not found."
            )

        deleted_chunks = count_result.count

        await run_in_threadpool(
            delete_document,
            app.state.client,
            source
        )

        return {
            "message": "Document deleted successfully",
            "source": source,
            "deleted_chunks": deleted_chunks
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Document deletion failed due to a storage error."
        )