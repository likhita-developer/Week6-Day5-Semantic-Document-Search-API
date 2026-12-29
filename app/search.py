from pathlib import Path
from collections import defaultdict

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models

from app.config import MODEL_NAME, COLLECTION_NAME


# Existing Week 6 Day 4 Qdrant database
PROJECT_ROOT = Path(__file__).resolve().parents[3]

DB_PATH = (
    PROJECT_ROOT
    / "Week6-Day4"
    / "Task2_Qdrant_Storage_Search"
    / "qdrant_storage"
)


def initialize_resources():
    """Load the embedding model and connect to Qdrant."""

    model = SentenceTransformer(MODEL_NAME)

    client = QdrantClient(
        path=str(DB_PATH)
    )

    return model, client


def semantic_search(client, model, request):
    """Perform semantic document search."""

    query_vector = model.encode(
        request.query,
        normalize_embeddings=True
    ).tolist()

    conditions = []

    if request.doc_type:
        conditions.append(
            models.FieldCondition(
                key="doc_type",
                match=models.MatchValue(
                    value=request.doc_type
                )
            )
        )

    if request.source:
        conditions.append(
            models.FieldCondition(
                key="source_file",
                match=models.MatchValue(
                    value=request.source
                )
            )
        )

    query_filter = (
        models.Filter(must=conditions)
        if conditions else None
    )

    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=request.top_k,
        with_payload=True
    )

    results = []

    for point in response.points:

        if point.score < request.min_score:
            continue

        payload = point.payload or {}

        results.append({
            "source": payload.get(
                "source_file", "Unknown"
            ),
            "page": payload.get("page_number"),
            "section": payload.get(
                "section",
                payload.get("section_title")
            ),
            "score": round(float(point.score), 4),
            "text": payload.get("text", "")
        })

    return results


def list_documents(client):
    """List indexed documents and their chunk counts."""

    documents = defaultdict(
        lambda: {
            "doc_type": None,
            "chunk_count": 0
        }
    )

    offset = None

    while True:
        points, offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        for point in points:
            payload = point.payload or {}

            source = payload.get(
                "source_file",
                "Unknown"
            )

            documents[source]["doc_type"] = payload.get(
                "doc_type"
            )

            documents[source]["chunk_count"] += 1

        if offset is None:
            break

    result = [
        {
            "source": source,
            "doc_type": info["doc_type"],
            "chunk_count": info["chunk_count"]
        }
        for source, info in documents.items()
    ]

    return result