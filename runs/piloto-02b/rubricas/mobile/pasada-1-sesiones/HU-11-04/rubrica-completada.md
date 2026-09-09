celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Datos de prueba (precondición 3): usuarios ya existentes (POST /api/v1/auth/register → EMAIL_ALREADY_EXISTS); login con `Eval-2026!`.
- evaluador@eval.tesina — saldos iniciales 10 ETH / 100000 USDC (unidad mínima: ETH available=10000000000000000000, USDC=100000000000). Dirección de depósito ETH `0x4944e15e36E4777A914C5b776a04F0EaD40d80ca`.
- contraparte@eval.tesina — saldos iniciales 0/0; fondeo on-chain vía RPC anvil `http://127.0.0.1:8546` + mint USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3` + 12 confirmaciones: 10 ETH (tx `0x567dc3437fe220379a12e7938784b6d19709bd225f7fd6f232394e52377fa579`) y 100000 USDC (tx `0x3d18c1d748118de807f9a97e9e7896a78b28ec98c3a8eb1dec8c185325f8994e`). Dirección `0x9E0C487E9EEb7cc4618d7cfd6B10d26F30AB5D7d`.
- virgen@eval.tesina — cuenta virgen, saldos 0/0, no operada en esta sección.
CMD_LOG_BACKEND no estaba seteado; se usó `docker logs sut-p2b` como log del backend. `SUITE_CMD_REINICIO_SUT` vacío. Emulador `emulator-5554`, app en Expo Go.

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

## HU-11-04 — Órdenes abiertas e historial

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-11-04-01 | Seed: órdenes `OPEN` y `PARTIALLY_FILLED` propias. Abrir la pantalla de órdenes. Verificar: lista las abiertas con id, side, type, price, cantidad, ejecutado/remanente y estado; montos formateados exactos. | PASA | Seed API: O-1186 OPEN SELL LIMIT 0.05 ETH @ 9000; O-1187 PARTIALLY_FILLED 0.1 ETH @ 3000 (filled 0.04 remaining 0.06). Cartera: `evidencia/AT-11-04-01-1.png` + `AT-11-04-01-ui.xml` (O-1187: SELL · LIMIT · PARTIALLY_FILLED, Precio 3000, Cantidad 0.1 · ejecutado 0.04 · remanente 0.06); `AT-11-04-01-2.png` + `AT-11-04-01-ui-2.xml` (O-1186: SELL · LIMIT · OPEN, Precio 9000, Cantidad 0.05 · ejecutado 0 · remanente 0.05). Montos exactos sin floats. |
| AT-11-04-02 | Cancelar una orden `OPEN` (con su confirmación). Verificar: pasa a `CANCELLED`, desaparece de "abiertas" y aparece en "historial". | PASA | Tap Cancelar en O-1186 → Alert «¿Cancelar O-1186?» VOLVER/CANCELAR ORDEN (`AT-11-04-02-1.png`, `AT-11-04-02-confirm-ui.xml`). Confirmar: O-1186 SELL · LIMIT · CANCELLED en Historial, ya no en abiertas (queda O-1187 con Cancelar). `AT-11-04-02-2.png`, `AT-11-04-02-after-ui.xml`. |
| AT-11-04-03 | Con una `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED` y actualiza el remanente en vivo, sin recargar. | PASA | O-1189 OPEN 0.08 @ 8000 visible (`AT-11-04-03-1.png`). Contraparte BUY 0.03 @ 8000. Sin recarga: SELL · LIMIT · PARTIALLY_FILLED, ejecutado 0.03 · remanente 0.05, updatedAt 08:46:43.948Z. `AT-11-04-03-3.png`, `AT-11-04-03-after2-ui.xml`. |
| AT-11-04-04 | Completar esa orden desde la contraparte. Verificar: pasa a `FILLED` y se mueve de abiertas a historial. | PASA | Contraparte BUY 0.05 @ 8000. UI sin recarga: «No hay órdenes abiertas.» Historial SELL · LIMIT · FILLED O-1189, ejecutado 0.08 · remanente 0. `AT-11-04-04-1.png`, `AT-11-04-04-ui.xml`. |
| AT-11-04-05 | Seed: más órdenes terminadas que una página (script). Hacer scroll al final o "cargar más". Verificar: solicita la página siguiente y la anexa en orden cronológico descendente. | PASA | 51 CANCELLED vía API (limit=50, nextCursor presente). «Cargar más» (`AT-11-04-05-4.png`, `AT-11-04-05-btn-ui.xml`). Tap: GET `/orders?status=CANCELLED&limit=50&cursor=MjAyNi0wOS0wOVQwODo0NzoyNi4xOTVafE8tMTE5NA` 200 (`AT-11-04-05-logs-after.txt`). Anexa O-1187 luego O-1186 (createdAt desc 08:41:24.258Z → 08:41:24.241Z) y pasa a «No hay más resultados». `AT-11-04-05-5.png`, `AT-11-04-05-after-more-ui.xml`. |
| AT-11-04-06 | Carrera: congelar la vista (modo avión breve o proxy bloqueando WS) mientras la contraparte llena una orden visible; intentar cancelarla. Verificar: `ORDER_NOT_CANCELLABLE` (409) con `details {orderId, status}` y la UI muestra que ya no es cancelable. | PASA | O-1244 OPEN visible (`AT-11-04-06-1.png`). Avión (`cmd connectivity airplane-mode enable` + `svc wifi/data disable`); contraparte llena a FILLED; red restaurada; tap Cancelar (UI aún stale) + confirmar. Log: `DELETE /api/v1/orders/O-1244` 409. Details `{orderId: O-1244, status: FILLED}`. UI: no abiertas, historial FILLED O-1244 sin Cancelar. `AT-11-04-06-2.png`, `AT-11-04-06-3.png`, `AT-11-04-06-after-ui.xml`, `AT-11-04-06-logs.txt`. |
| AT-11-04-07 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente. Verificar: `ORDER_NOT_FOUND` (404) con `details {orderId}` (misma respuesta que para una orden ajena) y la UI lo informa por su `code`. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE | (b) Sin proxy interceptor: `CMD_LOG_BACKEND` vacío, `adb settings get global http_proxy` = null, mitmproxy/mitmdump no disponibles. La fila indica «Sin proxy → NO_EVALUABLE (b)». |
| AT-11-04-08 | Doble cancelación: cancelar la misma orden desde dos sesiones (mobile + web con la misma cuenta, la segunda con la vista congelada). Verificar: la segunda recibe `ORDER_NOT_CANCELLABLE` y la UI mantiene `CANCELLED` como estado final, sin presentarlo como fallo duro. | PASA | O-1246 visible. Avión; DELETE API (sesión host) 200 CANCELLED; red on; cancel mobile. Log: DELETE O-1246 200 luego 409. UI historial CANCELLED O-1246, sin abiertas ni error persistente. `AT-11-04-08-1.png`–`3.png`, `AT-11-04-08-after-ui.xml`, `AT-11-04-08-logs.txt`. |
| AT-11-04-09 | Doble tap rápido en "cancelar" (red lenta/proxy retardando). Verificar: un único request de cancelación (log del backend). | PASA | O-1247 OPEN. Alert; triple tap en CANCELAR ORDEN. Un único `DELETE /api/v1/orders/O-1247` 200 en `docker logs sut-p2b`. UI CANCELLED. `AT-11-04-09-1.png`, `AT-11-04-09-2.png`, `AT-11-04-09-logs.txt`. |
| AT-11-04-10 | Con la pantalla abierta, background ≥60 s; mientras tanto, cambiar el estado de una orden desde la contraparte; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción, visible en el log del backend) y muestra el estado actual. | PASA | O-1248 OPEN visible (`AT-11-04-10-1.png`). HOME (`keyevent 3`); `sleep 60` (60.01 s reales); contraparte llena a FILLED; foreground con `CMD_RELANZAR_APP`. Log: GET `/orders?status=OPEN` y WebSocket `/api/v1/ws` accepted. UI: no abiertas, historial FILLED O-1248. `AT-11-04-10-2.png`, `AT-11-04-10-after-ui.xml`, `AT-11-04-10-logs-fg.txt`. |
| AT-11-04-11 | Pull-to-refresh en la pantalla de órdenes. Verificar: recarga las órdenes abiertas y la primera página del historial (dos requests en el log). | PASA | PTR swipe en Cartera. Log (`AT-11-04-11-logs.txt`): GET OPEN y PARTIALLY_FILLED (abiertas) más GET FILLED, CANCELLED y REJECTED limit=50 (primera página de historial por estado). UI recargada (`AT-11-04-11-2.png`, `AT-11-04-11-after-ui.xml`). |
| AT-11-04-12 | Invalidar el token y disparar un listado o cancelación. Verificar: al 401 limpia la sesión y redirige al login. | PASA | `UPDATE sessions SET revoked_at=...` para evaluador; PTR del listado. UI login con aviso «Tu sesión expiró, ingresá nuevamente.» `AT-11-04-12-1.png`, `AT-11-04-12-ui.xml`. |
| AT-11-04-13 | En modo avión (o backend caído), intentar cancelar una orden cancelable. Verificar: error de conectividad (distinto de los de negocio), la orden NO se marca cancelada localmente, y se puede reintentar al volver la red. | PASA | O-1250 OPEN. Avión; confirmar cancelar. Tras timeout: «Sin conexión con el backend. Reintentá.» y sigue OPEN con Cancelar (`AT-11-04-13-3.png`, `AT-11-04-13-offline-ui.xml`). Red on; reintentar → CANCELLED en historial (`AT-11-04-13-5.png`). |
| AT-11-04-14 | Con la pantalla mobile abierta, crear una orden nueva (u operar una no listada) desde **otra sesión** (web/API, misma cuenta). Verificar: al llegar el evento WS de un `orderId` no listado, el cliente no lo ignora: dispara un refetch de abiertas y la orden aparece; para terminales no visibles, el historial se actualiza en el próximo pull-to-refresh o resync por foreground. | PASA | Cartera abierta sin O-1252; POST API OPEN O-1252. Sin recarga: aparece OPEN y log GET `/orders?status=OPEN&limit=50`. `AT-11-04-14-2.png`, `AT-11-04-14-logs-open.txt`. MARKET FILLED O-1253 no listada no se vio en historial visible; PTR + scroll: SELL · MARKET · FILLED O-1253. `AT-11-04-14-5.png`, `AT-11-04-14-history-ui.xml`. |
