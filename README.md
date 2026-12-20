# DocSearch Lite

An offline FastAPI service that ingests UTF-8 text or Markdown files, stores documents and chunks in SQLite, and searches them with BM25. No external API, hosted model or internet service is used at runtime.

Core requirements are implemented, plus two stretch goals: SQLite persistence (search works after a restart) and a GitHub Actions workflow that runs Ruff and pytest.

## API overview

| Endpoint | Purpose |
|---|---|
| `POST /ingest` | Upload `.txt` or `.md` files (up to 10 per request by default). Returns the number of documents and chunks indexed and the document ids. |
| `GET /search?q=...&k=...` | Top-k chunks with document id, filename, title, snippet, BM25 score and character offsets. `k` is bounded; see `/docs`. |
| `GET /documents/{id}` | Document metadata and full text. |
| `GET /health` | Service status and index size. |

Example requests and responses for every endpoint, including error cases, are in [EVIDENCE.md](./EVIDENCE.md).

## Run locally

Python 3.13 or newer and `uv` are required. Docker is not used.

```powershell
uv sync
uv run uvicorn main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at `/docs`.

Run the test suite:

```powershell
uv run pytest
```

## Configuration

Settings have defaults, so a `.env` file is optional. To override them locally, copy `.env.example` to `.env` and edit the values. No secrets are required or committed.

## Sample data

`sample_md/` contains five short, fictional documents created for this project (no personal data): two English, two Indonesian and one mixed-language meeting note. See [AI_USAGE.md](./AI_USAGE.md) for how they were produced.

## Design decisions and trade-offs

- **SQLite, used directly (no ORM).** Documents, full text and chunks are persisted in one local file (`data/docsearch.sqlite3` by default). The BM25 index is rebuilt in memory from the stored chunks at startup. This is simple and fast for small corpora; the trade-off is that startup time grows with the corpus and the index is not shared between processes.
- **BM25 through `rank-bm25`.** A small, well-known library, so I could focus on the API and chunking rather than reimplementing ranking. It cannot add documents to an existing index, so the index is rebuilt after each ingestion. Uploading a file whose name already exists creates a new document with new chunks; the service does not look up an existing document by filename or id, so re-uploads produce duplicates (see limitations).
- **Upload-only ingestion.** The service never reads caller-supplied filesystem paths, so it does not expose the server's files.
- **Explicit errors.** 415 for unsupported file types, 413 for oversized files or requests, 422 for invalid UTF-8, filenames or query parameters, and 404 for unknown documents.

## Ranking (BM25)

Instead of simple substring matching, DocSearch Lite ranks chunks using **BM25** (`rank-bm25`). It scores each chunk based on three ideas:

- **Term Frequency (TF) with saturation ($k_1$):** Chunks containing the query terms more often score higher, but with diminishing returns, so repeating a word 10 times does not outweigh a focused chunk that uses it 2–3 times.
- **Inverse Document Frequency (IDF):** Rare words across the corpus carry more weight than common words that appear in almost every chunk.
- **Length normalization ($b$):** Longer chunks naturally contain more words, so BM25 compares each chunk's length against the average chunk length (`avgdl`) to keep shorter, focused chunks competitive.

`rank-bm25` computes IDF as `ln((N − n + 0.5) / (n + 0.5))`, where N is the number of chunks and n the number of chunks containing the term. This is negative for a term that appears in more than half of the chunks, so the library replaces it with a small floor of 0.25 × the average IDF.

## Tokenization and language handling

English and Indonesian text go through the same tokenizer, `tokenize()`. The text is case-folded, then every run of non-alphanumeric characters (whitespace, punctuation, hyphens, apostrophes and underscores) is treated as a separator. Digits and Unicode letters are kept. Chunks and queries use the same function, so a query is matched the way the text was indexed. A side effect is that hyphenated words and contractions are split: `e-mail` becomes `e` and `mail`, and `don't` becomes `don` and `t`.

- **Stopwords are deliberately not removed.** BM25's IDF already gives low weight to words that appear in many chunks, and removing stopwords would need a curated list for each language.
- **No stemming.** I kept the tokenizer simple and free of extra dependencies. A stemmer would need separate rules for English and Indonesian and adds processing time at indexing and query time; I did not measure its effect on relevance. For example, Indonesian *baca*, *membaca* and *dibaca* are different terms.
- **No cross-language retrieval.** An English query only matches Indonesian text through shared tokens (for example names). It does not translate.

## Chunking

Chunk size and overlap are measured in characters. Defaults are 1,200 characters per chunk and 300 characters of overlap. Override them with `DOCSEARCH_CHUNK_SIZE` and `DOCSEARCH_CHUNK_OVERLAP`.

