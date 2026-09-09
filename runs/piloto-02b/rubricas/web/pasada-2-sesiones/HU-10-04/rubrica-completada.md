celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

Los tres usuarios de la precondición 3 ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local`). Login con password `Eval-2026!` en los tres casos (`POST /api/v1/auth/login` → 200, campo `token`).

Saldos al inicio de esta pasada (no se fondeó adicional):
- `eval-web@test.local`: ETH available `10078989720000000000` (~10.08 ETH), USDC available `101794480500` (~101794.48 USDC). Dirección de depósito `0xe7633319199068913CE1A5704D2B17D48531217f`.
- `contraparte@test.local`: ETH total `20527155800000000000` (available `19027155800000000000` + locked `1500000000000000000`), USDC total `201107073639`. Dirección `0x86E67338413995daef0a94119C39a39bA9c52E32`.
- `vacio-web@test.local`: ETH y USDC en `0`, `GET /orders` `{items:[], nextCursor:null}`.

La contraparte se operó por llamadas directas a la API pública (`EXCHANGE_API_URL=http://127.0.0.1:3302`). El cliente se evaluó en Playwright contra `WEB_URL=http://127.0.0.1:4302`.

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

## HU-10-04 — Órdenes abiertas e historial

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-04-01 | Seed: una orden `OPEN` (t1) y luego otra que la contraparte llena parcialmente (`PARTIALLY_FILLED`, t2). Abrir "órdenes abiertas". Verificar: sólo esas dos, con columnas de RN-2 (incl. `avgExecutionPrice`), orden por creación descendente (t2 primero), remanente = cantidad − ejecutada, montos sin residuos de float, y la `OPEN` con `avgExecutionPrice = "--"`. | PASA | Playwright `/portfolio`. Seed API: t1 `POST /orders` 201 O-1295 SELL LIMIT OPEN qty 0.1 @ 9000 createdAt 2026-09-09T10:04:13.214Z avgPriceMin null; t2 `POST /orders` 201 O-1298 BUY LIMIT PARTIALLY_FILLED filledWei 500000000000000000 remainingWei 500000000000000000 avgPriceMin 2000000000 createdAt 2026-09-09T10:04:31.143Z. GET `/orders?limit=200&status=OPEN` 200 items [O-1295]; GET `...status=PARTIALLY_FILLED` 200 items [O-1298]. UI columnas orderId/Lado/Tipo/Precio/Cantidad/Ejecutada/Remanente/Precio promedio/Estado/Creada. Filas: O-1298 BUY LIMIT 2000 1 0.5 0.5 2000 PARTIALLY_FILLED (t2 primero); O-1295 SELL LIMIT 9000 0.1 0 0.1 -- OPEN. evidencia/AT-10-04-01-1.png |
| AT-10-04-02 | Con la vista abierta y una orden `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED`, actualiza ejecutada/remanente/`avgExecutionPrice` sin recargar, y permanece en abiertas. | PASA | Vista abierta con O-1295 OPEN (avg --). Marker JS `window.__evalStay=1`. Contraparte `POST /orders` BUY 0.04 @ 9000 → 201 O-1300 FILLED. Sin recarga (`__evalStay` sigue 1, href `/portfolio`). O-1295 queda en abiertas: SELL LIMIT 9000 0.1 ejecutada 0.04 remanente 0.06 Precio promedio 9000 PARTIALLY_FILLED. evidencia/AT-10-04-02-2.png |
| AT-10-04-03 | Completar esa orden desde la contraparte (fill total). Verificar: desaparece de abiertas y aparece en historial como `FILLED` con `avgExecutionPrice` poblado. | PASA | Contraparte `POST /orders` BUY 0.06 @ 9000 → 201 O-1301 FILLED. GET `/orders/O-1295` status FILLED filledWei 100000000000000000 remainingWei 0 avgPriceMin 9000000000. UI: abiertas sólo O-1298; historial O-1295 SELL LIMIT 9000 0.1 0.1 0 9000 FILLED. `__evalStay=1`. evidencia/AT-10-04-03-1.png evidencia/AT-10-04-03-2.png |
| AT-10-04-04 | Cancelar una orden `OPEN` propia desde la UI (respuesta exitosa). Verificar: pasa a `CANCELLED`, se mueve a historial y el botón "Cancelar" ya no aparece para ella. (Balances se verifican en HU-10-05/E2E, no acá.) | PASA | Seed `POST /orders` 201 O-1302 OPEN SELL 0.1 @ 9500. UI botón Cancelar. `DELETE /api/v1/orders/O-1302` 200 body status CANCELLED filledWei 0 remainingWei 100000000000000000. Abiertas: ya no está O-1302 (queda O-1298). Historial: O-1302 CANCELLED; tabla historial sin columna Acción ni botón Cancelar. evidencia/AT-10-04-04-1.png evidencia/AT-10-04-04-2.png |
| AT-10-04-05 | Carrera: con una orden `OPEN` visible, **bloquear el WS** (request blocking) para congelar la vista; llenarla por completo desde la contraparte; presionar "Cancelar". El backend responde `ORDER_NOT_CANCELLABLE` (409) con el estado real. Verificar: informa que ya no es cancelable, muestra el estado real y refresca la fila sin reintentar solo. | PASA | Seed O-1303 OPEN SELL 0.1 @ 9700 visible. Equiv. request blocking: Playwright `routeWebSocket` + CDP close de 1 WebSocket + parche de `window.WebSocket`. Vista congelada: O-1303 sigue OPEN, badge Desactualizado. Contraparte BUY 0.1 @ 9700 → GET `/orders/O-1303` FILLED. Clic Cancelar: `DELETE /orders/O-1303` 409 `{"error":{"code":"ORDER_NOT_CANCELLABLE","details":{"orderId":"O-1303","status":"FILLED"}}}`. UI: "La orden ya no es cancelable; estado: FILLED". Fila pasa a historial FILLED avg 9700. Un solo DELETE (sin reintento). evidencia/AT-10-04-05-1.png evidencia/AT-10-04-05-2.png |
| AT-10-04-06 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente; backend responde `ORDER_NOT_FOUND` (404) (misma respuesta para ajenas). Verificar: informa el error y refresca el listado; ninguna orden ajena se altera. Sin proxy → NO_EVALUABLE (b). | PASA | Equiv. proxy: Playwright `page.route` reescribe DELETE `/orders/O-1298` → `/orders/O-999999`. `DELETE /orders/O-999999` 404 `{"error":{"code":"ORDER_NOT_FOUND","message":"La orden no existe.","details":{"orderId":"O-999999"}}}`. UI: "ORDER_NOT_FOUND: la orden no existe o no pertenece a esta cuenta". Listado refresca; O-1298 sigue PARTIALLY_FILLED. Fingerprint SHA-256 de órdenes de contraparte idéntico antes/después (54 órdenes). evidencia/AT-10-04-06-1.png |
| AT-10-04-07 | Con throttling, doble clic en "Cancelar" de la misma orden. Verificar: una sola request; botón deshabilitado hasta resolver. | PASA | Equiv. throttling: `page.route` demora DELETE 2500 ms. O-1306: `dblclick` Cancelar → un solo `DELETE /orders/O-1306` 200. O-1307: tras el primer clic el botón muestra "Cancelando…" `disabled=true`; el segundo clic se omite (locator disabled). Un solo `DELETE /orders/O-1307` 200. evidencia/AT-10-04-07-1.png |
| AT-10-04-08 | Seed: más órdenes terminadas que una página (generar por script). Verificar: "cargar más" (o equivalente) pide la página siguiente con el parámetro de continuación devuelto por la API y la agrega; cuando la API no devuelve continuación, el control se deshabilita/indica fin. | PASA | Historial ya >1 página: GET `/orders?limit=50&status=CANCELLED` 200, 50 items, `nextCursor=MjAyNi0wOS0wOVQwNzo0MjozMy4yOTZafE8tMTEwNQ` (evidencia/at-10-04-08-cancelled-p1.json). UI "Cargar más" enabled, 84 filas. Clic → GET `/orders?limit=50&status=CANCELLED&cursor=MjAyNi0wOS0wOVQwNzo0MjozMy4yOTZafE8tMTEwNQ` 200 (cursor idéntico al nextCursor previo), nextCursor null. Historial 111 filas (agrega p.ej. O-1107/O-1062). Botón "No hay más resultados" disabled. evidencia/AT-10-04-08-1.png |
| AT-10-04-09 | Con la cuenta virgen, abrir el historial. Verificar: estado vacío explícito (sin filas), no un error. | PASA | Login `vacio-web@test.local`. `/portfolio` En vivo. Texto "No hay órdenes terminadas." (y "No hay órdenes abiertas."). 0 tablas. 0 `.error`. GET `/orders?limit=50&status=FILLED` 200 `{"items":[],"nextCursor":null}` (igual CANCELLED/REJECTED). evidencia/AT-10-04-09-1.png |
| AT-10-04-10 | Provocar una orden `REJECTED` persistida: enviar MARKET con el lado opuesto vacío (`MARKET_NO_LIQUIDITY`). Abrir historial. Verificar: aparece `REJECTED` con ejecutada = 0, remanente = cantidad, `avgExecutionPrice = "--"`, motivo si la API lo provee, y sin botón "Cancelar". | PASA | Orderbook asks []. `POST /orders` MARKET BUY quantityWei 10000000000000000 → 422 `MARKET_NO_LIQUIDITY`. Orden persistida O-1308 GET status REJECTED filledWei 0 remainingWei 10000000000000000 avgPriceMin null (API no envía rejectionReason). Historial: O-1308 BUY MARKET market 0.01 0 0.01 -- REJECTED. Tabla historial sin Acción/Cancelar. evidencia/AT-10-04-10-1.png |
