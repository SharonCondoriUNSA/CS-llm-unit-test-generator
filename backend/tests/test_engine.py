from backend.app import demo, engine
from backend.app.analysis import rows
from backend.app.models import Experiment


def test_uploaded_source_does_not_inherit_cpython_license():
    rec = engine.create(Experiment(mode="real", case="colorsys", source="x = 1"), None)
    assert rec["provenance"]["source_url"] is None
    assert rec["provenance"]["source_license"] is None


def test_control_matches_feedback_budget_without_diagnostics():
    rec = engine.create(Experiment(mode="real", strategy="ABC", iterations=2, mutants=0), None)
    prompts = []

    def generate(prompt):
        prompts.append(prompt)
        return {"code": demo.FIRST}

    engine.conduct(rec, lambda _: None, generate, lambda *_: {"line": 50, "names": []})
    assert rec["status"] == "completo"
    assert len(prompts) == 3 and prompts[0] == prompts[2] != prompts[1]
    del rec["physical_calls"]
    a, b, c = rows(rec)
    assert [arm["calls"] for arm in (a, b, c)] == [1, 2, 2]
    assert b["paired_delta_C_line"] == 0 and c["physical_calls"] == 3


def test_paired_initial_and_budget():
    rec = engine.create(Experiment(repetitions=2), None)
    engine.conduct(rec, lambda _: None)
    assert rec["status"] == "completo"
    a, b, c, d = rec["runs"]
    assert [len(r["steps"]) for r in (a, b, c, d)] == [1, 2, 1, 2]
    assert a["steps"][0] == b["steps"][0]
    assert a["steps"][0]["call_id"] != c["steps"][0]["call_id"]


def test_real_path_keeps_failed_generation_and_diagnostics():
    rec = engine.create(
        Experiment(mode="real", strategy="B", iterations=2, mutants=0), "test-image"
    )
    calls = []

    def generate(prompt):
        calls.append(prompt)
        return {"code": demo.FIRST if len(calls) == 1 else "broken", "raw": "example"}

    def execute(src, suite, image):
        if suite == "broken":
            return {"diagnostic": "SyntaxError", "names": []}
        return {
            "line": 33,
            "names": ["test_interior"],
            "diagnostic": "assertion",
            "missing_lines": [4],
        }

    engine.conduct(rec, lambda _: None, generate, execute)
    steps = rec["runs"][0]["steps"]
    assert len(calls) == 2 and "assertion" in calls[1]
    assert steps[-1]["removed"] == ["test_interior"]
    assert steps[0]["code"] == demo.FIRST
