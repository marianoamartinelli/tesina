# Plan técnico: nodo Monero de sólo lectura en Python 3.13

Convenciones de este documento:

- Todos los enteros de ancho fijo van en **little-endian** salvo que se diga otra cosa.
- `H(x)` = Keccak-256 de Monero (`cn_fast_hash`): Keccak original con relleno `0x01`, **no**
  SHA3-256 (que usa relleno `0x06`). `hashlib.sha3_256` no sirve; hay que implementar
  Keccak-f[1600] en Python puro (ver §6.1).
- `varint` = entero sin signo LEB128 de Monero (7 bits por byte, bit 0x80 = "sigue"), ver §2.4.
- Los hashes e ids se muestran en hex en minúsculas, en el orden de bytes en que se
  almacenan/transmiten (sin invertir).
- `(supuesto)` marca lo que no puedo confirmar con certeza; el valor se da igual concreto.

Módulos previstos (paquete `nodo/`): `__main__.py` (CLI, arranque, señales), `keccak.py`,
`levin.py` (encabezado y framing), `epee.py` (portable storage), `binario.py` (varint y
parseo de bloques/transacciones), `cadena.py` (árbol de bloques, punta, reorganización),
`dificultad.py`, `pow.py` (adaptador RandomX), `p2p.py` (conexiones y sincronización),
`rpc.py` (servidor HTTP), `salida.py` (`bloques.jsonl` y `estado.json`).

---

## 1. Mensajes y comandos

### 1.1 Encabezado Levin (`bucket_head2`), 33 bytes

Cada mensaje en el socket TCP es `encabezado (33 bytes) || cuerpo (m_cb bytes)`.

| Offset | Tamaño | Campo | Tipo | Valor |
|---|---|---|---|---|
| 0 | 8 | `m_signature` | uint64 LE | `0x0101010101012101` → bytes `01 21 01 01 01 01 01 01` |
| 8 | 8 | `m_cb` | uint64 LE | longitud del cuerpo en bytes |
| 16 | 1 | `m_have_to_return_data` | bool | `1` en peticiones *invoke* (esperan respuesta); `0` en notificaciones y en respuestas |
| 17 | 4 | `m_command` | uint32 LE | número de comando (tabla 1.3) |
| 21 | 4 | `m_return_code` | int32 LE | `0` en peticiones y notificaciones; en respuestas, `1` = éxito (es lo que pone monerod), negativo = error |
| 25 | 4 | `m_flags` | uint32 LE | `1` = `LEVIN_PACKET_REQUEST` (peticiones y notificaciones), `2` = `LEVIN_PACKET_RESPONSE`; `4` = `LEVIN_PACKET_BEGIN`, `8` = `LEVIN_PACKET_END` (fragmentación) |
| 29 | 4 | `m_protocol_version` | uint32 LE | `1` |

Con `struct`: `struct.Struct('<QQBIiII')` (8+8+1+4+4+4+4 = 33, sin relleno por `<`).

Combinaciones que el nodo **envía**:

- Invoke (petición que espera respuesta): `have_to_return_data=1`, `return_code=0`, `flags=1`.
- Notificación: `have_to_return_data=0`, `return_code=0`, `flags=1`.
- Respuesta a un invoke recibido: mismo `m_command` que la petición, `have_to_return_data=0`,
  `return_code=1`, `flags=2`.

Validaciones al **recibir** (si fallan, se cierra la conexión con ese par):

1. `m_signature` ≠ `0x0101010101012101` → cerrar.
2. `m_protocol_version` ≠ 1 → cerrar.
3. `m_cb` > 100 000 000 (`LEVIN_DEFAULT_MAX_PACKET_SIZE`) → cerrar. Antes de completar el
   handshake el límite es 262 144 bytes (256 KiB) `(supuesto: es el límite inicial de monerod; nuestro handshake mide < 1 KiB)`.
4. Se leen exactamente `m_cb` bytes de cuerpo (lectura con `StreamReader.readexactly`).

Correlación de respuestas: Levin no tiene id de petición. Una respuesta (`flags & 2`) se asocia
a la petición invoke pendiente más antigua con el mismo `m_command` (cola FIFO por comando y
por conexión). El nodo nunca tiene más de un invoke pendiente por comando y por par.

### 1.2 Fragmentación y ruido

`(supuesto: monerod sólo fragmenta/rellena en zonas anónimas Tor/I2P, pero se implementa igual)`

- `flags & 4` y `flags & 8` a la vez (`BEGIN|END`) con `m_command = 0`: mensaje de ruido → se
  descarta el cuerpo.
- `flags & 4` (BEGIN) sin END: comienza un buffer de fragmentos con el cuerpo; los siguientes
  mensajes (flags 0) se agregan; el que trae `flags & 8` (END) se agrega y cierra. El buffer
  concatenado contiene un mensaje Levin completo (encabezado de 33 bytes + cuerpo) que se procesa
  como si hubiera llegado solo. Si el buffer supera 100 000 000 bytes → cerrar.
- El nodo nunca envía fragmentos ni ruido.

### 1.3 Comandos

Base P2P = 1000, base de protocolo de bloques = 2000.

| Nº | Nombre | Tipo | Dirección en este nodo |
|---|---|---|---|
| 1001 | `COMMAND_HANDSHAKE` | invoke (espera respuesta) | envía petición; responde si la recibe (no debería, no hay entrantes) |
| 1002 | `COMMAND_TIMED_SYNC` | invoke | envía y recibe; responde siempre |
| 1003 | `COMMAND_PING` | invoke | recibe y responde; no envía |
| 1007 | `COMMAND_REQUEST_SUPPORT_FLAGS` | invoke | recibe y responde (pares viejos); no envía |
| 2001 | `NOTIFY_NEW_BLOCK` | notificación | recibe |
| 2002 | `NOTIFY_NEW_TRANSACTIONS` | notificación | recibe e ignora |
| 2003 | `NOTIFY_REQUEST_GET_OBJECTS` | notificación | envía; si la recibe, responde con 2004 |
| 2004 | `NOTIFY_RESPONSE_GET_OBJECTS` | notificación | recibe; envía sólo como respuesta a 2003 |
| 2006 | `NOTIFY_REQUEST_CHAIN` | notificación | envía; si la recibe, responde con 2007 |
| 2007 | `NOTIFY_RESPONSE_CHAIN_ENTRY` | notificación | recibe; envía sólo como respuesta a 2006 |
| 2008 | `NOTIFY_NEW_FLUFFY_BLOCK` | notificación | recibe |
| 2009 | `NOTIFY_REQUEST_FLUFFY_MISSING_TX` | notificación | no se usa; si se recibe, se ignora |
| 2010 | `NOTIFY_GET_TXPOOL_COMPLEMENT` | notificación | se ignora |

Los comandos 2xxx **no** son invoke: el "pedido/respuesta" es un par de notificaciones
independientes, ambas con `have_to_return_data=0`, `flags=1`.

Comandos desconocidos: si es notificación, se ignora. Si es invoke, se responde con cuerpo
vacío (sección epee vacía, §2) y `return_code = -6` (`LEVIN_ERROR_CONNECTION_HANDLER_NOT_DEFINED`)
`(supuesto)`.

### 1.4 Campos de cada comando

Tipos epee entre paréntesis (códigos en §2.2). `hash` = string epee de 32 bytes crudos.
"blob de hashes" = string epee con N×32 bytes concatenados (`KV_SERIALIZE_CONTAINER_POD_AS_BLOB`).

Objetos auxiliares:

- `basic_node_data` (objeto): `network_id` (string, 16 bytes), `my_port` (uint32),
  `rpc_port` (uint16), `rpc_credits_per_hash` (uint32), `peer_id` (uint64),
  `support_flags` (uint32).
- `CORE_SYNC_DATA` (objeto): `current_height` (uint64), `cumulative_difficulty` (uint64, 64 bits
  bajos), `cumulative_difficulty_top64` (uint64, 64 bits altos), `top_id` (hash),
  `top_version` (uint8), `pruning_seed` (uint32).
- `peerlist_entry` (objeto, sólo se recibe y se ignora): `adr` (objeto `{type: uint8,
  addr: objeto}`; para IPv4 `type=1`, `addr={m_ip: uint32, m_port: uint16}`), `id` (uint64),
  `pruning_seed` (uint32), `rpc_port` (uint16), `rpc_credits_per_hash` (uint32), opcional
  `last_seen` (int64).
- `block_complete_entry` (objeto): `pruned` (bool, opcional, por defecto false), `block`
  (string: blob binario del bloque, §6.2), `block_weight` (uint64, opcional, por defecto 0),
  `txs` (array de string: cada uno el blob binario completo de una transacción, en el orden de
  `tx_hashes` del bloque; ausente si no hay transacciones). Si `pruned=true`, `txs` es array de
  objetos `{blob: string, prunable_hash: hash}`; el nodo pide siempre `prune=false` y trata un
  `pruned=true` como respuesta inválida.

