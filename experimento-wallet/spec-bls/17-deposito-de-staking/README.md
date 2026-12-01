# Épica 17 — Depósito de staking

## Objetivo

Armar y verificar la firma de un depósito de staking de Ethereum: serialización SSZ y
raíces de los contenedores del depósito, dominio y raíz de firma, credenciales de retiro,
firma del `DepositMessage` y verificación con la regla de `apply_deposit`.

## Historias de usuario

| HU | Título | Endpoints | AT-ids |
|---|---|---|---|
| HU-17-01 | Serialización SSZ y `hash_tree_root` | `POST /v1/ssz/serialize`, `POST /v1/ssz/deserialize` | 19 |
| HU-17-02 | Dominio y raíz de firma | `POST /v1/compute-domain`, `POST /v1/compute-signing-root` | 8 |
| HU-17-03 | Credenciales de retiro | `POST /v1/withdrawal-credentials` | 7 |
| HU-17-04 | Firma del depósito | `POST /v1/deposit/sign` | 12 |
| HU-17-05 | Verificación de la firma de un depósito | `POST /v1/deposit/verify` | 9 |

HU-17-01 no depende de ninguna otra épica: SSZ es independiente de la curva. Por eso
puede implementarse en cualquier momento, aunque es la base de HU-17-02 a HU-17-05.

## Dependencias

- Épica 14: `SkToPk`, `Sign`, `Verify`.
- Épica 12: decodificación de claves públicas (HU-17-03).
- Fuera de alcance: prueba de Merkle del depósito, estado de la beacon chain, envío al
  contrato.

## Invariantes clave

- INV-B-4 (todo depósito firmado por el servicio verifica).
- INV-B-5 (ida y vuelta de SSZ).
