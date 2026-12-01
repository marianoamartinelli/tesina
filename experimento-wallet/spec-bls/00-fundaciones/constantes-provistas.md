# Constantes provistas

Las tablas de constantes se entregan como dato, en el repositorio de trabajo; los
algoritmos que las usan no. Son dos archivos:

- `datos/constantes-bls.json`, descrito abajo;
- `datos/constantes.json`, cuyo bloque `aes` trae la S-box, la S-box inversa y Rcon de
  AES (FIPS 197) que usa la épica 16. Sus bloques `keccak_f1600` y `secp256k1` no se usan
  en esta spec.

No se entrega ninguna otra constante: lo que no está en estos archivos (las constantes de
protocolo de `estandares-y-parametros.md` §2, los DST, los coeficientes de Frobenius, el
exponente final del emparejamiento, constantes de raíces cuadradas) sale de la spec, de
los estándares o del cálculo.

## Codificación

| Clase | Forma | Ejemplo de forma |
|---|---|---|
| Elemento de GF(p) | `"0x"` + exactamente 96 dígitos hexadecimales en minúsculas (48 bytes big-endian) | `b1` |
| Elemento de GF(p²) | `{"c0": <GF(p)>, "c1": <GF(p)>}`, valor `c0 + c1·u` | `b2` |
| Otro entero positivo | `"0x"` + dígitos hexadecimales en minúsculas, sin ceros a la izquierda | `h1` |
| Entero negativo | `"-0x"` + dígitos hexadecimales en minúsculas, sin ceros a la izquierda | `chi` |
| Lista de coeficientes | Arreglo JSON en orden de grado creciente (índice 0 = término independiente) | `iso_x_num` |

Cada bloque tiene además un campo `descripcion` (una línea de texto) y el objeto raíz
otro.

## Bloque `bls12_381`

Fuente: `draft-irtf-cfrg-pairing-friendly-curves`, revisión 16, §4.2.1.

| Clave | Contenido | Nombre en la fuente |
|---|---|---|
| `p` | Característica del cuerpo base, como elemento de 96 dígitos | `p` |
| `r` | Orden de G1 y G2, `"0x"` + exactamente 64 dígitos | `r` |
| `chi` | Parámetro de la familia BLS, negativo | `chi` |
| `h1` | Cofactor de E(GF(p)) | `h` |
| `h2` | Cofactor de E'(GF(p²)) | `h'` |
| `b1` | Coeficiente `b` de E: y² = x³ + b, como elemento de GF(p) | `b` |
| `b2` | Coeficiente `b'` de E': y² = x³ + b', como elemento de GF(p²) | `b'` = 4·(u + 1) |
| `g1` | Generador de G1: `{"x": GF(p), "y": GF(p)}` | `BP = (x, y)` |
| `g2` | Generador de G2: `{"x": GF(p²), "y": GF(p²)}`, con `x.c0 = x'_0`, `x.c1 = x'_1`, `y.c0 = y'_0`, `y.c1 = y'_1` | `BP' = (x', y')` |

## Bloque `hash_to_curve_g2`

Fuente: RFC 9380, §8.8.2 (suite `BLS12381G2_XMD:SHA-256_SSWU_RO_`) y Apéndice E.3.

| Clave | Contenido | Nombre en la fuente |
|---|---|---|
| `z` | Constante de SSWU, elemento de GF(p²) | `Z = −(2 + I)` |
| `a_prima` | Coeficiente `A'` de la curva isógena E' | `A' = 240·I` |
| `b_prima` | Coeficiente `B'` de la curva isógena E' | `B' = 1012·(1 + I)` |
| `h_eff` | Escalar con que se limpia el cofactor | `h_eff` |
| `iso_x_num` | 4 elementos de GF(p²): `k_(1,0)`, `k_(1,1)`, `k_(1,2)`, `k_(1,3)` | numerador de `x` |
| `iso_x_den` | 2 elementos de GF(p²): `k_(2,0)`, `k_(2,1)`. El coeficiente de grado 2 vale 1 y no se incluye | denominador de `x` |
| `iso_y_num` | 4 elementos de GF(p²): `k_(3,0)` a `k_(3,3)` | numerador de `y` |
| `iso_y_den` | 3 elementos de GF(p²): `k_(4,0)`, `k_(4,1)`, `k_(4,2)`. El coeficiente de grado 3 vale 1 y no se incluye | denominador de `y` |

Los coeficientes de GF(p²) que la fuente escribe con un solo término (por ejemplo
`k_(1,1) = … * I` o `k_(1,3) = …`) llevan el otro coeficiente en cero.
