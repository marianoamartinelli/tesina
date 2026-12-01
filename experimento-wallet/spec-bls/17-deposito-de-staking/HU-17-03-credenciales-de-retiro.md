# HU-17-03 — Credenciales de retiro

- **Épica:** 17 — Depósito de staking
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Media
- **Dependencias:** HU-12-02, HU-14-01
- **Estándares aplicables:** `validator.md` («Withdrawal credentials»,
  `BLS_WITHDRAWAL_PREFIX`, `ETH1_ADDRESS_WITHDRAWAL_PREFIX`); `beacon-chain.md`
  («Withdrawal prefixes»).

## Historia

Como **cliente del servicio**, quiero **armar las credenciales de retiro de un validador
a partir de una clave de retiro BLS o de una dirección de ejecución**, para **fijar a
dónde van sus fondos al retirarse**.

## Contexto y alcance

`POST /v1/withdrawal-credentials`.

| Campo de entrada | Tipo | Obligatorio |
|---|---|---|
| `kind` | `"bls"` o `"eth1"` | sí |
| `pubkey` | `Bytes48` (clave pública) | si `kind` es `"bls"` |
| `address` | `Bytes20` | si `kind` es `"eth1"` |

| Campo de salida | Tipo |
|---|---|
| `withdrawal_credentials` | `Bytes32` |

## Reglas de negocio

1. **RN-1 (BLS):** `withdrawal_credentials` = `0x00` (`BLS_WITHDRAWAL_PREFIX`) seguido de
   los bytes 1 a 31 de `SHA-256(pubkey)`, donde `pubkey` son los 48 bytes comprimidos.
2. **RN-2 (dirección de ejecución):** `withdrawal_credentials` = `0x01`
   (`ETH1_ADDRESS_WITHDRAWAL_PREFIX`), 11 bytes en cero y los 20 bytes de `address`.
3. **RN-3 (clave pública):** con `kind` `"bls"`, `pubkey` se decodifica con HU-12-02
   RN-2 y sus errores se informan con `details.field` `pubkey`; la identidad ⇒
   `POINT_IS_IDENTITY`. La dirección no lleva validación de checksum: son 20 bytes.
4. **RN-4 (campos que no corresponden):** con `kind` `"bls"` se ignora `address`, y con
   `"eth1"` se ignora `pubkey`.

### Valor de referencia

`deposit-contract.md`, «Configuration»: `DEPOSIT_CONTRACT_ADDRESS` =
`0x00000000219ab540356cBB839Cbe05303d7705Fa`, una dirección de 20 bytes que sirve de
ejemplo de `address`.

## Criterios de aceptación

### Escenario 1: Credenciales BLS [AT-17-03-01]
- Dado `kind` = `bls` y `pubkey` = `BP` comprimido
- Cuando se envía `POST /v1/withdrawal-credentials`
- Entonces `withdrawal_credentials` es `0x00` seguido de los bytes 1 a 31 de
  `SHA-256(BP comprimido)`

### Escenario 2: Credenciales de dirección [AT-17-03-02]
- Dado `kind` = `eth1` y `address` = `DEPOSIT_CONTRACT_ADDRESS`
- Entonces `withdrawal_credentials` es `0x01`, 11 bytes en cero y los 20 bytes de la
  dirección, en minúsculas

### Escenario 3: Dirección de longitud incorrecta [AT-17-03-03]
- Dado `kind` = `eth1` y `address` de 19 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field` `address`

### Escenario 4: Falta la clave [AT-17-03-04]
- Dado `kind` = `bls` sin `pubkey`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `pubkey`

### Escenario 5: Clave fuera del subgrupo [AT-17-03-05a]
- Dado `kind` = `bls` y `pubkey` de un punto de E fuera de G1
- Entonces la respuesta es 422 con `code` `POINT_NOT_IN_SUBGROUP` y `details.field`
  `pubkey`

### Escenario 5b: Clave identidad [AT-17-03-05b]
- Dado `kind` = `bls` y `pubkey` = la identidad de G1
- Entonces la respuesta es 422 con `code` `POINT_IS_IDENTITY` y `details.field` `pubkey`

### Escenario 6: Tipo de credencial desconocido [AT-17-03-06]
- Dado `kind` = `compounding`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `kind`

## Definición de Done

- [ ] AT-17-03-01 a AT-17-03-06 pasan
- [ ] RN-1 a RN-4 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
