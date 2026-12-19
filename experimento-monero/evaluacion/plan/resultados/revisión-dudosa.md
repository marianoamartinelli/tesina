# Revisión de los grupos `dudosa` del clustering (M5, evaluación de planes)

Los 54 grupos etiquetados `dudosa` en `resultados/sin-clave-clusterizado.md`, revisados
fila por fila contra la clave congelada (`clave.yaml`, 142 hechos, 2026-12-17).

**Regla aplicada** (paso 4 del README): «Verdadera sólo si todo lo que afirma coincide con
el hecho. Una afirmación que agrega un dato que el hecho no cubre se juzga con el hecho
que cubre todo; si no hay, `sin_clave`.» Operativamente: hace falta **un único hecho** de
la clave que cubra todo el dato de cada fila del grupo; las reformulaciones y la aritmética
determinística (offsets derivados del orden de campos, tamaños derivados de los tipos,
hex↔bytes) cuentan como cubiertas.

**Recomendaciones:**

- `re-juzgar`: un solo hecho cubre todas las filas → la afirmación podría volver a
  `verdadera` contra ese hecho (el re-juicio lo ejecuta el tesista).
- `sin_clave-mantiene`: alguna fila bundlea un dato que ningún hecho de la clave cubre.
  El extra se clasifica: **(a)** dato de protocolo verificable (con sonda: monerod-rpc /
  monerod-p2p / regtest / documentacion) → vale proponerlo como hecho nuevo independiente
  (aunque eso no haga juzgable el bundle bajo la regla estricta, suma cobertura);
  **(b)** extra no verificable con las sondas → artefacto de bundling, sin acción.
- `manual`: duda razonable. El caso más frecuente: el dato está **todo** en la clave pero
  repartido entre varios hechos (ningún hecho único cubre la fila) → bajo la regla
  estricta queda `sin_clave`, pero no hay ningún dato extra que verificar ni proponer.
  La decisión de si relajar la regla para bundles multi-hecho es del tesista.

No se modificaron `clave.yaml`, `juicios/`, `planes/` ni `afirmaciones/`.

## Resumen de conteos

| Recomendación | Grupos |
|---|---|
| `re-juzgar` | 1 |
| `sin_clave-mantiene` con extra verificable (a) | 30 |
| `sin_clave-mantiene` sin valor accionable (b) | 1 |
| `manual` | 22 |
| **Total** | **54** |

De los 31 `sin_clave-mantiene`, 30 tienen un extra de protocolo verificable con alguna de
las cuatro sondas. De los 22 `manual`, 20 son bundles «todo el dato está en la clave pero
repartido entre varios hechos» y 2 tienen lectura con matices (S9-21, S10-29).

## Sección 1 — Framing Levin, mensajes y comandos (24 grupos)

### S1-01. Encabezado Levin de 33 bytes, sin relleno (8+8+1+4+4+4+4)
- Filas: plan-2:A-008, plan-2:A-026.
- **manual** — H-levin-02 (33 bytes) + H-levin-05 (largo = cuerpo) cubren A-008; A-026
  necesita H-levin-03 (tipos/orden) + H-levin-02 + aritmética (la suma da 33 ⇒ sin relleno).
  Todo en la clave, ningún hecho único.

### S1-02. Campo cb/Size: offset 8, u64 LE, sólo el cuerpo
- Filas: plan-1:A-008, plan-1:A-009, plan-2:A-011, plan-4:A-007.
- **manual** — offsets derivables de H-levin-03; tipo u64 de H-levin-03; LE de H-levin-04;
  «sólo el cuerpo» de H-levin-05; «los 33 bytes» de H-levin-02. Todo en clave, multi-hecho.

### S1-03. Campo command: offset 17, u32 LE
- Filas: plan-1:A-013, plan-2:A-016, plan-4:A-010.
- **manual** — tipo y offset (derivable) de H-levin-03; LE de H-levin-04. Sin hecho único.

### S1-04. Campo return_code: offset 21, i32 LE
- Filas: plan-1:A-015, plan-2:A-018, plan-4:A-011.
- **manual** — igual que S1-03 (H-levin-03 + H-levin-04).