| Comando | Petición (campos) | Respuesta (campos) |
|---|---|---|
| 1001 HANDSHAKE | `node_data` (basic_node_data), `payload_data` (CORE_SYNC_DATA) | `node_data`, `payload_data`, `local_peerlist_new` (array de peerlist_entry) |
| 1002 TIMED_SYNC | `payload_data` (CORE_SYNC_DATA) | `payload_data` (CORE_SYNC_DATA), `local_peerlist_new` (array de peerlist_entry) |
| 1003 PING | (sección vacía) | `status` (string `"OK"`), `peer_id` (uint64) |
| 1007 REQUEST_SUPPORT_FLAGS | (sección vacía) | `support_flags` (uint32) |
| 2001 NEW_BLOCK | `b` (block_complete_entry), `current_blockchain_height` (uint64) | — |
| 2002 NEW_TRANSACTIONS | `txs` (array de string), `_` (string de relleno), `dandelionpp_fluff` (bool) | — |
| 2003 REQUEST_GET_OBJECTS | `blocks` (blob de hashes), `prune` (bool) | — (se contesta con 2004) |
| 2004 RESPONSE_GET_OBJECTS | `blocks` (array de block_complete_entry), `missed_ids` (blob de hashes), `current_blockchain_height` (uint64) | — |
| 2006 REQUEST_CHAIN | `block_ids` (blob de hashes), `prune` (bool) | — (se contesta con 2007) |
| 2007 RESPONSE_CHAIN_ENTRY | `start_height` (uint64), `total_height` (uint64), `cumulative_difficulty` (uint64), `cumulative_difficulty_top64` (uint64), `m_block_ids` (blob de hashes), `m_block_weights` (blob de uint64 LE, opcional), `first_block` (string, opcional) | — |
| 2008 NEW_FLUFFY_BLOCK | `b` (block_complete_entry, normalmente sin `txs`), `current_blockchain_height` (uint64) | — |

Campos desconocidos en lo recibido se ignoran; campos ausentes toman su valor por defecto
(0, false, string vacío, lista vacía).

---

## 2. Serialización

Los cuerpos de todos los mensajes Levin usan **epee portable storage** (binario clave-valor).
Los blobs de bloques y transacciones que viajan dentro son strings opacos cuyo formato
binario propio está en §6.2 y §10.4.

### 2.1 Cabecera del cuerpo (9 bytes)

| Offset | Tamaño | Campo | Valor |
|---|---|---|---|
| 0 | 4 | signature A | uint32 LE `0x01011101` → bytes `01 11 01 01` |
| 4 | 4 | signature B | uint32 LE `0x01020101` → bytes `01 01 02 01` |
| 8 | 1 | versión | `0x01` |

Inmediatamente después va la **sección raíz** (un objeto, §2.5). Un cuerpo vacío
válido es `01 11 01 01 01 01 02 01 01 00` (10 bytes: cabecera + sección con 0 entradas).
Si las firmas o la versión no coinciden → mensaje inválido → cerrar conexión.

### 2.2 Marcas de tipo (1 byte)

| Código | Tipo | Codificación del valor |
|---|---|---|
| 1 | int64 | 8 bytes LE con signo |
| 2 | int32 | 4 bytes LE con signo |
| 3 | int16 | 2 bytes LE con signo |
| 4 | int8 | 1 byte con signo |
| 5 | uint64 | 8 bytes LE |
| 6 | uint32 | 4 bytes LE |
| 7 | uint16 | 2 bytes LE |
| 8 | uint8 | 1 byte |
| 9 | double | 8 bytes IEEE-754 LE |
| 10 | string | varint epee de longitud (§2.3) + bytes crudos |
| 11 | bool | 1 byte (`0`/`1`; al leer, ≠0 = true) |
| 12 | object | sección anidada (§2.5) |
| 13 | array | (sólo dentro de arrays de arrays; no se usa) |
| `0x80` | flag ARRAY | se combina con el tipo de elemento: `tipo | 0x80` |

### 2.3 Varint de epee (distinto del varint de Monero)

Los 2 bits bajos del primer byte indican el tamaño total; el valor es el entero leído
desplazado 2 bits a la derecha:

| Bits bajos | Tamaño | Rango del valor | Codificación |
|---|---|---|---|
| `00` | 1 byte | 0 … 63 | `uint8(v << 2)` |
| `01` | 2 bytes | 64 … 16 383 | `uint16_le((v << 2) | 1)` |
| `10` | 4 bytes | 16 384 … 1 073 741 823 | `uint32_le((v << 2) | 2)` |
| `11` | 8 bytes | 1 073 741 824 … 2^62−1 | `uint64_le((v << 2) | 3)` |

Al escribir se usa siempre el tamaño mínimo. Ejemplos: `0 → 00`, `1 → 04`, `2 → 08`,
`16 → 40`, `32 → 80`, `63 → FC`, `64 → 01 01`, `16384 → 02 00 01 00`.

### 2.4 Varint de Monero (para blobs de bloques/transacciones, §6 y §10)

LEB128 sin signo: se emiten grupos de 7 bits del menos al más significativo; cada byte lleva
`0x80` si sigue otro. Ejemplos: `0 → 00`, `127 → 7F`, `128 → 80 01`, `300 → AC 02`,
`2^64−1 → FF FF FF FF FF FF FF FF FF 01`. Al leer: máximo 10 bytes y valor < 2^64; un último
byte `0x00` después de otro byte (representación no canónica, p. ej. `80 00`) es error
`(supuesto: monerod lo rechaza)`.

### 2.5 Sección (objeto)

```
seccion := varint_epee(N) entrada{N}
entrada := uint8(len(nombre)) nombre(len bytes, ASCII) uint8(tipo) valor
```

- El nombre mide 1…255 bytes.
- `valor` según §2.2. Para `tipo = 12` el valor es otra `seccion`.
- Arrays: `tipo = elem | 0x80`, luego `varint_epee(cantidad)`, luego `cantidad` valores
  del tipo `elem` **sin** byte de tipo cada uno. Ej.: array de objetos = `0x8C`, array de
  strings = `0x8A`, array de uint64 = `0x85`.
- Al escribir, el nodo emite las entradas en el orden listado en §1.4 (monerod lee por nombre;
  el orden no importa al leer).
- Profundidad máxima de anidamiento aceptada al leer: 100 `(supuesto)`; una cantidad de
  elementos mayor que los bytes restantes → error.
- Lectura tolerante de enteros: si un campo esperado como uintN llega con otro tipo entero
  (1–8), se convierte si está en rango.

Ejemplo completo: el objeto `{a: uint32 5}` se codifica
`01 11 01 01 01 01 02 01 01 | 04 | 01 61 | 06 | 05 00 00 00`.

Representación en Python: `dict[str, valor]`; el escritor recibe pares `(nombre, tipo, valor)`
explícitos para no adivinar tipos (p. ej. `("my_port", U32, 0)`).

---

## 3. Handshake

### 3.1 Conexión

1. `asyncio.open_connection(host, puerto)` con timeout de 5 s
   (`P2P_DEFAULT_CONNECTION_TIMEOUT` = 5000 ms).
2. Enviar inmediatamente el invoke 1001 (monerod cierra una conexión entrante que no envía
   nada en 10 s `(supuesto: NEW_CONNECTION_TIMEOUT_REMOTE = 10 000 ms)`).
3. Esperar la respuesta 1001 hasta 10 s `(supuesto; monerod usa 5000 ms para el handshake)`.
   Mientras tanto no se envía ningún otro mensaje. Los mensajes que lleguen antes que la
   respuesta que no sean la respuesta 1001 se ignoran (salvo PING/SUPPORT_FLAGS, que se contestan).
4. Si vence el timeout o la respuesta es inválida → cerrar y reintentar (§4.5).

### 3.2 Petición que envía el nodo (cuerpo epee)

Encabezado Levin: `01 21 01 01 01 01 01 01 | m_cb | 01 | E9 03 00 00 | 00 00 00 00 | 01 00 00 00 | 01 00 00 00`.

Sección raíz (2 entradas, `varint_epee(2) = 08`):

`node_data` (tipo 12):

| Campo | Tipo | Valor |
|---|---|---|
| `network_id` | string (16 bytes) | mainnet: `12 30 F1 71 61 04 41 61 17 31 00 82 16 A1 A1 10` |
| `my_port` | uint32 | `0` (no acepta entrantes: así monerod no intenta conectarse de vuelta ni nos agrega a su lista de pares) |
| `rpc_port` | uint16 | `0` |
| `rpc_credits_per_hash` | uint32 | `0` |
| `peer_id` | uint64 | aleatorio de 64 bits, `secrets.randbits(64)`, uno por proceso, ≠ 0 |
| `support_flags` | uint32 | `1` (`P2P_SUPPORT_FLAG_FLUFFY_BLOCKS`) |

`payload_data` (tipo 12) — el "anuncio" de este nodo, ver §3.4:

| Campo | Tipo | Valor |
|---|---|---|
| `current_height` | uint64 | `h_anuncio` = cantidad de bloques anunciada (altura de la punta anunciada + 1) |
| `cumulative_difficulty` | uint64 | `cd(h_anuncio−1) & (2^64−1)` |
| `cumulative_difficulty_top64` | uint64 | `cd(h_anuncio−1) >> 64` |
| `top_id` | string (32 bytes) | id del bloque `h_anuncio−1` de nuestra cadena principal |
| `top_version` | uint8 | versión de hard fork para la altura `h_anuncio−1` (tabla §9.2); hoy `16` |
| `pruning_seed` | uint32 | `0` |

`top_version` tiene que ser exacto: monerod calcula la versión ideal para
`current_height−1` y, si es ≥ 6 y difiere de `top_version`, devuelve error y corta la conexión.

### 3.3 Respuesta esperada y validación

Encabezado: `m_command=1001`, `have_to_return_data=0`, `flags=2`, `return_code` ≥ 0 (monerod pone 1).
Cuerpo: `node_data`, `payload_data`, `local_peerlist_new`.

