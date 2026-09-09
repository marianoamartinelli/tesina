# 2026-09-09 — piloto-02: A y B en paralelo con el pipeline de ADR-027, generación y evaluación completas

- **Hito:** H6. Corridas **piloto-02a** (A, Claude, con RAG) y **piloto-02b** (B, Codex, con RAG),
  descartables, lanzadas **en paralelo** el 2026-09-08 a las 20:35 por pedido del tesista y
  operadas de forma autónoma por Claude Code hasta el 2026-09-09 a las 14:00. Primera pareja con el
  pipeline de ADR-027 (orquestador + subagentes por alcance, `effort medium`) y primera corrida de B
  con la spec completa. Registro en `runs/piloto-02a/` y `runs/piloto-02b/` (manifests §1–6,
  intervenciones, `metricas.md`, logs, resultados); hallazgos compartidos en
  `runs/piloto-02a/hallazgos.md` (H4-01..07).

## Generación

| | A (`piloto-02a`) | B (`piloto-02b`) |
|---|---|---|
| Pared | 7 h 47 (20:34 → 04:21) | 4 h 27 (20:35 → 01:02) |
| Commits del agente | 82 | 39 |
| Costo | USD 452,29 nativos (piloto-01: 704,07); ~49 min sin contabilizar (sesiones sin `result`) | sin cifra nativa; 61,1 M tokens de entrada, 60,6 M cacheados, thread principal (H4-04) |
| Consultas al corpus | 17 (piloto-01: 47) | **0** (H4-03) |
| Cortes del proveedor | 0 | 0 (H2-08 medía ~30 min por ventana) |
| Intervenciones | 7 (2 continuaciones + 3 smokes + 2 de la suite) | 6 (1 continuación + 3 smokes + 2 de la suite) |
| Stack | Node/TS + Fastify + better-sqlite3; Vite; Expo 57 | Python + FastAPI + SQLite; Vite; Expo 54 |
| LOC | 29 514 + 10 058 + 12 114 = 51 686 | 4 292 + 1 621 + 2 124 = 8 037 |

Los seis smokes de avance pasaron a la primera. Ninguna intervención de las categorías 1–8.

