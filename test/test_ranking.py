import pytest

from models.document import ChunkDocRecord
from services.ranker import SearchWithBM25


@pytest.mark.parametrize(
    ("query", "expected_document_id"),
    [
        ("historic river maps", 1),
        ("menanam pohon", 2),
    ],
)
def test_bm25_retrieves_relevant_english_and_indonesian_chunks(
    query: str, expected_document_id: int
) -> None:
    records = [
        ChunkDocRecord(
            id=1,
            document_id=1,
            filename="maps.md",
            title="River maps",
            total_size_bytes=52,
            year=None,
            author=None,
            chunk_index=0,
            start_offset=0,
            end_offset=52,
            header="",
            content="The archive keeps historic river maps for local research.",
        ),
        ChunkDocRecord(
            id=2,
            document_id=2,
            filename="kebun.txt",
            title="Kebun",
            total_size_bytes=52,
            year=None,
            author=None,
            chunk_index=0,
            start_offset=0,
            end_offset=52,
            header="",
            content="Warga menanam pohon dan merawat kebun bersama.",
        ),
        ChunkDocRecord(
            id=3,
            document_id=3,
            filename="other.txt",
            title="Other",
            total_size_bytes=38,
            year=None,
            author=None,
            chunk_index=0,
            start_offset=0,
            end_offset=38,
            header="",
            content="A short note about daily weather reports.",
        ),
    ]

    results = SearchWithBM25(records).search(query, k=2)

    assert results
    assert results[0][0].document_id == expected_document_id
    scores = [score for _, score in results]
    assert scores == sorted(scores, reverse=True)


def test_bm25_returns_no_results_for_unmatched_query() -> None:
    record = ChunkDocRecord(
        id=1,
        document_id=1,
        filename="notes.txt",
        title="Notes",
        total_size_bytes=10,
        year=None,
        author=None,
        chunk_index=0,
        start_offset=0,
        end_offset=10,
        header="",
        content="Local records",
    )

    assert SearchWithBM25([record]).search("volcano", k=5) == []
