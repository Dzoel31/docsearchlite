## Chunking: bug found and fixed

During testing on the 5 sample documents, the initial chunker split some chunks mid-word (for example, when falling back to a hard character cut or computing overlap start offsets). I updated `chunk_text` to snap boundaries to word/space breaks so alphanumeric tokens are not split mid-word.

* **Before fix:** `uv run pytest test/test_chunking.py -v` — 12 failed, 15 passed (all 5 sample docs failed the no-mid-word-split check).
* **After fix:** `uv run pytest test/test_chunking.py -v` — 33 passed in 0.77s.

### Impact at default settings (`1200/300`)

| Sample | Old mid-word starts | New mid-word starts |
|---|---:|---:|
| `en_remote_work.md` | 2 | 0 |
| `en_renewable_energy.md` | 1 | 0 |
| `id_energi_terbarukan.md` | 1 | 0 |
| `id_transportasi_umum.md` | 1 | 0 |
| `mixed_coffee_app_meeting.md` | 1 | 0 |

*(Note: the baseline version was replaced in place before committing; the before/after counts above were captured from the local test runs.)*

## API request/response examples

### How to reproduce `evidence_tmp/` files

```bash
mkdir evidence_tmp
uv run python -c "open('evidence_tmp/over_limit.txt','wb').write((b'sample text for upload limit testing\n'*200000)[:5242881])"
dir evidence_tmp\over_limit.txt
echo fake pdf for extension test> evidence_tmp\sample.pdf

powershell -NoProfile -Command "[IO.File]::WriteAllBytes((Join-Path $PWD 'evidence_tmp\bad_utf8.txt'), [byte[]](0xC3,0x28,0xA0,0xA1))"
```

### `GET /health`

```bash
curl -s -i http://127.0.0.1:8000/health
```

```json
HTTP/1.1 200 OK
date: Sun, 20 Dec 2026 03:12:58 GMT
server: uvicorn
content-length: 77
content-type: application/json

{
  "status": "healthy",
  "documents_indexed": 0,
  "chunks_indexed": 0,
  "ranker": "bm25"
}
```

### `GET /documents/{document_id}`

```bash
curl -s -i http://127.0.0.1:8000/documents/1
```

Excerpt (`full_text` trimmed):

```json
HTTP/1.1 200 OK
date: Sun, 20 Dec 2026 03:14:22 GMT
server: uvicorn
content-length: 2312
content-type: application/json

{
  "id": 1,
  "filename": "en_remote_work.md",
  "title": "Remote Work: Benefits and Challenges",
  "total_size_bytes": 2091,
  "year": null,
  "author": null,
  "created_at": "2026-12-20T03:13:40.868Z",
  "full_text": "# Remote Work: Benefits and Challenges\r\n\r\nRemote work means doing a job from a place other than a central office, usually from home or a shared workspace. It became common during the pandemic, and many companies have kept flexible arrangements because the results were better than expected.\r\n\r\n...(trimmed)"
}
```

### `GET /documents/{document_id}` with non-existent document

```bash
curl -s -i http://127.0.0.1:8000/documents/6
```

```json
HTTP/1.1 404 Not Found
date: Sun, 20 Dec 2026 03:14:31 GMT
server: uvicorn
content-length: 31
content-type: application/json

{
  "detail": "Document not found"
}
```

### `GET /search`

```bash
curl -s -i "http://127.0.0.1:8000/search?q=renewable%20energy%20solar&k=2"
```

```json
HTTP/1.1 200 OK
date: Sun, 20 Dec 2026 03:14:02 GMT
server: uvicorn
content-length: 1143
content-type: application/json

{
  "query": "renewable energy solar",
  "k": 2,
  "ranker": "bm25",
  "results": [
    {
      "chunk_id": 4,
      "document_id": 2,
      "filename": "en_renewable_energy.md",
      "title": "Renewable Energy: An Overview",
      "total_size_bytes": 2185,
      "year": null,
      "author": null,
      "chunk_index": 0,
      "header": "Renewable Energy: An Overview",
      "snippet": "# Renewable Energy: An Overview\r\n\r\nRenewable energy comes from natural sources that replenish themselves over time, such as sunlight, wind, flowing water, and heat from the earth. Unlike coal, oil, and natural gas, these sources do not run...",
      "score": 4.822661155164211,
      "start_offset": 0,
      "end_offset": 1016
    },
    {
      "chunk_id": 6,
      "document_id": 2,
      "filename": "en_renewable_energy.md",
      "title": "Renewable Energy: An Overview",
      "total_size_bytes": 2185,
      "year": null,
      "author": null,
      "chunk_index": 2,
      "header": "Renewable Energy: An Overview",
      "snippet": "...t, which gives them an advantage over solar and wind.\r\n\r\nThe main challenge for renewables is intermittency. The sun sets and the wind can drop, so grids need storage systems such as large batteries or pumped hydro, plus flexible demand tha...",
      "score": 3.892700064875594,
      "start_offset": 1319,
      "end_offset": 2185
    }
  ]
}
```

