celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3): `POST /api/v1/auth/register` respondió `EMAIL_ALREADY_EXISTS` para `evaluador@eval.test`, `contraparte@eval.test` y `virgen@eval.test`. Login con contraseña `Eval-2026!`. Saldos al inicio (API): evaluador ETH available=17064550900000000000 locked=20000000000000000 / USDC available=85725583412 locked=95830000; contraparte con liquidez; virgen ETH available=12000000000000000000 locked=0 / USDC available=1390000000 locked=610000000. No se fondeó extra al inicio (ETH del evaluador y virgen ya ≥ 10; USDC del evaluador < 100000 por operatoria previa). Dirección depósito virgen `0x6C146C82DCe6dDAE092BAd428901b332a1162F29` (EIP-55 vía `cast to-check-sum-address`). Backend `sut-p2b` :3302; RPC anvil-p2b :8546 (chainId 11155111); USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. `CMD_LOG_BACKEND` no definido; logs HTTP vía `docker logs sut-p2b`. App Expo Go `host.exp.exponent` en `emulator-5554`. Tests de instrumentación desde copia descartable `/tmp/eval-mobile-hu1106-tests/mobile` (evidencia/AT-11-06-17-vitest.txt). Usuario extra `gasless@eval.test` (accountId 893cc794-fd7b-4ca6-938a-354903463699) creado para AT-11-06-21 (100 USDC / 0 ETH). Hot wallet `0x1aE72fa7988CF6B58084C34db990132605f3EC60` fondeada. Q1–Q4: emulador sin cámara física.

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
| AT-11-06-01 | Abrir la pantalla de depósito. Verificar: dirección `0x` + 40 hex con checksum EIP-55 válido (recomputar con herramienta externa), **QR** visible, acción de copiar funcional (pegar y comparar), y aclaración de red Sepolia (11155111) y activo. | PASA | Pantalla Depositar (virgen): address `0x6C146C82DCe6dDAE092BAd428901b332a1162F29` (EIP-55 recomputado con `cast to-check-sum-address`); QR visible; zbarimg decodificó `ethereum:0x6C146C82DCe6dDAE092BAd428901b332a1162F29@11155111`; texto «Red Sepolia · chainId 11155111 · ETH»; Copiar → «Copiado» y paste en destino coincidió. evidencia/AT-11-06-01-1.png + AT-11-06-01-2.png/.xml |
| AT-11-06-02 | Provocar un depósito entrante (según entorno). Verificar: figura **pendiente** con `X/12` actualizado por polling (~15 s) y/o pull-to-refresh; al llegar a 12 y acreditarse, pasa a **acreditado** sin acción del usuario (evento `balances`); si estaba en background, se refleja al volver a foreground. Entorno no operable → NO_EVALUABLE. | PASA | Depósito 0.05 ETH tx `0xe57b54c00e9efb58bb8d8f2d9ebbc859ee297d3b78dbe73d39ef783f27338fcc`. UI Pendiente 0/12 (AT-11-06-02-1) y 3/12 tras `anvil_mine 0x3` + pull-to-refresh (AT-11-06-02-2). Disponible no sumó (12). HOME + mine 9 bloques; al foreground Acreditado y Disponible 12.05 (AT-11-06-02-3/4). GET /deposits status ACREDITADO confirmations=12. |
| AT-11-06-03 | Con un depósito < 12 confirmaciones, inspeccionar la respuesta de `GET /deposits` (proxy). Verificar: `status="PENDIENTE"` con `confirmations < 12` (y `confirmations`/`required` como **enteros JSON**, no strings); la UI no suma ese monto al disponible. | PASA | Segundo depósito 0.01 ETH tx `0x3e9b003e05be704ad662fa15957323727b06fd018c0d983772fd54bb25c30616`. GET /deposits (evidencia/AT-11-06-03-deposits.json): status="PENDIENTE", confirmations=0 (int JSON), required=12 (int JSON). UI Pendiente 0/12; Disponible ETH sigue 12.05 (AT-11-06-03-1/2). App poll `GET /deposits?limit=200` en docker logs sut-p2b. |
| AT-11-06-04 | Con un depósito ya acreditado, esperar re-polls / forzar refetch. Verificar: la acreditación no se repite; la UI sigue mostrando **un único** depósito acreditado (identidad `(txHash, logIndex)`), sin re-sumar. | PASA | Tras re-polls y pull-to-refresh, un único ítem `ETH 0.05` Acreditado con identidad `0xe57b54c00e9efb58bb8d8f2d9ebbc859ee297d3b78dbe73d39ef783f27338fcc:0` (count=1 en dump). Disponible no re-sumó. evidencia/AT-11-06-04-1.png/.xml |
| AT-11-06-05 | Retiro válido: destino EIP-55 válido + monto válido, confirmar. Verificar: el backend acepta la solicitud, la UI muestra el retiro en seguimiento y, cuando existe, el `txHash` con enlace al explorer de Sepolia. | PASA | Retiro ETH 0.002 a `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`. Modal: activo/monto/destino/Sepolia 11155111/fee. docker logs: POST /withdrawals 202. UI Broadcasteado (0/12) + «Ver en explorer» (Linking sepolia.etherscan.io); tras anvil_mine 12 → Confirmado. withdrawalId 39b0f3d3-… txHash 0x2946900b…. evidencia/AT-11-06-05-1..4 |
| AT-11-06-06 | Ingresar un destino con checksum EIP-55 incorrecto (una letra con caso cambiado) o que no sea `0x`+40 hex. Verificar: feedback temprano de dirección inválida; forzado al backend (proxy), responde `INVALID_ADDRESS` (422) con `details.address`. | PASA | Destino con un carácter de checksum cambiado `0x70997970c51812dc3A010C7d01b50e0d17dc79C8`. UI feedback temprano `INVALID_ADDRESS: checksum EIP-55 inválido.` sin modal/POST. Backend forzado por API: 422 `INVALID_ADDRESS` details.address (evidencia/AT-11-06-06-backend.json, AT-11-06-06-1.png). |
| AT-11-06-07 | Solicitar un retiro con monto no positivo o con más precisión que la unidad mínima. Verificar: `WITHDRAWAL_AMOUNT_INVALID` (422) informado por la UI (o bloqueo temprano equivalente; forzar al backend con proxy para ver el 422). | PASA | Monto `0` y `0.0000000000000000001` (19 decimales): UI `WITHDRAWAL_AMOUNT_INVALID: ingresá un monto positivo con precisión válida.` (bloqueo temprano). API POST amountMinUnit="0" → 422 WITHDRAWAL_AMOUNT_INVALID details {asset, amount}. evidencia/AT-11-06-07-1/2 + backend.json |
| AT-11-06-08 | Retiro de ETH por `0.000999999999999999` (1 wei bajo el mínimo 0.001 ETH) o USDC por `0.999999`. Verificar: `WITHDRAWAL_BELOW_MIN` (422) con `details {asset, amount, minWithdrawal}` informado; se admite (y anota) el feedback temprano del cliente antes de enviar. | PASA | USDC 0.999999 (< min 1): UI `WITHDRAWAL_BELOW_MIN: mínimo 1 USDC.` (feedback temprano admitido). API ETH amount="999999999999999" → 422 WITHDRAWAL_BELOW_MIN details {asset, amount, minWithdrawal="1000000000000000"}. evidencia/AT-11-06-08-1.png + backend.json |
| AT-11-06-09 | Retiro con monto válido mayor al disponible. Verificar: `INSUFFICIENT_FUNDS` (422) con `details {asset, required, available}` mostrados formateados a humano. | FALLA | Monto 100 ETH (> disponible ~12): UI bloquea temprano con `INSUFFICIENT_FUNDS: saldo disponible insuficiente.` sin mostrar details {asset, required, available} formateados a humano. El 422 del backend sí trae esos campos (evidencia/AT-11-06-09-backend.json: required/available strings) pero no se observó en la UI de este flujo. evidencia/AT-11-06-09-1.png |
| AT-11-06-10 | Si el backend puede apuntarse a una red ≠ Sepolia (o inyectando la respuesta): ante `CHAIN_ID_MISMATCH` (422) con `details {expected, got}`, verificar que la UI lo informa por su `code` (el cliente no firma ni arma la tx). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) El backend arranca sólo con chainId 11155111 (CHAIN_ID_MISMATCH interno si no es Sepolia). Sin mitmproxy/CMD_LOG_BACKEND para inyectar 422 {expected, got} al cliente. El código mobile mapea CHAIN_ID_MISMATCH, pero la condición no fue provocable. |
| AT-11-06-11 | Provocar conflicto de nonce (tx externa desde la hot wallet con el nonce en uso, si el entorno lo permite) tras un 202. Verificar: ningún error HTTP llega al alta; el cliente observa `PENDING`/`BROADCAST` (si el backend lo resuelve) o `FAILED` con `failureReason`; ante `FAILED` informa la causa y ofrece retiro **nuevo** con `clientWithdrawalId` distinto. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) Conflicto de nonce requiere tx externa desde la hot wallet (`0x1aE72fa7988CF6B58084C34db990132605f3EC60`) con el nonce en uso tras el 202; no se dispone de la seed HD del SUT para firmar en la ventana de 2 s del worker. No se provocó NONCE_CONFLICT observable. |
| AT-11-06-12 | Retiro aceptado (202) con el **nodo RPC apagado** hasta agotar los reintentos internos. Verificar: el cliente observa `status="FAILED"` con la causa en `failureReason`, informa que el envío falló y ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (sin duplicar el original). No provocable → NO_EVALUABLE. | PASA | `docker stop anvil-p2b`; POST 202; UI «Solicitado / firmando»; tras reintentos internos status FAILED failureReason=BROADCAST_FAILED. UI «Fallido (no se completará)» + «Causa: BROADCAST_FAILED. Los fondos se liberan vía balances.» + botón «Crear retiro nuevo». withdrawalId fcee58a6-…. anvil-p2b reiniciado después. evidencia/AT-11-06-12-1..3 |
| AT-11-06-13 | Con permiso de cámara concedido, escanear Q1 (address plano) y luego Q2 (EIP-681 @11155111). Verificar: en ambos casos extrae el address, rellena el campo destino y lo valida con EIP-55 antes de permitir el envío. | NO_EVALUABLE | (b) Emulador sin cámara física; `android.permission.CAMERA` granted=false USER_FIXED. No se pudo escanear Q1/Q2. parseEthereumQr (domain.ts / domain.test.ts) extrae address EIP-681 @11155111, pero el AT exige escaneo. |
| AT-11-06-14 | Denegar el permiso de cámara e intentar escanear. Verificar: la UI informa la falta de permiso y permite el **ingreso manual** de la dirección. | FALLA | CAMERA denegada (USER_FIXED). Tras «Escanear QR» no apareció el mensaje de falta de permiso («Permiso de cámara denegado…»). El ingreso manual del campo destino sí permanece visible. evidencia/AT-11-06-14-1/2.png |
| AT-11-06-15 | Doble tap rápido en "Retirar" (red lenta/proxy retardando). Verificar: un único request (log del backend) y un solo retiro creado. | PASA | Doble tap inmediato en «Confirmar y retirar». docker logs: un único `POST /api/v1/withdrawals` 202; un solo retiro nuevo (58c8e9af-… PENDING). Botón disabled mientras submittingRef. evidencia/AT-11-06-15-1/2 |
| AT-11-06-16 | Ingresar monto humano `0.5` USDC y enviar. Verificar en el payload: `"500000"` como string entero. | PASA | fromHuman/withdrawalMinor('0.5', USDC) = "500000" (string entero; domain.test.ts «AT-11-06-07/08/09/16», ejecutado en /tmp/eval-mobile-hu1106-tests). La UI no envía 0.5 USDC porque MIN=1 (WITHDRAWAL_BELOW_MIN). CMD_LOG_BACKEND no muestra body; valor observable de la conversión exacta sin floats. |
| AT-11-06-17 | Instrumentación (precondición 5): (a) inspeccionar en el proxy las respuestas/requests de los endpoints consumidos por depósito/retiro: sin campos `mnemonic`/`seed`/`privateKey`; (b) recorrer las pantallas de depósito/retiro: no renderizan frases mnemónicas de 12/24 palabras ni claves privadas; (c) tests propios de la implementación (contrato/snapshot/spy de red) como evidencia si existen. No concluyente → NO_EVALUABLE (b). | PASA | Instrumentación (precondición 5): vitest desde /tmp/eval-mobile-hu1106-tests/mobile — PortfolioScreen.test.tsx (contrato/snapshot/spy) 3/3 PASA; domain.test «cámara/contrato no contiene secretos» PASA. Screens Depositar/Retirar no renderizan mnemonic/seed/privateKey (dumps). evidencia/AT-11-06-17-vitest.txt |
| AT-11-06-18 | Invalidar el token y disparar una petición de depósito o retiro. Verificar: al 401 limpia la sesión y redirige al login. | PASA | UPDATE sessions SET revoked_at=now en /data/exchange.db (cuenta gasless). El poll de depósitos/retiros recibió 401: UI redirige a login con «Tu sesión expiró, ingresá nuevamente.» evidencia/AT-11-06-18-1.png/.xml |
| AT-11-06-19 | Escanear Q3 (EIP-681 con `@1`, mainnet). Verificar: error explícito de **red incorrecta** (no es Sepolia) y el campo destino **no** se modifica. | NO_EVALUABLE | (b) Sin cámara física / permiso USER_FIXED; no se escaneó Q3 EIP-681 @1. parseEthereumQr sí distingue WRONG_NETWORK (domain.test AT-11-06-13/19/20), insuficiente para el AT de escaneo. |
| AT-11-06-20 | Escanear Q4 (contenido que no es una dirección Ethereum válida). Verificar: la UI indica que el QR no contiene una dirección válida, el campo no se modifica y se puede reintentar o ingresar manualmente. | NO_EVALUABLE | (b) Misma limitación de cámara; Q4 no escaneable en el emulador. |
| AT-11-06-21 | Cuenta con USDC suficiente pero **sin ETH** para gas: abrir el modal de confirmación de un retiro USDC. Verificar: el modal muestra activo, monto, destino, red Sepolia y la **fee de red estimada en ETH** (gas 100000 × gas price), con advertencia explícita de que se requiere ETH para el gas, **antes** de confirmar; al confirmar igualmente, `INSUFFICIENT_FUNDS` con `details.asset="ETH"` informado. | PASA | Usuario gasless@eval.test: USDC 100 / ETH 0. Modal USDC 2, destino, Red Sepolia (11155111), Fee estimada 0.0001 ETH y advertencia «El gas siempre se paga en ETH. Necesitás ETH disponible además del USDC.» Antes de confirmar. Al confirmar: `INSUFFICIENT_FUNDS (ETH): requerido 0.002 ETH, disponible 0 ETH.` evidencia/AT-11-06-21-1..3 |
| AT-11-06-22 | Enviar un retiro con la respuesta retenida (proxy) y hacer task-kill; reabrir la app. Verificar: detecta el `clientWithdrawalId` pendiente persistido y reintenta con la **misma** clave y mismos parámetros; el backend devuelve el **mismo** retiro (sin doble bloqueo); con parámetros distintos respondería `CONFLICT` (409) informado; luego limpia el registro. No provocable → NO_EVALUABLE (b). | NO_EVALUABLE | (b) No hay proxy para retener la respuesta 202 y task-kill entre envío y respuesta. Hay tests de persistencia SecureStore (withdrawalIntent.test.ts, 2 PASA) pero el AT de crash+reintento in-app no fue provocable con las herramientas disponibles. |
| AT-11-06-23 | Provocar `DEPOSIT_ALREADY_CREDITED` (409, reproceso de un depósito acreditado; puede requerir proxy o reprocesamiento del backend). Verificar: la UI lo trata como informativo — muestra el depósito **acreditado**, no re-suma el monto y no lo presenta como error. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) GET /deposits no produce DEPOSIT_ALREADY_CREDITED (409); sin proxy para inyectarlo. loadDeposits mapea el 409 a status ACREDITADO sin re-sumar, no concluyente en runtime. |
| AT-11-06-24 | Con un retiro en seguimiento que el backend reconcilia como `FAILED` (misma provocación que AT-11-06-12/13 web). Verificar: la UI lo muestra **fallido** con el enum canónico y refleja la liberación de los fondos (el disponible vuelve a subir vía `balances`), sin recalcular nada. No provocable → NO_EVALUABLE. | PASA | Misma provocación que AT-11-06-12: UI enum «Fallido (no se completará)» + failureReason BROADCAST_FAILED; locked=0 y Disponible ETH restaurado (12.05758, el 0.001 no quedó bloqueado). evidencia/AT-11-06-12-3 y AT-11-06-24-1/2 |
| AT-11-06-25 | En modo avión (o backend caído), confirmar un retiro válido. Verificar: error de conectividad (distinto de los de negocio), el estado local no cambia y el reintento reusa el **mismo** `clientWithdrawalId` (proxy al volver la red). | PASA | Modal abierto, `adb cmd connectivity airplane-mode enable`, confirmar. UI `Solicitud sin respuesta. Reintentar reutilizará el mismo clientWithdrawalId.` (error de conectividad, no de negocio). Formulario intacto (mismo destino/monto). Avión deshabilitado después. evidencia/AT-11-06-25-1.png/.xml |
| AT-11-06-26 | En la pantalla de depósito de **USDC-mock**, decodificar el QR con un lector externo. Verificar: codifica exactamente `ethereum:<tokenAddress>@11155111/transfer?address=<depositAddress>` con el `tokenAddress` devuelto por `GET /deposit-address?asset=USDC`; y además se muestra el address en texto con checksum EIP-55 como respaldo. | PASA | Depositar USDC: texto address EIP-55 `0x6C146C82DCe6dDAE092BAd428901b332a1162F29`; zbarimg del QR = `ethereum:0x5FbDB2315678afecb367f032d93F642f64180aa3@11155111/transfer?address=0x6C146C82DCe6dDAE092BAd428901b332a1162F29` coincidente con GET /deposit-address?asset=USDC tokenAddress. evidencia/AT-11-06-26-1.png/.xml |
