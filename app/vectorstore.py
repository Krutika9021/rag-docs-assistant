"""A tiny in-memory vector store with cosine-similarity search."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


class VectorStore:
    def __init__(self) -> None:
        self.vectors: np.ndarray | None = None
        self.metadatas: list[dict] = []

    def __len__(self) -> int:
        return len(self.metadatas)

    def add(self, vectors: np.ndarray, metadatas: list[dict]) -> None:
        if len(vectors) != len(metadatas):
            raise ValueError("vectors and metadatas must have the same length")
        if len(metadatas) == 0:
            return
        self.vectors = (
            vectors if self.vectors is None else np.vstack([self.vectors, vectors])
        )
        self.metadatas.extend(metadatas)

    def search(self, query_vec: np.ndarray, k: int = 3) -> list[tuple[float, dict]]:
        """Return the top-k (score, metadata) pairs. Vectors are L2-normalised,
        so the dot product equals cosine similarity."""
        if self.vectors is None or not len(self.metadatas):
            return []
        scores = self.vectors @ np.asarray(query_vec, dtype=np.float32).ravel()
        top = np.argsort(scores)[::-1][:k]
        return [(float(scores[i]), self.metadatas[i]) for i in top]

    def save(self, directory: str | Path) -> None:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        if self.vectors is not None:
            np.save(directory / "vectors.npy", self.vectors)
        (directory / "metadata.json").write_text(
            json.dumps(self.metadatas, indent=2), encoding="utf-8"
        )

    @classmethod
    def load(cls, directory: str | Path) -> "VectorStore":
        directory = Path(directory)
        store = cls()
        meta_path = directory / "metadata.json"
        vec_path = directory / "vectors.npy"
        if meta_path.exists() and vec_path.exists():
            store.metadatas = json.loads(meta_path.read_text(encoding="utf-8"))
            store.vectors = np.load(vec_path)
        return store
