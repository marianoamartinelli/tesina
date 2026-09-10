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

- **Celda:** piloto-02b (B). **Componente:** factor RAG / servidor MCP / forma en que
  Codex expone las herramientas MCP.
- **Observado:** los cuatro `-rag.jsonl` tienen 34 `servidor_rag_inicio` (4 + 5 + 11 + 14)
  y **cero** `consulta_rag`; los 31 rollouts de `sesiones-codex/` (4 threads principales
  + 27 hijos con `parent_thread_id`) no tienen ningún `mcp_tool_call_end` ni mencionan
  `consultar_corpus`. A hizo 17 consultas en piloto-02a, **todas desde subagentes**
  (`parent_tool_use_id` no nulo en las 17 `tool_use mcp__corpus__consultar_corpus`; el
  agente principal, 0). pre-piloto-2b (2026-09-07) hizo 17 con la **misma imagen**
  (`agente_b` `sha256:d15e8712…`, CLI 0.146.0 adentro; el host tiene 0.153.4), el mismo
  `sistema.md` (sha `b2732f2c…` en los dos logs) y los mismos flags salvo `effort`
  (`high` → `medium`, ADR-027 D2) y el prompt de rol (`prepiloto/roles/implementador.md`,
  que no menciona la herramienta, → `orquestador.md`, que la repite en sus dos bloques).
- **Por qué importa:** es el factor manipulado del 2×2. Si B no usa la herramienta, la
  celda b-con-rag es indistinguible de b-sin-rag por construcción. 8 de los 31 threads
  tienen BIP-39/32/44, EIP-55/155 o keccak en sus llamadas a `exec` (código y comandos):
  trabajaron esos estándares sin consultar.
- **Causa (verificada en los rollouts).** En este modo de Codex (`multi_agent_version: v2`,
  herramienta `exec` con runtime JS), las herramientas MCP **no son funciones de primer
  nivel**: la única forma de llamar `consultar_corpus` es
  `tools.mcp__corpus__consultar_corpus(...)` dentro de `exec`, y la única forma de saber
  que existe es inspeccionar `ALL_TOOLS` desde `exec`. Evidencia: en los 75 rollouts de
  las dos corridas no hay ningún `function_call` con nombre `mcp__…`; las 23
  `mcp_tool_call_end` de pre-piloto-2b tienen `call_id` con prefijo `exec-` (17 `Ok` = las
  17 `consulta_rag` del log). En pre-piloto-2b, 9 de 44 threads corrieron un
  `ALL_TOOLS.filter(/BIP|EIP|ERC|on-chain|standard/i …)` (6 principales, 3 hijos) y
  encontraron la herramienta con su descripción de `etapas.yaml`; los 13 threads que
  consultaron son ésos o hijos (forks con historia completa) de uno de ésos. En piloto-02b,
  **ningún** thread inspeccionó `ALL_TOOLS`. La regla 6 de `sistema.md` dice «si entre
  tus herramientas hay una…»: en B, la herramienta no está a la vista; hay que ir a
  buscarla, y a `effort medium` con el prompt de orquestador nadie fue.
  - Descartado: que los hijos no hereden el MCP. Cada hijo arranca su propio servidor
    (un `servidor_rag_inicio` por thread) y en pre-piloto-2b 7 hijos lo llamaron.
  - Descartado: versión, flags o imagen distintos entre corridas (manifests §3 y
    `session_meta.cli_version` de los rollouts).
  - Descartado: que la consigna a los hijos vaya sin la instrucción. Los hijos son forks
    del padre con su historia completa, así que llevan `sistema.md` (regla 6) en su
    mensaje `developer` (rollout hijo `…00-25-32`, ítem 4). El texto de la consigna en sí
    **no es recuperable**: Codex lo persiste como `encrypted_content` en el rollout y no lo
    emite en `--json`. Que el orquestador haya copiado la regla 3 de los bloques es
    plausible, no verificado.
  - Sin separar: cuánto pesa `effort` (`high` → `medium`) y cuánto el cambio de prompt de
    rol. Con estos logs no se distingue. La prueba que los separa es una etapa descartable
    de B con RAG en `effort high` y el prompt de orquestador: si consulta, es el effort.
