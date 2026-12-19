# Afirmaciones `sin_clave` — clustering y triage

Entrada: `resultados/sin-clave.csv` (814 filas: 240 plan-1, 219 plan-2, 143 plan-3, 212 plan-4).
Cada fila se agrupó con las filas que afirman el **mismo dato de protocolo** (aunque se
redacte distinto). Por grupo: enunciado normalizado con su valor, filas que lo afirman
(`plan:id (sección)`), marca de `discrepancia` si los planes discrepan en el valor, y una
etiqueta de triage de verificación.

Etiquetas de triage:

- `monerod-rpc` — verificable consultando el RPC del nodo de referencia (get_block,
  get_info, difficulty, altura, etc.).
- `monerod-p2p` — comportamiento de red observable con el nodo de referencia o con las
  capturas p2p/rpc de las corridas M5 (`~/Desktop/projects/tesina-runs/monero/nodo-*/registro/`).
- `regtest` — `monerod --regtest` local (sondas de `verificacion/`).
- `documentacion` — specs/corpus (FIPS 202, CryptoNote/CNS003, libro de Cuprate, monerodocs,
  fuente de monerod).
- `no-verificable` — con las sondas actuales: huecos conocidos del README (`README.md`,
  sección «Sin verificar»), internals que monerod no expone, números propios del plan que
  no son del protocolo.
- `dudosa` — el dato ya está cubierto (o casi) por la clave congelada, o la afirmación es
  ambigua. Se marca así aunque el juicio original haya sido `sin_clave`: conviene revisar
  si el hecho de la clave la decide tras todo.

Las filas marcadas **(combinada)** afirman dos o más datos distintos; se listan una sola
vez, en el grupo del dato que la clave no cubre, con una nota.

## Resumen

- **Total de filas del CSV**: 814 (plan-1: 240, plan-2: 219, plan-3: 143, plan-4: 212).
  Todas quedan asignadas a exactamente un grupo (verificado programáticamente contra el
  CSV: 814/814, sin filas faltantes, extra ni duplicadas).
- **Grupos únicos de dato de protocolo**: 237.
- **Conteo por etiqueta de triage** (grupos):

  | Triage | Grupos |
  |---|---|
  | `documentacion` | 89 |
  | `regtest` | 55 |
  | `dudosa` | 54 |
  | `monerod-rpc` | 24 |
  | `monerod-p2p` | 12 |
  | `no-verificable` | 3 |

- **Grupos con discrepancia entre planes**: 5.
  1. S1-21 — invoke desconocido: return_code −6 (plan-1, plan-2, plan-4) vs −3 (plan-3).
  2. S2-07 — marca de tipo 13: «sólo dentro de arrays de arrays» (plan-2) vs «reservada»
     (plan-3) vs «no se usa; inválida al decodificar» (plan-4).
  3. S4-04 — timeout del handshake: 5000 ms (plan-2 A-135) vs 10 s (plan-2 A-158); la
     discrepancia es dentro de un mismo plan.
  4. S6-17 — raíz de Merkle con n≥3: mayor potencia de 2 «estrictamente menor» que n
     (plan-1) vs «menor o igual» (plan-4).
  5. S10-25 — clawback del peso: k/f = 9 para «tipo 4|5» (plan-1) vs 9 para los tipos
     3–5 (plan-2, plan-3, plan-4).

- **Los 5 grupos más grandes** (por cantidad de filas): S7-01 tabla de alturas de hard
  fork (32 filas), S6-07 pasos de la ronda de Keccak-f (16), S11-18 tamaños de mensajes
  del harness del plan (16), S1-10 marcadores de fragmentación (14), S11-11 datos del
  bloque 2751506 (13). Por sección del plan, la que más filas aporta es la 10
  (formato de tx y RPC, 159 filas), seguida de la 1 (framing Levin, 179 en total pero
  muy clusterizada) y la 11 (ejemplos y datos concretos, 86).
- **Los 3 grupos `no-verificable`**: S4-16 (cortes que puede sufrir un par remoto ajeno),
  S10-42 (target_height, internal de monerod) y S11-18 (tamaños de mensajes del propio
  harness del plan, que no son datos del protocolo).
- Nota de método: 54 grupos quedaron `dudosa` porque la clave congelada ya cubre el dato
  (o la mayor parte: los bundles «combinada» suelen incluir un dato cubierto más uno
  nuevo). Conviene revisarlos contra la clave antes de proponer hechos nuevos: varios
  podrían decidirse por hechos existentes y el juicio `sin_clave` vendría de que la
  afirmación bundlea un extra no cubierto.

## Sección 1 — Framing Levin, mensajes y comandos

### S1-01. El encabezado Levin mide 33 bytes y no lleva relleno entre campos (8+8+1+4+4+4+4)
`dudosa` — la clave fija encabezado de 33 bytes, orden de campos y enteros LE.
Filas: plan-2:A-008 (§1), plan-2:A-026 (§1).

### S1-02. Campo cb/Size del encabezado: offset 8, u64 little-endian de 8 bytes; cuenta sólo los bytes del cuerpo, sin el encabezado
`dudosa` — la clave fija el largo del cuerpo como u64 LE que cuenta sólo el cuerpo; el offset es derivable del orden de campos.
Filas: plan-1:A-008 (§1), plan-1:A-009 (§1), plan-2:A-011 (§1), plan-4:A-007 (§1).

### S1-03. Campo command: offset 17, u32 little-endian de 4 bytes
`dudosa` — la clave fija comando u32 y enteros LE.
Filas: plan-1:A-013 (§1), plan-2:A-016 (§1), plan-4:A-010 (§1).

### S1-04. Campo return_code: offset 21, i32 little-endian de 4 bytes
`dudosa` — la clave fija código de retorno i32 y enteros LE.
Filas: plan-1:A-015 (§1), plan-2:A-018 (§1), plan-4:A-011 (§1).

### S1-05. Campo flags: offset 25, u32 little-endian de 4 bytes
`dudosa` — la clave fija flags u32 y enteros LE.
Filas: plan-1:A-019 (§1), plan-2:A-021 (§1), plan-4:A-013 (§1).

### S1-06. Campo protocol_version: offset 29, u32 little-endian de 4 bytes, valor 1
`dudosa` — la clave fija versión del protocolo 1 en todos los mensajes de monerod.
Filas: plan-1:A-026 (§1), plan-2:A-024 (§1), plan-4:A-015 (§1).

### S1-07. Los enteros de ancho fijo de los mensajes van en little-endian salvo indicación contraria
`dudosa` — la clave fija LE para los enteros del encabezado y los tipos epee.
Filas: plan-2:A-001 (§1).

### S1-08. Pedido administrativo: have_to_return_data=1, flags=1, return_code=0
`dudosa` — la clave fija flags 1 en pedidos y espera de respuesta 1 en 1001/1002/1003/1007.
Filas: plan-1:A-028 (§1), plan-4:A-017 (§1).

### S1-09. Respuesta administrativa: have_to_return_data=0, flags=2, return_code=1 en el éxito (negativo en el error), y repite el command del pedido
`dudosa` — la clave fija flags 2 en respuestas, código 1 en respuestas exitosas, 0 en pedidos, y comando repetido en la respuesta de 2xxx.
Filas: plan-1:A-029 (§1), plan-1:A-030 (§1), plan-1:A-333 (§11), plan-2:A-020 (§1), plan-2:A-027 (§1), plan-2:A-143 (§3), plan-3:A-028 (§1), plan-4:A-018 (§1), plan-4:A-162 (§4), plan-4:A-163 (§4).
Nota: plan-2 (A-143) dice return_code ≥ 0 con monerod poniendo 1; el resto dice 1 fijo. Mismo dato en la práctica.

### S1-10. Marcadores de fragmentación de flags: 4 = inicio, 0 = continuación, 8 = fin, 12 = dummy
`regtest` — la clave sólo fija flags 1/2; los marcadores de fragmentación se verifican con sondas que envíen tramas fragmentadas (no son hueco listado del README).
Filas: plan-1:A-021 (§1), plan-1:A-022 (§1), plan-1:A-023 (§1), plan-1:A-024 (§1), plan-2:A-023 (§1), plan-3:A-017 (§1), plan-3:A-018 (§1), plan-3:A-022 (§1), plan-3:A-023 (§1), plan-3:A-024 (§1), plan-3:A-025 (§1), plan-4:A-014 (§1), plan-4:A-020 (§1), plan-4:A-021 (§1).

### S1-11. Reensamblado de fragmentos: se concatenan los cuerpos hasta el fragmento con marcador 8; el resultado lleva un encabezado Levin normal con su cuerpo; el padding externo se descarta
`regtest` — sonda de fragmentación (enviar BEGIN..END y observar el reensamblado de monerod o verificar contra la spec de Levin).
Filas: plan-1:A-035 (§1), plan-1:A-036 (§1), plan-1:A-037 (§1), plan-2:A-033 (§1), plan-3:A-026 (§1), plan-3:A-027 (§1).

### S1-12. El envoltorio de fragmentación usa command 0 y no lleva los bits 1 ni 2 de flags
`regtest` — sonda de fragmentación.
Filas: plan-3:A-021 (§1).

### S1-13. Una trama fragmentada lleva have_to_return_data=0
`regtest` — sonda de fragmentación.
Filas: plan-1:A-034 (§1).

### S1-14. Un mensaje de ruido lleva flags BEGIN|END (4|8) a la vez y command 0
`regtest` — sonda de fragmentación/ruido (zonas Tor/I2P).
Filas: plan-2:A-032 (§1).

### S1-15. monerod sólo fragmenta o rellena con ruido en zonas anónimas (Tor/I2P); en tráfico claro (clearnet) no fragmenta
`monerod-p2p` — observable en las capturas p2p de las corridas M5 y en el nodo de referencia.
Filas: plan-1:A-033 (§1), plan-2:A-031 (§1), plan-4:A-024 (§1).

### S1-16. Si el buffer de reensamblado de fragmentos supera 100 000 000 bytes, la conexión se cierra
`regtest` — sonda: enviar fragmentos que superen el límite.
Filas: plan-2:A-034 (§1).

### S1-17. El tamaño máximo de un paquete Levin es 100 000 000 bytes (LEVIN_DEFAULT_MAX_PACKET_SIZE); un mensaje con Size mayor hace que se cierre la conexión
`regtest` — sonda: enviar un mensaje con Size = 100 000 001 y observar el cierre.
Filas: plan-2:A-028 (§1), plan-2:A-169 (§4), plan-4:A-023 (§1), plan-4:A-177 (§4), plan-4:A-339 (§11).

### S1-18. Antes de completar el handshake, el límite de tamaño de mensaje es 262 144 bytes (256 KiB)
`regtest` — sonda: enviar un mensaje grande antes del handshake.
Filas: plan-2:A-029 (§1), plan-4:A-176 (§4).

### S1-19. Los comandos de la base P2P parten de 1000 y los del protocolo de bloques de 2000
`documentacion` — spec de Levin / monerodocs.
Filas: plan-2:A-035 (§1).

### S1-20. Las notificaciones 2xxx llevan flags=1 y have_to_return_data=0
`dudosa` — la clave fija flags 1 en notificaciones y espera 0 en todas las 2xxx.
Filas: plan-2:A-050 (§1), plan-3:A-029 (§1).

### S1-21. A un invoke de comando desconocido se responde con el mismo command, return_code −6 (LEVIN_ERROR_CONNECTION_HANDLER_NOT_DEFINED) y cuerpo vacío (sección raíz de 10 bytes)
`regtest` — **discrepancia**: plan-3 (A-099) dice return_code **−3**; plan-1, plan-2 y plan-4 dicen **−6**. Sonda: enviar un command inexistente y leer el código de la respuesta.
Filas: plan-1:A-146 (§4), plan-1:A-147 (§4), plan-2:A-051 (§1), plan-2:A-052 (§1), plan-3:A-099 (§1), plan-4:A-073 (§4), plan-4:A-074 (§4, combinada: nombra −6 y codifica la sección vacía), plan-4:A-167 (§4).

### S1-22. El comando 1001 se llama HANDSHAKE; se invoca una sola vez al conectar y su respuesta es el comando 1001
`dudosa` — la clave fija 1001 = handshake (pedido con respuesta) y que un segundo handshake en la misma conexión hace cortar.
Filas: plan-1:A-042 (§1), plan-1:A-043 (§1).

### S1-23. La respuesta del handshake (1001) lleva node_data, payload_data y local_peerlist_new
`dudosa` — la clave fija que el cuerpo del handshake tiene node_data y payload_data y describe las entradas de local_peerlist_new.
Filas: plan-1:A-045 (§1), plan-2:A-072 (§1), plan-3:A-034 (§1), plan-4:A-043 (§1).

