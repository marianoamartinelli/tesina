# HU-17-01 — Serialización SSZ y `hash_tree_root`

- **Épica:** 17 — Depósito de staking
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-01
- **Estándares aplicables:** `ssz/simple-serialize.md` («Basic types», «Composite
  types», «Serialization», «Deserialization», «Merkleization», «JSON mapping»);
  `beacon-chain.md` (tipos `Version`, `Root`, `Domain`, `BLSPubkey`, `BLSSignature`,
  `Gwei`, y contenedores `ForkData`, `SigningData`, `DepositMessage`, `DepositData`,
  `Deposit`).

## Historia

Como **cliente del servicio**, quiero **serializar y deserializar en SSZ los valores que
intervienen en un depósito, y obtener su `hash_tree_root`**, para **calcular raíces
idénticas a las de los clientes de consenso**.

## Contexto y alcance

`POST /v1/ssz/serialize` y `POST /v1/ssz/deserialize`. Sólo los tipos de la RN-1, todos
de tamaño fijo.

- `serialize`

  | Campo de entrada | Tipo | Obligatorio |
  |---|---|---|
  | `type` | string de la RN-1 | sí |
  | `value` | valor JSON del tipo (RN-2) | sí |

  Salida: `serialized` (bytes) y `hash_tree_root` (`Bytes32`).

- `deserialize`

  | Campo de entrada | Tipo | Obligatorio |
  |---|---|---|
  | `type` | string de la RN-1 | sí |
  | `serialized` | bytes, cualquier longitud | sí |

  Salida: `value` (valor JSON del tipo) y `hash_tree_root` (`Bytes32`).

## Reglas de negocio

1. **RN-1 (tipos):**

   | `type` | Definición | Bytes serializados |
   |---|---|---|
   | `boolean` | básico | 1 |
   | `uint8`, `uint16`, `uint32`, `uint64`, `uint128`, `uint256` | básicos | N/8 |
   | `Bytes4`, `Bytes32`, `Bytes48`, `Bytes96` | `Vector[byte, N]` | N |
   | `ForkData` | `current_version: Bytes4`, `genesis_validators_root: Bytes32` | 36 |
   | `SigningData` | `object_root: Bytes32`, `domain: Bytes32` | 64 |
   | `DepositMessage` | `pubkey: Bytes48`, `withdrawal_credentials: Bytes32`, `amount: uint64` | 88 |
   | `DepositData` | los campos de `DepositMessage` y `signature: Bytes96` | 184 |
   | `Deposit` | `proof: Vector[Bytes32, 33]`, `data: DepositData` | 1240 |

   Otro valor de `type` ⇒ `VALIDATION_ERROR` con `details.field` `type`. Los campos de
   los contenedores van en el orden de la tabla, que es el de `beacon-chain.md`.
2. **RN-2 (valores en JSON):** el mapeo JSON de SSZ: `uintN` como cadena decimal
   (`codificacion.md` §5), `boolean` como booleano JSON, `BytesN` como bytes
   (`codificacion.md` §2), contenedor como objeto con los nombres de campo de la RN-1,
   `Vector[Bytes32, 33]` como lista de 33 `Bytes32`. Errores de `serialize`, con
   `details.field` como ruta dentro de `value` (`value.data.amount`,
   `value.proof[3]`): campo faltante o tipo JSON equivocado ⇒ `VALIDATION_ERROR`; cadena
   decimal mal formada o `uintN` mayor que `2^N − 1` ⇒ `VALIDATION_ERROR`; hexadecimal
   mal formado ⇒ `INVALID_HEX`; `BytesN` de otra longitud ⇒ `INVALID_LENGTH`; `proof`
   con otra cantidad de elementos ⇒ `VALIDATION_ERROR` con `details.field`
   `value.proof`.
3. **RN-3 (serialización):** `serialize` de SSZ: `uintN` en little-endian; `boolean` como
   `0x01` o `0x00`; los contenedores y vectores de tamaño fijo, como la concatenación de
   sus elementos en orden.
4. **RN-4 (deserialización estricta):** `serialized` con una longitud distinta de la del
   tipo ⇒ `SSZ_INVALID_BYTES` con `reason` `length`; un `boolean` con un byte distinto de
   `0x00` y `0x01` ⇒ `SSZ_INVALID_BYTES` con `reason` `boolean` («Deserialization»: no
   se aceptan bytes sobrantes ni valores no canónicos).
5. **RN-5 (`hash_tree_root`):** la merkleización de SSZ con SHA-256, para el tipo pedido.
6. **RN-6 (bytes opacos):** en estos endpoints `pubkey` y `signature` son bytes: no se
   valida que sean puntos de la curva.

## Criterios de aceptación

