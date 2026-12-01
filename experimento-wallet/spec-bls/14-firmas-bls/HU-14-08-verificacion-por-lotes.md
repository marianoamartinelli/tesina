# HU-14-08 — Verificación por lotes

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Media
- **Dependencias:** HU-14-05
- **Estándares aplicables:** borrador de firmas 04, §2.7 (`CoreVerify`) y §3.3. Ningún
  documento citado define la verificación por lotes: la define esta HU.

## Historia

Como **cliente del servicio**, quiero **verificar en una sola solicitud varias firmas
independientes**, para **procesar un bloque de mensajes firmados sin una solicitud por
firma**.

## Contexto y alcance

`POST /v1/batch-verify`, endpoint de verificación. A diferencia de `AggregateVerify`,
cada tripleta trae su propia firma.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `pubkeys` | lista de bytes | sí |
| `messages` | lista de bytes | sí |
| `signatures` | lista de bytes | sí |

| Campo de salida | Tipo |
|---|---|
| `valid` | booleano |

## Reglas de negocio

1. **RN-1 (predicado):** `valid` es `true` si y sólo si las tres listas tienen el mismo
   largo `n ≥ 1` y, para cada `i`, `Verify(pubkeys[i], messages[i], signatures[i])`
   (HU-14-05) es `true`.
2. **RN-2 (implementación):** cualquier método que decida el mismo predicado vale. Sumar
   las firmas y verificar la suma como si fuera una agregada no lo decide: acepta lotes
   en que dos firmas inválidas se compensan (escenario 4).
3. **RN-3 (vacíos y largos):** listas vacías o de largos distintos ⇒ `valid: false`.
4. **RN-4 (errores):** sólo los pasos 1 a 3.3 de la precedencia producen error.

## Criterios de aceptación

### Escenario 1: Lote válido de tres [AT-14-08-01]
- Dado tres tripletas `(pk_i, m_i, sign(sk_i, m_i))` con claves y mensajes distintos
- Cuando se envía `POST /v1/batch-verify`
- Entonces `valid` es `true`

### Escenario 2: Lote válido de dos [AT-14-08-02]
- Dado dos tripletas válidas
- Entonces `valid` es `true`

### Escenario 3: Una tripleta inválida [AT-14-08-03]
- Dado un lote válido con la firma de una tripleta reemplazada por la firma de otro
  mensaje
- Entonces `valid` es `false`

### Escenario 4: Firmas que se compensan [AT-14-08-04]
- Dado dos tripletas válidas `(pk_1, m_1, s_1)` y `(pk_2, m_2, s_2)` y un punto `T` de G2
  distinto de la identidad
- Cuando se envía el lote con firmas `s_1 + T` y `s_2 − T`
- Entonces `valid` es `false` (la suma de las firmas es la de un lote válido, pero
  ninguna de las dos tripletas verifica)

### Escenario 5: Identidades [AT-14-08-05]
- Dado una tripleta válida y otra con la identidad de G1 como clave y la identidad de G2
  como firma
- Entonces `valid` es `false`

### Escenario 6: Listas vacías [AT-14-08-06]
- Dado las tres listas vacías
- Entonces `valid` es `false`

### Escenario 7: Largos distintos [AT-14-08-07]
- Dado un lote válido de dos con una firma de más en `signatures`
- Entonces `valid` es `false`

## Definición de Done

- [ ] AT-14-08-01 a AT-14-08-07 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-4 sin violaciones
