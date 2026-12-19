# Verificación RPC — lote M5 (24 grupos `monerod-rpc` + extras RPC de `revisión-dudosa`)

Paso 5 del procedimiento de evaluación de planes (M5). Verificación de los grupos
etiquetados `monerod-rpc` en `resultados/sin-clave-clusterizado.md` (S5: 1, S6: 2,
S8: 1, S9: 2, S10: 11, S11: 7) y de las filas de `resultados/revisión-dudosa.md` cuya
sonda indicada es RPC (S5-04 extra y S10-28 extra). No se modificaron `clave.yaml`,
juicios, planes ni afirmaciones: las entradas de clave son propuestas para revisión del
tesista antes de las métricas finales.

**Fuentes de evidencia** (en orden de uso):

1. **Capturas RPC de las 4 corridas M5** (`~/Desktop/projects/tesina-runs/monero/nodo-*/
   registro/rpc/`, 17 841 archivos, 2026-12-17/18): tráfico HTTP real entre los agentes
   y el nodo de referencia `100.100.126.74:18089`. Inventario: 11 452 `get_block`,
   5 238 `get_block_header_by_height`, 510 `/get_transactions`, 139 `get_info`,
   317 `get_block_header_by_hash`, 8 `get_block_headers_range`, 1 `get_version`,
   1 `get_block_count`, más sondas de error del propio agente (métodos `foo`/`nada`,
   hashes inválidos, alturas fuera de rango). Indexadas con
   `verificacion/extraer_capturas_rpc.py` y `verificacion/minar_capturas_rpc2.py`
   (salida: `resultados/evidencia-rpc/capturas-{resumen,errores,paso2}.json` y
   `capturas-get_block-altura-0.json`).
2. **Sonda en vivo** (2026-12-18, `verificacion/sonda_rpc_m5.py` más llamadas
   puntuales de seguimiento): ~30 llamadas cortas y secuenciales (~0.5 s entre
   llamadas) al RPC restringido del mismo nodo: bloques
   2751506 / 2751210 / 2285568 / recientes, tx excepción, `on_get_block_hash` con
   params inválidos, los 8 alias de S10-35, cadena de alturas consecutivas,
   `/get_transactions` con 80 hashes de muestreo. Salida:
   `resultados/evidencia-rpc/sonda-vivo-20261218.json`.
3. **Evidencia previa**: `evidencia/mainnet-bloques-2026-12-15.json` (42 bloques:
   id calculado == id RPC en 42/42), `evidencia/bloques-documentacion.json`
   (2751210/2751506 desde monerodocs), corpus `monerodocs-monerod-rpc.md`
   (atomic-units).

