# Protocolo experimental v1

**Pregunta primaria.** Para el mismo módulo Python, suite inicial y número de llamadas al modelo, ¿qué cambio en cobertura de ramas produce proporcionar retroalimentación de pytest/cobertura (B) frente a repetir generaciones directas (C)? Hipótesis nula: la diferencia pareada B−C en cobertura de ramas es cero. B−A es un contraste secundario que estima la diferencia frente a una generación directa. Congelar criterios de exclusión, presupuesto y plan de análisis antes de la campaña. Tratar M1–M8 como medidas complementarias.

## Selección y unidad experimental

El corpus contiene dos módulos de CPython 3.11.11 y uno propio, con 14 funciones públicas en total. Se seleccionaron módulos autocontenidos y deterministas con contratos públicos y variedad de estructuras de control. Conversión de colores incluye cálculo numérico y decisiones según el espacio de color. Ajuste de texto incorpora expresiones regulares, bucles, métodos y opciones. Se mide el módulo completo, incluyendo auxiliares y clases. Los 14 objetivos no constituyen 14 observaciones independientes. El corpus proviene de un único proyecto externo.

Incluir módulos Python que puedan importarse como subject en el entorno fijado, que admitan una prueba sin red y cuyo origen, licencia y revisión se puedan archivar. Excluir dependencias externas sin empaquetar, servicios remotos, estado persistente, recursos del sistema y fuentes sin permiso de uso. Registrar exclusiones y motivos antes de ver los resultados. Analizar el piloto por separado.

## Diseño pareado

1. Seleccionar la misma imagen, versión del modelo, temperatura, máximo de tokens y contrato para ambos brazos. Guardar el commit del laboratorio, el ID de imagen y la fuente con hash. Confirmar la revisión real del modelo donde el proveedor lo permita.
2. Para cada módulo realizar cinco repeticiones iniciales configurables. Cada repetición comienza con una solicitud independiente. El programa transmite implementación y especificación, con un nombre de importación constante. El contrato de un archivo subido lo proporciona el investigador.
3. En ABC, generar y evaluar una primera suite común. A finaliza. B recibe diagnósticos y cobertura en revisiones. C repite el prompt original sin diagnósticos ni suite previa. B y C comparten el call_id de la suite inicial y C recibe tantas llamadas adicionales como B haya usado; por tanto ambos brazos tienen igual presupuesto lógico en cada repetición. Los resultados de mutación quedan fuera del prompt. Registrar versiones, regresiones y nombres de pruebas desaparecidos.
4. Presupuesto máximo del manifiesto real: tres generaciones por brazo B/C, con hasta dos revisiones posteriores a la inicial y ocho mutantes por suite generada. Para los dos módulos incluidos y cinco repeticiones, ABC puede realizar hasta 50 solicitudes físicas al modelo y 400 ejecuciones de mutación. Las paradas tempranas de B también reducen el presupuesto de C para mantener la igualdad.
5. B termina al completar líneas, ramas aplicables y aprobación, al agotar versiones, o tras el número configurado de pasos sin superar la mejor tupla lexicográfica (líneas, ramas, válidas). En este criterio de parada una medida ausente cuenta temporalmente como cero. El registro estadístico conserva los ausentes. Se analiza la última versión, incluso si empeora.
6. Archivar todos los intentos y el estado del servicio. Repetir una ejecución por indisponibilidad técnica con ID nuevo y un motivo explícito. Separar interrupciones de proveedor/infraestructura, errores de prueba y discrepancias funcionales por investigar.

## Brazo C para controlar el presupuesto

La modalidad `ABC` ejecuta tres brazos dentro de cada repetición: A genera una suite directa; B reutiliza la suite inicial y entrega los diagnósticos/cobertura al modelo; C reutiliza esa misma suite inicial, pero sus solicitudes posteriores repiten el prompt original sin incluir resultados ni código previo. C recibe el mismo número de llamadas que B haya usado en esa repetición, incluidas las paradas tempranas de B. Así B−C compara la revisión guiada con nuevas generaciones directas a presupuesto de llamadas igualado; B−A estima la diferencia frente a una generación directa. Cada brazo informa llamadas lógicas y llamadas físicas únicas por `call_id`; la solicitud inicial compartida se identifica y no se cuenta dos veces al sumar el costo físico total de `ABC`.

`ABC` es el protocolo recomendado para el análisis principal. `AB` sigue disponible para replicar el diseño inicial y `A`, `B` o `C` permiten ejecuciones aisladas exploratorias. La comparación confirmatoria no debe mezclar configuraciones distintas ni interpretar C como búsqueda de la mejor suite: se analiza la última suite generada de cada brazo, no se selecciona retrospectivamente la que obtuvo mayor cobertura.

## Oráculos y adjudicación

Revisar las assertions contra el contrato público o un ejemplo independiente. En conversiones numéricas usar una tolerancia adecuada al dominio. Una aserción fallida abre una revisión manual de la suite y del módulo. Si se confirma un defecto, guardar entrada, resultado esperado, resultado observado y justificación. La tasa de tests aprobados nunca decide por sí sola si hay un defecto.

Para mutación, ejecutar primero una suite base completamente aprobada. Aplicar un solo operador AST por mutante. El orden es determinista en anchura y el prefijo presupuestado se mantiene entre A y B. Exigir el mismo número de casos recolectados para comparar. Una aserción fallida distingue el mutante. Revisar los sobrevivientes con argumentos semánticos o un contraejemplo independiente. Documentar desacuerdos entre las dos revisoras y conservar la decisión final en el historial.

## Análisis propuesto

- Identificar un par mediante ID del experimento, SHA-256 y repetición. Calcular B−C y B−A por par en puntos porcentuales. B−C es el contraste primario con llamadas igualadas; B−A es secundario. Los campos `paired_delta_*` se exportan para estas diferencias. En B sin A/C, el delta es exclusivamente intrabrazo.
- Reportar n completo y n ausente por métrica y programa, además de media, mediana, dispersión y distribución de diferencias. Los CSV automáticos proporcionan conteos, medias y medianas. Para intervalos de confianza, conservar el emparejamiento y remuestrear módulos como conglomerados cuando el corpus tenga tamaño suficiente.
- Reportar generaciones físicas únicas por call_id y el presupuesto que necesitaría cada brazo de forma independiente. Conservar por separado tokens de entrada/salida y tiempo de evaluación de mutantes.
- Visualizar la trayectoria por versión y el costo frente a la diferencia conseguida. Con solo dos módulos externos se justifica un análisis descriptivo. Dimensionar y congelar una muestra multiproyecto antes de una prueba confirmatoria.

## Amenazas a la validez

CPython puede estar en los datos de entrenamiento. Un prompt con implementación puede inducir al modelo a copiar defectos. La cobertura alcanzada depende del ámbito del módulo y pytest puede ejecutar código durante importación. La selección del prefijo de mutantes favorece operadores tempranos. Los timeouts, errores y no equivalentes pendientes pueden introducir sesgo de selección. Los cambios en un servicio remoto, carga concurrente y cachés afectan tiempo y generación. El brazo C controla el número de solicitudes, pero no elimina toda diferencia de cómputo: B ejecuta y analiza resultados entre llamadas y C no usa esa evidencia.
