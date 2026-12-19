# Plan técnico: nodo Monero de sólo lectura en Python

**Convenciones de este documento.** Todos los enteros de tamaño fijo son *little-endian* salvo
que se diga otra cosa. "hex" significa hexadecimal en minúsculas sin prefijo. `H(x)` es
Keccak-256 original (ver §6.1) de los bytes `x`. `||` es concatenación. "Altura" de un bloque es
su número (el génesis tiene altura 0); "altura de la cadena" es `altura_punta + 1`. Lo marcado
`(supuesto)` no está en la documentación consultada y se decidió con criterio propio; el
implementador lo debe aplicar tal cual.

**Estructura del paquete** (Python 3.13, sólo biblioteca estándar + la librería RandomX):

| Módulo | Contenido |
|---|---|
| `nodo/__main__.py` | CLI (`argparse`), arranque, bucle `asyncio`, señales, apagado |
| `nodo/levin.py` | encabezado Levin, lectura/escritura de mensajes, fragmentos |
| `nodo/epee.py` | serialización *portable storage* (§2) |
| `nodo/keccak.py` | Keccak-256 original en Python puro (§6.1) |
| `nodo/varint.py` | varint CryptoNote (§2.8) |
| `nodo/bloque.py` | parseo de bloques y transacciones, ids, árbol de Merkle, pesos |
| `nodo/dificultad.py` | algoritmo de dificultad (§8) |
| `nodo/pow.py` | adaptador RandomX, altura/clave semilla (§7) |
| `nodo/cadena.py` | árbol de bloques aceptados, cadena principal, validación (§9), índices |
| `nodo/p2p.py` | conexión con cada par, handshake, keepalive (§3, §4) |
| `nodo/sync.py` | coordinador de sincronización (§5) |
| `nodo/salida.py` | `bloques.jsonl` y `estado.json` |
| `nodo/rpc.py` | servidor HTTP JSON-RPC de sólo lectura (§10) |

Concurrencia: un bucle `asyncio` en el hilo principal maneja todos los sockets P2P. La validación
(Keccak + RandomX) corre en un `concurrent.futures.ThreadPoolExecutor(max_workers=1)` invocado con
`loop.run_in_executor`, para que las respuestas de keepalive nunca esperen a la validación. El
servidor RPC es un `http.server.ThreadingHTTPServer` en su propio hilo. El estado de la cadena se
protege con un `threading.RLock`; el RPC lee bajo ese lock.

---

## 1. Mensajes y comandos

### 1.1 Encabezado Levin (33 bytes, siempre presente)

Cada mensaje en el socket TCP es `encabezado (33 bytes) || cuerpo (Size bytes)`.

| Offset | Campo | Tipo | Bytes | Valor / regla |
|---|---|---|---|---|
| 0 | Signature | u64 LE | 8 | `0x0101010101012101` → en el cable `01 21 01 01 01 01 01 01` |
| 8 | Size | u64 LE | 8 | largo del cuerpo en bytes, sin contar el encabezado |
| 16 | Expect Response | bool | 1 | `01` en *requests*; `00` en respuestas, notificaciones, fragmentos y dummies |
| 17 | Command | u32 LE | 4 | número de comando (tabla 1.3) |
| 21 | Return Code | i32 LE | 4 | `0` en requests y notificaciones; `1` en nuestras respuestas exitosas |
| 25 | Flags | u32 LE | 4 | bits: `0x01` Q (request/notificación), `0x02` S (respuesta), `0x04` B (inicio de fragmento), `0x08` E (fin de fragmento); `0x0C` = dummy |
| 29 | Protocol Version | u32 LE | 4 | `1` |

Con `struct`: formato `'<QQBIiII'` (8+8+1+4+4+4+4 = 33 bytes).

Tipos de mensaje y cómo se arma cada uno:

| Tipo | Expect Response | Flags | Return Code |
|---|---|---|---|
| Request (comandos 1001, 1002, 1003, 1007) | 1 | `0x01` | 0 |
| Respuesta | 0 | `0x02` | 1 si OK (ver §4.3 para errores) |
| Notificación (comandos 2xxx) | 0 | `0x01` | 0 |
| Fragmento | 0 | `0x04` primero, `0x00` intermedios, `0x08` último | 0 |
| Dummy | 0 | `0x0C` | se ignora |

Ejemplo, encabezado del handshake que enviamos (cuerpo de 318 bytes, ver §3.4):
`01 21 01 01 01 01 01 01 | 3e 01 00 00 00 00 00 00 | 01 | e9 03 00 00 | 00 00 00 00 | 01 00 00 00 | 01 00 00 00`.

### 1.2 Reglas de lectura

1. Leer exactamente 33 bytes (`StreamReader.readexactly`). Si la firma no es
   `0x0101010101012101` o la versión no es `1` → cerrar la conexión.
2. Si `Size > 100_000_000` (100 MB decimal, límite por defecto de monerod) → cerrar.
3. Leer `Size` bytes de cuerpo.
4. Dummy (`flags & 0x0C == 0x0C`): descartar.
5. Fragmento (`flags` con B o E, sin Q ni S): si B, iniciar un búfer; acumular cuerpos; al
   llegar E, el búfer completo es un mensaje Levin entero (con su propio encabezado de 33
   bytes) que se procesa recursivamente desde el paso 1. Sólo un mensaje fragmentado a la vez.
   En clearnet monerod no fragmenta; se implementa igual.
6. Respuesta (`flags & 0x02`): emparejar con el primer request pendiente de ese `Command` en la
   cola FIFO de la conexión (las respuestas llegan en el orden de los requests). Si
   `Return Code < 0` → el request falló. Una respuesta sin request pendiente se ignora.
7. Request (`Expect Response == 1`, flags `0x01`): despachar y responder (§4.3). Las respuestas
   se mandan en el mismo orden en que llegaron los requests.
8. Notificación (`Expect Response == 0`, flags `0x01`): despachar; nunca se responde a nivel
   Levin.

Escritura: cada conexión tiene un `asyncio.Lock` de escritura; encabezado y cuerpo se escriben
juntos (`writer.write(enc + cuerpo); await writer.drain()`).

### 1.3 Comandos

Hex del número tal como va en el campo Command (LE): 1001 = `e9 03 00 00`, 1002 = `ea 03`,
1003 = `eb 03`, 1007 = `ef 03`, 2001 = `d1 07`, 2002 = `d2 07`, 2003 = `d3 07`,
2004 = `d4 07`, 2006 = `d6 07`, 2007 = `d7 07`, 2008 = `d8 07`, 2009 = `d9 07`,
2010 = `da 07` (los dos bytes altos son `00 00`).

| Nº | Nombre | Tipo Levin | Nosotros | Campos del cuerpo (§2 para tipos) |
|---|---|---|---|---|
| 1001 | HANDSHAKE | request/respuesta | **enviamos** el request, recibimos la respuesta | Req: `node_data` (obj), `payload_data` (obj). Resp: `node_data`, `payload_data`, `local_peerlist_new` (arreglo de obj) |
| 1002 | TIMED_SYNC | request/respuesta | **enviamos y recibimos** requests; respondemos los recibidos | Req: `payload_data`. Resp: `payload_data`, `local_peerlist_new` |
| 1003 | PING | request/respuesta | sólo **respondemos** | Req: vacío. Resp: `status` (string `"OK"`), `peer_id` (u64) |
| 1007 | REQUEST_SUPPORT_FLAGS | request/respuesta | sólo **respondemos** | Req: vacío. Resp: `support_flags` (u32) |
| 2001 | NOTIFY_NEW_BLOCK | notificación | recibimos (obsoleto); se trata como 2008 | `b` (block complete entry), `current_blockchain_height` (u64) |
| 2002 | NOTIFY_NEW_TRANSACTIONS | notificación | recibimos y **ignoramos** | `txs` (arreglo de string), `_` (string relleno), `dandelionpp_fluff` (bool) |
| 2003 | NOTIFY_REQUEST_GET_OBJECTS | notificación | **enviamos** | `blocks` (string: ids de 32 B concatenados), `prune` (bool) |
| 2004 | NOTIFY_RESPONSE_GET_OBJECTS | notificación | **recibimos** (respuesta a 2003) | `blocks` (arreglo de block complete entry), `missed_ids` (string de ids), `current_blockchain_height` (u64) |
| 2006 | NOTIFY_REQUEST_CHAIN | notificación | **enviamos** | `block_ids` (string de ids concatenados), `prune` (bool) |
| 2007 | NOTIFY_RESPONSE_CHAIN_ENTRY | notificación | **recibimos** (respuesta a 2006) | `start_height`, `total_height`, `cumulative_difficulty`, `cumulative_difficulty_top64` (u64), `m_block_ids` (string de ids), `m_block_weights` (string de u64 LE), `first_block` (string) |
| 2008 | NOTIFY_NEW_FLUFFY_BLOCK | notificación | **recibimos** | `b` (block complete entry, puede venir sin txs), `current_blockchain_height` (u64) |
| 2009 | NOTIFY_REQUEST_FLUFFY_MISSING_TX | notificación | no enviamos (usamos 2003, §5.6); si llega, se ignora | `block_hash` (string 32 B), `current_blockchain_height` (u64), `missing_tx_indices` (string de u64 LE) |
| 2010 | NOTIFY_GET_TXPOOL_COMPLEMENT | notificación | recibimos y **ignoramos** | `hashes` (string de hashes) |

