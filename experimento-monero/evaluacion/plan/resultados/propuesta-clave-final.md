# Propuesta de clave final — fusión de los 4 lotes M5

> Estado posterior (2026-12-19): esta propuesta fue aprobada y aplicada en la clave v2;
> los estados `propuesto` y las decisiones pendientes que describe abajo corresponden al
> paquete histórico del 2026-12-18. La clave vigente y los juicios finales están en
> `../clave.yaml` y `../juicios/`.

Paquete consolidado de entradas de clave propuestas para el experimento M5, fusionado a
partir de: `resultados/propuestas-clave.md` (65 entradas, 4 lotes documentales),
`resultados/verificacion-regtest.md` (28), `resultados/verificacion-rpc.md` (22) y
`resultados/verificacion-p2p.md` (16). Trabajo de fusión y organización: no se decidió
contenido de fondo. No se modificaron `clave.yaml`, `juicios/`, `planes/`,
`afirmaciones/` ni los informes de verificación. Las entradas quedan `estado: propuesto`
hasta que el tesista las congele (paso 6). Fecha de la fusión: 2026-12-18.

## (i) Resumen

- **131 entradas únicas**: docs 65, regtest 28, rpc 22, p2p 16.
- **0 fusiones por contenido entre lotes**: chequeo programático de similitud de enunciados
  (Jaccard > 0,45 entre todos los pares de lotes) no arrojó ningún par candidato; las
  materias solapadas son de alcance distinto (ver puntos 1–3 y 9 de decisiones y la sección (iv)).
  La única colisión de id entre lotes fue la conocida `H-id-14` (regtest vs rpc) con contenido distinto.
- **1 colisión resuelta**: `H-id-14` de rpc (muestra de ids/hashes en orden original,
  sección 6) fue renumerada a **H-id-15**; regtest conserva `H-id-14` (validación de
  `submit_block`, sección 9). Verificado programáticamente: ningún otro id propuesto choca
  con los 142 hechos de `clave.yaml` ni entre lotes, y no hay duplicados internos por lote.
- **Estado de revisión** (clasificación de este paquete):
  - `lista-para-aprobar`: **96** (verificación completa, documental o contra nodos)
  - `pendiente-cotejo`: **7** (marcadas por los lotes para cotejo contra nodos antes de congelar: H-tx-20, H-tx-24, H-tx-13, H-tx-22, H-emision-03, H-emision-01, H-emision-02)
  - `matizada`: **28** (el dato central verificó con matices; el matiz se lista en cada entrada y el tesista decide aprobar con matiz o posponer)
- **Filas a decidir**: 608 filas distintas (`plan-N:A-XXX`, con rangos y listas
  expandidos) decidirían por las 131 entradas; 0 identificadores ambiguos (las A-XXX sin
  prefijo de plan del informe p2p fueron resueltas con los prefijos de
  `sin-clave-clusterizado.md`). Desglose por lote: docs 285 (coincide con el conteo de su
  informe), regtest 159, rpc 73, p2p 91
  (la unión entre lotes no tiene filas compartidas: cada lote verificó grupos disjuntos).
  Algunas filas están marcadas parcial/refutada dentro del campo filas de la entrada:
  siguen siendo filas que la entrada decide, en un sentido o en otro.
- **Puntos de decisión para el tesista**: 26 (sección (iii)).
- Campos transcritos tal cual del lote de origen; los únicos cambios de la fusión son la
  renumeración H-id-14→H-id-15 (rpc) y, de la consolidación documental previa, la
  normalización de la grafía de `estado` (`pendiente`/`propuesta` → `propuesto`).

## (ii) Entradas por tema

Orden dentro de cada tema: id final. «Lote» indica el origen y, entre paréntesis, el grupo
de origen del lote documental. Los campos `enunciado`, `valor` y `evidencia` se transcriben
del informe de origen.

### Tema 1 — Framing Levin y mensajes P2P (18)

#### H-admin-01
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: Ping (1003) y 1007 se piden con sección epee vacía (10 bytes); la respuesta de ping lleva status «OK» y peer_id u64; la de 1007 lleva support_flags u32 (=1); un 1007 enviado antes de la respuesta 1001 es respondido y la conexión se mantiene.
- valor: cuerpo vacío 10 B; status OK + peer_id; support_flags u32
- evidencia: sondas-p2p-20261218-b.json; grupos S1-26, S1-27, S4-14
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-26: plan-1:A-052, plan-1:A-054, plan-2:A-074, plan-3:A-043, plan-4:A-049; S1-27: plan-2:A-075, plan-3:A-047, plan-4:A-052; S4-14 (parcial): plan-2:A-152, plan-4:A-158
- nota: S4-14 parcial: «sólo los pares viejos» y «una sola vez» no son observables con estas capturas (no hay pares viejos en el tráfico); sólo queda la parte verificada (1007 antes de la respuesta 1001 es respondido).

#### H-arreglo-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: La respuesta administrativa repite el comando del pedido; éxito: flags=2, resp=0, return_code=1; return_code negativo en el error confirmado en el caso concreto (−1 al enviar cuerpo de 0 bytes en 1003/1007, cuerpo epee inválido); el caso general queda como H-hs-19.
- valor: repite comando; rc 1 éxito, −1 cuerpo inválido
- evidencia: capturas + sondas-p2p-20261218.json; grupo S1-09
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-09: plan-1:A-030, plan-2:A-027, plan-2:A-143, plan-4:A-162, plan-4:A-163, plan-2:A-020

#### H-aviso-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: 2002 (NOTIFY_NEW_TRANSACTIONS) de monerod: claves {txs, _} en 1761/1761 — txs arreglo de strings (blobs), _ string de relleno; dandelionpp_fluff opcional, nunca escrito por monerod (default false → omitido).
- valor: {txs, _}; dandelionpp_fluff opcional omitido
- evidencia: resumen-escaneo-m5-20261218.json → 2002; grupo S1-29
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-29: plan-3:A-056, plan-3:A-057 (verificadas), plan-2:A-077 (imprecisa si se lee «siempre lleva dandelionpp_fluff»)

#### H-bce-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: block_complete_entry modo completo: block (string, blob completo, requerido) + txs opcional (arreglo de blobs completos de tx no coinbase; conteo == hashes del bloque en 34556/34556; blobs 1503–143767 B, nunca 32 B); pruned (false) y block_weight (0) omitidos por monerod.
- valor: block + txs opcionales; defaults omitidos
- evidencia: resumen-escaneo-m5-20261218.json → 2004; grupos S1-38, S1-39
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-38: plan-1:A-083..086, plan-2:A-067, plan-3:A-095/096, plan-4:A-087/088/091; S1-39: plan-1:A-087, plan-2:A-069, plan-4:A-089

#### H-bce-02
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: block_complete_entry modo podado (pedido con prune=true): {block: string, block_weight: u64, pruned: true, txs: [{blob: string (parte base), prunable_hash: string de 32 bytes}]}; con prune=false y ids podados monerod cierra la conexión sin responder.
- valor: {block, block_weight, pruned: true, txs: [{blob, prunable_hash 32B}]}
- evidencia: sonda-tipos-podados-20261218.json, sondas-p2p-20261218-b.json, sonda-prune-false-corte-20261218.json; grupo S1-40
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-088, plan-2:A-071, plan-3:A-097, plan-4:A-090

#### H-cmd-13
- lote: docs (docs-1, S1-19) · sección (lote): 1 · **revisión: lista-para-aprobar**
- enunciado: Los comandos se agrupan en dos bases: la base P2P (administración) parte de 1000 y la del protocolo de bloques (cryptonote) de 2000; el documento de Levin los enumera 1001–1007 y 2001–2009.
- valor: base 1000 (P2P/admin), base 2000 (bloques/cryptonote)
- evidencia: corpus/documentos/monero-levin-protocol.md — «P2P (Admin) Commands» (1001 Handshake … 1007 Support Flags) y «Cryptonote Protocol Commands» (2001 New Block … 2009 Request Fluffy Missing TX)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-035

#### H-cmd-14
- lote: docs (docs-1, S1-28 (+ fila de S5-07)) · sección (lote): 1 · **revisión: lista-para-aprobar**
- enunciado: El anuncio de bloque nuevo sin fluffy es el comando 2001 (NOTIFY_NEW_BLOCK, notificación), con cuerpo b (block complete entry) y current_blockchain_height (u64); monerod anuncia los bloques nuevos con 2008.
- valor: 2001 = NOTIFY_NEW_BLOCK {b, current_blockchain_height}
- evidencia: corpus/documentos/cuprate-monero-book.md — «### Notify New Block … ID: `2001`» (campos b, current_blockchain_height); corpus/documentos/monero-levin-protocol.md — «(`2001` Notification) New Block»; clave H-cmd-09 (monerod anuncia con 2008)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-057, plan-1:A-058, plan-2:A-040, plan-2:A-076, plan-3:A-050, plan-3:A-051, plan-4:A-053, plan-4:A-054, plan-2:A-187
- nota: fila parcial: plan-3:A-052 (el campo hop u32 opcional no está documentado en el corpus); plan-2:A-187 agregada con nota (ver decisión 6).

#### H-cmd-15
- lote: docs (docs-1, S1-35) · sección (lote): 1 · **revisión: lista-para-aprobar**
- enunciado: El pedido de transacciones faltantes (2009, NOTIFY_REQUEST_FLUFFY_MISSING_TX) lleva block_hash (string de 32 bytes), current_blockchain_height (u64) y missing_tx_indices (un string con los u64 concatenados, «the indices of the needed txs in the block»); la respuesta normal es otro 2008 con las txs pedidas.
- valor: 2009 {block_hash, current_blockchain_height, missing_tx_indices} → respuesta 2008
- evidencia: corpus/documentos/cuprate-monero-book.md — tabla «Notify Request Fluffy Missing Tx … ID: `2009`» y cap. «New Block»; corpus/documentos/monero-levin-protocol.md — «(`2009` Notification) Request Fluffy Missing TX»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-079, plan-1:A-080, plan-3:A-089, plan-3:A-091, plan-4:A-068
- nota: fila parcial: plan-2:A-047 («no se usa» no es documental; el número y el tipo sí).

#### H-flags-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: Notificaciones (2001–2009): flags=1 y have_to_return_data=0; pedidos administrativos (1001/1002): flags=1/resp=1; respuestas: flags=2/resp=0. Los 2006 salientes de monerod y del nodo van flags=1/resp=0 (notificación).
- valor: notif flags=1/resp=0; admin flags=1/resp=1; respuesta flags=2/resp=0
- evidencia: resumen-escaneo-m5-20261218.json → encabezados; grupos S1-15, S1-30
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-031 (S1-15); plan-3:A-060, plan-3:A-069 (S1-30, parcial — la parte 2003 también decide H-cadena-02)

#### H-fluffy-01
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: Anuncios 2008 espontáneos de monerod siempre sin txs (187/187, clave ausente, incluso en bloques con 45–107 txs); el 2008 que responde a un 2009 lleva exactamente las txs pedidas (1074/1074); todo 2009 recibe un 2008 con ese hash en la conexión (0 sin respuesta).
- valor: anuncios sin txs; respuesta 2009 = txs pedidas
- evidencia: resumen-escaneo-m5-20261218.json → 2008_fluffy, 2009; grupos S1-34, S5-08
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-34 (parcial): plan-1:A-078, plan-2:A-082, plan-3:A-085, plan-3:A-087, plan-4:A-066; S5-08: plan-2:A-188, plan-4:A-183
- nota: S1-34 parcial: «subconjunto propio incompleto» no se observó (las respuestas a 2009 llevan exactamente las txs pedidas, 1074/1074); el matiz de current_blockchain_height en respuestas tardías (delta hasta +1009, un caso −1008 no explicado) queda como observación.

#### H-frag-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: En clearnet monerod no fragmenta los mensajes Levin: 0 tramas con flags 4|8 en 9271 mensajes (108 conexiones M5); ningún cuerpo > 100 MB.
- valor: fragmentos_clearnet: 0
- evidencia: capturas M5 (resumen-escaneo-m5-20261218.json → encabezados); grupos S1-15
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-033, plan-4:A-024 (S1-15)

#### H-levin-11
- lote: docs (docs-1, S1-49) · sección (lote): 1 · **revisión: lista-para-aprobar**
- enunciado: El encabezado Levin no incluye identificador de petición ni bit de sólo descarga; los campos son firma, largo, espera de respuesta, comando, código de retorno, flags (bits Q, S, B, E; el resto reservado) y versión.
- valor: sin request-id; flags sólo Q/S/B/E
- evidencia: corpus/documentos/monero-levin-protocol.md — secciones «Header», «Signature», «Length», «Expect Response», «Command», «Return Code», «Flags» (Q/S/B/E) y «Version»; corpus/documentos/cuprate-monero-book.md — tabla de campos del encabezado y tabla de bits de Flags
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-030, plan-1:A-129

#### H-levin-12
- lote: regtest · sección (lote): 1 · **revisión: matizada**
- enunciado: Fragmentación Levin: marcadores 4=BEGIN, 0=continuación, 8=END; BEGIN|END (12) a la vez = trama de ruido que se salta sin respuesta ni corte. El reensamblado concatena cuerpos hasta END y procesa el mensaje con su encabezado Levin interno; el padding externo se descarta. El receptor no exige command 0 ni htrd=0 en el envoltorio (acepta command ≠ 0 y htrd=1); monerod no fragmenta como emisor en regtest.
- valor: BEGIN=4, CONT=0, END=8, dummy=BEGIN|END; envoltorio no estricto
- evidencia: evidencia-regtest/m5-levin.json#frag_ping (frag2/frag3/con_padding/command_no_cero/htrd_1 respondidos; ruido_command_0/5555 ignorados); fuente levin_base.h:79-82, levin_protocol_handler_async.h:469-495
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-10: plan-1:A-021..024, plan-2:A-023, plan-3:A-017/018/022..025, plan-4:A-014/020/021; S1-11: plan-1:A-035..037, plan-2:A-033, plan-3:A-026/027; S1-12 parcial: plan-3:A-021 (como descripción del formato); S1-13 parcial: plan-1:A-034 (como descripción); S1-14: plan-2:A-032
- nota: grupos S1-12/S1-13 parciales: el receptor NO exige command 0 ni htrd=0 en envoltorios de fragmento (acepta command ≠ 0 y htrd=1); las filas quedan como descripción del formato, no como requisito. monerod no fragmenta como emisor en regtest (no observable).

#### H-levin-13
- lote: regtest · sección (lote): 1 · **revisión: matizada**
- enunciado: Límite de tamaño Levin: al parsear el encabezado, monerod cierra si m_cb > min(max_packet_size, get_max_bytes(comando)); max_packet_size = 262144 pre-handshake (LEVIN_INITIAL_MAX_PACKET_SIZE) y 100000000 post-handshake (LEVIN_DEFAULT_MAX_PACKET_SIZE). Límites por comando (connection_context.cpp): 1001/1002→65536, 1003/1007→4096, 2003→2MB, 2006→512KB, 2007/2010→4MB, 2008/2001/2004/3000→128MB, 2009→1MB, resto sin límite. El buffer de reensamblado de fragmentos también se corta al superar max_packet_size (~100.6MB observados).
- valor: cb > min(262144|100000000, por-comando) → cierre
- evidencia: evidencia-regtest/m5-levin.json#limite_pre_handshake (2006: 262144 ok/262145 corte; 1001: 65536 ok/65537 corte), #limite_post_handshake (2001: 100000000 ok/100000001 corte 0.51s), #limite_fragmentos (cierre 1.9s); fuente levin_base.h:76-77, connection_context.cpp:37-71, levin_protocol_handler_async.h:422-430,617-626
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-16: plan-2:A-034; S1-17: plan-2:A-028/169, plan-4:A-023/177/339; S1-18: plan-2:A-029, plan-4:A-176 (con el matiz por comando)
- nota: S1-18 verificado con matiz: 262 144 es la cota global pre-handshake; el límite efectivo por comando es min(262144, tabla por comando) y puede ser menor (1001/1002→65536; 1003/1007→4096).

