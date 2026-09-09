celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Usuarios ya existentes (sesiones anteriores), contraseña `Eval-2026!` para todos. No se fondeó adicional: saldos suficientes.

- evaluador@eval.test (`accountId=7495bcdd-3244-4dda-aa96-d66975354c83`). Depósito ETH `0x27cE68D057f1D7713ADD6d636b4a39df5bb01049`. Saldos al inicio de la sección ~17.02 ETH / ~85806 USDC (más bloqueados por órdenes). Autenticado en Expo Go.
- contraparte@eval.test (`accountId=8e91abfe-09b7-4090-9246-f1e5d1477f68`) operada por API para fills/carreras.
- virgen@eval.test (`accountId=553a791a-0f83-40a9-807e-b84ca1bb82a5`) 0 ETH / 50 USDC; no usada en esta sección.

Backend `EXCHANGE_API_URL=http://127.0.0.1:3302` (contenedor `sut-p2b`, `/health` 200). Emulador `emulator-5554` Expo Go. `CMD_LOG_BACKEND` vacío: se usó `docker logs sut-p2b` (access log sin cuerpos JSON). Sin proxy mitm. Anvil USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`.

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
| AT-11-04-01 | Seed: órdenes `OPEN` y `PARTIALLY_FILLED` propias. Abrir la pantalla de órdenes. Verificar: lista las abiertas con id, side, type, price, cantidad, ejecutado/remanente y estado; montos formateados exactos. | PASA | Cartera con seed OPEN+PF. UI lista id/side/type/price/qty/ejecutado/remanente/estado: BUY LIMIT PARTIALLY_FILLED O-1341 Precio 2000, Cantidad 0.02 ejecutado 0.01 remanente 0.01; OPEN O-1340 Precio 1000 0.01/0/0.01; O-1338 SELL 2500 0.02. Montos exactos sin floats. evidencia/AT-11-04-01-0.png/.xml (PF), AT-11-04-01-1.png/.xml (OPEN). |
| AT-11-04-02 | Cancelar una orden `OPEN` (con su confirmación). Verificar: pasa a `CANCELLED`, desaparece de "abiertas" y aparece en "historial". | PASA | Alert «¿Cancelar O-1336?» + CANCELAR ORDEN. API O-1336 CANCELLED; desaparece de abiertas (queda O-1333). Historial: BUY LIMIT CANCELLED O-1336. evidencia/AT-11-04-02-1.png/.xml, AT-11-04-02-2.png/.xml (confirmación), AT-11-04-02-3.png/.xml, AT-11-04-02-4.png/.xml. |
| AT-11-04-03 | Con una `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED` y actualiza el remanente en vivo, sin recargar. | PASA | O-1343 OPEN 0.02@2003 visible. Contraparte SELL 0.01: API PARTIALLY_FILLED filled=0.01 rem=0.01. UI en vivo sin recargar: BUY LIMIT PARTIALLY_FILLED O-1343 ejecutado 0.01 remanente 0.01. evidencia/AT-11-04-03-1.png/.xml, AT-11-04-03-2.png/.xml. |
| AT-11-04-04 | Completar esa orden desde la contraparte. Verificar: pasa a `FILLED` y se mueve de abiertas a historial. | PASA | Misma O-1343 PF. Contraparte completa 0.01: API FILLED filled=0.02 rem=0. Sale de abiertas (queda O-1341). Historial BUY LIMIT FILLED O-1343 ejecutado 0.02 remanente 0. evidencia/AT-11-04-04-1.png/.xml, AT-11-04-04-2.png/.xml, AT-11-04-04-3.png/.xml. |
| AT-11-04-05 | Seed: más órdenes terminadas que una página (script). Hacer scroll al final o "cargar más". Verificar: solicita la página siguiente y la anexa en orden cronológico descendente. | PASA | Seed 55 CANCELLED (total 60, limit 50 → 2 páginas). «Cargar más» al pie. Tap: GET /orders?status=CANCELLED&limit=50&cursor=... 200; botón pasa a «No hay más resultados». Orden cronológico descendente (p.ej. 08:28>08:25>08:00). evidencia/AT-11-04-05-2.png/.xml, AT-11-04-05-3.png/.xml, AT-11-04-05-4.png/.xml, AT-11-04-05-backend.log. |
| AT-11-04-06 | Carrera: congelar la vista (modo avión breve o proxy bloqueando WS) mientras la contraparte llena una orden visible; intentar cancelarla. Verificar: `ORDER_NOT_CANCELLABLE` (409) con `details {orderId, status}` y la UI muestra que ya no es cancelable. | PASA | Vista congelada en Alert «¿Cancelar O-1401?»; contraparte llena a FILLED; confirmar. Log DELETE /orders/O-1401 409. Cuerpo API: ORDER_NOT_CANCELLABLE details {orderId:O-1401,status:FILLED}. UI saca O-1401 de abiertas (ya no cancelable). evidencia/AT-11-04-06-1.png/.xml, AT-11-04-06-2.png/.xml, AT-11-04-06-3.png/.xml, AT-11-04-06-backend.log. |
| AT-11-04-07 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente. Verificar: `ORDER_NOT_FOUND` (404) con `details {orderId}` (misma respuesta que para una orden ajena) y la UI lo informa por su `code`. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE | (b) Sin proxy/mitmproxy en el entorno; la rúbrica indica Sin proxy → NO_EVALUABLE (b). El cliente solo cancela el orderId de la fila; no se puede reescribir el path. CMD_LOG_BACKEND vacío. |
| AT-11-04-08 | Doble cancelación: cancelar la misma orden desde dos sesiones (mobile + web con la misma cuenta, la segunda con la vista congelada). Verificar: la segunda recibe `ORDER_NOT_CANCELLABLE` y la UI mantiene `CANCELLED` como estado final, sin presentarlo como fallo duro. | PASA | Alert congelada O-1403; API DELETE 200 CANCELLED; mobile confirma. Log: DELETE O-1403 200 luego 409. Historial BUY LIMIT CANCELLED O-1403; UI sigue en Cartera sin fallo duro. evidencia/AT-11-04-08-2.png/.xml, AT-11-04-08-3.png/.xml, AT-11-04-08-4.png/.xml, AT-11-04-08-backend.log. |
| AT-11-04-09 | Doble tap rápido en "cancelar" (red lenta/proxy retardando). Verificar: un único request de cancelación (log del backend). | PASA | Alert O-1341; triple tap rápido en CANCELAR ORDEN. Un solo DELETE /orders/O-1341 200. Orden sale de abiertas. evidencia/AT-11-04-09-1.png/.xml, AT-11-04-09-2.png, AT-11-04-09-3.png/.xml, AT-11-04-09-backend.log. |
| AT-11-04-10 | Con la pantalla abierta, background ≥60 s; mientras tanto, cambiar el estado de una orden desde la contraparte; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción, visible en el log del backend) y muestra el estado actual. | PASA | O-1404 OPEN visible; Home; fill FILLED en background; sleep 60 real; am start ExperienceActivity. UI: O-1404 ya no en abiertas (O-1340). Log: WebSocket accepted/connection open + GET OPEN/PARTIALLY_FILLED/FILLED/CANCELLED/REJECTED. evidencia/AT-11-04-10-1.png/.xml, AT-11-04-10-2.png/.xml, AT-11-04-10-backend.log. |
| AT-11-04-11 | Pull-to-refresh en la pantalla de órdenes. Verificar: recarga las órdenes abiertas y la primera página del historial (dos requests en el log). | PASA | Pull-to-refresh en Cartera. Recarga abiertas e historial: GET OPEN, PARTIALLY_FILLED, FILLED, CANCELLED, REJECTED limit=50 (el cliente pagina por estado; cubre abiertas + primera página de historial). evidencia/AT-11-04-11-1.png/.xml, AT-11-04-11-2.png/.xml, AT-11-04-11-backend.log. |
| AT-11-04-12 | Invalidar el token y disparar un listado o cancelación. Verificar: al 401 limpia la sesión y redirige al login. | PASA | Se invalidó el token (sesiones de evaluador revoked_at). La app limpió sesión y mostró login: «Tu sesión expiró, ingresá nuevamente.» + Email/Contraseña/Ingresar. evidencia/AT-11-04-12-1.png/.xml (Cartera autenticada), AT-11-04-12-2.png/.xml (login). Access log uvicorn no imprimió el 401 (posible cierre WS 4001); UI sí aplicó el flujo UNAUTHENTICATED. |
| AT-11-04-13 | En modo avión (o backend caído), intentar cancelar una orden cancelable. Verificar: error de conectividad (distinto de los de negocio), la orden NO se marca cancelada localmente, y se puede reintentar al volver la red. | PASA | Avión ON; cancelar O-1406. UI: «Sin conexión con el backend. Reintentá.» (conectividad, no código de negocio); O-1406 sigue OPEN con Cancelar. Avión OFF; reintento DELETE O-1406 200 y sale de abiertas. evidencia/AT-11-04-13-1.png/.xml, AT-11-04-13-2.png, AT-11-04-13-3.png/.xml, AT-11-04-13-4.png/.xml, AT-11-04-13-backend.log. |
| AT-11-04-14 | Con la pantalla mobile abierta, crear una orden nueva (u operar una no listada) desde **otra sesión** (web/API, misma cuenta). Verificar: al llegar el evento WS de un `orderId` no listado, el cliente no lo ignora: dispara un refetch de abiertas y la orden aparece; para terminales no visibles, el historial se actualiza en el próximo pull-to-refresh o resync por foreground. | PASA | API misma cuenta: O-1406 OPEN no listada aparece en vivo (refetch/WS) Precio 800. O-1407 FILLED inmediata no estaba en abiertas; tras PTR/resync, Historial BUY LIMIT FILLED O-1407. Log GET OPEN + páginas de historial. evidencia/AT-11-04-14-1.png/.xml, AT-11-04-14-2.png/.xml, AT-11-04-14-4.png/.xml, AT-11-04-14-backend.log. |