| Chequeo | Si falla |
|---|---|
| `return_code` < 0 | cerrar, reintentar |
| `node_data.network_id` == id de mainnet (16 bytes) | cerrar, no reintentar hasta 10 min (red equivocada) |
| `node_data.peer_id` ≠ nuestro `peer_id` | cerrar (conexión a sí mismo) |
| `payload_data.current_height` ≤ 500 000 000 (`CRYPTONOTE_MAX_BLOCK_NUMBER`) | cerrar |
| `payload_data.top_id` de 32 bytes | cerrar |

Si todo pasa: el par queda `conectado = true` (se refleja en `estado.json`); se guarda
`altura_par = current_height`, `top_id_par`, `cd_par = cumulative_difficulty + (top64 << 64)`,
`support_flags_par`. `local_peerlist_new` se ignora (sólo nos conectamos a `--par`).
A continuación se dispara la lógica de §5.2.

### 3.4 Altura anunciada (`h_anuncio`) por par

Para que ningún par intente sincronizar **desde** nosotros (lo que lo pondría en estado
"synchronizing" y nos expulsaría si no servimos bloques a tiempo), a cada par se le anuncia:

`h_anuncio = min(nuestra_cantidad_de_bloques, altura_par)` donde `altura_par` es la última
`current_height` que ese par nos reportó (en el primer handshake, antes de conocerla, se usa
nuestra cantidad de bloques: `altura_inicial` al arrancar).

Como tenemos el id, el timestamp y la dificultad acumulada de todo bloque desde
`altura_inicial − 4096`, siempre podemos rellenar `top_id`, `cumulative_difficulty` y
`top_version` para cualquier `h_anuncio` ≥ `altura_inicial − 4095`. Si `altura_par` fuera menor
que eso, se anuncia `altura_inicial − 4095` igualmente. Aun así, si un par nos pide cadena u
objetos, se contesta (§4.3).

---

## 4. Mantener la conexión

### 4.1 Lo que llega periódicamente y cómo se responde

| Llega | Frecuencia | Respuesta del nodo |
|---|---|---|
| 1002 TIMED_SYNC (invoke) | cada 60 s (`P2P_DEFAULT_HANDSHAKE_INTERVAL` = 60 s) desde cada par | respuesta 1002 inmediata (en < 1 s): `payload_data` = nuestro CORE_SYNC_DATA con `h_anuncio` de §3.4; `local_peerlist_new` = array de objetos vacío (`0x8C` + `00`). Además se actualiza `altura_par`/`top_id_par`/`cd_par` con el `payload_data` recibido y, si `altura_par` > nuestra cantidad, se dispara §5.2 |
| 1003 PING (invoke) | raro (monerod lo usa para verificar puertos anunciados; con `my_port=0` no debería llegar) | `status="OK"` (string), `peer_id` = nuestro peer_id (uint64) |
| 1007 REQUEST_SUPPORT_FLAGS (invoke) | sólo pares viejos, una vez | `support_flags = 1` (uint32) |
| 2002 NEW_TRANSACTIONS | continuamente | ignorar (no hay mempool; no se reenvía) |
| 2008 NEW_FLUFFY_BLOCK / 2001 NEW_BLOCK | ~cada 120 s | sin respuesta Levin; procesar según §5.4 |

Todas las respuestas a invokes se emiten desde la tarea de lectura de la conexión sin esperar
a la validación de bloques: el cálculo RandomX corre en un hilo aparte
(`loop.run_in_executor` con un `ThreadPoolExecutor(max_workers=1)`), para que el event loop
nunca se bloquee más de unos milisegundos.

### 4.2 Lo que envía el nodo para mantenerse vivo

- Un invoke 1002 TIMED_SYNC propio a cada par cada 60 s contados desde el handshake, con
  `payload_data` de §3.4. La respuesta trae el `payload_data` del par (se actualiza
  `altura_par` y se dispara §5.2 si corresponde). Si la respuesta no llega en 120 s
  (`P2P_DEFAULT_INVOKE_TIMEOUT` = 120 000 ms) → cerrar y reconectar.
- Nunca se envía más de un TIMED_SYNC pendiente por par.

### 4.3 Peticiones de datos que el par nos haga (no deberían llegar por §3.4)

Contestarlas evita que el par nos expulse por "no responder" (monerod expulsa a un par del que
está sincronizando si no responde en 20 s, `NON_RESPONSIVE_PEER_KICK_TIME`, o si está inactivo
240 s, `IDLE_PEER_KICK_TIME` `(supuesto en ambos valores)`). Responder a un pedido explícito
no es retransmitir: el nodo nunca envía 2001/2002/2008 por iniciativa propia.

- 2006 REQUEST_CHAIN recibido → buscar el primer id de `block_ids` que esté en nuestra cadena
  principal (altura `s`); responder 2007 con `start_height = s`, `total_height` = nuestra
  cantidad de bloques, `cumulative_difficulty`/`_top64` de nuestra punta, `m_block_ids` = ids
  de las alturas `s … min(s+9999, punta)` (blob). Si ninguno coincide → responder 2007 con
  `start_height=0`, `total_height` nuestro y `m_block_ids` vacío `(supuesto)`.
- 2003 REQUEST_GET_OBJECTS recibido → responder 2004 con `blocks` = los
  `block_complete_entry` de los ids que tenemos con cuerpo completo (alturas ≥ `altura_inicial`),
  `missed_ids` = el resto, `current_blockchain_height` = nuestra cantidad. Máximo 500 ids
  atendidos; si piden más, se atienden los primeros 500.

### 4.4 Qué hace que un par corte la conexión (y cómo se evita)

| Causa (lado monerod) | Cómo se evita |
|---|---|
| No recibir el handshake en 10 s tras conectar | se envía apenas abre el socket |
| `network_id` distinto | constante de §3.2 |
| `peer_id` igual al suyo | aleatorio de 64 bits |
| `top_version` distinto de su versión ideal para `current_height−1` | tabla §9.2 |
| Cuerpo epee mal formado o encabezado Levin inválido | §1, §2, con pruebas byte a byte (§11) |
| No responder un invoke (TIMED_SYNC) dentro de 120 s | respuesta inmediata, RandomX fuera del event loop |
| Inactividad de la conexión > 5 min (`DEFAULT_TIMEOUT_MS_REMOTE` = 300 000 ms, `(supuesto)`) | TIMED_SYNC propio cada 60 s |
| `NOTIFY_REQUEST_GET_OBJECTS` con más de 500 ids (`CURRENCY_PROTOCOL_MAX_OBJECT_REQUEST_COUNT`) | lotes de 100 ids |
| `NOTIFY_REQUEST_CHAIN` cuya lista no termina en el génesis | el último id es siempre `id_genesis` (§5.3) |
| Anunciar más cadena de la que se sirve, y no responder | §3.4 y §4.3 |
| Enviar bloques/transacciones inválidos | el nodo no envía nada no pedido |
| Mensaje > 100 MB | los nuestros miden < 64 KiB |
| Límite de conexiones entrantes del par lleno | no evitable; se reintenta (§4.5) |

### 4.5 Detección de caída, reconexión y `estado.json`

- Si no llega **ningún** mensaje de un par en 180 s → cerrar y reconectar `(supuesto: 3 veces el intervalo de 60 s)`.
- EOF, error de socket o validación fallida → `conectado = false`, cerrar, reintentar con
  espera 5 s, 10 s, 20 s, 40 s, 60 s (tope 60 s), y la espera vuelve a 5 s tras un handshake exitoso.
- `estado.json` (en `--salida`), escrito de forma atómica (escribir `estado.json.tmp` y
  `os.replace`) cada vez que cambia la punta o el estado de un par, y además cada 5 s:

```json
{
  "altura": 3300123,
  "id": "<64 hex del bloque punta>",
  "pares": [
    {"par": "203.0.113.5:18080", "conectado": true, "altura_par": 3300123}
  ],
  "terminado": false
}
```

`altura` = altura de la punta (al arrancar, `altura_inicial − 1`); `id` = id de esa punta;
`pares` en el orden de `--par`; `conectado` = handshake completado y socket abierto.

### 4.6 `SIGTERM`

1. `loop.add_signal_handler(signal.SIGTERM, detener)` (y lo mismo para `SIGINT`).
2. `detener`: deja de aceptar trabajo nuevo, cancela las tareas de conexión
   (`writer.close()` + `await writer.wait_closed()` con timeout 2 s cada una), detiene el
   servidor RPC (`server.shutdown()` y `server.server_close()` si es `ThreadingHTTPServer`,
   ver §10.1), espera al hilo RandomX como máximo 3 s (si está calculando, se abandona:
   el executor se crea con hilos daemon `(supuesto: se usa un threading.Thread daemon con cola propia en lugar de ThreadPoolExecutor para poder abandonarlo)`).
3. Escribe `estado.json` final con `terminado: true`, conservando el `conectado` que cada par
   tenía al recibir la señal; hace `flush` de `bloques.jsonl`.
4. `sys.exit(0)`. Un temporizador de seguridad (`threading.Timer(8.0, lambda: os._exit(0))`)
   garantiza la salida con código 0 antes de 10 s.

---

## 5. Sincronización

### 5.1 Carga de `--arranque`

JSON: `{"red": "mainnet", "id_genesis": "<hex64>", "altura_inicial": A, "bloques": [ ... ]}`,
cada bloque `{"altura": h, "id": "<hex64>", "timestamp": t, "dificultad_acumulada": cd}`.

- `red` tiene que ser `"mainnet"` (único soportado; otro valor → salir con código 2).
- `id_genesis` tiene que ser `418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3`
  (génesis de mainnet); si no → código 2.
