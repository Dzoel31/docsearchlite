from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DocumentMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    title: str
    total_size_bytes: int
    year: int | None
    author: str | None
    created_at: str


class DocumentResponse(DocumentMetadata):
    full_text: str


class SearchResult(BaseModel):
    chunk_id: int
    document_id: int
    filename: str
    title: str
    total_size_bytes: int
    year: int | None
    author: str | None
    chunk_index: int
    header: str
    snippet: str
    score: float
    start_offset: int
    end_offset: int


class SearchResponse(BaseModel):
    query: str
    k: int
    ranker: Literal["bm25"]
    results: list[SearchResult]


class IngestResponse(BaseModel):
    documents_indexed: int
    chunks_indexed: int
    document_ids: list[int] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["healthy"]
    documents_indexed: int
    chunks_indexed: int
    ranker: Literal["bm25"] = "bm25"
