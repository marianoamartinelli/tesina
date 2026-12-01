# Modelo de errores

Forma única de la respuesta de error, catálogo de códigos y orden en que se valida una
solicitud. Toda HU que rechaza una solicitud usa uno de estos códigos. Los `code` son
estables y son lo que se evalúa.

## 1. Forma de la respuesta

```json
{
  "error": {
    "code": "INVALID_LENGTH",
    "message": "pubkey debe tener 48 bytes.",
    "details": { "field": "pubkey", "expected": 48, "actual": 47 }
  }
}
```

- `code` (string, obligatorio): un código de la §3.
- `message` (string, obligatorio): texto en español para diagnóstico. No se evalúa su
  literal.
- `details` (objeto, obligatorio, puede estar vacío): las claves que la §3 indica para el
  código, con esos nombres. Puede traer claves adicionales.
- `details.field` nombra el campo que falló como ruta desde la raíz del cuerpo: nombres
  separados por `.` y posiciones de lista entre corchetes, contando desde 0
  (`pubkey`, `pubkeys[2]`, `x.c1`, `value.data.amount`,
  `keystore.crypto.kdf.params.salt`).
- Una solicitud produce un solo error: el primero según la §4.

## 2. Respuestas de verificación

Los endpoints de verificación (HU-14-01 `key-validate`, HU-14-05 a HU-14-08 y HU-17-05)
responden `200 {"valid": false}` cuando un valor no supera la validación de longitud o la
semántica (punto mal codificado, fuera de rango, fuera de la curva o del subgrupo,
identidad donde no se admite, listas vacías o de largos distintos). Eso es lo que
devuelven las funciones del estándar (`INVALID`). Sólo responden con error cuando la
solicitud no llega a ser interpretable: ruta o método inexistentes, JSON mal formado,
campo faltante, tipo JSON incorrecto o hexadecimal mal formado (pasos 1 a 3.3 de la §4).

## 3. Catálogo

### 3.1 Generales

| Code | HTTP | Cuándo | `details` |
|---|---|---|---|
| `MALFORMED_JSON` | 400 | El cuerpo no es JSON válido en UTF-8, o no es un objeto en el nivel superior | — |
| `NOT_FOUND` | 404 | La ruta no existe | `{ path }` |
| `METHOD_NOT_ALLOWED` | 405 | La ruta existe pero no admite el método | `{ method, allowed }`, `allowed` es una lista de métodos |
| `VALIDATION_ERROR` | 422 | Falta un campo obligatorio; un campo tiene un tipo JSON distinto del del contrato; un entero o una cadena decimal no tiene el formato de `codificacion.md` §5 o está fuera del rango que fija la HU; un valor no pertenece a su enumeración | `{ field }` |
| `INVALID_HEX` | 422 | Un campo de bytes no tiene la forma de `codificacion.md` §2 | `{ field }` |
| `INVALID_LENGTH` | 422 | Un campo de bytes de longitud fija tiene otra longitud | `{ field, expected, actual }`, enteros en bytes |
| `INTERNAL_ERROR` | 500 | Falla no clasificada. Ninguna entrada debería producirla (INV-B-7) | — |

### 3.2 Puntos de la curva

| Code | HTTP | Cuándo | `details` |
|---|---|---|---|
| `POINT_INVALID_ENCODING` | 422 | Los tres bits de metadatos forman `0x20`, `0x60` o `0xe0`; o `C_bit = 0`; o `I_bit = 1` y el resto de los bytes, con los tres bits de metadatos en cero, no es todo ceros | `{ field }` |
| `POINT_COORDINATE_OUT_OF_RANGE` | 422 | Una coordenada, o un coeficiente de una coordenada de GF(p²), es mayor o igual que `p` | `{ field }` |
| `POINT_NOT_ON_CURVE` | 422 | La coordenada `x` no da un punto de la curva (en la decodificación: el lado derecho de la ecuación no es un cuadrado), o el par `(x, y)` recibido no cumple la ecuación | `{ field }` |
| `POINT_NOT_IN_SUBGROUP` | 422 | El punto está en la curva pero no en el subgrupo de orden `r` | `{ field }` |
| `POINT_IS_IDENTITY` | 422 | El punto es la identidad en un campo que no la admite | `{ field }` |

### 3.3 Claves, firmas y hash to curve