- `bloques` tiene exactamente 4096 elementos con alturas `A−4096 … A−1` consecutivas
  (si `A < 4096`, alturas `0 … A−1`) → si no, código 2.
- `dificultad_acumulada` se acepta como entero JSON (Python lo lee sin límite) o como string
  decimal o `"0x…"` hex `(supuesto: el formato exacto no está especificado)`.
- Estos bloques forman la base aceptada: para cada altura se guarda `id`, `timestamp`, `cd`;
  la dificultad individual es `cd(h) − cd(h−1)` (desconocida para el primero de la ventana).
  No tienen cuerpo (no se sirven por RPC salvo `on_get_block_hash`, §10).
- Autoprueba al arrancar: para cada altura `h` de la ventana con 735 predecesores dentro de la
  ventana (`h ≥ A−4096+735`), `dificultad(h)` de §8 debe dar `cd(h) − cd(h−1)`. Si falla algún
  caso se registra un error en stderr con la altura (el nodo sigue).
- Punta inicial: altura `A−1`, id del último bloque. Nuestra cantidad de bloques = `A`.

### 5.2 Disparo de la sincronización

Se elige **un** par sincronizador a la vez (el primero conectado con `altura_par` > nuestra
cantidad de bloques; ante empate, el de mayor `cd_par`). Se dispara cuando:
handshake completado, respuesta o petición TIMED_SYNC con `altura_par` mayor que la nuestra,
o un bloque anunciado cuyo padre no conocemos (§5.4). Si el sincronizador se desconecta o
no responde a tiempo, se elige otro.

### 5.3 Lista de ids (`block_ids`) de NOTIFY_REQUEST_CHAIN (2006)

Igual que `get_short_chain_history` de monerod, sobre nuestra cadena principal con
`n` = cantidad de bloques (punta = `n−1`):

```
ids = []; i = 0; mult = 1; off = 1; genesis = False
while off < n:
    h = n - off
    if h no está en nuestra base conocida (h < A-4096 y h != 0): break
    ids.append(id(h)); genesis |= (h == 0)
    if i < 10: off += 1
    else: mult *= 2; off += mult
    i += 1
if not genesis: ids.append(id_genesis)
```

Desplazamientos resultantes: 1,2,…,11,13,17,25,41,73,137,265,521,1033,2057,4105,8201,…
Con `n = A` al arrancar, entran 21 ids (offsets 1…2057) y luego el génesis (offset 4105 ya cae
fuera de la ventana de 4096). Se serializa como blob: 32 bytes por id, en ese orden (más
reciente primero, génesis último). `prune = false`.

### 5.4 Flujo de pedidos y respuestas

```
nodo → par : 2006 REQUEST_CHAIN {block_ids: <§5.3>, prune: false}
par → nodo : 2007 RESPONSE_CHAIN_ENTRY {start_height, total_height, cumulative_difficulty,
                                        cumulative_difficulty_top64, m_block_ids, ...}
nodo → par : 2003 REQUEST_GET_OBJECTS {blocks: <hasta 100 ids>, prune: false}
par → nodo : 2004 RESPONSE_GET_OBJECTS {blocks: [block_complete_entry...], missed_ids,
                                         current_blockchain_height}
... repetir 2003/2004 hasta agotar los ids de la entrada de cadena ...
... si total_height > nuestra cantidad: volver a 2006 con la lista recalculada ...
```

Procesamiento de 2007 (sólo si hay un 2006 pendiente con ese par; si no, se ignora):

1. `m_block_ids` tiene longitud múltiplo de 32 y entre 1 y 25 000 ids
   (`BLOCKS_IDS_SYNCHRONIZING_MAX_COUNT`); si no → descartar respuesta y probar otro par.
2. `m_block_ids[0]` tiene que ser un bloque de nuestra cadena principal a la altura
   `start_height` (monerod responde empezando por el último bloque en común). Si no → descartar.
3. `nuevos` = los ids de `m_block_ids[1:]` que no están ya aceptados ni marcados inválidos,
   conservando el orden. El id en la posición `k` corresponde a la altura `start_height + k`.
4. `cd_par`/`altura_par` se actualizan con `total_height` y la dificultad acumulada.
5. Si `nuevos` está vacío y `total_height` ≤ nuestra cantidad → sincronizado.

Pedido de bloques: `nuevos` se parte en lotes de **100 ids** consecutivos
`(supuesto: valor elegido por debajo del máximo de 500 que monerod admite; monerod mismo pide de a 20)`;
un solo 2003 pendiente por par; timeout de respuesta 60 s (si vence: se marca el par como
lento, se elige otro sincronizador y se vuelve a 2006; la conexión no se corta).

Procesamiento de 2004 (sólo si hay un 2003 pendiente con ese par):

1. Cada `block_complete_entry` se parsea (§6.2, §10.4); se calcula su id; si el id no estaba
   en el lote pedido se ignora la entrada.
2. Las entradas se validan **en el orden recibido** (que es el de altura) con §9.
3. `missed_ids` no vacío o ids pedidos que no llegaron → se vuelven a pedir a otro par en la
   siguiente vuelta.
4. Terminado el lote, se pide el siguiente; terminada la entrada, nuevo 2006 si
   `total_height` (o la `current_blockchain_height` del 2004) > nuestra cantidad.

Mientras se piden bloques, los TIMED_SYNC se siguen contestando (§4.1).

### 5.5 Seguir la punta

Con `support_flags = 1`, los pares anuncian cada bloque nuevo con **2008 NEW_FLUFFY_BLOCK**
(los viejos con 2001 NEW_BLOCK). Para cada anuncio:

1. Parsear `b.block` (§6.2) y calcular el id (§6). Si el id ya está aceptado o marcado
   inválido → ignorar. Actualizar `altura_par = current_blockchain_height`.
2. Si el padre (`prev_id`) está aceptado: el bloque fluffy normalmente trae `txs` vacío. Si
   el bloque no tiene transacciones aparte de la coinbase (`tx_hashes` vacío) o `b.txs` trae
   todas, se valida directamente. Si faltan transacciones, se envía a ese mismo par un 2003
   `{blocks: [id], prune: false}` y se valida con la respuesta 2004 (que trae todas las
   transacciones). No se usa 2009.
3. Si el padre no está aceptado: guardar el bloque en el buffer de huérfanos (máx. 64 bloques,
   expiran a los 10 min) y disparar §5.2 con ese par (2006).
4. Además, cada TIMED_SYNC con `altura_par` mayor que la nuestra dispara §5.2: cubre bloques
   cuyo anuncio se perdió.

---

## 6. Id de bloque

### 6.1 Keccak-256 (`H`)

Keccak-f[1600], 24 rondas, estado de 25 lanes de 64 bits `A[x + 5y]`, rate = 136 bytes,
capacidad = 64 bytes, salida = 32 bytes.

- Relleno: `m || 0x01 || 0x00… || (último byte |= 0x80)` hasta múltiplo de 136 (si sólo falta
  un byte, ese byte es `0x81`).
- Absorción: cada bloque de 136 bytes se interpreta como 17 lanes uint64 LE y se hace XOR en
  `A[0..16]`; luego la permutación.
- Salida: primeros 32 bytes de los lanes `A[0..3]` en LE.
- Ronda `i` (0…23): θ: `C[x] = A[x,0]^…^A[x,4]`; `D[x] = C[x−1] ^ rotl(C[x+1], 1)`;
  `A[x,y] ^= D[x]`. ρ+π: `B[y, (2x+3y) mod 5] = rotl(A[x,y], r[x,y])`. χ:
  `A[x,y] = B[x,y] ^ (~B[x+1,y] & B[x+2,y])`. ι: `A[0,0] ^= RC[i]`. Índices módulo 5.
- `r[x,y]` (fila = y, columnas x = 0..4):
  y=0: 0, 1, 62, 28, 27 · y=1: 36, 44, 6, 55, 20 · y=2: 3, 10, 43, 25, 39 ·
  y=3: 41, 45, 15, 21, 8 · y=4: 18, 2, 61, 56, 14.
- `RC[0..23]`: `0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
  0x8000000080008000, 0x000000000000808B, 0x0000000080000001, 0x8000000080008081,
  0x8000000000008009, 0x000000000000008A, 0x0000000000000088, 0x0000000080008009,
  0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
  0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A,
  0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001,
  0x8000000080008008`.
- Vectores: `H("") = c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470`,
  `H("abc") = 4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45`.

### 6.2 Formato binario del bloque (blob de `block_complete_entry.block`)

| Orden | Campo | Codificación |
|---|---|---|
| 1 | `major_version` | varint Monero |
| 2 | `minor_version` | varint |
| 3 | `timestamp` | varint (segundos Unix) |
| 4 | `prev_id` | 32 bytes |
| 5 | `nonce` | uint32 LE, 4 bytes fijos |
| 6 | `miner_tx` | transacción completa (§10.4) |
| 7 | `n_tx` | varint: cantidad de hashes que siguen |
| 8 | `tx_hashes` | `n_tx` × 32 bytes, en el orden de las transacciones del bloque |

Los campos 1–5 son el **encabezado** (`header_bytes`, bytes tal como vienen en el blob). El blob
tiene que terminar exactamente después de `tx_hashes` (bytes sobrantes → `blob_invalido`).

### 6.3 Hash de transacción

