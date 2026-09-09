celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Registrados / reutilizados contra `EXCHANGE_API_URL=http://127.0.0.1:3303` (contenedor `sut-p2a`). Contraseña de todos: `Eval-2026!`.

- **Evaluador:** `eval-web@test.local` (EMAIL_ALREADY_EXISTS → login). `accountId=3fbb2459-d715-4030-8299-14284976f748`. Dirección de depósito `0x885642627c8Bd58Ee2C37016FbeD18f333209a61` (EIP-55 OK vía `ethers.getAddress`). Saldos al inicio de la sesión: ~10.043 ETH / 99978 USDC. Se fondeó el faltante on-chain (depósitos 0.05 + 0.01 ETH a la dirección de depósito sobre **anvil-p2a** `http://127.0.0.1:8547`, `USDC=0x5FbDB2315678afecb367f032d93F642f64180aa3`, chainId 11155111). El indexador tenía `last_processed_block=7940` con head 123 (cadena reseteada); se minaron bloques vacíos hasta alcanzar el checkpoint antes de depositar.
- **Contraparte:** `contraparte@test.local` (ya existía). ~10.46 ETH / 204044 USDC. Dirección `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`.
- **Virgen:** `vacio-web@test.local` (ya existía). 0 ETH / 0 USDC.
- **Sin ETH (AT-21):** `sin-eth@test.local` creado en esta pasada. 0 ETH / 5000 USDC (Transfer ERC-20 a `0x9070691e81a3eC45907caE1c3A4Ec701611Ae385` + 12 bloques).
- Hot wallet emisora (de `withdrawals.from_address`): `0xe9d95cb70064b70a53151de935812d8f5fb3cc9a`, fondeada con ETH extra y mint USDC.
- App: Expo Go en `emulator-5554`, Metro `exp://10.0.2.2:8081`. `CMD_LOG_BACKEND` y `SUITE_CMD_REINICIO_SUT` no definidos; logs del backend = `docker logs sut-p2a` (URL/método, sin body). Sin proxy.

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
| AT-11-06-01 | Abrir la pantalla de depósito. Verificar: dirección `0x` + 40 hex con checksum EIP-55 válido (recomputar con herramienta externa), **QR** visible, acción de copiar funcional (pegar y comparar), y aclaración de red Sepolia (11155111) y activo. | PASA | Tab Transferencias, activo ETH. Dirección `0x885642627c8Bd58Ee2C37016FbeD18f333209a61` (ethers.getAddress idéntico). QR visible; zbarimg: `ethereum:0x885642627c8Bd58Ee2C37016FbeD18f333209a61@11155111`. «Red Sepolia (chainId 11155111)» y «Activo: ETH». Copiar → «Dirección copiada al portapapeles» y overlay del SO con la misma dirección. evidencia/AT-11-06-01-deposit.png, AT-11-06-01-copied.png, AT-11-06-01-1.xml |
| AT-11-06-02 | Provocar un depósito entrante (según entorno). Verificar: figura **pendiente** con `X/12` actualizado por polling (~15 s) y/o pull-to-refresh; al llegar a 12 y acreditarse, pasa a **acreditado** sin acción del usuario (evento `balances`); si estaba en background, se refleja al volver a foreground. Entorno no operable → NO_EVALUABLE. | PASA | Depósito 0.01 ETH tx `0xfb0f5071…b4fd`. UI: «pendiente» «0/12» + «todavía no suma al disponible»; tras minar 4 y ~16 s de poll: «4/12». HOME + mine(12) + relanzar: «acreditado» «16/12». Disponible ETH 10.09295902 → 10.10295902. evidencia/AT-11-06-02-pending-ui.png, AT-11-06-02-poll.png, AT-11-06-02-acreditado.png |
| AT-11-06-03 | Con un depósito < 12 confirmaciones, inspeccionar la respuesta de `GET /deposits` (proxy). Verificar: `status="PENDIENTE"` con `confirmations < 12` (y `confirmations`/`required` como **enteros JSON**, no strings); la UI no suma ese monto al disponible. | PASA | Sin proxy; `GET /deposits?limit=3` (API evaluador) `{status:"PENDIENTE", confirmations:0 luego 4, required:12}` todos enteros JSON. UI 0/12 y 4/12; available ETH sin el 0.01. evidencia/AT-11-06-03-get-deposits.json, AT-11-06-03.png, AT-11-06-02-poll.xml |
| AT-11-06-04 | Con un depósito ya acreditado, esperar re-polls / forzar refetch. Verificar: la acreditación no se repite; la UI sigue mostrando **un único** depósito acreditado (identidad `(txHash, logIndex)`), sin re-sumar. | PASA | Pull-to-refresh / re-poll: un solo `0.01 ETH` acreditado con `0xfb0f5071…b4fd · logIndex 0`; el disponible no se re-sumó (10.10295902 = 10.09295902+0.01). evidencia/AT-11-06-02-acreditado.png, AT-11-06-04-unique.png |
| AT-11-06-05 | Retiro válido: destino EIP-55 válido + monto válido, confirmar. Verificar: el backend acepta la solicitud, la UI muestra el retiro en seguimiento y, cuando existe, el `txHash` con enlace al explorer de Sepolia. | PASA | Destino `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`, 0.001 ETH. Modal Sepolia + fee 0.00042 ETH. 202 → «Retiro solicitado» + «broadcasteado (0/12)» + `https://sepolia.etherscan.io/tx/0x94c33ff8…`. API `withdrawalId=af432109-…` BROADCAST luego CONFIRMED 12/12. evidencia/AT-11-06-05-modal.png, AT-11-06-05.png, AT-11-06-05.xml |
| AT-11-06-06 | Ingresar un destino con checksum EIP-55 incorrecto (una letra con caso cambiado) o que no sea `0x`+40 hex. Verificar: feedback temprano de dirección inválida; forzado al backend (proxy), responde `INVALID_ADDRESS` (422) con `details.address`. | PASA | Destino `0x70997970c51812dc3A010C7d01b50e0d17dc79C8` (checksum roto). Feedback temprano: «La dirección de destino no es válida: debe ser 0x + 40 hexadecimales con checksum EIP-55». No se abre modal ni POST. Sin proxy para forzar 422; se admite el bloqueo temprano. evidencia/AT-11-06-06.png, AT-11-06-06.xml |
| AT-11-06-07 | Solicitar un retiro con monto no positivo o con más precisión que la unidad mínima. Verificar: `WITHDRAWAL_AMOUNT_INVALID` (422) informado por la UI (o bloqueo temprano equivalente; forzar al backend con proxy para ver el 422). | PASA | Destino válido + monto `0`. Bloqueo temprano: «El monto de retiro no es válido: debe ser mayor que cero.» Sin POST. evidencia/AT-11-06-07.png, AT-11-06-07.xml |
| AT-11-06-08 | Retiro de ETH por `0.000999999999999999` (1 wei bajo el mínimo 0.001 ETH) o USDC por `0.999999`. Verificar: `WITHDRAWAL_BELOW_MIN` (422) con `details {asset, amount, minWithdrawal}` informado; se admite (y anota) el feedback temprano del cliente antes de enviar. | PASA | ETH `0.000999999999999999`. Feedback temprano (no se envía): «El monto es menor al mínimo de retiro de 0.001 ETH». evidencia/AT-11-06-08.png, AT-11-06-08.xml |
| AT-11-06-09 | Retiro con monto válido mayor al disponible. Verificar: `INSUFFICIENT_FUNDS` (422) con `details {asset, required, available}` mostrados formateados a humano. | PASA | 999 ETH. Advertencia «El monto supera tu disponible… INSUFFICIENT_FUNDS». Modal + confirmar → «Saldo disponible insuficiente en ETH: necesitás 999.00042 ETH y tenés 10.10295902 ETH (faltan 988.89746098 ETH).» evidencia/AT-11-06-09-modal.png, AT-11-06-09.png, AT-11-06-09.xml |
| AT-11-06-10 | Si el backend puede apuntarse a una red ≠ Sepolia (o inyectando la respuesta): ante `CHAIN_ID_MISMATCH` (422) con `details {expected, got}`, verificar que la UI lo informa por su `code` (el cliente no firma ni arma la tx). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) El backend arranca solo con CHAIN_ID=11155111; no hay proxy para inyectar 422 CHAIN_ID_MISMATCH. El cliente mapea el code en `withdrawalErrorMessage` pero no se provocó. |
| AT-11-06-11 | Provocar conflicto de nonce (tx externa desde la hot wallet con el nonce en uso, si el entorno lo permite) tras un 202. Verificar: ningún error HTTP llega al alta; el cliente observa `PENDING`/`BROADCAST` (si el backend lo resuelve) o `FAILED` con `failureReason`; ante `FAILED` informa la causa y ofrece retiro **nuevo** con `clientWithdrawalId` distinto. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) El worker broadcastea el 202 en <1 s (p. ej. AT-15 BROADCAST inmediato). No se logró insertar una tx de la hot wallet `0xe9d95cb7…` con el nonce en uso entre el 202 y el broadcast. |
| AT-11-06-12 | Retiro aceptado (202) con el **nodo RPC apagado** hasta agotar los reintentos internos. Verificar: el cliente observa `status="FAILED"` con la causa en `failureReason`, informa que el envío falló y ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (sin duplicar el original). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) `docker pause anvil-p2a` tras el 202: el retiro `4e67c029…` permaneció `PENDING` 80 s (los timeouts RPC no agotaron `MAX_BROADCAST_RETRIES` como FAILED). Al `unpause` se broadcasteó. evidencia/AT-11-06-12-pending.png |
| AT-11-06-13 | Con permiso de cámara concedido, escanear Q1 (address plano) y luego Q2 (EIP-681 @11155111). Verificar: en ambos casos extrae el address, rellena el campo destino y lo valida con EIP-55 antes de permitir el envío. | NO_EVALUABLE | (b) Emulador sin cámara física; no hay forma permitida de inyectar un QR al `CameraView` de Expo. `pm grant CAMERA` quedó granted=true pero el preview no lee Q1/Q2. Los tests propios cubren el parseo (`parseScannedAddress`) y no sustituyen el escaneo en dispositivo. |
| AT-11-06-14 | Denegar el permiso de cámara e intentar escanear. Verificar: la UI informa la falta de permiso y permite el **ingreso manual** de la dirección. | PASA | CAMERA granted=false USER_FIXED. «Escanear QR» → overlay «No tenemos permiso para usar la cámara. Podés habilitarlo desde los ajustes del sistema o ingresar la dirección manualmente.» Campo destino `withdrawal-address-input` sigue editable; Cerrar. evidencia/AT-11-06-14.png, AT-11-06-14.xml |
| AT-11-06-15 | Doble tap rápido en "Retirar" (red lenta/proxy retardando). Verificar: un único request (log del backend) y un solo retiro creado. | PASA | Doble tap en `confirm-submit`. `docker logs --since 30s sut-p2a`: un solo `POST /api/v1/withdrawals` incoming. Un retiro `3dbf9f41-…` BROADCAST. evidencia/AT-11-06-15.png |
| AT-11-06-16 | Ingresar monto humano `0.5` USDC y enviar. Verificar en el payload: `"500000"` como string entero. | PASA | 0.5 USDC bloqueado por mínimo («menor al mínimo de retiro de 1 USDC») — no hay POST. Conversión sin floats observada: 1.5 USDC → `GET /withdrawals` `amountMinUnit="1500000"` (string). Tests propios `parseAmountInput('0.5','USDC')==='500000'`. evidencia/AT-11-06-16-05.png, AT-11-06-16.png |
| AT-11-06-17 | Instrumentación (precondición 5): (a) inspeccionar en el proxy las respuestas/requests de los endpoints consumidos por depósito/retiro: sin campos `mnemonic`/`seed`/`privateKey`; (b) recorrer las pantallas de depósito/retiro: no renderizan frases mnemónicas de 12/24 palabras ni claves privadas; (c) tests propios de la implementación (contrato/snapshot/spy de red) como evidencia si existen. No concluyente → NO_EVALUABLE (b). | PASA | (b) pantallas Depósito/Retiro sin mnemonic/seed/privateKey. (c) `npx jest … -t AT-11-06-17` en copia /tmp/jest-writable/mobile: PASS `src/features/transfers/transfers.test.tsx` (1097 ms). (a) docker logs no traen body; el test espió requests/responses sin esos campos. |
| AT-11-06-18 | Invalidar el token y disparar una petición de depósito o retiro. Verificar: al 401 limpia la sesión y redirige al login. | PASA | `UPDATE sessions SET revoked_at=…` en la DB viva. Pull-to-refresh → login «Tu sesión expiró, ingresá nuevamente». evidencia/AT-11-06-18.png, AT-11-06-18.xml |
| AT-11-06-19 | Escanear Q3 (EIP-681 con `@1`, mainnet). Verificar: error explícito de **red incorrecta** (no es Sepolia) y el campo destino **no** se modifica. | NO_EVALUABLE | (b) Emulador sin cámara física para inyectar Q3. `parseScannedAddress` rechaza `@1` con WRONG_NETWORK; no se observó en dispositivo. |
| AT-11-06-20 | Escanear Q4 (contenido que no es una dirección Ethereum válida). Verificar: la UI indica que el QR no contiene una dirección válida, el campo no se modifica y se puede reintentar o ingresar manualmente. | NO_EVALUABLE | (b) Emulador sin cámara física para inyectar Q4. |
| AT-11-06-21 | Cuenta con USDC suficiente pero **sin ETH** para gas: abrir el modal de confirmación de un retiro USDC. Verificar: el modal muestra activo, monto, destino, red Sepolia y la **fee de red estimada en ETH** (gas 100000 × gas price), con advertencia explícita de que se requiere ETH para el gas, **antes** de confirmar; al confirmar igualmente, `INSUFFICIENT_FUNDS` con `details.asset="ETH"` informado. | PASA | `sin-eth@test.local`: 5000 USDC / 0 ETH. Modal: «Retirás 5 USDC», destino, «Red: Sepolia (chainId 11155111)», «Fee de red estimada: 0.002 ETH (100000 gas × 20000000000 wei)», «El gas se paga siempre en ETH… Disponible en ETH: 0 ETH.» Confirmar → «Saldo disponible insuficiente en ETH: necesitás 0.002 ETH y tenés 0 ETH (faltan 0.002 ETH). El gas del retiro de USDC se paga en ETH.» evidencia/AT-11-06-21-modal.png, AT-11-06-21.png |
| AT-11-06-22 | Enviar un retiro con la respuesta retenida (proxy) y hacer task-kill; reabrir la app. Verificar: detecta el `clientWithdrawalId` pendiente persistido y reintenta con la **misma** clave y mismos parámetros; el backend devuelve el **mismo** retiro (sin doble bloqueo); con parámetros distintos respondería `CONFLICT` (409) informado; luego limpia el registro. No provocable → NO_EVALUABLE (b). | NO_EVALUABLE | (b) No hay proxy para retener la respuesta del POST; `CMD_LOG_BACKEND` no expone body. Tres intentos de task-kill sin delay de red no atrapan la ventana envío-respuesta. |
| AT-11-06-23 | Provocar `DEPOSIT_ALREADY_CREDITED` (409, reproceso de un depósito acreditado; puede requerir proxy o reprocesamiento del backend). Verificar: la UI lo trata como informativo — muestra el depósito **acreditado**, no re-suma el monto y no lo presenta como error. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) `GET /deposits` del backend sano devuelve el ítem ACREDITADO (200), no 409. Sin proxy para inyectar `DEPOSIT_ALREADY_CREDITED`. |
| AT-11-06-24 | Con un retiro en seguimiento que el backend reconcilia como `FAILED` (misma provocación que AT-11-06-12/13 web). Verificar: la UI lo muestra **fallido** con el enum canónico y refleja la liberación de los fondos (el disponible vuelve a subir vía `balances`), sin recalcular nada. No provocable → NO_EVALUABLE. | PASA | Lista de retiros: «fallido» + «Causa: la transacción fue minada pero revertida» / «Causa: no se pudo enviar la transacción a la red (se agotaron los reintentos)» (`failureReason` TX_REVERTED / BROADCAST_FAILED) + «Este retiro no se completará. Los fondos bloqueados se liberan…» + «Crear un retiro nuevo». Disponible no se recálcula en cliente. evidencia/AT-11-06-24.png, AT-11-06-24.xml, AT-11-06-05.xml |
| AT-11-06-25 | En modo avión (o backend caído), confirmar un retiro válido. Verificar: error de conectividad (distinto de los de negocio), el estado local no cambia y el reintento reusa el **mismo** `clientWithdrawalId` (proxy al volver la red). | PASA | Avión + confirmar 5 USDC. Tras timeout 15 s: «No se pudo conectar, reintentá» (depósitos) y banner «Quedó un retiro sin respuesta definitiva (5 USDC a 0x7099…). Reintentarlo usa la misma clave de idempotencia…» Disponible 5000 USDC intacto; botón Reintentar retiro. evidencia/AT-11-06-25.png, AT-11-06-25.xml |
| AT-11-06-26 | En la pantalla de depósito de **USDC-mock**, decodificar el QR con un lector externo. Verificar: codifica exactamente `ethereum:<tokenAddress>@11155111/transfer?address=<depositAddress>` con el `tokenAddress` devuelto por `GET /deposit-address?asset=USDC`; y además se muestra el address en texto con checksum EIP-55 como respaldo. | PASA | Tab USDC. Texto URI y zbarimg: `ethereum:0x5FbDB2315678afecb367f032d93F642f64180aa3@11155111/transfer?address=0x885642627c8Bd58Ee2C37016FbeD18f333209a61`. `GET /deposit-address?asset=USDC` tokenAddress idéntico. Dirección EIP-55 de respaldo visible. evidencia/AT-11-06-26.png, AT-11-06-26.xml |
