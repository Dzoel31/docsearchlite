# DocSearch Lite — PR Description

## Summary

- Implement an offline FastAPI service that ingests UTF-8 Markdown and text files, stores documents and chunks in SQLite, and searches them with BM25.
- Add word-aware chunk boundaries, configurable character-based chunk size and overlap (defaults: 1,200 and 300), and source offsets.
- Improve metadata extraction for UTF-8 BOMs, closed YAML-style frontmatter, quoted values, and Markdown headings.
- Validate uploaded file types, sizes, counts, encoding, and search parameters.
- Add English and Indonesian sample documents plus API, ranking, chunking, and metadata tests.

## Verification

- `uv run pytest -v` — 43 passed, 1 warning (Starlette deprecation notice concerning `httpx`).
- `uv run ruff check .` — All checks passed.
- `uv run ruff format --check` — 26 files already formatted.
- Exercised `/health`, `/ingest`, `/search`, and `/documents/1` with `curl.exe` using the five sample documents. The captured request and response examples are in [EVIDENCE.md](./EVIDENCE.md).

## Scope notes

- BM25 is the implemented ranker
- Chunk size and overlap are measured in characters, not tokens or words.

## Status

Core functionality and local verification are complete. The full test suite passed with one upstream deprecation warning. Curl examples for all four endpoints are recorded in `EVIDENCE.md`.