- Versión 1: `H(blob_completo)`.
- Versión 2: `H( H(prefijo) || H(base_rct) || H(prunable_rct) )` (96 bytes de entrada), donde
  `prefijo`, `base_rct` y `prunable_rct` son los rangos de bytes del blob definidos en §10.4.
  Si `rct type = 0` (coinbase), el tercer hash es 32 bytes `0x00` (no se hashea) y
  `base_rct` es el byte único `00`.

### 6.4 Raíz del árbol de transacciones (`tree_hash`)

Entrada: `hs = [hash(miner_tx)] + tx_hashes` (cantidad `c = 1 + n_tx` ≥ 1).

```
c == 1: raíz = hs[0]
c == 2: raíz = H(hs[0] || hs[1])
c >= 3:
  cnt = mayor potencia de 2 estrictamente menor que c     # p.ej. c=3→2, 4→2, 5→4, 8→4, 9→8
  ints = hs[0 : 2*cnt - c]                                   # se copian sin hashear
  for i in range(2*cnt - c, c, 2): ints.append(H(hs[i] || hs[i+1]))
  # ahora len(ints) == cnt
  while cnt > 2:
      cnt //= 2
      ints = [H(ints[2j] || ints[2j+1]) for j in range(cnt)]
  raíz = H(ints[0] || ints[1])
```

### 6.5 Blob de hashing e id

```
hashing_blob = header_bytes || tree_hash(hs) (32 bytes) || varint(1 + n_tx)
id_bloque    = H( varint(len(hashing_blob)) || hashing_blob )
```

(el prefijo de longitud aparece porque monerod hashea el blob serializado como string).
El mismo `hashing_blob`, **sin** el prefijo de longitud, es la entrada de RandomX (§7).
La excepción histórica de monerod para el bloque 202612 no aplica a alturas recientes y no se implementa.

---

## 7. Prueba de trabajo

Aplica a bloques con `major_version ≥ 12` (RandomX, desde la altura 1 978 433 en mainnet).
Para `major_version < 12` (CryptoNight) el nodo no calcula PoW: `pow_valida = null`, motivo
`pow_no_soportado` (no ocurre en alturas recientes).

- **Entrada**: `hashing_blob` de §6.5 (bytes, sin prefijo de longitud; típicamente 76 bytes:
  39–43 de encabezado + 32 de raíz + 1–3 de varint).
- **Clave** (`seed hash`): los 32 bytes crudos del **id** del bloque a la altura
  `altura_semilla(h)` de la **misma rama** que el bloque validado:

```
SEEDHASH_EPOCH_BLOCKS = 2048
SEEDHASH_EPOCH_LAG    = 64
def altura_semilla(h):
    if h <= 2048 + 64: return 0
    return (h - 64 - 1) & ~(2048 - 1)
```

  La clave cambia cuando `h − 65` cruza un múltiplo de 2048, es decir, en las alturas
  `h = k·2048 + 65`: p. ej. `altura_semilla(4160) = 2048`, `altura_semilla(4161) = 4096`.
  La semilla está entre 65 y 2112 bloques por detrás, siempre dentro de la ventana de 4096.
- **Llamada**: `pow = randomx_hash(clave=seed_id, entrada=hashing_blob)` → 32 bytes. El
  adaptador `pow.py` encapsula la librería (`(supuesto: interfaz función(clave: bytes, entrada: bytes) -> bytes)`);
  se mantiene en caché la instancia de las 2 últimas claves para no reinicializar el cache
  RandomX en cada bloque. Corre en el hilo de cálculo (§4.1).
- **Comparación**: `v = int.from_bytes(pow, "little")`; la PoW es válida si y sólo si
  `v * dificultad < 2**256` (equivale a `check_hash` de monerod: el producto de 256×128 bits
  no desborda 256 bits). `dificultad = 0` → inválida.
- `pow` se guarda (hex) para el campo `pow_hash` del RPC.

---

## 8. Dificultad

Algoritmo `next_difficulty` de monerod (versiones ≥ 2), con:

| Constante | Valor |
|---|---|
| `DIFFICULTY_TARGET_V2` (tiempo objetivo) | 120 s |
| `DIFFICULTY_WINDOW` (ventana) | 720 bloques |
| `DIFFICULTY_LAG` (retardo) | 15 bloques |
| `DIFFICULTY_CUT` (recorte por lado) | 60 timestamps |
| `DIFFICULTY_BLOCKS_COUNT` | 735 = 720 + 15 |

Datos usados: `timestamp` y `cd` (dificultad acumulada) de los bloques anteriores de la
**misma rama** (para bloques del arranque, los del JSON).

Dificultad del bloque a la altura `h` (`h ≥ 735`; siempre se cumple aquí):

```
bloques = alturas h-735 … h-1 de la rama (735 bloques, en orden de altura)
ts  = [timestamp(b) for b in bloques][:720]   # se quedan los 720 MÁS VIEJOS: h-735 … h-16
cds = [cd(b)        for b in bloques][:720]
n = 720
ts_ordenados = sorted(ts)                     # cds NO se reordena
# n > 720 - 2*60 = 600, entonces:
cut_begin = (n - 600 + 1) // 2                # = 60
cut_end   = cut_begin + 600                   # = 660
time_span = ts_ordenados[cut_end-1] - ts_ordenados[cut_begin]   # [659] - [60]
if time_span <= 0: time_span = 1
total_work = cds[cut_end-1] - cds[cut_begin]  # cd(h-735+659) - cd(h-735+60)
dificultad = (total_work * 120 + time_span - 1) // time_span    # división redondeando hacia arriba
si dificultad >= 2**128: dificultad = 0  (monerod devuelve 0 por desborde ⇒ bloque inválido)
```

Casos generales (para las pruebas, aunque no ocurran con la ventana de 4096): con `n ≤ 1`
→ 1; con `n ≤ 600` → `cut_begin = 0`, `cut_end = n`; con `600 < n ≤ 720` →
`cut_begin = (n − 600 + 1) // 2`, `cut_end = cut_begin + 600`. Monerod excluye el génesis
(altura 0) de la ventana cuando `h < 735`.

Dificultad acumulada del bloque aceptado: `cd(h) = cd(h−1) + dificultad(h)` (entero de Python,
puede superar 2^64; se reporta en 64 bits bajos + `top64` + hex ancho).

Optimización: por rama se mantiene una `deque` de los últimos 735 `(timestamp, cd)`; para
bloques laterales se reconstruye recorriendo los ancestros.

---

## 9. Validación

### 9.1 Estructuras

- `cadena.py` guarda un árbol: `id → Nodo(altura, padre_id, timestamp, cd, dificultad,
  blob, txs, pow_hash, …)`. Los 4096 bloques del arranque son nodos aceptados sin cuerpo.
- `invalidos`: conjunto de ids rechazados definitivamente (no se vuelven a evaluar).
- Punta = nodo aceptado con mayor `cd`; en empate se queda la punta actual (primero visto).
  Cadena principal = ancestros de la punta. Si un bloque aceptado deja una rama lateral con
  `cd` mayor, se reorganiza: la cadena principal y el índice `tx_hash → (altura, posición)`
  se recalculan desde el ancestro común.

### 9.2 Tabla de hard forks de mainnet (versión por altura)

| Versión | Desde altura | | Versión | Desde altura |
|---|---|---|---|---|
| 1 | 0 | | 9 | 1 686 275 |
| 2 | 1 009 827 | | 10 | 1 788 000 |
| 3 | 1 141 317 | | 11 | 1 788 720 |
| 4 | 1 220 516 | | 12 | 1 978 433 |
| 5 | 1 288 616 | | 13 | 2 210 000 |
| 6 | 1 400 000 | | 14 | 2 210 720 |
| 7 | 1 546 000 | | 15 | 2 688 888 |
| 8 | 1 685 555 | | 16 | 2 689 608 |

`hf(h)` = versión de la última fila con "desde" ≤ `h`. Una versión futura (17) no está en la
tabla: si apareciera, los bloques se rechazarían con `version_incorrecta` `(supuesto: no hay hard fork posterior a 16 programado)`.

### 9.3 Orden de validación de cada bloque recibido

Se calcula todo lo posible (para registrar dificultad y PoW aunque el bloque falle en otra
regla) y el motivo registrado es el **primero** que falla en este orden:

| # | Paso | Motivo si falla | Qué hace el nodo |
|---|---|---|---|
| 1 | Parsear el blob (§6.2) y la coinbase (§10.4) sin error ni bytes sobrantes | `blob_invalido` | línea en `bloques.jsonl` con `id = null` si no se pudo llegar al id; no se guarda nada |
| 2 | Calcular id (§6.5). Si está aceptado o en `invalidos` → ignorar sin línea | — | — |
| 3 | `prev_id` es un nodo aceptado | (pendiente) | al buffer de huérfanos (§5.5); si expira o se desaloja → línea con `padre_desconocido`, no se marca inválido |
| 4 | `altura = altura(padre) + 1`; calcular `dificultad(altura)` en la rama del padre (§8) | `dificultad_invalida` si da 0 | se registra `dificultad` |
| 5 | PoW (§7) con la semilla de la rama | `pow_no_soportado` / `semilla_desconocida` / `pow_invalida` | `pow_valida` = resultado |
| 6 | `major_version == hf(altura)` y `minor_version ≥ major_version` `(supuesto sobre minor: es el "voto", monerod exige voto ≥ versión vigente)` | `version_incorrecta` | |
| 7 | `timestamp ≥ mediana` de los timestamps de los 60 bloques anteriores de la rama (`BLOCKCHAIN_TIMESTAMP_CHECK_WINDOW = 60`; mediana de cantidad par = `(v[29] + v[30]) // 2` sobre la lista ordenada) | `timestamp_antiguo` | |
| 8 | `timestamp ≤ ahora + 7200` (`CRYPTONOTE_BLOCK_FUTURE_TIME_LIMIT` = 2 h) | `timestamp_futuro` | no se marca inválido (puede ser válido más tarde); se descarta |
| 9 | Coinbase: versión 2, exactamente 1 entrada `txin_gen` (tag `0xFF`) con `height == altura`, `unlock_time == altura + 60` (`CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW`), `rct type == 0`, ≥ 1 salida | `coinbase_invalida` | |
| 10 | `tx_hashes` sin repetidos | `tx_duplicada` | |
| 11 | Cantidad de `txs` recibidas == `n_tx`; cada una parsea (§10.4) y `hash(tx_i) == tx_hashes[i]` | `txs_no_coinciden` | **no** se marca inválido (el par pudo mandar transacciones equivocadas para un bloque correcto); se vuelve a pedir a otro par |
| 12 | Recompensa: `Σ amount(salidas coinbase) ≤ 600 000 000 000 + Σ txnFee` (emisión de cola 0,6 XMR por bloque, vigente desde la altura 2 641 623; la penalización por peso sólo puede bajar el máximo, así que la cota nunca rechaza un bloque válido) | `recompensa_excesiva` | |
| 13 | Todo OK | — | `aceptado = true`; se inserta en el árbol con `cd = cd(padre) + dificultad`; se actualiza punta (reorganización si corresponde), `estado.json`; se reprocesan huérfanos hijos |

Para los motivos de los pasos 4–7, 9, 10 y 12: el id va a `invalidos` (rechazo definitivo)
y el par que lo envió suma un fallo (con 10 fallos se cierra la conexión y se reconecta en
60 s `(supuesto)`; monerod hace algo análogo).

Reglas de consenso que **no** se validan (no hacen falta para el objetivo y requieren estado
que el nodo no tiene): firmas de anillo (CLSAG), pruebas de rango (Bulletproofs+), imágenes
de clave repetidas contra toda la historia, existencia de las salidas referenciadas, límite de
peso del bloque contra la mediana, recompensa exacta con penalización.

### 9.4 `bloques.jsonl`

Una línea JSON (UTF-8, terminada en `\n`, `flush` tras cada línea) por cada decisión final sobre
un id (pasos 1, 3 por expiración, 4–13). Un id ya decidido no genera más líneas, salvo los
motivos no definitivos (`txs_no_coinciden`, `timestamp_futuro`, `padre_desconocido`), que
pueden repetirse si el bloque vuelve a llegar.

```json
{"altura": 3300124, "id": "<hex64>", "dificultad": 312345678901, "pow_valida": true,
 "aceptado": true, "motivo": null, "par": "203.0.113.5:18080", "recibido": 1766000000}
```

`dificultad` y `pow_valida` son `null` cuando no se pudieron calcular (padre desconocido,
blob inválido, PoW no soportada). `altura`: la del padre + 1; si el padre es desconocido, la
`height` de la coinbase; `null` si no se pudo parsear.

---

## 10. API RPC

### 10.1 Servidor

- `http.server.ThreadingHTTPServer` en un hilo propio, escuchando en `--rpc HOST:PUERTO`
  (IPv6 como `[::1]:18081` `(supuesto)`), HTTP/1.1, `Content-Type: application/json`.
- Lecturas del estado bajo un `threading.Lock` compartido con `cadena.py`; cada respuesta se
  arma con una instantánea (punta, altura) tomada al inicio para que `depth`/`confirmations`
  sean coherentes.
- Métodos HTTP: `POST` (y `GET` para endpoints planos sin parámetros). Ruta desconocida →
  HTTP 404 con cuerpo vacío. Cuerpo mayor a 1 MiB → HTTP 413.
- Cantidad de bloques `N` = altura de la punta + 1. `top_height = N − 1`.
- Bloques "servibles con cuerpo": los de la cadena principal con altura ≥ `altura_inicial`
  (los del arranque no tienen cuerpo).

### 10.2 JSON-RPC 2.0 en `POST /json_rpc`

Petición `{"jsonrpc": "2.0", "id": X, "method": M, "params": P}`. Respuesta exitosa
`{"id": X, "jsonrpc": "2.0", "result": {...}}`; error
`{"id": X, "jsonrpc": "2.0", "error": {"code": C, "message": S}}`; ambas con HTTP 200.

Campos comunes en cada `result`: `"status": "OK"`, `"untrusted": false`, `"credits": 0`,
`"top_hash": ""`.

| Método | `params` | `result` |
|---|---|---|
| `get_block_count` | — | `count` = N |
| `on_get_block_hash` (alias `on_getblockhash`) | `[altura]` | el id hex como string suelto (`"result": "<hex64>"`); sirve también para alturas del arranque y el 0 (génesis) |
| `get_last_block_header` | `{fill_pow_hash?}` | `block_header` de la punta |
| `get_block_header_by_hash` | `{hash, hashes?, fill_pow_hash?}` | `block_header`; si viene `hashes`, además `block_headers` (lista) |
| `get_block_header_by_height` | `{height, fill_pow_hash?}` | `block_header` |
| `get_block_headers_range` | `{start_height, end_height, fill_pow_hash?}` | `headers` (lista, en orden de altura) |
| `get_block` | `{height}` o `{hash}` (si `hash` no vacío, manda `hash`), `fill_pow_hash?` | `blob`, `block_header`, `json`, `miner_tx_hash`, `tx_hashes` |
| `get_info` | — | ver §10.5 |
| `get_version` | — | `version` = `(3 << 16) | 14` = 196622, `release` = true `(supuesto)` |

Objeto `block_header`:

| Campo | Valor |
|---|---|
| `block_size` | = `block_weight` (monerod devuelve el peso en ambos) |
| `block_weight` | `len(blob_coinbase) + Σ peso(tx)` (peso según §10.4.6) |
| `long_term_weight` | = `block_weight` `(supuesto: requiere la mediana de 100 000 bloques)` |
| `cumulative_difficulty` | `cd & (2^64−1)` |
| `cumulative_difficulty_top64` | `cd >> 64` |
| `wide_cumulative_difficulty` | `hex(cd)` con prefijo `0x`, minúsculas, sin ceros a la izquierda |
| `difficulty`, `difficulty_top64`, `wide_difficulty` | lo mismo para la dificultad del bloque |
| `depth` | `top_height − height` |
| `hash` | id hex |
| `height` | altura |
| `major_version`, `minor_version`, `nonce`, `timestamp` | del encabezado |
| `miner_tx_hash` | hash de la coinbase (§6.3) |
| `num_txes` | `n_tx` (sin contar la coinbase) |
| `orphan_status` | `false` (sólo se sirven bloques de la cadena principal) |
| `pow_hash` | `""` salvo `fill_pow_hash = true`: hex del hash RandomX guardado |
| `prev_hash` | `prev_id` hex |
| `reward` | `Σ amount` de las salidas de la coinbase (unidades atómicas) |

`get_block`: `blob` = hex del blob del bloque; `miner_tx_hash`; `tx_hashes` = lista hex (vacía
si no hay); `json` = **string** con `json.dumps(obj, indent=2)` de
`{"major_version", "minor_version", "timestamp", "prev_id", "nonce", "miner_tx": <tx JSON §10.4.5>, "tx_hashes": [...]}`.

### 10.3 Endpoints planos (POST/GET, cuerpo JSON)

| Ruta | Entrada | Respuesta |
|---|---|---|
| `/get_height`, `/getheight` | — | `{"hash": id_punta, "height": N, "status": "OK", "untrusted": false}` |
| `/get_info`, `/getinfo` | — | igual a `get_info` (§10.5) |
| `/get_transactions`, `/gettransactions` | `{"txs_hashes": [...], "decode_as_json": bool, "prune": bool, "split": bool}` | ver abajo |
| `/get_transaction_pool` | — | `{"status": "OK", "transactions": [], "spent_key_images": [], "untrusted": false, "credits": 0, "top_hash": ""}` (no hay mempool) |

`/get_transactions`: para cada hash pedido, en orden, se busca en el índice de la cadena
principal (incluye las coinbase). Encontrados → elemento de `txs`:

| Campo | Valor |
|---|---|
| `tx_hash` | hex |
| `as_hex` | hex del blob completo; `""` si `split` o `prune` |
| `pruned_as_hex` | hex de `prefijo || base_rct` si `split` o `prune`; si no `""` |
| `prunable_as_hex` | hex de `prunable_rct` si `split`; si no `""` |
| `prunable_hash` | hex de `H(prunable_rct)` (64 ceros para coinbase) |
| `as_json` | string JSON de la tx (§10.4.5) si `decode_as_json`; si no `""` |
| `block_height` | altura del bloque |
| `block_timestamp` | timestamp del bloque |
| `confirmations` | `N − block_height` (la tx de la punta tiene 1) |
| `in_pool` | `false` |
| `double_spend_seen` | `false` |
| `output_indices` | `[]` `(supuesto: los índices globales requieren toda la historia; no se calculan)` |

Además `txs_as_hex` (lista paralela con `as_hex`), `txs_as_json` (si `decode_as_json`),
`missed_tx` = hashes no encontrados (incluye los que están en bloques sin cuerpo), `status: "OK"`,
`untrusted: false`, `credits: 0`, `top_hash: ""`. Un hash que no es hex de 64 caracteres →
`{"status": "Failed to parse hex representation of transaction hash"}` (HTTP 200).
Más de 100 hashes → `{"status": "Too many transactions requested"}` `(supuesto: límite del RPC restringido)`.