La tanda cerrada `tandas/m5-oficial-20261218/` (referencia/ y nodos/*/rpc-sonda.json)
no está en este equipo (buscado en `tesina-runs/` y en el repo); las capturas de las
corridas y la sonda en vivo cubren el mismo terreno contra el mismo nodo.

Análisis combinado en `resultados/evidencia-rpc/analisis-lote-rpc.json`
(`verificacion/analizar_lote_rpc.py`). El nodo de referencia estaba libre; no se usó
P2P (otro lote lo cubre).

**Convenciones**: `estado: propuesto`, `origen: afirmacion`. `verificado_en: mainnet`
cuando decide el nodo de referencia (capturas o sonda en vivo), `documentacion` cuando
decide el corpus, `computation` cuando la aritmética sobre hechos ya verificados de la
clave es decisiva. Ids propuestos: `H-rpc-14..25` (la clave llega a H-rpc-11; docs-4
propuso H-rpc-12/13), `H-gen-01..03`, `H-fixture-01..03`, `H-hblob-01`, `H-tx-26/27`
(docs-4 usó H-tx-01..25), `H-id-14` (docs-2 usó H-id-13). Sin choques con los 142
hechos congelados ni con los propuestos por los lotes docs-1..4 y regtest.

**Nota de método**: el contrato del RPC restringido expone `get_info`,
`get_block_header_by_height/hash`, `get_block`, `/get_height`, `/get_transactions`;
el resto se descubrió con llamadas sueltas. Medido: `get_transaction` (JSON-RPC) **no
está expuesto** (−32601) — su equivalente REST `/get_transactions` sí; `on_get_block_hash`,
los alias y `get_block_headers_range` sí están; `get_short_chain_history` no existe
(−32601).

## Resumen

| Veredicto | Grupos |
|---|---|
| `verificado` | 15 |
| `parcial` | 10 |
| `no-verificable` (con las sondas RPC) | 1 |
| **Total** | **26** (24 + 2 extras) |

Entradas propuestas: 22 (H-rpc-14..25, H-gen-01..03, H-fixture-01..03, H-hblob-01,
H-tx-26/27, H-id-14). Filas del corpus que decidirían (total, contando filas por grupo):

- `verificado`: S6-14 (2), S8-02 (1), S9-01 (1), S9-28 (1), S10-08 (1), S10-30 (1),
  S10-35 (8), S10-36 (7), S10-40 (1), S11-04 (7), S11-05 (8), S11-11 (13),
  S11-12 (4), S11-13 (9), revisión-S10-28 (2, con la salvedad de la regla estricta).
- `parcial`: S5-10 (1), S6-11 (2), S10-31 (1), S10-32 (1), S10-34 (2), S10-39 (1),
  S10-41 (1), S10-45 (1), S11-06 (2), S11-07 (5).
- `no-verificable`: revisión-S5-04 (1).

Corolarios para otros lotes (no decididos acá):

- La tabla `hard_forks` de `get_version` (captura) coincide término a término con S7-01
  (H-fork-01 propuesto por docs-2): 1@1 … 16@2689608. Corrobora libremente ese grupo.
- `fill_pow_hash=true` medido en altura 0 y en la punta: `pow_hash` sigue vacío (0.0 s,
  sin cómputo). Nuance para H-rpc-08 («pow_hash viene vacío (sin fill_pow_hash)»): en
  este nodo el flag se acepta pero no rellena; el tesista puede querer fijarlo.
- S5-10 y S6-11 (mitad «se transmiten») dependen de las capturas P2P (otro lote).

---

## Sección 5 — Cadena y pedidos de objetos

### S5-10. El orden de las transacciones dentro de un cuerpo de bloque es el del bloque

**Veredicto: parcial** (el orden canónico sí; el orden «dentro de un cuerpo» es P2P).

Filas: plan-3:A-158 (§5).

El RPC da el orden canónico del bloque: `get_block` trae `tx_hashes` en orden de bloque
(H-rpc-05: `num_txes` = largo de `tx_hashes`). Medido en el fixture del corpus: el
bloque 2751210 trae `tx_hashes` = [`a89e380a…e2bf9`, `0c4d343e…c299`], el orden que
afirma plan-1:A-366 (verificado abajo en S11-13). Pero lo que afirma plan-3:A-158 es
que las tx *dentro de un cuerpo* (respuesta 2004/2008 de P2P) vienen en ese orden: eso
no es observable por RPC. La comparación 2004/2008 ↔ `tx_hashes` queda para el lote
P2P con las capturas `nodo-*/registro/p2p/`; el orden de referencia ya está fijado por
esta verificación.

Sin entrada propuesta (el dato extra es de P2P).

### S5-04 (extra de `revisión-dudosa`). La lista de ids de un 2006 se calcula igual que get_short_chain_history

**Veredicto: no-verificable** con las sondas RPC.

Fila: plan-2:A-172 (§5). Extra (a) de la revisión: «la equivalencia con el RPC
`get_short_chain_history`».

Sonda en vivo: `get_short_chain_history` como método JSON-RPC devuelve
`-32601 «Method not found»` (`sonda-vivo-20261218.json#get_short_chain_history`). No
es un método del RPC: es una función interna de monerod, así que «comparar ambos» vía
RPC no es posible. La regla de la lista que arma monerod ya está en la clave
(H-sync-16); la equivalencia con la función interna va por fuente/documentación.
Sin entrada propuesta.

## Sección 6 — Hashes y Merkle

### S6-11. Los ids y hashes se transmiten y se muestran en su orden de bytes original, sin invertirlos

**Veredicto: parcial** (mostrar: verificado; transmitir: P2P).

Filas: plan-2:A-006 (§1), plan-3:A-163 (§6).

La mitad «se muestran» verifica por RPC: el id de un bloque es
`keccak(varint(len(hashing_blob)) ‖ hashing_blob)` sobre los bytes en orden original
(H-id-04 de la clave) y coincide con el hash del RPC medido en 42/42 bloques
(`evidencia/mainnet-bloques-2026-12-15.json`, donde `id_calculado == id_rpc` con el
keccak en orden original) y en el génesis (`analisis-lote-rpc.json#genesis`:
`id_calculado == id_rpc == 418015bb…4632e3`). Si monerod invirtiera los bytes al
mostrar, las cadenas hex del RPC no coincidirían con esos cálculos. La mitad
«se transmiten» (cable P2P) corresponde a las capturas p2p (otro lote).

**Entrada propuesta** (cubre la mitad verificada):

```yaml
- id: H-id-14
  seccion: 6
  enunciado: "Los hashes e ids se muestran en hex en su orden de bytes original, sin invertirlos: el id de un bloque calculado con keccak sobre los bytes del blob en orden original coincide con el hash del RPC (42/42 bloques del 2026-12-15 más el génesis)."
  valor: "ej.: génesis 418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3 (keccak del hashing blob en orden original)"
  evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#genesis (id_calculado == id_rpc) + evidencia/mainnet-bloques-2026-12-15.json (42/42 coincide)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (ambas filas bundlean «se
transmiten», dato P2P); suma cobertura para el dato de muestra.

### S6-14. El hashing blob de un bloque actual mide 76 bytes; su encabezado ocupa 43 bytes y n < 128 en el varint de longitud

**Veredicto: verificado.**

Filas: plan-4:A-227 (§6, combinada: n = 1 + tx_count y 76 bytes), plan-4:A-228 (§6).

Medido en el bloque 3830430 (sonda en vivo, `analisis-lote-rpc.json#hashing_blob_actual`):
19 tx ⇒ n = 1 + 19 = 20 hojas; `hashing_blob` = 76 bytes = encabezado 43 + raíz 32 +
varint(20) de 1 byte; el id calculado (`keccak(varint(76) ‖ blob)`) coincide con el RPC.
El encabezado de un bloque actual mide 43 porque el timestamp va como varint de 5 bytes
(1 + 1 + 5 + 32 + 4). En el génesis el mismo cálculo da 72 = 39 + 32 + 1 (encabezado de
versión 1 con timestamp varint de 1 byte; ver H-gen-01), consistente con «bloques
actuales» de la afirmación. La estructura (encabezado ‖ raíz ‖ varint(cantidad+1)) y la
fórmula del id ya están en la clave (H-id-03 y H-id-04).

**Entrada propuesta:**

```yaml
- id: H-hblob-01
  seccion: 6
  enunciado: "El hashing blob de un bloque actual mide 76 bytes: encabezado de 43 bytes (major y minor varint de 1 byte cada uno, timestamp varint de 5, prev_id 32, nonce 4) ‖ raíz de 32 ‖ varint(1 + tx_count) de 1 byte mientras n < 128."
  valor: "76 = 43 + 32 + 1 (medido en el bloque 3830430: 19 tx, n = 20)"
  evidencia: "resultados/evidencia-rpc/analisis-lote-rpc.json#hashing_blob_actual (altura 3830430: hashing_blob_len 76, encabezado_len 43, varint_len 1, id_coincide true)"
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-4:A-227, plan-4:A-228.

## Sección 8 — Dificultad

### S8-02. La dificultad acumulada del génesis es CD(0) = 1

**Veredicto: verificado.**

Fila: plan-1:A-234 (§8).

Medido en el nodo de referencia por dos vías: la captura M5 de `get_block` altura 0
(`capturas-get_block-altura-0.json#respuesta.result.block_header`) trae `difficulty: 1`
y `cumulative_difficulty: 1` (y `wide_cumulative_difficulty: "0x1"`); la sonda en vivo
de `getblockheadersrange` altura 0–1 devuelve la misma cabecera del génesis con
`difficulty: 1`, `cumulative_difficulty: 1` (`sonda-vivo-20261218.json#alias-getblockheadersrange`).

**Entrada propuesta:**

```yaml
- id: H-gen-03
  seccion: 8
  enunciado: La dificultad del génesis de la red principal es 1 y su dificultad acumulada es CD(0) = 1.
  valor: "D = 1, CD = 1"
  evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json#respuesta.result.block_header (difficulty 1, cumulative_difficulty 1) + resultados/evidencia-rpc/sonda-vivo-20261218.json#alias-getblockheadersrange (alturas 0–1)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-234.

## Sección 9 — Validación de bloque

### S9-01. La altura de un bloque es la altura de su padre más 1

**Veredicto: verificado.**

Fila: plan-1:A-250 (§9).

Sonda en vivo (`get_block_headers_range` alturas 3830400..3830402,
`analisis-lote-rpc.json#cadena_consecutiva`): las alturas vienen 3830400, 3830401,
3830402 y cada cabecera trae `prev_hash` igual al `hash` de la altura anterior
(3830401 → `203922fa…`, 3830402 → `8b04728e…`): la altura de un bloque es la de su
padre más 1. Coherente con H-rpc-02 de la clave (punta = height − 1).

**Entrada propuesta:**

```yaml
- id: H-rpc-24
  seccion: 9
  enunciado: "La altura de un bloque es la altura de su padre más 1: la cabecera de la altura h trae prev_hash igual al hash de la altura h−1 (medido en alturas consecutivas de mainnet)."
  valor: "altura(h) = altura(h−1) + 1; prev_hash(h) = hash(h−1) (medido 3830400..3830402)"
  evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#cadena_consecutiva (encadenan true)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-250.

### S9-28. Los bloques de mainnet pesan alrededor de 100 KB

**Veredicto: verificado** (el orden de magnitud y la media; la distribución es ancha).

Fila: plan-4:A-285 (§9; contexto del plan: «bloques/día de ~100 KB son ~72 MB/día»).

Medición vía RPC sobre 3 072 cabeceras de bloques recientes (alturas ~3 829 211 a
~3 830 211, respuestas `get_block_headers_range` de las capturas M5,
`analisis-lote-rpc.json#tamanos_bloques`): campo `block_size` con media 109 788 bytes,
mediana 77 479, mínimo 97, máximo 317 513; percentiles 5/25/50/75/95 = 1.6/19.7/77.5/
180.2/302.3 KB. La media queda a un 10 % de «alrededor de 100 KB» y 720 bloques/día al
ritmo medido son ~79 MB/día (el plan estimaba ~72). La afirmación es aproximada y la
distribución es heterogénea (bloques viejos chicos, recientes grandes); el dato
verificable es el orden de magnitud.

**Entrada propuesta:**

```yaml
- id: H-rpc-23
  seccion: 9
  enunciado: "Los bloques recientes de mainnet pesan del orden de 100 KB: block_size medio 109 788 bytes y mediana 77 479 en una muestra de 3 072 cabeceras (alturas ~3 829 211–3 830 211); 720 bloques/día rondan los 79 MB."
  valor: "media 109788, mediana 77479, min 97, max 317513 (n = 3072)"
  evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#tamanos_bloques + capturas-paso2.json#tamanos_bloques_headers_range
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-4:A-285.

## Sección 10 — Formato de transacción y RPC

### S10-08. El id 6f2f117c…edd4c es una excepción de tipo 4 posterior a la desactivación

**Veredicto: verificado** (el tipo se midió; el estatus de «excepción documentada»
apoya la historia de tipos de la clave y el corpus).

Fila: plan-1:A-298 (§10).

`get_transaction` (JSON-RPC) no está expuesto en el RPC restringido (−32601 medido),
pero el equivalente REST `/get_transactions` sí: para ese hash devuelve la tx con
`tx_hash` idéntico, `block_height` 2 210 720, `block_timestamp` 1 602 993 065 y
`pruned_as_hex` (prefijo ‖ base RingCT) con el blob de la tx. Parseando ese blob
(`analisis-lote-rpc.json#tx_excepcion`): versión 2, 1 entrada, 2 salidas, fee
24 360 000 y **byte de tipo RingCT = 4**. La altura 2 210 720 es exactamente la altura
de activación del hard fork 14 que Informa el propio `get_version` del nodo
(`capturas-paso2.json#get_version`); según la historia de tipos (§10 de los planes,
propuesta H-tx-06 de docs-4: v13 admite 4|5, v14 solo 5), el tipo 4 está desactivado
desde esa altura, de modo que una tx tipo 4 en 2 210 720 es posterior (inclusive) a la
desactivación. plan-1 §10 la lista entre las excepciones documentadas por id (junto
`c51519…34e910`, no verificada acá).

**Entrada propuesta:**

```yaml
- id: H-tx-26
  seccion: 10
  enunciado: "La transacción 6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c es de tipo RingCT 4 y está en el bloque 2210720 (altura de activación del hard fork 14): es una excepción de tipo 4 posterior a su desactivación."
  valor: "rct_type 4; block_height 2210720; timestamp 1602993065; fee 24360000"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#llamadas_extra (nombre excepcion; /get_transactions) + analisis-lote-rpc.json#tx_excepcion + capturas-paso2.json#get_version (hard_forks 14@2210720)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-298.

### S10-30. monerod omite los arreglos vacíos de primer nivel (tx_hashes, missed_tx, txs, txs_as_hex) en sus respuestas RPC

**Veredicto: verificado.**

Fila: plan-4:A-295 (§10).

Medido en las capturas M5 (`capturas-paso2.json#get_transactions`,
`capturas-get_block-altura-0.json`):

