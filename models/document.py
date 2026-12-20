from pydantic import BaseModel


class Chunk(BaseModel):
    chunk_index: int
    start_offset: int
    end_offset: int
    header: str = ""
    content: str


class PreparedDocument(BaseModel):
    filename: str
    title: str
    total_size_bytes: int
    year: int | None
    author: str | None
    full_text: str
    chunks: tuple[Chunk, ...]


class Document(BaseModel):
    id: int
    title: str
    filename: str
    total_size_bytes: int
    year: int | None
    author: str | None
    full_text: str
    created_at: str


class ChunkDocRecord(BaseModel):
    id: int
    document_id: int
    filename: str
    title: str
    total_size_bytes: int
    year: int | None
    author: str | None
    chunk_index: int
    start_offset: int
    end_offset: int
    header: str
    content: str
