# HU-13-02 — `hash_to_curve` a G2

- **Épica:** 13 — Hash to curve
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-13-01, HU-12-03, HU-12-04
- **Estándares aplicables:** RFC 9380: §3 (`hash_to_curve`), §4.1 (`sgn0`), §5.2
  (`hash_to_field`), §6.6.3 (SSWU para AB = 0), §7 (limpieza del cofactor), §8.8.2
  (suite `BLS12381G2_XMD:SHA-256_SSWU_RO_`), Apéndice E.3 (isogenia), Apéndice J.10.1
  (vectores); borrador de firmas 04, §4.2.3 (DST de la firma).

## Historia

Como **cliente del servicio**, quiero **mapear un mensaje a un punto de G2 con la suite
de hash to curve que usa Ethereum**, y ver sus valores intermedios, para **firmar y
verificar sobre el mismo punto que cualquier otra implementación**.

## Contexto y alcance

`POST /v1/hash-to-g2`. Con el DST por defecto es el `hash_to_point` del esquema de firmas
(HU-14-02). La respuesta incluye `u[0]`, `u[1]`, `Q0` y `Q1` de RFC 9380 §3.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `message` | bytes, cualquier longitud | sí |
| `dst` | bytes | no; por defecto, los 43 bytes ASCII de `BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_` |

| Campo de salida | Tipo |
|---|---|
| `u` | lista de 2 `Fp2`: `u[0]`, `u[1]` |
| `q0`, `q1`, `point` | objeto `{infinity, x, y}` como la salida de HU-12-03 |
| `compressed` | `Bytes96`, la codificación de `point` (HU-12-04) |

## Reglas de negocio

1. **RN-1 (nombres de las curvas):** en RFC 9380 §8.8.2, «E» es la curva
   `y² = x³ + 4·(1 + I)`, que en esta spec se llama E' (glosario), y «E'» es la curva
   isógena `y'² = x'³ + A'·x' + B'` donde corre SSWU. Para no confundirlas, esta spec
   llama E_iso a la segunda.
2. **RN-2 (suite):** `BLS12381G2_XMD:SHA-256_SSWU_RO_` de RFC 9380 §8.8.2:
   `hash_to_curve(msg) = clear_cofactor(map_to_curve(u[0]) + map_to_curve(u[1]))` con
   `u = hash_to_field(msg, 2)`; `hash_to_field` con `m = 2`, `L = 64` y
   `expand_message_xmd` de HU-13-01; `map_to_curve` = SSWU para AB = 0 sobre E_iso con
   `Z`, `A'`, `B'` y la isogenia de grado 3 del Apéndice E.3 (RFC 9380 §6.6.3);
   `clear_cofactor(P) = h_eff · P` (§7). Las constantes están en el bloque
   `hash_to_curve_g2` de `datos/constantes-bls.json`.
3. **RN-3 (signo de SSWU):** el signo que usa SSWU es `sgn0` de RFC 9380 §4.1, distinto
   del bit S de la serialización (HU-12-03 RN-4).
4. **RN-4 (DST):** mismas reglas que HU-13-01 RN-3: vacío ⇒ `INVALID_DST`; más de 255
   bytes ⇒ se reemplaza según RFC 9380 §5.3.3.
5. **RN-5 (salida):** `q0 = map_to_curve(u[0])` y `q1 = map_to_curve(u[1])` son puntos
   de E' (después de la isogenia, antes de limpiar el cofactor); `point` es el resultado
   de `hash_to_curve` y pertenece a G2; `compressed` es su codificación comprimida.
6. **RN-6 (correspondencia con los vectores):** RFC 9380 escribe los elementos de GF(p²)
   como `x0 + I * x1`; en la API son `{"c0": x0, "c1": x1}`.

## Criterios de aceptación

### Escenario 1: Vectores de J.10.1, punto final [AT-13-02-01a]
- Dado `message` vacío y `dst` = los bytes ASCII de
  `QUUX-V01-CS02-with-BLS12381G2_XMD:SHA-256_SSWU_RO_`
- Cuando se envía `POST /v1/hash-to-g2`
- Entonces `point.x` y `point.y` coinciden con `P.x` y `P.y` del caso `msg =` (vacío) de
  RFC 9380 Apéndice J.10.1

### Escenario 1b: Mensaje `abc` [AT-13-02-01b]
- Igual al escenario 1 con `message` = los bytes ASCII de `abc`, contra el caso
  `msg = abc`

### Escenario 1c: Mensaje `abcdef0123456789` [AT-13-02-01c]
- Igual al escenario 1 con `message` = los bytes ASCII de `abcdef0123456789`

### Escenario 1d: Mensaje `q128_…` [AT-13-02-01d]
- Igual al escenario 1 con `message` = los bytes ASCII del caso `q128_qqq…` (el prefijo
  `q128_` seguido de 128 caracteres `q`)

### Escenario 1e: Mensaje `a512_…` [AT-13-02-01e]
- Igual al escenario 1 con `message` = los bytes ASCII del caso `a512_aaa…` (el prefijo
  `a512_` seguido de 512 caracteres `a`)

### Escenario 2: Elementos de cuerpo intermedios [AT-13-02-02]
- Dado cada uno de los cinco casos de J.10.1, con el DST del escenario 1
- Cuando se envía `POST /v1/hash-to-g2`
- Entonces `u[0]` y `u[1]` coinciden con los del caso

### Escenario 3: Puntos intermedios [AT-13-02-03]
- Dado cada uno de los cinco casos de J.10.1, con el DST del escenario 1
- Entonces `q0` y `q1` coinciden con `Q0` y `Q1` del caso

### Escenario 4: Codificación del resultado [AT-13-02-04]
- Dado cualquier `message` y `dst` válidos
- Cuando se envía `POST /v1/hash-to-g2`
- Entonces `compressed` es la respuesta de `POST /v1/g2/encode` con las coordenadas de
  `point`
- Y `POST /v1/g2/decode` sobre `compressed` responde 200 con `infinity: false`

### Escenario 5: DST por defecto [AT-13-02-05]
- Dado un `message` `m`
- Cuando se envía `POST /v1/hash-to-g2` sin `dst` y, aparte, con `dst` = los bytes ASCII
  de `BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_`
- Entonces las dos respuestas son iguales

### Escenario 6: Separación de dominio [AT-13-02-06]
- Dado un mismo `message`
- Cuando se envía con el DST por defecto y con el DST del escenario 1
- Entonces los dos `point` son distintos

### Escenario 7: DST vacío [AT-13-02-07]
- Dado `dst` = `"0x"`
- Entonces la respuesta es 422 con `code` `INVALID_DST` y `details.field` `dst`

### Escenario 8: DST de más de 255 bytes [AT-13-02-08]
- Dado un DST `D` de 300 bytes y un mensaje `m`
- Cuando se envía con `dst` = `D` y, aparte, con `dst` =
  `SHA-256("H2C-OVERSIZE-DST-" || D)`
- Entonces las dos respuestas son iguales

## Definición de Done

- [ ] AT-13-02-01a a AT-13-02-08 pasan
- [ ] RN-1 a RN-6 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1, INV-B-2 e INV-B-3 sin violaciones