- `get_block` del génesis (num_txes 0): la clave `tx_hashes` **no aparece** en el result
  (sí aparece dentro del string `json`, que es contenido del JSON de la coinbase, no un
  campo de primer nivel).
- `/get_transactions`: 497 de 510 respuestas OK traen `txs` y `txs_as_hex` sin
  `missed_tx` (nada que listar ⇒ se omite); una respuesta con 1 hash perdido trae
  `missed_tx` y **sin** `txs`/`txs_as_hex` (0 tx encontradas ⇒ se omite).

Los cuatro arreglos nombrados en la afirmación se observaron omitidas cuando vacías.

**Entrada propuesta:**

```yaml
- id: H-rpc-15
  seccion: 10
  enunciado: "monerod omite los arreglos vacíos de primer nivel en sus respuestas RPC: get_block no trae tx_hashes cuando el bloque no tiene txs; /get_transactions no trae missed_tx cuando no hubo hashes perdidos ni txs/txs_as_hex cuando no se devolvió ninguna tx."
  valor: "tx_hashes omitido (génesis); missed_tx/txs/txs_as_hex omitidos según el caso (510 llamadas)"
  evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json#respuesta.result (sin clave tx_hashes) + capturas-paso2.json#get_transactions (497 OK sin missed_tx; 1 respuesta con missed_tx sin txs)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-4:A-295.

### S10-31. El campo version del RPC se calcula como (3 << 16) | 14 = 196622 y release vale true

**Veredicto: parcial** (la estructura y `release` sí; el valor del nodo es otro).

Fila: plan-2:A-293 (§10; la cita de la afirmación es la fila de la tabla del plan sobre
`get_version`, marcada `(supuesto)`).

Medido en la única llamada `get_version` de las capturas M5
(`capturas-paso2.json#get_version`): el nodo de referencia devuelve `version: 196624`
y `release: true`. 196624 = (3 << 16) | 16, no 196622 = (3 << 16) | 14: la fórmula
(mayor<<16 | menor) y el booleano `release` coinciden, pero el valor afirmado
corresponde a una minor 14 y este nodo informa minor 16. El propio triage del grupo
avisaba que «el valor depende de la versión de monerod del harness que produjo la
afirmación». Dato adicional: el campo `version` de `get_info` es una cadena vacía en
este nodo (139/139 muestras de las capturas).

**Entrada propuesta** (fija lo medido, no el valor supuesto):

