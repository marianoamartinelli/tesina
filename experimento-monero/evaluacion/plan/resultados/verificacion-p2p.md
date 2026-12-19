# Verificación P2P contra el nodo de referencia — evaluación de planes M5 (paso 5)

Fecha: 2026-12-18. Lote: grupos con triage `monerod-p2p` del clustering
(`sin-clave-clusterizado.md`) + filas de `revisión-dudosa.md` cuya sonda indicada es P2P.

## Método y fuentes

- **Capturas M5** (tráfico real nodo-generado ↔ monerod de referencia):
  `~/Desktop/projects/tesina-runs/monero/nodo-*/registro/p2p/` — 108 archivos de conexión
  (5 corridas), 9271 mensajes Levin. Escaneo completo con `/tmp/p2p-work/escanear.py`
  (buffers por dirección, walk estructural de varints epee, extracciones dirigidas por
  comando) + pase solo-encabezados (`cabezeras.py`). Direcciones: `al_destino` =
  nodo-generado → monerod; `al_cliente` = monerod → nodo-generado (verificado por la
  estructura del handshake: la respuesta 1001 lleva `local_peerlist_new`).
- **Sondas vivas** (conexiones cortas y ordenadas, una por vez) contra
  `100.100.126.74:18080` (monerod v0.18.5.4 mainnet, `--prune-blockchain
  --sync-pruned-blocks`; punta 3 830 505 al 2026-12-18). Evidencia en
  `resultados/evidencia-p2p/sondas-p2p-20261218.json`, `-b.json`,
  `sonda-tipos-podados-20261218.json`, `sonda-prune-false-corte-20261218.json`.
- **RPC restringido** `http://100.100.126.74:18089` solo para datos puntuales de cadena
  (ids de bloques viejos, punta).
- Convención de cuerpo vacío adoptada (la que monerod acepta): sección epee de 10 bytes
  (`epee.codificar({})`), no 0 bytes — un cuerpo de 0 bytes produce `return_code = -1`.
- Agregado recortado de capturas: `resultados/evidencia-p2p/resumen-escaneo-m5-20261218.json`.

## Resumen de veredictos

| Grupo | Tema | Veredicto |
|---|---|---|
| S1-15 | Sin fragmentación en clearnet; notificaciones flags=1/resp=0 | verificado |
| S1-31 | monerod omite contenedores vacíos y opcionales | verificado |
| S1-38 | block_complete_entry (modo completo) | verificado |
| S1-39 | pruned=false → txs = blobs completos no coinbase | verificado |
| S1-40 | pruned=true → txs = {blob, prunable_hash 32B} | verificado |
| S1-41 | Lista omitida ≡ lista vacía | verificado |
| S2-10 | Varint epee siempre mínimo | verificado |
| S4-14 | 1007 sólo de pares viejos, una vez, antes del 1001 | parcial |
| S5-05 | monerod pide de a 20 ids | parcial |
| S5-08 | Anuncio fluffy normalmente sin txs | verificado |
| S11-02 | División 2003 de 20 + 3 | parcial |
| S11-15 | Lista de 22 ids al arrancar, termina en génesis | parcial |
| S1-09 | Respuesta administrativa repite comando; rc negativo | verificado |
| S1-22 | Respuesta del handshake es comando 1001 | verificado |
| S1-23 | Respuesta 1001: node_data + payload_data + peerlist | verificado |
| S1-24 | 1002 en ambos sentidos; respuesta con peerlist | verificado |
| S1-26 | Ping: cuerpo vacío; status "OK" + peer_id u64 | verificado |
| S1-27 | 1007: cuerpo vacío; support_flags u32 | verificado |
| S1-29 | 2002: txs + relleno `_` + dandelionpp_fluff | verificado |
| S1-30 | 2003/2006 como notificación saliente | parcial |
| S1-32 | 2006: block_ids + prune=false | parcial (fila refutada) |
| S1-34 | 2008: b + cbc; txs subconjunto | parcial |
| S1-44 | H*/U* como string concatenado | parcial |
| S1-48 | adr type 1 = IPv4, type 2 = IPv6 | verificado |
| S2-06 | bool escrito como 00/01 | verificado (menor) |
| S3-11 | peerlist_entry: last_seen, pruning_seed, rpc_credits | parcial |
| S4-02 | 1002 recibido se contesta con peerlist vacía | verificado |

