"""Text embedders.

Default is TF-IDF (no downloads, no API key, works offline). Set
``EMBEDDER=st`` to use a real semantic model from sentence-transformers.
"""
from __future__ import annotations

import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


class TfidfEmbedder:
    """Keyword-weighted vectors. Needs ``fit`` on the corpus before use."""

    name = "tfidf"

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2), sublinear_tf=True, stop_words="english"
        )
        self.fitted = False

    def fit(self, texts: list[str]) -> None:
        self.vectorizer.fit(texts)
        self.fitted = True

    def embed(self, texts: list[str]) -> np.ndarray:
        if not self.fitted:
            raise RuntimeError("TfidfEmbedder must be fitted before embedding")
        # TfidfVectorizer output rows are already L2-normalised.
        return self.vectorizer.transform(texts).toarray().astype(np.float32)


class SentenceTransformerEmbedder:
    """Semantic embeddings (downloads the model on first use)."""

    name = "st"

    def __init__(self, model_name: str | None = None) -> None:
        from sentence_transformers import SentenceTransformer  # lazy import

        self.model = SentenceTransformer(
            model_name or os.getenv("ST_MODEL", "all-MiniLM-L6-v2")
        )

    def fit(self, texts: list[str]) -> None:  # nothing to fit
        return None

    def embed(self, texts: list[str]) -> np.ndarray:
        vecs = self.model.encode(texts, normalize_embeddings=True)
        return np.asarray(vecs, dtype=np.float32)


def get_embedder(name: str | None = None):
    name = (name or os.getenv("EMBEDDER", "tfidf")).lower()
    if name == "st":
        return SentenceTransformerEmbedder()
    return TfidfEmbedder()