```yaml
- id: H-rpc-16
  seccion: 10
  enunciado: get_version devuelve version (entero = mayor<<16 | menor) y release (booleano); el nodo de referencia informa version 196624 = (3 << 16) | 16 con release true, y el campo version de get_info es una cadena vacía.
  valor: "196624, release true; get_info.version = \"\""
  evidencia: "resultados/evidencia-rpc/capturas-paso2.json#get_version + capturas-paso2.json#serie_get_info (version vacía en 139 muestras)"
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (plan-2:A-293 afirma 196622, que
no es el valor de este nodo); la entrada deja fijado el dato medido. Corolario libre:
la respuesta de `get_version` trae además la tabla `hard_forks` completa (16 entradas),
que coincide con S7-01/H-fork-01 (docs-2).

### S10-32. monerod cuenta en tx_count todas las transacciones de toda la historia

**Veredicto: parcial** (el contador es acumulativo y del orden de toda la historia; la
semántica exacta «toda la historia, con coinbase» no se aísla solo con RPC).

Fila: plan-2:A-345 (§10; la cita la marca `(supuesto)`).

Medido (139 muestras de `get_info` en las capturas M5, 2026-12-17 19:50 → 2026-12-18
04:25, más la sonda en vivo): `tx_count` sube de 66 579 573 a 66 589 205 de forma
monótona y nunca se reinicia; en vivo, 66 592 489 con height 3 830 490
(`analisis-lote-rpc.json#tx_count`). El contador va separado del pool
(`tx_pool_size`: 28–234 en las muestras). La escala (≈17.4 tx por bloque promediando
los 3.83 M de bloques, contra ~30 tx/bloque en los recientes) es la de un contador que
acumula desde el génesis, no una ventana reciente; pero que «todas» incluye la
coinbase y que el contador abarca literalmente toda la historia no es aislable por RPC
(eso es de fuente/documentación).

**Entrada propuesta** (la parte medible):

```yaml
- id: H-rpc-22
  seccion: 10
  enunciado: get_info.tx_count es un contador acumulativo de transacciones confirmadas de la cadena (nunca decrece ni se reinicia; va separado de tx_pool_size); medido 66 579 573 → 66 589 205 en 139 muestras y 66 592 489 en vivo con height 3 830 490.
  valor: "66592489 @ height 3830490 (2026-12-18)"
  evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#tx_count + capturas-paso2.json#serie_get_info
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (la afirmación agrega la semántica
«toda la historia» que el RPC no aísla); la entrada fija el dato medido.

### S10-34. Un pedido de más de 100 hashes en /get_transactions se rechaza con el status "Too many transactions requested" (el RPC restringido lo rechaza igual)

**Veredicto: parcial** (el rechazo y el límite sí; el status citado está truncado).

Filas: plan-2:A-299 (§10), plan-2:A-300 (§10).

Medido en las 510 llamadas `/get_transactions` de las capturas M5
(`analisis-lote-rpc.json#get_transactions_capturas`): el máximo aceptado es 100 hashes
(7 llamadas con 100, todas OK); 101, 175 (×2), 248 y 400 hashes se rechazan con
`status: "Too many transactions requested in restricted mode"` — el status real lleva
el sufijo « in restricted mode» que las afirmaciones no citan. El rechazo viene como
status del response (HTTP 200), no como error JSON-RPC.

**Entrada propuesta:**

```yaml
- id: H-rpc-14
  seccion: 10
  enunciado: En modo restringido, /get_transactions con más de 100 hashes se rechaza con status "Too many transactions requested in restricted mode" (HTTP 200, sin error JSON-RPC); con exactamente 100 hashes la llamada es aceptada.
  valor: "límite 100; 101/175/248/400 rechazados; status exacto con sufijo \" in restricted mode\""
  evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#get_transactions_capturas (510 llamadas de las capturas M5)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (las dos filas citan el status sin
el sufijo « in restricted mode»); el dato medido queda fijado.

### S10-35. Alias de los métodos JSON-RPC de monerod (get_block_count/getblockcount; on_get_block_hash/on_getblockhash; get_last_block_header/getlastblockheader; get_block_header_by_hash/getblockheaderbyhash; get_block_header_by_height/getblockheaderbyheight; get_block_headers_range/getblockheadersrange; get_block/getblock; get_info sin alias)

**Veredicto: verificado.**

Filas: plan-4:A-296..A-303 (§10, 8 filas).

Medido por sonda en vivo (`sonda-vivo-20261218.json#alias-*`) más una llamada
`get_block_count` de las capturas M5:

- `getblockcount` → `{count: 3830494, status: "OK", untrusted: false}` ✓ (A-296).
- `on_getblockhash` con `[0]` → string hex del id del génesis (`418015bb…4632e3`):
  recibe `[altura]` y el result es la string ✓ (A-297).
- `getlastblockheader` y `get_last_block_header` → `{block_header, credits, status,
  top_hash, untrusted}` ✓ (A-298); ambas aceptan `fill_pow_hash` como parámetro
  (medido: `getblockheaderbyheight {height: 0, fill_pow_hash: true}` sin error, pero
  `pow_hash` vacío — ídem en la punta 3 830 493, 0.0 s sin cómputo; nuance registrada
  para H-rpc-08).
- `getblockheaderbyhash` con `{hash}` → `block_header`; con `{hashes: [id]}` →
  `block_headers` (array) ✓ «acepta hash y/o hashes[]» (A-299).
- `getblockheaderbyheight {height}` ✓ (A-300); `getblockheadersrange
  {start_height, end_height}` → `{credits, headers, status, top_hash, untrusted}` ✓
  (A-301); `getblock` con height o con hash ✓ (A-302); `get_info` existe y funciona
  (139 llamadas en capturas) y no tiene alias ✓ (A-303).

**Entrada propuesta:**

```yaml
- id: H-rpc-20
  seccion: 10
  enunciado: El RPC restringido de monerod responde los alias getblockcount ({count, status, untrusted}), on_getblockhash ([altura] → string hex del id), getlastblockheader/get_last_block_header ({block_header, credits, status, top_hash, untrusted}; aceptan fill_pow_hash como parámetro, medido sin rellenar pow_hash), getblockheaderbyhash (hash → block_header; hashes[] → block_headers), getblockheaderbyheight (height), getblockheadersrange (start_height/end_height → headers) y getblock (height o hash); get_info no tiene alias.
  valor: "8 alias medidos OK (2026-12-18)"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#alias-* + fill_pow_hash-punta + capturas-resumen.json#get_block_count
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-4:A-296, A-297, A-298, A-299, A-300, A-301, A-302, A-303.

### S10-36. Campos del JSON de get_block / de la tx (blob, tx_hashes, json indent=2, vin gen con height, tagged key con target/view_tag, salidas 0x02 como target {key}, extra lista de enteros 0–255, rct_signatures type 0 en la coinbase)

**Veredicto: verificado** (la estructura base de get_block ya está en H-rpc-09; esta
verificación fija los detalles de formato que faltan).

Filas: plan-4:A-304..A-309 (§10, 6 filas) y plan-2:A-337 (§10).

Medido en `get_block` del bloque 2751506 y del 3830430 (sonda en vivo) y en el génesis
(captura), `analisis-lote-rpc.json#bloque_2751506` y `#genesis`:

