"""Entity-relation graph construction and bounded neighborhood retrieval."""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Any


def validate_records(records: Any) -> list[str]:
    if not isinstance(records, list):
        return ["records must be a list"]
    errors: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    for index, row in enumerate(records):
        if not isinstance(row, dict):
            errors.append(f"record[{index}] must be an object")
            continue
        valid_values: dict[str, str] = {}
        for field in ("source", "target"):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"record[{index}].{field} must be non-empty text")
            else:
                valid_values[field] = value.strip()
        relation = row.get("relation", "related_to")
        if not isinstance(relation, str) or not relation.strip():
            errors.append(f"record[{index}].relation must be non-empty text")
        else:
            valid_values["relation"] = relation.strip()
        if len(valid_values) == 3:
            edge = (valid_values["source"], valid_values["target"], valid_values["relation"])
            if edge in seen:
                errors.append(f"record[{index}] duplicates an edge")
            seen.add(edge)
    return errors


def analyze(
    records: list[dict[str, Any]],
    start: str | None = None,
    max_hops: int = 2,
    relation_filter: str | None = None,
) -> dict[str, Any]:
    errors = validate_records(records)
    if errors:
        raise ValueError("; ".join(errors))
    if not isinstance(max_hops, int) or isinstance(max_hops, bool) or max_hops < 0:
        raise ValueError("max_hops must be a non-negative integer")
    if relation_filter is not None and (not isinstance(relation_filter, str) or not relation_filter.strip()):
        raise ValueError("relation_filter must be non-empty text")

    adjacency: dict[str, set[str]] = defaultdict(set)
    edges = []
    for row in records:
        relation = row.get("relation", "related_to")
        if relation_filter and relation != relation_filter:
            continue
        source, target = row["source"].strip(), row["target"].strip()
        adjacency[source].add(target)
        adjacency[target].add(source)
        edges.append({"source": source, "target": target, "relation": relation})

    distances: dict[str, int] = {}
    if start is not None:
        if not isinstance(start, str) or not start.strip():
            raise ValueError("start must be non-empty text")
        start = start.strip()
        distances[start] = 0
        queue = deque([start])
        while queue:
            node = queue.popleft()
            if distances[node] >= max_hops:
                continue
            for neighbor in sorted(adjacency[node]):
                if neighbor not in distances:
                    distances[neighbor] = distances[node] + 1
                    queue.append(neighbor)

    return {
        "nodes": sorted(adjacency),
        "edges": edges,
        "reachable": [
            {"node": node, "hops": hops}
            for node, hops in sorted(distances.items(), key=lambda item: (item[1], item[0]))
        ],
        "subgraph_edges": [
            edge for edge in edges
            if edge["source"] in distances and edge["target"] in distances
        ],
    }
