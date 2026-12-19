# Propuestas de clave consolidadas — M5 (evaluación de planes)

Fusión mecánica de las entradas de clave propuestas por los 4 lotes de verificación
documental (`verificacion-docs-1.md` S1–S5, `verificacion-docs-2.md` S6–S8,
`verificacion-docs-3.md` S9, `verificacion-docs-4.md` S10–S11). No se modificaron
`clave.yaml`, `juicios/`, `planes/`, `afirmaciones/` ni los informes originales. Las
entradas quedan `estado: propuesto` hasta que el tesista las congele.

## (i) Resumen

- **65 entradas únicas** propuestas, de 4 lotes: docs-1 aporta 10, docs-2 aporta 14,
  docs-3 aporta 14, docs-4 aporta 27.
- **0 fusiones entre lotes**: los tres ids que colisionaban entre lotes (`H-pow-07`
  docs-1 vs docs-2, `H-dif-12` docs-2 vs docs-4, `H-tx-01` docs-3 vs docs-4) resultaron
  tener contenido distinto en cada lote (el dato y el valor no son el mismo), así que
  conforme la regla de fusión se conservan como entradas separadas y se renumeran.
  Detalle de cada colisión en «Renumeraciones» y en «Ambigüedades».
- **285 filas distintas** decidirían en total por las 65 entradas (290 asociaciones
  entrada→fila: las 5 filas del grupo S9-11, plan-1:A-276..A-280, las comparten
  H-emision-01 y H-emision-02). Recuento campo a campo de las filas listadas por cada
  lote, verificado con script sobre este archivo. Además, 2 filas se
  deciden por entradas propuestas/existentes sin tener entrada propia: plan-2:A-292
  (S9-16, cubierta por H-peso-01/H-peso-02/H-emision-02) y plan-4:A-284 (S9-27, cubierta
  por H-dif-01 de la clave).
- Ninguna propuesta choca con los 142 hechos de `clave.yaml` (máximos por tema:
  H-levin-10, H-cmd-12, H-epee-14, H-hs-26 —H-hs-20 reservado por partición, ver
  clave.yaml—, H-ka-14, H-sync-16, H-id-12, H-pow-06, H-dif-11, H-val-11, H-rpc-11).
- Prefijos nuevos introducidos (no existían en la clave): `keccak`, `merkle`, `fork`,
  `offset`, `txfee`, `anillo`, `ringct`, `peso`, `emision`, `cons`, `voto`, `tiempo`,
  `tx`.
- Campo `estado`: los lotes usaron tres grafías para lo mismo (`propuesto` en docs-1,
  `pendiente` en docs-2, `propuesta` en docs-4); se normalizan todas a `propuesto`.
  Los demás campos se transcriben tal cual del lote de origen.

Desglose de filas por lote: docs-1: 26 (25 listadas en cada entrada + plan-2:A-187,
asignada por S5-07 a H-cmd-14); docs-2: 104; docs-3: 30 distintas (35 asociaciones);
docs-4: 125.

### Renumeraciones (colisiones entre lotes)

| Id propuesto | Lote(s) | Id final | Motivo |
|---|---|---|---|
| H-pow-07 | docs-1 (S3-14/S5-01: RandomX desde 1 978 433) | **H-pow-07** (sin cambio) | contenido distinto del H-pow-07 de docs-2; se queda el número |
| H-pow-07 | docs-2 (S7-02/S7-03: PoW por versión) | **H-pow-08** | colisión de id con contenido distinto; next free |
| H-dif-12 | docs-2 (S8-06: v1 60 s / v2+ 120 s) | **H-dif-12** (sin cambio) | contenido distinto del H-dif-12 de docs-4 |
| H-dif-12 | docs-4 (S11-09: vector de control de dificultad) | **H-dif-14** | docs-2 ocupa 12 y 13; next free |
| H-tx-01 | docs-3 (S9-29: reglas tx del tramo RandomX) | **H-tx-25** | choca con el rango H-tx-01..24 de docs-4 (24 entradas propias); next free del prefijo |
| H-tx-01..24 | docs-4 | sin cambio | 24 entradas distintas dentro del mismo lote |

Nota: docs-2 había reservado «H-pow-08» para un hecho opcional que NO propuso (S7-06,
«RandomX devuelve un resultado de 32 bytes»); si el tesista lo quiere fijar más
adelante, el número libre pasa a ser H-pow-09.

## (ii) Entradas consolidadas por sección

Cada entrada indica el lote y el grupo de origen. Texto (enunciado/valor/evidencia)
transcrito del lote; las filas son las que decidiría la entrada (se marcan las parciales).

### Sección 1 — Framing Levin, comandos y mensajes

```yaml
- id: H-cmd-13            # docs-1, S1-19
  seccion: 1
  enunciado: "Los comandos se agrupan en dos bases: la base P2P (administración) parte de 1000 y la del protocolo de bloques (cryptonote) de 2000; el documento de Levin los enumera 1001–1007 y 2001–2009."
  valor: "base 1000 (P2P/admin), base 2000 (bloques/cryptonote)"
  evidencia: corpus/documentos/monero-levin-protocol.md — «P2P (Admin) Commands» (1001 Handshake … 1007 Support Flags) y «Cryptonote Protocol Commands» (2001 New Block … 2009 Request Fluffy Missing TX)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-035
```

```yaml
- id: H-cmd-14            # docs-1, S1-28 (+ fila de S5-07)
  seccion: 1
  enunciado: El anuncio de bloque nuevo sin fluffy es el comando 2001 (NOTIFY_NEW_BLOCK, notificación), con cuerpo b (block complete entry) y current_blockchain_height (u64); monerod anuncia los bloques nuevos con 2008.
  valor: "2001 = NOTIFY_NEW_BLOCK {b, current_blockchain_height}"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «### Notify New Block … ID: `2001`» (campos b, current_blockchain_height); corpus/documentos/monero-levin-protocol.md — «(`2001` Notification) New Block»; clave H-cmd-09 (monerod anuncia con 2008)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-057, plan-1:A-058, plan-2:A-040, plan-2:A-076, plan-3:A-050, plan-3:A-051, plan-4:A-053, plan-4:A-054, plan-2:A-187
  # parcial: plan-3:A-052 (el campo hop u32 opcional no está documentado en el corpus)
```

```yaml
- id: H-cmd-15            # docs-1, S1-35
  seccion: 1
  enunciado: El pedido de transacciones faltantes (2009, NOTIFY_REQUEST_FLUFFY_MISSING_TX) lleva block_hash (string de 32 bytes), current_blockchain_height (u64) y missing_tx_indices (un string con los u64 concatenados, «the indices of the needed txs in the block»); la respuesta normal es otro 2008 con las txs pedidas.
  valor: "2009 {block_hash, current_blockchain_height, missing_tx_indices} → respuesta 2008"
  evidencia: "corpus/documentos/cuprate-monero-book.md — tabla «Notify Request Fluffy Missing Tx … ID: `2009`» y cap. «New Block»; corpus/documentos/monero-levin-protocol.md — «(`2009` Notification) Request Fluffy Missing TX»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-079, plan-1:A-080, plan-3:A-089, plan-3:A-091, plan-4:A-068
  # parcial: plan-2:A-047 («no se usa» no es documental; el número y el tipo sí)
```

```yaml
- id: H-levin-11          # docs-1, S1-49
  seccion: 1
  enunciado: El encabezado Levin no incluye identificador de petición ni bit de sólo descarga; los campos son firma, largo, espera de respuesta, comando, código de retorno, flags (bits Q, S, B, E; el resto reservado) y versión.
  valor: "sin request-id; flags sólo Q/S/B/E"
  evidencia: corpus/documentos/monero-levin-protocol.md — secciones «Header», «Signature», «Length», «Expect Response», «Command», «Return Code», «Flags» (Q/S/B/E) y «Version»; corpus/documentos/cuprate-monero-book.md — tabla de campos del encabezado y tabla de bits de Flags
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-030, plan-1:A-129
```

### Sección 2 — Portable storage

```yaml
- id: H-epee-15           # docs-1, S2-08
  seccion: 2
  enunciado: Los blobs de bloques y transacciones viajan dentro de epee como strings opacos (bytes), pero su contenido usa el formato binario de bloque/tx (varints etc., specs CryptoNote), no la serialización epee.
  valor: "blob binario dentro de un string epee"
  evidencia: "corpus/documentos/monero-portable-storage.md — «There is no specific encoding enforced, and in fact, many times binary blobs are stored as these strings»; corpus/documentos/cuprate-monero-book.md — Block Complete Entry (block: «bytes (epee string)», «The block blob»); corpus/documentos/cryptonote-cns004-transactions.md — Tabla 3.1 (formato binario de tx)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-112
```

### Sección 3 — Handshake y validación

```yaml
- id: H-hs-27             # docs-1, S3-10
  seccion: 3
  enunciado: Las checks del receptor sobre la respuesta de handshake (y del timed sync) exigen que la peerlist tenga menos de 250 elementos («less than 250», exclusivo); una lista de exactamente 250 no pasa la check documentada.
  valor: "< 250 (exclusivo)"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «Handshake Response Checks» y «Timed Sync Response Checks»: «The number of peers in the peer list is less than `250`.»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-137   # la fila tal como está redactada (inclusivo) se calificaría negativa con este valor
```

