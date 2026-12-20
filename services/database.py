import sqlite3
from pathlib import Path

from models.document import ChunkDocRecord, Document, PreparedDocument

_MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations"


class DocumentDatabase:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self) -> None:
        migration = (_MIGRATIONS_DIR / "001_initial.sql").read_text(encoding="utf-8")
        conn = self._connect()
        try:
            conn.executescript(migration)
        finally:
            conn.close()

    def insert_documents(self, documents: list[PreparedDocument]) -> list[int]:
        conn = self._connect()
        doc_ids: list[int] = []
        try:
            with conn:
                for doc in documents:
                    cursor = conn.execute(
                        """
                        INSERT INTO documents (title, filename, total_size_bytes, year, author, full_text)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            doc.title,
                            doc.filename,
                            doc.total_size_bytes,
                            doc.year,
                            doc.author,
                            doc.full_text,
                        ),
                    )
                    if cursor.lastrowid is None:
                        raise RuntimeError(
                            "SQLite did not return an ID for the inserted document"
                        )
                    doc_id = cursor.lastrowid
                    doc_ids.append(doc_id)
                    conn.executemany(
                        """
                        INSERT INTO chunks (document_id, chunk_index, start_offset, end_offset, header, content)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        [
                            (
                                doc_id,
                                c.chunk_index,
                                c.start_offset,
                                c.end_offset,
                                c.header,
                                c.content,
                            )
                            for c in doc.chunks
                        ],
                    )
            return doc_ids
        finally:
            conn.close()

    def list_chunks(self) -> list[ChunkDocRecord]:
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT chunks.id, chunks.document_id, documents.filename, documents.title,
                       documents.total_size_bytes, documents.year, documents.author,
                       chunks.chunk_index, chunks.start_offset, chunks.end_offset,
                       chunks.header, chunks.content
                FROM chunks
                JOIN documents ON documents.id = chunks.document_id
                ORDER BY chunks.id
                """
            ).fetchall()
            return [self._chunk_from_row(row) for row in rows]
        finally:
            conn.close()

    def get_document(self, document_id: int) -> Document | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
            return self._document_from_row(row) if row is not None else None
        finally:
            conn.close()

    def counts(self) -> tuple[int, int]:
        conn = self._connect()
        try:
            documents = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            return int(documents), int(chunks)
        finally:
            conn.close()

    @staticmethod
    def _document_from_row(row: sqlite3.Row) -> Document:
        return Document(
            id=row["id"],
            filename=str(row["filename"]),
            title=str(row["title"]),
            total_size_bytes=int(row["total_size_bytes"]),
            year=int(row["year"]) if row["year"] is not None else None,
            author=str(row["author"]) if row["author"] is not None else None,
            full_text=str(row["full_text"]),
            created_at=str(row["created_at"]),
        )

    @staticmethod
    def _chunk_from_row(row: sqlite3.Row) -> ChunkDocRecord:
        return ChunkDocRecord(
            id=row["id"],
            document_id=int(row["document_id"]),
            filename=str(row["filename"]),
            title=str(row["title"]),
            total_size_bytes=int(row["total_size_bytes"]),
            year=int(row["year"]) if row["year"] is not None else None,
            author=str(row["author"]) if row["author"] is not None else None,
            chunk_index=int(row["chunk_index"]),
            start_offset=int(row["start_offset"]),
            end_offset=int(row["end_offset"]),
            header=str(row["header"]),
            content=str(row["content"]),
        )
