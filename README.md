# Enterprise Context Graph — Graph Traversal Foundation

A tested Python API for validating entity relationships and exploring bounded graph neighborhoods.

## Implemented

- Validate directed relationship records with source, target, and relation.
- Build an in-memory adjacency graph from supplied relationships.
- Traverse reachable nodes with bounded breadth-first search.
- Filter traversal by relationship type and return hop distances and induced edges.
- Expose traversal controls through FastAPI and validate hop limits.

This is a graph traversal foundation, not a complete GraphRAG application. Neo4j, Cypher persistence, entity extraction, document ingestion, embeddings, LangChain, LangGraph, and LLM answer synthesis are not implemented.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
```

## Run the API

```bash
uvicorn enterprise_context_graph_graphrag.api:app --reload
```

Open http://127.0.0.1:8000/docs. POST /analyze accepts relationship records, optional start node, max_hops, and relation_filter.

## Limitations

The graph is rebuilt in memory per request; there is no persistence, identity resolution, tenant isolation, or document provenance. Example records are synthetic. Use a graph database and access-control layer before treating this as an enterprise knowledge graph.

## License

MIT