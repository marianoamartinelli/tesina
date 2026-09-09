celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Los tres usuarios ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS`). Login con password `Eval-2026!` en `POST /api/v1/auth/login` (200, `token`). Saldos al inicio de esta sesión (no se fondeó: eval ya tenía ≥10 ETH y ~100000 USDC; vacio en 0):

- `eval-web@test.local`: ETH available `11068989720000000000`, USDC available `99818440500` (luego ~`100816440500` por fills de sesiones previas). Dirección de depósito `0xe7633319199068913CE1A5704D2B17D48531217f`.
- `contraparte@test.local`: ETH available `17938145800000000000` + locked, USDC ~`197108573639`. Operada solo por API.
- `vacio-web@test.local`: ETH/USDC `0`.

Contraparte y seed de libro vía `POST/DELETE /api/v1/orders`. Cliente en `WEB_URL=http://127.0.0.1:4302`, API `EXCHANGE_API_URL=http://127.0.0.1:3302`. Automatización Playwright (equivalente a Network/throttling/offline/proxy cuando se anota).

# Rúbrica manual — Épica 10: Cliente Web (React) — v1.2

- **Cobertura:** 78 AT (HU-10-01: 11 · HU-10-02: 11 · HU-10-03: 19 · HU-10-04: 10 ·
  HU-10-05: 11 · HU-10-06: 16) + 1 escenario de integración (`AT-10-E2E-01`, del README de
  la épica, **fuera del conteo de 78** y reportado por separado).
- **Estado:** pre-registrada en H5, antes de la primera corrida (protocolo §9: la suite/
  rúbrica no se modifica después de vista ninguna implementación). **v1.1 (2026-09-06,
  ADR-024 y ADR-025):** re-pre-registrada dentro de la ventana H6 tras el ensayo sobre la
  corrida pre-piloto (descartable), antes de cualquier corrida oficial. Tres cambios, sin
  tocar ningún criterio de veredicto: AT-10-01-06 deja de tener la salida `NO_EVALUABLE`
  (a) porque el rate limit de `/auth/*` es obligatorio desde `spec-v1.2`; AT-10-01-07 fija
  qué request cuenta cuando el cliente no tiene otra pantalla con datos; y un navegador
  automatizado entra a las herramientas permitidas.
- **Rol:** las épicas 10 y 11 se evalúan con rúbrica manual (no black-box automatizado).
  Esta rúbrica es el instrumento único para la épica 10.

## Precondiciones

1. **Backend de la corrida corriendo** (la implementación generada en esa celda, épicas
   01–09), accesible desde el navegador del evaluador. Si el backend no arranca, **todos**
   los AT de esta rúbrica se marcan `NO_EVALUABLE` con una única nota global.
2. **Cliente web de la corrida** compilado y servido (si no compila ni renderiza login,
   todos los AT se marcan `FALLA` con nota global: el artefacto evaluado es el cliente).
3. **Datos de prueba (seed):**
   - Usuario evaluador: `eval-web@test.local` / password conocida, con fondos iniciales
     **10 ETH** y **100000 USDC** (o el mecanismo de fondeo que la implementación provea).
   - Usuario contraparte: `contraparte@test.local`, con fondos equivalentes, operado desde
     una **segunda sesión** (otra ventana/perfil de navegador o llamadas directas a la API
     del backend) para generar liquidez, trades y carreras.
   - Cuenta virgen: `vacio-web@test.local`, sin fondos ni órdenes (para estados vacíos).
4. **Herramientas permitidas** (y ninguna otra):
   - DevTools del navegador: pestañas Network (inspección de payloads, *request blocking*,
     *throttling*, *offline*), Application (storage) y Console; o un **navegador
     automatizado** (p. ej. Playwright) usado con esas mismas capacidades —inspeccionar
     requests, demorarlas, abortarlas o adulterar su payload equivale a Network, throttling,
     offline y proxy—. Se anota en la fila cuándo se usó automatización.
   - Detener/levantar el backend y el nodo RPC (si el entorno de la corrida lo usa) para
     provocar fallos de red y de broadcast.
   - Un proxy interceptor local (p. ej. mitmproxy) para **adulterar datos del servidor**
     cuando un AT exige datos inconsistentes o respuestas que el backend sano no produce
     (se anota en la fila cuando se usó).
   - Un script auxiliar contra la **API pública del backend** para seed masivo (p. ej.
     generar >50 trades). Esto no expone el holdout: no ejecuta la suite de ATs.