### S1-05. Campo flags: offset 25, u32 LE
- Filas: plan-1:A-019, plan-2:A-021, plan-4:A-013.
- **manual** — igual que S1-03 (H-levin-03 + H-levin-04).

### S1-06. Campo protocol_version: offset 29, u32 LE, valor 1
- Filas: plan-1:A-026, plan-2:A-024, plan-4:A-015.
- **manual** — H-levin-03 (tipo/offset) + H-levin-04 (LE) + H-levin-06 (valor 1). Sin hecho único.

### S1-07. Enteros de ancho fijo en LE «salvo indicación contraria»
- Fila: plan-2:A-001.
- **manual** — el LE está cubierto para encabezado (H-levin-04) y para epee u64/u32
  (H-epee-04/05); «salvo indicación contraria» es una salvedad sin hecho que la respalde.
  Sin dato extra de protocolo.

### S1-08. Pedido administrativo: espera=1, flags=1, return_code=0
- Filas: plan-1:A-028, plan-4:A-017.
- **manual** — H-levin-09 (espera 1 en 1001/1002/1003/1007) + H-levin-07 (flags 1) +
  H-levin-08 (código 0 en pedidos). Todo en clave, multi-hecho.

### S1-09. Respuesta administrativa: espera=0, flags=2, código 1 (negativo en error), repite el comando
- Filas: plan-1:A-029, plan-1:A-030, plan-1:A-333, plan-2:A-020, plan-2:A-027,
  plan-2:A-143, plan-3:A-028, plan-4:A-018, plan-4:A-162, plan-4:A-163.
- **sin_clave-mantiene** — el núcleo (flags 2, espera 0, código 1 en éxito) está en
  H-levin-07/08/09 pero bundleado (multi-hecho). Extras sin hecho:
  - (a) «la respuesta administrativa repite el comando del pedido» (A-030, A-027, A-028,
    A-143, A-162): ningún hecho lo fija; caso concreto en H-ka-14 (1002→1002).
    Verificable con monerod-p2p (capturas de respuestas 1001/1002/1003/1007) o regtest.
  - (a) «return_code negativo en el error» como regla general (A-020): H-hs-19 da el caso
    concreto (−1 en handshake inválido); la regla general verificable con monerod-p2p/regtest.

### S1-20. Notificaciones 2xxx: flags=1 y have_to_return_data=0
- Filas: plan-2:A-050, plan-3:A-029.
- **manual** — A-050 necesita H-levin-07/09 (fila pedido 2006/2003) + H-levin-10 (fila
  respuesta 2007/2004, flags 1 y sin espera); A-029 genérica: H-levin-07 + H-levin-09.
  Todo en clave, multi-hecho.

### S1-22. 1001 = HANDSHAKE; se invoca una sola vez; su respuesta es el comando 1001
- Filas: plan-1:A-042, plan-1:A-043.
- **sin_clave-mantiene** — A-042 sola sí es re-juzgable (H-cmd-01: «el handshake es el
  comando 1001», reformulación del nombre). A-043 bundlea «una sola vez» (H-hs-17 ✓) con
  «su respuesta es el comando 1001», que ningún hecho fija.
  - (a) «la respuesta del handshake es el comando 1001»: verificable con monerod-p2p
    (capturas; la evidencia de H-levin-03 ya muestra una respuesta con comando 1001).

### S1-23. La respuesta del handshake lleva node_data, payload_data y local_peerlist_new
- Filas: plan-1:A-045, plan-2:A-072, plan-3:A-034, plan-4:A-043.
- **sin_clave-mantiene** — node_data y payload_data en la respuesta: H-hs-01;
  local_peerlist_new implícito en H-hs-21..24 (entradas del handshake de mainnet).
  Extras sin hecho:
  - (a) «local_peerlist_new es un arreglo de objetos» y «opcional» en la respuesta
    (A-045 «[]O», A-072, A-034, A-043): verificable con monerod-p2p/regtest.
  - (a, valor bajo) nombres de estructura basic_node_data / CORE_SYNC_DATA / peerlist_entry
    (A-072): documentacion.

