# HU-12-03 — Decodificación de puntos de G2

- **Épica:** 12 — Servicio y puntos de la curva
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-01, HU-12-02
- **Estándares aplicables:** borrador de curvas, revisión 16: §4.2.1, §5.1 (`OS2FE`,
  `sign_GF_p^2`), §5.4, §5.4.1, Apéndice D.1; `altair/bls.md` (`G2_POINT_AT_INFINITY`).

## Historia

Como **cliente del servicio**, quiero **convertir 96 bytes en un punto de G2 sólo si son
la codificación comprimida válida de un elemento del grupo**, para **no aceptar nunca una
firma mal formada, fuera de la curva o fuera del subgrupo**.

## Contexto y alcance

`POST /v1/g2/decode`. Es la deserialización que usa todo campo de tipo punto de G2 del
servicio (firmas). La identidad se acepta.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `point` | `Bytes96` | sí |

| Campo de salida | Tipo |
|---|---|
| `infinity` | booleano |
| `x` | `Fp2`, o `null` si `infinity` |
| `y` | `Fp2`, o `null` si `infinity` |

## Reglas de negocio

1. **RN-1 (sólo forma comprimida):** exactamente 96 bytes, con `C_bit = 1`.
2. **RN-2 (orden de las coordenadas en los bytes):** con los tres bits de metadatos en
   cero, los primeros 48 bytes son `x.c1` y los últimos 48 son `x.c0`, ambos big-endian:
   los coeficientes van en orden de índice decreciente (`OS2FE` de §5.1).
3. **RN-3 (procedimiento y orden de los rechazos):** el de HU-12-02 RN-2, con estas
   diferencias:
   1. longitud distinta de 96 ⇒ `INVALID_LENGTH`;
   2. a 4. igual que en G1 (bits de metadatos, `C_bit`, identidad), sobre los 96 bytes;
   5. `x.c1 ≥ p` o `x.c0 ≥ p` ⇒ `POINT_COORDINATE_OUT_OF_RANGE`;
   6. si `x³ + 4·(u + 1)` no es un cuadrado en GF(p²) ⇒ `POINT_NOT_ON_CURVE`;
   7. `y` es la raíz cuadrada con `sign_GF_p^2(y) = S_bit`;
   8. si `r·(x, y)` no es la identidad ⇒ `POINT_NOT_IN_SUBGROUP`.
4. **RN-4 (signo en GF(p²)):** `sign_GF_p^2(y) = sign_GF_p(y.c1)` si `y.c1 ≠ 0`, y
   `sign_GF_p(y.c0)` si `y.c1 = 0` (§5.1).
5. **RN-5 (identidad):** el byte `0xc0` seguido de 95 bytes en cero (`G2_POINT_AT_INFINITY`)
   se decodifica como `infinity: true`, `x: null`, `y: null`.
6. **RN-6 (alcance de la regla):** todo campo de tipo punto de G2 del servicio aplica
   RN-3.

### Valores de referencia

Del borrador de curvas, revisión 16 (`BP'` en §4.2.1 y su codificación en el Apéndice
D.1):

- `BP'` comprimido:
  `0x93e02b6052719f607dacd3a088274f65596bd0d09920b61ab5da61bbdc7f5049334cf11213945d57e5ac7d055d042b7e024aa2b2f08f0a91260805272dc51051c6e47ad4fa403b02b4510b647ae3d1770bac0326a805bbefd48056c8c121bdb8`
- `BP'.x.c0` (`x'_0`):
  `0x024aa2b2f08f0a91260805272dc51051c6e47ad4fa403b02b4510b647ae3d1770bac0326a805bbefd48056c8c121bdb8`
- `BP'.x.c1` (`x'_1`):
  `0x13e02b6052719f607dacd3a088274f65596bd0d09920b61ab5da61bbdc7f5049334cf11213945d57e5ac7d055d042b7e`
- `BP'.y.c0` (`y'_0`):
  `0x0ce5d527727d6e118cc9cdc6da2e351aadfd9baa8cbdd3a76d429a695160d12c923ac9cc3baca289e193548608b82801`
