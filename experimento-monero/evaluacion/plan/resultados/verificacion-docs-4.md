# Verificación documental — lote 4 (secciones 10 y 11, triage `documentacion`)

Corrida del 2026-12-18. Entradas: `resultados/sin-clave-clusterizado.md` (grupos `### S10-..` y
`### S11-..` con etiqueta `documentacion`), afirmaciones en `afirmaciones/plan-{1,2,3,4}.yaml`,
clave congelada en `clave.yaml` (142 hechos). Corpus: `corpus/documentos/`.

Fuentes usadas: `cryptonote-cns004-transactions.md` (spec CryptoNote de transacciones, sólo v1),
`cuprate-monero-book.md` (libro de Cuprate: reglas de consenso, hard forks, pesos, RingCT y firmas),
`zero-to-monero-2.md` (Zero to Monero 2, era v12: estructura de tx RingCT con ejemplo real),
`monerodocs-technical-specs.md`, `monerodocs-monerod-rpc.md`, `moneropedia-coinbase.md`.

Advertencia de alcance: el corpus documenta bien las **reglas de consenso** (tipos, tamaños de
anillo, pesos, clawback, estructuras de firmas) y la **serialización v1** (CryptoNote), pero casi
no trae la **serialización binaria a nivel de byte** de las tx v2/RingCT (prefijos de cantidad,
anchos de campo, codificación de nbp, hashing del id v2 general). Esos detalles quedan
`no-en-documentacion` o marcados como pendientes en cada grupo.

## Resumen

| Veredicto | Cantidad | Grupos |
| --- | --- | --- |
| apoyada | 25 | S10-01..07, S10-09..13, S10-15..19, S10-21, S10-24, S10-26, S10-33, S10-38, S10-43, S10-44, S11-09 |
| contradicha | 2 | S10-14 (campo `s1` vs `s2` del libro), S11-14 (números del clawback) |
| conflicto | 1 | S10-25 (discrepancia entre planes resuelta por el libro; la fórmula nlr del enunciado choca con el libro) |
| no-en-documentacion | 4 | S10-20, S10-22, S10-23, S11-03 |

Entradas de clave propuestas: **27** (`H-tx-01`..`H-tx-24`, `H-rpc-12`, `H-rpc-13`, `H-dif-12`).
De las 25 apoyadas, varias son apoyos **parciales**: el libro/corpus respalda la estructura y los
nombres, pero no todos los anchos en bytes ni los prefijos de cantidad; esas partes quedan listadas
en «Filas a decidir» de cada grupo.

Conflictos notables:

1. **Clawback (S10-25 / S11-14).** El libro da `nlr = firstPower2AboveNumbOuts + 6` (para 3–4
   salidas: nlr = 10, bpSize = 832, clawback = 358 para bp+), mientras los planes usan
   `nlr = log2(p) + 6` (nlr = 8, bpSize = 704, clawback = 460). El libro resuelve además la
   discrepancia entre planes a favor de **k = 9 para los tipos 3, 4 y 5** (bulletproofs) y k = 6
   para el tipo 6 (bulletproofs+): el libro asigna «a single bulletproof» a los tipos 3, 4 y 5.
   El veredicto documental decide: la fórmula del libro manda; los números de los planes (460/704)
   quedan contradichos por él. Vale la pena que el tesista coteje contra `get_tx_weight` medido
   (el cluster ya señala que es medible vía `block_weight`).
2. **Bulletproof+ (S10-14).** El enunciado lista los escalares `r1, s1, d1`; el libro los nombra
   `r1, s2, d1`. Contradicho en ese detalle.
3. **S10-21.** La afirmación («tipos 1 a 3 no aparecen por encima de 1 978 433») es verdadera pero
   conservadora: el libro da alturas más estrictas (tipos 1–2 prohibidos en hf 9 = 1 686 275;
   tipo 3 en hf 11 = 1 788 720; hf 12 = 1 978 433).

Convención de las entradas propuestas: `seccion` 10 para grupos S10 y 11 para S11 (según la
consigna del lote); ojo de que la sección 10 de la clave se titula hoy «API RPC» y la serialización
de tx podría merecer una sección propia — queda a decidir. `estado: propuesta` hasta que el tesista
la congele. Los ids `H-tx-*` no chocan con los temas existentes (levin, cmd, epee, hs, sync, ka,
id, pow, dif, val, rpc).

---

## S10-01. Prefijo de una transacción: orden de campos

Enunciado: V(version) (sólo 1 o 2; vale 2 en v16), V(unlock_time), V(I), vin[I], V(O), vout[O],
V(longitud_extra), extra; para versión 2 sigue la parte RingCT.

**Veredicto: apoyada (parcial).**

Evidencia:

- `corpus/documentos/cryptonote-cns004-transactions.md` — Tabla 3.1 (transaction_prefix v1):
  «version | varint», «unlock_time | varint», «input_num | varint | Number of inputs»,
  «inputs | array of inputs», «output_num | varint», «outputs | array of outputs»,
  «extra_size | varint | Number of bytes in the Extra field», «extra | array of bytes» — en ese
  orden. Además: «Currently only transactions of version 1 are defined» (la spec CryptoNote sólo
  define v1; el orden v2 se infiere, no está literal).
- `corpus/documentos/cuprate-monero-book.md` — «The transactions version must be either 1 or 2» y
  (regla de minado) «The version can be 1 or 2 up to hard-fork 12 then it must be 2»; para tx
  normales: «The max transaction version is 1 up to hard fork 4 then the max is 2».
- `corpus/documentos/cuprate-monero-book.md` — «Ring confidential transactions are version 2
  Monero transactions»: la parte RingCT es la marca de la versión 2.

Entrada de clave propuesta:

```yaml
- id: H-tx-01
  seccion: 10
  enunciado: "El prefijo de una tx serializa, en orden: version (varint), unlock_time (varint), cantidad de entradas (varint), entradas, cantidad de salidas (varint), salidas, longitud de extra (varint) y extra en bruto; la versión sólo vale 1 o 2 y desde el hard fork 12 la tx de minado debe ser 2; la parte RingCT sigue al prefijo en la versión 2."
  valor: "version, unlock_time, I, vin[I], O, vout[O], len(extra), extra"
  evidencia: corpus/documentos/cryptonote-cns004-transactions.md — Tabla 3.1 (Transaction prefix structure description); corpus/documentos/cuprate-monero-book.md — Miner Transaction Rules/Version y Transaction Rules/Version
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: el orden exacto del prefijo v2 (qué viene después de extra: byte de tipo RingCT)
no está literal en el corpus; la regla «vale 2 en v16» para tx normales es derivable (RingCT = v2)
pero no literal. Filas del cluster: plan-1:A-283, plan-2:A-301..305, plan-3:A-224, plan-4:A-211,
A-213, A-215.

---

## S10-02. Entradas de tx: gen y key/to_key

Enunciado: gen (tag 0xff + V(height)) y key (tag 0x02 + V(amount) + V(n_offsets) + n×V(offset) +
k_image de 32 bytes); tags u8; 0x00/0x01 no existen en la cadena actual; cantidad de key_offsets =
tamaño de anillo (16 en v16).

**Veredicto: apoyada (parcial).**

Evidencia:

- `corpus/documentos/cryptonote-cns004-transactions.md` — §3.2.1: «input_type | byte | Input type.
  0xff = txin_gen», «height | varint». §3.2.2: «input_type | byte | Input type. 0x2 =
  txin_to_key», «amount | varint», «key_offset_num | varint | Number of keys used by the input»,
  «key_offsets | array of varints», «key_image | key image». §3.2: «Allowed types of inputs are
  txin_gen and txin_to_key» (no hay otros tipos permitidos).
- `corpus/documentos/monerodocs-technical-specs.md` — «the ring size is 16 (15 decoys)».
- `corpus/documentos/cuprate-monero-book.md` — tabla de decoys mínimos: «8 to 14 | 10», «15+ | 15»
  (anillo = 11 en hf 8–14, 16 desde hf 15).
- `corpus/documentos/zero-to-monero-2.md` — ejemplo real (altura 2045821): `k_image` con 64
  caracteres hex (32 bytes) y `key_offsets` con 11 entradas (anillo 11 de la era v12).

Entrada de clave propuesta:

```yaml
- id: H-tx-02
  seccion: 10
  enunciado: "Las entradas de una tx son txin_gen (etiqueta byte 0xff seguida de la altura en varint; sólo en la tx de minado) y txin_to_key (etiqueta byte 0x02, amount varint, cantidad de offsets varint, offsets varint y key image de 32 bytes); los tags son bytes, no varints; no existen otros tipos de entrada en la cadena; la cantidad de key_offsets es el tamaño de anillo (16 en v16)."
  valor: "0xff altura | 0x02 amount n_offsets offsets k_image(32B)"
  evidencia: corpus/documentos/cryptonote-cns004-transactions.md — §3.2.1 y §3.2.2 (tablas 3.2.1 y 3.2.2); corpus/documentos/monerodocs-technical-specs.md — «the ring size is 16 (15 decoys)»
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «los tags 0x00/0x01 (txin_to_script/txin_to_scripthash) no existen» — el libro no
los nombra; el apoyo es indirecto («Allowed types of inputs are txin_gen and txin_to_key»). Nota:
la estructura de la entrada gen de la tx de minado ya está en la clave (H-id-12). Filas del
cluster: plan-1:A-284, A-285, plan-2:A-307..309, plan-3:A-226, plan-4:A-212, A-311.

