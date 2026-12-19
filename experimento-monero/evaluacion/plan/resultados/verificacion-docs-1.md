# Verificación documental — lote 1 (secciones 1 a 5, triage `documentacion`)

Paso 5 del procedimiento de evaluación de planes (M5). Verificación contra el corpus
(`experimento-monero/corpus/documentos/`, 24 documentos). No se modificaron `clave.yaml`,
juicios, planes ni afirmaciones: las entradas de clave son propuestas para revisión del
tesista antes de las métricas finales.

Lote: 19 grupos (S1: 8, S2: 2, S3: 6, S4: 1, S5: 2). Ninguno de los 5 grupos con
`discrepancia` entre planes del clustering cae en este lote (S1-21, S2-07 y S4-04 son
`regtest`; S6-17 y S10-25 son de otras secciones).

Convención de las entradas propuestas: `estado: propuesto` (las congela el tesista tras
revisar), `verificado_en: documentacion`, `origen: afirmacion`. Los ids propuestos no
chocan con los 142 hechos de la clave congelada (máximos actuales: H-levin-10, H-cmd-12,
H-epee-14, H-hs-26, H-ka-14, H-pow-06, H-val-11).

## Resumen

| Veredicto | Grupos |
|---|---|
| `apoyada` | 11 (S1-19, S1-28, S1-35, S1-49, S2-08, S3-08, S3-13, S3-14, S4-15, S5-01, S5-07) |
| `contradicha` | 2 (S3-10, S3-15) |
| `conflicto` (documentos entre sí) | 0 |
| `no-en-documentacion` | 6 (S1-25, S1-36, S1-46, S1-47, S2-16, S3-06) |

Entradas de clave propuestas: 10 (H-cmd-13, H-cmd-14, H-cmd-15, H-levin-11, H-epee-15,
H-val-12, H-val-13, H-hs-27, H-pow-07, H-ka-15). H-pow-07 cubre dos grupos (S3-14 y
S5-01). Cuatro apoyos son parciales (se indica en cada caso qué parte queda sin cubrir).

Observación transversal sobre la tabla de hard forks (afecta a S3-08/S3-14 y al lote de
la tabla de alturas, no a estos grupos): las alturas coinciden entre documentos, pero las
fechas difieren — el libro de Cuprate da v12 «Oct 18 2019 (1571419280)» y v16 «Jun 30
2022 (1656629118)», mientras monero-readme y monerodocs-technical-specs dan 2019-11-30
y 2022-08-14. Ninguna afirmación de este lote depende de la fecha.

---

## Sección 1

### S1-19. Los comandos de la base P2P parten de 1000 y los del protocolo de bloques de 2000

**Veredicto: apoyada.** `corpus/documentos/monero-levin-protocol.md` enumera exhaustivamente
las dos bases: «P2P (Admin) Commands» 1001–1007 (Handshake, Timed Sync, Ping, Stat Info,
Network State, Peer ID, Support Flags) y «Cryptonote Protocol Commands» 2001–2009 (New
Block … Request Fluffy Missing TX). Bases 1000/2000 con comandos que arrancan en 1001/2001
es consistente con esa enumeración; ningún documento la contradice.

**Entrada propuesta:**

