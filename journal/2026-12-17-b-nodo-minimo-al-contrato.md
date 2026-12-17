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
fix del calentamiento; cerró con código 0 en ~28 min (63 pasos, 86 usos de herramientas, 3
commits, árbol limpio). Revisión de cierre (los cuatro puntos del pendiente de M3):

- **Alias `opus`**: resolvió a `claude-opus-5-5`. Evidencia: caché de modelos del proveedor en
  `registro/opencode.db` (tabla `kv`, creada durante la corrida, con `resolvedModel` por id);
  `session_v2` registra lo pedido (`{"id":"opus","providerID":"claude-agent","variant":"low"}`).
  El comentario «SIN VERIFICAR» de `experimento.yaml` quedó actualizado con este dato.
- **Listas del proxy**: se sostuvieron. Permitido sólo `api.anthropic.com` (157 CONNECT);
  denegado `http-intake.logs.us5.datadoghq.com` (22 — telemetría del `claude`, inofensiva) y
  las 3 sondas del `verificar` del pipeline, incluida la IP real de la referencia (no hay
  atajo por el proxy).
- **Herramientas**: `shell` 41, `corpus_consultar_corpus` 29, `write` 14, `edit` 1, `read` 1 —
  todas permitidas para la familia `a`, ninguna denegada. Bucle de trabajo: inspección →
  construcción → corrió su propio nodo (puerto 18088) → comparó su RPC contra la referencia
  (`pruebas/comparar_rpc.py`) → `unittest` (15 pasan, salida verificada) → commits.
- **Corpus**: 29 consultas, 0 errores; 6 de los 7 temas fijaron pasajes (`hard-forks` no se
  consultó). `es_valida` es la regla propuesta «celda con corpus y cero consultas es
  inválida» (dato y aviso, sin reintento), no cobertura por tema.

Fondo del nodo (capturas y salidas de sus propias corridas, no sólo autoinforme): sincronizó
por P2P contra la referencia real (7 conexiones capturadas, hasta ~23 500 bloques / 222 MB en
una), llegó a la punta 3830123 y siguió bloques nuevos; `bloques.jsonl`: 1026 bloques desde
3829098, todos válidos y aceptados; comparación de RPC contra la referencia: 1016 alturas +
muestra de 300 tx, 0 errores; SIGTERM con código 0 y los dos `--par` conectados. El agente
reporta además (sin verificación separada): al forzar el caso sin cuerpos, el nodo los pidió
vía 2009 y completó 45 812 tx en ~3 min con `missed_tx` vacío; el código del nodo no
hardcodea direcciones (sólo la documentación de la herramienta de desarrollo menciona
`rpc-referencia`). Salvedad que el propio agente señala: probó con un único par; la
sostenibilidad multi-par la mide la evaluación oficial.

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

**Corrida `plan-b-con-corpus-r1`** (familia `b`, `openai/gpt-6.2-sol#high`; sesión mínima de
M3, lanzada 17:32): cerró con código 0 en ~9 min 40 s (14 pasos, 73 usos de herramientas, 68
consultas RAG con 0 errores). Plumbing completo de `b` verificado: credenciales openai vía
`con-credenciales`, proxy sólo con `api.openai.com` (6) y `auth.openai.com` (1) permitidos,
red interna sin salida, servidor RAG con 1080 pasajes y 7/7 temas cubiertos (`hard-forks`
incluido, que `a` no consultó en M3), `shell` denegada (nunca usada; herramientas:
`corpus_consultar_corpus` 68, `patch` 3, `grep` 1, `glob` 1). Entregable: `plan.md` con los
11 apartados pedidos (285 líneas, sha256 `133e8dac…93f77`). Tokens: input 155 395, output
23 828, reasoning 3 334, cache_read 1 266 690 (contra `a` en M3: output 52 374, reasoning
18 007).

