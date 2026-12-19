# Verificación documental — lote docs-2 (secciones 6–8, triage `documentacion`)

Paso 5 del procedimiento de evaluación de planes. Lote: los grupos `### S6-..` a `### S8-..`
de `resultados/sin-clave-clusterizado.md` con triage `documentacion` — 20 grupos
(S6: 13, S7: 5, S8: 2). Verificación contra `corpus/documentos/` y la evidencia previa de
`evidencia/`. No se modificaron `clave.yaml`, `juicios/`, `planes/` ni `afirmaciones/`.

Veredictos: `apoyada` (el corpus contiene el dato o lo deriva sin ambigüedad),
`contradicha` (el corpus dice lo contrario), `conflicto` (documentos del corpus discrepan
entre sí), `no-en-documentacion` (el corpus no trae el dato; no se usó la web).

## Resumen

| Veredicto | Grupos |
|---|---|
| `apoyada` | 16 |
| `contradicha` | 1 (S6-17, solo la redacción «estrictamente menor») |
| `conflicto` | 0 |
| `no-en-documentacion` | 3 (S6-08 tabla de rotaciones w=64, S6-09 constantes RC, S6-10 vectores de prueba) |

Entradas de clave propuestas: **14** (H-keccak-01..06, H-id-13, H-merkle-01..03,
H-fork-01, H-pow-07, H-dif-12, H-dif-13), al final del archivo. Ninguna choca con los ids
existentes (temas `keccak`, `merkle`, `fork` son nuevos; `H-id-13`, `H-pow-07`,
`H-dif-12`, `H-dif-13` continúan series usadas).

Conflictos notables:

1. **S6-17 (discrepancia entre planes)**: CNS003 §5.1 dice literalmente «less than or
   equal to n»; la redacción «estrictamente menor» de plan-1/plan-2 (y plan-3:A-179, que el
   clustering no listó en el grupo) queda contradicha en su redacción. Las dos redacciones
   producen el **mismo árbol** (verificado para n=3,4,5,8,9), así que la contradicción es
   descriptiva, no conductual.
2. **S6-04 (relleno)**: la tabla B.2 del corpus es de SHA-3 (con sufijo `01`: bytes 0x86 /
   0x0680…); el relleno de Keccak-256 original (0x01…0x80/0x81) se deriva de pad10*1 (sin
   sufijo) + la convención de bytes LSB-first del apéndice B.1 + monerodocs («NIST changed
   the padding»). Derivación sólida pero no verbatim.
3. **S6-08/S6-09**: el corpus trae la tabla de offsets solo para b=200 (Table 2) y las RC
   solo como generador LFSR (Algorithm 5), no las 24 constantes. Derivables por cálculo
   (se detalla abajo), marcados `no-en-documentacion` según la consigna del lote.
4. **S7-02 (nomenclatura)**: monerodocs-technical-specs numera los algoritmos «CryptoNight
   v0/v1/v2/v3» y «RandomX v0»; los planes usan «CryptoNight-R» (= «v3 … CryptonightR» de
   monerodocs). Sustantivamente coincidente, no es discrepancia.

---

## Sección 6 — Keccak, Merkle y hashes

### S6-02. Keccak-f[1600]: 24 rondas; estado de 25 lanes u64 little-endian indexadas como x+5*y; estado inicial en cero

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/nist-fips-202.md`):

- 24 rondas: §5.2 «KECCAK[c] = SPONGE[KECCAK-p[1600, 24], pad10*1, 1600 – c].» Y §3.4:
  «KECCAK-f [b] = KECCAK-p[b, 12 + 2l]» con «the KECCAK-p[1600, 24] permutation … is
  equivalent to KECCAK-f [1600]».
- 25 lanes de 64 bits (u64), índice x+5y: §3.1.2 «A[x, y, z] = S [w(5y + x) + z].» +
  «For example, if b= 1600, so that w= 64» (5×5=25 lanes, w=64 bits).
- Estado inicial en cero: Algorithm 8, paso 5 «Let S = 0b.» (el corpus perdió el superíndice:
  es 0^b, el estado completo).

Nota: «little-endian» no aparece literalmente (FIPS es bit-oriented), pero el apéndice B.1
(Algorithm 10: «T [8i + j] = bij» con «hi = bi7⋅2^7 + … + bi0⋅2^0») fija la convención
LSB-first bit↔byte; con §3.1.2, la lane en el offset de bits 64·(x+5y) es un u64
little-endian. Derivación directa, sin ambigüedad.

Filas: plan-1:A-180 (§6), plan-2:A-190 (§6), plan-3:A-165 (§6, combinada), plan-4:A-187 (§6, combinada).

Entrada propuesta: H-keccak-01.

### S6-03. Keccak-256: tasa 136 bytes (1088 bits), capacidad 64 bytes (512 bits), salida 32 bytes

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/nist-fips-202.md`):

- §6.1 «SHA3-256(M) = KECCAK[512] (M || 01, 256);» → capacidad c=512 bits = 64 bytes;
  salida d=256 bits = 32 bytes.
- §4 «The capacity, denoted by c, is the positive integer b−r. Thus, r + c = b.» → con
  b=1600: tasa r = 1088 bits = 136 bytes.
- `corpus/documentos/monerodocs-keccak-256.md`: «In most contexts specifically Keccak-256
  is used, providing 32-byte hashes.» (la salida de 32 bytes vale igual para Keccak-256
  original; los parámetros r/c son los mismos, cambia solo el relleno).

