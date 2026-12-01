from backend.app.mutations import scores
from sandbox.mutators import prepare


def test_inventory_is_repeatable():
    src = "def f(x): return x >= 3"
    assert prepare(src, None)[0]["from"] == "GtE"
    assert "x > 3" in prepare(src, 0)


def test_unknown_equivalence_and_empty_denominators():
    records = [{"status": "detectado"}, {"status": "sobrevive"}, {"status": "timeout"}]
    assert scores(records)["mutation_lower"] == 50
    assert scores(records)["mutation"] is None
    records[1]["review"] = "equivalente"
    assert scores(records)["mutation"] == 100
    assert scores([])["mutation"] is None