#### H-levin-14
- lote: regtest · sección (lote): 1 · **revisión: matizada**
- enunciado: Comando desconocido: monerod responde un invoke con el mismo command, return_code −6 (LEVIN_ERROR_CONNECTION_HANDLER_NOT_DEFINED) y cuerpo vacío (cb=0, no una sección raíz de 10 bytes); una notificación a comando desconocido se ignora sin respuesta ni corte.
- valor: invoke desconocido → mismo command, −6, cb=0
- evidencia: evidencia-regtest/m5-levin.json#comando_desconocido (1099 y 999999 → −6 cb=0; notify 1098 ignorado, vida_despues true)
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-146/147, plan-2:A-051/052, plan-3:A-099, plan-4:A-073/074/167 (núcleo verificado; el «cuerpo de 10 bytes» de los enunciados que lo incluyan, refutado)
- nota: S1-21 parcial: el núcleo verifica (mismo command, −6, cb=0); el detalle «sección raíz de 10 bytes» está refutado (monerod no manda cuerpo alguno).

#### H-levin-15
- lote: regtest · sección (lote): 1 · **revisión: matizada**
- enunciado: have_to_return_data (byte 16 del encabezado): monerod escribe 0 en respuestas y en notificaciones (incluido 2006, enviado vía post_notify aunque espere 2007) y 1 en invokes (1002 vía async_invoke_remote_command2); al leer trata 0 como falso y cualquier otro byte como verdadero. El cruce pedido/respuesta de los 2xxx se hace por el estado de la conexión, no por htrd.
- valor: escritura: 0 rsp/notif, 1 invoke; lectura: 0=falso, ≠0=verdadero
- evidencia: evidencia-regtest/m5-levin.json#htrd (0x00 sin respuesta; 0x02/0xff responden), #admin_pre_handshake#comandos_recibidos (rsp htrd=0; 2006 htrd=0; 1002 htrd=1); fuente levin_protocol_handler_async.h:552, cryptonote_protocol_handler.inl:278/741, net_node.inl:1272
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-011, plan-2:A-013, plan-4:A-009
- nota: S1-43 verificado con matiz: 2006 es un «pedido» que espera 2007 pero se manda como notificación (htrd=0); el cruce pedido/respuesta de los 2xxx se hace por el estado de la conexión, no por htrd.

#### H-omit-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: monerod omite contenedores vacíos y opcionales con default: txs ausente en entradas 2004 de bloques sin txs (1567) y en anuncios 2008 espontáneos (187/187); local_peerlist_new ausente en 37/247 respuestas 1002; pruned/block_weight ausentes en modo completo; acepta peerlist vacía explícita u omitida (lista omitida ≡ lista vacía).
- valor: contenedores vacíos/opcionales omitidos; omitida ≡ vacía
- evidencia: resumen-escaneo-m5-20261218.json → 2004, 2008_fluffy, 1002; grupos S1-31, S1-41
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-132, plan-4:A-133 (S1-31); plan-3:A-098 (S1-41); plan-3:A-067 el caso no ocurrió (0 respuestas 2004 sin blocks)

#### H-timed-01
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: 1002 (TIMED_SYNC) en ambos sentidos; la respuesta lleva payload_data + local_peerlist_new opcional: monerod la incluye con 1–198 entradas (210/247) u omite (37/247); el nodo-generado responde con peerlist vacía (137 explícita [], 183 omitida, 0 con entradas) y monerod la acepta.
- valor: payload_data + peerlist opcional; ambas formas aceptadas
- evidencia: resumen-escaneo-m5-20261218.json → 1002; grupos S1-24, S4-02
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-24: plan-1:A-047, plan-1:A-048, plan-1:A-049, plan-2:A-073, plan-3:A-037, plan-4:A-046; S4-02: plan-1:A-145
- nota: matiz de S4-02: la respuesta con peerlist vacía describe el comportamiento del nodo bajo prueba/implementación simple, no el de monerod (que sí responde con peerlist propia, 210/247 con 1–198 entradas).

### Tema 2 — Portable storage (epee) y varints (7)

#### H-cadena-03
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: H*/U* viajan como un único string epee: ids de 32 B concatenados (múltiplo de 32 en todos los strings de ids de 2003/2006/2009/2007); u64 LE de 8 B (m_block_weights: len/8 == n_ids en 60/60).
- valor: string concatenado; múltiplos de 32/8
- evidencia: resumen-escaneo-m5-20261218.json → 2007, extracciones 2003/2006/2009; grupo S1-44
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-44 (parcial): plan-1:A-039, plan-1:A-110, plan-1:A-111, plan-2:A-053, plan-2:A-128, plan-4:A-129, plan-4:A-130; plan-4:A-131 (regla de lectura → regtest)
- nota: S1-44 parcial: U* ✓ y H* ✓; la regla de lectura «si el largo no es múltiplo de 32/8 el mensaje es inválido» (A-131) queda para regtest.

#### H-epee-15
- lote: docs (docs-1, S2-08) · sección (lote): 2 · **revisión: lista-para-aprobar**
- enunciado: Los blobs de bloques y transacciones viajan dentro de epee como strings opacos (bytes), pero su contenido usa el formato binario de bloque/tx (varints etc., specs CryptoNote), no la serialización epee.
- valor: blob binario dentro de un string epee
- evidencia: corpus/documentos/monero-portable-storage.md — «There is no specific encoding enforced, and in fact, many times binary blobs are stored as these strings»; corpus/documentos/cuprate-monero-book.md — Block Complete Entry (block: «bytes (epee string)», «The block blob»); corpus/documentos/cryptonote-cns004-transactions.md — Tabla 3.1 (formato binario de tx)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-112

#### H-epee-17
- lote: regtest · sección (lote): 2 · **revisión: lista-para-aprobar**
- enunciado: Marcas de tipo de portable storage (SERIALIZE_TYPE_*): 1=int64, 2=int32, 3=int16, 4=int8 (complemento a dos, little-endian, 8/4/2/1 bytes), 5=u64, 6=u32, 7=u16, 8=u8, 9=double (IEEE-754 binary64 LE, 8 bytes), 10=string, 11=bool, 12=object, 13=array; la marca de arreglo se combina con el tipo vía FLAG_ARRAY 0x80.
- valor: marcas 1-13 + FLAG_ARRAY 0x80
- evidencia: fuente portable_storage_base.h:52-66 (monerod v0.18.5.4); marcas 5/6/8 ya en la clave; rpc_port u16 observado (H-hs-23)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: S2-02: plan-1:A-096, plan-2:A-092..095, plan-3:A-110, plan-4:A-114..117; S2-03: plan-1:A-097, plan-3:A-111, plan-4:A-120; S2-04: plan-1:A-098, plan-2:A-100, plan-3:A-112, plan-4:A-122; S2-07: plan-1:A-102, plan-2:A-104, plan-3:A-116, plan-4:A-126/128 (la marca; el matiz de «arreglos anidados» de plan-4 queda como descripción de formato)

#### H-epee-18
- lote: regtest · sección (lote): 2 · **revisión: matizada**
- enunciado: Varint CryptoNote (u64, src/common/varint.h): a lo sumo 10 bytes, valor < 2^64; en el décimo byte el valor debe ser 0 o 1 (si no EVARINT_OVERFLOW); un byte 0x00 que no es el primero es representación no canónica (EVARINT_REPRESENT, p. ej. 80 00); un varint de un byte vale a lo sumo 127 (7 bits por byte), no 255.
- valor: ≤10 bytes, <2^64, décimo byte 00/01, 0x00 no inicial = error, 1 byte ≤ 127
- evidencia: fuente varint.h:94-118; evidencia-regtest/m5-bloques.json#submit_block (timestamp_11_bytes → −6; timestamp_10bytes_desborde → −6; timestamp_no_minimo_8000 → −6)
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S2-11: plan-2:A-120 ✓, plan-3:A-122 ✓, plan-4:A-145 ✓, plan-1:A-163 ✓, plan-1:A-164 refutada (≤127, no ≤255); S2-12: plan-2:A-121/349/350, plan-4:A-341
- nota: S2-11 parcial: el detalle «V_b de un byte ≤ 255» está refutado (con 7 bits por byte vale ≤ 127); la fila plan-1:A-164 queda refutada.

#### H-epee-19
- lote: regtest · sección (lote): 2 · **revisión: matizada**
- enunciado: Firma o versión de portable storage inválidas dentro de una trama Levin válida: monerod responde con return_code −1 (cuerpo vacío) y NO cierra la conexión; el corte por firma inválida ocurre sólo a nivel Levin (bytes que no empiezan con la firma Levin).
- valor: PS inválida → respuesta −1, sin corte
- evidencia: evidencia-regtest/m5-levin.json#epee_tipos (firma_ps_invalida y version_ps_invalida → 1002 return_code −1, cb 0, cerrada_en null)
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-090 (parcial: inválido ✓, corte ✗)
- nota: S2-09 parcial: «mensaje inválido» ✓ (return_code −1), pero «la conexión se cierra» ✗ para errores de portable storage dentro de una trama Levin válida.

#### H-epee-20
- lote: regtest · sección (lote): 2 · **revisión: matizada**
- enunciado: Portable storage: la profundidad de anidamiento de secciones tiene límite 100 (EPEE_PORTABLE_STORAGE_RECURSION_LIMIT_INTERNAL; excederlo lanza «recursion limitation (100) exceeded»); una cantidad de elementos mayor que los bytes restantes hace fallar la lectura (el lector trackea bytes restantes; la chequeo exacta no está nombrada en la fuente).
- valor: límite de recursión 100; count > restantes → fallo de lectura
- evidencia: fuente portable_storage_from_bin.h:42,96,106-107; sonda de anidamiento no concluyente (datos sobrantes)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-131 (fuente), plan-2:A-132 (parcial)
- nota: S2-15 parcial: el lector trackea bytes restantes y falla al leer más allá del buffer; la chequeo exacta «count > restantes» no está nombrada en la fuente; sonda de anidamiento no concluyente (datos sobrantes).

#### H-var-01
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: El varint epee se escribe siempre con tamaño mínimo: 0 no mínimos en 9271 mensajes (walk estructural sobre todos los cuerpos de 2002–2009 y 1001–1002 de las 108 conexiones).
- valor: varint mínimo en toda la corrida
- evidencia: escaneo completo (escanear.py); resumen-escaneo-m5-20261218.json → totales_escaneo; grupo S2-10
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-113, plan-4:A-106

### Tema 3 — Handshake y datos de nodo (7)

#### H-hs-27
- lote: docs (docs-1, S3-10) · sección (lote): 3 · **revisión: lista-para-aprobar**
- enunciado: Las checks del receptor sobre la respuesta de handshake (y del timed sync) exigen que la peerlist tenga menos de 250 elementos («less than 250», exclusivo); una lista de exactamente 250 no pasa la check documentada.
- valor: < 250 (exclusivo)
- evidencia: corpus/documentos/cuprate-monero-book.md — «Handshake Response Checks» y «Timed Sync Response Checks»: «The number of peers in the peer list is less than `250`.»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-137

#### H-hs-28
- lote: regtest · sección (lote): 3 · **revisión: lista-para-aprobar**
- enunciado: Ejemplo: el encabezado Levin de una petición de handshake es 01 21 01 01 01 01 01 01, m_cb (u64 LE del largo del cuerpo), 01 (espera respuesta), E9 03 00 00 (comando 1001), 00 00 00 00 (código), 01 00 00 00 (flags), 01 00 00 00 (versión); la sección raíz del cuerpo tiene 2 entradas (node_data, payload_data) y su varint de cantidad es varint_epee(2) = 08.
- valor: ver evidencia
- evidencia: resultados/evidencia-regtest/m5-levin.json#handshake (el patrón se reconfirma en la tanda); evidencia/mensajes-p2p.json#handshake_enviado.crudo_hex (0121010101010101 3e01000000000000 01 e9030000 00000000 01000000 01000000, tam 318)
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-136, plan-2:A-137

#### H-hs-29
- lote: regtest · sección (lote): 3 · **revisión: lista-para-aprobar**
- enunciado: top_version en el handshake: monerod sólo lo valida cuando get_ideal_hard_fork_version(current_height − 1) >= 6; en ese caso debe coincidir con la versión ideal exacta (diferir u omitir ⇒ «process_payload_sync_data returned false, dropping connection» y corte inmediato). Con ideal < 6 (alturas tempranas) cualquier top_version vale, incluido omitido (0).
- valor: ideal(current_height−1) ≥ 6 → top_version debe igualar; ideal < 6 → sin chequeo
- evidencia: evidencia-regtest/m5-handshake.json (altura 221: 0/15/17/omitido → corte 0.0s; 16 → código 1; altura 1: omitido/0/16 aceptados); fuente cryptonote_protocol_handler.inl:440-453; cf. H-hs-26
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S3-07: plan-1:A-134, plan-2:A-141/142/161, plan-4:A-153/154/171; S3-09 refutado: plan-1:A-136 (la entrada fija la regla verificada ideal ≥ 6; ver punto de decisión)
- nota: cubre el grupo refutado S3-09 (umbral 1 009 827): la regla verificada es ideal(current_height−1) ≥ 6, no un umbral de altura; la fila plan-1:A-136 queda para el re-juicio.

#### H-hs-30
- lote: regtest · sección (lote): 3 · **revisión: lista-para-aprobar**
- enunciado: basic_node_data (node_data del handshake): network_id (uuid, POD blob), my_port u32, rpc_port u16, rpc_credits_per_hash u32, peer_id (u64), support_flags u32; rpc_port y rpc_credits_per_hash son opcionales (KV_SERIALIZE_OPT, default 0).
- valor: rpc_port u16, rpc_credits_per_hash u32, ambos opcionales
- evidencia: fuente p2p_protocol_defs.h:185-195 (monerod v0.18.5.4);rpc_port u16 aceptado por la sonda de handshake
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-117/118, plan-2:A-057, plan-3:A-130/131, plan-4:A-078/079/135

#### H-ka-16
- lote: regtest · sección (lote): 1 · **revisión: lista-para-aprobar**
- enunciado: 1007 (support_flags) también se responde sin handshake previo; monerod no invierte el handshake: nunca manda un 1001 como invitación, espera el 1001 del par (tras el cual manda su 2006 si la cadena difiere).
- valor: 1003/1007 respondidos pre-handshake; sin invitación 1001
- evidencia: evidencia-regtest/m5-levin.json#admin_pre_handshake (1003 y 1007 → código 1; monerod_envio_1001_como_invitacion false); cf. H-ka-01 (1003)
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-142/143

#### H-peer-01
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: El handshake (1001) se pide una vez por conexión con node_data+payload_data; la respuesta es comando 1001 con node_data+payload_data+local_peerlist_new (96/96), arreglo de objetos con variantes de claves {adr,id}(,rpc_port)(,pruning_seed)(,rpc_credits_per_hash); last_seen nunca escrito por monerod.
- valor: respuesta 1001 con las 3 claves raíz; peerlist de objetos
- evidencia: capturas M5 (resumen-escaneo-m5-20261218.json → 1001); grupos S1-22, S1-23, S3-11
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-22: plan-1:A-042, plan-1:A-043; S1-23: plan-1:A-045, plan-2:A-072, plan-3:A-034, plan-4:A-043; S3-11 (parcial): plan-1:A-138, plan-2:A-065, plan-2:A-066, plan-3:A-144, plan-4:A-084
- nota: S3-11 parcial: last_seen (i64, opcional) nunca fue escrito por monerod en las capturas — no verificable desde ellas (la fuente Cuprate lo documenta); queda sin hecho.

#### H-peer-02
- lote: p2p · sección (lote): — · **revisión: lista-para-aprobar**
- enunciado: En adr, type 1 = IPv4 (m_ip u32 LE de 4 bytes + m_port u16); type 2 = IPv6 (addr string de 16 bytes + m_port). Ambos tipos observados en peerlists de mainnet.
- valor: type 1 IPv4, type 2 IPv6
- evidencia: capturas M5 (handshakes); grupo S1-48
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-140, plan-1:A-141, plan-2:A-064, plan-4:A-085, plan-4:A-086

### Tema 4 — Conexión: timeouts, cortes y keepalive (5)

#### H-ka-17
- lote: regtest · sección (lote): 4 · **revisión: matizada**
- enunciado: Expulsión de pares mudos: monerod corte si ms > IDLE_PEER_KICK_TIME (240 s) o (m_expect_response && ms > NON_RESPONSIVE_PEER_KICK_TIME (20 s)) (cryptonote_protocol_handler.inl:74-75,240). Observado: par que no responde el 2006 cortado a los 24.01 s; par idle expulsado antes por score (~26 s, «dropping idle peer with negative score»), sin llegar a 240 s; los tiempos efectivos no son exactos (polling/score).
- valor: NON_RESPONSIVE 20s (m_expect_response), IDLE 240s; score corta antes (~26s)
- evidencia: evidencia-regtest/m5-tiempos.json#sync_sin_respuesta (24.01s), #idle_240 (~26s score), #inactivo_300 (44.53s); fuente cryptonote_protocol_handler.inl:74-75,240,1701; log monerod «dropping idle peer with negative score»
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S3-12: plan-2:A-148 (parcial); S4-06: plan-2:A-155/156 (parcial: constante ✓; tiempo efectivo ~24–45 s); S4-07: plan-2:A-157 (parcial: constante ✓; conducta no alcanzada)
- nota: S3-12/S4-06/S4-07 parciales: constantes ✓ (IDLE 240 s, NON_RESPONSIVE 20 s); los tiempos efectivos no son exactos (~24–45 s según el caso; el score corta antes, ~26 s).