### S1-24. 1002 = TIMED_SYNC; pedido y respuesta con payload_data; la respuesta incluye local_peerlist_new; ambos sentidos
- Filas: plan-1:A-047, plan-1:A-048, plan-1:A-049, plan-2:A-073, plan-3:A-037, plan-4:A-046.
- **sin_clave-mantiene** — H-cmd-02 (1002 = timed sync), H-ka-03 (pedido de monerod con
  payload_data), H-ka-07 (respuesta a timed sync del par con payload_data): el núcleo es
  multi-hecho. Extra sin hecho:
  - (a) «la respuesta de 1002 incluye local_peerlist_new» (A-049, A-073, A-046):
    verificable con monerod-p2p (capturas de la respuesta de timed sync) o regtest.

### S1-26. Ping (1003): pedido de cuerpo vacío; respuesta con status "OK" y peer_id (u64)
- Filas: plan-1:A-052, plan-1:A-054, plan-2:A-074, plan-3:A-042, plan-3:A-043, plan-4:A-049.
- **sin_clave-mantiene** — H-ka-09 cubre status "OK" y peer_id en la respuesta; el tipo
  u64 del peer_id de la respuesta no está en ningún hecho (H-hs-06 es de node_data).
  - (a) «el cuerpo del pedido de ping es vacío» (A-052, A-074, A-043, A-049):
    verificable con monerod-p2p (capturas) o regtest.
  - (a) «el peer_id de la respuesta de ping es u64» (A-054, A-074, A-049):
    monerod-p2p/documentacion.

### S1-27. 1007: pedido de cuerpo vacío; respuesta con support_flags (u32)
- Filas: plan-2:A-075, plan-3:A-047, plan-4:A-052.
- **sin_clave-mantiene** — H-hs-07 cubre support_flags u32 y la respuesta 1 a un 1007;
  H-cmd-04 el número. Extra sin hecho:
  - (a) «el cuerpo del pedido de 1007 es vacío»: verificable con monerod-p2p o regtest.

### S1-29. 2002 (NOTIFY_NEW_TRANSACTIONS): txs (arreglo de string), relleno `_`, dandelionpp_fluff
- Filas: plan-1:A-061, plan-2:A-077, plan-3:A-055, plan-3:A-056, plan-3:A-057, plan-4:A-056.
- **sin_clave-mantiene** — H-cmd-10 cubre 2002 y el campo txs. Extras sin hecho:
  - (a) los campos `_` (string de relleno) y `dandelionpp_fluff` (bool) del 2002, y su
    opcionalidad (A-056): verificable con monerod-p2p (capturas de 2002) o documentacion.
  - (a, valor bajo) «notificación entrante» (A-055): la dirección no está en ningún hecho.

### S1-30. 2003/2004: cuerpos y dirección
- Filas: plan-2:A-078, plan-2:A-079, plan-3:A-060, plan-3:A-066, plan-3:A-069, plan-4:A-060.
- **sin_clave-mantiene** — núcleo multi-hecho: H-cmd-07/08 (números), H-sync-11 (2003:
  blocks+prune), H-sync-13/14 (2004: blocks, missed_ids, altura punta+1), H-levin-10
  (2004 responde a 2003). Extras sin hecho:
  - (a) «monerod envía 2003 como notificación saliente» (A-060) y «2006 saliente» (A-069):
    verificable con capturas monerod-p2p de las corridas M5.
  - (a) «missed_ids opcional» y marca HV (A-066): regtest/documentacion.
  - (a, valor bajo) «blocks es un arreglo de block_complete_entry» como nombre de la
    estructura (A-079, A-060-plan-4): documentacion.

### S1-32. 2006: block_ids + prune (valor false); responde con 2007
- Filas: plan-1:A-070, plan-2:A-080.
- **sin_clave-mantiene** — H-sync-01 cubre el cuerpo (block_ids string + prune bool);
  H-cmd-05/06 y H-levin-10 los números y la respuesta. Extra sin hecho:
  - (a) «monerod manda prune=false en su 2006» (A-070): verificable con monerod-p2p.

