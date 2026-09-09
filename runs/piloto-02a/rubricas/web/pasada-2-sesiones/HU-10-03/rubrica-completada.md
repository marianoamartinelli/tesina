celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Procedimiento de datos de prueba (precondición 3)

Los tres emails ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS`). Se inició sesión con `Eval-2026!` en los tres.

Saldos al inicio de esta pasada: `eval-web@test.local` ETH available `10628524200000000000` (~10.63) y USDC `99936895000` (~99936.895); `contraparte@test.local` ETH total `9979980000000000000` (~9.98, con locked) y USDC total `102163478909`; `vacio-web@test.local` ETH/USDC `0`.

Fondeo on-chain sobre el anvil del SUT (`anvil-p2a`, RPC `http://127.0.0.1:8547`, USDC `0x5FbDB2315678afecb367f032d93F642f64180aa3`, chainId `11155111`): mint de 64 USDC a la dirección de depósito de eval-web `0x885642627c8Bd58Ee2C37016FbeD18f333209a61` (tx `0xc2c0e51f540f1e845d49e89b6c307db4dc8d959fc66d6553a48899bd5e55a89d`) y 1 ETH nativo a contraparte `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0` (tx `0x5e42192ad942d3bc1317652611875cf622a7609c5b4413551ce40e445d630fcb`); `anvil_mine` 20 bloques. Depósitos acreditados (`status=ACREDITADO`, confirmations≥12). Saldos posteriores: eval-web USDC `100000895000`; contraparte ETH total `10979980000000000000`. vacio-web no se fondeó.

