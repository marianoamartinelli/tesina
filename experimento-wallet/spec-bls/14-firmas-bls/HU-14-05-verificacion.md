# HU-14-05 — Verificación de una firma

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-01, HU-14-02, HU-14-04, HU-13-02
- **Estándares aplicables:** borrador de firmas 04: §2.7 (`CoreVerify`), §3.3 (`Verify`
  del esquema con prueba de posesión), §5.1, §5.2; `beacon-chain.md`, «BLS signatures».

## Historia

Como **cliente del servicio**, quiero **saber si una firma es válida para un mensaje y
una clave pública**, para **aceptar sólo mensajes firmados por el validador que dicen
venir de él**.

## Contexto y alcance

`POST /v1/verify`, endpoint de verificación (`modelo-de-errores.md` §2).

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `pubkey` | bytes | sí |
| `message` | bytes, cualquier longitud | sí |
| `signature` | bytes | sí |

| Campo de salida | Tipo |
|---|---|
| `valid` | booleano |

## Reglas de negocio

1. **RN-1 (operación):** `valid` es el resultado de `CoreVerify(pubkey, message,
   signature)` de §2.7, con `hash_to_point` = HU-13-02 con el DST por defecto y el
   emparejamiento de HU-14-04. En el esquema con prueba de posesión, `Verify` es
   `CoreVerify` (§3.3).
2. **RN-2 (firma):** si `signature` no tiene 96 bytes o no se decodifica con HU-12-03 RN-3
   (que incluye la pertenencia al subgrupo, obligatoria según §5.2), `valid: false`.
3. **RN-3 (clave pública):** si `pubkey` no pasa `KeyValidate` (HU-14-01 RN-3), incluida
   la identidad, `valid: false`.
4. **RN-4 (ecuación):** con firma y clave válidas, `valid` es `true` si y sólo si
   `e(pubkey, hash_to_point(message)) = e(BP, signature)`.
5. **RN-5 (errores):** sólo los pasos 1 a 3.3 de la precedencia producen error, y se
   aplican a los tres campos antes de mirar longitudes o puntos
   (`modelo-de-errores.md` §4).

## Criterios de aceptación

### Escenario 1: Firma válida [AT-14-05-01]
- Dado `sk` válida, `m` de 32 bytes, `pubkey` = `sk-to-pk(sk)` y `signature` =
  `sign(sk, m)`
- Cuando se envía `POST /v1/verify`
- Entonces la respuesta es 200 con `valid: true`

### Escenario 2: Clave secreta 1 [AT-14-05-02]
- Dado `pubkey` = `BP` comprimido, un mensaje `m` y `signature` = `compressed` de
  `hash-to-g2(m)` con el DST por defecto
- Entonces `valid` es `true`

### Escenario 3: Firma de otro mensaje [AT-14-05-03]
- Dado `pubkey` y la firma, con la misma clave, de un mensaje distinto de `message`
- Entonces `valid` es `false`

### Escenario 4: Firma de otra clave [AT-14-05-04]
- Dado `message` y la firma de ese mensaje hecha con una clave distinta de la de `pubkey`
- Entonces `valid` es `false`

### Escenario 5: Mensaje alterado en un bit [AT-14-05-05]
- Dado un trío válido del escenario 1 con un bit de `message` invertido
- Entonces `valid` es `false`

### Escenario 6: Clave y firma en la identidad [AT-14-05-06]
- Dado `pubkey` = la identidad de G1, `signature` = la identidad de G2 y cualquier
  `message`
- Entonces `valid` es `false`

### Escenario 7: Firma en la identidad con clave válida [AT-14-05-07]
- Dado `pubkey` válida y `signature` = la identidad de G2
- Entonces `valid` es `false`

### Escenario 8: Firma fuera de la curva [AT-14-05-08a]
- Dado un trío válido con `signature` reemplazada por 96 bytes con bit C en 1 y una `x`
  que no da un punto de E'
- Entonces `valid` es `false`

### Escenario 8b: Firma fuera del subgrupo [AT-14-05-08b]
- Dado un trío válido con `signature` reemplazada por un punto de E' fuera de G2
- Entonces `valid` es `false`

### Escenario 8c: Firma mal codificada [AT-14-05-08c]
- Dado un trío válido con `signature` con el bit C en 0, o con los tres bits en 1
- Entonces `valid` es `false`

### Escenario 8d: Firma de longitud incorrecta [AT-14-05-08d]
- Dado un trío válido con `signature` de 95 o de 8 bytes
- Entonces `valid` es `false`

### Escenario 9: Clave pública inválida [AT-14-05-09]
- Dado un trío válido con `pubkey` reemplazada por una clave de HU-14-01, escenarios 9a
  a 9d
- Entonces `valid` es `false`

### Escenario 10: Mensaje vacío [AT-14-05-10]
- Dado `sk` válida, `message` = `"0x"` y `signature` = `sign(sk, "0x")`
- Entonces `valid` es `true`

### Escenario 11: Solicitud no interpretable [AT-14-05-11]
- Dado una solicitud sin `signature`, o con `message` = `"0xz1"`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` o `INVALID_HEX`
  respectivamente, no `valid: false`

### Escenario 12: Solicitud no interpretable antes que valor inválido [AT-14-05-12]
- Dado `pubkey` de 47 bytes, `message` = `"0xzz"` y una `signature` válida
- Cuando se envía `POST /v1/verify`
- Entonces la respuesta es 422 con `code` `INVALID_HEX` y `details.field` `message`, no
  `200 {"valid": false}`

## Definición de Done

- [ ] AT-14-05-01 a AT-14-05-12 pasan
- [ ] RN-1 a RN-5 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-4 sin violaciones
