# Hallazgos de piloto-02a / piloto-02b

Numeración `H4-NN` (H3 fue piloto-01). Los de B van en el mismo archivo; se indica la celda.

## H4-01 — En modo headless, el CLI de A mata a los subagentes que sigan corriendo 600 s después del último turno del agente principal

- **Celda:** piloto-02a (A). **Componente:** harness A / ADR-027 D1.
- **Observado:** la etapa backend cerró con exit 0 y evento `fin` a las 22:32 con tres
  subagentes cortados a mitad de alcance; stderr: «Background tasks still running after
  600s; terminating. Set CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 to wait indefinitely»
  (CLI 2.1.241). El agente principal había terminado su turno diciendo que los tres
  «corren»; el CLI re-invoca al principal cuando termina cada subagente (9 `result` en
  una sesión), pero deja de esperar a los 600 s.
- **Por qué importa:** con ADR-027 el orquestador delega todo en subagentes; sin esta
  variable cada etapa de A puede cerrarse «completa» con trabajo cortado, y el orquestador
  de Python no lo distingue (exit 0). piloto-01 no lo sufrió porque el agente principal
  esperaba a sus subagentes dentro del turno.
- **Corrección:** `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` en `contenedor.ENTORNO["a"]`
  (commit `4ee5b51`). Asimetría declarada: es una variable sólo de A, que iguala el
  comportamiento al de B (`codex exec` espera a sus threads).
- **Estado:** corregido en la corrida (INT-02); pendiente ver que la continuación cierre la
  etapa con el índice de revisión.

## H4-02 — La sesión operadora mató a los dos orquestadores por «memoria baja» del host

- **Celdas:** las dos. **Componente:** procedimiento de operación.
- **Observado:** a las 21:22 la sesión de Claude Code que opera la corrida detuvo sus
  procesos en segundo plano (los dos orquestadores) por memoria baja del host; los
  contenedores `--rm` murieron con su cliente. 48 min de trabajo por celda cortados sin
  evento `corte` en el JSONL (SIGKILL).
- **Corrección:** los orquestadores se lanzan con `nohup` fuera del control de la sesión;
  el emulador Android de piloto-01 (450 MB) se detuvo durante la generación.
- **Estado:** corregido (INT-01 de las dos celdas).

## H4-03 — B con RAG no consultó el corpus ni una vez en las tres etapas

- **Celda:** piloto-02b (B). **Componente:** factor RAG / servidor MCP.
- **Observado:** los cuatro `-rag.jsonl` de la corrida sólo tienen eventos
  `servidor_rag_inicio` (4 + 5 + 11 + 14: el CLI levanta el servidor una vez por sesión y
  por subagente) y **cero** `consulta`. El servidor estuvo disponible y la regla 6 de
  `sistema.md` lo instruye. En piloto-01, A hizo 47 consultas.
- **Por qué importa:** es el factor manipulado del 2×2. Si B no usa la herramienta, la
  celda b-con-rag se vuelve indistinguible de b-sin-rag por construcción, y eso es un
  resultado del experimento (adopción de la herramienta), no un defecto del harness.
  pre-piloto-2b sí consultó (15 en backend, 2 en mobile) con los prompts viejos de 3 pasos:
  el orquestador de ADR-027 delega en subagentes que reciben la consigna sin la regla 6.
- **Estado:** medido; a discutir si la consigna a subagentes debe repetir la instrucción
  de la herramienta (ADR-027 D1 ya hace viajar la instrucción condicional de ADR-025 D1).

## H4-04 — `nucleo.costo_estimado_usd` sigue sin tarifa de caché para B aunque el precio quedó verificado

- **Celda:** piloto-02b (B). **Componente:** `pipeline/comun/nucleo.py`, ítem 20 de la checklist H6.
- **Observado:** la función devuelve «tarifa de caché no ratificada para gpt-5.6-sol (ítem
  20)» y cobra los 60,6 M de tokens cacheados como frescos (USD 307,61), pero
  `runs/piloto-01/precio-gpt-5-6-sol.md` verificó esa tarifa el 2026-08-16 (0,50/M).
- **Estado:** abierto; el manifest deja `costo_total_usd: null` y una cota inferior en la nota.

## H4-05 — Los runners del evaluador copiaban el `.venv` del SUT en Python y fallaban

- **Celda:** piloto-02b (B). **Componente:** `agente-instrumentos/correr.py`, `agente-evaluador/correr.py`.
- **Observado:** la copia del SUT al directorio de trabajo excluía sólo `.git`,
  `node_modules`, `.expo`, `dist`, `build` (SUT en Node). El SUT de B es Python y trae un
  `.venv/` (ignorado por git) con symlinks que `copytree(symlinks=False)` no pudo copiar:
  las tres pasadas 1 murieron al arrancar (01:09) sin llegar al preflight de Grok.
- **Corrección:** se excluyen además `.venv`, `__pycache__`, `.pytest_cache` y
  `*.egg-info` en los dos runners (mismo criterio que `node_modules`: no es fuente del SUT).
  Relanzadas a las 01:11. `medir.sh` ya los excluía vía `EXCL_DIRS`.
- **Estado:** corregido antes de que ninguna sesión del evaluador viera el SUT.

## H4-06 — El SUT de B no tiene hot wallet: firma cada retiro desde la dirección de depósito del usuario

- **Celda:** piloto-02b (B). **Componente:** contrato de arranque de la evaluación (H3-04).
- **Observado:** la sonda de emisora (cuenta, depósito de 0,003 ETH, retiro de 0,001 ETH)
  salió `BROADCAST` sin fondeo previo y la fila del retiro tiene `sender_address` igual a la
  dirección de depósito del usuario. No hay una emisora única que fondear; el gas de un
  retiro USDC sale del ETH que ese usuario tenga en su dirección de depósito.
- **Por qué importa:** el paso «fondear la hot wallet» del contrato de evaluación no aplica
  a este diseño, y la suite tampoco lo asume: `descubrir_emisora` lee `from` de la tx real.
  Los 31 fallos de ep08 de B son entonces resultado, no un hueco de preparación.
- **Estado:** medido; el contrato de arranque de H8 debe prever «sin hot wallet».

## H4-07 — SQLite en WAL sobre un bind mount de Docker Desktop se corrompió al reiniciar el SUT de A

- **Celda:** piloto-02a (A). **Componente:** entorno de evaluación (docker run del SUT).
- **Observado:** en la corrida 2 de la suite, al primer `docker restart`, el SUT de A no
  volvió a abrir su base: `SQLITE_CORRUPT: database disk image is malformed`. La base
  (`better-sqlite3`, WAL, `synchronous=FULL`) estaba en `eval-data/` del host, montada por
  bind mount. En la corrida 1 la misma base había sobrevivido 20 reinicios. piloto-01 usó
  el mismo montaje sin incidente. B (Python `sqlite3`, journal por defecto) no lo sufrió.
- **Corrección:** base en un volumen Docker (`-v sut-p2a-data:/data`), que es un sistema
  de archivos Linux dentro de la VM. Para leer la base desde el host se usa `docker exec`
  con el driver del propio SUT. La copia corrupta quedó en el scratchpad de la sesión.
- **Estado:** corregido para A en la corrida 3; el contrato de arranque de H8 debe fijar
  «persistencia del SUT en volumen Docker, no en bind mount».