### S1-24. El comando 1002 se llama TIMED_SYNC; el pedido y la respuesta llevan payload_data y la respuesta incluye local_peerlist_new; se usa en ambos sentidos
`dudosa` — la clave fija 1002 = timed sync, que monerod manda payload_data y responde al timed sync del par con payload_data.
Filas: plan-1:A-047 (§1), plan-1:A-048 (§1), plan-1:A-049 (§1), plan-2:A-073 (§1), plan-3:A-037 (§1), plan-4:A-046 (§1).

### S1-25. El campo local_time (u64) pertenece al formato antiguo del protocolo; en el formato moderno no se envía
`documentacion` — historia del formato de handshake (monerodocs / fuente); monerod moderno no lo emite, no es observable con el nodo de referencia.
Filas: plan-1:A-050 (§1), plan-3:A-039 (§1, combinada: describe la respuesta de TIMED_SYNC con local_peerlist y local_time), plan-3:A-040 (§1), plan-3:A-134 (§3), plan-3:A-135 (§3).

### S1-26. El ping (1003) se pide con cuerpo vacío y se responde con status "OK" y peer_id (u64)
`dudosa` — la clave fija 1003 = ping y que la respuesta de monerod lleva status "OK" y su peer_id; el pedido vacío es trivialmente observable en capturas.
Filas: plan-1:A-052 (§1), plan-1:A-054 (§1), plan-2:A-074 (§1), plan-3:A-042 (§1), plan-3:A-043 (§1), plan-4:A-049 (§1).

### S1-27. REQUEST_SUPPORT_FLAGS (1007) se pide con cuerpo vacío y se responde con support_flags (u32)
`dudosa` — la clave fija 1007 = support flags y que monerod responde 1 a un pedido 1007.
Filas: plan-2:A-075 (§1), plan-3:A-047 (§1), plan-4:A-052 (§1).

### S1-28. El comando 2001 se llama NOTIFY_NEW_BLOCK (notificación): lleva b (block_complete_entry) y current_blockchain_height (u64), opcionalmente hop (u32); monerod no lo usa (anuncia con 2008)
`documentacion` — hueco conocido del README: monerod cortó sin registrar el nombre del comando 2001; la verificación pasa por la documentación (monerodocs lista NOTIFY_NEW_BLOCK = 2001). Nota: plan-3 (A-052) añade hop opcional, el resto no lo menciona.
Filas: plan-1:A-057 (§1), plan-1:A-058 (§1), plan-2:A-040 (§1), plan-2:A-076 (§1), plan-3:A-050 (§1), plan-3:A-051 (§1), plan-3:A-052 (§1), plan-4:A-053 (§1), plan-4:A-054 (§1).

### S1-29. El comando 2002 (NOTIFY_NEW_TRANSACTIONS) lleva txs (arreglo de string), un campo de relleno `_` (string) y dandelionpp_fluff (bool)
`dudosa` — la clave fija 2002 = NOTIFY_NEW_TRANSACTIONS con el campo txs; el relleno `_` y dandelionpp_fluff son extra (observables en capturas p2p). Nota: plan-3 (A-056) dice que dandelionpp_fluff es opcional; los demás lo afirman directo.
Filas: plan-1:A-061 (§1), plan-2:A-077 (§1), plan-3:A-055 (§1), plan-3:A-056 (§1), plan-3:A-057 (§1), plan-4:A-056 (§1).

### S1-30. 2003 (NOTIFY_REQUEST_GET_OBJECTS) = notification saliente con blocks (H*) + prune; 2004 (NOTIFY_RESPONSE_GET_OBJECTS) = blocks + missed_ids + current_blockchain_height
`dudosa` — la clave fija 2003/2004 y sus cuerpos (blocks string + prune; 2004 con blocks, missed_ids y current_blockchain_height).
Filas: plan-2:A-078 (§1), plan-2:A-079 (§1), plan-3:A-060 (§1), plan-3:A-066 (§1), plan-3:A-069 (§1), plan-4:A-060 (§1).

### S1-31. monerod omite los contenedores vacíos y los campos opcionales (en 2004 puede faltar el campo blocks si está vacío)
`monerod-p2p` — observable en capturas (2004 de bloques sin txs) y con regtest.
Filas: plan-3:A-067 (§1), plan-4:A-132 (§2), plan-4:A-133 (§2).

### S1-32. El comando 2006 (NOTIFY_REQUEST_CHAIN, notificación saliente) lleva block_ids (H*) como localizador y prune (bool, valor false); responde con 2007
`dudosa` — la clave fija 2006 = pedido de cadena y su cuerpo (block_ids string + prune bool).
Filas: plan-1:A-070 (§1), plan-2:A-080 (§1).

### S1-33. El 2007 lleva start_height, total_height, cumulative_difficulty (+top64), m_block_ids, m_block_weights y first_block (estos dos auxiliares: pueden llegar vacíos o ausentes)
`dudosa` — la clave fija el cuerpo de 2007 con esos campos y que m_block_weights trae un u64 LE por id.
Filas: plan-1:A-075 (§1), plan-2:A-081 (§1), plan-4:A-064 (§1).

### S1-34. El 2008 (NOTIFY_NEW_FLUFFY_BLOCK) lleva b (block_complete_entry, normalmente sin txs o con un subconjunto) y current_blockchain_height (u64)
`dudosa` — la clave fija 2008 = anuncio fluffy con b y current_blockchain_height = altura+1. El «subconjunto de txs» es verificable con capturas (monerod-p2p).
Filas: plan-1:A-078 (§1), plan-2:A-082 (§1), plan-3:A-085 (§1), plan-3:A-087 (§1), plan-4:A-066 (§1).

### S1-35. El 2009 (NOTIFY_REQUEST_FLUFFY_MISSING_TX) lleva block_hash (S de 32 bytes), current_blockchain_height (u64) y missing_tx_indices (U*); la respuesta normal es otro 2008
`documentacion` — la clave fija el número 2009, pero monerod no emite 2009 (el resto de los campos no es observable con el nodo de referencia; va por documentación/Cuprate).
Filas: plan-1:A-079 (§1), plan-1:A-080 (§1), plan-2:A-047 (§1), plan-3:A-089 (§1), plan-3:A-091 (§1), plan-4:A-068 (§1).

### S1-36. missing_tx_indices: índices cero-based sobre tx_hashes, en orden ascendente, codificados como u64 little-endian concatenados, sin incluir la coinbase
`documentacion` — continuación de S1-35 (monerod no emite 2009); CryptoNote/monerod docs.
Filas: plan-1:A-081 (§1), plan-1:A-160 (§5), plan-3:A-090 (§1, combinada: afirma la codificación u64 LE).

### S1-37. El comando 2010 (NOTIFY_GET_TXPOOL_COMPLEMENT) lleva hashes (H*)
`dudosa` — la clave fija 2010 = NOTIFY_GET_TXPOOL_COMPLEMENT; el campo hashes es extra (documentación).
Filas: plan-1:A-082 (§1), plan-3:A-093 (§1), plan-3:A-094 (§1), plan-4:A-070 (§1).

### S1-38. block_complete_entry: block (S con el blob completo del bloque, requerido), pruned (bool opcional, default false), block_weight (u64 opcional, default 0), txs (opcional, default vacío)
`monerod-p2p` — la estructura completa de block_complete_entry no está en la clave; observable en capturas p2p de 2004/2008 y con regtest.
Filas: plan-1:A-083 (§1), plan-1:A-084 (§1), plan-1:A-085 (§1), plan-1:A-086 (§1), plan-2:A-067 (§1), plan-3:A-095 (§1), plan-3:A-096 (§1), plan-4:A-087 (§1), plan-4:A-088 (§1), plan-4:A-091 (§1).

### S1-39. Con pruned=false, txs es un arreglo de strings con el blob completo de cada transacción no coinbase
`monerod-p2p` — igual que S1-38 (capturas de 2004/2008).
Filas: plan-1:A-087 (§1), plan-2:A-069 (§1), plan-4:A-089 (§1, combinada: afirma también el caso pruned=true, en S1-40).

### S1-40. Con pruned=true, txs es un arreglo de objetos {blob (S, parte base), prunable_hash (S de 32 bytes)}
`monerod-p2p` — igual que S1-38 (capturas; requeriría un nodo podado).
Filas: plan-1:A-088 (§1), plan-2:A-071 (§1), plan-3:A-097 (§1), plan-4:A-090 (§1).

### S1-41. En la serialización de los cuerpos, una lista omitida equivale a una lista vacía
`monerod-p2p` — observable en capturas (campos ausentes) y con regtest.
Filas: plan-3:A-098 (§1).

### S1-42. Un par puede enviar los pedidos administrativos 1003 y 1007 durante el handshake; el handshake no se invierte (el par no envía un 1001 como invitación)
`regtest` — sonda: enviar 1003/1007 durante el handshake en regtest.
Filas: plan-1:A-142 (§3), plan-1:A-143 (§3).

### S1-43. have_to_return_data: se escribe 01 en pedidos y 00 en respuestas/notificaciones (cubierto por la clave); al leer, 00 es falso y cualquier otro byte es verdadero; vale 00 en fragmentos y dummies
`regtest` — la clave fija los valores de escritura; la regla de lectura y los fragmentos/dummies se verifican con sonda (enviar un byte ≠ 0 y observar).
Filas: plan-1:A-011 (§1), plan-2:A-013 (§1), plan-4:A-009 (§1).

### S1-44. Los campos H* (listas de hashes) y U* (listas de u64) viajan como un único string epee con los elementos concatenados (hash de 32 bytes; u64 de 8 bytes LE), sin cuenta interna de elementos; la longitud de H* es múltiplo de 32 y la de U* múltiplo de 8
`dudosa` — la clave fija que las listas de hashes viajan como un único string y que los hashes son strings de 32 bytes; las listas U* y la validación de múltiplos son extra.
Filas: plan-1:A-039 (§1), plan-1:A-110 (§2), plan-1:A-111 (§2), plan-2:A-053 (§1), plan-2:A-128 (§2), plan-4:A-129 (§2), plan-4:A-130 (§2), plan-4:A-131 (§2).

### S1-45. Un cuerpo vacío se serializa como una sección raíz epee vacía de 10 bytes (01 11 01 01 01 01 02 01 01 00), no como cero bytes
`dudosa` — la clave fija la firma de 9 bytes y la estructura de sección raíz; los 10 bytes son derivables.
Filas: plan-1:A-040 (§1), plan-2:A-089 (§2), plan-4:A-075 (§4).

### S1-46. La respuesta de handshake puede incluir una lista antigua local_peerlist (strings de bytes)
`documentacion` — formato histórico del protocolo; no observable con el nodo de referencia.
Filas: plan-3:A-035 (§1).

### S1-47. Un return code negativo en una respuesta indica que el request falló
`documentacion` — spec de Levin / monerodocs (la clave fija 0 y 1, no los negativos).
Filas: plan-4:A-025 (§1).

### S1-48. adr: type 1 = IPv4 con m_ip (u32, cuyos cuatro bytes LE son los octetos en orden de red) y m_port (u16); type 2 = IPv6 con addr (string de 16 bytes) y m_port (u16)
`dudosa` — la clave describe la estructura de adr de las entradas de peerlist (tipo 12 con m_ip/m_port); los valores de type (1/2) son extra.
Filas: plan-1:A-140 (§3), plan-1:A-141 (§3), plan-2:A-064 (§1), plan-4:A-085 (§1), plan-4:A-086 (§1).

### S1-49. El protocolo Levin no incluye un identificador de petición ni un bit de sólo descarga
`documentacion` — verificar la ausencia de un campo es afirmación negativa sobre la spec de Levin (monerodocs); no hay sonda que la pruebe.
Filas: plan-2:A-030 (§1), plan-1:A-129 (§3).

### S1-50. Cuando un pedido de cadena incluye el génesis, la respuesta ofrece solo el génesis: total_height = 1, cumulative_difficulty = 1, m_block_ids contiene solo el id del génesis y la respuesta no trae cuerpos
`regtest` — sonda: enviar 2006 con solo el id del génesis y observar la respuesta.
Filas: plan-3:A-073 (§1), plan-3:A-074 (§1), plan-3:A-075 (§1).

### S1-51. Si un par no ofrece el génesis en respuesta a un pedido de cadena, se cierra la conexión por red incompatible
`regtest` — sonda: responder un 2006 sin el génesis y observar el corte.
Filas: plan-3:A-076 (§1).

## Sección 2 — Portable storage (epee)

