# Épica 14 — Firmas BLS

## Objetivo

Las operaciones de firma de Ethereum: esquema con prueba de posesión del borrador de
firmas, revisión 04, ciphersuite `BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_`, claves
públicas en G1 y firmas en G2. Incluye el emparejamiento como operación propia, para
poder medirlo separado de la verificación.

## Historias de usuario

| HU | Título | Endpoints | AT-ids |
|---|---|---|---|
| HU-14-01 | Clave pública y validación de claves públicas | `POST /v1/sk-to-pk`, `POST /v1/key-validate` | 14 |
| HU-14-02 | Firma | `POST /v1/sign` | 8 |
| HU-14-03 | Agregación de firmas | `POST /v1/aggregate` | 13 |
| HU-14-04 | Emparejamiento | `POST /v1/pairing` | 8 |
| HU-14-05 | Verificación de una firma | `POST /v1/verify` | 15 |
| HU-14-06 | Verificación agregada sobre un mismo mensaje | `POST /v1/fast-aggregate-verify` | 10 |
| HU-14-07 | Verificación agregada sobre mensajes distintos | `POST /v1/aggregate-verify` | 9 |
| HU-14-08 | Verificación por lotes | `POST /v1/batch-verify` | 7 |

Orden de dependencia: HU-14-01 → HU-14-02 → HU-14-03; HU-14-04; HU-14-05 (usa
HU-14-01, HU-14-02 y HU-14-04) → HU-14-06, HU-14-07, HU-14-08.

## Dependencias

- Épica 12: decodificación y codificación de puntos.
- Épica 13: `hash_to_curve` a G2 con el DST de la ciphersuite (HU-13-02).
- Las épicas 15 y 17 usan `SkToPk`, `Sign` y `Verify`.

## Invariantes clave

- INV-B-3 (toda clave pública y toda firma emitidas pertenecen a su grupo).
- INV-B-4 (coherencia entre firma, agregación y verificaciones).
- Los endpoints de verificación responden `valid: false`, no un error, ante valores
  inválidos (`00-fundaciones/modelo-de-errores.md` §2).
