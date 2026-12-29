Week 6 – Day 5: Semantic Document Search API

1. Project Overview

Built a FastAPI-based semantic document search system using Sentence Transformers and Qdrant Vector Database.

The application supports semantic search, document uploads, automatic text extraction, token-based chunking, vector embedding, document indexing, filtering, and deletion.

The system allows users to search documents based on meaning rather than relying only on exact keyword matches.

2. Architecture

flowchart TD
    A[Client / Swagger UI] --> B[FastAPI Application]
    B --> C[API Key Authentication]
    C --> D{API Request}
    D --> E[Search API]
    D --> F[Document Ingestion API]
    D --> G[Document Management API]
    F --> H[PDF / DOCX / TXT Extraction]
    H --> I[Token-based Chunking]
    I --> J[Sentence Transformer Embeddings]
    J --> K[(Qdrant Vector Database)]
    E --> L[Query Embedding]
    L --> K
    K --> M[Similarity Search and Filters]
    M --> N[Search Results]
    G --> K

Search workflow

1. The client submits a search query.
2. FastAPI validates the request and API key.
3. Sentence Transformer converts the query into an embedding.
4. Qdrant searches for similar document vectors.
5. Filters are applied.
6. Matching document chunks and metadata are returned.

Document indexing workflow

1. The user uploads a PDF, DOCX, or TXT file.
2. The application extracts its text.
3. Text is divided into overlapping token-based chunks.
4. Sentence Transformer generates embeddings.
5. Chunks, vectors, and metadata are stored in Qdrant.

3. Features

Task 1 – Search API

- "POST /search" – Semantic document search.
- "GET /health" – API health check.
- "GET /documents" – List indexed documents.
- Top-K search (1–20).
- Document type filtering.
- Source filtering.
- Minimum similarity score filtering.
- API key authentication.
- Pydantic request validation.
- Model initialization at application startup.
- Asynchronous API endpoints.

Task 2 – Document Ingestion and Management

- "POST /documents" – Upload and index PDF, DOCX, and TXT files.
- Automatic text extraction.
- Token-based text chunking with overlap.
- Sentence Transformer embeddings.
- Store document chunks in Qdrant.
- Return the number of indexed chunks.
- "DELETE /documents/{source}" – Delete all chunks belonging to a document.
- Unsupported file types return HTTP 415.
- Empty files return HTTP 400.
- Storage failures return HTTP 503.

Bonus – Batch Search API

- "POST /search/batch"
- Supports up to 10 search queries in one request.
- Validates batch requests.
- Returns HTTP 422 for invalid requests.

4. Technologies Used

Technology| Purpose
Python 3.12| Programming language
FastAPI| REST API framework
Qdrant| Vector database
Sentence Transformers| Text embeddings
Pydantic| Request validation
Uvicorn| ASGI server
Pytest| Automated testing
PyMuPDF| PDF text extraction
python-docx| DOCX text extraction
tiktoken| Token-based chunking
HTTPX| API testing

Embedding model: "sentence-transformers/all-MiniLM-L6-v2"

Vector dimension: 384

5. Project Structure

Task1_Search_API/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   ├── search.py
│   ├── config.py
│   ├── security.py
│   └── ingestion.py
│
├── tests/
│   └── test_api.py
│
├── evaluation/
│   ├── evaluation_queries.json
│   ├── baseline_results.json
│   ├── experiment_128_results.json
│   ├── experiment_summary.json
│   ├── experiment_report.md
│   ├── evaluate.py
│   ├── experiment_128.py
│   ├── analyze_worst.py
│   └── qdrant_128/
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md

The evaluation folder contains the retrieval evaluation dataset, experiment results, analysis scripts, and separate 128-token experiment database.

6. Installation and Setup

Prerequisites

- Python 3.12
- pip
- Git
- Internet connection for downloading the embedding model

Clone the repository

git clone <YOUR_REPOSITORY_URL>
cd Week6-Day5/Task1_Search_API