### `GET /search` with no results

```bash
curl -s -i "http://127.0.0.1:8000/search?q=galaksi%20bimasaksi&k=2"
```

```json
HTTP/1.1 200 OK
date: Sun, 20 Dec 2026 03:14:15 GMT
server: uvicorn
content-length: 64
content-type: application/json

{
  "query": "galaksi bimasaksi",
  "k": 2,
  "ranker": "bm25",
  "results": []
}
```

### `GET /search` with no results

```bash
curl -s -i "http://127.0.0.1:8000/search?q="
```

```json
HTTP/1.1 422 Unprocessable Content
date: Sun, 20 Dec 2026 03:14:47 GMT
server: uvicorn
content-length: 142
content-type: application/json

{
  "detail": [
    {
      "type": "string_too_short",
      "loc": [
        "query",
        "q"
      ],
      "msg": "String should have at least 1 character",
      "input": "",
      "ctx": {
        "min_length": 1
      }
    }
  ]
}
```

### `GET /search` with whitespace-only query

```bash
curl.exe -s -i "http://127.0.0.1:8000/search?q=%20%20%20"
```

```json
HTTP/1.1 422 Unprocessable Content
date: Sun, 20 Dec 2026 03:14:52 GMT
server: uvicorn
content-length: 36
content-type: application/json

{
  "detail": "query must not be empty"
}
```

### `POST /ingest`

```bash
curl -s -i -X POST http://127.0.0.1:8000/ingest ^
  -F "files=@sample_md/en_remote_work.md" ^
  -F "files=@sample_md/en_renewable_energy.md" ^
  -F "files=@sample_md/id_energi_terbarukan.md" ^
  -F "files=@sample_md/id_transportasi_umum.md" ^
  -F "files=@sample_md/mixed_coffee_app_meeting.md"
```

```json
HTTP/1.1 201 Created
date: Sun, 20 Dec 2026 03:13:39 GMT
server: uvicorn
content-length: 70
content-type: application/json

{
  "documents_indexed": 5,
  "chunks_indexed": 13,
  "document_ids": [
    1,
    2,
    3,
    4,
    5
  ]
}
```

### `POST /ingest` with file exceeding size limit

```bash
curl -s -i -X POST http://127.0.0.1:8000/ingest -F "files=@over_limit.txt"
```

```json
HTTP/1.1 100 Continue

HTTP/1.1 413 Content Too Large
date: Sun, 20 Dec 2026 03:13:54 GMT
server: uvicorn
content-length: 58
content-type: application/json

{
  "detail": "over_limit.txt exceeds the 5242880 byte limit"
}
```

### `POST /ingest` with file exceeding size limit

```bash
curl.exe -s -i -X POST http://127.0.0.1:8000/ingest -F "files=@evidence_tmp/over_limit.txt"
```

```json
HTTP/1.1 100 Continue

HTTP/1.1 413 Content Too Large
date: Sun, 20 Dec 2026 03:23:11 GMT
server: uvicorn
content-length: 58
content-type: application/json

{
  "detail": "over_limit.txt exceeds the 5242880 byte limit"
}

### `POST /ingest` with invalid UTF-8 file

```bash
curl.exe -s -i -X POST http://127.0.0.1:8000/ingest -F "files=@evidence_tmp/bad_utf8.txt"
```

```json
HTTP/1.1 422 Unprocessable Content
date: Sun, 20 Dec 2026 03:23:08 GMT
server: uvicorn
content-length: 50
content-type: application/json

{
  "detail": "File bad_utf8.txt is not valid UTF-8"
}
```

### `POST /ingest` with unsupported file type

```bash
curl.exe -s -i -X POST http://127.0.0.1:8000/ingest -F "files=@evidence_tmp/sample.pdf"
```

```json
HTTP/1.1 415 Unsupported Media Type
date: Sun, 20 Dec 2026 03:23:08 GMT
server: uvicorn
content-length: 50
content-type: application/json

{
  "detail": "Only .txt and .md files are supported"
}
```

## Pytest evidence

```text
============================= test session starts =============================
platform win32 -- Python 3.13.18, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\User\OneDrive\Dokumen\Dzulfikri Backup\Dzulfikri\Aether-AI\docsearchlite\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\User\OneDrive\Dokumen\Dzulfikri Backup\Dzulfikri\Aether-AI\docsearchlite
configfile: pyproject.toml
plugins: anyio-4.16.0
collecting ... collected 43 items

