# HU-16-01 — Cifrado de un archivo de claves EIP-2335

- **Épica:** 16 — Archivo de claves
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-01, HU-15-01 (sintaxis de ruta)
- **Estándares aplicables:** EIP-2335 («Password requirements», «Decryption key»,
  «Password verification», «Secret decryption», «JSON schema», «Test Cases»); FIPS 197
  (AES-128); NIST SP 800-38A, §6.5 y Apéndice B.1 (modo CTR).

## Historia

Como **cliente del servicio**, quiero **guardar una clave secreta de validador en un
archivo de claves cifrado con una contraseña**, para **entregarla a un cliente de
validador en el formato que todos aceptan**.

## Contexto y alcance

`POST /v1/keystore/encrypt`. Los campos de la solicitud siguen `codificacion.md`; el
objeto `keystore` de la respuesta sigue EIP-2335 (`codificacion.md` §8).

| Campo de entrada | Tipo | Obligatorio | Por defecto |
|---|---|---|---|
| `secret_key` | `Bytes32` | sí | |
| `password` | string | sí | |
| `kdf` | `"scrypt"` o `"pbkdf2"` | sí | |
| `kdf_params` | objeto (RN-3) | no | RN-3 |
| `salt` | bytes, 1 a 64 | no | 32 bytes aleatorios |
| `iv` | `Bytes16` | no | 16 bytes aleatorios |
| `uuid` | string, UUID de RFC 4122 | no | UUID versión 4 aleatorio |
| `path` | string, `""` o ruta de HU-15-01 RN-2 | no | `""` |
| `description` | string | no | `""` |

| Campo de salida | Tipo |
|---|---|
| `keystore` | objeto EIP-2335 (RN-6) |

## Reglas de negocio

1. **RN-1 (contraseña):** la contraseña se pasa a su forma NFKD; después se quitan los
   puntos de código U+0000 a U+001F (C0), U+007F (DEL) y U+0080 a U+009F (C1); el
   espacio U+0020 se conserva; el resultado se codifica en UTF-8 (EIP-2335, «Password
   requirements»). Esos bytes son la contraseña que recibe la KDF. Un `password` que no
   se puede codificar en UTF-8 (un JSON válido como `"\ud800"`, con un sustituto UTF-16
   suelto) ⇒ `VALIDATION_ERROR` con `details.field` `password`.
2. **RN-2 (clave de descifrado):** `DK` = `scrypt(contraseña, salt, n, r, p, dklen)` o
   `PBKDF2-HMAC-SHA256(contraseña, salt, c, dklen)` según `kdf`.
3. **RN-3 (parámetros de la KDF):** si `kdf_params` está, trae todas las claves de su
   KDF, como enteros JSON; si no está, valen los valores por defecto, que son los de los
   vectores de EIP-2335:

   | KDF | Clave | Rango admitido | Por defecto |
   |---|---|---|---|
   | scrypt | `dklen` | 32 a 64 | 32 |
   | scrypt | `n` | potencia de 2, de 2 a 262144 | 262144 |
   | scrypt | `r` | 1 a 8 | 8 |
   | scrypt | `p` | 1 a 16 | 1 |
   | pbkdf2 | `dklen` | 32 a 64 | 32 |
   | pbkdf2 | `c` | 1 a 1048576 | 262144 |

   Una clave faltante o fuera de rango ⇒ `VALIDATION_ERROR` con `details.field`
   `kdf_params.<clave>`, en el orden de la tabla. Con scrypt, validadas las cuatro
   claves por separado, además tiene que cumplirse `n < 2^(16·r)`; si no,
   `VALIDATION_ERROR` con `details.field` `kdf_params.n` (con `r = 1`, `n` llega a
   32768). Los topes y esta condición son reglas de este servicio: acotan memoria y
   tiempo y excluyen combinaciones que scrypt no admite. El `prf` de PBKDF2 es siempre `hmac-sha256` y
   no se recibe.
4. **RN-4 (cifrado):** `cipher.message` = AES-128-CTR del secreto con clave `DK[0:16]` y
   bloque de contador inicial `iv`.
5. **RN-5 (contador):** el bloque de contador es el `iv` leído como entero big-endian de
   128 bits, y se incrementa en 1 módulo 2^128 por cada bloque (función de incremento
   estándar de SP 800-38A, Apéndice B.1, con `m = 128`).
6. **RN-6 (checksum y forma del archivo):** `checksum.message` =
   `SHA-256(DK[16:32] || cipher.message)`. El objeto `keystore` tiene exactamente:
   `crypto.kdf` (`function`, `params` con `dklen`, `n`, `p`, `r` y `salt` para scrypt, o
   `dklen`, `c`, `prf: "hmac-sha256"` y `salt` para pbkdf2, y `message: ""`),
   `crypto.checksum` (`function: "sha256"`, `params: {}`, `message`), `crypto.cipher`
   (`function: "aes-128-ctr"`, `params` con `iv`, `message`), `description`, `pubkey`,
   `path`, `uuid` y `version: 4`. Los bytes van en hexadecimal en minúsculas y sin
   prefijo; `pubkey` = `SkToPk(secret_key)` (HU-14-01); `uuid` en minúsculas.
