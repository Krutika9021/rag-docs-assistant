"""FastAPI service exposing the RAG pipeline."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .rag import RAGPipeline

DOCS_DIR = os.getenv("DOCS_DIR", "data/docs")
INDEX_DIR = os.getenv("INDEX_DIR", "index")

pipeline = RAGPipeline(index_dir=INDEX_DIR)


class AskRequest(BaseModel):
    question: str = Field(min_length=3)
    k: int = Field(default=3, ge=1, le=10)


class IngestTextRequest(BaseModel):
    source: str = Field(min_length=1)
    text: str = Field(min_length=1)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not pipeline.load():
        pipeline.add_directory(DOCS_DIR)
        pipeline.build_index()
        pipeline.save()
    yield


app = FastAPI(title="RAG Docs Assistant", version="1.0.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "chunks": len(pipeline.chunks),
        "embedder": pipeline.embedder.name,
        "llm": pipeline.llm.name,
    }


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    return pipeline.ask(req.question, req.k)


@app.post("/ingest/text")
def ingest_text(req: IngestTextRequest) -> dict:
    added = pipeline.add_document(req.source, req.text)
    pipeline.build_index()
    pipeline.save()
    return {"source": req.source, "chunks_added": added, "total_chunks": len(pipeline.chunks)}


@app.post("/reindex")
def reindex() -> dict:
    pipeline.chunks = []
    count = pipeline.add_directory(DOCS_DIR)
    if count == 0:
        raise HTTPException(status_code=404, detail=f"No .md/.txt files in {DOCS_DIR}")
    pipeline.build_index()
    pipeline.save()
    return {"chunks": count}
