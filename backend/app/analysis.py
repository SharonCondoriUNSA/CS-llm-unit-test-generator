import csv
import io
import json
from collections import Counter, defaultdict
from html import escape
from statistics import mean, median

METRICS = (
    "line",
    "branch",
    "mutation",
    "valid_rate",
    "pass_rate",
    "generation_s",
    "execution_s",
    "feedback_s",
    "mutation_s",
    "total_s",
    "iterations",
    "calls",
    "calls_physical",
    "tokens_in",
    "tokens_out",
)
FIELDS = (
    "id",
    "mode",
    "case",
    "sha256",
    "repository_commit",
    "repository_dirty",
    "repository_diff_sha256",
    "source_origin",
    "source_revision",
    "source_url",
    "source_license",
    "source_sha256",
    "runner_image_id",
    "reported_model",
    "model_fingerprint",
    "provider",
    "provider_endpoint",
    "protocol",
    "prompt_template_version",
    "temperature",
    "max_tokens",
    "runner_python",
    "pytest_version",
    "coverage_version",
    "model",
    "version",
    "date",
    "status",
    "strategy",
    "repeat",
    *METRICS,
    "count",
    "delta_line",
    "delta_branch",
    "delta_mutation",
    "paired_delta_A_line",
    "paired_delta_A_branch",
    "paired_delta_A_mutation",
    "paired_delta_C_line",
    "paired_delta_C_branch",
    "paired_delta_C_mutation",
    "stop",
    "diagnostic",
    "failure_category",
    "failure_categories",
    "error_category",
    "physical_calls",
    "repeat_physical_calls",
)


def difference(last, first):
    return None if first is None or last is None else last - first