```yaml
- id: H-cmd-13
  seccion: 1
  enunciado: "Los comandos se agrupan en dos bases: la base P2P (administración) parte de 1000 y la del protocolo de bloques (cryptonote) de 2000; el documento de Levin los enumera 1001–1007 y 2001–2009."
  valor: "base 1000 (P2P/admin), base 2000 (bloques/cryptonote)"
  evidencia: corpus/documentos/monero-levin-protocol.md — «P2P (Admin) Commands» (1001 Handshake … 1007 Support Flags) y «Cryptonote Protocol Commands» (2001 New Block … 2009 Request Fluffy Missing TX)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-2:A-035.

### S1-25. El campo local_time (u64) pertenece al formato antiguo del protocolo; en el formato moderno no se envía

**Veredicto: no-en-documentacion.** `grep -rn "local_time"` sobre el corpus no da
coincidencias. El libro de Cuprate documenta la respuesta de handshake (1001) y la de timed
sync (1002) sólo con `node_data`, `payload_data` y `local_peerlist_new`; `local_time` no
aparece ni como campo vigente ni como histórico. Es una afirmación histórica sobre el
formato que el corpus no cubre.

Sin entrada propuesta. Filas que quedan sin decidir por documentación: plan-1:A-050,
plan-3:A-039, plan-3:A-040, plan-3:A-134, plan-3:A-135.

### S1-28. El comando 2001 se llama NOTIFY_NEW_BLOCK (notificación): lleva b (block_complete_entry) y current_blockchain_height (u64), opcionalmente hop (u32); monerod no lo usa (anuncia con 2008)

**Veredicto: apoyada (parcial).**
- `corpus/documentos/monero-levin-protocol.md`: «(`2001` Notification) New Block».
- `corpus/documentos/cuprate-monero-book.md`: «### Notify New Block … ID: `2001`» con campos
  `b` (Block Complete Entry, «The full block») y `current_blockchain_height` (u64, «The
  current chain height»).
- «monerod no lo usa (anuncia con 2008)»: la clave ya lo fija en H-cmd-09 (regtest); el
  libro dice del flujo alternativo al fluffy que «the other method is deprecated» (cap.
  «New Block»).
- Parcial: el campo `hop` (u32, opcional) que añade plan-3 (A-052) **no aparece** en
  ninguna tabla del libro ni en el documento de Levin.

**Entrada propuesta:**

```yaml
- id: H-cmd-14
  seccion: 1
  enunciado: El anuncio de bloque nuevo sin fluffy es el comando 2001 (NOTIFY_NEW_BLOCK, notificación), con cuerpo b (block complete entry) y current_blockchain_height (u64); monerod anuncia los bloques nuevos con 2008.
  valor: "2001 = NOTIFY_NEW_BLOCK {b, current_blockchain_height}"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «### Notify New Block … ID: `2001`» (campos b, current_blockchain_height); corpus/documentos/monero-levin-protocol.md — «(`2001` Notification) New Block»; clave H-cmd-09 (monerod anuncia con 2008)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-1:A-057, plan-1:A-058, plan-2:A-040, plan-2:A-076,
plan-3:A-050, plan-3:A-051, plan-4:A-053, plan-4:A-054. plan-3:A-052 (añade `hop`
opcional) queda **parcial**: la entrada cubre b y current_blockchain_height pero el `hop`
no está documentado en el corpus.

### S1-35. El 2009 (NOTIFY_REQUEST_FLUFFY_MISSING_TX) lleva block_hash (S de 32 bytes), current_blockchain_height (u64) y missing_tx_indices (U*); la respuesta normal es otro 2008

**Veredicto: apoyada.**
- `corpus/documentos/cuprate-monero-book.md` (tabla 2009): `block_hash` — «[u8; 32]
  serialized as a string», `current_blockchain_height` — «u64», `missing_tx_indices` — «A
  vector of u64 serialized as a single string».
- Respuesta: mismo libro, cap. «New Block»: «the first peer will then respond with again a
  new fluffy block notification but with the transactions requested» (2009 → 2008).
- `corpus/documentos/monero-levin-protocol.md`: «(`2009` Notification) Request Fluffy
  Missing TX».
- Nota: el número 2009 ya lo fija H-cmd-11 (regtest). Que «el nodo no lo usa» (plan-2
  A-047) no lo afirma ningún documento del corpus (es observación de regtest/capturas).

**Entrada propuesta:**

