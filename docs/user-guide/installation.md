# Instalación y verificación

## Windows

Instala Python 3.11 o 3.12, Node.js 22.12+ y Git. Para Docker instala Docker Desktop con contenedores Linux y acceso al directorio temporal del usuario. Desde PowerShell, en la raíz del checkout:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
Copy-Item .env.example .env
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Si PowerShell restringe la activación, sustituye `python` por `.\.venv\Scripts\python.exe` y usa `npm.cmd`. Copia la plantilla solo en la primera instalación para preservar tu configuración.

## Linux y WSL2

Instala Python con venv, Node y, para experimentos reales, Docker Engine o integración de Docker Desktop con tu distribución WSL. En WSL ejecuta el backend, la CLI Docker y el checkout desde la misma distribución.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
cp -n .env.example .env
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000 y comprueba /api/config. La API interactiva está en /docs. Reinicia Uvicorn tras cambiar las variables o recompilar por primera vez. SQLite se crea en data/experiments.sqlite. Con el servidor detenido se puede copiar ese archivo para respaldar todo el historial.

## Verificación del evaluador

```sh
docker compose --profile evaluation build runner
docker image inspect testlab-runner:1
```

En Linux o WSL, `TESTLAB_ENABLE_RUNNER=1 TESTLAB_DOCKER_TEST=1 python -m pytest -q` incluye la integración de pytest, cobertura, A/B y mutaciones en contenedores. En PowerShell:

```powershell
$env:TESTLAB_ENABLE_RUNNER = '1'
$env:TESTLAB_DOCKER_TEST = '1'
python -m pytest -q
```

Esta prueba utiliza un adaptador de respuestas controladas. Para verificar la interfaz desde la raíz con el entorno virtual activo:

```sh
npm --prefix frontend run build
cd frontend
npx playwright install chromium
npx playwright test
```

Se inicia una API temporal en 8194 y se usa una base aislada del historial del laboratorio. Para Chrome ya instalado, define TESTLAB_BROWSER=chrome. TESTLAB_PYTHON permite indicar el ejecutable Python absoluto.

## Problemas habituales

- **Modo real desactivado.** Consulta el motivo en Nuevo experimento y revisa proveedor, modelo, versión, TESTLAB_ENABLE_RUNNER, Docker Linux con seccomp y la imagen local. La API comprueba de nuevo estos requisitos al iniciar.
- **Montaje rechazado.** Usa un daemon Docker local al equipo de la API y habilita compartir su directorio temporal con Docker Desktop.
- **Puerto ocupado.** Detén la aplicación Compose antes de arrancar Uvicorn en el mismo puerto.
- **Experimento interrumpido.** Las versiones ya guardadas se conservan. Inicia una nueva repetición y registra su ID. Evita múltiples workers sobre la misma base.
- **Fallo del proveedor.** Revisa la URL, el modelo, la clave y las cuotas. La base conserva la solicitud, su estado y la clase del error.
