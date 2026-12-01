import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run() -> dict:
    sys.path.insert(0, str(ROOT))
    os.chdir("/tmp")
    source = Path("/input/subject.py")
    tests = Path("/input/test_generated.py")
    action = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    if action != "baseline":
        from mutators import prepare

        text = source.read_text("utf8")
        if action == "inventory":
            return {"mutants": prepare(text, None)}
        source = Path("/tmp/subject.py")
        source.write_text(prepare(text, int(action)), encoding="utf8")
    result = subprocess.run(
        [sys.executable, str(ROOT / "measure.py"), str(source), str(tests)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=16,
    )
    output = Path("result.json")
    if result.returncode or not output.exists() or output.stat().st_size > 450000:
        raise RuntimeError("El recolector no produjo un informe válido")
    return json.loads(output.read_text("utf8"))


if __name__ == "__main__":
    try:
        print(json.dumps(run()))
    except subprocess.TimeoutExpired:
        print(
            json.dumps(
                {
                    "timeout": True,
                    "failure_category": "test_timeout",
                    "diagnostic": "Tiempo de pytest agotado",
                }
            )
        )