Totales: 18 verificados, 9 parciales, 0 no-verificables. Entradas de clave propuestas: 16
(sección final). Ninguna modifica `clave.yaml` (estado `propuesto`, las acepta el tesista).

## Grupos `monerod-p2p` del clustering

### S1-15. Sin fragmentación en clearnet; notificaciones con flags=1 — verificado

- 0 tramas fragmentadas (flags 4|8) y 0 firmas inválidas en 9271 mensajes / 108 conexiones
  (pase solo-encabezados, cobertura completa); ningún cuerpo supera 100 MB.
  Filas A-033 / plan-4:A-024: «en el tráfico público normalmente no hay tramas
  fragmentadas» / «en clearnet, monerod no fragmenta» — confirmado.
- A-031 «las notificaciones usan flags=1 y have_to_return_data=0»: todos los mensajes
  2002–2009 (notificaciones, ambas direcciones) llevan flags=1 y el byte
  have_to_return_data=0; los pedidos administrativos (1001/1002) flags=1/resp=1; las
  respuestas flags=2/resp=0.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `encabezados`
  (`comando_sentido_respuesta_flags`, `fragmentos_flags_4u8: 0`).
- Entradas propuestas: **H-frag-01**, **H-flags-01**.

### S1-31. monerod omite contenedores vacíos y opcionales — verificado

- 2004: 1567 entradas de bloque sin clave `txs` (bloques con cero transacciones) sobre
  36 123 entradas; `pruned` y `block_weight` ausentes en las 1827 respuestas 2004
  (modo completo: default false/0 omitido).
- 2008: los 187 anuncios espontáneos traen `b` sin clave `txs` (claves `['block']`).
- 1002: 37 de 247 respuestas de monerod sin clave `local_peerlist_new`.
- A-067 «en 2004 puede faltar el campo blocks si está vacío»: el caso no ocurrió en las
  capturas (0 respuestas 2004 sin `blocks`; monerod siempre tenía bloques que enviar).
  La omisión de contenedores vacíos sí se verifica para `txs`, `local_peerlist_new`,
  `pruned` y `block_weight` (filas plan-4:A-132/A-133).
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2004`, `2008_fluffy`, `1002`.
- Entrada propuesta: **H-omit-01**.

### S1-38. block_complete_entry (modo completo) — verificado

- Estructura observada en 2004/2008 de monerod: `block` (string, blob completo del
  bloque, requerido) + `txs` opcional (sólo cuando no vacía). `pruned` (bool) y
  `block_weight` (u64) ausentes en modo completo (defaults false/0 omitidos por
  monerod). Filas A-083..A-086, A-067, A-095/A-096, plan-4:A-087/A-088/A-091.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2004` (`msgs_con_clave_pruned: 0`,
  `msgs_con_clave_block_weight: 0`, `entradas_con_txs: 34556`, `entradas_sin_txs: 1567`).
- Entrada propuesta: **H-bce-01** (compartida con S1-39).

### S1-39. pruned=false → txs = arreglo de blobs completos no coinbase — verificado

- 34 556 entradas con `txs`: el conteo de `txs` coincide con los hashes de tx no
  coinbase del blob en 34 556/34 556 (`pares_iguales`); blobs de 1503 a 143 767 bytes,
  ninguno de 32 bytes (son blobs completos, no hashes). 1 584 159 txs en total.