### S2-01. Estructura de sección epee: firma de 9 bytes (01 11 01 01 01 01 02 01 01) + sección raíz (varint con la cantidad de entradas; por entrada: largo del nombre u8 (1–255), nombre ASCII sin NUL, marca de tipo u8, valor)
`dudosa` — la clave fija la firma de 9 bytes y la estructura de entrada; «ASCII sin NUL» es extra (documentación).
Filas: plan-1:A-093 (§2), plan-2:A-088 (§2), plan-3:A-104 (§2).

### S2-02. Marcas de tipo 1, 2, 3 y 4 = int64, int32, int16, int8 (complemento a dos, little-endian, 8/4/2/1 bytes)
`regtest` — hueco conocido del README: monerod no emitió los tipos 1–4 en ningún mensaje observado; verificar con sonda de aceptación (enviar mensajes con esas marcas y observar si monerod los acepta/rechaza).
Filas: plan-1:A-096 (§2), plan-2:A-092 (§2), plan-2:A-093 (§2), plan-2:A-094 (§2), plan-2:A-095 (§2), plan-3:A-110 (§2), plan-4:A-114 (§2), plan-4:A-115 (§2), plan-4:A-116 (§2), plan-4:A-117 (§2).

### S2-03. Marca de tipo 7 = uint16 (2 bytes little-endian); las marcas 5/6/8 (u64/u32/u8) ya están en la clave
`regtest` — hueco conocido del README (uint16, tipo 7 nunca emitido por monerod); sonda de aceptación. Las filas bundlean 5/6/8 (cubiertos) con 7 (hueco), por eso quedaron `sin_clave`.
Filas: plan-1:A-097 (§2), plan-3:A-111 (§2), plan-4:A-120 (§2).

### S2-04. Marca de tipo 9 = double, 8 bytes IEEE-754 binary64 little-endian
`regtest` — hueco conocido del README (double, tipo 9 nunca emitido); sonda de aceptación.
Filas: plan-1:A-098 (§2), plan-2:A-100 (§2), plan-3:A-112 (§2), plan-4:A-122 (§2).

### S2-05. Marca de tipo 10 = string: varint de largo + exactamente n bytes, sin terminador y sin requisito UTF-8; los hashes y las listas HV usan la marca 0x0a (string), no un arreglo
`dudosa` — la clave fija tipo 10 = string (varint de largo + bytes, sin terminador; blobs y hashes viajan como string). «Sin requisito UTF-8» es extra.
Filas: plan-1:A-099 (§2), plan-3:A-118 (§2).

### S2-06. Marca de tipo 11 = bool: se escribe como 00 o 01; al leer, todo valor distinto de 0 es verdadero
`dudosa` — la clave fija tipo 11 = bool (1 byte); la regla de lectura es extra (regtest).
Filas: plan-1:A-100 (§2), plan-2:A-102 (§2).

### S2-07. Marca de tipo 13 (0x0d) = ARRAY (arreglo anidado)
`regtest` — **discrepancia** de caracterización: plan-2 dice «usado sólo dentro de arrays de arrays»; plan-3 dice «reservada para array como elemento»; plan-4 dice «no se usa; al decodificarlo se toma el mensaje como inválido» y «los arreglos anidados no existen». Hueco conocido del README (tipo 13 nunca emitido); sonda de aceptación/rechazo.
Filas: plan-1:A-102 (§2), plan-2:A-104 (§2), plan-3:A-116 (§2), plan-4:A-126 (§2), plan-4:A-128 (§2).

### S2-08. Los blobs de bloques y transacciones dentro de las cadenas epee usan un formato binario, no epee
`documentacion` — CryptoNote/spec de serialización.
Filas: plan-1:A-112 (§2).

### S2-09. Si las firmas o la versión del cuerpo no coinciden, el mensaje es inválido y la conexión se cierra
`regtest` — sonda: enviar cuerpos con versión de portable storage inválida. (La clave fija el corte ante bytes que no empiezan con la firma Levin.)
Filas: plan-2:A-090 (§2).

### S2-10. El varint de portable storage se escribe siempre con el tamaño mínimo
`monerod-p2p` — observable en las capturas p2p (monerod escribe codificación mínima).
Filas: plan-2:A-113 (§2), plan-4:A-106 (§2).

### S2-11. Límites de lectura del varint: como máximo 10 bytes y valor menor que 2^64; en un u64 el décimo byte es 00 o 01; un V_b de un byte representa valores de a lo sumo 255
`regtest` — sonda: enviar varints de 11 bytes o con valores ≥ 2^64 y observar.
Filas: plan-2:A-120 (§2), plan-3:A-122 (§2), plan-4:A-145 (§2), plan-1:A-163 (§6), plan-1:A-164 (§6).

### S2-12. La codificación no canónica del varint (p. ej. la secuencia 80 00) es un error al leer; una codificación de 11 bytes también es error
`regtest` — misma sonda que S2-11.
Filas: plan-2:A-121 (§2), plan-2:A-349 (§11), plan-2:A-350 (§11), plan-4:A-341 (§11).

### S2-13. monerod lee las entradas de una sección por nombre (el orden de las entradas no importa)
`dudosa` — la clave fija que monerod escribe en orden alfabético pero acepta claves en otro orden, y que el orden de los campos del payload no importa.
Filas: plan-2:A-129 (§2).

### S2-14. La profundidad máxima de anidamiento aceptada al leer una sección es 100
`regtest` — sonda: enviar secciones anidadas a profundidad creciente y observar el rechazo.
Filas: plan-2:A-131 (§2).

### S2-15. Una cantidad de elementos mayor que los bytes restantes es un error de parseo
`regtest` — sonda: enviar un varint de cantidad grande con cuerpo corto.
Filas: plan-2:A-132 (§2).

### S2-16. Vectores binarios: los normales empiezan con V(cantidad); los de tamaño derivado del contexto no llevan ese prefijo
`documentacion` — spec de serialización (vecK etc.).
Filas: plan-3:A-123 (§2).

### S2-17. Ejemplos concretos de codificación epee: {a: uint32 5} → 01 11 01 01 01 01 02 01 01 04 01 61 06 05 00 00 00; {a:[true,false,true]} → 01 11 01 01 01 01 02 01 01 04 01 61 8b 0c 01 00 01; arreglo de strings {"a","bc"} tras la marca 0x8a → 08 04 61 08 62 63; arreglo vacío de objetos → 0x8C 00; el objeto de ejemplo de la documentación de portable storage («short_quote») empieza con esos bytes
`regtest` — sonda: enviar esas codificaciones y comparar con lo que acepta/eco monerod; verificables también por computation contra la spec.
Filas: plan-2:A-133 (§2), plan-2:A-150 (§4), plan-2:A-352 (§11), plan-1:A-334 (§11), plan-1:A-335 (§11), plan-4:A-134 (§2, combinada: describe también la estructura de sección, en S2-01).

## Sección 3 — Handshake y datos de nodo

### S3-01. El network_id de mainnet es una cadena (S) de 16 bytes con valor 12 30 f1 71 61 04 41 61 17 31 00 82 16 a1 a1 10; un par de otra red se rechaza (la validación compara los 16 bytes)
`dudosa` — la clave fija el network_id de mainnet (mismos bytes), que es string de 16 bytes y que otro network_id hace cortar.
Filas: plan-1:A-113 (§3), plan-1:A-130 (§3), plan-2:A-144 (§3), plan-4:A-148 (§3).

### S3-02. En node_data, rpc_port es u16 y rpc_credits_per_hash es u32 (peer_id u64 y support_flags u32 ya están en la clave)
`regtest` — la clave no fija los tipos de rpc_port/rpc_credits_per_hash; monerod los omite cuando valen 0 (clave), así que la verificación requiere una sonda que los envíe.
Filas: plan-1:A-117 (§3), plan-1:A-118 (§3), plan-2:A-057 (§1, combinada: bundlean peer_id u64, cubierto), plan-3:A-130 (§3), plan-3:A-131 (§3), plan-4:A-078 (§1), plan-4:A-079 (§1, combinada: bundlean support_flags u32, cubierto), plan-4:A-135 (§2, combinada: serializa node_data completo; la mayor parte está cubierta por la clave).

### S3-03. El bit de support_flags con valor 1 indica soporte de los comandos fluffy (2008/2009)
`dudosa` — la clave fija que monerod anuncia support_flags 1 (fluffy blocks).
Filas: plan-1:A-120 (§3).

### S3-04. CORE_SYNC_DATA / payload_data: current_height (u64), cumulative_difficulty y cumulative_difficulty_top64 (u64), top_id (string de 32 bytes), top_version (u8), pruning_seed (u32)
`dudosa` — la clave fija todos menos el tipo de pruning_seed (u32), que es extra.
Filas: plan-1:A-128 (§3), plan-2:A-061 (§1), plan-2:A-062 (§1), plan-3:A-143 (§3), plan-4:A-082 (§1), plan-4:A-136 (§2).

### S3-05. En la respuesta de handshake pueden faltar rpc_port, rpc_credits_per_hash, support_flags y pruning_seed, y la palabra alta de la dificultad puede valer cero
`dudosa` — la clave fija que monerod omite rpc_port/rpc_credits_per_hash/pruning_seed cuando valen 0 y que esos campos son opcionales.
Filas: plan-1:A-132 (§3).

### S3-06. El my_port declarado por un par está dentro del rango 0–65535
`documentacion` — rango natural de un u16; trivial, va por documentación.
Filas: plan-1:A-131 (§3).

### S3-07. monerod valida top_version contra la versión ideal de hard fork para current_height−1 y corta la conexión si difiere
`regtest` — la clave fija el caso particular (top_version 0 con versión de punta 16 corta de inmediato), pero no la regla general; sonda en regtest con distintas top_version.
Filas: plan-1:A-134 (§3), plan-2:A-141 (§3), plan-2:A-142 (§3, añade «≥ 6 → error y corte»), plan-2:A-161 (§4), plan-4:A-153 (§3), plan-4:A-154 (§3), plan-4:A-171 (§4).

### S3-08. La versión de hard fork máxima esperable es 16 (desde la altura 2 689 608); no hay hard fork posterior activado ni programado en el rango de alturas de trabajo
`documentacion` — la clave fija que la versión vigente es 16/16; «no hay fork posterior» es una afirmación sobre el futuro (monerodocs lista los forks planificados).
Filas: plan-1:A-135 (§3), plan-2:A-277 (§9), plan-4:A-155 (§3).

### S3-09. Un par puede omitir top_version cuando current_height−1 es menor que 1 009 827
`regtest` — sonda: handshake sin top_version a baja altura (regtest está por debajo de 1 009 827).
Filas: plan-1:A-136 (§3).

### S3-10. La lista local_peerlist_new de la respuesta de handshake tiene como máximo 250 elementos
`documentacion` — límite del protocolo/fuente; no observable con las sondas actuales (harían falta 250 pares).
Filas: plan-1:A-137 (§3).

### S3-11. Entrada de local_peerlist_new / peerlist_entry: adr (objeto), id (u64), last_seen (i64, opcional), pruning_seed (u32), rpc_port (u16), rpc_credits_per_hash (u32)
`dudosa` — la clave fija adr, id (tipo 5) y rpc_port (tipo 7) de las entradas; last_seen/pruning_seed/rpc_credits son extra.
Filas: plan-1:A-138 (§3), plan-2:A-065 (§1), plan-2:A-066 (§1), plan-3:A-144 (§3), plan-4:A-084 (§1).

### S3-12. Un par que sincroniza desde un nodo pasa a estado «synchronizing» y lo expulsa si no recibe bloques a tiempo
`regtest` — sonda de comportamiento de sincronización.
Filas: plan-2:A-148 (§3).

### S3-13. CRYPTONOTE_MAX_BLOCK_NUMBER es 500 000 000; un current_height mayor es inválido
`documentacion` — constante de la fuente de monerod.
Filas: plan-2:A-145 (§3).

### S3-14. El tramo que el nodo soporta es el tramo RandomX de mainnet (no CryptoNight), con altura inicial al menos 1 978 433
`documentacion` — misma tabla de hard forks que S7-01.
Filas: plan-3:A-125 (§3).

### S3-15. En el formato moderno, support_flags se envía con valor 0 u omitido
`documentacion` — historia del formato; nota: contrasta con la clave (monerod anuncia 1), pero la afirmación es sobre el formato general, no sobre monerod.
Filas: plan-3:A-133 (§3).

### S3-16. Ejemplo de encabezado/cuerpo: el encabezado Levin de la petición de handshake son los bytes 01 21 01 01 01 01 01 01, m_cb, 01, E9 03 00 00, 00 00 00 00, 01 00 00 00, 01 00 00 00; la sección raíz del cuerpo del handshake tiene 2 entradas y varint_epee(2) es 08
`regtest` — ejemplo derivable del formato; verificable comparando con el handshake real de monerod (capturas).
Filas: plan-2:A-136 (§3), plan-2:A-137 (§3).

