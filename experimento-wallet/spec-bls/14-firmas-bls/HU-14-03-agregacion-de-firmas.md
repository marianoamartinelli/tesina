# HU-14-03 — Agregación de firmas

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-03, HU-12-04
- **Estándares aplicables:** borrador de firmas 04, §2.8 (`Aggregate`); borrador de
  curvas 16, §5.4 (la deserialización incluye la pertenencia al subgrupo).

## Historia

Como **cliente del servicio**, quiero **sumar varias firmas en una sola**, para
**verificar de una vez las firmas de varios validadores**.

## Contexto y alcance

`POST /v1/aggregate`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `signatures` | lista de `Bytes96` | sí |

| Campo de salida | Tipo |
|---|---|
| `signature` | `Bytes96` |

## Reglas de negocio

1. **RN-1 (operación):** `Aggregate` de §2.8: decodificar cada firma y sumar los puntos;
   la salida es la codificación comprimida de la suma.
2. **RN-2 (decodificación):** cada elemento se decodifica con HU-12-03 RN-3, que incluye
   la pertenencia al subgrupo (§5.4 del borrador de curvas define `octets_to_point` con
   ese chequeo). Cada elemento se valida completo (formato, longitud y decodificación)
   antes de pasar al siguiente; el primer elemento inválido, en orden de lista, produce
   el error de su falla con `details.field` = `signatures[i]`.
3. **RN-3 (identidad):** la identidad es una firma decodificable: se acepta y suma como
   neutro.
4. **RN-4 (lista vacía):** `signatures` vacía ⇒ `EMPTY_LIST` con `details.field`
   `signatures` (precondición `n ≥ 1` de §2.8).

## Criterios de aceptación

### Escenario 1: Varias firmas [AT-14-03-01]
- Dado tres claves secretas `a`, `b`, `c` con `a + b + c < r` y un mensaje `m`
- Cuando se envía `POST /v1/aggregate` con las firmas de `m` hechas con `a`, `b` y `c`
- Entonces `signature` es igual a la firma de `m` con `a + b + c`

### Escenario 2: Firmas de mensajes distintos [AT-14-03-02]
- Dado firmas válidas de mensajes distintos con claves distintas
- Cuando se envía `POST /v1/aggregate`
- Entonces `signature` es la codificación comprimida de la suma de los puntos

### Escenario 3: Una sola firma [AT-14-03-03]
- Dado `signatures` con un único elemento `s`, válido
- Entonces `signature` es igual a `s`

### Escenario 4: Sólo la identidad [AT-14-03-04]
- Dado `signatures` = [la identidad de G2]
- Entonces `signature` es la identidad de G2 (el byte `0xc0` seguido de 95 bytes en cero)

### Escenario 5: Identidad como neutro [AT-14-03-05]
- Dado una firma válida `s` y la identidad de G2
- Cuando se envía `signatures` = [`s`, identidad]
- Entonces `signature` es igual a `s`

### Escenario 6: Lista vacía [AT-14-03-06]
- Dado `signatures` = `[]`
- Entonces la respuesta es 422 con `code` `EMPTY_LIST` y `details.field` `signatures`

### Escenario 7: Elemento fuera del subgrupo [AT-14-03-07a]
- Dado `signatures` = [firma válida, punto de E' fuera de G2]
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP` y `details.field`
  `signatures[1]`

### Escenario 7b: Elemento fuera de la curva [AT-14-03-07b]
- Dado `signatures` = [firma válida, 96 bytes con `x` que no da un punto de E']
- Entonces la respuesta es 422 con `code` `POINT_NOT_ON_CURVE` y `details.field`
  `signatures[1]`

### Escenario 7c: Elemento de longitud incorrecta [AT-14-03-07c]
- Dado `signatures` = [firma de 95 bytes, firma válida]
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field`
  `signatures[0]`

### Escenario 7d: Elemento mal codificado [AT-14-03-07d]
- Dado `signatures` = [firma válida con el bit C en 0]
- Entonces la respuesta es 422 con `code` `POINT_INVALID_ENCODING`

### Escenario 8: Orden indistinto [AT-14-03-08]
- Dado dos firmas válidas `s1` y `s2`
- Entonces `aggregate([s1, s2])` es igual a `aggregate([s2, s1])`

### Escenario 9: Opuestos [AT-14-03-09]
- Dado una firma válida `s` distinta de la identidad y `−s` (la misma con el bit S
  invertido)
- Entonces `aggregate([s, −s])` es la identidad de G2

### Escenario 10: Cada elemento completo antes del siguiente [AT-14-03-10]
- Dado `signatures` = [96 bytes con `x` que no da un punto de E', `"0xzz"`]
- Cuando se envía `POST /v1/aggregate`
- Entonces la respuesta es 422 con `code` `POINT_NOT_ON_CURVE` y `details.field`
  `signatures[0]`, no `INVALID_HEX` sobre `signatures[1]`

## Definición de Done

- [ ] AT-14-03-01 a AT-14-03-10 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-2 e INV-B-3 sin violaciones