def rows(record: dict) -> list[dict]:
    answer = []
    call_owner = {}
    for item in record["runs"]:
        for step in item["steps"]:
            if step.get("call_id"):
                call_owner.setdefault(step["call_id"], (item["strategy"], item["repeat"]))
    calls_by_repeat = {}
    for item in record["runs"]:
        for step in item["steps"]:
            if step.get("call_id"):
                calls_by_repeat.setdefault(item["repeat"], set()).add(step["call_id"])
    for run in record["runs"]:
        steps = run["steps"]
        if not steps:
            continue
        last, first = steps[-1].get("result", {}), steps[0].get("result", {})

        def total(key):
            values = [s.get(key) for s in steps]
            return sum(values) if all(v is not None for v in values) else None

        row = {k: record[k] for k in ("id", "sha256", "model", "version", "date", "status")}
        provenance = record.get("provenance", {})
        row["repository_commit"] = provenance.get("repository_commit")
        row["repository_dirty"] = provenance.get("repository_dirty")
        row["repository_diff_sha256"] = provenance.get("repository_diff_sha256")
        row["source_origin"] = provenance.get("source_origin")
        row["source_revision"] = provenance.get("source_revision")
        row["source_url"] = provenance.get("source_url")
        row["source_license"] = provenance.get("source_license")
        row["source_sha256"] = provenance.get("source_sha256")
        row["runner_image_id"] = provenance.get("runner_image_id")
        row["provider"] = record.get("provider")
        row["provider_endpoint"] = record.get("provider_endpoint")
        row["protocol"] = record.get("protocol")
        row["prompt_template_version"] = record.get("prompt_template_version")
        row["temperature"] = record.get("temperature")
        row["max_tokens"] = record.get("max_tokens")
        row["physical_calls"] = (
            record.get("physical_calls", 0) if record["settings"]["mode"] == "real" else 0
        )
        row["repeat_physical_calls"] = (
            len(calls_by_repeat.get(run["repeat"], set()))
            if record["settings"]["mode"] == "real"
            else 0
        )
        row["reported_model"] = steps[-1].get("reported_model")
        row["model_fingerprint"] = steps[-1].get("fingerprint")
        row.update({k: record["settings"][k] for k in ("mode", "case")})
        row.update({k: run[k] for k in ("strategy", "repeat", "stop")})
        row.update(
            {
                k: last.get(k)
                for k in ("line", "branch", "count", "valid_rate", "pass_rate", "diagnostic")
            }
        )
        row["error_category"] = record.get("error_category")
        row["failure_category"] = last.get("failure_category")
        row["failure_categories"] = json.dumps(
            dict(
                Counter(test.get("failure_category", "unknown") for test in last.get("tests", []))
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
        environment = last.get("environment", {})
        row["runner_python"] = environment.get("python")
        row["pytest_version"] = environment.get("pytest")
        row["coverage_version"] = environment.get("coverage")
        row.update(
            {
                k: total(k)
                for k in (
                    "generation_s",
                    "execution_s",
                    "mutation_s",
                    "total_s",
                    "tokens_in",
                    "tokens_out",
                )
            }
        )
        score = last.get("mutations", {}).get("mutation")
        row.update(
            mutation=score,
            iterations=len(steps),
            calls=len(steps) if row["mode"] == "real" else 0,
            calls_physical=sum(
                call_owner.get(s.get("call_id")) == (run["strategy"], run["repeat"])
                for s in steps
                if s.get("call_id")
            )
            if row["mode"] == "real"
            else 0,
            feedback_s=sum(s.get("feedback_s") or 0 for s in steps)
            if row["mode"] == "real"
            else None,
            delta_line=difference(row["line"], first.get("line")),
            delta_branch=difference(row["branch"], first.get("branch")),
            delta_mutation=difference(score, first.get("mutations", {}).get("mutation")),
        )
        answer.append(row)
    by_repeat = {(row["repeat"], row["strategy"]): row for row in answer}
    for row in answer:
        if row["strategy"] != "B":
            continue
        for arm in ("A", "C"):
            paired = by_repeat.get((row["repeat"], arm))
            for metric in ("line", "branch", "mutation"):
                row[f"paired_delta_{arm}_{metric}"] = (
                    difference(row[metric], paired[metric]) if paired else None
                )
    return answer


def aggregate(items: list[dict], by: tuple[str, ...]) -> list[dict]:
    groups = defaultdict(list)
    for row in items:
        groups[tuple(row[k] for k in by)].append(row)
    output = []
    for key, group in groups.items():
        for metric in METRICS:
            values = [
                r[metric] for r in group if r["status"] == "completo" and r[metric] is not None
            ]
            output.append(
                {
                    **dict(zip(by, key)),
                    "metric": metric,
                    "n": len(values),
                    "missing": len(group) - len(values),
                    "mean": mean(values) if values else None,
                    "median": median(values) if values else None,
                }
            )
    return output


def csv_text(data: list[dict], fields) -> str:
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for row in data:
        writer.writerow(
            {
                k: (
                    "'" + v
                    if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                    else v
                )
                for k, v in row.items()
            }
        )
    return buf.getvalue()


def html_report(record: dict) -> str:
    fields = [
        "strategy",
        "repeat",
        "line",
        "branch",
        "mutation",
        "paired_delta_A_branch",
        "paired_delta_C_branch",
        "valid_rate",
        "calls",
        "total_s",
    ]
    titles = [
        "Estrategia",
        "Repetición",
        "Líneas (%)",
        "Ramas (%)",
        "Mutación (%)",
        "Δ ramas B−A (pp)",
        "Δ ramas B−C (pp)",
        "Válidas (%)",
        "Llamadas",
        "Total (s)",
    ]
    header = "".join(f"<th>{s}</th>" for s in titles)
    body = "".join(
        "<tr>"
        + "".join(
            "<td>" + escape(str(r.get(k)) if r.get(k) is not None else "N/D") + "</td>"
            for k in fields
        )
        + "</tr>"
        for r in rows(record)
    )
    return (
        f'<!doctype html><html lang="es"><meta charset="utf-8"><title>Informe TestLab AI</title>'
        "<style>body{font:16px system-ui;margin:4em;color:#142945}td,th{padding:.6em;border-bottom:1px solid #ccd}table{border-collapse:collapse}</style>"
        f"<h1>Informe experimental</h1><p>{escape(record['settings']['case'])} · {escape(record['settings']['mode'])} · {escape(record['status'])}</p>"
        f"<p>ID {record['id']}</p><p>SHA-256 {record['sha256']}</p><table><tr>{header}</tr>{body}</table>"
        "<p>N/D indica medición indisponible. Las fichas de demostración contienen datos ilustrativos.</p></html>"
    )