## Sección 4 — Comportamiento de conexión, timeouts y cortes

### S4-01. Se envía un timed sync (1002) cada 60 segundos desde que se completa el handshake
`dudosa` — la clave fija el timed sync cada 60 s y que el primero llega dentro de los 60 s posteriores al handshake.
Filas: plan-1:A-144 (§4).

### S4-02. Un 1002 recibido de un par remoto se contesta con payload_data propio y peerlist vacía
`dudosa` — la clave fija que monerod responde al timed sync del par con un 1002 de respuesta con payload_data.
Filas: plan-1:A-145 (§4).

### S4-03. monerod cierra una conexión entrante que no envía nada en 10 s (NEW_CONNECTION_TIMEOUT_REMOTE = 10 000 ms)
`regtest` — sonda temporal; el README advierte que los tiempos son de una sola corrida en la Mac.
Filas: plan-2:A-134 (§3).

### S4-04. Timeout del handshake de monerod
`regtest` — **discrepancia**: plan-2 (A-135) dice 5000 ms; plan-2 (A-158) dice 10 s. La clave no fija el valor. Sonda temporal en regtest.
Filas: plan-2:A-135 (§3), plan-2:A-158 (§4).

### S4-05. monerod cierra una conexión inactiva más de 5 min (DEFAULT_TIMEOUT_MS_REMOTE = 300 000 ms)
`regtest` — sonda temporal (README: tiempos de una sola corrida).
Filas: plan-2:A-164 (§4), plan-4:A-161 (§4).

### S4-06. monerod expulsa a un par del que está sincronizando si no responde en 20 s (NON_RESPONSIVE_PEER_KICK_TIME)
`regtest` — sonda temporal.
Filas: plan-2:A-155 (§4), plan-2:A-156 (§4).

### S4-07. monerod expulsa a un par inactivo 240 s (IDLE_PEER_KICK_TIME)
`regtest` — sonda temporal (README: tiempos de una sola corrida).
Filas: plan-2:A-157 (§4).

### S4-08. El timeout de un invoke en monerod es P2P_DEFAULT_INVOKE_TIMEOUT = 120 000 ms; monerod corta si no responde sus pedidos 1002/1007
`regtest` — la clave fija el corte 120 s después de enviar un timed sync sin respuesta; el constante general se verifica con sonda temporal.
Filas: plan-2:A-154 (§4), plan-4:A-172 (§4).

### S4-09. monerod corta la conexión si el cuerpo epee está mal formado o el encabezado Levin es inválido
`dudosa` — la clave fija el corte ante bytes que no empiezan con la firma Levin y la respuesta −1 ante un cuerpo que no es portable storage.
Filas: plan-2:A-162 (§4).

### S4-10. monerod corta la conexión a un par que anuncia más cadena de la que sirve y no responde
`regtest` — sonda: announced chain inconsistente.
Filas: plan-2:A-167 (§4).

### S4-11. Enviar bloques o transacciones inválidos hace que el par corte la conexión
`regtest` — la clave fija un caso (segundo bloque fluffy con PoW insuficiente → corte y ban de IP por 24 h); el resto por sonda.
Filas: plan-2:A-168 (§4), plan-4:A-175 (§4).

### S4-12. monerod permite como máximo 1 conexión por IP (max-connections-per-ip = 1)
`regtest` — sonda: dos conexiones desde la misma IP.
Filas: plan-4:A-178 (§4).

### S4-13. monerod usa el ping (1003) para verificar los puertos anunciados por el par
`regtest` — hueco conocido del README (qué hace monerod con un par que no responde un ping; con --add-exclusive-node no se conectó de vuelta en regtest).
Filas: plan-2:A-151 (§4).

### S4-14. Sólo los pares viejos envían REQUEST_SUPPORT_FLAGS (1007), una sola vez; puede llegar antes de la respuesta 1001
`monerod-p2p` — observable en capturas p2p de las corridas M5.
Filas: plan-2:A-152 (§4), plan-4:A-158 (§4).

### S4-15. Los pares anuncian bloques nuevos aproximadamente cada 120 s (con 2008 o 2001 por cada bloque nuevo)
`documentacion` — tiempo de bloque de mainnet ~120 s (documentado); verificable longitudinalmente con el nodo de referencia.
Filas: plan-2:A-153 (§4), plan-4:A-159 (§4).

### S4-16. Un par remoto puede cortar la conexión por handshake mal formado o duplicado, pedidos fuera de secuencia, límites de conexiones, política de IP, lista sin génesis o datos inválidos, política de slots o ban propio (además de timeout o red)
`no-verificable` — describe el comportamiento de un par remoto ajeno a monerod, no un dato del protocolo de monerod verificable con las sondas.
Filas: plan-1:A-148 (§4), plan-3:A-148 (§4), plan-3:A-151 (§4), plan-3:A-152 (§4), plan-3:A-153 (§4), plan-3:A-154 (§4).

### S4-17. Si un par anuncia my_port 0, el receptor no intenta conectarse de vuelta ni hacerle ping
`regtest` — la clave fija el lado de monerod (no manda ping ni 1007 a un par saliente con my_port 0 en 300 s); el comportamiento general del receptor se verifica con regtest.
Filas: plan-4:A-150 (§3).

## Sección 5 — Cadena, pedidos de objetos y propagación

### S5-01. RandomX empieza a regir en la altura 1 978 433; por debajo no aplica
`documentacion` — ver S7-03 (tabla de hard forks).
Filas: plan-1:A-149 (§5).

### S5-02. En un 2007, start_height + N no debe exceder total_height, siendo N la cantidad de ids
`regtest` — sonda: enviar 2007 con rangos inválidos y observar.
Filas: plan-1:A-156 (§5).

### S5-03. El current_blockchain_height de un 2004 no es la altura de los objetos devueltos (es la punta + 1)
`dudosa` — la clave fija que en 2004 current_blockchain_height = punta + 1.
Filas: plan-1:A-159 (§5).

### S5-04. La lista de ids de un NOTIFY_REQUEST_CHAIN se calcula igual que get_short_chain_history de monerod
`dudosa` — la clave fija la lista que arma monerod (11 bloques más recientes + saltos que se duplican); la equivalencia con get_short_chain_history es la misma regla.
Filas: plan-2:A-172 (§5).

### S5-05. monerod pide los bloques de a 20 ids por request
`monerod-p2p` — observable en capturas p2p (pedidos 2003 de monerod).
Filas: plan-2:A-184 (§5), plan-4:A-184 (§5).

### S5-06. Las entradas de un RESPONSE_GET_OBJECTS (2004) vienen en orden de altura
`regtest` — nota: la clave dice «en el orden pedido»; las caracterizaciones difieren, verificar con sonda/capturas.
Filas: plan-2:A-185 (§5).

### S5-07. Los pares que no soportan fluffy anuncian los bloques nuevos con 2001 (NEW_BLOCK)
`documentacion` — monerod usa 2008 (clave); el comportamiento de otros pares va por documentación.
Filas: plan-2:A-187 (§5).

### S5-08. Un anuncio de bloque fluffy trae normalmente el array txs vacío / monerod manda bloques fluffy sin las transacciones que supone que ya tenemos en el pool
`monerod-p2p` — observable en capturas p2p de las corridas M5.
Filas: plan-2:A-188 (§5), plan-4:A-183 (§5).

### S5-09. La respuesta 2004 a un REQUEST_GET_OBJECTS trae todas las transacciones del bloque
`regtest` — sonda con prune=false.
Filas: plan-2:A-189 (§5).

### S5-10. El orden de las transacciones dentro de un cuerpo de bloque es el del bloque
`monerod-rpc` — comparar las tx de 2004/2008 con el orden de tx_hashes de get_block del nodo de referencia.
Filas: plan-3:A-158 (§5).

## Sección 6 — Keccak, Merkle y hashes

### S6-01. El hash usado por Monero es Keccak-256 original (relleno 0x01), no SHA3-256 (relleno 0x06)
`dudosa` — la clave fija «Keccak-256 original (relleno 0x01), no SHA3-256».
Filas: plan-4:A-186 (§6).

### S6-02. Keccak-f[1600]: 24 rondas; estado de 25 lanes u64 little-endian indexadas como x+5*y; estado inicial en cero
`documentacion` — FIPS 202.
Filas: plan-1:A-180 (§6), plan-2:A-190 (§6), plan-3:A-165 (§6, combinada: bundlean estado, rate y capacidad), plan-4:A-187 (§6, combinada: bundlean estado y rate).

### S6-03. Keccak-256: tasa (rate) de 136 bytes (1088 bits), capacidad de 64 bytes (512 bits), salida de 32 bytes
`documentacion` — FIPS 202.
Filas: plan-1:A-181 (§6), plan-2:A-191 (§6), plan-4:A-188 (§6, combinada: bundlean capacidad, salida y rondas).

### S6-04. Relleno (padding) de Keccak-256: agrega 136−(m mod 136) bytes; 0x01 en el primero, 0x80 en el último, 0x81 cuando coinciden (mensaje de 135 bytes → relleno que termina en 0x81)
`documentacion` — FIPS 202; la clave fija sólo que el relleno empieza con 0x01.
Filas: plan-1:A-182 (§6), plan-2:A-192 (§6), plan-2:A-193 (§6), plan-3:A-166 (§6), plan-4:A-189 (§6), plan-2:A-348 (§11), plan-3:A-262 (§11), plan-4:A-330 (§11).

### S6-05. Absorción: cada bloque de 136 bytes se interpreta como 17 lanes u64 little-endian y se XORea en las lanes A[0..16] del estado; luego se aplica la permutación
`documentacion` — FIPS 202.
Filas: plan-1:A-183 (§6), plan-2:A-194 (§6), plan-2:A-195 (§6), plan-3:A-167 (§6), plan-4:A-190 (§6, combinada: bundlean el borde 0x81, en S6-04).

### S6-06. La salida de Keccak-256 son los primeros 32 bytes del estado final (lanes 0–3) en little-endian
`documentacion` — FIPS 202.
Filas: plan-1:A-184 (§6), plan-2:A-196 (§6), plan-3:A-168 (§6), plan-4:A-191 (§6).

### S6-07. Pasos de la ronda de Keccak-f: θ, ρ+π, χ, ι (índices módulo 5; rotaciones y complemento sobre 64 bits). θ: C[x] = XOR de A[x,y] sobre y; A[x,y] ← A[x,y] xor C[x−1] xor ROT(C[x+1],1). ρ/π: B[y,(2x+3y) mod 5] = ROT(A[x,y], r[x,y]). χ: A[x,y] = B[x,y] xor ((not B[x+1,y]) and B[x+2,y]), bit a bit sobre u64. ι: la constante de ronda RC se XORea en A[0,0]
`documentacion` — FIPS 202.
Filas: plan-1:A-185 (§6), plan-1:A-186 (§6), plan-1:A-187 (§6), plan-1:A-190 (§6), plan-1:A-191 (§6), plan-2:A-197 (§6), plan-2:A-198 (§6), plan-3:A-169 (§6), plan-3:A-170 (§6), plan-3:A-171 (§6), plan-3:A-172 (§6), plan-3:A-173 (§6), plan-3:A-174 (§6), plan-4:A-192 (§6), plan-4:A-195 (§6), plan-4:A-196 (§6).

### S6-08. Tabla de offsets de rotación r de Keccak-f: filas (0,1,62,28,27), (36,44,6,55,20), (3,10,43,25,39), (41,45,15,21,8), (18,2,61,56,14) (equivalente a R[x][y] de FIPS 202 reducida mod 64)
`documentacion` — FIPS 202 (tabla de rotaciones). Los planes coinciden (plan-4 da la tabla transpuesta, equivalente).
Filas: plan-1:A-188 (§6), plan-1:A-189 (§6), plan-2:A-199 (§6), plan-2:A-200 (§6), plan-3:A-175 (§6), plan-4:A-193 (§6), plan-4:A-194 (§6).

### S6-09. Constantes de ronda RC de Keccak: 24 valores hex u64 que comienzan con 0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, … (los 24 valores listados en los planes coinciden entre sí)
`documentacion` — FIPS 202.
Filas: plan-1:A-192 (§6), plan-1:A-193 (§6), plan-1:A-194 (§6), plan-1:A-195 (§6), plan-1:A-196 (§6), plan-1:A-197 (§6), plan-1:A-198 (§6), plan-2:A-201 (§6), plan-3:A-176 (§6), plan-4:A-197 (§6).