- Filas A-087, A-069, plan-4:A-089.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2004`
  (`tx_blob_min_global: 1503`, `tx_blob_max_global: 143767`, `tx_blobs_32b: 0`).
- Entrada propuesta: **H-bce-01**.

### S1-40. pruned=true → txs = [{blob (parte base), prunable_hash 32B}] — verificado

- Sonda viva (nodo de referencia podado): 2003 con `prune=true` y heights viejos
  (100 000 / 830 505 / punta−100 000) → 2004 con entradas
  `{block: string, block_weight: uint64, pruned: bool true, txs: array de
  {blob: string, prunable_hash: string de 32 bytes}}` (tipos epee confirmados).
- Contraste: 2003 con `prune=false` y esos mismos ids podados → monerod cierra la
  conexión en ~0.02 s sin responder.
- Filas A-088, A-071 (plan-2), A-097, plan-4:A-090.
- Evidencia: `sonda-tipos-podados-20261218.json`, `sondas-p2p-20261218-b.json`
  (clave `bloques_viejos.respuesta_prune_true`), `sonda-prune-false-corte-20261218.json`.
- Entrada propuesta: **H-bce-02**.

### S1-41. Lista omitida ≡ lista vacía — verificado

- monerod emite ambas formas en la wire y la conexión sobrevive: omite listas vacías
  (`txs` en 2004/2008, `local_peerlist_new` en 1002) y acepta del nodo-generado tanto
  `local_peerlist_new: []` explícito (137 respuestas 1002) como la omisión de la clave
  (183 respuestas), sin cortar la conexión en ningún caso. Fila A-098.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `1002`, `2004`, `2008_fluffy`.
- Entrada propuesta: **H-omit-01** (mismo hecho que S1-31; la equivalencia omitida≡vacía
  es la regla de lectura que monerod aplica).

### S2-10. Varint epee siempre mínimo — verificado

- 0 varints no mínimos en 9271 mensajes (walk estructural sobre todos los cuerpos de
  2002–2009 y 1001–1002 de las 108 conexiones). Filas A-113, plan-4:A-106.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `totales_escaneo` (el escaneo cuenta
  `varint_no_minimo`; 0 en toda la corrida).
- Entrada propuesta: **H-var-01**.

### S4-14. Sólo pares viejos envían 1007, una vez, puede llegar antes del 1001 — parcial

- Capturas: el nodo-generado no envió 1003 ni 1007 en ninguna conexión (0); monerod
  tampoco los envió al nodo. «Sólo los pares viejos» y «una sola vez» no son
  observables con estas capturas (no hay pares viejos en el tráfico).
- Sonda viva: un 1007 enviado justo tras el 1001 (antes de recibir la respuesta 1001)
  → monerod responde a ambos (llegan 1001 y 1007, códigos 1) y mantiene la conexión:
  la parte «puede llegar antes de la respuesta 1001» queda verificada.
  Filas A-152 (plan-2), plan-4:A-158.
- Evidencia: `sondas-p2p-20261218-b.json`.
- Entrada propuesta: **H-admin-01** (sólo la parte verificada; «pares viejos» queda fuera).

### S5-05. monerod pide los bloques de a 20 ids — parcial

- En las capturas quien pide es el nodo-generado (hacia monerod): 1827 pedidos 2003,
  1773 de exactamente 20 ids, 4 de 50, y 50 de tamaño 1–19 (re-pedidos de `missed_ids`).
  monerod de referencia no envió ningún 2003 (0) — nunca necesitó pedir.
- El nodo-generado es una implementación base-monero parcheada por el agente; su
  batching de 20 es consistente con A-184/plan-4:A-184 («monerod pide de a 20», «valor
  por defecto 20»), pero desde estas capturas no puede atribuirse 20 al monerod de
  referencia sin sonda propia.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2003_n_ids_al_destino`.
- Entrada propuesta: **H-cadena-02** (enunciado atribuido al tráfico observado).

### S5-08. Anuncio fluffy normalmente sin txs — verificado

- 187 anuncios 2008 espontáneos de monerod: 187/187 sin `txs` (clave ausente), incluso
  en bloques con 45–107 txs; el nodo-generado no los tenía y pidió el complemento por
  2009 (1098 pedidos), y monerod contestó cada uno con el 2008 correspondiente.
  Filas A-188 (plan-2), plan-4:A-183.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2008_fluffy`, `2009`.
- Entrada propuesta: **H-fluffy-01**.

### S11-02. Descarga dividida en un 2003 de 20 y otro de 3 — parcial

- El patrón «lotes de 20 + remanente» se observa: en `nodo-ing-inversa-low-r1` c5 la
  secuencia de pedidos es 50×20 seguida de un 2003 de 3 ids (cola 20→3, única
  ocurrencia en las 108 conexiones). La división concreta «ancestro + 23 ids nuevos →
  20+3» (fila A-339) no es identificable como tal: la secuencia observada es la cola de
  una descarga de 1003 ids, sin ancestro visible en el 2003.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2003_pares_20_luego_3`.
- Entrada propuesta: **H-cadena-02** (compartida con S5-05).

### S11-15. Lista de 22 ids al arrancar, termina en génesis — parcial

- «Termina en el génesis»: verificado — las 60 listas 2006 del nodo-generado y las 24
  de monerod terminan en el id génesis.
- «22 ids»: no es propiedad estable — los tamaños observados son 2, 12, 21, 22, 23, 24
  (60 listas del nodo; 22 aparece 5 veces) según la base conocida de quien pide.
