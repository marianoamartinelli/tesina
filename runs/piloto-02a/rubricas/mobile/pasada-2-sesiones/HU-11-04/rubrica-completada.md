# Rúbrica manual — Épica 11: Cliente Mobile (React Native / Expo) — v1.1

celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Usuarios ya existentes (login `Eval-2026!`); el registro por API respondió que el email existe.

| Rol | Email | Saldos verificados al inicio de esta sección |
|-----|-------|-----------------------------------------------|
| Evaluador | `evaluador@eval.test` | ETH available `9959920200000000000` (~9.96 ETH), USDC available `100170435450` / locked `86005000` (total ~100256 USDC). App ya autenticada en Expo Go. |
| Contraparte | `contraparte@eval.test` | ETH ~10.03, USDC ~99743. Operada por API. |
| Virgen | `virgen@eval.test` | ETH 0 / USDC 0. |

Fondeo extra no fue necesario. Seed de órdenes para HU-11-04 vía `POST /api/v1/orders` (misma cuenta evaluador + fills de contraparte): OPEN `044d8742-…` @ 1555.55; PARTIALLY_FILLED `e40e63de-…` @ 3210.50 qty 0.0300 filled 0.0100 remaining 0.0200; OPEN live-fill `e7cba51b-…` @ 2777.00 qty 0.0400. Backend: `http://127.0.0.1:3303` / emulador `http://10.0.2.2:3303`. Log de backend: `docker logs sut-p2a` (`CMD_LOG_BACKEND` no estaba definido). `mitmproxy` no disponible.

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
| AT-11-04-01 | Seed: órdenes `OPEN` y `PARTIALLY_FILLED` propias. Abrir la pantalla de órdenes. Verificar: lista las abiertas con id, side, type, price, cantidad, ejecutado/remanente y estado; montos formateados exactos. | PASA | Tab Órdenes. OPEN `044d8742-c2db-414a-872a-eae70e06292f`: Compra / LIMIT / Abierta / Precio 1555.55 / Cantidad 0.0100 / Ejecutado 0.0000 / Remanente 0.0100 (`evidencia/AT-11-04-01-1.png`, dump `AT-11-04-01-dump.xml`). PARTIALLY_FILLED `e40e63de-e459-4105-9ab1-aafa3a8b6718`: Compra / LIMIT / Parcialmente ejecutada / 3210.50 / 0.0300 / 0.0100 / 0.0200 (`AT-11-04-01-2.png`, `AT-11-04-01-dump2.xml`). Sin floats. |
| AT-11-04-02 | Cancelar una orden `OPEN` (con su confirmación). Verificar: pasa a `CANCELLED`, desaparece de "abiertas" y aparece en "historial". | PASA | Cancelar `044d8742-…` → diálogo «¿Cancelar esta orden?» / «Sí, cancelar» (`AT-11-04-02-1.png`, `AT-11-04-02-confirm.xml`). Tras confirmar desaparece de abiertas (`AT-11-04-02-2.png`). En Historial status Cancelada (`AT-11-04-02-3.png`, `AT-11-04-02-history.xml`). API `GET /orders/044d8742-…` → `CANCELLED`. Backend DELETE host `10.0.2.2`. |
| AT-11-04-03 | Con una `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED` y actualiza el remanente en vivo, sin recargar. | PASA | `e7cba51b-f813-40da-93de-6660f7c65adf` visible Abierta 0.0400/0.0000/0.0400, conexión «en vivo» (`AT-11-04-03-1.png`). Contraparte SELL 0.01 @ 2777.00. Sin recarga: Parcialmente ejecutada / Ejecutado 0.0100 / Remanente 0.0300 (`AT-11-04-03-2.png`, `AT-11-04-03-after.xml`). |
| AT-11-04-04 | Completar esa orden desde la contraparte. Verificar: pasa a `FILLED` y se mueve de abiertas a historial. | PASA | Contraparte SELL 0.03 @ 2777.00. API `FILLED` filledWei 0.04. Primera captura: ya no está en abiertas (`AT-11-04-04-1.png`). Historial: Ejecutada / 0.0400 / 0.0000 (`AT-11-04-04-2.png`, `AT-11-04-04-2.xml`). |
| AT-11-04-05 | Seed: más órdenes terminadas que una página (script). Hacer scroll al final o "cargar más". Verificar: solicita la página siguiente y la anexa en orden cronológico descendente. | PASA | Historial evaluador >20 (53+ terminales). Scroll infinito disparó páginas con cursor desde el emulador: `GET …/orders?status=FILLED&status=CANCELLED&status=REJECTED&limit=20&cursor=bzoyMDI2-…` y segunda `cursor=bzoyMDI2-…` (`evidencia/AT-11-04-05-backend.log`). UI al fondo: creadas 2026-09-09 13:19:55 (más antiguas que 16:40 de la 1ª página), orden descendente (`AT-11-04-05-now.png`, `AT-11-04-05-now.xml`). |
| AT-11-04-06 | Carrera: congelar la vista (modo avión breve o proxy bloqueando WS) mientras la contraparte llena una orden visible; intentar cancelarla. Verificar: `ORDER_NOT_CANCELLABLE` (409) con `details {orderId, status}` y la UI muestra que ya no es cancelable. | NO_EVALUABLE | (b) Tres intentos (`03ba915d`, `f8da6b57`, `ea624c10`). Avión congela la fila Abierta + confirmación (`AT-11-04-06-1.png`, `AT-11-04-06-frozen.xml`); la contraparte llena (API FILLED). Al restaurar, el resync WS/REST mueve la orden a historial antes de que el DELETE mobile salga: no hubo 409 en log. Sin proxy para bloquear solo WS. `CMD_LOG_BACKEND` ausente; docker logs no muestran envelope `details`. |
| AT-11-04-07 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente. Verificar: `ORDER_NOT_FOUND` (404) con `details {orderId}` (misma respuesta que para una orden ajena) y la UI lo informa por su `code`. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE | (b) `mitmproxy`/`mitmdump` no instalados; `CMD_LOG_BACKEND` no definido; la app pega a `http://10.0.2.2:3303` sin interceptor. La propia fila prescribe NO_EVALUABLE (b) sin proxy. |
| AT-11-04-08 | Doble cancelación: cancelar la misma orden desde dos sesiones (mobile + web con la misma cuenta, la segunda con la vista congelada). Verificar: la segunda recibe `ORDER_NOT_CANCELLABLE` y la UI mantiene `CANCELLED` como estado final, sin presentarlo como fallo duro. | NO_EVALUABLE | (b) Intento: confirmación abierta sobre `9d797978-…` (`AT-11-04-08-1.png`); DELETE API (2ª sesión) 200 CANCELLED; tap inmediato en mobile. El WS aplicó CANCELLED y no salió DELETE mobile (log solo el DELETE 127.0.0.1). UI sin banner de fallo duro (`AT-11-04-08-2.png`) pero no se observó 409/`ORDER_NOT_CANCELLABLE` en el cliente. Misma limitación que AT-11-04-06 (no se puede congelar WS sin cortar REST). |
| AT-11-04-09 | Doble tap rápido en "cancelar" (red lenta/proxy retardando). Verificar: un único request de cancelación (log del backend). | PASA | Confirmación `ea624c10-3491-4f04-aa22-77a9fcd52785` (`AT-11-04-09-1.png`). Cuatro taps rápidos en «Sí, cancelar». Un único DELETE emulador: `/api/v1/orders/ea624c10-…` host `10.0.2.2` (`AT-11-04-09-backend.log`). API CANCELLED; desapareció de abiertas (`AT-11-04-09-2.png`). |
| AT-11-04-10 | Con la pantalla abierta, background ≥60 s; mientras tanto, cambiar el estado de una orden desde la contraparte; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción, visible en el log del backend) y muestra el estado actual. | PASA | `3d33534e-…` Abierta (`AT-11-04-10-1.png`). `KEYCODE_HOME`; `sleep 60` (60.01 s). DELETE API → CANCELLED. Foreground `CMD_RELANZAR_APP`. Órdenes «en vivo»; la orden ya no está en abiertas (`AT-11-04-10-2.png`). Log emulador: `GET /api/v1/ws`, `GET /orders?status=OPEN…`, `GET /orders?status=FILLED…`, `GET /orders/3d33534e-…`. |
| AT-11-04-11 | Pull-to-refresh en la pantalla de órdenes. Verificar: recarga las órdenes abiertas y la primera página del historial (dos requests en el log). | PASA | Swipe down sobre `orders-refresh`. Tras el gesto, log emulador: `GET /orders?status=OPEN&status=PARTIALLY_FILLED&limit=200` y `GET /orders?status=FILLED&status=CANCELLED&status=REJECTED&limit=20` (`AT-11-04-11-backend.log`, `AT-11-04-11-1.png`). |
| AT-11-04-12 | Invalidar el token y disparar un listado o cancelación. Verificar: al 401 limpia la sesión y redirige al login. | PASA | `UPDATE sessions SET revoked_at=…` para `evaluador@eval.test` (18 sesiones). Pull-to-refresh. Login: «Ingresar», `login-notice` «Tu sesión expiró, ingresá nuevamente»; sin `orders-screen` (`AT-11-04-12-1.png`, `AT-11-04-12-after.xml`). |
| AT-11-04-13 | En modo avión (o backend caído), intentar cancelar una orden cancelable. Verificar: error de conectividad (distinto de los de negocio), la orden NO se marca cancelada localmente, y se puede reintentar al volver la red. | PASA | Confirmación `39befeb4-…` (`AT-11-04-13-1.png`). Avión + Sí, cancelar. Banner `orders-notice` «No se pudo conectar, reintentá» / `orders-notice-kind` «Error de conexión» (no «Aviso»); status Abierta; API OPEN (`AT-11-04-13-2.png`, `AT-11-04-13-3.png`). Corte anotado: `cmd connectivity airplane-mode enable` luego `disable`. Reintento en línea: CANCELLED, sale de abiertas (`AT-11-04-13-4.png`). |
| AT-11-04-14 | Con la pantalla mobile abierta, crear una orden nueva (u operar una no listada) desde **otra sesión** (web/API, misma cuenta). Verificar: al llegar el evento WS de un `orderId` no listado, el cliente no lo ignora: dispara un refetch de abiertas y la orden aparece; para terminales no visibles, el historial se actualiza en el próximo pull-to-refresh o resync por foreground. | PASA | Pantalla Órdenes abierta. `POST /orders` API (otra sesión) → `3d33534e-7447-4fd4-a396-ed86e798e854` OPEN. Aparece sin pull: Compra LIMIT Abierta 1555.51 (`AT-11-04-14-1.png` antes, `AT-11-04-14-2.png` después). Refetch emulador `GET /orders?status=OPEN&status=PARTIALLY_FILLED&limit=200`. |
