# RAG Docs Assistant

A retrieval-augmented generation (RAG) service that answers questions **only**
from your own documents, citing the exact passages it used. It runs fully
offline by default (no API key, no model download) — Claude-written answers
and semantic embeddings are opt-in.

## Architecture

```mermaid
flowchart TD
    subgraph "Ingestion and indexing"
        DOCS["data/docs .md / .txt files<br/>POST /ingest/text payload"]
        CHUNK["chunking.py<br/>120-word chunks, 20-word overlap"]
        EMB["embeddings.py<br/>TF-IDF default, offline<br/>sentence-transformers via EMBEDDER=st"]
        STORE[("vectorstore.py<br/>NumPy float32 matrix, cosine similarity<br/>persisted to index/")]
    end

    subgraph "Query"
        Q["POST /ask (question, k)"]
        QEMB["embed question"]
        RET["retrieve top-k chunks (score >= 0.05)"]
        DEC{"ANTHROPIC_API_KEY set<br/>and anthropic installed?"}
        CLAUDE["Claude answer via anthropic SDK"]
        FALLBACK["ExtractiveLLM offline fallback<br/>best matching sentences"]
        OUT["answer + cited sources<br/>(source, chunk_id, score)"]
    end

    subgraph "Packaging and CI"
        CI["GitHub Actions: pytest -q, then docker build"]
        IMG["Docker image<br/>python:3.12-slim, non-root, /health healthcheck"]
    end

    DOCS --> CHUNK
    CHUNK --> EMB
    EMB --> STORE
    Q --> QEMB
    QEMB --> RET
    STORE --> RET
    RET --> DEC
    DEC -->|"yes"| CLAUDE
    DEC -->|"no - offline mode"| FALLBACK
    CLAUDE --> OUT
    FALLBACK --> OUT
    CI -->|"runs on push to main and PRs"| IMG
```

- **Ingestion:** `.md` / `.txt` files are chunked (120 words, 20-word overlap),
  embedded (TF-IDF by default; `EMBEDDER=st` for semantic embeddings), and
  stored in a NumPy matrix persisted to `index/`.
- **Query:** the question is embedded, top-k chunks are ranked by cosine
  similarity, and only chunks scoring `>= 0.05` are used — otherwise the
  service answers *"I don't know based on the provided documents."*
- **Answers:** Claude when `ANTHROPIC_API_KEY` is set and `anthropic` installed,
  otherwise a dependency-free extractive fallback; every answer includes its
  cited sources.

## Key engineering highlights

- **Cited answers** — each `/ask` response returns the source file, chunk id,
  and relevance score for every passage used, so answers are auditable.
- **Offline fallback** — TF-IDF embeddings plus an extractive fallback need no
  API key and no model download; Claude and semantic embeddings are opt-in.
- **13 pytest tests** in `tests/test_rag.py` covering chunking, vector-store
  round-trips, retrieval quality, index persistence, and the FastAPI endpoints.
- **CI** — GitHub Actions runs `pytest -q` and then `docker build` on every push
  to `main` and every pull request.
- **Containerised** — non-root user, `/health` healthcheck, index built from
  `data/docs/` on first boot.

## API endpoints

| Method | Path | Body | Returns |
|---|---|---|---|
| `GET` | `/health` | — | status, chunk count, embedder and LLM in use |
| `POST` | `/ask` | `{"question": "...", "k": 3}` | `answer` + cited `sources` |
| `POST` | `/ingest/text` | `{"source": "helm.md", "text": "..."}` | chunks added, total chunk count |
| `POST` | `/reindex` | — | rebuilds the index from `DOCS_DIR` |

Interactive docs: `http://localhost:8000/docs`.

## How to run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                              # 13 tests
uvicorn app.main:app --reload          # http://localhost:8000/docs
```

With Docker:

```bash
docker build -t rag-docs-assistant .
docker run -p 8000:8000 rag-docs-assistant
```

Ask a question:

```bash
curl -s -X POST localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question": "How do I roll back a Kubernetes deployment?"}'
```

## Configuration

| Variable | Effect |
|---|---|
| `ANTHROPIC_API_KEY` + `pip install anthropic` | Claude-written answers (`ANTHROPIC_MODEL` to change model) |
| `EMBEDDER=st` + `pip install sentence-transformers` | Semantic embeddings instead of TF-IDF |
| `DOCS_DIR`, `INDEX_DIR` | Where documents are read from and the index is stored |

## Tech stack

Python 3.12, FastAPI + Pydantic, Uvicorn, scikit-learn (TF-IDF), NumPy
(vector store), joblib (index persistence). Optional: `anthropic`,
`sentence-transformers`. Dev: pytest, httpx.