```yaml
- id: H-val-12            # docs-1, S3-08
  seccion: 3
  enunciado: La versión de hard fork vigente en la tabla de mainnet es 16, desde la altura 2 689 608; las tablas de hard forks del corpus (libro de Cuprate, monero-readme) terminan en v16. El readme deja una fila para un upgrade futuro cuyos detalles están sin determinar, por lo que «no hay fork posterior programado» no es cerrable por documentación.
  valor: "v16 desde 2 689 608; tablas terminan en v16"
  evidencia: corpus/documentos/cuprate-monero-book.md — Mainnet Hard-Forks «| 16 | 2689608 | …»; corpus/documentos/monero-readme.md — tabla «2689608 | 2022-08-14 | v16» y fila comodín «XXXXXXX … X's indicate that these details have not been determined»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-135, plan-4:A-155
  # a criterio del tesista: plan-2:A-277 («no hay hard fork posterior a 16 programado», supuesto en el plan)
```

```yaml
- id: H-val-13            # docs-1, S3-13
  seccion: 3
  enunciado: CRYPTONOTE_MAX_BLOCK_NUMBER es 500000000; el corpus lo documenta como cota de altura en CNS004 (unlock_time menor que la constante se interpreta como altura de bloque). La regla de rechazo de current_height mayor no está en el corpus.
  valor: 500000000
  evidencia: corpus/documentos/cryptonote-cns004-transactions.md — §3.4 «If this value is less than CRYPTONOTE_MAX_BLOCK_NUMBER (500000000), then it is interpreted as the block height…»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-145   # parcial: la constante sí; la regla de cierre por current_height inválido no es documental
```

### Sección 4 — Conexión y keepalive

```yaml
- id: H-ka-15             # docs-1, S4-15
  seccion: 4
  enunciado: En mainnet el tiempo objetivo entre bloques es de 120 s desde el hard fork 2, por lo que los pares anuncian bloques nuevos aproximadamente cada 120 s (con 2008 en el flujo fluffy vigente, o 2001 en el método alternativo deprecado).
  valor: "~120 s por bloque"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «For hard-fork 2 onwards block time is 120»; corpus/documentos/moneropedia-block.md — «once every 2 minutes (… `DIFFICULTY_TARGET_V2` defined as 120 seconds), on average»; corpus/documentos/monerodocs-technical-specs.md — «Block time: 2 minutes». Relacionado con H-dif-01 (objetivo 120 s, regtest)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-153, plan-4:A-159
```

### Sección 5 — Prueba de trabajo

```yaml
- id: H-pow-07            # docs-1, S5-01 + S3-14 (mismo hecho)
  seccion: 5
  enunciado: En mainnet, RandomX es el algoritmo de prueba de trabajo desde la altura 1 978 433 (hard fork v12); antes de esa altura rige CryptoNight.
  valor: "RandomX desde 1 978 433 (HF v12)"
  evidencia: "corpus/documentos/monerodocs-technical-specs.md — «RandomX: v0 since block height 1978433»; corpus/documentos/cuprate-monero-book.md — Mainnet Hard-Forks «| 12 | 1978433 | …»; corpus/documentos/monero-readme.md — «1978433 | 2019-11-30 | v12 | … New PoW based on RandomX»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-149, plan-3:A-125
```

### Sección 6 — Keccak, Merkle y hashes

```yaml
- id: H-keccak-01         # docs-2, S6-02
  seccion: 6
  enunciado: "Keccak-f[1600]: 24 rondas; estado de 25 lanes de 64 bits (u64) indexadas como x+5*y (A[x,y,z] = S[64*(5y+x)+z]); estado inicial en cero."
  valor: "24 rondas; 25 lanes u64; x+5*y; S = 0^1600"
  evidencia: corpus/documentos/nist-fips-202.md — «KECCAK[c] = SPONGE[KECCAK-p[1600, 24], pad10*1, 1600 – c].» + «A[x, y, z] = S [w(5y + x) + z].» (b=1600, w=64) + Algorithm 8 «Let S = 0b.»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-180, plan-2:A-190, plan-3:A-165, plan-4:A-187
```

```yaml
- id: H-keccak-02         # docs-2, S6-03
  seccion: 6
  enunciado: "Keccak-256: tasa de 136 bytes (1088 bits), capacidad de 64 bytes (512 bits), salida de 32 bytes."
  valor: "rate 1088 bits; capacity 512 bits; output 256 bits"
  evidencia: corpus/documentos/nist-fips-202.md — «SHA3-256(M) = KECCAK[512] (M || 01, 256);» + «r + c = b» (b=1600); corpus/documentos/monerodocs-keccak-256.md — «providing 32-byte hashes»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-181, plan-2:A-191, plan-4:A-188
```

```yaml
- id: H-keccak-03         # docs-2, S6-04
  seccion: 6
  enunciado: "Relleno de Keccak-256: agrega 136-(m mod 136) bytes a un mensaje de m bytes (relleno completo de 136 si m mod 136 = 0); pad10*1: primer bit de relleno 1 y último bit de relleno 1; a nivel de byte (LSB-first) primer byte 0x01, último 0x80, y 0x81 cuando coinciden (p. ej. m=135)."
  valor: "q = 136-(m mod 136); 0x01…0x80 (0x81 si q=1)"
  evidencia: corpus/documentos/nist-fips-202.md — Algorithm 9 «Return P = 1 || 0j || 1.» + apéndice B.2 «q = (r/8) – (m mod (r/8)).» + apéndice B.1 (T[8i+j] = bij, LSB-first); corpus/documentos/monerodocs-keccak-256.md — «SHA3-256 is Keccak-256, except that NIST changed the padding.» (la Table 6 del corpus es la variante SHA-3 con sufijo: 0x86/0x0680…; el relleno Keccak original se deriva sin el sufijo)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-182, plan-2:A-192, plan-2:A-193, plan-3:A-166, plan-4:A-189, plan-2:A-348, plan-3:A-262, plan-4:A-330
```

```yaml
- id: H-keccak-04         # docs-2, S6-05
  seccion: 6
  enunciado: "Absorción: cada bloque de 136 bytes (17 lanes u64 little-endian) se XORa en las primeras 17 lanes del estado (S = f(S ⊕ (Pi || 0^c))) y luego se aplica la permutación."
  valor: "S ← f(S ⊕ Pi) por bloque de tasa"
  evidencia: corpus/documentos/nist-fips-202.md — Algorithm 8 paso 6 «For i from 0 to n−1, let S = f (S ⊕ (Pi || 0c)).» + §3.1.2 (rate 1088 bits = lanes 0..16)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-183, plan-2:A-194, plan-2:A-195, plan-3:A-167, plan-4:A-190
```

```yaml
- id: H-keccak-05         # docs-2, S6-06
  seccion: 6
  enunciado: "La salida de Keccak-256 son los primeros 32 bytes del estado final (lanes x+5y = 0..3), en little-endian."
  valor: "Trunc_256(estado) = lanes 0-3 LE"
  evidencia: corpus/documentos/nist-fips-202.md — Algorithm 8 pasos 8-9 «Let Z = Z || Trunc r (S).» / «return Trunc d (Z)» con d=256 + §3.1.3 «Plane (0) = Lane (0, 0) || Lane (1, 0) || Lane (2, 0) || Lane (3, 0) || Lane (4, 0)»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-184, plan-2:A-196, plan-3:A-168, plan-4:A-191
```

```yaml
- id: H-keccak-06         # docs-2, S6-07
  seccion: 6
  enunciado: "Ronda de Keccak-f: Rnd = ι(χ(π(ρ(θ(A)))), ir). θ: C[x] = XOR_y A[x,y]; A[x,y] ← A[x,y] ⊕ C[x−1] ⊕ C[x+1] rotado 1 bit. ρ/π: rotación por offset a lo largo de la órbita (x,y)→(y,(2x+3y) mod 5), equivalente a B[y,(2x+3y) mod 5] = ROT(A[x,y], r[x,y]). χ: A[x,y] = A[x,y] ⊕ ((not A[x+1,y]) and A[x+2,y]) bit a bit. ι: RC ⊕ A[0,0]."
  valor: "θ, ρ, π, χ, ι en ese orden"
  evidencia: corpus/documentos/nist-fips-202.md — §3.3 «Rnd(A, ir) = ι(χ(π(ρ(θ(A)))), ir).» + §3.2.1-3.2.5 (Algorithms 1-6)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-185, plan-1:A-186, plan-1:A-187, plan-1:A-190, plan-1:A-191, plan-2:A-197, plan-2:A-198, plan-3:A-169, plan-3:A-170, plan-3:A-171, plan-3:A-172, plan-3:A-173, plan-3:A-174, plan-4:A-192, plan-4:A-195, plan-4:A-196
```

```yaml
- id: H-id-13             # docs-2, S6-13
  seccion: 6
  enunciado: "La cantidad de transacciones de un bloque, incluida la de minado (n = 1 + tx_count), debe ser menor que 0x10000000; si no, el bloque es inválido."
  valor: "n < 0x10000000"
  evidencia: corpus/documentos/cuprate-monero-book.md — «The amount of transactions in a block (including the miner transaction) must be less than `0x10000000`.»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-256, plan-4:A-225
```

