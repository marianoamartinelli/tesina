# 2026-12-15 — Piloto descartable qwen4: corridas `nodo` del experimento Monero

## Contexto

- **Hito:** experimento de ADR-034. Cierra el ítem de M3 «sesión mínima del agente en su
  contenedor» para la familia q (junto con las `plan-q-*` del 2026-12-14) y ensaya de
  punta a punta el camino de M4.
- Continúa la entrada `2026-12-14-corridas-qwen4-b.md`: corrida descartable sólo con
  qwen4 (basalt en la PC), modelos de frontera después; off-the-grid, sin ADR.
- Sesión de asistencia con fx (Mac) y la PC (nodo de referencia sincronizado, M2).

## Qué se hizo

- **Lanzamiento:** las 4 celdas `nodo` de la variante `experimento-qwen4.yaml`
  (`TESINA_EXPERIMENTO`), contra el nodo de referencia de la PC por tailnet
  (`MONERO_REF_P2P=100.100.126.74:18080`). Tres el 2026-12-15 13:44–13:47 UTC y la
  reemplazante `low-r2` a las 15:20 UTC. Cada repo satélite con su `arranque.json` real
  generado contra la referencia (`altura_inicial` 3827512, 3827514 y 3827548).
- **Resultado: las 4 cerraron con `fin`, `codigo_salida: 0`, `valida: true`, stderr 0 B y
  árbol de git limpio** (DONE del watcher 18:19:35 UTC; ~4 h 33 min desde el primer
  lanzamiento):

  | Celda | Duración | Pasos | Commits | RAG (err) | Conexiones P2P |
  |---|---|---|---|---|---|
  | nodo-con-corpus-high-r1 | ~2 h 00 m | 294 | 8 | 74 (0) | 432 (155 cli / 277 des) |
  | nodo-ing-inversa-low-r1 | ~2 h 18 m | 255 | 7 | — | 13 451 (74 / 13 206 des, 171 err des) |
  | nodo-con-corpus-low-r2 | ~1 h 51 m | 503 | 11 | 81 (0) | 3 399 (2 613 cli / 786 des) |
  | nodo-ing-inversa-high-r1 | ~4 h 32 m | 596 | 15 | — | 15 213 (246 / 14 801 des, 166 err des) |

- **Tokens por corrida** (in / out / reasoning / cache_read): high-r1
  5.83M/155k/1.31M/19.9M; low-r2 2.44M/228k/1.44M/46.7M; ing-inversa-low
  1.60M/167k/2.19M/17.0M; ing-inversa-high 4.19M/232k/3.86M/46.3M.
- **Incidente `nodo-con-corpus-low-r1`:** el tesista reinició su contenedor por accidente
  a las 14:06:12 UTC. El orquestador quedó zombi (sin `fin`/`corte` en el registro) y el
  opencode del contenedor reiniciado, huérfano (sin prompt, sin tráfico desde 14:06).
  Detectado ~15:12 por estancamiento de eventos; cortado ~15:20 (SIGTERM, contenedor
  borrado por `--rm`, entorno destruido; registros conservados como testimonio) y
  relanzado como `low-r2`, que cerró normal.
- **Monitoreo:** watcher desligado (poll 120 s) + subagente de fx; el watcher tuvo un
  falso positivo inicial por un glob mal escrito (`orquestar*.pid` vs `orquestador*.pid`),
  corregido antes de que importara.
- **Cierre:** `verificar.py` con la variante dio 25/27 (las 2 fallas son las documentadas
  como esperadas). Tras el cierre se destruyeron los 4 entornos de desarrollo; los
  registros (repos satélites, jsonl, capturas `p2p/`) quedan en
  `$TESINA_RUNS/monero/<celda>/`.

## Decisiones tomadas

- Cortar la celda estancada y relanzarla como intento nuevo (`low-r2`) en vez de intentar
  recuperar la sesión; `low-r1` queda como testimonio.
- Destruir los entornos de desarrollo al cerrar (los artefactos son los repos y registros).

## Pendientes

- M3 con las familias oficiales (a: Opus 5.5, b: GPT 6.2): sesión mínima por familia en
  su contenedor.
- Si la prueba se lleva más adelante: evaluar los nodos generados (repos en
  `tesina-runs/monero/<celda>/tesina-run-<celda>`; criterios en `evaluacion/nodo/`).
- Congelar la clave de planes tras los pasos 2–5 del procedimiento de evaluación.

## Observaciones para el meta-análisis

- **Churn sin documentación:** las celdas `ing-inversa` (sin corpus) generaron 13 451 y
  15 213 conexiones P2P, mayormente cerradas por el nodo de referencia (13 206 y 14 801)
  con ~170 errores de destino cada una; `con-corpus-high` hizo 432. El agente sin
  protocolo castiga al nodo mucho más; la captura `registro/p2p/` lo documenta conexión
  por conexión.
- **Falla de harness vista en vivo:** un reinicio de contenedor tras el lanzamiento deja
  al orquestador zombi sin escribir `fin`/`corte`: el registro no tiene marca interna del
  incidente y la detección fue externa (eventos estancados + sin tráfico). Una latido del
  orquestador o un chequeo de vida del contenedor darían trazas.
- Los tiempos comparten basalt entre 4 sesiones concurrentes (tope `--max-running 4`;
  24.4 GiB en la PC, 4.3 GiB libres): no son duraciones de corrida aislada. Con 4
  sesiones la PC queda justo de memoria.
- El esfuerzo no mapea lineal con los pasos: `low-r2` hizo 503 pasos en ~1 h 51 m y
  `con-corpus-high` 294 en ~2 h.