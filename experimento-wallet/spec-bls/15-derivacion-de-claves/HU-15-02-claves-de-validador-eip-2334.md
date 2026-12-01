# HU-15-02 — Claves de validador EIP-2334

- **Épica:** 15 — Derivación de claves
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-15-01
- **Estándares aplicables:** EIP-2334 («Purpose», «Coin type», «Validator keys»).

## Historia

Como **cliente del servicio**, quiero **obtener de una semilla las claves de retiro y de
firma del validador número `i`**, para **dar de alta validadores sin elegir rutas a
mano**.

## Contexto y alcance

`POST /v1/validator-keys`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `seed` | bytes, al menos 32 | sí |
| `index` | entero | sí |

| Campo de salida | Tipo |
|---|---|
| `withdrawal` | objeto `{path, secret_key, pubkey}` |
| `signing` | objeto `{path, secret_key, pubkey}` |

## Reglas de negocio

1. **RN-1 (rutas):** la clave de retiro del validador `i` es la de
   `m/12381/3600/i/0` y la de firma, la de `m/12381/3600/i/0/0` (EIP-2334: propósito
   12381, tipo de moneda 3600; la clave de firma es la hija 0 de la de retiro).
2. **RN-2 (índice):** `index` es un entero JSON con `0 ≤ index < 2^32`; si no,
   `VALIDATION_ERROR` con `details.field` `index`.
3. **RN-3 (semilla):** HU-15-01 RN-1.
4. **RN-4 (salida):** cada objeto trae su `path` (con `i` en decimal), su `secret_key` y
   su `pubkey`, iguales a los de `POST /v1/derive` con esa ruta.

## Criterios de aceptación

### Escenario 1: Rutas del validador 0 [AT-15-02-01]
- Dado una semilla válida e `index` = 0
- Cuando se envía `POST /v1/validator-keys`
- Entonces `withdrawal.path` es `m/12381/3600/0/0` y `signing.path` es
  `m/12381/3600/0/0/0`

### Escenario 2: Coherencia con la derivación [AT-15-02-02]
- Dado una semilla válida e `index` = 7
- Entonces `withdrawal` es igual (en `secret_key` y `pubkey`) a la respuesta de
  `POST /v1/derive` con `m/12381/3600/7/0`, y `signing` a la de `m/12381/3600/7/0/0`

### Escenario 3: Índice máximo [AT-15-02-03]
- Dado `index` = 4294967295
- Entonces la respuesta es 200 y `signing.path` es `m/12381/3600/4294967295/0/0`

### Escenario 4: Índice fuera de rango [AT-15-02-04a]
- Dado `index` = 4294967296, o `index` = −1
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `index`

### Escenario 4b: Índice que no es un entero JSON [AT-15-02-04b]
- Dado `index` = `"0"`, o `0.5`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `index`

### Escenario 5: Semilla corta [AT-15-02-05]
- Dado `seed` de 16 bytes
- Entonces la respuesta es 422 con `code` `SEED_TOO_SHORT`

### Escenario 6: Validadores distintos [AT-15-02-06]
- Dado una misma semilla con `index` 0 y 1
- Entonces las cuatro claves secretas son distintas entre sí

## Definición de Done

- [ ] AT-15-02-01 a AT-15-02-06 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1 e INV-B-3 sin violaciones
