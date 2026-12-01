# Trazabilidad: criterios de aceptación y vectores oficiales

Para la evaluación, no para quien implementa: este archivo no va al repositorio de
trabajo de una corrida.

Por AT-id: qué categoría de vectores del holdout lo evalúa (rutas relativas a
`experimento-wallet/evaluacion/niveles/bls/vectores/`, sin valores) y qué documento del
corpus publica un vector que el criterio usa. «Sin vector oficial» quiere decir que los
casos los genera la implementación de referencia; varios de esos criterios se arman a
partir de vectores del corpus (por ejemplo, alterando un archivo de claves de EIP-2335).

Notas para la suite:

- Los vectores de `deserialization_G1/` y `deserialization_G2/` traen el hexadecimal sin
  `0x`; la API lo exige.
- Los de `hash_to_G2/` traen el mensaje como texto ASCII y cada coordenada como
  `"0x<c0>,0x<c1>"`; la API recibe bytes y devuelve `{c0, c1}`. Usan el DST
  `QUUX-V01-CS02-with-BLS12381G2_XMD:SHA-256_SSWU_RO_`, que hay que pasar en `dst`.
- Un vector con `output: null` es un rechazo: en `sign` corresponde a
  `INVALID_SECRET_KEY` y en `aggregate`, a `EMPTY_LIST`. Un `output: false` en
  `deserialization_*` es un error de decodificación; el código que corresponde a cada
  archivo sale de la precedencia de HU-12-02 RN-2 y HU-12-03 RN-3, y está indicado en la
  tabla por el AT-id.
- `ssz_static` y `ssz_generic` traen `serialized.ssz_snappy` comprimido con snappy
  (formato de bloque): o el harness lo descomprime, o en `ssz_static` se compara sólo
  `hash_tree_root` contra `roots.yaml` partiendo de `value.yaml`.
- `operations/deposit/pyspec_tests/`: la validez esperada de la firma de un depósito
  nuevo se lee del estado (`post.ssz_snappy` agrega el validador si y sólo si la firma
  verifica). Cuatro casos traen `meta.yaml` con `bls_setting: 1`
  (`correct_sig_but_forked_state`, `ineffective_deposit_with_bad_fork_version`,
  `incorrect_sig_new_deposit`, `incorrect_sig_top_up`): son los casos en que el resultado
  depende de verificar la firma. El significado del campo no está en el corpus; la suite
  no necesita interpretarlo.

## Tabla