test/test_api.py::test_api_ingest_search_document_and_health PASSED      [  2%]
test/test_api.py::test_ingest_utf8_bom_keeps_offsets_on_decoded_text PASSED [  4%]
test/test_api.py::test_ingest_rejects_unsupported_encoding_and_oversized_files PASSED [  6%]
test/test_api.py::test_ingest_limits_combined_upload_size PASSED         [  9%]
test/test_chunking.py::test_chunk_text_preserves_source_offsets_and_overlap PASSED [ 11%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[en_remote_work.md-200-50] PASSED [ 13%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[en_remote_work.md-1200-300] PASSED [ 16%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[en_renewable_energy.md-200-50] PASSED [ 18%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[en_renewable_energy.md-1200-300] PASSED [ 20%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[id_energi_terbarukan.md-200-50] PASSED [ 23%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[id_energi_terbarukan.md-1200-300] PASSED [ 25%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[id_transportasi_umum.md-200-50] PASSED [ 27%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[id_transportasi_umum.md-1200-300] PASSED [ 30%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[mixed_coffee_app_meeting.md-200-50] PASSED [ 32%]
test/test_chunking.py::test_sample_chunk_boundaries_do_not_split_words[mixed_coffee_app_meeting.md-1200-300] PASSED [ 34%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[en_remote_work.md-200-50] PASSED [ 37%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[en_remote_work.md-1200-300] PASSED [ 39%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[en_renewable_energy.md-200-50] PASSED [ 41%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[en_renewable_energy.md-1200-300] PASSED [ 44%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[id_energi_terbarukan.md-200-50] PASSED [ 46%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[id_energi_terbarukan.md-1200-300] PASSED [ 48%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[id_transportasi_umum.md-200-50] PASSED [ 51%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[id_transportasi_umum.md-1200-300] PASSED [ 53%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[mixed_coffee_app_meeting.md-200-50] PASSED [ 55%]
test/test_chunking.py::test_sample_chunks_preserve_source_structure[mixed_coffee_app_meeting.md-1200-300] PASSED [ 58%]
test/test_chunking.py::test_long_paragraph_of_words_splits_on_word_boundaries PASSED [ 60%]
test/test_chunking.py::test_long_single_token_preserves_chunk_structure PASSED [ 62%]
test/test_chunking.py::test_crlf_paragraphs_preserve_chunk_invariants PASSED [ 65%]
test/test_chunking.py::test_chunk_text_handles_empty_and_rejects_invalid_sizes PASSED [ 67%]
test/test_chunking.py::test_chunk_text_recognizes_windows_paragraph_breaks PASSED [ 69%]
test/test_chunking.py::test_extract_metadata_reads_frontmatter_and_markdown_heading PASSED [ 72%]
test/test_chunking.py::test_parse_docs_decodes_bom_before_frontmatter_and_source_text PASSED [ 74%]
test/test_chunking.py::test_frontmatter_is_ignored_without_closing_delimiter PASSED [ 76%]
test/test_chunking.py::test_frontmatter_strips_surrounding_quotes PASSED [ 79%]
test/test_chunking.py::test_heading_inside_fenced_code_is_not_used_as_title PASSED [ 81%]
test/test_chunking.py::test_title_prefers_first_h1_then_falls_back_to_first_heading[## Subheading\n# Main title\n# Later H1-Main title] PASSED [ 83%]
test/test_chunking.py::test_title_prefers_first_h1_then_falls_back_to_first_heading[### Fallback heading\n## Later heading-Fallback heading] PASSED [ 86%]
test/test_models_and_database.py::test_document_models_and_database_round_trip PASSED [ 88%]
test/test_models_and_database.py::test_migration_enforces_foreign_keys_and_cascade PASSED [ 90%]
test/test_models_and_database.py::test_migration_is_idempotent PASSED    [ 93%]
test/test_ranking.py::test_bm25_retrieves_relevant_english_and_indonesian_chunks[historic river maps-1] PASSED [ 95%]
test/test_ranking.py::test_bm25_retrieves_relevant_english_and_indonesian_chunks[menanam pohon-2] PASSED [ 97%]
test/test_ranking.py::test_bm25_returns_no_results_for_unmatched_query PASSED [100%]

============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\User\OneDrive\Dokumen\Dzulfikri Backup\Dzulfikri\Aether-AI\docsearchlite\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 43 passed, 1 warning in 2.50s ========================
```

## Ruff output

```text
All checks passed!
26 files already formatted
```