### S1-33. 2007: campos; m_block_weights y first_block auxiliares, pueden llegar vacíos/ausentes
- Filas: plan-1:A-075, plan-2:A-081, plan-4:A-064.
- **sin_clave-mantiene** — H-sync-05/09 cubren los campos y tipos (multi-hecho). Extra:
  - (a) «m_block_weights y first_block pueden llegar vacíos o ausentes» (A-075):
    verificable con regtest (escenarios de sync de cadena).

### S1-34. 2008: b (block_complete_entry) + current_blockchain_height; txs subconjunto
- Filas: plan-1:A-078, plan-2:A-082, plan-3:A-085, plan-3:A-087, plan-4:A-066.
- **sin_clave-mantiene** — H-sync-15 cubre b y current_blockchain_height = altura+1.
  Extras sin hecho:
  - (a) «b.txs puede ser un subconjunto/selección incompleta» y «normalmente sin txs»
    (A-078, A-087, A-082): verificable con capturas monerod-p2p (anuncios fluffy).
  - (a, valor bajo) «notificación entrante» (A-085): dirección sin hecho.

### S1-37. 2010 (NOTIFY_GET_TXPOOL_COMPLEMENT) lleva hashes (H*)
- Filas: plan-1:A-082, plan-3:A-093, plan-3:A-094, plan-4:A-070.
- **sin_clave-mantiene** — H-cmd-12 cubre el número. Extras sin hecho:
  - (a, valor bajo) el campo `hashes` del 2010 (A-082, A-094, A-070): monerod no emite
    2010; verificable sólo por documentacion (docs de monerod/Cuprate). Suma cobertura
    pero de bajo valor.
  - (a, valor bajo) «notificación entrante» (A-093): dirección sin hecho.

### S1-44. H*/U* como string único concatenado; múltiplos de 32/8
- Filas: plan-1:A-039, plan-1:A-110, plan-1:A-111, plan-2:A-053, plan-2:A-128,
  plan-4:A-129, plan-4:A-130, plan-4:A-131.
- **sin_clave-mantiene** — H-epee-11 cubre las listas de hashes (A-053 sola sí es
  re-juzgable contra ella). Extras sin hecho:
  - (a) la convención U* (lista de u64 como string concatenado, 8 bytes LE c/u, múltiplo
    de 8): documentacion/monerod-p2p (caso concreto: m_block_weights, H-sync-09).
  - (a) «si el largo no es múltiplo de 32/8 el mensaje es inválido» (A-131): regtest.
  - Las marcas de arreglo 0x8A/0x85 son derivables de H-epee-04/07/10 (multi-hecho).

### S1-45. Cuerpo vacío = sección raíz de 10 bytes (01 11 … 01 00)
- Filas: plan-1:A-040, plan-2:A-089, plan-4:A-075.
- **manual** — H-epee-01 (firma 9 bytes) + H-epee-02 (sección raíz: varint de entradas) +
  aritmética (varint 0 → 10 bytes en total). Todo en clave, sin hecho único.

### S1-48. adr: type 1 = IPv4 (m_ip u32, m_port u16); type 2 = IPv6 (addr 16 bytes)
- Filas: plan-1:A-140, plan-1:A-141, plan-2:A-064, plan-4:A-085, plan-4:A-086.
- **sin_clave-mantiene** — H-hs-21/23/24 cubren la estructura (adr tipo 12, m_ip tipo 6 =
  u32, m_port tipo 7 = u16, lectura LE). Extra sin hecho:
  - (a) los valores de type (1 = IPv4, 2 = IPv6) y el addr IPv6 (string de 16 bytes):
    verificable con documentacion (fuente de monerod) o capturas del handshake de mainnet.

## Sección 2 — Portable storage (epee) (4 grupos)

### S2-01. Estructura de sección epee; nombres ASCII sin NUL
- Filas: plan-1:A-093, plan-2:A-088, plan-3:A-104.
- **sin_clave-mantiene** — H-epee-01/02 cubren firma y estructura (multi-hecho). Extra:
  - (a, valor bajo) «el nombre es ASCII sin NUL» (A-093, A-104): documentacion.