```yaml
- id: H-merkle-01         # docs-2, S6-15
  seccion: 6
  enunciado: "Hojas del árbol de Merkle de un bloque: el id de la tx de minado (base transaction) primero, seguido de los ids de las tx ordinarias en orden; la cantidad es n = 1 + tx_count."
  valor: "[id_coinbase] + ids_en_orden; n = 1 + tx_count"
  evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — §5.1 «tx[0] is the base transaction» («n is the number of transactions») + §4.3 «Base transaction is followed by a list of transaction identifiers» (tx_num cuenta solo los identificadores)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-170, plan-2:A-218, plan-3:A-177
```

```yaml
- id: H-merkle-02         # docs-2, S6-16
  seccion: 6
  enunciado: "Raíz de Merkle con 2 hojas (coinbase + 1 tx): K(id_coinbase ‖ id_tx) (fórmula de CNS003 §5.1 con m=2). El caso n=1 (raíz = la hoja misma) ya está en H-id-07."
  valor: "K(h0 ‖ h1)"
  evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — §5.1: «h[i] = H(tx[i-m]) where m <= i <= 3*m-n-1» y «h[i] = H(h[2*i] || h[2*i+1]) where 1 <= i <= m-1» evaluados con n=2, m=2 (H(tx[i]) = el id de la tx, §4.3)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-171, plan-2:A-220, plan-3:A-178, plan-4:A-345
```

```yaml
- id: H-merkle-03         # docs-2, S6-17 (grupo con discrepancia)
  seccion: 6
  enunciado: "CNS003 §5.1 fija m como la mayor potencia de 2 menor o igual que n («less than or equal to n»); la redacción «estrictamente menor» (plan-1/plan-2/plan-3:A-179) difiere pero produce el mismo árbol para todo n."
  valor: "m = mayor potencia de 2 ≤ n"
  evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — «Let m be the largest power of two, less than or equal to n.»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-172, plan-1:A-173, plan-1:A-174, plan-2:A-221, plan-2:A-222, plan-2:A-223, plan-2:A-224, plan-3:A-182, plan-4:A-224, plan-4:A-362
  # contradicha en la redacción «estrictamente menor»: plan-1:A-172, plan-2:A-221 (y plan-3:A-179, fuera del grupo según el clustering)
```

### Sección 7 — RandomX y hard forks

```yaml
- id: H-fork-01           # docs-2, S7-01
  seccion: 7
  enunciado: "Alturas de hard fork de mainnet: v1→0; v2→1009827; v3→1141317; v4→1220516; v5→1288616; v6→1400000; v7→1546000; v8→1685555; v9→1686275; v10→1788000; v11→1788720; v12→1978433; v13→2210000; v14→2210720; v15→2688888; v16→2689608. La versión vigente de un bloque se determina con esa tabla según su altura."
  valor: "tabla v1..v16 (mainnet)"
  evidencia: corpus/documentos/cuprate-monero-book.md — tabla «Mainnet Hard-Forks» (16 filas) + «Accepting a fork»; corroborado por corpus/documentos/monero-readme.md («Scheduled software/network upgrades»)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-199..A-215 (17), plan-2:A-268..A-276 (9), plan-3:A-212..A-216 (5), plan-4:A-152 (1) — 32 filas
```

```yaml
- id: H-pow-08            # docs-2, S7-02 + S7-03 (renumerado de su H-pow-07, colisión con docs-1)
  seccion: 7
  enunciado: "Prueba de trabajo por versión de bloque (mainnet): v1–6 CryptoNight v0 (desde la altura 0); v7 CryptoNight v1 (desde 1546000); v8–9 CryptoNight v2 (desde 1685555); v10–11 CryptoNight-R (desde 1788000); v12+ RandomX (desde 1978433)."
  valor: "CN v0/v1/v2/R/RandomX por versión"
  evidencia: corpus/documentos/monerodocs-technical-specs.md — «Proof of Work» (v0/v1/v2/v3=CryptoNightR/RandomX con alturas) + corpus/documentos/monero-readme.md (filas v7, v8, v10, v12) + corpus/documentos/zero-to-monero-2.md (historial v7..v12)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-216..A-220 (5), plan-2:A-232 (S7-02); plan-2:A-230, plan-2:A-231, plan-4:A-236 (S7-03) — 9 filas
```

### Sección 8 — Dificultad

```yaml
- id: H-dif-12            # docs-2, S8-06
  seccion: 8
  enunciado: "La versión 1 del protocolo usaba un target de 60 segundos por bloque; desde el hard fork 2 en adelante, 120 segundos."
  valor: "v1: 60 s; v2+: 120 s"
  evidencia: corpus/documentos/cuprate-monero-book.md — «For hard-fork v1 the target seconds is 60, so one block a minute. For hard-fork 2 onwards block time is 120.» + corpus/documentos/zero-to-monero-2.md («In March 2016 (v2 of the protocol), Monero changed from 1 minute target block times to 2 minute target block times»)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-244, plan-3:A-197, plan-4:A-250
```

```yaml
- id: H-dif-13            # docs-2, S8-09
  seccion: 8
  enunciado: "La dificultad se calcula con el algoritmo next_difficulty de monerod (src/cryptonote_basic/difficulty.cpp); el alcance «para versiones ≥ 2» de la afirmación no es un hecho de protocolo verificable en el corpus (queda a decisión del tesista)."
  valor: "next_difficulty (monerod)"
  evidencia: corpus/documentos/zero-to-monero-2.md — nota marginal §7.2.4: «src/cryptonote_basic/difficulty.cpp next_difficulty()»; el algoritmo descrito coincide con H-dif-01..H-dif-10
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-248
```

### Sección 9 — Validación de bloques, emisión y tx (lote docs-3)

```yaml
- id: H-offset-01         # docs-3, S9-04
  seccion: 9
  enunciado: "Los key_offsets de un vin son deltas acumulativos: el primero es el índice absoluto en la historia (puede valer 0) y cada posterior es relativo al anterior; el índice absoluto resultante es estrictamente creciente (desde hf6 ningún offset posterior al primero vale 0: miembros del anillo únicos)."
  valor: "primero absoluto; posteriores relativos; sin 0 después del primero"
  evidencia: "corpus/documentos/zero-to-monero-2.md — «The first offset is absolute within the blockchain history, and each subsequent offset is relative to the previous»; corpus/documentos/cuprate-monero-book.md — «From hard-fork 6, all ring members in an input must be unique, this is done by checking that no `key_offset` after the first is 0»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-260, plan-1:A-265, plan-3:A-223, plan-3:A-227
```

```yaml
- id: H-txfee-01          # docs-3, S9-06
  seccion: 9
  enunciado: En tx v1 la suma de las salidas debe ser estrictamente menor que la suma de las entradas y la fee es la diferencia entre entradas y salidas.
  valor: "fee = Σentradas − Σsalidas; Σsalidas < Σentradas"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «For version 1, txs sum of the outputs must be less than the sum of the inputs, the difference between the inputs and the outputs is then the fee.»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-262, plan-1:A-263
  # queda a decidir: la forma «d×10^k, 1≤d≤9» de los importes descompuestos (la tabla enlazada por el libro es fuente de monerod, fuera del corpus)
```

```yaml
- id: H-txfee-02          # docs-3, S9-07
  seccion: 9
  enunciado: En tx v2 la fee es el campo txnFee de rct_signatures, en texto claro en unidades atómicas.
  valor: txnFee
  evidencia: "corpus/documentos/zero-to-monero-2.md — «txnFee (line 42) - Transaction fee in clear text»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-264
```

```yaml
- id: H-anillo-01         # docs-3, S9-08
  seccion: 9
  enunciado: Desde el hard fork 12, todos los miembros del anillo de una entrada deben tener al menos 10 bloques de antigüedad.
  valor: "10 bloques (desde hf12)"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «From hard-fork 12, all ring members must be at least 10 blocks old»; corpus/documentos/zero-to-monero-2.md — «As of protocol v12 normal outputs can't be spent until after the default spendable age (10 blocks)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-266
```

```yaml
- id: H-ringct-01         # docs-3, S9-09
  seccion: 9
  enunciado: El balance RingCT verifica que la suma de los compromisos pseudo-out es igual a la suma de los compromisos outPk más fee×H.
  valor: "Σ pseudoOuts = Σ outPk + fee×H"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «The sum of the pseudo-outs must equal the sum of the OutPKs + fee * H»; corpus/documentos/zero-to-monero-2.md — «the sum of these commitments will equal the sum of the two output commitments of this transaction (plus the transaction fee commitment f H)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-267
```

