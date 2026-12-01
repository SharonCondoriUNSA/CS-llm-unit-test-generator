import pytest
from pydantic import ValidationError

from backend.app.models import Experiment
from backend.app.store import Store


def test_recovery_preserves_evidence(tmp_path):
    store = Store(tmp_path / "history.sqlite")
    store.save({"id": "run", "status": "en curso", "runs": [1]})
    store.recover()
    assert store.get("run")["status"] == "interrumpido"
    assert store.all()[0]["runs"] == [1]


@pytest.mark.parametrize(
    "values", [{"case": "../private"}, {"iterations": 0}, {"source": "print(1)"}]
)
def test_invalid_inputs(values):
    with pytest.raises(ValidationError):
        Experiment(**values)