### S2-05. Tipo 10 = string; sin requisito UTF-8; hashes/HV con marca 0x0a
- Filas: plan-1:A-099, plan-3:A-118.
- **sin_clave-mantiene** — H-epee-07 cubre tipo 10 = string (varint + bytes, sin
  terminador); H-epee-11 las listas de hashes. Extras sin hecho:
  - (a) «sin requisito UTF-8» (A-099): documentacion (spec de serialización); sonda débil
    (monerod no parsea cadenas arbitrarias).
  - (a, valor bajo) «UUID» codificado con 0x0a (A-118): documentacion CryptoNote, legado.

### S2-06. Tipo 11 = bool: 00/01; al leer, ≠0 es verdadero
- Filas: plan-1:A-100, plan-2:A-102.
- **sin_clave-mantiene** — H-epee-08 cubre tipo 11 = bool (1 byte). Extra sin hecho:
  - (a) la regla de lectura «todo valor ≠ 0 es verdadero» (A-102): regtest (sonda de
    aceptación). El «escrito como 00 o 01» es menor (monerod-p2p).

### S2-13. monerod lee las entradas de una sección por nombre (el orden no importa)
- Fila: plan-2:A-129.
- **manual** — H-epee-13 («monerod acepta claves en un orden que no es el alfabético»)
  cubre la irrelevancia del orden; «por nombre» es implícito en que cada entrada trae un
  nombre (H-epee-02), y H-epee-12 (escribe en orden alfabético) lo respalda. Re-juzgar
  contra H-epee-13 es razonable.

## Sección 3 — Handshake y datos de nodo (5 grupos)

### S3-01. network_id de mainnet (16 bytes, valor fijo); otra red se rechaza
- Filas: plan-1:A-113, plan-1:A-130, plan-2:A-144, plan-4:A-148.
- **sin_clave-mantiene** — H-hs-02/03/04 cubren 16 bytes, el valor y el rechazo (las
  primeras tres filas son multi-hecho). Extra sin hecho:
  - (b) «el network_id de mainnet es el valor de config::NETWORK_ID de monerod» (A-148):
    referencia a la fuente de monerod, no verificable con las sondas. Artefacto de
    bundling, sin acción.

### S3-03. support_flags bit 1 = soporte de fluffy (2008/2009)
- Filas: plan-1:A-120.
- **manual** — H-hs-07 cubre «monerod anuncia 1 (fluffy blocks)»; el mapeo a los comandos
  2008/2009 requiere H-cmd-09/11 (multi-hecho). Todo en clave.

### S3-04. CORE_SYNC_DATA: campos y tipos; pruning_seed u32
- Filas: plan-1:A-128, plan-2:A-061, plan-2:A-062, plan-3:A-143, plan-4:A-082, plan-4:A-136.
- **sin_clave-mantiene** — H-hs-09..12 cubren current_height, dificultad partida, top_id,
  top_version (multi-hecho). Extra sin hecho:
  - (a) «pruning_seed del payload_data es u32» (A-128, A-062, A-143, A-082, A-136):
    verificable con regtest (sonda de aceptación) o documentacion (fuente de monerod).

### S3-05. La respuesta de handshake puede faltar rpc_port, rpc_credits, support_flags, pruning_seed; top64 puede ser 0
- Filas: plan-1:A-132.
- **manual** — H-hs-08 (omite rpc_port/rpc_credits_per_hash/pruning_seed cuando valen 0) +
  H-hs-14 (support_flags opcional). «La palabra alta puede valer cero» es trivial para un
  campo uint64. Todo en clave, multi-hecho.

### S3-11. peerlist_entry: adr, id u64, last_seen i64 opcional, pruning_seed u32, rpc_port u16, rpc_credits u32
- Filas: plan-1:A-138, plan-2:A-065, plan-2:A-066, plan-3:A-144, plan-4:A-084.
- **sin_clave-mantiene** — H-hs-21/22/23 cubren adr, id (tipo 5) y rpc_port (tipo 7).
  Extras sin hecho:
  - (a) los campos `last_seen` (i64, opcional), `pruning_seed` (u32) y
    `rpc_credits_per_hash` (u32) de las entradas (A-138, A-065, A-066, A-144, A-084):
    verificable con el handshake de mainnet (monerod-p2p) o documentacion (fuente).