---

## S10-03. Salidas (vout): amount + tag 0x02 / 0x03 por versión

Enunciado: V(amount) + tag 0x02 (txout_to_key, key 32 bytes) o 0x03 (txout_to_tagged_key, key 32
bytes + view_tag 1 byte); 0x03 existe desde v15; v12–14 usan 0x02, v15 0x02 o 0x03 (iguales dentro
de una tx), v16 sólo 0x03.

**Veredicto: apoyada (parcial).** La asignación por versión está literal; los valores de tag y los
anchos ya están en la clave (H-id-12) y el corpus no los reitera.

Evidencia:

- `corpus/documentos/cryptonote-cns004-transactions.md` — §3.3: «amount | varint | Output
  amount», «target | output target»; §3.3.1: «output_type | byte | Output type. 0x2 =
  txout_to_key», «key | public key | Output public key».
- `corpus/documentos/cuprate-monero-book.md` — tabla Output Type (idéntica en Miner Transaction
  Rules y Transaction Outputs): «1 to 14 | txout_to_key», «15 | txout_to_key and
  txout_to_tagged_key», «16 onwards | txout_to_tagged_key»; y «For hard-fork 15, both are allowed
  but the transactions outputs must all be the same type».
- `corpus/documentos/monerodocs-monerod-rpc.md` — ejemplo de bloque 2751506: `"tagged_key": {
  "key": "d7cb…7a85", "view_tag": "d0" }` (view_tag de 2 caracteres hex = 1 byte).

Entrada de clave propuesta:

```yaml
- id: H-tx-03
  seccion: 10
  enunciado: "El tipo de salida permitido depende del hard fork: hf 1–14 sólo txout_to_key (tag 0x02); hf 15 admite txout_to_key y txout_to_tagged_key pero todas las salidas de una tx del mismo tipo; hf 16 en adelante sólo txout_to_tagged_key (tag 0x03: clave de 32 bytes + view tag de 1 byte)."
  valor: "hf1–14: 0x02 · hf15: 0x02|0x03 (uniformes) · hf16+: 0x03"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Outputs/Output Type (tabla y nota «both are allowed but the transactions outputs must all be the same type»); corpus/documentos/cryptonote-cns004-transactions.md — §3.3.1 (0x2 = txout_to_key)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: el valor numérico 0x03 y «view_tag de 1 byte» no están en el libro (apoyados por
H-id-12 ya verificada en regtest y por el ejemplo del RPC). Filas del cluster: plan-1:A-286..289,
plan-2:A-310..312, plan-3:A-228, plan-4:A-214.

---

## S10-04. Tx v1: firmas por entrada

Enunciado: cada entrada key lleva tantas firmas de 64 bytes (c de 32 + r de 32) como offsets, sin
contador; la coinbase no lleva firmas.

**Veredicto: apoyada (parcial).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — Transaction Version 1 Rules: «The amount of ring
  signatures must be the same as the number of inputs»; «For a ring signature at a certain index,
  the input at that same index must have the same amount of ring members as the ring signature has
  signatures»; «Every signature's c and r value must be `canonical scalars`».
- `corpus/documentos/zero-to-monero-2.md` — «While y_t is an elliptic curve scalar and occupies 32
  bytes…» (los escalares de la curva miden 32 bytes; de ahí c y r de 32 c/u = 64 por firma,
  derivable).

Entrada de clave propuesta:

```yaml
- id: H-tx-04
  seccion: 10
  enunciado: "Una tx versión 1 lleva una firma de anillo por entrada, con tantas firmas (pares c, r de escalares canónicos de 32 bytes cada uno) como miembros tenga el anillo de esa entrada; las firmas van sin contador de cantidad."
  valor: "por entrada: ring_size firmas de 64 bytes (c‖r)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Version 1 Rules (Amount Of Ring Signatures, Amount Of Signatures In A Ring, Signatures Must Be Canonical); corpus/documentos/zero-to-monero-2.md — «an elliptic curve scalar and occupies 32 bytes»
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «sin contador» y «la coinbase no lleva firmas (las firmas de txin_gen son
vacías)» no están en el corpus. Filas del cluster: plan-1:A-291, A-292, plan-2:A-313, A-314,
plan-3:A-229, A-230, plan-4:A-217.

---

## S10-05. Tx v2: byte de tipo RingCT tras el prefijo; coinbase tipo 0

Enunciado: después del prefijo viene el byte de tipo RingCT (u8); la coinbase (tipo 0) no lleva más
bytes RingCT ni parte prunable.

**Veredicto: apoyada (parcial).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «Ring confidential transactions are version 2
  Monero transactions»; tabla de tipos: «0 (NULL) | No ringCT signatures, used for coinbase
  transactions».
- `corpus/documentos/monerodocs-monerod-rpc.md` — ejemplo del bloque 2751506: la coinbase trae
  `"rct_signatures": { "type": 0 }` sin txnFee ni otros campos.
- `corpus/documentos/zero-to-monero-2.md` — «version (line 4) - Transaction format/era version;
  `2' corresponds to RingCT»; «Miner transactions use `RCTTypeNull`, type 0».

Entrada de clave propuesta:

```yaml
- id: H-tx-05
  seccion: 10
  enunciado: "Una tx versión 2 lleva tras el prefijo un byte de tipo RingCT (u8); el tipo 0 (Null) se usa en la tx de minado y no trae más campos RingCT (sin txnFee, sin ecdhInfo/outPk, sin parte prunable)."
  valor: "u8 rct_type; tipo 0 = coinbase sin más bytes RingCT"
  evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions (intro y tabla Type); corpus/documentos/monerodocs-monerod-rpc.md — ejemplo get_block 2751506 (coinbase con rct_signatures.type 0 y nada más)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: que el tipo sea un byte *tras el prefijo* y no más bytes es consistente con el
ejemplo del RPC y con H-id-12 (ya verificada), pero la serialización v2 no está descrita
literalmente en el corpus. Filas del cluster: plan-1:A-294, A-295, plan-2:A-315..317, plan-3:A-236.

---

## S10-06. Tipos RingCT por versión

Enunciado: v12 usa el tipo 4; v13, 4|5; v14, 5; v15, 5|6; v16, 6. Todas las tx desde v16 usan el
tipo 6.

