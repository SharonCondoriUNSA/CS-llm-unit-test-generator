# TestLab AI

Laboratorio local para comparar tres estrategias de generación de pruebas unitarias de Python. A solicita una suite pytest una vez; B parte de la misma suite y pide revisiones usando errores y cobertura; C repite el prompt inicial sin recibir diagnósticos y usa el mismo presupuesto de llamadas que B. El sistema conserva versiones, fallos y metadatos de procedencia.

![Panel del laboratorio con una ejecución de demostración](docs/user-guide/panel-demo.png)

## Ejecutar la demostración

Desde la raíz, con Docker Compose instalado:

```sh
docker compose up --build -d app
```

Abre [el laboratorio local](http://127.0.0.1:8000), entra en **Nuevo experimento**, selecciona **Demostración** y pulsa **Iniciar experimento**. Compara las versiones y descarga los archivos desde **Exportaciones**. El historial persiste en el volumen `history`. Detén la aplicación con `docker compose down`.

La demostración utiliza una ficha ilustrativa, identificada en pantalla y en los archivos. El modo real requiere un proveedor configurado y el evaluador Docker Linux en el equipo que ejecuta la API.

## Ejecutar desde el código

Requiere Python 3.11 o 3.12 y Node.js 22.12 o superior. Activa el entorno virtual de la [guía de instalación](docs/user-guide/installation.md) y ejecuta:

```sh
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Uvicorn sirve la interfaz compilada y la API en el puerto 8000. Para desarrollar la interfaz con recarga automática, ejecuta también `npm --prefix frontend run dev` y abre la dirección que indique Vite.

## Experimentos reales

1. Construye el evaluador con `docker compose --profile evaluation build runner`.
2. Copia `.env.example` a `.env`, configura el proveedor, fija una versión de modelo e indica `TESTLAB_ENABLE_RUNNER=1`. Consulta la [guía del proveedor y de la interfaz](docs/user-guide/workflow.md).
3. Inicia Uvicorn en el host con acceso a Docker, en un único proceso. Selecciona el modelo real y uno de los módulos de CPython, o carga un archivo Python con su contrato.
4. Para ejecutar una campaña completa desde otra terminal, usa un directorio de salida nuevo:

```sh
python -m scripts.campaign experiments/configs/cpython.json data/estudio-01
```

El manifiesto CPython compara A, B y C. La campaña real sigue pendiente por la limitación actual de espacio disponible; el estado se registra en la [plantilla de resultados](docs/research/results-template.md).

## Verificar

```sh
python -m pytest -q
python -m ruff check backend sandbox scripts
python -m ruff format --check backend sandbox scripts
npm --prefix frontend run build
```

La prueba de Docker es optativa localmente. Las instrucciones para activarla y para probar la interfaz están en la guía de instalación. GitHub Actions comprueba ambos caminos con código de prueba controlado.

## Material de investigación

| Recurso | Contenido |
|---|---|
| [Matriz bibliográfica](docs/research/literature-review.md) | 17 fuentes únicas de ambas selecciones, síntesis y relación con el protocolo |
| [Metodología](docs/research/methodology.md) | Selección del corpus, emparejamiento, presupuesto y amenazas a la validez |
| [Definiciones de métricas](docs/research/metrics.md) | Fórmulas, denominadores, costos y datos ausentes |
| [Plantilla del artículo](docs/research/results-template.md) | Tablas, figuras, tamaños de muestra y análisis de fallos |
| [Arquitectura y límites](docs/architecture/decisions.md) | Aislamiento, persistencia y decisiones de diseño |
| [Corpus y licencia](experiments/benchmarks/README.md) | Commit de CPython, contratos y piloto propio |
