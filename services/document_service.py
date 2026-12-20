from config.settings import Settings
from models.document import Document, PreparedDocument
from schemas.documents import IngestResponse, SearchResult
from services.chunking import chunk_text, extract_metadata
from services.database import DocumentDatabase
from services.ranker import SearchWithBM25, tokenize


class DocumentService:
    def __init__(self, settings: Settings, database: DocumentDatabase):
        self.settings = settings
        self.database = database
        self.index = SearchWithBM25([])

    def initialize(self) -> None:
        self.database.initialize()
        self._rebuild_index()

    def _rebuild_index(self) -> None:
        chunks = self.database.list_chunks()
        self.index = SearchWithBM25(chunks)

    def ingest(self, uploads: list[tuple[str, bytes, str]]) -> IngestResponse:
        prepared: list[PreparedDocument] = []

        for filename, raw_content, text in uploads:
            title, year, author = extract_metadata(filename, text)
            chunks = chunk_text(
                text,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
            )
            if not chunks:
                raise ValueError(f"{filename} contains no searchable text")

            prepared.append(
                PreparedDocument(
                    filename=filename,
                    title=title,
                    total_size_bytes=len(raw_content),
                    year=year,
                    author=author,
                    full_text=text,
                    chunks=tuple(chunks),
                )
            )

        document_ids = self.database.insert_documents(prepared)
        self._rebuild_index()

        return IngestResponse(
            documents_indexed=len(document_ids),
            chunks_indexed=sum(len(doc.chunks) for doc in prepared),
            document_ids=document_ids,
        )

    def search(self, query: str, k: int = 5) -> list[SearchResult]:
        clean_query = query.strip()
        if not clean_query:
            raise ValueError("query must not be empty")

        ranked = self.index.search(clean_query, k)
        return [
            SearchResult(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                filename=chunk.filename,
                title=chunk.title,
                total_size_bytes=chunk.total_size_bytes,
                year=chunk.year,
                author=chunk.author,
                chunk_index=chunk.chunk_index,
                header=chunk.header,
                snippet=self._make_snippet(chunk.content, clean_query),
                score=score,
                start_offset=chunk.start_offset,
                end_offset=chunk.end_offset,
            )
            for chunk, score in ranked
        ]

    def get_document(self, document_id: int) -> Document | None:
        return self.database.get_document(document_id)

    def counts(self) -> tuple[int, int]:
        return self.database.counts()

    @staticmethod
    def _make_snippet(content: str, query: str, max_len: int = 240) -> str:
        if len(content) <= max_len:
            return content

        lower_content = content.casefold()
        match_pos = 0
        for term in tokenize(query):
            pos = lower_content.find(term)
            if pos >= 0:
                match_pos = pos
                break

        start = max(0, match_pos - max_len // 3)
        end = min(len(content), start + max_len)
        snippet = content[start:end].strip()

        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(content) else ""
        return f"{prefix}{snippet}{suffix}"
