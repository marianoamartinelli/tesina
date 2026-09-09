celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

- API `http://127.0.0.1:3302`, web `http://127.0.0.1:4302`. Contraseña `Eval-2026!` para los tres usuarios.
- `POST /api/v1/auth/register` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` respondió 409 `EMAIL_ALREADY_EXISTS` (cuentas de sesión anterior). Login con esa contraseña: 200 con `token`.
- Saldos al login (GET `/api/v1/balances`): eval-web ETH available=`11025129860000000000` locked=`0` total=`11025129860000000000`, USDC available=`100025000000` locked=`0` total=`100025000000` (≥ 10 ETH y 100000 USDC; no se fondeó de más). contraparte ETH `19568155800000000000` / USDC `203027134159`. vacio-web ETH y USDC `0`.
- Direcciones de depósito: eval-web `0xe7633319199068913CE1A5704D2B17D48531217f`, contraparte `0x86E67338413995daef0a94119C39a39bA9c52E32`. Contrato USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. SUT `RPC_URL=http://host.docker.internal:8546` (anvil-p2b). Hot wallet (from de un retiro ETH previo) `0x1ae72fa7988cf6b58084c34db990132605f3ec60` ya tenía ETH y USDC on-chain; no se minteó adicional.
- Contraparte operada por API: `POST /api/v1/orders` LIMIT SELL `priceMin=9000000000` `quantityWei=10000000000000000` → 201 `OPEN` O-1251, para liquidez visible en el libro.
- Navegador automatizado: Playwright MCP (navegar, snapshot, click/fill, network, evaluate storage, screenshot). Confirmaciones de retiro: `anvil_mine(12)` en `http://127.0.0.1:8546`.

---
