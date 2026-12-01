# Épica 13 — Hash to curve

## Objetivo

Mapear un mensaje arbitrario a un punto de G2 con la suite
`BLS12381G2_XMD:SHA-256_SSWU_RO_` de RFC 9380, que es el `hash_to_point` de las firmas de
Ethereum. Se expone en dos pasos para poder medir cada uno: la expansión del mensaje y el
mapeo completo con sus valores intermedios.

## Historias de usuario

| HU | Título | Endpoint | AT-ids |
|---|---|---|---|
| HU-13-01 | `expand_message_xmd` con SHA-256 | `POST /v1/expand-message-xmd` | 11 |
| HU-13-02 | `hash_to_curve` a G2 | `POST /v1/hash-to-g2` | 12 |

## Dependencias

- Épica 12: decodificación y codificación de puntos de G2 (HU-12-03, HU-12-04).
- Datos: `datos/constantes-bls.json`, bloques `bls12_381` y `hash_to_curve_g2`.
- La épica 14 depende de HU-13-02 (firma y verificación).

## Invariantes clave

- INV-B-1 (determinismo), INV-B-2 (codificación canónica de `compressed`) e INV-B-3
  (`point` pertenece a G2).