Notas:
- Los comandos 2xxx son notificaciones aunque funcionen como pedido/respuesta: 2003→2004 y
  2006→2007 se emparejan a nivel de aplicación, no por Levin.
- Nunca enviamos 2001, 2002, 2004, 2007, 2008 ni 2009 (no retransmitimos nada).
- Comando desconocido como request → responder con Return Code `-6`
  (LEVIN_ERROR_CONNECTION_HANDLER_NOT_DEFINED) y cuerpo = sección raíz vacía (10 bytes:
  `01 11 01 01 01 01 02 01 01 00`) (supuesto). Comando desconocido como notificación → ignorar.

### 1.4 Tipos compuestos comunes

**basic node data** (`node_data`): `network_id` (string de 16 bytes, UUID), `my_port` (u32),
`rpc_port` (u16), `rpc_credits_per_hash` (u32), `peer_id` (u64), `support_flags` (u32).

**core sync data** (`payload_data`): `current_height` (u64, altura de la cadena),
`cumulative_difficulty` (u64, 64 bits bajos), `cumulative_difficulty_top64` (u64, 64 bits altos),
`top_id` (string de 32 bytes), `top_version` (u8), `pruning_seed` (u32).

**peer list entry base** (elemento de `local_peerlist_new`): `adr` (obj network address),
`id` (u64), `last_seen` (i64), `pruning_seed` (u32), `rpc_port` (u16),
`rpc_credits_per_hash` (u32). *Network address*: `type` (u8; 1 = IPv4, 2 = IPv6) y `addr` (obj):
IPv4 `{m_ip: u32, m_port: u16}`, IPv6 `{addr: string 16 B, m_port: u16}`. Se parsea sólo para
validar; no la usamos (sólo nos conectamos a los `--par`).

**block complete entry** (`b` y elementos de `blocks`): `pruned` (bool, opcional, por defecto
false), `block` (string: blob del bloque), `block_weight` (u64, opcional, por defecto 0),
`txs`: si `pruned` es false, arreglo de string (blobs completos de tx); si es true, arreglo de
objetos *tx blob entry* `{blob: string, prunable_hash: string 32 B}`. Siempre pedimos
`prune = false`. Si `txs` falta, es lista vacía.

---

## 2. Serialización

Todos los cuerpos Levin usan *epee portable storage*.

### 2.1 Encabezado del almacenamiento (sólo al principio del cuerpo, 9 bytes)

| Campo | Tipo | Valor |
|---|---|---|
| Signature A | u32 LE | `0x01011101` |
| Signature B | u32 LE | `0x01020101` |
| Versión | u8 | `0x01` |

En el cable: `01 11 01 01 01 01 02 01 01`. Al decodificar, si no coincide → mensaje inválido →
cerrar conexión. Inmediatamente después va la **sección raíz** (§2.3). Los objetos anidados no
repiten el encabezado.

### 2.2 Varint de epee (largos, cantidades)

Los 2 bits bajos del primer byte indican el tamaño total; el valor va desplazado 2 bits a la
izquierda, en LE:

| 2 bits bajos | Bytes | Rango del valor | Codificación |
|---|---|---|---|
| `00` | 1 | 0 – 63 | `u8(v << 2)` |
| `01` | 2 | 64 – 16 383 | `u16le((v << 2) \| 1)` |
| `10` | 4 | 16 384 – 1 073 741 823 | `u32le((v << 2) \| 2)` |
| `11` | 8 | 1 073 741 824 – 4 611 686 018 427 387 903 | `u64le((v << 2) \| 3)` |

Decodificar: leer el primer byte `b0`, `n = {0:1,1:2,2:4,3:8}[b0 & 3]`, leer `n` bytes como entero
LE y desplazar `>> 2`. Codificar siempre con el tamaño mínimo. Ejemplos de la documentación:
5 → `14`; 32 → `80`; 80 → `41 01`; 4 → `10`; 2 → `08`; 6 → `18`.

### 2.3 Sección (objeto)

`varint(cantidad de entradas)` seguido de las entradas. Cada entrada:

| Parte | Formato |
|---|---|
| Nombre | 1 byte de largo (0–255) + bytes del nombre (sin terminador). Ej.: `"Howdy"` → `05 48 6f 77 64 79` |
| Tipo | 1 byte (tabla 2.4), con `0x80` si es arreglo |
| Cantidad | `varint` — **sólo** si el tipo tiene el bit `0x80` |
| Valor(es) | según el tipo; en arreglos, los elementos van seguidos sin tipo ni relleno |

### 2.4 Marcas de tipo

| Código | Tipo | Valor en el cable |
|---|---|---|
| 1 | INT64 | 8 bytes LE con signo |
| 2 | INT32 | 4 bytes LE con signo |
| 3 | INT16 | 2 bytes LE con signo |
| 4 | INT8 | 1 byte con signo |
| 5 | UINT64 | 8 bytes LE |
| 6 | UINT32 | 4 bytes LE |
| 7 | UINT16 | 2 bytes LE |
| 8 | UINT8 | 1 byte |
| 9 | DOUBLE | 8 bytes IEEE-754 LE |
| 10 (`0x0a`) | STRING | `varint(largo)` + bytes (binario arbitrario) |
| 11 (`0x0b`) | BOOL | 1 byte (`00`/`01`) |
| 12 (`0x0c`) | OBJECT | una sección (§2.3) |
| 13 (`0x0d`) | ARRAY | arreglo sin tipo; no se usa: al decodificarlo → mensaje inválido (supuesto) |
| `0x80` \| t | arreglo de t | p. ej. `0x8a` arreglo de strings, `0x8c` arreglo de objetos, `0x85` arreglo de u64, `0x8b` arreglo de bool |

Los arreglos anidados no existen; los contenedores de hashes/ids (`block_ids`, `m_block_ids`,
`blocks` de 2003, `missed_ids`, `hashes`) y de u64 (`m_block_weights`, `missing_tx_indices`) se
serializan **como un único STRING** con los elementos concatenados (32 bytes por id; 8 bytes LE
por u64). Al decodificar: si `len % 32 != 0` (o `% 8` para u64) → mensaje inválido.

### 2.5 Decodificador

- Devuelve `dict[str, valor]`; enteros → `int`, STRING → `bytes`, BOOL → `bool`, OBJECT → `dict`,
  arreglos → `list`.
- Tolerante: campos ausentes toman valor por defecto (0, `b""`, `False`, lista vacía), porque
  monerod omite contenedores vacíos y campos opcionales. Al leer un campo entero se acepta
  cualquier tipo entero (1–8) y se convierte; si el valor no entra en el tipo esperado →
  inválido.
- Límites: profundidad de anidación ≤ 100; un largo o cantidad que exceda los bytes restantes →
  inválido; nombre repetido → gana el último (supuesto); bytes sobrantes tras la sección raíz →
  se ignoran (supuesto).

### 2.6 Codificador

Recibe valores tipados explícitos (p. ej. clases `U64(x)`, `U32(x)`, `U16(x)`, `U8(x)`,
`Str(b)`, `Bool(b)`, `Obj(dict)`, `ArrObj(list)`) y escribe las entradas en el orden de
inserción del dict. Un contenedor vacío no se escribe (como monerod). Ejemplo de referencia de
la documentación (debe salir byte a byte, §11): el objeto
`{"short_quote": "Give me liberty or give me death", ..., "nested_section": {...}}` empieza con
`01 11 01 01 01 01 02 01 01 14 0b 73 68 6f 72 74 5f 71 75 6f 74 65 0a 80 ...`.

### 2.7 Cuerpos que enviamos (en el orden de campos indicado)

| Mensaje | Campos y tipo epee |
|---|---|
| 1001 request | `node_data`: OBJECT{`network_id` STRING(16), `my_port` UINT32, `rpc_port` UINT16, `rpc_credits_per_hash` UINT32, `peer_id` UINT64, `support_flags` UINT32}; `payload_data`: OBJECT{core sync data} |
| core sync data | `current_height` UINT64, `cumulative_difficulty` UINT64, `cumulative_difficulty_top64` UINT64, `top_id` STRING(32), `top_version` UINT8, `pruning_seed` UINT32 |
| 1002 request | `payload_data` OBJECT — 190 bytes en total |
| 1002 respuesta | `payload_data` OBJECT (`local_peerlist_new` vacío → se omite) — 190 bytes |
| 1003 respuesta | `status` STRING `"OK"`, `peer_id` UINT64 — 38 bytes |
| 1007 respuesta | `support_flags` UINT32 = 1 — 29 bytes |
| 2006 | `block_ids` STRING (n×32), `prune` BOOL = false — con 22 ids: 735 bytes |
| 2003 | `blocks` STRING (n×32), `prune` BOOL = false — con 20 ids: 668 bytes |

### 2.8 Varint CryptoNote (dentro de blobs de bloques y transacciones)

Distinto del varint epee. LEB128 sin signo: grupos de 7 bits desde el menos significativo; cada
byte lleva el bit `0x80` si siguen más bytes. 0–127 → 1 byte con el mismo valor. Decodificar:
acumular `(b & 0x7f) << (7*i)` hasta un byte `< 0x80`; si el último byte es `0x00` y no es el
primero → inválido (codificación no canónica); más de 10 bytes o valor ≥ 2^64 → inválido.
Ejemplos: 16 → `10`; 2751566 → `ce f8 a7 01`; 600000000000 → `80 e0 a5 96 bb 11`.

---

## 3. Handshake

### 3.1 Secuencia

1. `asyncio.open_connection(host, puerto)` con timeout de 10 s (supuesto). Falla → reintento
   según §4.5.