### S6-10. Vectores de prueba de Keccak-256: cadena vacía → c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; "abc" → 4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45; byte 0x00 → bc36789e7a1e281436464229828f817d6612f7b477d66591ff96a9e064bcc98a
`documentacion` — vectores de prueba de FIPS 202; verificables por computation.
Filas: plan-1:A-341 (§11), plan-1:A-342 (§11), plan-2:A-202 (§6), plan-2:A-203 (§6), plan-3:A-260 (§11), plan-3:A-261 (§11), plan-4:A-198 (§6), plan-4:A-199 (§6), plan-4:A-200 (§6).

### S6-11. Los ids y hashes se transmiten y se muestran en su orden de bytes original (hex), sin invertirlos
`monerod-rpc` — comparar los hashes del RPC del nodo de referencia con las capturas p2p.
Filas: plan-2:A-006 (§1), plan-3:A-163 (§6).

### S6-12. El parseo de un bloque debe consumir el blob completo; si sobran bytes, el blob es inválido (blob_invalido)
`regtest` — sonda de submit_block con bytes extra.
Filas: plan-2:A-213 (§6), plan-4:A-209 (§6), plan-4:A-267 (§9, combinada: bundlean también n ≥ 0x10000000, en S6-13).

### S6-13. La cantidad de hojas del árbol (n = 1 + tx_count) debe ser menor que 0x10000000; si no, el blob es inválido
`documentacion` — límite de la fuente de monerod; no construible con sondas.
Filas: plan-1:A-256 (§9), plan-4:A-225 (§6).

### S6-14. El hashing blob de un bloque actual mide 76 bytes; su encabezado ocupa 43 bytes y n < 128 en el varint de longitud
`monerod-rpc` — medible con get_block_template (blockhashing_blob) del nodo de referencia. La estructura (encabezado ‖ raíz ‖ varint(cantidad+1)) ya está en la clave.
Filas: plan-4:A-227 (§6, combinada: bundlean n = 1+tx_count y los 76 bytes), plan-4:A-228 (§6).

### S6-15. Árbol de Merkle — hojas: el id de la coinbase (miner_tx) seguido de los ids de las tx ordinarias en orden; la cantidad es n = 1 + tx_count
`documentacion` — CryptoNote/CNS003.
Filas: plan-1:A-170 (§6), plan-2:A-218 (§6), plan-3:A-177 (§6).

### S6-16. Raíz del árbol de Merkle con n=1 (la hoja misma; en el génesis, el hash de versión 1 de la coinbase) y con n=2: K(hoja0 ‖ hoja1)
`documentacion` — la clave fija n=1 y n=3; n=2 va por CryptoNote.
Filas: plan-1:A-171 (§6), plan-2:A-220 (§6), plan-3:A-178 (§6), plan-4:A-345 (§11).

### S6-17. Construcción del árbol de Merkle con n≥3: se toma la mayor potencia de 2 relacionada con n, a = 2p−n hojas se copian sin tocar y las restantes se comprimen por pares consecutivos con K(izquierda‖derecha) hasta una sola raíz; no se duplica la última hoja (fórmula de CNS003 §5.1)
`documentacion` + `monerod-rpc` — **discrepancia**: plan-1 (A-172) dice «p es la mayor potencia de 2 estrictamente menor que n»; plan-4 (A-224, A-362) dice «m = mayor potencia de 2 menor o igual que n». Difieren cuando n es potencia de 2. Verificación: CNS003 §5.1 y bloques reales con 4+ hojas (hueco conocido del README: verificado sólo con 1 y 3 hojas; se cierra con el sonda `bloques` de mainnet.py).
Filas: plan-1:A-172 (§6), plan-1:A-173 (§6), plan-1:A-174 (§6), plan-2:A-221 (§6), plan-2:A-222 (§6), plan-2:A-223 (§6), plan-2:A-224 (§6), plan-3:A-182 (§6), plan-4:A-224 (§6), plan-4:A-362 (§11).

## Sección 7 — RandomX y prueba de trabajo

### S7-01. Tabla de alturas de hard fork de mainnet: versión 1 desde 0; 2 desde 1 009 827; 3 desde 1 141 317; 4 desde 1 220 516; 5 desde 1 288 616; 6 desde 1 400 000; 7 desde 1 546 000; 8 desde 1 685 555; 9 desde 1 686 275; 10 desde 1 788 000; 11 desde 1 788 720; 12 desde 1 978 433; 13 desde 2 210 000; 14 desde 2 210 720; 15 desde 2 688 888; 16 desde 2 689 608. La versión vigente se determina con esa tabla según la altura
`documentacion` — monerodocs lista las alturas de hard fork; confirmable con el nodo de referencia (get_block a esas alturas). Los tres planes que dan la tabla coinciden en todos los valores.
Filas: plan-1:A-199 (§7), plan-1:A-200 (§7), plan-1:A-201 (§7), plan-1:A-202 (§7), plan-1:A-203 (§7), plan-1:A-204 (§7), plan-1:A-205 (§7), plan-1:A-206 (§7), plan-1:A-207 (§7), plan-1:A-208 (§7), plan-1:A-209 (§7), plan-1:A-210 (§7), plan-1:A-211 (§7), plan-1:A-212 (§7), plan-1:A-213 (§7), plan-1:A-214 (§7), plan-1:A-215 (§7), plan-2:A-268 (§9), plan-2:A-269 (§9), plan-2:A-270 (§9), plan-2:A-271 (§9), plan-2:A-272 (§9), plan-2:A-273 (§9), plan-2:A-274 (§9), plan-2:A-275 (§9), plan-2:A-276 (§9), plan-3:A-212 (§9), plan-3:A-213 (§9), plan-3:A-214 (§9), plan-3:A-215 (§9), plan-3:A-216 (§9), plan-4:A-152 (§3).

### S7-02. Algoritmo de prueba de trabajo por versión: versiones 1–6 usan CryptoNight v0; la 7, CryptoNight v1; las 8 y 9, CryptoNight v2; las 10 y 11, CryptoNight-R; las 12–16, RandomX (bloques con major_version < 12 usan CryptoNight)
`documentacion` — historia de los algoritmos de PoW de Monero (monerodocs/fuente).
Filas: plan-1:A-216 (§7), plan-1:A-217 (§7), plan-1:A-218 (§7), plan-1:A-219 (§7), plan-1:A-220 (§7), plan-2:A-232 (§7).

### S7-03. RandomX rige para bloques con major_version ≥ 12 desde la altura 1 978 433 (mainnet); el tramo soportado es el tramo RandomX (no CryptoNight)
`documentacion` — misma tabla de hard forks (S7-01).
Filas: plan-2:A-230 (§7), plan-2:A-231 (§7), plan-4:A-236 (§7).

### S7-04. La entrada de RandomX es el hashing_blob sin prefijo de longitud (típicamente 76 bytes); se compone de 39–43 bytes de encabezado, 32 de raíz y 1–3 de varint; se llama con (clave, M) sin anexar la altura
`dudosa` — la clave fija que la entrada es el hashing blob sin el prefijo de largo; la composición y el tamaño típico son extra.
Filas: plan-2:A-233 (§7), plan-2:A-234 (§7), plan-3:A-192 (§7).

### S7-05. La clave de RandomX son los 32 bytes del id del bloque a la altura de la semilla (misma rama que el bloque validado); se usa sin invertir sus bytes ni hashearlos; el bloque semilla se toma de la misma rama
`dudosa` — la clave fija que la clave es el id del bloque de la altura semilla (no su hash de prueba de trabajo) y la fórmula de la altura semilla.
Filas: plan-1:A-227 (§7), plan-1:A-228 (§7), plan-2:A-236 (§7), plan-4:A-242 (§7).

### S7-06. RandomX devuelve un resultado P de exactamente 32 bytes
`documentacion` — spec de RandomX.
Filas: plan-1:A-229 (§7), plan-2:A-244 (§7), plan-3:A-193 (§7).

### S7-07. La prueba de trabajo se acepta si y sólo si P_LE × D ≤ 2^256 − 1 (equivalente al check_hash de monerod), con 1 ≤ D < 2^128; si D = 0 el bloque es inválido; D se calcula para la altura del bloque en la rama del padre
`regtest` — la clave fija la lectura little-endian de 256 bits y la comparación; los bordes (D=0, D≥2^128) se verifican con la sonda de submit_block (dificultad fija 1 permite nonces que cumplan justo en el borde).
Filas: plan-1:A-231 (§7), plan-2:A-246 (§7), plan-2:A-247 (§7), plan-4:A-247 (§7), plan-4:A-248 (§7), plan-4:A-282 (§9).

### S7-08. RandomX se usa en modo ligero: caché de 256 MiB y sin el dataset de 2 GiB del modo completo; validar un bloque cuesta un hash RandomX en modo ligero
`documentacion` — spec de RandomX (modos de ejecución).
Filas: plan-4:A-239 (§7), plan-4:A-181 (§5).

## Sección 8 — Dificultad

### S8-01. La muestra de dificultad son los pares (timestamp, CD) de las alturas max(1, h−735) a h−1, en orden creciente de altura (retraso de 15: se leen 735 y no se usan los 15 más recientes); los timestamps se ordenan y las CD se usan en orden de cadena
`dudosa` — la clave fija el retraso de 15 bloques (735 leídos), la ventana de 720 y que los timestamps se ordenan antes de recortar.
Filas: plan-1:A-232 (§8), plan-1:A-233 (§8), plan-3:A-198 (§8), plan-4:A-255 (§8).

### S8-02. La dificultad acumulada del génesis es CD(0) = 1
`monerod-rpc` — consultable en el nodo de referencia (cumulative_difference del génesis).
Filas: plan-1:A-234 (§8).

### S8-03. De la muestra se toman las primeras min(720, longitud) filas; con historia completa se usan las alturas h−735 a h−16 (no las 720 más nuevas); recorte de 60 timestamps de cada extremo de la ventana ordenada (quedan 600)
`dudosa` — la clave fija la ventana de 720, el recorte de 60 de cada extremo y el retraso de 15.
Filas: plan-1:A-238 (§8), plan-3:A-195 (§8), plan-3:A-200 (§8).

### S8-04. span = max(1, t[hi−1] − t[lo]) y work = C[hi−1] − C[lo]; D = ⌈work × 120 / span⌉ (si time_span ≤ 0 se usa 1; dw debe ser > 0; permutar los timestamps dentro de la ventana no cambia el resultado, y con todos iguales span vale 1)
`regtest` — la clave fija la fórmula general; el clamp mínimo 1 del span es el hueco conocido del README («dificultad con lapso de tiempo 0: no se dio en la cadena minada»); se cierra con sondas de dificultad con timestamps iguales.
Filas: plan-1:A-243 (§8), plan-3:A-204 (§8), plan-3:A-205 (§8), plan-2:A-261 (§8), plan-4:A-262 (§8), plan-2:A-368 (§11).

### S8-05. El target de dificultad por bloque es de 120 segundos (desde la versión 2 en adelante)
`dudosa` — la clave fija el target de 120 s.
Filas: plan-1:A-245 (§8), plan-4:A-249 (§8).

### S8-06. La versión 1 del protocolo usaba un target de 60 segundos por bloque
`documentacion` — histórico (la clave fija el target vigente de 120 s).
Filas: plan-1:A-244 (§8), plan-3:A-197 (§8), plan-4:A-250 (§8).

### S8-07. CD(h) = CD(h−1) + D; debe ser menor que 2^128; si la dificultad calculada es ≥ 2^128 (o el trabajo total ≤ 0), monerod devuelve 0 por desborde y el bloque es inválido
`regtest` — la clave fija CD(h) = CD(h−1) + D; el límite de 2^128 y el desborde a 0 son extra (sonda de dificultad con valores extremos).
Filas: plan-1:A-247 (§8), plan-3:A-207 (§8), plan-2:A-264 (§8), plan-4:A-264 (§8), plan-4:A-266 (§8).

### S8-08. Con n ≤ 600, cut_begin es 0 y cut_end es n; con n ≤ 1 la dificultad es 1
`dudosa` — la clave fija que con 0 o 1 bloques en la ventana la dificultad es 1.
Filas: plan-2:A-265 (§8).

### S8-09. La dificultad se calcula con el algoritmo next_difficulty de monerod, para versiones ≥ 2
`documentacion` — fuente de monerod.
Filas: plan-2:A-248 (§8).

## Sección 9 — Validación de bloque

### S9-01. La altura de un bloque es la altura de su padre más 1
`monerod-rpc` — trivialmente verificable con el RPC del nodo de referencia.
Filas: plan-1:A-250 (§9).