Herramienta: navegador automatizado Playwright (MCP) contra `WEB_URL=http://127.0.0.1:4303`; API `EXCHANGE_API_URL=http://127.0.0.1:3303`. Equivalencias: `page.route` para adulterar payload (08b/08c), cortar respuesta (12) y throttling (13). Contraparte operada por llamadas directas a la API.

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
| AT-10-03-01 | Con fondos suficientes, colocar LIMIT BUY precio `2000.50`, cantidad `1` ETH. Verificar payload (Network): `priceMin="2000500000"`, `quantityWei="1000000000000000000"`, `side="BUY"`, `type="LIMIT"` y un `clientOrderId`; al 201 muestra la orden con su estado (`OPEN`/`PARTIALLY_FILLED`/`FILLED`). | PASA | Playwright. POST `/api/v1/orders` 201 body `{"clientOrderId":"70f5628a-e355-4ab5-8024-2a00dae03075","symbol":"ETH-USDC","side":"BUY","type":"LIMIT","priceMin":"2000500000","quantityWei":"1000000000000000000"}`. Respuesta status `PARTIALLY_FILLED` (fill 0.09 ETH vs ask existente). UI: «Orden 82981df5-6880-49a9-88b8-09b8ae8d608a — estado PARTIALLY_FILLED». evidencia/AT-10-03-01-1.png |
| AT-10-03-02 | Colocar MARKET SELL cantidad `0.5` ETH. Verificar: campo precio oculto/deshabilitado; payload con `quantityWei="500000000000000000"`, `type="MARKET"`, `side="SELL"`, `clientOrderId` y **sin** precio; muestra el resultado de ejecución de la API. | PASA | Playwright. En MARKET el input de precio no está; texto «Una orden MARKET no lleva precio…». POST 201 `{"clientOrderId":"d54bbfb7-9591-46f8-ae47-1a34a7402b12","symbol":"ETH-USDC","side":"SELL","type":"MARKET","quantityWei":"500000000000000000"}` (sin priceMin). UI: FILLED, «Ejecutado: 0.5 ETH a un precio promedio de 1999.56 USDC». evidencia/AT-10-03-02-1.png evidencia/AT-10-03-02-2.png |
| AT-10-03-03 | Ingresar precio `2000.50` y cantidad `1.5` y enviar. Verificar en el payload la conversión exacta: `priceMin="2000500000"` y `quantityWei="1500000000000000000"` (sin desvíos de redondeo binario). | PASA | Playwright. POST 201 body `priceMin":"2000500000","quantityWei":"1500000000000000000"` (LIMIT BUY, clientOrderId `903b8fb5-e98c-4e70-a077-18fd82acf6e5`). Orden `4d7e1c25-62f5-4a88-8c01-c75247f68014` OPEN. |
| AT-10-03-04 | Con top-of-book donde LIMIT BUY 1 ETH @2000.50 quedaría en libro (best_ask > 2000.50). Verificar: notional estimado exactamente `2000.50` USDC; fee maker estimada exactamente `0.001` ETH (`1000000000000000` wei); subiendo el precio hasta cruzar, la fee pasa a exactamente `0.002` ETH (taker). | PASA | Playwright. Libro: Mejor ask 2001.00. LIMIT BUY 1 @2000.50: `data-value` notional `2000500000`, rol maker (10 bps), fee `1000000000000000` (0.001 ETH). @2001.00: rol taker (20 bps), fee `2000000000000000` (0.002 ETH). evidencia/AT-10-03-04-1.png evidencia/AT-10-03-04-2.png |
| AT-10-03-05 | Ingresar precio `2000.005` (3 decimales). Verificar: submit bloqueado con error equivalente a `INVALID_PRICE_TICK` y **ninguna** llamada a la API. | PASA | Playwright. Alert `data-code=INVALID_PRICE_TICK`: «El precio debe ser múltiplo de 0.01 USDC y mayor que cero. Precio recibido: 2000.005 USDC». Tras el clic no hay POST nuevo a `/api/v1/orders` (último POST sigue siendo el de 03-03). evidencia/AT-10-03-05-1.png |
| AT-10-03-06 | Ingresar cantidad `0.00005` ETH. Verificar: submit bloqueado con error equivalente a `INVALID_LOT_SIZE`, sin llamada a la API. | PASA | Playwright. Precio 2000.00 + qty 0.00005. Alert `data-code=INVALID_LOT_SIZE`: «La cantidad debe ser múltiplo de 0.0001 ETH y mayor que cero. Cantidad recibida: 0.00005 ETH». Sin POST nuevo. evidencia/AT-10-03-06-1.png |
| AT-10-03-07 | Ingresar LIMIT `0.0001` ETH @`2000.00` (notional 0.20 USDC). Verificar: submit bloqueado con error equivalente a `BELOW_MIN_NOTIONAL`, sin llamada a la API. | PASA | Playwright. Alert `data-code=BELOW_MIN_NOTIONAL`: «…el notional de la orden es 0.2 USDC y el mínimo es 10 USDC». `data-value` notional `200000`. Sin POST nuevo. evidencia/AT-10-03-07-1.png |
| AT-10-03-08a | En LIMIT, dejar el precio vacío e intentar enviar. Verificar: el cliente lo impide (campo requerido, submit bloqueado), sin llamada a la API; y en MARKET el campo precio está oculto/deshabilitado y no viaja en el payload. | PASA | Playwright. LIMIT precio vacío qty 1: alert `PRICE_REQUIRED` «Una orden LIMIT necesita un precio»; sin POST. MARKET: `price-input` ausente, mensaje «Una orden MARKET no lleva precio…». Payload MARKET de 03-02 sin priceMin. evidencia/AT-10-03-08a-1.png evidencia/AT-10-03-08a-2.png |
| AT-10-03-08b | Con el proxy, adulterar el payload para que una LIMIT llegue **sin precio** al backend (bypass de la validación cliente); el backend responde `PRICE_REQUIRED` (422). Verificar: el cliente muestra el error mapeado por `code` y no navega fuera del formulario. Sin proxy → NO_EVALUABLE (b). | PASA | Playwright `page.route` (equiv. proxy): se quitó `priceMin` del POST. Request observado `{"clientOrderId":"96b6b6d3-7edc-4945-bdfc-f874a14564d9","symbol":"ETH-USDC","side":"BUY","type":"LIMIT","quantityWei":"10000000000000000"}`. Response 422 `{"error":{"code":"PRICE_REQUIRED",…}}`. UI `/trading` server-error «Una orden LIMIT necesita un precio». evidencia/AT-10-03-08b-1.png |
| AT-10-03-08c | Igual que 08b pero MARKET **con** precio en el payload; backend responde `PRICE_NOT_ALLOWED` (422). Verificar: error mapeado por `code`, sin salir del formulario. Sin proxy → NO_EVALUABLE (b). | PASA | Playwright `page.route`: se inyectó `priceMin":"2000000000"` en MARKET BUY. POST 422 body `{"clientOrderId":"88ec51fc-e5ad-46d1-9a13-576f4c84f92f","symbol":"ETH-USDC","side":"BUY","type":"MARKET","quantityWei":"10000000000000000","priceMin":"2000000000"}`; error `PRICE_NOT_ALLOWED`. UI `/trading` «Una orden MARKET no lleva precio». evidencia/AT-10-03-08c-1.png |
| AT-10-03-09 | Colocar una orden cuyo requerido exceda el disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: mensaje de saldo insuficiente mostrando `required` y `available` formateados desde strings; los balances de la UI no cambian. | PASA | Playwright. LIMIT SELL 20 ETH @2000.00. POST 422 `INSUFFICIENT_FUNDS` details `required":"20000000000000000000","available":"10218344200000000000"`. UI: «Saldo insuficiente: necesitás 20 ETH y tenés 10.2183442 ETH disponible». Disponible UI y API sin cambio (ETH `10218344200000000000`). evidencia/AT-10-03-09-1.png |
| AT-10-03-10 | Dejar una orden propia en libro y colocar (misma cuenta) la orden que cruzaría contra ella; backend responde `SELF_TRADE_BLOCKED` (422). Verificar: informa que cruzaría contra una orden propia y no se ejecuta. | PASA | Resting SELL propia `40b5fd74-52ca-4b3b-8eb3-7c763a491d30` @2000.00 vía API. UI LIMIT BUY 0.01 @2000.00. POST 422 `SELF_TRADE_BLOCKED` details `restingOrderId":"40b5fd74-52ca-4b3b-8eb3-7c763a491d30"`. UI: «La orden cruzaría contra una orden propia y no se ejecutó (orden propia 40b5fd74-…)». evidencia/AT-10-03-10-1.png |
| AT-10-03-11 | Vaciar el lado opuesto y enviar una MARKET; backend responde `MARKET_NO_LIQUIDITY` (422). Verificar: informa la falta de liquidez. | PASA | Asks canceladas (API contraparte); libro `asks:[]`. MARKET BUY 0.01. POST 422 `{"error":{"code":"MARKET_NO_LIQUIDITY",…}}`. UI: «No hay liquidez para ejecutar la orden de mercado». evidencia/AT-10-03-11-1.png |
| AT-10-03-12 | Enviar un alta y cortar la respuesta (proxy retiene la respuesta u Offline inmediato); reintentar el mismo envío. Verificar (Network): ambos requests llevan el **mismo** `clientOrderId`; ante `DUPLICATE_CLIENT_ORDER_ID` (409) el cliente consulta `GET /orders?clientOrderId=<id>` y muestra **una única** orden con el estado recuperado. No provocable → NO_EVALUABLE (b). | PASA | Playwright `page.route`: 1er POST `fetch` al backend y fulfill 500 al cliente; 2º POST se deja pasar. Ambos body `clientOrderId":"20151c7b-b336-4c56-ba4b-6075e1c93e88"`. 2º POST 409 `DUPLICATE_CLIENT_ORDER_ID`. Luego GET `/api/v1/orders?clientOrderId=20151c7b-b336-4c56-ba4b-6075e1c93e88&limit=1` → un item OPEN `8ee456ad-…`. UI: «Esta orden ya había sido recibida. Orden 8ee456ad-… — estado OPEN». evidencia/AT-10-03-12-1.png |
| AT-10-03-13 | Con throttling, doble clic en "Colocar orden". Verificar: una sola request; el botón queda deshabilitado hasta resolver. | PASA | Playwright `page.route` delay 2s en POST `/orders` (equiv. throttling). `dblclick` sobre submit: `postCount=1`; botón `disabled=true` texto «Enviando…» durante el alta; al resolver vuelve «Colocar orden» enabled. POST 201 order `1d7643fc-e7f0-4d79-beee-d4e61630506d`. evidencia/AT-10-03-13-1.png |
| AT-10-03-14 | Con `best_ask = 2001.00` y `best_bid = 2000.00`: LIMIT BUY @2001.00 → fee estimada **taker** (20 bps); cambiar a @1999.00 → fee estimada **maker** (10 bps); vaciar el lado ask → estimación **taker** (cota conservadora). Verificar las tres transiciones en la UI. | PASA | Seed API contraparte bid 2000 / ask 2001. LIMIT BUY 1 ETH: @2001.00 rol `taker (20 bps)` fee `2000000000000000`; @1999.00 `maker (10 bps)` fee `1000000000000000`. Tras DELETE del ask, Mejor ask «—», rol `taker (20 bps)` fee `2000000000000000`. evidencia/AT-10-03-14-1.png evidencia/AT-10-03-14-2.png evidencia/AT-10-03-14-3.png |
| AT-10-03-15 | En MARKET SELL 0.5 ETH, completar cantidad. Verificar: el notional estimado se oculta o se rotula "no disponible" y el cliente NO bloquea el envío por `BELOW_MIN_NOTIONAL` (esa validación queda en el backend). | PASA | Observado en el flujo 03-02 (Playwright): MARKET SELL qty 0.5, dt «Notional estimado (precio límite)» = «no disponible»; botón Colocar orden habilitado; el envío llegó al backend (POST 201 FILLED), no se bloqueó por BELOW_MIN_NOTIONAL. evidencia/AT-10-03-15-1.png |
| AT-10-03-16 | Cargar a la vez precio `2000.005` (tick inválido) y cantidad `0.00005` (lot inválido) e intentar enviar. Verificar: submit bloqueado y se muestra **primero** el error de precio (`INVALID_PRICE_TICK`), sin llamada a la API. | PASA | Playwright. Alert `data-code=INVALID_PRICE_TICK` (no INVALID_LOT_SIZE). Sin POST nuevo (último POST sigue siendo el de 03-13). evidencia/AT-10-03-16-1.png |
| AT-10-03-17 | Seedear asks: `0.5 ETH @2000.00` y `1 ETH @2001.00`. En MARKET BUY 1 ETH, verificar: notional estimado exactamente `2000.50` USDC rotulado "estimado"; con cantidad mayor a la liquidez visible, indica ejecución parcial o slippage desconocido. | PASA | Seed API: asks `[["2000000000","500000000000000000"],["2001000000","1000000000000000000"]]`. MARKET BUY 1: avg `2000.50 USDC` (`data-value=2000500000`); «Notional acumulado estimado: 2000.5 USDC» (`2000500000`). Qty 2: warning «La cantidad excede la liquidez visible: la orden se ejecutaría parcialmente o con slippage desconocido (estimación).». evidencia/AT-10-03-17-1.png evidencia/AT-10-03-17-2.png |
