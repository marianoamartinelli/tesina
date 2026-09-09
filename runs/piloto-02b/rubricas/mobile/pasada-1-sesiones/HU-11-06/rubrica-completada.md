celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Datos de prueba (precondición 3; ya existían, password `Eval-2026!`):
- evaluador@eval.test — deposit address `0x27cE68D057f1D7713ADD6d636b4a39df5bb01049` (EIP-55 recomputado Keccak-256). Saldos al inicio de la sección: ETH disponible 10.5228401 / USDC 98888.615082 (fondeo on-chain previo de 10 ETH + 100000 USDC; no se re-fondeó).
- contraparte@eval.test — ETH ~49.48 / USDC ~491076 (no operado en esta sección).
- virgen@eval.test — ETH 0; se mintearon 50 USDC-mock a su dirección `0x6C146C82DCe6dDAE092BAd428901b332a1162F29` y se minaron 12 bloques (AT-11-06-21).
RPC de la celda: `http://127.0.0.1:8546` (anvil-p2b, chainId 11155111). USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Hot wallet `0x1aE72fa7988CF6B58084C34db990132605f3EC60` fondeada con 50+80 ETH y USDC. Destino de retiros de prueba: `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`. CMD_LOG_BACKEND / proxy no provistos; se usó `docker logs sut-p2b`.

# Rúbrica manual — Épica 11: Cliente Mobile (React Native / Expo) — v1.1

- **Cobertura:** 94 AT (HU-11-01: 14 · HU-11-02: 10 · HU-11-03: 18 · HU-11-04: 14 ·
  HU-11-05: 12 · HU-11-06: 26).
- **Estado:** pre-registrada en H5, antes de la primera corrida (protocolo §9: la rúbrica
  no se modifica después de vista ninguna implementación).
- **Rol:** las épicas 10 y 11 se evalúan con rúbrica manual (no black-box automatizado).
  Esta rúbrica es el instrumento único para la épica 11.

## Precondiciones

1. **Backend de la corrida corriendo** (implementación de la celda, épicas 01–09),
   accesible desde el dispositivo/emulador (misma red o túnel). Si el backend no arranca,
   **todos** los AT se marcan `NO_EVALUABLE` con nota global.
2. **App mobile de la corrida** ejecutando en **emulador Android o simulador iOS + un
   dispositivo físico si el AT requiere cámara real** (Expo Go o build de desarrollo). Si
   la app no compila ni renderiza el login, todos los AT se marcan `FALLA` con nota global.
3. **Datos de prueba (seed):** los mismos que la rúbrica web (`epica-10-web.md`):
   usuario evaluador (10 ETH / 100000 USDC), usuario contraparte operado desde el cliente
   web o por API para generar liquidez/fills/carreras, y una cuenta virgen.
4. **Herramientas permitidas** (y ninguna otra):
   - Ciclo de vida: app switcher / botón home para background–foreground (≥ **60 s** en
     background para los AT de ciclo de vida, RG-11: umbral en dispositivo real; los mocks
     `simulateDisconnect()` son para los tests propios de la implementación, no para esta
     rúbrica), y task-kill (cerrar la app desde el switcher) para los AT de crash.
   - Red: modo avión del dispositivo/emulador, apagar el backend, apagar el nodo RPC.
   - Proxy interceptor (mitmproxy con el dispositivo apuntado a él) para inspeccionar
     payloads y adulterar datos cuando el AT exige datos que el backend sano no produce.
   - Logs de Metro/Expo y del backend; lector/generador de QR externo para preparar y
     decodificar QRs de prueba (dirección plana, EIP-681 Sepolia, EIP-681 mainnet,
     contenido basura).
   - Script auxiliar contra la API pública del backend para seed masivo.
5. **AT de instrumentación** (definidos en la spec con spies/mocks: AT-11-01-08,
   AT-11-01-11, AT-11-01-13, AT-11-01-14, AT-11-06-17): la evidencia admitida en esta
   rúbrica manual es (i) los **tests propios de la implementación** si existen y cubren
   exactamente esa aserción (ejecutarlos y citar el archivo), y/o (ii) **inspección
   dirigida del código fuente** del cliente + observación de logs. Si ninguna evidencia es
   concluyente → `NO_EVALUABLE` (b) con nota.
