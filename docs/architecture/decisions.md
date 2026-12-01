# Arquitectura y decisiones

El navegador consume la API FastAPI del mismo origen. Un único hilo de trabajo admite un experimento simultáneo. Cada evento guarda una instantánea transaccional en SQLite. Tras reiniciar, las tareas pendientes quedan como interrumpidas con sus resultados parciales. La interfaz vuelve a consultar el progreso mientras la ejecución sigue activa.

| Componente | Responsabilidad |
|---|---|
| backend/app/main.py, models.py y store.py | Validación, controles de origen/host, exclusión de trabajos simultáneos, persistencia y descargas |
| engine.py y llm.py | Presupuesto, primera suite compartida, solicitudes, extracción y registro de prompts y respuestas |
| runner.py y sandbox/ | Control de Docker desde el host y medición de código dentro del contenedor |
| mutations.py y mutators.py | Operadores AST, ejecución de copias y adjudicación de equivalencia |
| analysis.py y scripts/campaign.py | Resultados por repetición, agregados y exportaciones de una campaña |
| frontend/src | Configuración del estudio, seguimiento, inspección y comparación |

## Aislamiento y alcance

La API invoca la CLI Docker con una lista fija de argumentos y nombres de archivo constantes. Cada ejecución utiliza un contenedor Linux efímero fijado por ID, sin red, usuario 65534, todas las capacidades eliminadas, no-new-privileges, raíz de solo lectura, directorio de entrada de solo lectura y tmpfs de 32 MiB. El límite es una CPU, 256 MiB, 48 procesos y 128 descriptores. Pytest tiene 16 s de pared y la operación Docker 28 s. La salida del proceso está acotada. El socket Docker y la clave del proveedor quedan fuera de los contenedores. Las mutaciones se aplican a copias.

El proceso de la API necesita acceso al daemon local y ese acceso es privilegiado. El despliegue está diseñado para un puesto de investigación de un solo operador sobre loopback. Compose ejecuta la aplicación demostrativa sin acceso al daemon. Para código de terceros se requiere un host de evaluación administrado y actualizado. Una suite hostil puede interferir con pytest o coverage dentro de su propio contenedor. Las mediciones requieren inspección cuando el participante controla el código. No se ha realizado una auditoría independiente de seguridad.

El paralelismo se limita a un worker para evitar interferencias experimentales y mantener simple la recuperación. El historial y las exportaciones contienen código y prompts completos. La base es local y carece de cifrado propio, control multiusuario y eliminación automática.

## Decisiones

- SQLite con la biblioteca estándar guarda el registro jerárquico completo como JSON. Las exportaciones relacionales se obtienen por ejecución; para un volumen mayor harían falta paginación y consultas indexadas por métrica.
- La primera generación compartida reduce variabilidad entre A/B. call_id permite deduplicar costos físicos.
- El motor de mutación propio emplea comparación, suma/resta y and/or. Permite fijar el orden y aislar cada mutante. Su cobertura de operadores es menor que la de sistemas especializados.
- La demo utiliza un proveedor de fichas identificado. Los valores de cobertura de esas fichas son ilustrativos. Las pruebas de integración de Linux sí ejecutan pytest y coverage sobre un programa conocido dentro de Docker.