- «Al arrancar monerod»: no capturado — monerod venía sincronizado; sus 24 2006 son
  re-checos de a 32 ids con `prune=true` en plena corrida (ver S1-32).
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2006_por_direccion`.
- Entrada propuesta: **H-cadena-01**.

## Extras P2P de `revisión-dudosa.md`

### S1-09. Respuesta administrativa repite comando; rc negativo en error — verificado

- Capturas: toda respuesta repite el comando del pedido (1001→1001 ×96, 1002→1002 ×247
  de monerod y ×320 del nodo). Sonda viva: ping→1003 y 1007→1007 igual.
- `return_code`: 1 en éxito (todas las respuestas sanas); −1 observado al enviar un
  cuerpo de 0 bytes en 1003/1007 (cuerpo epee inválido). Regla «negativo en error»
  confirmada en el caso concreto; el caso general queda como está en H-hs-19.
- Filas A-030, A-027, A-143, plan-4:A-162/A-163, A-020.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `encabezados`;
  `sondas-p2p-20261218.json`.
- Entrada propuesta: **H-arreglo-01**.

### S1-22. La respuesta del handshake es el comando 1001 — verificado

- 103 conexiones con tráfico, 103 pedidos 1001 (uno por conexión, con
  `node_data`+`payload_data`), 96 respuestas 1001 capturadas (en 7 conexiones no se
  capturó respuesta — cierre temprano; ver Observaciones). La respuesta repite el
  comando 1001. Filas A-042, A-043.
- Entrada propuesta: **H-peer-01** (incluye «una vez por conexión»).

### S1-23. Respuesta 1001: node_data + payload_data + local_peerlist_new — verificado

- 96/96 respuestas con claves raíz `{local_peerlist_new, node_data, payload_data}`;
  `local_peerlist_new` es un arreglo de objetos (variantes de claves observadas:
  `{adr,id}`, `{adr,id,rpc_port}`, `{adr,id,pruning_seed}`,
  `{adr,id,pruning_seed,rpc_port}`, `{adr,id,pruning_seed,rpc_credits_per_hash}`).
  «Opcional» (A-045 `[]O`) no contradicho: monerod siempre la incluyó en estas
  capturas. Filas A-045, A-072, A-034, plan-4:A-043.
- Entrada propuesta: **H-peer-01**.

### S1-24. 1002 en ambos sentidos; la respuesta incluye local_peerlist_new — verificado

- Ambos sentidos observados: nodo→monerod 247 pedidos / 247 respuestas;
  monerod→nodo 322 pedidos / 247 respuestas (75 sin respuesta capturada).
- Respuestas de monerod: `payload_data` siempre + `local_peerlist_new` opcional —
  210/247 con 1–198 entradas, 37/247 omiten la clave. Filas A-049, A-073, plan-4:A-046.
- Entrada propuesta: **H-timed-01**.

### S1-26. Ping: cuerpo vacío; status "OK" + peer_id u64 — verificado

- Sonda viva: ping con sección epee vacía (10 bytes, la convención del plan) → código 1,
  `status` string "OK", `peer_id` uint64 (igual al del handshake). Con cuerpo de 0
  bytes → código −1. Filas A-052, A-054, A-074, A-043, plan-4:A-049.
- Evidencia: `sondas-p2p-20261218-b.json`.
- Entrada propuesta: **H-admin-01**.

### S1-27. 1007: cuerpo vacío; support_flags u32 — verificado

- Sonda viva: 1007 con sección vacía → código 1, `support_flags` uint32 = 1.
  Filas A-075, plan-3:A-047, plan-4:A-052. Evidencia: `sondas-p2p-20261218-b.json`.
- Entrada propuesta: **H-admin-01**.

### S1-29. 2002: txs + relleno `_` + dandelionpp_fluff — verificado

- 1761 2002 de monerod: claves `{txs, _}` en 1761/1761 — `txs` arreglo de strings
  (blobs), `_` string de relleno. `dandelionpp_fluff` nunca escrito (opcional, default
  false → omitido por monerod): A-056/A-057 verificadas; A-077 es imprecisa si se lee
  como «siempre lleva dandelionpp_fluff» (el campo es opcional y monerod lo omite).
- Entrada propuesta: **H-aviso-01**.

### S1-30. 2003/2006 como notificación saliente — parcial

- 2006 saliente ✓ en ambas direcciones: 60 del nodo + 24 de monerod, todas flags=1 /
  resp=0 (notificación). 2003 saliente ✓ sólo desde el nodo (1827, flags=1/resp=0);
  monerod no envió ningún 2003 — la lectura «monerod envía 2003» (fila de revisión) no
  está soportada por las capturas. Filas A-060, A-069.
- Entradas propuestas: **H-cadena-01** (2006), **H-cadena-02** (2003), **H-flags-01**.

### S1-32. 2006: block_ids + prune=false; responde 2007 — parcial (fila refutada)

- Estructura ✓: 2006 = `block_ids` (string H*) + `prune` (bool, tipo epee 11); responde
  2007 (60 respuestas a los 60 pedidos del nodo; 2007 con campos de cadena verificados
  en S1-33/H-sync).
- Fila «monerod manda prune=false en su 2006» (A-070) **refutada**: los 24 2006 de
  monerod llevan `prune=true` (byte 1) — consistente con un nodo podado que declara su
  estado; los 60 del nodo-generado llevan `prune=false` (byte 0).
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2006_por_direccion`,
  `2006_monerod_detalle`.

