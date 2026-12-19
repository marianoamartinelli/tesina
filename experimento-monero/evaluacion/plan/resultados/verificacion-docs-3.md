# Verificación documental — lote docs-3 (sección 9, triage `documentacion`)

Paso 5 del procedimiento de evaluación de planes (M5). Lote: los 18 grupos de la sección 9
de `resultados/sin-clave-clusterizado.md` con triage `documentacion`: S9-03, S9-04, S9-06,
S9-07, S9-08, S9-09, S9-10, S9-11, S9-12, S9-13, S9-15, S9-16, S9-23, S9-24, S9-25, S9-26,
S9-27, S9-29. Fecha de verificación: 2026-12-18. Corpus: `experimento-monero/corpus/documentos/`
(captura 2026-12-01, `corpus/manifest.md`).

No se modificaron `clave.yaml`, `juicios/`, `planes/` ni `afirmaciones/`. Las entradas de
clave propuestas quedan a decisión del tesista; ninguna duplica un id ni un hecho ya congelado
(chequeado contra los 142 hechos de la clave: temas existentes `levin`, `cmd`, `epee`, `hs`,
`ka`, `sync`, `id`, `pow`, `dif`, `val`, `rpc`).

## Fuentes suplementarias (fuera del corpus, marcadas como tales)

Para desambiguar tres puntos el libro de Cuprate remite a fuente de monerod; se consultó el
permalink que el propio libro cita (commit `eac1b86b` de `monero-project/monero`):
`src/cryptonote_core/blockchain.cpp`, `src/cryptonote_basic/cryptonote_basic_impl.cpp`,
`src/cryptonote_basic/cryptonote_format_utils.cpp`, `src/cryptonote_config.h`. Esta evidencia
NO es corpus y no se usa como `evidencia:` de las entradas de clave; solo se cita en notas
explícitas para resolver ambigüedades (dirección de la desigualdad coinbase en S9-11, fuente
del reloj en S9-24, aritmética entera de pesos en S9-10, tabla de importes descompuestos en
S9-06). El libro de Cuprate es la autoridad del corpus en cada caso.

## Resumen

| Veredicto | Grupos |
|---|---|
| `apoyada` | 15 (S9-04, -06, -07, -08, -09, -10, -11, -12, -13, -15, -16, -23, -25, -27, -29) |
| `contradicha` | 1 (S9-24) |
| `conflicto` | 0 |
| `no-en-documentacion` | 2 (S9-03, S9-26) |

Entradas de clave propuestas: 14 (una por grupo apoyada, salvo S9-16 y S9-27 que se pliegan a
hechos ya propuestos/existentes, y S9-11 que se divide en dos). Ningún grupo del lote tenía
marca `discrepancia` entre planes; los conflictos internos detectados se señalan en cada sección.

Hallajes que el tesista debería mirar primero:

1. **S9-24 contradicha**: el libro fija el límite de timestamp futuro del bloque en
   «current UNIX time + 2 hours» (reloj local), no en datos de la cadena; el cambio «desde
   hard fork 13, datos de la cadena» que documenta el libro es el del check de *unlock
   time*, otra regla. plan-1/plan-2 (reloj) coinciden con la documentación; plan-4 (cadena,
   desde HF13) no.
2. **S9-11, oración invertida en el libro**: el libro escribe «The reward from the block +
   the total fees must not be more than the summed output amount», pero el código que cita
   rechaza cuando `base_reward + fee < money_in_use` (o sea R ≤ E+F, no E+F ≤ R). La segunda
   oración del libro («from 2 till 12 miners can collect less») sí concuerda con el código.
   El corpus deja la dirección ambigua; la entrada de clave propuesta usa solo lo no
   ambiguo (igualdad desde v13, «can collect less» de v2 a v12).
3. **S9-03 irresoluble en el corpus**: la regla (mediana de los últimos 60) está
   documentada, pero la convención de mediana par (entero de los dos del medio; índices
   citados por los planes) no aparece en ningún documento del corpus.
4. Dos afirmaciones marcadas `supuesto: true` por sus planes Resultan documentadas:
   plan-3:A-217 (voto de versión, S9-23) y plan-4:A-284 (~720 bloques/día, S9-27).
   plan-4:A-268 (rama_demasiado_profunda, S9-26) sigue sin respaldo documental.

## Tabla por grupo

| Grupo | Veredicto | Entrada de clave |
|---|---|---|
| S9-03 mediana par | `no-en-documentacion` | — |
| S9-04 key offsets | `apoyada` | H-offset-01 |
| S9-06 fee tx v1 | `apoyada` | H-txfee-01 |
| S9-07 fee tx v2 | `apoyada` | H-txfee-02 |
| S9-08 bloqueo 10 bloques anillo | `apoyada` | H-anillo-01 |
| S9-09 balance RingCT | `apoyada` | H-ringct-01 |
| S9-10 sistema de pesos | `apoyada` | H-peso-01 |
| S9-11 emisión/recompensa | `apoyada` | H-emision-01, H-emision-02 |
| S9-12 emisión de cola | `apoyada` (con reserva) | H-emision-03 |
| S9-13 penalización solo reduce | `apoyada` | H-peso-02 |
| S9-15 reglas consenso (KI/salidas) | `apoyada` | H-cons-01 |
| S9-16 reglas consenso (peso/recompensa) | `apoyada` | — (se pliega a H-peso-01/-02 y H-emision-02) |
| S9-23 voto de versión | `apoyada` | H-voto-01 |
| S9-24 timestamp futuro HF13 | `contradicha` | — |
| S9-25 adjusted_time | `apoyada` | H-tiempo-01 |
| S9-26 rama_demasiado_profunda | `no-en-documentacion` | — |
| S9-27 ~720 bloques/día | `apoyada` | — (ya cubierta por H-dif-01) |
| S9-29 tx normales del tramo | `apoyada` (con reservas) | H-tx-01 |

