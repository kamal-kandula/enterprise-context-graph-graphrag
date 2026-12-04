"""Entity-relation graph construction and bounded neighborhood retrieval."""
from __future__ import annotations
from collections import defaultdict, deque
from typing import Any

def validate_records(records: list[dict[str,Any]]) -> list[str]:
    if not isinstance(records,list): return ["records must be a list"]
    errors=[]; seen=set()
    for i,row in enumerate(records):
        if not isinstance(row,dict): errors.append(f"record[{i}] must be an object"); continue
        for field in ("source","target"):
            if not isinstance(row.get(field),str) or not row[field].strip(): errors.append(f"record[{i}].{field} is required")
        if "relation" in row and (not isinstance(row["relation"],str) or not row["relation"].strip()): errors.append(f"record[{i}].relation must be non-empty text")
        edge=(row.get("source"),row.get("target"),row.get("relation","related_to"))
        if edge in seen: errors.append(f"record[{i}] duplicates an edge")
        seen.add(edge)
    return errors

def analyze(records: list[dict[str,Any]], start: str|None=None, max_hops: int=2, relation_filter: str|None=None) -> dict[str,Any]:
    if not isinstance(max_hops,int) or isinstance(max_hops,bool) or max_hops<0: raise ValueError("max_hops must be a non-negative integer")
    adjacency=defaultdict(set); edges=[]
    for row in records:
        if not isinstance(row,dict) or not row.get("source") or not row.get("target"): continue
        relation=str(row.get("relation","related_to"))
        if relation_filter and relation!=relation_filter: continue
        source,target=str(row["source"]),str(row["target"])
        adjacency[source].add(target); adjacency[target].add(source)
        edges.append({"source":source,"target":target,"relation":relation})
    distances={}
    if start is not None:
        distances[start]=0; queue=deque([start])
        while queue:
            node=queue.popleft()
            if distances[node]>=max_hops: continue
            for neighbor in sorted(adjacency[node]):
                if neighbor not in distances: distances[neighbor]=distances[node]+1; queue.append(neighbor)
    return {"nodes":sorted(adjacency),"edges":edges,"reachable":[{"node":node,"hops":hops} for node,hops in sorted(distances.items(),key=lambda item:(item[1],item[0]))],"subgraph_edges":[edge for edge in edges if edge["source"] in distances and edge["target"] in distances]}