### 10.4 Parseo del cuerpo del bloque y de las transacciones

#### 10.4.1 Prefijo de transacción (bytes `prefijo`)

| Orden | Campo | Codificación |
|---|---|---|
| 1 | `version` | varint (1 o 2; otra → error) |
| 2 | `unlock_time` | varint |
| 3 | `vin` | varint cantidad, luego cada entrada |
| 4 | `vout` | varint cantidad, luego cada salida |
| 5 | `extra` | varint longitud + bytes |

Entradas (byte de tag + campos):
- `0xFF` `txin_gen`: `height` varint.
- `0x02` `txin_to_key`: `amount` varint; `key_offsets`: varint cantidad + varints (la cantidad
  es el tamaño de anillo, 16 en v16); `k_image` 32 bytes.
- `0x00` / `0x01` (`txin_to_script` / `txin_to_scripthash`): no existen en la cadena → error.

Salidas: `amount` varint, luego tag:
- `0x02` `txout_to_key`: `key` 32 bytes.
- `0x03` `txout_to_tagged_key`: `key` 32 bytes + `view_tag` 1 byte (desde v15).
- otro tag → error.

#### 10.4.2 Versión 1

Tras el prefijo, para cada entrada `txin_to_key`: `ring_size × 64` bytes de firmas (sin
contador). La coinbase v1 no tiene firmas. Hash: §6.3.

#### 10.4.3 Versión 2: `base_rct` (empieza inmediatamente tras el prefijo)

```
type           uint8 (1 byte)
si type == 0: fin (base_rct = b"\x00", no hay prunable)
txnFee         varint
si type == 2: pseudoOuts  = n_in × 32 bytes
ecdhInfo       = n_out × (8 bytes "amount")            si type ∈ {4,5,6}
               = n_out × (32 "mask" + 32 "amount")     si type ∈ {1,2,3}
outPk          = n_out × 32 bytes
```

Tipos: 0 Null, 1 Full, 2 Simple, 3 Bulletproof, 4 Bulletproof2, 5 CLSAG, 6 BulletproofPlus.

#### 10.4.4 Versión 2: `prunable_rct` (desde el fin de `base_rct` hasta el fin del blob)

Para `type = 6` (todas las transacciones desde v16):
```
nbp       varint (normalmente 1)
nbp × BP+: A, A1, B, r1, s1, d1 (6 × 32 bytes), L: varint k + k×32, R: varint k + k×32
CLSAGs    n_in × { s: ring_size × 32 (sin contador; ring_size = len(key_offsets) de esa entrada),
                   c1: 32, D: 32 }
pseudoOuts n_in × 32
```
Para `type = 5`: igual pero cada Bulletproof es `A, S, T1, T2, taux, mu` (6×32), `L` (varint+k×32),
`R` (varint+k×32), `a, b, t` (3×32); `nbp` varint.
Para `type = 4`: Bulletproofs como en 5 (`nbp` varint), luego MLSAGs `n_in × { ss: ring_size × 2 × 32,
cc: 32 }`, luego pseudoOuts `n_in × 32`.
Para `type = 3`: como 4 pero `nbp` es **uint32 LE** (4 bytes).
Para `type ∈ {1,2}`: rangeSigs `n_out × (Borromean: s0 64×32, s1 64×32, ee 32; Ci 64×32)`, luego
MLSAG(s): tipo 2 = `n_in × {ss: ring_size × 2 × 32, cc 32}`; tipo 1 = una sola MLSAG
`{ss: ring_size × (n_in+1) × 32, cc 32}`. Sin pseudoOuts en prunable.
`(supuesto: los tipos 1–4 no aparecen en bloques recientes; se implementan igual con prueba de ida y vuelta)`.
Si el blob no termina exactamente al fin de prunable → `tx_invalida`.

#### 10.4.5 JSON de transacción (formato de monerod)

```json
{
  "version": 2, "unlock_time": 0,
  "vin": [ {"key": {"amount": 0, "key_offsets": [..], "k_image": "<hex64>"}} ],
  "vout": [ {"amount": 0, "target": {"tagged_key": {"key": "<hex64>", "view_tag": "<hex2>"}}} ],
  "extra": [1, 2, 3],
  "rct_signatures": {"type": 6, "txnFee": 30460000,
                     "ecdhInfo": [{"amount": "<hex16>"}], "outPk": ["<hex64>"]},
  "rctsig_prunable": {"nbp": 1,
                      "bpp": [{"A": "", "A1": "", "B": "", "r1": "", "s1": "", "d1": "", "L": [], "R": []}],
                      "CLSAGs": [{"s": ["<hex64>"], "c1": "<hex64>", "D": "<hex64>"}],
                      "pseudoOuts": ["<hex64>"]}
}
```

Coinbase: `"vin": [{"gen": {"height": h}}]`, `"rct_signatures": {"type": 0}` y sin
`rctsig_prunable`. Salida vieja: `"target": {"key": "<hex64>"}`. `extra` = lista de enteros
0–255. Tipo 5: `"bp": [{"A","S","T1","T2","taux","mu","L","R","a","b","t"}]` y `"CLSAGs"`;
tipos 1–4: `"MGs": [{"ss": [["<hex64>", "<hex64>"], ...], "cc": "<hex64>"}]`; ecdhInfo de
tipos 1–3: `{"mask": "<hex64>", "amount": "<hex64>"}`.

#### 10.4.6 Peso de transacción

- `rct type ∈ {0,1,2}` o versión 1: peso = `len(blob)`.
- Tipos 3–6 con `n_out ≤ 2`: `len(blob)`.
- Con `n_out > 2`: `len(blob) + clawback`, donde `n_pad` = menor potencia de 2 ≥ `n_out`,
  `k = 6` si tipo 6 y `9` si no, `bp_base = 32 × (k + 14) // 2`,
  `nlr = log2(n_pad) + 6`, `bp_size = 32 × (k + 2·nlr)`,
  `clawback = (bp_base × n_pad − bp_size) × 4 // 5` `(supuesto en las constantes)`.

### 10.5 `get_info`

| Campo | Valor |
|---|---|
| `height`, `height_without_bootstrap` | N |
| `top_block_hash` | id de la punta |
| `difficulty`, `difficulty_top64`, `wide_difficulty` | dificultad de la **próxima** altura N (§8 sobre la punta) |
| `cumulative_difficulty`, `cumulative_difficulty_top64`, `wide_cumulative_difficulty` | de la punta |
| `target` | 120 |
| `target_height` | máximo `altura_par` de los pares conectados (0 si ninguno) |
| `synchronized` | `N ≥ target_height` |
| `busy_syncing` | hay un 2003/2006 pendiente |
| `outgoing_connections_count` | pares conectados |
| `incoming_connections_count`, `white_peerlist_size`, `grey_peerlist_size`, `tx_pool_size`, `database_size`, `free_space`, `rpc_connections_count` | 0 |
| `alt_blocks_count` | nodos aceptados fuera de la cadena principal |
| `tx_count` | transacciones (con coinbase) en bloques con cuerpo de la cadena principal `(supuesto: monerod cuenta toda la historia)` |
| `block_weight_limit`, `block_size_limit` | 600 000 `(supuesto: 2 × 300 000)` |
| `block_weight_median`, `block_size_median` | 300 000 `(supuesto)` |
| `adjusted_time` | `int(time.time())` |
| `start_time` | hora Unix de arranque |
| `mainnet` true, `testnet` false, `stagenet` false, `nettype` `"mainnet"` | |
| `offline` false, `restricted` true, `update_available` false, `was_bootstrap_ever_used` false, `bootstrap_daemon_address` `""` | |
| `version` | `"0.18.3.4-nodo"` `(supuesto)` |
| `status` `"OK"`, `untrusted` false, `credits` 0, `top_hash` `""` | |

### 10.6 Errores

| Situación | Respuesta |
|---|---|
| Cuerpo no es JSON | `error {code: -32700, message: "Parse error"}`, `id: null` |
| No es objeto, o falta `method`, o es un lote (array) | `{code: -32600, message: "Invalid Request"}` |
| Método desconocido | `{code: -32601, message: "Method not found"}` |
| Parámetros de tipo incorrecto (p. ej. `height` no entero, `on_get_block_hash` sin exactamente 1 elemento) | `{code: -1, message: "Wrong parameters, expected height"}` (en `on_get_block_hash`) o `{code: -1, message: "Invalid params"}` `(supuesto)` |
| Altura > `top_height` | `{code: -2, message: "Requested block height: H greater than current top block height: T"}` |
| Altura < `altura_inicial` (bloque sin cuerpo) en header/bloque | `{code: -5, message: "Internal error: can't get block by height. Height = H."}` |
| Hash no hex de 64 caracteres | `{code: -1, message: "Failed to parse hex representation of block hash. Hex = X."}` |
| Hash no encontrado en la cadena principal (o sin cuerpo) | `{code: -5, message: "Internal error: can't get block by hash. Hash = X."}` |
| `get_block_headers_range` con `end_height ≥ N` o `end_height < start_height` | `{code: -2, message: "Invalid start/end heights."}` |
| Rango de más de 1000 cabeceras | `{code: -2, message: "Too many block headers requested."}` `(supuesto)` |
| Excepción interna | `{code: -5, message: "Internal error"}` |

---

## 11. Pruebas

Se usan `unittest` (stdlib). Las pruebas no necesitan red: un "par falso" en `asyncio` dentro
del mismo proceso, y la librería RandomX reemplazable por una función simulada.

