"""Neo4j persistence and bounded Cypher retrieval for the context graph."""
from __future__ import annotations

import os
from typing import Any, Sequence

from .core import validate_records


class Neo4jGraphStore:
    def __init__(self, uri: str | None = None, username: str | None = None, password: str | None = None, driver=None):
        if driver is None:
            try:
                from neo4j import GraphDatabase
            except ImportError as exc:
                raise RuntimeError("Neo4j support requires pip install -e '.[graph]'") from exc
            uri = uri or os.environ.get("NEO4J_URI")
            username = username or os.environ.get("NEO4J_USERNAME")
            password = password or os.environ.get("NEO4J_PASSWORD")
            if not all([uri, username, password]):
                raise RuntimeError("Set NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD")
            driver = GraphDatabase.driver(uri, auth=(username, password))
        self.driver = driver

    def close(self) -> None:
        self.driver.close()

    def ingest(self, records: Sequence[dict[str, Any]]) -> int:
        errors = validate_records(list(records))
        if errors:
            raise ValueError("; ".join(errors))
        query = """
        UNWIND $rows AS row
        MERGE (source:Entity {id: row.source})
        MERGE (target:Entity {id: row.target})
        MERGE (source)-[edge:RELATED {relation: row.relation}]->(target)
        SET edge.source_system = row.source_system
        """
        rows = [
            {"source": row["source"].strip(), "target": row["target"].strip(),
             "relation": row.get("relation", "related_to").strip(),
             "source_system": row.get("source_system", "user_supplied")}
            for row in records
        ]
        if not rows:
            return 0
        with self.driver.session() as session:
            session.execute_write(lambda tx: tx.run(query, rows=rows).consume())
        return len(rows)

    def neighborhood(self, start: str, max_hops: int = 2, relation_filter: str | None = None) -> dict[str, Any]:
        if not isinstance(start, str) or not start.strip():
            raise ValueError("start must be non-empty text")
        if isinstance(max_hops, bool) or not isinstance(max_hops, int) or not 0 <= max_hops <= 10:
            raise ValueError("max_hops must be an integer between 0 and 10")
        relation_clause = "AND all(rel IN relationships(path) WHERE rel.relation = $relation)" if relation_filter else ""
        query = f"""
        MATCH (origin:Entity {{id: $start}})
        OPTIONAL MATCH path=(origin)-[:RELATED*0..{max_hops}]-(node:Entity)
        WHERE node IS NOT NULL {relation_clause}
        WITH collect(DISTINCT {{node: node.id, hops: length(path)}}) AS reachable,
             collect(DISTINCT path) AS paths
        RETURN reachable,
               [p IN paths WHERE p IS NOT NULL AND length(p) > 0 | {{
                   source: nodes(p)[0].id,
                   target: nodes(p)[-1].id,
                   relation: relationships(p)[-1].relation
               }}] AS edges
        """
        params = {"start": start.strip()}
        if relation_filter:
            params["relation"] = relation_filter
        with self.driver.session() as session:
            record = session.run(query, **params).single()
        if not record:
            return {"nodes": [], "edges": [], "reachable": [], "subgraph_edges": []}
        reachable_rows = record["reachable"] or []
        reachable_rows = sorted(
            ({"node": row["node"], "hops": int(row["hops"])} for row in reachable_rows),
            key=lambda row: (row["hops"], row["node"]),
        )
        nodes = sorted({row["node"] for row in reachable_rows})
        edges = record["edges"] or []
        return {"nodes": nodes, "edges": edges, "reachable": reachable_rows, "subgraph_edges": edges}
