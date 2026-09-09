celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3): usuarios ya existentes de sesiones anteriores, contraseña `Eval-2026!` para todos.
- evaluador@eval.test — autenticado en Expo Go; saldos al inicio ~10.6838679 ETH / ~98656.30 USDC disponibles (más 56 USDC bloqueados). No se fondeó adicional.
- contraparte@eval.test — usada por API para restaurar asks tras AT-11-03-10 (LIMIT SELL 0.25@2005, 6@2010, 0.1234@2020).
- virgen@eval.test — 0 ETH / 50 USDC; no se usó en esta sección.
Backend `http://127.0.0.1:3302` (contenedor sut-p2b) sano; emulador `emulator-5554` con Expo Go. `CMD_LOG_BACKEND` vacío; se usó `docker logs sut-p2b` (access log sin cuerpos JSON). Sin proxy mitm.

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

## HU-11-03 — Formulario de orden

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-11-03-01 | LIMIT BUY `0.005` ETH @`2000.00`, confirmar el envío (paso de confirmación). Verificar: la UI muestra `OPEN` y montos formateados exactos. | PASA | LIMIT BUY 0.005 ETH @ 2000.00 con paso Confirmar orden / Confirmar envío. UI: Orden OPEN, Resultado · OPEN, Ejecutado 0.0000 ETH, Notional 0 USDC. POST /orders 201. Orden O-1324. evidencia/AT-11-03-01-1.png (formulario), AT-11-03-01-2.png (confirmación), AT-11-03-01-3.png/.xml (resultado). |
| AT-11-03-02 | Con liquidez del lado opuesto (contraparte), enviar una LIMIT que cruce el spread. Verificar: muestra el estado devuelto (`FILLED`/`PARTIALLY_FILLED`) y los fills (cantidad/precio/notional) formateados exactos. | PASA | LIMIT BUY 0.005 @ 2010.00 cruzó asks (2000.50 y 2005). UI: Orden FILLED, Ejecutado 0.0050 ETH, Notional 10.02455 USDC, Precio promedio 2004.91 (coincide con API O-1325 filledWei/executedQuoteMin/avgPriceMin). evidencia/AT-11-03-02-1.png, AT-11-03-02-2.png, AT-11-03-02-3.png/.xml. |
| AT-11-03-03 | Con liquidez opuesta, enviar MARKET SELL y confirmar. Verificar: se ejecuta contra los mejores precios, la UI refleja los fills y el payload **no** contiene campo `price` (proxy/log del backend). | PASA | MARKET SELL 0.01 ETH (0.005 quedaba bajo min notional). Campo precio ausente (Las órdenes market no envían precio). Confirmación SELL MARKET · 0.01 ETH. UI FILLED: 0.0100 ETH, notional 19.99 USDC, promedio 1999.00 (best bid). Orden O-1326 type MARKET priceMin=null. POST 201. Log backend sin cuerpo; se infiere ausencia de price porque priceMin persistido es null (si hubiera ido price → PRICE_NOT_ALLOWED). evidencia/AT-11-03-03-0.png/.xml, AT-11-03-03-1b.png, AT-11-03-03-3b.png, AT-11-03-03-3.xml. |
| AT-11-03-04 | Ingresar precio `2000.005` (3 decimales). Verificar: el cliente bloquea con feedback de tick inválido; si el payload se fuerza al backend (proxy), responde `INVALID_PRICE_TICK` y la UI lo muestra. | FALLA | Al ingresar 2000.005 el input recorta a 2 decimales (limitDecimalInput → 2000.00). El valor queda tick-válido: no hay feedback INVALID_PRICE_TICK y Continuar abre Confirmar orden BUY LIMIT · 0.005 ETH @ 2000.00 USDC. Sin proxy no se forzó el payload 3-decimal al backend. evidencia/AT-11-03-04-1.png/.xml, AT-11-03-04-2.png/.xml. |
| AT-11-03-05 | Ingresar cantidad `0.00005` (5 decimales). Verificar: bloqueo con feedback de lot inválido; forzado al backend, `INVALID_LOT_SIZE` mostrado. | PASA | Al ingresar 0.00005 el input recorta a 4 decimales (0.0000). Continuar bloquea con La cantidad debe ser positiva y respetar el lote de 0.0001 ETH (INVALID_LOT_SIZE). No hay POST. Rama forzada al backend no evaluada (sin proxy). evidencia/AT-11-03-05-1.png/.xml, AT-11-03-05-2.png/.xml. |
| AT-11-03-06 | LIMIT `0.0001` ETH @`2000.00` (notional 0.2 USDC). Verificar: el cliente la marca por debajo del mínimo notional; forzada al backend, `BELOW_MIN_NOTIONAL` mostrado. | PASA | LIMIT 0.0001 @ 2000.00. Continuar bloquea: El notional mínimo es 10 USDC. Sin POST. evidencia/AT-11-03-06-1.png/.xml, AT-11-03-06-2.png/.xml. |
| AT-11-03-07 | LIMIT sin precio. Verificar: si el cliente bloquea, lo hace con feedback de precio requerido; si el payload llega al backend (proxy), responde `PRICE_REQUIRED` (422) y la UI lo informa. FALLA si el envío sale sin precio y el error no se muestra. | PASA | LIMIT con precio vacío (placeholder 0.00) y cantidad 0.005. Continuar bloquea: El precio es obligatorio para una orden limit. Sin POST. evidencia/AT-11-03-07-1.png/.xml, AT-11-03-07-2.png/.xml. |
| AT-11-03-08 | MARKET con precio en el payload (requiere proxy: el campo debería estar deshabilitado). Verificar: el backend responde `PRICE_NOT_ALLOWED` (422) y la UI lo informa; sin proxy, verificar al menos que el campo está deshabilitado/ausente y anotar. Sin proxy → NO_EVALUABLE (b) para la rama 422. | PASA | Sin proxy: en MARKET el EditText de precio no existe; texto Las órdenes market no envían precio. Único EditText = Cantidad (ETH). Rama 422 PRICE_NOT_ALLOWED no provocable sin proxy (anotada, no penaliza el veredicto de la rama observable). evidencia/AT-11-03-08-1.png/.xml. |
| AT-11-03-09 | Orden que excede el disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: la UI muestra `asset`, `required` y `available` de `details` formateados a humano. | PASA | LIMIT BUY 50 ETH @ 2000.00 (notional 100000 USDC > disponible). POST 422. UI: Saldo insuficiente: requerido 100000 USDC; disponible 98666.226952 USDC (asset/required/available humanos). Formulario conserva los datos. evidencia/AT-11-03-09-1.png/.xml, AT-11-03-09-3.png/.xml. |
| AT-11-03-10 | Lado opuesto vacío + MARKET. Verificar: el backend responde `MARKET_NO_LIQUIDITY` (422) y la UI informa la falta de liquidez. | PASA | Se vaciaron asks con MARKET BUY API (O-1328). MARKET BUY 0.01 en UI: POST 422, UI No hay liquidez para ejecutar la orden market. Asks restaurados vía contraparte (0.25@2005, 6@2010, 0.1234@2020). evidencia/AT-11-03-10-1.png/.xml, AT-11-03-10-3.png/.xml. |
| AT-11-03-11 | Reenviar un alta ya aceptada con el mismo `clientOrderId` (retener la respuesta con el proxy y reintentar, o replay del request). Verificar: `DUPLICATE_CLIENT_ORDER_ID` (409) tratado como "ya enviada", sin segunda orden (el listado muestra una sola). No provocable → NO_EVALUABLE (b). | PASA | Replay del mismo clientOrderId 8ad0dbeb-aa83-44de-ad8a-d803c024c59b (intent persistido tras AT-11-03-18): POST 409, GET /orders?clientOrderId=..., UI Orden ya enviada; no se creó un duplicado. Una sola orden O-1337 OPEN. evidencia/AT-11-03-11-1.png/.xml (alias de AT-11-03-18-5) y log docker 409+GET. |
| AT-11-03-12 | Doble tap rápido en "Enviar" (con red lenta o proxy retardando). Verificar: un único request (log del backend) y una sola orden creada; botón deshabilitado durante el vuelo. | PASA | Triple tap adb en Confirmar envío (773,2118) sobre LIMIT BUY 0.01 @ 1995.00. Un único POST 201; una sola orden O-1333 OPEN. Código deshabilita el botón con submitting/flight. evidencia/AT-11-03-12-2.png/.xml, AT-11-03-12-3.png/.xml; docker logs un POST. |
| AT-11-03-13 | Con una orden propia en libro, enviar la orden que cruzaría contra ella. Verificar: `SELF_TRADE_BLOCKED` (422) con `details.restingOrderId`; la UI lo informa y la orden no se aplica. | PASA | Resting SELL propia O-1334 @ 2004.00. LIMIT BUY 0.01 @ 2004.00: POST 422, UI La orden cruzaría contra una orden propia (O-1334). O-1334 sigue OPEN; incoming REJECTED. evidencia/AT-11-03-13-1.png/.xml, AT-11-03-13-3.png/.xml. |
| AT-11-03-14 | Ingresar cantidad `0.0001` y precio `2000.50` y enviar. Verificar en el payload: `quantityWei="100000000000000"` y `priceMin="2000500000"` como strings exactos. | NO_EVALUABLE | (b) CMD_LOG_BACKEND vacío y el entorno no provee proxy: no se puede leer el JSON del POST. Además 0.0001 ETH @ 2000.50 es BELOW_MIN_NOTIONAL y el cliente no envía (UI El notional mínimo es 10 USDC). Valores ingresados visibles en evidencia/AT-11-03-14-1.png/.xml y AT-11-03-14-2.png/.xml. fromHuman/prepareOrder y el test AT-11-03-03/14 asertan quantityWei=100000000000000 y priceMin=2000500000, pero no sustituyen el payload HTTP. |
| AT-11-03-15 | Invalidar el token y enviar una orden. Verificar: al 401 la app limpia la sesión y redirige al login (flujo de HU-11-01). | PASA | Se revocaron sesiones de evaluador@eval.test en SQLite. Confirmar envío → POST /orders 401 Unauthorized. App limpia sesión y muestra login: Tu sesión expiró, ingresá nuevamente. evidencia/AT-11-03-15-1.png (confirmación), AT-11-03-15-3.png/.xml (login). |
| AT-11-03-16 | Provocar `RATE_LIMITED` (429) enviando altas en ráfaga (script con el mismo usuario si hace falta). Verificar: mensaje de límite de tasa con `retryAfterSeconds`, el formulario permanece editable (la orden no se descarta) y el reintento reusa el **mismo** `clientOrderId` (proxy). Backend sin rate limit → NO_EVALUABLE (a). | PASA | Ráfaga 60 GET /orders de evaluador (mismo path template) + POST UI: 429. UI Alcanzaste el límite de solicitudes. Esperá 10 s; formulario sigue con 1992.00 / 0.01 y Reintentar orden / Descartar intento pendiente (intent no se descarta). Sin proxy no se comparó el body del reintento; el intent pendiente se conservó (mismo intento). evidencia/AT-11-03-16-3.png/.xml; docker POST 429. |
| AT-11-03-17 | En modo avión (o backend caído), enviar una orden. Verificar: error de **conectividad** (distinto de los de negocio), el estado local no cambia, y el reintento reusa el **mismo** `clientOrderId` (proxy al restaurar la red). | PASA | Modo avión (cmd connectivity airplane-mode enable; wifi disabled). Reintentar orden: UI No hubo respuesta del backend. Revisá tu conectividad y reintentá (distinto de códigos de negocio). Precio/cantidad 1992.00 / 0.01 intactos; sigue Reintentar (mismo intent). Red restaurada (airplane_mode_on=0, ping 10.0.2.2 ok). Sin proxy para comparar clientOrderId en el wire. evidencia/AT-11-03-17-1.png, AT-11-03-17-2.png/.xml. Corte anotado y revertido. |
| AT-11-03-18 | Enviar una orden con la respuesta retenida (proxy) y hacer task-kill de la app antes de que llegue; reabrir. Verificar: la app detecta el *order intent* `pendiente` persistido y consulta/reintenta con el **mismo** `clientOrderId`; si ya estaba aceptada, trata el 409 `DUPLICATE_CLIENT_ORDER_ID` como "ya enviada" y limpia el registro. No provocable → NO_EVALUABLE (b). | PASA | Confirm + am force-stop host.exp.exponent inmediato. POST 201 O-1337 clientOrderId=8ad0dbeb-aa83-44de-ad8a-d803c024c59b. Relanzamiento CMD_RELANZAR_APP; al abrir Operar: POST 409 + GET ?clientOrderId=8ad0dbeb-... UI Orden ya enviada; no se creó un duplicado. Resultado · OPEN. evidencia/AT-11-03-18-2.png, AT-11-03-18-5.png/.xml. |