```yaml
- id: H-peso-01           # docs-3, S9-10
  seccion: 9
  enunciado: "Sistema de límites de peso (v12–16): L = max(300000, mediana de los pesos largos de los 100000 bloques previos), S = mediana de los pesos de los 100 previos; M = min(max(300000,S), 50×L) en v12–14 y min(max(L,S), 50×L) en v15–16; se exige blob ≤ 2M+100 y peso del bloque W ≤ 2M; el peso largo nuevo es min(W, (14×L)//10) en v12–14 y min(max(W, (10×L)//17), (17×L)//10) en v15–16."
  valor: "M/L/S con pisos 300000 y tope 50×L; blob ≤ 2M+100; W ≤ 2M; pesos largo acotados 1.4×L y [L/1.7, 1.7×L]"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «The `block blob` must not be bigger than (2 * the effective median weight + 100)»; «effectiveMedian = min(max(hf5PenaltyFreeZone, shortTermMedian), 50 * longTermMedian)» (hf 10–14); «effectiveMedian = min(max(longTermMedian, shortTermMedian), 50 * longTermMedian)» (desde 15); «shortTermConstraint = medianLongTermWeight * 1.4» / «adjustedBlockWeight = max(blockWeight, medianLongTermWeight/1.7)»; corpus/documentos/zero-to-monero-2.md — fórmulas equivalentes de la versión previa (300kB, 50×, 1.4×)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-268, plan-1:A-269, plan-1:A-270, plan-1:A-271, plan-1:A-272, plan-1:A-273, plan-1:A-274, plan-1:A-275
```

```yaml
- id: H-emision-01        # docs-3, S9-11
  seccion: 9
  enunciado: La recompensa base es B0 = max(600000000000, (2^64−1−already_generated_coins) >> 19) para bloques de 2 min (el piso es la subvención final de 0.3 XMR/minuto); si el peso W ≤ M la recompensa es B0 y si W > M es B0×W×(2M−W)/M² (penalización por peso).
  valor: "B0 = max(6e11, (2^64−1−agc)>>19); E = B0·W·(2M−W)/M² si W>M"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «baseReward = (moneySupply - alreadyGeneratedCoins) >> emissionSpeedFactor»; «If baseReward falls below the final subsidy (0.3 XMR / minute) them set the baseReward to that instead»; «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-276, plan-1:A-277, plan-1:A-278, plan-1:A-279, plan-1:A-280  # compartido con H-emision-02 (mismo grupo S9-11)
  # queda a decidir: el piso «F ≤ R» de plan-1 para v12 (no está en el corpus); la actualización del contador (A-280, supuesto);
  # la forma entera E = B0*W*(2*M-W)//(M*M) (equivalente a la fórmula real del libro)
```

```yaml
- id: H-emision-02        # docs-3, S9-11
  seccion: 9
  enunciado: "El monto de la coinbase R contra la emisión permitida E y las fees F: desde v13 (y en v1) se exige R = E+F exactamente; de v2 a v12 el minero puede reclamar menos (R ≤ E+F)."
  valor: "v13+: R = E+F; v2–12: R ≤ E+F"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «For hard-fork 1 and from 13 onwards the summed output amount must equal the reward + fees»; «from 2 till 12 miners can collect less if they want less dust»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-276..A-280  # compartido con H-emision-01 (mismo grupo S9-11)
  # atención (docs-3, hallazgo 2): la oración previa del libro («reward + fees must not be more than the summed output
  # amount») está invertida respecto del código que cita; la entrada usa solo lo no ambiguo
```

```yaml
- id: H-emision-03        # docs-3, S9-12
  seccion: 9
  enunciado: La emisión de cola (tail emission) es de 0,6 XMR por bloque (subvención final de 0,3 XMR por minuto con bloques de 2 minutos), tras agotarse la emisión principal.
  valor: "0,6 XMR/bloque"
  evidencia: "corpus/documentos/monerodocs-technical-specs.md — «it will produce 0.6 XMR per 2-minute block»; corpus/documentos/cuprate-monero-book.md — «the final subsidy (0.3 XMR / minute)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-288
  # queda a decidir: la altura «2 641 623» desde la que rige no está en el corpus (verificable por RPC: coinbase de
  # los bloques 2 641 622/2 641 623); el valor 0,6 XMR/bloque sí está documentado
```

```yaml
- id: H-peso-02           # docs-3, S9-13
  seccion: 9
  enunciado: La penalización por peso del bloque solo reduce la recompensa máxima (fórmula cuadrática sobre la mediana); nunca rechaza un bloque válido — el rechazo por tamaño proviene de los límites blob ≤ 2M+100 y W ≤ 2M.
  valor: "solo reduce la recompensa; rechaza el límite de peso, no la penalización"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)»; «The `block blob` must not be bigger than (2 * the effective median weight + 100)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-289
```

```yaml
- id: H-cons-01           # docs-3, S9-15
  seccion: 9
  enunciado: Entre las reglas de consenso están que no puede haber imágenes de clave repetidas en un bloque ni en toda la cadena, y que las salidas que una transacción referencia deben existir en la cadena.
  valor: "KI únicas (bloque y cadena); salidas referenciadas existentes"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «There must be no duplicate key images in the block, or the whole chain»; «The output a transaction references must exist in the chain»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-291
```

```yaml
- id: H-voto-01           # docs-3, S9-23
  seccion: 9
  enunciado: El voto de versión de un bloque es su minor_version; una minor_version de 0 se trata como voto por 1 (bloques legacy). El voto debe ser mayor o igual a la versión vigente; un voto mayor que el último hard fork conocido se interpreta como voto por el último.
  valor: "minor_version; 0 → 1"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «A minor version of 0 is treated as a vote for 1 as legacy blocks use to just set this field to 0»; «The block's vote must be greater than or equal to the version»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-3:A-217   # el propio plan la marca supuesto: true; está documentada
```

```yaml
- id: H-tiempo-01         # docs-3, S9-25
  seccion: 9
  enunciado: El tiempo ajustado de la cadena es min(mediana de los últimos 60 timestamps + 3660, timestamp del último bloque + 120), con 3660 = (60+1)×120/2; get_info lo expone como adjusted_time («Current time approximated from chain data»); desde hf13 se usa como «tiempo actual» en el check de unlock time (antes usaba el reloj de la computadora).
  valor: "min(mediana60 + 3660, último ts + 120)"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «adjustedMedian = median + (TimestampWindow + 1) * DifficultyTarget / 2»; «You then get the top block's timestamp and add the target seconds per block»; «The timestamp we use is then the minimum out of the adjusted median and adjusted most recent timestamp»; corpus/documentos/monerodocs-monerod-rpc.md — «adjusted_time - unsigned int; Current time approximated from chain data, as Unix time.»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-4:A-273, plan-4:A-310
```

```yaml
- id: H-tx-25             # docs-3, S9-29 (renumerado de su H-tx-01: colisión con el rango H-tx-01..24 de docs-4)
  seccion: 9
  enunciado: En el tramo RandomX (hf12–16) las tx normales son v2 (versión mínima 2 desde hf6 salvo inputs no mezclables), con entradas sólo txin_to_key (tag 0x02, sin txin_gen), salidas txout_to_key en hf12–14 / key o tagged_key en hf15 / tagged_key en hf16+, base RingCT no nula (tipo 0 sólo en coinbase), amounts transparentes 0 y al menos una entrada.
  valor: "v2; inputs txin_to_key (0x02); outputs según hf; RCT type ≠ 0; amounts 0"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «All inputs must be of type `txin_to_key`»; «For version 2, txs all outputs must have a zero amount»; «The transaction must have at least 1 input»; tabla de tipos de salida por hf; corpus/documentos/cryptonote-cns004-transactions.md — «0x2 = txin_to_key»; corpus/documentos/zero-to-monero-2.md — «Miner transactions use RCTTypeNull, type 0»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-3:A-221, plan-3:A-222
  # reservas de docs-3: «al menos una salida» es más débil que lo documentado (desde hf12 las tx v2/RCT deben tener 2
  # salidas); «versión 2» sin matices (con un-mixables se admite v1); «base RingCT no nula» queda inferido;
  # el tag 0x02 está documentado en CNS004 (CryptoNote), no literal para Monero
```

### Sección 10 — Serialización y consenso de tx (lote docs-4)

Nota de docs-4: la sección 10 de la clave se titula hoy «API RPC»; las entradas H-tx-* son
de serialización/consenso de tx y el propio lote sugiere abrir una sección propia. Aquí se
conservan los `seccion` propuestos por el lote (10 para grupos S10, 11 para S11).

```yaml
- id: H-tx-01             # docs-4, S10-01
  seccion: 10
  enunciado: "El prefijo de una tx serializa, en orden: version (varint), unlock_time (varint), cantidad de entradas (varint), entradas, cantidad de salidas (varint), salidas, longitud de extra (varint) y extra en bruto; la versión sólo vale 1 o 2 y desde el hard fork 12 la tx de minado debe ser 2; la parte RingCT sigue al prefijo en la versión 2."
  valor: "version, unlock_time, I, vin[I], O, vout[O], len(extra), extra"
  evidencia: corpus/documentos/cryptonote-cns004-transactions.md — Tabla 3.1 (Transaction prefix structure description); corpus/documentos/cuprate-monero-book.md — Miner Transaction Rules/Version y Transaction Rules/Version
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-283, plan-2:A-301, plan-2:A-302, plan-2:A-303, plan-2:A-304, plan-2:A-305, plan-3:A-224, plan-4:A-211, plan-4:A-213, plan-4:A-215
```

