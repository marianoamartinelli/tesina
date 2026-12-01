# HU-17-02 — Dominio y raíz de firma

- **Épica:** 17 — Depósito de staking
- **Actor / rol:** Cliente del servicio
- **Prioridad:** Alta
- **Dependencias:** HU-17-01
- **Estándares aplicables:** `beacon-chain.md` (`compute_fork_data_root`,
  `compute_domain`, `compute_signing_root`, «Domain types», «Genesis settings»).

## Historia

Como **cliente del servicio**, quiero **calcular el dominio y la raíz de firma de un
objeto SSZ**, para **firmar exactamente lo que el protocolo espera para cada tipo de
mensaje**.

## Contexto y alcance

- `POST /v1/compute-domain`

  | Campo de entrada | Tipo | Obligatorio |
  |---|---|---|
  | `domain_type` | `Bytes4` | sí |
  | `fork_version` | `Bytes4` | no; por defecto `GENESIS_FORK_VERSION` (`0x00000000`) |
  | `genesis_validators_root` | `Bytes32` | no; por defecto 32 bytes en cero |

  Salida: `fork_data_root` (`Bytes32`) y `domain` (`Bytes32`).

- `POST /v1/compute-signing-root`

  | Campo de entrada | Tipo | Obligatorio |
  |---|---|---|
  | `type` | tipo de HU-17-01 RN-1 | sí |
  | `value` | valor del tipo | sí |
  | `domain` | `Bytes32` | sí |

  Salida: `object_root` (`Bytes32`) y `signing_root` (`Bytes32`).

## Reglas de negocio

1. **RN-1 (`compute_domain`):** `fork_data_root` =
   `hash_tree_root(ForkData(current_version = fork_version, genesis_validators_root))`;
   `domain` = `domain_type || fork_data_root[0:28]`.
2. **RN-2 (`compute_signing_root`):** `object_root` = `hash_tree_root(value)` según
   HU-17-01; `signing_root` =
   `hash_tree_root(SigningData(object_root, domain))`.
3. **RN-3 (validación):** `type` y `value` como en HU-17-01 RN-1 y RN-2; los campos de
   bytes, con sus longitudes.

## Criterios de aceptación

### Escenario 1: Dominio de depósito por defecto [AT-17-02-01]
- Dado `domain_type` = `0x03000000` (`DOMAIN_DEPOSIT`) sin los campos opcionales
- Cuando se envía `POST /v1/compute-domain`
- Entonces `fork_data_root` es el `hash_tree_root` que devuelve `POST /v1/ssz/serialize`
  para `ForkData` con `current_version` `0x00000000` y `genesis_validators_root` en cero
- Y `domain` es `0x03000000` seguido de los primeros 28 bytes de `fork_data_root`

### Escenario 2: Valores por defecto explícitos [AT-17-02-02]
- Dado el escenario 1 con `fork_version` = `0x00000000` y `genesis_validators_root` = 32
  bytes en cero escritos en la solicitud
- Entonces la respuesta es igual a la del escenario 1

### Escenario 3: Otra versión de fork [AT-17-02-03]
- Dado `domain_type` = `0x03000000` y `fork_version` = `0x01000000`
- Entonces `domain` empieza con `0x03000000` y es distinto del del escenario 1

### Escenario 4: Raíz del génesis [AT-17-02-04]
- Dado el escenario 1 con un `genesis_validators_root` distinto de cero
- Entonces `fork_data_root` y `domain` cambian según la RN-1

### Escenario 5: Longitudes [AT-17-02-05]
- Dado `domain_type` de 3 bytes, o `fork_version` de 5 bytes, o
  `genesis_validators_root` de 31 bytes
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y el `details.field`
  correspondiente

### Escenario 6: Raíz de firma [AT-17-02-06]
- Dado un `DepositMessage` `v` y un `domain` `d`
- Cuando se envía `POST /v1/compute-signing-root`
- Entonces `object_root` es el `hash_tree_root` de `v` según HU-17-01
- Y `signing_root` es el `hash_tree_root` de `SigningData(object_root, d)` según HU-17-01

### Escenario 7: Dominio de longitud incorrecta [AT-17-02-07]
- Dado `domain` de 31 bytes
- Cuando se envía `POST /v1/compute-signing-root`
- Entonces la respuesta es 422 con `code` `INVALID_LENGTH` y `details.field` `domain`

### Escenario 8: Tipo desconocido [AT-17-02-08]
- Dado `type` = `Attestation`
- Cuando se envía `POST /v1/compute-signing-root`
- Entonces la respuesta es 422 con `code` `VALIDATION_ERROR` y `details.field` `type`

## Definición de Done

- [ ] AT-17-02-01 a AT-17-02-08 pasan
- [ ] RN-1 a RN-3 verificadas
- [ ] Errores conforme a `00-fundaciones/modelo-de-errores.md`
- [ ] INV-B-1 sin violaciones