7. **RN-7 (validación de la solicitud):** en el orden de la tabla de entrada.
   `secret_key` inválida ⇒ `INVALID_SECRET_KEY`; `kdf` fuera de la enumeración ⇒
   `VALIDATION_ERROR`; `salt` vacía o de más de 64 bytes ⇒ `VALIDATION_ERROR`; `iv` de
   otra longitud ⇒ `INVALID_LENGTH`; `uuid` que no tiene la forma
   `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` en hexadecimal ⇒ `VALIDATION_ERROR`; `path`
   distinto de `""` que no cumple HU-15-01 RN-2 ⇒ `INVALID_PATH`.

### Valores de referencia

EIP-2335, «Test Cases»: la contraseña de los dos vectores es
`𝔱𝔢𝔰𝔱𝔭𝔞𝔰𝔰𝔴𝔬𝔯𝔡🔑`, cuya codificación según RN-1 es
`0x7465737470617373776f7264f09f9491` (los bytes UTF-8 de `testpassword🔑`).

## Criterios de aceptación

### Escenario 1: Vector scrypt de EIP-2335 [AT-16-01-01]
- Dado el secreto, la contraseña, la `salt`, el `iv`, los parámetros (`dklen` 32, `n`
  262144, `p` 1, `r` 8), la `path`, la `description` y el `uuid` del vector scrypt de
  EIP-2335, con `kdf` = `scrypt`
- Cuando se envía `POST /v1/keystore/encrypt`
- Entonces `keystore` es igual, como objeto JSON, al archivo del vector

### Escenario 2: Vector PBKDF2 de EIP-2335 [AT-16-01-02]
- Dado los datos del vector PBKDF2 de EIP-2335 (`dklen` 32, `c` 262144), con `kdf` =
  `pbkdf2`
- Cuando se envía `POST /v1/keystore/encrypt`
- Entonces `keystore` es igual, como objeto JSON, al archivo del vector

### Escenario 3: Valores por defecto con scrypt [AT-16-01-03a]
- Dado sólo `secret_key`, `password` y `kdf` = `scrypt`
- Entonces `crypto.kdf.params` tiene `dklen` 32, `n` 262144, `r` 8, `p` 1 y una `salt` de
  32 bytes; `crypto.cipher.params.iv` tiene 16 bytes; `uuid` tiene la forma de RFC 4122
  con versión 4; `path` y `description` son `""`; `version` es 4

### Escenario 3b: Valores por defecto con PBKDF2 [AT-16-01-03b]
- Dado sólo `secret_key`, `password` y `kdf` = `pbkdf2`
- Entonces `crypto.kdf.params` tiene `dklen` 32, `c` 262144, `prf` `hmac-sha256` y una
  `salt` de 32 bytes

### Escenario 4: Aleatoriedad [AT-16-01-04]
- Dado dos solicitudes iguales sin `salt`, `iv` ni `uuid`
- Entonces las dos `salt`, los dos `iv` y los dos `uuid` son distintos

### Escenario 5: Ida y vuelta [AT-16-01-05]
- Dado un `keystore` devuelto por este endpoint con cualquier KDF
- Cuando se envía a `POST /v1/keystore/decrypt` con la misma contraseña
- Entonces `secret` es igual a la `secret_key` original

### Escenario 6: Normalización NFKD [AT-16-01-06]
- Dado los datos del escenario 1 con la contraseña `testpassword🔑` en lugar de la
  original
- Entonces `crypto` es igual al del escenario 1

### Escenario 7: Caracteres de control [AT-16-01-07]
- Dado los datos del escenario 1 con la contraseña `testpassword🔑` con U+0000, U+007F y
  U+0085 intercalados
- Entonces `crypto` es igual al del escenario 1

### Escenario 8: El espacio se conserva [AT-16-01-08]
- Dado los datos del escenario 1 con la contraseña `test password🔑`
- Entonces `crypto.checksum.message` es distinto del del escenario 1

### Escenario 9: KDF desconocida [AT-16-01-09]
- Dado `kdf` = `argon2`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `kdf`

### Escenario 10: Parámetros fuera de rango [AT-16-01-10]
- Dado `kdf` = `scrypt` y `kdf_params` con `n` = 3, o `n` = 524288, o `r` = 0, o
  `dklen` = 31, y el resto de las claves válidas
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `kdf_params.n`, `kdf_params.n`, `kdf_params.r` o `kdf_params.dklen` respectivamente

### Escenario 11: Secreto inválido [AT-16-01-11]
- Dado `secret_key` = 32 bytes en cero
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY`

### Escenario 12: IV de longitud incorrecta [AT-16-01-12]
- Dado `iv` de 15 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field` `iv`

### Escenario 13: Ruta inválida [AT-16-01-13]
- Dado `path` = `m/0'`
- Entonces la respuesta es 422 con `code` `INVALID_PATH` y `details.field` `path`

### Escenario 14: UUID mal formado [AT-16-01-14]
- Dado `uuid` = `no-es-un-uuid`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `uuid`

### Escenario 15: scrypt con `n` no menor que `2^(16·r)` [AT-16-01-15]
- Dado `kdf` = `scrypt` y `kdf_params` = `{"dklen": 32, "n": 65536, "r": 1, "p": 1}`
- Cuando se envía `POST /v1/keystore/encrypt`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `kdf_params.n`
- Y con `n` = 32768 y el resto igual, la respuesta es 200

### Escenario 16: Contraseña que no se codifica en UTF-8 [AT-16-01-16]
- Dado un cuerpo JSON válido cuyo `password` es `"\ud800"` (sustituto suelto)
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `password`

## Definición de Done

- [ ] AT-16-01-01 a AT-16-01-16 pasan
- [ ] RN-1 a RN-7 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-5 sin violaciones
