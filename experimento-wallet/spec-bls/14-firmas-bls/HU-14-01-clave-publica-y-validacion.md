# HU-14-01 — Clave pública y validación de claves públicas

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-02
- **Estándares aplicables:** borrador de firmas 04: §2.4 (`SkToPk`), §2.5
  (`KeyValidate`), §5.1; borrador de curvas 16: §5.2 (escalares), §5.6.2 y §5.6.3,
  Apéndices D.1 y D.3; EIP-2335, «Test Cases» (par secreto / clave pública).

## Historia

Como **cliente del servicio**, quiero **obtener la clave pública de una clave secreta y
saber si una clave pública es válida**, para **registrar validadores sólo con claves que
el protocolo acepta**.

## Contexto y alcance

Dos endpoints:

- `POST /v1/sk-to-pk`

  | Campo de entrada | Tipo | Obligatorio |
  |---|---|---|
  | `secret_key` | `Bytes32` | sí |

  Salida: `pubkey` (`Bytes48`).

- `POST /v1/key-validate` (endpoint de verificación, `modelo-de-errores.md` §2)

  | Campo de entrada | Tipo | Obligatorio |
  |---|---|---|
  | `pubkey` | bytes | sí |

  Salida: `valid` (booleano).

## Reglas de negocio

1. **RN-1 (clave secreta):** `secret_key` es `I2OSP(SK, 32)`. Si `SK = 0` o `SK ≥ r` ⇒
   `INVALID_SECRET_KEY` (borrador de curvas §5.2 rechaza `≥ r`; el escalar cero lo
   rechaza esta spec, como decisión de protocolo de §5.6.3, porque el borrador de firmas
   exige `1 ≤ SK < r`). Esta regla vale para todo campo `secret_key` del servicio.
2. **RN-2 (`SkToPk`):** `pubkey = point_to_pubkey(SK · BP)`, la codificación comprimida
   de G1 (borrador de firmas §2.4, variante de clave pública mínima).
3. **RN-3 (`KeyValidate`):** `valid` es `true` si y sólo si `pubkey` se decodifica con
   HU-12-02 RN-2 sin error y el punto no es la identidad (borrador de firmas §2.5).
4. **RN-4 (identidad):** una clave pública igual a la identidad es inválida (§5.1 del
   borrador de firmas: su clave secreta sería 0).
5. **RN-5 (verificación):** `key-validate` responde con error sólo por los pasos 1 a 3.3
   de la precedencia; longitudes distintas de 48 y cualquier falla de decodificación dan
   `valid: false`.

### Valores de referencia

- Borrador de curvas, Apéndice D.3: `r − 1` =
  `0x73eda753299d7d483339d80809a1d80553bda402fffe5bfeffffffff00000000` y
  `r` = `0x73eda753299d7d483339d80809a1d80553bda402fffe5bfeffffffff00000001`.
- EIP-2335, «Test Cases»: el secreto
  `0x000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` tiene la clave
  pública
  `0x9612d7a727c9d0a22e185a1c768478dfe919cada9266988cb32359c11f2b7b27f4ae4040902382ae2910c15e2b420d07`.

## Criterios de aceptación

### Escenario 1: Clave secreta 1 [AT-14-01-01]
- Dado `secret_key` = `I2OSP(1, 32)`
- Cuando se envía `POST /v1/sk-to-pk`
- Entonces `pubkey` es `BP` comprimido (HU-12-02, valores de referencia)

### Escenario 2: Par de EIP-2335 [AT-14-01-02]
- Dado `secret_key` = el secreto de EIP-2335 de los valores de referencia
- Cuando se envía `POST /v1/sk-to-pk`
- Entonces `pubkey` es la clave pública de los valores de referencia

### Escenario 3: Clave secreta `r − 1` [AT-14-01-03]
- Dado `secret_key` = `r − 1`
- Cuando se envía `POST /v1/sk-to-pk`
- Entonces `pubkey` es `BP` comprimido con el bit S invertido (primer byte `0xb7`), es
  decir, `−BP`

### Escenario 4: Clave secreta cero [AT-14-01-04]
- Dado `secret_key` = 32 bytes en cero
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY` y `details.field`
  `secret_key`

### Escenario 5: Clave secreta igual a `r` [AT-14-01-05a]
- Dado `secret_key` = `r`
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY`

### Escenario 5b: Clave secreta mayor que `r` [AT-14-01-05b]
- Dado `secret_key` = 32 bytes `0xff`
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY`

### Escenario 6: Clave secreta de longitud incorrecta [AT-14-01-06]
- Dado `secret_key` de 31 o de 33 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH`, `details.expected` 32

### Escenario 7: Clave pública válida [AT-14-01-07]
- Dado `pubkey` = `BP` comprimido, o cualquier `pubkey` devuelta por `sk-to-pk`
- Cuando se envía `POST /v1/key-validate`
- Entonces `valid` es `true`

### Escenario 8: Identidad [AT-14-01-08]
- Dado `pubkey` = el byte `0xc0` seguido de 47 bytes en cero
- Cuando se envía `POST /v1/key-validate`
- Entonces la respuesta es 200 con `valid: false`

### Escenario 9: Fuera del subgrupo [AT-14-01-09a]
- Dado `pubkey` de un punto de E fuera de G1 (HU-12-02, escenarios 10 y 10b)
- Entonces la respuesta es 200 con `valid: false`

### Escenario 9b: Fuera de la curva [AT-14-01-09b]
- Dado `pubkey` con una `x` que no da un punto de E (HU-12-02, escenario 9)
- Entonces la respuesta es 200 con `valid: false`

### Escenario 9c: Mal codificada [AT-14-01-09c]
- Dado `pubkey` con alguna de las codificaciones inválidas de HU-12-02, escenarios 5 a 8b
- Entonces la respuesta es 200 con `valid: false`

### Escenario 9d: Longitud incorrecta [AT-14-01-09d]
- Dado `pubkey` de 47, de 49 o de 96 bytes
- Entonces la respuesta es 200 con `valid: false`

### Escenario 10: Hexadecimal mal formado [AT-14-01-10]
- Dado `pubkey` = `"0x123"`
- Cuando se envía `POST /v1/key-validate`
- Entonces la respuesta es 422 con `code` `INVALID_HEX`

## Definición de Done

- [ ] AT-14-01-01 a AT-14-01-10 pasan
- [ ] RN-1 a RN-5 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-3 sin violaciones
