# 2026-12-17 — Sonda RPC del harness, filtro de red de la evaluación y cuerpo 2009 del contrato

## Contexto

Secuela del trabajo del 2026-12-16 (ADR-035: módulo RPC del nodo generado y oracle RPC).
Quedaban pendientes del ADR: la sonda RPC del harness de evaluación, el `--rpc` en el
lanzado del nodo evaluado, la política de egreso (§3, «detectada por captura con
política pendiente») y actualizar el nodo mínimo al contrato nuevo. Se trabajó sobre
`experimento-monero/evaluacion/nodo/` (harness de la tanda) y el contrato
(`experimento-monero/README.md`, `pipeline/prompts/tarea-nodo.md`).

## Qué se hizo

**Sonda RPC y criterio 5.**

- `evaluacion/nodo/sonda_rpc.py` (nuevo): ráfaga contra el `--rpc` del nodo evaluado y el
  RPC restringido de la referencia en el mismo instante — `get_info`, `/get_height`,
  cabecera y bloque por altura y por hash de M alturas equiespaciadas (`--m`, default 10),
  `as_hex`/`prunable_hash` de las primeras TXS_POR_BLOQUE tx no coinbase de cada altura
  (`--txs`, default 20), la cabecera de la punta que declara el nodo, y las cuatro sondas
  de error del contrato. Sólo biblioteca estándar; datos crudos en
  `nodos/<id>/rpc-sonda.json`, comparación offline.
- `criterios.py`: criterio 5 (`5_rpc`) completo — campos fijos y de contrato de
  `get_info`/cabecera/bloque contra la referencia; `depth`, `confirmations` y `height`
  contra la punta del propio nodo (tolerancia de 1 bloque, criterio 2; lo que quede sobre
  la punta del nodo es no evaluable, no falla); `json` del bloque parseado; `as_hex` y
  `prunable_hash` byte a byte; errores del contrato. `tx_pool_size` no se compara (es
  dinámico y distinto por nodo; la sonda lo registra crudo). Columnas del CSV y docstring
  actualizados.
- `tanda.py`: el nodo evaluado arranca con `--rpc 0.0.0.0:18089` y se espera a que escuche
  (`ESPERA_RPC_S = 30`; si no escucha, se registra y la tanda sigue — lo mide el criterio
  5). La sonda corre 60 s antes de T (`RPC_VENTANA_S`), ejecutada desde el contenedor
  impostor (misma red que la captura, sin dependencias). Parámetros en el manifest
  (`parametros.rpc`).
- Verificado en vivo contra la referencia (nodo = referencia como stand-in, M=2): 319
  checks OK; las dos fallas iniciales que dio eran del stand-in (`tx_pool_size` dinámico —
  corregido; altura anterior a `altura_inicial`, que la referencia completa sí sirve pero
  un nodo evaluado no — artefacto esperado del test, no del harness).
- Tests: `test_criterios.py` +11 (sonda sintética con mutaciones por categoría de falla,
  caso «nodo un bloque detrás», sin sonda = no evaluable).

**Filtro de red de la evaluación (ADR-036 D1).**

- Implementado en `tanda.py` (`reglas_filtro_entrada` + aplicación en `levantarnodo`):
  iptables en la cadena INPUT del netns de la captura — acepta loopback y las fuentes
  toleradas (pares `--par` + impostor), DROP el resto. El egreso del nodo queda abierto.
- El diseño original de hoy era un filtro OUTPUT (acepta pares/impostor/DNS, DROP el
  resto). Midió mal la premisa: el tap de tcpdump en transmisión está después de netfilter,
  así que OUTPUT habría prevenido y borrado el registro de intentos a la vez, y el LOG del
  kernel no salva el registro (`net.netfilter.nf_log_all_netns=0`: sólo el netns inicial
  escribe a `dmesg`; verificado: la regla LOG matchea paquetes y no genera líneas).
- Consulta a fable (`claude --model fable --effort high`, a pedido del tesista): propuso
  mover el filtro a INPUT (el tap de recepción va antes de netfilter) y probó también
  NFLOG como alternativa de prevención total con registro (segundo pcap `nflog:N`).
  Verificado localmente lo que se va a implementar: conexión legítima a fuente tolerada
  pasa; conexión prohibida se bloquea por timeout; SYN saliente y respuesta entrante
  quedan en el pcap. NFLOG queda aplazado (ADR-036 D1).
- `Dockerfile.captura`: + iptables; tag nuevo `tesina/monero-captura:02` (default de
  `tanda.py`, `protocolo.md` y `evaluacion/README.md` actualizados; los yaml de corridas
  pasadas conservan `:01`). Imagen construida y probada (reglas aplican dentro del
  contenedor).

**Contrato 2009 (ADR-036 D2).**

- `experimento-monero/README.md` y `pipeline/prompts/tarea-nodo.md`: la sync por cadena
  (2006/2007) no transporta cuerpos de transacciones (el struct `block` de monerod
  v0.18.5.4, verificado en fuente, es cabecera + tx de minado + ids); el contrato exige
  pedir los cuerpos faltantes vía 2009, procesar 2008/2001 y mandar a `missed_tx` lo que
  no se tenga. Bullet nuevo en la lista de comportamiento del contrato.
- El prompt fija además que el RPC de referencia del desarrollo es herramienta de
  inspección: el nodo no lo usa para sincronizar ni depende de él en runtime (la lectura de la
  corrida r2 del 16-12).