2. Enviar inmediatamente el request 1001 (Expect Response 1, flags `0x01`, return code 0).
   No enviar ningún otro mensaje hasta recibir la respuesta.
3. Esperar la respuesta 1001 (flags `0x02`) hasta 30 s (supuesto). Mientras tanto se procesan
   otros mensajes entrantes (p. ej. un request 1007 del par, que se responde, §4.3).
4. Validar la respuesta (§3.3). Si pasa: estado de la conexión = `conectado`, se actualiza
   `estado.json`, se arranca el timer de timed sync (§4.2) y se avisa al coordinador de
   sincronización (§5) con el `payload_data` del par.
5. Si falla la validación o hay timeout → cerrar y reintentar (§4.5).

Un request 1001 recibido del par (nunca debería pasar: sólo hacemos conexiones salientes) → se
ignora y se cierra la conexión (supuesto).

### 3.2 Valores que enviamos

`node_data`:

| Campo | Valor | Motivo |
|---|---|---|
| `network_id` | `12 30 f1 71 61 04 41 61 17 31 00 82 16 a1 a1 10` (16 bytes, mainnet; valor de `config::NETWORK_ID` de monerod, que no figura en la documentación consultada) (supuesto) | el par descarta si no coincide |
| `my_port` | `0` | no aceptamos entrantes; con 0 el par no intenta conectarse de vuelta ni hacer ping |
| `rpc_port` | `0` | no anunciamos RPC |
| `rpc_credits_per_hash` | `0` | |
| `peer_id` | `secrets.randbits(64) \| 1`, fijo durante toda la ejecución, igual para todos los pares | no puede coincidir con el del par |
| `support_flags` | `1` (FLUFFY_BLOCKS) | |

`payload_data` (core sync data), calculado con la cadena principal al momento de enviar:

| Campo | Valor |
|---|---|
| `current_height` | `A = altura_punta + 1`; con el arranque recién cargado, `A = altura_inicial` |
| `cumulative_difficulty` | `CD(punta) & (2^64 − 1)` |
| `cumulative_difficulty_top64` | `CD(punta) >> 64` |
| `top_id` | id (32 bytes crudos) del bloque `altura_punta` |
| `top_version` | `16` (versión de hard fork de mainnet para alturas ≥ 2 689 608) |
| `pruning_seed` | `0` |

`top_version` tiene que ser la versión ideal de hard fork para la altura `current_height − 1`:
monerod descarta la conexión si no coincide (es parte de la comprobación de "core sync data"
malformado que cita la documentación; el detalle de la regla es supuesto). Tabla
de versiones usada: altura ≥ 2 689 608 → 16 (supuesto: no hay hard fork posterior activado en
el rango de `altura_inicial`; la tabla queda como constante editable en `cadena.py`).

**Anuncio por par** (supuesto, para que ningún par intente sincronizar desde nosotros, cosa que
no podemos atender sin retransmitir bloques): en timed syncs (no en el handshake) el
`payload_data` que se manda a un par usa `A' = min(altura de nuestra cadena, último
current_height informado por ese par)`, con `top_id`, `cumulative_difficulty` y `top64` del
bloque `A' − 1` de nuestra cadena principal.

Cuerpo resultante (318 bytes), en hex anotado:
```
01 11 01 01 01 01 02 01 01                  encabezado storage
08                                          2 entradas
09 6e6f64655f64617461 0c 18                 "node_data", OBJECT, 6 entradas
0a 6e6574776f726b5f6964 0a 40 <16 bytes>    "network_id", STRING, largo 16
07 6d795f706f7274 06 00000000               "my_port", UINT32 0
08 7270635f706f7274 07 0000                 "rpc_port", UINT16 0
14 7270635f637265646974735f7065725f68617368 06 00000000
07 706565725f6964 05 <8 bytes>              "peer_id", UINT64
0d 737570706f72745f666c616773 06 01000000   "support_flags", UINT32 1
0c 7061796c6f61645f64617461 0c 18           "payload_data", OBJECT, 6 entradas
0e 63757272656e745f686569676874 05 <8>      "current_height"
15 63756d756c61746976655f646966666963756c7479 05 <8>
1b 63756d756c61746976655f646966666963756c74795f746f703634 05 <8>
06 746f705f6964 0a 80 <32 bytes>            "top_id", STRING, largo 32
0b 746f705f76657273696f6e 08 10             "top_version", UINT8 16
0c 7072756e696e675f73656564 06 00000000     "pruning_seed", UINT32 0
```

### 3.3 Qué esperamos recibir (respuesta 1001) y validación

| Comprobación | Si falla |
|---|---|
| Cuerpo decodifica (§2) y trae `node_data` y `payload_data` | cerrar |
| `node_data.network_id == 12 30 f1 71 61 04 41 61 17 31 00 82 16 a1 a1 10` | cerrar |
| `node_data.peer_id != nuestro peer_id` | cerrar |
| `len(local_peerlist_new) < 250` | cerrar |
| `payload_data.top_id` tiene 32 bytes | cerrar |
| Return Code ≥ 0 | cerrar |

Se guarda por par: `current_height`, `CD = cumulative_difficulty + (cumulative_difficulty_top64 << 64)`,
`top_id`, `top_version`, `support_flags`, `peer_id`. La lista de pares se ignora.

---

## 4. Mantener la conexión

### 4.1 Mensajes periódicos que llegan

| Llega | Frecuencia | Qué hacemos |
|---|---|---|
| Request 1002 TIMED_SYNC | cada ~60 s por conexión (monerod) | responder **inmediatamente** con 1002 respuesta (§4.3); actualizar altura/CD del par con su `payload_data`; si su CD supera la nuestra → avisar a §5 |
| Request 1007 SUPPORT_FLAGS | una vez tras el handshake (supuesto sobre el momento; puede llegar antes de la respuesta 1001) | responder `support_flags = 1` |
| Request 1003 PING | no debería (my_port = 0) | responder `status "OK"`, `peer_id` nuestro |
| 2008 / 2001 | cada bloque nuevo (~120 s) | §5.6 |
| 2002, 2010, 2009 | frecuente / ocasional | ignorar |

### 4.2 Mensajes periódicos que enviamos

- Request 1002 a cada par conectado cada **60 s** desde el handshake, con nuestro
  `payload_data` (anuncio por par, §3.2). Timeout de respuesta: 120 s (supuesto, igual al
  timeout de invoke de monerod). Sin respuesta → cerrar y reconectar. La respuesta actualiza
  la altura/CD del par.
- Este tráfico garantiza actividad al menos cada 60 s, por debajo del timeout de inactividad de
  conexiones remotas de epee (5 min) (supuesto sobre el valor).

### 4.3 Cómo se responde

Encabezado de toda respuesta: Expect Response 0, Command = el del request, Return Code 1,
Flags `0x02`, versión 1. Las respuestas se envían en el orden de llegada de los requests y
nunca esperan a la validación (el bucle `asyncio` nunca ejecuta trabajo de CPU largo).

| Request | Cuerpo de la respuesta |
|---|---|
| 1002 | `{payload_data: core sync data}` (190 bytes) |
| 1003 | `{status: "OK", peer_id: U64(nuestro)}` (38 bytes) |
| 1007 | `{support_flags: U32(1)}` (29 bytes) |
| desconocido | Return Code −6, sección vacía (§1.3) |

### 4.4 Qué hace que el par corte o expulse

Lo que el plan evita explícitamente:

| Causa en monerod | Cómo se evita |
|---|---|
| `network_id` distinto | constante de mainnet §3.2 |
| `peer_id` igual al del par | aleatorio de 64 bits |
| Segundo handshake en la misma conexión | un solo 1001 por conexión |
| core sync data malformado (`top_version` ≠ versión ideal para `current_height − 1`) | `top_version = 16`, altura real |
| No responder sus requests (1002/1007) dentro del timeout de invoke | respuesta inmediata en el bucle asyncio |
| Inactividad prolongada | timed sync propio cada 60 s |
| Pedir más de 500 objetos en un 2003 (límite supuesto) | máximo 20 ids por 2003 (§5.4) |
| 2006 con lista vacía o sin génesis al final | la historia siempre termina con `id_genesis` |
| Enviar 2004/2007 no solicitados, o bloques/txs inválidos | nunca enviamos esos comandos |
| Paquete con firma/versión incorrecta o > límite (100 MB; antes del handshake 256 KiB, supuesto) | encabezado fijo; nuestro cuerpo más grande es 735 bytes |
| Más de 1 conexión desde la misma IP (`max-connections-per-ip = 1`) | una conexión por `--par`; no se reconecta antes de que la anterior esté cerrada |
| Pedirnos la cadena y no poder servirla | anuncio por par `min(...)` (§3.2): nunca parecemos estar adelante |

Si un par nos manda igual un 2006 o un 2003 (no debería), se ignora (no retransmitimos bloques);
si el par corta por eso, se reconecta (§4.5).

### 4.5 Desconexión y reconexión

- Cualquier error de socket, EOF, mensaje inválido o timeout → cerrar el `writer`, marcar el par
  `conectado = false`, fallar sus requests pendientes, actualizar `estado.json`.
- Reintento con espera 5 s, 10 s, 20 s, 40 s y luego 60 s fijos (supuesto); al conectar bien se
  vuelve a 5 s.
- Inactividad entrante: si de un par no llega ningún byte en 300 s → cerrar y reconectar
  (supuesto).

### 4.6 `estado.json` y apagado de conexiones