Install dependencies

pip install -r requirements.txt

Configure environment variables

Copy the example configuration:

Copy-Item .env.example .env

Configure the required API key and other application settings in ".env", following the names and format in ".env.example".

Security: Never commit ".env" or expose API keys. The ".env" file should remain excluded through ".gitignore".

Start the application

python -m uvicorn app.main:app --reload

Swagger documentation

Open:

http://127.0.0.1:8000/docs

7. API Authentication

The application uses API key authentication.

Pass the API key using the following HTTP header:

X-API-Key: YOUR_API_KEY

Configure the API key in the ".env" file.

8. API Usage Examples

A. Health Check

Endpoint:

"GET /health"

Invoke-RestMethod http://127.0.0.1:8000/health

Expected HTTP status: "200 OK"

B. Semantic Search

Endpoint:

"POST /search"

Example request:

{
  "query": "cybersecurity incident response",
  "top_k": 5,
  "doc_type": "pdf",
  "min_score": 0.0
}

Example PowerShell request:

$headers = @{
    "X-API-Key" = "YOUR_API_KEY"
}

$body = @{
    query = "cybersecurity incident response"
    top_k = 5
    doc_type = "pdf"
    min_score = 0.0
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/search" `
    -Method Post `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $body

Search supports:

- Top-K result selection.
- Document type filtering.
- Source document filtering.
- Minimum similarity score filtering.

C. List Indexed Documents

Endpoint:

"GET /documents"

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/documents" `
    -Headers $headers

D. Upload and Index a Document

Endpoint:

"POST /documents"

Supported formats:

- PDF
- DOCX
- TXT

Example:

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/documents" `
    -Method Post `
    -Headers $headers `
    -Form @{ file = Get-Item ".\sample.pdf" }

The application extracts text, creates chunks, generates embeddings, and stores them in Qdrant.

The response includes the uploaded document name and number of indexed chunks.

E. Delete a Document

Endpoint:

"DELETE /documents/{source}"

Example:

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/documents/sample.pdf" `
    -Method Delete `
    -Headers $headers

This removes all indexed chunks associated with the specified source document.

F. Batch Search

Endpoint:

"POST /search/batch"

Supports up to 10 search queries per request.

Refer to the Swagger documentation for the exact request schema.

9. Automated Testing

Run:

python -m pytest -v

Task 2 API test results

6 passed, 0 failed

Test| Result
Successful document upload| Passed
Unsupported file type| Passed
Empty file validation| Passed
Successful document deletion| Passed
Missing document deletion| Passed
Storage failure handling| Passed

The suite also reported two dependency deprecation warnings. They did not cause test failures.

Task 1 endpoints were also verified through Swagger and earlier automated tests.

API endpoint verification

Endpoint| Verified status codes
GET "/health"| 200
POST "/search"| 200
GET "/documents"| 200
POST "/documents"| 200, 400, 415, 503
DELETE "/documents/{source}"| 200, 404

The HTTP 503 upload failure was verified using a mocked storage failure in pytest.

10. Search Latency Benchmark

Measured using 20 search requests.

Metric| Result
Total searches| 20
P50 latency| 87.74 ms
P95 latency| 195.40 ms
Average latency| 96.89 ms

11. Retrieval Evaluation

The retrieval evaluation used 20 evaluation queries with expected source documents and page numbers.

Two chunk-size configurations were compared using the same embedding model.

Experiment configurations

Setting| Configuration A| Configuration B
Chunk size| 256 tokens| 128 tokens
Overlap| 32 tokens| 32 tokens
Embedding model| all-MiniLM-L6-v2| all-MiniLM-L6-v2
Evaluation queries| 20| 20
Total chunks| 6,788| 14,353

Evaluation results

Metric| A: 256 tokens| B: 128 tokens
Hit Rate@1| 40%| 35%
Hit Rate@3| 65%| 60%
Hit Rate@5| 70%| 70%
MRR@20| 52.13%| 47.27%

Evaluation observations

- Configuration A performed better at Hit Rate@1 and Hit Rate@3.
- Both configurations achieved the same Hit Rate@5.
- Configuration A achieved a higher MRR.
- Configuration B generated more than twice as many chunks without improving retrieval accuracy.

Conclusion: Configuration A, using 256-token chunks with 32-token overlap, was selected as the current baseline.

The detailed experiment report is available at:

"evaluation/experiment_report.md"

12. Analysis of Retrieval Quality

Some search results may look unrelated because semantic search retrieves content based on vector similarity rather than exact keyword matches.

Possible reasons include:

- Different documents discussing similar security concepts.
- Similar terminology appearing across multiple NIST documents.
- Chunk boundaries separating related information.
- Embedding models not distinguishing closely related concepts.
- Similarity scores not guaranteeing factual relevance.
- Page-number differences between extracted PDF pages and printed page numbers.

Potential improvements

- Experiment with stronger embedding models.
- Add a reranking stage.
- Improve chunking strategies.
- Validate source and page metadata.
- Expand the evaluation dataset.

13. Updating Documents

When a document changes, its existing indexed chunks should be removed and the updated document indexed again.

Recommended workflow:

1. Identify the existing source document.
2. Delete its old indexed chunks using "DELETE /documents/{source}".
3. Upload the updated document using "POST /documents".
4. Allow the application to extract, chunk, embed, and store the new content.
5. Run a search to verify the updated document.

This avoids retaining stale chunks alongside updated content.

14. Limitations

- Evaluation currently uses only 20 queries.
- Retrieval correctness requires an exact source and page match.
- Relevant results from the correct source but a different page may be counted as incorrect.
- Similar terminology across documents can affect ranking.
- The current embedding model may not distinguish all closely related concepts.
- Search quality can be improved through reranking and additional evaluation.
- The current benchmark measures a limited set of 20 requests.

15. Five-Minute Demo Plan

Time| Demonstration
0:00–0:40| Introduce the architecture and technologies
0:40–1:40| Upload and index a new document
1:40–2:40| Search the newly indexed document
2:40–3:30| Demonstrate document type, source, and similarity filters
3:30–4:20| Show the retrieval evaluation comparison table
4:20–5:00| Explain limitations and document updates

Trainer questions

Q1. Why do some results look unrelated?

Semantic search compares vector representations of text. Different documents may discuss similar concepts, so a result can have a high similarity score without being the exact answer. Chunking, embedding quality, metadata, and ranking can all affect retrieval.

Q2. How do you update documents?

Delete the old indexed chunks for the source document, upload the updated file, and let the application extract, chunk, embed, and index it again.

16. Project Outcome

Successfully implemented a semantic document search API with:

- FastAPI-based REST endpoints.
- Document ingestion and extraction.
- Token-based chunking.
- Sentence Transformer embeddings.
- Qdrant vector storage.
- Semantic search and filtering.
- Document deletion.
- Batch search.
- Automated API testing.
- Retrieval evaluation and chunk-size comparison.
- Performance benchmarking.

The project was verified using Swagger and automated pytest tests.

---

Project: Week 6 – Day 5: Semantic Document Search API
Language: Python 3.12
Framework: FastAPI
Vector Database: Qdrant
Embedding Model: all-MiniLM-L6-v2
Evaluation Queries: 20
Task 2 Tests: 6 passed
## Submission Checklist

- [x] Architecture diagram documented
- [x] Installation and setup instructions added
- [x] Document indexing instructions included
- [x] API examples documented
- [x] Retrieval evaluation results included
- [x] Limitations explained
- [x] Five-minute demo plan prepared
- [ ] Pull Request reviewed and merged
- [ ] Demo presented to trainer

## Demo Highlights

1. Upload and index a new TXT document.
2. Search for information in the uploaded document.
3. Demonstrate top-k and similarity filters.
4. Show the retrieval evaluation comparison table.
5. Explain retrieval quality and document update workflow.