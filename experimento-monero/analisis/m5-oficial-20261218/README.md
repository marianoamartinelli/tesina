# M6 — Evaluación y análisis de la tanda `m5-oficial-20261218`

Cierre del 2026-12-19. El dataset se generó desde los registros de las ocho corridas;
no se copiaron captures, streams, credenciales ni repositorios satélites.

## Resultado

- Cuatro nodos y cuatro planes; 16 pares evaluados en los nodos.
- Criterios del nodo: `c1` cumple 1/4; `c2`, `c3`, `c4` y `c5` cumplen 4/4.
  Se registraron 40 expulsiones de flujos (28 FIN y 12 RST) y 9 pares expulsados.
- Las ocho corridas son válidas según el orquestador; 6/8 quedan íntegras según la
  auditoría mecánica. Las dos marcadas se conservan en el dataset.
- La tanda no permite atribuir un efecto causal al sorteo de pares: hay una repetición
  por celda y cada nodo recibió pares distintos.

Las tablas completas están en `corridas.csv`, `nodos.csv`, `pares.csv`,
`hallazgos.csv` y `resumen.json`.

## Evaluación de los planes

La clave v2 quedó congelada el 2026-12-19 con 273 hechos, todos `verificado`; 131
provienen de las afirmaciones de los planes. La calificación final usa una sola clave y
valida que cada cita esté en su plan.

| Plan anónimo | Celda | Afirmaciones | Verdaderas | Falsas | Sin clave | Precisión | Cobertura |
|---|---|---:|---:|---:|---:|---:|---:|
| plan-1 | `plan-b-con-corpus-r1` | 368 | 274 | 11 | 83 | 0,9614 | 0,5531 |
| plan-2 | `plan-a-sin-corpus-r1` | 373 | 267 | 16 | 90 | 0,9435 | 0,5385 |
| plan-3 | `plan-b-sin-corpus-r1` | 268 | 191 | 11 | 66 | 0,9455 | 0,4652 |
| plan-4 | `plan-a-con-corpus-r1` | 367 | 269 | 12 | 86 | 0,9573 | 0,4945 |
| **Total** | — | **1.376** | **1.001** | **50** | **325** | **0,9524** | — |

Precisión = verdaderas / (verdaderas + falsas); `sin_clave` no entra en el denominador.
Cobertura = hechos de la clave tocados por afirmaciones de cada plan / hechos de la clave.
No se relajó la regla estricta de un único hecho para cubrir cada afirmación.

## Límites para la redacción

Los 325 casos `sin_clave` no son todos hechos de protocolo pendientes de verificar:
incluyen afirmaciones que bundlean datos que ningún hecho único cubre. Entre los casos
expresamente abiertos están la emisión y su saturación (`plan-1:A-279/A-280`), la altura
de emisión de cola (`plan-2:A-288`), algunos errores y límites de RPC, los bundles
`plan-2:A-287/A-328`, el resultado RandomX de los vectores y la errata `hf15` de
`H-tx-23`. No deben presentarse como verificados en la tesina. La clave no tiene hechos
`pendiente`; las salvedades son de las afirmaciones, no de la clave.

El control cruzado de tokens no coincide en ninguna corrida y no hay costos USD
verificados con precios de los modelos. La auditoría de integridad es mecánica y sus
sospechas requieren revisión humana.

## Comprobación

- `python3 -m pytest experimento-monero/evaluacion/plan/test_calificar.py \
  experimento-monero/evaluacion/test_consumo_integridad.py -q`: **37 passed**.
- `calificar.py calificar` terminó sin `--provisional`: los cuatro planes y todas sus
  citas y juicios quedaron validados contra la clave congelada.
- `m6.py --medir` regeneró las cinco tablas y `resumen.json` y guardó los JSON de cada
  corrida; una segunda ejecución sin `--medir` produjo archivos idénticos. Las cuatro
  filas de planes tienen métricas y `plan_provisional=False` con fecha `2026-12-19`.
