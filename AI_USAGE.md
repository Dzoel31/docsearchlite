# AI Usage

## Overview

This project was developed with an **AI-assisted workflow** covering planning, technical discussion, and code implementation. I owned the system design, architecture, scoping decisions, and verification, while using AI tools to accelerate drafting and simplify code.

This repository represents the second, simplified iteration. The first AI-generated draft introduced unnecessary complexity and abstractions, so I reviewed it with Gemini and refactored the code to align with my design decisions and keep every module clear and maintainable.

## Tools Used

- **GitHub Copilot (GPT-6 Luna)** — Used to break down the assignment PDF into an initial to-do list, discuss trade-offs, and draft the initial implementation and tests.
- **Gemini** — Used alongside my own review to discuss architecture trade-offs, simplify AI outputs, and clarify unfamiliar code patterns.
- **Claude** — Used to generate synthetic Markdown sample documents for manual testing via FastAPI's interactive documentation (`/docs`) and peer review.

## How AI Was Used (and What I Owned)

1. **Planning & Scoping**
   - I shared the assignment brief (PDF) with GitHub Copilot (GPT-6 Luna) to generate an initial implementation checklist.
   - I reviewed, edited, and narrowed the checklist to align with my intended scope and keep the solution strictly offline,

2. **System Design & Key Decisions**
   - **Ranking algorithm:** Chose **BM25 (`rank-bm25`)** for lexical search due to its built-in term frequency saturation and document length normalization.
   - **Upload validation:** Set a **5 MB maximum file size limit** per upload and decided to return explicit HTTP error responses (`413 Payload Too Large`, `415 Unsupported Media Type`, `422 Unprocessable Entity`) whenever uploads violate size, count, extension, or UTF-8 constraints.
    - **Chunking strategy:** Selected **character-based chunking with boundary awareness** (default `1,200` characters, `300`-character overlap) that prefers paragraph breaks, then sentence breaks, and finally word boundaries so chunks preserve readable context without splitting words mid-token. Each chunk retains metadata including document ID, `chunk_index`, `header`, offsets, and chunk content.
   - **Architecture:** Kept persistence and search separated (`database.py`, `ranking.py`, `document_service.py`, and route handlers) so the codebase remains easy to inspect and modify.

3. **Implementation**
   - GitHub Copilot (GPT-6 Luna) drafted the initial FastAPI routes, SQLite queries, BM25 integration, and test structure based on my design decisions.
   - I reviewed and iteratively refined the code with Gemini to ensure it matched my intended design and remained concise.

## Examples of Reviewing, Rejecting, and Simplifying AI Output

- **Removed over-engineered abstractions in search ranking:** GitHub Copilot initially generated a `SearchIndex` class with `threading.RLock`, `TYPE_CHECKING` blocks, and dual BM25/TF-IDF branches. After reviewing it with Gemini, I simplified this into a single, readable `SearchWithBM25` class (with an empty-corpus guard and a token-intersection filter so non-matching documents are excluded), documenting single-process/thread-safety as an intentional trade-off. Since the project only uses BM25 in a single-process setup, those extra abstractions were unnecessary. I intentionally kept only code whose purpose I fully understand and that directly supports the chosen design.
- **Simplified `POST /ingest` file handling:** The initial draft used `PureWindowsPath`, verbose `while`-loop chunked reads, `run_in_threadpool`, and manual `try ... finally: await upload.close()` blocks. I replaced this with standard `Path` filename sanitization and a bounded `await upload.read(max_size + 1)` check (enforcing the 5 MB limit) to keep the route concise while still protecting memory against oversized uploads.

Examples:

Rejected AI output:
```python
    # Use PureWindowsPath to sanitize filename
    filename = PureWindowsPath(upload.filename).name
    if not filename:
        raise HTTPException(status_code=422, detail="Invalid filename")
```

Accepted and simplified version:
```python
    # Use Path to sanitize filename
    filename = Path((upload.filename or "").replace("\\", "/")).name
    if not filename:
        raise HTTPException(status_code=422, detail="Invalid filename")
```

Rejected AI output:
```python
    class SearchIndex:
        def __init__(self, ranker: str) -> None:
            if ranker not in {"bm25", "tfidf"}:
                raise ValueError("ranker must be 'bm25' or 'tfidf'")
            self.ranker = ranker
            self._lock = RLock()
            self._chunks: list[ChunkRecord] = []
            self._tokenized: list[list[str]] = []
            self._bm25: BM25Okapi | None = None
            self._vectorizer: TfidfVectorizer | None = None
            self._matrix = None
```

Accepted and simplified version:
```python
    class SearchWithBM25:
        def __init__(self, documents: list[ChunkDocRecord]):
            self.documents = documents
            self.corpus = [tokenize(doc.content) for doc in documents]
            self.bm25 = BM25Okapi(self.corpus) if self.corpus else None
```

## Verification & Testing

- Reviewed the core flow and structure of each generated module to verify it aligned with my design decisions (ingestion, paragraph chunking with metadata, SQLite persistence, and BM25 ranking).
- Manually tested the API end-to-end through curl and **FastAPI Swagger UI (`/docs`)** by uploading multiple AI-generated Markdown documents (created with Claude) and verifying ingestion, error handling (including the 5 MB size limit), metadata retention, and search ranking results.