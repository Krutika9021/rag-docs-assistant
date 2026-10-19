from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.chunking import chunk_text
from app.embeddings import TfidfEmbedder
from app.llm import ExtractiveLLM
from app.rag import NOT_FOUND, RAGPipeline
from app.vectorstore import VectorStore

DOCS = Path(__file__).resolve().parent.parent / "data" / "docs"


@pytest.fixture()
def pipeline(tmp_path):
    p = RAGPipeline(index_dir=tmp_path / "idx", embedder=TfidfEmbedder(), llm=ExtractiveLLM())
    p.add_directory(DOCS)
    p.build_index()
    return p


# ---- chunking -------------------------------------------------------------
def test_chunk_text_overlap_and_coverage():
    text = " ".join(f"w{i}" for i in range(100))
    chunks = chunk_text(text, chunk_size=40, overlap=10)
    assert len(chunks) == 3
    assert chunks[0].split()[-10:] == chunks[1].split()[:10]
    assert chunks[-1].endswith("w99")


def test_chunk_text_empty_and_invalid():
    assert chunk_text("   ") == []
    with pytest.raises(ValueError):
        chunk_text("a b c", chunk_size=5, overlap=5)


# ---- vector store ---------------------------------------------------------
def test_vectorstore_search_and_roundtrip(tmp_path):
    import numpy as np

    store = VectorStore()
    store.add(np.array([[1, 0], [0, 1]], dtype="float32"), [{"id": "a"}, {"id": "b"}])
    top = store.search(np.array([0.9, 0.1], dtype="float32"), k=1)
    assert top[0][1]["id"] == "a"

    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path)
    assert len(loaded) == 2
    assert loaded.search(np.array([0, 1], dtype="float32"), k=1)[0][1]["id"] == "b"


# ---- retrieval quality ----------------------------------------------------
@pytest.mark.parametrize(
    "question, expected_source",
    [
        ("How do I roll back a Kubernetes deployment?", "kubernetes.md"),
        ("What is a multi-stage Docker build?", "docker.md"),
        ("Where is a Jenkins pipeline defined?", "jenkins-cicd.md"),
        ("What does Prometheus do and what is PromQL?", "monitoring.md"),
    ],
)
def test_retrieves_correct_source(pipeline, question, expected_source):
    result = pipeline.ask(question, k=3)
    assert result["sources"], "expected at least one source"
    assert result["sources"][0]["source"] == expected_source


def test_answer_contains_relevant_fact(pipeline):
    result = pipeline.ask("How do I roll back a Kubernetes deployment?")
    assert "kubectl rollout undo" in result["answer"]


def test_unrelated_question_returns_not_found(pipeline):
    result = pipeline.ask("What is the capital of France?")
    assert result["answer"] == NOT_FOUND
    assert result["sources"] == []


def test_save_and_load_keeps_answers(pipeline, tmp_path):
    pipeline.save()
    fresh = RAGPipeline(index_dir=pipeline.index_dir, llm=ExtractiveLLM())
    assert fresh.load() is True
    result = fresh.ask("How do I roll back a Kubernetes deployment?")
    assert result["sources"][0]["source"] == "kubernetes.md"


# ---- API ------------------------------------------------------------------
@pytest.fixture()
def client(tmp_path, monkeypatch):
    import app.main as main

    monkeypatch.setattr(
        main,
        "pipeline",
        RAGPipeline(index_dir=tmp_path / "idx", embedder=TfidfEmbedder(), llm=ExtractiveLLM()),
    )
    monkeypatch.setattr(main, "DOCS_DIR", str(DOCS))
    with TestClient(main.app) as c:
        yield c


def test_api_health_and_ask(client):
    health = client.get("/health").json()
    assert health["status"] == "ok" and health["chunks"] > 0

    res = client.post("/ask", json={"question": "How do I check why a Pod is crashing?"})
    assert res.status_code == 200
    assert res.json()["sources"][0]["source"] == "kubernetes.md"


def test_api_ingest_text_then_ask(client):
    res = client.post(
        "/ingest/text",
        json={
            "source": "helm.md",
            "text": "Helm is the package manager for Kubernetes. A Helm chart bundles "
            "all the manifests an application needs and helm install deploys a chart.",
        },
    )
    assert res.status_code == 200
    answer = client.post("/ask", json={"question": "What is a Helm chart?"}).json()
    assert answer["sources"][0]["source"] == "helm.md"


def test_api_validates_input(client):
    assert client.post("/ask", json={"question": "hi"}).status_code == 422
