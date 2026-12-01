from pathlib import Path

from sandbox.measure import measure


def test_measure_trusted_fixture(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = Path("trusted_target.py").resolve()
    source.write_text("def f(x):\n    if x:\n        return 1\n    return 2\n")
    suite = Path("test_target.py").resolve()
    suite.write_text(
        "from trusted_target import f\ndef test_a(): assert f(True)==1\ndef test_b(): assert f(True)==0\n"
    )
    result = measure(source, suite)
    assert result["line"] == 75 and result["branch"] == 50
    assert result["valid_rate"] == 100 and result["pass_rate"] == 50
    assert result["missing_lines"] == [4]