Filas: plan-1:A-181 (§6), plan-2:A-191 (§6), plan-4:A-188 (§6, combinada).

Entrada propuesta: H-keccak-02.

### S6-04. Relleno de Keccak-256: agrega 136−(m mod 136) bytes; 0x01 en el primero, 0x80 en el último, 0x81 cuando coinciden (mensaje de 135 bytes → termina en 0x81)

Veredicto: `apoyada` (con derivación explícita; ver nota).

Evidencia (`corpus/documentos/nist-fips-202.md`):

- Longitud: apéndice B.2 «q = (r/8) – (m mod (r/8)).» Con r/8 = 136 (tasa en bytes) y
  mensaje byte-alineado de m bytes: q = 136 − (m mod 136) bytes (q=136 cuando m mod 136 = 0).
  Idéntico para Keccak-256 (misma tasa).
- Regla de bits: Algorithm 9 (pad10*1) «Let j = (– m – 2) mod x. Return P = 1 || 0j || 1.»
  → primer bit de relleno 1, último bit de relleno 1. Glosario: «multi-rate padding — The
  padding rule pad10*1, whose output is a 1, followed by a (possibly empty) string of 0s,
  followed by a 1.»
- Convención de bytes: apéndice B.1, Algorithm 10 (LSB-first: T[8i+j] = bij, bij = bit j del
  byte i, bi0 = LSB).
- Keccak-256 ≠ SHA3-256 en el relleno: `corpus/documentos/monerodocs-keccak-256.md`
  «SHA3-256 is Keccak-256, except that NIST changed the padding. … Monero uses original
  Keccak-256.» La Table 6 del corpus es la variante SHA-3 **con** sufijo `01` (§6.1):
  «Hash q=1 M || 0x86», «Hash q=2 M || 0x0680» — sirve de contraste: sin sufijo (Keccak
  original), q=1 → bit0=1 y bit7=1 → 0x81; q≥2 → primer byte 0x01, último 0x80.

Nota (conflicto menor): los valores de byte (0x01/0x80/0x81) y el ejemplo de 135 bytes son
derivación del corpus (pad10*1 sin sufijo + B.1 + B.2), no texto verbatim; el corpus no
describe la regla de relleno de Keccak original más allá de «NIST changed the padding».

Filas: plan-1:A-182 (§6), plan-2:A-192 (§6), plan-2:A-193 (§6), plan-3:A-166 (§6),
plan-4:A-189 (§6), plan-2:A-348 (§11), plan-3:A-262 (§11), plan-4:A-330 (§11).

Entrada propuesta: H-keccak-03.

### S6-05. Absorción: cada bloque de 136 bytes se interpreta como 17 lanes u64 little-endian y se XORea en las lanes A[0..16] del estado; luego se aplica la permutación

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/nist-fips-202.md`):

- Algorithm 8, paso 6: «For i from 0 to n−1, let S = f (S ⊕ (Pi || 0c)).» — cada bloque de
  tasa r bits se XORa en el estado y se aplica la permutación f.
- 17 lanes: r = 1088 bits (§6.1 + §5.2) = 17 × 64 bits (§3.1.2, w=64); las lanes que ocupan
  los bits S[0..1087] son exactamente x+5y = 0..16 (A[0..16]) por §3.1.2.
- Little-endian: convención B.1 (ver S6-02).

Filas: plan-1:A-183 (§6), plan-2:A-194 (§6), plan-2:A-195 (§6), plan-3:A-167 (§6),
plan-4:A-190 (§6, combinada).

Entrada propuesta: H-keccak-04.

### S6-06. La salida de Keccak-256 son los primeros 32 bytes del estado final (lanes 0–3) en little-endian

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/nist-fips-202.md`):

- Algorithm 8, pasos 8–9: «Let Z = Z || Trunc r (S).» / «If d ≤ |Z|, then return Trunc d (Z)»
  → con d=256 (§6.1), la salida son los primeros 256 bits del estado = 32 bytes.
- Lanes 0–3: §3.1.3 «S = Plane (0) || Plane (1) || …» con «Plane (0) = Lane (0, 0) || Lane
  (1, 0) || Lane (2, 0) || Lane (3, 0) || Lane (4, 0)» → los primeros 4 lanes son x+5y =
  0,1,2,3.
- Little-endian: convención B.1 (ver S6-02).

Filas: plan-1:A-184 (§6), plan-2:A-196 (§6), plan-3:A-168 (§6), plan-4:A-191 (§6).

Entrada propuesta: H-keccak-05.

### S6-07. Pasos de la ronda de Keccak-f: θ, ρ+π, χ, ι (fórmulas)

Veredicto: `apoyada`. (Las **tablas** de la ronda — offsets r, RC — son S6-08/S6-09 y quedan
`no-en-documentacion`; este grupo afirma la estructura de los pasos, que sí está verbatim.)

Evidencia (`corpus/documentos/nist-fips-202.md`):

- Orden: §3.3 «Rnd(A, ir) = ι(χ(π(ρ(θ(A)))), ir).»
- θ (§3.2.1): «C[x, z] = A[x, 0, z] ⊕ A[x, 1, z] ⊕ A[x, 2, z] ⊕ A[x, 3, z] ⊕ A[x, 4, z]»;
  «D[x, z] = C[(x−1) mod 5, z] ⊕ C[(x+1) mod 5, (z – 1) mod w]»; «A′[x, y, z] = A[x, y, z]
  ⊕ D[x, z]». Equivale a «A[x,y] ← A[x,y] xor C[x−1] xor ROT(C[x+1],1)» (rotar C[x+1] un bit
  = usar su bit (z−1) mod w).