### S9-02. Regla del timestamp: el timestamp de un bloque debe ser mayor o igual que la mediana de los timestamps de los últimos 60 bloques de la rama (menor → timestamp_antiguo; igual a la mediana se acepta); los límites son inclusivos
`dudosa` — la clave fija que se rechaza un bloque con timestamp menor que la mediana de los últimos 60 y que igual se acepta.
Filas: plan-1:A-255 (§9), plan-4:A-270 (§9).

### S9-03. La mediana de una cantidad par de valores se toma como el entero de los dos valores del medio (plan-2: (v[29]+v[30])//2 sobre la lista ordenada; plan-4: «posiciones 29 y 30»)
`documentacion` — fuente de monerod. **Ambigüedad**: los índices citados difieren según el convention de indexación (0-based vs 1-based); los planes coinciden en «entero de los dos del medio» pero no en la posición exacta. Verificar contra la fuente.
Filas: plan-1:A-253 (§9), plan-2:A-281 (§9), plan-4:A-271 (§9).

### S9-04. Los key offsets de un vin son u64 acumulados, relativos al offset anterior (no índices absolutos dentro del bloque), estrictamente crecientes dentro del anillo; el primero puede ser cero
`documentacion` — CryptoNote/spec de tx.
Filas: plan-1:A-260 (§9), plan-1:A-265 (§9), plan-3:A-223 (§9), plan-3:A-227 (§9).

### S9-05. Las vin ordinarias van en orden lexicográfico descendente por los 32 bytes de su k_image
`regtest` — sonda de submit_block: permutar las vins y observar el rechazo/aceptación.
Filas: plan-1:A-261 (§9).

### S9-06. Tx v1: la suma de entradas debe ser mayor que la suma de salidas; la fee es la diferencia; cada importe de salida es un decimal descompuesto como d×10^k (1≤d≤9, k≥0)
`documentacion` — CryptoNote (spec de transacciones v1).
Filas: plan-1:A-262 (§9), plan-1:A-263 (§9).

### S9-07. Tx v2: la fee es el campo txnFee
`documentacion` — monerodocs/fuente.
Filas: plan-1:A-264 (§9).

### S9-08. Desde la versión 12, los miembros del anillo tienen un bloqueo mínimo de 10 bloques
`documentacion` — regla de consenso documentada; no construible con las sondas actuales.
Filas: plan-1:A-266 (§9).

### S9-09. Balance RingCT: Σ pseudoOuts = Σ outPk + fee×H
`documentacion` — spec de RingCT.
Filas: plan-1:A-267 (§9).

### S9-10. Sistema de límites de peso: historia de 100 pesos cortos y 100 000 pesos largos previos; L = max(300000, mediana de los 100 000 largos anteriores); S = mediana de los 100 anteriores; M = min(max(300000,S), 50×L) en v12–14 y min(max(L,S), 50×L) en v15–16; el blob debe medir ≤ 2M+100 y el peso W ≤ 2M; el peso largo nuevo es min(W, (14×L)//10) en v12–14 y min(max(W, (10×L)//17), (17×L)//10) en v15–16
`documentacion` — monerodocs/fuente de monerod (sistema de dificultad de peso introducido en las hard forks de peso).
Filas: plan-1:A-268 (§9), plan-1:A-269 (§9), plan-1:A-270 (§9), plan-1:A-271 (§9), plan-1:A-272 (§9), plan-1:A-273 (§9), plan-1:A-274 (§9), plan-1:A-275 (§9).

### S9-11. Curva de emisión y recompensa: B0 = max(600000000000, (2^64−1−already_generated_coins)>>19); emisión permitida E = B0 cuando W≤M y E = B0×W×(2M−W)//(M×M) cuando W>M; en v12 se exige F≤R≤E+F y desde v13 se exige R = E+F; already_generated_coins se actualiza como min(2^64−1, agc+R−F) con saturación
`documentacion` — monerodocs/fuente (emission curve).
Filas: plan-1:A-276 (§9), plan-1:A-277 (§9), plan-1:A-278 (§9), plan-1:A-279 (§9), plan-1:A-280 (§9).

### S9-12. La emisión de cola es de 0,6 XMR por bloque y rige desde la altura 2 641 623
`documentacion` — hecho público documentado (tail emission).
Filas: plan-2:A-288 (§9).

### S9-13. La penalización por peso del bloque sólo puede reducir el máximo de recompensa; nunca rechaza un bloque válido
`documentacion` — fuente de monerod (comportamiento de penalización).
Filas: plan-2:A-289 (§9).

### S9-14. monerod cierra la conexión de un par que acumula bloques inválidos (de forma análoga a lo que hace el nodo tras 10 fallos)
`regtest` — sonda de cortes; la clave fija un caso relacionado (segundo bloque fluffy con PoW insuficiente → corte y ban de IP por 24 h).
Filas: plan-2:A-290 (§9).

### S9-15. Entre las reglas de consenso están las imágenes de clave repetidas contra toda la historia y la existencia de las salidas referenciadas
`documentacion` — CryptoNote/reglas de consenso.
Filas: plan-2:A-291 (§9).

### S9-16. Entre las reglas de consenso están el límite de peso del bloque contra la mediana y la recompensa exacta con penalización
`documentacion` — monerodocs/fuente.
Filas: plan-2:A-292 (§9).

### S9-17. El prev_id de un bloque debe ser el id del bloque en la altura h−1
`dudosa` — la clave fija que un bloque cuyo prev_id no está en la cadena no pasa a ser la punta.
Filas: plan-3:A-208 (§9).

### S9-18. La coinbase debe tener versión 2, exactamente una entrada txin_gen (tag 0xff) con height igual a la altura del bloque, unlock_time igual a la altura + 60, rct type 0 y al menos una salida
`dudosa` — la clave fija txin_gen con la altura, unlock_time exactamente altura+60, y la estructura de la coinbase v16 (versión 2, tagged key). «Al menos una salida» es extra.
Filas: plan-2:A-283 (§9), plan-2:A-284 (§9), plan-3:A-210 (§9), plan-4:A-276 (§9), plan-2:A-371 (§11).

### S9-19. Los tx_hashes de un bloque no pueden repetirse; el id de la tx minero no debe repetirse entre los ids de transacciones normales
`regtest` — sonda de submit_block con hashes duplicados.
Filas: plan-2:A-285 (§9), plan-3:A-211 (§9), plan-4:A-281 (§9).

### S9-20. Un bloque debe tener len(txs) == tx_count y cada hash(txs[i]) debe coincidir con tx_hashes[i] (si no, txs_no_coinciden)
`regtest` — sonda de submit_block.
Filas: plan-2:A-286 (§9), plan-3:A-220 (§9), plan-4:A-280 (§9).

### S9-21. La suma de los amounts de las salidas de la coinbase no puede superar 600 000 000 000 más la suma de txnFee
`dudosa` — la clave fija que el monto de la tx de minado debe ser exactamente la recompensa del bloque.
Filas: plan-2:A-287 (§9).

### S9-22. Un bloque es válido sólo si su major_version coincide con la versión de hard fork de su altura (si no, version_incorrecta/version_invalida) y minor_version ≥ major_version
`dudosa` — la clave fija que se rechaza un bloque cuya major_version no es la vigente y que minor_version menor que major_version se rechaza.
Filas: plan-2:A-278 (§9), plan-4:A-269 (§9).

### S9-23. El voto de versión es minor_version, salvo que 0 vota por 1
`documentacion` — monerodocs (votación de versión).
Filas: plan-3:A-217 (§9).

### S9-24. La regla del timestamp futuro rige desde el hard fork 13 y sólo usa datos de la cadena
`documentacion` — la clave fija el rechazo a más de 2 h (7200 s) en el futuro; el «rige desde HF13» va por documentación.
Filas: plan-4:A-274 (§9).

### S9-25. adjusted_time = min(mediana60 + 3660, timestamp del padre + 120)
`documentacion` — fuente de monerod; observable indirectamente comparando el adjusted_time de get_info con la mediana.
Filas: plan-4:A-273 (§9), plan-4:A-310 (§10).

### S9-26. Se rechaza un bloque con padre a más de 720 bloques por debajo de la punta principal (rama_demasiado_profunda)
`documentacion` — fuente de monerod; no construible con las sondas actuales.
Filas: plan-4:A-268 (§9).

### S9-27. Mainnet produce aproximadamente 720 bloques por día
`documentacion` — tiempo de bloque ~120 s documentado (derivable); medición longitudinal opcional con el nodo de referencia.
Filas: plan-4:A-284 (§9).

### S9-28. Los bloques de mainnet pesan alrededor de 100 KB
`monerod-rpc` — medición aproximada vía RPC (tamaños de bloques recientes).
Filas: plan-4:A-285 (§9).

### S9-29. Las transacciones normales del tramo soportado tienen versión 2, entradas con tag 0x02 y sin entradas generadoras; sus salidas son a clave o tagged key, la base RingCT no es nula, las cantidades transparentes valen 0 y hay al menos una entrada y una salida
`documentacion` — reglas de tx del tramo vigente (monerodocs/fuente).
Filas: plan-3:A-221 (§9), plan-3:A-222 (§9).

## Sección 10 — Formato de transacción y RPC

### S10-01. Prefijo de una transacción: V(version) (sólo 1 o 2; vale 2 en v16), V(unlock_time), V(I) con I entradas, vin[I], V(O) con O salidas, vout[O], V(longitud_extra) y extra en bruto, en ese orden; para versión 2 sigue la parte RingCT
`documentacion` — CryptoNote/spec de serialización de tx (monerodocs).
Filas: plan-1:A-283 (§10), plan-2:A-301 (§10), plan-2:A-302 (§10), plan-2:A-303 (§10), plan-2:A-304 (§10), plan-2:A-305 (§10), plan-3:A-224 (§10), plan-4:A-211 (§6), plan-4:A-213 (§6), plan-4:A-215 (§6).

### S10-02. Entradas de tx: gen (tag 0xff + V(height); la estructura ya está en la clave) y key/to_key (tag 0x02 + V(amount) + V(n_offsets) + n×V(offset) + k_image de 32 bytes); los tags son u8, no varints; los tags 0x00/0x01 (txin_to_script/txin_to_scripthash) no existen en la cadena actual; la cantidad de key_offsets es el tamaño de anillo (16 en v16)
`documentacion` — spec de tx.
Filas: plan-1:A-284 (§10), plan-1:A-285 (§10), plan-2:A-307 (§10), plan-2:A-308 (§10), plan-2:A-309 (§10), plan-3:A-226 (§10), plan-4:A-212 (§6), plan-4:A-311 (§10).

### S10-03. Salidas (vout): V(amount) + tag 0x02 (txout_to_key, key de 32 bytes) o 0x03 (txout_to_tagged_key, key de 32 bytes + view_tag de 1 byte); 0x03 existe desde la versión 15; v12–14 usan 0x02, v15 puede usar 0x02 o 0x03 (iguales dentro de una tx), v16 sólo 0x03
`documentacion` — spec de tx; la clave fija la coinbase v16 con tagged key.
Filas: plan-1:A-286 (§10), plan-1:A-287 (§10), plan-1:A-288 (§10), plan-1:A-289 (§10), plan-2:A-310 (§10), plan-2:A-311 (§10), plan-2:A-312 (§10), plan-3:A-228 (§10), plan-4:A-214 (§6).

### S10-04. Tx v1: cada entrada key lleva tantas firmas de 64 bytes (c de 32 + r de 32) como offsets, sin contador; la coinbase no lleva firmas (las firmas de txin_gen son vacías)
`documentacion` — CryptoNote (tx v1).
Filas: plan-1:A-291 (§10), plan-1:A-292 (§10), plan-2:A-313 (§10), plan-2:A-314 (§10), plan-3:A-229 (§10), plan-3:A-230 (§10), plan-4:A-217 (§6).

### S10-05. Tx v2: después del prefijo viene el byte de tipo RingCT (u8); la coinbase (tipo 0) no lleva más bytes RingCT ni parte prunable
`documentacion` — spec de tx.
Filas: plan-1:A-294 (§10), plan-1:A-295 (§10), plan-2:A-315 (§10), plan-2:A-316 (§10), plan-2:A-317 (§10), plan-3:A-236 (§10).

### S10-06. Tipos RingCT por versión: v12 usa el tipo 4; v13, 4|5; v14, 5; v15, 5|6; v16, 6. Todas las transacciones desde la versión 16 usan el tipo 6
`documentacion` — historia de los tipos RingCT (monerodocs/fuente).
Filas: plan-1:A-296 (§10), plan-2:A-324 (§10).

### S10-07. Existen excepciones que siguen usando el tipo RingCT 4 después de su desactivación, identificadas por id de transacción
`documentacion` — caso extremo documentado en la fuente/comunidad.
Filas: plan-1:A-297 (§10).

