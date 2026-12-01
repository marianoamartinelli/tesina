# Estándares y parámetros

Qué documento rige cada parte del servicio, en qué revisión, y las constantes de
protocolo que la API usa. Las HU citan estos documentos por nombre y sección; las citas
son para ubicar la regla, no un requisito de lectura: cada criterio de aceptación se
entiende con lo que dice la spec.

## 1. Documentos que rigen

| Parte | Documento | Qué se toma |
|---|---|---|
| Esquema de firmas | `draft-irtf-cfrg-bls-signature`, **revisión 04** | §2 (operaciones núcleo: `KeyGen`, `SkToPk`, `KeyValidate`, `CoreSign`, `CoreVerify`, `Aggregate`, `CoreAggregateVerify`), §3.3 (esquema con prueba de posesión: `Sign`, `Verify`, `AggregateVerify`, `FastAggregateVerify`), §4.2.3 (ciphersuite) |
| Curva, serialización, subgrupo, emparejamiento | `draft-irtf-cfrg-pairing-friendly-curves`, **revisión 16** | §4.2.1 (parámetros de BLS12-381 y torre de extensiones), §5.1–§5.4 (serialización y deserialización de puntos, sólo la forma comprimida), §5.2 (escalares), §5.4.1 (pertenencia al subgrupo), Apéndice A.2 (emparejamiento óptimo de Ate), Apéndices C y D (vectores) |
| Hash to curve | RFC 9380 | §3 (`hash_to_curve`), §4.1 (`sgn0`), §5.2 y §5.3.1 (`hash_to_field`, `expand_message_xmd`), §5.3.3 (DST de más de 255 bytes), §6.6.3 (SSWU para AB = 0), §7 (cofactor), §8.8.2 (suite `BLS12381G2_XMD:SHA-256_SSWU_RO_`), Apéndice E.3 (isogenia), Apéndices J.10.1 y K.1–K.2 (vectores) |
| HKDF | RFC 5869 | `HKDF-Extract` y `HKDF-Expand` con SHA-256 |
| Derivación de claves | EIP-2333 | Versión posterior a la actualización del 17 de septiembre de 2020: `HKDF_mod_r` es el `KeyGen` de la revisión 04 del borrador de firmas |
| Rutas | EIP-2334 | Sintaxis de la ruta y rutas de las claves de validador |
| Archivo de claves | EIP-2335 | Procesamiento de la contraseña, módulos `kdf`, `checksum` y `cipher`, esquema JSON, versión 4 |
| AES | FIPS 197 y NIST SP 800-38A | AES-128; modo CTR (§6.5) con la función de incremento estándar del Apéndice B.1 |
| Ethereum | consensus specs v1.6.1, phase 0 | `beacon-chain.md` (tipos, constantes, `compute_domain`, `compute_signing_root`, contenedores del depósito, `apply_deposit`), `validator.md` (credenciales de retiro, armado del depósito), `deposit-contract.md` |
| SSZ | consensus specs v1.6.1, `ssz/simple-serialize.md` | Serialización, deserialización, merkleización y mapeo JSON de los tipos que usa la épica 17 |

**Revisión del borrador de firmas.** Rige la 04, que es la que citan las consensus specs.
Donde otra revisión difiera, vale la 04. Difieren, entre otras cosas, en `KeyGen` (§2.3)
y en `CoreAggregateVerify` (§2.9).

**Remisiones del borrador de firmas.** El Apéndice A de la revisión 04 remite a «Section
4.2.2» de una revisión anterior del borrador de curvas y al formato de serialización de
ZCash. En la revisión 16 los parámetros de BLS12-381 están en §4.2.1 y el formato
normativo, que es el de ZCash, en §5.

## 2. Constantes de protocolo

| Nombre | Valor | Fuente |
|---|---|---|
| Ciphersuite y DST de firma | `BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_`, 43 bytes ASCII | borrador de firmas 04 §4.2.3; `beacon-chain.md`, «BLS signatures» |
| Suite de hash to curve | `BLS12381G2_XMD:SHA-256_SSWU_RO_` | RFC 9380 §8.8.2 |
| `DOMAIN_DEPOSIT` | `0x03000000` | `beacon-chain.md`, «Domain types» |
| `GENESIS_FORK_VERSION` | `0x00000000` (mainnet) | `beacon-chain.md`, «Genesis settings» |
| `MIN_DEPOSIT_AMOUNT` | `1000000000` Gwei | `beacon-chain.md`, «Gwei values»; `validator.md`, «Submit deposit» |
| `BLS_WITHDRAWAL_PREFIX` | `0x00` | `beacon-chain.md`, «Withdrawal prefixes» |
| `ETH1_ADDRESS_WITHDRAWAL_PREFIX` | `0x01` | ídem |
| `DEPOSIT_CONTRACT_TREE_DEPTH` | `32`; `Deposit.proof` tiene `32 + 1 = 33` elementos | `beacon-chain.md`, «Misc» y `Deposit` |
| `G2_POINT_AT_INFINITY` | el byte `0xc0` seguido de 95 bytes en cero | `altair/bls.md`, «Constants» |
| Propósito y tipo de moneda de EIP-2334 | `12381` y `3600` | EIP-2334, «Purpose» y «Coin type» |

## 3. Convenciones que esta spec fija donde las fuentes dejan opciones

| Tema | Qué fija la spec | Dónde |
|---|---|---|
| Forma de los puntos | Sólo la comprimida, de entrada y de salida | `codificacion.md` §3; HU-12-02 RN-2 |
| Punto en el infinito | Lo aceptan la decodificación, la codificación, la agregación de firmas y el emparejamiento; `KeyValidate` lo rechaza | HU-12-02 RN-4; HU-14-01 RN-4 |
| Escalar cero | No es una clave secreta válida | HU-14-01 RN-1 |
| Pertenencia al subgrupo | Es parte de toda decodificación de un punto, también en `Aggregate` | HU-12-02 RN-2; HU-14-03 RN-2 |
| `FastAggregateVerify` | Aplica `KeyValidate` a cada clave pública de la lista | HU-14-06 RN-2 |
| `AggregateVerify` | Acepta mensajes repetidos (esquema con prueba de posesión) | HU-14-07 RN-2 |
| Verificación por lotes | Definida por la spec en términos de `Verify` | HU-14-08 RN-1 |
| Emparejamiento | La salida literal del Apéndice A.2, sin múltiplos del exponente final | HU-14-04 RN-2 |
| Contador de AES-128-CTR | Los 128 bits del bloque se incrementan como entero big-endian módulo 2^128 | HU-16-01 RN-5 |
| Credenciales de retiro en un depósito | No se validan más allá de su longitud | HU-17-04 RN-4 |