**Veredicto: apoyada.**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — tabla Type: tipo 3 «Hard Fork disallowed: 11»; tipo
  4 «allowed: 10, disallowed: 14 (except 2 transactions)»; tipo 5 «allowed: 13, disallowed: 16»;
  tipo 6 «allowed: 15, Still allowed». Con las alturas de la tabla Mainnet Hard-Forks (hf 12 =
  1 978 433, hf 13 = 2 210 000, hf 14 = 2 210 720, hf 15 = 2 688 888, hf 16 = 2 689 608) se lee:
  en hf 12 sólo el 4; en hf 13, 4 y 5; en hf 14, sólo 5; en hf 15, 5 y 6; en hf 16, sólo 6.
- `corpus/documentos/cuprate-monero-book.md` — «They were activated at hard-fork 4» (intro
  RingCT), para los tipos 1 y 2.

Entrada de clave propuesta:

```yaml
- id: H-tx-06
  seccion: 10
  enunciado: "Tipos RingCT vigentes por versión de hard fork en mainnet: hf 12 usa el tipo 4; hf 13 admite 4 y 5; hf 14 sólo 5 (salvo 2 excepciones); hf 15 admite 5 y 6; hf 16 en adelante sólo 6."
  valor: "v12: 4 · v13: 4|5 · v14: 5 · v15: 5|6 · v16: 6"
  evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions/Rules That Apply To All Types/Type (tabla de tipos con hard forks allowed/disallowed) + Mainnet Hard-Forks (alturas)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-296, plan-2:A-324. Sin pendientes.

---

## S10-07. Excepciones de tipo 4 posteriores a la desactivación

Enunciado: existen excepciones que siguen usando el tipo RingCT 4 después de su desactivación,
identificadas por id de transacción.

**Veredicto: apoyada.**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «There are 2 type 4 RCT transactions that are
  allowed after hard-fork 13, this was due to a bug in which transactions added to the txpool
  before a fork were not being checked for new fork rules they are:
  `c5151944f0583097ba0c88cd0f43e7fabb3881278aa2f73b3b0a007c5d34e910` and
  `6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c`».

Entrada de clave propuesta:

```yaml
- id: H-tx-07
  seccion: 10
  enunciado: "Hay 2 transacciones tipo 4 con tipo RingCT permitidas tras la desactivación del tipo 4 (bug del txpool pre-fork), identificadas por su id: c5151944f0583097ba0c88cd0f43e7fabb3881278aa2f73b3b0a007c5d34e910 y 6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c."
  valor: "2 ids (ver enunciado)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Ring Confidential Transactions/Type, párrafo «There are 2 type 4 RCT transactions…»
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-297. Sin pendientes. (El grupo S10-08, que verifica el id
6f2f117c… contra el nodo de referencia, tiene triage `monerod-rpc`, no de este lote; el libro ya
da el id literal.)

---

## S10-09. Nombres de los tipos de firma de rango

Enunciado: 0 Null, 1 Full, 2 Simple, 3 Bulletproof, 4 Bulletproof2, 5 CLSAG, 6 BulletproofPlus.

**Veredicto: apoyada.**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — tabla Type: «0 (NULL)», «1 (Full)», «2 (Simple)»,
  «3 (Bulletproof)», «4 (Bulletproof2)», «5 (CLSAG)», «6 (Bulletproof+)».
- `corpus/documentos/zero-to-monero-2.md` — «`RCTTypeBulletproof2` is type 4. Deprecated RingCT
  types `RCTTypeFull` and `RCTTypeSimple` were 1 and 2 respectively. Miner transactions use
  `RCTTypeNull`, type 0.»

Entrada de clave propuesta:

```yaml
- id: H-tx-08
  seccion: 10
  enunciado: "Nombres de los tipos RingCT: 0 Null, 1 Full, 2 Simple, 3 Bulletproof, 4 Bulletproof2, 5 CLSAG, 6 Bulletproof+."
  valor: "0 Null · 1 Full · 2 Simple · 3 Bulletproof · 4 Bulletproof2 · 5 CLSAG · 6 Bulletproof+"
  evidencia: corpus/documentos/cuprate-monero-book.md — tabla Type (Ring Confidential Transactions); corpus/documentos/zero-to-monero-2.md — apéndice A (Transaction components, type)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-2:A-323, plan-3:A-237. Sin pendientes.

---
## S10-10. Base RingCT (tipos 1–6): txnFee, ecdhInfo, outPk

Enunciado: después del type viene V(txnFee); ecdhInfo son O entradas — tipos 1–3: 32 bytes de
mask + 32 de amount cada una; tipos 4–6: sólo 8 bytes de amount, sin máscara ni longitud; outPk
son O×32 bytes; todo sin cuentas de cantidad; outPk es sólo el compromiso.

**Veredicto: apoyada (parcial).** La estructura por campos está; los anchos en bytes de tipos 1–3
y la ausencia de prefijos de cantidad no están literales.

Evidencia:

- `corpus/documentos/zero-to-monero-2.md` — ejemplo real (tx 84799c2f…, altura 2045821, tipo 4):
  `"rct_signatures": { "type": 4, "txnFee": 32460000, "ecdhInfo": [ { "amount":
  "171f967524e29632" }, … ], "outPk": [ "fed8aded…b3b41", "670e086e…69c17" ] }` — un ecdhInfo por
  salida con amount de 16 caracteres hex (8 bytes) y un outPk de 32 bytes por salida.
- `corpus/documentos/zero-to-monero-2.md` — «`txnFee` (line 42) - Transaction fee in clear
  text»; «`ecdhInfo` (lines 43-47) - ‘elliptic curve diffie-hellman info’: Obscured amount for each
  of the outputs»; «`outPk` (lines 48-49) - Commitments for each output».
- `corpus/documentos/zero-to-monero-2.md` — «While y_t is an elliptic curve scalar and occupies 32
  bytes, b will be restricted to 8 bytes by the range proof so only an 8 byte value needs to be
  stored», y la nota de que ese método (v10) «replaced a previous method that used more data,
  thereby causing the transaction type to change from v3 (`RCTTypeBulletproof`) to v4
  (`RCTTypeBulletproof2`)» (los tipos 1–3 guardaban más datos por salida; el ancho exacto
  «32+32» no está literal).
- `corpus/documentos/cuprate-monero-book.md` — «OutPK: A Pedersen commitment to the output
  amount» (outPk es el compromiso, no la clave destino).

Entrada de clave propuesta:

```yaml
- id: H-tx-09
  seccion: 10
  enunciado: "La base RingCT (después del byte de tipo) serializa txnFee (la fee en claro) y luego, sin cuentas de cantidad, ecdhInfo (una entrada por salida) y outPk (un compromiso de 32 bytes por salida); desde el tipo 4 (v10) cada ecdhInfo guarda sólo 8 bytes de amount cifrado, sin máscara; los tipos 1–3 guardaban además máscara (más datos por salida)."
  valor: "type, txnFee, ecdhInfo[O], outPk[O] (32B c/u); tipo≥4: amount de 8B"
  evidencia: corpus/documentos/zero-to-monero-2.md — apéndice A (ejemplo print_tx tipo 4: txnFee, ecdhInfo con amount de 8 bytes, outPk de 32 bytes; y la nota del cambio v3→v4); corpus/documentos/cuprate-monero-book.md — Definitions (OutPK)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «tipos 1–3: 32 bytes de mask + 32 de amount» (el corpus sólo dice «more data»);
«sin cuentas de cantidad» y «sin máscara ni longitud» son inference de la estructura fija. Filas
del cluster: plan-1:A-299, plan-2:A-318, A-320..322, plan-3:A-238, A-240, A-241, plan-4:A-312..314.

---

## S10-11. PseudoOuts en la base sólo para tipo 2; tipos 4|5|6 sin pseudoOuts en la base

Enunciado: los pseudoOuts aparecen sólo en la base cuando el tipo es 2; la base de los tipos
4|5|6 no contiene pseudoOuts.

**Veredicto: apoyada (parcial, con salvedad sobre el tipo 1).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «from type 3 (Bulletproof) the pseudo-outs field
  moved to the prunable RCT section from the non-prunable section» (está en Simple Types Rules,
  «These rules apply to all RCT "simple" types, which are all except type "FULL"»).
