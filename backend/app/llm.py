import json
import re

import httpx

from . import config


def initial_prompt(source: str, spec: str) -> str:
    return (
        "Escribe una suite pytest autocontenida para el módulo subject. Importa subject, "
        "usa funciones test_ con nombres únicos y assertions justificadas por el contrato. "
        "Sin red, archivos externos ni dependencias adicionales. Devuelve solo código Python.\n"
        f"Contrato independiente:\n{spec}\nMódulo subject.py:\n{source}"
    )


def feedback_prompt(initial: str, tests: str, result: dict) -> str:
    evidence = {
        k: result.get(k) for k in ("diagnostic", "tests", "missing_lines", "missing_branches")
    }
    return (
        initial
        + "\nSuite anterior:\n"
        + tests
        + "\nEvidencia de pytest y cobertura:\n"
        + json.dumps(evidence, ensure_ascii=False)[:16000]
        + "\nDevuelve la suite completa. Conserva los casos previos y sus nombres. Investiga "
        "los fallos según el contrato. Añade casos para las rutas pendientes. Mantén subject intacto."
    )


def extract(raw: str) -> str:
    blocks = re.findall(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", raw, re.DOTALL | re.IGNORECASE)
    return ("\n\n".join(blocks) if blocks else raw).strip() + "\n"


def generate(prompt: str, transport=None) -> dict:
    messages = [{"role": "user", "content": prompt}]
    ollama = config.PROVIDER == "ollama"
    body = {"model": config.MODEL, "messages": messages, "stream": False}
    if ollama:
        body["options"] = {"temperature": config.TEMPERATURE, "num_predict": config.MAX_TOKENS}
    else:
        body.update(temperature=config.TEMPERATURE, max_tokens=config.MAX_TOKENS)
    headers = {"Authorization": f"Bearer {config.KEY}"} if config.KEY else {}
    route = "/api/chat" if ollama else "/chat/completions"
    with httpx.Client(timeout=90, transport=transport, trust_env=False) as client:
        response = client.post(config.BASE + route, json=body, headers=headers)
        response.raise_for_status()
        data = response.json()
    usage = data if ollama else data.get("usage") or {}
    raw = data["message"]["content"] if ollama else data["choices"][0]["message"]["content"]
    if not isinstance(raw, str) or len(raw) > 120000:
        raise ValueError("Respuesta inválida o demasiado larga")
    return dict(
        raw=raw,
        code=extract(raw),
        reported_model=data.get("model"),
        fingerprint=data.get("system_fingerprint"),
        tokens_in=usage.get("prompt_eval_count" if ollama else "prompt_tokens"),
        tokens_out=usage.get("eval_count" if ollama else "completion_tokens"),
    )