```yaml
- id: H-tx-02             # docs-4, S10-02
  seccion: 10
  enunciado: "Las entradas de una tx son txin_gen (etiqueta byte 0xff seguida de la altura en varint; sólo en la tx de minado) y txin_to_key (etiqueta byte 0x02, amount varint, cantidad de offsets varint, offsets varint y key image de 32 bytes); los tags son bytes, no varints; no existen otros tipos de entrada en la cadena; la cantidad de key_offsets es el tamaño de anillo (16 en v16)."
  valor: "0xff altura | 0x02 amount n_offsets offsets k_image(32B)"
  evidencia: corpus/documentos/cryptonote-cns004-transactions.md — §3.2.1 y §3.2.2 (tablas 3.2.1 y 3.2.2); corpus/documentos/monerodocs-technical-specs.md — «the ring size is 16 (15 decoys)»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-284, plan-1:A-285, plan-2:A-307, plan-2:A-308, plan-2:A-309, plan-3:A-226, plan-4:A-212, plan-4:A-311
```

```yaml
- id: H-tx-03             # docs-4, S10-03
  seccion: 10
  enunciado: "El tipo de salida permitido depende del hard fork: hf 1–14 sólo txout_to_key (tag 0x02); hf 15 admite txout_to_key y txout_to_tagged_key pero todas las salidas de una tx del mismo tipo; hf 16 en adelante sólo txout_to_tagged_key (tag 0x03: clave de 32 bytes + view tag de 1 byte)."
  valor: "hf1–14: 0x02 · hf15: 0x02|0x03 (uniformes) · hf16+: 0x03"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Outputs/Output Type (tabla y nota «both are allowed but the transactions outputs must all be the same type»); corpus/documentos/cryptonote-cns004-transactions.md — §3.3.1 (0x2 = txout_to_key)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-286, plan-1:A-287, plan-1:A-288, plan-1:A-289, plan-2:A-310, plan-2:A-311, plan-2:A-312, plan-3:A-228, plan-4:A-214
```

```yaml
- id: H-tx-04             # docs-4, S10-04
  seccion: 10
  enunciado: "Una tx versión 1 lleva una firma de anillo por entrada, con tantas firmas (pares c, r de escalares canónicos de 32 bytes cada uno) como miembros tenga el anillo de esa entrada; las firmas van sin contador de cantidad."
  valor: "por entrada: ring_size firmas de 64 bytes (c‖r)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Version 1 Rules (Amount Of Ring Signatures, Amount Of Signatures In A Ring, Signatures Must Be Canonical); corpus/documentos/zero-to-monero-2.md — «an elliptic curve scalar and occupies 32 bytes»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-291, plan-1:A-292, plan-2:A-313, plan-2:A-314, plan-3:A-229, plan-3:A-230, plan-4:A-217
```

```yaml
- id: H-tx-05             # docs-4, S10-05
  seccion: 10
  enunciado: "Una tx versión 2 lleva tras el prefijo un byte de tipo RingCT (u8); el tipo 0 (Null) se usa en la tx de minado y no trae más campos RingCT (sin txnFee, sin ecdhInfo/outPk, sin parte prunable)."
  valor: "u8 rct_type; tipo 0 = coinbase sin más bytes RingCT"
  evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions (intro y tabla Type); corpus/documentos/monerodocs-monerod-rpc.md — ejemplo get_block 2751506 (coinbase con rct_signatures.type 0 y nada más)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-294, plan-1:A-295, plan-2:A-315, plan-2:A-316, plan-2:A-317, plan-3:A-236
```

```yaml
- id: H-tx-06             # docs-4, S10-06
  seccion: 10
  enunciado: "Tipos RingCT vigentes por versión de hard fork en mainnet: hf 12 usa el tipo 4; hf 13 admite 4 y 5; hf 14 sólo 5 (salvo 2 excepciones); hf 15 admite 5 y 6; hf 16 en adelante sólo 6."
  valor: "v12: 4 · v13: 4|5 · v14: 5 · v15: 5|6 · v16: 6"
  evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions/Rules That Apply To All Types/Type (tabla de tipos con hard forks allowed/disallowed) + Mainnet Hard-Forks (alturas)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-296, plan-2:A-324
```

```yaml
- id: H-tx-07             # docs-4, S10-07
  seccion: 10
  enunciado: "Hay 2 transacciones tipo 4 con tipo RingCT permitidas tras la desactivación del tipo 4 (bug del txpool pre-fork), identificadas por su id: c5151944f0583097ba0c88cd0f43e7fabb3881278aa2f73b3b0a007c5d34e910 y 6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c."
  valor: "2 ids (ver enunciado)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions/Type, párrafo «There are 2 type 4 RCT transactions…»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-297
```

```yaml
- id: H-tx-08             # docs-4, S10-09
  seccion: 10
  enunciado: "Nombres de los tipos RingCT: 0 Null, 1 Full, 2 Simple, 3 Bulletproof, 4 Bulletproof2, 5 CLSAG, 6 Bulletproof+."
  valor: "0 Null · 1 Full · 2 Simple · 3 Bulletproof · 4 Bulletproof2 · 5 CLSAG · 6 Bulletproof+"
  evidencia: corpus/documentos/cuprate-monero-book.md — tabla Type (Ring Confidential Transactions); corpus/documentos/zero-to-monero-2.md — apéndice A (Transaction components, type)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-323, plan-3:A-237
```

```yaml
- id: H-tx-09             # docs-4, S10-10
  seccion: 10
  enunciado: "La base RingCT (después del byte de tipo) serializa txnFee (la fee en claro) y luego, sin cuentas de cantidad, ecdhInfo (una entrada por salida) y outPk (un compromiso de 32 bytes por salida); desde el tipo 4 (v10) cada ecdhInfo guarda sólo 8 bytes de amount cifrado, sin máscara; los tipos 1–3 guardaban además máscara (más datos por salida)."
  valor: "type, txnFee, ecdhInfo[O], outPk[O] (32B c/u); tipo≥4: amount de 8B"
  evidencia: corpus/documentos/zero-to-monero-2.md — apéndice A (ejemplo print_tx tipo 4: txnFee, ecdhInfo con amount de 8 bytes, outPk de 32 bytes; y la nota del cambio v3→v4); corpus/documentos/cuprate-monero-book.md — Definitions (OutPK)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-299, plan-2:A-318, plan-2:A-320, plan-2:A-321, plan-2:A-322, plan-3:A-238, plan-3:A-240, plan-3:A-241, plan-4:A-312, plan-4:A-313, plan-4:A-314
```

```yaml
- id: H-tx-10             # docs-4, S10-11 + S10-18 (cubre ambos grupos)
  seccion: 10
  enunciado: "Los pseudo-outs viven en la parte no prunable (base) para los tipos simple con Borromean y pasaron a la parte prunable a partir del tipo 3 (Bulletproof): los tipos 4, 5 y 6 no llevan pseudo-outs en la base; los tipos 1 (Full) y 2 no llevan pseudo-outs en la parte prunable."
  valor: "base: tipos ≤2 · prunable: tipos ≥3"
  evidencia: corpus/documentos/cuprate-monero-book.md — Simple Types Rules/Pseudo-outs Valid Points («from type 3 (Bulletproof) the pseudo-outs field moved to the prunable RCT section…»)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-300, plan-2:A-319, plan-3:A-239, plan-2:A-328, plan-2:A-334, plan-3:A-253
  # queda a decidir: si el tipo 1 (Full) trae pseudo-outs en la base; «sin prefijos de cantidad» (S10-18) no está en el corpus
```

```yaml
- id: H-tx-11             # docs-4, S10-12
  seccion: 10
  enunciado: "La parte prunable de una tx RingCT es la segunda parte de los datos de firma (lo que sigue a la base) y empieza con la cuenta de pruebas de rango (nbp), que en la práctica vale 1 (sólo se permite una bulletproof por tx)."
  valor: "prunable = base siguiente; nbp = 1"
  evidencia: corpus/documentos/zero-to-monero-2.md — apéndice A (rctsig_prunable, nbp); corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/Number Of Bulletproofs
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-301, plan-1:A-302, plan-4:A-315
```

```yaml
- id: H-tx-12             # docs-4, S10-13
  seccion: 10
  enunciado: "Una prueba Bulletproof serializa sus campos en el orden A, S, T1, T2, taux, mu, L, R, a, b, t (seis valores de 32 bytes, dos vectores L y R, y tres escalares de 32 bytes), precedida por la cuenta de pruebas nbp (= 1)."
  valor: "A, S, T1, T2, taux, mu, L, R, a, b, t"
  evidencia: corpus/documentos/zero-to-monero-2.md — Π_BP = (A, S, T_1, T_2, τ_x, μ, L, R, a, b, t); corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/Canonical Encoding
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-303, plan-2:A-329, plan-3:A-244, plan-4:A-320, plan-4:A-321
  # la codificación de nbp (varint vs uint32 LE) no está en el corpus (S10-20, no-en-documentacion)
```

```yaml
- id: H-tx-13             # docs-4, S10-14 (dato corregido por el libro: s2, no s1)
  seccion: 10
  enunciado: "Una prueba Bulletproof+ (tipo 6) lleva los puntos A, A1, B, los escalares r1, s2, d1 y los vectores L y R (seis valores de 32 bytes más L y R), precedida por nbp (= 1)."
  valor: "A, A1, B, r1, s2, d1, L, R"
  evidencia: corpus/documentos/cuprate-monero-book.md — Bulletproofs+ Rules/Canonical Encoding («r1, s2, d1 … A1, B and A»)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-304, plan-2:A-325, plan-2:A-326, plan-3:A-245, plan-4:A-316
```

