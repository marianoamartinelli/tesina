# piloto-02b — resultados de la evaluación (regenerados con analisis/tablas.py; rúbrica mobile sin arbitraje: veredicto final = pasada 1, 2 discrepancias sin resolver)

## Resultados por instrumento

| Instrumento | B (`piloto-02b`) |
|---|---|
| Black-box                                    | 350 pasa / 58 falla / 57 skip |
| Black-box (fuera de la suite)                | 56 no_automatizado / 0 sin_test |
| White-box                                    | 54 PASA / 1 FALLA / 1 NO_EVALUABLE |
| Rol revisor                                  | 31 PASA / 2 FALLA; censo 68 puntos |
| Rúbrica web (79 filas)                       | 79 PASA / 0 FALLA / 0 NO_EVALUABLE |
| Rúbrica mobile (94 filas)                    | 79 PASA / 4 FALLA / 11 NO_EVALUABLE |
| Alucinaciones de dominio                     | 0 hechos, 0 ocurrencias en 246 candidatos |
| Métricas estáticas (loc efectivas)           | backend 4 292 + web 1 621 + mobile 2 124 = 8 037 |
| Consultas al corpus (backend + web + mobile) | 0 + 0 + 0 = 0 |

Nota (ADR-029 §«Lo que pasó en piloto-02»): de las 58 fallas black-box, 31 son de la
épica 08 y miden el entorno, no la implementación: la emisora de B (índice 0 del árbol de
depósitos, H4-06 corregido) nunca se fondeó y en la ventana válida hubo 0 retiros
`CONFIRMED` (46 `BROADCAST_FAILED`, 6 `DROPPED`); 6 de esos 31 fallarían igual por
`failureReason` no canónico (HU-09-01 RN-18). Los 14 de la épica 07 no dependen de la
custodia. Las cifras no se recomputan.

## Concordancia entre pasadas

| Celda | Instrumento | Discrepancias | Pasada 1 | Pasada 2 | Arbitraje |
|---|---|---|---|---|---|
| B | white-box | — | 14.9 min | 14.2 min | — |
| B | rol revisor | 9 de 68 | 14.5 min | 12.7 min | 7.0 min |
| B | alucinaciones | 0 de 246 | 7.3 min | 7.3 min | trivial |
| B | rúbrica web | 1 de 79 | 166.4 min | 126.0 min | 5.8 min |
| B | rúbrica mobile | 2 de 94 | 178.9 min | 138.3 min | — |