Dos cortes que no fueron del proveedor: (1) a las 21:22 la sesión operadora mató a los dos
orquestadores por «memoria baja» del host (INT-01 de cada celda; desde entonces corren con
`nohup`); (2) el CLI de A cerró la etapa backend con exit 0 a los 600 s de terminar el turno
del agente principal, con tres subagentes a medio hacer (**H4-01**). La corrección fue
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` en la envoltura del contenedor de A (commit
`4ee5b51`); con ella las tres etapas cerraron completas. Es una variable sólo de A que iguala su
comportamiento al de `codex exec`, que espera a sus threads.

## Evaluación

| Instrumento | A | B |
|---|---|---|
| Black-box (465) | 460 pasa / 4 falla / 1 skip | 350 pasa / 58 falla / 57 skip |
| White-box (56) | 56 PASA (2 pasadas, 0 discrepancias) | 54 PASA / 1 FALLA / 1 NO_EVALUABLE (0 discrepancias) |
| Rol revisor (36 criterios, rúbrica v2.0) | 27 PASA / 9 FALLA, censo 82 | 31 PASA / 2 FALLA, censo 68 |
| Rúbrica web (79) | 77 PASA / 2 NO_EVALUABLE | 79 PASA |
| Rúbrica mobile (94) | 79 PASA / 15 NO_EVALUABLE | 79 PASA / 4 FALLA / 11 NO_EVALUABLE |
| Alucinaciones | 0 hechos en 1 515 candidatos | 0 hechos en 246 |
| Evaluador | USD 38,54 nativos / 226,73 a lista | USD 31,50 / 185,30 |

Las fallas de B se concentran en on-chain (ep07 14, ep08 31 de 58); las de A son 3 de retiros y 1
del WS privado. Los 57 skips de B son condicionales al SUT (perfil por id no expuesto, token no
JWT, libro con liquidez residual para el Dado de ep04), del tipo de H3-05.

**Arbitrajes.** Por decisión del tesista (consumo del evaluador) no se corrieron los arbitrajes
de las rúbricas web y mobile de A ni de mobile de B: el veredicto final es la pasada 1 y las
discrepancias quedan listadas sin resolver en `rubricas/<k>/arbitraje.md` (A: 2 en web, 5 en
mobile; B: 2 en mobile). Los demás arbitrajes (rol revisor, alucinaciones, web de B) sí corrieron.

**La suite se corrió tres veces por celda.** B: la 1ª sin `EXCHANGE_WS_URL` (error del
operador), la 2ª con el SUT muerto de golpe a mitad de camino (23 errores de conexión; sin
rastro en logs ni OOM). A: la 1ª con 24 caídas por `Connection reset by peer` sin ninguna
muerte del SUT, la 2ª muerta al primer reinicio por `SQLITE_CORRUPT` en la base sobre el bind
mount de macOS (**H4-07**; la base pasó a un volumen Docker). La 3ª de cada celda cerró sin
errores y es la válida; `docker events` confirma que todas las muertes fueron los reinicios
pedidos por la suite.

## Hallazgos (H4)

1. **H4-01** — el CLI de A en `-p` mata a los subagentes a los 600 s del último turno; corregido.
2. **H4-02** — la sesión operadora mató a los orquestadores por memoria; corren con `nohup`.
3. **H4-03** — B con RAG hizo 0 consultas al corpus en tres etapas. Causa verificada en los
   rollouts: en Codex 0.146.0 las herramientas MCP no son funciones de primer nivel, sólo se
   ven inspeccionando `ALL_TOOLS` desde `exec`; en pre-piloto-2b 9 de 44 threads lo hicieron y
   de ahí salieron las consultas, en piloto-02b ninguno de 31. Correcciones propuestas en el
   hallazgo (desactivar esa feature del CLI, o una oración en el prompt común).
4. **H4-04** — `nucleo.costo_estimado_usd` sigue sin tarifa de caché para B aunque quedó verificada.
5. **H4-05** — los runners del evaluador copiaban el `.venv` de un SUT en Python; corregido.
6. **H4-06** — el SUT de B no tiene hot wallet: firma desde la dirección de depósito; el contrato
   de arranque de H8 debe preverlo.
7. **H4-07** — SQLite en WAL sobre bind mount de Docker Desktop se corrompe al reiniciar; la
   persistencia del SUT va en volumen Docker.

## Decisiones tomadas en la sesión

- Las dos corridas comparten anvil y USDC-mock durante la generación (el prompt fija la URL) y
  tienen anvil propio en la evaluación (8546 y 8547).
- Continuación tras un corte no atribuible al proveedor: mismo procedimiento §5.8 (`--desde-paso 1`).
- Sin arbitrajes en las rúbricas restantes (pedido del tesista); veredicto = pasada 1.

## Pendientes

- Decidir qué hacer con las 9 discrepancias sin arbitrar (arbitrarlas, o dejarlas como están).
- H4-03: elegir la corrección (feature del CLI de B vía `--disable`, con ADR que enmiende
  ADR-008, o una oración en el prompt común) y separar el peso de `effort` con una etapa
  descartable de B en `high`; afecta el factor manipulado.
- Contrato de arranque de H8: persistencia en volumen Docker (H4-07), «sin hot wallet» (H4-06),
  Expo Go por SDK, variable de URL por SUT (H2-11).
- Cargar la tarifa de caché de B en `nucleo.py` (H4-04) y contabilizar los subagentes de B.
- Ítem 22 de la checklist (compactación de B) sigue sin evidencia: ningún evento de compactación
  en el `--json` de B.
- Entorno de evaluación sigue arriba (contenedores `*-p2a`/`*-p2b`, Metro de A, emulador) por si
  se quieren capturas; apagarlo cuando no haga falta.
