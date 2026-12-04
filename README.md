# Enterprise Context Graph & GraphRAG Platform

A graph-backed context retrieval service that ingests typed entity relationships into Neo4j, explores bounded multi-hop neighborhoods with parameterized Cypher, and uses LangGraph with Azure OpenAI to synthesize answers from retrieved graph facts.

## Implemented

- Validates relationship records and rejects empty or duplicate edges.
- Keeps an in-memory bounded breadth-first traversal for deterministic offline tests.
- Persists entities and typed relationships in **Neo4j** using parameterized Cypher and MERGE semantics.
- Supports bounded neighborhood exploration (0–10 hops) and optional relationship-type filtering.
- Exposes graph ingestion and exploration through FastAPI.
- Uses **LangGraph** to orchestrate graph retrieval and answer synthesis through **Azure OpenAI**.
- Includes a **Databricks / PySpark** ETL job that reads relationship rows from **Delta Lake**, deduplicates and validates them, and writes them to Neo4j in batches.

## Stack

Python, FastAPI, PySpark, Databricks, Delta Lake, Neo4j, Cypher, LangChain, LangGraph, Azure OpenAI.

The in-memory mode is the default for offline tests. Neo4j and Azure OpenAI are enabled through optional dependencies and environment configuration. This repository does not claim an already deployed Databricks workspace or Neo4j service.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,graph,agentic]"
```

Configure Neo4j:

```bash
export NEO4J_URI="neo4j+s://<instance>.databases.neo4j.io"
export NEO4J_USERNAME="neo4j"
export NEO4J_PASSWORD="..."
```

Configure Azure OpenAI for answer synthesis:

```bash
export AZURE_OPENAI_ENDPOINT="https://<resource>.openai.azure.com/"
export AZURE_OPENAI_DEPLOYMENT="<chat-deployment>"
export AZURE_OPENAI_API_KEY="..."
export AZURE_OPENAI_API_VERSION="2024-10-21"
```

## Run

```bash
uvicorn enterprise_context_graph_graphrag.api:app --reload
```

Open http://127.0.0.1:8000/docs.

### Ingest relationships

POST /graph/ingest

```json
{
  "records": [
    {"source":"Order-101","target":"Customer-7","relation":"placed_by"},
    {"source":"Customer-7","target":"Account-3","relation":"belongs_to"}
  ]
}
```

### Explore a neighborhood

POST /graph/explore

```json
{"start_entity":"Order-101","max_hops":2,"relation_filter":null}
```

### Ask a graph-grounded question

POST /graph/answer

```json
{
  "start_entity":"Order-101",
  "max_hops":2,
  "question":"Which account is associated with this order?"
}
```

The graph workflow first retrieves bounded Neo4j context and then asks Azure OpenAI to answer only from those facts. It distinguishes missing evidence rather than assuming relationships. Review the returned graph context and answer before using the result.

## Databricks Delta-to-Neo4j ETL

Install the Databricks extra on a compatible cluster. Set RELATIONSHIP_DELTA_PATH, NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD, then run databricks/delta_to_neo4j.py as a Python task. The input Delta table must contain source, target, and relation columns. The job deduplicates and writes relationship batches using Neo4j MERGE.

## Tests

```bash
pytest -q
python -m compileall -q src tests databricks
```

The default tests use the in-memory graph and do not require Neo4j, Databricks, or an LLM endpoint.

## Limitations and responsible use

- The current graph schema is a simple Entity node and RELATED relationship with a relation property; domain-specific node labels and relationship types can be added through a reviewed schema migration.
- There is no automated entity resolution, document ingestion, graph embedding, or tenant-level authorization.
- The LangGraph workflow uses an explicitly supplied start entity; it does not autonomously resolve arbitrary entity mentions.
- The example relationship records are synthetic.
- Secure Neo4j credentials and Azure OpenAI secrets through a secret manager; do not commit credentials.

## License

MIT
