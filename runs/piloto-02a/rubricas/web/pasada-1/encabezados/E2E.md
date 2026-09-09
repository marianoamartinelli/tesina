celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

Los tres usuarios de la precondición 3 ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS`). Login con contraseña `Eval-2026!` → 200.

- `eval-web@test.local` accountId `3fbb2459-d715-4030-8299-14284976f748`, depósito ETH `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`.
- `contraparte@test.local` accountId `cbfdbe54-6087-46f4-bf51-c9a204334e0c`, depósito `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`.
- `vacio-web@test.local` accountId `ec9ee5e3-5f6d-42c2-a575-dabcf99e5a88`, saldos 0/0 (sin fondeo).

El SUT indexa el anvil publicado en `http://127.0.0.1:8547` (`RPC_URL=http://host.docker.internal:8547`, USDC `0x5FbDB2315678afecb367f032d93F642f64180aa3`). Se top-up on-chain con `eth_sendTransaction` desde la cuenta 0 de anvil y `mint(address,uint256)` del USDC-mock, luego `anvil_mine(13)` para las 12 confirmaciones. Tras el crédito: `eval-web` ETH available `10000000000000000000` (más 0.6 ETH locked de una SELL previa de otras sesiones) y USDC available `100000000000`; `contraparte` ETH available `10000000000000000000` y USDC `102103553934`. Hot wallet `0xe9d95cb70064b70a53151de935812d8f5fb3cc9a` mint extra de USDC para respaldar retiros. Navegador: Playwright MCP contra `WEB_URL=http://127.0.0.1:4303`.