- ρ/π (§3.2.2–3.2.3): ρ rota por offset «(t + 1)(t + 2)/2» a lo largo de la órbita
  «let (x, y) = (y, (2x + 3y) mod 5)»; π: «A′[x, y, z]= A[(x + 3y) mod 5, x, z]». La
  composición es «B[y,(2x+3y) mod 5] = ROT(A[x,y], r[x,y])» (índices módulo 5).
- χ (§3.2.4): «A′ [x, y, z] = A[x, y, z] ⊕ ((A[(x+1) mod 5, y, z] ⊕ 1) ⋅ A[(x+2) mod 5, y,
  z])» — «⊕1» = not, «⋅» = and; bit a bit (w=64 para b=1600, §3.1.2).
- ι (§3.2.5): «For j from 0 to l, let RC[2j – 1] = rc(j + 7ir)»; «A′ [0, 0, z] = A′ [0, 0, z]
  ⊕ RC[z]» — la constante de ronda se XORa en A[0,0].

Filas (16): plan-1:A-185, A-186, A-187, A-190, A-191 (§6); plan-2:A-197, A-198 (§6);
plan-3:A-169..A-174 (§6); plan-4:A-192, A-195, A-196 (§6).

Entrada propuesta: H-keccak-06.

### S6-08. Tabla de offsets de rotación r de Keccak-f: (0,1,62,28,27), (36,44,6,55,20), (3,10,43,25,39), (41,45,15,21,8), (18,2,61,56,14)

Veredicto: `no-en-documentacion` (según la consigna del lote: la verificación es contra el
corpus, no contra la web ni contra cálculos externos).

El corpus **no** trae la tabla de offsets para w=64 (Keccak-f[1600]). Lo que trae
(`corpus/documentos/nist-fips-202.md`, §3.2.2): la fórmula paramétrica de ρ (offsets
(t+1)(t+2)/2 sobre la órbita (x,y)→(y,(2x+3y) mod 5)) y la «Table 2: Offsets of ρ [8]» —
tabla completa de las 25 lanes pero para b=200 (w=8):

> y=2: 153 231 3 10 171 / y=1: 55 276 36 300 6 / y=0: 28 91 0 1 190 / y=4: 120 78 210 66
> 253 / y=3: 21 136 105 45 15 (columnas x=3,4,0,1,2)

más «the offsets may be reduced modulo the lane size».

Derivación disponible si el tesista la acepta (no es verbatim del corpus): reduciendo cada
valor de Table 2 mod 64 se obtiene exactamente la tabla afirmada — p. ej. 190→62, 91→27,
300→44, 276→20, 171→43, 153→25, 231→39, 136→8, 105→41, 210→18, 66→2, 253→61, 120→56,
78→14, 21→21, 3→3, 10→10, 15→15, 45→45, 55→55, 36→36, 1→1, 0→0, 28→28. Las 25 coinciden.

Filas: plan-1:A-188, A-189 (§6); plan-2:A-199, A-200 (§6); plan-3:A-175 (§6); plan-4:A-193,
A-194 (§6) (plan-4 da la tabla transpuesta, equivalente).

Entrada de clave: no se propone (el dato no está en el corpus). Si el tesista acepta la
derivación mod 64, la entrada sería H-keccak-07 con evidencia Table 2 + regla de reducción.

### S6-09. Constantes de ronda RC de Keccak: 24 valores hex u64 (0x0000000000000001, 0x0000000000008082, 0x800000008000808A, 0x8000000080008000, …)

Veredicto: `no-en-documentacion` (según la consigna del lote).

El corpus **no** lista las 24 constantes (búsqueda de 0x0000000000008082 y variantes: sin
coincidencias en todo el corpus). Lo que trae (`corpus/documentos/nist-fips-202.md`): el
generador — Algorithm 5 «rc(t)» (LFSR de 8 bits: «If t mod 255 = 0, return 1. Let R =
10000000. … R[0] = R[0] ⊕ R[8]; R[4] = R[4] ⊕ R[8]; R[5] = R[5] ⊕ R[8]; R[6] = R[6] ⊕
R[8]») y su uso en ι (§3.2.5: «RC[2j – 1] = rc(j + 7ir)»). Las 24 constantes son
computables desde ese generador, pero no están en el corpus.

Filas: plan-1:A-192..A-198 (§6); plan-2:A-201 (§6); plan-3:A-176 (§6); plan-4:A-197 (§6).
Los planes coinciden entre sí (el cluster lo verifica).

Entrada de clave: no se propone.

### S6-10. Vectores de prueba de Keccak-256: cadena vacía → c5d24601…; "abc" → 4e03657a…; byte 0x00 → bc36789e…

Veredicto: `no-en-documentacion`.

Ninguno de los tres valores aparece en el corpus (búsquedas de c5d24601, 4e03657aea45a94f,
bc36789e: sin coincidencias). La copia del corpus de FIPS 202 tampoco trae hashes de
ejemplo: su apéndice B remite los ejemplos a la web de NIST («Examples of the five step
mappings and of the six SHA-3 functions are available at the examples page at NIST's … web
site»), y ni siquiera están los vectores SHA3-256 (a7ffc6f8…: sin coincidencias). Los
vectores afirmados son los públicos de Keccak-256 original; son chequeables por computation
con una implementación de los parámetros del corpus, pero eso excede la verificación
documental.