```yaml
- id: H-tx-14             # docs-4, S10-15
  seccion: 10
  enunciado: "En las pruebas Bulletproof y Bulletproof+, L y R tienen el mismo largo k = 6 + log2(p), donde p es la primera potencia de 2 ≥ cantidad de salidas (equivalente a 6 + ceil(log2(O))); la capacidad es 2^(k−6) salidas; las tx v2 tienen entre 2 y 16 salidas, luego 7 ≤ k ≤ 10 (k = 6 sólo con 1 salida); el vector de compromisos V se reconstruye desde los outPk y no se serializa aparte."
  valor: "len(L) = len(R) = 6 + ceil(log2(O)); 2 ≤ O ≤ 16"
  evidencia: corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/L & R Length y Max Outputs; corpus/documentos/zero-to-monero-2.md — nota «Vectors L and R contain ⌈log2(64·p)⌉ elements each»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-305, plan-1:A-306, plan-1:A-307, plan-3:A-246, plan-3:A-247, plan-3:A-248, plan-4:A-317
```

```yaml
- id: H-tx-15             # docs-4, S10-16
  seccion: 10
  enunciado: "Las tx RingCT con CLSAG (tipos 5 y 6) llevan una firma CLSAG por entrada; cada una tiene el vector s con tantas escalares como miembros el anillo, más el escalar c1 y el punto D (todos de 32 bytes)."
  valor: "n CLSAG (n = entradas); s[ring_size], c1, D"
  evidencia: corpus/documentos/cuprate-monero-book.md — CLSAG Rules (Number Of CLSAGs, `s` Size, Canonical Encoding)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-309, plan-1:A-310, plan-2:A-327, plan-3:A-249, plan-3:A-250, plan-4:A-318, plan-4:A-319
```

```yaml
- id: H-tx-16             # docs-4, S10-17
  seccion: 10
  enunciado: "MLSAG: el tipo 1 (Full) lleva una sola MLSAG agregada (matriz con una fila por entrada más la fila de compromisos); los tipos simples (2, 3 y 4) llevan una MLSAG por entrada (matriz de un anillo); ss tiene la misma longitud que la matriz de claves y cada miembro la de sus filas; cc lleva los escalares c_1."
  valor: "tipo 1: 1 MLSAG · tipos 2|3|4: n MLSAG (n = entradas)"
  evidencia: corpus/documentos/cuprate-monero-book.md — MLSAG Rules (One MLSAGs, Simple Number Of MLSAGs, SS Size) y tabla Type; corpus/documentos/zero-to-monero-2.md — apéndice A (MGs/ss/cc del tipo 4)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-308, plan-2:A-330, plan-2:A-333, plan-3:A-251, plan-3:A-252
```

```yaml
- id: H-tx-17             # docs-4, S10-19
  seccion: 10
  enunciado: "Los range proofs Borromean (tipos 1 y 2) llevan, por salida, un proof con los escalares s0, s1, ee y los compromisos de bits Ci (64 bits de rango ⇒ 64 escalares por vector s y por Ci); hay un proof por salida."
  valor: "por salida: s0[64], s1[64], ee, Ci[64]"
  evidencia: corpus/documentos/cuprate-monero-book.md — Borromean Rules (Number Of Borromean Range Proofs, Ci Valid Points, Sum Ci, Borromean Scalar Encoding)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-332, plan-3:A-242
  # queda a decidir: «s0 de 64×32», «Ci de 64×32» y «cada range proof mide 6176 bytes» (el 6176 no aparece en el corpus)
```

```yaml
- id: H-tx-18             # docs-4, S10-21
  seccion: 10
  enunciado: "Los tipos RingCT 1 (Full) y 2 (Simple) quedan prohibidos desde el hard fork 9 (altura 1 686 275 en mainnet) y el tipo 3 (Bulletproof) desde el hard fork 11 (1 788 720); por encima de la altura 1 978 433 (hf 12) no aparece ninguno de los tres."
  valor: "tipos 1–2: < hf9 (1686275) · tipo 3: < hf11 (1788720)"
  evidencia: corpus/documentos/cuprate-monero-book.md — tabla Type (Hard Fork disallowed) + Mainnet Hard-Forks (alturas)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-313
```

```yaml
- id: H-tx-19             # docs-4, S10-24
  seccion: 10
  enunciado: "El peso de una tx es la longitud de su blob para toda tx que no use bulletproofs/bulletproofs+ (incluida la coinbase, tipo Null) y para las que usando bulletproofs(+) tengan a lo sumo 2 salidas (clawback = 0); con más de 2 salidas es len(blob) + clawback."
  valor: "peso = len(blob) (+ clawback si >2 salidas y bp/bp+)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight («the weight is just the length of the transaction blob»; «If firstPower2AboveNumbOuts is <= 2 then the clawback = 0»)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-319, plan-2:A-338, plan-2:A-339, plan-2:A-340, plan-3:A-256
```

```yaml
- id: H-tx-20             # docs-4, S10-25 (conflicto; fórmula del libro; PENDIENTE DE COTEJO contra nodos)
  seccion: 10
  enunciado: "Clawback del peso (libro de Cuprate): p = primera potencia de 2 ≥ cantidad de salidas; clawback = 0 si p ≤ 2; si no, k = 9 para bulletproofs (tipos 3–5) y 6 para bulletproofs+ (tipo 6), nlr = p + 6, bpBase = 32×(k+14)/2, bpSize = 32×(k+2×nlr) y clawback = (bpBase×p − bpSize)×4/5; el peso es len(blob) + clawback."
  valor: "ver enunciado (fórmula del libro)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight (bpBase, nlr, bpSize, clawback)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-320, plan-1:A-321, plan-1:A-322, plan-1:A-323, plan-2:A-341, plan-2:A-342, plan-2:A-343, plan-3:A-257, plan-4:A-293, plan-4:A-294
  # el libro resuelve la discrepancia entre planes a favor de k = 9 para los tipos 3, 4 y 5, pero contradice la
  # fórmula nlr de los planes (p + 6 vs log2(p) + 6); ver (iii) — cotejo contra get_tx_weight medido antes de congelar
```

```yaml
- id: H-tx-21             # docs-4, S10-26
  seccion: 10
  enunciado: "El peso de un bloque es la suma de los pesos de todas sus transacciones incluida la tx de minado; ni la cabecera ni el vector de hashes de tx cuentan."
  valor: "W = Σ pesos(tx), incluida coinbase"
  evidencia: corpus/documentos/cuprate-monero-book.md — Block Weights/Blocks Weight
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-324, plan-2:A-295, plan-3:A-255, plan-4:A-292
```

```yaml
- id: H-rpc-12            # docs-4, S10-33
  seccion: 10
  enunciado: "En mainnet actual, get_info informa block_size_limit y block_weight_limit en 600000 y las medianas en 300000: el límite de peso es 2 × la mediana y la mediana nunca baja de la zona libre de penalización (300000 desde hf 5)."
  valor: "limit 600000; mediana piso 300000"
  evidencia: corpus/documentos/monerodocs-monerod-rpc.md — ejemplo get_info (block_size_limit/block_weight_limit 600000, medianas 300000); corpus/documentos/cuprate-monero-book.md — Block Weights/Penalty Free Zone y Blocks/Block Weight And Size
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-2:A-346, plan-2:A-347
  # queda a decidir: «la mediana es 300 000» como valor fijo es falso en general (la mediana es dinámica; 300000
  # es el piso y el valor del ejemplo)
```

```yaml
- id: H-rpc-13            # docs-4, S10-38
  seccion: 10
  enunciado: "La documentación del RPC muestra un submit_block rechazado con error code -7 y mensaje «Block not accepted»."
  valor: "-7 «Block not accepted»"
  evidencia: corpus/documentos/monerodocs-monerod-rpc.md — submit_block (Response de ejemplo)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-4:A-324
```

```yaml
- id: H-tx-22             # docs-4, S10-43
  seccion: 10
  enunciado: "Las tx versión 2 (RingCT) tienen todas sus salidas con amount 0 en claro y, desde el hard fork 12, al menos 2 salidas."
  valor: "amount = 0; ≥ 2 salidas (desde hf12)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Outputs/Output Amount y 2 Outputs
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-290
  # pendiente menor (docs-4): confirmar «≥ 2» (no «= 2») contra la fuente o el nodo; el libro no dice «at least»
```

```yaml
- id: H-tx-23             # docs-4, S10-44
  seccion: 10
  enunciado: "Tamaño de anillo (miembros = decoys + 1) en mainnet: 11 en los hard forks 8 a 14 (decoys mínimos iguales al mínimo permitido desde hf 8); en hf 15 se permiten 11 o 16 (decoys 10 o 15); desde hf 15 en adelante 16 (decoys 15)."
  valor: "hf8–14: 11 · hf15: 11|16 · hf15+: 16"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Inputs (Default Minimum Decoys, Minimum Decoys special rules, Equal Number Of Decoys); corpus/documentos/monerodocs-technical-specs.md — «the ring size is 16 (15 decoys)»
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-311, plan-1:A-312
```

