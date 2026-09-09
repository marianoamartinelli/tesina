celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

- `GET /health` del backend `EXCHANGE_API_URL=http://127.0.0.1:3303` → 200 `{"status":"ok","chainId":11155111,"symbol":"ETH-USDC",...}`; cliente `WEB_URL=http://127.0.0.1:4303` → 200.
- Los tres usuarios de la precondición 3 ya existían. `POST /api/v1/auth/register` con password `Eval-2026!` respondió `EMAIL_ALREADY_EXISTS` (409) para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local`. Login con esa misma contraseña: 200 `{token, expiresAt}`.
- Saldos al inicio (GET `/api/v1/balances`): evaluador ETH available=`10043988920000000000` locked=`0` total=`10043988920000000000` (~10.044 ETH), USDC available=`99979000000` locked=`0` total=`99979000000` (99979 USDC); contraparte ETH `10459339800000000000` / USDC `204044206315`; virgen ETH `0` / USDC `0`. El evaluador ya tenía ≥10 ETH; faltaban 21 USDC respecto de 100000.
- RPC efectivo del SUT: `RPC_URL=http://host.docker.internal:8547` (contenedor `anvil-p2a`, no el 8545 de `entorno.env`). USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Dirección de depósito del evaluador `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`. Transfer de 21 USDC-min×10⁶ desde la tesorería anvil `0xf39F…` + `anvil_mine(15)` sobre :8547. Hot wallet emisora `0xe9d95cb70064b70a53151de935812d8f5fb3cc9a` fondeada con 100 ETH y 1_000_000 USDC; `anvil_setNonce(hot, 86)` para alinear el nonce on-chain con `MAX(nonce)` persistido (85) tras el reset de anvil. El crédito extra de 21 USDC no llegó a verse en el ledger antes de este AT (el evaluador operó con 99979 USDC, suficiente para el ciclo).
