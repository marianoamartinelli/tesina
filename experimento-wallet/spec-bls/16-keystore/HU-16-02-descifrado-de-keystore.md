# HU-16-02 — Descifrado de un archivo de claves EIP-2335

- **Épica:** 16 — Archivo de claves
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-16-01
- **Estándares aplicables:** EIP-2335 (todas las secciones de «Specification» y «Test
  Cases»); FIPS 197; NIST SP 800-38A, §6.5 y Apéndice B.1.

## Historia

Como **cliente del servicio**, quiero **recuperar el secreto de un archivo de claves con
su contraseña, y que una contraseña equivocada se detecte**, para **cargar claves de
validador generadas por cualquier herramienta compatible**.

## Contexto y alcance

`POST /v1/keystore/decrypt`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `keystore` | objeto EIP-2335 | sí |
| `password` | string | sí |

| Campo de salida | Tipo |
|---|---|
| `secret` | bytes (`cipher.message` descifrado) |

## Reglas de negocio

1. **RN-1 (validación del archivo):** si `keystore` falta o no es un objeto ⇒
   `VALIDATION_ERROR` con `details.field` `keystore`. Dentro del objeto, toda falla da
   `KEYSTORE_INVALID` con `details.field` = la ruta del campo (`keystore.version`,
   `keystore.crypto.kdf.params.n`, …), y se valida en este orden:
   Los cuatro campos que el esquema JSON de EIP-2335 declara obligatorios (`version`,
   `uuid`, `path` y `crypto`) lo son; su ausencia da `KEYSTORE_INVALID` con su ruta.

   1. `version`: entero JSON igual a 4;
   2. `uuid`: string con la forma `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` en hexadecimal;
   3. `path`: string, `""` o una ruta de HU-15-01 RN-2;
   4. `crypto`: objeto con `kdf`, `checksum` y `cipher`, cada uno objeto con `function`
      (string), `params` (objeto) y `message` (string), validados en ese orden;
   5. `crypto.kdf.function`: `scrypt` o `pbkdf2`; `crypto.kdf.params`: las claves y
      rangos de HU-16-01 RN-3 (scrypt: `dklen`, `n`, `r`, `p`; pbkdf2: `dklen`, `c`, y
      además `prf` igual a `hmac-sha256`); con scrypt, validadas esas claves, además
      `n < 2^(16·r)` (si no, la ruta es `keystore.crypto.kdf.params.n`); y después
      `salt` de 1 a 64 bytes;
   6. `crypto.checksum.function`: `sha256`; `crypto.checksum.message`: 32 bytes;
   7. `crypto.cipher.function`: `aes-128-ctr`; `crypto.cipher.params.iv`: 16 bytes;
      `crypto.cipher.message`: al menos 1 byte.

   Los bytes dentro de `keystore` van en hexadecimal sin prefijo, con dígitos en
   mayúsculas o minúsculas y cantidad par; con prefijo `0x` u otra forma son inválidos.
   `description` y `pubkey` no se validan ni se usan; los campos desconocidos se ignoran.
2. **RN-2 (contraseña):** se procesa como en HU-16-01 RN-1; un `password` que no se
   puede codificar en UTF-8 ⇒ `VALIDATION_ERROR` con `details.field` `password`.
3. **RN-3 (verificación):** con `DK` derivada según `crypto.kdf`, si
   `SHA-256(DK[16:32] || cipher.message)` es distinto de `checksum.message` ⇒
   `KEYSTORE_WRONG_PASSWORD` (EIP-2335, «Password verification»). Esta comprobación va
   después de toda la RN-1.
4. **RN-4 (descifrado):** `secret` = AES-128-CTR de `cipher.message` con clave
   `DK[0:16]`, contador inicial `iv` y el incremento de HU-16-01 RN-5.

## Criterios de aceptación

### Escenario 1: Vector scrypt de EIP-2335 [AT-16-02-01]
- Dado el archivo del vector scrypt de EIP-2335 y su contraseña
- Cuando se envía `POST /v1/keystore/decrypt`
- Entonces `secret` es el secreto del vector