### 11.1 Primitivas

| Prueba | Datos | Resultado esperado |
|---|---|---|
| Keccak | `b""`, `b"abc"`, mensajes de 135, 136 y 137 bytes | vectores de §6.1; los de 135/136/137 contra una segunda implementación de referencia lenta escrita en la prueba (relleno `0x81` en 135) |
| Varint Monero | 0, 127, 128, 300, 2^64−1; `80 00` | §2.4; `80 00` y 11 bytes → error |
| Varint epee | 0, 63, 64, 16383, 16384, 2^30−1, 2^30 | §2.3, longitudes 1/1/2/2/4/4/8 |
| Epee | `{a: uint32 5}`; ida y vuelta de un handshake completo; array vacío de objetos | bytes de §2.5; mismo dict tras decodificar; `0x8C 00` |
| Encabezado Levin | handshake con cuerpo de 200 bytes | `01 21 01 01 01 01 01 01 C8 00 00 00 00 00 00 00 01 E9 03 00 00 00 00 00 00 01 00 00 00 01 00 00 00`; firma alterada → error |
| Fragmentos | mensaje 1002 partido en 3 fragmentos BEGIN/–/END + uno de ruido BEGIN\|END | se entrega un solo 1002; el ruido se descarta |

### 11.2 Bloques e id

- **Génesis de mainnet**: blob = `01 00 00` + 32×`00` + `10 27 00 00` + tx génesis +
  `00`, con tx génesis =
  `013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1`.
  Esperado: parseo con `version=1`, `unlock_time=60`, `txin_gen height=0`, una salida
  `amount = 17592186044415` tag `0x02`, `extra` de 33 bytes; `hashing_blob` de 72 bytes;
  id = `418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3`.
  Hash de la tx génesis = `c88ce9783b4f11190d7b9c17a69c1c52200f9faaee8e98dd07e6811175177139` `(supuesto)`.
- **tree_hash** con 1–9 hashes sintéticos (`bytes([i])*32`): comparar con la fórmula escrita
  a mano en la prueba (p. ej. c=3: `H(h0 || H(h1||h2))`; c=5: `H(H(h0||h1) || H(h2||H(h3||h4)))`).
- **Transacciones v2**: un generador en las pruebas arma transacciones tipo 6 (2 entradas con
  anillo 16, 2 y 3 salidas tagged) y tipo 5/4/3; el parser debe recuperar los rangos
  `prefijo/base/prunable` exactos, rechazar con un byte de más o de menos, y el JSON debe
  tener las claves de §10.4.5. Peso con 3 salidas tipo 6: `len + (32×10×4 − 32×(6+16))×4//5 = len + 460`
  (con `n_pad=4`, `nlr=8`, `bp_base=320`).
- **Datos reales** (cuando haya acceso a la red fuera de este entorno): guardar las
  respuestas 2004 de 10 bloques consecutivos de mainnet y el `get_block`/`get_transactions` de
  un monerod para esos bloques; el id, `miner_tx_hash`, `tx_hashes`, `reward`, `block_weight`,
  `num_txes` y los JSON deben coincidir campo a campo (salvo `depth`/`confirmations`).

### 11.3 PoW y dificultad

- `altura_semilla`: 0→0, 2112→0, 2113→2048, 4160→2048, 4161→4096, 3 300 000→3 299 328.
- Comparación: hash `00…00` válido con dificultad 2^127; hash `FF…FF` (2^256−1) válido con
  dificultad 1 e inválido con 2; dificultad 0 → inválido.
- Adaptador RandomX: con la librería real, verificar que se llama con
  `clave = id(altura_semilla(h))` y `entrada = hashing_blob` (mock que registra los argumentos);
  con un bloque real de mainnet, el hash debe cumplir `v × dificultad < 2^256`.
- Dificultad sintética: 735 bloques a 120 s exactos con dificultad constante D → D; a 60 s → 2D;
  a 240 s → D/2 redondeado hacia arriba; timestamps desordenados (permutar dentro de la ventana)
  → mismo resultado (se ordenan); todos iguales → `time_span = 1`.
- Dificultad real: la autoprueba de §5.1 con el archivo `--arranque` real: para las 3361
  alturas `A−3361 … A−1`, `dificultad(h) == cd(h) − cd(h−1)`.

### 11.4 Validación

Con un arranque sintético (4096 bloques, timestamps cada 120 s, dificultad 1 por bloque,
`cd(h) = h`) y RandomX simulado que devuelve un valor configurable:

| Caso | Esperado en `bloques.jsonl` |
|---|---|
| Bloque bien formado hijo de la punta | `aceptado: true`, `dificultad: 1`, `pow_valida: true`; `estado.json` avanza 1 |
| PoW simulada `FF…FF` con dificultad 2 (arranque con dificultad 2) | `pow_valida: false`, `motivo: "pow_invalida"` |
| `prev_id` desconocido, nunca llega el padre | tras 10 min (reloj simulado) `padre_desconocido` |
| Hijo llega antes que el padre | ambos aceptados, en orden padre→hijo |
| Timestamp menor que la mediana de 60 | `timestamp_antiguo` |
| Timestamp = ahora + 7201 | `timestamp_futuro` |
| `major_version` 15 a altura ≥ 2 689 608 | `version_incorrecta` |
| Coinbase con `height` ≠ altura o `unlock_time` ≠ altura+60 | `coinbase_invalida` |
| Tx cuyo hash no coincide | `txs_no_coinciden`; el mismo bloque con txs correctas luego se acepta |
| Salidas coinbase = 600 000 000 001 sin comisiones | `recompensa_excesiva` |
| Rama lateral desde la punta−2 con más `cd` | reorganización: punta nueva, RPC sirve la rama nueva, `alt_blocks_count` correcto |
| Mismo bloque recibido dos veces | una sola línea |

### 11.5 P2P con par falso

Un servidor Levin de prueba (`asyncio.start_server`) que registra todo lo recibido:

- Handshake: el primer mensaje recibido es 1001 con los bytes de encabezado de §11.1, `network_id`
  de mainnet, `my_port = 0`, `support_flags = 1`, `top_version = hf(h_anuncio−1)`,
  `current_height = A`; el par falso responde y `estado.json` muestra `conectado: true` en ≤ 2 s.
- Respuesta con `network_id` distinto o `peer_id` igual al nuestro → conexión cerrada, `conectado: false`.
- TIMED_SYNC del par falso cada 1 s (intervalo acelerado) durante 2 min → todas respondidas en
  < 1 s, con `payload_data` correcto, incluso mientras se valida un lote con RandomX simulado
  que tarda 500 ms por bloque.
- El nodo envía su propio TIMED_SYNC cada 60 s (reloj acelerado en la prueba).
- Sincronización: el par falso anuncia `current_height = A + 250`; se verifica que llegue 2006
  con la lista de §5.3 (22 ids, último = génesis), que tras responder 2007 lleguen 2003 de 100,
  100 y 50 ids, y que tras los 2004 la punta sea `A + 249`.
- `missed_ids` y ausencia de respuesta 2004 (timeout) → se pide a un segundo par falso.
- Anuncio 2008 con bloque sin txs → aceptado sin 2003; con `tx_hashes` → llega un 2003 por ese id.
- Cierre del socket por el par → reconexión con esperas 5, 10, 20 s.
- Pedidos entrantes 2006/2003 → respuestas 2007/2004 con los datos de §4.3; ningún 2001/2002/2008
  enviado por el nodo en toda la prueba.

### 11.6 RPC

Con la cadena sintética de §11.4 (bloques con cuerpo desde `A`):

- `get_block_count` → `count = A + k`; `/get_height` → misma altura y `hash` de la punta.
- `get_block_header_by_height` de la punta → `depth 0`; de `A` → `depth = k − 1`; `reward` =
  suma de salidas de la coinbase construida; `num_txes` = cantidad de txs construidas.
- `get_block` por hash y por altura → mismo resultado; `blob` = blob construido; `json` parsea
  con `json.loads` y tiene las 7 claves.
- `/get_transactions` con un hash de la punta → `confirmations 1`; con uno a 5 bloques de la
  punta → 6; hash inexistente → en `missed_tx`; `decode_as_json` → `as_json` presente;
  `split` → `as_hex ""` y `pruned_as_hex + prunable_as_hex == blob`.
- Errores: cada fila de §10.6 con su `code` y `message` exactos; `id` devuelto igual al enviado
  (número, string y null).
- Si hay un monerod disponible fuera de este entorno: mismas llamadas a ambos para la misma
  altura y comparación de claves y valores.

### 11.7 Proceso completo

- `python3 -m nodo --arranque arranque.json --par 127.0.0.1:P1 --par 127.0.0.1:P2 --rpc 127.0.0.1:P3 --salida dir`
  contra dos pares falsos: archivos creados, `estado.json` válido en ≤ 5 s.
- Enviar `SIGTERM` en medio de una sincronización con RandomX simulado lento (5 s por bloque):
  el proceso termina con código 0 en < 10 s, el puerto RPC queda libre (se puede volver a
  abrir) y los pares falsos ven el cierre de la conexión.
- Argumentos inválidos (`red` ≠ mainnet, `id_genesis` incorrecto, 4095 bloques) → código 2.
- Prueba en mainnet real (fuera de este entorno): con un arranque real y 2 pares públicos, correr
  2 h; esperado: ~60 bloques aceptados, 0 rechazos de bloques válidos, pares `conectado: true`
  durante todo el período (sin desconexiones iniciadas por el par), e ids iguales a los de un
  explorador de referencia.
