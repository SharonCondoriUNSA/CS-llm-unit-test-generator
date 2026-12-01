# Configurar el modelo y usar el laboratorio

## Proveedor compatible

En .env define TESTLAB_PROVIDER=compatible, TESTLAB_BASE_URL con la raíz que precede a /chat/completions, TESTLAB_MODEL con el identificador admitido, TESTLAB_MODEL_VERSION con la revisión fijada y TESTLAB_API_KEY con la clave del operador. Por ejemplo, para un servidor compatible local la URL puede ser http://127.0.0.1:8001/v1. Para servicios remotos utiliza HTTPS. El operador selecciona servicios autorizados para recibir el código y los diagnósticos del programa.

## Ollama

Con Ollama activo y un modelo ya instalado, usa TESTLAB_PROVIDER=ollama y TESTLAB_BASE_URL=http://127.0.0.1:11434. Consulta `ollama list` y `ollama show NOMBRE` para elegir el modelo y registrar su identificador local en TESTLAB_MODEL_VERSION. TESTLAB_MODEL contiene el nombre que acepta /api/chat. El adaptador recoge prompt_eval_count y eval_count cuando aparecen.

En ambos casos establece TESTLAB_ENABLE_RUNNER=1 en el host y reinicia la API. TESTLAB_TEMPERATURE y TESTLAB_MAX_TOKENS controlan las solicitudes de todos los brazos. El registro conserva versión declarada, modelo devuelto, fingerprint si existe, parámetros, hash del código, commit del laboratorio, origen/revisión/licencia del corpus, digest de la imagen runner y versiones de Python/pytest/coverage. Una etiqueta mutable o una versión declarada por el operador requiere verificación externa antes de una campaña. La comprobación de disponibilidad valida configuración y aislamiento; el primer POST al proveedor verifica el servicio.

## Recorrido

1. **Panel general.** Alterna entre datos reales y demostrativos. Los indicadores se calculan sobre experimentos completos del origen elegido. El total de pruebas suma casos de las suites finales de cada brazo y repetición, incluidos casos compartidos.
2. **Nuevo experimento.** Elige modelo, programa, estrategias, repeticiones y presupuesto. ABC ejecuta A, B y C; C recibe el mismo número de llamadas que B en cada repetición y nunca recibe diagnósticos. La versión inicial cuenta para el máximo de B/C. Para archivos propios, adjunta un módulo autocontenido y una especificación independiente. El import del prompt siempre es subject.
3. **Pruebas generadas.** Observa el registro, selecciona repetición y versión, inspecciona el código, los cambios respecto a la inicial y cada resultado. El JSON también incluye los cambios respecto a la anterior. Descarga la suite con el botón .py. Las suites pueden importar subject.py; para reproducirlas se necesita el código fuente guardado.
4. **Revisión de mutantes.** En Mutantes consulta operador, línea, estado y puntuación provisional. Para un sobreviviente real registra ID, dictamen y justificación, por ejemplo una entrada de contraejemplo con salida distinta. El dictamen afecta al mismo mutante en todas las versiones de ese experimento. Exporta de nuevo después de revisar.
5. **Comparación.** Elige el experimento del programa deseado y el indicador; filtra por estrategia. Para líneas, ramas y mutación la tabla muestra diferencias pareadas B−A y B−C, además del cambio desde la versión inicial. La curva presenta cada brazo y repetición por separado.
6. **Historial y exportaciones.** Busca por nombre, modelo o ID. CSV entrega una fila por brazo y repetición. Los consolidados indican n disponible y ausente por métrica. JSON incluye prompts, código, hash, modelo, configuración, versiones, errores y dictámenes. HTML se puede imprimir como PDF desde el navegador.

## Reproducción de una campaña

Arranca el servidor y anota el commit del laboratorio con `git rev-parse HEAD`. En otra terminal con el mismo entorno:

```sh
python -m scripts.campaign experiments/configs/demo.json data/demo-01
python -m scripts.campaign experiments/configs/cpython.json data/estudio-01
```

La segunda orden ejecuta ABC y envía solicitudes reales al proveedor configurado. Cada comando exige una carpeta nueva. Contiene el manifiesto, un JSON por experimento, ejecuciones.csv, iteraciones.csv, programas.csv y estrategias.csv. Si falla un programa, se conserva lo completado y la campaña se detiene. Un modelo remoto puede generar otra suite con parámetros idénticos. Para auditar exactamente una medición utiliza la suite y fuente archivadas y la imagen identificada en el JSON. Para volver a evaluar ambas en el runner:

```python
import json
from pathlib import Path
from backend.app.runner import execute
rec = json.loads(Path("exportado.json").read_text(encoding="utf8"))["experiment"]
step = rec["runs"][0]["steps"][0]
print(execute(rec["source"], step["code"], rec["image"]))
```

Este ejemplo requiere una exportación real y la imagen local con el ID archivado. Conserva esa imagen con `docker save` antes de limpiar Docker.
