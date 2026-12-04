from enterprise_context_graph_graphrag.neo4j_store import Neo4jGraphStore


class FakeRecord(dict):
    pass


class FakeResult:
    def __init__(self, record=None):
        self.record = record

    def single(self):
        return self.record

    def consume(self):
        return None


class FakeTransaction:
    def __init__(self, driver):
        self.driver = driver

    def run(self, query, **params):
        self.driver.calls.append((query, params))
        return FakeResult()


class FakeSession:
    def __init__(self, driver):
        self.driver = driver

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute_write(self, callback):
        return callback(FakeTransaction(self.driver))

    def run(self, query, **params):
        self.driver.calls.append((query, params))
        return FakeResult(FakeRecord({
            "reachable": [{"node": "A", "hops": 0}, {"node": "B", "hops": 1}],
            "edges": [{"source": "A", "target": "B", "relation": "owns"}],
        }))


class FakeDriver:
    def __init__(self):
        self.calls = []

    def session(self):
        return FakeSession(self)

    def close(self):
        pass


def test_neo4j_ingest_uses_parameterized_rows():
    driver = FakeDriver()
    store = Neo4jGraphStore(driver=driver)
    count = store.ingest([{"source": "A", "target": "B", "relation": "owns"}])
    assert count == 1
    query, params = driver.calls[0]
    assert "UNWIND $rows" in query
    assert params["rows"][0]["source"] == "A"


def test_neo4j_neighborhood_returns_hop_context():
    driver = FakeDriver()
    store = Neo4jGraphStore(driver=driver)
    result = store.neighborhood("A", max_hops=1, relation_filter="owns")
    assert result["reachable"] == [{"node": "A", "hops": 0}, {"node": "B", "hops": 1}]
    query, params = driver.calls[0]
    assert "0..1" in query
    assert params == {"start": "A", "relation": "owns"}


def test_neo4j_neighborhood_rejects_unbounded_hops():
    store = Neo4jGraphStore(driver=FakeDriver())
    try:
        store.neighborhood("A", max_hops=100)
    except ValueError as exc:
        assert "between 0 and 10" in str(exc)
    else:
        raise AssertionError("Expected bounded hop validation")