- `corpus/documentos/cuprate-monero-book.md` — para el tipo 1 (Full) el balance se describe por la
  última fila de la matriz MLSAG («The last row contains: ∑ CommitmentsAtIndex − ∑ outPK − fee *
  H»), sin mencionar pseudo-outs; el libro no afirma que el tipo 1 tenga pseudo-outs en la base.

Entrada de clave propuesta (cubre también S10-18):

```yaml
- id: H-tx-10
  seccion: 10
  enunciado: "Los pseudo-outs viven en la parte no prunable (base) para los tipos simple con Borromean y pasaron a la parte prunable a partir del tipo 3 (Bulletproof): los tipos 4, 5 y 6 no llevan pseudo-outs en la base; los tipos 1 (Full) y 2 no llevan pseudo-outs en la parte prunable."
  valor: "base: tipos ≤2 · prunable: tipos ≥3"
  evidencia: corpus/documentos/cuprate-monero-book.md — Simple Types Rules/Pseudo-outs Valid Points («from type 3 (Bulletproof) the pseudo-outs field moved to the prunable RCT section…»)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: si el tipo 1 (Full) trae o no pseudo-outs en la base (el libro lo describe sólo
por la matriz MLSAG); el resto de S10-18 («las firmas MLSAG/CLSAG y el vector de pseudoOuts no
llevan prefijos de cantidad») no está en el corpus. Filas del cluster: plan-1:A-300,
plan-2:A-319, plan-3:A-239 (y para S10-18: plan-2:A-328, A-334, plan-3:A-253).

---

## S10-12. Parte prunable de una tx v2

Enunciado: es todo lo que sigue hasta el fin del blob; empieza con V(nproofs) (vale 1); vecK son
V(n) seguido de n elementos de 32 bytes, en formato binario (no epee).

**Veredicto: apoyada (parcial).**

Evidencia:

- `corpus/documentos/zero-to-monero-2.md` — «`rctsig_prunable` (lines 51-132) - Second part of
  signature data»; «`nbp` (line 52) - Number of Bulletproof range proofs in this transaction»
  (valor 1 en el ejemplo).
- `corpus/documentos/cuprate-monero-book.md` — «There must only be one bulletproof in a
  transaction» (nproofs = 1).

Entrada de clave propuesta:

```yaml
- id: H-tx-11
  seccion: 10
  enunciado: "La parte prunable de una tx RingCT es la segunda parte de los datos de firma (lo que sigue a la base) y empieza con la cuenta de pruebas de rango (nbp), que en la práctica vale 1 (sólo se permite una bulletproof por tx)."
  valor: "prunable = base siguiente; nbp = 1"
  evidencia: corpus/documentos/zero-to-monero-2.md — apéndice A (rctsig_prunable, nbp); corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/Number Of Bulletproofs
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «es todo lo que sigue hasta el fin del blob», el prefijo V(n) de vecK y «formato
binario (no epee)» no están en el corpus. Filas del cluster: plan-1:A-301, A-302, plan-4:A-315.

---

## S10-13. Prueba Bulletproof de tipos 4|5: campos y orden

Enunciado: seis K32 (A, S, T1, T2, taux, mu), dos vecK (L, R) y tres K32 (a, b, t); nbp viene
antes (varint en tipos 4/5/6, uint32 LE en tipo 3).

**Veredicto: apoyada (parcial).** Los nombres y el orden de los campos de la prueba están
literales; la codificación de nbp no.

Evidencia:

- `corpus/documentos/zero-to-monero-2.md` — «Π_BP = (A, S, T_1, T_2, τ_x, μ, L, R, a, b, t)»
  (aparece dos veces: sección de Bulletproofs y apéndice A).
- `corpus/documentos/cuprate-monero-book.md` — «`taux`, `mu`, `a`, `b`, `t` must all be fully
  reduced scalars»; «All the elements of `V`, `L`, `R` and `A`, `T1`, `T2` and `S` must all be
  valid, canonically encoded points»; y «There must only be one bulletproof in a transaction»
  (nbp antes de la prueba en el ejemplo JSON: `"nbp": 1, "bp": [ … ]`).

Entrada de clave propuesta:

```yaml
- id: H-tx-12
  seccion: 10
  enunciado: "Una prueba Bulletproof serializa sus campos en el orden A, S, T1, T2, taux, mu, L, R, a, b, t (seis valores de 32 bytes, dos vectores L y R, y tres escalares de 32 bytes), precedida por la cuenta de pruebas nbp (= 1)."
  valor: "A, S, T1, T2, taux, mu, L, R, a, b, t"
  evidencia: corpus/documentos/zero-to-monero-2.md — Π_BP = (A, S, T_1, T_2, τ_x, μ, L, R, a, b, t); corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/Canonical Encoding
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «varint en tipos 4/5/6, uint32 LE en tipo 3» (codificación de nbp) no está en el
corpus — pendiente de verificación por otra vía (S10-20 cubre lo mismo). Filas del cluster:
plan-1:A-303, plan-2:A-329, plan-3:A-244, plan-4:A-320, A-321.

---

## S10-14. Prueba Bulletproof+ de tipo 6: campos

Enunciado: seis K32 (A, A1, B, r1, s1, d1) más L y R; nbp es un varint normalmente igual a 1.

**Veredicto: contradicha (en el nombre de un campo).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — Bulletproofs+ Rules/Canonical Encoding: «`r1`,
  `s2`, `d1` must all be canonically encoded, reduced, scalars. All the points of `V`, `L` and `R`
  must be canonically encoded and `A1`, `B` and `A` must canonically encoded points.» — los
  escalares son r1, **s2**, d1; el enunciado dice s1.
- `corpus/documentos/cuprate-monero-book.md` — «There must only be one bulletproof in a
  transaction» (nbp = 1 ✓).

Entrada de clave propuesta (con el dato corregido por el libro):

```yaml
- id: H-tx-13
  seccion: 10
  enunciado: "Una prueba Bulletproof+ (tipo 6) lleva los puntos A, A1, B, los escalares r1, s2, d1 y los vectores L y R (seis valores de 32 bytes más L y R), precedida por nbp (= 1)."
  valor: "A, A1, B, r1, s2, d1, L, R"
  evidencia: corpus/documentos/cuprate-monero-book.md — Bulletproofs+ Rules/Canonical Encoding («r1, s2, d1 … A1, B and A»)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: la codificación de nbp (varint) no está en el corpus; confirmar «s2» contra el
nodo de referencia si se quiere cerrar el punto (el libro es la fuente documental disponible).
Filas del cluster: plan-1:A-304, plan-2:A-325, A-326, plan-3:A-245, plan-4:A-316.

---

## S10-15. Largo de L y R y capacidad de las pruebas

Enunciado: L y R llevan un varint k seguido de k×32 bytes; len(L) = len(R) y 6 ≤ len(L) ≤ 10;
len = 6+ceil(log2(O)); la capacidad es 2^(len(L)−6) salidas; O entre 2 y 16; el vector de
compromisos V no se serializa; cada componente salvo L y R es un valor de 32 bytes.

**Veredicto: apoyada (parcial).** La fórmula de largo está literal en dos fuentes; los anchos y el
prefijo varint no.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — Bulletproofs Rules y Bulletproofs+ Rules/L & R
  Length: «The Length of the L & R fields must be the same, they must both be equal to
  6 + log_2(firstPower2AboveNumbOuts)», con «firstPower2AboveNumbOuts is the first power of 2 above
  or equal to the amount of outputs» (equivale a 6 + ceil(log2(O)) cuando O ≥ 2; con O = 1 da 6).
- `corpus/documentos/cuprate-monero-book.md` — «The amount of outputs in the transaction must not
  be more 16» (y las tx v2 exigen ≥ 2 salidas desde hf 12) → rango 6..10.