| Code | HTTP | Cuándo | `details` |
|---|---|---|---|
| `INVALID_SECRET_KEY` | 422 | La clave secreta, como entero big-endian, es 0 o es mayor o igual que `r` | `{ field }` |
| `EMPTY_LIST` | 422 | Una lista que debe tener al menos un elemento está vacía | `{ field }` |
| `INVALID_DST` | 422 | El DST está vacío | `{ field }` |

### 3.4 Derivación de claves

| Code | HTTP | Cuándo | `details` |
|---|---|---|---|
| `SEED_TOO_SHORT` | 422 | La semilla tiene menos de 32 bytes | `{ field, minimum, actual }`, enteros en bytes |
| `INVALID_PATH` | 422 | La ruta no cumple HU-15-01 RN-2 | `{ field }` |

### 3.5 Archivo de claves

| Code | HTTP | Cuándo | `details` |
|---|---|---|---|
| `KEYSTORE_INVALID` | 422 | El objeto `keystore` no cumple HU-16-02 RN-1 | `{ field }`, ruta del primer campo que falla |
| `KEYSTORE_WRONG_PASSWORD` | 422 | El checksum calculado con la contraseña no coincide con `crypto.checksum.message` | — |

### 3.6 SSZ y depósito

| Code | HTTP | Cuándo | `details` |
|---|---|---|---|
| `SSZ_INVALID_BYTES` | 422 | Los bytes a deserializar no corresponden al tipo: longitud distinta de la del tipo (`reason: "length"`) o un `boolean` con un byte distinto de `0x00` y `0x01` (`reason: "boolean"`) | `{ field, reason }` |
| `DEPOSIT_AMOUNT_TOO_LOW` | 422 | El monto del depósito es menor que `MIN_DEPOSIT_AMOUNT` | `{ field, minimum, actual }`, cadenas decimales en Gwei |

## 4. Precedencia de validación

Una solicitud se valida en este orden y se responde con el primer error:

1. **Ruta y método.** Ruta inexistente ⇒ `NOT_FOUND`, con cualquier método. Ruta
   existente con un método que no admite ⇒ `METHOD_NOT_ALLOWED`.
2. **Cuerpo.** No es JSON válido en UTF-8, o no es un objeto ⇒ `MALFORMED_JSON`.
3. **Campos, uno por uno, en el orden en que la HU los lista en su tabla de entrada.**
   Para cada campo, en este orden:
   1. presencia (si es obligatorio) ⇒ `VALIDATION_ERROR`;
   2. tipo JSON ⇒ `VALIDATION_ERROR`;
   3. formato: hexadecimal (`INVALID_HEX`), cadena decimal o entero (`VALIDATION_ERROR`),
      ruta (`INVALID_PATH`), enumeración (`VALIDATION_ERROR`);
   4. longitud en bytes ⇒ `INVALID_LENGTH`;
   5. validez del valor por sí mismo: rango numérico (`VALIDATION_ERROR`), clave secreta
      (`INVALID_SECRET_KEY`), punto (en el orden de HU-12-02 RN-2), DST
      (`INVALID_DST`), semilla (`SEED_TOO_SHORT`), lista vacía (`EMPTY_LIST`).

   Una lista se valida primero como lista (presencia, tipo, vacía si corresponde) y
   después cada elemento en orden, con los mismos pasos. Un objeto anidado se valida
   campo por campo, en el orden de la HU, antes de pasar al campo siguiente del nivel de
   arriba. Excepción: dentro del objeto `keystore` de HU-16-02, toda falla de los pasos
   3.1 a 3.5 se informa como `KEYSTORE_INVALID`, con el mismo orden (HU-16-02 RN-1).
4. **Reglas entre campos** que la HU declare, en el orden en que las declara.
5. **Errores de la operación** (por ejemplo `KEYSTORE_WRONG_PASSWORD`).

Los endpoints de verificación aplican los pasos 1, 2 y 3.1 a 3.3 con errores, y los
aplican a **todos** los campos (con sus listas y objetos anidados, en el orden de la HU)
antes de mirar longitudes o valores de cualquiera de ellos. Recién con la solicitud
entera interpretable se aplican los pasos 3.4 en adelante, y una falla da
`200 {"valid": false}` (§2). Por ejemplo, en `POST /v1/verify` con `pubkey` de 47 bytes y
`message` = `"0xzz"`, la respuesta es `INVALID_HEX` sobre `message`, no `valid: false`
(HU-14-05, escenario 12).
