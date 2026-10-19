"""RAG pipeline: ingest -> chunk -> embed -> store -> retrieve -> generate."""
from __future__ import annotations

import re
from pathlib import Path

import joblib

from .chunking import chunk_text
from .embeddings import get_embedder
from .llm import get_llm
from .vectorstore import VectorStore

NOT_FOUND = "I don't know based on the provided documents."


class RAGPipeline:
    def __init__(
        self,
        index_dir: str | Path = "index",
        embedder=None,
        llm=None,
        chunk_size: int = 120,
        overlap: int = 20,
        min_score: float = 0.05,
    ) -> None:
        self.index_dir = Path(index_dir)
        self.embedder = embedder or get_embedder()
        self.llm = llm or get_llm()
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_score = min_score
        self.chunks: list[dict] = []
        self.store = VectorStore()

    # ---- ingestion -------------------------------------------------------
    def add_document(self, source: str, text: str) -> int:
        """Chunk a document and queue it. Call ``build_index`` afterwards."""
        # Turn markdown headings into plain sentences ("# Title" -> "Title.")
        text = re.sub(r"^#+\s*(.+)$", r"\1.", text, flags=re.MULTILINE)
        pieces = chunk_text(text, self.chunk_size, self.overlap)
        for i, piece in enumerate(pieces):
            self.chunks.append({"source": source, "chunk_id": i, "text": piece})
        return len(pieces)

    def add_directory(self, directory: str | Path) -> int:
        total = 0
        for path in sorted(Path(directory).glob("**/*")):
            if path.suffix.lower() in {".md", ".txt"} and path.is_file():
                total += self.add_document(
                    path.name, path.read_text(encoding="utf-8")
                )
        return total

    def build_index(self) -> int:
        """(Re)embed every queued chunk and rebuild the vector store.

        TF-IDF has to be re-fitted on the whole corpus, so the index is
        rebuilt from scratch each time. Fine for small document sets.
        """
        texts = [c["text"] for c in self.chunks]
        self.store = VectorStore()
        if not texts:
            return 0
        self.embedder.fit(texts)
        self.store.add(self.embedder.embed(texts), list(self.chunks))
        return len(texts)

    # ---- querying --------------------------------------------------------
    def retrieve(self, question: str, k: int = 3) -> list[dict]:
        if not len(self.store):
            return []
        qvec = self.embedder.embed([question])[0]
        results = self.store.search(qvec, k)
        return [
            {**meta, "score": round(score, 4)}
            for score, meta in results
            if score >= self.min_score
        ]

    def ask(self, question: str, k: int = 3) -> dict:
        contexts = self.retrieve(question, k)
        if not contexts:
            return {"answer": NOT_FOUND, "sources": []}
        answer = self.llm.generate(question, contexts)
        return {
            "answer": answer,
            "sources": [
                {
                    "source": c["source"],
                    "chunk_id": c["chunk_id"],
                    "score": c["score"],
                }
                for c in contexts
            ],
        }

    # ---- persistence -----------------------------------------------------
    def save(self) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.store.save(self.index_dir)
        joblib.dump(
            {"embedder": self.embedder, "chunks": self.chunks},
            self.index_dir / "pipeline.joblib",
        )

    def load(self) -> bool:
        path = self.index_dir / "pipeline.joblib"
        if not path.exists():
            return False
        state = joblib.load(path)
        self.embedder = state["embedder"]
        self.chunks = state["chunks"]
        self.store = VectorStore.load(self.index_dir)
        return True
