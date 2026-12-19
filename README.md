# DocSearch Lite

An offline FastAPI service that ingests UTF-8 text or Markdown files, stores documents and chunks in SQLite, and searches them with BM25.

## Run locally

Python 3.13 or newer and `uv` are required. Install the locked dependencies and start the service:

```powershell
uv sync
uv run uvicorn main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at `/docs`.

Run the test suite:

```powershell
uv run pytest
```

Note: Make sure to enable virtual environment activation in your shell before running the above commands.

## Configuration

Settings have defaults, so a `.env` file is optional. To override them locally, copy `.env.example` to `.env` and edit the values.

## Ranking (BM25)

Instead of simple substring matching, DocSearch Lite ranks chunks using **BM25** (`rank-bm25`). It scores each chunk based on three ideas:

- **Term Frequency (TF) with saturation ($k_1$):** Chunks containing the query terms more often score higher, but with diminishing returns so repeating a word 10 times does not outweigh a focused chunk that uses it 2–3 times.
- **Inverse Document Frequency (IDF):** Rare words across the corpus carry more weight than common words that appear in almost every chunk.
- **Length normalization ($b$):** Longer chunks naturally contain more words, so BM25 compares each chunk's length against the average chunk length (`avgdl`) to keep shorter, focused chunks competitive.

## Chunking

Chunk size and overlap are measured in characters. Defaults are 1,200 characters per chunk and 300 characters of overlap. Override them with `DOCSEARCH_CHUNK_SIZE` and `DOCSEARCH_CHUNK_OVERLAP`.

A quick measurement of the two English samples (`en_*.md`) found 4,246 source characters and 649 word matches: 6.54 characters per word, or about 183.4 words in 1,200 characters. The two Indonesian samples (`id_*.md`) had 4,277 characters and 577 word matches: 7.41 characters per word, or about 161.9 words in 1,200 characters. Counts use `re.findall(r"\b[\w'-]+\b", text)` on decoded source, including Markdown and frontmatter; the mixed-language sample is excluded. Thus the same character limit holds fewer words in the Indonesian samples.

Chunk ends prefer a paragraph break, then a sentence end, then a word boundary. If no space, newline, or tab exists in the backward search window because a token spans the available space, the chunk is hard-cut at the size limit as a last resort. The next chunk's nominal overlap start moves forward until it is no longer between two alphanumeric characters; in ordinary prose this is the end of the current word, avoiding a mid-word start. An end cap prevents it from moving beyond the previous chunk's end.

Offsets are character offsets into the decoded UTF-8-with-optional-BOM text. Uploads and files read by `parse_docs` use `utf-8-sig`, so a BOM is removed before chunking; the indexed source text is the same text returned by `GET /documents/{id}`.

For each chunk, `header` starts as an empty string and is updated to each Markdown heading matched in that chunk, leaving the last matched heading as its value. That heading carries forward to later chunks until another heading matches. The chunk header scan does not skip fenced code blocks.

**Why these defaults:**
- **Size (1,200 characters):** Holds roughly 160–185 words across the Indonesian and English samples (about 1–2 short paragraphs)—enough context for a useful snippet without diluting BM25 scores.
- **Overlap (300 characters / 25%):** Keeps continuity when an idea or keyword spans across chunk boundaries without creating excessive duplicate hits.
- **Boundaries (paragraph → sentence → word):** Preserves readable context and avoids splitting words mid-token, which would break exact lexical matching in BM25.

## Known limitations (chunking)

- Sentence boundaries use a regular expression and can misfire on abbreviations such as `dll.` or `e.g.`.
- Size is measured in characters, not words or tokens. In the included samples, 1,200 characters corresponded to about 183.4 English word matches and 161.9 Indonesian word matches.
- A token longer than the available window can still be cut mid-word when no space, newline, or tab boundary is available.
- Frontmatter is parsed for metadata but is not removed from the document text; it remains in chunks and the search index.
- Chunk `header` detection is not aware of fenced code, even though title fallback detection ignores headings inside triple-backtick fences.

## What's next

- Accept `.docx` and `.pdf` uploads by extracting text with `python-docx`, `PyMuPDF`, or document intelligence libraries such as `Docling` (including OCR for scanned documents).
- Add search evaluation (e.g., Recall@k / MRR) and basic access control.
- Add an endpoint for local LLM-based Q&A (RAG) over indexed chunks using `llama.cpp` or `vllm`.
- Add a lightweight dashboard to monitor ingestion, chunking, and search performance.

## Note

Total work time was approximately 5–8 hours, including design, implementation, testing, and research. Initial AI-assisted scaffolding was completed in ~30 minutes; I spent the remaining time reviewing, testing, and simplifying the generated code to align with my design decisions and ensure I fully understood every module.