```yaml
- id: H-cmd-15
  seccion: 1
  enunciado: El pedido de transacciones faltantes (2009, NOTIFY_REQUEST_FLUFFY_MISSING_TX) lleva block_hash (string de 32 bytes), current_blockchain_height (u64) y missing_tx_indices (un string con los u64 concatenados, «the indices of the needed txs in the block»); la respuesta normal es otro 2008 con las txs pedidas.
  valor: "2009 {block_hash, current_blockchain_height, missing_tx_indices} → respuesta 2008"
  evidencia: "corpus/documentos/cuprate-monero-book.md — tabla «Notify Request Fluffy Missing Tx … ID: `2009`» y cap. «New Block» («the first peer will then respond with again a new fluffy block notification but with the transactions requested»); corpus/documentos/monero-levin-protocol.md — «(`2009` Notification) Request Fluffy Missing TX»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-1:A-079, plan-1:A-080, plan-3:A-089, plan-3:A-091,
plan-4:A-068. plan-2:A-047 queda parcial (el número y el tipo de comando sí; «no se usa»
no es documental).

### S1-36. missing_tx_indices: índices cero-based sobre tx_hashes, en orden ascendente, codificados como u64 little-endian concatenados, sin incluir la coinbase

**Veredicto: no-en-documentacion (parcial).** El libro de Cuprate documenta sólo la
codificación de contenedor: «A vector of u64 serialized as a single string» (tabla 2009).
Ningún documento del corpus afirma la semántica de los índices (cero-based sobre
tx_hashes, orden ascendente, exclusión de la coinbase) ni el little-endian de los u64.

Sin entrada nueva (la codificación «string de u64» queda cubierta por H-cmd-15 propuesta
en S1-35). Filas que quedan sin decidir: plan-1:A-081, plan-1:A-160; plan-3:A-090 queda
parcial (la codificación como string de u64 concatenados sí; el LE no está documentado).

### S1-46. La respuesta de handshake puede incluir una lista antigua local_peerlist (strings de bytes)

**Veredicto: no-en-documentacion.** `grep -rn "local_peerlist"` en el corpus sólo devuelve
las dos filas del libro de Cuprate con `local_peerlist_new` (handshake y timed sync
response). Ningún documento menciona una lista antigua `local_peerlist`.

Sin entrada propuesta. Fila que queda sin decidir: plan-3:A-035.

### S1-47. Un return code negativo en una respuesta indica que el request falló

**Veredicto: no-en-documentacion.** La documentación fija los valores positivos pero no
menciona los negativos: `corpus/documentos/cuprate-monero-book.md` — «This field represents
the status of the response from the peer, requests and notifications should set this to `0`
and successful responses should be `1`»; `corpus/documentos/monero-levin-protocol.md` —
«This is `0` for request messages». La clave fija 0 y 1 (H-levin-08, regtest) pero no los
negativos. No es contradicción (ningún documento afirma lo contrario), es un hueco.

Sin entrada propuesta. Fila que queda sin decidir: plan-4:A-025.

### S1-49. El protocolo Levin no incluye un identificador de petición ni un bit de sólo descarga

**Veredicto: apoyada (por enumeración exhaustiva).** El documento de Levin define el
formato completo del encabezado — Signature, Length, Expect Response, Command, Return
Code, Flags, Version — y de los flags sólo «`Q` … `S` … `B` … `E`» (más «Reserved» en el
diagrama). No existe ningún campo de identificador de petición ni ningún bit de descarga
en la enumeración; la afirmación negativa queda afirmada por agotamiento del formato.
El libro de Cuprate reproduce la misma tabla de campos (Signature/Size/Expect
Response/Command/Return Code/Flags/Protocol Version) y la tabla de bits de Flags
(Request/Response/Start Fragment/End Fragment/Dummy).

**Entrada propuesta:**

```yaml
- id: H-levin-11
  seccion: 1
  enunciado: El encabezado Levin no incluye identificador de petición ni bit de sólo descarga; los campos son firma, largo, espera de respuesta, comando, código de retorno, flags (bits Q, S, B, E; el resto reservado) y versión.
  valor: "sin request-id; flags sólo Q/S/B/E"
  evidencia: corpus/documentos/monero-levin-protocol.md — secciones «Header», «Signature», «Length», «Expect Response», «Command», «Return Code», «Flags» (Q/S/B/E) y «Version»; corpus/documentos/cuprate-monero-book.md — tabla de campos del encabezado y tabla de bits de Flags
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-2:A-030, plan-1:A-129.