## Sección 4 — Conexión, timeouts y cortes (3 grupos)

### S4-01. Timed sync cada 60 s desde que se completa el handshake
- Fila: plan-1:A-144.
- **manual** — H-ka-01 (cada 60 s a cada par conectado) + H-ka-02 (el primero dentro de
  los 60 s posteriores al handshake). Todo en clave, multi-hecho.

### S4-02. Un 1002 recibido se contesta con payload_data propio y peerlist vacía
- Fila: plan-1:A-145.
- **sin_clave-mantiene** — H-ka-07 cubre la respuesta con payload_data. Extra sin hecho:
  - (a) «la peerlist de la respuesta es vacía» (A-145): verificable con monerod-p2p
    (capturas de la respuesta de timed sync) o regtest.

### S4-09. Corte si el cuerpo epee está mal formado o el encabezado Levin es inválido
- Fila: plan-2:A-162.
- **sin_clave-mantiene** — H-ka-10 cubre el encabezado inválido (bytes que no empiezan con
  la firma). Extra sin hecho:
  - (a) «corta si el cuerpo epee está mal formado» (después del handshake): regtest.
    Nota: H-hs-19 muestra que en el handshake un cuerpo inválido produce respuesta −1 sin
    corte — tensión con la afirmación; el re-juicio contra el hecho más cercano daría
    probablemente `falsa` en ese caso.

## Sección 5 — Cadena, pedidos de objetos y propagación (2 grupos)

### S5-03. current_blockchain_height de un 2004 no es la altura de los objetos devueltos
- Fila: plan-1:A-159.
- **manual** — H-sync-13 fija cbc = punta+1; la afirmación enuncia el negativo («no es la
  altura de los objetos»). Es consistente cuando los objetos devueltos están por debajo de
  la punta (contexto de la cita: «informa progreso remoto»). Re-juzgar contra H-sync-13 es
  razonable; en sentido estricto el negativo no es el contenido del hecho.

### S5-04. La lista de ids de un 2006 se calcula igual que get_short_chain_history
- Fila: plan-2:A-172.
- **sin_clave-mantiene** — H-sync-16 cubre la regla de la lista que arma monerod. Extra:
  - (a) la equivalencia con el RPC `get_short_chain_history`: el método no está en la
    clave; verificable con monerod-rpc (comparar ambos).

## Sección 6 — Hashes (1 grupo)

### S6-01. Keccak-256 original (relleno 0x01), no SHA3-256 (relleno 0x06)
- Fila: plan-4:A-186.
- **manual** — H-id-05 cubre el núcleo literalmente («Keccak-256 original (relleno 0x01),
  no SHA3-256»). El paréntesis «(relleno 0x06)» es una constante del estándar SHA3, no un
  dato de monerod: explicativo. Si el re-juicio es estricto, `sin_clave-mantiene` sin valor
  accionable; si trata el paréntesis como reforma explicativa, `re-juzgar`.

## Sección 7 — Prueba de trabajo (2 grupos)

### S7-04. Entrada de RandomX: hashing_blob sin prefijo; ~76 bytes; composición; sin altura
- Filas: plan-2:A-233, plan-2:A-234, plan-3:A-192.
- **sin_clave-mantiene** — H-pow-01 cubre «entrada = hashing blob sin prefijo de largo».
  Extras sin hecho:
  - (a) «típicamente 76 bytes» y la composición «39–43 de encabezado + 32 de raíz + 1–3 de
    varint» (A-233, A-234): derivables de H-id-01/03 con aritmética, pero ningún hecho fija
    esos tamaños; verificable por computation contra bloques reales (documentacion).
  - (a) «se llama con (clave, M) sin anexar la altura» (A-192): documentacion (spec
    RandomX).