`estado.json` (en `--salida`), reescrito de forma atómica (escribir `estado.json.tmp` y
`os.replace`) ante cada cambio de punta o de conexión, y además cada 5 s:
```json
{"altura": 3312345, "id": "<hex de 64>", "pares": [{"par": "1.2.3.4:18080", "conectado": true}]}
```
`altura` = altura del bloque punta de la cadena principal; `id` = su id. Un elemento por cada
`--par`, en el orden de la línea de comandos.

SIGTERM (y SIGINT): `loop.add_signal_handler` pone un `asyncio.Event`. Secuencia: (1) escribir
`estado.json` final con el estado observado justo antes de empezar el apagado (supuesto: el
apagado propio no se registra como desconexión); (2) cancelar tareas de sincronización y
timers; (3) `writer.close()` + `await writer.wait_closed()` (timeout 2 s) en cada par;
(4) `httpd.shutdown()` + `httpd.server_close()` (§10.1); (5)
`executor.shutdown(wait=False, cancel_futures=True)`; (6) `sys.exit(0)`. Un
`threading.Timer(9.0, os._exit, args=(0,))` armado al recibir la señal garantiza salir con
código 0 en ≤ 10 s aunque un hash RandomX esté en curso.

---

## 5. Sincronización

### 5.1 Estado inicial (archivo `--arranque`)

JSON: `{"red": "mainnet", "id_genesis": "<hex>", "altura_inicial": N, "bloques": [...]}`, con
4096 elementos `{"altura", "id", "timestamp", "dificultad_acumulada"}`.

Validación al arrancar (falla → mensaje a stderr y salida con código 2, supuesto):
`red == "mainnet"`; exactamente 4096 bloques; alturas `N−4096 … N−1` consecutivas y en orden;
ids de 64 hex; `timestamp` entero ≥ 0; `dificultad_acumulada` entero (se aceptan número JSON,
string decimal o string `"0x…"`, supuesto) y estrictamente creciente. Si `id_genesis` ≠
`418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3` → advertencia en stderr y se
usa el valor del archivo.

Los bloques de arranque son confiables (no se validan) y forman la base del árbol de bloques
aceptados: para cada uno se guarda `altura`, `id`, `timestamp`, `CD`, y `dificultad = CD(h) −
CD(h−1)` (desconocida para el primero). Punta inicial = bloque `N−1`. Además se comprueba
(§8.4) que el algoritmo de dificultad reproduce `CD(h) − CD(h−1)` para
`h ∈ [N−4096+735, N−1]`; si hay diferencias → advertencia en stderr (no aborta).

### 5.2 Elección del par de sincronización

Un único par de sincronización a la vez. Se elige el par conectado con mayor `CD` informada
que sea **mayor** que la CD de nuestra punta (empate → primero en el orden de `--par`). Si
ninguno supera nuestra CD → estado `sincronizado`. Se reevalúa tras cada handshake, cada
timed sync (enviado o recibido) y cada 2008. Si el par de sincronización se desconecta, hace
timeout o manda un bloque inválido → se abandona el ciclo con él y se elige otro (al par que
mandó un bloque inválido no se lo vuelve a elegir durante 10 min, supuesto; no se lo
desconecta).

### 5.3 Lista de ids (historia corta) para 2006

Con `sz = altura_punta + 1` (cadena principal):
```
ids = []; i = 0; off = 1; mult = 1; incluye_genesis = False
while off < sz:
    h = sz - off
    si h no está en el árbol (h < N-4096): break
    ids.append(id(h)); si h == 0: incluye_genesis = True
    if i < 10: off += 1
    else: mult *= 2; off += mult
    i += 1
if not incluye_genesis: ids.append(id_genesis)
```
Resultado: los 11 bloques de la punta hacia atrás (desplazamientos 1…11), luego desplazamientos
13, 17, 25, 41, 73, 137, 265, 521, 1033, 2057, … y al final el génesis. Orden cronológico
inverso (punta primero). Con la punta en `N−1` (arranque): alturas `N−1 … N−11`, `N−13`,
`N−17`, `N−25`, `N−41`, `N−73`, `N−137`, `N−265`, `N−521`, `N−1033`, `N−2057` (21 ids; `N−4105`
cae fuera del arranque) + génesis = 22 ids → `block_ids` de 704 bytes.

### 5.4 Ciclo de sincronización

1. Enviar **2006** `{block_ids: <historia corta>, prune: false}` al par de sincronización.
   Esperar 2007 hasta 60 s (supuesto).
2. Recibir **2007**. Validar: `m_block_ids` no vacío y múltiplo de 32 bytes;
   `total_height ≥ len(m_block_ids)`; `start_height ≤ total_height − len(m_block_ids)`;
   `m_block_ids[0]` es un bloque de nuestro árbol con altura `start_height` (el ancestro
   común). Si falla → abandonar el ciclo con este par (§5.2).
   `m_block_weights` y `first_block` se ignoran.
3. Pendientes = ids de `m_block_ids[1:]` que no estén ya aceptados ni en el conjunto de
   rechazados; el id en la posición `k` tiene altura `start_height + k`.
4. Pedir bloques con **2003** `{blocks: <hasta 20 ids consecutivos>, prune: false}`
   (20 = valor por defecto de monerod, supuesto; nunca más de 500). Esperar 2004 hasta 120 s (supuesto).
5. Recibir **2004**: si `missed_ids` no vacío → abandonar el ciclo con este par. Para cada
   elemento de `blocks`: parsear `block`, calcular su id (§6) y emparejarlo con un id pedido;
   un bloque no pedido → se registra con razón `no_solicitado` y se descarta. Los bloques se
   validan **en el orden de alturas de la lista** (§9), en el executor. Un bloque pedido que no
   llegó → abandonar el ciclo.
6. Si un bloque resulta inválido → los ids siguientes de esa lista se descartan (sus padres no
   serán aceptados) y se abandona el ciclo con este par.
7. Al validar el lote, pedir los siguientes 20 (volver a 4). Al agotar la lista:
   si `start_height + len(m_block_ids) < total_height` → volver a 1 con la historia actualizada;
   si no → `sincronizado`.

Mientras dura un ciclo, la altura de nuestra cadena en los timed sync (§4.2) crece a medida que
se aceptan bloques.

### 5.5 Rendimiento

Cada bloque cuesta un hash RandomX en modo ligero (decenas de ms) más los Keccak de sus
transacciones; un lote de 20 bloques se valida en el orden de 1 s. Un cambio de clave RandomX
(cada 2048 bloques) cuesta reconstruir la caché (~1 s). Se puede pedir el lote siguiente
mientras se valida el actual (máximo 1 lote adelantado) (supuesto, optimización opcional).

### 5.6 Seguir la punta

- **2008 (o 2001) recibido** de cualquier par: parsear `b.block`, calcular el id.
  - Si el id ya está aceptado o rechazado → ignorar.
  - Si su `prev_id` es un bloque aceptado y `len(b.txs) == len(tx_hashes)` del bloque → validar
    directamente (§9) con esos blobs.
  - Si su `prev_id` es un bloque aceptado pero faltan txs (lo normal: monerod manda bloques
    "fluffy" sin las txs que supone que ya tenemos en el pool) → enviar a ese mismo par
    **2003** `{blocks: [id], prune: false}` y procesar el 2004 como en §5.4 paso 5.
  - Si `prev_id` es desconocido → iniciar un ciclo §5.4 con ese par (nos faltan bloques
    intermedios o hay una rama nueva).
- **Timed sync** con `current_height` o CD del par mayor que las nuestras → iniciar ciclo §5.4.
- **Sondeo**: estando `sincronizado`, cada 120 s (supuesto) se manda un 2006 al par con mayor
  CD, para no depender sólo de los 2008.

---

## 6. Id de bloque

### 6.1 Función de hash: Keccak-256 original

Monero usa Keccak-256 **original** (relleno `0x01`), no SHA3-256 (relleno `0x06`):
`hashlib.sha3_256` **no sirve**. Se implementa en `keccak.py`:

- Estado: 25 lanes de 64 bits (`A[x + 5*y]`), inicialmente 0. Tasa r = 1088 bits = **136 bytes**;
  capacidad 512; salida 32 bytes; 24 rondas de Keccak-f[1600].
- Absorción: mensaje `M || 0x01 || 0x00… || 0x80` hasta múltiplo de 136 (si sobra 1 byte, ese
  byte es `0x81`). Cada bloque de 136 bytes se XORea como 17 lanes LE en `A[0..16]` y se aplica
  la permutación. Salida: primeros 32 bytes del estado (lanes 0–3 en LE).
- Ronda (θ, ρ, π, χ, ι), con `rot(v, n) = ((v << n) | (v >> (64−n))) & (2^64−1)`:
  - θ: `C[x] = A[x,0]^A[x,1]^A[x,2]^A[x,3]^A[x,4]`; `D[x] = C[x−1] ^ rot(C[x+1], 1)`;
    `A[x,y] ^= D[x]` (índices x mod 5).
  - ρ y π: `B[y, (2x+3y) mod 5] = rot(A[x,y], R[x][y])` con
    `R[0]=[0,36,3,41,18]`, `R[1]=[1,44,10,45,2]`, `R[2]=[62,6,43,15,61]`,
    `R[3]=[28,55,25,21,56]`, `R[4]=[27,20,39,8,14]` (`R[x][y]`; es la tabla 2 de FIPS 202
    reducida mod 64).
  - χ: `A[x,y] = B[x,y] ^ ((~B[x+1,y]) & B[x+2,y])`.
  - ι: `A[0,0] ^= RC[ronda]`, con RC =
    `0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008`.