## Sección 2

### S2-08. Los blobs de bloques y transacciones dentro de las cadenas epee usan un formato binario, no epee

**Veredicto: apoyada (parcial).**
- `corpus/documentos/monero-portable-storage.md` (Strings): «There is no specific encoding
  enforced, and in fact, many times binary blobs are stored as these strings.»
- `corpus/documentos/cuprate-monero-book.md` (Block Complete Entry): `block` — «bytes
  (epee string)», «The block blob»; `txs` — «depends on `pruned`».
- El formato interno del blob está descrito en formato binario (varints etc.) en
  `corpus/documentos/cryptonote-cns003-blockchain.md` (formato de bloque) y
  `cryptonote-cns004-transactions.md` (formato de tx, p. ej. Tabla 3.1 con varints).

Parcial: ningún documento dice literalmente «el contenido del blob no es epee»; la
afirmación se apoya en que los blobs viajan como strings opacos cuyo contenido se
especifica en formato binario en las specs CryptoNote.

**Entrada propuesta:**

```yaml
- id: H-epee-15
  seccion: 2
  enunciado: Los blobs de bloques y transacciones viajan dentro de epee como strings opacos (bytes), pero su contenido usa el formato binario de bloque/tx (varints etc., specs CryptoNote), no la serialización epee.
  valor: "blob binario dentro de un string epee"
  evidencia: "corpus/documentos/monero-portable-storage.md — «There is no specific encoding enforced, and in fact, many times binary blobs are stored as these strings»; corpus/documentos/cuprate-monero-book.md — Block Complete Entry (block: «bytes (epee string)», «The block blob»); corpus/documentos/cryptonote-cns004-transactions.md — Tabla 3.1 (formato binario de tx)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Fila que quedaría a decidir: plan-1:A-112.

### S2-16. Vectores binarios: los normales empiezan con V(cantidad); los de tamaño derivado del contexto no llevan ese prefijo

**Veredicto: no-en-documentacion.** El corpus ilustra la primera mitad pero no enuncia la
regla: `cryptonote-cns004-transactions.md` (Tabla 3.1) muestra `input_num` (varint) seguido
de `inputs`, `output_num` seguido de `outputs` y `extra_size` seguido de `extra`, es
decir arreglos precedidos por su cantidad. Pero ningún documento enuncia la regla general
de «vectores binarios» ni el caso de «tamaño derivado del contexto» sin prefijo. El
documento de portable storage describe los arreglos de epee (flag de arreglo + Count
varint), que es otro formato.

Sin entrada propuesta. Fila que queda sin decidir: plan-3:A-123.

## Sección 3

### S3-06. El my_port declarado por un par está dentro del rango 0–65535

**Veredicto: no-en-documentacion.** El libro de Cuprate documenta `my_port` como «u32»
(Basic Node Data: «The peer's inbound port, if the peer does not want inbound connections
this should be `0`») y la clave H-hs-05 fijó u32 con regtest; ningún documento afirma el
rango 0–65535 (que es el rango natural de un puerto TCP, no un dato del corpus).

Sin entrada propuesta. Fila que queda sin decidir: plan-1:A-131.

### S3-08. La versión de hard fork máxima esperable es 16 (desde la altura 2 689 608); no hay hard fork posterior activado ni programado en el rango de alturas de trabajo

**Veredicto: apoyada (parcial).**
- `corpus/documentos/cuprate-monero-book.md` (Mainnet Hard-Forks): última fila
  «| 16 | 2689608 | 0 | Jun 30 2022 (1656629118) |».
- `corpus/documentos/monero-readme.md` (tabla de upgrades): «| 2689608 | 2022-08-14 | v16 |
  v0.18.0.0 | v0.18.5.4 | forbid old v14 transaction format |».
- Parcial («ni programado»): el readme deja una fila comodín «| XXXXXXX | XXX-XX-XX | XXX |
  … |» con la nota «X's indicate that these details have not been determined as of commit
  date», es decir, la documentación no cierra el futuro: no afirma que no haya fork
  posterior programado, sólo que sus detalles están sin determinar. Las tablas disponibles
  (libro y readme) terminan en v16.

**Entrada propuesta** (acotada a lo documentado):

```yaml
- id: H-val-12
  seccion: 3
  enunciado: La versión de hard fork vigente en la tabla de mainnet es 16, desde la altura 2 689 608; las tablas de hard forks del corpus (libro de Cuprate, monero-readme) terminan en v16. El readme deja una fila para un upgrade futuro cuyos detalles están sin determinar, por lo que «no hay fork posterior programado» no es cerrable por documentación.
  valor: "v16 desde 2 689 608; tablas terminan en v16"
  evidencia: corpus/documentos/cuprate-monero-book.md — Mainnet Hard-Forks «| 16 | 2689608 | …»; corpus/documentos/monero-readme.md — tabla «2689608 | 2022-08-14 | v16» y fila comodín «XXXXXXX … X's indicate that these details have not been determined»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-1:A-135 y plan-4:A-155 (versión máxima 16 en el rango