### S1-34. 2008: b + current_blockchain_height; txs subconjunto — parcial

- `b` (block_complete_entry) + `current_blockchain_height` en 1261/1261 2008 ✓
  (filas A-082, plan-4:A-066). «Notificación entrante» ✓: todos al_cliente, flags=1/resp=0.
- «Normalmente sin txs» ✓: 187/187 anuncios espontáneos sin `txs`. «Subconjunto
  incompleto» (A-078/A-087): las respuestas a 2009 llevan exactamente las txs pedidas
  (1074/1074); un subconjunto propio no se observó.
- Matiz de `current_blockchain_height` (H-sync-15): en anuncios frescos = altura del
  bloque + 1 (217 casos con delta +1); en respuestas a 2009 el cbc refleja el estado al
  responder (1033 con delta > 1 hasta +1009, 10 con delta 0, 1 con delta −1008 — caso
  aislado en `nodo-ing-inversa-high-r1` c11, no explicado). H-sync-15 sigue valiendo
  para el anuncio fresco; el enunciado no generaliza a respuestas tardías.
- Evidencia: `resumen-escaneo-m5-20261218.json` → `2008_fluffy`,
  `2008_delta_altura_menos_altura_bloque`.
- Entrada propuesta: **H-fluffy-01** (el matiz de cbc queda como observación).

### S1-44. H*/U* como string concatenado — parcial

- U* ✓: `m_block_weights` de 2007 con len/8 == n_ids en 60/60 (u64 LE). H* ✓: todos los
  strings de ids (2003/2006/2009/2007) múltiplos de 32. Filas A-039, A-110, A-111,
  A-128, plan-4:A-129/A-130.
- A-131 («si el largo no es múltiplo de 32/8 el mensaje es inválido») es regla de
  lectura → regtest, fuera de este lote.
- Entrada propuesta: **H-cadena-03**.

### S1-48. adr: type 1 = IPv4, type 2 = IPv6 — verificado

- Entradas de peerlist del handshake de mainnet: type 1 con `m_ip` (u32, 4 bytes LE) +
  `m_port` (u16); type 2 con `addr` (string de 16 bytes) + `m_port`. Ambos tipos
  observados. Filas A-140, A-141, A-064, plan-4:A-085/A-086.
- Entrada propuesta: **H-peer-02**.

### S2-06. bool escrito como 00/01 — verificado (menor)

- monerod escribe bools como 00/01: `prune` en 2003/2006 (bytes 0 y 1 observados),
  `pruned: true` (01) en la sonda podada. La regla de lectura «≠0 es verdadero»
  (A-102) es de aceptación → regtest. Refina H-epee-08; no se propone hecho nuevo.

### S3-11. peerlist_entry: last_seen, pruning_seed, rpc_credits_per_hash — parcial

- Observados en entradas de peerlist: `pruning_seed` (u32) y `rpc_credits_per_hash`
  (u32) ✓ (variantes de S1-23). `last_seen` (i64, opcional): nunca escrito por monerod
  en las capturas — no verificable desde ellas (la fuente Cuprate lo documenta).
  Filas A-138, A-065, A-066, A-144, plan-4:A-084.
- Entrada propuesta: **H-peer-01** (variantes observadas; `last_seen` queda sin hecho).