- `blob` es hex del blob (formato compacto de H-rpc-09: bloque sin las txs) y
  `tx_hashes` es una lista hex ✓ (A-304).
- `json` es un **string** con el objeto formateado con indent=2 ✓ (A-305).
- La coinbase trae un vin con entrada `gen` que lleva la altura
  (`{gen: {height: 2751506}}`) ✓ (A-306).
- Las salidas tagged key se escriben como `target: {tagged_key: {key: <hex 32>,
  view_tag: "d0"}}` ✓ (A-307); las salidas 0x02 (génesis) como `target: {key}` ✓
  (A-309); `view_tag` es el byte en hex de 2 caracteres ✓ (A-309).
- `extra` es una lista de enteros 0–255 (52 en la coinbase de 2751506, 33 en la del
  génesis) ✓ (A-308, A-309, A-337).
- `rct_signatures` lleva `type: 0` para la coinbase v16 ✓ (A-308).

**Entrada propuesta:**

```yaml
- id: H-rpc-21
  seccion: 10
  enunciado: "Detalles de formato del JSON de get_block: json es un string con indent=2; la coinbase trae vin gen con su altura; las salidas tagged key se escriben como target.tagged_key {key (hex de 32), view_tag (hex de 2)} y las 0x02 como target {key}; extra es una lista de enteros 0–255; rct_signatures.type es 0 en la coinbase."
  valor: "medido en 2751506 (view_tag d0, extra 52 enteros), 3830430 y génesis (target {key}, extra 33)"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#get_block-2751506 + analisis-lote-rpc.json#bloque_2751506/#genesis
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-4:A-304, A-305, A-306, A-307, A-308, A-309 y plan-2:A-337.

### S10-39. on_get_block_hash con params inválidos devuelve el error -1 con mensaje "Wrong parameters, expected height"

**Veredicto: parcial** (-1 cuando falta la altura; −32602 cuando la lista trae contenido inválido).

Fila: plan-4:A-326 (§10; la cita afirma «params que no son [entero ≥ 0]» → −1).

Medido por sonda en vivo (`analisis-lote-rpc.json#errores`):

- `{"foo": 1}` → `-1 «Wrong parameters, expected height»` ✓.
- `[]` → `-1 «Wrong parameters, expected height»` ✓.
- `["abc"]` → `-32602 «Invalid params»` ✗ (no −1).
- `[-1]` → `-32602 «Invalid params»` ✗ (no −1).

El mensaje citado existe y el código −1 aparece, pero no para toda forma de «params
inválidos»: las listas con contenido inválido devuelven −32602.

**Entrada propuesta:**

```yaml
- id: H-rpc-17
  seccion: 10
  enunciado: on_get_block_hash con params sin altura válida (diccionario sin height, o lista vacía) devuelve el error -1 "Wrong parameters, expected height"; con una lista de contenido inválido (["abc"], [-1]) devuelve -32602 "Invalid params".
  valor: "-1 (altura ausente) / -32602 (contenido inválido)"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#on_get_block_hash-* + llamadas_extra (on_get_block_hash[] y [-1])
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (plan-4:A-326 generaliza −1 a todo
params inválido); la entrada fija el comportamiento medido por forma.

### S10-40. Un hash que no es hex de 64 caracteres devuelve el error -1 con mensaje "Failed to parse hex representation of block hash. Hex = <h>"

**Veredicto: verificado.**

Fila: plan-4:A-327 (§10).

Medido en las capturas M5 (`capturas-errores.json`): `get_block` con hash `zz` →
`-1 «Failed to parse hex representation of block hash. Hex = zz.»`;
`get_block_header_by_hash` con `zz` y con `00` → mismo error −1 con el mismo mensaje.
El template del mensaje (`Hex = <h>`) y el código −1 coinciden. (Para hashes de 64
caracteres válidos pero inexistentes rige H-rpc-06: −5 «can't get block by hash». En
`/get_transactions`, un hash de tx inválido produce el status «Failed to parse hex
representation of transaction hash» — mensaje distinto, endpoint distinto.)

**Entrada propuesta:**

```yaml
- id: H-rpc-18
  seccion: 10
  enunciado: get_block y get_block_header_by_hash con un hash que no es hex de 64 caracteres devuelven el error -1 "Failed to parse hex representation of block hash. Hex = <h>" (el hash inválido se ecoa en el mensaje).
  valor: "-1 «Failed to parse hex representation of block hash. Hex = zz.» (medido con zz y 00)"
  evidencia: resultados/evidencia-rpc/capturas-errores.json (get_block y get_block_header_by_hash con zz/00)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-4:A-327.

### S10-41. Un rango de más de 1000 cabeceras se rechaza con el error -1 y mensaje "Too many block headers requested."

**Veredicto: parcial** (el mensaje y el límite sí; el código es −19, no −1).

Fila: plan-4:A-329 (§10; la cita la marca `(supuesto)`).

Medido en las capturas M5 (`capturas-errores.json` y `capturas-resumen.json`):
`get_block_headers_range {start_height: 3829184, end_height: 3830205}` (diferencia
1 021) → error **−19** `«Too many block headers requested.»`; en cambio
`{start_height: 3829211, end_height: 3830211}` (diferencia 1 000, 1 001 cabeceras) se
devolvió OK. El mensaje citado coincide; el código afirmado (−1) no: es −19. El límite
medido es `end − start ≤ 1 000` (hasta 1 001 cabeceras).

**Entrada propuesta:**

```yaml
- id: H-rpc-19
  seccion: 10
  enunciado: get_block_headers_range con end_height − start_height > 1000 se rechaza con el error -19 "Too many block headers requested."; con diferencia ≤ 1000 (hasta 1001 cabeceras) responde OK.
  valor: "-19 (medido con diferencia 1021; diferencia 1000 OK)"
  evidencia: resultados/evidencia-rpc/capturas-errores.json (get_block_headers_range -19) + capturas-resumen.json#get_block_headers_range (rango 1001 OK)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (plan-4:A-329 afirma código −1);
la entrada fija el código y el límite medidos.

### S10-45. Los tipos de firma 1 a 4 no aparecen en bloques recientes de mainnet

**Veredicto: parcial** (muestreo: 80/80 tx recientes son tipo 6; no es exhaustivo).

Fila: plan-2:A-335 (§10; la cita la marca `(supuesto)`).

`get_transaction` no está expuesto en el RPC restringido, así que los tipos se
midieron parseando los blobs de `/get_transactions` (campo `as_hex`): muestreo de 80
transacciones de bloques recientes — 78 tx del bloque 3 829 211 (capturas M5) y 2 tx
del bloque 3 830 430 (sonda en vivo) —: **todas tipo 6** (`analisis-lote-rpc.json#tipos_firma`:
`{6: 78}` y `{6: 2}`), ningún tipo 1–4. La tx excepción de S10-08 (tipo 4, bloque
2 210 720) muestra que el tipo 4 persistió hasta el hard fork 14, coherente con la
historia de tipos (§10 de los planes). Un muestreo finito no puede probar el negativo
universal «no aparecen en bloques recientes»; lo que sí fija es que en los bloques
recientes medidos (2026) no hay tipos 1–4.

