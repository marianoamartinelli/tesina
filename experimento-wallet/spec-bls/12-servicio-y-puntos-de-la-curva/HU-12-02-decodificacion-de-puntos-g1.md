# HU-12-02 — Decodificación de puntos de G1

- **Épica:** 12 — Servicio y puntos de la curva
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-01
- **Estándares aplicables:** borrador de curvas, revisión 16: §4.2.1 (parámetros), §5.1
  (`sign_GF_p`), §5.4 (deserialización), §5.4.1 (pertenencia al subgrupo), §5.6
  (decisiones del protocolo), Apéndice D.1 (vectores).

## Historia

Como **cliente del servicio**, quiero **convertir 48 bytes en un punto de G1 sólo si son
la codificación comprimida válida de un elemento del grupo**, para **no operar nunca con
una clave pública mal formada, fuera de la curva o fuera del subgrupo**.

## Contexto y alcance

`POST /v1/g1/decode`. Es la deserialización que usa todo campo de tipo punto de G1 del
servicio (claves públicas). La identidad se acepta acá; `KeyValidate` (HU-14-01) es quien
la rechaza como clave pública.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `point` | `Bytes48` | sí |

| Campo de salida | Tipo |
|---|---|
| `infinity` | booleano |
| `x` | `Fp`, o `null` si `infinity` |
| `y` | `Fp`, o `null` si `infinity` |

## Reglas de negocio

1. **RN-1 (sólo forma comprimida):** el campo admite exactamente 48 bytes; la forma no
   comprimida de 96 bytes no se acepta (`codificacion.md` §3).
2. **RN-2 (procedimiento y orden de los rechazos):** es la deserialización de §5.4 del
   borrador de curvas restringida a `C_bit = 1`, con este orden fijo:
   1. longitud distinta de 48 ⇒ `INVALID_LENGTH` (el borrador mira los bits antes que la
      longitud; como el campo sólo admite 48 bytes, el orden no cambia qué se acepta,
      sólo el código);
   2. `m_byte = point[0] AND 0xe0` igual a `0x20`, `0x60` o `0xe0` ⇒
      `POINT_INVALID_ENCODING`;
   3. `C_bit = 0` ⇒ `POINT_INVALID_ENCODING`;
   4. si `I_bit = 1`: con los tres bits de metadatos puestos en cero, los 48 bytes deben
      ser todos cero; si no, `POINT_INVALID_ENCODING`; si sí, el resultado es la
      identidad;
   5. `x` = el entero big-endian de los 48 bytes con los bits de metadatos en cero;
      `x ≥ p` ⇒ `POINT_COORDINATE_OUT_OF_RANGE`;
   6. si `x³ + 4` no es un cuadrado en GF(p) ⇒ `POINT_NOT_ON_CURVE`;
   7. `y` es la raíz cuadrada de `x³ + 4` con `sign_GF_p(y) = S_bit`;
   8. si `r·(x, y)` no es la identidad ⇒ `POINT_NOT_IN_SUBGROUP`.
3. **RN-3 (signo):** `sign_GF_p(y) = 1` si `y > (p − 1)/2`, y `0` si no (§5.1). No es el
   `sgn0` de RFC 9380.
4. **RN-4 (identidad):** la identidad se decodifica con éxito: `infinity: true`,
   `x: null`, `y: null` (§5.6.2, comportamiento «allow identity» para este endpoint).
5. **RN-5 (salida):** `x` e `y` como `Fp` de 48 bytes (`codificacion.md` §3).
6. **RN-6 (alcance de la regla):** todo campo de tipo punto de G1 del servicio aplica
   RN-2; lo que cambia según el endpoint es qué se hace con la falla
   (`modelo-de-errores.md` §2).

### Valores de referencia

Del borrador de curvas, revisión 16 (`BP` en §4.2.1 y su codificación en el Apéndice D.1):

- `BP` comprimido:
  `0x97f1d3a73197d7942695638c4fa9ac0fc3688c4f9774b905a14e3a3f171bac586c55e83ff97a1aeffb3af00adb22c6bb`
- `BP.x`:
  `0x17f1d3a73197d7942695638c4fa9ac0fc3688c4f9774b905a14e3a3f171bac586c55e83ff97a1aeffb3af00adb22c6bb`