- `BP'.y.c1` (`y'_1`):
  `0x0606c4a02ea734cc32acd2b02bc28b99cb3e287e85a763af267492ab572e99ab3f370d275cec1da1aaa9075ff05f79be`

## Criterios de aceptación

### Escenario 1: Generador [AT-12-03-01]
- Dado `point` = `BP'` comprimido
- Cuando se envía `POST /v1/g2/decode`
- Entonces la respuesta es 200 con `infinity: false`, `x` = `{c0: x'_0, c1: x'_1}` e
  `y` = `{c0: y'_0, c1: y'_1}`

### Escenario 2: Identidad [AT-12-03-02]
- Dado `point` = el byte `0xc0` seguido de 95 bytes en cero
- Entonces la respuesta es 200 con `infinity: true`, `x: null` e `y: null`

### Escenario 3: Bit S elige la otra raíz [AT-12-03-03]
- Dado `point` = `BP'` comprimido con el bit S en 1 (primer byte `0xb3`)
- Entonces `x` es el de `BP'` e `y` = `{c0: p − y'_0, c1: p − y'_1}`

### Escenario 4: Longitud corta [AT-12-03-04a]
- Dado `point` de 95 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH`, `details.expected` 96 y
  `details.actual` 95

### Escenario 4b: Longitud larga [AT-12-03-04b]
- Dado `point` de 97 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.actual` 97

### Escenario 5: Bit C en cero [AT-12-03-05]
- Dado `point` = `BP'` comprimido con el bit C en 0 (primer byte `0x13`)
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 6: Combinación de bits prohibida [AT-12-03-06]
- Dado `point` = el byte `0xe0` seguido de 95 bytes en cero
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 7: Identidad con bytes no nulos [AT-12-03-07a]
- Dado `point` = el byte `0xc0` seguido de 95 bytes de los que al menos uno no es cero
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 7b: Identidad con bits bajos del primer byte [AT-12-03-07b]
- Dado `point` cuyo primer byte es `0xc0 OR v`, con `v` entre `0x01` y `0x1f`, seguido de
  95 bytes en cero
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 8: `x.c1` igual a `p` [AT-12-03-08a]
- Dado `point` = `I2OSP(p, 48)` con el bit C en 1, seguido de 48 bytes en cero
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE`

### Escenario 8b: `x.c1` mayor que `p` [AT-12-03-08b]
- Dado `point` = el byte `0x9f`, 47 bytes `0xff` y 48 bytes en cero
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE`

### Escenario 8c: `x.c0` igual a `p` [AT-12-03-08c]
- Dado `point` = el byte `0x80`, 47 bytes en cero y después `I2OSP(p, 48)`
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE`

### Escenario 8d: `x.c0` mayor que `p` [AT-12-03-08d]
- Dado `point` = el byte `0x80`, 47 bytes en cero y 48 bytes `0xff`
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE`

### Escenario 9: `x = 0` sin bit I [AT-12-03-09a]
- Dado `point` = el byte `0x80` seguido de 95 bytes en cero
- Cuando se envía `POST /v1/g2/decode`
- Entonces no se decodifica como identidad: la respuesta es 422 con `code`
  `POINT_NOT_ON_CURVE` (`4·(u + 1)` no es un cuadrado en GF(p²): su norma, 32, no es un
  cuadrado módulo `p`)

### Escenario 9b: Fuera de la curva [AT-12-03-09b]
- Dado `point` con C en 1, I y S en 0 y un `x` en rango con `x³ + 4·(u + 1)` no cuadrado
  en GF(p²)
- Entonces la respuesta es 422 con `code` `POINT_NOT_ON_CURVE`

### Escenario 10: En la curva, fuera del subgrupo [AT-12-03-10]
- Dado `point` con C en 1, I y S en 0 y `x = 2` (`x.c0 = 2`, `x.c1 = 0`: el punto está en
  E' y no en G2)
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP`
- Y lo mismo para cualquier punto de E' que no esté en G2

## Definición de Done

- [ ] AT-12-03-01 a AT-12-03-10 pasan
- [ ] RN-1 a RN-6 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-2 e INV-B-5 sin violaciones