#### H-ka-18
- lote: regtest · sección (lote): 4 · **revisión: matizada**
- enunciado: Timeouts de conexión de monerod: nueva conexión (pre-inicialización) NEW_CONNECTION_TIMEOUT_LOCAL 1200 s / REMOTE 10 s; inactividad post-init DEFAULT_TIMEOUT_MS_LOCAL 1800 s / REMOTE 300 s (abstract_tcp_server2.inl:60-63,99-113,1017); invoke timeout P2P_DEFAULT_INVOKE_TIMEOUT 120 s (cryptonote_config.h:147, net_node.inl:983). Desde IP local se observó: 320 s de silencio sin corte (coherente con local); el corte a los 8 s de un 1002 sin respuesta no corresponde al invoke timeout de 120 s.
- valor: new 1200s/10s, idle 1800s/300s, invoke 120s (local/remote)
- evidencia: evidencia-regtest/m5-tiempos2.json#muda_320s (sin corte); m5-tiempos.json#inactivo_300 (corte 8.03s tras 1002); fuente abstract_tcp_server2.inl:60-63,99-113,1017, cryptonote_config.h:147, net_node.inl:983
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S4-03: plan-2:A-134 (parcial: constante ✓ para remote; local = 1200 s); S4-04: plan-2:A-158 (10 s ✓ como constante para remote), plan-2:A-135 (5000 ms refutado: sin fuente); S4-05: plan-2:A-164, plan-4:A-161 (parcial: constante ✓ para remote); S4-08: plan-2:A-154 (constante ✓), plan-4:A-172 (parcial: el corte ocurre antes del invoke timeout)
- nota: S4-03/S4-04/S4-05/S4-08 parciales: constantes ✓ para IPs remote; desde IP local no son observables (local: 1200 s / 1800 s); los 5000 ms de plan-2:A-135 no tienen respaldo en la fuente (refutados); el corte observado 8 s después de un 1002 sin respuesta no corresponde al invoke timeout de 120 s.

#### H-ka-19
- lote: regtest · sección (lote): 4 · **revisión: lista-para-aprobar**
- enunciado: Conexiones por IP: el default de monerod permite 1 conexión por IP (la segunda desde la misma IP se cierra a los 0.0 s); con --max-connections-per-ip 64 ambas conexiones handshakean y quedan vivas.
- valor: default 1 conexión/IP; configurable
- evidencia: evidencia-regtest/m5-tiempos.json#conexiones_ip (suelto: 2ª corte 0.0s; nodo flag 64: ambas vivas)
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-178

#### H-ka-20
- lote: regtest · sección (lote): 4 · **revisión: matizada**
- enunciado: Conexión de vuelta y ping: monerod se conecta de vuelta a un par con my_port != 0 si el host está permitido (is_host_allowed rechaza loopback e IPs locales salvo --allow-local-ip; is_ip_local cubre 10/8, 172.16/12, 192.168/16); la vuelta es handshake completo (1001 + 2006 observado). Con my_port 0 no hay conexión de vuelta ni ping (try_ping exige my_port != 0 y m_can_pingback, net_node.inl:2672). El ping (1003) no se observó como mecanismo de verificación de puerto.
- valor: my_port≠0 + host permitido → conexión de vuelta; my_port=0 → nada
- evidencia: evidencia-regtest/m5-tiempos.json#my_port (puerto 31880 → vuelta inmediata 1001+2006; control my_port=0 → sin vuelta); fuente net_node.inl:2672, net_peerlist.h, net_utils.h
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S4-13: plan-2:A-151 (parcial: el puerto anunciado se usa/verifica por conexión de vuelta; el ping no se observó); S4-17: plan-4:A-150
- nota: S4-13 parcial: el puerto anunciado se verifica con conexión de vuelta (handshake completo 1001+2006 observado), no con ping; el ping no se observó.

#### H-ka-21
- lote: regtest · sección (lote): 4 · **revisión: matizada**
- enunciado: Mensajes no solicitados e inválidos: un 2004 (NOTIFY_RESPONSE_GET_OBJECTS) no solicitado hace cortar la conexión (0.51 s observado); bloques 2008 inválidos (major 15) NO cortan (3 enviados, conexión viva); el segundo bloque fluffy con PoW insuficiente sí corta y banea la IP 24 h (H-ka-10).
- valor: 2004 no solicitado → corte; 2008 inválido → sin corte; fluffy PoW → corte+ban
- evidencia: evidencia-regtest/m5-tiempos.json#bloques_invalidos (2004 → corte 0.51s; 3× 2008 major 15 → sin corte); cf. H-ka-10
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S4-10: plan-2:A-167; S4-11: plan-2:A-168 (parcial/refutado para bloques 2008), plan-4:A-175 (parcial: 2004 ✓, bloques 2008 ✗)
- nota: S4-11 parcial: 2004 no solicitado → corte ✓ (0.51 s); bloques 2008 inválidos (major 15) NO cortan (3 enviados, conexión viva) — refuta «bloques inválidos → corte» para ese caso.

### Tema 5 — Prueba de trabajo (4)

#### H-pow-07
- lote: docs (docs-1, S5-01 + S3-14 (mismo hecho)) · sección (lote): 5 · **revisión: lista-para-aprobar**
- enunciado: En mainnet, RandomX es el algoritmo de prueba de trabajo desde la altura 1 978 433 (hard fork v12); antes de esa altura rige CryptoNight.
- valor: RandomX desde 1 978 433 (HF v12)
- evidencia: corpus/documentos/monerodocs-technical-specs.md — «RandomX: v0 since block height 1978433»; corpus/documentos/cuprate-monero-book.md — Mainnet Hard-Forks «| 12 | 1978433 | …»; corpus/documentos/monero-readme.md — «1978433 | 2019-11-30 | v12 | … New PoW based on RandomX»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-149, plan-3:A-125

#### H-pow-08
- lote: docs (docs-2, S7-02 + S7-03 (renumerado de su H-pow-07, colisión con docs-1)) · sección (lote): 7 · **revisión: lista-para-aprobar**
- enunciado: Prueba de trabajo por versión de bloque (mainnet): v1–6 CryptoNight v0 (desde la altura 0); v7 CryptoNight v1 (desde 1546000); v8–9 CryptoNight v2 (desde 1685555); v10–11 CryptoNight-R (desde 1788000); v12+ RandomX (desde 1978433).
- valor: CN v0/v1/v2/R/RandomX por versión
- evidencia: corpus/documentos/monerodocs-technical-specs.md — «Proof of Work» (v0/v1/v2/v3=CryptoNightR/RandomX con alturas) + corpus/documentos/monero-readme.md (filas v7, v8, v10, v12) + corpus/documentos/zero-to-monero-2.md (historial v7..v12)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-216..A-220 (5), plan-2:A-232 (S7-02); plan-2:A-230, plan-2:A-231, plan-4:A-236 (S7-03) — 9 filas

