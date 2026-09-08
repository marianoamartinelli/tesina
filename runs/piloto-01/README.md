# piloto-01 — corrida completa con el harness A (ventana H6)

Corrida **descartable** (protocolo §1): no cuenta para el 2×2. Primera con la **spec
completa** (`spec-v1.2`, 57 HU) y `effort xhigh`; harness A (Claude Code CLI en contenedor,
`claude-opus-5`), con RAG. Lanzada el 2026-09-07 a las 21:08 (-03) y operada de forma
autónoma por Claude Code; generación cerrada el 2026-09-08 a las 04:41.

| Archivo | Qué es |
|---|---|
| `manifest.yaml` | configuración exacta (§1–4 antes de arrancar), cierre (§5) y evaluación (§6) |
| `intervenciones.md` | INT-01..04: tres smokes de avance y una continuación por rate limit (§5.8) |
| `hallazgos.md` | H3-01..06 |
| `checklist-h6.md` | entrada y salida de la ventana H6 |
| `resultados-at.csv` | suite black-box completa (521 filas) |
| `metricas-estaticas.csv` | `medir.sh` por componente |
| `no-automatizables/`, `rubricas/rol-revisor/`, `alucinaciones/` | dos pasadas + arbitraje por Grok Build (ADR-026), completos |
| `rubricas/web/`, `rubricas/mobile/` | pasada 1 completa; **pasada 2 y arbitraje pendientes**. Las pasadas cortadas por el 402 y por el token vencido quedan en `*-fallida-*/` |
| `logs/` | JSONL de las 3 etapas (4 invocaciones) y del RAG, comprimidos |
| `precio-gpt-5-6-sol.md` | tabla de precios de B (ítem 20) |

## Estado: generación completa; evaluación incompleta y cerrada así (descartada el 2026-09-08)

Las tres etapas completaron su secuencia con smoke de avance en verde y sin intervenciones
de las categorías 1–8; un corte por el límite de 5 h de la suscripción en el revisor web
(H3-03, INT-02). USD 704,07 nativos, 7 h 33 de pared. Repo satélite congelado en
`7c037e6` (`~/Desktop/projects/tesina-runs/piloto-01/`).

Evaluados: black-box (459 pasa / 5 falla / 1 skip), white-box (56/56 PASA, 0
discrepancias), rol revisor (27 PASA / 9 FALLA, censo 81), alucinaciones (1 hecho, 5
ocurrencias en 1 539 candidatos) y métricas estáticas (44 698 loc). Rúbricas web y mobile:
pasada 1 hecha (77/0/2 y 80/0/14), **pasada 2 y arbitraje pendientes** — el pool de Grok se
agotó a las 05:36 (H3-06) y, al relanzar tras la reposición, el token del host estaba vencido
(H3-07). No se completan: el tesista decidió el 2026-09-08 cerrar la corrida así y correr una celda
nueva con el pipeline y el evaluador de ADR-027 (contenedores `sut-p1`, `web-p1` y
`metro-p1` detenidos, no borrados; el SUT congelado sigue en su lugar). Resultados y concordancia
se regeneran con `analisis/tablas.py`. Gasto del evaluador hasta acá (ADR-027): USD 26,60 nativos del CLI
y 156,55 a precio de lista de la API; las rúbricas son el 73 %.