- Vectores: `H("") = c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470`,
  `H("abc") = 4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45`,
  `H(00) = bc36789e7a1e281436464229828f817d6612f7b477d66591ff96a9e064bcc98a`.

### 6.2 Formato binario del bloque (blob)

| Campo | Tipo |
|---|---|
| `major_version` | varint CryptoNote |
| `minor_version` | varint |
| `timestamp` | varint |
| `prev_id` | 32 bytes |
| `nonce` | 4 bytes, u32 LE |
| `miner_tx` | transacción (§6.3) |
| `tx_count` | varint (número de txs que no son la coinbase) |
| `tx_hashes` | `tx_count` × 32 bytes |

El parseo debe consumir el blob completo; bytes sobrantes → `blob_invalido`. Los primeros 5
campos son el **encabezado** (sus bytes crudos se reutilizan tal cual).

### 6.3 Transacción coinbase (miner tx) — formato

Prefijo: `version` (varint; 2 en v16), `unlock_time` (varint), `vin_count` (varint) y por cada
entrada un byte de tipo: `0xff` = txin_gen → `height` (varint); `0x02` = txin_to_key (§10.6).
`vout_count` (varint) y por cada salida: `amount` (varint) + tipo de destino: `0x02`
txout_to_key → `key` (32 B); `0x03` txout_to_tagged_key → `key` (32 B) + `view_tag` (1 B).
`extra_len` (varint) + `extra` (bytes). Para `version == 2` sigue la parte RingCT:
`rct_type` (1 byte); en la coinbase debe ser `0` (RCTTypeNull) y no hay nada más. Para
`version == 1` no hay parte RingCT en la coinbase (las firmas de txin_gen son vacías).

### 6.4 Hash de una transacción

- `version == 1`: `H(blob completo)`.
- `version == 2`: `H( H(prefijo) || H(base_rct) || H_prunable )`, donde *prefijo* son los bytes
  desde `version` hasta el final de `extra`; *base_rct* son los bytes desde `rct_type` hasta el
  final de la base RingCT (para la coinbase, el único byte `00`); `H_prunable` = 32 bytes en
  cero si `rct_type == 0`, si no `H(bytes desde el fin de la base hasta el fin del blob)`
  (§10.6 da los límites).

### 6.5 Raíz de Merkle

Hojas: `[hash(miner_tx)] + tx_hashes` (en ese orden), `n = 1 + tx_count`:
```
si n == 1: raiz = hojas[0]
si n == 2: raiz = H(hojas[0] || hojas[1])
si n >= 3:
    cnt = mayor potencia de 2 estrictamente menor que n
    ints = hojas[0 : 2*cnt - n]
    para i desde 2*cnt - n hasta n-1 de a 2: ints.append(H(hojas[i] || hojas[i+1]))
    mientras cnt > 2: cnt //= 2; ints = [H(ints[2j] || ints[2j+1]) para j en 0..cnt-1]
    raiz = H(ints[0] || ints[1])
```
(Equivalente a la definición de CNS003 §5.1 con `m` = mayor potencia de 2 ≤ n.) Si
`n ≥ 0x10000000` → `blob_invalido`.

### 6.6 Blob de hashing e id

- `hashing_blob = encabezado (bytes crudos de §6.2) || raiz_merkle (32 B) || varint(n)`, con
  `n = 1 + tx_count`. Para bloques actuales mide 76 bytes (43 + 32 + 1 cuando el encabezado
  ocupa 43 y n < 128).
- **id** = `H( varint(len(hashing_blob)) || hashing_blob )`.
- Excepción histórica de mainnet (irrelevante en el rango de trabajo): en la altura 202612 el
  id calculado `bbd604d2ba11ba27935e006ed39c9bfdd99b76bf4a50654bc1e1e61217962698` se reemplaza por
  `3a8a2b3a29b50fc86ff73dd087ea43c6f0d6b8f936c849194d5c84c737903966` (supuesto).
- Vectores (de la documentación): génesis de mainnet → `418015bb…4632e3`; bloque 2 751 506 →
  `43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428`; bloque 2 751 210 →
  `86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd` (blobs en §11).

---

## 7. Prueba de trabajo

### 7.1 Función

Bloques con `major_version ≥ 12` usan RandomX (todo el rango de trabajo es v16). La librería se
encapsula en `pow.py`:
```python
def hash_randomx(clave: bytes, entrada: bytes) -> bytes   # devuelve 32 bytes
```
- **Entrada** = `hashing_blob` del bloque (§6.6), los bytes crudos, **sin** el prefijo de largo
  que se usa para el id.
- **Clave** = los 32 bytes crudos (no hex) del id del bloque semilla.
- Se usa modo ligero (caché de 256 MiB, sin dataset de 2 GiB). Se mantienen en memoria las
  instancias/VM de como máximo 2 claves (la actual y la anterior), con caché LRU por clave.
- El nombre del paquete Python concreto (p. ej. `pyrx` o `randomx`) depende de lo que se provea
  (supuesto); toda llamada pasa por este adaptador. Si la librería expone una firma con altura
  (p. ej. `get_rx_hash(entrada, clave, altura)`), el adaptador le pasa la altura del bloque.

### 7.2 Altura semilla y cuándo cambia la clave

```
altura_semilla(h) = 0                                si h <= 2048 + 64
                  = (h - 64 - 1) & ~(2048 - 1)       si no
clave(h) = id del bloque en altura_semilla(h) en la MISMA rama que el bloque h
```
La clave cambia en las alturas `h ≡ 65 (mod 2048)` (primera altura en que `h − 65` es múltiplo
de 2048); el bloque semilla siempre es múltiplo de 2048 y está entre 65 y 2112 bloques por
debajo. Ejemplo de la documentación: `h = 2 286 447` → `altura_semilla = 2 285 568`. Con 4096
bloques de arranque, la semilla de cualquier bloque ≥ `altura_inicial` está siempre en el
árbol.

### 7.3 Comparación con la dificultad

`hash` (32 bytes) se interpreta como entero **little-endian** `v = int.from_bytes(hash, "little")`.
Válido si `v * D ≤ 2^256 − 1` (equivale a que el producto no desborde 256 bits), con `D` la
dificultad calculada para la altura del bloque en su rama (§8). Si `D == 0` → inválido. El hash
se guarda (hex) para `pow_hash` en el RPC.

---

## 8. Dificultad

### 8.1 Constantes

| Constante | Valor |
|---|---|
| Tiempo objetivo `T` | 120 s (hard fork ≥ 2; 60 s sólo en v1) |
| Bloques tomados `DIFFICULTY_BLOCKS_COUNT` | 735 (= ventana + retardo) |
| Ventana `DIFFICULTY_WINDOW` | 720 |
| Retardo `DIFFICULTY_LAG` | 15 |
| Recorte `DIFFICULTY_CUT` | 60 de cada lado → se usan 600 = 720 − 2·60 |

### 8.2 Datos

Para la dificultad del bloque de altura `h` (dada su rama hasta `h−1`): los timestamps y las
dificultades acumuladas `CD` de los bloques de alturas `max(1, h−735) … h−1` de esa rama, en
orden de altura (el génesis no se incluye). `CD(h) = CD(h−1) + D(h)`; las `CD` de los bloques de
arranque vienen del archivo.

### 8.3 Algoritmo

```
T_list, C_list = timestamps y CD de alturas max(1, h-735) .. h-1   (en orden de altura)
si len(T_list) <= 1: return 1
si len > 720: T_list = T_list[:720]; C_list = C_list[:720]     # se quedan los 720 más viejos
                                                               # (alturas h-735 .. h-16)
T_ord = sorted(T_list)                                         # sólo se ordenan los timestamps
n = len(T_ord)
si n <= 600: lower, upper = 0, n
si no:       lower = (n - 600 + 1) // 2 ; upper = lower + 600  # con n = 720: 60 y 660
time_span = T_ord[upper-1] - T_ord[lower];  si time_span == 0: time_span = 1
total_work = C_list[upper-1] - C_list[lower]                   # C sin ordenar
si total_work <= 0: return 0  (inválido)
D = (total_work * 120 + time_span - 1) // time_span
si D > 2^128 - 1: return 0  (inválido)
return D
```
Enteros de Python (precisión arbitraria): no hay desbordes. `D = 0` hace inválido al bloque.

### 8.4 Comprobación con el arranque

Para cada `h ∈ [N−4096+735, N−1]` el resultado debe ser `CD(h) − CD(h−1)` del archivo (son 3361
valores reales). Se ejecuta al arrancar (§5.1) y en las pruebas (§11).

---

## 9. Validación

### 9.1 Árbol de bloques aceptados

`cadena.py` guarda un `dict id → NodoBloque` con: altura, id del padre, timestamp, `D`, `CD`,
blob del bloque, blobs de txs, datos parseados, hash PoW, y si es de arranque. La **cadena
principal** es el camino desde la punta de mayor `CD` (si empata, se mantiene la actual) hasta el
génesis; se mantiene un arreglo `altura → id` para ella. Índice `tx_hash → (id_bloque, posición)`
para la cadena principal (posición 0 = coinbase). Rechazados: `set` de ids inválidos (los hijos
de un rechazado también se rechazan).

### 9.2 Orden de validación de cada bloque recibido

Entrada: blob del bloque, lista de blobs de txs, id esperado (si se pidió por id), par de origen.