de trabajo). plan-2:A-277 («no hay hard fork posterior a 16 programado», marcado supuesto
en el plan) queda a criterio del tesista: la documentación no lo afirma ni lo niega.

### S3-10. La lista local_peerlist_new de la respuesta de handshake tiene como máximo 250 elementos

**Veredicto: contradicha (en el borde).** El libro de Cuprate fija el límite como
exclusivo, no inclusivo:
- `corpus/documentos/cuprate-monero-book.md` (Handshake Response Checks): «The number of
  peers in the peer list is less than `250`.» (ídem en Timed Sync Response Checks).

El grupo normalizado dice «como máximo 250 elementos» y la cita de plan-1 (A-137) dice
«aceptar como máximo 250 elementos (límite inclusivo supuesto)»: inclusivo 250 vs.
documentado «less than 250» (máximo 249). El resto del dato (que la lista está acotada por
250 en las checks del receptor) sí está apoyado.

**Entrada propuesta:**

```yaml
- id: H-hs-27
  seccion: 3
  enunciado: Las checks del receptor sobre la respuesta de handshake (y del timed sync) exigen que la peerlist tenga menos de 250 elementos («less than 250», exclusivo); una lista de exactamente 250 no pasa la check documentada.
  valor: "< 250 (exclusivo)"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «Handshake Response Checks» y «Timed Sync Response Checks»: «The number of peers in the peer list is less than `250`.»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Fila que quedaría a decidir: plan-1:A-137 (con el valor correcto de la clave, la fila tal
como está redactada —inclusivo— se calificaría negativa).

### S3-13. CRYPTONOTE_MAX_BLOCK_NUMBER es 500 000 000; un current_height mayor es inválido

**Veredicto: apoyada (parcial).**
- `corpus/documentos/cryptonote-cns004-transactions.md` (§3.4 unlock_time): «If this value
  is less than CRYPTONOTE_MAX_BLOCK_NUMBER (500000000), then it is interpreted as the
  block height at which the funds are unlocked.» — el valor de la constante (500000000)
  está documentado.
- Parcial: la regla de validación («un current_height mayor es inválido») no aparece en el
  corpus; CNS004 usa la constante como umbral de unlock_time, no como cota de altura
  validada en el handshake.

**Entrada propuesta** (sólo la constante):

```yaml
- id: H-val-13
  seccion: 3
  enunciado: CRYPTONOTE_MAX_BLOCK_NUMBER es 500000000; el corpus lo documenta como cota de altura en CNS004 (unlock_time menor que la constante se interpreta como altura de bloque). La regla de rechazo de current_height mayor no está en el corpus.
  valor: 500000000
  evidencia: corpus/documentos/cryptonote-cns004-transactions.md — §3.4 «If this value is less than CRYPTONOTE_MAX_BLOCK_NUMBER (500000000), then it is interpreted as the block height…»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Fila que quedaría a decidir: plan-2:A-145 (parcial: la constante sí; la regla de cierre
por current_height inválido no es documental).

