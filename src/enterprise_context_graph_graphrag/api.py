"""HTTP interface for in-memory graph analysis and Neo4j-backed GraphRAG."""
import os
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import core
from .neo4j_store import Neo4jGraphStore
from .graph import build_context_graph

app = FastAPI(
    title="Enterprise Context Graph & GraphRAG Platform",
    version="1.2.0",
    description="In-memory traversal plus optional Neo4j persistence and LangGraph/Azure OpenAI synthesis.",
)


class AnalyzeRequest(BaseModel):
    records: list[dict[str, Any]]
    start: str | None = None
    max_hops: int = Field(default=2, ge=0, le=10)
    relation_filter: str | None = None


class GraphIngestRequest(BaseModel):
    records: list[dict[str, Any]]


class ExploreRequest(BaseModel):
    start_entity: str = Field(min_length=1)
    max_hops: int = Field(default=2, ge=0, le=10)
    relation_filter: str | None = None


class AskRequest(ExploreRequest):
    question: str = Field(min_length=1)


@lru_cache(maxsize=1)
def _graph_store() -> Neo4jGraphStore:
    return Neo4jGraphStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "enterprise_context_graph_graphrag"}


@app.post("/analyze")
def analyze(payload: AnalyzeRequest) -> dict[str, Any]:
    errors = core.validate_records(payload.records)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    try:
        result = core.analyze(payload.records, start=payload.start, max_hops=payload.max_hops,
                              relation_filter=payload.relation_filter)
        return {"result": result}
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/graph/ingest")
def ingest_graph(payload: GraphIngestRequest) -> dict[str, Any]:
    errors = core.validate_records(payload.records)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    try:
        count = _graph_store().ingest(payload.records)
        return {"ingested_relationships": count, "backend": "neo4j"}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/graph/explore")
def explore(payload: ExploreRequest) -> dict[str, Any]:
    try:
        return {"result": _graph_store().neighborhood(
            payload.start_entity, payload.max_hops, payload.relation_filter
        )}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/graph/answer")
def answer(payload: AskRequest) -> dict[str, Any]:
    try:
        graph = build_context_graph(_graph_store())
        result = graph.invoke({
            "question": payload.question,
            "start_entity": payload.start_entity,
            "max_hops": payload.max_hops,
            "relation_filter": payload.relation_filter,
        })
        return {"answer": result.get("answer", ""), "graph_context": result.get("graph_context", {})}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