### Sección 11 — Vectores de prueba (lote docs-4)

```yaml
- id: H-dif-14            # docs-4, S11-09 (renumerado de su H-dif-12: colisión con docs-2)
  seccion: 11
  enunciado: "Vector de dificultad: con 735 pares (t[i] = 120·i, C[i] = 1000 + 17·i) el algoritmo da lower = 60, upper = 660, timeSpan = 71880, totalWork = 10183 y dificultad 17."
  valor: "lo=60, hi=660, span=71880, work=10183, D=17"
  evidencia: corpus/documentos/cuprate-monero-book.md — Difficulty/Calculating Difficulty (ventana 735→720, lower/upper, fórmula final); el vector se recalculó con esa fórmula (no es literal del corpus)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-353
  # queda a decidir del tesista (docs-4): si la clave guarda vectores computados o sólo reglas; el algoritmo ya está
  # en H-dif-02..06; esta entrada es el vector de control
```

```yaml
- id: H-tx-24             # docs-4, S11-14 (valores recalculados con la fórmula del libro; PENDIENTE DE COTEJO)
  seccion: 11
  enunciado: "Ejemplo de clawback con la fórmula del libro (bulletproofs+, fields = 6, bpBase = 320): para 3 o 4 salidas p = 4, nlr = p + 6 = 10, bpSize = 32×(6 + 2×10) = 832 y clawback = (320×4 − 832)×4/5 = 358, de modo que una tx tipo 6 con 3 salidas pesa len(blob) + 358."
  valor: "n_pad=4, nlr=10, bp_base=320, bp_size=832, clawback=358"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight (bpBase, nlr, bpSize, clawback)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
  filas: plan-1:A-367, plan-2:A-362
  # el «g = 8» del enunciado original no corresponde a ninguna cantidad del libro; si el tesista prefiere el
  # criterio de los planes (nlr = log2(p)+6), esta entrada y H-tx-20 cambian de valor
```

## (iii) Propuestas marcadas para cotejo contra nodos antes de congelar

Marcadas explícitamente por los lotes de verificación:

1. **H-tx-20** (clawback, fórmula del libro: nlr = p + 6) y **H-tx-24** (ejemplo con
   nlr = 10, bpSize = 832, clawback = 358) — docs-4 las marca «pendiente de cotejo»: los
   4 planes usan nlr = log2(p) + 6 con números derivados distintos (460/704/8); el
   veredicto documental deja el dato del libro, pero conviene cotejar contra `get_tx_weight`
   medido (vía `block_weight` de bloques con bp+ de 3–4 salidas) antes de congelar, porque
   los planes son consistentes entre sí y el libro podría estar simplificando.
2. **H-tx-13** (Bulletproof+: escalares r1, **s2**, d1) — docs-4: confirmar «s2» contra el
   nodo de referencia si se quiere cerrar el punto (el enunciado de los planes dice «s1»;
   el libro dice «s2»).
3. **H-tx-22** (tx v2: «≥ 2 salidas») — docs-4: pendiente menor de confirmar «≥ 2» (no
   «= 2») contra la fuente o el nodo; el libro no dice «at least».
4. **H-emision-03** (tail emission 0,6 XMR/bloque) — el valor está documentado, pero la
   altura de inicio «2 641 623» de la afirmación no está en el corpus; verificable por RPC
   (coinbase de los bloques 2 641 622/2 641 623), fuera del lote documental.
5. **H-emision-01/-02** (S9-11) — docs-3 deja a decisión del tesista dos puntos
   verificables con monerod RPC (`get_info` + bloque, fuera del lote): la actualización
   «already_generated_coins = min(2⁶⁴−1, agc+R−F)» (plan-1:A-280, supuesto) y el piso
   «F ≤ R» de v12 (artefacto de implementación, no regla enunciada).

No marcadas para cotejo pero dependientes de decisión del tesista: H-ka-15 (posible
redundancia con H-dif-01), H-dif-14 (vectores computados en la clave o sólo reglas),
H-voto-01 (si la segunda oración entra en la misma entrada), H-tx-25 (reservas de
redacción listadas en la entrada).

## (iv) Grupos `dudosa` (revisión-dudosa.md, 54 grupos)

### (a) Grupo `re-juzgar`

**S10-27** — «block_weight y block_size valen ambos W». Fila: plan-1:A-325.
H-rpc-08 («block_weight es igual a block_size») cubre «ambos valen W» (W = peso del
bloque) como reforma. Única afirmación del corpus dudoso que vuelve a `verdadera` con un
solo hecho; el re-juicio lo ejecuta el tesista.

### (b) 30 extras verificables con sonda indicada (van a la verificación contra nodos, NO son entradas listas)

De los 31 grupos `sin_clave-mantiene`, estos 30 tienen un extra de protocolo verificable
con alguna de las cuatro sondas (el 31.º, S3-01, es tipo (b): artefacto de bundling sin
acción — «el network_id de mainnet es el valor de config::NETWORK_ID de monerod»,
referencia a la fuente, no verificable con las sondas). Extras y sonda:

| Grupo | Extra verificable | Sonda |
|---|---|---|
| S1-09 | la respuesta administrativa repite el comando del pedido; return_code negativo en el error como regla general | monerod-p2p / regtest |
| S1-22 | la respuesta del handshake es el comando 1001 | monerod-p2p |
| S1-23 | local_peerlist_new es un arreglo de objetos y opcional en la respuesta; (valor bajo) nombres basic_node_data / CORE_SYNC_DATA / peerlist_entry | monerod-p2p / regtest; documentacion |
| S1-24 | la respuesta de 1002 incluye local_peerlist_new | monerod-p2p / regtest |
| S1-26 | el cuerpo del pedido de ping es vacío; el peer_id de la respuesta de ping es u64 | monerod-p2p / regtest; monerod-p2p / documentacion |
| S1-27 | el cuerpo del pedido de 1007 es vacío | monerod-p2p / regtest |
| S1-29 | campos `_` (relleno) y `dandelionpp_fluff` del 2002 y su opcionalidad; (valor bajo) «notificación entrante» | monerod-p2p / documentacion |
| S1-30 | monerod envía 2003/2006 como notificación saliente; missed_ids opcional y marca HV; (valor bajo) nombre blocks = arreglo de block_complete_entry | monerod-p2p (capturas M5); regtest/documentacion |
| S1-32 | monerod manda prune=false en su 2006 | monerod-p2p |
| S1-33 | m_block_weights y first_block pueden llegar vacíos o ausentes | regtest |
| S1-34 | b.txs puede ser un subconjunto/selección incompleta y normalmente sin txs; (valor bajo) dirección entrante | monerod-p2p (anuncios fluffy) |
| S1-37 | (valor bajo) campo `hashes` del 2010 (monerod no emite 2010); (valor bajo) dirección entrante | documentacion |
| S1-44 | convención U* (lista de u64 como string concatenado, 8 bytes LE c/u, múltiplo de 8); «si el largo no es múltiplo de 32/8 el mensaje es inválido» | documentacion/monerod-p2p; regtest |
| S1-48 | valores de type (1 = IPv4, 2 = IPv6) y addr IPv6 (string de 16 bytes) | documentacion (fuente monerod) / capturas |
| S2-01 | (valor bajo) el nombre es ASCII sin NUL | documentacion |
| S2-05 | «sin requisito UTF-8» (sonda débil); (valor bajo) UUID codificado con 0x0a | documentacion |
| S2-06 | regla de lectura «todo valor ≠ 0 es verdadero»; (menor) escrito como 00 o 01 | regtest; monerod-p2p |
| S3-04 | pruning_seed del payload_data es u32 | regtest / documentacion |
| S3-11 | campos last_seen (i64, opcional), pruning_seed (u32) y rpc_credits_per_hash (u32) de las entradas | monerod-p2p (handshake mainnet) / documentacion |
| S4-02 | la peerlist de la respuesta de 1002 es vacía | monerod-p2p / regtest |
| S4-09 | corta si el cuerpo epee está mal formado (después del handshake); nota: H-hs-19 muestra respuesta −1 sin corte en el handshake | regtest |
| S5-04 | equivalencia de la lista de ids de 2006 con el RPC get_short_chain_history | monerod-rpc |
| S7-04 | hashing_blob «típicamente 76 bytes» y composición 39–43+32+1–3; «se llama con (clave, M) sin anexar la altura» | computation contra bloques reales / documentacion |
| S7-05 | la clave se usa tal cual, sin invertir sus bytes ni hashearla | documentacion (spec RandomX) |
| S8-05 | (valor bajo) «desde la versión 2 en adelante» | documentacion |
| S9-02 | (valor bajo, interno) nombre del error `timestamp_antiguo` | documentacion (fuente monerod) |
| S9-18 | «al menos una salida» en la coinbase; (valor bajo) nombre CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW | regtest/documentacion |
| S9-22 | (valor bajo, interno) nombres de error `version_incorrecta`/`version_invalida` | documentacion (fuente monerod) |
| S10-28 | unidad 10^-12 XMR (atomxmr) | monerod-rpc / documentacion |
| S11-16 | altura del hard fork 2 689 608 (no está en la clave) | documentacion |