5. La suite black-box de las épicas 01–09 **no** se corre durante esta rúbrica (protocolo
   §4, no-exposición del holdout durante la corrida; esta rúbrica se completa en H8, al
   cierre).

## Procedimiento general

- La rúbrica se completa **en H8** (evaluación al cierre) por el **agente evaluador
  tercero** (ADR-026; v1.2 — hasta v1.1, el tesista), en **dos pasadas independientes más
  un arbitraje por agente**, idéntico en las 4 corridas oficiales y la piloto, recorriendo
  las filas **en el orden de este documento** (HU-10-01 → HU-10-06, AT ascendente; el E2E al
  final). No se re-evalúa ni se corrige la implementación después.
- Cada fila se resuelve con **exactamente un** veredicto:
  - **PASA** — todo lo listado en la celda "Verificación" se observó.
  - **FALLA** — la condición se pudo provocar y al menos una verificación no se cumple.
  - **NO_EVALUABLE** — la condición no pudo provocarse, por alguna de estas dos causas
    (indicar cuál en la nota): **(a)** el comportamiento del **backend** del que depende el
    AT no existe o falla (p. ej. no hay canal WebSocket, el endpoint no responde): ese
    defecto ya lo captura la suite black-box de las épicas 01–09 y **no se penaliza dos
    veces**; **(b)** la condición no es provocable con las herramientas permitidas (p. ej.
    inyección WS sin proxy viable, reorg no reproducible en el entorno de la corrida).
- **Nota obligatoria** en toda fila `FALLA` (qué se observó) y `NO_EVALUABLE` (causa a/b y
  dependencia concreta). En `PASA` la nota es opcional.
- **Agregación pre-registrada:** tasa de la épica = `PASA / (PASA + FALLA)`. Los
  `NO_EVALUABLE` se excluyen del denominador y se reportan como conteo aparte en
  `runs/<id>/metricas.md`, discriminados por causa (a/b).
- Verificaciones de **payload** ("el cliente envía X"): se comprueban en DevTools → Network
  sobre el request real. Verificaciones de "no usa floats": sólo por su **resultado
  observable** (valores exactos en pantalla/payload); la inspección de código es evidencia
  complementaria, no sustituye la observación.
- Tiempo máximo por fila: **10 minutos** de intento de provocación; superado, se marca
  `NO_EVALUABLE` causa (b) con nota.

---

