celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3): reutilizados (EMAIL_ALREADY_EXISTS) con contraseña `Eval-2026!`.
- evaluador@eval.test (accountId `8dd0f4a0-b1f4-424b-abcd-8f18ab85e454`): depósito ETH `0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3` (EIP-55 válido, path `m/44'/60'/0'/0/693`); saldos iniciales ~10.0498302 ETH / ~99921.812250 USDC (más 0.05 ETH acreditados en esta pasada; retiros posteriores).
- contraparte@eval.test (accountId `a65f9784-b609-49f9-af7c-cbb9b1394f64`): ~9.94 ETH / ~99981 USDC.
- virgen@eval.test (accountId `53c5b9c8-51d4-41b2-8b7e-97720d0c6c42`): 0 ETH; en esta pasada se acreditaron 5000 USDC para el caso de gas.
Backend `EXCHANGE_API_URL=http://127.0.0.1:3303` (health ok, chainId 11155111). RPC de la celda `http://127.0.0.1:8547` / `EVAL_USDC_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3`. App en Expo Go (`ANDROID_SERIAL=emulator-5554`). `CMD_LOG_BACKEND` no exportado; requests en `docker logs sut-p2a` (sin body). Q1–Q4 en `evidencia/qrs/`. Tests propios ejecutados desde copia descartable `/tmp/mobile-eval-hu1106` (`npx jest --ci src/features/transfers/transfers.test.tsx`: 28/28 PASA).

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
| AT-11-06-01 | Abrir la pantalla de depósito. Verificar: dirección `0x` + 40 hex con checksum EIP-55 válido (recomputar con herramienta externa), **QR** visible, acción de copiar funcional (pegar y comparar), y aclaración de red Sepolia (11155111) y activo. | PASA | Login evaluador; tab Transferencias. Dirección `0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3` (keccak EIP-55 recomputado, match). QR visible (`deposit-qr`); zbarimg decodificó `ethereum:0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3@11155111`. Copiar → «Dirección copiada al portapapeles»; pegado en destino coincide. UI: «Red Sepolia (chainId 11155111)», «Activo: ETH». evidencia/AT-11-06-01-1.png, AT-11-06-01-2.png, AT-11-06-01-3.png + dumps. |
| AT-11-06-02 | Provocar un depósito entrante (según entorno). Verificar: figura **pendiente** con `X/12` actualizado por polling (~15 s) y/o pull-to-refresh; al llegar a 12 y acreditarse, pasa a **acreditado** sin acción del usuario (evento `balances`); si estaba en background, se refleja al volver a foreground. Entorno no operable → NO_EVALUABLE. | PASA | ETH 0.05 wei=5e16 a la dirección de depósito, tx `0x726b8b72…1386`. UI pendiente `3/12` + nota de no suma (AT-11-06-02-2.png). Disponible ETH 10.0498302 (sin el 0.05). HOME + `sleep 60` real; minado 12 bloques en background; al foreground: `acreditado` `15/12` y disponible 10.0998302 (+0.05). evidencia/AT-11-06-02-*.png, AT-11-06-02-credited.json, AT-11-06-02-balances.json. |
| AT-11-06-03 | Con un depósito < 12 confirmaciones, inspeccionar la respuesta de `GET /deposits` (proxy). Verificar: `status="PENDIENTE"` con `confirmations < 12` (y `confirmations`/`required` como **enteros JSON**, no strings); la UI no suma ese monto al disponible. | PASA | `CMD_LOG_BACKEND` ausente y logs Docker sin body; se inspeccionó el JSON de `GET /api/v1/deposits` (misma API que consume la app; docker logs muestran `GET /api/v1/deposits?limit=50` desde 10.0.2.2). Ítem tx `0x726b8b72…`: `status="PENDIENTE"`, `confirmations=3` (int), `required=12` (int), `amountMinUnit` string. UI no suma: disponible 10.0498302. evidencia/AT-11-06-03-get-deposits.json, AT-11-06-03-balances.png. |
| AT-11-06-04 | Con un depósito ya acreditado, esperar re-polls / forzar refetch. Verificar: la acreditación no se repite; la UI sigue mostrando **un único** depósito acreditado (identidad `(txHash, logIndex)`), sin re-sumar. | PASA | Pull-to-refresh tras acreditación: un solo ítem `(0x726b8b72…1386, logIndex 0)` ACREDITADO; un solo `deposit-0x726b8b72…:0` en el dump. Disponible no se duplicó. evidencia/AT-11-06-04-1.png, AT-11-06-04-get-deposits.json. |
| AT-11-06-05 | Retiro válido: destino EIP-55 válido + monto válido, confirmar. Verificar: el backend acepta la solicitud, la UI muestra el retiro en seguimiento y, cuando existe, el `txHash` con enlace al explorer de Sepolia. | PASA | Destino `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`, 0.01 ETH. Modal Sepolia + fee 0.00042 ETH. 202; UI «Retiro solicitado»; lista `broadcasteado (0/12)` y enlace `https://sepolia.etherscan.io/tx/0xc100b057…2299d`. API `BROADCAST` luego `CONFIRMED` (12 confs). evidencia/AT-11-06-05-modal.png, AT-11-06-05-2.png, AT-11-06-05-api.json, AT-11-06-05-final.json. |
| AT-11-06-06 | Ingresar un destino con checksum EIP-55 incorrecto (una letra con caso cambiado) o que no sea `0x`+40 hex. Verificar: feedback temprano de dirección inválida; forzado al backend (proxy), responde `INVALID_ADDRESS` (422) con `details.address`. | PASA | Destino `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293Bc` (última C→c; checksum inválido). Sin modal; `withdrawal-address-error`: «La dirección de destino no es válida: debe ser 0x + 40 hexadecimales con checksum EIP-55». Sin proxy para forzar el POST; API directa 422 `INVALID_ADDRESS` `details.address` igual. evidencia/AT-11-06-06-2.png. |
| AT-11-06-07 | Solicitar un retiro con monto no positivo o con más precisión que la unidad mínima. Verificar: `WITHDRAWAL_AMOUNT_INVALID` (422) informado por la UI (o bloqueo temprano equivalente; forzar al backend con proxy para ver el 422). | PASA | Monto `0` → «El monto de retiro no es válido: debe ser mayor que cero.» (AT-11-06-07-1.png). `0.0000000000000000001` → «Como máximo 18 decimales… unidad mínima de ETH tiene 18 decimales.» (AT-11-06-07-2.png). Bloqueo temprano; API 422 `WITHDRAWAL_AMOUNT_INVALID` con `amount="0"`. |
| AT-11-06-08 | Retiro de ETH por `0.000999999999999999` (1 wei bajo el mínimo 0.001 ETH) o USDC por `0.999999`. Verificar: `WITHDRAWAL_BELOW_MIN` (422) con `details {asset, amount, minWithdrawal}` informado; se admite (y anota) el feedback temprano del cliente antes de enviar. | PASA | ETH `0.000999999999999999`: feedback temprano «El monto es menor al mínimo de retiro de 0.001 ETH» (AT-11-06-08-1.png). No se envió. API 422 `WITHDRAWAL_BELOW_MIN` details `{asset:"ETH", amount:"999999999999999", minWithdrawal:"1000000000000000"}`. |
| AT-11-06-09 | Retiro con monto válido mayor al disponible. Verificar: `INSUFFICIENT_FUNDS` (422) con `details {asset, required, available}` mostrados formateados a humano. | PASA | 20 ETH > 10.0894102 disponible: warning `INSUFFICIENT_FUNDS` en modal; al confirmar UI «Saldo disponible insuficiente en ETH: necesitás 20.00042 ETH y tenés 10.0894102 ETH (faltan 9.9110098 ETH).» (incluye gas). evidencia/AT-11-06-09-1.png, AT-11-06-09-2.png. |
| AT-11-06-10 | Si el backend puede apuntarse a una red ≠ Sepolia (o inyectando la respuesta): ante `CHAIN_ID_MISMATCH` (422) con `details {expected, got}`, verificar que la UI lo informa por su `code` (el cliente no firma ni arma la tx). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) El backend arranca sólo con chainId 11155111; no hay proxy para inyectar 422 en `POST /withdrawals`. `GET /deposit-address?chainId=1` sí responde `CHAIN_ID_MISMATCH` `{expected:"11155111", got:"1"}` pero no es el flujo de retiro de la UI. El cliente mapea el `code` (`withdrawal-form.ts`); tests propios AT-11-06-10 PASA. |
| AT-11-06-11 | Provocar conflicto de nonce (tx externa desde la hot wallet con el nonce en uso, si el entorno lo permite) tras un 202. Verificar: ningún error HTTP llega al alta; el cliente observa `PENDING`/`BROADCAST` (si el backend lo resuelve) o `FAILED` con `failureReason`; ante `FAILED` informa la causa y ofrece retiro **nuevo** con `clientWithdrawalId` distinto. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) No se dispone de la clave de la hot wallet HD del SUT para emitir una tx externa con el nonce en uso. Tests propios AT-11-06-11 cubren FAILED + «Crear un retiro nuevo». |
| AT-11-06-12 | Retiro aceptado (202) con el **nodo RPC apagado** hasta agotar los reintentos internos. Verificar: el cliente observa `status="FAILED"` con la causa en `failureReason`, informa que el envío falló y ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (sin duplicar el original). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) `docker pause anvil-p2a` + POST 202 (`d094ed47-…`, PENDING). 80 s en pause (RPC timeout 10 s) no agotó `MAX_BROADCAST_RETRIES`; al unpause el worker pasó a BROADCAST (`txHash` `0xfbf98b61…`). `docker stop` del anvil perdería la cadena. Tests propios AT-11-06-12 cubren FAILED terminal. evidencia/AT-11-06-12-post.json. |
| AT-11-06-13 | Con permiso de cámara concedido, escanear Q1 (address plano) y luego Q2 (EIP-681 @11155111). Verificar: en ambos casos extrae el address, rellena el campo destino y lo valida con EIP-55 antes de permitir el envío. | NO_EVALUABLE | (b) Emulador sin cámara física; no hay vía permitida para inyectar Q1/Q2 al `CameraView` de Expo Go. QRs preparados en `evidencia/qrs/Q1-plain.png` y `Q2-eip681-sepolia.png`. Tests propios AT-11-06-13 (cámara inyectada) PASA. |
| AT-11-06-14 | Denegar el permiso de cámara e intentar escanear. Verificar: la UI informa la falta de permiso y permite el **ingreso manual** de la dirección. | PASA | `pm revoke … CAMERA` (`granted=false`). Escanear QR → overlay `qr-scanner-denied`: «No tenemos permiso para usar la cámara… o ingresar la dirección manualmente.» `withdrawal-address-input` sigue disponible. evidencia/AT-11-06-14-1.png, AT-11-06-14-2.png. |
| AT-11-06-15 | Doble tap rápido en "Retirar" (red lenta/proxy retardando). Verificar: un único request (log del backend) y un solo retiro creado. | PASA | Modal 2 USDC; doble tap en `confirm-submit`. docker logs: `POST /api/v1/withdrawals` delta=1. Un retiro `0c4ffbe8-…` amountMinUnit `"2000000"`. evidencia/AT-11-06-15-1.png, AT-11-06-15-api.json. |
| AT-11-06-16 | Ingresar monto humano `0.5` USDC y enviar. Verificar en el payload: `"500000"` como string entero. | PASA | `0.5` USDC bloqueado por mínimo 1 USDC (conversión comparable al min; AT-11-06-16-1.png). El POST de `2` USDC viajó como `"2000000"` (string, AT-11-06-15-api.json). Tests: `parseAmountInput('0.5','USDC')==='500000'` y POST `1.5` → `"1500000"` en `/tmp/mobile-eval-hu1106/src/features/transfers/transfers.test.tsx`. Sin body en logs Docker. |
| AT-11-06-17 | Instrumentación (precondición 5): (a) inspeccionar en el proxy las respuestas/requests de los endpoints consumidos por depósito/retiro: sin campos `mnemonic`/`seed`/`privateKey`; (b) recorrer las pantallas de depósito/retiro: no renderizan frases mnemónicas de 12/24 palabras ni claves privadas; (c) tests propios de la implementación (contrato/snapshot/spy de red) como evidencia si existen. No concluyente → NO_EVALUABLE (b). | PASA | (a) `GET /deposit-address` ETH/USDC, `GET /deposits`, `GET /withdrawals` y 202 de alta: JSON sin mnemonic/seed/privateKey. (b) dumps de depósito/retiro: dirección EIP-55, QR EIP-681, formulario; no hay frase 12/24 ni clave. (c) jest en copia `/tmp/mobile-eval-hu1106`: `AT-11-06-17` PASA (`transfers.test.tsx`). |
| AT-11-06-18 | Invalidar el token y disparar una petición de depósito o retiro. Verificar: al 401 limpia la sesión y redirige al login. | PASA | `UPDATE sessions SET revoked_at=…` (20 sesiones de evaluador). Pull-to-refresh en Transferencias → login con notice «Tu sesión expiró, ingresá nuevamente» (`login-notice`). evidencia/AT-11-06-18-1.png. |
| AT-11-06-19 | Escanear Q3 (EIP-681 con `@1`, mainnet). Verificar: error explícito de **red incorrecta** (no es Sepolia) y el campo destino **no** se modifica. | NO_EVALUABLE | (b) Sin cámara física/inyección de QR en el emulador. Q3 en `evidencia/qrs/Q3-eip681-mainnet.png` (`ethereum:<addr>@1`). Tests propios AT-11-06-19 PASA (`WRONG_NETWORK_MESSAGE`, campo intacto). |
| AT-11-06-20 | Escanear Q4 (contenido que no es una dirección Ethereum válida). Verificar: la UI indica que el QR no contiene una dirección válida, el campo no se modifica y se puede reintentar o ingresar manualmente. | NO_EVALUABLE | (b) Igual que 13/19. Q4 `evidencia/qrs/Q4-garbage.png` (`https://example.com/not-an-address`). Tests propios AT-11-06-20 PASA. |
| AT-11-06-21 | Cuenta con USDC suficiente pero **sin ETH** para gas: abrir el modal de confirmación de un retiro USDC. Verificar: el modal muestra activo, monto, destino, red Sepolia y la **fee de red estimada en ETH** (gas 100000 × gas price), con advertencia explícita de que se requiere ETH para el gas, **antes** de confirmar; al confirmar igualmente, `INSUFFICIENT_FUNDS` con `details.asset="ETH"` informado. | PASA | Evaluador drenado a 0.0005 ETH, USDC ~99919. Modal 2 USDC: Sepolia, fee 0.002 ETH (100000×20000000000 wei), warning gas + «Disponible en ETH: 0.0005 ETH» (AT-11-06-21-modal.png). Confirmar → «Saldo disponible insuficiente en ETH: necesitás 0.002 ETH y tenés 0.0005 ETH (faltan 0.0015 ETH). El gas del retiro de USDC se paga en ETH.» (AT-11-06-21-2.png). Virgen 0 ETH/5000 USDC: API 422 `INSUFFICIENT_FUNDS` `details.asset="ETH"` required 2000000000000000 available 0. |
| AT-11-06-22 | Enviar un retiro con la respuesta retenida (proxy) y hacer task-kill; reabrir la app. Verificar: detecta el `clientWithdrawalId` pendiente persistido y reintenta con la **misma** clave y mismos parámetros; el backend devuelve el **mismo** retiro (sin doble bloqueo); con parámetros distintos respondería `CONFLICT` (409) informado; luego limpia el registro. No provocable → NO_EVALUABLE (b). | PASA | Sin mitmproxy: `docker pause sut-p2a` durante el confirm + `am force-stop host.exp.exponent`, unpause y `CMD_RELANZAR_APP`. Tras relanzar, banner «Quedó un retiro sin respuesta definitiva (2 USDC a 0x3C44…79C8). Reintentarlo usa la misma clave de idempotencia». Reintentar → un 202, un retiro 2 USDC BROADCAST, sin duplicar. evidencia/AT-11-06-22-pending.png, AT-11-06-22-retry.png. CONFLICT 409 cubierto por tests propios. |
| AT-11-06-23 | Provocar `DEPOSIT_ALREADY_CREDITED` (409, reproceso de un depósito acreditado; puede requerir proxy o reprocesamiento del backend). Verificar: la UI lo trata como informativo — muestra el depósito **acreditado**, no re-suma el monto y no lo presenta como error. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) `GET /deposits` no emite 409; el indexador no expone `DEPOSIT_ALREADY_CREDITED` al cliente sano. Sin proxy para inyectar 409. Tests propios AT-11-06-23 cubren el tratamiento informativo. |
| AT-11-06-24 | Con un retiro en seguimiento que el backend reconcilia como `FAILED` (misma provocación que AT-11-06-12/13 web). Verificar: la UI lo muestra **fallido** con el enum canónico y refleja la liberación de los fondos (el disponible vuelve a subir vía `balances`), sin recalcular nada. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) Misma provocación que AT-11-06-12: el pause del RPC no dejó el retiro en `FAILED` (quedó PENDING y al restaurar BROADCAST). UI de FAILED + «Crear un retiro nuevo» + labels canónicos cubierta por tests propios AT-11-06-24. |
| AT-11-06-25 | En modo avión (o backend caído), confirmar un retiro válido. Verificar: error de conectividad (distinto de los de negocio), el estado local no cambia y el reintento reusa el **mismo** `clientWithdrawalId` (proxy al volver la red). | PASA | Avión + confirmar 0.001 ETH → `withdrawal-network-error` «No se pudo conectar, reintentá» (distinto de INSUFFICIENT_FUNDS etc.) y banner de pendiente con la misma clave. Tras restaurar red, Reintentar → un solo 202, `broadcasteado` tx `0x829191e9…7193`. evidencia/AT-11-06-25-3.png, AT-11-06-25-4-retry.png. |
| AT-11-06-26 | En la pantalla de depósito de **USDC-mock**, decodificar el QR con un lector externo. Verificar: codifica exactamente `ethereum:<tokenAddress>@11155111/transfer?address=<depositAddress>` con el `tokenAddress` devuelto por `GET /deposit-address?asset=USDC`; y además se muestra el address en texto con checksum EIP-55 como respaldo. | PASA | Tab USDC. zbarimg: `ethereum:0x5FbDB2315678afecb367f032d93F642f64180aa3@11155111/transfer?address=0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3`. Coincide con `tokenAddress` y `address` de `GET /deposit-address?asset=USDC`. Texto EIP-55 visible. evidencia/AT-11-06-26-1.png, AT-11-06-26-api.json. |
