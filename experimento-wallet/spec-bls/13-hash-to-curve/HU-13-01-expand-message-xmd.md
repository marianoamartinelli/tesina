# HU-13-01 — `expand_message_xmd` con SHA-256

- **Épica:** 13 — Hash to curve
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-01
- **Estándares aplicables:** RFC 9380: §3.1 (DST), §5.3.1 (`expand_message_xmd`),
  §5.3.3 (DST de más de 255 bytes), Apéndices K.1 y K.2 (vectores).

## Historia

Como **cliente del servicio**, quiero **expandir un mensaje a una cadena de bytes de
longitud pedida con `expand_message_xmd`**, para **verificar por separado el primer paso
del mapeo de mensajes a G2**.

## Contexto y alcance

`POST /v1/expand-message-xmd`. Es la función que usa `hash_to_field` en HU-13-02.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `message` | bytes, cualquier longitud | sí |
| `dst` | bytes | sí |
| `len_in_bytes` | entero | sí |

| Campo de salida | Tipo |
|---|---|
| `uniform_bytes` | bytes, de longitud `len_in_bytes` |

## Reglas de negocio

1. **RN-1 (función):** `expand_message_xmd(message, DST, len_in_bytes)` de RFC 9380
   §5.3.1 con `H` = SHA-256 (`b_in_bytes = 32`, `s_in_bytes = 64`).
2. **RN-2 (longitud):** `len_in_bytes` es un entero con `1 ≤ len_in_bytes ≤ 8160`
   (`8160 = 255 · 32`, el máximo que §5.3.1 admite con SHA-256). Fuera de ese rango ⇒
   `VALIDATION_ERROR` con `details.field` `len_in_bytes`. El 0 queda excluido por
   convención del servicio.
3. **RN-3 (DST):** un DST vacío ⇒ `INVALID_DST` (§3.1: los tags tienen longitud no
   nula). Un DST de 1 a 255 bytes se usa tal cual. Un DST de más de 255 bytes se reemplaza
   por `SHA-256("H2C-OVERSIZE-DST-" || DST)` antes de aplicar RN-1 (§5.3.3).
4. **RN-4 (mensaje):** `message` puede tener cualquier longitud, incluida 0.

### Valor de referencia

RFC 9380, Apéndice K.1: con `DST` = los bytes ASCII de
`QUUX-V01-CS02-with-expander-SHA256-128`, `msg` vacío y `len_in_bytes = 0x20`, el
resultado es
`0x68a985b87eb6b46952128911f2a4412bbc302a9d759667f87f7a21d803f07235`.

## Criterios de aceptación

### Escenario 1: Vector de referencia [AT-13-01-01]
- Dado `message` = `"0x"`, `dst` = los bytes ASCII de
  `QUUX-V01-CS02-with-expander-SHA256-128` y `len_in_bytes` = 32
- Cuando se envía `POST /v1/expand-message-xmd`
- Entonces `uniform_bytes` es el valor de referencia

### Escenario 2: Vectores de K.1 [AT-13-01-02]
- Dado, para cada uno de los diez casos de RFC 9380 Apéndice K.1 (cinco mensajes ASCII,
  cada uno con `len_in_bytes` 32 y 128), ese `msg`, ese DST y esa longitud
- Cuando se envía `POST /v1/expand-message-xmd`
- Entonces `uniform_bytes` coincide con el `uniform_bytes` del caso

### Escenario 3: DST de más de 255 bytes, vectores de K.2 [AT-13-01-03]
- Dado, para cada caso de RFC 9380 Apéndice K.2 con `len_in_bytes` 32 o 128, su DST
  largo, su `msg` y su longitud
- Cuando se envía `POST /v1/expand-message-xmd`
- Entonces `uniform_bytes` coincide con el del caso

### Escenario 4: Equivalencia del DST largo [AT-13-01-04]
- Dado un DST `D` de 256 bytes y un mensaje `m`
- Cuando se piden 32 bytes con `dst` = `D` y, aparte, con `dst` =
  `SHA-256("H2C-OVERSIZE-DST-" || D)`
- Entonces las dos respuestas son iguales

### Escenario 5: DST de 255 bytes se usa tal cual [AT-13-01-05]
- Dado un DST `D` de 255 bytes y un mensaje `m`
- Cuando se piden 32 bytes con `dst` = `D` y, aparte, con `dst` =
  `SHA-256("H2C-OVERSIZE-DST-" || D)`
- Entonces las dos respuestas son distintas

### Escenario 6: Longitud máxima [AT-13-01-06]
- Dado `len_in_bytes` = 8160
- Cuando se envía `POST /v1/expand-message-xmd`
- Entonces la respuesta es 200 y `uniform_bytes` tiene 8160 bytes

### Escenario 7: Longitud mayor que la máxima [AT-13-01-07a]
- Dado `len_in_bytes` = 8161
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `len_in_bytes`

### Escenario 7b: Longitud cero [AT-13-01-07b]
- Dado `len_in_bytes` = 0
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `len_in_bytes`

### Escenario 7c: Longitud que no es un entero JSON [AT-13-01-07c]
- Dado `len_in_bytes` = `"32"`, o `32.5`, o `true`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `len_in_bytes`

### Escenario 8: DST vacío [AT-13-01-08]
- Dado `dst` = `"0x"`
- Entonces la respuesta es 422 con `code` `INVALID_DST` y `details.field` `dst`

### Escenario 9: Longitud de la salida [AT-13-01-09]
- Dado `len_in_bytes` igual a 1, 33 y 255, en tres solicitudes
- Entonces `uniform_bytes` tiene exactamente 1, 33 y 255 bytes respectivamente

## Definición de Done

- [ ] AT-13-01-01 a AT-13-01-09 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1 sin violaciones