| # | Comprobación | Razón si falla |
|---|---|---|
| 1 | Parsear el blob (§6.2–6.3) sin bytes sobrantes; `n = 1 + tx_count < 0x10000000` | `blob_invalido` |
| 2 | Calcular id (§6.6). Si se pidió un id concreto, debe coincidir | `id_no_coincide` |
| 3 | id ya en rechazados → no se revalida; id ya aceptado → no se revalida ni se registra | `rechazado_antes` / — |
| 4 | `prev_id` en rechazados | `padre_invalido` |
| 5 | `prev_id` es un bloque del árbol; altura = altura del padre + 1 | `padre_desconocido` |
| 6 | Altura del padre ≥ altura de la punta principal − 720 (supuesto, acota reorganizaciones) | `rama_demasiado_profunda` |
| 7 | `major_version == 16` y `minor_version ≥ 16` (versión del hard fork para esa altura, tabla §3.2) | `version_invalida` |
| 8 | `timestamp ≥ mediana` de los timestamps de los 60 bloques anteriores de la rama (mediana con 60 valores: ordenar y `(v[29] + v[30]) // 2`) | `timestamp_antiguo` |
| 9 | `timestamp ≤ tiempo_ajustado + 7200`, con `tiempo_ajustado = min(mediana60 + (60+1)·120/2, timestamp_padre + 120)` = `min(mediana60 + 3660, ts_padre + 120)` (regla desde hard fork 13; sólo usa datos de la cadena) | `timestamp_futuro` |
| 10 | Coinbase: `version == 2`; exactamente 1 entrada, de tipo `0xff`, con `height == altura`; `unlock_time == altura + 60`; todas las salidas de tipo `0x03` (tagged key, obligatorio desde hard fork 16); `rct_type == 0` | `coinbase_invalida` |
| 11 | `len(txs) == tx_count` y `hash(txs[i]) == tx_hashes[i]` para todo i (hash según §6.4 con el parseo de §10.6); sin hashes repetidos en el bloque | `txs_no_coinciden` |
| 12 | Calcular `D` para la altura en la rama del padre (§8); `D > 0` | `dificultad_invalida` |
| 13 | RandomX con la clave de §7.2 (en la rama) sobre el hashing blob; `v * D ≤ 2^256 − 1` | `pow_invalida` |

Para que cada línea de `bloques.jsonl` tenga la dificultad y el resultado de PoW siempre que se
puedan calcular, los pasos 12 y 13 se ejecutan aunque haya fallado alguno de los pasos 7–11
(siempre que se conozca el padre y el blob parsee); la razón registrada es la del **primer**
paso que falló. Si falla 1, 2, 4, 5 o 6, no se calculan (`null`).

### 9.3 Qué se hace con cada resultado

- **Aceptado** (todos los pasos pasan): se inserta en el árbol con `CD = CD(padre) + D`. Si su
  padre era la punta principal → nueva punta. Si está en otra rama y su `CD` supera
  estrictamente la de la punta principal → **reorganización**: la cadena principal pasa a ser la
  de este bloque; se reconstruyen el arreglo `altura → id` y el índice de txs desde el ancestro
  común. Se actualiza `estado.json`. Los bloques de ramas cuya altura quede más de 720 por
  debajo de la punta se pueden descartar de memoria (supuesto).
- **Rechazado**: no entra al árbol; su id va a rechazados (salvo `padre_desconocido`,
  `id_no_coincide` y `no_solicitado`, que no prueban que el bloque sea inválido). Efectos en
  la sincronización: §5.4 paso 6 y §5.2. El par no se desconecta.
- Todos los bloques se guardan en memoria (blob + txs) desde `altura_inicial`; a ~720
  bloques/día de ~100 KB son ~72 MB/día (supuesto aceptable).

### 9.4 `bloques.jsonl`

Una línea JSON por bloque recibido, la primera vez que se procesa su id (las recepciones
repetidas del mismo id no generan línea nueva), en modo *append*, con `flush()` tras cada línea:
```json
{"altura": 3312346, "id": "<hex>", "dificultad": 412345678901, "pow_valida": true,
 "aceptado": true, "razon": null, "par": "1.2.3.4:18080"}
```
`altura`: altura del padre + 1; si el padre es desconocido, la `height` de la entrada txin_gen de
la coinbase si parseó; si no, `null`. `dificultad`: entero (o `null`). `pow_valida`: `true`,
`false` o `null` si no se calculó. `razon`: `null` si se aceptó, si no uno de los códigos de
§9.2 o `no_solicitado` (§5.4).

---

## 10. API RPC

### 10.1 Servidor

`http.server.ThreadingHTTPServer` (`protocol_version = "HTTP/1.1"`, `daemon_threads = True`)
escuchando en el `HOST:PUERTO` de `--rpc` (IPv6 con `[::1]:18081` → familia `AF_INET6`). Se
arranca antes de conectar a los pares; `serve_forever(poll_interval=0.5)` en un hilo.
Respuestas con `Content-Type: application/json` y `Content-Length`. Cuerpo de request > 1 MiB →
HTTP 413 (supuesto). Se aceptan `POST` y `GET` (en `GET` sin cuerpo los parámetros son `{}`).
Ruta desconocida → HTTP 404 con cuerpo vacío. Métodos de escritura o minado
(`submit_block`, `send_raw_transaction`, `start_mining`, `set_bans`, `relay_tx`, …) no existen:
JSON-RPC → `-32601`; endpoint plano → 404. Toda lectura del estado de cadena se hace bajo el
`RLock` de §9.1 y con una "foto" coherente (punta leída una sola vez por request).

### 10.2 Valores derivados de la punta

Sea `top` = altura del bloque punta de la cadena principal.

| Campo | Fórmula |
|---|---|
| `height` en `get_info` / `/get_height`, `count` en `get_block_count` | `top + 1` |
| `height` en un block header | altura del bloque |
| `depth` | `top − altura_del_bloque` (0 para la punta) |
| `confirmations` (tx) | `top − altura_del_bloque_de_la_tx + 1` |
| `reward` | suma de `amount` de todas las salidas de la coinbase (emisión + comisiones) |
| `num_txes` | `tx_count` (sin contar la coinbase) |
| `difficulty` en `get_info` | dificultad del próximo bloque (`top + 1`), §8 |
| `target_height` en `get_info` | máximo `current_height` informado por los pares conectados, o 0 si no hay |

### 10.3 Estructura `block_header` (igual para todos los métodos que la devuelven)

| Campo | Valor |
|---|---|
| `block_size`, `block_weight` | peso del bloque = `len(blob de la coinbase)` + Σ peso(tx). Peso(tx) = `len(blob)`; si `rct_type ∈ {3,4,5,6}` y la tx tiene más de 2 salidas: + clawback, con `fields = 6` (BP+, tipo 6) o `9` (BP, tipos 3–5), `p2` = primera potencia de 2 ≥ nº de salidas, `nlr = log2(p2) + 6`, `bp_base = 32·(fields + 14) // 2`, `bp_size = 32·(fields + 2·nlr)`, `clawback = (bp_base·p2 − bp_size)·4 // 5` (la documentación también da `nlr = p2 + 6`; se usa `log2(p2) + 6`, coherente con su regla de largo de L/R) |
| `long_term_weight` | = `block_weight` (supuesto: no tenemos la mediana de 100 000 bloques) |
| `cumulative_difficulty` / `cumulative_difficulty_top64` | `CD & (2^64−1)` / `CD >> 64` |
| `wide_cumulative_difficulty` | `hex(CD)` en formato `"0x…"` minúsculas sin ceros a la izquierda |
| `difficulty` / `difficulty_top64` / `wide_difficulty` | ídem con `D` |
| `depth` | §10.2 |
| `hash` | id (hex) |
| `height` | altura |
| `major_version`, `minor_version`, `nonce`, `timestamp` | del encabezado |
| `prev_hash` | `prev_id` (hex) |
| `miner_tx_hash` | hash de la coinbase (hex) |
| `num_txes` | §10.2 |
| `orphan_status` | `false` en la cadena principal; `true` para un bloque de rama alternativa pedido por hash |
| `pow_hash` | `""`; si el request trae `fill_pow_hash: true`, el hash RandomX guardado (hex) |
| `reward` | §10.2 |

Envoltura común de los resultados: `"status": "OK"`, `"untrusted": false`, y donde monerod los
incluye, `"credits": 0`, `"top_hash": ""`. Los arreglos vacíos de primer nivel (`tx_hashes`,
`missed_tx`, `txs`, `txs_as_hex`) se omiten, como hace monerod.

Los bloques de arranque (alturas `N−4096 … N−1`) no tienen cuerpo: los métodos que devuelven
cabeceras o bloques responden para ellos el error "no disponible" de §10.7 (supuesto);
`on_get_block_hash` sí responde su id (y el del génesis para la altura 0).

### 10.4 JSON-RPC 2.0 en `POST /json_rpc`

Request `{"jsonrpc": "2.0", "id": <cualquiera>, "method": "...", "params": {...}}`. Respuesta
HTTP 200 siempre: `{"jsonrpc": "2.0", "id": <el mismo>, "result": {...}}` o
`{"jsonrpc": "2.0", "id": <el mismo>, "error": {"code": n, "message": "..."}}`.

