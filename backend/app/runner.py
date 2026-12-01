import json
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path

from . import config


class InfrastructureError(RuntimeError):
    pass


def image_id() -> str:
    if not config.ENABLED:
        raise InfrastructureError("Ejecución real desactivada en la configuración.")
    try:
        engine = subprocess.check_output(
            ["docker", "info", "--format", "{{.OSType}} {{json .SecurityOptions}}"],
            timeout=5,
            stderr=subprocess.DEVNULL,
        ).decode()
        if not engine.startswith("linux ") or "seccomp" not in engine:
            raise InfrastructureError("Se requiere Docker Linux con seccomp activo.")
        digest = (
            subprocess.check_output(
                ["docker", "image", "inspect", "--format", "{{.Id}}", config.IMAGE],
                timeout=5,
                stderr=subprocess.DEVNULL,
            )
            .decode()
            .strip()
        )
        if not digest.startswith("sha256:"):
            raise InfrastructureError("Imagen no identificada.")
        return digest
    except (OSError, subprocess.SubprocessError) as exc:
        raise InfrastructureError("Docker o la imagen del evaluador no están disponibles.") from exc


def execute(source: str, code: str, image: str, action: str = "baseline") -> dict:
    name = "testlab-" + uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="testlab-") as directory:
        for filename, value in [("subject.py", source), ("test_generated.py", code)]:
            path = Path(directory, filename)
            path.write_text(value, encoding="utf8")
            path.chmod(0o644)
        Path(directory).chmod(0o755)
        cmd = [
            "docker",
            "run",
            "--name",
            name,
            "--rm",
            "--pull=never",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=65534:65534",
            "--cpus=1",
            "--memory=256m",
            "--memory-swap=256m",
            "--pids-limit=48",
            "--ulimit",
            "nofile=128:128",
            "--log-driver=none",
            "--tmpfs",
            "/tmp:rw,nosuid,nodev,noexec,size=32m,mode=1777",
            "--mount",
            f"type=bind,src={directory},dst=/input,readonly",
            image,
            action,
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = bytearray()

        def drain():
            while chunk := proc.stdout.read(8192):
                if len(output) < 500000:
                    output.extend(chunk[: 500000 - len(output)])

        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            proc.wait(timeout=28)
        except subprocess.TimeoutExpired as exc:
            proc.kill()
            proc.wait(timeout=5)
            raise InfrastructureError("Docker no terminó dentro del límite de pared.") from exc
        finally:
            subprocess.run(["docker", "rm", "-f", name], timeout=8, capture_output=True)
            reader.join(timeout=3)
            proc.stdout.close()
        if proc.returncode or len(output) >= 500000:
            raise InfrastructureError("Falló el contenedor o excedió el límite de salida.")
        try:
            result = json.loads(output)
            if not isinstance(result, dict):
                raise ValueError()
            return result
        except (ValueError, UnicodeError) as exc:
            raise InfrastructureError("Informe de ejecución ilegible.") from exc
