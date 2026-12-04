from fastapi.testclient import TestClient
from enterprise_context_graph_graphrag.api import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_analyze_exposes_bounded_graph_options():
    response = client.post("/analyze", json={"records":[
        {"source":"A","target":"B","relation":"owns"},
        {"source":"B","target":"C","relation":"owns"}],
        "start":"A","max_hops":1,"relation_filter":"owns"})
    assert response.status_code == 200
    assert response.json()["result"]["reachable"] == [
        {"node":"A","hops":0},{"node":"B","hops":1}]

def test_invalid_records_return_422():
    assert client.post("/analyze", json={"records":[{"source":"","target":"B"}]}).status_code == 422

def test_hop_limit_is_bounded():
    assert client.post("/analyze", json={"records":[],"max_hops":11}).status_code == 422