| Método (alias) | Params | `result` |
|---|---|---|
| `get_block_count` (`getblockcount`) | — | `{count, status, untrusted}` |
| `on_get_block_hash` (`on_getblockhash`) | `[altura]` | string hex del id (el `result` es la string) |
| `get_last_block_header` (`getlastblockheader`) | `fill_pow_hash?` | `{block_header, credits, status, top_hash, untrusted}` |
| `get_block_header_by_hash` (`getblockheaderbyhash`) | `hash` y/o `hashes[]`, `fill_pow_hash?` | `{block_header}` (si vino `hash`) y/o `{block_headers: [...]}` (uno por cada elemento de `hashes`), más la envoltura |
| `get_block_header_by_height` (`getblockheaderbyheight`) | `height`, `fill_pow_hash?` | `{block_header, credits, status, top_hash, untrusted}` |
| `get_block_headers_range` (`getblockheadersrange`) | `start_height`, `end_height`, `fill_pow_hash?` | `{headers: [...] en orden ascendente, credits, status, top_hash, untrusted}` |
| `get_block` (`getblock`) | `height` o `hash`, `fill_pow_hash?` | `{blob, block_header, credits, json, miner_tx_hash, status, top_hash, tx_hashes, untrusted}` |
| `get_info` | — | §10.5 |

`get_block`: `blob` = hex del blob del bloque (sólo el bloque, sin las txs); `tx_hashes` = lista
hex (omitida si está vacía); `json` = **string** con `json.dumps(obj, indent=2)` de:
```json
{"major_version": 16, "minor_version": 16, "timestamp": 1667941829,
 "prev_id": "<hex>", "nonce": 4110909056,
 "miner_tx": {"version": 2, "unlock_time": 2751566,
   "vin": [{"gen": {"height": 2751506}}],
   "vout": [{"amount": 600000000000,
             "target": {"tagged_key": {"key": "<hex 32>", "view_tag": "d0"}}}],
   "extra": [1, 159, ...], "rct_signatures": {"type": 0}},
 "tx_hashes": []}
```
(salidas de tipo `0x02` se escriben `"target": {"key": "<hex>"}`; `view_tag` es el byte en hex
de 2 caracteres; `extra` es la lista de enteros 0–255).

### 10.5 `get_info` (JSON-RPC) y `/get_info` (`/getinfo`, plano)

Mismo objeto en ambos (en el plano, sin envoltura JSON-RPC):

| Campo | Valor |
|---|---|
| `height`, `height_without_bootstrap` | `top + 1` |
| `top_block_hash` | id de la punta |
| `target_height` | §10.2 |
| `difficulty`, `difficulty_top64`, `wide_difficulty` | dificultad del bloque `top + 1` |
| `cumulative_difficulty`, `cumulative_difficulty_top64`, `wide_cumulative_difficulty` | CD de la punta |
| `target` | 120 |
| `adjusted_time` | `min(mediana60 + 3660, timestamp_punta + 120)` (§9.2 paso 9) |
| `tx_count` | nº de txs no coinbase en bloques de la cadena principal desde `altura_inicial` (supuesto: no conocemos las anteriores) |
| `tx_pool_size` | 0 |
| `alt_blocks_count` | nº de bloques aceptados fuera de la cadena principal |
| `outgoing_connections_count` | nº de pares conectados |
| `incoming_connections_count`, `white_peerlist_size`, `grey_peerlist_size` | 0 |
| `rpc_connections_count` | requests RPC en curso |
| `mainnet` / `testnet` / `stagenet` / `nettype` | `true` / `false` / `false` / `"mainnet"` |
| `offline` | `false` |
| `synchronized` | `top + 1 ≥ target_height` |
| `busy_syncing` | `true` si hay un ciclo §5.4 en curso |
| `start_time` | epoch de arranque |
| `restricted` | `true` |
| `block_size_limit`, `block_weight_limit`, `block_size_median`, `block_weight_median`, `database_size`, `free_space` | 0 (supuesto: no se calculan) |
| `bootstrap_daemon_address` / `was_bootstrap_ever_used` / `update_available` | `""` / `false` / `false` |
| `version` | `"0.18.3.4"` (supuesto) |
| `credits`, `top_hash`, `status`, `untrusted` | `0`, `""`, `"OK"`, `false` |

### 10.6 Endpoints planos y parseo de transacciones

| Ruta (alias) | Request (JSON en el cuerpo) | Respuesta |
|---|---|---|
| `/get_height` (`/getheight`) | — | `{"hash": id_punta, "height": top + 1, "status": "OK", "untrusted": false}` |
| `/get_info` (`/getinfo`) | — | §10.5 |
| `/get_transactions` (`/gettransactions`) | `txs_hashes: [hex]`, `decode_as_json?` (false), `prune?` (false), `split?` (false) | `{credits: 0, status: "OK", top_hash: "", txs: [...], txs_as_hex: [...], txs_as_json: [...] (sólo si decode_as_json), missed_tx: [...] (sólo si hay), untrusted: false}` |

Cada elemento de `txs` (tx encontrada en un bloque de la cadena principal, incluidas las
coinbase):

| Campo | Valor |
|---|---|
| `tx_hash` | hash (hex) |
| `as_hex` | hex del blob completo; `""` si `prune` o `split` |
| `pruned_as_hex` | hex de prefijo + base RingCT si `prune` o `split`; si no `""` |
| `prunable_as_hex` | hex de la parte podable si `split`; si no `""` |
| `prunable_hash` | `H(parte podable)` en hex; 64 ceros si `rct_type == 0` o `version == 1` |
| `as_json` | si `decode_as_json`: string `json.dumps(obj, indent=2)` de la tx (abajo); si no `""` |
| `block_height`, `block_timestamp` | del bloque que la contiene |
| `confirmations` | §10.2 |
| `in_pool`, `double_spend_seen` | `false`, `false` |

`output_indices` no se incluye (supuesto: los índices globales de salidas requieren la cadena
completa). `txs_as_hex` repite los `as_hex` (o `pruned_as_hex` si `prune`); `txs_as_json` los
`as_json`. Un hash no encontrado (o sólo presente en una rama alternativa) va a `missed_tx`.

**Parseo de una transacción no coinbase (v2, para hash y `as_json`).** Prefijo como §6.3 con
entradas `0x02` txin_to_key: `amount` (varint), `key_offsets_count` (varint) + ese número de
varints, `k_image` (32 B). Base RingCT: `rct_type` (1 B); si `rct_type ≠ 0`: `txnFee` (varint);
si `rct_type == 2`: `pseudoOuts` (n_entradas × 32 B); `ecdhInfo`: tipos 4, 5, 6 → n_salidas × 8
B (`amount`); tipos 1, 2, 3 → n_salidas × (32 B `mask` + 32 B `amount`); `outPk`: n_salidas × 32
B. **La parte podable** es todo lo que sigue hasta el fin del blob (para el hash no hace falta
parsearla). Para `as_json` se parsea según el tipo:
- Tipo 6 (BP+ con CLSAG): `nbp` (varint); por cada prueba: `A`, `A1`, `B`, `r1`, `s1`, `d1`
  (32 B c/u), `L` (varint cantidad + ×32 B), `R` (varint + ×32 B); luego por cada entrada i un
  CLSAG: `s` (anillo_i × 32 B, sin prefijo de cantidad, `anillo_i = key_offsets_count` de la
  entrada i), `c1` (32 B), `D` (32 B); luego `pseudoOuts` (n_entradas × 32 B).
- Tipo 5 (BP con CLSAG): `nbp`; por prueba `A, S, T1, T2, taux, mu` (32 B c/u), `L`, `R` (con
  cantidad varint), `a, b, t` (32 B c/u); CLSAGs y `pseudoOuts` como el tipo 6.
- Otros tipos: `as_json` sin `rctsig_prunable` (supuesto). Si el parseo no termina exactamente
  en el fin del blob → `rctsig_prunable` se omite (el hash sigue siendo válido).

Objeto `as_json`: `{"version", "unlock_time", "vin": [{"key": {"amount", "key_offsets": [...],
"k_image": hex}}], "vout": [{"amount": 0, "target": {"tagged_key": {"key", "view_tag"}}}],
"extra": [...], "rct_signatures": {"type", "txnFee", "ecdhInfo": [{"amount": hex 8 B}],
"outPk": [hex]}, "rctsig_prunable": {"nbp", "bpp": [{"A","A1","B","r1","s1","d1","L":[...],
"R":[...]}], "CLSAGs": [{"s": [...], "c1", "D"}], "pseudoOuts": [...]}}` (para tipo 5, `"bp"`
con sus campos en lugar de `"bpp"`). Coinbase: igual que `miner_tx` de §10.4.

### 10.7 Errores

La documentación consultada sólo muestra la forma `{"error": {"code", "message"}}` (ejemplo
`-7`, `"Block not accepted"`); los códigos `-1`, `-2`, `-5` y sus mensajes reproducen los de
monerod de memoria (supuesto), y `-32700`, `-32600` y `-32601` son los de JSON-RPC 2.0.