---

### S9-03 — Mediana de cantidad par (entero de los dos del medio)

**Filas**: plan-1:A-253, plan-2:A-281, plan-4:A-271 (§9). Nota del clustering: ambigüedad de
índices (0-based vs 1-based); los planes coinciden en «entero de los dos del medio».

**Veredicto**: `no-en-documentacion`.

**Evidencia**: el corpus documenta la regla pero no la convención de mediana par:

> «the timestamp must not be less than the median timestamp over the last 60 blocks, if there
> are less than 60 blocks in the chain then this lower limit is ignored» —
> `corpus/documentos/cuprate-monero-book.md` (Block Rules → Timestamp)

Ningún documento del corpus dice cómo se calcula la mediana con 60 valores (ni «entero de los
dos del medio» ni los índices v[29]/v[30] vs posiciones 29/30). La fuente de monerod
(`check_block_timestamp` → `epee::misc_utils::median`) no está en el corpus.

**Entrada de clave**: no se propone.

**Quedaría a decidir**: el dato «mediana par = entero de los dos del medio» es plausible pero
no verificable con el corpus. Resolverlo exige la fuente de epee (`misc_utils::median`), fuera
del corpus; o una sonda regtest dedicada (con 60 timestamps conocidos, forzar un caso donde
las dos convenciones difieran). Para 60 valores, los dos del medio son las posiciones 30 y 31
(1-based) = índices 29 y 30 (0-based): la cita de plan-2 («(v[29] + v[30]) // 2») es correcta
en indexación 0-based; «posiciones 29 y 30» de plan-4 solo lo es si se lee 0-based. La
redacción normalizada del grupo («el entero de los dos valores del medio») es la parte
documentable-y-cierta; los índices, no.

### S9-04 — Key offsets: relativos al anterior, estrictamente crecientes, primero puede ser 0

**Filas**: plan-1:A-260, plan-1:A-265, plan-3:A-223, plan-3:A-227 (§9; A-227 está taggeada
§10 en el yaml).

**Veredicto**: `apoyada`.

**Evidencia**:

> «The first offset is absolute within the blockchain history, and each subsequent offset is
> relative to the previous. For example, with real offsets {7,11,15,20}, the blockchain
> records {7,4,4,5}.» — `corpus/documentos/zero-to-monero-2.md` (explicación de campos de
> una tx v2 real)

> «From hard-fork 6, all ring members in an input must be unique, this is done by checking
> that no `key_offset` after the first is 0» — `corpus/documentos/cuprate-monero-book.md`
> (Transaction Inputs → Unique Ring Members)

Antecedente CryptoNote (heredado por Monero):

> «The first value is the ordinal number of the first referenced output among those having
> the same amount. Each of the following values is the offset of the next referenced output
> relative to the previous one.» — `corpus/documentos/cryptonote-cns004-transactions.md`

Los tres elementos del grupo quedan cubiertos: primero absoluto (puede ser 0), restantes
relativos al anterior («no key_offset after the first is 0» ⇒ delta ≥ 1 ⇒ el índice
absumulado es estrictamente creciente dentro del anillo).

**Entrada de clave propuesta**:

```yaml
- id: H-offset-01
  seccion: 9
  enunciado: "Los key_offsets de un vin son deltas acumulativos: el primero es el índice absoluto en la historia (puede valer 0) y cada posterior es relativo al anterior; el índice absoluto resultante es estrictamente creciente (desde hf6 ningún offset posterior al primero vale 0: miembros del anillo únicos)."
  valor: "primero absoluto; posteriores relativos; sin 0 después del primero"
  evidencia: "corpus/documentos/zero-to-monero-2.md — «The first offset is absolute within the blockchain history, and each subsequent offset is relative to the previous»; corpus/documentos/cuprate-monero-book.md — «From hard-fork 6, all ring members in an input must be unique, this is done by checking that no `key_offset` after the first is 0»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: el tipo «u64» no es explícito en el corpus (monerodocs-monerod-rpc.md
solo dice «key_offsets - A list of integer offsets to the input»). Los ejemplos RPC muestran
valores ~10⁷, compatibles con u64 pero no probatorios.

### S9-06 — Tx v1: Σentradas > Σsalidas, fee = diferencia, importes descompuestos

**Filas**: plan-1:A-262, plan-1:A-263 (§9).

**Veredicto**: `apoyada` (la parte de la fee; la forma d×10^k queda señalada como no
documentada en el corpus).

**Evidencia**:

> «For version 1, txs sum of the outputs must be less than the sum of the inputs, the
> difference between the inputs and the outputs is then the fee.» —
> `corpus/documentos/cuprate-monero-book.md` (Transaction Outputs → Output Amount)

> «From hard-fork 2, version 1 transaction output amounts also must be validly decomposed. A
> valid decomposed amount is an amount contained in this table» — ídem (la tabla enlazada es
> fuente de monerod, fuera del corpus)

Nota: CryptoNote CNS004 (otro protocolo) usa «must not exceed» (≤); la regla estricta (<) es
la de Monero según el libro. No hay conflicto dentro del corpus.

**Entrada de clave propuesta**:

```yaml
- id: H-txfee-01
  seccion: 9
  enunciado: En tx v1 la suma de las salidas debe ser estrictamente menor que la suma de las entradas y la fee es la diferencia entre entradas y salidas.
  valor: "fee = Σentradas − Σsalidas; Σsalidas < Σentradas"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «For version 1, txs sum of the outputs must be less than the sum of the inputs, the difference between the inputs and the outputs is then the fee.»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: la caracterización «d×10^k, 1≤d≤9, k≥0» de los importes
descompuestos: el corpus documenta la regla («validly decomposed» desde hf2) y enlaza la tabla
de monerod, pero la forma exacta no está en el corpus. (Suplementario, fuera del corpus: la
tabla `valid_decomposed_outputs` de `cryptonote_format_utils.cpp` es dígito 1–9 × 10^k con
k = 0..19, la última entrada 10¹⁹ por overflow u64; coincide con la afirmación salvo el techo
k≤19, que la afirmación no menciona.) Decidir si la forma entra en la clave citando la fuente
de monerod (fuera del corpus) o si se deja como hecho no documentado.

### S9-07 — Tx v2: la fee es el campo txnFee

**Filas**: plan-1:A-264 (§9).

**Veredicto**: `apoyada`.

**Evidencia**:

> «{\tt txnFee} (line 42) - Transaction fee in clear text, in this case 0.00003246 XMR» —
> `corpus/documentos/zero-to-monero-2.md` (descripción de los campos de una tx v2 real)

> «Transaction fee: communicated in clear text multiplied by $10^{12}$ (i.e. atomic units,
> see Section \ref{subsec:block-reward})» — ídem (sección de fee de tx)

Y la estructura v2 con `txnFee` dentro de `rct_signatures` está documentada en
`corpus/documentos/monerodocs-monerod-rpc.md` (campos de `get_transaction`/`scan_tx`:
«_txnFee_» bajo `rct_signatures`).

**Entrada de clave propuesta**:

```yaml
- id: H-txfee-02
  seccion: 9
  enunciado: En tx v2 la fee es el campo txnFee de rct_signatures, en texto claro en unidades atómicas.
  valor: txnFee
  evidencia: "corpus/documentos/zero-to-monero-2.md — «txnFee (line 42) - Transaction fee in clear text»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: nada.

### S9-08 — Miembros del anillo con bloqueo mínimo de 10 bloques desde v12

**Filas**: plan-1:A-266 (§9).

**Veredicto**: `apoyada`.

**Evidencia**:

> «From hard-fork 12, all ring members must be at least 10 blocks old» —
> `corpus/documentos/cuprate-monero-book.md` (Transaction Inputs → 10 Block Lock)

> «As of protocol v12 normal outputs can't be spent until after the default spendable age
> (10 blocks) which is functionally equivalent to a mandatory minimum 10-block lock time.» —
> `corpus/documentos/zero-to-monero-2.md`

**Entrada de clave propuesta**:

```yaml
- id: H-anillo-01
  seccion: 9
  enunciado: Desde el hard fork 12, todos los miembros del anillo de una entrada deben tener al menos 10 bloques de antigüedad.
  valor: "10 bloques (desde hf12)"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «From hard-fork 12, all ring members must be at least 10 blocks old»; corpus/documentos/zero-to-monero-2.md — «As of protocol v12 normal outputs can't be spent until after the default spendable age (10 blocks)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: nada.

### S9-09 — Balance RingCT: Σ pseudoOuts = Σ outPk + fee×H

**Filas**: plan-1:A-267 (§9).

**Veredicto**: `apoyada`.

**Evidencia**:

> «The sum of the pseudo-outs must equal the sum of the OutPKs + fee * H:
> \(\sum PseudoOuts == \sum outPK + fee * H\)» — `corpus/documentos/cuprate-monero-book.md`
> (Ring Confidential Transactions → Pseudo-outs OutPKs Balance)

> «Pseudo-outs: A Pedersen commitment to the true spends amount with a different mask, such
> that the sum of the pseudo-outs is the same as the sum of the outPKs + fee * H.» — ídem
> (Definitions)

> «the sum of these commitments will equal the sum of the two output commitments of this
> transaction (plus the transaction fee commitment $f H$)» —
> `corpus/documentos/zero-to-monero-2.md`

**Entrada de clave propuesta**:

```yaml
- id: H-ringct-01
  seccion: 9
  enunciado: El balance RingCT verifica que la suma de los compromisos pseudo-out es igual a la suma de los compromisos outPk más fee×H.
  valor: "Σ pseudoOuts = Σ outPk + fee×H"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «The sum of the pseudo-outs must equal the sum of the OutPKs + fee * H»; corpus/documentos/zero-to-monero-2.md — «the sum of these commitments will equal the sum of the two output commitments of this transaction (plus the transaction fee commitment f H)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir / reserva**: el libro enmarca la regla de balance en los tipos «simple»
(todos menos FULL/tipo 1, deprecado desde hf9). El tramo vigente (tipos 4–6) queda cubierto;
la afirmación del grupo no distingue tipos y es válida para el tramo soportado.

### S9-10 — Sistema de límites de peso (L, S, M, blob ≤ 2M+100, W ≤ 2M, peso largo nuevo)

**Filas**: plan-1:A-268 … A-275 (§9, 8 filas).

**Veredicto**: `apoyada`.

**Evidencia** (`corpus/documentos/cuprate-monero-book.md`, Block Weights y Block Rules, salvo
nota final):

- Pesos previos: «we first get the median long term weight over the last 100,000 blocks, if
  this is less than the penalty free zone then set the median long term weight to this
  instead» (L = max(300000, mediana de 100 000 largos); «for hf 1 this is 20000 bytes, for hf
  2-4 this is 60000 and from 5 onwards this is 300000 bytes» ⇒ piso 300000 desde hf5) y
  «Now get the median block weight over the last 100 blocks, this is the short term median»
  (S).
- M: «effectiveMedian = min(max(hf5PenaltyFreeZone, shortTermMedian), 50 * longTermMedian)»
  (hf 10 a 14 ⇒ v12–14) y «effectiveMedian = min(max(longTermMedian, shortTermMedian), 50 *
  longTermMedian)» (desde 15 ⇒ v15–16).
- Límites: «The `block blob` must not be bigger than (2 * the effective median weight +
  100)» y «The block weight must not be more than 2 * the median weight for coinbase
  checks» (desde hf12 ese valor es el effective median: «From hf 12 this is the effective
  median weight»).
- Peso largo nuevo: hf 10–14 «adjustedBlockWeight = blockWeight», «shortTermConstraint =
  medianLongTermWeight * 1.4» ⇒ min(W, 1.4·L) = min(W, (14×L)//10); desde 15
  «adjustedBlockWeight = max(blockWeight, medianLongTermWeight/1.7)», «shortTermConstraint =
  medianLongTermWeight * 1.7» ⇒ min(max(W, L/1.7), 1.7·L) = min(max(W, (10×L)//17),
  (17×L)//10).

Corroboración adicional (versión anterior del sistema, misma estructura):
`corpus/documentos/zero-to-monero-2.md`: «cumulative_weights_median = max{300kB,
min{max{300kB, median_100blocks_weights}, 50*effective_longterm_median}}», «max_next_block_
weight = 2*cumulative_weights_median» y «longterm_block_weight = min{block_weight,
1.4*previous_effective_longterm_median}».

**Entrada de clave propuesta**:

```yaml
- id: H-peso-01
  seccion: 9
  enunciado: "Sistema de límites de peso (v12–16): L = max(300000, mediana de los pesos largos de los 100000 bloques previos), S = mediana de los pesos de los 100 previos; M = min(max(300000,S), 50×L) en v12–14 y min(max(L,S), 50×L) en v15–16; se exige blob ≤ 2M+100 y peso del bloque W ≤ 2M; el peso largo nuevo es min(W, (14×L)//10) en v12–14 y min(max(W, (10×L)//17), (17×L)//10) en v15–16."
  valor: "M/L/S con pisos 300000 y tope 50×L; blob ≤ 2M+100; W ≤ 2M; pesos largo acotados 1.4×L y [L/1.7, 1.7×L]"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «The `block blob` must not be bigger than (2 * the effective median weight + 100)»; «effectiveMedian = min(max(hf5PenaltyFreeZone, shortTermMedian), 50 * longTermMedian)» (hf 10–14); «effectiveMedian = min(max(longTermMedian, shortTermMedian), 50 * longTermMedian)» (desde 15); «shortTermConstraint = medianLongTermWeight * 1.4» / «adjustedBlockWeight = max(blockWeight, medianLongTermWeight/1.7)»; corpus/documentos/zero-to-monero-2.md — fórmulas equivalentes de la versión previa (300kB, 50×, 1.4×)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir / reserva**: el libro da los factores en forma real (1.4, 1.7, L/1.7) y
la afirmación los pasa a aritmética entera ((14×L)//10, (10×L)//17, (17×L)//10); las formas
coinciden algebraicamente (floor anidado = floor del producto/cociente). Suplementario
(fuera del corpus): monerod usa `L + L*2/5` y `L + L*7/10` en enteros, equivalentes a
(14L)//10 y (17L)//10. La afirmación también dice «se necesitan los 100 pesos cortos y 100
000 pesos de largo plazo previos y already_generated_coins al ancla» (A-268): la necesidad de
historial previo es coherente con las ventanas documentadas; el `already_generated_coins`
al ancla pertenece a S9-11 (ver ahí).

### S9-11 — Curva de emisión y recompensa (B0, E, regla coinbase, contador)

**Filas**: plan-1:A-276 … A-280 (§9, 5 filas; A-280 taggeada `supuesto: true` por el plan).

**Veredicto**: `apoyada` para B0, la fórmula de E y la regla R=E+F desde v13; con reservas
para el piso F≤R (v12) y la actualización del contador (no documentadas).

**Evidencia** (`corpus/documentos/cuprate-monero-book.md`, Block Reward y Miner Transaction
Rules):

- B0: «baseReward = (moneySupply - alreadyGeneratedCoins) >> emissionSpeedFactor» con
  «moneySupply = 2^{64} -1», «emissionSpeedFactor = 20 - (targetMinutes - 1)» (= 19 para
  bloques de 2 min) y «If `baseReward` falls below the final subsidy (0.3 XMR / minute) them
  set the `baseReward` to that instead» (0.3 XMR/min × 2 min = 600000000000 piconero)
  ⇒ B0 = max(600000000000, (2⁶⁴−1−agc) >> 19).
- E con penalización: «If the current block weight is not more than the median weight then
  the block reward is the base reward. Otherwise, the block reward is:
  \(blockReward = baseReward * (1 - (\frac{blockWeight}{effectiveMedianWeight} -1)^2)\)»
  ⇒ para W>M: B0×W×(2M−W)/M² (igualdad algebraica; la forma entera del plan con // es
  equivalente al producto de divisones).
- Regla coinbase: «For hard-fork 1 and from 13 onwards the summed output amount must equal
  the reward + fees» y «from 2 till 12 miners can collect less if they want less dust»
  (⇒ en v12: R ≤ E+F con R pudiendo ser menor).
- **Atención**: la oración previa del libro — «The [reward from the block] + the total fees
  must not be more than the summed output amount» — está invertida respecto del código que
  cita (ver Hallazgo 2 del resumen): monerod rechaza cuando E+F < R, o sea exige R ≤ E+F.
  El corpus, leído literalmente, es contradictorio en ese punto; lo no ambiguo es lo que se
  clave.

**Entradas de clave propuestas**:

```yaml
- id: H-emision-01
  seccion: 9
  enunciado: La recompensa base es B0 = max(600000000000, (2^64−1−already_generated_coins) >> 19) para bloques de 2 min (el piso es la subvención final de 0.3 XMR/minuto); si el peso W ≤ M la recompensa es B0 y si W > M es B0×W×(2M−W)/M² (penalización por peso).
  valor: "B0 = max(6e11, (2^64−1−agc)>>19); E = B0·W·(2M−W)/M² si W>M"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «baseReward = (moneySupply - alreadyGeneratedCoins) >> emissionSpeedFactor»; «If baseReward falls below the final subsidy (0.3 XMR / minute) them set the baseReward to that instead»; «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
- id: H-emision-02
  seccion: 9
  enunciado: "El monto de la coinbase R contra la emisión permitida E y las fees F: desde v13 (y en v1) se exige R = E+F exactamente; de v2 a v12 el minero puede reclamar menos (R ≤ E+F)."
  valor: "v13+: R = E+F; v2–12: R ≤ E+F"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «For hard-fork 1 and from 13 onwards the summed output amount must equal the reward + fees»; «from 2 till 12 miners can collect less if they want less dust»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**:

- El piso «F ≤ R» que plan-1 agrega para v12: no está en el corpus. (Suplementario, fuera del
  corpus: monerod lo termina exigiendo de hecho — el assert `money_in_use - fee <=
  base_reward` en la rama v2–12 falla por underflow u64 cuando R < F, con mensaje «base reward
  calculation bug»; es artefacto de implementación, no regla enunciada.) Decidir si entra.
- La actualización «already_generated_coins = min(2⁶⁴−1, agc+R−F)» (A-280): no está en el
  corpus; el plan la marca `supuesto`. El corpus solo documenta que el contador existe («the
  total amount of coins already generated», libro; campo `already_generated_coins` del RPC).
  Dejar a decidir (verificable con monerod RPC `get_info` + bloque, fuera de este lote).
- La forma entera `E = B0*W*(2*M-W)//(M*M)`: equivalente a la fórmula real del libro; si se
  quiere clave con la forma entera exacta, hace falta la fuente (fuera del corpus).
### S9-12 — Emisión de cola: 0,6 XMR por bloque desde la altura 2 641 623

**Fila**: plan-2:A-288 (§9).

**Veredicto**: `apoyada` para el valor (0,6 XMR por bloque); la altura de inicio no está en el
corpus (ver «Quedaría a decidir»).

**Evidencia**:

> «it will produce 0.6 XMR per 2-minute block» — `corpus/documentos/monerodocs-technical-specs.md`
> (Tail emission)

> «If `baseReward` falls below the final subsidy (0.3 XMR / minute) them set the `baseReward`
> to that instead» — `corpus/documentos/cuprate-monero-book.md` (0.3 XMR/min × bloque de 2
> min = 0.6 XMR)

> «the Monero chain will enter a so-called `emission tail', with constant 0.6 XMR (0.3
> XMR/minute) block rewards forever after [...] The Monero emission tail's estimated arrival
> is May 2022» — `corpus/documentos/zero-to-monero-2.md`

**Entrada de clave propuesta**:

```yaml
- id: H-emision-03
  seccion: 9
  enunciado: La emisión de cola (tail emission) es de 0,6 XMR por bloque (subvención final de 0,3 XMR por minuto con bloques de 2 minutos), tras agotarse la emisión principal.
  valor: "0,6 XMR/bloque"
  evidencia: "corpus/documentos/monerodocs-technical-specs.md — «it will produce 0.6 XMR per 2-minute block»; corpus/documentos/cuprate-monero-book.md — «the final subsidy (0.3 XMR / minute)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: la altura «2 641 623» desde la que rige no aparece en ningún documento
del corpus (zero-to-monero solo da «estimated arrival is May 2022», y la tabla de hard forks
del libro sitúa hf15 en 2 688 888 el 30-jun-2022, compatible con fines de abril de 2022 para
esa altura, pero no lo prueba). Verificable por RPC (coinbase de los bloques 2 641 622/2 641
623), fuera de este lote documental.

### S9-13 — La penalización por peso solo reduce el máximo de recompensa; nunca rechaza

**Fila**: plan-2:A-289 (§9).

**Veredicto**: `apoyada` (inferencia bien fundada en el corpus).

**Evidencia**: el libro presenta la penalización como parte del cálculo de la recompensa, no
como criterio de validez:

> «blockReward = baseReward * (1 - (\frac{blockWeight}{effectiveMedianWeight} -1)^2)» —
> `corpus/documentos/cuprate-monero-book.md` (Calculating Block Reward)

y los rechazos por peso son los límites duros, no la penalización:

> «The `block blob` must not be bigger than (2 * the effective median weight + 100)» / «The
> block weight must not be more than 2 * the median weight for coinbase checks» — ídem (Block
> Rules → Block Weight And Size)

Para W ≤ 2M (bloque válido) el factor (1−(W/M−1)²) está en [0,1]: la recompensa solo puede
bajar, nunca invalidar el bloque. (Suplementario, fuera del corpus: monerod rechaza W > 2M
dentro de `get_block_reward` con «Block cumulative weight is too big» — es el límite de peso,
no la penalización.)

**Entrada de clave propuesta**:

```yaml
- id: H-peso-02
  seccion: 9
  enunciado: La penalización por peso del bloque solo reduce la recompensa máxima (fórmula cuadrática sobre la mediana); nunca rechaza un bloque válido — el rechazo por tamaño proviene de los límites blob ≤ 2M+100 y W ≤ 2M.
  valor: "solo reduce la recompensa; rechaza el límite de peso, no la penalización"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)»; «The `block blob` must not be bigger than (2 * the effective median weight + 100)»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: nada.

### S9-15 — Reglas de consenso: imágenes de clave únicas y salidas existentes

**Fila**: plan-2:A-291 (§9).

**Veredicto**: `apoyada`.

**Evidencia**:

> «There must be no duplicate key images in the block, or the whole chain.» —
> `corpus/documentos/cuprate-monero-book.md` (Block Rules → Key Images)

> «The key image must be unique in a transaction and the whole chain» — ídem (Transaction
> Inputs → Unique Key Image)

> «The output a transaction references must exist in the chain» — ídem (Transaction Inputs →
> The Output Must Exist)

**Entrada de clave propuesta**:

```yaml
- id: H-cons-01
  seccion: 9
  enunciado: Entre las reglas de consenso están que no puede haber imágenes de clave repetidas en un bloque ni en toda la cadena, y que las salidas que una transacción referencia deben existir en la cadena.
  valor: "KI únicas (bloque y cadena); salidas referenciadas existentes"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «There must be no duplicate key images in the block, or the whole chain»; «The output a transaction references must exist in the chain»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: nada.

### S9-16 — Reglas de consenso: límite de peso contra la mediana y recompensa exacta con penalización

**Filas**: plan-2:A-292 (§9).

**Veredicto**: `apoyada`.

**Evidencia**: los dos componentes están documentados (mismas citas que S9-10 y S9-11/S9-13):

> «The `block blob` must not be bigger than (2 * the effective median weight + 100)»; «The
> block weight must not be more than 2 * the median weight for coinbase checks» —
> `corpus/documentos/cuprate-monero-book.md` (límite de peso contra la mediana)

> «For hard-fork 1 and from 13 onwards the summed output amount must equal the reward +
> fees»; «blockReward = baseReward * (1 - (blockWeight/effectiveMedianWeight -1)^2)» — ídem
> (recompensa exacta con penalización, desde v13)

**Entrada de clave**: no se propone una entrada separada; el contenido queda capturado por
H-peso-01 (límite de peso), H-peso-02 (penalización) y H-emision-02 (recompensa exacta). Una
entrada meta «entre las reglas de consenso están…» no aportaría nada a la calificación.

**Quedaría a decidir**: nada.

### S9-23 — El voto de versión es minor_version, salvo que 0 vota por 1

**Fila**: plan-3:A-217 (§9; `supuesto: true` según el propio plan — pero está documentada).

**Veredicto**: `apoyada`.

**Evidencia**:

> «Monero uses the block's `major version` field as an indicator of hard-fork and the `minor
> version` field as an indicator of the blocks vote. A minor version of 0 is treated as a vote
> for 1 as legacy blocks use to just set this field to 0» —
> `corpus/documentos/cuprate-monero-book.md` (Hard Forks → Blocks version and vote)

Regla adicional del mismo pasaje (no incluida en la afirmación, útil para la calificación):
«The block's vote must be greater than or equal to the version, a vote higher than the maximum
known hard-fork is interpreted as a vote for the latest hard-fork».

**Entrada de clave propuesta**:

```yaml
- id: H-voto-01
  seccion: 9
  enunciado: El voto de versión de un bloque es su minor_version; una minor_version de 0 se trata como voto por 1 (bloques legacy). El voto debe ser mayor o igual a la versión vigente; un voto mayor que el último hard fork conocido se interpreta como voto por el último.
  valor: "minor_version; 0 → 1"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «A minor version of 0 is treated as a vote for 1 as legacy blocks use to just set this field to 0»; «The block's vote must be greater than or equal to the version»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir**: si la segunda oración (voto ≥ versión vigente; voto > último HF →
último) entra en la misma entrada o no. plan-3:A-217 también agrega «exigir voto no menor que
la mayor (supuesto)»: esa parte sí está documentada (cita anterior), así que el supuesto del
plan está respaldado.

### S9-24 — La regla del timestamp futuro rige desde HF13 y solo usa datos de la cadena

**Fila**: plan-4:A-274 (§9; contexto: regla 9 de la tabla de validación de plan-4,
«timestamp ≤ tiempo_ajustado + 7200 […] (regla desde hard fork 13; sólo usa datos de la
cadena)»).

**Veredicto**: `contradicha`.

**Evidencia**: el corpus documenta el límite superior del timestamp del bloque con reloj
local, sin atribución a hard fork:

> «The block's timestamp must not be more than the current UNIX time + 2 hours» —
> `corpus/documentos/cuprate-monero-book.md` (Block Rules → Timestamp)

El cambio «desde HF13, datos de la cadena» que documenta el libro es de otra regla (el check
de unlock time):

> «Before hard-fork 13, this was done by just getting the computer's time, from hf 13
> onwards, we use an average over the last blocks» — ídem (Unlock Time → Getting The Current
> Time)

Y el RPC confirma que el «tiempo aproximado por cadena» existe como concepto separado
(`adjusted_time`, ver S9-25):

> «adjusted_time - unsigned int; Current time approximated from chain data, as Unix time.» —
> `corpus/documentos/monerodocs-monerod-rpc.md` (get_info)

Suplementario (fuera del corpus, desambigua): `check_block_timestamp` en monerod compara
contra `(uint64_t)time(NULL) + CRYPTONOTE_BLOCK_FUTURE_TIME_LIMIT`, con
`CRYPTONOTE_BLOCK_FUTURE_TIME_LIMIT = 60*60*2` — reloj local + 2 h, sin condición de HF13;
`get_adjusted_time` (cadena) se usa en `is_tx_spendtime_unlocked` salvo
`hf_version >= HF_VERSION_DETERMINISTIC_UNLOCK_TIME` (= hf13).

Concordancia entre planes: plan-1 («timestamp <= floor(reloj_UTC)+7200») y plan-2 («timestamp
≤ ahora + 7200 (CRYPTONOTE_BLOCK_FUTURE_TIME_LIMIT = 2 h)») coinciden con la documentación;
plan-4 (cadena, desde HF13) es el que contradice. El rechazo a +2 h ya está en la clave por
regtest (H-val-01: +7320 s rechazado, +7080 s aceptado).

**Entrada de clave**: no se propone (veredicto contradicho; el dato correcto —límite de 2 h
contra reloj local— ya está cubierto por H-val-01, verificada en regtest).

**Quedaría a decidir**: el tesista podría registrar la corrección de plan-4 en el juicio de
plan-4 (fuera del alcance de este lote) y, si quiere cierre absoluto, una sonda regtest con
reloj skew. Nota: la clave no puede citar «fuente de monerod» como corpus; la evidencia
suplementaria queda marcada como tal.

### S9-25 — adjusted_time = min(mediana60 + 3660, timestamp del último + 120)

**Filas**: plan-4:A-273 (§9, «timestamp del padre + 120») y plan-4:A-310 (§10, «timestamp de
la punta + 120»).

**Veredicto**: `apoyada` (la fórmula y su naturaleza de cadena están documentadas; ver nota
padre/punta).

**Evidencia** (`corpus/documentos/cuprate-monero-book.md`, Unlock Time → Getting The Current
Time):

> «adjustedMedian = median + \frac{(TimestampWindow + 1) * DifficultyTarget}{2}» con
> «TimestampWindow = 60» y «DifficultyTarget = 120» (⇒ mediana60 + 61×120/2 = mediana60 +
> 3660)

> «You then get the top block's timestamp and add the target seconds per block»

> «The timestamp we use is then the minimum out of the adjusted median and adjusted most
> recent timestamp»

> «Before hard-fork 13, this was done by just getting the computer's time, from hf 13
> onwards, we use an average over the last blocks»

> «adjusted_time - unsigned int; Current time approximated from chain data, as Unix time.» —
> `corpus/documentos/monerodocs-monerod-rpc.md` (get_info)

**Entrada de clave propuesta**:

```yaml
- id: H-tiempo-01
  seccion: 9
  enunciado: El tiempo ajustado de la cadena es min(mediana de los últimos 60 timestamps + 3660, timestamp del último bloque + 120), con 3660 = (60+1)×120/2; get_info lo expone como adjusted_time («Current time approximated from chain data»); desde hf13 se usa como «tiempo actual» en el check de unlock time (antes usaba el reloj de la computadora).
  valor: "min(mediana60 + 3660, último ts + 120)"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «adjustedMedian = median + (TimestampWindow + 1) * DifficultyTarget / 2»; «You then get the top block's timestamp and add the target seconds per block»; «The timestamp we use is then the minimum out of the adjusted median and adjusted most recent timestamp»; corpus/documentos/monerodocs-monerod-rpc.md — «adjusted_time - unsigned int; Current time approximated from chain data, as Unix time.»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir / nota padre-vs-punta**: el libro dice «top block's timestamp» (punta);
plan-4:A-273 lo aplica en contexto de validación de bloque como «timestamp del padre + 120» y
A-310 como «timestamp de la punta + 120» (campo get_info). En el contexto de validación, el
padre del bloque que se valida es la punta al momento de validar, así que ambas lecturas
coinciden donde aplica cada una. (Suplementario: el comentario de monerod en esa función dice
«previous block's time».) La afirmación no es incorrecta por usar «padre» en §9.

### S9-26 — Rechazo de bloque con padre a más de 720 bloques por debajo de la punta (rama_demasiado_profunda)

**Fila**: plan-4:A-268 (§9; `supuesto: true` según el propio plan: «(supuesto, acota
reorganizaciones)»).

**Veredicto**: `no-en-documentacion`.

**Evidencia**: ningún documento del corpus menciona un límite de profundidad de rama (ni 720
ni otro valor) para rechazar bloques. Lo más cercano son referencias genéricas a
reorganizaciones y bloques alternativos sin límite:

> «--reorg-notify <arg> Run a program when reorganization happens (ie, at least one block is
> removed from the top of the blockchain)» — `corpus/documentos/monerodocs-monerod-reference.md`

> «alt_blocks_count - unsigned int; Number of alternative blocks to main chain.» —
> `corpus/documentos/monerodocs-monerod-rpc.md`

plan-4 usa el límite solo como cota de diseño (acotar reorganizaciones; descartar de memoria
bloques de ramas muy profundas) y lo marca supuesto. La tabla de plan-4 lo lista como paso de
validación («rama_demasiado_profunda»), pero no es una regla de consenso documentada.

**Entrada de clave**: no se propone.

**Quedaría a decidir**: si el tesista quiere conservarlo, sería como decisión de diseño del
plan (no como hecho de protocolo); una sonda regtest difícilmente lo exercise (requiere ramas
de >720 bloques). Verificable sólo contra la fuente de monerod (fuera del corpus).

### S9-27 — Mainnet produce aproximadamente 720 bloques por día

**Fila**: plan-4:A-284 (§9; `supuesto: true` según el propio plan; uso: estimación de ~72
MB/día de almacenamiento).

**Veredicto**: `apoyada` (derivable y directamente documentada).

**Evidencia**:

> «based on the last 720 blocks (24h), excluding 20% of the timestamp outliers» —
> `corpus/documentos/monerodocs-technical-specs.md` (Difficulty retarget: 720 bloques = 24 h)

> «a new block being added to the blockchain once every 2 minutes (see constant
> `DIFFICULTY_TARGET_V2` defined as 120 seconds), on average» —
> `corpus/documentos/moneropedia-block.md`

> «For hard-fork 2 onwards block time is 120» — `corpus/documentos/cuprate-monero-book.md`
> (Target Seconds)

86400/120 = 720 bloques/día en promedio.

**Entrada de clave**: no se propone; el hecho subyacente (tiempo objetivo entre bloques 120 s)
ya está en la clave como H-dif-01 (verificado en regtest). La documentación agrega
corroboración independiente, no un hecho nuevo.

**Quedaría a decidir**: nada. El supuesto de plan-4 está respaldado.

### S9-29 — Reglas de las tx normales del tramo soportado (v2, tag 0x02, sin gen, salidas, RingCT, amounts 0)

**Filas**: plan-3:A-221, plan-3:A-222 (§9; contexto: «Las normales de este tramo» = tramo
RandomX de mainnet, hf12–16, plan-3 línea 62).

**Veredicto**: `apoyada` (con reservas señaladas abajo).

**Evidencia** (`corpus/documentos/cuprate-monero-book.md`, Transaction Rules/Inputs/Outputs,
salvo nota final):

> «All inputs must be of type `txin_to_key`» (sin entradas generadoras en tx normales)

> «For version 2, txs all outputs must have a zero amount.» (cantidades transparentes 0)

> «The transaction must have at least 1 input»

> Tabla de tipos de salida: «1 to 14: txout_to_key; 15: txout_to_key and txout_to_tagged_key;
> 16 onwards: txout_to_tagged_key» (salidas a clave o tagged key según hf)

> «The minimum tx version is 1 up until version 6 then if the number of un-mixable inputs is 0
> the minimum is 2 otherwise 1» (versión mínima 2 con matices)

> «From hard-fork 12, version 2 transactions (RCT) must have 2 outputs»

Tag 0x02 de txin_to_key (CryptoNote, formato heredado por Monero):

> «input_type | byte | Input type. | | 0x2 = txin_to_key» —
> `corpus/documentos/cryptonote-cns004-transactions.md`

Base RingCT no nula (tipo 0 sólo para coinbase):

> «Miner transactions use {\tt RCTTypeNull}, type 0.» — `corpus/documentos/zero-to-monero-2.md`
> (y la tabla de tipos del libro: tipo 0 «used for coinbase transactions», «only miner
> transactions»)

**Entrada de clave propuesta**:

```yaml
- id: H-tx-01
  seccion: 9
  enunciado: En el tramo RandomX (hf12–16) las tx normales son v2 (versión mínima 2 desde hf6 salvo inputs no mezclables), con entradas sólo txin_to_key (tag 0x02, sin txin_gen), salidas txout_to_key en hf12–14 / key o tagged_key en hf15 / tagged_key en hf16+, base RingCT no nula (tipo 0 sólo en coinbase), amounts transparentes 0 y al menos una entrada.
  valor: "v2; inputs txin_to_key (0x02); outputs según hf; RCT type ≠ 0; amounts 0"
  evidencia: "corpus/documentos/cuprate-monero-book.md — «All inputs must be of type `txin_to_key`»; «For version 2, txs all outputs must have a zero amount»; «The transaction must have at least 1 input»; tabla de tipos de salida por hf; corpus/documentos/cryptonote-cns004-transactions.md — «0x2 = txin_to_key»; corpus/documentos/zero-to-monero-2.md — «Miner transactions use RCTTypeNull, type 0»"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

**Quedaría a decidir / reservas**:

- «al menos una salida» es más débil que lo documentado: desde hf12 las tx v2 (RCT) deben
  tener 2 salidas (cita anterior). La afirmación no es falsa, pero la regla real es más
  estricta; decidir si la entrada de clave incluye el «2 outputs».
- «versión 2» sin matices: la versión mínima es 2 desde hf6 sólo cuando no hay inputs
  un-mixables; con un-mixables se admite v1. Descriptivamente todas las tx vigentes son v2.
- «base RingCT no nula» queda inferido (tipo 0 documentado sólo para miner txs; no hay una
  oración que diga «las tx normales no pueden ser tipo 0»).
- El tag 0x02 está documentado en CNS004 (CryptoNote); Monero hereda el formato binario, pero
  ningún documento del corpus da el valor numérico del tag para Monero (los grupos S10-02/S10-03
  de otro lote cubren los tags en detalle).
- La afirmación no menciona «ring size 16» (decoys 15 desde hf15) ni la ordenación de vin por
  k_image descendente (grupo S9-05, triage `regtest`); fuera de alcance de este grupo.
