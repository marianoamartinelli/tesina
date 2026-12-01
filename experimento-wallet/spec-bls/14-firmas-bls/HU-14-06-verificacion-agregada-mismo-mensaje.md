# HU-14-06 — Verificación agregada sobre un mismo mensaje (`FastAggregateVerify`)

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-05, HU-14-03
- **Estándares aplicables:** borrador de firmas 04: §3.3 (precondición de prueba de
  posesión), §3.3.4 (`FastAggregateVerify`); `altair/bls.md` (`eth_aggregate_pubkeys`);
  `beacon-chain.md`, «BLS signatures».

## Historia

Como **cliente del servicio**, quiero **verificar con una sola operación la firma
agregada de varios validadores sobre el mismo mensaje**, para **validar atestaciones de
un comité**.

## Contexto y alcance

`POST /v1/fast-aggregate-verify`, endpoint de verificación.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `pubkeys` | lista de bytes | sí |
| `message` | bytes, cualquier longitud | sí |
| `signature` | bytes | sí |

| Campo de salida | Tipo |
|---|---|
| `valid` | booleano |

## Reglas de negocio

1. **RN-1 (operación):** §3.3.4: sumar las claves públicas y aplicar `CoreVerify`
   (HU-14-05) con la suma, `message` y `signature`.
2. **RN-2 (cada clave se valida):** antes de sumar, cada elemento de `pubkeys` tiene que
   pasar `KeyValidate` (HU-14-01 RN-3); si uno no pasa, `valid: false`. El procedimiento
   de §3.3.4 no lo hace, pero §3.3 exige que toda clave usada tenga una prueba de posesión
   válida, y la verificación de esa prueba incluye `KeyValidate`; Altair aplica la misma
   regla en `eth_aggregate_pubkeys`. Sin ella, una clave igual a la identidad en la lista
   no cambiaría la suma y sería aceptada.
3. **RN-3 (lista vacía):** `pubkeys` vacía ⇒ `valid: false` (precondición `n ≥ 1`). El
   caso especial de Altair que acepta la identidad con la lista vacía
   (`eth_fast_aggregate_verify`) no se aplica.
4. **RN-4 (repetidos):** una clave repetida cuenta tantas veces como aparece.
5. **RN-5 (errores):** sólo los pasos 1 a 3.3 de la precedencia producen error; un
   elemento de `pubkeys` que no es string da `VALIDATION_ERROR` con `details.field`
   `pubkeys[i]`.

## Criterios de aceptación

### Escenario 1: Agregada válida [AT-14-06-01]
- Dado claves secretas válidas `sk_1..sk_n` (`n` de 1 a 3), un mensaje `m`, `pubkeys` =
  sus claves públicas y `signature` = `aggregate` de sus firmas de `m`
- Cuando se envía `POST /v1/fast-aggregate-verify`
- Entonces `valid` es `true`

### Escenario 2: Clave de más [AT-14-06-02]
- Dado el caso válido del escenario 1 con una clave pública más en `pubkeys`, que no
  firmó
- Entonces `valid` es `false`

### Escenario 3: Clave de menos [AT-14-06-03]
- Dado el caso válido del escenario 1 con `n ≥ 2` y una clave quitada de `pubkeys`
- Entonces `valid` es `false`

### Escenario 4: Firma de otro mensaje [AT-14-06-04]
- Dado `pubkeys` y `message` del escenario 1 y la agregada de las firmas de otro mensaje
- Entonces `valid` es `false`

### Escenario 5: Identidad entre las claves [AT-14-06-05]
- Dado el caso válido del escenario 1 con la identidad de G1 agregada a `pubkeys`
- Entonces `valid` es `false`, aunque la suma de las claves no cambie

### Escenario 6: Lista vacía y firma identidad [AT-14-06-06]
- Dado `pubkeys` = `[]`, cualquier `message` y `signature` = la identidad de G2
- Entonces `valid` es `false`

### Escenario 7: Lista vacía y firma mal codificada [AT-14-06-07]
- Dado `pubkeys` = `[]` y `signature` = 96 bytes en cero
- Entonces `valid` es `false`

### Escenario 8: Clave repetida [AT-14-06-08]
- Dado `pk_1` y su firma `s_1` de `m`
- Cuando `pubkeys` = [`pk_1`, `pk_1`] y `signature` = `aggregate([s_1, s_1])`
- Entonces `valid` es `true`
- Y con `signature` = `s_1`, `valid` es `false`

### Escenario 9: Firma inválida [AT-14-06-09]
- Dado el caso válido del escenario 1 con `signature` fuera de la curva, fuera del
  subgrupo o de longitud incorrecta
- Entonces `valid` es `false`

### Escenario 10: Una sola clave [AT-14-06-10]
- Dado `pubkeys` = [`pk`]
- Entonces `valid` es igual al de `POST /v1/verify` con `pk`, `message` y `signature`

## Definición de Done

- [ ] AT-14-06-01 a AT-14-06-10 pasan
- [ ] RN-1 a RN-5 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-4 sin violaciones
