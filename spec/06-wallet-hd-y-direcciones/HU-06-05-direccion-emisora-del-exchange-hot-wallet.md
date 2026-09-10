# HU-06-05 — Dirección emisora del exchange (hot wallet)

- **Epica:** 06 — Wallet HD y Direcciones de Depósito
- **Actor / rol:** Sistema (servicio de wallet); consumida por la épica 07 (detección de
  depósitos) y la épica 08 (firma y broadcast de retiros)
- **Prioridad:** Alta
- **Dependencias:** HU-06-01 (seed HD), HU-06-02 (función de derivación BIP-32/BIP-44),
  HU-06-03 (mapeo cuenta → `address_index`, del que la hot wallet queda excluida); épica 09
  HU-09-01 RN-1 (mapa de endpoints: `GET /api/v1/hot-wallet`)
- **Estandares de dominio aplicables:** BIP-32/BIP-39/BIP-44 (derivación; cadena interna
  `change = 1`), coin type 60, EIP-55 (formato de la dirección), EIP-155 / chainId 11155111
  (red de la dirección). Red única: Sepolia.

## Historia
Como **Sistema**, quiero **derivar del mismo seed una única dirección emisora (hot wallet)
en un path disjunto del de las direcciones de depósito y exponerla públicamente**, para
**que todo retiro se firme desde una dirección definida, estable y observable, y que el
operador sepa a qué dirección recargar la reserva operativa**.

## Contexto y alcance
El exchange opera con **custodia agrupada** (`00-fundaciones/glosario.md`): los balances
internos son derechos sobre el conjunto de fondos que el exchange controla on-chain, no
sobre la dirección de depósito propia. Un retiro se paga desde la **hot wallet**, cualquiera
sea la dirección por la que entraron los fondos. Esta HU fija **cuál** es esa hot wallet
(path de derivación, known-answer test), la **separa** del árbol de direcciones de depósito
de HU-06-03 y la **expone** por un endpoint público de sólo lectura.

**No cubre:** la firma y el broadcast de retiros (HU-08-03), el fondeo o barrido de la hot
wallet (la recarga es una operación del operador externa a la API, épica 08 §«Modelo de
custodia y fondeo»), ni la solvencia on-chain como invariante (fuera de alcance).

**Supuesto:** el seed y la función de derivación son los de HU-06-01/HU-06-02; esta HU no
introduce un segundo seed ni una segunda wallet.

## Reglas de negocio e invariantes
1. **RN-1 (path fijo):** la hot wallet se deriva del seed de HU-06-01 con el path
   `m / 44' / 60' / 0' / 1 / 0` (BIP-44: `change = 1`, cadena interna; `address_index = 0`),
   con la misma función de derivación de HU-06-02. No existe otra dirección emisora.
2. **RN-2 (disjunción con los depósitos):** el path de RN-1 está fuera de la cadena externa
   `m/44'/60'/0'/0/i` de HU-06-03; la hot wallet **nunca** figura en el mapeo cuenta →
   `address_index` ni se devuelve por `GET /api/v1/deposit-address`.
3. **RN-3 (known-answer test):** para `MNEMONIC_HARDHAT` (HU-06-02:
   `"test test test test test test test test test test test junk"`) con passphrase vacía,
   la hot wallet es `0x4b39F7b0624b9dB86AD293686bc38B903142dbBc`.
4. **RN-4 (consulta pública):** `GET /api/v1/hot-wallet` (sin autenticación, misma política
   que `/market/*`) devuelve `{ address, derivationPath, chainId }` con `address` en checksum
   EIP-55, `derivationPath = "m/44'/60'/0'/1/0"` y `chainId = "11155111"` (string, como en
   HU-06-04). Es la única superficie que expone la emisora; nunca expone clave privada,
   seed ni mnemonic (HU-06-01 RN-5).
5. **RN-5 (estabilidad):** la dirección es la misma en toda la vida del despliegue y tras
   reinicios (INV-8); el smoke test de integridad de HU-06-01 RN-10 la incluye.
6. **RN-6 (transferencias entrantes):** una transferencia de ETH o USDC hacia la hot wallet
   **no** es un depósito de ningún usuario y no genera asiento (`HU-07-01 RN-7`,
   `HU-07-02 RN-11`): es recarga de la reserva operativa.