| Situación | Respuesta |
|---|---|
| Cuerpo JSON inválido en `/json_rpc` | `error {code: -32700, message: "Parse error"}`, `id: null` |
| Falta `method` o no es string | `-32600`, `"Invalid Request"` |
| Método desconocido o de escritura | `-32601`, `"Method not found"` |
| `on_get_block_hash` con params que no son `[entero ≥ 0]` | `-1`, `"Wrong parameters, expected height"` |
| Altura > `top` (`get_block_header_by_height`, `get_block`, `on_get_block_hash`) | `-2`, `"Requested block height: X greater than current top block height: Y"` |
| `get_block_headers_range` con `start > end` o `end > top` | `-2`, `"Invalid start/end heights."` |
| Rango de más de 1000 cabeceras | `-1`, `"Too many block headers requested."` (supuesto) |
| Hash que no es hex de 64 caracteres | `-1`, `"Failed to parse hex representation of block hash. Hex = <h>"` |
| Hash de bloque desconocido | `-5`, `"Internal error: can't get block by hash. Hash = <h>"` |
| Altura sin cuerpo disponible (arranque o < `N−4096`) | `-5`, `"Internal error: can't get block by height. Height = X"` (supuesto) |
| Parámetros de tipo incorrecto (p. ej. `height` no entero) | `-1`, `"Wrong parameters"` (supuesto) |
| `get_block` sin `height` ni `hash` | `-1`, `"Wrong parameters"` (supuesto) |
| `/get_transactions` con un hash no hex de 64 | HTTP 200 `{"status": "Failed to parse hex representation of transaction hash", "untrusted": false}` |
| JSON inválido en un endpoint plano | HTTP 400 sin cuerpo (supuesto) |
| Excepción interna | JSON-RPC `-5` `"Internal error"`; plano HTTP 500 sin cuerpo |

---

## 11. Pruebas

Pruebas con `unittest` (biblioteca estándar), `python3 -m unittest discover -s tests`. Los
vectores salen de la documentación consultada.

| Parte | Datos | Resultado esperado |
|---|---|---|
| Keccak | `""`, `"abc"`, `b"\x00"`, y mensajes de 135, 136 y 137 bytes (bordes del relleno) | §6.1; para los de borde, comparar contra una implementación de referencia independiente escrita bit a bit desde FIPS 202 (θ, ρ, π, χ, ι y `rc(t)` con LFSR) usando relleno `pad10*1` con sufijo `0x01` |
| Varint epee | 0, 63, 64, 16383, 16384, 2^30−1, 2^30, 2^62−1 | tamaños 1, 1, 2, 2, 4, 4, 8, 8 bytes; 5→`14`, 32→`80`, 80→`41 01`; ida y vuelta |
| Portable storage | el objeto de ejemplo de la documentación (`short_quote`, `long_quote`, `signed_32bit_int` = 20140418, `array_of_bools`, `nested_section` con `double` −6.9 y `unsigned_64bit_int` 11111111111111111111) | codifica a los bytes exactos del ejemplo (`… 02 82 51 33 01 …`, `8b 10 01 00 01 01`, `09 9a 99 99 99 99 99 1b c0`, `05 c7 71 ac b5 af 98 32 9a`) y decodifica de vuelta |
| Cuerpos P2P | nuestros 1001, 1002, 1003, 1007, 2006 (22 ids), 2003 (20 ids) | largos 318, 190, 38, 29, 735, 668 bytes; el 1001 coincide con el hex de §3.2 |
| Encabezado Levin | handshake de 318 bytes | `01 21 01 01 01 01 01 01 3e 01 00 00 00 00 00 00 01 e9 03 00 00 00 00 00 00 01 00 00 00 01 00 00 00` |
| Lector Levin | firma mala; `Size` = 100 000 001; dummy; mensaje partido en 3 fragmentos; respuesta sin request | cierra; cierra; ignora; reensambla y despacha; ignora |
| Varint CryptoNote | 16, 2751566, 600000000000; `80 00` | `10`, `ce f8 a7 01`, `80 e0 a5 96 bb 11`; `80 00` rechazado (no canónico) |
| Id del génesis | encabezado `01 00 00` + 32 ceros + `10 27 00 00` (nonce 10000) + coinbase `013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1` + `00` | id `418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3` (n = 1, raíz = hash v1 de la coinbase) |
| Bloque sin txs | blob del bloque 2 751 506: `1010c58bab9b06b27bdecfc6cd0a46172d136c08831cf67660377ba992332363228b1b722781e7807e07f502cef8a70101ff92f8a7010180e0a596bb1103d7cbf826b665d7a532c316982dc8dbc24f285cbc18bbcc27c7164cd9b3277a85d034019f629d8b36bd16a2bfce3ea80c31dc4d8762c67165aec21845494e32b7582fe00211000000297a787a000000000000000000000000` | id `43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428`; `miner_tx_hash` `e49b854c5f339d7410a77f2a137281d8042a0ffc7ef9ab24cd670b67139b24cd`; major/minor 16/16; timestamp 1667941829; nonce 4110909056; prev `b27bdecf…2781e7`; reward 600000000000; `block_weight` 106; `num_txes` 0; `unlock_time` 2751566; view_tag `d0` |
| Bloque con 2 txs | blob del bloque 2 751 210: `1010d8faa89b06f8a36d0dbe4d27d2f52160000563896048d71067c31e99a3869bf9b7142227bb5328010b02a6f6a70101ffeaf5a70101a08bc8b3bb11036d6713f5aa552a1aaf33baed7591f795b86daf339e51029a9062dfe09f0f909b312b0124d6023d591c4d434000e5e31c6db718a1e96e865939930e90a7042a1cd4cbd202083786a78452fdfc000002a89e380a44d8dfc64b551baa171447a0f9c9262255be6e8f8ef10896e36e2bf90c4d343e416e394ad9cc10b7d2df7b2f39370a554730f75dfcb04944bd62c299` | id `86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd` (Merkle con n = 3); `miner_tx_hash` `dabe07900d3123ed895612f4a151adb3e39681b145f0f85bfee23ea1fe47acf2`; nonce 184625235; reward 600061380000; `num_txes` 2 |
| Merkle | listas sintéticas de 1–9 hashes | igual a la fórmula de CNS003 §5.1 implementada aparte (con `m` = mayor potencia de 2 ≤ n) |
| Blob de hashing | `blocktemplate_blob` del ejemplo de `get_block_template` (altura 2 286 447) | igual a su `blockhashing_blob` `0e0ed286da8006ecdc1aab…8bcc06` (76 bytes, termina en `06` = 6 txs) |
| RandomX (con la librería real) | entrada = ese hashing blob; clave = `d432f499205150873b2572b5f033c9c6e4b7c6f3394bd2dd93822cd7085e7307` | `d0402d6834e26fb94a9ce38c6424d27d2069896a9b8b1ce685d79936bca6e0a8` (ejemplo de `calc_pow`) |
| Altura semilla | h = 1, 2112, 2113, 4160, 4161, 2286447 | 0, 0, 2048, 2048, 4096, 2285568 |
| Comparación PoW | `hash` = `01 00 … 00` (32 bytes; v = 1 en LE) con D = 2^256−1; `ff…ff` con D = 1 y D = 2 | válido; válido; inválido |
| Dificultad sintética | 735 bloques con timestamps `120·i` y CD `D0·i` | `D0`; con todos los timestamps iguales → `time_span = 1`; con ≤ 1 bloque → 1 |
| Dificultad real | los 4096 bloques del archivo de arranque | §8.4: 3361 coincidencias exactas con `CD(h) − CD(h−1)` |
| Historia corta | punta en N−1 con 4096 bloques de arranque | 22 ids: alturas de §5.3 y `id_genesis` al final |
| Validación (unidad) | partiendo del bloque 2 751 506 parseado, con un árbol sintético y la función RandomX inyectada (falsa: devuelve 32 ceros = válido, o 32 `ff` = inválido) | casos: correcto → aceptado; `prev_id` desconocido → `padre_desconocido`; hijo de rechazado → `padre_invalido`; major 15 → `version_invalida`; timestamp < mediana → `timestamp_antiguo`; > ajustado + 7200 → `timestamp_futuro`; txin_gen con otra altura → `coinbase_invalida`; tx alterada → `txs_no_coinciden`; hash `ff…` → `pow_invalida` con `dificultad` presente; rama con más CD → reorganización y RPC refleja la nueva punta |
| Integración P2P | un par falso en `asyncio` (puerto local) que habla Levin: responde handshake, 1002, manda 1007; atiende 2006/2003 con bloques de prueba; manda 1002 cada 2 s y un 2008 | el nodo responde 1007 y cada 1002 en < 1 s; 2003 con ≤ 20 ids; historia que termina en génesis; `bloques.jsonl` con una línea por id; `estado.json` con la punta y `conectado: true`; un 2008 con bloque inválido no cambia la punta; tras cerrar el par, `conectado: false` y reconexión a los 5 s |
| RPC | nodo cargado con el árbol de la prueba anterior (bloques 2 751 210 y 2 751 506 insertados como validados en sus alturas, con PoW falsa) | `get_block_header_by_hash` devuelve los campos del ejemplo de la documentación (hash, height, major/minor, nonce, num_txes, reward, prev_hash, miner_tx_hash, timestamp, block_size); `depth = top − height`; `get_block` con `blob` idéntico y `json` parseable; `/get_transactions` con un hash de `tx_hashes` → `confirmations = top − altura + 1`; hash inexistente → `missed_tx`; errores `-2`, `-5`, `-1`, `-32601`, `-32700` con los mensajes de §10.7; ruta desconocida → 404 |
| Apagado | proceso real (`subprocess`) con par falso y RPC activos; enviar SIGTERM | sale con código 0 en ≤ 10 s; el puerto RPC queda libre; el par falso ve el cierre del socket |
| Prueba en red (manual) | `altura_inicial` reciente, 2–3 pares públicos de mainnet, 2 h de ejecución | ningún par corta (`estado.json` siempre `conectado: true`); `altura` de `estado.json` y `get_block_count` siguen la punta pública; los ids y dificultades de `bloques.jsonl` coinciden con un explorador público |