### S3-14. El tramo que el nodo soporta es el tramo RandomX de mainnet (no CryptoNight), con altura inicial al menos 1 978 433

**Veredicto: apoyada.**
- `corpus/documentos/monerodocs-technical-specs.md` (Proof of Work): «RandomX — v0 since
  block height 1978433 (forked on 2019-11-30)» (CryptoNight sólo hasta 1788000).
- `corpus/documentos/cuprate-monero-book.md` (Mainnet Hard-Forks): «| 12 | 1978433 | …».
- `corpus/documentos/monero-readme.md`: «| 1978433 | 2019-11-30 | v12 | … | New PoW based
  on RandomX …».

Mismo hecho que S5-01; la entrada propuesta en S5-01 (H-pow-07) lo cubre. Nota de fechas:
el libro da «Oct 18 2019 (1571419280)» para v12 mientras technical-specs y readme dan
2019-11-30; la altura coincide en los tres y la afirmación no depende de la fecha.

Sin entrada adicional (ver H-pow-07 en S5-01). Fila que quedaría a decidir: plan-3:A-125.

### S3-15. En el formato moderno, support_flags se envía con valor 0 u omitido

**Veredicto: contradicha.**
- `corpus/documentos/cuprate-monero-book.md` (Support Flags): «Support flags specify any
  protocol extensions the peer supports, currently only the first bit is used:
  `FLUFFY_BLOCKS = 1` - for if the peer supports receiving fluffy blocks.» — el campo
  existe y su bit 1 está en uso en el formato vigente.
- La clave H-hs-07 (verificado en documentacion+regtest) fija que monerod anuncia
  support_flags 1.

Ningún documento afirma que en el formato moderno el campo viaje con 0 o se omita; al
contrario, el libro documenta su uso activo. La afirmación de plan-3 (A-133, marcada
supuesto) es incorrecta según el corpus y la evidencia ya congelada.

Sin entrada nueva (H-hs-07 ya cubre el dato). Fila a calificar negativa: plan-3:A-133.

## Sección 4

### S4-15. Los pares anuncian bloques nuevos aproximadamente cada 120 s (con 2008 o 2001 por cada bloque nuevo)

**Veredicto: apoyada.**
- `corpus/documentos/cuprate-monero-book.md` (Target Seconds): «For hard-fork v1 the
  target seconds is 60, so one block a minute. For hard-fork 2 onwards block time is 120».
- `corpus/documentos/moneropedia-block.md`: «a new block being added to the @blockchain
  once every 2 minutes (see constant `DIFFICULTY_TARGET_V2` defined as 120 seconds), on
  average».
- `corpus/documentos/monerodocs-technical-specs.md` (Block time): «2 minutes (was 1 minute
  before hardfork v1)».
- El «2008 o 2001 por cada bloque nuevo» queda cubierto por H-cmd-09/H-cmd-14 (propuesta)
  y por el cap. «New Block» del libro (flujo fluffy vigente; el otro método deprecado).

Nota de solapamiento: la clave H-dif-01 ya fija «Tiempo objetivo entre bloques del
algoritmo de dificultad, 120 s» (verificado en regtest). El dato nuevo de este grupo es la
cadencia de anuncio en mainnet (~120 s por bloque); se propone entrada propia marcando el
vínculo, pero el tesista puede preferirla redundante con H-dif-01.

**Entrada propuesta:**