A quick measurement of the two English samples (`en_*.md`) found 4,246 source characters and 649 word matches: 6.54 characters per word, or about 183.4 words in 1,200 characters. The two Indonesian samples (`id_*.md`) had 4,277 characters and 577 word matches: 7.41 characters per word, or about 161.9 words in 1,200 characters. Counts use `re.findall(r"\b[\w'-]+\b", text)` on decoded source, including Markdown and frontmatter; the mixed-language sample is excluded. The same character limit therefore holds fewer words in Indonesian text.

Chunk ends prefer a paragraph break, then a sentence end, then a word boundary. If no space, newline or tab exists in the backward search window because a token spans the available space, the chunk is hard-cut at the size limit as a last resort. The next chunk's nominal overlap start moves forward until it is no longer between two alphanumeric characters; in ordinary prose this is the end of the current word, which avoids a mid-word start. An end cap prevents it from moving beyond the previous chunk's end.

Offsets are character offsets into the decoded UTF-8 text. Uploads and files read by `parse_docs` use `utf-8-sig`, so a BOM is removed before chunking; the indexed source text is the same text returned by `GET /documents/{id}`.

For each chunk, `header` starts as an empty string and is updated to each Markdown heading matched in that chunk, leaving the last matched heading as its value. That heading carries forward to later chunks until another heading matches.

**Why these defaults:**
- **Size (1,200 characters):** about 160–185 words across the Indonesian and English samples (one to two short paragraphs): enough context for a useful snippet without diluting BM25 scores.
- **Overlap (300 characters, 25%):** keeps continuity when an idea or keyword spans a chunk boundary without creating many duplicate hits.
- **Boundaries (paragraph, then sentence, then word):** preserves readable context and avoids splitting words, which would break exact lexical matching in BM25.

## Assumptions

- Input is UTF-8 (a BOM is accepted) in `.txt` or `.md` files.
- Upload limits are settings with defaults (see `.env.example`): 5 MiB (5,242,880 bytes) per file, 20 MiB per request and 10 files per request. The per-file limit keeps memory use bounded, since each upload is read into memory and the index is rebuilt in memory. The per-request limits are conservative defaults that I did not tune.
- The service runs as a single process with one SQLite file.
- The sample documents are fictional and the corpus is small.

## Known limitations

**Search and language**
- No stemming and no stopword handling beyond what BM25's IDF provides.
- No cross-language retrieval.

**Service**
- Uploading a file with an existing name creates a new document and new chunks. There is no update-in-place or lookup by filename, id or content hash, so re-uploads produce duplicates in search results.
- The BM25 index is in memory, built for a single process, and has no locking; concurrent writers are not supported.
- Ingestion is upload-only; there is no folder-path ingestion or incremental re-indexing.
- Validation errors have two shapes: FastAPI's default 422 body for a missing or empty `q`, and a plain message for a query that is only whitespace.

**Chunking**
- Sentence boundaries use a regular expression and can misfire on abbreviations such as `dll.` or `e.g.`.
- Size is measured in characters, not words or tokens. In the included samples, 1,200 characters corresponded to about 183.4 English and 161.9 Indonesian word matches.
- A token longer than the available window can still be cut mid-word when no space, newline or tab boundary is available.
- Frontmatter is parsed for metadata but not removed from the document text; it remains in chunks and the search index.
- Chunk `header` detection is not aware of fenced code, even though title fallback detection ignores headings inside triple-backtick fences.

## What I would do next

1. Add a small labelled query set and report precision@k / MRR, so ranking changes can be measured.
2. Add a Dockerfile and `docker compose` so the service runs with one command without a local Python or `uv` install, then publish the image to Docker Hub from GitHub Actions.
3. Update documents in place: detect re-uploads by filename or content hash and re-index only the changed document.
4. Compare stopword removal and stemming (English and Indonesian) against the current baseline using the labelled query set.
5. Strip frontmatter from the indexed text and make the header scan aware of fenced code.
6. Accept `.docx` and `.pdf` through text extraction (for example Docling, with OCR for scans) and add folder-path ingestion restricted to a configured directory.
7. Add an optional, off-by-default `/ask` endpoint that sends top chunks to a self-hosted model.

## Verification and project documents

- [EVIDENCE.md](./EVIDENCE.md): test and lint output, example requests and responses for every endpoint, and how to reproduce them.
- [AI_USAGE.md](./AI_USAGE.md): which AI tools I used, for what, and how I checked their output.
- CI runs Ruff and pytest on every push.

## Time spent

About 10 hours of active work over two days, roughly two and a half times the suggested limit. A first AI-assisted working version took about 30 minutes; I spent the remaining time reviewing, testing and simplifying the generated code until I understood every module.