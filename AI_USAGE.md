# AI Usage

## Overview

This project was developed with an **AI-assisted workflow** covering planning, technical discussion, and code implementation. I owned the system design, architecture, scoping decisions, and verification, while using AI tools to accelerate drafting and simplify code.

This repository represents the second, simplified iteration. The first AI-generated draft introduced unnecessary complexity and abstractions, so I reviewed it with Gemini and refactored the code to align with my design decisions and keep every module clear and maintainable.

## Extent of AI-generated code, and time spent

GitHub Copilot (GPT-6 Luna) drafted the whole first codebase, including the tests. I did not write the pytest tests myself. My own changes to the code were rewrites that removed unnecessary abstractions, plus the design decisions listed below. Total time was about 10 hours of active work spread over two days. A first working version took about 30 minutes with AI; most of the rest went into reviewing, rewriting and manually testing the generated code so that I understood it.

## Tools and models

| Tool | Model | What I used it for |
|---|---|---|
| GitHub Copilot (in VS Code) | GPT-6 Luna | Turning the assignment brief into an initial checklist; drafting the whole first codebase (FastAPI routes, SQLite queries, BM25 integration, chunker and tests); later applying the chunking fixes described below. |
| Gemini | 4 Hydrogen and 4 Helium (used the same way) | Reviewing the first draft with me: architecture trade-offs, simplifying AI output, explaining unfamiliar code patterns. |
| Claude (chat) | Claude Sonnet 5.5 | Peer review (see below). |

Claude and Gemini had no access to my repository. I pasted code and documents into the chat and applied any change myself or through Copilot.

## What I designed and decided

I wrote little of the code by hand. I made these decisions:

- **Service structure:** persistence, ranking, document service and route handlers kept separate (`database.py`, `ranking.py`, `document_service.py`, `routes/`), and the folder layout.
- **Ranking:** BM25 with `rank-bm25` only, for term-frequency saturation and length normalisation. I removed the TF-IDF branch the first draft contained.
- **Chunking:** character-based chunks that prefer paragraph breaks, then sentence ends, then word boundaries, with source offsets stored. The default size and overlap (1,200 and 300 characters) and the boundary fixes came out of my review with Claude.
- **Chunk metadata:** document id, `chunk_index`, `header`, offsets, and document title, year and author.
- **Validation:** 5 MB upload limit with explicit 413, 415, 422 and 404 responses; upload-only ingestion.
- **Persistence:** SQLite, with the BM25 index rebuilt from stored chunks at startup.
- **Verification:** I reviewed the generated modules against these decisions and tested the service myself through the OpenAPI docs (Swagger UI) and curl. The pytest tests were drafted by Copilot; I asked for specific tests (see the chunking example) and ran them.

## Peer review with Claude (Sonnet 5.5)

I used Claude as a reviewer, not as the author of the application. It did the following:

- **Sample documents:** wrote all five synthetic English, Indonesian and mixed-language sample documents. I did not edit them. They contain no personal data.
- **Code review:** read the chunker and metadata code I pasted, found the bugs described below, and proposed a small fix (about 15 lines).
- **Test and evidence guidance:** suggested example search queries, an upload-limit test, and the commands used to capture evidence.
- **Documentation review:** gave feedback on drafts of the README, EVIDENCE, PR description and submission email.
- **Prompts:** wrote a prompt for my coding assistant to apply the chunking fixes test-first. It also drafted a longer prompt to rebuild the service from scratch, which I did not use because the core was already working and a rewrite would add risk.

## Main example: chunking bug found in review

**The problem.** The AI-drafted chunker cut a chunk at an arbitrary character when no paragraph or sentence boundary fit, and started the next chunk at `end - overlap`. Both can split a word, which breaks exact BM25 token matching because "photovoltaic" could become two unrelated tokens in different chunks.

**How it was found.** I pasted the chunker into Claude for review. Claude ran it on my sample documents and reported that at the earlier 200/50 character setting, 61 of 90 chunks started mid-word, and that some chunks still did at 1,200/300. I did not take that on trust.

**Tests before the fix.** Using a prompt Claude wrote, I asked Copilot (Luna) to write invariant tests first: no chunk boundary falls between two alphanumeric characters, `content == text[start:end]`, no gaps between chunks, offsets strictly increase, plus a long single paragraph, CRLF text, a long token with no spaces, and empty or short text. Against the original code, 27 tests were collected: 12 failed and 15 passed. The output is in `EVIDENCE.md` under "Chunking: bug found and fixed".

**The fix.** Claude proposed two small helpers: move the next chunk's start forward to a word start, and back off to the last whitespace before a hard cut. It also proposed capping the new start at the chunk's end, so a hard-cut token cannot skip text. I asked Luna to check the proposal first, validate it against the tests, and only then make the changes. After the fix, the chunking tests in `test/test_chunking.py` pass (33 tests), mid-word starts at the default settings dropped from 2/1/1/1/1 to 0 on all five samples (table in `EVIDENCE.md`), and the full suite is 43 passed.

**Decisions.** I kept the existing paragraph, sentence, word strategy instead of rewriting the chunker, and documented the remaining limits in the README: regex sentence splitting, frontmatter that is indexed as ordinary text, a chunk `header` scan that ignores code fences, and a hard cut for a single token longer than the window.

Claude also flagged metadata problems (a BOM hiding frontmatter, unterminated frontmatter, quoted values, headings inside code fences). I am less familiar with this area, since I usually extract text with Docling and work with embedding models, so I did not fix these by hand and did not review the BOM and frontmatter handling in detail. I asked Luna to cross-check each point against the code and apply the ones it could confirm, and I rely on the tests for those behaviours.

## Other examples of reviewing and simplifying AI output

### Search ranking: removed over-engineered abstractions

GitHub Copilot initially generated a `SearchIndex` class with `threading.RLock`, `TYPE_CHECKING` blocks, and dual BM25/TF-IDF branches. After reviewing it with Gemini, I simplified it into a single `SearchWithBM25` class, with an empty-corpus guard and a token-intersection filter so non-matching documents are excluded. The project only uses BM25 in a single-process setup, so the extra abstractions were unnecessary. I documented single-process use as an intentional trade-off in the README. I kept only code whose purpose I fully understand and that directly supports the chosen design.

Rejected AI output (abbreviated to `__init__`):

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

### `POST /ingest`: simpler file handling

The initial draft used `PureWindowsPath`, verbose `while`-loop chunked reads, `run_in_threadpool`, and manual `try ... finally: await upload.close()` blocks. I replaced this with standard `Path` filename sanitization and a bounded `await upload.read(max_size + 1)` check that enforces the 5 MB limit, which keeps the route concise while still protecting memory against oversized uploads.

Rejected AI output (filename handling):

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

## Verification and testing

- **Manual (my main method):** I tested the API end to end through Swagger UI (`/docs`) and curl: ingestion, the 5 MB limit, unknown document ids, queries with no matching chunk, metadata and ranking results. Real curl requests and responses for every endpoint, including error cases, are in `EVIDENCE.md`.
- **Automated:** the pytest tests live in `test/` and were drafted by Copilot. `uv run pytest -v` shows 43 passed (full output in `EVIDENCE.md`, "Test run"). They cover the API (upload errors 413, 415 and 422, unknown document 404, query validation, empty results), chunking invariants and offsets, English and Indonesian ranking, metadata extraction, database migration and persistence across restart. `ruff check` and `ruff format --check` also pass, and CI runs the same checks.