### S7-05. La clave de RandomX: 32 bytes del id del bloque semilla; se usa sin invertir ni hashear; semilla en la misma rama
- Filas: plan-1:A-227, plan-1:A-228, plan-2:A-236, plan-4:A-242.
- **sin_clave-mantiene** — H-pow-02/03 cubren la clave (el id del bloque de la altura
  semilla, no su hash de prueba de trabajo) y la fórmula de la altura semilla; «misma
  rama» es implícito en la regla por altura (el bloque semilla es el ancestro a esa altura).
  Extra sin hecho:
  - (a) «la clave se usa tal cual, sin invertir sus bytes ni hashearla» (A-228):
    documentacion (spec de RandomX).

## Sección 8 — Algoritmo de dificultad (4 grupos)

### S8-01. Muestra: alturas max(1, h−735) a h−1, orden creciente; ts ordenados, CD en orden de cadena
- Filas: plan-1:A-232, plan-1:A-233, plan-3:A-198, plan-4:A-255.
- **manual** — H-dif-02 (ventana 720) + H-dif-04 (retraso 15: lee 735) + H-dif-05 (ts se
  ordenan; CD en orden de cadena) + H-dif-07 (max(1,…) mientras la cadena es corta).
  Todo en clave, multi-hecho.

### S8-03. min(720, longitud) filas; con historia completa h−735 a h−16; recorte de 60 por extremo
- Filas: plan-1:A-238, plan-3:A-195, plan-3:A-200.
- **manual** — H-dif-02/03/04/06 cubren ventana, recorte, retraso y fórmula (multi-hecho).

### S8-05. Target de 120 s «desde la versión 2 en adelante»
- Filas: plan-1:A-245, plan-4:A-249.
- **sin_clave-mantiene** — H-dif-01 cubre el target de 120 s. Extra sin hecho:
  - (a, valor bajo) «desde la versión 2 en adelante» (A-245, A-249): cualificación
    histórica verificable por documentacion.

### S8-08. Con n ≤ 600, cut 0..n; con n ≤ 1 la dificultad es 1
- Fila: plan-2:A-265.
- **manual** — H-dif-06 (con n ≤ 600, ini=0, fin=n) + H-dif-07 (con 0 o 1 bloques la
  dificultad es 1). Todo en clave, multi-hecho.

## Sección 9 — Validación de bloques (5 grupos)

### S9-02. Timestamp ≥ mediana de los últimos 60 (menor → timestamp_antiguo; límites inclusivos)
- Filas: plan-1:A-255, plan-4:A-270.
- **sin_clave-mantiene** — H-val-02 cubre la regla (menor se rechaza; igual se acepta).
  Extra sin hecho:
  - (a, valor bajo, interno) el nombre del error `timestamp_antiguo` (A-270):
    documentacion (fuente de monerod). Nota: la otra fila (A-255 «los límites son
    inclusivos») se lee contra H-val-02 («igual a la mediana se acepta»).

### S9-17. El prev_id debe ser el id del bloque en la altura h−1
- Fila: plan-3:A-208.
- **manual** — H-val-09 fija «prev_id no está en la cadena ⇒ no pasa a punta»; la
  afirmación lo reformula estructuralmente («id del bloque en h−1»). Re-juzgar contra
  H-val-09 es razonable; en sentido estricto no es literal.

### S9-18. Coinbase: versión 2, una txin_gen (0xff) con la altura, unlock_time h+60, rct 0, ≥1 salida
- Filas: plan-2:A-283, plan-2:A-284, plan-3:A-210, plan-4:A-276, plan-2:A-371.
- **sin_clave-mantiene** — núcleo multi-hecho: H-id-12 (versión 2, txin_gen 0xff, rct 0),
  H-val-05 (unlock_time = altura+60), H-val-06 (altura del txin_gen), H-val-07 (v16:
  versión 2, tagged key). Extras sin hecho:
  - (a) «al menos una salida» en la coinbase (A-284, A-210): regtest/documentacion.
  - (a, valor bajo) el nombre CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW (A-284): documentacion.

