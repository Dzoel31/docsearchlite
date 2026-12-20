from fastapi.testclient import TestClient

from config.settings import Settings
from main import create_app


def test_api_ingest_search_document_and_health(tmp_path) -> None:
    settings = Settings(
        database_path=tmp_path / "api.sqlite3",
        chunk_size=64,
        chunk_overlap=8,
        max_file_size_bytes=1024,
        max_total_upload_bytes=2048,
    )

    with TestClient(create_app(settings)) as client:
        source_text = (
            "---\n"
            "title: Offline Archive\n"
            "year: 2025\n"
            "author: Research Team\n"
            "---\n"
            "# Local Archive\n\n"
            "The offline archive stores historic river maps for local research."
        )
        response = client.post(
            "/ingest",
            files=[("files", ("archive.md", source_text.encode(), "text/markdown"))],
        )

        assert response.status_code == 201
        ingest = response.json()
        assert ingest["documents_indexed"] == 1
        assert ingest["chunks_indexed"] >= 1
        document_id = ingest["document_ids"][0]

        search_response = client.get(
            "/search", params={"q": "historic river maps", "k": 3}
        )
        assert search_response.status_code == 200
        search = search_response.json()
        assert search["ranker"] == "bm25"
        assert search["results"]
        result = search["results"][0]
        assert result["document_id"] == document_id
        assert result["title"] == "Offline Archive"
        assert result["score"] >= 0
        assert source_text[result["start_offset"] : result["end_offset"]]

        document_response = client.get(f"/documents/{document_id}")
        assert document_response.status_code == 200
        document = document_response.json()
        assert document["full_text"] == source_text
        assert document["year"] == 2025
        assert document["author"] == "Research Team"

        health_response = client.get("/health")
        assert health_response.status_code == 200
        assert health_response.json() == {
            "status": "healthy",
            "documents_indexed": 1,
            "chunks_indexed": ingest["chunks_indexed"],
            "ranker": "bm25",
        }

        assert client.get("/documents/99999").status_code == 404
        assert client.get("/search", params={"q": "   "}).status_code == 422
        assert (
            client.get("/search", params={"q": "archive", "k": 11}).status_code == 422
        )

    with TestClient(create_app(settings)) as restarted_client:
        persisted_search = restarted_client.get(
            "/search", params={"q": "historic river maps"}
        )
        persisted_document = restarted_client.get(f"/documents/{document_id}")

    assert persisted_search.status_code == 200
    assert persisted_search.json()["results"][0]["document_id"] == document_id
    assert persisted_document.status_code == 200
    assert persisted_document.json()["full_text"] == source_text


def test_ingest_utf8_bom_keeps_offsets_on_decoded_text(tmp_path) -> None:
    settings = Settings(database_path=tmp_path / "bom.sqlite3")
    uploaded_text = "\ufeff# UTF-8 Sample\n\nThe unique orchid blooms locally."
    expected_text = uploaded_text.removeprefix("\ufeff")

    with TestClient(create_app(settings)) as client:
        ingest_response = client.post(
            "/ingest",
            files=[
                ("files", ("bom.md", uploaded_text.encode("utf-8"), "text/markdown"))
            ],
        )
        document_id = ingest_response.json()["document_ids"][0]
        document = client.get(f"/documents/{document_id}").json()
        search = client.get("/search", params={"q": "orchid"}).json()

    assert ingest_response.status_code == 201
    assert document["full_text"] == expected_text
    assert search["results"][0]["start_offset"] == 0
    assert search["results"][0]["end_offset"] == len(expected_text)
    assert (
        expected_text[
            search["results"][0]["start_offset"] : search["results"][0]["end_offset"]
        ]
        == expected_text
    )


def test_ingest_rejects_unsupported_encoding_and_oversized_files(tmp_path) -> None:
    settings = Settings(
        database_path=tmp_path / "validation.sqlite3",
        max_file_size_bytes=16,
        max_total_upload_bytes=32,
    )

    with TestClient(create_app(settings)) as client:
        unsupported = client.post(
            "/ingest",
            files=[("files", ("data.pdf", b"pdf", "application/pdf"))],
        )
        invalid_utf8 = client.post(
            "/ingest",
            files=[("files", ("data.txt", b"\xff", "text/plain"))],
        )
        oversized = client.post(
            "/ingest",
            files=[("files", ("data.txt", b"x" * 17, "text/plain"))],
        )

    assert unsupported.status_code == 415
    assert invalid_utf8.status_code == 422
    assert oversized.status_code == 413


def test_ingest_limits_combined_upload_size(tmp_path) -> None:
    settings = Settings(
        database_path=tmp_path / "total-size.sqlite3",
        max_file_size_bytes=16,
        max_total_upload_bytes=16,
    )

    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/ingest",
            files=[
                ("files", ("first.txt", b"1234567890", "text/plain")),
                ("files", ("second.txt", b"abcdefghij", "text/plain")),
            ],
        )

    assert response.status_code == 413
