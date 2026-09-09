celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1):
Los tres usuarios ya existían (`EMAIL_ALREADY_EXISTS` en `POST /api/v1/auth/register`). Se inició sesión con password `Eval-2026!`. Saldos al inicio de la pasada: `eval-web@test.local` ETH available=9614750000000000000 total=9614750000000000000, USDC available=100767897500; `contraparte@test.local` ETH available=8884490000000000000 locked=1500000000000000000 total=10384490000000000000, USDC available=99229812434; `vacio-web@test.local` ETH/USDC en 0 y sin órdenes. No se fondeó on-chain: los dos primeros ya cubrían 10 ETH y 100000 USDC (o equivalente residual de sesiones previas). Direcciones de depósito (no usadas): eval `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`, contraparte `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`. Contraparte operada por API (`POST /api/v1/auth/login` + `POST /api/v1/orders`), no desde la sesión del evaluador. Automatización: Playwright MCP (navegación, snapshot, click/type, route/throttle/rewrite, evaluate storage no requerido).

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
| AT-10-04-01 | Seed: una orden `OPEN` (t1) y luego otra que la contraparte llena parcialmente (`PARTIALLY_FILLED`, t2). Abrir "órdenes abiertas". Verificar: sólo esas dos, con columnas de RN-2 (incl. `avgExecutionPrice`), orden por creación descendente (t2 primero), remanente = cantidad − ejecutada, montos sin residuos de float, y la `OPEN` con `avgExecutionPrice = "--"`. | PASA | Seed API: POST /orders eval BUY LIMIT 1 ETH priceMin=1800000000 (t1 OPEN 1e0ba5c9-5322-4842-9a7a-d0e3f12b5397 createdAt=2026-09-09T11:02:46.553Z) luego SELL LIMIT 1 ETH priceMin=2500000000 (t2 c1385c9c-b6a4-46a3-a644-6e5605425aaf 11:02:46.606Z); contraparte BUY 0.4 ETH @ 2500 → t2 PARTIALLY_FILLED filledWei=400000000000000000 remainingWei=600000000000000000 avgPriceMin=2500000000. UI /orders GET /api/v1/orders?status=OPEN&status=PARTIALLY_FILLED&limit=200 → 200 dos ítems. Tabla abiertas (columnas Orden/Lado/Tipo/Precio/Cantidad/Ejecutada/Remanente/Precio prom. ejecución/Estado/Creada): t2 primero Venta LIMIT 2500.000000 1.000000000000000000 0.400000000000000000 0.600000000000000000 2500.000000 Parcialmente ejecutada; t1 Compra LIMIT 1800.000000 1.000000000000000000 0.000000000000000000 1.000000000000000000 -- Abierta. evidencia/AT-10-04-01-1.png |
| AT-10-04-02 | Con la vista abierta y una orden `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED`, actualiza ejecutada/remanente/`avgExecutionPrice` sin recargar, y permanece en abiertas. | PASA | Vista /orders abierta (sin recargar). Contraparte POST SELL LIMIT 0.4 ETH priceMin=1800000000 (order 3b118f1e, 201 FILLED) contra t1. Fila 1e0ba5c9 pasa a Parcialmente ejecutada, ejecutada 0.400000000000000000, remanente 0.600000000000000000, precio prom. 1800.000000; permanece en abiertas junto a c1385c9c. Badge En vivo. evidencia/AT-10-04-02-1.png |
| AT-10-04-03 | Completar esa orden desde la contraparte (fill total). Verificar: desaparece de abiertas y aparece en historial como `FILLED` con `avgExecutionPrice` poblado. | PASA | Contraparte POST SELL LIMIT 0.6 ETH priceMin=1800000000 completa 1e0ba5c9. GET /api/v1/orders/1e0ba5c9-5322-4842-9a7a-d0e3f12b5397 → 200 status=FILLED filledWei=1000000000000000000 remainingWei=0 avgPriceMin=1800000000. UI: desaparece de abiertas (queda c1385c9c); historial muestra Ejecutada avg 1800.000000 sin botón Cancelar. evidencia/AT-10-04-03-1.png |
| AT-10-04-04 | Cancelar una orden `OPEN` propia desde la UI (respuesta exitosa). Verificar: pasa a `CANCELLED`, se mueve a historial y el botón "Cancelar" ya no aparece para ella. (Balances se verifican en HU-10-05/E2E, no acá.) | PASA | Seed OPEN 5aa222eb-3af5-4d0f-9068-341ca630f397 BUY LIMIT 0.02 ETH @ 1000. Click Cancelar. DELETE /api/v1/orders/5aa222eb-3af5-4d0f-9068-341ca630f397 → 200 status=CANCELLED. Fila pasa a historial Cancelada; el botón Cancelar ya no aparece. evidencia/AT-10-04-04-1.png |
| AT-10-04-05 | Carrera: con una orden `OPEN` visible, **bloquear el WS** (request blocking) para congelar la vista; llenarla por completo desde la contraparte; presionar "Cancelar". El backend responde `ORDER_NOT_CANCELLABLE` (409) con el estado real. Verificar: informa que ya no es cancelable, muestra el estado real y refresca la fila sin reintentar solo. | PASA | WS bloqueado (request blocking equivalente: FakeWebSocket que no entrega eventos, sin resync). OPEN e80b2dff-e4f8-4025-826b-aac11f6f9790 visible Abierta. Contraparte SELL 0.02 ETH @ 1200 → backend FILLED. UI congelada sigue Abierta. Click Cancelar: DELETE → 409 {error.code=ORDER_NOT_CANCELLABLE, details.status=FILLED}; un solo DELETE (sin reintento); GET /orders/{id} 200 FILLED. Aviso: "La orden e80b2dff-e4f8-4025-826b-aac11f6f9790 ya no se puede cancelar: su estado real es FILLED". Fila en historial Ejecutada. evidencia/AT-10-04-05-1.png |
| AT-10-04-06 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente; backend responde `ORDER_NOT_FOUND` (404) (misma respuesta para ajenas). Verificar: informa el error y refresca el listado; ninguna orden ajena se altera. Sin proxy → NO_EVALUABLE (b). | PASA | Proxy Playwright (route.continue url): DELETE /api/v1/orders/078f7fa3-0f21-4319-ad40-855456042327 reescrito a /api/v1/orders/00000000-0000-4000-8000-000000000099. Backend 404 {error.code=ORDER_NOT_FOUND, details.orderId=00000000-0000-4000-8000-000000000099}. Aviso "La orden ya no existe o no es tuya; actualizamos el listado". Tras refresh la propia 078f7fa3 sigue OPEN; orden ajena contraparte 96cddc37-5d1c-4b87-97c6-07a1440c2700 sigue OPEN quantityWei=10000000000000000. evidencia/AT-10-04-06-1.png |
| AT-10-04-07 | Con throttling, doble clic en "Cancelar" de la misma orden. Verificar: una sola request; botón deshabilitado hasta resolver. | PASA | Throttling: page.route demora 2500 ms el DELETE /api/v1/orders/1ec7b6da-8918-4e17-ba55-d2f4e80f973b. Doble click en Cancelar: una sola DELETE. Durante el vuelo botón disabled aria-busy=true texto Cancelando…. Al resolver: historial Cancelada. evidencia/AT-10-04-07-1.png |
| AT-10-04-08 | Seed: más órdenes terminadas que una página (generar por script). Verificar: "cargar más" (o equivalente) pide la página siguiente con el parámetro de continuación devuelto por la API y la agrega; cuando la API no devuelve continuación, el control se deshabilita/indica fin. | PASA | Seed script: 25 órdenes terminales. Primera página GET /api/v1/orders?status=FILLED&status=CANCELLED&status=REJECTED&limit=20 → 200 items=20 nextCursor=bzoyMDI2LTA5LTA5VDEwOjQ0OjQyLjkzNVp8NzRiYjcwNWMtMDc3Zi00MmJjLWFhOGUtYzQ5MDgwOGM4MTZm. UI 20 filas, Cargar más habilitado. Click → GET ...&limit=20&cursor=bzoyMDI2LTA5LTA5VDEwOjQ0OjQyLjkzNVp8NzRiYjcwNWMtMDc3Zi00MmJjLWFhOGUtYzQ5MDgwOGM4MTZm; lista agrega a 25; Cargar más disabled (API nextCursor=null). evidencia/AT-10-04-08-1.png |
| AT-10-04-09 | Con la cuenta virgen, abrir el historial. Verificar: estado vacío explícito (sin filas), no un error. | PASA | Login vacio-web@test.local. GET /api/v1/orders?status=FILLED&status=CANCELLED&status=REJECTED&limit=20 → 200 {items:[], nextCursor:null}. Historial: "Todavía no tenés órdenes terminadas." sin filas ni alerta de error; Cargar más disabled. evidencia/AT-10-04-09-1.png |
| AT-10-04-10 | Provocar una orden `REJECTED` persistida: enviar MARKET con el lado opuesto vacío (`MARKET_NO_LIQUIDITY`). Abrir historial. Verificar: aparece `REJECTED` con ejecutada = 0, remanente = cantidad, `avgExecutionPrice = "--"`, motivo si la API lo provee, y sin botón "Cancelar". | PASA | Orderbook bids=[]. POST /api/v1/orders MARKET SELL quantityWei=50000000000000000 → 422 MARKET_NO_LIQUIDITY; orden persistida c945aa5b-3b5f-41ac-a5ee-15a6b5c08088 REJECTED filledWei=0 remainingWei=50000000000000000 avgPriceMin=null (API sin rejectReason). Historial: Venta MARKET market 0.050000000000000000 ejecutada 0.000000000000000000 remanente 0.050000000000000000 avg -- Rechazada; sin botón Cancelar. evidencia/AT-10-04-10-1.png |
