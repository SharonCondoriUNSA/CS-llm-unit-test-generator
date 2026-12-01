"""Illustrative fixtures only. No runtime execution or model calls."""

FIRST = """from subject import limitar

def test_interior():
    assert limitar(3, 0, 5) == 3
"""
SECOND = (
    FIRST
    + """
import pytest
from subject import signo, es_par

def test_limites():
    assert limitar(-1, 0, 5) == 0
    assert limitar(9, 0, 5) == 5
    with pytest.raises(ValueError):
        limitar(1, 4, 0)

def test_signos():
    assert [signo(n) for n in (-3, 0, 2)] == [-1, 0, 1]

def test_paridad():
    assert es_par(0) and es_par(-2) and not es_par(3)
"""
)


def stage(index: int) -> tuple[dict, dict]:
    import ast

    code = SECOND if index else FIRST
    tree = ast.parse(code)
    names = [x.name for x in tree.body if isinstance(x, ast.FunctionDef)]
    assertions = [ast.unparse(x.test) for x in ast.walk(tree) if isinstance(x, ast.Assert)]
    generation = dict(
        code=code, raw=code, reported_model="Ficha demostrativa v1", tokens_in=None, tokens_out=None
    )
    result = dict(
        names=names,
        assertions=assertions,
        count=len(names),
        passed=len(names),
        valid=len(names),
        tests=[{"name": n, "outcome": "aprobada"} for n in names],
        valid_rate=100,
        pass_rate=100,
        exit=0,
        diagnostic="",
        line=100 if index else 50,
        branch=100 if index else 25,
        missing_lines=[] if index else [4, 10, 11, 12, 17],
        missing_branches=[] if index else [[3, 4], [10, 11], [10, 12]],
        mutations={"mutation": None, "records": [], "reason": "Sin medición en la demostración."},
    )
    return generation, result
