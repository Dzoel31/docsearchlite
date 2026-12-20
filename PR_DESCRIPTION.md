## What I built

- An offline FastAPI service that ingests UTF-8 `.md` and `.txt` uploads, stores documents and chunks in SQLite, and ranks chunks with BM25 (`rank-bm25`) for English and Indonesian text. It makes no external calls at runtime.
- Character-based chunking (defaults: 1,200 characters, 300 overlap) that prefers paragraph breaks, then sentence ends, then word boundaries, and stores source character offsets.
- Metadata (title, author, year) from BOM-safe, closed YAML-style frontmatter, quoted values and Markdown headings.
- Validation for file type (415), size (413), encoding and query parameters (422); unknown documents return 404.
- Five fictional sample documents in `sample_md/` (English, Indonesian, mixed); configuration through environment variables (`.env.example`, no secrets).
- **Stretch goals:** SQLite persistence (the index is rebuilt from the database after a restart, covered by a restart test) and a GitHub Actions workflow running Ruff and pytest.

Design decisions, assumptions, limitations and next steps are in [README.md](./README.md). AI tool usage is in [AI_USAGE.md](./AI_USAGE.md).

## How to run

```powershell
uv sync
uv run uvicorn main:app --reload   # http://127.0.0.1:8000/docs
uv run pytest -v                   # tests
```

Python 3.13+ and `uv` are required.

## How I verified it

- `uv run pytest -v`: 43 passed, 1 warning (a Starlette deprecation notice about `httpx`).
- `uv run ruff check .`: all checks passed. `uv run ruff format --check`: all files formatted.
- CI: [link to the latest passing run]
- Real `curl.exe` requests and responses for `/health`, `/ingest`, `/search` and `/documents/{id}`, including error cases (empty query, unknown id, unsupported type, invalid UTF-8, oversized file), are in [EVIDENCE.md](./EVIDENCE.md).
- The chunker had a mid-word splitting bug found during review; the failing tests, the fix and before/after counts are in `EVIDENCE.md` under "Chunking: bug found and fixed".

## Scope notes

- BM25 is the only ranker. Stopwords are not removed and there is no stemming (reasons in the README).
- Chunk size and overlap are measured in characters, not tokens or words.
- Ingestion is upload-only, so the service never reads caller-supplied filesystem paths.

## Status

- **Done:** all Core requirements plus two stretch goals (SQLite persistence, CI); tests, lint and CI pass.
- **Not done:** in-place update of re-uploaded files, ranking evaluation, Docker setup, stemming.
- **Time:** about 10 hours of active work over two days, well over the 4-hour limit; details in the README.
- **Risks:** re-uploading a file creates a duplicate document; no stemming, so Indonesian word forms match poorly.
- **Open question:** should a re-upload with the same filename replace the existing document?