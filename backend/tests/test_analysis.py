import csv
import io

from backend.app import analysis, engine
from backend.app.models import Experiment


def test_exports_match_final_versions():
    rec = engine.create(Experiment(), None)
    engine.conduct(rec, lambda _: None)
    rows = analysis.rows(rec)
    parsed = list(csv.DictReader(io.StringIO(analysis.csv_text(rows, analysis.FIELDS))))
    assert parsed[1]["delta_line"] == "50" and parsed[1]["mutation"] == ""
    assert rows[1]["line"] == rec["runs"][1]["steps"][-1]["result"]["line"]
    summary = analysis.aggregate(rows, ("mode", "strategy"))
    assert next(r for r in summary if r["metric"] == "mutation")["n"] == 0
    assert "N/D" in analysis.html_report(rec)
