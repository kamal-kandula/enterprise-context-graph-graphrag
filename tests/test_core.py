import pytest

from enterprise_context_graph_graphrag.core import analyze, validate_records

EDGES = [
    {"source": "A", "target": "B", "relation": "owns"},
    {"source": "B", "target": "C", "relation": "depends_on"},
    {"source": "C", "target": "D", "relation": "owns"},
]


def test_bounded_breadth_first_retrieval():
    result = analyze(EDGES, start="A", max_hops=2)
    assert result["reachable"] == [
        {"node": "A", "hops": 0}, {"node": "B", "hops": 1}, {"node": "C", "hops": 2}
    ]


def test_zero_hops_returns_only_start():
    assert analyze(EDGES, start="A", max_hops=0)["reachable"] == [{"node": "A", "hops": 0}]


def test_relation_filter_limits_graph():
    result = analyze(EDGES, start="A", relation_filter="owns")
    assert len(result["edges"]) == 2
    assert "C" not in [item["node"] for item in result["reachable"]]


def test_graph_walk_is_undirected():
    assert {item["node"] for item in analyze(EDGES, start="C")["reachable"]} == {"A", "B", "C", "D"}


@pytest.mark.parametrize("start", [None, "", "  "])
def test_empty_start_is_rejected_when_supplied(start):
    if start is None:
        assert analyze([], start=None)["reachable"] == []
    else:
        with pytest.raises(ValueError):
            analyze([], start=start)


def test_invalid_unhashable_endpoints_return_validation_errors():
    errors = validate_records([{"source": [], "target": "B"}])
    assert errors and "source" in errors[0]


def test_duplicate_edges_are_rejected():
    row = {"source": "A", "target": "B"}
    assert any("duplicates" in error for error in validate_records([row, row]))


def test_negative_hops_rejected():
    with pytest.raises(ValueError):
        analyze(EDGES, max_hops=-1)


def test_non_integer_hops_rejected():
    with pytest.raises(ValueError):
        analyze(EDGES, max_hops=1.5)


def test_empty_graph():
    assert analyze([]) == {"nodes": [], "edges": [], "reachable": [], "subgraph_edges": []}
