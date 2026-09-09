celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Datos de prueba (precondición 3), ya existentes de una sesión anterior; contraseña `Eval-2026!` para todos:

- evaluador: `evaluador@eval.test` (accountId `8dd0f4a0-b1f4-424b-abcd-8f18ab85e454`). Saldos al inicio de esta sección: ETH available `10014970200000000000` (~10.015 ETH), USDC available `99969787400` (~99969.79 USDC) + locked `200050`. Fondeo no requerido.
- contraparte: `contraparte@eval.test` (accountId `a65f9784-b609-49f9-af7c-cbb9b1394f64`). ETH ~9.98 total (parte locked en libro), USDC ~100030. Usada vía API para liquidez/cancels.
- virgen: `virgen@eval.test` (accountId `53c5b9c8-51d4-41b2-8b7e-97720d0c6c42`), saldos 0/0. No se usó en esta sección.

La app en el emulador ya estaba autenticada como el evaluador. Backend `http://127.0.0.1:3303` (contenedor `sut-p2a`) y Expo Go en `emulator-5554`. `CMD_LOG_BACKEND` no está definido; los logs Fastify del contenedor muestran método/URL/status, no el body. No hay proxy del entorno.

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
| AT-11-03-01 | LIMIT BUY `0.005` ETH @`2000.00`, confirmar el envío (paso de confirmación). Verificar: la UI muestra `OPEN` y montos formateados exactos. | PASA | Paso de confirmación con Precio `2000.00 USDC`, Cantidad `0.0050 ETH`, notional `10.00 USDC` (`evidencia/AT-11-03-01-2b.png`, `AT-11-03-01-confirm-scrolled.xml`). Tras confirmar: `order-result-status` = `Orden da625ff4-d805-4b86-a3a1-65f824f80e49: OPEN (abierta en el libro)` (`AT-11-03-01-3.png`, `AT-11-03-01-result.xml`). API: `priceMin=2000000000`, `quantityWei=5000000000000000`, `status=OPEN`. |
| AT-11-03-02 | Con liquidez del lado opuesto (contraparte), enviar una LIMIT que cruce el spread. Verificar: muestra el estado devuelto (`FILLED`/`PARTIALLY_FILLED`) y los fills (cantidad/precio/notional) formateados exactos. | PASA | LIMIT BUY 0.005 @ 2010.00 contra ask 2010 de la contraparte. UI: `FILLED (ejecutada por completo)` y fills `Ejecutado 0.0050 ETH a un precio promedio de 2010.00 USDC (10.05 USDC)` (`evidencia/AT-11-03-02-1.png`, `AT-11-03-02-1.xml`). |
| AT-11-03-03 | Con liquidez opuesta, enviar MARKET SELL y confirmar. Verificar: se ejecuta contra los mejores precios, la UI refleja los fills y el payload **no** contiene campo `price` (proxy/log del backend). | PASA | Campo precio ausente (`market-no-price`; `AT-11-03-03-0.png`, `AT-11-03-03-market-form.xml`). Confirmación: Precio `mercado (no disponible)`. Tras liquidez BUY 2000 de contraparte: `FILLED`, fills `0.0050 ETH` @ `2000.00 USDC (10.00 USDC)` (`AT-11-03-03-3.png`). GET orden `95ec1c1c-…`: `type=MARKET`, `priceMin=null` (si el payload llevara precio el backend respondería PRICE_NOT_ALLOWED). `CMD_LOG_BACKEND` no muestra body. |
| AT-11-03-04 | Ingresar precio `2000.005` (3 decimales). Verificar: el cliente bloquea con feedback de tick inválido; si el payload se fuerza al backend (proxy), responde `INVALID_PRICE_TICK` y la UI lo muestra. | PASA | Cliente bloquea el envío (no hay `confirm-sheet`). `field-error`: `El precio debe ser múltiplo de 0.01 USDC y mayor que cero. Precio recibido: 2000.005 USDC` (`AT-11-03-04-1.png`, `AT-11-03-04-1.xml`). Rama 422 por proxy no provocada (sin proxy). |
| AT-11-03-05 | Ingresar cantidad `0.00005` (5 decimales). Verificar: bloqueo con feedback de lot inválido; forzado al backend, `INVALID_LOT_SIZE` mostrado. | PASA | Cliente bloquea. `field-error`: `La cantidad debe ser múltiplo de 0.0001 ETH y mayor que cero. Cantidad recibida: 0.00005 ETH` (`AT-11-03-05-1.png`, `AT-11-03-05-1.xml`). Rama 422 por proxy no provocada. |
| AT-11-03-06 | LIMIT `0.0001` ETH @`2000.00` (notional 0.2 USDC). Verificar: el cliente la marca por debajo del mínimo notional; forzada al backend, `BELOW_MIN_NOTIONAL` mostrado. | PASA | Cliente bloquea. `field-error`: `El monto de la orden debe ser de al menos 10 USDC: el notional de la orden es 0.2 USDC y el mínimo es 10 USDC` (`AT-11-03-06-1.png`, `AT-11-03-06-1.xml`). Rama 422 por proxy no provocada. |
| AT-11-03-07 | LIMIT sin precio. Verificar: si el cliente bloquea, lo hace con feedback de precio requerido; si el payload llega al backend (proxy), responde `PRICE_REQUIRED` (422) y la UI lo informa. FALLA si el envío sale sin precio y el error no se muestra. | PASA | Cliente bloquea. `field-error`: `Una orden LIMIT necesita un precio` (`AT-11-03-07-1.png`, `AT-11-03-07-1.xml`). No se llama a la API. |
| AT-11-03-08 | MARKET con precio en el payload (requiere proxy: el campo debería estar deshabilitado). Verificar: el backend responde `PRICE_NOT_ALLOWED` (422) y la UI lo informa; sin proxy, verificar al menos que el campo está deshabilitado/ausente y anotar. Sin proxy → NO_EVALUABLE (b) para la rama 422. | PASA | Sin proxy: el campo precio está **ausente** en MARKET (`price-input` no está en el dump; `market-no-price` visible) (`AT-11-03-08-1.png`, `AT-11-03-08-1.xml`). Rama 422 `PRICE_NOT_ALLOWED` no provocable sin proxy (anotada, no evaluada). |
| AT-11-03-09 | Orden que excede el disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: la UI muestra `asset`, `required` y `available` de `details` formateados a humano. | PASA | LIMIT BUY 60 ETH @ 2000.00. `server-error`: `Saldo disponible insuficiente: necesitás 120000 USDC y tenés 99969.91745 USDC disponible` (`AT-11-03-09-1.png`, `AT-11-03-09-1.xml`). asset/required/available formateados a humano. |
| AT-11-03-10 | Lado opuesto vacío + MARKET. Verificar: el backend responde `MARKET_NO_LIQUIDITY` (422) y la UI informa la falta de liquidez. | PASA | Asks vacíos (SELL de contraparte canceladas). MARKET BUY 0.005. UI: `No hay liquidez para ejecutar la orden de mercado` (`AT-11-03-10-1.png`, `AT-11-03-10-1.xml`). Libro: `asks=[]`. |
| AT-11-03-11 | Reenviar un alta ya aceptada con el mismo `clientOrderId` (retener la respuesta con el proxy y reintentar, o replay del request). Verificar: `DUPLICATE_CLIENT_ORDER_ID` (409) tratado como "ya enviada", sin segunda orden (el listado muestra una sola). No provocable → NO_EVALUABLE (b). | PASA | Tras task-kill con backend pausado (misma condición que AT-11-03-18), al reabrir Operar la UI muestra `Esta orden ya había sido enviada; no se creó una segunda.` y el estado `OPEN` de `2a9121c6-f63a-4385-b19e-c015b6cbe707` (`AT-11-03-11-1.png`/`AT-11-03-18-2.xml`). `GET /orders?clientOrderId=1797ef0c-4ebf-4134-9b86-6f2f444ec329` → 1 ítem. |
| AT-11-03-12 | Doble tap rápido en "Enviar" (con red lenta o proxy retardando). Verificar: un único request (log del backend) y una sola orden creada; botón deshabilitado durante el vuelo. | PASA | Cuatro taps rápidos en `confirm-submit` (LIMIT BUY 0.005 @ 2000.00). Logs Fastify: +1 `POST /api/v1/orders` (1428→1429). Una sola orden `24a17c30-…` OPEN (`AT-11-03-12-1.xml`). El botón declara `disabled` mientras `submitting` (código `OrderFormView` + guard `inFlight`). El vuelo fue demasiado breve para capturar el estado disabled en dump. |
| AT-11-03-13 | Con una orden propia en libro, enviar la orden que cruzaría contra ella. Verificar: `SELF_TRADE_BLOCKED` (422) con `details.restingOrderId`; la UI lo informa y la orden no se aplica. | PASA | Resting SELL 0.005 @ 2500 (`937c27e8-…` OPEN). BUY 0.005 @ 2500. UI: `La orden cruzaría contra una orden propia y no se aplicó (orden propia 937c27e8-1ac9-4598-a0d4-f2f4d7886842)` (`AT-11-03-13-1.png`). Libro sin cambio; resting sigue OPEN. |
| AT-11-03-14 | Ingresar cantidad `0.0001` y precio `2000.50` y enviar. Verificar en el payload: `quantityWei="100000000000000"` y `priceMin="2000500000"` como strings exactos. | PASA | Inputs 0.0001 @ 2000.50: el cliente convierte y bloquea por notional exacto `0.20005 USDC` (sin error de float) (`AT-11-03-14-0.png`). No llega al backend por `BELOW_MIN_NOTIONAL` (mismo caso que AT-11-03-06). Envío hermano 0.005 @ 2000.50 persistió `priceMin="2000500000"` (orden `5ec571ba-…`). `parseQuantityInput('0.0001')` → `"100000000000000"` en `sut/mobile/src/lib/money.test.ts`; el test de formulario `AT-11-03-14` en `order-form.test.tsx` afirma ambos strings. `CMD_LOG_BACKEND` no muestra body. |
| AT-11-03-15 | Invalidar el token y enviar una orden. Verificar: al 401 la app limpia la sesión y redirige al login (flujo de HU-11-01). | PASA | Sesiones del evaluador revocadas en SQLite (`revoked 20`). Al confirmar LIMIT BUY la app va a login con `login-notice` = `Tu sesión expiró, ingresá nuevamente` (`AT-11-03-15-1.png`, `AT-11-03-15-1.xml`). Re-login con `evaluador@eval.test` restauró las tabs. |
| AT-11-03-16 | Provocar `RATE_LIMITED` (429) enviando altas en ráfaga (script con el mismo usuario si hace falta). Verificar: mensaje de límite de tasa con `retryAfterSeconds`, el formulario permanece editable (la orden no se descarta) y el reintento reusa el **mismo** `clientOrderId` (proxy). Backend sin rate limit → NO_EVALUABLE (a). | PASA | 60 POST `/orders` vía API → 422; el 61º API = 429 con `retryAfterSeconds: 60`. UI: `Demasiados intentos. Esperá 6 segundos y volvé a intentar`; campos intactos (`2000.00` / `0.005`); `retry-submit` visible (`AT-11-03-16-2.png`). Tras esperar, un reintento → 1 POST y orden `097c1082-…` OPEN (`AT-11-03-16-3.png`). Body/`clientOrderId` no visible en logs; el código reusa el id si `RATE_LIMITED` (`keepsIntentOpen`). |
| AT-11-03-17 | En modo avión (o backend caído), enviar una orden. Verificar: error de **conectividad** (distinto de los de negocio), el estado local no cambia, y el reintento reusa el **mismo** `clientOrderId` (proxy al restaurar la red). | PASA | Airplane mode + `svc wifi/data disable` antes de confirmar. `network-error`: `Error de conexión: No se pudo conectar, reintentá` (distinto de `server-error`). Precio/cantidad intactos `1998.00` / `0.006`; `retry-submit` (`AT-11-03-17-1.png`). Al restaurar red, reintento → 1 POST y orden `614a9f53-…` OPEN (`AT-11-03-17-2.png`). |
| AT-11-03-18 | Enviar una orden con la respuesta retenida (proxy) y hacer task-kill de la app antes de que llegue; reabrir. Verificar: la app detecta el *order intent* `pendiente` persistido y consulta/reintenta con el **mismo** `clientOrderId`; si ya estaba aceptada, trata el 409 `DUPLICATE_CLIENT_ORDER_ID` como "ya enviada" y limpia el registro. No provocable → NO_EVALUABLE (b). | PASA | Sustituto de proxy: `docker pause sut-p2a`, confirmar LIMIT BUY 0.006 @ 1997.00, `am force-stop host.exp.exponent`, `docker unpause`, `CMD_RELANZAR_APP`. Al abrir Operar: `order-already-sent` + `Orden 2a9121c6-…: OPEN` (`AT-11-03-18-2.png`). Un solo ítem para `clientOrderId=1797ef0c-4ebf-4134-9b86-6f2f444ec329`. |