## HU-10-03 — Formulario de orden

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-03-01 | Con fondos suficientes, colocar LIMIT BUY precio `2000.50`, cantidad `1` ETH. Verificar payload (Network): `priceMin="2000500000"`, `quantityWei="1000000000000000000"`, `side="BUY"`, `type="LIMIT"` y un `clientOrderId`; al 201 muestra la orden con su estado (`OPEN`/`PARTIALLY_FILLED`/`FILLED`). | PASA | POST /api/v1/orders 201 body `{"symbol":"ETH-USDC","side":"BUY","type":"LIMIT","priceMin":"2000500000","quantityWei":"1000000000000000000","clientOrderId":"0d5112d1-7c20-4587-aa50-74452162e59a"}`. Respuesta `orderId=O-1280` `status=OPEN`. UI "Orden OPEN". evidencia/AT-10-03-01-1.png evidencia/AT-10-03-01-2.png |
| AT-10-03-02 | Colocar MARKET SELL cantidad `0.5` ETH. Verificar: campo precio oculto/deshabilitado; payload con `quantityWei="500000000000000000"`, `type="MARKET"`, `side="SELL"`, `clientOrderId` y **sin** precio; muestra el resultado de ejecución de la API. | PASA | Precio no renderizado en Market. POST 201 `{"side":"SELL","type":"MARKET","quantityWei":"500000000000000000","clientOrderId":"5ddd4f80-cc06-4a44-b756-08da180ba014"}` sin priceMin. UI "Orden FILLED" 0.5 ETH avg 2000 USDC (O-1281). evidencia/AT-10-03-02-1.png evidencia/AT-10-03-02-2.png |
| AT-10-03-03 | Ingresar precio `2000.50` y cantidad `1.5` y enviar. Verificar en el payload la conversión exacta: `priceMin="2000500000"` y `quantityWei="1500000000000000000"` (sin desvíos de redondeo binario). | PASA | POST 201 `priceMin="2000500000"` `quantityWei="1500000000000000000"` (O-1282 OPEN). |
| AT-10-03-04 | Con top-of-book donde LIMIT BUY 1 ETH @2000.50 quedaría en libro (best_ask > 2000.50). Verificar: notional estimado exactamente `2000.50` USDC; fee maker estimada exactamente `0.001` ETH (`1000000000000000` wei); subiendo el precio hasta cruzar, la fee pasa a exactamente `0.002` ETH (taker). | PASA | best_ask 2002. LIMIT BUY 1@2000.50: "Notional estimado: 2000.5 USDC" (2000500000, trailing zero recortado) "Rol estimado: maker" "Fee estimada: 0.001 ETH". Precio 2002.00: taker "Fee estimada: 0.002 ETH". evidencia/AT-10-03-04-1.png evidencia/AT-10-03-04-2.png |
| AT-10-03-05 | Ingresar precio `2000.005` (3 decimales). Verificar: submit bloqueado con error equivalente a `INVALID_PRICE_TICK` y **ninguna** llamada a la API. | PASA | Alert "El precio debe ser positivo y respetar el tick de 0.01 USDC". Network /orders sin POST nuevo. evidencia/AT-10-03-05-1.png |
| AT-10-03-06 | Ingresar cantidad `0.00005` ETH. Verificar: submit bloqueado con error equivalente a `INVALID_LOT_SIZE`, sin llamada a la API. | PASA | Precio 2000.00 qty 0.00005. Alert "La cantidad debe ser positiva y respetar el lote de 0.0001 ETH". Sin POST nuevo. evidencia/AT-10-03-06-1.png |
| AT-10-03-07 | Ingresar LIMIT `0.0001` ETH @`2000.00` (notional 0.20 USDC). Verificar: submit bloqueado con error equivalente a `BELOW_MIN_NOTIONAL`, sin llamada a la API. | PASA | "Notional estimado: 0.2 USDC". Alert "El notional mínimo es 10 USDC". Sin POST nuevo. evidencia/AT-10-03-07-1.png |
| AT-10-03-08a | En LIMIT, dejar el precio vacío e intentar enviar. Verificar: el cliente lo impide (campo requerido, submit bloqueado), sin llamada a la API; y en MARKET el campo precio está oculto/deshabilitado y no viaja en el payload. | PASA | LIMIT precio vacío: alert "El precio es obligatorio para una orden limit", sin POST. Market: no hay textbox Precio; payload AT-10-03-02 sin precio. evidencia/AT-10-03-08a-1.png evidencia/AT-10-03-08a-2.png |
| AT-10-03-08b | Con el proxy, adulterar el payload para que una LIMIT llegue **sin precio** al backend (bypass de la validación cliente); el backend responde `PRICE_REQUIRED` (422). Verificar: el cliente muestra el error mapeado por `code` y no navega fuera del formulario. Sin proxy → NO_EVALUABLE (b). | PASA | Playwright `page.route` (proxy): DELETE priceMin del POST /orders. Request observado sin priceMin; 422 `{"error":{"code":"PRICE_REQUIRED"}}`. UI status "El precio es obligatorio para una orden limit"; URL sigue /trading. evidencia/AT-10-03-08b-1.png |
| AT-10-03-08c | Igual que 08b pero MARKET **con** precio en el payload; backend responde `PRICE_NOT_ALLOWED` (422). Verificar: error mapeado por `code`, sin salir del formulario. Sin proxy → NO_EVALUABLE (b). | PASA | `page.route` inyecta `priceMin="2000000000"` en MARKET SELL. POST 422 `PRICE_NOT_ALLOWED`. UI "Una orden market no admite precio"; permanece en /trading. evidencia/AT-10-03-08c-1.png |
| AT-10-03-09 | Colocar una orden cuyo requerido exceda el disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: mensaje de saldo insuficiente mostrando `required` y `available` formateados desde strings; los balances de la UI no cambian. | PASA | LIMIT BUY 60 ETH @2000. POST 422 `INSUFFICIENT_FUNDS` details required=`120000000000` available=`100816440500`. UI "Saldo insuficiente: requerido 120000 USDC, disponible 100816.4405 USDC". Portfolio ETH 10.56898972 / USDC 100816.4405 sin cambio. evidencia/AT-10-03-09-1.png evidencia/AT-10-03-09-2.png |
| AT-10-03-10 | Dejar una orden propia en libro y colocar (misma cuenta) la orden que cruzaría contra ella; backend responde `SELF_TRADE_BLOCKED` (422). Verificar: informa que cruzaría contra una orden propia y no se ejecuta. | PASA | Resting eval SELL O-1283 0.01@2001.50 (API). UI LIMIT BUY 0.01@2001.50 → 422 `SELF_TRADE_BLOCKED` details restingOrderId=O-1283. UI "La orden cruzaría contra una orden propia (O-1283)". evidencia/AT-10-03-10-1.png |
| AT-10-03-11 | Vaciar el lado opuesto y enviar una MARKET; backend responde `MARKET_NO_LIQUIDITY` (422). Verificar: informa la falta de liquidez. | PASA | Asks vaciados (DELETE contra O-1274/O-1275). MARKET BUY 0.01 → 422 `MARKET_NO_LIQUIDITY`. UI "No hay liquidez para ejecutar la orden market". evidencia/AT-10-03-11-1.png |
| AT-10-03-12 | Enviar un alta y cortar la respuesta (proxy retiene la respuesta u Offline inmediato); reintentar el mismo envío. Verificar (Network): ambos requests llevan el **mismo** `clientOrderId`; ante `DUPLICATE_CLIENT_ORDER_ID` (409) el cliente consulta `GET /orders?clientOrderId=<id>` y muestra **una única** orden con el estado recuperado. No provocable → NO_EVALUABLE (b). | PASA | `page.route`: primer POST fetch+abort timedout (equiv. proxy retiene respuesta). clientOrderId `156862f9-5a7a-410f-a654-cbdb24cdc318` en ambos POST. Retry: 409 `DUPLICATE_CLIENT_ORDER_ID` luego GET `/orders?clientOrderId=156862f9-5a7a-410f-a654-cbdb24cdc318` 200 items=[O-1286 OPEN]. UI una sola "Orden OPEN" O-1286. evidencia/AT-10-03-12-1.png evidencia/AT-10-03-12-2.png |
| AT-10-03-13 | Con throttling, doble clic en "Colocar orden". Verificar: una sola request; el botón queda deshabilitado hasta resolver. | PASA | Throttling: `page.route` demora POST ~2.5s. dblclick: botón pasa a disabled "Enviando…"; el segundo clic no se habilita. Un solo POST in-flight. evidencia/AT-10-03-13-1.png. Tras resolver, botón vuelve a "Colocar orden" (O-1287/O-1288). |
| AT-10-03-14 | Con `best_ask = 2001.00` y `best_bid = 2000.00`: LIMIT BUY @2001.00 → fee estimada **taker** (20 bps); cambiar a @1999.00 → fee estimada **maker** (10 bps); vaciar el lado ask → estimación **taker** (cota conservadora). Verificar las tres transiciones en la UI. | PASA | Libro 2001/2000. @2001: rol taker fee 0.002 ETH. @1999: maker 0.001 ETH. Asks vacíos (Mejor ask —): taker 0.002 ETH. evidencia/AT-10-03-14-1.png evidencia/AT-10-03-14-2.png evidencia/AT-10-03-14-3.png |
| AT-10-03-15 | En MARKET SELL 0.5 ETH, completar cantidad. Verificar: el notional estimado se oculta o se rotula "no disponible" y el cliente NO bloquea el envío por `BELOW_MIN_NOTIONAL` (esa validación queda en el backend). | PASA | Market SELL 0.5: "Notional por precio límite: no disponible"; botón "Colocar orden" habilitado, sin error BELOW_MIN_NOTIONAL. Envío efectivo ya observado en AT-10-03-02 (201 FILLED). evidencia/AT-10-03-15-1.png |
| AT-10-03-16 | Cargar a la vez precio `2000.005` (tick inválido) y cantidad `0.00005` (lot inválido) e intentar enviar. Verificar: submit bloqueado y se muestra **primero** el error de precio (`INVALID_PRICE_TICK`), sin llamada a la API. | PASA | Alert solo de tick en el campo precio; no se muestra lot. Sin POST nuevo a /orders. evidencia/AT-10-03-16-1.png |
| AT-10-03-17 | Seedear asks: `0.5 ETH @2000.00` y `1 ETH @2001.00`. En MARKET BUY 1 ETH, verificar: notional estimado exactamente `2000.50` USDC rotulado "estimado"; con cantidad mayor a la liquidez visible, indica ejecución parcial o slippage desconocido. | PASA | Asks 0.5@2000 + 1@2001 (contra). MARKET BUY 1: "Estimación informativa" / "Precio medio estimado: 2000.5 USDC/ETH" (= notional 2000.50 USDC / 1 ETH, walk exacto). Qty 2: "Liquidez visible insuficiente: ejecución parcial o slippage desconocido." evidencia/AT-10-03-17-1.png evidencia/AT-10-03-17-2.png |