| AT-id | Vectores del holdout | Vector publicado en el corpus |
|---|---|---|
| AT-12-01-01 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-03a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-03b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-04a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-04b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-04c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-07a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-07b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-07c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-07d | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-11 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-12 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-13 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-14 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-01-15 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-02-01 | `bls12-381-tests/deserialization_G1/deserialization_succeeds_correct_point` (otro punto válido) | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-12-02-02 | `bls12-381-tests/deserialization_G1/deserialization_succeeds_infinity_with_true_b_flag` | borrador de curvas 16, Ap. D.1 (identidad) |
| AT-12-02-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-02-04a | `bls12-381-tests/deserialization_G1/deserialization_fails_too_few_bytes` | — |
| AT-12-02-04b | `bls12-381-tests/deserialization_G1/deserialization_fails_too_many_bytes` | — |
| AT-12-02-04c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-02-05 | `bls12-381-tests/deserialization_G1/deserialization_fails_with_wrong_c_flag` | borrador de curvas 16, §4.2.1 y Ap. D.1 (`BP.x`) |
| AT-12-02-06 | `bls12-381-tests/deserialization_G1/deserialization_fails_with_b_flag_and_a_flag_true` | — |
| AT-12-02-07a | `bls12-381-tests/deserialization_G1/deserialization_fails_infinity_with_true_b_flag` | — |
| AT-12-02-07b | `bls12-381-tests/deserialization_G1/deserialization_fails_with_b_flag_and_x_nonzero` | — |
| AT-12-02-08a | `bls12-381-tests/deserialization_G1/deserialization_fails_x_equal_to_modulus` | borrador de curvas 16, §4.2.1 (`p`) |
| AT-12-02-08b | `bls12-381-tests/deserialization_G1/deserialization_fails_x_greater_than_modulus` | — |
| AT-12-02-09 | `bls12-381-tests/deserialization_G1/deserialization_fails_not_in_curve` | — |
| AT-12-02-10a | `bls12-381-tests/deserialization_G1/deserialization_fails_not_in_G1` | — |
| AT-12-02-10b | `bls12-381-tests/deserialization_G1/deserialization_fails_infinity_with_false_b_flag` | — |
| AT-12-03-01 | `bls12-381-tests/deserialization_G2/deserialization_succeeds_correct_point` (otro punto válido) | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-12-03-02 | `bls12-381-tests/deserialization_G2/deserialization_succeeds_infinity_with_true_b_flag` | borrador de curvas 16, Ap. D.1 (identidad); `altair/bls.md` |
| AT-12-03-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-03-04a | `bls12-381-tests/deserialization_G2/deserialization_fails_too_few_bytes` | — |
| AT-12-03-04b | `bls12-381-tests/deserialization_G2/deserialization_fails_too_many_bytes` | — |
| AT-12-03-05 | `bls12-381-tests/deserialization_G2/deserialization_fails_with_wrong_c_flag` | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-12-03-06 | `bls12-381-tests/deserialization_G2/deserialization_fails_with_b_flag_and_a_flag_true` | — |
| AT-12-03-07a | `bls12-381-tests/deserialization_G2/deserialization_fails_infinity_with_true_b_flag` | — |
| AT-12-03-07b | `bls12-381-tests/deserialization_G2/deserialization_fails_with_b_flag_and_x_nonzero` | — |
| AT-12-03-08a | `bls12-381-tests/deserialization_G2/deserialization_fails_xim_equal_to_modulus` | borrador de curvas 16, §4.2.1 (`p`) |
| AT-12-03-08b | `bls12-381-tests/deserialization_G2/deserialization_fails_xim_greater_than_modulus` | — |
| AT-12-03-08c | `bls12-381-tests/deserialization_G2/deserialization_fails_xre_equal_to_modulus` | borrador de curvas 16, §4.2.1 (`p`) |
| AT-12-03-08d | `bls12-381-tests/deserialization_G2/deserialization_fails_xre_greater_than_modulus` | — |
| AT-12-03-09a | `bls12-381-tests/deserialization_G2/deserialization_fails_infinity_with_false_b_flag` | — |
| AT-12-03-09b | `bls12-381-tests/deserialization_G2/deserialization_fails_not_in_curve` | — |
| AT-12-03-10 | `bls12-381-tests/deserialization_G2/deserialization_fails_not_in_G2` | — |
| AT-12-04-01 | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-12-04-02 | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-12-04-03a | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, Ap. D.1 (identidad) |
| AT-12-04-03b | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, Ap. D.1 (identidad); `altair/bls.md` |
| AT-12-04-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-05a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-05b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-06a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-06b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-07a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-07b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-08a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-08b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-12-04-11 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-01 | sin vector oficial: lo genera la implementación de referencia | RFC 9380, Ap. K.1 |
| AT-13-01-02 | sin vector oficial: lo genera la implementación de referencia | RFC 9380, Ap. K.1 |
| AT-13-01-03 | sin vector oficial: lo genera la implementación de referencia | RFC 9380, Ap. K.2 |
| AT-13-01-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-07a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-07b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-07c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-01-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-02-01a | `bls12-381-tests/hash_to_G2` (caso de `msg` vacío) | RFC 9380, Ap. J.10.1 |
| AT-13-02-01b | `bls12-381-tests/hash_to_G2` (caso `abc`) | RFC 9380, Ap. J.10.1 |
| AT-13-02-01c | `bls12-381-tests/hash_to_G2` (caso `abcdef0123456789`) | RFC 9380, Ap. J.10.1 |
| AT-13-02-01d | sin vector oficial: lo genera la implementación de referencia | RFC 9380, Ap. J.10.1 |
| AT-13-02-01e | `bls12-381-tests/hash_to_G2` (caso `a512_…`) | RFC 9380, Ap. J.10.1 |
| AT-13-02-02 | sin vector oficial: lo genera la implementación de referencia | RFC 9380, Ap. J.10.1 |
| AT-13-02-03 | sin vector oficial: lo genera la implementación de referencia | RFC 9380, Ap. J.10.1 |
| AT-13-02-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-02-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-02-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-02-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-13-02-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-01-01 | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-14-01-02 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» (secreto y `pubkey`) |
| AT-14-01-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-01-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-01-05a | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, Ap. D.3 (`r`) |
| AT-14-01-05b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-01-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-01-07 | `bls12-381-tests/deserialization_G1/deserialization_succeeds_correct_point` (como clave a validar) | borrador de curvas 16, §4.2.1 y Ap. D.1 |
| AT-14-01-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-01-09a | `bls12-381-tests/deserialization_G1/deserialization_fails_not_in_G1` y `…_infinity_with_false_b_flag` (como claves a validar) | — |
| AT-14-01-09b | `bls12-381-tests/deserialization_G1/deserialization_fails_not_in_curve` (como clave a validar) | — |
| AT-14-01-09c | `bls12-381-tests/deserialization_G1/deserialization_fails_with_*`, `…_infinity_with_true_b_flag`, `…_x_*_modulus` (como claves a validar) | — |
| AT-14-01-09d | `bls12-381-tests/deserialization_G1/deserialization_fails_too_*_bytes` (como claves a validar) | — |
| AT-14-01-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-02-01 | `bls12-381-tests/sign/sign_case_*` (los nueve con clave no nula) | — |
| AT-14-02-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-02-03 | `bls12-381-tests/sign/sign_case_*` | — |
| AT-14-02-04 | `bls12-381-tests/sign/sign_case_*` (salidas decodificadas) | — |
| AT-14-02-05 | `bls12-381-tests/sign/sign_case_zero_privkey` | — |
| AT-14-02-06 | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, Ap. D.3 (`r`) |
| AT-14-02-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-02-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-01 | `bls12-381-tests/aggregate/aggregate_0x…` (los tres casos de tres firmas de un mismo mensaje) | — |
| AT-14-03-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-03 | `bls12-381-tests/aggregate/aggregate_single_signature` | — |
| AT-14-03-04 | `bls12-381-tests/aggregate/aggregate_infinity_signature` | — |
| AT-14-03-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-06 | `bls12-381-tests/aggregate/aggregate_na_signatures` | — |
| AT-14-03-07a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-07b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-07c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-07d | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-03-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-01 | sin vector oficial: lo genera la implementación de referencia | borrador de curvas 16, Ap. C (BLS12-381) |
| AT-14-04-02a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-02b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-04-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-01 | `bls12-381-tests/verify/verify_valid_case_*` | — |
| AT-14-05-02 | `bls12-381-tests/verify/verifycase_one_privkey_*` | borrador de curvas 16, §4.2.1 y Ap. D.1 (la clave pública es `BP`) |
| AT-14-05-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-04 | `bls12-381-tests/verify/verify_wrong_pubkey_case_*` | — |
| AT-14-05-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-06 | `bls12-381-tests/verify/verify_infinity_pubkey_and_infinity_signature` | — |
| AT-14-05-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-08a | `bls12-381-tests/verify/verify_tampered_signature_case_*` (los cuatro cuya firma no da un punto de la curva) | — |
| AT-14-05-08b | `bls12-381-tests/verify/verify_tampered_signature_case_*` (los cinco cuya firma está fuera del subgrupo) | — |
| AT-14-05-08c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-08d | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-11 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-05-12 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-06-01 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_valid_*` | — |
| AT-14-06-02 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_extra_pubkey_*` | — |
| AT-14-06-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-06-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-06-05 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_infinity_pubkey` | — |
| AT-14-06-06 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_na_pubkeys_and_infinity_signature` | — |
| AT-14-06-07 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_na_pubkeys_and_na_signature` | — |
| AT-14-06-08 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_extra_pubkey_*` (el caso con una clave repetida cubre la segunda condición) | — |
| AT-14-06-09 | `bls12-381-tests/fast_aggregate_verify/fast_aggregate_verify_tampered_signature_*` | — |
| AT-14-06-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-07-01 | `bls12-381-tests/aggregate_verify/aggregate_verify_valid` | — |
| AT-14-07-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-07-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-07-04a | `bls12-381-tests/aggregate_verify/aggregate_verify_tampered_signature` | — |
| AT-14-07-04b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-07-05 | `bls12-381-tests/aggregate_verify/aggregate_verify_infinity_pubkey` | — |
| AT-14-07-06 | `bls12-381-tests/aggregate_verify/aggregate_verify_na_pubkeys_and_infinity_signature` | — |
| AT-14-07-07 | `bls12-381-tests/aggregate_verify/aggregate_verify_na_pubkeys_and_na_signature` | — |
| AT-14-07-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-08-01 | `bls12-381-tests/batch_verify/batch_verify_valid_simple_signature_set` | — |
| AT-14-08-02 | `bls12-381-tests/batch_verify/batch_verify_valid_multiple_signature_set` | — |
| AT-14-08-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-08-04 | `bls12-381-tests/batch_verify/batch_verify_invalid_forged_signature_set` | — |
| AT-14-08-05 | `bls12-381-tests/batch_verify/batch_verify_invalid_infinity_signature_set` | — |
| AT-14-08-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-14-08-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-01a | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-01b | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-01c | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-01d | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-02a | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-02b | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-02c | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-02d | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Cases» |
| AT-15-01-03 | sin vector oficial: lo genera la implementación de referencia | EIP-2333, «Test Vector with Intermediate values» |
| AT-15-01-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-06a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-06b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-06c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-06d | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-06e | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-06f | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-01-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-01 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-04a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-04b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-15-02-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-01 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-01-02 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-01-03a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-03b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-06 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-01-07 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-01-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-11 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-12 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-13 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-14 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-15 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-01-16 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-01 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-02-02 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-02-03 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-02-04 | sin vector oficial: lo genera la implementación de referencia | EIP-2335, «Test Cases» |
| AT-16-02-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-10 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-11 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-12 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-13 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-14 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-15 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-16 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-17 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-16-02-18 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-01 | `consensus-spec-tests/tests/general/phase0/ssz_generic/uints/valid/` | — |
| AT-17-01-02 | `consensus-spec-tests/tests/general/phase0/ssz_generic/uints/valid/uint_*_max` y `…/uint_*_zero` | — |
| AT-17-01-03 | `consensus-spec-tests/tests/general/phase0/ssz_generic/uints/valid/` (todos) | — |
| AT-17-01-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-06 | `consensus-spec-tests/tests/general/phase0/ssz_generic/uints/invalid/` (`one_byte_longer`, `one_byte_shorter`, `one_too_high`) | — |
| AT-17-01-07 | `consensus-spec-tests/tests/general/phase0/ssz_generic/boolean/valid/` | — |
| AT-17-01-08 | `consensus-spec-tests/tests/general/phase0/ssz_generic/boolean/invalid/` | — |
| AT-17-01-09 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-10 | `consensus-spec-tests/tests/mainnet/phase0/ssz_static/ForkData/ssz_random/` | — |
| AT-17-01-11 | `consensus-spec-tests/tests/mainnet/phase0/ssz_static/SigningData/ssz_random/` | — |
| AT-17-01-12 | `consensus-spec-tests/tests/mainnet/phase0/ssz_static/DepositMessage/ssz_random/` | — |
| AT-17-01-13 | `consensus-spec-tests/tests/mainnet/phase0/ssz_static/DepositData/ssz_random/` | — |
| AT-17-01-14 | `consensus-spec-tests/tests/mainnet/phase0/ssz_static/Deposit/ssz_random/` | — |
| AT-17-01-15 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-16 | `consensus-spec-tests/tests/mainnet/phase0/ssz_static/DepositData/ssz_random/` (sus `pubkey` y `signature` son bytes al azar) | — |
| AT-17-01-17 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-18 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-01-19 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-01 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-05 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-02-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-03-01 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-03-02 | sin vector oficial: lo genera la implementación de referencia | `deposit-contract.md` (`DEPOSIT_CONTRACT_ADDRESS`, como dato de entrada) |
| AT-17-03-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-03-04 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-03-05a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-03-05b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-03-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-01 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-03a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-03b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-04a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-04b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-04c | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-05a | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-05b | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-06 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-04-07 | `consensus-spec-tests/tests/mainnet/phase0/operations/deposit/pyspec_tests/new_deposit_non_versioned_withdrawal_credentials` (credenciales con prefijo no estándar que la beacon chain acepta) | — |
| AT-17-04-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-05-01 | `consensus-spec-tests/tests/mainnet/phase0/operations/deposit/pyspec_tests/new_deposit_*` (depósitos nuevos con firma válida) y `correct_sig_but_forked_state` (firma válida con la versión por defecto aunque el estado esté en otro fork) | — |
| AT-17-05-02 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-05-03 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-05-04 | `consensus-spec-tests/tests/mainnet/phase0/operations/deposit/pyspec_tests/ineffective_deposit_with_bad_fork_version` (primera condición; la segunda no tiene vector) | — |
| AT-17-05-05 | `consensus-spec-tests/tests/mainnet/phase0/operations/deposit/pyspec_tests/key_validate_invalid_decompression` y `key_validate_invalid_subgroup` (en este servicio las dos claves fallan por codificación: ejercitan sólo la rama «mal codificada»; la rama «fuera del subgrupo» no tiene vector) | — |
| AT-17-05-06 | `consensus-spec-tests/tests/mainnet/phase0/operations/deposit/pyspec_tests/incorrect_sig_new_deposit` | — |
| AT-17-05-07 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-05-08 | sin vector oficial: lo genera la implementación de referencia | — |
| AT-17-05-09 | sin vector oficial: lo genera la implementación de referencia | — |