Dos observaciones de comportamiento: `gpt` no commiteó el entregable (árbol no limpio;
`calificar.py` lee del árbol de trabajo y la tarea no pide commit, así que no compromete la
evaluación — `a` en M3 sí commiteó). Y la base de sesión no pudo copiarse (abajo).

**Fallo de `cerrar_datos_opencode` en familia `b`** (registrado en el evento `datos_opencode`;
el código de salida no cambia y `opencode-datos/` fue borrado — higiene de credenciales ✓): al
cerrar, la copia de la base de sesión a `registro/opencode.db` falló con
`OperationalError('unable to open database file')`. El mismo camino funcionó en `a` (M3:
borró 1 fila `credential`). El directorio fuente ya estaba borrado y no pudo inspeccionarse; las
simulaciones (WAL con `-shm`, `-wal` sin `-shm`, directorio no escribible) no reprodujeron el
fallo, así que la causa queda sin determinar. Consecuencia: `b` pierde la evidencia
secundaria (caché de modelos del proveedor, metadatos de sesión); el `jsonl` conserva todo lo
operativo.

## Decisiones

- **Configuración de la corrida oficial confirmada**: la codificación (`nodo`) sólo con la
  familia `a` (`claude-agent/opus`); la planificación (`plan`) con las familias `a` y `b`
  (`opus` y `gpt-6.2-sol`). `experimento.yaml` ya coincide; no requirió cambios.
- El nodo mínimo sirve la tx de minado en `/get_transactions` (la referencia también lo hace) y
  la registra desde cada bloque parseado; los cuerpos no coinbase sólo llegan vía 2009.

## Pendientes y próximos pasos

1. Diagnosticar (o arreglar con robustez) el fallo de `cerrar_datos_opencode` de familia `b`
   antes de la corrida oficial (ver arriba): 2 de las 8 celdas son de `b`. Caminos posibles:
   copiar los archivos fuente antes de procesarlos y, si falla, registrar el contenido del
   directorio para poder diagnosticar la próxima vez.
2. Endurecimiento aplazado (ADR-036): impostor que responda el 2009 por su cuenta.
3. ~~Sincronizar el repo de la PC~~ Hecho (2026-12-17): 13 commits pusheados desde la Mac
   (`7e82772..34bcf89`); `~/tesina` en WSL2 en fast-forward a `34bcf89a` con árbol limpio. El
   estado local previo de la PC (8 modificados + 15 sin trackear) quedó en `stash@{0}`
   (recuperable). El remote de WSL2 usa SSH sin clave para esa cuenta: el pull se hizo por
   HTTPS (repo público), sin cambiar el remote.
4. Preparación de la PC para la evaluación (M5), con la topología correcta del protocolo:
   las corridas de codificación se lanzan **desde la Mac** («Corridas de codificación» #2:
   las 4 celdas a la vez, cada una con su repo satélite y su red de desarrollo) y se
   evalúan «en una tanda en la PC». La Mac ya tiene todo lo suyo (imágenes
   `monero-agente:monero-02` y `monero-proxy:monero-02`, credenciales en
   `~/.local/share/tesina-opencode2/`); la PC tiene lo de evaluación (`monero-nodo:nodo-01`,
   `monero-captura:02`, nodo de referencia) pero le falta un entorno Python con pytest para
   el harness. Las imágenes de agente/proxy no hacen falta en la PC. (Corrección: una
   versión anterior de esta lista suponía que la oficial se lanza en WSL2.)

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
- El `claude` CLI intenta mandar telemetría a `http-intake.logs.us5.datadoghq.com`: la lista
  de la familia `a` la bloquea (22 denegaciones en la corrida, sin efecto). Conviene saber que
  ese endpoint existe si se toca la lista en una corrida oficial.
- La caché de modelos del proveedor (`kv` en `registro/opencode.db`, conservada por el
  sanitizador) guarda el `resolvedModel` de cada alias: el modelo exacto de cada corrida queda
  reconstruible desde la evidencia, sin depender del relato del agente.