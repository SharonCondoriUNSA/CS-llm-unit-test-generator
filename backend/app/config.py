import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
CORPUS = ROOT / "experiments" / "benchmarks"
CATALOG = {entry["id"]: entry for entry in json.loads((CORPUS / "catalog.json").read_text("utf8"))}
DB = Path(os.getenv("TESTLAB_DB", ROOT / "data" / "experiments.sqlite"))
IMAGE = os.getenv("TESTLAB_IMAGE", "testlab-runner:1")
PROVIDER = os.getenv("TESTLAB_PROVIDER", "")
MODEL = os.getenv("TESTLAB_MODEL", "")
VERSION = os.getenv("TESTLAB_MODEL_VERSION", "")
BASE = os.getenv("TESTLAB_BASE_URL", "").rstrip("/")
TEMPERATURE = float(os.getenv("TESTLAB_TEMPERATURE", "0.2"))
KEY = os.getenv("TESTLAB_API_KEY", "")
MAX_TOKENS = int(os.getenv("TESTLAB_MAX_TOKENS", "4096"))
ENABLED = os.getenv("TESTLAB_ENABLE_RUNNER", "0") == "1"


def program(case: str) -> str:
    if case not in CATALOG:
        raise ValueError("Caso desconocido")
    return (CORPUS / f"{case}.py").read_text(encoding="utf8")