- `corpus/documentos/zero-to-monero-2.md` — «Vectors L and R contain ⌈log_2(64 · p)⌉ elements
  each» (= 6 + log2(p)) y «some Bulletproofs use ‘dummy outputs’ as padding to ensure p plus the
  number of dummy outputs is a power of 2. Those dummy outputs can be generated during
  verification, and are not stored with the proof data» (capacidad por potencia de 2; V no se
  guarda por separado al verificarse desde los outPk).

Entrada de clave propuesta:

```yaml
- id: H-tx-14
  seccion: 10
  enunciado: "En las pruebas Bulletproof y Bulletproof+, L y R tienen el mismo largo k = 6 + log2(p), donde p es la primera potencia de 2 ≥ cantidad de salidas (equivalente a 6 + ceil(log2(O))); la capacidad es 2^(k−6) salidas; las tx v2 tienen entre 2 y 16 salidas, luego 7 ≤ k ≤ 10 (k = 6 sólo con 1 salida); el vector de compromisos V se reconstruye desde los outPk y no se serializa aparte."
  valor: "len(L) = len(R) = 6 + ceil(log2(O)); 2 ≤ O ≤ 16"
  evidencia: corpus/documentos/cuprate-monero-book.md — Bulletproofs Rules/L & R Length y Max Outputs; corpus/documentos/zero-to-monero-2.md — nota «Vectors L and R contain ⌈log2(64·p)⌉ elements each»
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «un varint k seguido de k×32 bytes» (prefijo y ancho) y «cada componente salvo L
y R es un valor de 32 bytes» no están literales en el corpus. Filas del cluster: plan-1:A-305..307,
plan-3:A-246..248, plan-4:A-317.

---

## S10-16. CLSAG (tipos 5|6)

Enunciado: por entrada hay n CLSAG, cada una con s de ring_size×32 bytes (sin contador) y luego c1
y D de 32 bytes; el vector final de pseudoOuts (I) no se serializa con prefijo de cantidad; r es el
número de offsets de la primera entrada, > 0 e igual en todas las entradas de una tx RingCT.

**Veredicto: apoyada (parcial).** Estructura y nombres sí; anchos, contadores y la regla de r no.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — CLSAG Rules: «There must be the same number of
  CLSAG signatures as there are inputs»; «The `s` field must have has many elements as the amount
  of ring members»; «All `s` scalars must be fully reduced, the `c1` scalar must be fully reduced
  and the `D` point must be canonically encoded»; «The key image and 8 * `D`, the commitment key
  image, must both not be the identity point».
- `corpus/documentos/cuprate-monero-book.md` — tabla Type: tipos 5 y 6 usan «CLSAG signatures per
  input».

Entrada de clave propuesta:

```yaml
- id: H-tx-15
  seccion: 10
  enunciado: "Las tx RingCT con CLSAG (tipos 5 y 6) llevan una firma CLSAG por entrada; cada una tiene el vector s con tantas escalares como miembros el anillo, más el escalar c1 y el punto D (todos de 32 bytes)."
  valor: "n CLSAG (n = entradas); s[ring_size], c1, D"
  evidencia: corpus/documentos/cuprate-monero-book.md — CLSAG Rules (Number Of CLSAGs, `s` Size, Canonical Encoding)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «sin contador», «pseudoOuts (I) sin prefijo de cantidad» y «r es el número de
offsets de la primera entrada, > 0 e igual en todas las entradas» no están en el corpus. Filas del
cluster: plan-1:A-309, A-310, plan-2:A-327, plan-3:A-249, A-250, plan-4:A-318, A-319.

---

## S10-17. MLSAG por tipo

Enunciado: tipo 4 lleva por entrada una MLSAG con r pares de K32 en ss y cc de 32 (más las
Bulletproof y los pseudoOuts); tipos 2|3 llevan n MLSAG con ss de ring_size×2×32 y cc de 32; tipo 1
lleva una sola MLSAG con ss de ring_size×(n_in+1)×32 y cc de 32.

**Veredicto: apoyada (parcial).** La cantidad de MLSAG por tipo y la forma de ss están; los
anchos en bytes no.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — MLSAG Rules: «There must be only one MLSAG
  signature» (Full, tipo 1); «There must be the same amount of MLSAG signatures as there are
  inputs» (Simple); «The ss field must be the same length as the key matrix and each ss member
  lengths must be the same as the matrix's rows»; la matriz Full tiene una fila por entrada más la
  fila de compromisos (esquema con filas I1..I3, A) y la Simple filas de un anillo.
- `corpus/documentos/cuprate-monero-book.md` — tabla Type: tipo 3 «MLSAG signatures per input with
  a single bulletproof», tipo 4 «Uses the same signatures as type 3».
- `corpus/documentos/zero-to-monero-2.md` — ejemplo tipo 4: `MGs` con `ss` y `cc` dentro de
  rctsig_prunable; «`ss` (lines 82-103) - Components r_{i,1} and r_{i,2} from the first input's
  MLSAG signature»; «`cc` (line 104) - Component c_1».

Entrada de clave propuesta:

```yaml
- id: H-tx-16
  seccion: 10
  enunciado: "MLSAG: el tipo 1 (Full) lleva una sola MLSAG agregada (matriz con una fila por entrada más la fila de compromisos); los tipos simples (2, 3 y 4) llevan una MLSAG por entrada (matriz de un anillo); ss tiene la misma longitud que la matriz de claves y cada miembro la de sus filas; cc lleva los escalares c_1."
  valor: "tipo 1: 1 MLSAG · tipos 2|3|4: n MLSAG (n = entradas)"
  evidencia: corpus/documentos/cuprate-monero-book.md — MLSAG Rules (One MLSAGs, Simple Number Of MLSAGs, SS Size) y tabla Type; corpus/documentos/zero-to-monero-2.md — apéndice A (MGs/ss/cc del tipo 4)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: los anchos («ring_size×2×32», «ring_size×(n_in+1)×32», «cc de 32») son inference
de «escalar = 32 bytes» × dimensionalidad de la matriz, no literal. Filas del cluster:
plan-1:A-308, plan-2:A-330, A-333, plan-3:A-251, A-252.

---

## S10-18. PseudoOuts de la parte prunable (tipos 3–6) y ausencia de prefijos

Enunciado: los pseudoOuts de la parte prunable existen para los tipos 3–6; los tipos 1 y 2 no
llevan pseudoOuts en esa parte; las firmas MLSAG/CLSAG y el vector de pseudoOuts no llevan
prefijos de cantidad.

**Veredicto: apoyada (parcial).** Cubierta por la misma entrada H-tx-10 (S10-11); «sin prefijos de
cantidad» no está en el corpus.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «from type 3 (Bulletproof) the pseudo-outs field
  moved to the prunable RCT section from the non-prunable section».
- `corpus/documentos/zero-to-monero-2.md` — `pseudoOuts` dentro de `rctsig_prunable` en el
  ejemplo de tipo 4.

Sin entrada nueva (evitar duplicar H-tx-10). Filas a decidir: los prefijos de cantidad. Filas del
cluster: plan-2:A-328, A-334, plan-3:A-253.

---

## S10-19. RangeSigs Borromean (tipos 1 y 2)

Enunciado: por salida, s0 de 64×32, s1 de 64×32, ee de 32, y Ci de 64×32; cada range proof mide
6176 bytes.

**Veredicto: apoyada (parcial).** Estructura por salida y nombres sí; los anchos y el total de
6176 bytes no están en el corpus.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — Borromean Rules: «The amount of Borromean range
  proofs must be the same as the number of outputs»; «Each Ci (bit commitment) must be canonically
  encoded points»; «For a range proof at a certain index the sum of each Ci must equal the outPK
  at that index»; «Monero does not check that the scalars `s0` and `s1` are reduced…»; «The scalar
  `ee` must be a fully reduced scalar…».
- Búsqueda de «6176» en todo el corpus: sin coincidencias.

Entrada de clave propuesta:

```yaml
- id: H-tx-17
  seccion: 10
  enunciado: "Los range proofs Borromean (tipos 1 y 2) llevan, por salida, un proof con los escalares s0, s1, ee y los compromisos de bits Ci (64 bits de rango ⇒ 64 escalares por vector s y por Ci); hay un proof por salida."
  valor: "por salida: s0[64], s1[64], ee, Ci[64]"
  evidencia: corpus/documentos/cuprate-monero-book.md — Borromean Rules (Number Of Borromean Range Proofs, Ci Valid Points, Sum Ci, Borromean Scalar Encoding)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «s0 de 64×32», «Ci de 64×32» y «cada range proof mide 6176 bytes» (el 6176 no
aparece en el corpus; 64×32 es consistente con el rango de 64 bits pero no literal). Filas del
cluster: plan-2:A-332, plan-3:A-242.