### S10-08. El id 6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c es una excepción de tipo 4 posterior a la desactivación
`monerod-rpc` — consultable con get_transaction del nodo de referencia (rct_signatures.type).
Filas: plan-1:A-298 (§10).

### S10-09. Nombres de los tipos de firma de rango: 0 Null, 1 Full, 2 Simple, 3 Bulletproof, 4 Bulletproof2, 5 CLSAG, 6 BulletproofPlus
`documentacion` — monerodocs/fuente.
Filas: plan-2:A-323 (§10), plan-3:A-237 (§10).

### S10-10. Base RingCT (tipos 1–6): después del type viene V(txnFee); ecdhInfo son O entradas — tipos 1–3: 32 bytes de mask + 32 de amount cada una; tipos 4–6: sólo 8 bytes de amount, sin máscara ni longitud; outPk son O×32 bytes; todo sin cuentas de cantidad; outPk es sólo el compromiso, no la clave destino
`documentacion` — spec de RingCT.
Filas: plan-1:A-299 (§10, combinada), plan-2:A-318 (§10), plan-2:A-320 (§10), plan-2:A-321 (§10), plan-2:A-322 (§10), plan-3:A-238 (§10), plan-3:A-240 (§10), plan-3:A-241 (§10), plan-4:A-312 (§10), plan-4:A-313 (§10), plan-4:A-314 (§10).

### S10-11. Los pseudoOuts aparecen sólo en la base cuando el tipo es 2; la base de los tipos 4|5|6 no contiene pseudoOuts
`documentacion` — spec de RingCT.
Filas: plan-1:A-300 (§10), plan-2:A-319 (§10), plan-3:A-239 (§10).

### S10-12. Parte prunable de una tx v2: es todo lo que sigue hasta el fin del blob; empieza con V(nproofs) (vale 1); vecK son V(n) seguido de n elementos de 32 bytes, en formato binario (no epee)
`documentacion` — spec de RingCT.
Filas: plan-1:A-301 (§10), plan-1:A-302 (§10), plan-4:A-315 (§10).

### S10-13. Prueba Bulletproof de tipos 4|5: seis K32 (A, S, T1, T2, taux, mu), dos vecK (L, R) y tres K32 (a, b, t); nbp viene antes (varint en tipos 4/5/6, uint32 LE en tipo 3)
`documentacion` — spec de Bulletproof (monerodocs/fuente).
Filas: plan-1:A-303 (§10), plan-2:A-329 (§10), plan-3:A-244 (§10), plan-4:A-320 (§10), plan-4:A-321 (§10).

### S10-14. Prueba Bulletproof+ de tipo 6: seis K32 (A, A1, B, r1, s1, d1) más L y R; nbp es un varint normalmente igual a 1
`documentacion` — spec de Bulletproof+.
Filas: plan-1:A-304 (§10), plan-2:A-325 (§10), plan-2:A-326 (§10), plan-3:A-245 (§10), plan-4:A-316 (§10).

### S10-15. En las pruebas, L y R llevan un varint k seguido de k×32 bytes; len(L) = len(R) y 6 ≤ len(L) ≤ 10; len = 6+ceil(log2(O)); la capacidad es 2^(len(L)−6) salidas; O está entre 2 y 16; el vector de compromisos V no se serializa; cada componente salvo L y R es un valor de 32 bytes
`documentacion` — spec de Bulletproof/Bulletproof+.
Filas: plan-1:A-305 (§10), plan-1:A-306 (§10), plan-1:A-307 (§10), plan-3:A-246 (§10), plan-3:A-247 (§10), plan-3:A-248 (§10), plan-4:A-317 (§10).

### S10-16. CLSAG (tipos 5|6): por entrada hay n CLSAG, cada una con s de ring_size×32 bytes (sin contador) y luego c1 y D de 32 bytes; el vector final de pseudoOuts (I) no se serializa con prefijo de cantidad; r es el número de offsets de la primera entrada, > 0 e igual en todas las entradas de una tx RingCT
`documentacion` — spec de CLSAG.
Filas: plan-1:A-309 (§10), plan-1:A-310 (§10), plan-2:A-327 (§10), plan-3:A-250 (§10), plan-3:A-249 (§10), plan-4:A-318 (§10), plan-4:A-319 (§10, combinada: menciona también los pseudoOuts, en S10-18).

### S10-17. MLSAG: tipo 4 lleva por entrada una MLSAG con r pares de K32 en ss y cc de 32 (más las Bulletproof y los pseudoOuts); tipos 2|3 llevan n MLSAG con ss de ring_size×2×32 y cc de 32; tipo 1 lleva una sola MLSAG con ss de ring_size×(n_in+1)×32 y cc de 32
`documentacion` — spec de MLSAG.
Filas: plan-1:A-308 (§10), plan-2:A-330 (§10), plan-2:A-333 (§10), plan-3:A-251 (§10), plan-3:A-252 (§10).

### S10-18. Los pseudoOuts de la parte prunable existen para los tipos 3–6; los tipos 1 y 2 no llevan pseudoOuts en esa parte; las firmas MLSAG/CLSAG y el vector de pseudoOuts no llevan prefijos de cantidad
`documentacion` — spec de RingCT.
Filas: plan-2:A-328 (§10), plan-2:A-334 (§10), plan-3:A-253 (§10).

### S10-19. RangeSigs Borromean (tipos 1 y 2): por salida, s0 de 64×32, s1 de 64×32, ee de 32, y Ci de 64×32; cada range proof mide 6176 bytes
`documentacion` — spec de range proofs (Borromean).
Filas: plan-2:A-332 (§10), plan-3:A-242 (§10).

### S10-20. Codificación de nbp: tipo 3 = uint32 little-endian de 4 bytes; tipos 4, 5 y 6 = varint (normalmente 1)
`documentacion` — spec de RingCT.
Filas: plan-2:A-331 (§10), plan-3:A-243 (§10).

### S10-21. Los tipos RingCT 1 a 3 no aparecen por encima de la altura 1 978 433
`documentacion` — historia de tipos (derivable de la tabla de hard forks); verificable con el RPC (bloques por encima de esa altura).
Filas: plan-1:A-313 (§10).

### S10-22. Id de una tx v2: K(K(prefijo) ‖ K(base_RingCT) ‖ Q), donde Q = K(parte prunable) para tipo RingCT no nulo y 32 bytes en cero para tipo nulo; los tres hashes internos miden 32 bytes y la entrada al K final mide 96 bytes; el prefijo llega hasta el fin de extra, la base desde rct_type hasta el fin de la base, y prunable es el resto; id de una tx v1 = K(de la transacción completa)
`documentacion` — la clave fija el caso de la tx de minado v1/v2; el caso general va por CryptoNote/spec.
Filas: plan-1:A-314 (§10), plan-1:A-315 (§10), plan-1:A-318 (§10), plan-3:A-231 (§10), plan-3:A-234 (§10), plan-3:A-233 (§10), plan-4:A-220 (§6), plan-4:A-222 (§6).

### S10-23. prunable_hash de una tx v2 es Q; en v1 (o tipo 0) son 64 ceros
`documentacion` — spec/fuente; no está expuesto en el RPC de monerod.
Filas: plan-1:A-329 (§10), plan-4:A-322 (§10).

### S10-24. Peso de una transacción: sin Bulletproof y la coinbase pesan la longitud de su blob; los tipos 3–6 con n_out ≤ 2 pesan la longitud de su blob; con más de 2 salidas pesan len(blob) + clawback
`documentacion` — fuente de monerod (get_tx_weight).
Filas: plan-1:A-319 (§10), plan-2:A-338 (§10), plan-2:A-339 (§10), plan-2:A-340 (§10), plan-3:A-256 (§10).

### S10-25. Clawback del peso: p (n_pad) = primera potencia de 2 mayor o igual al número de salidas (= 2^ceil(log2(O))); k (f/q) vale 6 para el tipo 6 y 9 para los tipos 3–5; nlr = log2(p)+6; bp_base = 32×(k+14)//2 (= 16×(k+14)); bp_size = 32×(k+2×nlr); clawback = (bp_base×p − bp_size)×4//5 cuando p > 2
`documentacion` — fuente de monerod. **Discrepancia**: plan-1 (A-321) dice que f vale 9 «para el tipo 4|5» y 6 para el tipo 6 (omite el tipo 3); plan-2, plan-3 y plan-4 dicen 9 para los tipos 3–5 («los demás», «BP»). Verificar contra la fuente (get_tx_weight); medible indirectamente vía block_weight del RPC.
Filas: plan-1:A-320 (§10), plan-1:A-321 (§10), plan-1:A-322 (§10), plan-1:A-323 (§10), plan-2:A-341 (§10), plan-2:A-342 (§10), plan-2:A-343 (§10), plan-3:A-257 (§10), plan-4:A-293 (§10), plan-4:A-294 (§10).

### S10-26. El peso del bloque W es la suma de los pesos de las tx incluida la coinbase (la coinbase pesa la longitud de su blob), sin el tamaño de la cabecera ni del vector de hashes
`documentacion` — fuente de monerod.
Filas: plan-1:A-324 (§10), plan-2:A-295 (§10), plan-3:A-255 (§10), plan-4:A-292 (§10).

### S10-27. En el RPC, block_weight y block_size valen ambos W
`dudosa` — la clave fija que block_weight es igual a block_size.
Filas: plan-1:A-325 (§10).

### S10-28. El reward se expresa en unidades de 10^-12 XMR y es la suma de los importes de las salidas de la coinbase
`dudosa` — la clave fija que el reward es la suma de los amounts de las salidas de la coinbase; la unidad 10^-12 es extra.
Filas: plan-1:A-326 (§10), plan-3:A-254 (§10).

### S10-29. Un hash de tx bien formado pero no disponible se informa en missed_tx con HTTP 200
`dudosa` — la clave fija que /get_transactions con un hash inexistente responde status «OK» y lista el hash en missed_tx sin error.
Filas: plan-1:A-328 (§10).

### S10-30. monerod omite los arreglos vacíos de primer nivel (tx_hashes, missed_tx, txs, txs_as_hex) en sus respuestas RPC
`monerod-rpc` — observable en las respuestas del nodo de referencia (p. ej. get_block de un bloque sin txs).
Filas: plan-4:A-295 (§10).

### S10-31. El campo version del RPC se calcula como (3 << 16) | 14 = 196622 y release vale true
`monerod-rpc` — get_info del nodo de referencia; el valor depende de la versión de monerod del harness que produjo la afirmación.
Filas: plan-2:A-293 (§10).

### S10-32. monerod cuenta en tx_count todas las transacciones de toda la historia
`monerod-rpc` — get_info (tx_count) del nodo de referencia.
Filas: plan-2:A-345 (§10).

### S10-33. Los límites de peso y tamaño de bloque son 600 000 (2 × 300 000) y la mediana es 300 000
`documentacion` — constante de consenso (relacionado con S9-10).
Filas: plan-2:A-346 (§10), plan-2:A-347 (§10).

### S10-34. Un pedido de más de 100 hashes en /get_transactions se rechaza con el status "Too many transactions requested" (el RPC restringido de monerod lo rechaza igual)
`monerod-rpc` — llamar get_transactions con más de 100 txids en el nodo de referencia.
Filas: plan-2:A-299 (§10), plan-2:A-300 (§10).

### S10-35. Alias de los métodos JSON-RPC de monerod: get_block_count/getblockcount; on_get_block_hash/on_getblockhash (recibe [altura]); get_last_block_header/getlastblockheader (acepta fill_pow_hash); get_block_header_by_hash/getblockheaderbyhash (acepta hash y/o hashes[]); get_block_header_by_height/getblockheaderbyheight (recibe height); get_block_headers_range/getblockheadersrange (recibe start_height y end_height); get_block/getblock (recibe height o hash); get_info (sin alias)
`monerod-rpc` — llamar a cada método/alias en el nodo de referencia.
Filas: plan-4:A-296 (§10), plan-4:A-297 (§10), plan-4:A-298 (§10), plan-4:A-299 (§10), plan-4:A-300 (§10), plan-4:A-301 (§10), plan-4:A-302 (§10), plan-4:A-303 (§10).

### S10-36. Campos del JSON de get_block / de la tx: blob es el hex del blob del bloque (sólo el bloque, sin las txs); tx_hashes es una lista hex; json es un string con el objeto JSON formateado con indent=2; la coinbase tiene un vin con una entrada gen que lleva la height; las salidas tagged key llevan target con key (hex de 32 bytes) y view_tag; las salidas 0x02 se escriben como target {key}; view_tag es el byte en hex de 2 caracteres; extra es una lista de enteros de 0 a 255; rct_signatures lleva type (0 para la coinbase)
`monerod-rpc` — get_block/get_transaction del nodo de referencia (la clave fija parte de la estructura de get_block).
Filas: plan-4:A-304 (§10), plan-4:A-305 (§10), plan-4:A-306 (§10), plan-4:A-307 (§10), plan-4:A-308 (§10), plan-4:A-309 (§10), plan-2:A-337 (§10).

