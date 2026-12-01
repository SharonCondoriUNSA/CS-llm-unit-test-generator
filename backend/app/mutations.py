from .runner import execute


def scores(records: list[dict]) -> dict:
    killed = sum(x["status"] == "detectado" for x in records)
    survivors = [x for x in records if x["status"] == "sobrevive"]
    denominator = killed + sum(x.get("review") != "equivalente" for x in survivors)
    unresolved = sum(x.get("review") not in ("equivalente", "distinto") for x in survivors)
    estimate = 100 * killed / denominator if denominator else None
    return dict(
        mutation=estimate if not unresolved else None,
        mutation_lower=estimate,
        killed=killed,
        survived=len(survivors),
        possibly_equivalent=unresolved,
        equivalent=sum(x.get("review") == "equivalente" for x in survivors),
        timeout=sum(x["status"] == "timeout" for x in records),
        invalid=sum(x["status"] == "no ejecutable" for x in records),
    )


def evaluate(source: str, suite: str, image: str, baseline: dict, budget: int, run=execute) -> dict:
    records = []
    reason = ""
    if not budget or baseline.get("pass_rate") != 100 or baseline.get("exit") != 0:
        reason = "Presupuesto cero o suite base sin aprobación completa."
    else:
        inventory = run(source, suite, image, "inventory")["mutants"]
        if not inventory:
            reason = "Sin operadores aplicables."
        for mutant in inventory[:budget]:
            result = run(source, suite, image, str(mutant["id"]))
            if result.get("timeout"):
                status = "timeout"
            elif result.get("count") != baseline.get("count"):
                status = "no ejecutable"
            elif result.get("exit") == 1 and any(
                t["outcome"] == "aserción fallida" for t in result.get("tests", [])
            ):
                status = "detectado"
            elif result.get("exit") == 0 and result.get("pass_rate") == 100:
                status = "sobrevive"
            else:
                status = "no ejecutable"
            records.append({**mutant, "status": status})
    return {"records": records, "reason": reason, **scores(records)}