- **Corrección propuesta (no implementada; no es un bug de flag ni de ruta del harness).**
  Dos opciones, con su costo:
  1. *Harness B, sin tocar el prompt.* Ver si la *feature* de Codex que envuelve las
     herramientas en el runtime `exec` se puede desactivar con `--disable` (como `apps`,
     `browser_use`, `computer_use` en `FEATURES_DESACTIVADAS`), para que
     `consultar_corpus` sea una función de primer nivel como en A. Requiere una sesión de
     control en la imagen (`codex features list` y un `codex exec` mínimo con el MCP):
     costo de tokens marginal, más un ADR que enmiende ADR-008 declarando la asimetría
     (A ya expone la herramienta directamente; esto igualaría a B). Si la *feature* no es
     desactivable, la opción cae.
  2. *Prompt, byte-idéntico en las 4 celdas (ADR-027 D1).* Una oración en la regla 6 de
     `sistema.md` y en las reglas 3 de los dos bloques de `orquestador.md`, del tipo «antes
     de decidir que no la tenés, revisá la lista completa de herramientas disponibles,
     incluidas las que sólo se listan desde tu entorno de ejecución». Es vendor-neutral en
     la letra pero sólo cambia algo en B; queda declarado como ajuste al factor, no al
     modelo. Costo: cero tokens; toca el prompt antes de las corridas oficiales.
- **Seguimiento (2026-09-09).** La opción 1 se verificó sin llamar al modelo y **cae**:
  ningún flag ni `-c` de 0.146.0 (ni de 0.153.4) saca la herramienta MCP de `exec`, y
  reemplazar el catálogo del modelo la deja diferida detrás de `tool_search`. ADR-032
  (propuesto) lleva la opción 2 con el diff exacto, más el conteo de `consultas_rag` en el
  evento `fin` con aviso al operador (implementado) y la etapa descartable que separa
  prompt de effort.
  No hacer nada también es una opción: el resultado sería «B con esta configuración no
  adopta la herramienta», que es un hallazgo del experimento y deja la celda b-con-rag sin
  contraste real con b-sin-rag.
- **Estado:** causa verificada (exposición de la herramienta en Codex + nadie la buscó);
  pendiente decidir entre las dos correcciones y correr la prueba de `effort` si se quiere
  el dato.

## H4-04 — `nucleo.costo_estimado_usd` sigue sin tarifa de caché para B aunque el precio quedó verificado

- **Celda:** piloto-02b (B). **Componente:** `pipeline/comun/nucleo.py`, ítem 20 de la checklist H6.
- **Observado:** la función devuelve «tarifa de caché no ratificada para gpt-5.6-sol (ítem
  20)» y cobra los 60,6 M de tokens cacheados como frescos (USD 307,61), pero
  `runs/piloto-01/precio-gpt-5-6-sol.md` verificó esa tarifa el 2026-08-16 (0,50/M).