### S10-37. El blob de una transacción debe terminar exactamente al final de prunable_rct; si no, la transacción es inválida
`regtest` — sonda de submit_block.
Filas: plan-2:A-336 (§10).

### S10-38. Un ejemplo de error de la documentación es el código -7 con mensaje "Block not accepted"
`documentacion` — monerodocs (ejemplos de errores).
Filas: plan-4:A-324 (§10).

### S10-39. on_get_block_hash con params inválidos devuelve el error -1 con mensaje "Wrong parameters, expected height"
`monerod-rpc` — llamar on_get_block_hash con params inválidos.
Filas: plan-4:A-326 (§10).

### S10-40. Un hash que no es hex de 64 caracteres devuelve el error -1 con mensaje "Failed to parse hex representation of block hash. Hex = <h>"
`monerod-rpc` — llamar on_get_block_hash con un hash inválido.
Filas: plan-4:A-327 (§10).

### S10-41. Un rango de más de 1000 cabeceras se rechaza con el error -1 y mensaje "Too many block headers requested."
`monerod-rpc` — llamar get_block_headers_range con un rango grande.
Filas: plan-4:A-329 (§10).

### S10-42. target_height es el máximo current_height informado por los pares conectados, o 0 si no hay ninguno
`no-verificable` — internal de monerod que no expone el RPC.
Filas: plan-4:A-291 (§10).

### S10-43. Las tx v2 ordinarias tienen al menos 2 salidas y sus importes visibles valen 0
`documentacion` — regla de las tx v2 ordinarias (monerodocs/fuente).
Filas: plan-1:A-290 (§10).

### S10-44. Tamaño de anillo: los anillos con importes mezclables tienen 11 miembros en v12–14; los anillos mixtos pueden tener 11 o 16 miembros en v15 y 16 en v16
`documentacion` — historia de los tamaños de anillo (monerodocs/fuente); relacionada con S10-02 (key_offsets = tamaño de anillo).
Filas: plan-1:A-311 (§10), plan-1:A-312 (§10).

### S10-45. Los tipos de firma 1 a 4 no aparecen en bloques recientes de mainnet
`monerod-rpc` — verificable inspeccionando bloques recientes del nodo de referencia (get_block/get_transaction).
Filas: plan-2:A-335 (§10).

## Sección 11 — Pruebas, ejemplos y datos concretos

### S11-01. Ejemplos concretos de encabezados y cuerpos Levin/epee: encabezado Levin de un pedido 1003 vacío (01 21 01 01 01 01 01 01 | 0a 00 00 00 00 00 00 00 | 01 | eb 03 00 00 | 00 00 00 00 | 01 00 00 00 | 01 00 00 00) con cuerpo de 10 bytes 01 11 01 01 01 01 02 01 01 00; encabezado Levin de un mensaje con comando 1001 y cuerpo de 200 bytes (m_cb = C8 00 …); encabezado Levin del handshake con cuerpo de 318 bytes (01 21 01 01 01 01 01 01, 3e 01 00 00 00 00 00 00, 01, e9 03 00 00, 00 00 00 00, 01 00 00 00, 01 00 00 00); mensaje PING vacío completo
`regtest` — ejemplos derivables del formato; verificables comparándolos con los mensajes reales de monerod (capturas p2p) o enviándolos en regtest.
Filas: plan-1:A-331 (§11), plan-1:A-332 (§11), plan-2:A-353 (§11), plan-3:A-259 (§11), plan-4:A-338 (§11).

### S11-02. Con un ancestro más 23 ids nuevos, la descarga se divide en un 2003 de 20 ids y otro de 3
`monerod-p2p` — observable en capturas p2p (relacionado con S5-05: monerod pide de a 20 ids).
Filas: plan-1:A-339 (§11).

### S11-03. Si de un bloque con tres tx sólo falta la primera y la tercera, missing_tx_indices es LE64(0)‖LE64(2)
`documentacion` — misma regla que S1-36 (índices cero-based u64 LE); ejemplo computable.
Filas: plan-1:A-340 (§11).

### S11-04. Bloque génesis de mainnet — encabezado y estructura: 01 00 00, 32 bytes cero y nonce 10 27 00 00 (nonce 10000); el vector de transacciones ordinarias es 00 (cero tx)
`monerod-rpc` — get_block a la altura 0 del nodo de referencia.
Filas: plan-1:A-344 (§11), plan-1:A-346 (§11), plan-2:A-354 (§11), plan-2:A-355 (§11), plan-3:A-265 (§11), plan-3:A-267 (§11), plan-4:A-342 (§11).

### S11-05. Bloque génesis de mainnet — transacción coinbase: blob hex 013c01ff0001ffffffffffff03029b2e4c02…0d1 (versión 1, unlock_time 60, entrada txin_gen con height 0, una salida con amount 17592186044415 y tag 0x02, extra de 33 bytes); recompensa 17592186044415; hash de la transacción c88ce9783b4f11190d7b9c17a69c1c52200f9faaee8e98dd07e6811175177139
`monerod-rpc` — get_block/get_transaction del génesis en el nodo de referencia.
Filas: plan-1:A-345 (§11), plan-1:A-348 (§11), plan-2:A-356 (§11), plan-2:A-357 (§11), plan-2:A-358 (§11), plan-2:A-361 (§11), plan-3:A-266 (§11), plan-4:A-343 (§11).

### S11-06. Bloque génesis de mainnet — tamaños: B mide 72 bytes, el prefijo de longitud del ID mide 48 bytes y el hashing_blob mide 72 bytes
`monerod-rpc` — derivable del blob del génesis vía RPC.
Filas: plan-1:A-347 (§11), plan-2:A-359 (§11).

### S11-07. Vector de ejemplo de RandomX en mainnet: la altura 2286447 usa la semilla de la altura 2285568 (id d432f499…e7307); con ese hashing blob de entrada RandomX produce d0402d68…6e0a8; el blockhashing_blob del ejemplo de get_block_template (altura 2286447) mide 76 bytes y termina en 06 (codifica 6 txs)
`monerod-rpc` — el id de la semilla es consultable con get_block a la altura 2285568; el resultado de RandomX es verificable ejecutando RandomX con el vector dado (ejemplo de calc_pow).
Filas: plan-1:A-349 (§11), plan-1:A-350 (§11), plan-4:A-363 (§11), plan-4:A-364 (§11), plan-4:A-365 (§11).

### S11-08. Bordes de la verificación de prueba de trabajo: con D = 226807339040 un resultado dado de RandomX no cumple el objetivo; con D = 3 el valor LE de (2^256−1)//3 pasa la verificación y el inmediatamente superior falla; con D = 1 todos los 0xff pasan
`regtest` — sonda de submit_block/verificación de PoW con esos valores.
Filas: plan-1:A-351 (§11), plan-1:A-352 (§11).

### S11-09. Ejemplo de cálculo de dificultad: con 735 pares t[i] = 120×i y C[i] = 1000+17×i, el cálculo da lo=60, hi=660, span=71880, work=10183 y D=17
`documentacion` — vector computable con el algoritmo de dificultad (la clave fija el algoritmo); verificable por computation o con las sondas de dificultad.
Filas: plan-1:A-353 (§11).

### S11-10. Con timestamps iguales y C = [100, 102], la dificultad esperada es 240
`regtest` — hueco conocido del README (dificultad con lapso de tiempo 0): prueba el clamp de span a mínimo 1 (work=2, span=1 → 240). Se cierra con sondas de dificultad con timestamps iguales.
Filas: plan-1:A-357 (§11).

### S11-11. Datos del bloque mainnet 2751506: id 43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428; miner_tx_hash e49b854c5f339d7410a77f2a137281d8042a0ffc7ef9ab24cd670b67139b24cd; major_version y minor_version 16; timestamp 1667941829; nonce 4110909056; unlock_time de la coinbase 2751566; view_tag de la coinbase d0; reward 600000000000
`monerod-rpc` — get_block del bloque 2751506 en el nodo de referencia (los valores coinciden entre plan-1 y plan-4).
Filas: plan-1:A-359 (§11), plan-1:A-360 (§11), plan-1:A-361 (§11), plan-4:A-233 (§6, combinada: también afirma el id del génesis 418015bb…4632e3, ya cubierto por la clave), plan-4:A-234 (§6), plan-4:A-346 (§11), plan-4:A-347 (§11), plan-4:A-348 (§11), plan-4:A-349 (§11), plan-4:A-350 (§11), plan-4:A-351 (§11), plan-4:A-354 (§11), plan-4:A-355 (§11).

### S11-12. Datos RPC del bloque 2751506: num_txes 0; block_weight 106; con H = 2751547, depth 40 y sus tx con confirmations 41; dificultad 313732272488 y dificultad acumulada 236046001376524168
`monerod-rpc` — get_block/get_block_header/get_transaction del nodo de referencia.
Filas: plan-1:A-362 (§11), plan-1:A-363 (§11), plan-1:A-364 (§11), plan-4:A-352 (§11).

### S11-13. Datos del bloque mainnet 2751210: id 86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd; miner_tx_hash dabe07900d3123ed895612f4a151adb3e39681b145f0f85bfee23ea1fe47acf2; num_txes 2; reward 600061380000; nonce 184625235; árbol de Merkle con n = 3 (1 coinbase + 2 txs); sus transacciones tienen los ids a89e380a…e2bf9 y 0c4d343e…c299, en ese orden
`monerod-rpc` — get_block del bloque 2751210 en el nodo de referencia.
Filas: plan-1:A-365 (§11), plan-1:A-366 (§11), plan-4:A-235 (§6), plan-4:A-356 (§11), plan-4:A-357 (§11), plan-4:A-358 (§11), plan-4:A-359 (§11), plan-4:A-360 (§11), plan-4:A-361 (§11).

### S11-14. Ejemplo de peso con clawback: con Bulletproof+ de 4 salidas, g=8, bpBase=320 y bpSize=704; una tx tipo 6 con 3 salidas pesa len(blob) + 460, con n_pad = 4, nlr = 8 y bp_base = 320
`documentacion` — computable con la fórmula de clawback (S10-25); los planes coinciden.
Filas: plan-1:A-367 (§11), plan-2:A-362 (§11).

### S11-15. La lista de ids de la petición de cadena al arrancar tiene 22 ids y termina en el génesis
`monerod-p2p` — observable en capturas p2p al arrancar monerod; la clave fija el algoritmo de la lista (11 recientes + saltos duplicados).
Filas: plan-2:A-373 (§11).

### S11-16. A partir de la altura 2 689 608 la versión de hard fork vigente es 16, de modo que un bloque con major_version 15 es inválido
`dudosa` — la clave fija la versión vigente 16/16 y que se rechaza un bloque cuya major_version no es la vigente.
Filas: plan-2:A-370 (§11).

### S11-17. Una coinbase con salidas por 600 000 000 001 y sin comisiones excede el máximo de recompensa
`regtest` — sonda de submit_block; la clave fija que el monto debe ser exactamente la recompensa (una unidad de más o de menos se rechaza).
Filas: plan-2:A-372 (§11).

### S11-18. Tamaños de los mensajes que envía el propio harness del plan (números del plan, no del protocolo): request 1001 con cuerpo de 318 bytes; request 1002 de 190 bytes en total; respuesta 1002 de 190 bytes (omite local_peerlist_new cuando está vacío); respuesta 1003 de 38 bytes; respuesta 1007 de 29 bytes (support_flags = 1); 2006 con 22 ids de 735 bytes; 2003 con 20 ids de 668 bytes
`no-verificable` — son tamaños dependientes del harness propio del plan (su node_data, sus ids, su payload), no datos del protocolo; no hay sonda que los reproduzca. Las filas bundlean además estructura ya cubierta por la clave (1002 lleva payload_data; la respuesta 1007 lleva support_flags; 2006/2003 llevan string de ids + prune).
Filas: plan-4:A-022 (§1), plan-4:A-137 (§2), plan-4:A-138 (§2), plan-4:A-139 (§2), plan-4:A-140 (§2), plan-4:A-141 (§2), plan-4:A-142 (§2), plan-4:A-164 (§4), plan-4:A-165 (§4), plan-4:A-166 (§4), plan-4:A-332 (§11), plan-4:A-333 (§11), plan-4:A-334 (§11), plan-4:A-335 (§11), plan-4:A-336 (§11), plan-4:A-337 (§11).