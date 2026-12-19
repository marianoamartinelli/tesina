# Verificación regtest — lote M5 (55 grupos con triage `regtest`)

Paso 5 del procedimiento de evaluación de planes (M5). Verificación de los grupos
etiquetados `regtest` en `resultados/sin-clave-clusterizado.md` contra un entorno
`monerod --regtest` local, las capturas de las 4 corridas M5, la evidencia previa de
`evidencia/`, el corpus y la fuente de monerod v0.18.5.4. No se modificaron `clave.yaml`,
juicios, planes ni afirmaciones: las entradas de clave son propuestas para revisión del
tesista antes de las métricas finales.

Entorno de la tanda (2026-12-18, Mac): contenedores `evalplan-m5-nodo` /
`evalplan-m5-par` / `evalplan-m5-suelto`, red `evalplan-m5-net` (10.88.0.0/24), imagen
`tesina/monerod:v0.18.5.4`, dificultad fija 1, cadena generada hasta la altura 220
(punta), sondas de `verificacion/sondas_m5_{levin,bloques,tiempos}.py`. Evidencia cruda
en `resultados/evidencia-regtest/m5-{levin,bloques,tiempos,tiempos2,handshake}.json` (sondas `sondas_m5_{levin,bloques,tiempos}.py` + `sondas_m5_hs` inline). Fuentes de la
fuente: `difficulty.cpp`, `blockchain.cpp`, `cryptonote_protocol_handler.inl`,
`net_node.inl`, `varint.h`, `portable_storage*.h/cpp`, `levin_protocol_handler_async.h`,
`levin_base.{h,cpp}`, `abstract_tcp_server2.inl` de monero v0.18.5.4 (el corpus cita los
mismos archivos en sus footnotes; se usó la etiqueta `v0.18.5.4`).

Convenciones de las entradas propuestas: `estado: propuesto`, `origen: afirmacion`.
`verificado_en` usa `regtest` cuando decide una sonda de esta tanda, `documentacion`
cuando decide el corpus o la fuente de monerod (sin sonda posible), y `computation`
cuando la aritmética sobre hechos ya verificados de la clave es decisiva. Los ids
propuestos no chocan con los 142 hechos congelados ni con los propuestos por los lotes
de documentación (H-cmd-13..15, H-levin-11, H-epee-15, H-val-12/13, H-hs-27,
H-pow-07/08, H-ka-15, H-dif-12..14, H-id-13, H-rpc-12/13, H-tx-01..25 y temas nuevos
de esos lotes).

## Resumen

55 grupos: **30 verificados, 19 parciales, 4 refutados, 2 pendiente-nodo.**

- Verificados (30): S1-10/11/14/16/17/18/42/43, S2-02/03/04/07/12/14/17,
  S3-02/07/16, S4-10/12/17, S5-02, S6-12, S7-07, S8-04, S9-19/20, S11-01/08/10.
- Parciales (19): S1-12/13/21, S2-09/11/15, S3-12, S4-03/04/05/06/07/08/11/13,
  S5-09, S8-07, S9-14, S11-17.
- Refutados (4): S1-50, S1-51 (génesis en 2006/2007), S3-09 (umbral 1 009 827),
  S5-06 (orden de altura en 2004).
- Pendiente-nodo (2): S9-05 (orden de vins: exige tx con ring signatures),
  S10-37 (trailing de tx: exige mutar blob de tx).

Entradas de clave propuestas en este archivo: 28 (7 en las secciones 3/2/7/8:
H-hs-28, H-epee-16, H-pow-09/10, H-dif-15/16/17; 21 en este cierre:
H-levin-12..16, H-ka-16..21, H-sync-17/18, H-epee-17..20, H-hs-29/30, H-id-14,
H-val-14). Ninguna modifica `clave.yaml`: quedan para revisión del tesista.

Evidencia cruda de la tanda: `evidencia-regtest/m5-levin.json`, `m5-bloques.json`,
`m5-tiempos.json`, `m5-tiempos2.json`, `m5-handshake.json`.

Probes que quedarían para cerrar los parciales/pendientes: timeouts 10 s/300 s desde
IP no local (S4-03/04/05); corte idle a 240 s con score positivo (S4-07); tx con
ring signatures permutando vins (S9-05); blob de tx con bytes sobrantes tras
prunable_rct (S10-37); re-minado con coinbase = recompensa ± 1 (S11-17).

---

## Sección 3 — Handshake y datos de nodo

### S3-16. Ejemplo de encabezado/cuerpo: el encabezado Levin de la petición de handshake son los bytes 01 21 01 01 01 01 01 01, m_cb, 01, E9 03 00 00, 00 00 00 00, 01 00 00 00, 01 00 00 00; la sección raíz del cuerpo del handshake tiene 2 entradas y varint_epee(2) es 08

**Veredicto: verificado** (evidencia previa + computación).

`evidencia/mensajes-p2p.json#handshake_enviado.crudo_hex` es
`0121010101010101 3e01000000000000 01 e9030000 00000000 01000000 01000000` con
`tam = 318`: coincide con el patrón afirmado (firma, m_cb = 318 LE = `3e 01 …`, espera 1,
comando 1001 = `e9 03 00 00`, código 0, flags 1, versión 1). La sección raíz del cuerpo
del handshake tiene 2 entradas (`node_data` y `payload_data`: las claves de
`handshake_enviado.cuerpo`) y `varint_epee(2)` es `08` (2 << 2 = 8; computación sobre
`epee.codificar_varint`, el mismo codificador que produjo la evidencia).

**Entrada propuesta:**

```yaml
- id: H-hs-28
  seccion: 3
  enunciado: "Ejemplo: el encabezado Levin de una petición de handshake es 01 21 01 01 01 01 01 01, m_cb (u64 LE del largo del cuerpo), 01 (espera respuesta), E9 03 00 00 (comando 1001), 00 00 00 00 (código), 01 00 00 00 (flags), 01 00 00 00 (versión); la sección raíz del cuerpo tiene 2 entradas (node_data, payload_data) y su varint de cantidad es varint_epee(2) = 08."
  valor: "ver evidencia"
  evidencia: resultados/evidencia-regtest/m5-levin.json#handshake (el patrón se reconfirma en la tanda); evidencia/mensajes-p2p.json#handshake_enviado.crudo_hex (0121010101010101 3e01000000000000 01 e9030000 00000000 01000000 01000000, tam 318)
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-2:A-136, plan-2:A-137.

---

## Sección 2 — Portable storage (epee)

### S2-17. Ejemplos concretos de codificación epee

**Veredicto: verificado** (computación sobre el codificador verificado + corpus), con
una corrección a la caracterización de plan-4:A-134.

Computación (2026-12-18, `epee.py` del nodo, el mismo que produjo la evidencia de la
clave):

- `{a: uint32 5}` → `01 11 01 01 01 01 02 01 01 04 01 61 06 05 00 00 00` ✓
- `{a: [true, false, true]}` → `01 11 01 01 01 01 02 01 01 04 01 61 8b 0c 01 00 01` ✓
- arreglo de strings `["a", "bc"]` tras la marca `0x8a` → `08 04 61 08 62 63` ✓
- arreglo vacío de objetos → contiene `8c 00` ✓ (tipo 12 | 0x80 = 0x8c, varint(0) = 00)
- cuerpo vacío de un pedido → `01 11 01 01 01 01 02 01 01 00` (firma PS + varint(0)) ✓

El ejemplo «short_quote» de `corpus/documentos/monero-portable-storage.md` (líneas
191-199) empieza con `01 11 01 01 01 01 02 01 01 14 0b 73 68 6f 72 74 5f 71 75 6f 74 65
0a 80`, idéntico a la cita de plan-4:A-134. Corrección: el paréntesis de esa fila dice
«varint de 1 entrada» y «tipo STRING con bit de arreglo»; el ejemplo del corpus tiene
varint de 5 entradas (`14` = 5 << 2) y el tipo de short_quote es `0a` (STRING sin bit de
arreglo). Los bytes citados son correctos; la descripción, no.

**Entrada propuesta:**

```yaml
- id: H-epee-16
  seccion: 2
  enunciado: "Ejemplos de codificación epee: {a: uint32 5} = 01 11 01 01 01 01 02 01 01 04 01 61 06 05 00 00 00; {a: [true, false, true]} = 01 11 01 01 01 01 02 01 01 04 01 61 8b 0c 01 00 01; un arreglo de strings [\"a\", \"bc\"] va tras la marca 0x8a como 08 04 61 08 62 63; un arreglo vacío de objetos es 8c 00; el cuerpo vacío de un mensaje es la firma PS más 00 (10 bytes); el ejemplo «short_quote» de la documentación de portable storage empieza con 01 11 01 01 01 01 02 01 01 14 0b … (varint de 5 entradas, tipo 0a STRING)."
  valor: "ver evidencia"
  evidencia: computación 2026-12-18 con evaluacion/nodo/monero/epee.py (salidas en resultados/verificacion-regtest.md, sección S2-17); corpus/documentos/monero-portable-storage.md líneas 191-199
  verificado_en: computation
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-2:A-133, plan-2:A-150, plan-2:A-352, plan-1:A-334,
plan-1:A-335, plan-4:A-134 (bytes correctos; la descripción de la fila queda corregida
por esta entrada).

---

## Sección 7 — Prueba de trabajo

### S7-07. La prueba de trabajo se acepta si y sólo si P_LE × D ≤ 2^256 − 1 (equivalente al check_hash de monerod), con 1 ≤ D < 2^128; si D = 0 el bloque es inválido; D se calcula para la altura del bloque en la rama del padre

**Veredicto: verificado** (fuente + corpus + hecho existente), con una precisión sobre
D = 0.