- `BP.y`:
  `0x08b3f481e3aaa0f1a09e30ed741d8ae4fcf5e095d5d00af600db18cb2c04b3edd03cc744a2888ae40caa232946c5e7e1`
- Identidad comprimida: el byte `0xc0` seguido de 47 bytes en cero (Apéndice D.1).

## Criterios de aceptación

### Escenario 1: Generador [AT-12-02-01]
- Dado `point` = `BP` comprimido
- Cuando se envía `POST /v1/g1/decode`
- Entonces la respuesta es 200 con `infinity: false`, `x` = `BP.x` e `y` = `BP.y`

### Escenario 2: Identidad [AT-12-02-02]
- Dado `point` = el byte `0xc0` seguido de 47 bytes en cero
- Cuando se envía `POST /v1/g1/decode`
- Entonces la respuesta es 200 con `infinity: true`, `x: null` e `y: null`

### Escenario 3: Bit S elige la otra raíz [AT-12-02-03]
- Dado `point` = `BP` comprimido con el bit S en 1 (primer byte `0xb7` en lugar de `0x97`)
- Cuando se envía `POST /v1/g1/decode`
- Entonces `x` = `BP.x` e `y` = `p − BP.y`, codificado en 48 bytes

### Escenario 4: Longitud corta [AT-12-02-04a]
- Dado `point` de 47 bytes
- Cuando se envía `POST /v1/g1/decode`
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH`, `details.expected` 48 y
  `details.actual` 47

### Escenario 4b: Longitud larga [AT-12-02-04b]
- Dado `point` de 49 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.actual` 49

### Escenario 4c: Vacío [AT-12-02-04c]
- Dado `point` = `"0x"`
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.actual` 0

### Escenario 5: Bit C en cero [AT-12-02-05]
- Dado `point` = `BP.x` (los 48 bytes sin bits de metadatos: primer byte `0x17`)
- Cuando se envía `POST /v1/g1/decode`
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 6: Combinación de bits prohibida [AT-12-02-06]
- Dado `point` = el byte `0xe0` seguido de 47 bytes en cero (C, I y S en 1)
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 7: Identidad con bytes no nulos [AT-12-02-07a]
- Dado `point` = el byte `0xc0` seguido de 47 bytes de los que al menos uno no es cero
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 7b: Identidad con bits bajos del primer byte [AT-12-02-07b]
- Dado `point` cuyo primer byte es `0xc0 OR v`, con `v` entre `0x01` y `0x1f`, seguido de
  47 bytes en cero
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 8: `x` igual a `p` [AT-12-02-08a]
- Dado `point` = `I2OSP(p, 48)` con el bit C en 1 (I y S en 0)
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE`

### Escenario 8b: `x` mayor que `p` [AT-12-02-08b]
- Dado `point` = el byte `0x9f` seguido de 47 bytes `0xff` (C en 1, `x = 2^381 − 1`)
- Entonces la respuesta es 422 con `code` `POINT_COORDINATE_OUT_OF_RANGE`

### Escenario 9: Fuera de la curva [AT-12-02-09]
- Dado `point` con C en 1, I y S en 0 y `x = 1` (`1 + 4 = 5` no es un cuadrado módulo `p`)
- Entonces la respuesta es 422 con `code` `POINT_NOT_ON_CURVE`
- Y lo mismo para cualquier `x < p` con `x³ + 4` no cuadrado

### Escenario 10: En la curva, fuera del subgrupo [AT-12-02-10a]
- Dado `point` con C en 1, I y S en 0 y `x = 4` (`4³ + 4 = 68` es un cuadrado y el punto
  no está en G1)
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP`
- Y lo mismo para cualquier punto de E que no esté en G1

### Escenario 10b: `x = 0` sin bit I [AT-12-02-10b]
- Dado `point` = el byte `0x80` seguido de 47 bytes en cero (C en 1, I en 0, `x = 0`)
- Cuando se envía `POST /v1/g1/decode`
- Entonces no se decodifica como identidad: la respuesta es 422 con `code`
  `POINT_NOT_IN_SUBGROUP` (los puntos `(0, ±2)` están en E y tienen orden 3)

## Definición de Done

- [ ] AT-12-02-01 a AT-12-02-10b pasan
- [ ] RN-1 a RN-6 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-2 e INV-B-5 sin violaciones
