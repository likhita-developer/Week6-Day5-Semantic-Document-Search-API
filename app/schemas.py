from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class SearchRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        description="Search query"
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of results"
    )

    doc_type: Optional[str] = None
    source: Optional[str] = None

    min_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0
    )


class SearchResult(BaseModel):
    source: str
    page: Optional[int] = None
    section: Optional[str] = None
    score: float
    text: str


class SearchResponse(BaseModel):
    results: list[SearchResult]


class DocumentInfo(BaseModel):
    source: str
    doc_type: Optional[str] = None
    chunk_count: int = 0


class DocumentsResponse(BaseModel):
    documents: list[DocumentInfo]
    total_documents: int


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    database_connected: bool

class BatchSearchRequest(BaseModel):
    requests: list[SearchRequest] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Between 1 and 10 search requests"
    )


class BatchSearchResponse(BaseModel):
    results: list[SearchResponse]