### Escenario 2: Vector PBKDF2 de EIP-2335 [AT-16-02-02]
- Dado el archivo del vector PBKDF2 de EIP-2335 y su contraseña
- Entonces `secret` es el secreto del vector

### Escenario 3: Contraseña equivalente por NFKD [AT-16-02-03]
- Dado cualquiera de los dos archivos y la contraseña `testpassword🔑`
- Entonces `secret` es el secreto del vector

### Escenario 4: Contraseña con caracteres de control [AT-16-02-04]
- Dado cualquiera de los dos archivos y la contraseña `testpassword🔑` con U+0007 y
  U+009F intercalados
- Entonces `secret` es el secreto del vector

### Escenario 5: Contraseña equivocada [AT-16-02-05]
- Dado el archivo del vector PBKDF2 y la contraseña `testpassword`
- Entonces la respuesta es 422 con `code` `KEYSTORE_WRONG_PASSWORD`

### Escenario 6: Mensaje cifrado alterado [AT-16-02-06]
- Dado el archivo del vector PBKDF2 con un bit de `crypto.cipher.message` invertido y la
  contraseña correcta
- Entonces la respuesta es 422 con `code` `KEYSTORE_WRONG_PASSWORD`

### Escenario 7: Versión distinta de 4 [AT-16-02-07]
- Dado el archivo del vector PBKDF2 con `version` = 3
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.version`

### Escenario 8: KDF no admitida [AT-16-02-08]
- Dado el archivo del vector PBKDF2 con `crypto.kdf.function` = `argon2`
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.kdf.function`

### Escenario 9: PRF no admitida [AT-16-02-09]
- Dado el archivo del vector PBKDF2 con `crypto.kdf.params.prf` = `hmac-sha512`
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.kdf.params.prf`

### Escenario 10: Checksum no admitido [AT-16-02-10]
- Dado el archivo del vector PBKDF2 con `crypto.checksum.function` = `sha512`
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.checksum.function`

### Escenario 11: Cifrado no admitido [AT-16-02-11]
- Dado el archivo del vector PBKDF2 con `crypto.cipher.function` = `aes-256-ctr`
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.cipher.function`

### Escenario 12: IV mal formado [AT-16-02-12]
- Dado el archivo del vector PBKDF2 con `crypto.cipher.params.iv` con prefijo `0x`, o de
  15 bytes
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.cipher.params.iv`

### Escenario 13: Campo obligatorio ausente [AT-16-02-13]
- Dado el archivo del vector PBKDF2 sin `uuid`, o sin `crypto`
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.uuid` o `keystore.crypto` respectivamente

### Escenario 14: Parámetro de KDF fuera de rango [AT-16-02-14]
- Dado el archivo del vector scrypt con `crypto.kdf.params.n` = 1048576
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.kdf.params.n`, sin ejecutar la KDF

### Escenario 15: Archivo que no es un objeto [AT-16-02-15]
- Dado `keystore` = `"{}"` (un string)
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `keystore`

### Escenario 16: scrypt con `n` no menor que `2^(16·r)` [AT-16-02-16]
- Dado el archivo del vector scrypt con `crypto.kdf.params.n` = 65536 y
  `crypto.kdf.params.r` = 1
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.crypto.kdf.params.n`, sin ejecutar la KDF

### Escenario 17: Contraseña que no se codifica en UTF-8 [AT-16-02-17]
- Dado el archivo del vector PBKDF2 y un `password` `"\ud800"` (sustituto suelto)
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `password`

### Escenario 18: Falta `path` [AT-16-02-18]
- Dado el archivo del vector PBKDF2 sin `path`
- Entonces la respuesta es 422 con `code` `KEYSTORE_INVALID` y `details.field`
  `keystore.path`

## Definición de Done

- [ ] AT-16-02-01 a AT-16-02-18 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-5 sin violaciones