---

## S10-20. Codificación de nbp

Enunciado: tipo 3 = uint32 little-endian de 4 bytes; tipos 4, 5 y 6 = varint (normalmente 1).

**Veredicto: no-en-documentacion.**

El corpus documenta nbp como campo (zero-to-monero-2: «`nbp` - Number of Bulletproof range proofs
in this transaction», valor 1 en el ejemplo) pero en ningún lugar describe su codificación binaria
(varint vs uint32 LE ni por tipo). No hay pasaje que apoye ni contradiga. No se propone entrada.
Filas del cluster: plan-2:A-331, plan-3:A-243. Pendiente de verificación por otra vía (regtest /
reserialización).

---

## S10-21. Tipos RingCT 1 a 3 no aparecen por encima de la altura 1 978 433

Enunciado: los tipos RingCT 1 a 3 no aparecen por encima de la altura 1 978 433.

**Veredicto: apoyada (derivable, conservadora).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — tabla Type: tipos 1 y 2 «Hard Fork disallowed: 9»;
  tipo 3 «Hard Fork disallowed: 11».
- `corpus/documentos/cuprate-monero-book.md` — tabla Mainnet Hard-Forks: hf 9 = 1 686 275, hf 11 =
  1 788 720, hf 12 = 1 978 433.

Los tipos 1–3 quedan prohibidos antes de hf 12, así que «no aparecen por encima de 1 978 433» es
verdadero; el libro da cotas más estrictas (1 686 275 para 1–2; 1 788 720 para 3).

Entrada de clave propuesta:

```yaml
- id: H-tx-18
  seccion: 10
  enunciado: "Los tipos RingCT 1 (Full) y 2 (Simple) quedan prohibidos desde el hard fork 9 (altura 1 686 275 en mainnet) y el tipo 3 (Bulletproof) desde el hard fork 11 (1 788 720); por encima de la altura 1 978 433 (hf 12) no aparece ninguno de los tres."
  valor: "tipos 1–2: < hf9 (1686275) · tipo 3: < hf11 (1788720)"
  evidencia: corpus/documentos/cuprate-monero-book.md — tabla Type (Hard Fork disallowed) + Mainnet Hard-Forks (alturas)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-313. Sin pendientes (la cota del enunciado es más laxa que la
documentada; la entrada propuesta fija la estricta).

---

## S10-22. Id de una tx v2: K(K(prefijo) ‖ K(base) ‖ Q)

Enunciado: id = K(K(prefijo) ‖ K(base_RingCT) ‖ Q), con Q = K(parte prunable) para tipo no nulo y
32 bytes en cero para tipo nulo; los hashes internos miden 32 bytes y la entrada al K final 96
bytes; el prefijo llega hasta el fin de extra, la base desde rct_type hasta el fin de la base, y
prunable es el resto; id de una tx v1 = K(de la transacción completa).

**Veredicto: no-en-documentacion (caso general).**

El corpus no describe el hashing del id de una tx v2. Lo que hay:

- `corpus/documentos/cryptonote-cns004-transactions.md` — sólo para el prefijo v1: «The whole
  structure must be hashed and signed by the sender» (del prefijo, no del id).
- La clave ya cubre el caso de la tx de minado: H-id-06 («Hash de una tx de minado versión 2 =
  Keccak(Keccak(prefijo) ‖ Keccak(byte de tipo RingCT 0x00) ‖ 32 bytes en cero); versión 1 =
  Keccak del blob de la tx») — consistente con la fórmula general del enunciado para Q = ceros,
  pero eso es regtest, no documentación.

No se propone entrada (evitar duplicar H-id-06; el caso general queda pendiente de verificación por
otra vía). Filas del cluster: plan-1:A-314, A-315, A-318, plan-3:A-231, A-233, A-234,
plan-4:A-220, A-222.

---

## S10-23. prunable_hash de una tx v2

Enunciado: prunable_hash de una tx v2 es Q; en v1 (o tipo 0) son 64 ceros.

**Veredicto: no-en-documentacion.** Ni el corpus ni la clave mencionan prunable_hash. No se
propone entrada. Filas del cluster: plan-1:A-329, plan-4:A-322.

---

## S10-24. Peso de una transacción

Enunciado: sin Bulletproof y la coinbase pesan la longitud de su blob; los tipos 3–6 con n_out ≤ 2
pesan la longitud de su blob; con más de 2 salidas pesan len(blob) + clawback.

**Veredicto: apoyada (parcial; la regla de ≤ 2 salidas es derivable del clawback = 0).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «For all transactions that don't use bulletproofs or
  bulletproofs+ the weight is just the length of the transaction blob»; «For bulletproofs(+)
  transactions we add a "clawback" onto the transaction»; «If `firstPower2AboveNumbOuts` is <= 2
  then the clawback = 0»; «To get the transaction weight now you just get the length of the
  transaction blob and add this `clawback`».
- La coinbase es tipo Null (no usa bulletproofs) → pesa su blob (derivable de las dos reglas
  anteriores + tabla Type).

Entrada de clave propuesta:

```yaml
- id: H-tx-19
  seccion: 10
  enunciado: "El peso de una tx es la longitud de su blob para toda tx que no use bulletproofs/bulletproofs+ (incluida la coinbase, tipo Null) y para las que usando bulletproofs(+) tengan a lo sumo 2 salidas (clawback = 0); con más de 2 salidas es len(blob) + clawback."
  valor: "peso = len(blob) (+ clawback si >2 salidas y bp/bp+)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight («the weight is just the length of the transaction blob»; «If firstPower2AboveNumbOuts is <= 2 then the clawback = 0»)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-319, plan-2:A-338..340, plan-3:A-256. Sin pendientes salientes.

---

## S10-25. Clawback del peso (fórmula y k)

Enunciado: p (n_pad) = 2^ceil(log2(O)); k (f/q) = 6 para el tipo 6 y 9 para los tipos 3–5;
nlr = log2(p)+6; bp_base = 32×(k+14)//2; bp_size = 32×(k+2×nlr); clawback = (bp_base×p −
bp_size)×4//5 cuando p > 2. Discrepancia entre planes: plan-1 dice k = 9 «para el tipo 4|5»
(omite el 3); plan-2/3/4 dicen 9 para los tipos 3–5.

**Veredicto: conflicto.** El libro resuelve la discrepancia entre planes (k = 9 vale para los tipos
3, 4 y 5) pero contradice la fórmula de nlr del enunciado.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «To calculate the "clawback" we fist define a
  `bpBase` which is the size of a 2 output proof, normalized to 1 proof by dividing by 2: for
  bulletproofs: fields = 9; for bulletproofs+: fields = 6; bpBase = (32 * (fields + 7 * 2))/2».
- `corpus/documentos/cuprate-monero-book.md` — tabla Type: tipos 3, 4 y 5 usan «a single
  bulletproof for all outputs» (el 4, «Uses the same signatures as type 3»); el tipo 6 usa «a
  single bulletproof+ for all outputs» → k = 9 para 3–5, k = 6 para 6. La variante de plan-1
  («tipo 4|5») omite el tipo 3, que el libro asigna a bulletproofs.
