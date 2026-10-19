# RAG Docs Assistant

A small Retrieval-Augmented Generation (RAG) service. It indexes your own
documents (`.md` / `.txt`), finds the passages most relevant to a question, and
answers using **only** those passages, citing the sources.

It runs fully offline by default (no API key). Set an Anthropic key to get
Claude-written answers, or switch to semantic embeddings for better retrieval.

## How it works

```
documents ─► chunk (120 words, 20 overlap) ─► embed ─► vector store (cosine)
                                                              │
question ─► embed ─► top-k chunks ─► prompt ─► LLM ─► answer + sources
```

| Module | Role |
|---|---|
| `app/chunking.py` | Overlapping word-based chunks |
| `app/embeddings.py` | TF-IDF (default, offline) or sentence-transformers (`EMBEDDER=st`) |
| `app/vectorstore.py` | NumPy cosine-similarity store, saved to disk |
| `app/llm.py` | Claude (if `ANTHROPIC_API_KEY` set) or an extractive offline fallback |
| `app/rag.py` | Pipeline: ingest, retrieve, generate, persist |
| `app/main.py` | FastAPI endpoints |

If no chunk scores above a threshold, the service answers *"I don't know based
on the provided documents"* instead of guessing.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                                   # 13 tests
uvicorn app.main:app --reload               # http://localhost:8000/docs
```

Ask a question:

```bash
curl -s -X POST localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question": "How do I roll back a Kubernetes deployment?"}'
```

Add a document at runtime:

```bash
curl -s -X POST localhost:8000/ingest/text -H 'content-type: application/json' \
  -d '{"source": "helm.md", "text": "Helm is the package manager for Kubernetes ..."}'
```

Endpoints: `GET /health`, `POST /ask`, `POST /ingest/text`, `POST /reindex`.
Put your own `.md` / `.txt` files in `data/docs/` and call `/reindex`.

## Options

| Setting | Effect |
|---|---|
| `ANTHROPIC_API_KEY` + `pip install anthropic` | Answers written by Claude (`ANTHROPIC_MODEL` to change model) |
| `EMBEDDER=st` + `pip install sentence-transformers` | Semantic embeddings (understands meaning, not just keywords) |
| `DOCS_DIR`, `INDEX_DIR` | Where documents are read from and the index is stored |

## Docker

```bash
docker build -t rag-docs-assistant .
docker run -p 8000:8000 rag-docs-assistant
```

GitHub Actions (`.github/workflows/ci.yml`) runs the tests and builds the image
on every push.

## Known limitations

* **TF-IDF matches keywords, not meaning.** "Why does a container keep
  restarting?" can miss text that says "CrashLoopBackOff". Use `EMBEDDER=st`
  for semantic matching.
* The offline fallback picks relevant sentences; it does not write new text.
  Set `ANTHROPIC_API_KEY` for fluent answers.
* The index is rebuilt from scratch on every ingest and the vector store is a
  plain NumPy array. This suits thousands of chunks, not millions. For larger
  corpora, swap in FAISS, pgvector, or Chroma behind `VectorStore`.
* No authentication or rate limiting on the API.

## Ideas to extend

* Swap the store for pgvector or Chroma
* Add PDF ingestion and a re-ranking step
* Evaluate retrieval with a small question set (recall@k)
* Add a streaming `/ask` endpoint and a simple web UI
