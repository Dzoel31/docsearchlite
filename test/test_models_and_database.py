import sqlite3

import pytest

from models.document import Chunk, PreparedDocument
from services.database import DocumentDatabase


@pytest.fixture
def database(tmp_path) -> DocumentDatabase:
    db = DocumentDatabase(tmp_path / "nested" / "documents.sqlite3")
    db.initialize()
    return db


def test_document_models_and_database_round_trip(database: DocumentDatabase) -> None:
    source_text = "# Local Archive\n\nRecords are stored offline."
    prepared = PreparedDocument(
        filename="archive.md",
        title="Local Archive",
        total_size_bytes=len(source_text.encode("utf-8")),
        year=None,
        author=None,
        full_text=source_text,
        chunks=(
            Chunk(
                chunk_index=0,
                start_offset=0,
                end_offset=len(source_text),
                header="Local Archive",
                content=source_text,
            ),
        ),
    )

    document_ids = database.insert_documents([prepared])

    assert len(document_ids) == 1
    document = database.get_document(document_ids[0])
    assert document is not None
    assert document.id == document_ids[0]
    assert document.title == "Local Archive"
    assert document.year is None
    assert document.author is None
    assert document.full_text == source_text
    assert document.created_at

    chunks = database.list_chunks()
    assert len(chunks) == 1
    assert chunks[0].document_id == document.id
    assert chunks[0].content == source_text
    assert database.counts() == (1, 1)


def test_migration_enforces_foreign_keys_and_cascade(
    database: DocumentDatabase,
) -> None:
    text = "A stored record."
    document_id = database.insert_documents(
        [
            PreparedDocument(
                filename="record.txt",
                title="Record",
                total_size_bytes=len(text),
                year=2024,
                author="Team",
                full_text=text,
                chunks=(
                    Chunk(
                        chunk_index=0,
                        start_offset=0,
                        end_offset=len(text),
                        content=text,
                    ),
                ),
            )
        ]
    )[0]

    connection = database._connect()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO chunks
                    (document_id, chunk_index, start_offset, end_offset, content)
                VALUES (99999, 0, 0, 1, 'x')
                """
            )
        connection.rollback()
        connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        connection.commit()
    finally:
        connection.close()

    assert database.counts() == (0, 0)


def test_migration_is_idempotent(database: DocumentDatabase) -> None:
    database.initialize()

    assert database.counts() == (0, 0)
