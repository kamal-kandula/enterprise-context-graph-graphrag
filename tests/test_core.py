import pytest
from enterprise_context_graph_graphrag.core import analyze, validate_records

EDGES=[{"source":"A","target":"B","relation":"owns"},{"source":"B","target":"C","relation":"depends_on"},{"source":"C","target":"D","relation":"owns"}]
def test_bounded_breadth_first_retrieval():
 result=analyze(EDGES,start="A",max_hops=2)
 assert result["reachable"]==[{"node":"A","hops":0},{"node":"B","hops":1},{"node":"C","hops":2}]
def test_zero_hops_returns_only_start():
 assert analyze(EDGES,start="A",max_hops=0)["reachable"]==[{"node":"A","hops":0}]
def test_relation_filter_limits_graph():
 result=analyze(EDGES,start="A",relation_filter="owns")
 assert len(result["edges"])==2 and "C" not in [x["node"] for x in result["reachable"]]
def test_graph_is_undirected_for_neighborhood_walk():
 assert {x["node"] for x in analyze(EDGES,start="C")["reachable"]}=={"A","B","C","D"}
def test_unknown_start_is_retained():
 assert analyze([],start="missing")["reachable"]==[{"node":"missing","hops":0}]
def test_negative_hops_rejected():
 with pytest.raises(ValueError): analyze(EDGES,max_hops=-1)
def test_non_integer_hops_rejected():
 with pytest.raises(ValueError): analyze(EDGES,max_hops=1.5)
def test_validation_requires_endpoints(): assert validate_records([{"source":"A"}])
def test_validation_flags_duplicate_edges():
 row={"source":"A","target":"B"}; assert validate_records([row,row])
def test_empty_graph(): assert analyze([])=={"nodes":[],"edges":[],"reachable":[],"subgraph_edges":[]}