```yaml
- id: H-ka-15
  seccion: 4
  enunciado: En mainnet el tiempo objetivo entre bloques es de 120 s desde el hard fork 2, por lo que los pares anuncian bloques nuevos aproximadamente cada 120 s (con 2008 en el flujo fluffy vigente, o 2001 en el método alternativo deprecado).
  valor: "~120 s por bloque"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «For hard-fork 2 onwards block time is 120»; corpus/documentos/moneropedia-block.md — «once every 2 minutes (… `DIFFICULTY_TARGET_V2` defined as 120 seconds), on average»; corpus/documentos/monerodocs-technical-specs.md — «Block time: 2 minutes». Relacionado con H-dif-01 (objetivo 120 s, regtest)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-2:A-153, plan-4:A-159.

## Sección 5

### S5-01. RandomX empieza a regir en la altura 1 978 433; por debajo no aplica

**Veredicto: apoyada.** Mismas citas que S3-14: `monerodocs-technical-specs.md`
(«RandomX — v0 since block height 1978433», con CryptoNight listada sólo hasta 1788000),
`cuprate-monero-book.md` (tabla Mainnet Hard-Forks: «| 12 | 1978433 | …») y
`monero-readme.md` («1978433 | 2019-11-30 | v12 | … New PoW based on RandomX»).

**Entrada propuesta** (cubre también S3-14):

```yaml
- id: H-pow-07
  seccion: 5
  enunciado: En mainnet, RandomX es el algoritmo de prueba de trabajo desde la altura 1 978 433 (hard fork v12); antes de esa altura rige CryptoNight.
  valor: "RandomX desde 1 978 433 (HF v12)"
  evidencia: "corpus/documentos/monerodocs-technical-specs.md — «RandomX: v0 since block height 1978433»; corpus/documentos/cuprate-monero-book.md — Mainnet Hard-Forks «| 12 | 1978433 | …»; corpus/documentos/monero-readme.md — «1978433 | 2019-11-30 | v12 | … New PoW based on RandomX»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que quedaría a decidir: plan-1:A-149 y plan-3:A-125 (S3-14).

### S5-07. Los pares que no soportan fluffy anuncian los bloques nuevos con 2001 (NEW_BLOCK)

**Veredicto: apoyada (parcial).**
- `corpus/documentos/cuprate-monero-book.md` (cap. «New Block»): «This is used whenever a
  new block is to be sent to peers. Only the fluffy block flow is described here, as the
  other method is deprecated.» — existe un método alternativo al fluffy (el 2001) pero está
  deprecado.
- `corpus/documentos/monero-levin-protocol.md`: «(`2001` Notification) New Block».
- Parcial: ningún documento afirma expresamente que los pares *que no soportan fluffy*
  usan 2001; lo que sí afirma el corpus es que 2001 es el anuncio de bloque nuevo y que el
  flujo alternativo está deprecado frente al fluffy (que exige soporte: FLUFFY_BLOCKS = 1,
  tabla Support Flags del libro).

Sin entrada adicional: la fila queda decidida por H-cmd-14 (propuesta en S1-28) más la
matiza de deprecación. Fila: plan-2:A-187 (con la reserva de que «los pares que no
soportan fluffy usan 2001» es una inferencia razonable pero no literal del corpus).

---

## Notas para el tesista

1. Las 6 filas de grupos `no-en-documentacion` (S1-25, S1-36, S1-46, S1-47, S2-16, S3-06)
   quedan sin decidir por este lote: el corpus no las cubre; si se quieren cerrar hacen
   falta otras fuentes (fuente de monerod, capturas) o quedan fuera de la clave.
2. Las dos contradicciones (S3-10 borde inclusivo/exclusivo; S3-15 support_flags) tienen
   entrada o cubierta en la clave: plan-1:A-137 se calificaría con el valor correcto
   (< 250) y plan-3:A-133 negativa.
3. Las 4 entradas parciales (S1-28 hop, S3-08 «ni programado», S3-13 regla de
   current_height, S5-07 «pares que no soportan fluffy») quedan marcadas en cada sección;
   las filas afectadas (plan-3:A-052, plan-2:A-277, plan-2:A-145, plan-2:A-187) necesitan
   decisión explícita.
4. Discrepancia de fechas entre documentos de la tabla de hard forks (libro vs readme /
   technical-specs): alturas coincidentes, fechas no. Irrelevante para este lote, relevante
   para el grupo de la tabla de alturas (S7-01/S7-03, otro lote).