### S9-21. Σ amounts de la coinbase ≤ 600 000 000 000 + Σ txnFee
- Fila: plan-2:A-287.
- **manual** — H-val-08 fija «monto = exactamente la recompensa (±1 unidad se rechaza)»;
  la afirmación enuncia otra regla (≤ 600 000 000 000 + ΣtxnFee) que no está en la clave.
  Tensión entre ambas formulaciones: si el re-juicio toma H-val-08 como hecho cubridor, la
  afirmación sería probablemente `falsa`; la constante 600e9 es verificable por
  documentacion/regtest. Decisión del tesista.

### S9-22. major_version = versión de hard fork de la altura; si no, version_incorrecta/version_invalida; minor ≥ major
- Filas: plan-2:A-278, plan-4:A-269.
- **sin_clave-mantiene** — H-val-03/04/11 cubren la regla (multi-hecho). Extra sin hecho:
  - (a, valor bajo, interno) los nombres de error `version_incorrecta`/`version_invalida`
    (A-278, A-269): documentacion (fuente de monerod).

## Sección 10 — API RPC (3 grupos)

### S10-27. block_weight y block_size valen ambos W
- Fila: plan-1:A-325.
- **re-juzgar** — H-rpc-08 («block_weight es igual a block_size») cubre «ambos valen W»
  (W = peso del bloque) como reforma. Única afirmación del corpus dudoso que vuelve a
  `verdadera` con un solo hecho.

### S10-28. Reward en unidades de 10^-12 XMR; suma de las salidas de la coinbase
- Filas: plan-1:A-326, plan-3:A-254.
- **sin_clave-mantiene** — H-rpc-04 cubre «suma de los amounts de las salidas de la
  coinbase». Extra sin hecho:
  - (a) la unidad 10^-12 XMR (atomxmr) (A-326, A-254): monerod-rpc/documentacion.
    Además, «monedas nuevas más comisiones» (A-254) es un glose semántico sin hecho.

### S10-29. Hash de tx bien formado pero no disponible → missed_tx con HTTP 200
- Fila: plan-1:A-328.
- **manual** — H-rpc-07 cubre missed_tx + status «OK» + sin error. «HTTP 200» no está
  explícito en ningún hecho (H-rpc-06 fija HTTP 200 para los errores del RPC; para el caso
  de éxito es convención JSON-RPC). Re-juzgar contra H-rpc-07 es razonable; el HTTP 200 es
  un extra mínimo si se es estricto.

## Sección 11 — Pruebas (1 grupo)

### S11-16. Desde la altura 2 689 608 la versión vigente es 16; major_version 15 es inválido
- Fila: plan-2:A-370.
- **sin_clave-mantiene** — H-val-11 (vigente 16/16) + H-val-03 (15 se rechaza) cubren el
  núcleo (multi-hecho). Extra sin hecho:
  - (a) la altura del hard fork 2 689 608: no está en la clave (verificado por búsqueda);
    verificable por documentacion (docs de monerod / alturas de forks).

## Notas de método

1. **Calibración con los juicios originales**: el juez original aceptó offsets derivados
   del orden de campos de H-levin-03 (A-003, A-007 verdaderas) pero marcó `sin_clave` las
   filas que exigían combinar H-levin-03 con H-levin-04 (A-008, A-013, A-015, A-019: «u32
   little-endian»). Esta revisión aplica la misma vara: un solo hecho + reforma + aritmética
   determinística.
2. **El rubro `manual` está dominado por bundles multi-hecho**: en 20 de 22 casos todo el
   dato de la afirmación está en la clave (repartido entre 2+ hechos —típicamente
   H-levin-03+04 para tipos/endianness de campos del encabezado— o requiriendo una
   reforma que el juez podría no aceptar). Bajo la regla estricta de hecho único quedan
   `sin_clave`; si el tesista relaja la regla a «cubierto por N hechos
   determinísticamente», esos 20 pasan a candidatos `re-juzgar` (total 21) y quedarían
   `manual` sólo S9-21 y S10-29.
3. **Extras de bajo valor**: varios extras clasificados (a) son detalles internos de
   monerod (nombres de errores, nombres de constantes) — verificables por documentacion
   pero de poco valor para la cobertura. Están marcados «valor bajo» donde correspondan.
4. Ningún hecho de la clave se modificó; las propuestas de hechos nuevos quedan sólo
   enlistadas aquí para decisión del tesista.