**Entrada propuesta** (el dato medido):

```yaml
- id: H-tx-27
  seccion: 10
  enunciado: En el muestreo de transacciones de bloques recientes de mainnet (80 tx de los bloques 3829211 y 3830430, diciembre de 2026), todas son de tipo RingCT 6; no se observaron tipos 1 a 4.
  valor: "80/80 tipo 6 (muestreo, no exhaustivo)"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#llamadas_extra (muestreo-tipos-3829211, recientes) + analisis-lote-rpc.json#tipos_firma
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (el negativo universal excede el
muestreo); el dato queda fijado como lo que es.

## Sección 11 — Pruebas, ejemplos y datos concretos

### S11-04. Bloque génesis de mainnet — encabezado y estructura: 01 00 00, 32 bytes cero y nonce 10 27 00 00 (nonce 10000); el vector de transacciones ordinarias es 00 (cero tx)

**Veredicto: verificado.**

Filas: plan-1:A-344, plan-1:A-346 (§11), plan-2:A-354, plan-2:A-355 (§11),
plan-3:A-265, plan-3:A-267 (§11), plan-4:A-342 (§11) — 7 filas.

Medido en la captura M5 de `get_block` altura 0 del nodo de referencia
(`capturas-get_block-altura-0.json`, `analisis-lote-rpc.json#genesis`): el blob del
génesis (120 bytes) empieza con el encabezado de 39 bytes
`01 00 00 || 32×00 || 10 27 00 00` (major 1, minor 0, timestamp varint 0, prev_id 32
ceros, nonce LE 10000 = `10 27 00 00`) y termina con el varint `00` (cero tx
ordinarias; `num_txes: 0` en la cabecera RPC). El id resultante
(`keccak(varint(72) ‖ hashing blob de 72)`) es `418015bb…4632e3`, el de la clave
(H-id-10). La sonda en vivo (`getblockheadersrange` 0–1) confirma nonce 10000,
timestamp 0 y prev_hash de 32 ceros.

**Entrada propuesta:**

```yaml
- id: H-gen-01
  seccion: 11
  enunciado: "El blob del génesis de mainnet mide 120 bytes: encabezado de 39 (major 1, minor 0, timestamp varint 0, prev_id 32 ceros, nonce 10000 en LE = 10 27 00 00) ‖ coinbase de 80 ‖ varint(0); el hashing blob mide 72 y el prefijo de longitud del id es el varint 0x48 (= 72, un byte); el id es 418015bb…4632e3 (H-id-10)."
  valor: "blob 120 = 39 + 80 + 1; encabezado 01 00 00 || 32×00 || 10 27 00 00; hashing blob 72; varint(72) = 0x48"
  evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json + analisis-lote-rpc.json#genesis (encabezado_len 39, hashing_blob_len 72, prefijo_varint_hex 48, id_coincide true)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-344, plan-1:A-346, plan-2:A-354, plan-2:A-355,
plan-3:A-265, plan-3:A-267, plan-4:A-342.

### S11-05. Bloque génesis de mainnet — transacción coinbase: blob hex 013c…890d1 (versión 1, unlock_time 60, txin_gen height 0, una salida amount 17592186044415 tag 0x02, extra 33 bytes); recompensa 17592186044415; hash de la tx c88ce978…7139

**Veredicto: verificado.**

Filas: plan-1:A-345, plan-1:A-348 (§11), plan-2:A-356, plan-2:A-357, plan-2:A-358,
plan-2:A-361 (§11), plan-3:A-266 (§11), plan-4:A-343 (§11) — 8 filas.

Medido en la misma captura (`analisis-lote-rpc.json#genesis`): el hex de la coinbase
afirmado (`013c01ff0001ffffffffffff03029b2e4c02…890d1`, 80 bytes) aparece literal en
el blob del génesis (`coinbase_coincide: true`). El JSON de la coinbase del RPC
confirma: versión 1, unlock_time 60, vin `gen` con height 0, una salida con amount
17 592 186 044 415 y `target: {key}` (tag 0x02), extra de 33 bytes
(`[1, 119, 103, 170, …]`). `reward` de la cabecera = 17 592 186 044 415 y
`miner_tx_hash` = `c88ce9783b4f11190d7b9c17a69c1c52200f9faaee8e98dd07e6811175177139`.
El amount es 2^44 − 1 codificado como varint (`ff ff ff ff ff ff 03`).

**Entrada propuesta:**

```yaml
- id: H-gen-02
  seccion: 11
  enunciado: La coinbase del génesis de mainnet es el blob de 80 bytes 013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f5142ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28e9d0bc890d1 (versión 1, unlock_time 60, txin_gen height 0, una salida con amount 17592186044415 = 2^44−1 y tag 0x02, extra de 33 bytes); su hash es c88ce9783b4f11190d7b9c17a69c1c52200f9faaee8e98dd07e6811175177139 y la recompensa del bloque es 17592186044415.
  valor: "reward 17592186044415; tx hash c88ce978…7139"
  evidencia: resultados/evidencia-rpc/capturas-get_block-altura-0.json#respuesta.result (blob, json, miner_tx_hash, block_header.reward) + analisis-lote-rpc.json#genesis
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-345, plan-1:A-348, plan-2:A-356, plan-2:A-357,
plan-2:A-358, plan-2:A-361, plan-3:A-266, plan-4:A-343.

### S11-06. Bloque génesis de mainnet — tamaños: B mide 72 bytes, el prefijo de longitud del ID mide 48 bytes y el hashing_blob mide 72 bytes

**Veredicto: parcial** (B = 72 ✓ y hashing_blob = 72 ✓; «el prefijo mide 48 bytes» no:
el prefijo es **un byte** de valor 0x48).

Filas: plan-1:A-347 (§11), plan-2:A-359 (§11).

Computado sobre el blob del génesis (`analisis-lote-rpc.json#genesis`): el hashing
blob B = encabezado (39) ‖ raíz (32) ‖ varint(n=1) (1) = **72 bytes** ✓ (plan-2:A-359
y la primera mitad de plan-1:A-347). El id es `keccak(V_b(len(B)) ‖ B)` (H-id-04) y
`V_b(72)` es **un byte, 0x48** (= 72 en decimal): el «48» de la afirmación es el valor
hex del prefijo, no una longitud de 48 bytes. La lectura literal de plan-1:A-347
 («el prefijo de longitud del ID mide 48 bytes») no coincide con el dato; la lectura
