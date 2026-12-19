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

Tested locally against the running API (`data/evidence_api.sqlite3`) using the 5 sample files in `sample_md/`.

### `GET /health`

```bash
curl -s http://127.0.0.1:8000/health
```

```json
{"status":"healthy","documents_indexed":5,"chunks_indexed":13,"ranker":"bm25"}
```

### `POST /ingest`

```bash
curl -X POST http://127.0.0.1:8000/ingest \
  -F "files=@sample_md/en_remote_work.md" \
  -F "files=@sample_md/en_renewable_energy.md" \
  -F "files=@sample_md/id_energi_terbarukan.md" \
  -F "files=@sample_md/id_transportasi_umum.md" \
  -F "files=@sample_md/mixed_coffee_app_meeting.md"
```

```json
{"documents_indexed":5,"chunks_indexed":13,"document_ids":[1,2,3,4,5]}
```

```bash
curl -X POST http://127.0.0.1:8000/ingest -F "files=@over_limit.txt"
```

```json
{"detail":"over_limit.txt exceeds the 5242880 byte limit"}
```

### `GET /search`

```bash
curl -s "http://127.0.0.1:8000/search?q=renewable%20energy%20solar&k=2"
```

```json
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
      "total_size_bytes": 2170,
      "year": null,
      "author": null,
      "chunk_index": 0,
      "header": "Renewable Energy: An Overview",
      "snippet": "# Renewable Energy: An Overview\n\nRenewable energy comes from natural sources that replenish themselves over time, such as sunlight, wind, flowing water, and heat from the earth. Unlike coal, oil, and natural gas, these sources do not run ou...",
      "score": 4.825160209063443,
      "start_offset": 0,
      "end_offset": 1008
    },
    {
      "chunk_id": 6,
      "document_id": 2,
      "filename": "en_renewable_energy.md",
      "title": "Renewable Energy: An Overview",
      "total_size_bytes": 2170,
      "year": null,
      "author": null,
      "chunk_index": 2,
      "header": "Renewable Energy: An Overview",
      "snippet": "...ght, which gives them an advantage over solar and wind.\n\nThe main challenge for renewables is intermittency. The sun sets and the wind can drop, so grids need storage systems such as large batteries or pumped hydro, plus flexible demand tha...",
      "score": 3.8837726278107807,
      "start_offset": 1305,
      "end_offset": 2170
    }
  ]
}
```

```bash
curl -s "http://127.0.0.1:8000/search?q=galaksi%20bimasaksi&k=2"
```

```json
{
  "query": "galaksi bimasaksi",
  "k": 2,
  "ranker": "bm25",
  "results": []
}
```

### `GET /documents/{document_id}`

```bash
curl -s http://127.0.0.1:8000/documents/1
```

Excerpt (`full_text` trimmed):

```json
{
  "id": 1,
  "filename": "en_remote_work.md",
  "title": "Remote Work: Benefits and Challenges",
  "total_size_bytes": 2076,
  "year": null,
  "author": null,
  "created_at": "2026-12-18T13:29:39.628Z",
  "full_text": "# Remote Work: Benefits and Challenges\n\nRemote work means doing a job from a place other than a central office, usually from home or a shared workspace. It became common during the pandemic, and many companies have kept flexible arrangements because the results were better than expected.\n\n..."
}
```

```bash
curl -s http://127.0.0.1:8000/documents/6
```

```json
{"detail":"Document not found"}
```