"""Measurement process. Invoked only in a disposable runner."""

import ast
import json
import os
import sys
from pathlib import Path

import coverage
import pytest


class Outcomes:
    def __init__(self):
        self.rows = {}
        self.errors = []
        self.collected = 0

    def pytest_collection_finish(self, session):
        self.collected = len(session.items)
        for item in session.items:
            self.rows[item.nodeid] = {
                "name": item.nodeid,
                "outcome": "incompleta",
                "failure_category": "not_run",
            }

    def pytest_collectreport(self, report):
        if report.failed:
            detail = str(report.longrepr)[-2400:]
            self.errors.append(detail)
            category = "program_error" if "subject.py" in detail else "suite_collection_error"
            self.rows[str(report.nodeid)] = {
                "name": str(report.nodeid),
                "outcome": "error de colección",
                "failure_category": category,
                "detail": detail[-2000:],
            }

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        outcome = yield
        report = outcome.get_result()
        report.assertion_failure = call.excinfo is not None and call.excinfo.errisinstance(
            AssertionError
        )

    def pytest_runtest_logreport(self, report):
        row = self.rows.setdefault(report.nodeid, {"name": report.nodeid})
        if report.failed:
            assertion = report.when == "call" and report.assertion_failure
            detail = str(report.longrepr)[-2000:]
            if assertion:
                category = "assertion_failure"
            elif report.when != "call":
                category = "test_setup_error"
            elif "subject.py" in detail:
                category = "program_error"
            else:
                category = "test_error"
            row.update(
                outcome="aserción fallida" if assertion else "error",
                failure_category=category,
                phase=report.when,
                detail=detail,
            )
        elif report.skipped:
            row.update(outcome="omitida", failure_category="skipped")
        elif report.when == "call":
            row.update(outcome="aprobada", failure_category="none")


def measure(source: Path, tests: Path) -> dict:
    tree = ast.parse(tests.read_text("utf8"))
    assertions = [ast.unparse(n.test)[:300] for n in ast.walk(tree) if isinstance(n, ast.Assert)]
    names = [
        n.name
        for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")
    ]
    if not names:
        return {
            "diagnostic": "Sin funciones test_ reconocibles",
            "tests": [],
            "names": [],
            "count": 0,
            "failure_category": "suite_without_tests",
        }
    sys.path.insert(0, str(source.parent))
    report = Outcomes()
    cov = coverage.Coverage(branch=True, include=[str(source)])
    cov.start()
    try:
        exitcode = pytest.main(
            ["-q", "--tb=short", "-p", "no:cacheprovider", "--import-mode=importlib", str(tests)],
            plugins=[report],
        )
    finally:
        cov.stop()
    rows = list(report.rows.values())
    if report.errors:
        collected = {row["name"].split("::")[-1] for row in rows}
        rows.extend(
            {
                "name": name,
                "outcome": "no recolectada",
                "failure_category": "uncollected",
            }
            for name in names
            if name not in collected
        )
    passed = sum(row["outcome"] == "aprobada" for row in rows)
    valid = passed + sum(row["outcome"] == "aserción fallida" for row in rows)
    # A partial collection must count recognizable tests that pytest missed.
    denominator = len(names) if report.errors else (report.collected or len(names))
    result = dict(
        names=names,
        assertions=assertions,
        tests=rows,
        count=denominator,
        passed=passed,
        valid=valid,
        valid_rate=100 * valid / denominator,
        pass_rate=100 * passed / denominator,
        exit=int(exitcode),
        diagnostic="\n".join(report.errors)[:4000],
    )
    if exitcode not in (0, 1):
        result["diagnostic"] = result["diagnostic"] or f"pytest terminó con código {exitcode}"
        result["failure_category"] = "pytest_internal_error"
        return result
    # Explicit morfs includes an unimported target with zero coverage.
    cov.json_report(morfs=[str(source)], outfile="coverage.json")
    data = next(iter(json.loads(Path("coverage.json").read_text())["files"].values()))
    summary = data["summary"]

    def ratio(part, total):
        return 100 * summary[part] / summary[total] if summary[total] else None

    result.update(
        line=ratio("covered_lines", "num_statements"),
        branch=ratio("covered_branches", "num_branches"),
        missing_lines=data["missing_lines"],
        missing_branches=data["missing_branches"],
        coverage_counts=summary,
    )
    return result


if __name__ == "__main__":
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    src, suite = map(Path, sys.argv[1:])
    try:
        out = measure(src.resolve(), suite.resolve())
    except SyntaxError as exc:
        out = {
            "diagnostic": f"SyntaxError línea {exc.lineno}: {exc.msg}",
            "tests": [],
            "names": [],
            "failure_category": "suite_syntax_error",
        }
    out["environment"] = {
        "python": sys.version,
        "pytest": pytest.__version__,
        "coverage": coverage.__version__,
    }
    Path("result.json").write_text(json.dumps(out), encoding="utf8")
