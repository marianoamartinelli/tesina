# HU-14-02 — Firma

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-01, HU-13-02, HU-12-04
- **Estándares aplicables:** borrador de firmas 04: §2.6 (`CoreSign`), §3.3 (`Sign` del
  esquema con prueba de posesión), §4.2.3 (ciphersuite), §5.4; `beacon-chain.md`, «BLS
  signatures».

## Historia

Como **cliente del servicio**, quiero **firmar un mensaje con una clave secreta de
validador**, para **producir firmas que cualquier cliente de consenso de Ethereum
acepte**.

## Contexto y alcance

`POST /v1/sign`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `secret_key` | `Bytes32` | sí |
| `message` | bytes, cualquier longitud | sí |

| Campo de salida | Tipo |
|---|---|
| `signature` | `Bytes96` |

## Reglas de negocio

1. **RN-1 (operación):** `signature = point_to_signature(SK · hash_to_point(message))`
   (`CoreSign`, §2.6), con `hash_to_point` = HU-13-02 con el DST por defecto
   `BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_`, y la codificación comprimida de G2
   (HU-12-04).
2. **RN-2 (clave secreta):** HU-14-01 RN-1.
3. **RN-3 (mensaje):** cualquier secuencia de bytes, incluida la vacía. El mensaje se
   firma tal cual: el servicio no le agrega prefijos ni lo hashea antes.
4. **RN-4 (determinismo):** la firma es función de `(secret_key, message)` (§5.4 del
   borrador de firmas).

## Criterios de aceptación

### Escenario 1: Firma conforme al estándar [AT-14-02-01]
- Dado una clave secreta válida `sk` y un mensaje `m` de 32 bytes
- Cuando se envía `POST /v1/sign`
- Entonces `signature` es la codificación comprimida de `sk · hash_to_point(m)` con el DST
  de la ciphersuite, byte a byte

### Escenario 2: Clave secreta 1 [AT-14-02-02]
- Dado `secret_key` = `I2OSP(1, 32)` y un mensaje `m`
- Cuando se envía `POST /v1/sign`
- Entonces `signature` es igual a `compressed` de `POST /v1/hash-to-g2` con `message` =
  `m` y el DST por defecto

### Escenario 3: Determinismo [AT-14-02-03]
- Dado la misma solicitud enviada dos veces
- Entonces las dos `signature` son iguales

### Escenario 4: La firma está en G2 [AT-14-02-04]
- Dado cualquier `signature` devuelta por `POST /v1/sign`
- Cuando se envía a `POST /v1/g2/decode`
- Entonces la respuesta es 200 con `infinity: false`

### Escenario 5: Clave secreta cero [AT-14-02-05]
- Dado `secret_key` = 32 bytes en cero y cualquier mensaje
- Cuando se envía `POST /v1/sign`
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY`

### Escenario 6: Clave secreta no menor que `r` [AT-14-02-06]
- Dado `secret_key` = `r` (HU-14-01, valores de referencia)
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY`

### Escenario 7: Mensaje vacío [AT-14-02-07]
- Dado una clave secreta válida y `message` = `"0x"`
- Entonces la respuesta es 200 con una `signature` de 96 bytes

### Escenario 8: Linealidad en la clave [AT-14-02-08]
- Dado dos claves secretas válidas `a` y `b` con `a + b < r`, y un mensaje `m`
- Cuando se firma `m` con `a`, con `b` y con `a + b`
- Entonces `POST /v1/aggregate` sobre las firmas de `a` y de `b` devuelve la firma de
  `a + b`

## Definición de Done

- [ ] AT-14-02-01 a AT-14-02-08 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1, INV-B-3 e INV-B-4 sin violaciones