### S4-02. Un 1002 recibido se contesta con peerlist vacía — verificado

- El nodo-generado respondió los 322 1002 de monerod con `payload_data` propio y
  peerlist vacía en todas las respuestas capturadas (320): 137 con `local_peerlist_new:
  []` explícito y 183 omitiendo la clave; ninguna con entradas (0). monerod accepta
  ambas formas sin cortar. Fila A-145.
- Matiz: monerod de referencia sí responde con peerlist propia (210/247 con 1–198
  entradas) — A-145 describe el comportamiento del nodo bajo prueba/implementación
  simple, no el de monerod.
- Entrada propuesta: **H-timed-01** (compartida con S1-24).

## Observaciones (fuera de veredictos)

1. **Anomalía F23** (`nodo-ing-inversa-high-r1` c2, 04:00:10.234): el nodo-generado
   envió un frame con comando 2002, flags=1/resp=0, tamaño 92, cuyo cuerpo **no es epee
   válido** (`ErrorEpee: datos truncados en 20`); contiene las strings `blocks`/`prune`
   (forma de 2003). Es un paquete mal formado del nodo bajo prueba (bug de
   serialización), no un artefacto de captura: el stream resincroniza después. monerod
   no cortó la conexión; 11 s después inició un 1002 y un 2006 de re-checado de cadena
   (32 ids, prune=true). No afecta ningún veredicto de este lote (todos los hechos de
   monerod son independientes de ese frame).
2. **Handshake sin respuesta capturada**: 103 pedidos 1001 vs 96 respuestas capturadas
   (7 conexiones cerradas temprano o captura incompleta del handshake).
3. **2006 de monerod** (24, todos 32 ids, prune=true, terminan en génesis): ocurren en
   plena corrida como re-checado del estado de cadena del par (caso típico: invhigh c2,
   tras el paquete mal formado). El nodo-generado sólo respondió 2 de 24 con 2007.
4. **Cobertura**: el escaneo inicial cubrió 70 de 108 archivos; se re-escanearon los 38
   faltantes (34 de `nodo-ing-inversa-low-r1`) y todos los números de este informe y del
   archivo de evidencia son de cobertura completa (9271 mensajes).

## Entradas de clave propuestas (estado `propuesto`; no escritas en `clave.yaml`)

Formato: `id` — enunciado — valor — evidencia — `verificado_en: mainnet` — origen:
`afirmacion`. Tema de cada id sin colisión con los 142 hechos de `clave.yaml` ni con los
ids propuestos por otros lotes (`verificacion-docs-*`, `verificacion-regtest`).

1. **H-frag-01** — En clearnet monerod no fragmenta los mensajes Levin: 0 tramas con
   flags 4|8 en 9271 mensajes (108 conexiones M5); ningún cuerpo > 100 MB.
   — valor: `fragmentos_clearnet: 0` — evidencia: capturas M5
   (`resumen-escaneo-m5-20261218.json` → `encabezados`).
2. **H-flags-01** — Notificaciones (2001–2009): flags=1 y have_to_return_data=0;
   pedidos administrativos: flags=1/resp=1; respuestas: flags=2/resp=0.
   — evidencia: `resumen-escaneo-m5-20261218.json` → `encabezados`.
3. **H-omit-01** — monerod omite contenedores vacíos y opcionales con default: `txs`
   ausente en entradas 2004 de bloques sin txs (1567) y en anuncios 2008 espontáneos
   (187/187); `local_peerlist_new` ausente en 37/247 respuestas 1002; `pruned`/
   `block_weight` ausentes en modo completo; acepta peerlist vacía explícita u omitida.
   — evidencia: `resumen-escaneo-m5-20261218.json` → `2004`, `2008_fluffy`, `1002`.
4. **H-bce-01** — block_complete_entry modo completo: `block` (string, blob completo,
   requerido) + `txs` opcional (arreglo de blobs completos de tx no coinbase; conteo
   == hashes del bloque en 34556/34556; blobs 1503–143767 B, nunca 32 B); `pruned`
   (false) y `block_weight` (0) omitidos.
   — evidencia: `resumen-escaneo-m5-20261218.json` → `2004`.