### Escenario 1: Enteros en little-endian [AT-17-01-01]
- Dado, para cada `N` de 8, 16, 32, 64, 128 y 256, `type` = `uintN` y `value` = `"1"`
- Cuando se envía `POST /v1/ssz/serialize`
- Entonces `serialized` es el byte `0x01` seguido de `N/8 − 1` bytes en cero
- Y `hash_tree_root` es `serialized` completado con ceros hasta 32 bytes

### Escenario 2: Máximo y cero [AT-17-01-02]
- Dado, para cada `N`, `value` = `2^N − 1` y `value` = `"0"`
- Entonces `serialized` es `N/8` bytes `0xff` y `N/8` bytes en cero respectivamente

### Escenario 3: Ida y vuelta de enteros [AT-17-01-03]
- Dado, para cada `N`, una cadena de `N/8` bytes cualquiera
- Cuando se envía a `POST /v1/ssz/deserialize` con `type` = `uintN`
- Entonces `value` es el entero little-endian de esos bytes, en decimal, y serializarlo
  devuelve los mismos bytes y el mismo `hash_tree_root`

### Escenario 4: Entero fuera de rango [AT-17-01-04]
- Dado `type` = `uint8` y `value` = `"256"`
- Cuando se envía `POST /v1/ssz/serialize`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `value`

### Escenario 5: Entero mal escrito [AT-17-01-05]
- Dado `type` = `uint64` y `value` = `"01"`, `"-1"`, `"1.0"` o el número JSON `1`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `value`

### Escenario 6: Entero de longitud incorrecta [AT-17-01-06]
- Dado, para cada `N`, `serialized` de `N/8 − 1` o de `N/8 + 1` bytes
- Cuando se envía `POST /v1/ssz/deserialize` con `type` = `uintN`
- Entonces la respuesta es 422 con `code` `SSZ_INVALID_BYTES` y `details.reason`
  `length`

### Escenario 7: Booleanos [AT-17-01-07]
- Dado `type` = `boolean` y `value` = `true` o `false`
- Entonces `serialized` es `0x01` o `0x00`, y deserializarlos devuelve `true` o `false`

### Escenario 8: Byte de booleano no canónico [AT-17-01-08]
- Dado `type` = `boolean` y `serialized` = un byte distinto de `0x00` y `0x01` (por
  ejemplo `0x02` o `0xff`)
- Cuando se envía `POST /v1/ssz/deserialize`
- Entonces la respuesta es 422 con `code` `SSZ_INVALID_BYTES` y `details.reason`
  `boolean`

### Escenario 9: Booleano de longitud incorrecta [AT-17-01-09]
- Dado `type` = `boolean` y `serialized` = `"0x"` o `0x0000`
- Entonces la respuesta es 422 con `code` `SSZ_INVALID_BYTES` y `details.reason`
  `length`

### Escenario 10: `ForkData` [AT-17-01-10]
- Dado un `ForkData` cualquiera
- Cuando se serializa
- Entonces `serialized` es `current_version || genesis_validators_root` (36 bytes) y
  `hash_tree_root` es su raíz de SSZ
- Y deserializar `serialized` devuelve el mismo valor y la misma raíz

### Escenario 11: `SigningData` [AT-17-01-11]
- Igual al escenario 10 para `SigningData` (64 bytes)

### Escenario 12: `DepositMessage` [AT-17-01-12]
- Igual al escenario 10 para `DepositMessage` (88 bytes; `amount` en little-endian de 8
  bytes al final)

### Escenario 13: `DepositData` [AT-17-01-13]
- Igual al escenario 10 para `DepositData` (184 bytes)

### Escenario 14: `Deposit` [AT-17-01-14]
- Igual al escenario 10 para `Deposit` (1240 bytes: los 33 elementos de `proof` y después
  `data`)

### Escenario 15: Contenedor de longitud incorrecta [AT-17-01-15]
- Dado `type` = `DepositData` y `serialized` de 183 o de 185 bytes
- Entonces la respuesta es 422 con `code` `SSZ_INVALID_BYTES` y `details.reason`
  `length`

### Escenario 16: Bytes opacos [AT-17-01-16]
- Dado un `DepositData` cuyo `pubkey` no es un punto de la curva (por ejemplo, 48 bytes
  en cero)
- Cuando se serializa
- Entonces la respuesta es 200

### Escenario 17: `proof` con otra cantidad de elementos [AT-17-01-17]
- Dado un `Deposit` con 32 elementos en `proof`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `value.proof`

### Escenario 18: Tipo desconocido [AT-17-01-18]
- Dado `type` = `BeaconState`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `type`

### Escenario 19: Campo de bytes de longitud incorrecta [AT-17-01-19]
- Dado un `DepositMessage` con `pubkey` de 47 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field`
  `value.pubkey`

## Definición de Done

- [ ] AT-17-01-01 a AT-17-01-19 pasan
- [ ] RN-1 a RN-6 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-5 sin violaciones
