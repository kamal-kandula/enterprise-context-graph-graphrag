"""HTTP interface for bounded entity-relationship graph exploration."""
from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from . import core

app = FastAPI(title="Enterprise Context Graph & GraphRAG Platform", version="1.1.0",
              description="Validated, bounded graph traversal over supplied entity relationships.")

class AnalyzeRequest(BaseModel):
    records: list[dict[str, Any]]
    start: str | None = None
    max_hops: int = Field(default=2, ge=0, le=10)
    relation_filter: str | None = None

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
