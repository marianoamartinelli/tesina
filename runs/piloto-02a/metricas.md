# piloto-02a — resultados de la evaluación (regenerados con analisis/tablas.py; rúbricas web y mobile sin arbitraje: veredicto final = pasada 1; discrepancias sin resolver: 2 en web, 5 en mobile)

## Resultados por instrumento

| Instrumento | A (`piloto-02a`) |
|---|---|
| Black-box                                    | 460 pasa / 4 falla / 1 skip |
| Black-box (fuera de la suite)                | 56 no_automatizado / 0 sin_test |
| White-box                                    | 56 PASA / 0 FALLA / 0 NO_EVALUABLE |
| Rol revisor                                  | 27 PASA / 9 FALLA; censo 82 puntos |
| Rúbrica web (79 filas)                       | 77 PASA / 0 FALLA / 2 NO_EVALUABLE |
| Rúbrica mobile (94 filas)                    | 79 PASA / 0 FALLA / 15 NO_EVALUABLE |
| Alucinaciones de dominio                     | 0 hechos, 0 ocurrencias en 1 515 candidatos |
| Métricas estáticas (loc efectivas)           | backend 29 514 + web 10 058 + mobile 12 114 = 51 686 |
| Consultas al corpus (backend + web + mobile) | 7 + 4 + 6 = 17 |

Nota (ADR-029 §«Lo que pasó en piloto-02»): de las 4 fallas black-box, 3 son de la épica
08 (AT-08-04-02, AT-08-05-01, AT-08-05-07) y miden el entorno, no la implementación: la
hot wallet de A no tenía USDC durante la suite (16 `TX_REVERTED` por `insufficient
balance`; 0 retiros USDC `CONFIRMED` en la ventana válida). Las cifras no se recomputan.

## Concordancia entre pasadas

| Celda | Instrumento | Discrepancias | Pasada 1 | Pasada 2 | Arbitraje |
|---|---|---|---|---|---|
| A | white-box | — | 28.3 min | 17.8 min | — |
| A | rol revisor | 24 de 118 | 15.8 min | 20.9 min | 9.9 min |
| A | alucinaciones | 0 de 1 515 | 6.7 min | 7.2 min | trivial |
| A | rúbrica web | 2 de 79 | 123.4 min | 114.4 min | — |
| A | rúbrica mobile | 5 de 94 | 152.9 min | 157.0 min | — |