- **Estado:** cerrado el 2026-09-09. Tarifa de caché cargada en `nucleo.py`; la tabla entera
  se re-verificó ese día contra la página de OpenAI y había bajado (4,00 / 0,40 / 20,00;
  `precio-gpt-5-6-sol.md` §6). `analisis/tablas.py` estima ahora el costo de B desde los
  rollouts (principal + subagentes, tramo largo por request): piloto-02b, USD 185,73 en
  manifest §5. Los subagentes aportan 3,8x la entrada del principal (289,9 M contra 75,6 M).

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
- **Estado:** medido; la lectura de arriba era errónea (corrección debajo). El contrato de arranque de H8 ya no prevé «sin hot wallet»: la emisora se lee de `GET /api/v1/hot-wallet` (HU-06-05, `spec-v1.3`) y su fondeo verificado es precondición dura de la suite (ADR-029 D6; protocolo v1.10 §3 paso 6.1).
- **Corrección (2026-09-09, [ADR-029](../../decisiones/ADR-029-custodia-hot-wallet-gas-y-fees-en-la-spec.md)):** B sí tiene una emisora única: `hot_wallet_index = 0` del mismo árbol de depósitos (`exchange/onchain_withdrawals.py`, líneas 62 y 184), que coincidió con la dirección de depósito de la sonda porque su cuenta fue la primera de la base (`address_index = 0`): la sonda confundió la emisora con la dirección de depósito de su propia cuenta. Los 86 retiros con `sender_address` de `eval-data/exchange.db` salen de esa misma dirección `0x1aE72fa7…3EC60`. Clasificada como «sin hot wallet», nunca se fondeó (su único ETH fue el resto del depósito de 0,003 ETH de la sonda): en la ventana válida de la corrida (02:16–03:03 -03, INT-06), 46 `BROADCAST_FAILED` (26 ETH, 20 USDC), 6 `DROPPED`, 1 `USER_CANCELLED`, **0 `CONFIRMED`**. El párrafo «Por qué importa» de arriba queda invertido: los 31 fallos de ep08 de B son hueco de preparación, no resultado.
- **Clasificación de las fallas (ADR-029 §Clasificación):** los 31 fallos de ep08 de B y los 3 de ep08 de A (emisora de A sin USDC durante la suite: 16 `TX_REVERTED` por `insufficient balance`) son de entorno, no de la spec ni del SUT; 6 de los de B tienen además una violación latente (`DROPPED`/`REVERTED` en vez de `TX_DROPPED`/`TX_REVERTED`, HU-09-01 RN-18); los 14 de ep07 de B no dependen de la custodia.
- **Re-corrida diagnóstica de ep08 con la hot wallet fondeada (2026-09-09/10; [`re-corrida-ep08/`](re-corrida-ep08/README.md) y [`../piloto-02b/re-corrida-ep08/`](../piloto-02b/re-corrida-ep08/README.md); sólo `tests/test_ep08_*.py`, sin `SUITE_MODO=h8`, emisora fijada por `SUITE_HOT_WALLET_ADDRESS` porque los SUT de `spec-v1.2` no tienen `GET /hot-wallet`):** A pasa de 55 pasa / 3 falla a **57 / 1**: las 3 fallas de entorno desaparecen y la única nueva (AT-08-04-04, `FAILED` a los 20,1 s < 25 s) es por la cadencia de `spec-v1.3` (ADR-030 R4/R5). B pasa de 27 / 31 a **41 / 17** (intento 2, con el nonce de `anvil-p2b` realineado al persistido del SUT; el intento 1, 35 / 23, midió una cadena recreada bajo nonces persistidos): 14 fallas originales pasan, ninguna retrocede, y de las 17 restantes 14 son un defecto del SUT que la emisora sin fondos ocultaba —tras un `BROADCAST_FAILED` no reutiliza el nonce (HU-08-03 RN-3, INV-6) y las txs siguientes quedan encoladas—, 1 la cadencia nueva (AT-08-04-04) y 2 causas de la corrida (`RATE_LIMITED`, carrera de observación en AT-08-01-12b). La violación latente de clase 1 (`failureReason` no canónico) **no se observa en la API**: AT-08-05-06 (`TX_DROPPED`) pasó y AT-08-01-12b recibió `TX_REVERTED`; la base guarda `DROPPED`/`REVERTED` y el SUT traduce al serializar. Confirmado para las dos celdas.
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
- **Estado:** corregido para A en la corrida 3. Verificado el 2026-09-09: `sut-p2a` corre
  con `/data` en el volumen `sut-p2a-data` (`docker inspect`: el único bind mount es
  `eval-copia -> /repo`); `servir-sut.sh` sólo crea así el contenedor y el contrato del
  entorno lo fija como regla 3 («Reglas de aislamiento»: almacenamiento propio del
  contenedor, nunca bind mount).

## H4-08 — Dos fuentes de «no medido» que la corrida oficial tiene que cerrar: skips por libro residual en B y filas NO_EVALUABLE por límites del entorno

- **Celdas:** las dos. **Componente:** suite black-box (ADR-011, `skip = 0`) y rúbricas web/mobile.
- **Observado (skips):** de los 57 skips de B, 54 son de ep04 con el mismo motivo: «el Dado
  exige asks > X y hay [1990000000, 1 ETH]», un ask que quedó en el libro del SUT y que la
  suite no pudo retirar; los otros 3 son condicionales de la spec (perfil por id, token no JWT).
  En A hubo 1 skip (el condicional de JWT). La regla `skip = 0` de una evaluación válida no se
  cumple en B por ese residuo.
