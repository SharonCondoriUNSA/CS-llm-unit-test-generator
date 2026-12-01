"""Opt-in Linux integration. Only repository-owned smoke fixtures."""

import os

import pytest

from backend.app import demo, engine, runner
from backend.app.models import Experiment


@pytest.mark.skipif(
    os.getenv("TESTLAB_DOCKER_TEST") != "1", reason="requiere la imagen y Docker Linux"
)
def test_paired_pipeline_inside_docker():
    rec = engine.create(Experiment(mode="real", iterations=2, mutants=3), runner.image_id())
    generated = iter([demo.FIRST, demo.SECOND])

    def fixture_model(prompt):
        return {
            "code": next(generated),
            "reported_model": "fixture",
            "tokens_in": None,
            "tokens_out": None,
        }

    engine.conduct(rec, lambda _: None, fixture_model)
    assert rec["status"] == "completo", rec["error"]
    a, b = rec["runs"]
    assert a["steps"][0]["call_id"] == b["steps"][0]["call_id"]
    result = b["steps"][1]["result"]
    assert result["line"] == result["branch"] == result["valid_rate"] == 100
    assert result["mutations"]["killed"] >= 1
