import copy
import difflib
import hashlib
import logging
import time
from datetime import datetime, timezone
from uuid import uuid4

from . import config, demo, llm, mutations, runner
from .models import Experiment

LOG = logging.getLogger(__name__)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create(settings: Experiment, image: str | None) -> dict:
    code = settings.source if settings.source is not None else config.program(settings.case)
    spec = settings.specification or (
        config.CATALOG[settings.case]["spec"] if settings.source is None else ""
    )
    real = settings.mode == "real"
    return dict(
        id=uuid4().hex,
        date=now(),
        status="pendiente",
        error=None,
        settings=settings.model_dump(exclude={"source"}),
        source=code,
        spec=spec,
        sha256=hashlib.sha256(code.encode()).hexdigest(),
        image=image,
        model=config.MODEL if real else "Ficha demostrativa",
        version=config.VERSION if real else "v1",
        provider=config.PROVIDER if real else "demo",
        temperature=config.TEMPERATURE if real else None,
        max_tokens=config.MAX_TOKENS if real else None,
        protocol="1",
        runs=[],
        events=[],
    )


def conduct(record: dict, save, generate=llm.generate, execute=runner.execute) -> None:
    settings = record["settings"]
    real = settings["mode"] == "real"
    initial = llm.initial_prompt(record["source"], record["spec"])

    def event(message):
        record["events"].append({"time": now(), "message": message})
        save(record)

    def iteration(run, prompt, index):
        start = time.monotonic()
        step = {
            "index": index + 1,
            "call_id": uuid4().hex,
            "prompt": prompt,
            "generation_s": None,
            "execution_s": None,
            "feedback_s": None,
            "mutation_s": None,
        }
        run["steps"].append(step)
        event(f"Repetición {run['repeat']} · {run['strategy']} · versión {index + 1}")
        if real:
            try:
                generation = generate(prompt)
            finally:
                step["generation_s"] = time.monotonic() - start
            step.update(generation)
            event("Suite recibida. Evaluación aislada en curso.")
            started = time.monotonic()
            try:
                result = execute(record["source"], generation["code"], record["image"])
            finally:
                step["execution_s"] = time.monotonic() - started
            step["result"] = result
            event("Informe de pytest recibido.")
            started = time.monotonic()
            try:
                result["mutations"] = mutations.evaluate(
                    record["source"],
                    generation["code"],
                    record["image"],
                    result,
                    settings["mutants"],
                    execute,
                )
            finally:
                step["mutation_s"] = time.monotonic() - started
        else:
            generation, result = demo.stage(index)
            step.update(generation, result=result)
        before = run["steps"][-2] if index else {}
        old = before.get("result", {}).get("names", [])
        step["removed"] = sorted(set(old) - set(result.get("names", [])))
        step["diff"] = "".join(
            difflib.unified_diff(
                before.get("code", "").splitlines(True),
                step["code"].splitlines(True),
                fromfile="anterior",
                tofile="actual",
            )
        )
        if index:
            step["initial_diff"] = "".join(
                difflib.unified_diff(
                    run["steps"][0]["code"].splitlines(True),
                    step["code"].splitlines(True),
                    fromfile="inicial",
                    tofile="actual",
                )
            )
        step["total_s"] = time.monotonic() - start if real else None
        if step["removed"]:
            event("Casos ausentes en la nueva suite: " + ", ".join(step["removed"]))
        save(record)
        return step

    record["status"] = "en curso"
    started = time.monotonic()
    try:
        for rep in range(1, settings["repetitions"] + 1):
            baseline = None
            for strategy in settings["strategy"]:
                run = {"strategy": strategy, "repeat": rep, "steps": [], "stop": None}
                record["runs"].append(run)
                if baseline is None:
                    baseline = iteration(run, initial, 0)
                else:
                    run["steps"].append(copy.deepcopy(baseline))
                    event("Suite inicial compartida con A.")
                previous = run["steps"][0]
                stale = 0
                best = tuple(
                    previous["result"].get(k) or 0 for k in ("line", "branch", "valid_rate")
                )
                run["stop"] = "generación directa" if strategy == "A" else "presupuesto agotado"
                if strategy == "A":
                    continue
                for index in range(1, settings["iterations"]):
                    r = previous["result"]
                    if (
                        r.get("line") == 100
                        and (
                            r.get("branch") == 100
                            or r.get("coverage_counts", {}).get("num_branches") == 0
                        )
                        and r.get("pass_rate") == 100
                    ):
                        run["stop"] = "cobertura y aprobación completas"
                        break
                    t = time.monotonic()
                    prompt = llm.feedback_prompt(initial, previous["code"], r)
                    feedback_time = time.monotonic() - t
                    previous = iteration(run, prompt, index)
                    previous["feedback_s"] = feedback_time if real else None
                    if real:
                        previous["total_s"] += feedback_time
                    quality = tuple(
                        previous["result"].get(k) or 0 for k in ("line", "branch", "valid_rate")
                    )
                    stale = 0 if quality > best else stale + 1
                    best = max(best, quality)
                    if stale >= settings["patience"]:
                        run["stop"] = "sin mejora"
                        break
        record["status"] = "completo"
        event("Experimento finalizado.")
    except Exception as exc:
        LOG.warning("Experimento %s interrumpido (%s)", record["id"], type(exc).__name__)
        record["status"] = "error"
        record["error"] = (
            str(exc)[:400]
            if isinstance(exc, runner.InfrastructureError)
            else f"Fallo del servicio: {type(exc).__name__}"
        )
        event(record["error"])
    finally:
        record["wall_s"] = time.monotonic() - started
        save(record)