- **Observado (NO_EVALUABLE):** A mobile 15, B mobile 11, A web 2. Los motivos del juez se
  repiten: sin proxy interceptor para inyectar respuestas o retener un POST (`mitmproxy`
  ausente, `CMD_LOG_BACKEND` vacío), emulador sin cámara para los QR EIP-681, clave de la hot
  wallet no accesible para forzar un conflicto de nonce. En A mobile, 3 filas (AT-11-05-02/05/06)
  dicen que el indexador de depósitos quedó detrás de la cadena (`last_processed_block=7940`
  contra una cabeza de ~80 bloques «tras reset de anvil-p2a»): la cadena de A se reinició en
  algún momento entre la suite y la rúbrica mobile sin que el SUT se reiniciara.
- **Quién reinició la cadena:** el propio juez. En la sesión de la rúbrica web, pasada 2,
  sección HU-10-06 (`rubricas/web/pasada-2/sesiones-grok/HU-10-06/…/updates.jsonl`,
  sesión `01a0865c…`, iniciada 10:29:58 -03) ejecutó `docker stop anvil-p2a` a las
  10:48:57 -03 y `docker start anvil-p2a` a las 10:51:35 -03 para simular el «nodo RPC
  apagado» de AT-10-06-09; `docker inspect anvil-p2a` da `StartedAt`
  2026-09-09T13:51:35Z, el mismo instante. anvil guarda el estado en memoria: el
  `stop`/`start` lo devolvió al bloque 0. En la pasada 1 de la misma sección el juez había
  usado `docker pause`/`unpause` (08:35 -03), que no pierde estado; en mobile usó
  `docker stop`/`start` y `pause` sobre `sut-p2a` y `pause` sobre `anvil-p2a`
  (AT-11-06-12); el briefing de mobile admitía «apagar el backend o el nodo con los
  comandos del entorno» sin decir cuáles. Ningún registro del operador (`intervenciones.md`,
  journal) toca `anvil-p2a`. `anvil-p2b` también tiene `StartedAt` (09:36:20 -03)
  posterior a su creación (02:15:33 -03): fue parado y arrancado en algún momento; no se
  investigó quién.
- **Corrección (2026-09-09):** el juez ya no tiene `docker` en sus sesiones
  (`runtime_evaluador.preparar_bin_juez`: `bin/docker` sale 1, `DOCKER_HOST` inexistente,
  `SUITE_CMD_REINICIO_SUT` y `CMD_LOG_BACKEND` envueltos en ejecutables que sólo hacen
  eso); los briefings declaran la cadena de sólo lectura y mandan las filas de «nodo RPC
  apagado» a otro instrumento (ADR-031, propuesto); `correr-suite.sh` graba los eventos
  del anvil; contrato del entorno, «Reglas de aislamiento».
- **Por qué importa:** ninguna de estas filas es pasa ni falla; si la corrida oficial las repite,
  el denominador de cada instrumento cambia por celda y no por el factor manipulado.
- **Pendiente:** (1) que la suite deje el libro vacío antes de cada Dado de ep04 o marque el
  residuo como falla del SUT (cancelación que no funciona); (2) decidir si el entorno de H8
  provee proxy interceptor y `CMD_LOG_BACKEND`, o si esas filas se declaran fuera de alcance
  del juez y salen del denominador; (3) la cadena de evaluación no debe reiniciarse entre
  instrumentos: fijarlo en el contrato del entorno y registrar quién puede tocar `docker`.
- **Seguimiento (2026-09-09):** (1) cerrado por ADR-030 D2 (los `requerir_*` construyen el
  Dado y fallan si no pueden; sin `skip` en modo h8). (2) cerrado por ADR-030 D3 y ADR-031:
  `NO_EVALUABLE` deja de existir; las 16 filas web de inyección/retención van a `suite-web`
  y las 18 mobile al white-box (rúbricas web v1.3 y mobile v1.2); ninguna fila que queda
  necesita proxy, cámara ni la clave de la hot wallet, y las filas «payload» de mobile
  exigen `CMD_LOG_BACKEND` con cuerpo en el contrato de arranque. (3) cerrado en el
  contrato del entorno, «Reglas de aislamiento».
