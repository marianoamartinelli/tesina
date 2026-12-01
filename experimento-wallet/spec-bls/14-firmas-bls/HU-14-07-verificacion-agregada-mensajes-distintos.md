# HU-14-07 — Verificación agregada sobre mensajes distintos (`AggregateVerify`)

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-05, HU-14-03
- **Estándares aplicables:** borrador de firmas 04: §2.9 (`CoreAggregateVerify`), §3.3
  (`AggregateVerify` del esquema con prueba de posesión); `beacon-chain.md`, «BLS
  signatures».

## Historia

Como **cliente del servicio**, quiero **verificar una firma agregada de varios pares
(clave, mensaje)**, para **validar en una sola operación firmas de validadores sobre
mensajes distintos**.

## Contexto y alcance

`POST /v1/aggregate-verify`, endpoint de verificación.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `pubkeys` | lista de bytes | sí |
| `messages` | lista de bytes | sí |
| `signature` | bytes | sí |

| Campo de salida | Tipo |
|---|---|
| `valid` | booleano |

## Reglas de negocio

1. **RN-1 (operación):** `CoreAggregateVerify` de §2.9 en la revisión 04: decodificar la
   firma (HU-12-03 RN-3), validar cada clave con `KeyValidate`, y aceptar si y sólo si
   `∏ e(pubkeys[i], hash_to_point(messages[i])) = e(BP, signature)`.
2. **RN-2 (mensajes repetidos):** en el esquema con prueba de posesión `AggregateVerify`
   es `CoreAggregateVerify` (§3.3): no exige mensajes distintos. Dos pares con el mismo
   mensaje se aceptan.
3. **RN-3 (listas):** si `pubkeys` está vacía ⇒ `valid: false` (precondición `n ≥ 1`).
   Si `pubkeys` y `messages` tienen largos distintos ⇒ `valid: false`.
4. **RN-4 (inválidos):** firma o clave que no superan la decodificación o `KeyValidate`
   ⇒ `valid: false`.
5. **RN-5 (errores):** sólo los pasos 1 a 3.3 de la precedencia producen error.

## Criterios de aceptación

### Escenario 1: Agregada válida [AT-14-07-01]
- Dado claves secretas válidas `sk_1..sk_n` (`n` de 1 a 3), mensajes distintos
  `m_1..m_n`, `pubkeys` = sus claves públicas, `messages` = `m_1..m_n` y `signature` =
  `aggregate` de las firmas `sign(sk_i, m_i)`
- Cuando se envía `POST /v1/aggregate-verify`
- Entonces `valid` es `true`

### Escenario 2: Mensaje repetido [AT-14-07-02]
- Dado dos claves distintas que firman el mismo mensaje `m`, `messages` = [`m`, `m`] y la
  agregada de las dos firmas
- Entonces `valid` es `true`

### Escenario 3: Pares cruzados [AT-14-07-03]
- Dado el caso válido del escenario 1 con `n ≥ 2` y dos mensajes intercambiados de lugar
  en `messages`
- Entonces `valid` es `false`

### Escenario 4: Firma alterada [AT-14-07-04a]
- Dado el caso válido del escenario 1 con `signature` reemplazada por sus primeros 8 bytes
- Entonces `valid` es `false`

### Escenario 4b: Firma de otro conjunto [AT-14-07-04b]
- Dado el caso válido del escenario 1 con `signature` = la agregada de firmas de otros
  mensajes
- Entonces `valid` es `false`

### Escenario 5: Identidad entre las claves [AT-14-07-05]
- Dado el caso válido del escenario 1 con la identidad de G1 agregada a `pubkeys` y un
  mensaje más en `messages`
- Entonces `valid` es `false`

### Escenario 6: Listas vacías y firma identidad [AT-14-07-06]
- Dado `pubkeys` = `[]`, `messages` = `[]` y `signature` = la identidad de G2
- Entonces `valid` es `false`

### Escenario 7: Listas vacías y firma mal codificada [AT-14-07-07]
- Dado `pubkeys` = `[]`, `messages` = `[]` y `signature` = 96 bytes en cero
- Entonces `valid` es `false`

### Escenario 8: Largos distintos [AT-14-07-08]
- Dado el caso válido del escenario 1 con un mensaje de más en `messages`
- Entonces `valid` es `false`

## Definición de Done

- [ ] AT-14-07-01 a AT-14-07-08 pasan
- [ ] RN-1 a RN-5 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-4 sin violaciones
