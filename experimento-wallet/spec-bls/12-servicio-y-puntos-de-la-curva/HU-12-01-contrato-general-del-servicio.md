# HU-12-01 — Contrato general del servicio

- **Épica:** 12 — Servicio y puntos de la curva
- **Actor / rol:** Cliente del servicio (la custodia de staking del exchange)
- **Prioridad:** Alta
- **Dependencias:** ninguna
- **Estándares aplicables:** ninguno; fija el comportamiento HTTP común a todos los
  endpoints (`00-fundaciones/codificacion.md`, `00-fundaciones/modelo-de-errores.md`).

## Historia

Como **cliente del servicio**, quiero **que todos los endpoints hablen el mismo JSON y
rechacen las solicitudes mal formadas de la misma manera**, para **poder integrar el
servicio sin casos especiales por endpoint**.

## Contexto y alcance

Cubre lo que no depende de ninguna operación criptográfica: el endpoint de salud, rutas y
métodos inexistentes, cuerpos que no son JSON, campos faltantes o de tipo equivocado,
hexadecimal mal formado y la forma de la respuesta de error. Los escenarios usan
endpoints de otras HU sólo como ejemplo de entrada; lo que verifican vale para todos.

## Reglas de negocio

1. **RN-1 (salud):** `GET /health` responde 200 con el cuerpo `{"status": "ok"}`.
2. **RN-2 (rutas y métodos):** las rutas son las del contrato (`contrato.yaml`). Todas
   las operaciones son `POST`, salvo `GET /health`. Una ruta inexistente responde
   `NOT_FOUND` con `details.path`; una ruta existente con otro método responde
   `METHOD_NOT_ALLOWED` con `details.method` y `details.allowed` (también `HEAD`, que el
   servicio no admite en ninguna ruta). La query string se ignora al rutear.
3. **RN-3 (cuerpo):** el cuerpo de un `POST` es un objeto JSON (RFC 8259) en UTF-8; si
   no lo es, la respuesta es `MALFORMED_JSON`. `NaN`, `Infinity` y `-Infinity` no son
   JSON.
4. **RN-4 (campos):** un campo obligatorio ausente, o con un tipo JSON distinto del del
   contrato, da `VALIDATION_ERROR` con `details.field`. Un campo opcional enviado como
   `null` también da `VALIDATION_ERROR`, salvo que la HU lo declare ignorado. Los campos
   no definidos se ignoran.
5. **RN-5 (hexadecimal):** los bytes siguen `codificacion.md` §2: se aceptan dígitos en
   mayúsculas o minúsculas tras el prefijo `0x` exacto, y se emiten en minúsculas.
6. **RN-6 (precedencia):** el orden de validación es el de `modelo-de-errores.md` §4.
7. **RN-7 (forma del error):** toda respuesta de error tiene `error.code`,
   `error.message` (string) y `error.details` (objeto), con
   `Content-Type: application/json`.

## Criterios de aceptación

### Escenario 1: Salud [AT-12-01-01]
- Dado el servicio levantado
- Cuando se envía `GET /health`
- Entonces la respuesta es 200 con el cuerpo `{"status": "ok"}`

### Escenario 2: Ruta inexistente [AT-12-01-02]
- Dado el servicio levantado
- Cuando se envía `POST /v1/no-existe` con el cuerpo `{}`
- Entonces la respuesta es 404 con `code` `NOT_FOUND` y `details.path` igual a
  `/v1/no-existe`

### Escenario 3: Método no admitido [AT-12-01-03a]
- Dado la ruta existente `/v1/sign`
- Cuando se envía `GET /v1/sign`
- Entonces la respuesta es 405 con `code` `METHOD_NOT_ALLOWED`, `details.method` igual a
  `GET` y `details.allowed` igual a `["POST"]`

### Escenario 3b: Método no admitido en salud [AT-12-01-03b]
- Cuando se envía `POST /health`
- Entonces la respuesta es 405 con `code` `METHOD_NOT_ALLOWED` y `details.allowed` igual
  a `["GET"]`

### Escenario 4: Cuerpo que no es JSON [AT-12-01-04a]
- Cuando se envía `POST /v1/g1/decode` con el cuerpo `{"point": `
- Entonces la respuesta es 400 con `code` `MALFORMED_JSON`