- Equivalencia con check_hash: `check_hash` de monerod v0.18.5.4
  (`src/cryptonote_basic/difficulty.cpp`) acepta iff `hash × D ≤ 2^256 − 1` (ruta 64 bits:
  producto por palabra con acarreo más allá de 256 bits ⇒ falso; ruta 128 bits:
  `hashVal * difficulty <= max256bit`). El libro de Cuprate lo formula igual («Hash *
  difficulty <= MAXu256», footnote a difficulty.cpp#L196). La lectura little-endian de los
  256 bits ya está verificada en la clave (H-pow-05, evidencia
  `evidencia/dificultad-sondas.json#orden_de_bytes_pow`).
- «1 ≤ D < 2^128»: `difficulty_type` es uint128; D = 0 solo puede salir de un desborde
  (ver S8-07) y «si D = 0 el bloque es inválido» es cierto a nivel de bloque: cuando la
  dificultad calculada es 0, `blockchain.cpp` falla con `CHECK_AND_ASSERT_MES(diffic,
  false, "difficulty overhead.")` (líneas 1621 y 4118) — el bloque no se valida.
  Precisión: `check_hash(hash, 0)` a secas devuelve verdadero (0 × hash ≤ máximo); lo
  que invalida el bloque es que monerod nunca valida con D = 0 (el camino de D = 0 es
  «difficulty overhead»). plan-2:A-247 («Con dificultad 0 la prueba de trabajo es
  inválida») es correcta en el sentido de validación de bloque.
- «D se calcula para la altura del bloque en la rama del padre»: H-dif-09 ya fija que la
  dificultad de una altura se calcula con los bloques anteriores; para ramas alternativas
  existe `get_next_difficulty_for_alternative_chain` (blockchain.cpp:1225).

**Entrada propuesta:**

```yaml
- id: H-pow-09
  seccion: 7
  enunciado: "La prueba de trabajo de un bloque se acepta si y sólo si hash_le256 × D ≤ 2^256 − 1 (check_hash de monerod, rutas de 64 y 128 bits), con D la dificultad calculada para la altura del bloque en su rama; si la dificultad calculada fuera 0 el bloque se rechaza antes («difficulty overhead»), así que en la práctica 1 ≤ D ≤ 2^128 − 1."
  valor: "P_LE × D ≤ 2^256 − 1"
  evidencia: fuente monerod v0.18.5.4 src/cryptonote_basic/difficulty.cpp (check_hash, check_hash_64, check_hash_128) y src/cryptonote_core/blockchain.cpp:1621,4118 («difficulty overhead»); corpus/documentos/cuprate-monero-book.md («Hash * difficulty <= MAXu256», footnote difficulty.cpp#L196); clave H-pow-05 (lectura LE verificada)
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-1:A-231, plan-2:A-246, plan-2:A-247, plan-4:A-247, plan-4:A-248,
plan-4:A-282.

### S11-08 (sección 11, pero el hecho es de PoW). Bordes de la verificación de prueba de trabajo

**Veredicto: verificado** (computación exacta + recomputación del vector RandomX; la
sonda de submit_block no puede ejercitar D > 1 en regtest con dificultad fija 1).

Aritmética sobre la regla de H-pow-09 (computación 2026-12-18):

- D = 226807339040 sobre el resultado `d0402d68…e0a8` del vector del plan:
  `int_LE(resultado) × D > 2^256 − 1` ⇒ no cumple ✓ (la afirmación dice «debe fallar»).
- D = 3: `(2^256 − 1) // 3` pasa (`× 3 = 2^256 − 3 ≤ 2^256 − 1`) y el inmediato superior
  falla (`× 3 = 2^256 > 2^256 − 1`) ✓.
- D = 1: `ff × 32` = 2^256 − 1 pasa ✓.

El vector RandomX del plan (altura 2286447, semilla 2285568) se recomputa en la tanda
(`m5-bloques.json#pow.vector_randomx`): el resultado coincide con el que cita el plan.
(El resultado de la aritmética no depende del RandomX: se toma el hash citado.)

**Entrada propuesta:**

```yaml
- id: H-pow-10
  seccion: 11
  enunciado: "Bordes de check_hash: con D = 226807339040 el resultado d0402d6834e26fb94a9ce38c6424d27d2069896a9b8b1ce685d79936bca6e0a8 del vector RandomX de altura 2286447 no cumple el objetivo; con D = 3 el entero LE (2^256−1)//3 pasa y el inmediato superior falla; con D = 1 todos los 0xff pasan."
  valor: "ver evidencia"
  evidencia: resultados/evidencia-regtest/m5-bloques.json#pow (aritmética + recomputación del vector); resultado computado en resultados/verificacion-regtest.md sección S11-08
  verificado_en: computation
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-1:A-351, plan-1:A-352.

---

## Sección 8 — Dificultad

### S8-04. span = max(1, t[hi−1] − t[lo]) y work = C[hi−1] − C[lo]; D = ⌈work × 120 / span⌉ (si time_span ≤ 0 se usa 1; dw debe ser > 0; permutar los timestamps dentro de la ventana no cambia el resultado, y con todos iguales span vale 1)

**Veredicto: verificado** (fuente + corpus + fórmula ya verificada). La sonda regtest
del clamp es imposible: `generateblocks` no permite fijar timestamps, y para que el span
de la ventana recortada (600 timestamps) sea 0 harían falta 600 bloques con el mismo
timestamp.

- Clamp: `next_difficulty` de monerod v0.18.5.4 (`difficulty.cpp`): tras ordenar los
  timestamps, `uint64_t time_span = timestamps[cut_end - 1] - timestamps[cut_begin]; if
  (time_span == 0) time_span = 1;` — como están ordenados, span ≥ 0 y el clamp es
  exactamente `max(1, span)` ✓. El libro de Cuprate lo documenta igual («If timeSpan is 0
  we set it to 1», footnote a difficulty.cpp#L231).
- Orden: los timestamps se ordenan antes de recortar (`sort(timestamps...)`), así que
  permutarlos dentro de la ventana no cambia el resultado ✓ (H-dif-05 ya lo fija).
- `work = C[hi−1] − C[lo]` debe ser > 0: `assert(total_work > 0)` en la fuente (en
  builds de release el assert no opera; si total_work = 0, D sale 0 ⇒ «difficulty
  overhead» ⇒ bloque inválido; ver S8-07). plan-3:A-205 («dw debe ser mayor que 0») es
  correcta como requisito.
- La fórmula general con techo ya está en la clave (H-dif-06, verificada contra los
  últimos 1000 bloques de mainnet, H-dif-10).

**Entrada propuesta:**

```yaml
- id: H-dif-15
  seccion: 8
  enunciado: "El lapso de tiempo de la ventana es ts[hi−1] − ts[lo] con los timestamps ordenados; si vale 0 se usa 1 (clamp de monerod). El trabajo total C[hi−1] − C[lo] debe ser mayor que 0; si es 0 la dificultad calculada es 0 y el bloque se rechaza («difficulty overhead»)."
  valor: "span = max(1, t[hi−1] − t[lo])"
  evidencia: fuente monerod v0.18.5.4 src/cryptonote_basic/difficulty.cpp (next_difficulty: sort + `if (time_span == 0) time_span = 1` + assert(total_work > 0)); corpus/documentos/cuprate-monero-book.md (sección Difficulty, footnotes difficulty.cpp#L222,#L231); clave H-dif-05/H-dif-06
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-1:A-243, plan-3:A-204, plan-3:A-205, plan-2:A-261,
plan-4:A-262, plan-2:A-368.

### S11-10. Con timestamps iguales y C = [100, 102], la dificultad esperada es 240

**Veredicto: verificado** (computación exacta sobre la fórmula verificada + clamp).

work = C[hi−1] − C[lo] = 102 − 100 = 2; timestamps iguales ⇒ span = 0 ⇒ clamp a 1
(H-dif-15); D = ⌈2 × 120 / 1⌉ = (240 + 1 − 1) / 1 = 240 ✓ (computación 2026-12-18).
Cierra el hueco conocido del README («dificultad con lapso de tiempo 0: no se dio en la
cadena minada») por vía de fuente + aritmética; la sonda regtest es imposible (ver
S8-04).

**Entrada propuesta:**

```yaml
- id: H-dif-16
  seccion: 11
  enunciado: "Ejemplo del clamp de lapso: con timestamps iguales en la ventana y C = [100, 102], la dificultad es 240 (work = 2, span = 0 → 1, D = ⌈2 × 120 / 1⌉)."
  valor: 240
  evidencia: resultados/verificacion-regtest.md sección S11-10 (computación); clave H-dif-06 (fórmula) y H-dif-15 (clamp, propuesta)
  verificado_en: computation
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-1:A-357.

### S8-07. CD(h) = CD(h−1) + D; debe ser menor que 2^128; si la dificultad calculada es ≥ 2^128 (o el trabajo total ≤ 0), monerod devuelve 0 por desborde y el bloque es inválido

**Veredicto: parcial.** La fórmula general ya está en la clave (H-dif-08) y el
comportamiento de desborde queda verificado por fuente; la sonda regtest es imposible
(alcanzar CD ≥ 2^128 requeriría 2^128 bloques).

- «CD(h) = CD(h−1) + D»: H-dif-08 ✓ (fuente: `bei.cumulative_difficulty += current_diff`,
  blockchain.cpp:1994).
- «si la dificultad calculada es ≥ 2^128, monerod devuelve 0»: fuente
  `difficulty.cpp`: `if (res > max128bit) return 0;` con `max128bit = 2^128 − 1` — es
  decir, D ≥ 2^128 ⇒ 0 ✓ (plan-2:A-264, plan-4:A-266).
- «trabajo total ≤ 0 ⇒ 0»: total_work es sin signo; si vale 0, D = (0 + span − 1)/span = 0
  ⇒ se devuelve 0 ✓ (plan-4:A-264). El assert `total_work > 0` solo opera en debug.
- «el bloque es inválido»: D = 0 ⇒ `CHECK_AND_ASSERT_MES(diffic, false, "difficulty
  overhead.")` (blockchain.cpp:1621, 4118) ✓.
- «CD debe ser menor que 2^128»: cierto por tipo (`difficulty_type` = uint128), pero
  monerod no lo comprueba ni satura: la suma es modular (sin check de desborde en la
  fuente). plan-3:A-207 («limitado a 128 bits») es imprecisa: es wrap, no clamp.

**Entrada propuesta** (solo el desborde de D; la fórmula ya está en H-dif-08):

```yaml
- id: H-dif-17
  seccion: 8
  enunciado: "Si la dificultad calculada para un bloque es ≥ 2^128 (o el trabajo total de la ventana es 0), monerod devuelve 0 y el bloque se rechaza («difficulty overhead»); la dificultad acumulada se guarda en 128 bits sin comprobación de desborde (suma modular)."
  valor: "D ≥ 2^128 → 0 → bloque inválido"
  evidencia: fuente monerod v0.18.5.4 src/cryptonote_basic/difficulty.cpp (`if (res > max128bit) return 0`) y src/cryptonote_core/blockchain.cpp:1621,4118; clave H-dif-08
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

Filas que decide: plan-2:A-264, plan-4:A-264, plan-4:A-266. Parcial: plan-1:A-247
(fórmula, ya en H-dif-08; «debe ser menor que 2^128» cierto por tipo) y plan-3:A-207
(«limitado a 128 bits» impreciso: wrap modular).
---

## Sección 1 — Framing Levin (S1-10..S1-51)

Evidencia de la tanda: `evidencia-regtest/m5-levin.json` (suite de sondas Levin,
`verificacion/sondas_m5_levin.py`) y `evidencia-regtest/m5-tiempos.json` (idle_240).
Fuente: monerod v0.18.5.4 — `contrib/epee/include/net/levin_base.h`,
`levin_protocol_handler_async.h`, `abstract_tcp_server2.inl`,
`src/cryptonote_protocol/cryptonote_protocol_handler.inl`,
`src/cryptonote_core/blockchain.cpp`.

### S1-10. Marcadores de fragmentación de flags: 4 = inicio, 0 = continuación, 8 = fin, 12 = dummy

**Veredicto: verificado** (sonda + fuente).

- Constantes (fuente `levin_base.h:79-82`): `LEVIN_PACKET_REQUEST 0x1`,
  `LEVIN_PACKET_RESPONSE 0x2`, `LEVIN_PACKET_BEGIN 0x4`, `LEVIN_PACKET_END 0x8`.
  «Dummy» = BEGIN|END (4|8 = 12): `levin_protocol_handler_async.h:469-471`
  (`both_flags = BEGIN|END` → «noise message, skip to next message»).
- Sonda (`m5-levin.json#frag_ping`): mensaje de 2 fragmentos (BEGIN, END) y de 3
  (BEGIN, continuación sin bits, END) reensamblados y respondidos (1003 → respuesta
  código 1 en todos los casos); tramas «ruido» con flags 4|8 ignoradas sin respuesta
  ni corte (`ruido_command_0`, `ruido_command_5555`: `vida_despues: true`).

Filas que decide: plan-1:A-021..024, plan-2:A-023, plan-3:A-017/018/022..025,
plan-4:A-014/020/021.

### S1-11. Reensamblado de fragmentos: se concatenan los cuerpos hasta el fragmento con marcador 8; el resultado lleva un encabezado Levin normal con su cuerpo; el padding externo se descarta

**Veredicto: verificado** (sonda + fuente).

- Fuente (`levin_protocol_handler_async.h:473-495`): los cuerpos se acumulan en
  `m_fragment_buffer`; al llegar END se relee el encabezado interno (`bucket_head2`),
  `inner_size = m_cb`, y `buff_to_invoke` pasa a ser el cuerpo interno.
- Sonda: `frag3_begin_cont_end` y `frag_con_padding` (padding externo) → monerod
  responde el ping embebido (código 1): el padding externo se descarta y el mensaje
  reensamblado se procesa con su encabezado normal.

Filas que decide: plan-1:A-035..037, plan-2:A-033, plan-3:A-026/027.

### S1-12. El envoltorio de fragmentación usa command 0 y no lleva los bits 1 ni 2 de flags

**Veredicto: parcial.** La convención de emisor no se puede observar (monerod no
fragmenta en regtest: sus mensajes son chicos) y el receptor NO la exige.

- Sonda (`frag_command_no_cero`): envoltorio con command ≠ 0 → monerod reensambla y
  responde igual (código 1). No hay rechazo por command no-cero ni por bits 1/2.
- Fuente: la fragmentación es sólo de recepción (`levin_protocol_handler_async.h`);
  no hay código de emisor que fragmente.

Filas que decide: plan-3:A-021 (como descripción del formato, no como requisito del
receptor).

### S1-13. Una trama fragmentada lleva have_to_return_data=0

**Veredicto: parcial.** Igual que S1-12: el receptor acepta `htrd=1` en envoltorios de
fragmento (`frag_htrd_1` → respuesta código 1); no es requisito. Monerod no fragmenta
en regtest, así que el lado emisor no es observable.

Filas que decide: plan-1:A-034 (como descripción, no como requisito).

### S1-14. Un mensaje de ruido lleva flags BEGIN|END (4|8) a la vez y command 0

**Veredicto: verificado** (sonda + fuente).

- Sonda: tramas con flags 4|8 y command 0 (`ruido_command_0`) y command 5555
  (`ruido_command_5555`): sin respuesta, sin corte, conexión viva después.
- Fuente: `levin_protocol_handler_async.h:469-471` — BEGIN|END a la vez = «noise
  message», se salta sin despachar.

Filas que decide: plan-2:A-032.

### S1-16. Si el buffer de reensamblado de fragmentos supera 100 000 000 bytes, la conexión se cierra

**Veredicto: verificado** (sonda + fuente).

- Sonda (`limite_fragmentos`): 96 fragmentos (~100 663 296 bytes de cuerpo acumulados)
  → cierre a los 1.9 s.
- Fuente (`levin_protocol_handler_async.h:422-430`): `cb > max_packet_size − cache −
  fragment_buffer` → «Maximum packet size exceed!» → cierre; post-handshake
  `max_packet_size = LEVIN_DEFAULT_MAX_PACKET_SIZE = 100 000 000`
  (`levin_base.h:77`).

Filas que decide: plan-2:A-034.

### S1-17. El tamaño máximo de un paquete Levin es 100 000 000 bytes (LEVIN_DEFAULT_MAX_PACKET_SIZE); un mensaje con Size mayor hace que se cierre la conexión

**Veredicto: verificado** (sonda + fuente).

- Fuente (`levin_base.h:76-77`): `LEVIN_INITIAL_MAX_PACKET_SIZE 256*1024` (pre-handshake),
  `LEVIN_DEFAULT_MAX_PACKET_SIZE 100000000` (post-handshake).
- Chequeo al parsear el encabezado (`levin_protocol_handler_async.h:617-626`):
  `m_cb > min(max_packet_size, get_max_bytes(comando))` → «Maximum packet size
  exceed!» → cierre.
- Sonda (`limite_post_handshake`): command 2001 con cb=100 000 000 → aceptado (sin
  corte); cb=100 000 001 → corte a los 0.51 s. (El límite por comando de 2001 es
  128 MB — `connection_context.cpp:50-51` — así que el efectivo es el global de 100 M.)

Filas que decide: plan-2:A-028/169, plan-4:A-023/177/339.

### S1-18. Antes de completar el handshake, el límite de tamaño de mensaje es 262 144 bytes (256 KiB)

**Veredicto: verificado con matiz** (sonda + fuente).

- Fuente: pre-handshake `max_packet_size = 262144` (`levin_base.h:76`), pero el límite
  efectivo es `min(262144, get_max_bytes(comando))` con la tabla por comando
  (`connection_context.cpp:37-71`): 1001/1002 → 65 536; 1003/1007 → 4 096; 2006 →
  512 KiB; resto según tabla (default: sin límite, `SIZE_MAX`).
- Sonda (`limite_pre_handshake`): 2006 cb=262 144 → sin corte; cb=262 145 → corte 0.0 s
  (min(262144, 512K) = 262144). 1001 cb=65 536 → sin corte; cb=65 537 → corte 0.0 s
  (min(262144, 65536) = 65536). El enunciado es correcto como cota global; por comando
  el límite efectivo puede ser menor.

Filas que decide: plan-2:A-029, plan-4:A-176 (con el matiz por comando).

### S1-21. A un invoke de comando desconocido se responde con el mismo command, return_code −6 (LEVIN_ERROR_CONNECTION_HANDLER_NOT_DEFINED) y cuerpo vacío (sección raíz de 10 bytes)

**Veredicto: parcial.** El núcleo se verifica; el detalle «sección raíz de 10 bytes»
está refutado.

- Sonda (`comando_desconocido`): pedido 1099 → respuesta command 1099, return_code −6,
  cb=0 (cuerpo vacío, 0 bytes — no 10); 999999 → igual. Notificación 1098: sin
  respuesta, sin corte; la conexión sigue viva (`vida_despues: true`).
- La sección raíz vacía en PS serían 9 bytes (firma 8 + count 0), no 10; de todos
  modos monerod no manda cuerpo alguno (cb=0).

Filas que decide: plan-1:A-146/147, plan-2:A-051/052, plan-3:A-099, plan-4:A-073/074/167
(core verificado; el «cuerpo de 10 bytes» de los enunciados que lo incluyan, refutado).

### S1-42. Un par puede enviar los pedidos administrativos 1003 y 1007 durante el handshake; el handshake no se invierte (el par no envía un 1001 como invitación)

**Veredicto: verificado** (sonda).

- Sonda (`admin_pre_handshake`): 1003 sin handshake → respuesta código 1 (peer_id +
  status OK); 1007 sin handshake → respuesta código 1; después el 1001 del par se
  procesa y monerod manda su 2006. `monerod_envio_1001_como_invitacion: false`:
  monerod nunca invita con 1001, espera el handshake del par.
- 1003 sin handshake ya está en la clave (H-ka-01); el 1007 y «no invierte» son nuevos.

Filas que decide: plan-1:A-142/143.

### S1-43. have_to_return_data: se escribe 01 en pedidos y 00 en respuestas/notificaciones (cubierto por la clave); al leer, 00 es falso y cualquier otro byte es verdadero; vale 00 en fragmentos y dummies

**Veredicto: verificado con matiz** (sonda + fuente).

- Lectura (fuente `levin_protocol_handler_async.h:552`: `if
  (m_current_head.m_have_to_return_data)`): 0 = no responde; ≠0 = responde. Sonda
  (`htrd`): byte 0x00 → sin respuesta en 8.12 s; 0x02 y 0xff → respuesta código 1.
- Escritura de monerod (`admin_pre_handshake#comandos_recibidos`): respuestas
  (1003/1007/1001) con htrd=0; 2006 (enviado vía `post_notify`,
  `cryptonote_protocol_handler.inl:278/741`) con htrd=0; 1002 (vía
  `async_invoke_remote_command2`, `net_node.inl:1272`) con htrd=1. Matiz: 2006 es un
  «pedido» que espera 2007 pero se manda como notificación (htrd=0); el cruce de
  respuestas se hace por el estado de la conexión, no por htrd.
- «Vale 00 en fragmentos y dummies»: monerod no fragmenta en regtest (no observable);
  el receptor acepta htrd≠0 en envoltorios de fragmento (S1-13).

Filas que decide: plan-1:A-011, plan-2:A-013, plan-4:A-009.

### S1-50. Cuando un pedido de cadena incluye el génesis, la respuesta ofrece solo el génesis: total_height = 1, cumulative_difficulty = 1, m_block_ids contiene solo el id del génesis y la respuesta no trae cuerpos

**Veredicto: refutado** (sonda + fuente).

- Sonda (`cadena_genesis`): 2006 con locator=[génesis] → monerod responde un 2007 de
  9 173 bytes (cb 9 140) con `total_height=221`, `cumulative_difficulty=221`, los ids
  de toda la cadena y `first_block` (blob del bloque en `m_block_ids[1]`).
- Fuente (`cryptonote_protocol_handler.inl:1790-1815`): `handle_request_chain` →
  `find_blockchain_supplement(locator)` devuelve la cadena desde el punto de split; si
  hay ≥2 ids agrega `first_block = block_to_blob(m_block_ids[1])`.

Filas que decide: plan-3:A-073, plan-3:A-074, plan-3:A-075 (refutadas: la respuesta
trae la cadena completa, no sólo el génesis, y sí trae un cuerpo).

### S1-51. Si un par no ofrece el génesis en respuesta a un pedido de cadena, se cierra la conexión por red incompatible

**Veredicto: refutado** (sonda + fuente, en ambas direcciones).

- Dirección pedido (2006 del par): locator sin génesis → monerod loguea «Client sent
  wrong NOTIFY_REQUEST_CHAIN: genesis block mismatch ... dropping connection»
  (`blockchain.cpp:2399-2403`) y «Failed to handle NOTIFY_REQUEST_CHAIN»
  (`cryptonote_protocol_handler.inl:1800-1803`) pero NO cierra: el handler devuelve 1
  sin `drop_connection`. Sonda (`cadena_sin_genesis#a_locator_sin_genesis`): sin corte
  en 6 s. (El log dice «dropping» pero el código no suelta la conexión.)
- Dirección respuesta (2007 del par sin génesis): `handle_response_chain_entry` no
  exige génesis; basta que los ids matcheen la cadena de monerod (prevalidate).
  Evidencia: idle_240 r2 (`m5-tiempos.json`): 2007 con ids 211-220 sin génesis →
  aceptado, conexión viva 146 s.
- El mensaje «red incompatible» no existe en la fuente.

Filas que decide: plan-3:A-076 (refutada).

### Entrada propuesta (Sección 1)

```yaml
- id: H-levin-12
  seccion: 1
  enunciado: "Fragmentación Levin: marcadores 4=BEGIN, 0=continuación, 8=END; BEGIN|END (12) a la vez = trama de ruido que se salta sin respuesta ni corte. El reensamblado concatena cuerpos hasta END y procesa el mensaje con su encabezado Levin interno; el padding externo se descarta. El receptor no exige command 0 ni htrd=0 en el envoltorio (acepta command ≠ 0 y htrd=1); monerod no fragmenta como emisor en regtest."
  valor: "BEGIN=4, CONT=0, END=8, dummy=BEGIN|END; envoltorio no estricto"
  evidencia: "evidencia-regtest/m5-levin.json#frag_ping (frag2/frag3/con_padding/command_no_cero/htrd_1 respondidos; ruido_command_0/5555 ignorados); fuente levin_base.h:79-82, levin_protocol_handler_async.h:469-495"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-levin-13
  seccion: 1
  enunciado: "Límite de tamaño Levin: al parsear el encabezado, monerod cierra si m_cb > min(max_packet_size, get_max_bytes(comando)); max_packet_size = 262144 pre-handshake (LEVIN_INITIAL_MAX_PACKET_SIZE) y 100000000 post-handshake (LEVIN_DEFAULT_MAX_PACKET_SIZE). Límites por comando (connection_context.cpp): 1001/1002→65536, 1003/1007→4096, 2003→2MB, 2006→512KB, 2007/2010→4MB, 2008/2001/2004/3000→128MB, 2009→1MB, resto sin límite. El buffer de reensamblado de fragmentos también se corta al superar max_packet_size (~100.6MB observados)."
  valor: "cb > min(262144|100000000, por-comando) → cierre"
  evidencia: "evidencia-regtest/m5-levin.json#limite_pre_handshake (2006: 262144 ok/262145 corte; 1001: 65536 ok/65537 corte), #limite_post_handshake (2001: 100000000 ok/100000001 corte 0.51s), #limite_fragmentos (cierre 1.9s); fuente levin_base.h:76-77, connection_context.cpp:37-71, levin_protocol_handler_async.h:422-430,617-626"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-levin-14
  seccion: 1
  enunciado: "Comando desconocido: monerod responde un invoke con el mismo command, return_code −6 (LEVIN_ERROR_CONNECTION_HANDLER_NOT_DEFINED) y cuerpo vacío (cb=0, no una sección raíz de 10 bytes); una notificación a comando desconocido se ignora sin respuesta ni corte."
  valor: "invoke desconocido → mismo command, −6, cb=0"
  evidencia: "evidencia-regtest/m5-levin.json#comando_desconocido (1099 y 999999 → −6 cb=0; notify 1098 ignorado, vida_despues true)"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-levin-15
  seccion: 1
  enunciado: "have_to_return_data (byte 16 del encabezado): monerod escribe 0 en respuestas y en notificaciones (incluido 2006, enviado vía post_notify aunque espere 2007) y 1 en invokes (1002 vía async_invoke_remote_command2); al leer trata 0 como falso y cualquier otro byte como verdadero. El cruce pedido/respuesta de los 2xxx se hace por el estado de la conexión, no por htrd."
  valor: "escritura: 0 rsp/notif, 1 invoke; lectura: 0=falso, ≠0=verdadero"
  evidencia: "evidencia-regtest/m5-levin.json#htrd (0x00 sin respuesta; 0x02/0xff responden), #admin_pre_handshake#comandos_recibidos (rsp htrd=0; 2006 htrd=0; 1002 htrd=1); fuente levin_protocol_handler_async.h:552, cryptonote_protocol_handler.inl:278/741, net_node.inl:1272"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-ka-16
  seccion: 1
  enunciado: "1007 (support_flags) también se responde sin handshake previo; monerod no invierte el handshake: nunca manda un 1001 como invitación, espera el 1001 del par (tras el cual manda su 2006 si la cadena difiere)."
  valor: "1003/1007 respondidos pre-handshake; sin invitación 1001"
  evidencia: "evidencia-regtest/m5-levin.json#admin_pre_handshake (1003 y 1007 → código 1; monerod_envio_1001_como_invitacion false); cf. H-ka-01 (1003)"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-sync-17
  seccion: 1
  enunciado: "Génesis en pedido/respuesta de cadena: el locator de un 2006 debe terminar en el génesis; si no, monerod loguea «genesis block mismatch ... dropping connection» pero NO cierra la conexión (el handler devuelve 1). Un 2006 con locator=[génesis] recibe un 2007 con la cadena completa desde el split (total_height, CD, ids, weights) más first_block (blob de m_block_ids[1]) si hay ≥2 ids. Un 2007 del par sin génesis se acepta si sus ids matchean la cadena de monerod (prevalidate); no se exige génesis en la respuesta."
  valor: "locator 2006 sin génesis → error logueado sin corte; 2007 sin génesis aceptado si ids matchean"
  evidencia: "evidencia-regtest/m5-levin.json#cadena_genesis (2007 de 9173 bytes: total_height 221, CD 221, first_block), #cadena_sin_genesis (sin corte en 6s); m5-tiempos.json#idle_240 (2007 sin génesis aceptado); fuente blockchain.cpp:2399-2403, cryptonote_protocol_handler.inl:1790-1815; log monerod «genesis block mismatch» sin CLOSE"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
```

---

## Sección 2 (continuación) — Portable storage y varint

Evidencia: `evidencia-regtest/m5-levin.json#epee_tipos` y
`evidencia-regtest/m5-bloques.json#submit_block`. Fuente:
`contrib/epee/include/storages/portable_storage_base.h`,
`portable_storage_from_bin.h`, `src/common/varint.h` de monero v0.18.5.4.

Advertencia de método: en la sonda `epee_tipos` los campos especiales (`x`) se
agregaron después de la sección raíz declarada con count 1, por lo que monerod los
ignora como datos sobrantes: los casos tipo1-4/7/9/13, anidamiento y
arreglo_cuenta_grande NO ejercitaron el parseo de esa marca (respuesta 1002 código 1
en todos). Los veredictos de marca apoyados sólo en sonda quedan sin evidencia
conductual; la fuente es decisiva para las constantes.

### S2-02. Marcas de tipo 1, 2, 3 y 4 = int64, int32, int16, int8 (complemento a dos, little-endian, 8/4/2/1 bytes)

**Veredicto: verificado** (fuente). `portable_storage_base.h:52-55`:
`SERIALIZE_TYPE_INT64 1`, `INT32 2`, `INT16 3`, `INT8 4`. Los anchos (8/4/2/1) son
inherentes al tipo; little-endian consistente con lo observado monerod↔librería en el
resto de las marcas. Sonda no concluyente (ver advertencia).

Filas que decide: plan-1:A-096, plan-2:A-092..095, plan-3:A-110, plan-4:A-114..117.

### S2-03. Marca de tipo 7 = uint16 (2 bytes little-endian); las marcas 5/6/8 (u64/u32/u8) ya están en la clave

**Veredicto: verificado** (fuente + observación). `portable_storage_base.h:58`:
`SERIALIZE_TYPE_UINT16 7`. Observación: la sonda de handshake manda `rpc_port` como
u16 dentro de node_data y monerod lo acepta; H-hs-23 (congelada) ya observó rpc_port
como tipo 7 en peerlist de mainnet.

Filas que decide: plan-1:A-097, plan-3:A-111, plan-4:A-120.

### S2-04. Marca de tipo 9 = double, 8 bytes IEEE-754 binary64 little-endian

**Veredicto: verificado** (fuente). `portable_storage_base.h:60`:
`SERIALIZE_TYPE_DOUBLE 9`; 8 bytes = `sizeof(double)` IEEE-754, LE nativo.

Filas que decide: plan-1:A-098, plan-2:A-100, plan-3:A-112, plan-4:A-122.

### S2-07. Marca de tipo 13 (0x0d) = ARRAY (arreglo anidado)

**Veredicto: verificado** (fuente). `portable_storage_base.h:64`:
`SERIALIZE_TYPE_ARRAY 13`; `:66`: `SERIALIZE_FLAG_ARRAY 0x80` (la marca de arreglo se
combina con el tipo). Sonda no concluyente (ver advertencia).

Filas que decide: plan-1:A-102, plan-2:A-104, plan-3:A-116, plan-4:A-126/128 (la
marca; el matiz de «arreglos anidados» de plan-4 queda como descripción de formato).

### S2-09. Si las firmas o la versión del cuerpo no coinciden, el mensaje es inválido y la conexión se cierra

**Veredicto: parcial** (sonda). Firma PS inválida (`firma_ps_invalida`) y versión PS
inválida (`version_ps_invalida`): monerod responde el 1002 con return_code −1
(`cb=0`) y NO cierra la conexión. «Mensaje inválido» ✓ (error −1); «la conexión se
cierra» ✗ para errores de portable storage dentro de un trama Levin válida. El corte
por bytes que no empiezan con la firma Levin ya está en la clave (nivel Levin).

Filas que decide: plan-2:A-090 (parcial: inválido ✓, corte ✗).

### S2-11. Límites de lectura del varint: como máximo 10 bytes y valor menor que 2^64; en un u64 el décimo byte es 00 o 01; un V_b de un byte representa valores de a lo sumo 255

**Veredicto: parcial** (fuente + sonda). `varint.h:94-118`: chequeo de desborde
`shift + 7 >= bits && byte >= 1 << (bits − shift)` → `EVARINT_OVERFLOW`: en u64 el
décimo byte debe ser 00/01 y el valor es < 2^64 ✓; 11 bytes inalcanzables para
codificaciones válidas. Sonda: `timestamp_10bytes_desborde` (9×0x81 + 0x02) → −6 ✓;
`timestamp_11_bytes` → −6 ✓. El detalle «V_b de un byte ≤ 255» está REFUTADO: con 7
bits por byte, un varint de un byte vale ≤ 127 (`varint.h:110`:
`write |= (byte & 0x7f) << shift`).

Filas que decide: plan-2:A-120 ✓, plan-3:A-122 ✓, plan-4:A-145 ✓, plan-1:A-163 ✓;
plan-1:A-164 refutada (≤127, no ≤255).

### S2-12. La codificación no canónica del varint (p. ej. la secuencia 80 00) es un error al leer; una codificación de 11 bytes también es error

**Veredicto: verificado** (fuente + sonda). `varint.h:108-110`: `byte == 0 &&
shift != 0` → `EVARINT_REPRESENT` (80 00 es error ✓); 11 bytes → desborde en el
décimo (`:104-107`) ✓. Sonda: `timestamp_no_minimo_8000` → −6 «Wrong block blob» ✓;
`timestamp_11_bytes` → −6 ✓.

Filas que decide: plan-2:A-121/349/350, plan-4:A-341.

### S2-14. La profundidad máxima de anidamiento aceptada al leer una sección es 100

**Veredicto: verificado** (fuente). `portable_storage_from_bin.h:42`:
`EPEE_PORTABLE_STORAGE_RECURSION_LIMIT_INTERNAL 100`; `:96`: al superar el límite lanza
«Wrong blob data in portable storage: recursion limitation (100) exceeded». Sonda no
concluyente (los casos de anidamiento eran datos sobrantes — ver advertencia).

Filas que decide: plan-2:A-131 (fuente).

### S2-15. Una cantidad de elementos mayor que los bytes restantes es un error de parseo

**Veredicto: parcial** (fuente estructural; sonda no concluyente). El lector
(`portable_storage_from_bin.h:106-107`)_trackea puntero y cantidad de bytes restantes
y falla al leer entradas más allá del buffer; la chequeo exacta «count > restantes» no
se localizó nombrada en el lector. Sonda (`arreglo_cuenta_grande`): inválida (campo
sobrante, ignorado — ver advertencia).

Filas que decide: plan-2:A-132 (parcial).

### Entradas propuestas (Sección 2)

```yaml
- id: H-epee-17
  seccion: 2
  enunciado: "Marcas de tipo de portable storage (SERIALIZE_TYPE_*): 1=int64, 2=int32, 3=int16, 4=int8 (complemento a dos, little-endian, 8/4/2/1 bytes), 5=u64, 6=u32, 7=u16, 8=u8, 9=double (IEEE-754 binary64 LE, 8 bytes), 10=string, 11=bool, 12=object, 13=array; la marca de arreglo se combina con el tipo vía FLAG_ARRAY 0x80."
  valor: "marcas 1-13 + FLAG_ARRAY 0x80"
  evidencia: "fuente portable_storage_base.h:52-66 (monerod v0.18.5.4); marcas 5/6/8 ya en la clave; rpc_port u16 observado (H-hs-23)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
- id: H-epee-18
  seccion: 2
  enunciado: "Varint CryptoNote (u64, src/common/varint.h): a lo sumo 10 bytes, valor < 2^64; en el décimo byte el valor debe ser 0 o 1 (si no EVARINT_OVERFLOW); un byte 0x00 que no es el primero es representación no canónica (EVARINT_REPRESENT, p. ej. 80 00); un varint de un byte vale a lo sumo 127 (7 bits por byte), no 255."
  valor: "≤10 bytes, <2^64, décimo byte 00/01, 0x00 no inicial = error, 1 byte ≤ 127"
  evidencia: "fuente varint.h:94-118; evidencia-regtest/m5-bloques.json#submit_block (timestamp_11_bytes → −6; timestamp_10bytes_desborde → −6; timestamp_no_minimo_8000 → −6)"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-epee-19
  seccion: 2
  enunciado: "Firma o versión de portable storage inválidas dentro de una trama Levin válida: monerod responde con return_code −1 (cuerpo vacío) y NO cierra la conexión; el corte por firma inválida ocurre sólo a nivel Levin (bytes que no empiezan con la firma Levin)."
  valor: "PS inválida → respuesta −1, sin corte"
  evidencia: "evidencia-regtest/m5-levin.json#epee_tipos (firma_ps_invalida y version_ps_invalida → 1002 return_code −1, cb 0, cerrada_en null)"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-epee-20
  seccion: 2
  enunciado: "Portable storage: la profundidad de anidamiento de secciones tiene límite 100 (EPEE_PORTABLE_STORAGE_RECURSION_LIMIT_INTERNAL; excederlo lanza «recursion limitation (100) exceeded»); una cantidad de elementos mayor que los bytes restantes hace fallar la lectura (el lector trackea bytes restantes; la chequeo exacta no está nombrada en la fuente)."
  valor: "límite de recursión 100; count > restantes → fallo de lectura"
  evidencia: "fuente portable_storage_from_bin.h:42,96,106-107; sonda de anidamiento no concluyente (datos sobrantes)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

---

## Sección 3 (continuación) — Handshake y datos de nodo

Evidencia: `evidencia-regtest/m5-handshake.json` (top_version y tipos de node_data,
rerun corregido), `evidencia-regtest/m5-tiempos.json`,
`evidencia-regtest/m5-levin.json`. Fuente: `cryptonote_protocol_handler.inl`
(`process_payload_sync_data`), `p2p_protocol_defs.h`, `connection_context`.

### S3-02. En node_data, rpc_port es u16 y rpc_credits_per_hash es u32 (peer_id u64 y support_flags u32 ya están en la clave)

**Veredicto: verificado** (fuente). `p2p_protocol_defs.h:185-195`
(`basic_node_data`): `network_id` (uuid, POD blob), `my_port` u32, `rpc_port` **u16**,
`rpc_credits_per_hash` **u32**, `peer_id`, `support_flags` u32; los campos RPC son
`KV_SERIALIZE_OPT(…, 0)`. Coherente con la sonda (rpc_port u16 aceptado) y H-hs-23.

Filas que decide: plan-1:A-117/118, plan-2:A-057, plan-3:A-130/131, plan-4:A-078/079/135.

### S3-07. monerod valida top_version contra la versión ideal de hard fork para current_height−1 y corta la conexión si difiere

**Veredicto: verificado** (sonda + fuente). `process_payload_sync_data`
(`cryptonote_protocol_handler.inl:440-453`): si `current_height > 0`,
`version = get_ideal_hard_fork_version(current_height − 1)`; si `version >= 6 &&
version != top_version` → `return false` → log «process_payload_sync_data returned
false, dropping connection» y corte. Sonda (`m5-handshake.json`, rerun corregido): a
altura 221 (ideal 16) con top_version 0/15/17 u omitido → sin respuesta y corte 0.0 s;
con 16 → respuesta código 1, conexión viva. H-hs-26 (congelada) ya fijaba v0 → corte
a altura real.

Filas que decide: plan-1:A-134, plan-2:A-141/142/161, plan-4:A-153/154/171.

### S3-09. Un par puede omitir top_version cuando current_height−1 es menor que 1 009 827

**Veredicto: refutado** (sonda + fuente). La regla no es un umbral de altura fijo:
top_version sólo se chequea cuando `ideal(current_height − 1) >= 6`
(`cryptonote_protocol_handler.inl:441-444`). Sonda: a altura 221
(current_height−1 = 220 < 1 009 827) omitir top_version → corte 0.0 s (en regtest
ideal(220) = 16 ≥ 6); a altura 1 (ideal(0) < 6) omitido/0/16 son aceptados. 1 009 827
es la altura del hard fork v2 de mainnet, ajena a la regla.

Filas que decide: plan-1:A-136 (refutada).

### S3-12. Un par que sincroniza desde un nodo pasa a estado «synchronizing» y lo expulsa si no recibe bloques a tiempo

**Veredicto: parcial** (sonda + fuente). El estado `state_synchronizing` existe
(`cryptonote_protocol_handler.inl:437`; `connection_context`). La expulsión de pares
mudos se observa: `sync_sin_respuesta` (2006 sin responder) → corte a los 24.01 s;
`inactivo_300` → corte a los 44.53 s. La condición de expulsión
(`cryptonote_protocol_handler.inl:240`): `ms > IDLE_PEER_KICK_TIME (240 s) ||
(m_expect_response && ms > NON_RESPONSIVE_PEER_KICK_TIME (20 s))`. Los tiempos
observados (24.01 s / 44.53 s) no cuadran exactos con 20 s (polling/score); el
enunciado «no recibe bloques a tiempo» corresponde a «no responde los pedidos».

Filas que decide: plan-2:A-148 (parcial).

### Entradas propuestas (Sección 3)

```yaml
- id: H-hs-29
  seccion: 3
  enunciado: "top_version en el handshake: monerod sólo lo valida cuando get_ideal_hard_fork_version(current_height − 1) >= 6; en ese caso debe coincidir con la versión ideal exacta (diferir u omitir ⇒ «process_payload_sync_data returned false, dropping connection» y corte inmediato). Con ideal < 6 (alturas tempranas) cualquier top_version vale, incluido omitido (0)."
  valor: "ideal(current_height−1) ≥ 6 → top_version debe igualar; ideal < 6 → sin chequeo"
  evidencia: "evidencia-regtest/m5-handshake.json (altura 221: 0/15/17/omitido → corte 0.0s; 16 → código 1; altura 1: omitido/0/16 aceptados); fuente cryptonote_protocol_handler.inl:440-453; cf. H-hs-26"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-hs-30
  seccion: 3
  enunciado: "basic_node_data (node_data del handshake): network_id (uuid, POD blob), my_port u32, rpc_port u16, rpc_credits_per_hash u32, peer_id (u64), support_flags u32; rpc_port y rpc_credits_per_hash son opcionales (KV_SERIALIZE_OPT, default 0)."
  valor: "rpc_port u16, rpc_credits_per_hash u32, ambos opcionales"
  evidencia: "fuente p2p_protocol_defs.h:185-195 (monerod v0.18.5.4);rpc_port u16 aceptado por la sonda de handshake"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

---

## Sección 4 — Tiempos, cortes y conexiones (S4-03..S4-17)

Evidencia: `evidencia-regtest/m5-tiempos.json` (tiempos y my_port),
`m5-tiempos.json` (tiempos, my_port, conexiones por IP, bloques inválidos),
`m5-tiempos2.json` (silencio 320 s, encabezado parcial),
`m5-levin.json`. Fuente: `abstract_tcp_server2.inl`,
`cryptonote_protocol_handler.inl`, `net_node.inl`, `net_peerlist.h`,
`cryptonote_config.h` de monero v0.18.5.4.

Nota de entorno: las sondas corren desde la red Docker 10.88.0.0/24 (IPs locales
para monerod), así que los timeouts «remote» (10 s / 300 s) no son observables desde
acá; los «local» (1200 s / 1800 s) sí. El contenedor `evalplan-m5-ping` se levantó
con `--allow-local-ip` (la flag correcta es `--allow-local-ip`, no
`--p2p-allow-local-ip`: `net_node.cpp:151`) para el probe de conexión de vuelta.

### S4-03. monerod cierra una conexión entrante que no envía nada en 10 s (NEW_CONNECTION_TIMEOUT_REMOTE = 10 000 ms)

**Veredicto: parcial** (fuente; conducta no reproducible desde IP local).

- Fuente (`abstract_tcp_server2.inl:60-61,1017`): `NEW_CONNECTION_TIMEOUT_LOCAL
  1200000`, `NEW_CONNECTION_TIMEOUT_REMOTE 10000`; se usa `m_local ? LOCAL : REMOTE`.
  El corte de 10 s aplica sólo a IPs no locales.
- Sonda (`m5-tiempos2.json#muda_320s`): conexión que no envía nada → sin corte en
  320 s (coherente con el timeout local de 1200 s). Falta una sonda desde una IP no
  local para la conducta de 10 s.

Filas que decide: plan-2:A-134 (parcial: constante ✓ para remote; local = 1200 s).

### S4-04. Timeout del handshake de monerod (discrepancia del grupo: 5000 ms vs 10 s)

**Veredicto: parcial** (fuente). El timeout de conexión nueva (pre-inicialización,
donde entra el handshake) es `NEW_CONNECTION_TIMEOUT_REMOTE 10000` para IPs remotas y
`NEW_CONNECTION_TIMEOUT_LOCAL 1200000` para locales (`abstract_tcp_server2.inl:60-61`).
Los 5000 ms de plan-2:A-135 no tienen respaldo en la fuente. Sonda: 320 s de silencio
→ sin corte (IP local, coherente con 1200 s).

Filas que decide: plan-2:A-158 (10 s ✓ como constante para remote); plan-2:A-135
(5000 ms refutado: sin fuente).

### S4-05. monerod cierra una conexión inactiva más de 5 min (DEFAULT_TIMEOUT_MS_REMOTE = 300 000 ms)

**Veredicto: parcial** (fuente; conducta no reproducible desde IP local).

- Fuente (`abstract_tcp_server2.inl:62-63,99-113`): `DEFAULT_TIMEOUT_MS_LOCAL
  1800000`, `DEFAULT_TIMEOUT_MS_REMOTE 300000`; `get_default_timeout()` elige por
  `m_local` (con shift bajo carga agresiva).
- Sonda: 320 s de silencio → sin corte (local: límite 1800 s). Los 300 s sólo se
  observarían desde una IP no local.

Filas que decide: plan-2:A-164, plan-4:A-161 (parcial: constante ✓ para remote).

### S4-06. monerod expulsa a un par del que está sincronizando si no responde en 20 s (NON_RESPONSIVE_PEER_KICK_TIME)

**Veredicto: parcial** (fuente + sonda). Constante ✓: `NON_RESPONSIVE_PEER_KICK_TIME
(20 * 1000000)` μs (`cryptonote_protocol_handler.inl:75`), condición `ms >
IDLE_PEER_KICK_TIME || (context.m_expect_response && ms > NON_RESPONSIVE_PEER_KICK_TIME)`
(`:240`, `:1701`). Conducta: `sync_sin_respuesta` (2006 sin responder) → corte a los
24.01 s; `inactivo_300` → corte a los 44.53 s. Los tiempos observados exceden 20 s
(polling del chequeo y mecanismo de score); no hay un corte exacto a los 20 s.

Filas que decide: plan-2:A-155/156 (parcial: constante ✓; el tiempo efectivo observado
es ~24-45 s según el caso).

### S4-07. monerod expulsa a un par inactivo 240 s (IDLE_PEER_KICK_TIME)

**Veredicto: parcial** (fuente + sonda). Constante ✓: `IDLE_PEER_KICK_TIME (240 *
1000000)` μs (`cryptonote_protocol_handler.inl:74`, condición en `:240`). Conducta:
el par idle fue expulsado antes por el mecanismo de score («dropping idle peer with
negative score», ~26 s; `m5-tiempos.json#idle_240`), nunca se llegó a 240 s. Para
observar el corte de 240 s haría falta mantener el score positivo (par que responde
pings/timed syncs pero no aporta bloques).

Filas que decide: plan-2:A-157 (parcial: constante ✓; conducta no alcanzada).

### S4-08. El timeout de un invoke en monerod es P2P_DEFAULT_INVOKE_TIMEOUT = 120 000 ms; monerod corta si no responde sus pedidos 1002/1007

**Veredicto: parcial** (fuente + sonda). Constante ✓: `P2P_DEFAULT_INVOKE_TIMEOUT
60*2*1000` (2 min) en `cryptonote_config.h:147`, asignada a `m_invoke_timeout`
(`net_node.inl:983`). Conducta: `inactivo_300` fue cortada 8.03 s después del 1002
sin respuesta (corte a los 44.53 s; timed sync a los 36.5 s) — no a los 120 s. El
corte efectivo llegó por otro mecanismo (score/polling, no identificado con
precisión); «corta dentro del timeout de invoke» no se reprodujo como describe
plan-4:A-172.

Filas que decide: plan-2:A-154 (constante ✓); plan-4:A-172 (parcial: el corte ocurre
pero antes del invoke timeout).

### S4-10. monerod corta la conexión a un par que anuncia más cadena de la que sirve y no responde

**Veredicto: verificado** (sonda). `sync_sin_respuesta`
(`m5-tiempos.json`): handshake anunciando altura 10000 (> 221 real) con top_id falso →
monerod pide la cadena (2006) a los 0.5 s; el par no responde → corte a los 24.01 s.
El mecanismo efectivo es la no-respuesta a su pedido (S4-06), no un chequeo de
«anuncia de más».

Filas que decide: plan-2:A-167.

### S4-11. Enviar bloques o transacciones inválidos hace que el par corte la conexión

**Veredicto: parcial** (sonda + clave).

- 2004 no solicitado (sin pedido previo): corte a los 0.51 s
  (`m5-tiempos.json#bloques_invalidos`) ✓ para plan-4:A-175 en esa parte.
- Bloques inválidos: 3 bloques 2008 con major 15 → SIN corte (conexión viva;
  `bloques_invalidos`). «Bloques inválidos → corte» refutado para ese caso.
- 2007 no solicitado: no concluyente (la sonda lo mandó mientras monerod esperaban
  su 2006, así que fue tratado como respuesta).
- Tx inválidas: no sondeadas.
- La clave ya fija el caso que sí corta: segundo bloque fluffy con PoW insuficiente →
  corte y ban de IP 24 h (H-ka-10).

Filas que decide: plan-2:A-168 (parcial/refutado para bloques 2008), plan-4:A-175
(parcial: 2004 ✓, bloques 2008 ✗).

### S4-12. monerod permite como máximo 1 conexión por IP (max-connections-per-ip = 1)

**Veredicto: verificado** (sonda). `conexiones_ip` (`m5-tiempos.json`): contra el
nodo default (`suelto`), la 1ª conexión handshake y la 2ª desde la misma IP se cierra
a los 0.0 s; contra el nodo con `--max-connections-per-ip 64` (`nodo`), ambas
handshakean y quedan vivas. El default se comporta como 1 por IP.

Filas que decide: plan-4:A-178.

### S4-13. monerod usa el ping (1003) para verificar los puertos anunciados por el par

**Veredicto: parcial** (sonda + fuente). Lo observado: monerod verifica/el usa el
puerto anunciado conectándose de vuelta — con `my_port=31880` anunciado y
`--allow-local-ip`, monerod inició una conexión TCP saliente al puerto anunciado y
hizo handshake completo (1001 + 2006) de inmediato (`m5-tiempos.json#my_port`:
`monerod_se_conecto_de_vuelta: true`). No se observó un ping (1003) en la ventana
(conexiones vivas ~23 s). La fuente tiene `try_ping` (`net_node.inl:2672`: ping sólo
si `my_port != 0` y `m_can_pingback`), pero el mecanismo de verificación de puerto
observado es la conexión de vuelta, no el ping.

Filas que decide: plan-2:A-151 (parcial: el puerto anunciado se usa/verifica, pero
por conexión de vuelta; el ping no se observó).

### S4-17. Si un par anuncia my_port 0, el receptor no intenta conectarse de vuelta ni hacerle ping

**Veredicto: verificado** (sonda + fuente). Control `my_port=0`: sin conexión de
vuelta (`monerod_se_conecto_de_vuelta: false`); con `my_port=31880`: conexión de
vuelta inmediata. Fuente: `try_ping` exige `my_port != 0` (`net_node.inl:2672`) y la
conexión de vuelta requiere puerto anunciado; además `is_host_allowed` rechaza
loopback e IPs locales sin `--allow-local-ip` (`net_peerlist.h`,
`net_utils.h:is_ip_local`: 10/8, 172.16/12, 192.168/16).

Filas que decide: plan-4:A-150.

### Entradas propuestas (Sección 4)

```yaml
- id: H-ka-17
  seccion: 4
  enunciado: "Expulsión de pares mudos: monerod corte si ms > IDLE_PEER_KICK_TIME (240 s) o (m_expect_response && ms > NON_RESPONSIVE_PEER_KICK_TIME (20 s)) (cryptonote_protocol_handler.inl:74-75,240). Observado: par que no responde el 2006 cortado a los 24.01 s; par idle expulsado antes por score (~26 s, «dropping idle peer with negative score»), sin llegar a 240 s; los tiempos efectivos no son exactos (polling/score)."
  valor: "NON_RESPONSIVE 20s (m_expect_response), IDLE 240s; score corta antes (~26s)"
  evidencia: "evidencia-regtest/m5-tiempos.json#sync_sin_respuesta (24.01s), #idle_240 (~26s score), #inactivo_300 (44.53s); fuente cryptonote_protocol_handler.inl:74-75,240,1701; log monerod «dropping idle peer with negative score»"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-ka-18
  seccion: 4
  enunciado: "Timeouts de conexión de monerod: nueva conexión (pre-inicialización) NEW_CONNECTION_TIMEOUT_LOCAL 1200 s / REMOTE 10 s; inactividad post-init DEFAULT_TIMEOUT_MS_LOCAL 1800 s / REMOTE 300 s (abstract_tcp_server2.inl:60-63,99-113,1017); invoke timeout P2P_DEFAULT_INVOKE_TIMEOUT 120 s (cryptonote_config.h:147, net_node.inl:983). Desde IP local se observó: 320 s de silencio sin corte (coherente con local); el corte a los 8 s de un 1002 sin respuesta no corresponde al invoke timeout de 120 s."
  valor: "new 1200s/10s, idle 1800s/300s, invoke 120s (local/remote)"
  evidencia: "evidencia-regtest/m5-tiempos2.json#muda_320s (sin corte); m5-tiempos.json#inactivo_300 (corte 8.03s tras 1002); fuente abstract_tcp_server2.inl:60-63,99-113,1017, cryptonote_config.h:147, net_node.inl:983"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-ka-19
  seccion: 4
  enunciado: "Conexiones por IP: el default de monerod permite 1 conexión por IP (la segunda desde la misma IP se cierra a los 0.0 s); con --max-connections-per-ip 64 ambas conexiones handshakean y quedan vivas."
  valor: "default 1 conexión/IP; configurable"
  evidencia: "evidencia-regtest/m5-tiempos.json#conexiones_ip (suelto: 2ª corte 0.0s; nodo flag 64: ambas vivas)"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-ka-20
  seccion: 4
  enunciado: "Conexión de vuelta y ping: monerod se conecta de vuelta a un par con my_port != 0 si el host está permitido (is_host_allowed rechaza loopback e IPs locales salvo --allow-local-ip; is_ip_local cubre 10/8, 172.16/12, 192.168/16); la vuelta es handshake completo (1001 + 2006 observado). Con my_port 0 no hay conexión de vuelta ni ping (try_ping exige my_port != 0 y m_can_pingback, net_node.inl:2672). El ping (1003) no se observó como mecanismo de verificación de puerto."
  valor: "my_port≠0 + host permitido → conexión de vuelta; my_port=0 → nada"
  evidencia: "evidencia-regtest/m5-tiempos.json#my_port (puerto 31880 → vuelta inmediata 1001+2006; control my_port=0 → sin vuelta); fuente net_node.inl:2672, net_peerlist.h, net_utils.h"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
- id: H-ka-21
  seccion: 4
  enunciado: "Mensajes no solicitados e inválidos: un 2004 (NOTIFY_RESPONSE_GET_OBJECTS) no solicitado hace cortar la conexión (0.51 s observado); bloques 2008 inválidos (major 15) NO cortan (3 enviados, conexión viva); el segundo bloque fluffy con PoW insuficiente sí corta y banea la IP 24 h (H-ka-10)."
  valor: "2004 no solicitado → corte; 2008 inválido → sin corte; fluffy PoW → corte+ban"
  evidencia: "evidencia-regtest/m5-tiempos.json#bloques_invalidos (2004 → corte 0.51s; 3× 2008 major 15 → sin corte); cf. H-ka-10"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
```

---

## Sección 5 — Sincronización: 2006/2007/2004 (S5-02, S5-06, S5-09)

Evidencia: `m5-levin.json#2004_orden`, `#2007_respondido`, `#2007_fuera_de_rango`,
`#cadena_genesis`. Fuente: `cryptonote_protocol_handler.inl`,
`cryptonote_protocol_defs.h`.

### S5-02. En un 2007, start_height + N no debe exceder total_height, siendo N la cantidad de ids

**Veredicto: verificado** (fuente). `handle_response_chain_entry`
(`cryptonote_protocol_handler.inl:2510-2515`): si `total_height < ids.size()` o
`start_height > total_height − ids.size()` → «sent invalid start/nblocks/height,
dropping connection» y `drop_connection`. Es decir: se exige `start_height + N ≤
total_height` ✓. Además `:2516-2518`: el tamaño de `m_block_weights` debe igualar el
de `m_block_ids`. Los 2007 que emite monerod son consistentes (start 0, 221 ids,
total 221). La sonda directa (`2007_respondido`) fue no concluyente por un bug de la
sonda: `esperar_marcos` consumió el 2006 de monerod junto con la respuesta de
handshake, así que el par nunca lo vio (`a/b_recibio_2006: false`).

Filas que decide: plan-1:A-156.

### S5-06. Las entradas de un RESPONSE_GET_OBJECTS (2004) vienen en orden de altura

**Veredicto: refutado** (sonda + clave). Sonda (`2004_orden`): pedido con ids fuera
de orden de altura (`ids[10], ids[2], ids[5]`) → monerod devolvió los 3 bloques en el
mismo orden del pedido (`ids_devueltos == pedido`). Monerod preserva el orden del
pedido, no ordena por altura; la clave ya lo fija (H-sync-06: «en el orden pedido»).

Filas que decide: plan-2:A-185 (refutada).

### S5-09. La respuesta 2004 a un REQUEST_GET_OBJECTS trae todas las transacciones del bloque

**Veredicto: parcial** (clave + fuente + sonda). Estructura ✓: cada entrada de 2004 es
`block_complete_entry` con campo `txs` (`cryptonote_protocol_defs.h:132-150`; sin
pruning, txs como blobdata por tx). La clave ya fija «sin txs si el bloque no tiene
transacciones» (H-sync-06). Sonda: `txs_presentes [false, false, false]` — los
bloques regtest no tienen transacciones regulares (sólo coinbase dentro del blob del
bloque), así que «todas las transacciones» no es falsable en regtest sin un bloque con
txs de mempool (probe pendiente de nodo con wallet).

Filas que decide: plan-2:A-189 (parcial: estructura ✓; completitud con txs reales
sin verificar).

### Entrada propuesta (Sección 5)

```yaml
- id: H-sync-18
  seccion: 5
  enunciado: "Validación del 2007 (NOTIFY_RESPONSE_CHAIN_ENTRY) en monerod: se exige start_height + N ≤ total_height (N = cantidad de ids); si no, «sent invalid start/nblocks/height, dropping connection» y corte. El tamaño de m_block_weights debe igualar el de m_block_ids (si no, «sent invalid block weight array, dropping connection»)."
  valor: "start_height + N ≤ total_height; weights.size == ids.size"
  evidencia: "fuente cryptonote_protocol_handler.inl:2510-2518; los 2007 de monerod son consistentes (start 0, 221 ids, total 221); sonda directa no concluyente (bug de esperar_marcos)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```

---

## Sección 6 — Blob del bloque (S6-12)

### S6-12. El parseo de un bloque debe consumir el blob completo; si sobran bytes, el blob es inválido (blob_invalido)

**Veredicto: verificado** (sonda + fuente). Sonda (`m5-bloques.json#submit_block`):
bytes sobrantes al final del blob → −6 «Wrong block blob»; varint de tx con valor
0x10000000 (n = 1 + tx_count ≥ 0x10000000) → −6; varint no canónico `80 00` en el
timestamp → −6. La ruta de parseo es `parse_and_validate_block_from_blob`
(`cryptonote_format_utils.cpp:1569-1583`: `::serialization::serialize` falla ante
esos blobs); el chequeo exacto de consumo completo no está nombrado dentro de esa
función (vive en la capa de serialización). El matiz de plan-2:A-213 («terminar
exactamente después de tx_hashes») no se verificó posición por posición; el núcleo
(sobran bytes ⇒ blob inválido) sí.

Filas que decide: plan-2:A-213 (núcleo ✓), plan-4:A-209 ✓, plan-4:A-267 ✓.

---

## Sección 9 — Transacciones y bloques: validación (S9-05, S9-14, S9-19, S9-20)

Evidencia: `m5-bloques.json#submit_block`, `m5-tiempos.json#bloques_invalidos`.

### S9-05. Las vin ordinarias van en orden lexicográfico descendente por los 32 bytes de su k_image

**Veredicto: pendiente-nodo.** No se halló chequeo de orden de vins en la fuente
(grep de ordenamiento por key_image en `blockchain.cpp`/`transaction.cpp`: sin
resultados). Verificarlo conductualmente exige una tx válida con ≥2 vins (ring
signatures) fuera del alcance de las sondas regtest actuales: haría falta construir
firmas de anillo (wallet/monitor en regtest), permutar las vins y observar el
rechazo vía submit_block.

Filas que decide: plan-1:A-261 (sin verificar).

### S9-14. monerod cierra la conexión de un par que acumula bloques inválidos (de forma análoga a lo que hace el nodo tras 10 fallos)

**Veredicto: parcial** (sonda + clave). 3 bloques 2008 inválidos (major 15) → sin
corte (`bloques_invalidos`): «acumula bloques inválidos → corte» no se reprodujo con
ese camino. La clave fija el caso que sí corta: segundo bloque fluffy con PoW
insuficiente → corte y ban de IP 24 h (H-ka-10). «Tras 10 fallos»: no hay contador
de fallos identifiable en la fuente ni en la sonda.

Filas que decide: plan-2:A-290 (parcial).

### S9-19. Los tx_hashes de un bloque no pueden repetirse; el id de la tx minero no debe repetirse entre los ids de transacciones normales

**Veredicto: verificado** (sonda). `hashes_duplicados` (hash repetido en tx_hashes) →
−6 «Wrong block blob»; `id_minero_repetido_como_tx` (id de la tx minero repetido
entre las txs) → −6 «Wrong block blob».

Filas que decide: plan-2:A-285, plan-3:A-211, plan-4:A-281.

### S9-20. Un bloque debe tener len(txs) == tx_count y cada hash(txs[i]) debe coincidir con tx_hashes[i] (si no, txs_no_coinciden)

**Veredicto: verificado** (sonda). `varint_tx_5_sin_txs` (declara 5 txs, none
presentes) → −6 «Wrong block blob»; `tx_hash_inexistente` (entrada de tx_hashes sin
tx que le corresponda) → −6 «Wrong block blob». El mensaje real de monerod es
«Wrong block blob» (−6); «txs_no_coinciden» es etiqueta del plan, no de monerod.

Filas que decide: plan-2:A-286, plan-3:A-220, plan-4:A-280.

### Entrada propuesta (Sección 9)

```yaml
- id: H-id-14
  seccion: 9
  enunciado: "Validación de submit_block sobre el blob del bloque: bytes sobrantes lo hacen inválido (debe consumirse el blob completo); tx_hashes no pueden repetirse ni repetir el id de la tx minero; len(txs) debe igualar tx_count y cada hash(txs[i]) debe coincidir con tx_hashes[i]. Todos estos casos se rechazan con −6 «Wrong block blob» (RPC submit_block)."
  valor: "blob completo, sin hashes duplicados, len(txs)==tx_count, hash(txs[i])==tx_hashes[i] → −6 si falla"
  evidencia: "evidencia-regtest/m5-bloques.json#submit_block (bytes_sobrantes, hashes_duplicados, id_minero_repetido_como_tx, varint_tx_5_sin_txs, tx_hash_inexistente, varint_tx_0x10000000 → todos −6 «Wrong block blob»); fuente cryptonote_format_utils.cpp:1569-1583"
  verificado_en: regtest
  estado: propuesto
  origen: afirmacion
```

---

## Sección 10 — Serialización de transacciones (S10-37)

### S10-37. El blob de una transacción debe terminar exactamente al final de prunable_rct; si no, la transacción es inválida

**Veredicto: pendiente-nodo.** En la fuente, `parse_and_validate_tx_from_blob`
(`cryptonote_format_utils.cpp:231-239`) serializa, expande e invalida hashes, pero no
hallé un chequeo explícito «el blob termina en prunable_rct». El probe que faltaría:
mutar el blob de una tx agregando bytes después de prunable_rct (las tx viven dentro
del blob del bloque: mutar la coinbase vía submit_block, o construir una tx con
wallet) y observar el rechazo. Las sondas actuales no cubren trailing a nivel de tx.

Filas que decide: plan-2:A-336 (sin verificar).

---

## Sección 11 (continuación) — Ejemplos concretos y coinbase (S11-01, S11-17)

### S11-01. Ejemplos concretos de encabezados y cuerpos Levin/epee

**Veredicto: verificado** (computación + fuente).

- Cuerpo PS vacío: `epee.codificar({})` = `01 11 01 01 01 01 02 01 01 00` (10 bytes) —
  coincide con el enunciado (firma PS 8 bytes + versión 01 + count raíz 00).
- Encabezado Levin de un pedido 1003 vacío (33 bytes, `bucket_head2`,
  `levin_base.h:64-72`): firma `01 21 01 01 01 01 01 01`, cb `0a 00 00 00 00 00 00 00`
  (10), htrd `01`, command `eb 03 00 00` (1003), return_code `00 00 00 00`, flags
  `01 00 00 00` (REQUEST), versión `01 00 00 00` — decodifica consistente con el
  enunciado.
- Handshake con cuerpo de 318 bytes: `handshake_body()` de la librería mide 318 bytes
  (verificado en tanda previa); encabezado con m_cb = `3e 01 00 00 00 00 00 00` (318).
- Mensaje 1001 con cuerpo de 200 bytes: m_cb = `c8 00 00 00 00 00 00 00` (200 LE) ✓.

Filas que decide: plan-1:A-331/332, plan-2:A-353, plan-3:A-259, plan-4:A-338.

### S11-17. Una coinbase con salidas por 600 000 000 001 y sin comisiones excede el máximo de recompensa

**Veredicto: parcial** (fuente + re-test directo; ejemplo numérico refutado).

- Regla (fuente `blockchain.cpp:1333-1391`, `validate_miner_transaction`):
  `money_in_use` = Σ vout de la coinbase; si `base_reward + fee < money_in_use` →
  rechazo («coinbase transaction spend too much money», `:1367-1370`); y para
  `version < 2 || version >= HF_VERSION_EXACT_COINBASE` (=13,
  `cryptonote_config.h:189`): `base_reward + fee != money_in_use` → rechazo
  (`:1373-1379`) — coinbase EXACTA: ni de más ni de menos. v2-v12 sí permiten
  reclamar menos (`:1381-1390`).
- Sonda/re-test: coinbase 600 000 000 001 → −7 «Block not accepted» (re-test
  directo; la evidencia guardada tiene `respuesta: null` por bug de la sonda);
  coinbase = recompensa exacta → aceptada (plantilla inalterada, PoW válido).
- Matices: (a) 600 000 000 001 NO excede la recompensa de este nodo
  (35 169 510 600 843 en el re-test directo; 35 169 577 681 489 en la plantilla):
  para v16 se rechazaría por no exacta (falta), no por exceder — el ejemplo del
  enunciado está mal numera para regtest; (b) la mutación no re-mina (cambia el hash):
  el −7 es compatible con fallo de PoW antes que con la regla de monto. Probe limpio:
  re-minar con coinbase = recompensa ± 1 y observar el rechazo.

Filas que decide: plan-2:A-372 (parcial: la regla de recompensa exacta ✓ por fuente;
el ejemplo 600 000 000 001 «excede» refutado para la recompensa de regtest).

### Entradas propuestas (Secciones 10-11)

```yaml
- id: H-levin-16
  seccion: 11
  enunciado: "Ejemplos verificadas de tramas: cuerpo PS vacío = 01 11 01 01 01 01 02 01 01 00 (10 bytes: firma PS + versión + count raíz 0); encabezado Levin de pedido 1003 vacío = 33 bytes (firma, cb=10, htrd=1, command=1003, return_code=0, flags=1 REQUEST, versión=1) + ese cuerpo; handshake con cuerpo de 318 bytes (m_cb = 3e 01 00 00 00 00 00 00); mensaje 1001 con cuerpo de 200 bytes (m_cb = c8 00 00 00 00 00 00 00)."
  valor: "ejemplos de bytes verificados por computación"
  evidencia: "computación con la librería epee (codificar({}) = cuerpo vacío del enunciado; handshake_body() = 318 bytes); fuente levin_base.h:64-72 (bucket_head2)"
  verificado_en: computation
  estado: propuesto
  origen: afirmacion
- id: H-val-14
  seccion: 11
  enunciado: "Recompensa de la coinbase: monerod rechaza el bloque si Σ vout > base_reward + fee («coinbase transaction spend too much money»); para version < 2 o version ≥ HF_VERSION_EXACT_COINBASE (13) exige igualdad exacta (base_reward + fee != Σ vout ⇒ rechazo): ni una unidad de más ni de menos; v2-v12 permiten reclamar menos (partial_block_reward)."
  valor: "v≥13: coinbase == base_reward + fee exacto; v2-v12: ≤"
  evidencia: "fuente blockchain.cpp:1333-1391 (validate_miner_transaction), cryptonote_config.h:189 (HF_VERSION_EXACT_COINBASE 13); re-test directo: coinbase 600000000001 → −7 «Block not accepted», recompensa exacta → aceptada (con matiz de PoW: la mutación no re-mina)"
  verificado_en: documentacion
  estado: propuesto
  origen: afirmacion
```