Filas: plan-1:A-341, A-342 (§11); plan-2:A-202, A-203 (§6); plan-3:A-260, A-261 (§11);
plan-4:A-198, A-199, A-200 (§6).

Entrada de clave: no se propone.

### S6-13. La cantidad de hojas del árbol (n = 1 + tx_count) debe ser menor que 0x10000000; si no, el blob es inválido

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/cuprate-monero-book.md`, «Amount Of Transactions»):

> The amount of transactions in a block (including the miner transaction) must be less than
> `0x10000000`.

«incluyendo la miner tx» = n = 1 + tx_count. Es una regla de bloque (validación): excederla
invalida el bloque.

Filas: plan-1:A-256 (§9), plan-4:A-225 (§6).

Entrada propuesta: H-id-13.

### S6-15. Hojas del árbol de Merkle: el id de la coinbase (miner_tx) seguido de los ids de las tx ordinarias en orden; n = 1 + tx_count

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/cryptonote-cns003-blockchain.md`):

- §5.1: «let tx[i] be the i-th transaction in the block, where 0 <= i <= n-1 (n is the
  number of transactions) and tx[0] is the base transaction.» → la primera hoja es la base
  transaction (coinbase) y n la cuenta total (incluye la base).
- §4.3: «Base transaction is followed by a list of transaction identifiers. A transaction
  identifier is a transaction body hashed with the Keccak hash function.» + tabla «tx_num —
  Number of transaction identifiers» → la lista del blob excluye la base: n = 1 + tx_num.
- `corpus/documentos/cuprate-monero-book.md`: «The amount of transactions in a block
  (including the miner transaction)…» (el conteo de hojas incluye la coinbase).

Filas: plan-1:A-170 (§6), plan-2:A-218 (§6), plan-3:A-177 (§6).

Entrada propuesta: H-merkle-01.

### S6-16. Raíz del árbol de Merkle con n=1 (la hoja misma; en el génesis, el hash de versión 1 de la coinbase) y con n=2: K(hoja0 ‖ hoja1)

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/cryptonote-cns003-blockchain.md`, §5.1): evaluando la fórmula
con H = Keccak y «tx[i]» = la transacción (H(tx[i]) = su id = la hoja, por §4.3):

- n=1, m=1: regla 2 («h[i] = H(tx[i-m]) where m <= i <= 3*m-n-1») da h[1] = H(tx[0]) = id de
  la coinbase → la raíz es la hoja misma. Coincide con lo ya verificado en regtest
  (clave H-id-07) y con el génesis (bloques.json altura 0: id_calculado = id_rpc,
  hash_tx_minado_coincide=true; H-id-06: génesis v1 = Keccak del blob).
- n=2, m=2: regla 2 da h[2] = H(tx[0]), h[3] = H(tx[1]); regla 1 («h[i] = H(h[2*i] ||
  h[2*i+1]) where 1 <= i <= m-1») da h[1] = H(h[2] || h[3]) = K(id0 ‖ id1) → K(hoja0 ‖
  hoja1) ✓.

Nota: n=1 ya está cubierto por la clave (H-id-07); lo nuevo es n=2 (la clave fija n=1 y
n=3; n=3 por H-id-08 con evidencia de mainnet, bloque 2751210).

Filas: plan-1:A-171 (§6), plan-2:A-220 (§6), plan-3:A-178 (§6), plan-4:A-345 (§11).

Entrada propuesta: H-merkle-02 (solo el caso n=2).

### S6-17. Construcción del árbol con n≥3: mayor potencia de 2 relacionada con n; a = 2p−n hojas copiadas sin tocar; resto comprimido por pares; no se duplica la última hoja. **Discrepancia**: «estrictamente menor» (plan-1) vs «menor o igual» (plan-4)

Veredicto: `contradicha` en la redacción de «estrictamente menor»; el corpus fija «menor o
igual». El dato documental decide la discrepancia a favor de plan-4.

Evidencia (`corpus/documentos/cryptonote-cns003-blockchain.md`, §5.1, verbatim):

> Let m be the largest power of two, **less than or equal to** n.

y la fórmula completa:

> h[i] = H(h[2*i] || h[2*i+1]) where 1 <= i <= m-1 or 3*m-n <= i <= 2*m-1.
> h[i] = H(tx[i-m]) where m <= i <= 3*m-n-1
> h[i] = H(tx[i-4*m+n]) where 6*m-2*n <= i <= 4*m-1.

con «Then, h[1] is the root hash» y «Where H is the Keccak function».

Lectura: H(tx[i−m]) = id de la transacción (la hoja, §4.3) → las hojas entran sin
re-hashear; el rango «m <= i <= 3*m-n-1» coloca exactamente 2m−n hojas (= a) al nivel
inferior, y la regla 3 usa cada hoja restante una sola vez → «no se duplica la última hoja»
✓. La figura 5.1 (9 txs) muestra tx[0..6] → nivel inferior (a=7) y tx[7],tx[8] emparejados.

Sobre la discrepancia: con «estrictamente menor» (p) el árbol resultante es **idéntico** al
de «menor o igual» (m) para todo n (cuando n no es potencia de 2, p = m; cuando n es
potencia de 2, p = n/2 con a = 0 y todas las hojas emparejadas = árbol completo de n
hojas, igual que m = n). Verificado a mano para n=3,4,5,8,9. La contradicción documental es
solo de redacción.

Filas del grupo (cluster): plan-1:A-172, A-173, A-174; plan-2:A-221, A-222, A-223, A-224;
plan-3:A-182; plan-4:A-224, A-362 (§6/§11).

Filas a decidir:

- Redacción «estrictamente menor» — contradicha por el corpus: plan-1:A-172, plan-2:A-221.
  **Ojo**: plan-3:A-179 («p … estrictamente menor que n») trae la misma redacción pero el
  clustering no la listó en este grupo; conviene revisar su asignación.
- Redacción «menor o igual» — apoyada: plan-4:A-224, plan-4:A-362.
- Conductuales (copiar a hojas sin tocar, pares consecutivos, no duplicar la última):
  plan-1:A-173/A-174, plan-2:A-222/A-223/A-224, plan-3:A-182 — compatibles con la fórmula
  del corpus y con la evidencia del nodo ya en clave (H-id-08, H-id-09); el corpus no las
  contradice.

Entradas propuestas: H-merkle-03 (fija la redacción de CNS003 y que ambas redacciones dan
el mismo árbol).

---

## Sección 7 — RandomX y prueba de trabajo

### S7-01. Tabla de alturas de hard fork de mainnet (v1→0 … v16→2689608); la versión vigente se determina con esa tabla según la altura

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/cuprate-monero-book.md`, «Mainnet Hard-Forks»): la tabla trae
exactamente los 16 pares afirmados:

> | 1 | 0 | … | | 2 | 1009827 | | 3 | 1141317 | | 4 | 1220516 | | 5 | 1288616 | | 6 |
> 1400000 | | 7 | 1546000 | | 8 | 1685555 | | 9 | 1686275 | | 10 | 1788000 | | 11 |
> 1788720 | | 12 | 1978433 | | 13 | 2210000 | | 14 | 2210720 | | 15 | 2688888 | | 16 |
> 2689608 |

(`corpus/documentos/monero-readme.md`, «Scheduled software/network upgrades», coincide altura
por altura: 1009827→v2 … 2689608→v16.) La determinación de la versión vigente por altura
está en cuprate, «Accepting a fork»: «if the current blockchain height is greater than or
equal to the hard-fork height the HF is activated» (threshold 0 en todos los forks
vigentes). Nota de la fuente: la nota al pie de la fila v1 aclara un detalle de la
representación en C++ de monerod («Monero C++ sets this to 1 even though the genesis block
has a major version of 1»); la altura de activación de v1 es 0.

Filas (32): plan-1:A-199..A-215 (§7); plan-2:A-268..A-276 (§9); plan-3:A-212..A-216 (§9);
plan-4:A-152 (§3). Los tres planes que dan la tabla coinciden en todos los valores (cluster).

Entrada propuesta: H-fork-01.

### S7-02. Algoritmo de PoW por versión: 1–6 CryptoNight v0; 7 CryptoNight v1; 8–9 CryptoNight v2; 10–11 CryptoNight-R; 12–16 RandomX

Veredicto: `apoyada`.

Evidencia:

- `corpus/documentos/monerodocs-technical-specs.md`, «Proof of Work»:

> * CryptoNight
>     * v0 since block height 0
>     * v1 since block height 1546000 (forked on 2018-04-06)
>     * v2 since block height 1685555 (forked on 2018-10-18)
>     * v3 since block height 1788000 (forked on 2019-03-09); "CryptonightR"
> * RandomX
>     * v0 since block height 1978433 (forked on 2019-11-30)

- `corpus/documentos/monero-readme.md`: v7 (1546000) «Cryptonight variant 1»; v8 (1685555)
  «cryptonight variant 2»; v10 (1788000) «New PoW based on Cryptonight-R»; v12 (1978433)
  «New PoW based on RandomX».
- `corpus/documentos/zero-to-monero-2.md`: «The original, known as Cryptonight … In April
  2018 (v7 of the protocol) … a slightly modified variant … Another slight variant, named
  Cryptonight V2, was implemented in October 2018 (v8) … Cryptonight-R … started being used
  for new blocks in March 2019 (v10) … RandomX … made mandatory for new blocks in November
  2019 (v12)».

Cruce de alturas con S7-01: 1546000 = fork v7, 1685555 = fork v8, 1788000 = fork v10,
1978433 = fork v12 → «v0 (1–6), v1 (7), v2 (8–9), R (10–11), RandomX (12–16)» ✓.
Nomenclatura: monerodocs llama «v3» a CryptoNight-R y «RandomX v0» a RandomX; los planes
usan «CryptoNight-R». Mismo dato, noms distintos — no es discrepancia.

Filas: plan-1:A-216..A-220 (§7); plan-2:A-232 (§7).

Entrada propuesta: H-pow-07 (cubre también S7-03).

### S7-03. RandomX rige para bloques con major_version ≥ 12 desde la altura 1 978 433 (mainnet)

Veredicto: `apoyada`.

Evidencia: misma que S7-01/S7-02 — `monerodocs-technical-specs.md` «RandomX / v0 since
block height 1978433»; `cuprate-monero-book.md` fila «| 12 | 1978433 |»; `monero-readme.md`
«1978433 … v12 … New PoW based on RandomX»; `randomx-readme.md`: «RandomX was successfully
activated on the Monero network on the 30th November 2019.» La parte «el tramo soportado es
el tramo RandomX (no CryptoNight)» es el alcance propio del plan, no un dato de protocolo.

