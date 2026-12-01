# HU-12-04 — Codificación comprimida de puntos de G1 y G2

- **Épica:** 12 — Servicio y puntos de la curva
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Media
- **Dependencias:** HU-12-02, HU-12-03
- **Estándares aplicables:** borrador de curvas, revisión 16: §5.1 (`sign_GF_p`,
  `sign_GF_p^2`), §5.3 (serialización), Apéndice D.1.

## Historia

Como **cliente del servicio**, quiero **obtener la codificación comprimida canónica de un
punto dado por sus coordenadas**, para **intercambiar puntos con cualquier implementación
de BLS12-381 en el formato de Ethereum**.

## Contexto y alcance

`POST /v1/g1/encode` y `POST /v1/g2/encode`. Reciben coordenadas afines y devuelven los
bytes comprimidos. Sólo codifican elementos de G1 y G2: validan rango, curva y subgrupo.

| Campo de entrada | Tipo (G1 / G2) | Obligatorio |
|---|---|---|
| `infinity` | booleano | sí |
| `x` | `Fp` / `Fp2` | si `infinity` es `false` |
| `y` | `Fp` / `Fp2` | si `infinity` es `false` |

| Campo de salida | Tipo (G1 / G2) |
|---|---|
| `point` | `Bytes48` / `Bytes96` |

## Reglas de negocio

1. **RN-1 (serialización):** §5.3 del borrador de curvas con `C_bit = 1`: el primer byte
   lleva `C = 1`, `I = 1` si es la identidad, y `S = sign_GF_p(y)` (G1) o
   `S = sign_GF_p^2(y)` (G2) si no lo es. En G2 los bytes de `x` van en el orden de
   HU-12-03 RN-2 (`x.c1` primero).
2. **RN-2 (identidad):** con `infinity: true` el resultado es el byte `0xc0` seguido de
   47 (G1) o 95 (G2) bytes en cero; `x` e `y` se ignoran, estén o no.
3. **RN-3 (validación, en este orden):** `infinity`; después `x` y luego `y`, cada uno con
   presencia, tipo, hexadecimal y longitud de 48 bytes por coeficiente (en G2, `c0` antes
   que `c1`); coeficiente `≥ p` ⇒ `POINT_COORDINATE_OUT_OF_RANGE`. Con los dos
   campos válidos, como reglas entre campos: `(x, y)` no cumple la ecuación de la curva ⇒
   `POINT_NOT_ON_CURVE`; no pertenece al subgrupo ⇒ `POINT_NOT_IN_SUBGROUP`. Estos dos
   errores llevan `details.field` `y`, en G1 y en G2.
4. **RN-4 (ida y vuelta):** para todo punto válido, decodificar lo codificado devuelve
   las mismas coordenadas, y codificar lo decodificado devuelve los mismos bytes (INV-B-5).

## Criterios de aceptación

### Escenario 1: Generador de G1 [AT-12-04-01]
- Dado `infinity: false`, `x` = `BP.x`, `y` = `BP.y` (HU-12-02, valores de referencia)
- Cuando se envía `POST /v1/g1/encode`
- Entonces `point` = `BP` comprimido

### Escenario 2: Generador de G2 [AT-12-04-02]
- Dado `infinity: false` y las coordenadas de `BP'` (HU-12-03, valores de referencia)
- Cuando se envía `POST /v1/g2/encode`
- Entonces `point` = `BP'` comprimido

### Escenario 3: Identidad de G1 [AT-12-04-03a]
- Dado `{"infinity": true}`
- Cuando se envía `POST /v1/g1/encode`
- Entonces `point` es el byte `0xc0` seguido de 47 bytes en cero

### Escenario 3b: Identidad de G2 [AT-12-04-03b]
- Dado `{"infinity": true}`
- Cuando se envía `POST /v1/g2/encode`
- Entonces `point` es el byte `0xc0` seguido de 95 bytes en cero

### Escenario 4: Bit S [AT-12-04-04]
- Dado `x` = `BP.x` e `y` = `p − BP.y`
- Cuando se envía `POST /v1/g1/encode`
- Entonces `point` es `BP` comprimido con el primer byte `0xb7`

### Escenario 5: Ida y vuelta en G1 [AT-12-04-05a]
- Dado un punto de G1 decodificado con HU-12-02 a partir de bytes válidos
- Cuando sus coordenadas se envían a `POST /v1/g1/encode`
- Entonces `point` es igual a los bytes originales

### Escenario 5b: Ida y vuelta en G2 [AT-12-04-05b]
- Dado un punto de G2 decodificado con HU-12-03 a partir de bytes válidos
- Cuando sus coordenadas se envían a `POST /v1/g2/encode`
- Entonces `point` es igual a los bytes originales

### Escenario 6: Coordenada fuera de rango en G1 [AT-12-04-06a]
- Dado `x` = `I2OSP(p, 48)` e `y` = `BP.y`
- Cuando se envía `POST /v1/g1/encode`
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE` y
  `details.field` igual a `x`

### Escenario 6b: Coeficiente fuera de rango en G2 [AT-12-04-06b]
- Dado las coordenadas de `BP'` con `x.c1` = `I2OSP(p, 48)`
- Cuando se envía `POST /v1/g2/encode`
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE` y
  `details.field` igual a `x.c1`

### Escenario 7: Fuera de la curva en G1 [AT-12-04-07a]
- Dado `x` = `BP.x` e `y` = `BP.y + 1`
- Cuando se envía `POST /v1/g1/encode`
- Entonces la respuesta es 422 con `code` `POINT_NOT_ON_CURVE` y `details.field` `y`

### Escenario 7b: Fuera de la curva en G2 [AT-12-04-07b]
- Dado las coordenadas de `BP'` con `y.c0` reemplazado por `y'_0 + 1`
- Cuando se envía `POST /v1/g2/encode`
- Entonces la respuesta es 422 con `code` `POINT_NOT_ON_CURVE` y `details.field` `y`

### Escenario 8: Fuera del subgrupo en G1 [AT-12-04-08a]
- Dado `x = 0` e `y = 2` (punto de E de orden 3)
- Cuando se envía `POST /v1/g1/encode`
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP` y `details.field` `y`

### Escenario 8b: Fuera del subgrupo en G2 [AT-12-04-08b]
- Dado un punto de E' que no está en G2 (por ejemplo, el de `x = 2` de HU-12-03,
  escenario 10, con cualquiera de sus dos `y`)
- Cuando se envía `POST /v1/g2/encode`
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP` y `details.field` `y`

### Escenario 9: Coordenada de longitud incorrecta [AT-12-04-09]
- Dado `x` de 47 bytes
- Cuando se envía `POST /v1/g1/encode`
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field` igual a `x`

### Escenario 10: Falta una coordenada [AT-12-04-10]
- Dado `infinity: false` y sólo `x`
- Cuando se envía `POST /v1/g1/encode`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` igual a `y`

### Escenario 11: Identidad con coordenadas presentes [AT-12-04-11]
- Dado `infinity: true`, `x` = `BP.x` e `y` = `BP.y`
- Cuando se envía `POST /v1/g1/encode`
- Entonces `point` es la identidad del escenario 3

## Definición de Done

- [ ] AT-12-04-01 a AT-12-04-11 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-2 e INV-B-5 sin violaciones
