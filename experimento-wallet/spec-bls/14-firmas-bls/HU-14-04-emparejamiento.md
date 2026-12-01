# HU-14-04 — Emparejamiento

- **Épica:** 14 — Firmas BLS
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-12-02, HU-12-03
- **Estándares aplicables:** borrador de curvas 16: §2.2, §4.2.1 (torre de extensiones y
  `psi`), Apéndice A.2 (emparejamiento óptimo de Ate para curvas BLS), Apéndice B.1,
  Apéndice C (vectores); borrador de firmas 04, Apéndice A.

## Historia

Como **cliente del servicio**, quiero **calcular el emparejamiento de un punto de G1 con
uno de G2**, para **verificar por separado la pieza sobre la que descansa toda
verificación de firmas**.

## Contexto y alcance

`POST /v1/pairing`. Expone `e(P, Q)` con `P` en G1 y `Q` en G2 como los 12 coeficientes
de un elemento de GF(p¹²). El borrador de curvas no define una codificación en bytes para
GT (§5); la representación de la salida la fija esta HU.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `g1` | `Bytes48` (punto de G1) | sí |
| `g2` | `Bytes96` (punto de G2) | sí |

| Campo de salida | Tipo |
|---|---|
| `coefficients` | lista de 12 `Fp`: `e_0` a `e_11` |

## Reglas de negocio

1. **RN-1 (entradas):** `g1` se decodifica con HU-12-02 RN-2 y `g2` con HU-12-03 RN-3;
   una falla da su error con `details.field` `g1` o `g2`. La identidad se admite en los
   dos.
2. **RN-2 (función):** `e(P, Q)` es la salida literal del algoritmo del Apéndice A.2 del
   borrador de curvas, con el exponente final `(p¹² − 1)/r`, aplicada a `P` y a
   `psi(Q)`. No vale una variante que eleve el resultado a una potencia fija (el
   Apéndice B.1 describe implementaciones que devuelven `e(P, Q)^3`): con ella los
   coeficientes no coinciden con los del Apéndice C.
3. **RN-3 (identidad):** si `P` o `Q` es la identidad, `e(P, Q) = 1`: `e_0 = 1` y los
   demás coeficientes en 0 (Apéndice A.2).
4. **RN-4 (representación):** con la torre `GF(p²) = GF(p)[u]/(u² + 1)`,
   `GF(p⁶) = GF(p²)[v]/(v³ − u − 1)`, `GF(p¹²) = GF(p⁶)[w]/(w² − v)`,
   `e(P, Q) = e_0 + e_1·u + e_2·v + e_3·u·v + e_4·v² + e_5·u·v² + e_6·w + e_7·u·w
   + e_8·v·w + e_9·u·v·w + e_10·v²·w + e_11·u·v²·w`, y `coefficients[i]` = `e_i` como
   `Fp` de 48 bytes (Apéndice C del borrador de curvas, misma base y mismo orden).

## Criterios de aceptación

### Escenario 1: Vector del Apéndice C [AT-14-04-01]
- Dado `g1` = `BP` comprimido y `g2` = `BP'` comprimido
- Cuando se envía `POST /v1/pairing`
- Entonces `coefficients` coincide, en orden, con `e_0` a `e_11` del vector de BLS12-381
  del Apéndice C del borrador de curvas, revisión 16

### Escenario 2: Identidad en G1 [AT-14-04-02a]
- Dado `g1` = la identidad de G1 y `g2` = `BP'` comprimido
- Entonces `coefficients` es `[1, 0, …, 0]` (doce `Fp`)

### Escenario 2b: Identidad en G2 [AT-14-04-02b]
- Dado `g1` = `BP` comprimido y `g2` = la identidad de G2
- Entonces `coefficients` es `[1, 0, …, 0]`

### Escenario 3: Bilinealidad [AT-14-04-03]
- Dado una clave secreta válida `a` y un mensaje `m`, con `A = sk-to-pk(a)`,
  `H = hash-to-g2(m).compressed` (DST por defecto) y `S = sign(a, m)`
- Cuando se piden `pairing(A, H)` y `pairing(BP, S)`
- Entonces los dos `coefficients` son iguales

### Escenario 4: Bilinealidad con el opuesto [AT-14-04-04]
- Dado `P` en G1 y `Q` en G2 válidos y distintos de la identidad
- Cuando se piden `pairing(−P, Q)` y `pairing(P, −Q)` (opuestos por inversión del bit S)
- Entonces los dos `coefficients` son iguales

### Escenario 5: G1 inválido [AT-14-04-05]
- Dado `g1` fuera del subgrupo (HU-12-02, escenario 10a) y `g2` válido
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP` y `details.field` `g1`

### Escenario 6: G2 inválido [AT-14-04-06]
- Dado `g1` válido y `g2` fuera del subgrupo (HU-12-03, escenario 10)
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP` y `details.field` `g2`

### Escenario 7: Forma de la salida [AT-14-04-07]
- Dado cualquier par válido
- Entonces `coefficients` tiene 12 elementos, cada uno de 48 bytes y menor que `p`

## Definición de Done

- [ ] AT-14-04-01 a AT-14-04-07 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1 sin violaciones