«el prefijo de longitud del ID es 0x48» sí.

Sin entrada adicional: el dato verificable ya queda en H-gen-01 (B = 72, prefijo
0x48). Filas que decidiría: plan-2:A-359 (hashing blob 72, cubierto por H-gen-01).
plan-1:A-347 queda bajo la regla estricta (afirma una longitud de 48 bytes que no se
midió).

### S11-07. Vector de ejemplo de RandomX en mainnet: la altura 2286447 usa la semilla de la altura 2285568 (id d432f499…e7307); con ese hashing blob de entrada RandomX produce d0402d68…6e0a8; el blockhashing_blob del ejemplo de get_block_template (altura 2286447) mide 76 bytes y termina en 06 (codifica 6 txs)

**Veredicto: parcial** (la semilla y su id verifican; el resultado RandomX no es
ejecutable en este entorno; «codifica 6 txs» es impreciso).

Filas: plan-1:A-349, plan-1:A-350 (§11), plan-4:A-363, plan-4:A-364, plan-4:A-365
(§11) — 5 filas.

- **Semilla (A-349, verifica):** la fórmula de la clave da
  `2048·⌊(2286447−65)/2048⌋ = 2285568` (aritmética determinista sobre H-pow-05) y
  `get_block` altura 2285568 (sonda en vivo) devuelve id
  `d432f499205150873b2572b5f033c9c6e4b7c6f3394bd2dd93822cd7085e7307` — el id afirmado
  completo (`analisis-lote-rpc.json#bloque_2285568`).
- **Resultado RandomX (A-350, A-365, no ejecutable):** `randomx_native` no está
  disponible en este equipo (las sondas de RandomX corren en el contenedor de regtest,
  fuera de este lote); el valor `d0402d68…6e0a8` no se pudo reproducir acá. Va como
  dato de computation/documentación si el tesista lo quiere cerrar.
- **Blob de ejemplo (A-363, A-364, parcial):** el hex `0e0ed286…8bcc06` del plan mide
  **76 bytes** y termina en **06** ✓ (aritmética sobre el propio hex del plan);
  parseado (`sonda-vivo-20261218.json#calculos_locales.b_ejemplo`) es internamente
  consistente con la altura 2286447: major/minor 14/14 (la altura cae en el tramo v14:
  HF14@2210720, HF15@2688888), timestamp 1612088146, nonce 0, y consume los 76 bytes
  justo. El varint final 06 codifica n = 6 **hojas** = 1 + tx_count ⇒ 5 tx
  ordinarias: «codifica 6 txs» es impreciso (son 6 hojas, la coinbase incluida). La
  atribución del blob al ejemplo de `get_block_template`/`calc_pow` de la
  documentación no es verificable por RPC (el método no está expuesto).

**Entrada propuesta** (la parte que verifica por RPC):

```yaml
- id: H-fixture-03
  seccion: 11
  enunciado: En el vector de ejemplo de RandomX, la altura 2286447 usa semilla en 2048·⌊(2286447−65)/2048⌋ = 2285568 y el id del bloque de esa altura es d432f499205150873b2572b5f033c9c6e4b7c6f3394bd2dd93822cd7085e7307.
  valor: "semilla 2285568; id d432f499…e7307 (medido con get_block)"
  evidencia: resultados/evidencia-rpc/analisis-lote-rpc.json#bloque_2285568 + #formulas (semilla_2286447)
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-349. Las restantes (A-350, A-363, A-364, A-365) quedan
sin decisión: el resultado RandomX no es ejecutable en este entorno y «6 txs» es
impreciso (6 hojas).

### S11-11. Datos del bloque mainnet 2751506: id 43bd1f2b…577428; miner_tx_hash e49b854c…b24cd; major_version y minor_version 16; timestamp 1667941829; nonce 4110909056; unlock_time de la coinbase 2751566; view_tag de la coinbase d0; reward 600000000000

**Veredicto: verificado.**

Filas: plan-1:A-359, plan-1:A-360, plan-1:A-361 (§11), plan-4:A-233, plan-4:A-234
(§6, A-233 combinada: también el id del génesis, cubierto por H-id-10), plan-4:A-346,
A-347, A-348, A-349, A-350, A-351, A-354, A-355 (§11) — 13 filas.

Medido con `get_block` altura 2751506 (sonda en vivo,
`analisis-lote-rpc.json#bloque_2751506`), todos los valores coinciden: id
`43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428`; `miner_tx_hash`
`e49b854c5f339d7410a77f2a137281d8042a0ffc7ef9ab24cd670b67139b24cd`; major/minor
16/16; timestamp 1667941829; nonce 4110909056; en el JSON de la coinbase
unlock_time 2751566 (= altura + 60) y `view_tag: "d0"`; reward 600000000000. La
cita de plan-4:A-346 menciona además prev `b27bdecf…2781e7`: la cabecera trae
`prev_hash: b27bdecfc6cd0a46172d136c08831cf67660377ba992332363228b1b722781e7` ✓.
Los ids del génesis (plan-4:A-233) son los de H-id-10/H-gen-01. `evidencia/bloques-documentacion.json`
(monerodocs) ya coincidía con el id y el hash de la tx minada.

**Entrada propuesta:**

```yaml
- id: H-fixture-01
  seccion: 11
  enunciado: "Datos medidos del bloque mainnet 2751506: id 43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428; miner_tx_hash e49b854c5f339d7410a77f2a137281d8042a0ffc7ef9ab24cd670b67139b24cd; major/minor 16/16; timestamp 1667941829; nonce 4110909056; prev_hash b27bdecf…2781e7; coinbase con unlock_time 2751566, view_tag d0 y reward 600000000000; num_txes 0; block_weight 106; dificultad 313732272488 y dificultad acumulada 236046001376524168."
  valor: "ver enunciado (fixture del corpus, medido 2026-12-18)"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#get_block-2751506 + analisis-lote-rpc.json#bloque_2751506/#header_2751506
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-359, plan-1:A-360, plan-1:A-361, plan-4:A-233,
plan-4:A-234, plan-4:A-346, plan-4:A-347, plan-4:A-348, plan-4:A-349, plan-4:A-350,
plan-4:A-351, plan-4:A-354, plan-4:A-355.

### S11-12. Datos RPC del bloque 2751506: num_txes 0; block_weight 106; con H = 2751547, depth 40 y sus tx con confirmations 41; dificultad 313732272488 y dificultad acumulada 236046001376524168

**Veredicto: verificado** (depth/confirmations por fórmula sobre la clave; el resto
medido).

Filas: plan-1:A-362, plan-1:A-363, plan-1:A-364 (§11), plan-4:A-352 (§11) — 4 filas.

Medido (`analisis-lote-rpc.json#header_2751506`): `num_txes: 0`, `block_weight: 106`,
`difficulty: 313732272488`, `cumulative_difficulty: 236046001376524168` — todos los
valores afirmados. Para «con H = 2751547, depth 40 y sus tx con confirmations 41»
(A-363): con la semántica de la clave (H-rpc-02: punta = H − 1; H-rpc-03: depth =
punta − altura, confirmations = punta − altura + 1), H = 2751547 da punta 2751546,
depth = 2751546 − 2751506 = 40 y confirmations = 41 — aritmética determinista
sobre hechos ya verificados (la punta histórica no se puede re-medir ahora: la punta
actual es ~3 830 493 y el depth actual del bloque es 1 078 987). Nota: el bloque no
tiene tx ordinarias (num_txes 0); «sus tx» son las de la coinbase en la lectura del
plan.