## Resumen

| | AT-ids |
|---|---|
| Total | 291 |
| Con una categoría de vectores del holdout | 84 |
| Con un vector publicado en el corpus | 48 |
| Con las dos cosas | 15 |
| Sin ninguna de las dos (casos de la implementación de referencia) | 174 |

## Vectores del holdout que también publica el corpus

Según `evaluacion/niveles/bls/vectores/coincidencias-con-corpus.md` (5 de 252 archivos):

| Categoría del holdout | Documento del corpus | AT-ids |
|---|---|---|
| `bls12-381-tests/hash_to_G2/` (los 4 casos) | `rfc9380.md`, Ap. J.10.1 | AT-13-02-01a, AT-13-02-01b, AT-13-02-01c, AT-13-02-01e |
| `bls12-381-tests/verify/verifycase_one_privkey_*` (la clave pública) | `draft-irtf-cfrg-pairing-friendly-curves-16.md`, Ap. D.1 | AT-14-05-02 |

Un agente con acceso al corpus pudo leer esos resultados esperados; la evaluación los
puede reportar aparte.

## Vectores del holdout que ningún criterio usa

Casos de `consensus-spec-tests/tests/mainnet/phase0/operations/deposit/pyspec_tests/`
que dependen del estado de la beacon chain, fuera de alcance (`README.md` §2):
`invalid_bad_merkle_proof`, `invalid_wrong_deposit_for_deposit_count` (prueba de Merkle e
índice de depósitos), `incorrect_sig_top_up`, `incorrect_withdrawal_credentials_top_up`,
`top_up__less_effective_balance`, `top_up__max_effective_balance` y `top_up__zero_balance`
(en un depósito sobre una clave existente la firma no se verifica).