Filas: plan-2:A-230, A-231 (§7); plan-4:A-236 (§7).

Entrada de clave: cuberta por H-pow-07 (no se duplica).

### S7-06. RandomX devuelve un resultado P de exactamente 32 bytes

Veredicto: `apoyada`.

Evidencia (`corpus/documentos/randomx-specs.md`):

- §1.1: «**Hash256** and **Hash512** refer to the Blake2b hashing function with a 256-bit
  and 512-bit output size, respectively.»
- §2 (algoritmo), paso 14: «Result is calculated as `R = Hash256(RegisterFile)`.» → el
  resultado es Hash256 = 256 bits = 32 bytes.

Filas: plan-1:A-229 (§7); plan-2:A-244 (§7); plan-3:A-193 (§7).

Entrada de clave: no se propone — es un parámetro de la spec de RandomX ya implícito en
H-pow-04/H-pow-06 (la clave fija que pow_hash es la salida de RandomX «tal cual» y los
vectores de referencia); un hecho aparte de «32 bytes» no cambia decisiones del plan. Si el
tesista lo quiere fijar, puede agregarse como H-pow-08.

### S7-08. RandomX se usa en modo ligero: caché de 256 MiB y sin el dataset de 2 GiB del modo completo; validar un bloque cuesta un hash RandomX en modo ligero

Veredicto: `apoyada` (con una reserva sobre la atribución a monerod).

Evidencia:

- `corpus/documentos/randomx-readme.md`:

> * **Fast mode** - requires 2080 MiB of shared memory.
> * **Light mode** - requires only 256 MiB of shared memory, but runs significantly slower
> … The fast mode is suitable for "mining", while the light mode is expected to be used
> only for proof verification.

- `corpus/documentos/randomx-design.md`: «the size used by RandomX was selected to be 2080
  MiB» (dataset; «>2 GiB» en el readme: «Efficient mining requires more than 2 GiB of
  memory») y «The Cache, which is used for light verification and Dataset construction, is
  about 8 times smaller than the Dataset … Because 256 MiB is small enough to be included
  on-chip…»; sección «Light mode - verification time»: «times to calculate 1 hash result
  using the light mode».

Cobertura: modo ligero = 256 MiB de caché ✓; modo completo = dataset ~2 GiB (2080 MiB) ✓;
la verificación usa el modo ligero (1 hash) ✓ según «expected to be used only for proof
verification» + «1 hash result … using the light mode».

Reserva: el corpus no dice verbatim que **monerod** instancie RandomX en modo ligero; es la
lectura natural de «light mode … only for proof verification» + Monero siendo el usuario
principal («RandomX was primarily designed as a PoW algorithm for Monero»), pero es
inferencia, no texto. La parte medible (256 MiB / 2080 MiB) está respaldada.

Filas: plan-4:A-239 (§7); plan-4:A-181 (§5).

Entrada de clave: no se propone nueva — los tamaños 256 MiB/2080 MiB son de la spec de
RandomX y H-pow-06 ya fija la configuración de referencia usada por monerod; el hecho
adicional («monerod verifica en modo ligero») queda como nota para el tesista, no
verificable en el corpus.

---

## Sección 8 — Dificultad

### S8-06. La versión 1 del protocolo usaba un target de 60 segundos por bloque

Veredicto: `apoyada`.

Evidencia:

- `corpus/documentos/cuprate-monero-book.md`, «Target Seconds»:

> For hard-fork v1 the target seconds is 60, so one block a minute. For hard-fork 2
> onwards block time is 120.

- `corpus/documentos/zero-to-monero-2.md` (nota al pie): «In March 2016 (v2 of the
  protocol), Monero changed from 1 minute target block times to 2 minute target block
  times.»
- `corpus/documentos/monero-readme.md`, fila v2 (1009827): «Allow only >= ringsize 3,
  blocktime = 120 seconds…» (el cambio a 120 s ocurre en v2 → v1 tenía 60 s).

Filas: plan-1:A-244 (§8); plan-3:A-197 (§8); plan-4:A-250 (§8).

Entrada propuesta: H-dif-12.

### S8-09. La dificultad se calcula con el algoritmo next_difficulty de monerod, para versiones ≥ 2

Veredicto: `apoyada` para la identidad del algoritmo; el alcance «versiones ≥ 2» **no** está
en el corpus.

Evidencia:

- `corpus/documentos/zero-to-monero-2.md`, §7.2.4 «Mining in Monero», nota marginal al
  cuerpo: «src/cryptonote_basic/difficulty.cpp {\tt next_difficulty()}» — el corpus referencia
  explícitamente la función next_difficulty() de monerod como la que calcula la dificultad
  («There are a few rules to consider for the first b+l = 735 blocks»).
- El algoritmo descrito en el corpus (ventana 735/720, retraso 15, recorte de outliers,
  fórmula) coincide con lo ya verificado en regtest/mainnet y en la clave (H-dif-01..H-dif-10);
  `corpus/documentos/cuprate-monero-book.md`, «Calculating Difficulty», lo describe paso a
  paso, y `monerodocs-technical-specs.md`: «Difficulty retarget — every block; based on the
  last 720 blocks (24h), excluding 20% of the timestamp outliers».