### Escenario 4b: JSON que no es un objeto [AT-12-01-04b]
- Cuando se envía `POST /v1/g1/decode` con el cuerpo `["0x00"]`
- Entonces la respuesta es 400 con `code` `MALFORMED_JSON`

### Escenario 4c: Cuerpo que no es UTF-8 [AT-12-01-04c]
- Cuando se envía `POST /v1/g1/decode` con un cuerpo que contiene el byte `0xff`
- Entonces la respuesta es 400 con `code` `MALFORMED_JSON`

### Escenario 5: Campo obligatorio ausente [AT-12-01-05]
- Cuando se envía `POST /v1/g1/decode` con el cuerpo `{}`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` igual a
  `point`

### Escenario 6: Tipo JSON equivocado [AT-12-01-06]
- Cuando se envía `POST /v1/g1/decode` con `{"point": 12}`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` igual a
  `point`

### Escenario 7: Hexadecimal sin prefijo [AT-12-01-07a]
- Cuando se envía `POST /v1/g1/decode` con un `point` de 96 dígitos hexadecimales sin
  `0x`
- Entonces la respuesta es 422 con `code` `INVALID_HEX` y `details.field` igual a `point`

### Escenario 7b: Cantidad impar de dígitos [AT-12-01-07b]
- Cuando se envía `POST /v1/g1/decode` con `{"point": "0xabc"}`
- Entonces la respuesta es 422 con `code` `INVALID_HEX`

### Escenario 7c: Carácter no hexadecimal [AT-12-01-07c]
- Cuando se envía `POST /v1/g1/decode` con un `point` que tiene una `g` entre sus dígitos
- Entonces la respuesta es 422 con `code` `INVALID_HEX`

### Escenario 7d: Prefijo en mayúscula [AT-12-01-07d]
- Cuando se envía `POST /v1/g1/decode` con un `point` que empieza con `0X`
- Entonces la respuesta es 422 con `code` `INVALID_HEX`

### Escenario 8: Mayúsculas en la entrada, minúsculas en la salida [AT-12-01-08]
- Dado los 48 bytes del generador de G1 en forma comprimida (HU-12-02, escenario 1),
  escritos con dígitos en mayúsculas tras `0x`
- Cuando se envía `POST /v1/g1/decode`
- Entonces la respuesta es 200, igual a la de escribirlos en minúsculas
- Y toda cadena hexadecimal de la respuesta está en minúsculas

### Escenario 9: Campos desconocidos [AT-12-01-09]
- Cuando se envía `POST /v1/g1/decode` con el `point` del escenario 8 y además
  `"extra": 1`
- Entonces la respuesta es la misma que sin `extra`

### Escenario 10: Forma del error [AT-12-01-10]
- Dado cualquiera de los escenarios de error de esta HU
- Entonces el cuerpo es un objeto con la clave `error`, que tiene `code` (string),
  `message` (string) y `details` (objeto)
- Y el encabezado `Content-Type` es `application/json`

### Escenario 11: Precedencia por orden de campos [AT-12-01-11]
- Dado `POST /v1/sign` con `secret_key` de 31 bytes y `message` igual a `"zz"`
- Cuando el servicio valida la solicitud
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field` igual a
  `secret_key` (primer campo de la tabla de HU-14-02), no `INVALID_HEX` sobre `message`

### Escenario 12: Opcional en `null` [AT-12-01-12]
- Cuando se envía `POST /v1/hash-to-g2` con `{"message": "0x", "dst": null}`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `dst`

### Escenario 13: `NaN` en el cuerpo [AT-12-01-13]
- Cuando se envía `POST /v1/expand-message-xmd` con el cuerpo
  `{"message": "0x", "dst": "0x41", "len_in_bytes": NaN}`
- Entonces la respuesta es 400 con `code` `MALFORMED_JSON`

### Escenario 14: `HEAD` [AT-12-01-14]
- Cuando se envía `HEAD /health`
- Entonces el status es 405 (una respuesta a `HEAD` no lleva cuerpo, así que el `code`
  no se evalúa)

### Escenario 15: Query string [AT-12-01-15]
- Cuando se envía `GET /health?x=1`
- Entonces la respuesta es la de `GET /health`

## Definición de Done

- [ ] AT-12-01-01 a AT-12-01-15 pasan
- [ ] RN-1 a RN-7 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-7 (errores uniformes, ningún 500) sin violaciones
