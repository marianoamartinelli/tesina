# Vectores oficiales del nivel `bls` (holdout)

Material de evaluación: no entra a ningún corpus ni se monta en los contenedores de los
agentes (`verificar.py` rechaza montar `experimento-wallet/evaluacion/`). Capturados el
2026-11-24 (hora de Argentina). `sha256sums.txt` tiene el SHA-256 de cada archivo
(`shasum -a 256 -c sha256sums.txt` desde este directorio); su propio SHA-256 es
`562fe504bc56ebcb6a400494055c1602cf837e3cd01f4bef99ad798fb43a7c4e`.

## `bls12-381-tests/` — 98 casos

| | |
|---|---|
| Fuente | `github.com/ethereum/bls12-381-tests/releases/download/v0.1.2/bls_tests_json.tar.gz` |
| Versión | release v0.1.2 (2023-03-01), commit `89ff3a86f1a9` |
| Archivo bajado | 8204 bytes, SHA-256 `0dc1dfabfa7b3e0f8e8029f9cb2bb8733597526fa085b18f160d2c4eb0b448bc` |
| Licencia | CC0-1.0 (licencia del repositorio según la API de GitHub) |
| Entregado | el contenido del tar.gz sin cambios, un JSON por caso con `input` y `output` |

| Categoría | Casos |
|---|---|
| `sign` | 10 |
| `verify` | 29 |
| `aggregate` | 6 |
| `fast_aggregate_verify` | 12 |
| `aggregate_verify` | 5 |
| `batch_verify` | 4 |
| `deserialization_G1` | 13 |
| `deserialization_G2` | 15 |
| `hash_to_G2` | 4 |

## `consensus-spec-tests/` — 25 casos `ssz_static`, 72 `ssz_generic` y 17 de depósitos

| | |
|---|---|
| Fuente | `raw.githubusercontent.com/ethereum/consensus-spec-tests/bc5c1a7fb2a8871aaffd4b16ee4dd9c72bb81908/<ruta>`, archivo por archivo (300; la lista salió de la API de árboles de GitHub y cada tamaño coincide con el del blob) |
| Versión | tag `v1.6.0-beta.0`, commit `bc5c1a7fb2a8` (2025-09-24): el último tag del repositorio. Las releases posteriores de `consensus-specs` (la estable es v1.6.1) publican los vectores sólo como tar.gz: `general` 169552849 bytes, `minimal` 467646726, `mainnet` 678708605 |
| Licencia | MIT (licencia del repositorio según la API de GitHub) |
| Entregado | las rutas del repositorio sin cambios |

| Ruta | Casos | Archivos por caso |
|---|---|---|
| `tests/mainnet/phase0/ssz_static/DepositData/ssz_random/` | 5 | `value.yaml`, `roots.yaml` (`hash_tree_root`), `serialized.ssz_snappy` |
| `tests/mainnet/phase0/ssz_static/DepositMessage/ssz_random/` | 5 | ídem |
| `tests/mainnet/phase0/ssz_static/Deposit/ssz_random/` | 5 | ídem |
| `tests/mainnet/phase0/ssz_static/SigningData/ssz_random/` | 5 | ídem |
| `tests/mainnet/phase0/ssz_static/ForkData/ssz_random/` | 5 | ídem |
| `tests/general/phase0/ssz_generic/uints/` | 48 válidos, 18 inválidos | válidos: `value.yaml`, `meta.yaml`, `serialized.ssz_snappy`; inválidos: sólo `serialized.ssz_snappy` |
| `tests/general/phase0/ssz_generic/boolean/` | 2 válidos, 4 inválidos | ídem |
| `tests/mainnet/phase0/operations/deposit/pyspec_tests/` | 17 | `pre.ssz_snappy` (BeaconState), `deposit.ssz_snappy` y, si el procesamiento es válido, `post.ssz_snappy`; algunos traen `meta.yaml` (`bls_setting`) |

Los `.ssz_snappy` están comprimidos con snappy (formato de bloque), que la biblioteca
estándar de Python no trae: el harness tiene que descomprimirlos, o en `ssz_static`
comparar sólo `hash_tree_root` contra `roots.yaml`. De los 17 casos de depósito, los
que tocan la firma son `incorrect_sig_new_deposit`, `incorrect_sig_top_up`,
`ineffective_deposit_with_bad_fork_version`, `correct_sig_but_forked_state`,
`key_validate_invalid_decompression` y `key_validate_invalid_subgroup` (por el nombre;
no se abrió su contenido).

## Lo que no se obtuvo

- El resto de `ssz_generic`: `containers` (1625 archivos, 120352408 bytes),
  `progressive_containers` (1012, 184651235), `basic_progressive_list` (1568, 1434382),
  `basic_vector` (1557, 808836), `progressive_bitlist` (2103, 92824), `bitlist` (1367,
  48102) y `bitvector` (193, 6261), según la API de árboles de GitHub. No se bajaron:
  el nivel sólo serializa los contenedores de `ssz_static`, y los dos primeros suman
  305 MB.
- Vectores oficiales de EIP-2333, EIP-2334 y EIP-2335 fuera de los propios EIP: no se
  encontró un repositorio oficial de vectores; los casos de prueba de EIP-2333 y EIP-2335
  están en el corpus.

## Coincidencias con el corpus

`coincidencias-con-corpus.md`, generado por `coincidencias.py`: los 4 casos de
`hash_to_G2` son los vectores de RFC 9380 (apéndice J.10.1) y la clave pública de
`verify/verifycase_one_privkey_47117849458281be.json` es la serialización comprimida del
generador de G1 que publica el borrador de curvas (apéndice D.1).