Filas que decidiría: plan-1:A-362, plan-1:A-363 (por fórmula H-rpc-02/03),
plan-1:A-364, plan-4:A-352. Los valores medidos quedan en H-fixture-01 (S11-11),
cuyo enunciado incluye num_txes, block_weight, dificultad y dificultad acumulada del
fixture.

### S11-13. Datos del bloque mainnet 2751210: id 86d42132…0abfd; miner_tx_hash dabe0790…acf2; num_txes 2; reward 600061380000; nonce 184625235; árbol de Merkle con n = 3 (1 coinbase + 2 txs); sus transacciones tienen los ids a89e380a…e2bf9 y 0c4d343e…c299, en ese orden

**Veredicto: verificado.**

Filas: plan-1:A-365, plan-1:A-366 (§11), plan-4:A-235 (§6), plan-4:A-356, A-357,
A-358, A-359, A-360, A-361 (§11) — 9 filas.

Medido con `get_block` altura 2751210 (sonda en vivo,
`analisis-lote-rpc.json#bloque_2751210`): id
`86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd`; `miner_tx_hash`
`dabe07900d3123ed895612f4a151adb3e39681b145f0f85bfee23ea1fe47acf2`; `num_txes: 2`;
reward 600061380000; nonce 184625235; `tx_hashes` = [`a89e380a44d8dfc64b551baa171447a0f9c9262255be6e8f8ef10896e36e2bf9`,
`0c4d343e416e394ad9cc10b7d2df7b2f39370a554730f75dfcb04944bd62c299`] en ese orden
(plan-1:A-366). El árbol de Merkle con n = 3 (1 coinbase + 2 txs) es aritmética sobre
num_txes (n = 1 + tx_count, H-id-03) y la regla de 3 hojas de H-id-08 ya verifica
contra este bloque en `evidencia/bloques-documentacion.json`.

**Entrada propuesta:**

```yaml
- id: H-fixture-02
  seccion: 11
  enunciado: "Datos medidos del bloque mainnet 2751210: id 86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd; miner_tx_hash dabe07900d3123ed895612f4a151adb3e39681b145f0f85bfee23ea1fe47acf2; num_txes 2 (Merkle n = 3); reward 600061380000; nonce 184625235; tx_hashes en orden [a89e380a44d8dfc64b551baa171447a0f9c9262255be6e8f8ef10896e36e2bf9, 0c4d343e416e394ad9cc10b7d2df7b2f39370a554730f75dfcb04944bd62c299]."
  valor: "ver enunciado (fixture del corpus, medido 2026-12-18)"
  evidencia: resultados/evidencia-rpc/sonda-vivo-20261218.json#get_block-2751210 + analisis-lote-rpc.json#bloque_2751210/#header_2751210
  verificado_en: mainnet
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: plan-1:A-365, plan-1:A-366, plan-4:A-235, plan-4:A-356,
plan-4:A-357, plan-4:A-358, plan-4:A-359, plan-4:A-360, plan-4:A-361.

## Extra de `revisión-dudosa` — S10-28. La recompensa se expresa en unidades de 10^-12 XMR (atomXMR)

**Veredicto: verificado** por documentación (el extra de la revisión marcaba
«monerod-rpc/documentacion»; el RPC no expone la unidad).

Filas: plan-1:A-326 (§10), plan-3:A-254 (§10).

El corpus lo fija literalmente: `corpus/documentos/monerodocs-monerod-rpc.md` —
«**1 XMR = 1e12 [atomic-units]**», y los amounts del RPC se documentan en
atomic-units. La otra mitad de plan-1:A-326 (reward = suma de los amounts de las
salidas de la coinbase) ya está en la clave (H-rpc-04, medida en el bloque 3829400).
Bajo la regla estricta de `revisión-dudosa`, ninguna fila bundlea con un solo hecho
existente: la revisión ya recomendó proponer el extra como hecho independiente aunque
eso no haga juzgable el bundle; se propone abajo.

**Entrada propuesta:**

```yaml
- id: H-rpc-25
  seccion: 10
  enunciado: "Las cantidades del RPC de monerod (reward, amounts, fees) se expresan en atomic-units: 1 XMR = 10^12 atomic-units (la unidad mínima es 10^-12 XMR)."
  valor: "1 XMR = 1e12 atomic-units"
  evidencia: corpus/documentos/monerodocs-monerod-rpc.md («1 XMR = 1e12 atomic-units»; amounts documentados en atomic-units)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que decidiría: ninguna bajo la regla estricta (las dos filas bundlean unidad +
suma de salidas, cubiertos por dos hechos); suma cobertura como indica la revisión.

---

## Cierre

- 26 ítems verificados (24 grupos + 2 extras): 15 `verificado`, 10 `parcial`,
  1 `no-verificable`.
- 22 entradas propuestas (H-rpc-14..25, H-gen-01..03, H-fixture-01..03, H-hblob-01,
  H-tx-26/27, H-id-14); ninguna modifica `clave.yaml` — la fusión y la congelación
  corresponden al tesista (paso 6).
- Pendientes que este lote no pudo cerrar (fuera de sus sondas):
  - S5-10 y la mitad «se transmiten» de S6-11: capturas P2P (otro lote).
  - A-350/A-365 (resultado RandomX del vector de ejemplo): requiere `randomx_native`
    (contenedor de regtest) o computation con el vector de la documentación.
  - La semántica completa de `tx_count` («toda la historia», coinbase incluida):
    fuente de monerod / documentación.
- Evidencia recortada en `resultados/evidencia-rpc/`: `capturas-resumen.json`
  (inventario por método), `capturas-errores.json` (41 errores de las capturas),
  `capturas-paso2.json` (get_version, serie de get_info, tamaños, /get_transactions,
  get_block con txs), `capturas-get_block-altura-0.json` (génesis completo),
  `sonda-vivo-20261218.json` (llamadas en vivo guardadas + cálculos locales) y
  `analisis-lote-rpc.json` (todos los cálculos de este informe). Scripts:
  `verificacion/extraer_capturas_rpc.py`, `verificacion/minar_capturas_rpc2.py`,
  `verificacion/sonda_rpc_m5.py`, `verificacion/analizar_lote_rpc.py`.