# HU-17-04 — Firma del depósito

- **Épica:** 17 — Depósito de staking
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-01, HU-14-02, HU-17-01, HU-17-02
- **Estándares aplicables:** `validator.md` («Submit deposit»); `beacon-chain.md`
  (`DepositMessage`, `DepositData`, `DOMAIN_DEPOSIT`, `GENESIS_FORK_VERSION`,
  `MIN_DEPOSIT_AMOUNT`); `deposit-contract.md` («Deposit amount», «Withdrawal
  credentials»).

## Historia

Como **cliente del servicio**, quiero **obtener los datos firmados de un depósito de
staking a partir de la clave del validador, sus credenciales de retiro y el monto**, para
**enviarlos al contrato de depósito y dar de alta el validador**.

## Contexto y alcance

`POST /v1/deposit/sign`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `secret_key` | `Bytes32` | sí |
| `withdrawal_credentials` | `Bytes32` | sí |
| `amount` | cadena decimal, Gwei (`uint64`) | sí |
| `fork_version` | `Bytes4` | no; por defecto `GENESIS_FORK_VERSION` (`0x00000000`) |

| Campo de salida | Tipo |
|---|---|
| `deposit_data` | objeto `DepositData`: `pubkey`, `withdrawal_credentials`, `amount`, `signature` |
| `deposit_message_root` | `Bytes32` |
| `domain` | `Bytes32` |
| `signing_root` | `Bytes32` |
| `deposit_data_root` | `Bytes32` |

## Reglas de negocio

1. **RN-1 (procedimiento):** el de `validator.md`, «Submit deposit»: `pubkey` =
   `SkToPk(secret_key)`; `deposit_message` = `DepositMessage(pubkey,
   withdrawal_credentials, amount)`; `domain` = `compute_domain(DOMAIN_DEPOSIT,
   fork_version)` con `genesis_validators_root` en cero; `signing_root` =
   `compute_signing_root(deposit_message, domain)`; `signature` =
   `Sign(secret_key, signing_root)`; `deposit_message_root` =
   `hash_tree_root(deposit_message)`; `deposit_data_root` =
   `hash_tree_root(deposit_data)`.
2. **RN-2 (versión de fork):** los depósitos se firman con `GENESIS_FORK_VERSION`
   (`validator.md`). El campo `fork_version` existe para redes cuyo génesis tiene otra
   versión; por defecto vale la de mainnet.
3. **RN-3 (monto):** `amount` es una cadena decimal de `uint64`; mal formada o mayor que
   `2^64 − 1` ⇒ `VALIDATION_ERROR`; menor que `MIN_DEPOSIT_AMOUNT` (`1000000000`) ⇒
   `DEPOSIT_AMOUNT_TOO_LOW` con `details.minimum` `"1000000000"` y `details.actual`. No
   hay máximo además del de `uint64`. Las dos comprobaciones son del campo `amount`
   (pasos 3.3 y 3.5 de `modelo-de-errores.md` §4), así que van antes que cualquier
   validación de `fork_version`.
4. **RN-4 (credenciales):** `withdrawal_credentials` no se valida más allá de su
   longitud: el contrato de depósito no la valida y admite prefijos nuevos
   (`deposit-contract.md`, «Withdrawal credentials»).
5. **RN-5 (clave secreta):** HU-14-01 RN-1.

## Criterios de aceptación

### Escenario 1: Coherencia del depósito [AT-17-04-01]
- Dado `sk` válida, `withdrawal_credentials` `wc`, `amount` = `"32000000000"` y sin
  `fork_version`
- Cuando se envía `POST /v1/deposit/sign`
- Entonces `deposit_data.pubkey` = `sk-to-pk(sk)`; `domain` = `compute-domain` con
  `domain_type` `0x03000000`; `deposit_message_root` y `signing_root` son los de
  `compute-signing-root` con el `DepositMessage` y ese dominio; `deposit_data.signature`
  = `sign(sk, signing_root)`; `deposit_data_root` es el `hash_tree_root` de
  `deposit_data` según HU-17-01

### Escenario 2: El depósito verifica [AT-17-04-02]
- Dado la salida del escenario 1
- Cuando `deposit_data` se envía a `POST /v1/deposit/verify` sin `fork_version`
- Entonces `valid` es `true`

### Escenario 3: Monto mínimo [AT-17-04-03a]
- Dado `amount` = `"1000000000"`
- Entonces la respuesta es 200

### Escenario 3b: Monto menor que el mínimo [AT-17-04-03b]
- Dado `amount` = `"999999999"`
- Entonces la respuesta es 422 con `code` `DEPOSIT_AMOUNT_TOO_LOW`,
  `details.minimum` `"1000000000"` y `details.actual` `"999999999"`

### Escenario 4: Monto máximo de `uint64` [AT-17-04-04a]
- Dado `amount` = la cadena decimal de `2^64 − 1`
- Entonces la respuesta es 200

### Escenario 4b: Monto mayor que `uint64` [AT-17-04-04b]
- Dado `amount` = la cadena decimal de `2^64`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `amount`

### Escenario 4c: Monto como número JSON [AT-17-04-04c]
- Dado `amount` = el número JSON `32000000000`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `amount`

### Escenario 5: Versión de fork por defecto [AT-17-04-05a]
- Dado los datos del escenario 1 con `fork_version` = `0x00000000`
- Entonces la respuesta es igual a la del escenario 1

### Escenario 5b: Otra versión de fork [AT-17-04-05b]
- Dado los datos del escenario 1 con `fork_version` = `0x01000000`
- Entonces `domain` y `deposit_data.signature` son distintos de los del escenario 1 y
  `domain` es el de `compute-domain` con esa versión

### Escenario 6: Clave secreta inválida [AT-17-04-06]
- Dado `secret_key` = 32 bytes en cero
- Entonces la respuesta es 422 con `code` `INVALID_SECRET_KEY`

### Escenario 7: Credenciales con prefijo no estándar [AT-17-04-07]
- Dado `withdrawal_credentials` que empiezan con el byte `0x7f`
- Entonces la respuesta es 200

### Escenario 8: Monto bajo antes que versión mal formada [AT-17-04-08]
- Dado `amount` = `"999999999"` y `fork_version` de 3 bytes
- Entonces la respuesta es 422 con `code` `DEPOSIT_AMOUNT_TOO_LOW`

## Definición de Done

- [ ] AT-17-04-01 a AT-17-04-08 pasan
- [ ] RN-1 a RN-5 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1, INV-B-3 e INV-B-4 sin violaciones
