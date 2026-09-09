celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

Los tres usuarios de la precondición 3 ya existían (`POST /api/v1/auth/register` → `EMAIL_ALREADY_EXISTS` 409). Se inició sesión contra `http://127.0.0.1:3303/api/v1/auth/login` con contraseña `Eval-2026!`.

Saldos observados al inicio (no se fondeó de más):

- `eval-web@test.local`: ETH available `10014950000000000000` (~10.015 ETH), USDC available `99969947500` (~99969.95 USDC). Dirección de depósito `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`.
- `contraparte@test.local`: ETH total `9984990000000000000` (con locked), USDC total `100029962485` (con locked por órdenes abiertas de sesiones anteriores). Dirección `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`.
- `vacio-web@test.local`: ETH y USDC en `0` (cuenta virgen). Dirección `0x7E56935f522D562fF6F9E64047693Be412399E2e`.

La contraparte se operó por la API pública (login + `POST/DELETE /api/v1/orders`), nunca desde la sesión del navegador del evaluador. El cliente web se evaluó en `WEB_URL=http://127.0.0.1:4303` (Playwright). Equivalencias: `page.route` para abortar/adulterar/demorar `POST /api/v1/orders` (proxy / throttling / offline).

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
| AT-10-03-01 | Con fondos suficientes, colocar LIMIT BUY precio `2000.50`, cantidad `1` ETH. Verificar payload (Network): `priceMin="2000500000"`, `quantityWei="1000000000000000000"`, `side="BUY"`, `type="LIMIT"` y un `clientOrderId`; al 201 muestra la orden con su estado (`OPEN`/`PARTIALLY_FILLED`/`FILLED`). | PASA | Playwright. POST `/api/v1/orders` body `{"clientOrderId":"5e4652f1-e02a-4e3d-8db3-f83150a504ac","symbol":"ETH-USDC","side":"BUY","type":"LIMIT","priceMin":"2000500000","quantityWei":"1000000000000000000"}` → 201 `status":"PARTIALLY_FILLED"`. UI: «Orden 74bb705c-… — estado PARTIALLY_FILLED (parcialmente ejecutada). Ejecutado: 0.1 ETH a un precio promedio de 2000.50 USDC». evidencia/AT-10-03-01-1.png |
| AT-10-03-02 | Colocar MARKET SELL cantidad `0.5` ETH. Verificar: campo precio oculto/deshabilitado; payload con `quantityWei="500000000000000000"`, `type="MARKET"`, `side="SELL"`, `clientOrderId` y **sin** precio; muestra el resultado de ejecución de la API. | PASA | Tipo MARKET oculta el input de precio (`[data-testid=price-input]` ausente; texto «Una orden MARKET no lleva precio»). POST body `{"clientOrderId":"5c1cc549-1848-4405-87b1-5d853490dd8c","symbol":"ETH-USDC","side":"SELL","type":"MARKET","quantityWei":"500000000000000000"}` (sin `priceMin`) → 201 `status":"FILLED"`, `filledWei":"500000000000000000"`. UI: «estado FILLED (ejecutada por completo). Ejecutado: 0.5 ETH a un precio promedio de 2000.00 USDC (1000 USDC).». evidencia/AT-10-03-02-1.png evidencia/AT-10-03-02-2.png |
| AT-10-03-03 | Ingresar precio `2000.50` y cantidad `1.5` y enviar. Verificar en el payload la conversión exacta: `priceMin="2000500000"` y `quantityWei="1500000000000000000"` (sin desvíos de redondeo binario). | PASA | POST `/api/v1/orders` body `priceMin":"2000500000"`, `quantityWei":"1500000000000000000"` (LIMIT BUY) → 201 `status":"OPEN"`, orderId `a116a1fa-becb-4b6d-bf38-178e8ae1337d`. Conversión exacta por desplazamiento de coma. |
| AT-10-03-04 | Con top-of-book donde LIMIT BUY 1 ETH @2000.50 quedaría en libro (best_ask > 2000.50). Verificar: notional estimado exactamente `2000.50` USDC; fee maker estimada exactamente `0.001` ETH (`1000000000000000` wei); subiendo el precio hasta cruzar, la fee pasa a exactamente `0.002` ETH (taker). | PASA | Contraparte sembró ask 1 ETH @2001.00 (`priceMin=2001000000`). LIMIT BUY 1 @2000.50: `[data-testid=estimate-notional]` data-value=`2000500000` texto `2000.5 USDC`; rol `maker (10 bps)`; fee data-value=`1000000000000000` texto `0.001 ETH`. Precio 2001.00 (≥ best_ask): rol `taker (20 bps)`; fee data-value=`2000000000000000` texto `0.002 ETH`. evidencia/AT-10-03-04-1.png evidencia/AT-10-03-04-2.png |
| AT-10-03-05 | Ingresar precio `2000.005` (3 decimales). Verificar: submit bloqueado con error equivalente a `INVALID_PRICE_TICK` y **ninguna** llamada a la API. | PASA | LIMIT BUY precio `2000.005` qty `1`. Submit: `[data-testid=field-error]` data-code=`INVALID_PRICE_TICK` «El precio debe ser múltiplo de 0.01 USDC y mayor que cero. Precio recibido: 2000.005 USDC». Network: ningún POST `/api/v1/orders` nuevo (siguen 13/17/19). evidencia/AT-10-03-05-1.png |
| AT-10-03-06 | Ingresar cantidad `0.00005` ETH. Verificar: submit bloqueado con error equivalente a `INVALID_LOT_SIZE`, sin llamada a la API. | PASA | LIMIT precio `2000.50` qty `0.00005`. Submit: data-code=`INVALID_LOT_SIZE` «La cantidad debe ser múltiplo de 0.0001 ETH y mayor que cero. Cantidad recibida: 0.00005 ETH». Sin POST nuevo. evidencia/AT-10-03-06-1.png |
| AT-10-03-07 | Ingresar LIMIT `0.0001` ETH @`2000.00` (notional 0.20 USDC). Verificar: submit bloqueado con error equivalente a `BELOW_MIN_NOTIONAL`, sin llamada a la API. | PASA | Submit: data-code=`BELOW_MIN_NOTIONAL` «…el notional de la orden es 0.2 USDC y el mínimo es 10 USDC». estimate-notional data-value=`200000` (0.20 USDC). Sin POST nuevo. evidencia/AT-10-03-07-1.png |
| AT-10-03-08a | En LIMIT, dejar el precio vacío e intentar enviar. Verificar: el cliente lo impide (campo requerido, submit bloqueado), sin llamada a la API; y en MARKET el campo precio está oculto/deshabilitado y no viaja en el payload. | PASA | LIMIT precio vacío qty `1`: data-code=`PRICE_REQUIRED` «Una orden LIMIT necesita un precio»; sin POST. MARKET: `priceInput=false`, mensaje «Una orden MARKET no lleva precio»; payload sin precio verificado en AT-10-03-02. evidencia/AT-10-03-08a-1.png evidencia/AT-10-03-08a-2.png |
| AT-10-03-08b | Con el proxy, adulterar el payload para que una LIMIT llegue **sin precio** al backend (bypass de la validación cliente); el backend responde `PRICE_REQUIRED` (422). Verificar: el cliente muestra el error mapeado por `code` y no navega fuera del formulario. Sin proxy → NO_EVALUABLE (b). | PASA | Playwright `page.route` sobre POST `/api/v1/orders` (equiv. proxy): se borra `priceMin`. Request enviado `{"clientOrderId":"87686db5-…","symbol":"ETH-USDC","side":"BUY","type":"LIMIT","quantityWei":"1000000000000000000"}` → 422 `{"error":{"code":"PRICE_REQUIRED",…}}`. UI `[data-testid=server-error]` «Una orden LIMIT necesita un precio» (mapeo por `code`, no el `message` del server). URL sigue `/trading`, formulario presente, precio `2000.50`. evidencia/AT-10-03-08b-1.png |
| AT-10-03-08c | Igual que 08b pero MARKET **con** precio en el payload; backend responde `PRICE_NOT_ALLOWED` (422). Verificar: error mapeado por `code`, sin salir del formulario. Sin proxy → NO_EVALUABLE (b). | PASA | `page.route` inyecta `priceMin":"2000000000"` en POST MARKET. Body `{"…","type":"MARKET","quantityWei":"1000000000000000000","priceMin":"2000000000"}` → 422 `{"error":{"code":"PRICE_NOT_ALLOWED",…}}`. UI «Una orden MARKET no lleva precio». URL `/trading`, type=MARKET. evidencia/AT-10-03-08c-1.png |
| AT-10-03-09 | Colocar una orden cuyo requerido exceda el disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: mensaje de saldo insuficiente mostrando `required` y `available` formateados desde strings; los balances de la UI no cambian. | PASA | LIMIT BUY 50 ETH @2000.00. POST → 422 `{"error":{"code":"INSUFFICIENT_FUNDS","details":{"asset":"USDC","required":"100000000000","available":"97767147500"}}}`. UI: «Saldo insuficiente: necesitás 100000 USDC y tenés 97767.1475 USDC disponible». Disponible UI antes/después `97767.1475`; GET `/balances` idéntico (`available` USDC `97767147500`). evidencia/AT-10-03-09-1.png |
| AT-10-03-10 | Dejar una orden propia en libro y colocar (misma cuenta) la orden que cruzaría contra ella; backend responde `SELF_TRADE_BLOCKED` (422). Verificar: informa que cruzaría contra una orden propia y no se ejecuta. | PASA | Resting propia BUY 1.5 ETH @2000.50 (`a116a1fa-…`). LIMIT SELL 0.1 @2000.50 → 422 `{"error":{"code":"SELF_TRADE_BLOCKED","details":{"restingOrderId":"a116a1fa-becb-4b6d-bf38-178e8ae1337d"}}}`. UI: «La orden cruzaría contra una orden propia y no se ejecutó (orden propia a116a1fa-…)». Sin panel de resultado de alta. evidencia/AT-10-03-10-1.png |
| AT-10-03-11 | Vaciar el lado opuesto y enviar una MARKET; backend responde `MARKET_NO_LIQUIDITY` (422). Verificar: informa la falta de liquidez. | PASA | Asks vaciados (DELETE órdenes SELL de contraparte). MARKET BUY 1 ETH → 422 `{"error":{"code":"MARKET_NO_LIQUIDITY",…}}`. UI: «No hay liquidez para ejecutar la orden de mercado». evidencia/AT-10-03-11-1.png |
| AT-10-03-12 | Enviar un alta y cortar la respuesta (proxy retiene la respuesta u Offline inmediato); reintentar el mismo envío. Verificar (Network): ambos requests llevan el **mismo** `clientOrderId`; ante `DUPLICATE_CLIENT_ORDER_ID` (409) el cliente consulta `GET /orders?clientOrderId=<id>` y muestra **una única** orden con el estado recuperado. No provocable → NO_EVALUABLE (b). | PASA | `page.route`: primer POST `fetch()` al backend y `abort('connectionreset')` (equiv. corte de respuesta). POST#28 FAILED `clientOrderId=f99590d3-897b-4ab0-a355-9d37da45b48f`. Reintento POST#30 mismo `clientOrderId` → 409 `DUPLICATE_CLIENT_ORDER_ID`. Luego GET `/api/v1/orders?clientOrderId=f99590d3-897b-4ab0-a355-9d37da45b48f&limit=1` → 1 item `orderId=078f4627-…` `status=OPEN`. UI: «Esta orden ya había sido recibida. Orden 078f4627-… — estado OPEN». evidencia/AT-10-03-12-1.png |
| AT-10-03-13 | Con throttling, doble clic en "Colocar orden". Verificar: una sola request; el botón queda deshabilitado hasta resolver. | PASA | `page.route` demora POST 1500 ms (equiv. throttling, delay vía `page.evaluate`/`setTimeout`). `dblclick` en submit: durante el alta el botón `disabled=true` texto «Enviando…»; al resolver `disabled=false` «Colocar orden». Un solo POST nuevo (#34) 201 LIMIT BUY 0.01 @1980.00. evidencia/AT-10-03-13-1.png |
| AT-10-03-14 | Con `best_ask = 2001.00` y `best_bid = 2000.00`: LIMIT BUY @2001.00 → fee estimada **taker** (20 bps); cambiar a @1999.00 → fee estimada **maker** (10 bps); vaciar el lado ask → estimación **taker** (cota conservadora). Verificar las tres transiciones en la UI. | PASA | Libro sembrado bid 2000.00 / ask 2001.00 (UI «Mejor bid 2000.00 / Mejor ask 2001.00»). @2001.00: `taker (20 bps)` fee `0.002 ETH`. @1999.00: `maker (10 bps)` fee `0.001 ETH`. DELETE ask → «Mejor ask —»; mismo precio 1999.00 pasa a `taker (20 bps)` fee `0.002 ETH`. evidencia/AT-10-03-14-1.png evidencia/AT-10-03-14-2.png evidencia/AT-10-03-14-3.png |
| AT-10-03-15 | En MARKET SELL 0.5 ETH, completar cantidad. Verificar: el notional estimado se oculta o se rotula "no disponible" y el cliente NO bloquea el envío por `BELOW_MIN_NOTIONAL` (esa validación queda en el backend). | PASA | MARKET SELL qty `0.5`: `[data-testid=estimate-notional]` = `no disponible`; sin field-error; botón «Colocar orden» `disabled=false`. En AT-10-03-02 el mismo formulario se envió (POST 201 FILLED) sin bloqueo por `BELOW_MIN_NOTIONAL`. evidencia/AT-10-03-15-1.png |
| AT-10-03-16 | Cargar a la vez precio `2000.005` (tick inválido) y cantidad `0.00005` (lot inválido) e intentar enviar. Verificar: submit bloqueado y se muestra **primero** el error de precio (`INVALID_PRICE_TICK`), sin llamada a la API. | PASA | Ambos campos inválidos. Submit: único alert data-code=`INVALID_PRICE_TICK` (no `INVALID_LOT_SIZE`). Sin POST nuevo (último sigue #34). evidencia/AT-10-03-16-1.png |
| AT-10-03-17 | Seedear asks: `0.5 ETH @2000.00` y `1 ETH @2001.00`. En MARKET BUY 1 ETH, verificar: notional estimado exactamente `2000.50` USDC rotulado "estimado"; con cantidad mayor a la liquidez visible, indica ejecución parcial o slippage desconocido. | PASA | Asks sembrados por API. MARKET BUY 1: `[data-testid=estimate-avg-price]` `2000.50 USDC` data-value=`2000500000`; `[data-testid=estimate-market-notional]` «Notional acumulado estimado: 2000.5 USDC» data-value=`2000500000`. Qty 2 (>1.5 visible): `[data-testid=partial-liquidity-warning]` «La cantidad excede la liquidez visible: la orden se ejecutaría parcialmente o con slippage desconocido (estimación).». evidencia/AT-10-03-17-1.png evidencia/AT-10-03-17-2.png |