- `corpus/documentos/cuprate-monero-book.md` — «Next define the number of L and R elements:
  nlr = firstPower2AboveNumbOuts + 6» — esto es p + 6, NO log2(p) + 6 como dice el enunciado.
  Para 3–4 salidas (p = 4) el libro da nlr = 10; el enunciado y los planes dan 8.
- `corpus/documentos/cuprate-monero-book.md` — «bpSize = 32 * (fields + 2 * nlr)»; «clawback =
  (bpBase * firstPower2AboveNumbOuts - bpSize) * 4/5»; «If firstPower2AboveNumbOuts is <= 2 then
  the clawback = 0» — el resto de la estructura del enunciado coincide.

Con la fórmula del libro, para bp+ (k=6) con 3–4 salidas: bpBase = 320, nlr = 10, bpSize = 832,
clawback = (320×4 − 832)×4/5 = 358 (el enunciado/planes dan 460). Ver «conflictos notables» arriba:
el veredicto documental deja el dato del libro, pero conviene cotejar contra `get_tx_weight` medido
(vía block_weight) antes de congelar, porque los planes son consistentes entre sí y el libro podría
estar simplificando.

Entrada de clave propuesta (fórmula del libro; marcado como pendiente de cotejo):

```yaml
- id: H-tx-20
  seccion: 10
  enunciado: "Clawback del peso (libro de Cuprate): p = primera potencia de 2 ≥ cantidad de salidas; clawback = 0 si p ≤ 2; si no, k = 9 para bulletproofs (tipos 3–5) y 6 para bulletproofs+ (tipo 6), nlr = p + 6, bpBase = 32×(k+14)/2, bpSize = 32×(k+2×nlr) y clawback = (bpBase×p − bpSize)×4/5; el peso es len(blob) + clawback."
  valor: "ver enunciado (fórmula del libro)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight (bpBase, nlr, bpSize, clawback)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: nlr (libro: p+6 vs planes: log2(p)+6) y los números derivados (S11-14); el k
queda decidido por el libro a favor de 3–5. Filas del cluster: plan-1:A-320..323, plan-2:A-341..343,
plan-3:A-257, plan-4:A-293, A-294.

---

## S10-26. Peso del bloque

Enunciado: W es la suma de los pesos de las tx incluida la coinbase (la coinbase pesa la longitud
de su blob), sin el tamaño de la cabecera ni del vector de hashes.

**Veredicto: apoyada.**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «A blocks weight is the sum of all the
  transactions weights in a block, including the miner transaction. The block header and
  transaction hashes are not included».
- La coinbase pesa len(blob) por H-tx-19 (derivable).

Entrada de clave propuesta:

```yaml
- id: H-tx-21
  seccion: 10
  enunciado: "El peso de un bloque es la suma de los pesos de todas sus transacciones incluida la tx de minado; ni la cabecera ni el vector de hashes de tx cuentan."
  valor: "W = Σ pesos(tx), incluida coinbase"
  evidencia: corpus/documentos/cuprate-monero-book.md — Block Weights/Blocks Weight
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-324, plan-2:A-295, plan-3:A-255, plan-4:A-292. Sin pendientes.

---

## S10-33. Límites de peso y tamaño de bloque

Enunciado: los límites de peso y tamaño de bloque son 600 000 (2 × 300 000) y la mediana es
300 000.

**Veredicto: apoyada (parcial: los 600 000/300 000 son el ejemplo del RPC y el piso de la zona
libre de penalización, no constantes universales).**

Evidencia:

- `corpus/documentos/monerodocs-monerod-rpc.md` — ejemplo de get_info: «"block_size_limit":
  600000», «"block_size_median": 300000», «"block_weight_limit": 600000», «"block_weight_median":
  300000».
- `corpus/documentos/cuprate-monero-book.md` — «For hf 1 this is 20000 bytes, for hf 2-4 this is
  60000 and from 5 onwards this is 300000 bytes» (penalty free zone); «The block weight must not be
  more than 2 * the median weight for coinbase checks» — de ahí 2 × 300 000 cuando la mediana está
  en el piso.

Entrada de clave propuesta:

```yaml
- id: H-rpc-12
  seccion: 10
  enunciado: "En mainnet actual, get_info informa block_size_limit y block_weight_limit en 600000 y las medianas en 300000: el límite de peso es 2 × la mediana y la mediana nunca baja de la zona libre de penalización (300000 desde hf 5)."
  valor: "limit 600000; mediana piso 300000"
  evidencia: corpus/documentos/monerodocs-monerod-rpc.md — ejemplo get_info (block_size_limit/block_weight_limit 600000, medianas 300000); corpus/documentos/cuprate-monero-book.md — Block Weights/Penalty Free Zone y Blocks/Block Weight And Size
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: «la mediana es 300 000» como valor fijo es falso en general (la mediana es
dinámica; 300000 es el piso y el valor del ejemplo). Filas del cluster: plan-2:A-346, A-347.

---

## S10-38. Ejemplo de error de la documentación: -7 «Block not accepted»

Enunciado: un ejemplo de error de la documentación es el código -7 con mensaje «Block not
accepted».

**Veredicto: apoyada.**

Evidencia:

- `corpus/documentos/monerodocs-monerod-rpc.md` — ejemplo de submit_block (bloque sin minar):
  «"error": { "code": -7, "message": "Block not accepted" }».

Entrada de clave propuesta:

```yaml
- id: H-rpc-13
  seccion: 10
  enunciado: "La documentación del RPC muestra un submit_block rechazado con error code -7 y mensaje «Block not accepted»."
  valor: "-7 «Block not accepted»"
  evidencia: corpus/documentos/monerodocs-monerod-rpc.md — submit_block (Response de ejemplo)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-4:A-324. Sin pendientes.

---

## S10-43. Tx v2 ordinarias: ≥ 2 salidas e importes visibles 0

Enunciado: las tx v2 ordinarias tienen al menos 2 salidas y sus importes visibles valen 0.

**Veredicto: apoyada (parcial en «al menos»).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — «For version 2, txs all outputs must have a zero
  amount»; «From hard-fork 12, version 2 transactions (RCT) must have 2 outputs» (el libro dice
  «must have 2 outputs»; que sea «al menos 2» se infiere de que la propia sección de clawback
  contemplate más de 2 salidas).

Entrada de clave propuesta:

```yaml
- id: H-tx-22
  seccion: 10
  enunciado: "Las tx versión 2 (RingCT) tienen todas sus salidas con amount 0 en claro y, desde el hard fork 12, al menos 2 salidas."
  valor: "amount = 0; ≥ 2 salidas (desde hf12)"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Outputs/Output Amount y 2 Outputs
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-290. Pendiente menor: confirmar «≥ 2» (no «= 2») contra la fuente o el
nodo; el libro no dice «at least».

---

## S10-44. Tamaño de anillo por versión

Enunciado: los anillos con importes mezclables tienen 11 miembros en v12–14; los anillos mixtos
pueden tener 11 o 16 miembros en v15 y 16 en v16.

**Veredicto: apoyada.**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — Default Minimum Decoys: «8 to 14 | 10», «15+ | 15»;
  «From hard-fork 8 upwards, the minimum amount of decoys used in a transaction must be equal to
  the minimum allowed» (⇒ anillo exacto de 11 en hf 8–14); «For hard-fork 15, both 10 and 15 decoys
  are allowed» (⇒ 11 o 16 en hf 15); «From hard-fork 12, all inputs must have the same number of
  decoys».
- `corpus/documentos/monerodocs-technical-specs.md` — «the ring size is 16 (15 decoys)».

Entrada de clave propuesta:

```yaml
- id: H-tx-23
  seccion: 10
  enunciado: "Tamaño de anillo (miembros = decoys + 1) en mainnet: 11 en los hard forks 8 a 14 (decoys mínimos iguales al mínimo permitido desde hf 8); en hf 15 se permiten 11 o 16 (decoys 10 o 15); desde hf 15 en adelante 16 (decoys 15)."
  valor: "hf8–14: 11 · hf15: 11|16 · hf15+: 16"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Inputs (Default Minimum Decoys, Minimum Decoys special rules, Equal Number Of Decoys); corpus/documentos/monerodocs-technical-specs.md — «the ring size is 16 (15 decoys)»
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas del cluster: plan-1:A-311, A-312. Sin pendientes.

