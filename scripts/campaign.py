"""Run one manifest through the local HTTP API and save interoperable tables."""

import argparse
import json
import time
from pathlib import Path

import httpx

from backend.app.analysis import FIELDS, aggregate, csv_text, rows


def campaign(manifest: dict, out: Path, base: str) -> None:
    out.mkdir(parents=True, exist_ok=False)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    records = []
    with httpx.Client(base_url=base, timeout=30, trust_env=False) as client:
        for case in manifest["cases"]:
            start = client.post("/api/experiments", json={**manifest["settings"], "case": case})
            start.raise_for_status()
            key = start.json()["id"]
            print(f"{case} · {key}", flush=True)
            while True:
                response = client.get(f"/api/experiments/{key}")
                response.raise_for_status()
                rec = response.json()
                if rec["status"] not in ("pendiente", "en curso"):
                    break
                time.sleep(1)
            full = client.get(f"/api/experiments/{key}/export/json")
            full.raise_for_status()
            (out / f"{key}.json").write_bytes(full.content)
            records.append(rec)
            consolidate(records, out)
            if rec["status"] != "completo":
                raise RuntimeError(f"{case}: {rec['error']}. Evidencia conservada en {out}")


def consolidate(records: list[dict], out: Path) -> None:
    items = [row for record in records for row in rows(record)]
    (out / "ejecuciones.csv").write_text(csv_text(items, FIELDS), encoding="utf8")
    for name, by in [
        (
            "programas",
            (
                "mode",
                "repository_commit",
                "source_revision",
                "model",
                "version",
                "sha256",
                "case",
                "strategy",
            ),
        ),
        ("estrategias", ("mode", "repository_commit", "model", "version", "strategy")),
    ]:
        (out / f"{name}.csv").write_text(
            csv_text(aggregate(items, by), (*by, "metric", "n", "missing", "mean", "median")),
            encoding="utf8",
        )
    iterations = []
    for rec in records:
        for run in rec["runs"]:
            for step in run["steps"]:
                result = step.get("result", {})
                iterations.append(
                    {
                        "id": rec["id"],
                        "mode": rec["settings"]["mode"],
                        "case": rec["settings"]["case"],
                        "repeat": run["repeat"],
                        "strategy": run["strategy"],
                        "version": step["index"],
                        "call_id": step["call_id"],
                        "prompt_sha256": step.get("prompt_sha256"),
                        "reported_model": step.get("reported_model"),
                        "model_fingerprint": step.get("fingerprint"),
                        "failure_category": step.get("failure_category")
                        or result.get("failure_category"),
                        "failure_categories": json.dumps(
                            {
                                category: sum(
                                    test.get("failure_category") == category
                                    for test in result.get("tests", [])
                                )
                                for category in {
                                    test.get("failure_category", "unknown")
                                    for test in result.get("tests", [])
                                }
                            },
                            ensure_ascii=False,
                            sort_keys=True,
                        ),
                        **{k: result.get(k) for k in ("line", "branch", "valid_rate", "pass_rate")},
                        "mutation": result.get("mutations", {}).get("mutation"),
                        **{
                            k: step.get(k)
                            for k in (
                                "tokens_in",
                                "tokens_out",
                                "generation_s",
                                "execution_s",
                                "feedback_s",
                                "mutation_s",
                                "total_s",
                            )
                        },
                    }
                )
    if iterations:
        (out / "iteraciones.csv").write_text(
            csv_text(iterations, iterations[0].keys()), encoding="utf8"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    campaign(json.loads(args.manifest.read_text("utf8")), args.output, args.url)