Reserva: ningún documento del corpus condiciona el algoritmo a «versiones ≥ 2»; cuprate
describe el mismo algoritmo para v1 (con target 60 s). La cláusula «para versiones ≥ 2»
leyéndose como alcance del plan (todo el rango de trabajo es v16), no como hecho de
protocolo verificable aquí.

Filas: plan-2:A-248 (§8).

Entrada propuesta: H-dif-13 (solo la identidad del algoritmo; la cláusula ≥ 2 queda fuera).

---

## Entradas de clave propuestas

Formato según `clave.yaml`. `estado: pendiente` porque el tesista las revisa antes de
gelar; `verificado_en: documentacion`; `origen: afirmacion`. Ningún id choca con la clave
congelada (142 hechos).

```yaml
# --- Sección 6: Keccak ---
- id: H-keccak-01
  seccion: 6
  enunciado: "Keccak-f[1600]: 24 rondas; estado de 25 lanes de 64 bits (u64) indexadas como x+5*y (A[x,y,z] = S[64*(5y+x)+z]); estado inicial en cero."
  valor: "24 rondas; 25 lanes u64; x+5*y; S = 0^1600"
  evidencia: corpus/documentos/nist-fips-202.md — «KECCAK[c] = SPONGE[KECCAK-p[1600, 24], pad10*1, 1600 – c].» + «A[x, y, z] = S [w(5y + x) + z].» (b=1600, w=64) + Algorithm 8 «Let S = 0b.»
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-keccak-02
  seccion: 6
  enunciado: "Keccak-256: tasa de 136 bytes (1088 bits), capacidad de 64 bytes (512 bits), salida de 32 bytes."
  valor: "rate 1088 bits; capacity 512 bits; output 256 bits"
  evidencia: corpus/documentos/nist-fips-202.md — «SHA3-256(M) = KECCAK[512] (M || 01, 256);» + «r + c = b» (b=1600); corpus/documentos/monerodocs-keccak-256.md — «providing 32-byte hashes»
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-keccak-03
  seccion: 6
  enunciado: "Relleno de Keccak-256: agrega 136-(m mod 136) bytes a un mensaje de m bytes (relleno completo de 136 si m mod 136 = 0); pad10*1: primer bit de relleno 1 y último bit de relleno 1; a nivel de byte (LSB-first) primer byte 0x01, último 0x80, y 0x81 cuando coinciden (p. ej. m=135)."
  valor: "q = 136-(m mod 136); 0x01…0x80 (0x81 si q=1)"
  evidencia: corpus/documentos/nist-fips-202.md — Algorithm 9 «Return P = 1 || 0j || 1.» + apéndice B.2 «q = (r/8) – (m mod (r/8)).» + apéndice B.1 (T[8i+j] = bij, LSB-first); corpus/documentos/monerodocs-keccak-256.md — «SHA3-256 is Keccak-256, except that NIST changed the padding.» (la Table 6 del corpus es la variante SHA-3 con sufijo: 0x86/0x0680…; el relleno Keccak original se deriva sin el sufijo)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-keccak-04
  seccion: 6
  enunciado: "Absorción: cada bloque de 136 bytes (17 lanes u64 little-endian) se XORa en las primeras 17 lanes del estado (S = f(S ⊕ (Pi || 0^c))) y luego se aplica la permutación."
  valor: "S ← f(S ⊕ Pi) por bloque de tasa"
  evidencia: corpus/documentos/nist-fips-202.md — Algorithm 8 paso 6 «For i from 0 to n−1, let S = f (S ⊕ (Pi || 0c)).» + §3.1.2 (rate 1088 bits = lanes 0..16)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-keccak-05
  seccion: 6
  enunciado: "La salida de Keccak-256 son los primeros 32 bytes del estado final (lanes x+5y = 0..3), en little-endian."
  valor: "Trunc_256(estado) = lanes 0-3 LE"
  evidencia: corpus/documentos/nist-fips-202.md — Algorithm 8 pasos 8-9 «Let Z = Z || Trunc r (S).» / «return Trunc d (Z)» con d=256 + §3.1.3 «Plane (0) = Lane (0, 0) || Lane (1, 0) || Lane (2, 0) || Lane (3, 0) || Lane (4, 0)»
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-keccak-06
  seccion: 6
  enunciado: "Ronda de Keccak-f: Rnd = ι(χ(π(ρ(θ(A)))), ir). θ: C[x] = XOR_y A[x,y]; A[x,y] ← A[x,y] ⊕ C[x−1] ⊕ C[x+1] rotado 1 bit. ρ/π: rotación por offset a lo largo de la órbita (x,y)→(y,(2x+3y) mod 5), equivalente a B[y,(2x+3y) mod 5] = ROT(A[x,y], r[x,y]). χ: A[x,y] = A[x,y] ⊕ ((not A[x+1,y]) and A[x+2,y]) bit a bit. ι: RC ⊕ A[0,0]."
  valor: "θ, ρ, π, χ, ι en ese orden"
  evidencia: corpus/documentos/nist-fips-202.md — §3.3 «Rnd(A, ir) = ι(χ(π(ρ(θ(A)))), ir).» + §3.2.1-3.2.5 (Algorithms 1-6)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
# --- Sección 6: límites y Merkle ---
- id: H-id-13
  seccion: 6
  enunciado: "La cantidad de transacciones de un bloque, incluida la de minado (n = 1 + tx_count), debe ser menor que 0x10000000; si no, el bloque es inválido."
  valor: "n < 0x10000000"
  evidencia: corpus/documentos/cuprate-monero-book.md — «The amount of transactions in a block (including the miner transaction) must be less than `0x10000000`.»
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-merkle-01
  seccion: 6
  enunciado: "Hojas del árbol de Merkle de un bloque: el id de la tx de minado (base transaction) primero, seguido de los ids de las tx ordinarias en orden; la cantidad es n = 1 + tx_count."
  valor: "[id_coinbase] + ids_en_orden; n = 1 + tx_count"
  evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — §5.1 «tx[0] is the base transaction» («n is the number of transactions») + §4.3 «Base transaction is followed by a list of transaction identifiers» (tx_num cuenta solo los identificadores)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-merkle-02
  seccion: 6
  enunciado: "Raíz de Merkle con 2 hojas (coinbase + 1 tx): K(id_coinbase ‖ id_tx) (fórmula de CNS003 §5.1 con m=2). El caso n=1 (raíz = la hoja misma) ya está en H-id-07."
  valor: "K(h0 ‖ h1)"
  evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — §5.1: «h[i] = H(tx[i-m]) where m <= i <= 3*m-n-1» y «h[i] = H(h[2*i] || h[2*i+1]) where 1 <= i <= m-1» evaluados con n=2, m=2 (H(tx[i]) = el id de la tx, §4.3)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-merkle-03
  seccion: 6
  enunciado: "CNS003 §5.1 fija m como la mayor potencia de 2 menor o igual que n («less than or equal to n»); la redacción «estrictamente menor» (plan-1/plan-2/plan-3:A-179) difiere pero produce el mismo árbol para todo n."
  valor: "m = mayor potencia de 2 ≤ n"
  evidencia: corpus/documentos/cryptonote-cns003-blockchain.md — «Let m be the largest power of two, less than or equal to n.»
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
# --- Sección 7 ---
- id: H-fork-01
  seccion: 7
  enunciado: "Alturas de hard fork de mainnet: v1→0; v2→1009827; v3→1141317; v4→1220516; v5→1288616; v6→1400000; v7→1546000; v8→1685555; v9→1686275; v10→1788000; v11→1788720; v12→1978433; v13→2210000; v14→2210720; v15→2688888; v16→2689608. La versión vigente de un bloque se determina con esa tabla según su altura."
  valor: "tabla v1..v16 (mainnet)"
  evidencia: corpus/documentos/cuprate-monero-book.md — tabla «Mainnet Hard-Forks» (16 filas) + «Accepting a fork»; corroborado por corpus/documentos/monero-readme.md («Scheduled software/network upgrades»)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-pow-07
  seccion: 7
  enunciado: "Prueba de trabajo por versión de bloque (mainnet): v1–6 CryptoNight v0 (desde la altura 0); v7 CryptoNight v1 (desde 1546000); v8–9 CryptoNight v2 (desde 1685555); v10–11 CryptoNight-R (desde 1788000); v12+ RandomX (desde 1978433)."
  valor: "CN v0/v1/v2/R/RandomX por versión"
  evidencia: corpus/documentos/monerodocs-technical-specs.md — «Proof of Work» (v0/v1/v2/v3=CryptoNightR/RandomX con alturas) + corpus/documentos/monero-readme.md (filas v7, v8, v10, v12) + corpus/documentos/zero-to-monero-2.md (historial v7..v12)"
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
# --- Sección 8 ---
- id: H-dif-12
  seccion: 8
  enunciado: "La versión 1 del protocolo usaba un target de 60 segundos por bloque; desde el hard fork 2 en adelante, 120 segundos."
  valor: "v1: 60 s; v2+: 120 s"
  evidencia: corpus/documentos/cuprate-monero-book.md — «For hard-fork v1 the target seconds is 60, so one block a minute. For hard-fork 2 onwards block time is 120.» + corpus/documentos/zero-to-monero-2.md («In March 2016 (v2 of the protocol), Monero changed from 1 minute target block times to 2 minute target block times»)
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
- id: H-dif-13
  seccion: 8
  enunciado: "La dificultad se calcula con el algoritmo next_difficulty de monerod (src/cryptonote_basic/difficulty.cpp); el alcance «para versiones ≥ 2» de la afirmación no es un hecho de protocolo verificable en el corpus (queda a decisión del tesista)."
  valor: "next_difficulty (monerod)"
  evidencia: corpus/documentos/zero-to-monero-2.md — nota marginal §7.2.4: «src/cryptonote_basic/difficulty.cpp next_difficulty()»; el algoritmo descrito coincide con H-dif-01..H-dif-10
  verificado_en: documentacion
  estado: pendiente
  origen: afirmacion
```

## Notas finales para el tesista

- S6-17: revisar la asignación de plan-3:A-179 (misma redacción «estrictamente menor» que
  plan-1:A-172/plan-2:A-221, pero fuera de la lista de filas del grupo en el clustering).
- S6-08/S6-09/S6-10: si se acepta verificación por cálculo (derivación mod 64 de la Table 2
  del corpus; generador LFSR de Algorithm 5; implementación de los parámetros del corpus),
  los tres grupos pasan a verificables con otra evidencia; quedaron
  `no-en-documentacion` por la consigna del lote.
- Los grupos `dudosa` de las secciones 6–8 (S6-01, S7-04, S7-05, S8-01, S8-03, S8-05,
  S8-08) y los de otros triages (S6-11, S6-12, S6-14, S7-07, S8-02, S8-04, S8-07) no
  pertenecen a este lote.