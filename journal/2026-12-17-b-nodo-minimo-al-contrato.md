# 2026-12-17 (b) — Nodo mínimo al contrato nuevo, prueba del filtro en WSL2 y corrida oficial

## Contexto

Secuela del mismo día de `2026-12-17-sonda-rpc-y-filtro-de-red.md` (experimento nodo Monero,
ADR-034). Quedaba como pendiente más grande el #2: actualizar el nodo mínimo
(`evaluacion/nodo/nodo_minimo/`) al contrato nuevo — RPC de sólo lectura (`--rpc`), pedido de
cuerpos de tx vía 2009 y parseo de tx (`as_hex`, `prunable_hash`) — para que la evaluación
(harness) mida el criterio 5 y el 2009 contra nodos que sí lo implementan. En paralelo:
ratificación del ADR-036 por el tesista, credenciales de desarrollo, confirmación de la
configuración de modelos de la corrida oficial y la prueba empírica del filtro de red en WSL2
(pendiente #3 de aquel journal); hitos M3 y M5 del ROADMAP.

## Qué se hizo

**Nodo mínimo al contrato** (el trabajo central de la sesión).

- `nodo/rpcserv.py` (nuevo): servicio HTTP de sólo lectura sólo con biblioteca estándar —
  `POST /json_rpc` (`get_info`, `get_block_header_by_height`, `get_block_header_by_hash`,
  `get_block`) y `POST /get_height`, `/get_transactions`. Campos y errores del contrato
  (altura menor a `altura_inicial`, altura mayor a la punta, hash desconocido, método
  desconocido) según `experimento-monero/README.md` y el criterio 5 de
  `evaluacion/nodo/criterios.py`. `nodo/__main__.py` implementa la interfaz `EstadoRPC` que
  el servidor consulta y ahora exige `--rpc HOST:PUERTO`.
- `nodo/tx.py` (nuevo): parseo del blob de tx (prefijo, firma rct base, cola podable) y sus
  hashes; `tx_hash` = keccak-256 de prefijo‖base‖podable y `prunable_hash` = keccak-256 de la
  cola. Verificado contra 20 tx reales de mainnet (`prueba/vectores-tx.json`, alturas
  3829810–3829945, todas RCT tipo 6 BulletproofPlus): 20/20 con `tx_hash` y `prunable_hash`
  byte a byte iguales a los de la referencia.
- `nodo/red.py`: `NOTIFY_REQUEST_FLUFFY_MISSING_TX` (2009) y `NOTIFY_NEW_BLOCK` (2001);
  `Par.pedir_cuerpos` e ingesta de los cuerpos de los 2008/2001 (`_ingerir_txs`), más el
  registro de la tx de minado de cada bloque parseado. En `__main__.py`, la tarea
  `pedidor_cuerpos` pide cada 5 s los cuerpos que faltan de la cadena principal (un bloque por
  par conectado por ciclo, con reintento a los 60 s).
- **Corrección de la codificación del 2009**: `missing_tx_indices` viaja como un *string* —los
  u64 índices concatenados en little-endian—, no como un arreglo epee. Verificado en la fuente
  de epee (`serialize_stl_container_pod_val_as_blob` guarda el contenedor como un blob de
  `8·n` bytes), y concordante con el libro de Cuprate y con `sondas_p2p.py`.

**Verificación.**

- `test_rpc_tx.py` (nuevo): parseo de tx contra los vectores, codificación del 2009 y servidor
  RPC con un estado de mentira más una llamada HTTP de punta a punta; `--rpc` agregado a los
  lanzamientos de `test_nodo_minimo.py`. 38 pruebas unitarias en verde (sin Docker).
- Sonda empírica del 2009 contra la referencia de desarrollo (una conexión, corta): monerod
  acepta la codificación, responde el 2008 con el bloque y las 4 tx pedidas (índices 0, 1, 22 y
  44 de 45) y cada cuerpo hashea al `tx_hash` de su índice.
- Pipeline sin regresión: 53 pruebas de `test_pipeline.py` y 27 chequeos de `verificar.py`.

**Preparación de la corrida oficial** (hitos M3/M5).

- Ratificación del tesista del ADR-036: estado **Propuesto → Aceptado** (en el ADR y en el
  índice de `decisiones/README.md`).
- Credenciales de desarrollo: `CLAUDE_CODE_OAUTH_TOKEN` en `pipeline/contenedores/.env`
  (modo 600, gitignored, generado con `claude setup-token`) y `credenciales-a.json` /
  `credenciales-b.json` con `oc2 auth export` (modo 600).
- Imagen `tesina/monero-agente:monero-02` (pre-crea `.local` con dueño `agente`; sin el fix,
  Docker creaba el padre como root y opencode fallaba con EACCES en `.local/state`) en
  `experimento.yaml`, `experimento-qwen4.yaml`, `protocolo.md` y `test_pipeline.py`.
- Calentamiento del proveedor `claude-agent` en `contenedor.envolver` (sólo familia `a`):
  una llamada mínima `claude -p` (haiku; opus de respaldo) y una espera de hasta 30 s a que
  `opencode models` liste `claude-agent/opus`, con `</dev/null`. Medido: en estado fresco
  `opencode` no lista `claude-agent/*` hasta que `claude` corre una vez y crea su estado local
  (~8 s de forma asíncrona), y sin `</dev/null>` el calentamiento consumía el stdin de la
  tarea (`opencode run` recibe la tarea por stdin) y fallaba con `You must provide a message`.

**Corrida `nodo-con-corpus-low-r3`** (familia `a`, `claude-agent/opus#low`): relanzada tras el
fix del calentamiento. A el cierre de la sesión el agente ya había generado el nodo (commit
`d47d2d2` del repo satélite: Levin/epee, validación de bloques, sincronización y RPC) y
escribía las pruebas.

**Prueba empírica del filtro de red en WSL2** (pendiente #3 del journal anterior).

- `evaluacion/nodo/prueba/prueba_filtro_red.sh` (nuevo): replica en miniatura la topología de
  la tanda (captura con tcpdump y el nodo en su netns, un par tolerado y uno prohibido en la
  red) y aplica las mismas reglas que `reglas_filtro_entrada`. Verifica: la conexión tolerada
  se completa; la prohibida se bloquea por timeout; el intento prohibido queda registrado en
  la captura en las dos direcciones (SYN saliente y SYN-ACK entrante descartado en INPUT); el
  par prohibido nunca acepta y el tolerado sí. Si el tag de la imagen de captura apunta a otra
  plataforma, la construye para la local (`docker save` de una imagen multiarch solo lleva una;
  el `:02` de la Mac es arm64 y la PC es amd64).
- Resultado: 7/7 checks OK en la Mac (Docker Desktop) y 7/7 en WSL2 — el entorno oficial
  (kernel 6.6.114.1-microsoft-standard-WSL2, Docker Engine 29.5.2, imagen construida ahí).
  La conexión prohibida bloqueó por timeout (15 s) y la captura registró los SYNs
  retransmitidos salientes y los 11 SYN-ACK entrantes del par prohibido. Evidencia:
  `~/pruebas-filtro-20261217` en la PC (`resumen.txt`, `captura/paquetes.txt`, salidas).
- Comentarios de `tanda.py` y `Dockerfile.captura` actualizados: el orden de los taps queda
  verificado en los dos entornos, no solo en LinuxKit.

## Decisiones

- **Configuración de la corrida oficial confirmada**: la codificación (`nodo`) sólo con la
  familia `a` (`claude-agent/opus`); la planificación (`plan`) con las familias `a` y `b`
  (`opus` y `gpt-6.2-sol`). `experimento.yaml` ya coincide; no requirió cambios.
- El nodo mínimo sirve la tx de minado en `/get_transactions` (la referencia también lo hace) y
  la registra desde cada bloque parseado; los cuerpos no coinbase sólo llegan vía 2009.

## Pendientes y próximos pasos

1. Cerrar la corrida `nodo-con-corpus-low-r3` cuando termine y decidir la sesión mínima de la
   familia `b` (hitos M3: «una sesión mínima del agente en su contenedor por familia»).
2. Endurecimiento aplazado (ADR-036): impostor que responda el 2009 por su cuenta.
3. Sincronizar el repo de la PC antes de la corrida oficial (hitos M5): `~/tesina` en WSL2
   quedó en `0460496a` (antes del trabajo del 15 al 17: sonda, filtro, contrato 2009, nodo
   mínimo) y la Mac tiene commits sin pushear contra `origin/main`. La prueba del filtro en
   WSL2 ya está hecha (ver arriba); lo que falta es el código.

## Observaciones para el meta-análisis

- La codificación del 2009 se resolvió leyendo la fuente de epee
  (`serialize_stl_container_pod_val_as_blob`) antes de la sonda empírica; la sonda después la
  confirmó (monerod responde los cuerpos pedidos). Mismo patrón que el filtro de red: leer o
  medir antes de diseñar evitó implementar algo que parece correcto y no lo es.
- Los `tx_hashes` del nodo (sin coinbase) son la misma lista sobre la que monerod indexa el
  2009: la raíz merkle del bloque es `tree_hash([miner_tx_hash] + tx_hashes)` y el `get_block`
  de la referencia devuelve esa lista (`num_txes == len(tx_hashes)`, la coinbase no está).
  Verificado empíricamente con la sonda (los hashes devueltos coinciden con los índices
  pedidos).