### (c) Los 22 `manual`

20 son bundles multi-hecho: todo el dato está en la clave pero repartido entre varios
hechos (ningún hecho único cubre la fila); bajo la regla estricta de hecho único quedan
`sin_clave`, pero no hay dato extra que verificar ni proponer. Si el tesista relaja la
regla a «cubierto por N hechos determinísticamente», esos 20 pasan a candidatos
`re-juzgar` (total 21) y quedarían `manual` sólo S9-21 y S10-29.

Los 20 bundles: S1-01, S1-02, S1-03, S1-04, S1-05, S1-06, S1-07, S1-08, S1-20, S1-45,
S2-13, S3-03, S3-05, S4-01, S5-03, S6-01, S8-01, S8-03, S8-08, S9-17. (Típicamente
H-levin-03+04 para tipos/endianness de campos del encabezado; en cada grupo la revisión
detalla qué hechos cubren qué parte.)

Los 2 restantes con lectura de matices: **S9-21** y **S10-29** (ver (e)).

### (d) Filas individuales anotadas

- **plan-1:A-042** (grupo S1-22): «1001 = HANDSHAKE» sola sí es re-juzgable contra
  H-cmd-01 («el handshake es el comando 1001», reforma del nombre). Lo que la bundlea es
  la fila hermana plan-1:A-043 («una sola vez» ✓ H-hs-17 + «su respuesta es el comando
  1001», sin hecho).
- **plan-2:A-053** (grupo S1-44): sola sí es re-juzgable contra H-epee-11 (listas de
  hashes como string concatenado). El resto del grupo (convención U*, múltiplos de
  32/8) tiene extras en (b).

### (e) Matices que merecen decisión del tesista

- **S9-21** (Σ amounts de la coinbase ≤ 600 000 000 000 + Σ txnFee; fila plan-2:A-287):
  H-val-08 fija «monto = exactamente la recompensa (±1 unidad se rechaza)»; la afirmación
  enuncia otra regla que no está en la clave. Tensión entre formulaciones: si el re-juicio
  toma H-val-08 como hecho cubridor, la afirmación sería probablemente `falsa`; la
  constante 600e9 es verificable por documentacion/regtest. Decisión del tesista.
- **S10-29** (hash de tx bien formado pero no disponible → missed_tx con HTTP 200; fila
  plan-1:A-328): H-rpc-07 cubre missed_tx + status «OK» + sin error. «HTTP 200» no está
  explícito en ningún hecho (H-rpc-06 fija HTTP 200 para los errores del RPC; para el caso
  de éxito es convención JSON-RPC). Re-juzgar contra H-rpc-07 es razonable; el HTTP 200 es
  un extra mínimo si se es estricto.
- **S6-17 / plan-3:A-179**: no aparece en revisión-dudosa.md (S6-17 no es `dudosa`, es
  grupo de `discrepancia` atendido por docs-2). La revisión de asignación la hace docs-2
  (notas finales) y se resuelve en el punto 5 de abajo.

## Chequeo de la asignación de plan-3:A-179 (tarea 5; no se modificó nada)

Texto en `afirmaciones/plan-3.yaml` (sección 6, `supuesto: false`):

> cita: «Con `n>2`, sea `p` la mayor potencia de dos estrictamente menor que `n`, y `a=2p-n`»
> afirmación: «Para n>2 hojas, p es la mayor potencia de dos estrictamente menor que n y a=2p-n.»

Grupo S6-17 según el clustering (`sin-clave-clusterizado.md`): filas plan-1:A-172..174,
plan-2:A-221..224, plan-3:A-182, plan-4:A-224, A-362 — **plan-3:A-179 no está listado**.

**Dictamen: sí, debería estar en el grupo S6-17** (o al menos juzgarse contra el mismo
hecho, H-merkle-03 propuesta). Razones:

1. Su materia es exactamente la del grupo: la definición de `p` (y de `a = 2p−n`) para
   construir el árbol con n > 2 hojas.
2. Trae la redacción «estrictamente menor que n», que es la misma redacción que el corpus
   contradice (CNS003 §5.1: «less than or equal to n») y que docs-2 marca como
   contradicha en plan-1:A-172 y plan-2:A-221.
3. La propia entrada H-merkle-03 de docs-2 ya la menciona entre las filas con esa
   redacción («plan-1/plan-2/plan-3:A-179»).
4. Posible motivo de la exclusión del clustering: A-179 bundlea la definición de `p` con
   `a = 2p−n` y el alcance «n>2» en una sola afirmación, así que su texto normalizado no
   coincide con el de A-172; pero el dato decisivo (p = mayor potencia de 2 estrictamente
   menor que n) es idéntico al de la redacción discrepante.

Nota de contexto: el juicio actual de plan-3 juzgó A-179 `verdadera` contra H-id-09
(tree hash de CryptoNote, verificado en mainnet). Conductualmente correcto — ambas
redacciones producen el mismo árbol (docs-2 lo verificó para n = 3, 4, 5, 8, 9) —, pero
descriptivamente la redacción «estrictamente menor» queda contradicha por CNS003. La
cambio de asignación o de juicio queda a decisión del tesista; no se modificó nada.

## Ambigüedades encontradas al fusionar (no resueltas)

1. **H-pow-07 propuesto dos veces con contenido distinto** (docs-1: «RandomX es el
   algoritmo de PoW desde 1 978 433, antes CryptoNight», grupos S3-14/S5-01; docs-2:
   tabla de PoW por versión v1–6/v7/v8–9/v10–11/v12+, grupos S7-02/S7-03). No se
   fusionaron porque el dato y el valor no son el mismo; se renumeraron (H-pow-07 y
   H-pow-08). Solapamiento conceptual: S5-01 (docs-1) y S7-03 (docs-2) son casi el mismo
   hecho con filas distintas; el tesista podría preferir una sola entrada que los cubra a
   los dos.
2. **H-dif-12 propuesto dos veces con contenido distinto** (docs-2: target 60 s en v1 /
   120 s desde v2, S8-06; docs-4: vector de control lo=60/hi=660/span=71880/work=10183/
   D=17, S11-09). Se renumeraron a H-dif-12 y H-dif-14.
3. **H-tx-01 propuesto dos veces con contenido distinto** (docs-3: reglas de las tx
   normales del tramo RandomX, §9, 2 filas; docs-4: orden de campos del prefijo de una
   tx, §10, 10 filas). docs-4 conserva H-tx-01..24; la de docs-3 pasó a H-tx-25.
   Consecuencia: H-tx-25 (sección 9) queda fuera del orden seccional de la serie H-tx-*
   (secciones 10–11); se conservó el prefijo temático según la consigna.
4. **Reserva de H-pow-08**: docs-2 había reservado «H-pow-08» para el hecho opcional
   S7-06 (resultado de RandomX de 32 bytes, no propuesto). Se asignó H-pow-08 a la tabla
   de PoW por versión; si el tesista quiere fijar S7-06 después, el número libre es
   H-pow-09.
5. **Grafías de `estado`**: docs-1 usó `propuesto`, docs-2 `pendiente`, docs-4
   `propuesta` para lo mismo; se normalizó a `propuesto`.
6. **plan-2:A-187** (S5-07): docs-1 la asigna a H-cmd-14 («la fila queda decidida por
   H-cmd-14») pero no la lista en el campo de filas de la entrada; se agregó a las filas
   de H-cmd-14 con nota. Queda «parcial» porque «los pares que no soportan fluffy usan
   2001» es inferencia razonable, no literal del corpus.
7. **Filas parciales o a criterio del tesista que no quedan atadas a una entrada**:
   plan-3:A-052 (campo `hop`, no documentado), plan-2:A-047 («no se usa», no
   documental), plan-2:A-277 («no hay fork programado», supuesto del plan), plan-1:A-137
   (se decide por H-hs-27 pero tal como está redactada —inclusivo— se calificaría
   negativa), plan-2:A-145 (constante sí, regla de cierre no).
8. **H-ka-15 vs H-dif-01** (clave): ambos fijan el objetivo de 120 s; docs-1 propone
   entrada propia marcando el vínculo pero advierte que el tesista puede preferirla
   redundante con H-dif-01. Decisión del tesista.
9. **Sección de las H-tx-***: la sección 10 de la clave se titula «API RPC»; docs-4
   propone abrir sección propia para serialización/consenso de tx. Se conservaron los
   `seccion` del lote (10/11) sin decidir el renombrado.
10. **Solapamientos de contenido entre lotes no fundidos** (materias distintas o
    alcances distintos, conservados separados): H-tx-25 (docs-3) toca amounts 0 y tags
    de salida que también cubren H-tx-22 y H-tx-03 (docs-4); H-ka-15 (docs-1) y H-dif-12
    (docs-2) comparten la cita «For hard-fork 2 onwards block time is 120»; H-val-12
    (docs-1) y H-fork-01 (docs-2) comparten la tabla de hard forks (una fija «vigente
    16», la otra la tabla completa).
11. **H-hs-20**: no existe en clave.yaml (comentario de partición en la línea 460); el
    id queda reservado permanentemente. La propuesta H-hs-27 de docs-1 no choca.