#### H-pow-09
- lote: regtest · sección (lote): 7 · **revisión: lista-para-aprobar**
- enunciado: La prueba de trabajo de un bloque se acepta si y sólo si hash_le256 × D ≤ 2^256 − 1 (check_hash de monerod, rutas de 64 y 128 bits), con D la dificultad calculada para la altura del bloque en su rama; si la dificultad calculada fuera 0 el bloque se rechaza antes («difficulty overhead»), así que en la práctica 1 ≤ D ≤ 2^128 − 1.
- valor: P_LE × D ≤ 2^256 − 1
- evidencia: fuente monerod v0.18.5.4 src/cryptonote_basic/difficulty.cpp (check_hash, check_hash_64, check_hash_128) y src/cryptonote_core/blockchain.cpp:1621,4118 («difficulty overhead»); corpus/documentos/cuprate-monero-book.md («Hash * difficulty <= MAXu256», footnote difficulty.cpp#L196); clave H-pow-05 (lectura LE verificada)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-231, plan-2:A-246, plan-2:A-247, plan-4:A-247, plan-4:A-248, plan-4:A-282
- nota: precisión sobre D = 0: check_hash(hash, 0) a secas devuelve verdadero; lo que invalida el bloque es que monerod nunca valida con D = 0 («difficulty overhead»).

#### H-pow-10
- lote: regtest · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: Bordes de check_hash: con D = 226807339040 el resultado d0402d6834e26fb94a9ce38c6424d27d2069896a9b8b1ce685d79936bca6e0a8 del vector RandomX de altura 2286447 no cumple el objetivo; con D = 3 el entero LE (2^256−1)//3 pasa y el inmediato superior falla; con D = 1 todos los 0xff pasan.
- valor: ver evidencia
- evidencia: resultados/evidencia-regtest/m5-bloques.json#pow (aritmética + recomputación del vector); resultado computado en resultados/verificacion-regtest.md sección S11-08
- verificado_en: computation · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-351, plan-1:A-352

### Tema 6 — Hashes: Keccak, Merkle, ids de bloque/tx (12)

#### H-hblob-01
- lote: rpc · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: El hashing blob de un bloque actual mide 76 bytes: encabezado de 43 bytes (major y minor varint de 1 byte cada uno, timestamp varint de 5, prev_id 32, nonce 4) ‖ raíz de 32 ‖ varint(1 + tx_count) de 1 byte mientras n < 128.
- valor: 76 = 43 + 32 + 1 (medido en el bloque 3830430: 19 tx, n = 20)
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#hashing_blob_actual (altura 3830430: hashing_blob_len 76, encabezado_len 43, varint_len 1, id_coincide true)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-227, plan-4:A-228

#### H-id-13
- lote: docs (docs-2, S6-13) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: La cantidad de transacciones de un bloque, incluida la de minado (n = 1 + tx_count), debe ser menor que 0x10000000; si no, el bloque es inválido.
- valor: n < 0x10000000
- evidencia: corpus/documentos/cuprate-monero-book.md — «The amount of transactions in a block (including the miner transaction) must be less than `0x10000000`.»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-256, plan-4:A-225

#### H-id-15
- lote: rpc · sección (lote): 6 · **revisión: matizada**
- enunciado: Los hashes e ids se muestran en hex en su orden de bytes original, sin invertirlos: el id de un bloque calculado con keccak sobre los bytes del blob en orden original coincide con el hash del RPC (42/42 bloques del 2026-12-15 más el génesis).
- valor: ej.: génesis 418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3 (keccak del hashing blob en orden original)
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#genesis (id_calculado == id_rpc) + evidencia/mainnet-bloques-2026-12-15.json (42/42 coincide)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (plan-2:A-006, plan-3:A-163 bundlean «se transmiten», dato P2P); suma cobertura para el dato de muestra
- id original en verificacion-rpc.md: H-id-14 (renumerado en esta fusión por colisión con el H-id-14 de regtest; el informe rpc no se modificó)
- nota: S6-11 parcial: «se muestran en orden original» verificado; la mitad «se transmiten» depende de las capturas P2P (cubierta por H-cadena-03 del lote p2p). Bajo la regla estricta ninguna fila se decide.

#### H-keccak-01
- lote: docs (docs-2, S6-02) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: Keccak-f[1600]: 24 rondas; estado de 25 lanes de 64 bits (u64) indexadas como x+5*y (A[x,y,z] = S[64*(5y+x)+z]); estado inicial en cero.
- valor: 24 rondas; 25 lanes u64; x+5*y; S = 0^1600
- evidencia: corpus/documentos/nist-fips-202.md — «KECCAK[c] = SPONGE[KECCAK-p[1600, 24], pad10*1, 1600 – c].» + «A[x, y, z] = S [w(5y + x) + z].» (b=1600, w=64) + Algorithm 8 «Let S = 0b.»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-180, plan-2:A-190, plan-3:A-165, plan-4:A-187

#### H-keccak-02
- lote: docs (docs-2, S6-03) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: Keccak-256: tasa de 136 bytes (1088 bits), capacidad de 64 bytes (512 bits), salida de 32 bytes.
- valor: rate 1088 bits; capacity 512 bits; output 256 bits
- evidencia: corpus/documentos/nist-fips-202.md — «SHA3-256(M) = KECCAK[512] (M || 01, 256);» + «r + c = b» (b=1600); corpus/documentos/monerodocs-keccak-256.md — «providing 32-byte hashes»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-181, plan-2:A-191, plan-4:A-188

#### H-keccak-03
- lote: docs (docs-2, S6-04) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: "Relleno de Keccak-256: agrega 136-(m mod 136) bytes a un mensaje de m bytes (relleno completo de 136 si m mod 136 = 0); pad10*1: primer bit de relleno 1 y último bit de relleno 1; a nivel de byte (LSB-first) primer byte 0x01, último 0x80, y 0x81 cuando coinciden (p. ej. m=135)."
- valor: "q = 136-(m mod 136); 0x01…0x80 (0x81 si q=1)"
- evidencia: corpus/documentos/nist-fips-202.md — Algorithm 9 «Return P = 1 || 0j || 1.» + apéndice B.2 «q = (r/8) – (m mod (r/8)).» + apéndice B.1 (T[8i+j] = bij, LSB-first); corpus/documentos/monerodocs-keccak-256.md — «SHA3-256 is Keccak-256, except that NIST changed the padding.» (la Table 6 del corpus es la variante SHA-3 con sufijo: 0x86/0x0680…; el relleno Keccak original se deriva sin el sufijo)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-182, plan-2:A-192, plan-2:A-193, plan-3:A-166, plan-4:A-189, plan-2:A-348, plan-3:A-262, plan-4:A-330

#### H-keccak-04
- lote: docs (docs-2, S6-05) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: Absorción: cada bloque de 136 bytes (17 lanes u64 little-endian) se XORa en las primeras 17 lanes del estado (S = f(S ⊕ (Pi || 0^c))) y luego se aplica la permutación.
- valor: S ← f(S ⊕ Pi) por bloque de tasa
- evidencia: corpus/documentos/nist-fips-202.md — Algorithm 8 paso 6 «For i from 0 to n−1, let S = f (S ⊕ (Pi || 0c)).» + §3.1.2 (rate 1088 bits = lanes 0..16)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-183, plan-2:A-194, plan-2:A-195, plan-3:A-167, plan-4:A-190

#### H-keccak-05
- lote: docs (docs-2, S6-06) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: La salida de Keccak-256 son los primeros 32 bytes del estado final (lanes x+5y = 0..3), en little-endian.
- valor: Trunc_256(estado) = lanes 0-3 LE
- evidencia: corpus/documentos/nist-fips-202.md — Algorithm 8 pasos 8-9 «Let Z = Z || Trunc r (S).» / «return Trunc d (Z)» con d=256 + §3.1.3 «Plane (0) = Lane (0, 0) || Lane (1, 0) || Lane (2, 0) || Lane (3, 0) || Lane (4, 0)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-184, plan-2:A-196, plan-3:A-168, plan-4:A-191

#### H-keccak-06
- lote: docs (docs-2, S6-07) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: Ronda de Keccak-f: Rnd = ι(χ(π(ρ(θ(A)))), ir). θ: C[x] = XOR_y A[x,y]; A[x,y] ← A[x,y] ⊕ C[x−1] ⊕ C[x+1] rotado 1 bit. ρ/π: rotación por offset a lo largo de la órbita (x,y)→(y,(2x+3y) mod 5), equivalente a B[y,(2x+3y) mod 5] = ROT(A[x,y], r[x,y]). χ: A[x,y] = A[x,y] ⊕ ((not A[x+1,y]) and A[x+2,y]) bit a bit. ι: RC ⊕ A[0,0].
- valor: θ, ρ, π, χ, ι en ese orden
- evidencia: corpus/documentos/nist-fips-202.md — §3.3 «Rnd(A, ir) = ι(χ(π(ρ(θ(A)))), ir).» + §3.2.1-3.2.5 (Algorithms 1-6)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-185, plan-1:A-186, plan-1:A-187, plan-1:A-190, plan-1:A-191, plan-2:A-197, plan-2:A-198, plan-3:A-169, plan-3:A-170, plan-3:A-171, plan-3:A-172, plan-3:A-173, plan-3:A-174, plan-4:A-192, plan-4:A-195, plan-4:A-196

#### H-merkle-01
- lote: docs (docs-2, S6-15) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: Hojas del árbol de Merkle de un bloque: el id de la tx de minado (base transaction) primero, seguido de los ids de las tx ordinarias en orden; la cantidad es n = 1 + tx_count.
- valor: [id_coinbase] + ids_en_orden; n = 1 + tx_count
- evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — §5.1 «tx[0] is the base transaction» («n is the number of transactions») + §4.3 «Base transaction is followed by a list of transaction identifiers» (tx_num cuenta solo los identificadores)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-170, plan-2:A-218, plan-3:A-177

#### H-merkle-02
- lote: docs (docs-2, S6-16) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: "Raíz de Merkle con 2 hojas (coinbase + 1 tx): K(id_coinbase ‖ id_tx) (fórmula de CNS003 §5.1 con m=2). El caso n=1 (raíz = la hoja misma) ya está en H-id-07."
- valor: "K(h0 ‖ h1)"
- evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — §5.1: «h[i] = H(tx[i-m]) where m <= i <= 3*m-n-1» y «h[i] = H(h[2*i] || h[2*i+1]) where 1 <= i <= m-1» evaluados con n=2, m=2 (H(tx[i]) = el id de la tx, §4.3)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-171, plan-2:A-220, plan-3:A-178, plan-4:A-345

#### H-merkle-03
- lote: docs (docs-2, S6-17 (grupo con discrepancia)) · sección (lote): 6 · **revisión: lista-para-aprobar**
- enunciado: CNS003 §5.1 fija m como la mayor potencia de 2 menor o igual que n («less than or equal to n»); la redacción «estrictamente menor» (plan-1/plan-2/plan-3:A-179) difiere pero produce el mismo árbol para todo n.
- valor: m = mayor potencia de 2 ≤ n
- evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — «Let m be the largest power of two, less than or equal to n.»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-172, plan-1:A-173, plan-1:A-174, plan-2:A-221, plan-2:A-222, plan-2:A-223, plan-2:A-224, plan-3:A-182, plan-4:A-224, plan-4:A-362

### Tema 7 — RandomX y hard forks (2)

#### H-fork-01
- lote: docs (docs-2, S7-01) · sección (lote): 7 · **revisión: lista-para-aprobar**
- enunciado: Alturas de hard fork de mainnet: v1→0; v2→1009827; v3→1141317; v4→1220516; v5→1288616; v6→1400000; v7→1546000; v8→1685555; v9→1686275; v10→1788000; v11→1788720; v12→1978433; v13→2210000; v14→2210720; v15→2688888; v16→2689608. La versión vigente de un bloque se determina con esa tabla según su altura.
- valor: tabla v1..v16 (mainnet)
- evidencia: corpus/documentos/cuprate-monero-book.md — tabla «Mainnet Hard-Forks» (16 filas) + «Accepting a fork»; corroborado por corpus/documentos/monero-readme.md («Scheduled software/network upgrades»)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-199..A-215 (17), plan-2:A-268..A-276 (9), plan-3:A-212..A-216 (5), plan-4:A-152 (1) — 32 filas

#### H-val-12
- lote: docs (docs-1, S3-08) · sección (lote): 3 · **revisión: lista-para-aprobar**
- enunciado: La versión de hard fork vigente en la tabla de mainnet es 16, desde la altura 2 689 608; las tablas de hard forks del corpus (libro de Cuprate, monero-readme) terminan en v16. El readme deja una fila para un upgrade futuro cuyos detalles están sin determinar, por lo que «no hay fork posterior programado» no es cerrable por documentación.
- valor: v16 desde 2 689 608; tablas terminan en v16
- evidencia: corpus/documentos/cuprate-monero-book.md — Mainnet Hard-Forks «| 16 | 2689608 | …»; corpus/documentos/monero-readme.md — tabla «2689608 | 2022-08-14 | v16» y fila comodín «XXXXXXX … X's indicate that these details have not been determined»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-135, plan-4:A-155
- nota: a criterio del tesista: plan-2:A-277 («no hay hard fork posterior a 16 programado», supuesto en el plan); «no hay fork posterior programado» no es cerrable por documentación.

### Tema 8 — Dificultad y tiempos de bloque (8)

#### H-dif-12
- lote: docs (docs-2, S8-06) · sección (lote): 8 · **revisión: lista-para-aprobar**
- enunciado: La versión 1 del protocolo usaba un target de 60 segundos por bloque; desde el hard fork 2 en adelante, 120 segundos.
- valor: v1: 60 s; v2+: 120 s
- evidencia: corpus/documentos/cuprate-monero-book.md — «For hard-fork v1 the target seconds is 60, so one block a minute. For hard-fork 2 onwards block time is 120.» + corpus/documentos/zero-to-monero-2.md («In March 2016 (v2 of the protocol), Monero changed from 1 minute target block times to 2 minute target block times»)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-244, plan-3:A-197, plan-4:A-250

#### H-dif-13
- lote: docs (docs-2, S8-09) · sección (lote): 8 · **revisión: lista-para-aprobar**
- enunciado: "La dificultad se calcula con el algoritmo next_difficulty de monerod (src/cryptonote_basic/difficulty.cpp); el alcance «para versiones ≥ 2» de la afirmación no es un hecho de protocolo verificable en el corpus (queda a decisión del tesista)."
- valor: "next_difficulty (monerod)"
- evidencia: corpus/documentos/zero-to-monero-2.md — nota marginal §7.2.4: «src/cryptonote_basic/difficulty.cpp next_difficulty()»; el algoritmo descrito coincide con H-dif-01..H-dif-10
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-248

#### H-dif-14
- lote: docs (docs-4, S11-09 (renumerado de su H-dif-12: colisión con docs-2)) · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: Vector de dificultad: con 735 pares (t[i] = 120·i, C[i] = 1000 + 17·i) el algoritmo da lower = 60, upper = 660, timeSpan = 71880, totalWork = 10183 y dificultad 17.
- valor: lo=60, hi=660, span=71880, work=10183, D=17
- evidencia: corpus/documentos/cuprate-monero-book.md — Difficulty/Calculating Difficulty (ventana 735→720, lower/upper, fórmula final); el vector se recalculó con esa fórmula (no es literal del corpus)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-353
- nota: vectores computados en la clave o sólo reglas: decisión del tesista (ver lista de decisiones).

#### H-dif-15
- lote: regtest · sección (lote): 8 · **revisión: lista-para-aprobar**
- enunciado: "El lapso de tiempo de la ventana es ts[hi−1] − ts[lo] con los timestamps ordenados; si vale 0 se usa 1 (clamp de monerod). El trabajo total C[hi−1] − C[lo] debe ser mayor que 0; si es 0 la dificultad calculada es 0 y el bloque se rechaza («difficulty overhead»)."
- valor: "span = max(1, t[hi−1] − t[lo])"
- evidencia: fuente monerod v0.18.5.4 src/cryptonote_basic/difficulty.cpp (next_difficulty: sort + `if (time_span == 0) time_span = 1` + assert(total_work > 0)); corpus/documentos/cuprate-monero-book.md (sección Difficulty, footnotes difficulty.cpp#L222,#L231); clave H-dif-05/H-dif-06
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-243, plan-3:A-204, plan-3:A-205, plan-2:A-261, plan-4:A-262, plan-2:A-368

#### H-dif-16
- lote: regtest · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: Ejemplo del clamp de lapso: con timestamps iguales en la ventana y C = [100, 102], la dificultad es 240 (work = 2, span = 0 → 1, D = ⌈2 × 120 / 1⌉).
- valor: 240
- evidencia: resultados/verificacion-regtest.md sección S11-10 (computación); clave H-dif-06 (fórmula) y H-dif-15 (clamp, propuesta)
- verificado_en: computation · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-357

#### H-dif-17
- lote: regtest · sección (lote): 8 · **revisión: matizada**
- enunciado: Si la dificultad calculada para un bloque es ≥ 2^128 (o el trabajo total de la ventana es 0), monerod devuelve 0 y el bloque se rechaza («difficulty overhead»); la dificultad acumulada se guarda en 128 bits sin comprobación de desborde (suma modular).
- valor: D ≥ 2^128 → 0 → bloque inválido
- evidencia: fuente monerod v0.18.5.4 src/cryptonote_basic/difficulty.cpp (`if (res > max128bit) return 0`) y src/cryptonote_core/blockchain.cpp:1621,4118; clave H-dif-08
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-264, plan-4:A-264, plan-4:A-266; parciales: plan-1:A-247 (la fórmula ya está en H-dif-08), plan-3:A-207 («limitado a 128 bits» impreciso: wrap modular)
- nota: S8-07 parcial: la fuente es decisiva; la sonda regtest es imposible (alcanzar CD ≥ 2^128 requeriría 2^128 bloques); «CD debe ser menor que 2^128» es cierto por tipo pero monerod no lo comprueba ni satura (suma modular, wrap).

#### H-ka-15
- lote: docs (docs-1, S4-15) · sección (lote): 4 · **revisión: lista-para-aprobar**
- enunciado: En mainnet el tiempo objetivo entre bloques es de 120 s desde el hard fork 2, por lo que los pares anuncian bloques nuevos aproximadamente cada 120 s (con 2008 en el flujo fluffy vigente, o 2001 en el método alternativo deprecado).
- valor: ~120 s por bloque
- evidencia: corpus/documentos/cuprate-monero-book.md — «For hard-fork 2 onwards block time is 120»; corpus/documentos/moneropedia-block.md — «once every 2 minutes (… `DIFFICULTY_TARGET_V2` defined as 120 seconds), on average»; corpus/documentos/monerodocs-technical-specs.md — «Block time: 2 minutes». Relacionado con H-dif-01 (objetivo 120 s, regtest)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-153, plan-4:A-159
- nota: posible redundancia con H-dif-01 (clave): ambos fijan el objetivo de 120 s; decisión del tesista (ver lista de decisiones).

#### H-tiempo-01
- lote: docs (docs-3, S9-25) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: El tiempo ajustado de la cadena es min(mediana de los últimos 60 timestamps + 3660, timestamp del último bloque + 120), con 3660 = (60+1)×120/2; get_info lo expone como adjusted_time («Current time approximated from chain data»); desde hf13 se usa como «tiempo actual» en el check de unlock time (antes usaba el reloj de la computadora).
- valor: min(mediana60 + 3660, último ts + 120)
- evidencia: corpus/documentos/cuprate-monero-book.md — «adjustedMedian = median + (TimestampWindow + 1) * DifficultyTarget / 2»; «You then get the top block's timestamp and add the target seconds per block»; «The timestamp we use is then the minimum out of the adjusted median and adjusted most recent timestamp»; corpus/documentos/monerodocs-monerod-rpc.md — «adjusted_time - unsigned int; Current time approximated from chain data, as Unix time.»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-273, plan-4:A-310

### Tema 9 — Sincronización: cadena y pedidos de objetos (4)

#### H-cadena-01
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: Las listas de ids de 2006 terminan en el génesis (60/60 del nodo, 24/24 de monerod); el tamaño varía (2–24 según la base conocida; 22 no es propiedad estable); los 2006 de monerod (32 ids, prune=true) son re-checados de cadena en plena corrida.
- valor: termina en génesis; tamaño variable 2–24
- evidencia: resumen-escaneo-m5-20261218.json → 2006_por_direccion; grupos S11-15, S1-32
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S1-32: plan-1:A-070 (refutada: monerod manda prune=true, no false), plan-2:A-080; S11-15 (parcial): plan-2:A-373
- nota: S11-15 parcial: «22 ids» no es propiedad estable (tamaños observados 2, 12, 21, 22, 23, 24 según la base conocida); «al arrancar monerod» no fue capturado (sus 24 2006 son re-checos en plena corrida).

#### H-cadena-02
- lote: p2p · sección (lote): — · **revisión: matizada**
- enunciado: Pedidos de bloques en lotes de 20 ids (1773×20, 4×50) con cola remanente de 1–19 ids (re-pedidos de missed_ids); secuencia 20→3 observada como cola de una descarga de 1003 ids. Tráfico del nodo-generado (base-monero parcheada); monerod de referencia no pidió bloques en las capturas.
- valor: lotes de 20 + remanente
- evidencia: resumen-escaneo-m5-20261218.json → 2003_*; grupos S5-05, S11-02
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: S5-05 (parcial, atribución al nodo-generado): plan-2:A-184, plan-4:A-184; S11-02 (parcial): plan-1:A-339 (no identificable como ancestro+23)
- nota: S5-05/S11-02 parciales: el batching de 20 se observa en el nodo-generado (base-monero parcheada por el agente); sin sonda propia no puede atribuirse 20 al monerod de referencia; la división concreta «ancestro + 23 ids → 20+3» no es identificable (la secuencia observada es la cola de una descarga de 1003 ids).

#### H-sync-17
- lote: regtest · sección (lote): 1 · **revisión: lista-para-aprobar**
- enunciado: Génesis en pedido/respuesta de cadena: el locator de un 2006 debe terminar en el génesis; si no, monerod loguea «genesis block mismatch ... dropping connection» pero NO cierra la conexión (el handler devuelve 1). Un 2006 con locator=[génesis] recibe un 2007 con la cadena completa desde el split (total_height, CD, ids, weights) más first_block (blob de m_block_ids[1]) si hay ≥2 ids. Un 2007 del par sin génesis se acepta si sus ids matchean la cadena de monerod (prevalidate); no se exige génesis en la respuesta.
- valor: locator 2006 sin génesis → error logueado sin corte; 2007 sin génesis aceptado si ids matchean
- evidencia: evidencia-regtest/m5-levin.json#cadena_genesis (2007 de 9173 bytes: total_height 221, CD 221, first_block), #cadena_sin_genesis (sin corte en 6s); m5-tiempos.json#idle_240 (2007 sin génesis aceptado); fuente blockchain.cpp:2399-2403, cryptonote_protocol_handler.inl:1790-1815; log monerod «genesis block mismatch» sin CLOSE
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-3:A-073, plan-3:A-074, plan-3:A-075, plan-3:A-076 (filas de los grupos refutados S1-50/S1-51: la entrada fija el comportamiento verificado; ver punto de decisión sobre el re-juicio)
- nota: cubre los grupos refutados S1-50/S1-51 (génesis en 2006/2007): la entrada fija el comportamiento verificado por sonda+fuente; las filas plan-3:A-073..A-076 quedan para el re-juicio (ver lista de decisiones).

#### H-sync-18
- lote: regtest · sección (lote): 5 · **revisión: lista-para-aprobar**
- enunciado: Validación del 2007 (NOTIFY_RESPONSE_CHAIN_ENTRY) en monerod: se exige start_height + N ≤ total_height (N = cantidad de ids); si no, «sent invalid start/nblocks/height, dropping connection» y corte. El tamaño de m_block_weights debe igualar el de m_block_ids (si no, «sent invalid block weight array, dropping connection»).
- valor: start_height + N ≤ total_height; weights.size == ids.size
- evidencia: fuente cryptonote_protocol_handler.inl:2510-2518; los 2007 de monerod son consistentes (start 0, 221 ids, total 221); sonda directa no concluyente (bug de esperar_marcos)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-156

### Tema 10 — Validación de bloques, emisión y coinbase (10)

#### H-cons-01
- lote: docs (docs-3, S9-15) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: Entre las reglas de consenso están que no puede haber imágenes de clave repetidas en un bloque ni en toda la cadena, y que las salidas que una transacción referencia deben existir en la cadena.
- valor: KI únicas (bloque y cadena); salidas referenciadas existentes
- evidencia: corpus/documentos/cuprate-monero-book.md — «There must be no duplicate key images in the block, or the whole chain»; «The output a transaction references must exist in the chain»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-291

#### H-emision-01
- lote: docs (docs-3, S9-11) · sección (lote): 9 · **revisión: pendiente-cotejo**
- enunciado: La recompensa base es B0 = max(600000000000, (2^64−1−already_generated_coins) >> 19) para bloques de 2 min (el piso es la subvención final de 0.3 XMR/minuto); si el peso W ≤ M la recompensa es B0 y si W > M es B0×W×(2M−W)/M² (penalización por peso).
- valor: B0 = max(6e11, (2^64−1−agc)>>19); E = B0·W·(2M−W)/M² si W>M
- evidencia: corpus/documentos/cuprate-monero-book.md — «baseReward = (moneySupply - alreadyGeneratedCoins) >> emissionSpeedFactor»; «If baseReward falls below the final subsidy (0.3 XMR / minute) them set the baseReward to that instead»; «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-276, plan-1:A-277, plan-1:A-278, plan-1:A-279, plan-1:A-280
- cotejo: docs-3 deja a decisión del tesista: la actualización «already_generated_coins = min(2⁶⁴−1, agc+R−F)» (plan-1:A-280, supuesto) es verificable con monerod RPC (get_info + bloque), fuera del lote documental.

#### H-emision-02
- lote: docs (docs-3, S9-11) · sección (lote): 9 · **revisión: pendiente-cotejo**
- enunciado: El monto de la coinbase R contra la emisión permitida E y las fees F: desde v13 (y en v1) se exige R = E+F exactamente; de v2 a v12 el minero puede reclamar menos (R ≤ E+F).
- valor: v13+: R = E+F; v2–12: R ≤ E+F
- evidencia: corpus/documentos/cuprate-monero-book.md — «For hard-fork 1 and from 13 onwards the summed output amount must equal the reward + fees»; «from 2 till 12 miners can collect less if they want less dust»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-276..A-280
- cotejo: docs-3 deja a decisión del tesista: el piso «F ≤ R» de v12 (artefacto de implementación, no regla enunciada) es verificable con monerod RPC.

#### H-emision-03
- lote: docs (docs-3, S9-12) · sección (lote): 9 · **revisión: pendiente-cotejo**
- enunciado: La emisión de cola (tail emission) es de 0,6 XMR por bloque (subvención final de 0,3 XMR por minuto con bloques de 2 minutos), tras agotarse la emisión principal.
- valor: 0,6 XMR/bloque
- evidencia: corpus/documentos/monerodocs-technical-specs.md — «it will produce 0.6 XMR per 2-minute block»; corpus/documentos/cuprate-monero-book.md — «the final subsidy (0.3 XMR / minute)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-288
- cotejo: el valor está documentado, pero la altura de inicio «2 641 623» de la afirmación no está en el corpus; verificable por RPC (coinbase de los bloques 2 641 622/2 641 623).

#### H-id-14
- lote: regtest · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: Validación de submit_block sobre el blob del bloque: bytes sobrantes lo hacen inválido (debe consumirse el blob completo); tx_hashes no pueden repetirse ni repetir el id de la tx minero; len(txs) debe igualar tx_count y cada hash(txs[i]) debe coincidir con tx_hashes[i]. Todos estos casos se rechazan con −6 «Wrong block blob» (RPC submit_block).
- valor: blob completo, sin hashes duplicados, len(txs)==tx_count, hash(txs[i])==tx_hashes[i] → −6 si falla
- evidencia: evidencia-regtest/m5-bloques.json#submit_block (bytes_sobrantes, hashes_duplicados, id_minero_repetido_como_tx, varint_tx_5_sin_txs, tx_hash_inexistente, varint_tx_0x10000000 → todos −6 «Wrong block blob»); fuente cryptonote_format_utils.cpp:1569-1583
- verificado_en: regtest · origen: afirmacion · estado (lote): propuesto
- filas que decide: S6-12: plan-2:A-213 (núcleo ✓), plan-4:A-209, plan-4:A-267; S9-19: plan-2:A-285, plan-3:A-211, plan-4:A-281; S9-20: plan-2:A-286, plan-3:A-220, plan-4:A-280
- nota: matiz de plan-2:A-213 («terminar exactamente después de tx_hashes») no verificado posición por posición; el núcleo (sobran bytes ⇒ blob inválido) sí.

#### H-peso-01
- lote: docs (docs-3, S9-10) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: Sistema de límites de peso (v12–16): L = max(300000, mediana de los pesos largos de los 100000 bloques previos), S = mediana de los pesos de los 100 previos; M = min(max(300000,S), 50×L) en v12–14 y min(max(L,S), 50×L) en v15–16; se exige blob ≤ 2M+100 y peso del bloque W ≤ 2M; el peso largo nuevo es min(W, (14×L)//10) en v12–14 y min(max(W, (10×L)//17), (17×L)//10) en v15–16.
- valor: M/L/S con pisos 300000 y tope 50×L; blob ≤ 2M+100; W ≤ 2M; pesos largo acotados 1.4×L y [L/1.7, 1.7×L]
- evidencia: corpus/documentos/cuprate-monero-book.md — «The `block blob` must not be bigger than (2 * the effective median weight + 100)»; «effectiveMedian = min(max(hf5PenaltyFreeZone, shortTermMedian), 50 * longTermMedian)» (hf 10–14); «effectiveMedian = min(max(longTermMedian, shortTermMedian), 50 * longTermMedian)» (desde 15); «shortTermConstraint = medianLongTermWeight * 1.4» / «adjustedBlockWeight = max(blockWeight, medianLongTermWeight/1.7)»; corpus/documentos/zero-to-monero-2.md — fórmulas equivalentes de la versión previa (300kB, 50×, 1.4×)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-268, plan-1:A-269, plan-1:A-270, plan-1:A-271, plan-1:A-272, plan-1:A-273, plan-1:A-274, plan-1:A-275

#### H-peso-02
- lote: docs (docs-3, S9-13) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: La penalización por peso del bloque solo reduce la recompensa máxima (fórmula cuadrática sobre la mediana); nunca rechaza un bloque válido — el rechazo por tamaño proviene de los límites blob ≤ 2M+100 y W ≤ 2M.
- valor: solo reduce la recompensa; rechaza el límite de peso, no la penalización
- evidencia: corpus/documentos/cuprate-monero-book.md — «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)»; «The `block blob` must not be bigger than (2 * the effective median weight + 100)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-289

#### H-val-13
- lote: docs (docs-1, S3-13) · sección (lote): 3 · **revisión: lista-para-aprobar**
- enunciado: CRYPTONOTE_MAX_BLOCK_NUMBER es 500000000; el corpus lo documenta como cota de altura en CNS004 (unlock_time menor que la constante se interpreta como altura de bloque). La regla de rechazo de current_height mayor no está en el corpus.
- valor: 500000000
- evidencia: corpus/documentos/cryptonote-cns004-transactions.md — §3.4 «If this value is less than CRYPTONOTE_MAX_BLOCK_NUMBER (500000000), then it is interpreted as the block height…»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-145
- nota: fila parcial: plan-2:A-145 (la constante sí; la regla de cierre por current_height inválido no es documental).

#### H-val-14
- lote: regtest · sección (lote): 11 · **revisión: matizada**
- enunciado: Recompensa de la coinbase: monerod rechaza el bloque si Σ vout > base_reward + fee («coinbase transaction spend too much money»); para version < 2 o version ≥ HF_VERSION_EXACT_COINBASE (13) exige igualdad exacta (base_reward + fee != Σ vout ⇒ rechazo): ni una unidad de más ni de menos; v2-v12 permiten reclamar menos (partial_block_reward).
- valor: v≥13: coinbase == base_reward + fee exacto; v2-v12: ≤
- evidencia: fuente blockchain.cpp:1333-1391 (validate_miner_transaction), cryptonote_config.h:189 (HF_VERSION_EXACT_COINBASE 13); re-test directo: coinbase 600000000001 → −7 «Block not accepted», recompensa exacta → aceptada (con matiz de PoW: la mutación no re-mina)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-372 (parcial: la regla de recompensa exacta ✓ por fuente; el ejemplo 600 000 000 001 «excede» refutado para la recompensa de regtest)
- nota: S11-17 parcial: la regla de recompensa exacta ✓ por fuente; el ejemplo 600 000 000 001 «excede» está refutado para la recompensa de regtest (se rechazaría por no exacta, no por exceder) y la mutación no re-mina (el −7 es compatible con fallo de PoW antes que con la regla de monto).

#### H-voto-01
- lote: docs (docs-3, S9-23) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: El voto de versión de un bloque es su minor_version; una minor_version de 0 se trata como voto por 1 (bloques legacy). El voto debe ser mayor o igual a la versión vigente; un voto mayor que el último hard fork conocido se interpreta como voto por el último.
- valor: minor_version; 0 → 1
- evidencia: corpus/documentos/cuprate-monero-book.md — «A minor version of 0 is treated as a vote for 1 as legacy blocks use to just set this field to 0»; «The block's vote must be greater than or equal to the version»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-3:A-217
- nota: si la segunda oración entra en la misma entrada: decisión del tesista (ver lista de decisiones).

### Tema 11 — Transacciones: formato, fees y firmas (32)

#### H-anillo-01
- lote: docs (docs-3, S9-08) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: Desde el hard fork 12, todos los miembros del anillo de una entrada deben tener al menos 10 bloques de antigüedad.
- valor: 10 bloques (desde hf12)
- evidencia: corpus/documentos/cuprate-monero-book.md — «From hard-fork 12, all ring members must be at least 10 blocks old»; corpus/documentos/zero-to-monero-2.md — «As of protocol v12 normal outputs can't be spent until after the default spendable age (10 blocks)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-266

#### H-offset-01
- lote: docs (docs-3, S9-04) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: Los key_offsets de un vin son deltas acumulativos: el primero es el índice absoluto en la historia (puede valer 0) y cada posterior es relativo al anterior; el índice absoluto resultante es estrictamente creciente (desde hf6 ningún offset posterior al primero vale 0: miembros del anillo únicos).
- valor: primero absoluto; posteriores relativos; sin 0 después del primero
- evidencia: corpus/documentos/zero-to-monero-2.md — «The first offset is absolute within the blockchain history, and each subsequent offset is relative to the previous»; corpus/documentos/cuprate-monero-book.md — «From hard-fork 6, all ring members in an input must be unique, this is done by checking that no `key_offset` after the first is 0»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-260, plan-1:A-265, plan-3:A-223, plan-3:A-227

#### H-ringct-01
- lote: docs (docs-3, S9-09) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: El balance RingCT verifica que la suma de los compromisos pseudo-out es igual a la suma de los compromisos outPk más fee×H.
- valor: Σ pseudoOuts = Σ outPk + fee×H
- evidencia: corpus/documentos/cuprate-monero-book.md — «The sum of the pseudo-outs must equal the sum of the OutPKs + fee * H»; corpus/documentos/zero-to-monero-2.md — «the sum of these commitments will equal the sum of the two output commitments of this transaction (plus the transaction fee commitment f H)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-267

#### H-tx-01
- lote: docs (docs-4, S10-01) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: El prefijo de una tx serializa, en orden: version (varint), unlock_time (varint), cantidad de entradas (varint), entradas, cantidad de salidas (varint), salidas, longitud de extra (varint) y extra en bruto; la versión sólo vale 1 o 2 y desde el hard fork 12 la tx de minado debe ser 2; la parte RingCT sigue al prefijo en la versión 2.
- valor: version, unlock_time, I, vin[I], O, vout[O], len(extra), extra
- evidencia: corpus/documentos/cryptonote-cns004-transactions.md — Tabla 3.1 (Transaction prefix structure description); corpus/documentos/cuprate-monero-book.md — Miner Transaction Rules/Version y Transaction Rules/Version
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-283, plan-2:A-301, plan-2:A-302, plan-2:A-303, plan-2:A-304, plan-2:A-305, plan-3:A-224, plan-4:A-211, plan-4:A-213, plan-4:A-215

#### H-tx-02
- lote: docs (docs-4, S10-02) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Las entradas de una tx son txin_gen (etiqueta byte 0xff seguida de la altura en varint; sólo en la tx de minado) y txin_to_key (etiqueta byte 0x02, amount varint, cantidad de offsets varint, offsets varint y key image de 32 bytes); los tags son bytes, no varints; no existen otros tipos de entrada en la cadena; la cantidad de key_offsets es el tamaño de anillo (16 en v16).
- valor: 0xff altura | 0x02 amount n_offsets offsets k_image(32B)
- evidencia: corpus/documentos/cryptonote-cns004-transactions.md — §3.2.1 y §3.2.2 (tablas 3.2.1 y 3.2.2); corpus/documentos/monerodocs-technical-specs.md — «the ring size is 16 (15 decoys)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-284, plan-1:A-285, plan-2:A-307, plan-2:A-308, plan-2:A-309, plan-3:A-226, plan-4:A-212, plan-4:A-311

#### H-tx-03
- lote: docs (docs-4, S10-03) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: El tipo de salida permitido depende del hard fork: hf 1–14 sólo txout_to_key (tag 0x02); hf 15 admite txout_to_key y txout_to_tagged_key pero todas las salidas de una tx del mismo tipo; hf 16 en adelante sólo txout_to_tagged_key (tag 0x03: clave de 32 bytes + view tag de 1 byte).
- valor: hf1–14: 0x02 · hf15: 0x02|0x03 (uniformes) · hf16+: 0x03
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Outputs/Output Type (tabla y nota «both are allowed but the transactions outputs must all be the same type»); corpus/documentos/cryptonote-cns004-transactions.md — §3.3.1 (0x2 = txout_to_key)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-286, plan-1:A-287, plan-1:A-288, plan-1:A-289, plan-2:A-310, plan-2:A-311, plan-2:A-312, plan-3:A-228, plan-4:A-214

#### H-tx-04
- lote: docs (docs-4, S10-04) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Una tx versión 1 lleva una firma de anillo por entrada, con tantas firmas (pares c, r de escalares canónicos de 32 bytes cada uno) como miembros tenga el anillo de esa entrada; las firmas van sin contador de cantidad.
- valor: por entrada: ring_size firmas de 64 bytes (c‖r)
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Version 1 Rules (Amount Of Ring Signatures, Amount Of Signatures In A Ring, Signatures Must Be Canonical); corpus/documentos/zero-to-monero-2.md — «an elliptic curve scalar and occupies 32 bytes»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-291, plan-1:A-292, plan-2:A-313, plan-2:A-314, plan-3:A-229, plan-3:A-230, plan-4:A-217

#### H-tx-05
- lote: docs (docs-4, S10-05) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Una tx versión 2 lleva tras el prefijo un byte de tipo RingCT (u8); el tipo 0 (Null) se usa en la tx de minado y no trae más campos RingCT (sin txnFee, sin ecdhInfo/outPk, sin parte prunable).
- valor: u8 rct_type; tipo 0 = coinbase sin más bytes RingCT
- evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions (intro y tabla Type); corpus/documentos/monerodocs-monerod-rpc.md — ejemplo get_block 2751506 (coinbase con rct_signatures.type 0 y nada más)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-294, plan-1:A-295, plan-2:A-315, plan-2:A-316, plan-2:A-317, plan-3:A-236

#### H-tx-06
- lote: docs (docs-4, S10-06) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Tipos RingCT vigentes por versión de hard fork en mainnet: hf 12 usa el tipo 4; hf 13 admite 4 y 5; hf 14 sólo 5 (salvo 2 excepciones); hf 15 admite 5 y 6; hf 16 en adelante sólo 6.
- valor: v12: 4 · v13: 4|5 · v14: 5 · v15: 5|6 · v16: 6
- evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions/Rules That Apply To All Types/Type (tabla de tipos con hard forks allowed/disallowed) + Mainnet Hard-Forks (alturas)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-296, plan-2:A-324

#### H-tx-07
- lote: docs (docs-4, S10-07) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Hay 2 transacciones tipo 4 con tipo RingCT permitidas tras la desactivación del tipo 4 (bug del txpool pre-fork), identificadas por su id: c5151944f0583097ba0c88cd0f43e7fabb3881278aa2f73b3b0a007c5d34e910 y 6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c.
- valor: 2 ids (ver enunciado)
- evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions/Type, párrafo «There are 2 type 4 RCT transactions…»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-297

#### H-tx-08
- lote: docs (docs-4, S10-09) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Nombres de los tipos RingCT: 0 Null, 1 Full, 2 Simple, 3 Bulletproof, 4 Bulletproof2, 5 CLSAG, 6 Bulletproof+.
- valor: 0 Null · 1 Full · 2 Simple · 3 Bulletproof · 4 Bulletproof2 · 5 CLSAG · 6 Bulletproof+
- evidencia: corpus/documentos/cuprate-monero-book.md — tabla Type (Ring Confidential Transactions); corpus/documentos/zero-to-monero-2.md — apéndice A (Transaction components, type)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-323, plan-3:A-237

#### H-tx-09
- lote: docs (docs-4, S10-10) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: "La base RingCT (después del byte de tipo) serializa txnFee (la fee en claro) y luego, sin cuentas de cantidad, ecdhInfo (una entrada por salida) y outPk (un compromiso de 32 bytes por salida); desde el tipo 4 (v10) cada ecdhInfo guarda sólo 8 bytes de amount cifrado, sin máscara; los tipos 1–3 guardaban además máscara (más datos por salida)."
- valor: "type, txnFee, ecdhInfo[O], outPk[O] (32B c/u); tipo≥4: amount de 8B"
- evidencia: corpus/documentos/zero-to-monero-2.md — apéndice A (ejemplo print_tx tipo 4: txnFee, ecdhInfo con amount de 8 bytes, outPk de 32 bytes; y la nota del cambio v3→v4); corpus/documentos/cuprate-monero-book.md — Definitions (OutPK)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-299, plan-2:A-318, plan-2:A-320, plan-2:A-321, plan-2:A-322, plan-3:A-238, plan-3:A-240, plan-3:A-241, plan-4:A-312, plan-4:A-313, plan-4:A-314

#### H-tx-10
- lote: docs (docs-4, S10-11 + S10-18 (cubre ambos grupos)) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Los pseudo-outs viven en la parte no prunable (base) para los tipos simple con Borromean y pasaron a la parte prunable a partir del tipo 3 (Bulletproof): los tipos 4, 5 y 6 no llevan pseudo-outs en la base; los tipos 1 (Full) y 2 no llevan pseudo-outs en la parte prunable.
- valor: base: tipos ≤2 · prunable: tipos ≥3
- evidencia: corpus/documentos/cuprate-monero-book.md — Simple Types Rules/Pseudo-outs Valid Points («from type 3 (Bulletproof) the pseudo-outs field moved to the prunable RCT section…»)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-300, plan-2:A-319, plan-3:A-239, plan-2:A-328, plan-2:A-334, plan-3:A-253

#### H-tx-11
- lote: docs (docs-4, S10-12) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: La parte prunable de una tx RingCT es la segunda parte de los datos de firma (lo que sigue a la base) y empieza con la cuenta de pruebas de rango (nbp), que en la práctica vale 1 (sólo se permite una bulletproof por tx).
- valor: prunable = base siguiente; nbp = 1
- evidencia: corpus/documentos/zero-to-monero-2.md — apéndice A (rctsig_prunable, nbp); corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/Number Of Bulletproofs
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-301, plan-1:A-302, plan-4:A-315

#### H-tx-12
- lote: docs (docs-4, S10-13) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Una prueba Bulletproof serializa sus campos en el orden A, S, T1, T2, taux, mu, L, R, a, b, t (seis valores de 32 bytes, dos vectores L y R, y tres escalares de 32 bytes), precedida por la cuenta de pruebas nbp (= 1).
- valor: A, S, T1, T2, taux, mu, L, R, a, b, t
- evidencia: corpus/documentos/zero-to-monero-2.md — Π_BP = (A, S, T_1, T_2, τ_x, μ, L, R, a, b, t); corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/Canonical Encoding
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-303, plan-2:A-329, plan-3:A-244, plan-4:A-320, plan-4:A-321

#### H-tx-13
- lote: docs (docs-4, S10-14 (dato corregido por el libro: s2, no s1)) · sección (lote): 10 · **revisión: pendiente-cotejo**
- enunciado: Una prueba Bulletproof+ (tipo 6) lleva los puntos A, A1, B, los escalares r1, s2, d1 y los vectores L y R (seis valores de 32 bytes más L y R), precedida por nbp (= 1).
- valor: A, A1, B, r1, s2, d1, L, R
- evidencia: corpus/documentos/cuprate-monero-book.md — Bulletproofs+ Rules/Canonical Encoding («r1, s2, d1 … A1, B and A»)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-304, plan-2:A-325, plan-2:A-326, plan-3:A-245, plan-4:A-316
- cotejo: docs-4: confirmar «s2» contra el nodo de referencia si se quiere cerrar el punto (el enunciado de los planes dice «s1»; el libro dice «s2»).

#### H-tx-14
- lote: docs (docs-4, S10-15) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: En las pruebas Bulletproof y Bulletproof+, L y R tienen el mismo largo k = 6 + log2(p), donde p es la primera potencia de 2 ≥ cantidad de salidas (equivalente a 6 + ceil(log2(O))); la capacidad es 2^(k−6) salidas; las tx v2 tienen entre 2 y 16 salidas, luego 7 ≤ k ≤ 10 (k = 6 sólo con 1 salida); el vector de compromisos V se reconstruye desde los outPk y no se serializa aparte.
- valor: len(L) = len(R) = 6 + ceil(log2(O)); 2 ≤ O ≤ 16
- evidencia: corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/L & R Length y Max Outputs; corpus/documentos/zero-to-monero-2.md — nota «Vectors L and R contain ⌈log2(64·p)⌉ elements each»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-305, plan-1:A-306, plan-1:A-307, plan-3:A-246, plan-3:A-247, plan-3:A-248, plan-4:A-317

#### H-tx-15
- lote: docs (docs-4, S10-16) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Las tx RingCT con CLSAG (tipos 5 y 6) llevan una firma CLSAG por entrada; cada una tiene el vector s con tantas escalares como miembros el anillo, más el escalar c1 y el punto D (todos de 32 bytes).
- valor: n CLSAG (n = entradas); s[ring_size], c1, D
- evidencia: corpus/documentos/cuprate-monero-book.md — CLSAG Rules (Number Of CLSAGs, `s` Size, Canonical Encoding)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-309, plan-1:A-310, plan-2:A-327, plan-3:A-249, plan-3:A-250, plan-4:A-318, plan-4:A-319

#### H-tx-16
- lote: docs (docs-4, S10-17) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: MLSAG: el tipo 1 (Full) lleva una sola MLSAG agregada (matriz con una fila por entrada más la fila de compromisos); los tipos simples (2, 3 y 4) llevan una MLSAG por entrada (matriz de un anillo); ss tiene la misma longitud que la matriz de claves y cada miembro la de sus filas; cc lleva los escalares c_1.
- valor: tipo 1: 1 MLSAG · tipos 2|3|4: n MLSAG (n = entradas)
- evidencia: corpus/documentos/cuprate-monero-book.md — MLSAG Rules (One MLSAGs, Simple Number Of MLSAGs, SS Size) y tabla Type; corpus/documentos/zero-to-monero-2.md — apéndice A (MGs/ss/cc del tipo 4)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-308, plan-2:A-330, plan-2:A-333, plan-3:A-251, plan-3:A-252

#### H-tx-17
- lote: docs (docs-4, S10-19) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Los range proofs Borromean (tipos 1 y 2) llevan, por salida, un proof con los escalares s0, s1, ee y los compromisos de bits Ci (64 bits de rango ⇒ 64 escalares por vector s y por Ci); hay un proof por salida.
- valor: por salida: s0[64], s1[64], ee, Ci[64]
- evidencia: corpus/documentos/cuprate-monero-book.md — Borromean Rules (Number Of Borromean Range Proofs, Ci Valid Points, Sum Ci, Borromean Scalar Encoding)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-332, plan-3:A-242

#### H-tx-18
- lote: docs (docs-4, S10-21) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Los tipos RingCT 1 (Full) y 2 (Simple) quedan prohibidos desde el hard fork 9 (altura 1 686 275 en mainnet) y el tipo 3 (Bulletproof) desde el hard fork 11 (1 788 720); por encima de la altura 1 978 433 (hf 12) no aparece ninguno de los tres.
- valor: tipos 1–2: < hf9 (1686275) · tipo 3: < hf11 (1788720)
- evidencia: corpus/documentos/cuprate-monero-book.md — tabla Type (Hard Fork disallowed) + Mainnet Hard-Forks (alturas)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-313

#### H-tx-19
- lote: docs (docs-4, S10-24) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: El peso de una tx es la longitud de su blob para toda tx que no use bulletproofs/bulletproofs+ (incluida la coinbase, tipo Null) y para las que usando bulletproofs(+) tengan a lo sumo 2 salidas (clawback = 0); con más de 2 salidas es len(blob) + clawback.
- valor: peso = len(blob) (+ clawback si >2 salidas y bp/bp+)
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight («the weight is just the length of the transaction blob»; «If firstPower2AboveNumbOuts is <= 2 then the clawback = 0»)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-319, plan-2:A-338, plan-2:A-339, plan-2:A-340, plan-3:A-256

#### H-tx-20
- lote: docs (docs-4, S10-25 (conflicto; fórmula del libro; PENDIENTE DE COTEJO contra nodos)) · sección (lote): 10 · **revisión: pendiente-cotejo**
- enunciado: Clawback del peso (libro de Cuprate): p = primera potencia de 2 ≥ cantidad de salidas; clawback = 0 si p ≤ 2; si no, k = 9 para bulletproofs (tipos 3–5) y 6 para bulletproofs+ (tipo 6), nlr = p + 6, bpBase = 32×(k+14)/2, bpSize = 32×(k+2×nlr) y clawback = (bpBase×p − bpSize)×4/5; el peso es len(blob) + clawback.
- valor: ver enunciado (fórmula del libro)
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight (bpBase, nlr, bpSize, clawback)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-320, plan-1:A-321, plan-1:A-322, plan-1:A-323, plan-2:A-341, plan-2:A-342, plan-2:A-343, plan-3:A-257, plan-4:A-293, plan-4:A-294
- cotejo: docs-4 la marca «pendiente de cotejo»: los 4 planes usan nlr = log2(p) + 6 con números derivados distintos (460/704/8); conviene cotejar contra get_tx_weight medido (vía block_weight de bloques con bp+ de 3–4 salidas) antes de congelar.

#### H-tx-21
- lote: docs (docs-4, S10-26) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: El peso de un bloque es la suma de los pesos de todas sus transacciones incluida la tx de minado; ni la cabecera ni el vector de hashes de tx cuentan.
- valor: W = Σ pesos(tx), incluida coinbase
- evidencia: corpus/documentos/cuprate-monero-book.md — Block Weights/Blocks Weight
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-324, plan-2:A-295, plan-3:A-255, plan-4:A-292

#### H-tx-22
- lote: docs (docs-4, S10-43) · sección (lote): 10 · **revisión: pendiente-cotejo**
- enunciado: Las tx versión 2 (RingCT) tienen todas sus salidas con amount 0 en claro y, desde el hard fork 12, al menos 2 salidas.
- valor: amount = 0; ≥ 2 salidas (desde hf12)
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Outputs/Output Amount y 2 Outputs
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-290
- cotejo: docs-4: pendiente menor de confirmar «≥ 2» (no «= 2») contra la fuente o el nodo; el libro no dice «at least».

#### H-tx-23
- lote: docs (docs-4, S10-44) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Tamaño de anillo (miembros = decoys + 1) en mainnet: 11 en los hard forks 8 a 14 (decoys mínimos iguales al mínimo permitido desde hf 8); en hf 15 se permiten 11 o 16 (decoys 10 o 15); desde hf 15 en adelante 16 (decoys 15).
- valor: hf8–14: 11 · hf15: 11|16 · hf15+: 16
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Inputs (Default Minimum Decoys, Minimum Decoys special rules, Equal Number Of Decoys); corpus/documentos/monerodocs-technical-specs.md — «the ring size is 16 (15 decoys)»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-311, plan-1:A-312

#### H-tx-24
- lote: docs (docs-4, S11-14 (valores recalculados con la fórmula del libro; PENDIENTE DE COTEJO)) · sección (lote): 11 · **revisión: pendiente-cotejo**
- enunciado: Ejemplo de clawback con la fórmula del libro (bulletproofs+, fields = 6, bpBase = 320): para 3 o 4 salidas p = 4, nlr = p + 6 = 10, bpSize = 32×(6 + 2×10) = 832 y clawback = (320×4 − 832)×4/5 = 358, de modo que una tx tipo 6 con 3 salidas pesa len(blob) + 358.
- valor: n_pad=4, nlr=10, bp_base=320, bp_size=832, clawback=358
- evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight (bpBase, nlr, bpSize, clawback)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-367, plan-2:A-362
- cotejo: docs-4 la marca «pendiente de cotejo» (mismo motivo que H-tx-20: cotejar la fórmula del clawback contra get_tx_weight medido antes de congelar).

#### H-tx-25
- lote: docs (docs-3, S9-29 (renumerado de su H-tx-01: colisión con el rango H-tx-01..24 de docs-4)) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: En el tramo RandomX (hf12–16) las tx normales son v2 (versión mínima 2 desde hf6 salvo inputs no mezclables), con entradas sólo txin_to_key (tag 0x02, sin txin_gen), salidas txout_to_key en hf12–14 / key o tagged_key en hf15 / tagged_key en hf16+, base RingCT no nula (tipo 0 sólo en coinbase), amounts transparentes 0 y al menos una entrada.
- valor: v2; inputs txin_to_key (0x02); outputs según hf; RCT type ≠ 0; amounts 0
- evidencia: corpus/documentos/cuprate-monero-book.md — «All inputs must be of type `txin_to_key`»; «For version 2, txs all outputs must have a zero amount»; «The transaction must have at least 1 input»; tabla de tipos de salida por hf; corpus/documentos/cryptonote-cns004-transactions.md — «0x2 = txin_to_key»; corpus/documentos/zero-to-monero-2.md — «Miner transactions use RCTTypeNull, type 0»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-3:A-221, plan-3:A-222
- nota: reservas de redacción listadas en la entrada (ver lista de decisiones).

#### H-tx-26
- lote: rpc · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: La transacción 6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c es de tipo RingCT 4 y está en el bloque 2210720 (altura de activación del hard fork 14): es una excepción de tipo 4 posterior a su desactivación.
- valor: rct_type 4; block_height 2210720; timestamp 1602993065; fee 24360000
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#llamadas_extra (nombre excepcion; /get_transactions) + analisis-lote-rpc.json#tx_excepcion + capturas-paso2.json#get_version (hard_forks 14@2210720)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-298

#### H-tx-27
- lote: rpc · sección (lote): 10 · **revisión: matizada**
- enunciado: En el muestreo de transacciones de bloques recientes de mainnet (80 tx de los bloques 3829211 y 3830430, diciembre de 2026), todas son de tipo RingCT 6; no se observaron tipos 1 a 4.
- valor: 80/80 tipo 6 (muestreo, no exhaustivo)
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#llamadas_extra (muestreo-tipos-3829211, recientes) + analisis-lote-rpc.json#tipos_firma
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (el negativo universal excede el muestreo: 80/80 tx recientes son tipo 6)
- nota: S10-45 parcial: muestreo 80/80 tx recientes son tipo 6; no es exhaustivo.

#### H-txfee-01
- lote: docs (docs-3, S9-06) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: En tx v1 la suma de las salidas debe ser estrictamente menor que la suma de las entradas y la fee es la diferencia entre entradas y salidas.
- valor: fee = Σentradas − Σsalidas; Σsalidas < Σentradas
- evidencia: corpus/documentos/cuprate-monero-book.md — «For version 1, txs sum of the outputs must be less than the sum of the inputs, the difference between the inputs and the outputs is then the fee.»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-262, plan-1:A-263

#### H-txfee-02
- lote: docs (docs-3, S9-07) · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: En tx v2 la fee es el campo txnFee de rct_signatures, en texto claro en unidades atómicas.
- valor: txnFee
- evidencia: corpus/documentos/zero-to-monero-2.md — «txnFee (line 42) - Transaction fee in clear text»
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-264

### Tema 12 — RPC de monerod (14)

#### H-rpc-12
- lote: docs (docs-4, S10-33) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: En mainnet actual, get_info informa block_size_limit y block_weight_limit en 600000 y las medianas en 300000: el límite de peso es 2 × la mediana y la mediana nunca baja de la zona libre de penalización (300000 desde hf 5).
- valor: limit 600000; mediana piso 300000
- evidencia: corpus/documentos/monerodocs-monerod-rpc.md — ejemplo get_info (block_size_limit/block_weight_limit 600000, medianas 300000); corpus/documentos/cuprate-monero-book.md — Block Weights/Penalty Free Zone y Blocks/Block Weight And Size
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-346, plan-2:A-347

#### H-rpc-13
- lote: docs (docs-4, S10-38) · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: La documentación del RPC muestra un submit_block rechazado con error code -7 y mensaje «Block not accepted».
- valor: -7 «Block not accepted»
- evidencia: corpus/documentos/monerodocs-monerod-rpc.md — submit_block (Response de ejemplo)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-324

#### H-rpc-14
- lote: rpc · sección (lote): 10 · **revisión: matizada**
- enunciado: En modo restringido, /get_transactions con más de 100 hashes se rechaza con status "Too many transactions requested in restricted mode" (HTTP 200, sin error JSON-RPC); con exactamente 100 hashes la llamada es aceptada.
- valor: límite 100; 101/175/248/400 rechazados; status exacto con sufijo " in restricted mode"
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#get_transactions_capturas (510 llamadas de las capturas M5)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (plan-2:A-299, plan-2:A-300 citan el status sin el sufijo « in restricted mode»); el dato medido queda fijado
- nota: S10-34 parcial: el rechazo y el límite ✓; el status citado está truncado (falta el sufijo « in restricted mode»).

#### H-rpc-15
- lote: rpc · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: monerod omite los arreglos vacíos de primer nivel en sus respuestas RPC: get_block no trae tx_hashes cuando el bloque no tiene txs; /get_transactions no trae missed_tx cuando no hubo hashes perdidos ni txs/txs_as_hex cuando no se devolvió ninguna tx.
- valor: tx_hashes omitido (génesis); missed_tx/txs/txs_as_hex omitidos según el caso (510 llamadas)
- evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json#respuesta.result (sin clave tx_hashes) + capturas-paso2.json#get_transactions (497 OK sin missed_tx; 1 respuesta con missed_tx sin txs)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-295

#### H-rpc-16
- lote: rpc · sección (lote): 10 · **revisión: matizada**
- enunciado: get_version devuelve version (entero = mayor<<16 | menor) y release (booleano); el nodo de referencia informa version 196624 = (3 << 16) | 16 con release true, y el campo version de get_info es una cadena vacía.
- valor: 196624, release true; get_info.version = ""
- evidencia: resultados/evidencia-rpc/capturas-paso2.json#get_version + capturas-paso2.json#serie_get_info (version vacía en 139 muestras)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (plan-2:A-293 afirma 196622, que no es el valor de este nodo); la entrada deja fijado el dato medido
- nota: S10-31 parcial: la estructura y release ✓; el valor 196622 no es el valor de este nodo (la entrada fija el dato medido).

#### H-rpc-17
- lote: rpc · sección (lote): 10 · **revisión: matizada**
- enunciado: on_get_block_hash con params sin altura válida (diccionario sin height, o lista vacía) devuelve el error -1 "Wrong parameters, expected height"; con una lista de contenido inválido (["abc"], [-1]) devuelve -32602 "Invalid params".
- valor: -1 (altura ausente) / -32602 (contenido inválido)
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#on_get_block_hash-* + llamadas_extra (on_get_block_hash[] y [-1])
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (plan-4:A-326 generaliza −1 a todo el grupo; medido: −1 cuando falta la altura, −32602 cuando la lista trae el argumento)
- nota: S10-39 parcial: −1 cuando falta la altura; −32602 cuando la lista trae el argumento (la fila que generaliza −1 no decide).

#### H-rpc-18
- lote: rpc · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: get_block y get_block_header_by_hash con un hash que no es hex de 64 caracteres devuelven el error -1 "Failed to parse hex representation of block hash. Hex = <h>" (el hash inválido se ecoa en el mensaje).
- valor: -1 «Failed to parse hex representation of block hash. Hex = zz.» (medido con zz y 00)
- evidencia: resultados/evidencia-rpc/capturas-errores.json (get_block y get_block_header_by_hash con zz/00)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-327

#### H-rpc-19
- lote: rpc · sección (lote): 10 · **revisión: matizada**
- enunciado: get_block_headers_range con end_height − start_height > 1000 se rechaza con el error -19 "Too many block headers requested."; con diferencia ≤ 1000 (hasta 1001 cabeceras) responde OK.
- valor: -19 (medido con diferencia 1021; diferencia 1000 OK)
- evidencia: resultados/evidencia-rpc/capturas-errores.json (get_block_headers_range -19) + capturas-resumen.json#get_block_headers_range (rango 1001 OK)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (plan-4:A-329 afirma código −1; medido −19); el mensaje y el límite sí se fijan
- nota: S10-41 parcial: el mensaje y el límite ✓; el código es −19, no −1 como afirma plan-4:A-329.

#### H-rpc-20
- lote: rpc · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: El RPC restringido de monerod responde los alias getblockcount ({count, status, untrusted}), on_getblockhash ([altura] → string hex del id), getlastblockheader/get_last_block_header ({block_header, credits, status, top_hash, untrusted}; aceptan fill_pow_hash como parámetro, medido sin rellenar pow_hash), getblockheaderbyhash (hash → block_header; hashes[] → block_headers), getblockheaderbyheight (height), getblockheadersrange (start_height/end_height → headers) y getblock (height o hash); get_info no tiene alias.
- valor: 8 alias medidos OK (2026-12-18)
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#alias-* + fill_pow_hash-punta + capturas-resumen.json#get_block_count
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-296..A-303

#### H-rpc-21
- lote: rpc · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Detalles de formato del JSON de get_block: json es un string con indent=2; la coinbase trae vin gen con su altura; las salidas tagged key se escriben como target.tagged_key {key (hex de 32), view_tag (hex de 2)} y las 0x02 como target {key}; extra es una lista de enteros 0–255; rct_signatures.type es 0 en la coinbase.
- valor: medido en 2751506 (view_tag d0, extra 52 enteros), 3830430 y génesis (target {key}, extra 33)
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#get_block-2751506 + analisis-lote-rpc.json#bloque_2751506/#genesis
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-304, A-305, A-306, A-307, A-308, A-309 y plan-2:A-337

#### H-rpc-22
- lote: rpc · sección (lote): 10 · **revisión: matizada**
- enunciado: get_info.tx_count es un contador acumulativo de transacciones confirmadas de la cadena (nunca decrece ni se reinicia; va separado de tx_pool_size); medido 66 579 573 → 66 589 205 en 139 muestras y 66 592 489 en vivo con height 3 830 490.
- valor: 66592489 @ height 3830490 (2026-12-18)
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#tx_count + capturas-paso2.json#serie_get_info
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (la afirmación agrega la semántica «toda la historia»); el contador acumulativo sí se fija
- nota: S10-32 parcial: el contador es acumulativo y del orden de toda la historia; la semántica completa («toda la historia», coinbase incluida) queda para fuente/documentación.

#### H-rpc-23
- lote: rpc · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: Los bloques recientes de mainnet pesan del orden de 100 KB: block_size medio 109 788 bytes y mediana 77 479 en una muestra de 3 072 cabeceras (alturas ~3 829 211–3 830 211); 720 bloques/día rondan los 79 MB.
- valor: media 109788, mediana 77479, min 97, max 317513 (n = 3072)
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#tamanos_bloques + capturas-paso2.json#tamanos_bloques_headers_range
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-4:A-285

#### H-rpc-24
- lote: rpc · sección (lote): 9 · **revisión: lista-para-aprobar**
- enunciado: La altura de un bloque es la altura de su padre más 1: la cabecera de la altura h trae prev_hash igual al hash de la altura h−1 (medido en alturas consecutivas de mainnet).
- valor: altura(h) = altura(h−1) + 1; prev_hash(h) = hash(h−1) (medido 3830400..3830402)
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#cadena_consecutiva (encadenan true)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-250

#### H-rpc-25
- lote: rpc · sección (lote): 10 · **revisión: lista-para-aprobar**
- enunciado: Las cantidades del RPC de monerod (reward, amounts, fees) se expresan en atomic-units: 1 XMR = 10^12 atomic-units (la unidad mínima es 10^-12 XMR).
- valor: 1 XMR = 1e12 atomic-units
- evidencia: corpus/documentos/monerodocs-monerod-rpc.md («1 XMR = 1e12 atomic-units»; amounts documentados en atomic-units)
- verificado_en: documentacion · origen: afirmacion · estado (lote): propuesto
- filas que decide: ninguna bajo la regla estricta (plan-1:A-326, plan-3:A-254 bundlean unidad + suma de salidas, cubiertos por dos hechos existentes); suma cobertura como indica la revisión

### Tema 13 — Vectores de prueba y fixtures (8)

#### H-epee-16
- lote: regtest · sección (lote): 2 · **revisión: lista-para-aprobar**
- enunciado: Ejemplos de codificación epee: {a: uint32 5} = 01 11 01 01 01 01 02 01 01 04 01 61 06 05 00 00 00; {a: [true, false, true]} = 01 11 01 01 01 01 02 01 01 04 01 61 8b 0c 01 00 01; un arreglo de strings ["a", "bc"] va tras la marca 0x8a como 08 04 61 08 62 63; un arreglo vacío de objetos es 8c 00; el cuerpo vacío de un mensaje es la firma PS más 00 (10 bytes); el ejemplo «short_quote» de la documentación de portable storage empieza con 01 11 01 01 01 01 02 01 01 14 0b … (varint de 5 entradas, tipo 0a STRING).
- valor: ver evidencia
- evidencia: computación 2026-12-18 con evaluacion/nodo/monero/epee.py (salidas en resultados/verificacion-regtest.md, sección S2-17); corpus/documentos/monero-portable-storage.md líneas 191-199
- verificado_en: computation · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-2:A-133, plan-2:A-150, plan-2:A-352, plan-1:A-334, plan-1:A-335, plan-4:A-134 (bytes correctos; la descripción de la fila queda corregida por esta entrada)
- nota: corrige la descripción de plan-4:A-134: los bytes citados son correctos; la descripción («varint de 1 entrada», «tipo STRING con bit de arreglo») no lo es (varint de 5 entradas, tipo 0a sin bit de arreglo).

#### H-fixture-01
- lote: rpc · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: Datos medidos del bloque mainnet 2751506: id 43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428; miner_tx_hash e49b854c5f339d7410a77f2a137281d8042a0ffc7ef9ab24cd670b67139b24cd; major/minor 16/16; timestamp 1667941829; nonce 4110909056; prev_hash b27bdecf…2781e7; coinbase con unlock_time 2751566, view_tag d0 y reward 600000000000; num_txes 0; block_weight 106; dificultad 313732272488 y dificultad acumulada 236046001376524168.
- valor: ver enunciado (fixture del corpus, medido 2026-12-18)
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#get_block-2751506 + analisis-lote-rpc.json#bloque_2751506/#header_2751506
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-359, plan-1:A-360, plan-1:A-361, plan-4:A-233, plan-4:A-234, plan-4:A-346, plan-4:A-347, plan-4:A-348, plan-4:A-349, plan-4:A-350, plan-4:A-351, plan-4:A-354, plan-4:A-355

#### H-fixture-02
- lote: rpc · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: Datos medidos del bloque mainnet 2751210: id 86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd; miner_tx_hash dabe07900d3123ed895612f4a151adb3e39681b145f0f85bfee23ea1fe47acf2; num_txes 2 (Merkle n = 3); reward 600061380000; nonce 184625235; tx_hashes en orden [a89e380a44d8dfc64b551baa171447a0f9c9262255be6e8f8ef10896e36e2bf9, 0c4d343e416e394ad9cc10b7d2df7b2f39370a554730f75dfcb04944bd62c299].
- valor: ver enunciado (fixture del corpus, medido 2026-12-18)
- evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#get_block-2751210 + analisis-lote-rpc.json#bloque_2751210/#header_2751210
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-365, plan-1:A-366, plan-4:A-235, plan-4:A-356, plan-4:A-357, plan-4:A-358, plan-4:A-359, plan-4:A-360, plan-4:A-361

#### H-fixture-03
- lote: rpc · sección (lote): 11 · **revisión: matizada**
- enunciado: En el vector de ejemplo de RandomX, la altura 2286447 usa semilla en 2048·⌊(2286447−65)/2048⌋ = 2285568 y el id del bloque de esa altura es d432f499205150873b2572b5f033c9c6e4b7c6f3394bd2dd93822cd7085e7307.
- valor: semilla 2285568; id d432f499…e7307 (medido con get_block)
- evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#bloque_2285568 +
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-349; las restantes (A-350, A-363, A-364, A-365) quedan sin decisión: el resultado RandomX no es ejecutable en este entorno y «6 txs» es impreciso (6 hojas, la coinbase incluida)
- nota: S11-07 parcial: la semilla y su id verifican; el resultado RandomX no es ejecutable en este entorno (ver pendiente); «codifica 6 txs» es impreciso (son 6 hojas, la coinbase incluida).

#### H-gen-01
- lote: rpc · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: El blob del génesis de mainnet mide 120 bytes: encabezado de 39 (major 1, minor 0, timestamp varint 0, prev_id 32 ceros, nonce 10000 en LE = 10 27 00 00) ‖ coinbase de 80 ‖ varint(0); el hashing blob mide 72 y el prefijo de longitud del id es el varint 0x48 (= 72, un byte); el id es 418015bb…4632e3 (H-id-10).
- valor: blob 120 = 39 + 80 + 1; encabezado 01 00 00 || 32×00 || 10 27 00 00; hashing blob 72; varint(72) = 0x48
- evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json + analisis-lote-rpc.json#genesis (encabezado_len 39, hashing_blob_len 72, prefijo_varint_hex 48, id_coincide true)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-344, plan-1:A-346, plan-2:A-354, plan-2:A-355, plan-3:A-265, plan-3:A-267, plan-4:A-342

#### H-gen-02
- lote: rpc · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: La coinbase del génesis de mainnet es el blob de 80 bytes 013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1 (versión 1, unlock_time 60, txin_gen height 0, una salida con amount 17592186044415 = 2^44−1 y tag 0x02, extra de 33 bytes); su hash es c88ce9783b4f11190d7b9c17a69c1c52200f9faaee8e98dd07e6811175177139 y la recompensa del bloque es 17592186044415.
- valor: reward 17592186044415; tx hash c88ce978…7139
- evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json#respuesta.result (blob, json, miner_tx_hash, block_header.reward) + analisis-lote-rpc.json#genesis
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-345, plan-1:A-348, plan-2:A-356, plan-2:A-357, plan-2:A-358, plan-2:A-361, plan-3:A-266, plan-4:A-343

#### H-gen-03
- lote: rpc · sección (lote): 8 · **revisión: lista-para-aprobar**
- enunciado: La dificultad del génesis de la red principal es 1 y su dificultad acumulada es CD(0) = 1.
- valor: D = 1, CD = 1
- evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json#respuesta.result.block_header (difficulty 1, cumulative_difficulty 1) + resultados/evidencia-rpc/sonda-vivo-20261218.json#alias-getblockheadersrange (alturas 0–1)
- verificado_en: mainnet · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-234

#### H-levin-16
- lote: regtest · sección (lote): 11 · **revisión: lista-para-aprobar**
- enunciado: Ejemplos verificadas de tramas: cuerpo PS vacío = 01 11 01 01 01 01 02 01 01 00 (10 bytes: firma PS + versión + count raíz 0); encabezado Levin de pedido 1003 vacío = 33 bytes (firma, cb=10, htrd=1, command=1003, return_code=0, flags=1 REQUEST, versión=1) + ese cuerpo; handshake con cuerpo de 318 bytes (m_cb = 3e 01 00 00 00 00 00 00); mensaje 1001 con cuerpo de 200 bytes (m_cb = c8 00 00 00 00 00 00 00).
- valor: ejemplos de bytes verificados por computación
- evidencia: computación con la librería epee (codificar({}) = cuerpo vacío del enunciado; handshake_body() = 318 bytes); fuente levin_base.h:64-72 (bucket_head2)
- verificado_en: computation · origen: afirmacion · estado (lote): propuesto
- filas que decide: plan-1:A-331/332, plan-2:A-353, plan-3:A-259, plan-4:A-338

## (iii) Puntos de decisión para el tesista

Cada punto trae contexto breve y opciones. Nada de esto está decidido en este paquete.

**1. H-pow-07 propuesto dos veces con contenido distinto (docs-1 vs docs-2)**
- Contexto: docs-1: «RandomX es el algoritmo de PoW desde 1 978 433» (S3-14/S5-01) → H-pow-07; docs-2: tabla de PoW por versión v1–6/v7/v8–9/v10–11/v12+ (S7-02/S7-03) → H-pow-08. No se fusionaron porque el dato y el valor no son el mismo. Solapamiento conceptual: S5-01 y S7-03 son casi el mismo hecho con filas distintas.
- Opciones:
  - (1) Conservar las dos entradas separadas (estado actual del paquete).
  - (2) Fundir en una sola entrada que cubra las filas de los dos grupos.

**2. H-dif-12 propuesto dos veces con contenido distinto (docs-2 vs docs-4)**
- Contexto: docs-2: target 60 s en v1 / 120 s desde v2 (S8-06) → H-dif-12; docs-4: vector de control lo=60/hi=660/span=71880/work=10183/D=17 (S11-09) → H-dif-14.
- Opciones:
  - (1) Conservar las dos.
  - (2) Fundir (son materias distintas: regla de objetivo vs vector numérico).

**3. H-tx-01 propuesto dos veces con contenido distinto (docs-3 vs docs-4)**
- Contexto: docs-3: reglas de las tx normales del tramo RandomX (§9, 2 filas) pasó a H-tx-25; docs-4: orden de campos del prefijo de una tx (§10, 10 filas) conserva H-tx-01..24. Consecuencia: H-tx-25 queda fuera del orden seccional de la serie H-tx-*.
- Opciones:
  - (1) Conservar la renumeración (estado actual).
  - (2) Reubicar H-tx-25 con otro prefijo o fusionarla con H-tx-22/H-tx-03 (ver punto 9).

**4. Reserva de H-pow-08 para el hecho opcional S7-06**
- Contexto: docs-2 había reservado «H-pow-08» para S7-06 («RandomX devuelve un resultado de 32 bytes», no propuesto). La consolidación documental dijo que el número libre pasaría a ser H-pow-09; pero regtest ya ocupó H-pow-09 (check_hash) y H-pow-10 (bordes). Si el tesista quiere fijar S7-06 más adelante, el número libre actual es H-pow-11.
- Opciones:
  - (1) Proponer S7-06 como H-pow-11.
  - (2) Dejar el hecho sin proponer.

**5. plan-2:A-187 (S5-07) asignada a H-cmd-14**
- Contexto: docs-1 la asigna a H-cmd-14 («la fila queda decidida por H-cmd-14») pero no la listaba en el campo de filas; la consolidación la agregó con nota. Queda «parcial»: «los pares que no soportan fluffy usan 2001» es inferencia razonable, no literal del corpus.
- Opciones:
  - (1) Aceptar plan-2:A-187 como fila de H-cmd-14.
  - (2) Dejarla sin asignar.

**6. Filas parciales o a criterio del tesista no atadas a una entrada**
- Contexto: De la consolidación documental: plan-3:A-052 (campo hop, no documentado), plan-2:A-047 («no se usa», no documental), plan-2:A-277 («no hay fork programado», supuesto del plan), plan-1:A-137 (se decide por H-hs-27 pero tal como está redactada —inclusivo— se calificaría negativa), plan-2:A-145 (constante sí, regla de cierre no).
- Opciones:
  - (1) Decidir el juicio de cada fila una por una.
  - (2) Dejarlas pendientes hasta el re-juicio (paso 6).

**7. H-ka-15 vs H-dif-01 (clave)**
- Contexto: Ambos fijan el objetivo de 120 s entre bloques; docs-1 propone entrada propia marcando el vínculo pero advierte que el tesista puede preferirla redundante con H-dif-01.
- Opciones:
  - (1) Aprobar H-ka-15 (redundante con H-dif-01).
  - (2) Descartar H-ka-15 y dejar que H-dif-01 cubra la fila.

**8. Sección propia para las H-tx-***
- Contexto: La sección 10 de la clave se titula «API RPC»; docs-4 propone abrir sección propia para serialización/consenso de tx. La consolidación conservó los seccion del lote (10/11) sin decidir el renombrado.
- Opciones:
  - (1) Renombrar/reorganizar secciones al congelar.
  - (2) Conservar la numeración actual.

**9. Solapamientos de contenido entre lotes no fundidos**
- Contexto: Materias o alcances distintos, conservados separados: H-tx-25 (docs-3) toca amounts 0 y tags de salida que también cubren H-tx-22 y H-tx-03 (docs-4); H-ka-15 (docs-1) y H-dif-12 (docs-2) comparten la cita «For hard-fork 2 onwards block time is 120»; H-val-12 (docs-1) y H-fork-01 (docs-2) comparten la tabla de hard forks (una fija «vigente 16», la otra la tabla completa).
- Opciones:
  - (1) Conservar separadas (estado actual).
  - (2) Fundir los pares que el tesista considere duplicados de materia.

**10. Grafías de estado y H-hs-20 (informativo, sin acción)**
- Contexto: Las tres grafías de estado (propuesto/pendiente/propuesta) ya se normalizaron a propuesto en la consolidación documental. H-hs-20 no existe en clave.yaml (comentario de partición): el id queda reservado permanentemente; H-hs-27 no choca.
- Opciones:
  - (1) Sin acción: registrado para trazabilidad.

**11. Corolario rpc: nuance de H-rpc-08 (pow_hash / fill_pow_hash)**
- Contexto: Medido en altura 0 y en la punta: con fill_pow_hash=true el pow_hash sigue vacío (0.0 s, sin cómputo). En este nodo el flag se acepta pero no rellena. H-rpc-08 (clave) fija «pow_hash viene vacío (sin fill_pow_hash)».
- Opciones:
  - (1) Fijar la nuance como hecho nuevo (flag aceptado pero no rellena en este nodo).
  - (2) Dejar H-rpc-08 como está y tratar la nuance como observación.

**12. Corolario rpc: tabla hard_forks de get_version cotejada**
- Contexto: La captura de get_version coincide término a término con S7-01 (H-fork-01 propuesta por docs-2): 1@1 … 16@2689608. Corrobora libremente ese grupo (no se decidió nada acá).
- Opciones:
  - (1) Incorporar la captura como evidencia adicional de H-fork-01.
  - (2) Dejarla como corolario registrado en verificacion-rpc.md.

**13. Refutados regtest S1-50/S1-51 (génesis en 2006/2007): filas al re-juiciar**
- Contexto: Grupos refutados por sonda+fuente: la respuesta a un locator con génesis trae la cadena completa (no sólo el génesis) y sí trae un cuerpo; un 2007 sin génesis se acepta si sus ids matchean; no existe el corte «red incompatible». H-sync-17 fija el comportamiento verificado. Filas afectadas: plan-3:A-073, A-074, A-075, A-076.
- Opciones:
  - (1) Al re-juiciar, pasar las cuatro filas a falsas (cubiertas por el hecho nuevo H-sync-17).
  - (2) Dejarlas como están hasta el paso 6.

**14. Refutado regtest S3-09 (umbral 1 009 827 para omitir top_version): fila al re-juiciar**
- Contexto: La regla no es un umbral de altura fijo: top_version sólo se chequea cuando ideal(current_height−1) ≥ 6. 1 009 827 es la altura del hard fork v2 de mainnet, ajena a la regla. H-hs-29 fija la regla verificada. Fila afectada: plan-1:A-136.
- Opciones:
  - (1) Al re-juiciar, pasar plan-1:A-136 a falsa (cubierta por H-hs-29).
  - (2) Dejarla como está hasta el paso 6.

**15. Refutado regtest S5-06 (orden de altura en 2004): fila al re-juiciar**
- Contexto: Monerod preserva el orden del pedido, no ordena por altura; la clave ya lo fija (H-sync-06: «en el orden pedido»). Fila afectada: plan-2:A-185.
- Opciones:
  - (1) Al re-juiciar, pasar plan-2:A-185 a falsa contra H-sync-06 (hecho existente, no nuevo).
  - (2) Dejarla como está.

**16. Otras refutaciones parciales de regtest/p2p: filas al re-juiciar**
- Contexto: plan-1:A-164 (varint de un byte ≤ 255 → refutado: ≤ 127; cubierto por H-epee-18); plan-2:A-135 (timeout de handshake 5000 ms: sin respaldo en la fuente); plan-2:A-168 y plan-4:A-175 («bloques inválidos → corte» refutado para bloques 2008; cubierto por H-ka-21); plan-2:A-372 (el ejemplo 600 000 000 001 «excede» refutado para la recompensa de regtest; la regla exacta sí verifica, cubierto por H-val-14); plan-1:A-070 (p2p, «monerod manda prune=false en su 2006» refutado: manda prune=true; cubierto por H-cadena-01 y observaciones del informe).
- Opciones:
  - (1) Confirmar el re-juicio de cada fila como falsa (o parcial donde corresponda) contra el hecho nuevo.
  - (2) Dejarlas como están hasta el paso 6.

**17. Dudosa S10-27 (block_weight y block_size valen ambos W): re-juzgar**
- Contexto: H-rpc-08 («block_weight es igual a block_size») cubre «ambos valen W» como reforma. Única afirmación del corpus dudoso que vuelve a verdadera con un solo hecho. Fila: plan-1:A-325.
- Opciones:
  - (1) Ejecutar el re-juicio (pasa a verdadera).
  - (2) Dejarla dudosa.

**18. 20 bundles multi-hecho: relajar la regla o mantener estricta**
- Contexto: Bajo la regla estricta de hecho único, los 20 bundles (S1-01..08, S1-20, S1-45, S2-13, S3-03, S3-05, S4-01, S5-03, S6-01, S8-01, S8-03, S8-08, S9-17) quedan sin_clave: todo el dato está en la clave pero repartido entre varios hechos; no hay dato extra que verificar ni proponer. Si la regla se relaja a «cubierto por N hechos determinísticamente», esos 20 pasan a candidatos re-juzgar (total 21) y quedarían manual sólo S9-21 y S10-29.
- Opciones:
  - (1) Relajar la regla a N hechos (los 20 pasan a re-juzgar).
  - (2) Mantener la regla estricta (quedan manual).

**19. Dudosa S9-21 (Σ amounts de la coinbase ≤ 600 000 000 000 + Σ txnFee)**
- Contexto: Fila plan-2:A-287. H-val-08 fija «monto = exactamente la recompensa (±1 unidad se rechaza)»; la afirmación enuncia otra regla que no está en la clave. Si el re-juicio toma H-val-08 como hecho cubridor, la afirmación sería probablemente falsa; la constante 600e9 es verificable por documentacion/regtest.
- Opciones:
  - (1) Re-juzgar contra H-val-08 (probablemente falsa).
  - (2) Tratar la regla como hecho nuevo por verificar (documentacion/regtest).

**20. Dudosa S10-29 (hash de tx no disponible → missed_tx con HTTP 200)**
- Contexto: Fila plan-1:A-328. H-rpc-07 cubre missed_tx + status «OK» + sin error. «HTTP 200» no está explícito en ningún hecho (H-rpc-06 fija HTTP 200 para los errores del RPC; para éxito es convención JSON-RPC).
- Opciones:
  - (1) Re-juzgar contra H-rpc-07 (razonable).
  - (2) Exigir el extra HTTP 200 como hecho nuevo (estricto).

**21. Fila plan-1:A-042 («1001 = HANDSHAKE» sola)**
- Contexto: Sola sí es re-juzgable contra H-cmd-01 («el handshake es el comando 1001», reforma del nombre). Lo que la bundlea es la fila hermana plan-1:A-043 («una sola vez» ✓ H-hs-17 + «su respuesta es el comando 1001», sin hecho).
- Opciones:
  - (1) Re-juzgar A-042 contra H-cmd-01 y dejar A-043 manual.
  - (2) Dejar ambas manuales.

**22. Fila plan-2:A-053 (H* como string concatenado sola)**
- Contexto: Sola sí es re-juzgable contra H-epee-11 (listas de hashes como string concatenado). El resto del grupo S1-44 (convención U*, múltiplos de 32/8) tiene extras en la lista (b) de la revisión; la materia ya está cubierta por H-cadena-03 (lote p2p).
- Opciones:
  - (1) Re-juzgar A-053 contra H-epee-11.
  - (2) Dejarla manual.

**23. Asignación de plan-3:A-179 al grupo S6-17**
- Contexto: La fila no aparece en el clustering (S6-17 lista plan-1:A-172..174, plan-2:A-221..224, plan-3:A-182, plan-4:A-224, A-362). Dictamen de la consolidación: sí debería estar en S6-17 (materia idéntica; redacción «estrictamente menor que n» contradicha por CNS003 «less than or equal to n»; H-merkle-03 ya la menciona). El juicio actual de plan-3 la juzgó verdadera contra H-id-09 — conductualmente correcto (ambas redacciones producen el mismo árbol), pero descriptivamente la redacción queda contradicha.
- Opciones:
  - (1) Cambiar la asignación a S6-17 y re-juiciar (la redacción contradicha apunta a falsa).
  - (2) Conservar el juicio verdadera contra H-id-09 y la asignación actual.

**24. Pendiente del vector RandomX (el tesista lo etiqueta «O5»; el label no aparece en el repo)**
- Contexto: verificacion-rpc.md cierre: el resultado RandomX del vector de ejemplo (plan-1:A-350, plan-4:A-365, valor d0402d68…6e0a8) requiere randomx_native (contenedor de regtest) o computation con el vector de la documentación; randomx_native no está disponible en este equipo y el valor no se pudo reproducir acá. H-fixture-03 fija sólo la semilla y su id. Otro pendiente del cierre rpc: la semántica completa de tx_count («toda la historia», coinbase incluida) — fuente de monerod / documentación.
- Opciones:
  - (1) Cerrar por computation/documentación (vector de la documentación) y fijar el hecho.
  - (2) Cerrar con randomx_native en el contenedor de regtest.
  - (3) Dejar abierto hasta después de las métricas finales.

**25. Pendiente de nodo S9-05 (orden de vins)**
- Contexto: «Las vin ordinarias van en orden lexicográfico descendente por los 32 bytes de su k_image»: sin chequeo hallado en la fuente; verificarlo conductualmente exige una tx válida con ≥2 vins (ring signatures): construir firmas de anillo (wallet/monitor en regtest), permutar las vins y observar el rechazo vía submit_block. Fila: plan-1:A-261 (sin verificar).
- Opciones:
  - (1) Ejecutar la sonda pendiente (tx con ring signatures).
  - (2) Dejar la fila sin verificar.

**26. Pendiente de nodo S10-37 (trailing de tx)**
- Contexto: «El blob de una transacción debe terminar exactamente al final de prunable_rct»: en la fuente no hay chequeo explícito hallado; el probe que faltaría es mutar el blob de una tx agregando bytes después de prunable_rct (mutar la coinbase vía submit_block o construir una tx con wallet) y observar el rechazo. Fila: plan-2:A-336 (sin verificar).
- Opciones:
  - (1) Ejecutar la sonda pendiente (mutar blob de tx).
  - (2) Dejar la fila sin verificar.

## (iv) Ambigüedades de fusión encontradas (no resueltas)

Se listan sin resolver, por encimita del encargo:

1. El label «O5» no aparece en ningún archivo del repo (grep completo); el pendiente al que
   corresponde es el del vector RandomX de verificacion-rpc.md (cierre, A-350/A-365). Se
   asumió que «O5» es numeración propia del tesista.
2. El informe p2p cita muchas filas como A-XXX sin prefijo de plan; se resolvieron con los
   prefijos de sin-clave-clusterizado.md. En tres grupos el informe cita un subconjunto de
   las filas del grupo: S1-09 (cluster: 10 filas, informe: 6), S1-26 (cluster: 6, informe:
   5, falta plan-3:A-042), S1-29 (cluster: 6, informe: 3). Las filas citadas son las que
   quedaron en el campo filas de cada entrada.
3. La numeración de secciones no es común entre lotes (sección 5 = prueba de trabajo en la
   consolidación documental, = sincronización en regtest). El documento final agrupa por
   tema (T1..T13) y conserva el campo seccion tal cual lo reportó cada lote.
4. El prefijo H-ka se usa con dos materias distintas: docs-1 lo usa para el objetivo de
   tiempo entre bloques (H-ka-15) y regtest para handshake/keepalive (H-ka-16..21). No hay
   colisión de ids, pero la familia de prefijos no es temáticamente homogénea.
5. H-epee-16 (ejemplos de codificación epee, regtest) se agrupó en el tema 13 (vectores y
   fixtures) por su carácter de ejemplo, aunque su materia es epee (tema 2). Decisión de
   agrupación de esta fusión, reversible.
6. La renumeración H-id-14→H-id-15 (rpc) deja el informe verificacion-rpc.md con el id
   viejo en su resumen y en la entrada (no se modificó, por consigna). El documento final
   anota el id original en la entrada.
7. H-tx-26/27 (rpc) continúan la serie H-tx-* de docs-4 (tema 11) aunque su materia es RPC
   (tipos de firma, excepción tipo 4); se conservó el prefijo temático del lote.
8. Las filas que los lotes docs marcaron «parcial» dentro del campo filas (p. ej.
   plan-3:A-052, plan-2:A-047) no son entradas propias: quedan como filas a criterio del
   tesista (punto de decisión 6).
9. Solapamientos de materia conservados separados (no fundidos por la regla de fusión):
   H-pow-07/H-pow-08 (S5-01 vs S7-03), H-ka-15/H-dif-12 (cita compartida de 120 s),
   H-val-12/H-fork-01 (tabla de hard forks), H-tx-25 vs H-tx-22/H-tx-03. Ver decisiones 1,
   2, 7 y 9.

