# Plantilla de resultados para el artículo

## Campaña con LLM: pendiente

La campaña real aún no se ha ejecutado y queda pendiente porque el espacio disponible en el equipo no alcanza para alojar los modelos y artefactos de la evaluación. Antes de iniciarla, confirmar almacenamiento suficiente o preparar un destino con espacio, fijar el proveedor/modelo y congelar la muestra, parámetros, repeticiones y protocolo. No incluir resultados numéricos hasta completar las ejecuciones. Las fichas de demostración y verificaciones de la plataforma no son evidencia de la hipótesis. Para el análisis comparativo principal, ejecutar `ABC` y archivar el manifiesto, JSON y CSV.

## Ficha de replicación

Registrar commit del laboratorio, revisión y licencia de los programas, identificador y revisión del modelo, fecha y región del servicio, imagen del runner, versiones de Python/pytest/coverage, contrato, parámetros de generación, criterio de parada, límite de mutantes y número de repeticiones. Adjuntar manifiesto y JSON de cada ejecución, junto con los dictámenes sobre equivalencia y defectos.

## Tabla I · Muestra y disponibilidad

| Programa y SHA | Brazo | Repeticiones previstas / completas | Suites con error de colección | Timeouts | M3 disponible / pendiente |
| Por completar | | | | | |

## Tabla II · Efecto y costo por programa

| Programa | Indicador (unidad) | A media / mediana | B media / mediana | C media / mediana | B−C pareada | B−A pareada | Pares válidos |
|---|---|---|---|---|---|---|---|
| Por completar | Cobertura de ramas (%) | | | | | | |
| | Cobertura de líneas (%) | | | | | | |
| | Mutación (%) | | | | | | |
| | Válidas / aprobadas (%) | | | | | | |
| | Tiempo (s), llamadas y tokens | | | | | | |

Usar ejecuciones.csv y programas.csv. Informar mutantes detectados, sobrevivientes, equivalentes, inconclusos y timeouts. Expresar las diferencias entre porcentajes en puntos porcentuales. Calcular los deltas sobre cada par completo antes de resumirlos.

## Figuras

1. Cobertura y M3 finales por programa y estrategia. Mostrar observaciones individuales y n disponible; indicar las medidas pendientes.
2. Evolución de líneas y ramas contra versión dentro de cada repetición usando iteraciones.csv. Trazar líneas separadas para cada par.
3. Diferencias pareadas B−A y B−C por repetición frente a tiempo o tokens. Señalar los máximos presupuestados y los criterios de finalización alcanzados.

## Análisis cualitativo

Para cada caso importante documentar ID, repetición, suite, error, contrato independiente, entrada, dictamen y evidencia. Separar error de infraestructura, error de prueba y defecto confirmado. Describir cambios que eliminen casos o debiliten assertions. Concluir según los datos medidos, la incertidumbre y las limitaciones de la muestra.
