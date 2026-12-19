# 2026-12-19 — Cierre de M6 y preparación de M7

Queríamos terminar la evaluación de los cuatro planes y dejar el dataset de M6 listo para
la redacción. Aplicamos la revisión estricta, recalculamos las métricas y regeneramos M6:
la clave v2 tiene 273 hechos verificados y el resultado final es 1.001 verdaderas, 50
falsas y 325 `sin_clave`. M7 puede comenzar; las salvedades de la síntesis de M6 deben
acompañar lo que todavía no está verificado.

## Qué se hizo

- Se revisaron las 593 filas del paquete y siete correcciones externas explícitas. Se
  aplicó la regla de un hecho único para `verdadera`; `falsa` sólo con contradicción
  explícita y `sin_clave` cuando falta cobertura. No se relajó la regla de bundles.
- La clave v2 quedó congelada el 2026-12-19: 273 hechos, todos `verificado`, incluidos
  131 entradas de origen `afirmacion`. La v1 del 2026-12-17 se preservó.
- `calificar.py` validó las cuatro extracciones, citas y juicios sin modo provisional.
  Precisión por plan: 0,9614 / 0,9435 / 0,9455 / 0,9573 (plan-1…4).
- `m6.py --medir` regeneró `corridas.csv`, `nodos.csv`, `pares.csv`, `hallazgos.csv` y
  `resumen.json`. Las cuatro filas de planes quedan unidas a sus celdas y marcadas
  `provisional=False`.
- Las pruebas de calificación y consumo/integridad pasaron: **37 tests**.

## Resultados de M6

Los cuatro nodos cumplen `c2`–`c5`; sólo uno cumple `c1`. Hay 16 pares, 9 expulsados y
40 expulsiones de flujos. Las ocho corridas son válidas según el orquestador y 6/8 son
íntegras según la auditoría mecánica; las dos marcadas se conservan. Con una repetición
por celda y pares distintos por nodo no se identifica un efecto causal del sorteo.

La tabla de métricas y los límites están en
[`experimento-monero/analisis/m5-oficial-20261218/README.md`](../experimento-monero/analisis/m5-oficial-20261218/README.md).

## Pendientes para la redacción

Los 325 `sin_clave` no son todos pendientes de verificación: muchos son bundles que la
regla estricta no permite cubrir con un hecho único. Quedan abiertos, entre otros, los
casos de emisión y saturación, la altura de emisión de cola, algunos errores RPC, los
bundles `plan-2:A-287/A-328`, el resultado RandomX de los vectores y la errata `hf15` de
`H-tx-23`. No deben convertirse en afirmaciones verificadas sin evidencia nueva o una
decisión explícita del tesista.

También quedan como limitaciones el control cruzado de tokens, que no coincide en las
ocho corridas, y la ausencia de costos USD verificados con precios de los modelos.

## Observaciones para el metaanálisis

Las dos delegaciones de re-juicio fallaron; la reconciliación se hizo manualmente y sus
criterios quedan registrados en los informes de `evaluacion/plan/resultados/`. La
revisión detectó contradicciones que la primera pasada no capturaba (timestamp, génesis,
Merkle, `support_flags`, RPC y clawback), por lo que la regla estricta y la revisión de
fuentes primarias son parte del resultado, no sólo un detalle de formato.
