import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import analysis, config, engine, mutations, runner
from .models import Experiment
from .store import Store

LOCAL = ["localhost", "127.0.0.1", "testserver"]


class LocalRequests:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] in {"POST", "PUT"}:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin", b"").decode("latin1")
            if origin and urlsplit(origin).hostname not in LOCAL:
                return await JSONResponse({"detail": "Origen no permitido"}, 403)(
                    scope, receive, send
                )
            if not headers.get(b"content-type", b"").startswith(b"application/json"):
                return await JSONResponse({"detail": "Se requiere JSON"}, 415)(scope, receive, send)
            body = bytearray()
            while True:
                msg = await receive()
                if msg["type"] == "http.disconnect":
                    return
                body.extend(msg.get("body", b""))
                if len(body) > 360000:
                    return await JSONResponse({"detail": "Solicitud demasiado grande"}, 413)(
                        scope, receive, send
                    )
                if not msg.get("more_body"):
                    break

            async def replay():
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            receive = replay
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app):
    app.state.store = Store(config.DB)
    app.state.store.recover()
    app.state.pool = ThreadPoolExecutor(max_workers=1)
    app.state.slot = threading.BoundedSemaphore(1)
    app.state.review_lock = threading.Lock()
    yield
    app.state.pool.shutdown(wait=True)


app = FastAPI(title="TestLab AI", version="1", lifespan=lifespan)
app.add_middleware(LocalRequests)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL)


def available():
    if not (
        config.PROVIDER in ("ollama", "compatible")
        and config.BASE
        and config.MODEL
        and config.VERSION
    ):
        raise runner.InfrastructureError(
            "Configure el proveedor, su URL, el modelo y la versión para ejecutar pruebas reales."
        )
    return runner.image_id()


@app.get("/api/config")
def configuration():
    try:
        available()
        reason = ""
    except runner.InfrastructureError as exc:
        reason = str(exc)
    return {
        "ready": not reason,
        "reason": reason,
        "model": config.MODEL,
        "version": config.VERSION,
        "cases": [{**v, "source": config.program(k)} for k, v in config.CATALOG.items()],
    }


@app.post("/api/experiments", status_code=202)
def start(settings: Experiment, request: Request):
    try:
        image = available() if settings.mode == "real" else None
    except runner.InfrastructureError as exc:
        raise HTTPException(503, str(exc)) from exc
    state = request.app.state
    if not state.slot.acquire(blocking=False):
        raise HTTPException(409, "Hay un experimento en curso.")
    try:
        record = engine.create(settings, image)
        state.store.save(record)

        def work():
            try:
                engine.conduct(record, state.store.save)
            finally:
                state.slot.release()

        state.pool.submit(work)
    except Exception:
        state.slot.release()
        raise
    return {"id": record["id"]}


def lookup(key: str, request: Request):
    record = request.app.state.store.get(key)
    if not record:
        raise HTTPException(404, "Experimento desconocido")
    return record


@app.get("/api/experiments")
def history(request: Request):
    result = []
    for record in request.app.state.store.all():
        result.append(
            {
                k: record[k]
                for k in ("id", "date", "status", "model", "version", "sha256", "settings", "error")
            }
            | {"rows": analysis.rows(record)}
        )
    return result


@app.get("/api/experiments/{key}")
def detail(key: str, request: Request):
    return lookup(key, request)


class Review(BaseModel):
    mutant: int = Field(ge=0)
    decision: Literal["distinto", "equivalente", "pendiente"]
    rationale: str = Field(min_length=4, max_length=1500)


@app.put("/api/experiments/{key}/equivalence")
def review(key: str, body: Review, request: Request):
    with request.app.state.review_lock:
        rec = lookup(key, request)
        if rec["status"] != "completo" or rec["settings"]["mode"] != "real":
            raise HTTPException(409, "Se requiere un experimento real completo.")
        groups = [s["result"]["mutations"] for r in rec["runs"] for s in r["steps"]]
        matches = [x for group in groups for x in group["records"] if x["id"] == body.mutant]
        if not any(x["status"] == "sobrevive" for x in matches):
            raise HTTPException(404, "Sin sobreviviente registrado.")
        if body.decision == "equivalente" and any(x["status"] == "detectado" for x in matches):
            raise HTTPException(422, "Una suite ya distingue este mutante.")
        for group in groups:
            for x in group["records"]:
                if x["id"] == body.mutant and x["status"] == "sobrevive":
                    x.update(review=body.decision, rationale=body.rationale)
            group.update(mutations.scores(group["records"]))
        rec.setdefault("reviews", []).append({**body.model_dump(), "date": engine.now()})
        request.app.state.store.save(rec)
    return {"status": "guardado"}


@app.get("/api/experiments/{key}/export/{fmt}")
def export(
    key: str, fmt: Literal["json", "csv", "html", "programas", "estrategias"], request: Request
):
    rec = lookup(key, request)
    rows = analysis.rows(rec)
    if fmt == "json":
        data = json.dumps(
            {"schema": 1, "experiment": rec, "rows": rows}, ensure_ascii=False, indent=2
        )
    elif fmt == "html":
        data = analysis.html_report(rec)
    elif fmt == "csv":
        data = analysis.csv_text(rows, analysis.FIELDS)
    else:
        by = (
            (
                "mode",
                "case",
                "sha256",
                "source_revision",
                "repository_commit",
                "model",
                "version",
                "strategy",
            )
            if fmt == "programas"
            else ("mode", "repository_commit", "model", "version", "strategy")
        )
        data = analysis.csv_text(
            analysis.aggregate(rows, by), (*by, "metric", "n", "missing", "mean", "median")
        )
    ext = fmt if fmt in ("json", "html") else "csv"
    return Response(
        data,
        media_type={"html": "text/html", "csv": "text/csv", "json": "application/json"}[ext],
        headers={"Content-Disposition": f'attachment; filename="testlab-{key}-{fmt}.{ext}"'},
    )


if (config.ROOT / "frontend/dist").is_dir():
    app.mount("/", StaticFiles(directory=config.ROOT / "frontend/dist", html=True), name="interfaz")