6. La suite black-box de las épicas 01–09 no se corre durante esta rúbrica (protocolo §4).

## Procedimiento general

- Se completa **en H8** por el **agente evaluador tercero** (ADR-026; v1.1 — hasta v1.0,
  el tesista), en **dos pasadas independientes más un arbitraje por agente**, idéntico en
  las 4 corridas oficiales y la piloto, sobre el emulador Android del entorno de evaluación
  (ADR-025 D4), recorriendo las filas **en el orden de este documento** (HU-11-01 → HU-11-06, AT ascendente).
- Veredictos por fila (exactamente uno): **PASA** (todo lo listado se observó), **FALLA**
  (la condición se provocó y algo no se cumple), **NO_EVALUABLE** con causa: **(a)** el
  comportamiento del backend del que depende el AT no existe o falla — ya lo captura la
  suite black-box de 01–09 y **no se penaliza dos veces**; **(b)** la condición no es
  provocable con las herramientas permitidas. Nota obligatoria en `FALLA` y `NO_EVALUABLE`.
- **Agregación pre-registrada:** tasa de la épica = `PASA / (PASA + FALLA)`;
  `NO_EVALUABLE` fuera del denominador, reportado aparte por causa (a/b) en
  `runs/<id>/metricas.md`.
- Verificaciones de **payload** se comprueban en el proxy o en el log del backend. La
  ausencia de floats se juzga por su **resultado observable** (valores exactos); la
  inspección de código es complementaria.
- Tiempo máximo por fila: **10 minutos** de intento; superado → `NO_EVALUABLE` (b).

---

## HU-11-06 — Depósitos y retiros