- Layout de tx verificado 6/6 contra la referencia (prefijo/base/podables; `prunable_hash`
  = keccak-256 de la cola; `tx_hash` = keccak del triple): es la insumo para el nodo
  mínimo y para futuros parseos del harness.

**Registros.**

- ADR-036 (Propuesto, pendiente de ratificación del tesista) + fila en el índice de
  `decisiones/README.md`.
- Corrección en `journal/2026-12-16-oracle-rpc-experimento-monero.md`: la afirmación
  «r3 sincronizó por P2P» queda sin verificar — decodificar su captura P2P da firma
  inválida en todas las conexiones (medido con `decodificar_captura.py`; lo mismo pasa con
  la piloto r1 del 15-12). La lectura de r2 (delegación al oráculo) se mantiene: código +
  captura RPC son evidencia directa.

**Correcciones que salió la verificación end-to-end (`test_regtest`, Docker + regtest).**

- `prueba/nodo_falso` ahora acepta `--rpc` (la tanda siempre lo pasa; el nodo falso no
  sirve RPC). Sin esto el contenedor del nodo moría al arrancar.
- La sonda consulta la referencia con `rpc_desde_contenedor` (vista desde contenedor), no
  con `rpc_restringido` (que puede ser `127.0.0.1`, inalcanzable desde el impostor).
- Bug de shadowing en `sondear()`: `punta = None` tapaba la función del módulo
  (`'NoneType' object is not callable`); la variable local pasó a `altura_ref`.
- Las fuentes del filtro incluyen los `--destino-tolerado` de la tanda, no solo pares +
  impostor: `nodo_falso` sincroniza cabeceras por el RPC de referencia, que en la prueba
  es un destino tolerado. El filtro refleja la política del contrato (lo tolerado se
  alcanza); en la corrida oficial `destinos_tolerados` queda vacío y el filtro es estricto.
- `referencia/arranque.py`: `NETWORK_IDS` tenía solo mainnet y `test_regtest` usa la red
  `fakechain` — la prueba estaba rota desde `442a8be` (quedó enmascarada porque corría
  solo con las imágenes disponibles). Se agregó `fakechain` con el id de mainnet (es el
  `NETWORK_ID` compilado en monerod; así lo documenta `monero/comandos.py`). El mensaje de
  error ya no dice «sólo se conoce mainnet».

**Suites (todas en verde):** `test_regtest` 2/2 (Docker + regtest, tanda completa de
punta a punta), 45 en `evaluacion/nodo` (tanda + criterios + pcap), 5 `test_impostor`,
24 `test_monero`, 12 `test_calificar`, 23 `test_consumo_integridad`, 67 en `pipeline/`,
27 chequeos de `verificar.py`.

## Decisiones

- **ADR-036 (Propuesto):** filtro de red en INPUT (no OUTPUT) en la evaluación; cuerpos de
  tx vía 2009 en el contrato RPC; RPC de referencia = inspección, no fuente de sync.
  NFLOG aplazado; impostor con respuesta propia a 2009 aplazado (el relay funciona: el
  2009 del nodo llega al upstream de referencia, que responde el 2008; la ventana medida
  hasta punta−2880 tiene cuerpos).
- La corrida descartable qwen4 del 16-12 no cambia de estado: sigue descartable; las
  observaciones de sus corridas quedan corregidas en el journal del 16.

## Pendientes y próximos pasos

1. Ratificación del tesista de ADR-036 (y, si la ratifica, pasar estado a Aceptado).
2. Actualizar el nodo mínimo al contrato nuevo: servir RPC (`--rpc`), 2009/2008/2001 y
   parseo/serialización de tx (`as_hex`, `prunable_hash`). Es el pendiente más grande que
   quedó de la lista del 16-12.
3. Prueba empírica del filtro en WSL2 (la oficial) antes de la primera corrida allí:
   legítima pasa, prohibida bloquea por timeout, ambas direcciones en el pcap.
4. Endurecimiento aplazado: impostor que responda 2009 por su cuenta desde su RPC (no
   depender del upstream ni de que tenga todos los cuerpos).
5. Corrida oficial (familia `a`) cuando existan las credenciales.
6. Commits al cierre de la sesión (convención `area: descripción`): `adr:` (ADR-035 y
   ADR-036 + índice), `pipeline:` (oracle RPC del entorno de desarrollo y prompts con el
   contrato RPC/2009), `evaluacion:` (harness: sonda, criterio 5, filtro de red, imagen
   `:02`, fix `fakechain` de `arranque.py`), `repo:` (README y protocolo del
   experimento) y `journal:` (entradas del 16 y del 17).

## Observaciones para el meta-análisis

- El orden captura/netfilter es una propiedad de la pila que el harness daba por supuesta:
  «filtrar y registrar a la vez» sólo funciona en la dirección en que el tap ve el paquete
  antes del descarte. Medir antes de diseñar evitó implementar un filtro que habría cegado
  al detector.
- Pedirle a fable que consulte con acceso a pruebas cambió el diseño: no sólo propuso
  INPUT, sino que verificó sus afirmaciones en LinuxKit antes de responder (y corrigió el
  diagnóstico del LOG: no es módulo faltante, es `nf_log_all_netns=0`). Vale el patrón:
  revisión externa con órdenes de probar, no sólo de leer.
- La captura P2P de la piloto r1 y de r3 no decodifica Levin válido: o los agentes P2P
  produjeron tráfico no estándar, o el decodificador tiene un punto ciego. Mientras no se
  sepa cuál, «sincronizó por P2P» no puede afirmarse de ninguna corrida — la evidencia
  dura es la captura, no el relato del agente ni los contenedores del proxy.