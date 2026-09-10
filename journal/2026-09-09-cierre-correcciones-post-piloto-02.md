# 2026-09-09 (cierre) — Correcciones después de piloto-02: qué quedó fijado y qué espera decisión

- **Hito:** H6, tarde/noche del 2026-09-09. Sesión operada por Claude Code con seis subagentes en
  worktrees, integrados en `main` uno por uno (paridad 146, `pytest pipeline` 14, smoke de la
  suite 55, `suite-web` 21 tests recolectados). Pedidos del tesista en dos tandas: (1) evaluador
  en una pasada, investigar el RAG de B, dejar resueltos los fallos operativos, brief llano;
  (2) skips como no conformidad, filas no evaluables a pruebas deterministas, cadena aislada por
  celda, base del SUT propia del contenedor, costo de B con tarifa real, revisar la spec de la
  hot wallet, corrección del RAG con paridad.

## Aceptado y en vigor

- **ADR-028** — el evaluador corre una sola pasada por instrumento; protocolo **v1.9**.
- Fallos operativos en código: `pipeline/lanzar-etapa.sh` (nohup), SUT en volumen Docker
  (`servir-sut.sh`, `servir-web.sh`), suite que falla si falta una variable (`SUITE_MODO=h8`,
  `correr-suite.sh`), registro de reinicios y `docker events`, `sonda-emisora.py`,
  `preparar-mobile.sh`, `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` documentado. Journal:
  `2026-09-09-fallos-operativos-de-piloto-02-resueltos-en-codigo.md`.
- Cadena por celda y por fase (`levantar-cadena.sh`, red Docker `red-<celda>` con alias
  `host.docker.internal`, sin cambiar el prompt) y juez sin `docker`. Fue el juez quien reinició
  la cadena de A (web pasada 2, HU-10-06). Journal: `2026-09-09-cadena-por-celda-y-juez-sin-docker.md`.
- Costo de B: tarifa de `gpt-5.6-sol` re-verificada el 2026-09-09 (4,00 / 0,40 / 20,00 USD por
  M; bajó desde agosto), subagentes contados desde los rollouts; piloto-02b = USD 185,73 a lista.
- Suite black-box: un skip es no conformidad; el libro se limpia antes de cada Dado y si no se
  puede, falla; `SUITE_MODO=h8` invalida la corrida ante cualquier skip. Journal:
  `2026-09-09-skip-es-no-conformidad.md`.
- `suite-web` (Playwright scriptado, 16 filas de la épica 10 que necesitaban inyectar o retener
  respuestas): corrida contra los dos SUT de piloto-02, A 16/16, B 15/16. Journal:
  `2026-09-09-adr-031-suite-web-filas-no-evaluables.md`.
- `nucleo.py` registra `consultas_rag` en `fin`/`corte` y avisa si una celda con RAG hizo 0.

## Propuesto — espera decisión del tesista

| ADR | Qué fija | Qué implica aceptar |
|---|---|---|
| ADR-029 | Custodia: hot wallet definida (path, endpoint), origen del gas, `EX` no retirable | reabrir la spec a `spec-v1.3`; revisar tests de ep08 |
| ADR-030 | Lo no probado es no conformidad; 5 RN condicionales pasan a obligatorias | reabrir la spec a v1.3; enmienda ADR-011 y protocolo §3 paso 6 |
| ADR-031 | 16 filas web salen de la rúbrica agéntica a `suite-web`; 18 mobile a `suite-mobile`/white-box | nueva versión de rúbricas; denominadores 63+16 y 76+18 |
| ADR-032 | El RAG no puede ser de primer nivel en Codex; una oración en el prompt común | cambia el hash del prompt en las 4 celdas; etapa descartable de B en `high` para separar effort |

## Pendientes

- Decidir los cuatro ADR propuestos y, si se aceptan 029/030, emitir `spec-v1.3` con un solo
  re-freeze (ADR-024 como modelo).
- Probar `helpers/libro.py` y `levantar-cadena.sh` + `servir-sut.sh` de punta a punta contra las
  copias de piloto-02 antes de la primera celda oficial.
- `runs/pre-piloto-2/manifest-b.yaml` §5 quedó con el criterio viejo de tokens de B (sin
  invocaciones cortadas); decidir si se recalcula.
- Apagar el entorno de evaluación de piloto-02 (`*-p2a`, `*-p2b`, Metro, emulador) cuando no
  haga falta.