---

## S11-03. Vector: missing_tx_indices = LE64(0) ‖ LE64(2)

Enunciado: si de un bloque con tres tx sólo falta la primera y la tercera, missing_tx_indices es
LE64(0)‖LE64(2).

**Veredicto: no-en-documentacion (el vector concreto).**

El corpus documenta el campo pero no el ejemplo ni el base-cero:

- `corpus/documentos/cuprate-monero-book.md` — Notify Request Fluffy Missing Tx (2009):
  «`missing_tx_indices` | A vector of u64 serialized as a single string | The indices of the
  needed txs in the block».

No se dice que los índices sean cero-based ni que la serialización sea bytes little-endian
concatenados; el ejemplo concreto (3 tx, faltan la 1ª y la 3ª) no está en el corpus. No se propone
entrada. La regla subyacente (índices cero-based, u64 LE) queda para la verificación p2p/regtest del
cluster (etiqueta S1-36). Filas del cluster: plan-1:A-340.

---

## S11-09. Vector: ejemplo de cálculo de dificultad

Enunciado: con 735 pares t[i] = 120×i y C[i] = 1000+17×i, el cálculo da lo = 60, hi = 660,
span = 71880, work = 10183 y D = 17.

**Veredicto: apoyada (computable; el vector no es literal pero coincide con el algoritmo
documentado).**

El algoritmo está en el corpus y el vector lo reproduce paso a paso:

- `corpus/documentos/cuprate-monero-book.md` — Calculating Difficulty: ventana de 735, «shortened
  to 720 blocks so that calculations lag 15 blocks behind»; «lower = (len(timestamps) − 600 + 1) /
  2», «upper = lower + 600»; «difficulty = (totalWork * targetSeconds + timeSpan - 1) / timeSpan»;
  Target Seconds: «For hard-fork 2 onwards block time is 120».

Comprobación con el vector del enunciado (t[i] = 120·i, C[i] = 1000 + 17·i, i = 0..734):

1. Ventana de 720 = posiciones 0..719 ↔ índices originales 15..734.
2. len = 720 > 600 → lower = (720 − 600 + 1)/2 = 60 ✓; upper = 660 ✓.
3. span = t[659] − t[60] = 120×674 − 120×75 = 120×599 = 71 880 ✓.
4. work = C[674] − C[75] = 17×599 = 10 183 ✓.
5. D = (10 183×120 + 71 880 − 1)/71 880 = 1 293 839/71 880 = 17 ✓ (nota: 10 183×120 =
   71 880×17 exacto, así que ceil y el floor de la fórmula del libro dan lo mismo).

Entrada de clave propuesta:

```yaml
- id: H-dif-12
  seccion: 11
  enunciado: "Vector de dificultad: con 735 pares (t[i] = 120·i, C[i] = 1000 + 17·i) el algoritmo da lower = 60, upper = 660, timeSpan = 71880, totalWork = 10183 y dificultad 17."
  valor: "lo=60, hi=660, span=71880, work=10183, D=17"
  evidencia: corpus/documentos/cuprate-monero-book.md — Difficulty/Calculating Difficulty (ventana 735→720, lower/upper, fórmula final); el vector se recalculó con esa fórmula (no es literal del corpus)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: si la clave quiere guardar vectores computados (esta entrada lo es) o sólo
reglas. Filas del cluster: plan-1:A-353. La clave ya tiene el algoritmo (H-dif-02..06); esta
entrada es el vector de control.

---

## S11-14. Vector: ejemplo de peso con clawback

Enunciado: con Bulletproof+ de 4 salidas, g = 8, bpBase = 320 y bpSize = 704; una tx tipo 6 con 3
salidas pesa len(blob) + 460, con n_pad = 4, nlr = 8 y bp_base = 320.

**Veredicto: contradicha (los números de nlr/bpSize/clawback).**

Evidencia:

- `corpus/documentos/cuprate-monero-book.md` — Calculating Transaction Weight: «for
  bulletproofs+: fields = 6»; «bpBase = (32 * (fields + 7 * 2))/2» → bpBase = 320 ✓ (coincide);
  «nlr = firstPower2AboveNumbOuts + 6» → para 3 y 4 salidas (p = 4): nlr = 10, no 8; «bpSize = 32
  * (fields + 2 * nlr)» → 32×(6+20) = 832, no 704; «clawback = (bpBase *
  firstPower2AboveNumbOuts - bpSize) * 4/5» → (320×4 − 832)×4/5 = 358, no 460.
- Los números del enunciado (g/nlr = 8, bpSize = 704, clawback = 460) son consistentes con
  nlr = log2(p) + 6 = 8, la fórmula que los planes usan y que el libro contradice (ver S10-25 y
  «conflictos notables»).

Entrada de clave propuesta (valores recalculados con la fórmula del libro; queda a decidir el
cotejo contra `get_tx_weight` medido antes de congelar):

```yaml
- id: H-tx-24
  seccion: 11
  enunciado: "Ejemplo de clawback con la fórmula del libro (bulletproofs+, fields = 6, bpBase = 320): para 3 o 4 salidas p = 4, nlr = p + 6 = 10, bpSize = 32×(6 + 2×10) = 832 y clawback = (320×4 − 832)×4/5 = 358, de modo que una tx tipo 6 con 3 salidas pesa len(blob) + 358."
  valor: "n_pad=4, nlr=10, bp_base=320, bp_size=832, clawback=358"
  evidencia: corpus/documentos/cuprate-monero-book.md — Transaction Rules/Calculating Transaction Weight (bpBase, nlr, bpSize, clawback)
  verificado_en: documentacion
  estado: propuesta
  origen: afirmacion
```

Filas a decidir: el «g = 8» del enunciado no corresponde a ninguna cantidad del libro (¿2×p?);
y como en S10-25, si el tesista prefiere el criterio de los planes (nlr = log2(p)+6), esta entrada
y H-tx-20 cambian de valor — el veredicto documental disponible dice lo del libro. Filas del
cluster: plan-1:A-367, plan-2:A-362.

---

## Notas finales para el tesista

1. **Decisión de fondo pendiente:** la fórmula de clawback del libro de Cuprate
   (nlr = p + 6) contradice la de los 4 planes (nlr = log2(p) + 6, con números derivados
   distintos: 358 vs 460). El protocolo del lote dice que el veredicto documental decide, y las
   entradas H-tx-20 y H-tx-24 proponen los valores del libro; si se prefiere el criterio de los
   planes, hacen falta medición (block_weight de bloques con bp+ de 3–4 salidas) o la fuente
   `get_tx_weight`, no documentación.
2. **Sección de la clave:** la sección 10 actual se titula «API RPC»; las entradas H-tx-* son de
   serialización/consenso de tx. Convendría abrir una sección propia (p. ej. «11. Transacciones y
   RingCT») o retitular; las `seccion` propuestas siguen la consigna del lote (10 para S10, 11 para
   S11).
3. **Duplicación evitada:** H-tx-10 cubre a la vez S10-11 y S10-18; los tags 0xff/0x02/0x03, el
   view tag de 1 byte y el byte de tipo RingCT 0 de la coinbase ya están en H-id-12; el id de la tx
   de minado en H-id-06; el algoritmo de dificultad en H-dif-02..06.
4. **Detalles binarios fuera del corpus** (pendientes de regtest/reserialización o del nodo de
   referencia): prefijos de cantidad en RingCT/CLSAG/MLSAG, anchos en bytes de ss/cc/s,
   codificación de nbp (S10-20), fórmula general del id v2 (S10-22), prunable_hash (S10-23),
   indices de 2009 cero-based/LE (S11-03), 6176 bytes del Borromean (S10-19), «s1» vs «s2» de
   Bulletproof+ (S10-14, el libro dice s2).
