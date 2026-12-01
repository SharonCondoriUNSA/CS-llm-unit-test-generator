import csv

from backend.app import engine
from backend.app.models import Experiment
from scripts.campaign import consolidate


def test_iteration_export_shows_shared_call(tmp_path):
    record = engine.create(Experiment(), None)
    engine.conduct(record, lambda _: None)
    consolidate([record], tmp_path)
    with (tmp_path / "iteraciones.csv").open(encoding="utf8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 3
    assert rows[0]["call_id"] == rows[1]["call_id"]
    assert rows[2]["mutation"] == ""