## Criterios de aceptación (DoD)

### Escenario 1 (known-answer test): hot wallet de `MNEMONIC_HARDHAT` [AT-06-05-01]
- Dado un despliegue provisionado con el mnemonic `MNEMONIC_HARDHAT` y passphrase vacía
- Cuando se consulta `GET /api/v1/hot-wallet`
- Entonces `address = "0x4b39F7b0624b9dB86AD293686bc38B903142dbBc"` (RN-1, RN-3)
- Y esa dirección es distinta de las direcciones de depósito de `address_index` 0..3 de
  HU-06-02 (RN-2)

### Escenario 2 (consulta pública y disjunción): esquema de la respuesta [AT-06-05-02]
- Dado dos o más cuentas registradas, cada una con su dirección de depósito asignada
  (HU-06-03 RN-12)
- Cuando un cliente **sin token** hace `GET /api/v1/hot-wallet`
- Entonces recibe HTTP 200 con `address` (`0x` + 40 hex, checksum EIP-55),
  `derivationPath = "m/44'/60'/0'/1/0"` y `chainId = "11155111"` (string) (RN-4)
- Y `address` no coincide con la dirección de depósito de **ninguna** de esas cuentas
  (`GET /api/v1/deposit-address` de cada una) (RN-2)

### Escenario 3 (estabilidad): misma dirección tras reinicio [AT-06-05-03]
- Dado la `address` devuelta por `GET /api/v1/hot-wallet`
- Cuando el sistema se reinicia (INV-8) y se vuelve a consultar el endpoint
- Entonces la `address` es **idéntica** a la anterior (RN-5)

### Escenario 4 (transferencia entrante): recargar la hot wallet no acredita a nadie [AT-06-05-04]
- Dado una cuenta `acc-1` con dirección de depósito asignada y balances conocidos
  (centinela), y la `address` de `GET /api/v1/hot-wallet`
- Cuando una transacción con `to = address`, `value > 0` (ETH) y una transferencia del
  USDC-mock con `to = address`, `value > 0` se minan en Sepolia y alcanzan
  `CONFIRMACIONES_REQUERIDAS = 12`
- Entonces no existe ningún depósito con esos `txHash` para ninguna cuenta
  (`GET /api/v1/deposits`), los balances de `acc-1` no cambian y la suma total por activo
  (INV-1) no cambia (RN-6, HU-07-01 RN-7, HU-07-02 RN-11)
- Y el saldo on-chain de `address` aumentó exactamente en lo transferido (reserva
  operativa, fuera del ledger)

### Escenario 5 (custodia): la respuesta no contiene secretos [AT-06-05-05]
- Dado un despliegue provisionado con `MNEMONIC_HARDHAT`
- Cuando se consulta `GET /api/v1/hot-wallet`
- Entonces la respuesta contiene `address`, `derivationPath` y `chainId`
- Y no contiene ninguna clave cuyo nombre incluya `private`, `seed`, `mnemonic` o `xprv`,
  ni ningún valor igual al mnemonic, a la seed o a la clave privada de la hot wallet
  (RN-4, HU-06-01 RN-5)

## Definicion de Done (checklist transversal)
- [ ] Todos los escenarios de aceptación (AT-06-05-01..05) pasan
- [ ] Reglas de negocio RN-1..RN-6 verificadas
- [ ] Manejo de errores conforme a 00-fundaciones/modelo-de-errores.md (el endpoint es
      público y no define códigos propios; ruta o método inexistentes según HU-09-01 RN-14)
- [ ] Precision/redondeo conforme a 00-fundaciones/convenciones-monetarias.md (dirección,
      path y chainId serializados como strings; sin montos)
- [ ] Sin violacion de invariantes globales (00-fundaciones/invariantes-globales.md), en
      particular INV-1 (una recarga de la hot wallet no altera la suma total por activo),
      INV-6 (Sepolia/EIP-155) e INV-8 (estabilidad de la dirección tras reinicio)
- [ ] Adherencia verificada al estándar on-chain citado (BIP-44 con `change = 1`; checksum
      EIP-55; chainId 11155111)
