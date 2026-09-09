celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1): POST `/api/v1/auth/register` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` con contraseña `Eval-2026!` devolvió 409 `EMAIL_ALREADY_EXISTS` (sesión anterior). Login 200 con esa contraseña. Saldos ya próximos al seed; se completó el faltante on-chain contra el RPC del SUT (`http://127.0.0.1:8546`, USDC `0x5FbDB2315678afecb367f032d93F642f64180aa3`): ETH nativo a la dirección de depósito y `mint` ERC-20, luego `anvil_mine` 13 bloques. Tras acreditar: eval-web 10 ETH y ≥100000 USDC; contraparte ≥10 ETH y 100000 USDC; vacio-web 0/0 y sin órdenes. Contraparte y seed de órdenes se operaron por API pública, nunca desde la sesión del evaluador. Navegador: Playwright MCP.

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
| AT-10-04-01 | Seed: una orden `OPEN` (t1) y luego otra que la contraparte llena parcialmente (`PARTIALLY_FILLED`, t2). Abrir "órdenes abiertas". Verificar: sólo esas dos, con columnas de RN-2 (incl. `avgExecutionPrice`), orden por creación descendente (t2 primero), remanente = cantidad − ejecutada, montos sin residuos de float, y la `OPEN` con `avgExecutionPrice = "--"`. | PASA | Playwright. Seed API: POST /api/v1/orders eval SELL LIMIT 1 ETH priceMin=9000000000 → O-1077 OPEN t1 201; POST BUY LIMIT 1 ETH priceMin=2000000000 → O-1078 t2 201; POST contraparte SELL 0.4 ETH @ 2000 → fill. UI /portfolio abiertas: O-1078 PARTIALLY_FILLED primero (BUY, 2000, cant 1, ej 0.4, rem 0.6, avg 2000) luego O-1077 OPEN (SELL, 9000, 1, 0, 1, --). Columnas orderId/Lado/Tipo/Precio/Cantidad/Ejecutada/Remanente/Precio promedio/Estado/Creada/Acción. GET /orders?limit=200&status=OPEN y status=PARTIALLY_FILLED 200. evidencia/AT-10-04-01-1.png |
| AT-10-04-02 | Con la vista abierta y una orden `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED`, actualiza ejecutada/remanente/`avgExecutionPrice` sin recargar, y permanece en abiertas. | PASA | Vista /portfolio abierta (sin reload). POST contraparte BUY LIMIT 0.4 ETH priceMin=9000000000 201 FILLED. GET /orders/O-1077 → PARTIALLY_FILLED filledWei=400000000000000000 remainingWei=600000000000000000 avgPriceMin=9000000000. UI fila O-1077: 0.4 / 0.6 / 9000 / PARTIALLY_FILLED y botón Cancelar (sigue en abiertas). evidencia/AT-10-04-02-1.png |
| AT-10-04-03 | Completar esa orden desde la contraparte (fill total). Verificar: desaparece de abiertas y aparece en historial como `FILLED` con `avgExecutionPrice` poblado. | PASA | POST contraparte BUY LIMIT 0.6 ETH @ 9000 201 FILLED. GET /orders/O-1077 FILLED filledWei=1000000000000000000 remainingWei=0 avgPriceMin=9000000000. UI abiertas: solo O-1078. Historial primera fila O-1077 SELL LIMIT 9000 cant 1 ej 1 rem 0 avg 9000 FILLED (sin Cancelar). evidencia/AT-10-04-03-1.png |
| AT-10-04-04 | Cancelar una orden `OPEN` propia desde la UI (respuesta exitosa). Verificar: pasa a `CANCELLED`, se mueve a historial y el botón "Cancelar" ya no aparece para ella. (Balances se verifican en HU-10-05/E2E, no acá.) | PASA | Click Cancelar en O-1078 (PARTIALLY_FILLED cancelable). DELETE /api/v1/orders/O-1078 → 200. UI: "No hay órdenes abiertas."; historial O-1078 CANCELLED; ningún botón Cancelar. evidencia/AT-10-04-04-1.png |
| AT-10-04-05 | Carrera: con una orden `OPEN` visible, **bloquear el WS** (request blocking) para congelar la vista; llenarla por completo desde la contraparte; presionar "Cancelar". El backend responde `ORDER_NOT_CANCELLABLE` (409) con el estado real. Verificar: informa que ya no es cancelable, muestra el estado real y refresca la fila sin reintentar solo. | PASA | Playwright. Orden O-1084 OPEN SELL 0.1 ETH @ 8100 visible. Equiv. request blocking WS: se interceptó el parse de frames type=order para congelar la vista. POST contraparte BUY 0.1 @ 8100 → backend GET O-1084 FILLED; UI seguía OPEN+Cancelar. evidencia/AT-10-04-05-1.png. Click Cancelar: DELETE /api/v1/orders/O-1084 → 409 {"error":{"code":"ORDER_NOT_CANCELLABLE","details":{"orderId":"O-1084","status":"FILLED"}}}. UI: "La orden ya no es cancelable; estado: FILLED". Un solo DELETE (sin reintento); luego GET /orders por status (refresh) y fila FILLED en historial. evidencia/AT-10-04-05-2.png |
| AT-10-04-06 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente; backend responde `ORDER_NOT_FOUND` (404) (misma respuesta para ajenas). Verificar: informa el error y refresca el listado; ninguna orden ajena se altera. Sin proxy → NO_EVALUABLE (b). | PASA | Playwright page.route (equiv. proxy): DELETE de O-1086 reescrito a /api/v1/orders/O-999999. DELETE O-999999 → 404 {"error":{"code":"ORDER_NOT_FOUND","details":{"orderId":"O-999999"}}}. UI: "ORDER_NOT_FOUND: la orden no existe o no pertenece a esta cuenta" y refresh GET /orders. GET O-1086 sigue OPEN; GET contraparte O-1087 sigue OPEN. evidencia/AT-10-04-06-1.png |
| AT-10-04-07 | Con throttling, doble clic en "Cancelar" de la misma orden. Verificar: una sola request; botón deshabilitado hasta resolver. | PASA | Playwright page.route delay en DELETE (equiv. throttling). Doble clic: el botón pasó a disabled "Cancelando…"; el segundo clic no se despachó (elemento disabled). Clicks JS extra en disabled no emitieron más DELETE. Única request: DELETE /api/v1/orders/O-1086 → 200. Tras resolver, O-1086 CANCELLED y sin botón. evidencia/AT-10-04-07-1.png evidencia/AT-10-04-07-2.png |
| AT-10-04-08 | Seed: más órdenes terminadas que una página (generar por script). Verificar: "cargar más" (o equivalente) pide la página siguiente con el parámetro de continuación devuelto por la API y la agrega; cuando la API no devuelve continuación, el control se deshabilita/indica fin. | PASA | Script: 55 LIMIT SELL canceladas. GET /orders?status=CANCELLED&limit=50 → 50 items nextCursor=MjAyNi0wOS0wOVQwNzo0MjozMi45MTJafE8tMTA5Mw. UI inicial 63 filas historial, botón "Cargar más" enabled. Click: GET /api/v1/orders?limit=50&status=CANCELLED&cursor=MjAyNi0wOS0wOVQwNzo0MjozMi45MTJafE8tMTA5Mw 200; filas 63→78. Botón "No hay más resultados" disabled. evidencia/AT-10-04-08-1.png |
| AT-10-04-09 | Con la cuenta virgen, abrir el historial. Verificar: estado vacío explícito (sin filas), no un error. | PASA | Login vacio-web@test.local. /portfolio: "No hay órdenes terminadas." (clase empty), sin .error, 0 tablas/filas de historial. evidencia/AT-10-04-09-1.png |
| AT-10-04-10 | Provocar una orden `REJECTED` persistida: enviar MARKET con el lado opuesto vacío (`MARKET_NO_LIQUIDITY`). Abrir historial. Verificar: aparece `REJECTED` con ejecutada = 0, remanente = cantidad, `avgExecutionPrice = "--"`, motivo si la API lo provee, y sin botón "Cancelar". | PASA | Libro bids=[], asks=[]. POST /api/v1/orders MARKET BUY quantityWei=50000000000000000 → 422 MARKET_NO_LIQUIDITY. GET status=REJECTED: O-1143 filledWei=0 remainingWei=50000000000000000 avgPriceMin=null (API no envía rejectionReason). UI historial: O-1143 BUY MARKET market 0.05 / 0 / 0.05 / -- / REJECTED; 0 botones Cancelar. evidencia/AT-10-04-10-1.png |

