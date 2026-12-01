# Épica 15 — Derivación de claves

## Objetivo

Derivar claves de validador de forma determinista a partir de una semilla, según
EIP-2333 (árbol de claves con respaldo Lamport) y EIP-2334 (rutas). La semilla se recibe
como bytes; su origen (por ejemplo, un mnemónico) queda fuera de alcance.

## Historias de usuario

| HU | Título | Endpoint | AT-ids |
|---|---|---|---|
| HU-15-01 | Derivación de claves EIP-2333 | `POST /v1/derive` | 19 |
| HU-15-02 | Claves de validador EIP-2334 | `POST /v1/validator-keys` | 7 |

## Dependencias

- Épica 14: `SkToPk` (HU-14-01) para la clave pública de cada nodo.
- La épica 16 usa la sintaxis de ruta de HU-15-01 RN-2 para el campo `path` del archivo
  de claves; la épica 17 firma depósitos con estas claves.

## Invariantes clave

- INV-B-1 (determinismo: la misma semilla y ruta dan siempre la misma clave).
- INV-B-3 (toda clave pública emitida pasa `KeyValidate`).
