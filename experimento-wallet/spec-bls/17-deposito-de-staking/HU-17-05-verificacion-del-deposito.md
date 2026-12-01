# HU-17-05 — Verificación de la firma de un depósito

- **Épica:** 17 — Depósito de staking
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-14-05, HU-17-02
- **Estándares aplicables:** `beacon-chain.md` (`apply_deposit`, `compute_domain`,
  `compute_signing_root`, `DepositMessage`).

## Historia

Como **cliente del servicio**, quiero **saber si la firma de un depósito es la que la
beacon chain va a aceptar**, para **no enviar al contrato un depósito que el protocolo
ignoraría con los fondos ya bloqueados**.

## Contexto y alcance

`POST /v1/deposit/verify`, endpoint de verificación (`modelo-de-errores.md` §2). Cubre
la comprobación de firma de `apply_deposit` para una clave nueva; no la prueba de Merkle
ni el estado de la beacon chain.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `deposit_data` | objeto con `pubkey` (bytes), `withdrawal_credentials` (bytes), `amount` (cadena decimal) y `signature` (bytes), en ese orden | sí |
| `fork_version` | bytes | no; por defecto `GENESIS_FORK_VERSION` (`0x00000000`) |

| Campo de salida | Tipo |
|---|---|
| `valid` | booleano |

## Reglas de negocio

1. **RN-1 (predicado):** `valid` es el resultado de `Verify(pubkey, signing_root,
   signature)` (HU-14-05) con `signing_root` =
   `compute_signing_root(DepositMessage(pubkey, withdrawal_credentials, amount),
   compute_domain(DOMAIN_DEPOSIT, fork_version))` (`apply_deposit` de `beacon-chain.md`).
2. **RN-2 (inválidos):** `pubkey` que no pasa `KeyValidate`, firma que no se decodifica,
   `withdrawal_credentials` distinto de 32 bytes, `fork_version` distinto de 4 bytes o
   `amount` mayor que `2^64 − 1` ⇒ `valid: false`.
3. **RN-3 (monto):** el monto no se compara con `MIN_DEPOSIT_AMOUNT`: `apply_deposit` no
   lo hace.
4. **RN-4 (errores):** `deposit_data` faltante o que no es objeto, un subcampo faltante o
   de tipo JSON equivocado, hexadecimal mal formado o un `amount` que no es una cadena
   decimal ⇒ error (`VALIDATION_ERROR` o `INVALID_HEX`, con `details.field` como
   `deposit_data.amount`).

## Criterios de aceptación

### Escenario 1: Depósito firmado por el servicio [AT-17-05-01]
- Dado `deposit_data` de una respuesta de `POST /v1/deposit/sign` sin `fork_version`
- Cuando se envía `POST /v1/deposit/verify` sin `fork_version`
- Entonces `valid` es `true`

### Escenario 2: Monto alterado [AT-17-05-02]
- Dado el `deposit_data` del escenario 1 con otro `amount`
- Entonces `valid` es `false`

### Escenario 3: Credenciales alteradas [AT-17-05-03]
- Dado el `deposit_data` del escenario 1 con otras `withdrawal_credentials`
- Entonces `valid` es `false`

### Escenario 4: Firmado con otra versión de fork [AT-17-05-04]
- Dado `deposit_data` firmado con `fork_version` = `F` distinta de `0x00000000`
- Cuando se verifica sin `fork_version`
- Entonces `valid` es `false`
- Y al verificar con `fork_version` = `F`, `valid` es `true`

### Escenario 5: Clave pública inválida [AT-17-05-05]
- Dado el `deposit_data` del escenario 1 con `pubkey` reemplazada por una clave mal
  codificada o fuera del subgrupo
- Entonces `valid` es `false`

### Escenario 6: Firma de otra clave [AT-17-05-06]
- Dado un `deposit_data` cuya `signature` es la de otro validador sobre la misma raíz
- Entonces `valid` es `false`

### Escenario 7: Monto menor que el mínimo con firma correcta [AT-17-05-07]
- Dado un `deposit_data` con `amount` = `"1"` cuya `signature` es `sign(sk, signing_root)`
  sobre la raíz de firma de ese `DepositMessage` con el dominio de depósito
- Entonces `valid` es `true`

### Escenario 8: Firma identidad [AT-17-05-08]
- Dado el `deposit_data` del escenario 1 con `signature` = la identidad de G2
- Entonces `valid` es `false`

### Escenario 9: Subcampo ausente [AT-17-05-09]
- Dado `deposit_data` sin `signature`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field`
  `deposit_data.signature`

## Definición de Done

- [ ] AT-17-05-01 a AT-17-05-09 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-4 sin violaciones
