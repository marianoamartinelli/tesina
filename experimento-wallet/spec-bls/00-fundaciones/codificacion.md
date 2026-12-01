# Convenciones de codificación

Cómo viajan los valores en la API. Valen para todos los endpoints salvo donde una HU fije
otra cosa de forma explícita (el único caso es el archivo de claves de EIP-2335, §8).

## 1. Transporte

- Toda solicitud con cuerpo es `POST` con un objeto JSON en UTF-8. Toda respuesta,
  incluida la de error, es un objeto JSON con `Content-Type: application/json`.
- Éxito: HTTP 200. Error: el status y la estructura de `modelo-de-errores.md`.
- Los campos del cuerpo que el contrato no define se ignoran.
- Un campo opcional presente con valor `null` no cuenta como ausente: ⇒
  `VALIDATION_ERROR`, salvo en un campo que la HU declara ignorado.
- El cuerpo es JSON según RFC 8259: `NaN`, `Infinity` y `-Infinity` no son JSON ⇒
  `MALFORMED_JSON`.
- Las rutas se comparan sin la query string, que se ignora.
- Los nombres de campo están en inglés y en `snake_case`, con el vocabulario de los
  estándares (`pubkey`, `signature`, `message`, `withdrawal_credentials`).

## 2. Bytes

| | Regla |
|---|---|
| Forma | Cadena `0x` seguida de una cantidad par de dígitos hexadecimales. Los bytes vacíos son `"0x"` |
| Entrada | El prefijo es exactamente `0x` (no `0X`); los dígitos pueden ser mayúsculas o minúsculas. Otra forma ⇒ `INVALID_HEX` |
| Salida | Siempre dígitos en minúsculas |
| Longitud | Un campo de longitud fija con otra cantidad de bytes ⇒ `INVALID_LENGTH`, con `details.expected` y `details.actual` en bytes |

Tipos de bytes de longitud fija que usa la spec:

| Tipo | Bytes | Uso |
|---|---|---|
| `Bytes4` | 4 | `domain_type`, `fork_version` |
| `Bytes16` | 16 | `iv` de AES-128-CTR |
| `Bytes20` | 20 | dirección de ejecución en credenciales de retiro |
| `Bytes32` | 32 | raíces, dominios, credenciales de retiro, claves secretas, checksum |
| `Bytes48` | 48 | punto comprimido de G1 (clave pública) |
| `Bytes96` | 96 | punto comprimido de G2 (firma) |

## 3. Puntos

- Un punto de G1 viaja como sus 48 bytes comprimidos y un punto de G2 como sus 96 bytes
  comprimidos, según el borrador de curvas, revisión 16, §5.3 con `C_bit = 1`. La forma no
  comprimida (`C_bit = 0`) no se acepta en ningún campo: se rechaza como
  `POINT_INVALID_ENCODING` donde el endpoint devuelve errores, y como inválida donde el
  endpoint devuelve `valid: false`.
- Coordenadas afines, cuando la API las expone o las recibe:
  - elemento de GF(p) (`Fp`): bytes de longitud 48, big-endian (`I2OSP(valor, 48)`), con
    valor menor que `p`. En la salida, siempre 48 bytes (96 dígitos), con ceros a la
    izquierda;
  - elemento de GF(p²) (`Fp2`): objeto `{"c0": Fp, "c1": Fp}` que representa
    `c0 + c1·u`, con `u² + 1 = 0` (la torre de §4.2.1 del borrador de curvas; RFC 9380
    escribe la misma base como `(1, I)`).
- El punto en el infinito se representa con `"infinity": true` y coordenadas `null`.

## 4. Escalares y claves secretas

Una clave secreta `SK` viaja como `I2OSP(SK, 32)`: `Bytes32`, big-endian (borrador de
curvas, §5.2). Es válida si `1 ≤ SK < r`. Ejemplo: la clave secreta
`6083874454709270928345386274498605044986640685124978867557563392430687146096` (EIP-2333,
caso 0, `master_SK`) viaja como
`0x0d7359d57963ab8fbbde1852dcf553fedbc31f464d80ee7d40ae683122b45070`.

## 5. Enteros

| Clase | Codificación | Ejemplos |
|---|---|---|
| Valores `uintN` de SSZ, incluidos montos en Gwei | Cadena decimal, patrón `^(0\|[1-9][0-9]*)$` (mapeo JSON de SSZ) | `amount` |
| Conteos, longitudes, índices y parámetros | Número entero JSON (no cadena, no booleano, sin parte fraccionaria) | `len_in_bytes`, `index`, `n`, `r`, `p`, `c`, `dklen` |

Un entero de la segunda clase escrito como `1.0`, como `"1"` o como `true` ⇒
`VALIDATION_ERROR`.

## 6. Booleanos

`true` / `false` de JSON. Los endpoints de verificación responden `{"valid": <bool>}`.

## 7. Rutas de derivación

Cadena con la sintaxis de EIP-2334: `m`, seguida de cero o más componentes `/<índice>`,
donde `<índice>` es un entero decimal sin ceros a la izquierda (salvo el propio `0`) entre
`0` y `2^32 − 1`. Sin espacios, sin apóstrofos, sin barra final. Ejemplos válidos: `m`,
`m/0`, `m/12381/3600/0/0/0`. Las reglas completas están en HU-15-01 RN-2.

## 8. Excepción: el archivo de claves de EIP-2335

Dentro del objeto `keystore` (HU-16-01 y HU-16-02) rige el formato de EIP-2335 y no esta
convención: los bytes van en hexadecimal **sin** prefijo `0x` (`salt`, `iv`, `message`,
`pubkey`), y los parámetros de la KDF son números JSON. Los campos de la solicitud fuera
del objeto `keystore` siguen esta convención.

## 9. Textos

`password` es una cadena JSON arbitraria. `dst` y `message` son bytes, no texto: un DST
ASCII como `QUUX-V01-CS02-with-BLS12381G2_XMD:SHA-256_SSWU_RO_` viaja como sus bytes ASCII
en hexadecimal.
