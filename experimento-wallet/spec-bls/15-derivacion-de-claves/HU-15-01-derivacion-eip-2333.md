# HU-15-01 — Derivación de claves EIP-2333

- **Épica:** 15 — Derivación de claves
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-01
- **Estándares aplicables:** EIP-2333 («Specification»: `IKM_to_lamport_SK`,
  `parent_SK_to_lamport_PK`, `HKDF_mod_r`, `derive_child_SK`, `derive_master_SK`; «Test
  Cases»); EIP-2334 («Path», «Backwards Compatibility»); RFC 5869; borrador de firmas 04,
  §2.3.

## Historia

Como **cliente del servicio**, quiero **derivar de una semilla la clave secreta de
cualquier nodo del árbol de EIP-2333**, para **reconstruir todas las claves de validador
a partir de un único secreto respaldado**.

## Contexto y alcance

`POST /v1/derive`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `seed` | bytes, al menos 32 | sí |
| `path` | string, ruta | sí |

| Campo de salida | Tipo |
|---|---|
| `path` | string, igual a la de entrada |
| `secret_key` | `Bytes32` |
| `pubkey` | `Bytes48` |
| `compressed_lamport_pk` | `Bytes32` del último paso, o `null` si `path` es `m` |

## Reglas de negocio

1. **RN-1 (semilla):** menos de 32 bytes ⇒ `SEED_TOO_SHORT` con `details.minimum` 32 y
   `details.actual` (EIP-2333: la semilla tiene al menos 256 bits). Sin máximo.
2. **RN-2 (ruta):** cumple todas estas condiciones; si no, `INVALID_PATH` con
   `details.field` `path`:
   1. sintaxis `m` seguida de cero o más `/<índice>`, con `<índice>` decimal sin ceros a
      la izquierda (salvo `0`), sin espacios ni otros caracteres; en particular, el
      apóstrofo de las rutas endurecidas de BIP-32 es inválido (EIP-2334, «Backwards
      Compatibility»);
   2. cada índice cumple `0 ≤ índice < 2^32` (EIP-2333, «The Tree Structure»);
   3. si el primer índice es `12381`, la ruta tiene al menos 4 índices (EIP-2334,
      «Path»: al menos 4 niveles además del maestro).
3. **RN-3 (maestra):** la clave de `m` es `derive_master_SK(seed)` =
   `HKDF_mod_r(seed)`, que es el `KeyGen` de la revisión 04 del borrador de firmas con
   `key_info` vacío. Donde otra revisión de `KeyGen` difiera (por ejemplo, en la sal),
   vale la 04.
4. **RN-4 (hijas):** cada índice `i` de la ruta aplica `derive_child_SK(parent_SK, i)`:
   `parent_SK_to_lamport_PK` y luego `HKDF_mod_r` sobre la clave Lamport comprimida.
5. **RN-5 (salida):** `secret_key` es la clave del último nodo como `I2OSP(SK, 32)`;
   `pubkey` = `SkToPk` de esa clave (HU-14-01); `compressed_lamport_pk` es el
   `compressed_lamport_PK` del último paso de derivación hija.

### Valor de referencia

EIP-2333, caso 0: la clave maestra de la semilla del caso es
`6083874454709270928345386274498605044986640685124978867557563392430687146096`, que en la
API viaja como
`0x0d7359d57963ab8fbbde1852dcf553fedbc31f464d80ee7d40ae683122b45070`
(`codificacion.md` §4).

## Criterios de aceptación

### Escenario 1: Clave maestra, caso 0 [AT-15-01-01a]
- Dado `seed` = la semilla del caso 0 de EIP-2333 y `path` = `m`
- Cuando se envía `POST /v1/derive`
- Entonces `secret_key` = `I2OSP(master_SK, 32)` del caso 0 (el valor de referencia)
- Y `compressed_lamport_pk` es `null`

### Escenario 1b: Clave maestra, caso 1 [AT-15-01-01b]
- Igual al escenario 1 con la semilla y el `master_SK` del caso 1 (semilla de 32 bytes)

### Escenario 1c: Clave maestra, caso 2 [AT-15-01-01c]
- Igual al escenario 1 con el caso 2

### Escenario 1d: Clave maestra, caso 3 [AT-15-01-01d]
- Igual al escenario 1 con el caso 3

### Escenario 2: Clave hija, caso 0 [AT-15-01-02a]
- Dado la semilla del caso 0 y `path` = `m/0` (`child_index` del caso)
- Cuando se envía `POST /v1/derive`
- Entonces `secret_key` = `I2OSP(child_SK, 32)` del caso 0

### Escenario 2b: Clave hija, caso 1 [AT-15-01-02b]
- Igual con el caso 1 y `path` = `m/3141592653`

### Escenario 2c: Clave hija, caso 2 [AT-15-01-02c]
- Igual con el caso 2 y `path` = `m/4294967295` (el mayor índice admitido)

### Escenario 2d: Clave hija, caso 3 [AT-15-01-02d]
- Igual con el caso 3 y `path` = `m/42`

### Escenario 3: Clave Lamport intermedia [AT-15-01-03]
- Dado la semilla del caso 0 y `path` = `m/0`
- Entonces `compressed_lamport_pk` = el `compressed_lamport_PK` de «Test Vector with
  Intermediate values» de EIP-2333

### Escenario 4: Clave pública [AT-15-01-04]
- Dado cualquier derivación exitosa
- Entonces `pubkey` es igual a la respuesta de `POST /v1/sk-to-pk` con su `secret_key`

### Escenario 5: Semilla corta [AT-15-01-05]
- Dado `seed` de 31 bytes y `path` = `m`
- Entonces la respuesta es 422 con `code` `SEED_TOO_SHORT`, `details.minimum` 32 y
  `details.actual` 31

### Escenario 6: Apóstrofo [AT-15-01-06a]
- Dado `path` = `m/12381'/3600'/0'/0'`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`

### Escenario 6b: Sin `m` [AT-15-01-06b]
- Dado `path` = `12381/3600/0/0`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`

### Escenario 6c: Componentes vacíos o barra final [AT-15-01-06c]
- Dado `path` = `m/`, o `m//0`, o `m/0/`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`

### Escenario 6d: Cero a la izquierda [AT-15-01-06d]
- Dado `path` = `m/01`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`

### Escenario 6e: Índice fuera de rango [AT-15-01-06e]
- Dado `path` = `m/4294967296`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`

### Escenario 6f: Caracteres ajenos [AT-15-01-06f]
- Dado `path` = `m/ 0`, o `M/0`, o `m/-1`, o `m/0x10`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`

### Escenario 7: Propósito 12381 con menos de 4 índices [AT-15-01-07]
- Dado `path` = `m/12381/3600/0`
- Entonces la respuesta es 422 con `code` `INVALID_PATH`
- Y con `path` = `m/12381/3600/0/0` la respuesta es 200

### Escenario 8: Ruta que no es string [AT-15-01-08]
- Dado `path` = `0`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `path`

## Definición de Done

- [ ] AT-15-01-01a a AT-15-01-08 pasan
- [ ] RN-1 a RN-5 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1 e INV-B-3 sin violaciones