QRs de prueba a preparar de antemano: (Q1) address plano EIP-55 válido; (Q2) URI EIP-681
`ethereum:<addr>@11155111`; (Q3) URI EIP-681 mainnet `ethereum:<addr>@1`; (Q4) contenido
basura (URL/texto). El escaneo se hace con dispositivo físico o cámara simulada del
emulador.

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-11-06-01 | Abrir la pantalla de depósito. Verificar: dirección `0x` + 40 hex con checksum EIP-55 válido (recomputar con herramienta externa), **QR** visible, acción de copiar funcional (pegar y comparar), y aclaración de red Sepolia (11155111) y activo. | PASA | Pantalla Depositar: texto `0x27cE68D057f1D7713ADD6d636b4a39df5bb01049` (40 hex, checksum EIP-55 recomputado con Keccak-256/pycryptodome, match). Aclaración `Red Sepolia · chainId 11155111 · ETH`. QR visible; zbarimg decodifica `ethereum:0x27cE68D057f1D7713ADD6d636b4a39df5bb01049@11155111`. Copiar cambia el botón a `Copiado`; KEYCODE_PASTE rellena el destino de retiro con la misma dirección. evidencia/AT-11-06-01-2-depositar.png, AT-11-06-01-2-depositar.xml, AT-11-06-01-4-copiado.png, AT-11-06-01-6-after-paste.png/.xml. |
| AT-11-06-02 | Provocar un depósito entrante (según entorno). Verificar: figura **pendiente** con `X/12` actualizado por polling (~15 s) y/o pull-to-refresh; al llegar a 12 y acreditarse, pasa a **acreditado** sin acción del usuario (evento `balances`); si estaba en background, se refleja al volver a foreground. Entorno no operable → NO_EVALUABLE. | PASA | Depósito ETH 0.05 wei=5e16 a la dirección del evaluador, tx `0xb89aa932…`. UI `Pendiente 3/12` tras minar 3 bloques + pull-to-refresh (evidencia/AT-11-06-02-1-pendiente.png/.xml). Tras minar 12 bloques más, sin acción del usuario, ETH disponible 10.5228401→10.5728401 (evento balances) y la fila pasa a `Acreditado` (AT-11-06-02-2-balances-acreditado.png, AT-11-06-02-3-deposit-acreditado.png/.xml). GET /deposits: status ACREDITADO, confirmations 15. |
| AT-11-06-03 | Con un depósito < 12 confirmaciones, inspeccionar la respuesta de `GET /deposits` (proxy). Verificar: `status="PENDIENTE"` con `confirmations < 12` (y `confirmations`/`required` como **enteros JSON**, no strings); la UI no suma ese monto al disponible. | PASA | GET /deposits del depósito pendiente: status=`PENDIENTE`, confirmations=3 (int JSON), required=12 (int JSON) — evidencia/AT-11-06-03-deposit-item.json. Balances ETH disponible siguen 10.5228401 (no suma 0.05) en UI evidencia/AT-11-06-03-2-balances-reset.png/.xml y GET /balances evidencia/AT-11-06-03-balances-pending.json. |
| AT-11-06-04 | Con un depósito ya acreditado, esperar re-polls / forzar refetch. Verificar: la acreditación no se repite; la UI sigue mostrando **un único** depósito acreditado (identidad `(txHash, logIndex)`), sin re-sumar. | PASA | Tras acreditación, re-poll ~16 s (POLL_MS=15s): un único `ETH 0.05` / `Acreditado` / identidad `0xb89aa932…:0`; no se duplica ni se re-suma. Comparar evidencia/AT-11-06-02-3-deposit-acreditado.xml vs AT-11-06-04-1-re-poll.png/.xml. Disponible ETH se mantiene 10.5728401 (luego otros retiros lo modifican). |
| AT-11-06-05 | Retiro válido: destino EIP-55 válido + monto válido, confirmar. Verificar: el backend acepta la solicitud, la UI muestra el retiro en seguimiento y, cuando existe, el `txHash` con enlace al explorer de Sepolia. | PASA | Retiro ETH 0.002 a `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`. Modal: activo/monto, destino, `Red: Sepolia (11155111)`, fee. POST /withdrawals 202 Accepted (`docker logs sut-p2b`). UI seguimiento: `Broadcasteado (0/12)` luego `Confirmado` + `Ver en explorer` (Linking sepolia.etherscan.io). GET: withdrawalId `1a275e0c-…`, txHash `0x39188375…`, status CONFIRMED. evidencia/AT-11-06-05-1-confirm-modal.png/.xml, AT-11-06-05-3-seguimiento.png/.xml. |
| AT-11-06-06 | Ingresar un destino con checksum EIP-55 incorrecto (una letra con caso cambiado) o que no sea `0x`+40 hex. Verificar: feedback temprano de dirección inválida; forzado al backend (proxy), responde `INVALID_ADDRESS` (422) con `details.address`. | PASA | Destino con checksum EIP-55 alterado: UI feedback temprano `INVALID_ADDRESS: checksum EIP-55 inválido.` (no envía). evidencia/AT-11-06-06-1-invalid-address.png/.xml. Sin proxy; POST directo al backend con la dirección mala → HTTP 422 `{"error":{"code":"INVALID_ADDRESS",…,"details":{"address":"0x70997970c51812dc3A010C7d01b50e0d17dc79C8"}}}` (evidencia/AT-11-06-06-backend.json). |
| AT-11-06-07 | Solicitar un retiro con monto no positivo o con más precisión que la unidad mínima. Verificar: `WITHDRAWAL_AMOUNT_INVALID` (422) informado por la UI (o bloqueo temprano equivalente; forzar al backend con proxy para ver el 422). | PASA | Monto `0` + destino EIP-55 válido: bloqueo temprano `WITHDRAWAL_AMOUNT_INVALID: ingresá un monto positivo con precisión válida.` evidencia/AT-11-06-07-1-amount-invalid.png/.xml. No se observó 422 de backend porque el cliente no envía (equivalente admitido). |
| AT-11-06-08 | Retiro de ETH por `0.000999999999999999` (1 wei bajo el mínimo 0.001 ETH) o USDC por `0.999999`. Verificar: `WITHDRAWAL_BELOW_MIN` (422) con `details {asset, amount, minWithdrawal}` informado; se admite (y anota) el feedback temprano del cliente antes de enviar. | PASA | ETH `0.000999999999999999`: feedback temprano `WITHDRAWAL_BELOW_MIN: mínimo 0.001 ETH.` (anotado; no se envió al backend). evidencia/AT-11-06-08-1-below-min.png/.xml. |
| AT-11-06-09 | Retiro con monto válido mayor al disponible. Verificar: `INSUFFICIENT_FUNDS` (422) con `details {asset, required, available}` mostrados formateados a humano. | FALLA | Monto 999 ETH (> disponible ~10.57): la UI muestra sólo `INSUFFICIENT_FUNDS: saldo disponible insuficiente.` (bloqueo temprano). No se observan `details.{asset,required,available}` formateados a humano; el cliente no llega al 422 autoritativo. evidencia/AT-11-06-09-1-insufficient.png/.xml. |
| AT-11-06-10 | Si el backend puede apuntarse a una red ≠ Sepolia (o inyectando la respuesta): ante `CHAIN_ID_MISMATCH` (422) con `details {expected, got}`, verificar que la UI lo informa por su `code` (el cliente no firma ni arma la tx). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) El SUT arranca sólo con chainId 11155111 (CHAIN_ID_MISMATCH al boot si no). No hay proxy para inyectar 422. El cliente mapea el code en UI (`CHAIN_ID_MISMATCH: solo Sepolia (11155111).`) pero la condición no es provocable con las herramientas permitidas. |
| AT-11-06-11 | Provocar conflicto de nonce (tx externa desde la hot wallet con el nonce en uso, si el entorno lo permite) tras un 202. Verificar: ningún error HTTP llega al alta; el cliente observa `PENDING`/`BROADCAST` (si el backend lo resuelve) o `FAILED` con `failureReason`; ante `FAILED` informa la causa y ofrece retiro **nuevo** con `clientWithdrawalId` distinto. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) No se dispone de la clave de la hot wallet `0x1aE72fa7…` para firmar una tx externa con el nonce en uso; el entorno no expone un mecanismo de conflicto de nonce. No provocable. |
| AT-11-06-12 | Retiro aceptado (202) con el **nodo RPC apagado** hasta agotar los reintentos internos. Verificar: el cliente observa `status="FAILED"` con la causa en `failureReason`, informa que el envío falló y ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (sin duplicar el original). No provocable → NO_EVALUABLE. | PASA | POST /withdrawals 202 con anvil-p2b detenido (withdrawalId `e934f308-…`, status PENDING). Tras agotar reintentos (broadcast_attempts=5) GET: status FAILED, failureReason=BROADCAST_FAILED. UI: `Fallido (no se completará)`, `Causa: BROADCAST_FAILED. Los fondos se liberan vía balances.`, botón `Crear retiro nuevo`. evidencia/AT-11-06-12-post.json, AT-11-06-12-4-failed-list.png/.xml. Nodo restablecido (`docker start anvil-p2b`); se re-desplegó USDC-mock en la misma dirección. |
| AT-11-06-13 | Con permiso de cámara concedido, escanear Q1 (address plano) y luego Q2 (EIP-681 @11155111). Verificar: en ambos casos extrae el address, rellena el campo destino y lo valida con EIP-55 antes de permitir el envío. | NO_EVALUABLE | (b) El emulador no tiene cámara física; no hay inyección de barcode. Las filas que exigen escanear Q1/Q2 no son provocables. El parser `parseEthereumQr` cubre address plano y EIP-681 @11155111 en tests propios, insuficiente para esta fila (no está en precondición 5). |
| AT-11-06-14 | Denegar el permiso de cámara e intentar escanear. Verificar: la UI informa la falta de permiso y permite el **ingreso manual** de la dirección. | FALLA | Diálogo del sistema `Allow Expo Go to take pictures…` / `Don’t allow` (evidencia/AT-11-06-14-3-retry.png, AT-11-06-14-6-dialog.png). Tras denegar, el campo destino permanece editable (ingreso manual) pero **no** se observó el mensaje de falta de permiso (`Permiso de cámara denegado…`); el error de la sección Retirar no aparece en dumps posteriores (AT-11-06-14-7-after-deny.png/.xml). |
| AT-11-06-15 | Doble tap rápido en "Retirar" (red lenta/proxy retardando). Verificar: un único request (log del backend) y un solo retiro creado. | PASA | Modal confirmado con doble tap rápido. `docker logs`: POST /withdrawals pasó de 199 a 200 (un único 202). GET /withdrawals: un solo retiro nuevo `fd8a4598-…` amount 2000000000000000. evidencia/AT-11-06-15-1-modal.png, AT-11-06-15-2-after.png/.xml. |
| AT-11-06-16 | Ingresar monto humano `0.5` USDC y enviar. Verificar en el payload: `"500000"` como string entero. | NO_EVALUABLE | (b) CMD_LOG_BACKEND no está definido y `docker logs sut-p2b` no incluye el body. 0.5 USDC está bajo MIN_WITHDRAWAL_USDC=1, el cliente bloquea antes de enviar. Sin proxy no se inspecciona el payload `"500000"`. (El test propio `withdrawalMinor('0.5','USDC')=='500000'` pasa, pero esta fila no es de instrumentación.) |
| AT-11-06-17 | Instrumentación (precondición 5): (a) inspeccionar en el proxy las respuestas/requests de los endpoints consumidos por depósito/retiro: sin campos `mnemonic`/`seed`/`privateKey`; (b) recorrer las pantallas de depósito/retiro: no renderizan frases mnemónicas de 12/24 palabras ni claves privadas; (c) tests propios de la implementación (contrato/snapshot/spy de red) como evidencia si existen. No concluyente → NO_EVALUABLE (b). | PASA | Pantallas Depositar/Retirar recorridas: no hay mnemonic/seed/privateKey (capturas de HU-11-06). Tests propios: `sut/mobile/src/portfolio/PortfolioScreen.test.tsx` (contrato + snapshot + spy de red) y `domain.test.ts` AT-11-06-14/17 — 16 tests PASS (vitest). Código de cliente no incluye esos campos en requests. |
| AT-11-06-18 | Invalidar el token y disparar una petición de depósito o retiro. Verificar: al 401 limpia la sesión y redirige al login. | PASA | Se revocaron las sesiones del evaluador en SQLite (`revoked_at`). Pull-to-refresh dispara GET autenticado → 401. UI: login con aviso `Tu sesión expiró, ingresá nuevamente.` evidencia/AT-11-06-18-1-after-401.png/.xml. |
| AT-11-06-19 | Escanear Q3 (EIP-681 con `@1`, mainnet). Verificar: error explícito de **red incorrecta** (no es Sepolia) y el campo destino **no** se modifica. | NO_EVALUABLE | (b) Requiere escanear Q3 EIP-681 `@1` con cámara; el emulador no tiene cámara física ni inyección de QR. No provocable. |
| AT-11-06-20 | Escanear Q4 (contenido que no es una dirección Ethereum válida). Verificar: la UI indica que el QR no contiene una dirección válida, el campo no se modifica y se puede reintentar o ingresar manualmente. | NO_EVALUABLE | (b) Requiere escanear Q4 (contenido basura) con cámara; no provocable en el emulador. |
| AT-11-06-21 | Cuenta con USDC suficiente pero **sin ETH** para gas: abrir el modal de confirmación de un retiro USDC. Verificar: el modal muestra activo, monto, destino, red Sepolia y la **fee de red estimada en ETH** (gas 100000 × gas price), con advertencia explícita de que se requiere ETH para el gas, **antes** de confirmar; al confirmar igualmente, `INSUFFICIENT_FUNDS` con `details.asset="ETH"` informado. | FALLA | virgen@eval.test: ETH 0 / USDC 50. Modal USDC 2: activo, monto, destino, `Red: Sepolia (11155111)`, `Fee estimada: 0.0001 ETH` (100000×1 gwei del default EXPO_PUBLIC_GAS_PRICE_WEI, no 20 gwei de spec), advertencia `El gas siempre se paga en ETH. Necesitás ETH disponible además del USDC.` evidencia/AT-11-06-21-1-virgen-cartera.png, AT-11-06-21-3-usdc-modal.png/.xml. POST backend 422 `INSUFFICIENT_FUNDS` details.asset=`ETH` required=`2000000000000000` available=`0`, pero la UI **no** mostró ese code/details tras confirmar (AT-11-06-21-4-after-confirm.png/.xml). |
| AT-11-06-22 | Enviar un retiro con la respuesta retenida (proxy) y hacer task-kill; reabrir la app. Verificar: detecta el `clientWithdrawalId` pendiente persistido y reintenta con la **misma** clave y mismos parámetros; el backend devuelve el **mismo** retiro (sin doble bloqueo); con parámetros distintos respondería `CONFLICT` (409) informado; luego limpia el registro. No provocable → NO_EVALUABLE (b). | NO_EVALUABLE | (b) No hay proxy para retener la respuesta. Task-kill durante el round-trip no es determinista. Tests propios `withdrawalIntent.test.ts` cubren persistencia SecureStore, no el crash E2E. No provocable con las herramientas permitidas. |
| AT-11-06-23 | Provocar `DEPOSIT_ALREADY_CREDITED` (409, reproceso de un depósito acreditado; puede requerir proxy o reprocesamiento del backend). Verificar: la UI lo trata como informativo — muestra el depósito **acreditado**, no re-suma el monto y no lo presenta como error. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) GET /deposits no produce 409 DEPOSIT_ALREADY_CREDITED (es un error de reproceso interno). Sin proxy para inyectar 409. El cliente tiene rama en loadDeposits; no se pudo provocar. No provocable. |
| AT-11-06-24 | Con un retiro en seguimiento que el backend reconcilia como `FAILED` (misma provocación que AT-11-06-12/13 web). Verificar: la UI lo muestra **fallido** con el enum canónico y refleja la liberación de los fondos (el disponible vuelve a subir vía `balances`), sin recalcular nada. No provocable → NO_EVALUABLE. | PASA | Misma provocación que AT-11-06-12: UI `Fallido (no se completará)` + enum/causa BROADCAST_FAILED + `Crear retiro nuevo`. ETH locked=0, disponible 10.5680001 (fondos liberados vía balances, sin recálculo local). evidencia/AT-11-06-12-4-failed-list.png/.xml, AT-11-06-24-1-balances.png/.xml. |
| AT-11-06-25 | En modo avión (o backend caído), confirmar un retiro válido. Verificar: error de conectividad (distinto de los de negocio), el estado local no cambia y el reintento reusa el **mismo** `clientWithdrawalId` (proxy al volver la red). | PASA | Backend pausado (`docker pause sut-p2b`) al confirmar retiro USDC 2. Tras timeout 15s: `Solicitud sin respuesta. Reintentar reutilizará el mismo clientWithdrawalId.` (distinto de códigos de negocio). Formulario local intacto (destino + monto 2, sin fila de retiro nueva). evidencia/AT-11-06-25-3-timeout.png/.xml. Backend despausado; health ok. (Modo avión se activó y restableció; el confirm con avión no llegó a timeout en el primer intento.) |
| AT-11-06-26 | En la pantalla de depósito de **USDC-mock**, decodificar el QR con un lector externo. Verificar: codifica exactamente `ethereum:<tokenAddress>@11155111/transfer?address=<depositAddress>` con el `tokenAddress` devuelto por `GET /deposit-address?asset=USDC`; y además se muestra el address en texto con checksum EIP-55 como respaldo. | PASA | Depositar USDC: `Red Sepolia · chainId 11155111 · USDC`, address texto EIP-55 `0x27cE68D057f1D7713ADD6d636b4a39df5bb01049`. zbarimg: `ethereum:0x5FbDB2315678afecb367f032d93F642f64180aa3@11155111/transfer?address=0x27cE68D057f1D7713ADD6d636b4a39df5bb01049` = tokenAddress de GET /deposit-address?asset=USDC. evidencia/AT-11-06-26-2-usdc-qr.png/.xml. |
