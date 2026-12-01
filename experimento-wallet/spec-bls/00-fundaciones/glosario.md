# Glosario

Referencia única de vocabulario. Si una HU usa un término definido acá, se interpreta según
esta definición. Los nombres en `monoespaciado` son los de los estándares.

## Curva y grupos

- **BLS12-381:** curva de emparejamiento de la familia Barreto-Lynn-Scott con
  característica `p` de 381 bits (borrador de curvas, §4.2.1).
- **p:** característica del cuerpo base GF(p).
- **r:** orden primo de los subgrupos G1 y G2.
- **GF(p²):** extensión cuadrática `GF(p)[u] / (u² + 1)`. Un elemento es `c0 + c1·u`.
- **E:** la curva `y² = x³ + 4` sobre GF(p).
- **E':** la curva `y² = x³ + 4·(u + 1)` sobre GF(p²) (el *twist*).
- **G1:** subgrupo de orden `r` de E(GF(p)). Las claves públicas son puntos de G1.
- **G2:** subgrupo de orden `r` de E'(GF(p²)). Las firmas son puntos de G2. (El borrador
  de curvas lo llama G'_2; el de firmas, G2.)
- **GT:** subgrupo de orden `r` del grupo multiplicativo de GF(p¹²), donde cae el
  emparejamiento.
- **Cofactor:** cociente entre el orden de la curva y `r` (`h` para E, `h'` para E').
- **Punto en el infinito / identidad:** el neutro de la suma de puntos. Tiene codificación
  propia (bit `I`).
- **Generador:** `BP` para G1 y `BP'` para G2, los puntos base del borrador de curvas,
  §4.2.1. El borrador de firmas los llama `P1` y `P2`.
- **Pertenencia al subgrupo:** que `r·P` sea la identidad (borrador de curvas, §5.4.1).

## Codificación de puntos

- **Forma comprimida:** la codificación de un punto con sólo su coordenada `x`, más tres
  bits de metadatos en los bits más altos del primer byte (borrador de curvas, §5.3).
  48 bytes para G1, 96 para G2.
- **Bit C:** bit más alto del primer byte. Vale 1 en la forma comprimida.
- **Bit I:** segundo bit más alto. Vale 1 en la identidad.
- **Bit S:** tercer bit más alto. En un punto comprimido distinto de la identidad, indica
  el «signo» de `y` según `sign_GF_p` (§5.1 del borrador de curvas); en la identidad vale 0.
- **Decodificar / deserializar:** pasar de bytes a punto, con todas las validaciones de
  HU-12-02 RN-2.

## Hash to curve

- **DST (*domain separation tag*):** cadena de bytes que separa usos distintos de la
  misma función de hash a la curva (RFC 9380, §3.1).
- **`expand_message_xmd`:** función de RFC 9380 §5.3.1 que expande un mensaje a una
  cadena de bytes de longitud pedida usando SHA-256.
- **`hash_to_field`:** función de RFC 9380 §5.2 que produce elementos de cuerpo `u[0]`,
  `u[1]` a partir del mensaje.
- **`map_to_curve`:** SSWU sobre la curva isógena seguido de la isogenia de grado 3
  (RFC 9380, §6.6.3 y Apéndice E.3). Produce `Q0` y `Q1`.
- **`hash_to_curve`:** `clear_cofactor(Q0 + Q1)` (RFC 9380, §3).
- **`sgn0`:** el signo de un elemento de cuerpo según RFC 9380 §4.1. No es el mismo que
  el bit S de la serialización.

## Firmas

- **Clave secreta (SK):** entero `1 ≤ SK < r`.
- **Clave pública (PK):** `SK·BP`, en forma comprimida.
- **`SkToPk`, `KeyValidate`, `Sign`, `Verify`, `Aggregate`, `FastAggregateVerify`,
  `AggregateVerify`:** las funciones del borrador de firmas, revisión 04, en el esquema
  con prueba de posesión.
- **Prueba de posesión:** esquema del borrador de firmas (§3.3) que defiende de ataques
  de clave maliciosa exigiendo que cada clave pública se acompañe de una prueba de que
  su dueño conoce la clave secreta. En Ethereum ese papel lo cumple la firma del depósito.
- **Emparejamiento (*pairing*):** el mapa bilineal `e: G1 × G2 → GT` del Apéndice A.2 del
  borrador de curvas.
- **Agregación:** suma de firmas (puntos de G2) en una sola.
- **Verificación por lotes:** verificación de varias tripletas (clave, mensaje, firma)
  independientes; definida en HU-14-08.

## Derivación y archivo de claves

- **Semilla (*seed*):** bytes de entrada de EIP-2333, de al menos 32.
- **Ruta:** cadena `m/i/j/…` que indica el camino en el árbol de claves de EIP-2333
  (EIP-2334).
- **Clave Lamport comprimida:** `compressed_lamport_PK` de EIP-2333, el valor intermedio
  de cada paso de derivación hija.
- **Clave de retiro / clave de firma:** las dos claves de un validador según EIP-2334:
  `m/12381/3600/i/0` y `m/12381/3600/i/0/0`.
- **Archivo de claves (*keystore*):** objeto JSON de EIP-2335 que guarda un secreto
  cifrado con una contraseña.
- **KDF:** función de derivación de la clave de descifrado a partir de la contraseña:
  `scrypt` o `pbkdf2` (EIP-2335).

## Depósito y SSZ

- **SSZ:** SimpleSerialize, la serialización de las consensus specs.
- **`hash_tree_root`:** raíz de Merkle de un valor SSZ (merkleización de SSZ).
- **Gwei:** 10⁹ wei. Los montos de depósito se expresan en Gwei.
- **Fork version:** `Version` de 4 bytes. Para depósitos se usa `GENESIS_FORK_VERSION`.
- **Dominio:** `Domain` de 32 bytes que separa los tipos de mensaje firmados
  (`compute_domain`).
- **Raíz de firma (*signing root*):** `hash_tree_root(SigningData(object_root, domain))`,
  lo que efectivamente se firma (`compute_signing_root`).
- **Credenciales de retiro:** `withdrawal_credentials`, 32 bytes que fijan a dónde van los
  retiros del validador (`validator.md`).
- **Depósito:** `DepositData` firmado que se envía al contrato de depósito para dar de
  alta un validador.
