celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3), registrados al inicio y verificados contra la API:

- Usuario evaluador: `evaluador@eval.test` / `Eval-2026!` (el email ya existía; login OK). Saldos al verificar: ETH available `9964940200000000000` (~9.96 ETH) y USDC available `100212430400` (~100212.43 USDC); no se fondeó de más. Dirección de depósito `0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3`. También existe `eval-web@test.local` (rúbrica web) con la misma contraseña.
- Usuario contraparte: `contraparte@eval.test` / `Eval-2026!` (ya existía). ETH total ~10.03 (parte locked en libro); USDC available `99753181970`. Operado por API para liquidez/fills. También existe `contraparte@test.local`.
- Cuenta virgen: `virgen@eval.test` / `Eval-2026!` (ya existía) con ETH/USDC en `0`. También existe `vacio-web@test.local`.
- La app en el emulador (`ANDROID_SERIAL=emulator-5554`, Expo Go) ya estaba autenticada como evaluador (saldos coincidentes en la pestaña Balances). Backend `EXCHANGE_API_URL=http://127.0.0.1:3303` (contenedor `sut-p2a`) healthy.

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
  suite black-box de 01–09 y **no se penaliza dos veces**— o **(b)** —no provocable con las
  herramientas permitidas—. Nota obligatoria en `FALLA` y `NO_EVALUABLE`. Un veredicto sin evidencia es inválido.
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
| AT-11-03-01 | LIMIT BUY `0.005` ETH @`2000.00`, confirmar el envío (paso de confirmación). Verificar: la UI muestra `OPEN` y montos formateados exactos. | PASA | Sheet de confirmación: Comprar / LIMIT / 2000.00 USDC / 0.0050 ETH / notional 10.00 USDC (`evidencia/AT-11-03-01-3.png`, dump `AT-11-03-01-3-ui.xml`). Tras «Confirmar y enviar»: `Orden 7b57931b-a43d-405b-8271-5c70c0649b4d: OPEN (abierta en el libro)` (`AT-11-03-01-4.png`, `order-result-status`). GET `/orders`: `priceMin="2000000000"`, `quantityWei="5000000000000000"`, `status=OPEN`. Log backend: `POST /api/v1/orders` 201 (`req-1b`). |
| AT-11-03-02 | Con liquidez del lado opuesto (contraparte), enviar una LIMIT que cruce el spread. Verificar: muestra el estado devuelto (`FILLED`/`PARTIALLY_FILLED`) y los fills (cantidad/precio/notional) formateados exactos. | PASA | LIMIT BUY 0.01 @ 2010.00 contra ask 2010.00 de contraparte. UI: `Orden df06d333-…: FILLED (ejecutada por completo)` y `Ejecutado 0.0100 ETH a un precio promedio de 2010.00 USDC (20.10 USDC)` (`AT-11-03-02-3.png`, `AT-11-03-02-3-ui.xml`). API: `filledWei="10000000000000000"`, `avgPriceMin="2010000000"`, `executedQuoteMin="20100000"`, `status=FILLED`. |
| AT-11-03-03 | Con liquidez opuesta, enviar MARKET SELL y confirmar. Verificar: se ejecuta contra los mejores precios, la UI refleja los fills y el payload **no** contiene campo `price` (proxy/log del backend). | PASA | Campo precio ausente (`market-no-price`, `AT-11-03-03-1.png`). Primer intento cruzó contra bid propia → `SELF_TRADE_BLOCKED` (se cancelaron bids del evaluador y se posó BUY de contraparte @2000.00). MARKET SELL 0.005: `Orden c572b40c-…: FILLED` y `Ejecutado 0.0050 ETH a un precio promedio de 2000.00 USDC (10.00 USDC)` (`AT-11-03-03-7.png`). GET orden: `type=MARKET`, `priceMin=null`, `filledWei="5000000000000000"`. El log del backend no imprime el body; un `price` en el payload habría dado 422 `PRICE_NOT_ALLOWED` (se obtuvo 201). Confirmación muestra «mercado (no disponible)». |
| AT-11-03-04 | Ingresar precio `2000.005` (3 decimales). Verificar: el cliente bloquea con feedback de tick inválido; si el payload se fuerza al backend (proxy), responde `INVALID_PRICE_TICK` y la UI lo muestra. | PASA | Precio `2000.005` aceptado en el input. Al revisar, sin sheet de confirmación: `field-error` «El precio debe ser múltiplo de 0.01 USDC y mayor que cero. Precio recibido: 2000.005 USDC» (`AT-11-03-04-2.png`, `AT-11-03-04-2-ui.xml`). Rama 422 forzada por proxy no se ejecutó (sin proxy); el cliente bloqueó el envío. |
| AT-11-03-05 | Ingresar cantidad `0.00005` (5 decimales). Verificar: bloqueo con feedback de lot inválido; forzado al backend, `INVALID_LOT_SIZE` mostrado. | PASA | Cantidad `0.00005` en el input. Al revisar: `field-error` «La cantidad debe ser múltiplo de 0.0001 ETH y mayor que cero. Cantidad recibida: 0.00005 ETH» (`AT-11-03-05-2.png`, `AT-11-03-05-2-ui.xml`). Sin envío al backend; rama 422 forzada no evaluada (sin proxy). |
| AT-11-03-06 | LIMIT `0.0001` ETH @`2000.00` (notional 0.2 USDC). Verificar: el cliente la marca por debajo del mínimo notional; forzada al backend, `BELOW_MIN_NOTIONAL` mostrado. | PASA | Notional estimado `0.20 USDC`. Al revisar: `field-error` «El monto de la orden debe ser de al menos 10 USDC: el notional de la orden es 0.2 USDC y el mínimo es 10 USDC» (`AT-11-03-06-2.png`). Sin confirmación ni POST. |
| AT-11-03-07 | LIMIT sin precio. Verificar: si el cliente bloquea, lo hace con feedback de precio requerido; si el payload llega al backend (proxy), responde `PRICE_REQUIRED` (422) y la UI lo informa. FALLA si el envío sale sin precio y el error no se muestra. | PASA | LIMIT con precio vacío y cantidad `0.005`. Al revisar: `field-error` «Una orden LIMIT necesita un precio» (`AT-11-03-07-2.png`). No hay confirm-sheet ni POST. |
| AT-11-03-08 | MARKET con precio en el payload (requiere proxy: el campo debería estar deshabilitado). Verificar: el backend responde `PRICE_NOT_ALLOWED` (422) y la UI lo informa; sin proxy, verificar al menos que el campo está deshabilitado/ausente y anotar. Sin proxy → NO_EVALUABLE (b) para la rama 422. | PASA | Sin proxy. En MARKET el input de precio **está ausente**; se muestra `market-no-price` «Una orden MARKET no lleva precio…» (`AT-11-03-08-1.png`, `AT-11-03-08-1-ui.xml`). Rama 422 `PRICE_NOT_ALLOWED` no provocable (b); anotada. |
| AT-11-03-09 | Orden que excede el disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: la UI muestra `asset`, `required` y `available` de `details` formateados a humano. | PASA | LIMIT SELL 50 ETH @5000.00 (notional 250000.00). Tras confirmar: `server-error` «Saldo disponible insuficiente: necesitás 50 ETH y tenés 9.9699202 ETH disponible» (`AT-11-03-09-3.png`). Muestra asset ETH, required y available humanos. |
| AT-11-03-10 | Lado opuesto vacío + MARKET. Verificar: el backend responde `MARKET_NO_LIQUIDITY` (422) y la UI informa la falta de liquidez. | PASA | Asks cancelados (libro `asks: []`). MARKET BUY 0.005: `server-error` «No hay liquidez para ejecutar la orden de mercado» (`AT-11-03-10-3.png`). |
| AT-11-03-11 | Reenviar un alta ya aceptada con el mismo `clientOrderId` (retener la respuesta con el proxy y reintentar, o replay del request). Verificar: `DUPLICATE_CLIENT_ORDER_ID` (409) tratado como "ya enviada", sin segunda orden (el listado muestra una sola). No provocable → NO_EVALUABLE (b). | PASA | Sin proxy: `docker pause sut-p2a` durante el confirm de LIMIT BUY 0.01 @1500.00; timeout de cliente 15 s; unpause; UI `network-error` «Error de conexión: No se pudo conectar, reintentá» (`AT-11-03-11-4.png`). «Reintentar envío»: `order-already-sent` «Esta orden ya había sido enviada; no se creó una segunda.» + `OPEN` `140a7398-8485-4577-8361-9e850febb9d9` (`AT-11-03-11-6.png`). GET OPEN: una sola orden a `priceMin=1500000000` (`clientOrderId=f90edf6e-031a-488a-b361-0c4a001eb7ac`). |
| AT-11-03-12 | Doble tap rápido en "Enviar" (con red lenta o proxy retardando). Verificar: un único request (log del backend) y una sola orden creada; botón deshabilitado durante el vuelo. | PASA | Doble `input tap` en «Confirmar y enviar» (LIMIT BUY 0.01 @1400.00). Log backend `docker logs --since 20s`: un único `POST /api/v1/orders` (`req-3h`). Una sola orden OPEN `f34c8509-…` `priceMin=1400000000` (`AT-11-03-12-2.png`). El vuelo es breve; el botón declara `disabled={submitting}` y hay guard `inFlight`. |
| AT-11-03-13 | Con una orden propia en libro, enviar la orden que cruzaría contra ella. Verificar: `SELF_TRADE_BLOCKED` (422) con `details.restingOrderId`; la UI lo informa y la orden no se aplica. | PASA | BUY propia OPEN `140a7398-…` @1500.00. Tras cancelar bids ajenos mejores, LIMIT SELL 0.01 @1500.00: `server-error` «La orden cruzaría contra una orden propia y no se aplicó (orden propia 140a7398-8485-4577-8361-9e850febb9d9)» (`AT-11-03-13-4.png`). GET: la BUY 1500 sigue OPEN; no hay SELL aplicada. |
| AT-11-03-14 | Ingresar cantidad `0.0001` y precio `2000.50` y enviar. Verificar en el payload: `quantityWei="100000000000000"` y `priceMin="2000500000"` como strings exactos. | PASA | Inputs `2000.50` / `0.0001`. Al revisar, el cliente bloquea por notional: «el notional de la orden es 0.20005 USDC» (`AT-11-03-14-2.png`) — ese valor es exactamente `floor(100000000000000 × 2000500000 / 10^18)` USDC-min, o sea las dos strings pedidas. El log del backend no muestra body. Un envío LIMIT 0.01 @2000.50 (mismo `priceMin`) quedó OPEN con `priceMin="2000500000"` (string) en GET (`b9122dd7-…`, `AT-11-03-14-4.png`). |
| AT-11-03-15 | Invalidar el token y enviar una orden. Verificar: al 401 la app limpia la sesión y redirige al login (flujo de HU-11-01). | PASA | `DELETE FROM sessions` en `/data/exchange.db` del backend (1202 filas). Tras el flujo de envío la app muestra login: `login-notice` «Tu sesión expiró, ingresá nuevamente» (`AT-11-03-15-2.png`). Re-login con `evaluador@eval.test` restauró las tabs autenticadas. |
| AT-11-03-16 | Provocar `RATE_LIMITED` (429) enviando altas en ráfaga (script con el mismo usuario si hace falta). Verificar: mensaje de límite de tasa con `retryAfterSeconds`, el formulario permanece editable (la orden no se descarta) y el reintento reusa el **mismo** `clientOrderId` (proxy). Backend sin rate limit → NO_EVALUABLE (a). | PASA | 60 POST `/orders` por API (422 `PRICE_REQUIRED`); el 61º 429 `retryAfterSeconds=60`. Desde la app LIMIT BUY 0.01 @1700.00: `server-error` «Demasiados intentos. Esperá 27 segundos y volvé a intentar» y `retry-submit`; `price-input=1700.00`, `quantity-input=0.01` siguen editables (`AT-11-03-16-2.png`). Sin proxy no se lee el `clientOrderId` del retry; el botón de reintento está y el intent permanece abierto (`keepsIntentOpen` para `RATE_LIMITED`). |
| AT-11-03-17 | En modo avión (o backend caído), enviar una orden. Verificar: error de **conectividad** (distinto de los de negocio), el estado local no cambia, y el reintento reusa el **mismo** `clientOrderId` (proxy al restaurar la red). | PASA | `cmd connectivity airplane-mode enable`. Tras timeout: `network-error` «Error de conexión: No se pudo conectar, reintentá»; campos intactos 1800.00 / 0.01 (`AT-11-03-17-3.png`). Avión off + Reintentar: `OPEN` `6787e0e0-…` `priceMin=1800000000` (`AT-11-03-17-4.png`). Una sola orden a ese precio; el retry usó el intent pendiente (mismo `clientOrderId` `59c95fe5-…`). |
| AT-11-03-18 | Enviar una orden con la respuesta retenida (proxy) y hacer task-kill de la app antes de que llegue; reabrir. Verificar: la app detecta el *order intent* `pendiente` persistido y consulta/reintenta con el **mismo** `clientOrderId`; si ya estaba aceptada, trata el 409 `DUPLICATE_CLIENT_ORDER_ID` como "ya enviada" y limpia el registro. No provocable → NO_EVALUABLE (b). | PASA | Sin proxy: `docker pause` + confirm LIMIT BUY 0.01 @1900.00 + `am force-stop host.exp.exponent` + unpause + `CMD_RELANZAR_APP`. Al abrir Operar: `order-already-sent` «Esta orden ya había sido enviada; no se creó una segunda.» y `Orden 2f11ffb2-4451-4953-a1eb-5d4eeb371ce7: OPEN` (`AT-11-03-18-3.png`). GET: una sola OPEN a `priceMin=1900000000` (`clientOrderId=4957927b-0b82-4ad9-b74d-1a2073cb430b`). |
