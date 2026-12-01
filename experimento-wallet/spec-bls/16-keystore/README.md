# Épica 16 — Archivo de claves

## Objetivo

Cifrar y descifrar claves secretas de validador en el archivo de claves de EIP-2335
(versión 4), con scrypt o PBKDF2-HMAC-SHA256 como KDF, SHA-256 como checksum y
AES-128-CTR como cifrado. AES se implementa con las tablas de `datos/constantes.json`.

## Historias de usuario

| HU | Título | Endpoint | AT-ids |
|---|---|---|---|
| HU-16-01 | Cifrado de un archivo de claves EIP-2335 | `POST /v1/keystore/encrypt` | 17 |
| HU-16-02 | Descifrado de un archivo de claves EIP-2335 | `POST /v1/keystore/decrypt` | 18 |

## Dependencias

- Épica 14: `SkToPk` para el campo `pubkey` (HU-14-01).
- Épica 15: sintaxis de ruta para el campo `path` (HU-15-01 RN-2).
- Datos: bloque `aes` de `datos/constantes.json` (`00-fundaciones/constantes-provistas.md`).

## Invariantes clave

- INV-B-5 (descifrar lo cifrado devuelve la clave).
- INV-B-1 con su única excepción: `salt`, `iv` y `uuid` aleatorios cuando la solicitud no
  los fija.