5. **H-bce-02** — block_complete_entry modo podado (pedido con prune=true):
   `{block: string, block_weight: u64, pruned: true, txs: [{blob: string (parte base),
   prunable_hash: string de 32 bytes}]}`; con prune=false y ids podados monerod cierra
   la conexión sin responder.
   — evidencia: `sonda-tipos-podados-20261218.json`, `sondas-p2p-20261218-b.json`,
   `sonda-prune-false-corte-20261218.json`.
6. **H-var-01** — El varint epee se escribe siempre con tamaño mínimo: 0 no mínimos en
   9271 mensajes. — evidencia: escaneo completo (`escanear.py`).
7. **H-fluffy-01** — Anuncios 2008 espontáneos de monerod siempre sin `txs` (187/187,
   clave ausente); el 2008 que responde a un 2009 lleva exactamente las txs pedidas
   (1074/1074); todo 2009 recibe un 2008 con ese hash en la conexión (0 sin respuesta).
   — evidencia: `resumen-escaneo-m5-20261218.json` → `2008_fluffy`, `2009`.
8. **H-cadena-01** — Las listas de ids de 2006 terminan en el génesis (60/60 del nodo,
   24/24 de monerod); el tamaño varía (2–24 según la base conocida); los 2006 de
   monerod (32 ids, prune=true) son re-checados de cadena en plena corrida.
   — evidencia: `resumen-escaneo-m5-20261218.json` → `2006_por_direccion`.
9. **H-cadena-02** — Pedidos de bloques en lotes de 20 ids (1773×20, 4×50) con cola
   remanente de 1–19 ids (re-pedidos de missed_ids); secuencia 20→3 observada como cola
   de una descarga de 1003 ids. Tráfico del nodo-generado (base-monero parcheada);
   monerod de referencia no pidió bloques en las capturas.
   — evidencia: `resumen-escaneo-m5-20261218.json` → `2003_*`.
10. **H-cadena-03** — H*/U* viajan como un único string epee: ids de 32 B concatenados
    (múltiplo de 32 en todos los strings de ids); u64 LE de 8 B (`m_block_weights`:
    len/8 == n_ids en 60/60).
    — evidencia: `resumen-escaneo-m5-20261218.json` → `2007`, extracciones 2003/2006/2009.
11. **H-timed-01** — 1002 (TIMED_SYNC) en ambos sentidos; la respuesta lleva
    `payload_data` + `local_peerlist_new` opcional: monerod la incluye con 1–198
    entradas (210/247) u omite (37/247); el nodo-generado responde con peerlist vacía
    (137 explícita `[]`, 183 omitida, 0 con entradas) y monerod la acepta.
    — evidencia: `resumen-escaneo-m5-20261218.json` → `1002`.
12. **H-peer-01** — El handshake (1001) se pide una vez por conexión con
    `node_data`+`payload_data`; la respuesta es comando 1001 con
    `node_data`+`payload_data`+`local_peerlist_new` (96/96), arreglo de objetos con
    variantes de claves `{adr,id}(,rpc_port)(,pruning_seed)(,rpc_credits_per_hash)`;
    `last_seen` nunca escrito.
    — evidencia: capturas M5 (`resumen-escaneo-m5-20261218.json` → `1001`).
13. **H-peer-02** — En `adr`, type 1 = IPv4 (`m_ip` u32 LE + `m_port` u16); type 2 =
    IPv6 (`addr` string de 16 bytes + `m_port`). Ambos observados en peerlists de
    mainnet. — evidencia: capturas M5 (handshakes).
14. **H-aviso-01** — 2002 (NOTIFY_NEW_TRANSACTIONS) de monerod: claves `{txs, _}` en
    1761/1761 — `txs` arreglo de strings (blobs), `_` string de relleno;
    `dandelionpp_fluff` opcional, nunca escrito por monerod.
    — evidencia: `resumen-escaneo-m5-20261218.json` → `2002`.
15. **H-arreglo-01** — La respuesta administrativa repite el comando del pedido; éxito:
    flags=2, resp=0, return_code=1; cuerpo de 0 bytes en 1003/1007 (sección epee
    inválida) → return_code −1. — evidencia: capturas + `sondas-p2p-20261218.json`.
16. **H-admin-01** — Ping (1003) y 1007 se piden con sección epee vacía (10 bytes);
    la respuesta de ping lleva `status` "OK" y `peer_id` u64; la de 1007 lleva
    `support_flags` u32 (=1); un 1007 enviado antes de la respuesta 1001 es respondido
    y la conexión se mantiene. — evidencia: `sondas-p2p-20261218-b.json`.