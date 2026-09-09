celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Cuentas ya existentes (registro → `EMAIL_ALREADY_EXISTS`); login con `Eval-2026!`. Saldos verificados; no hizo falta fondeo adicional.

- evaluador@eval.test (`8dd0f4a0-b1f4-424b-abcd-8f18ab85e454`): ETH available `10009960200000000000` / locked `5000000000000000`; USDC available `99925944950` / locked `43972500` (≈10 ETH / ≈99970 USDC). Depósito `0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3`.
- contraparte@eval.test (`a65f9784-b609-49f9-af7c-cbb9b1394f64`): ETH `9984895000000000000` / USDC `100030221985` (≈10 ETH / ≈100030 USDC). Operada por API.
- virgen@eval.test (`53c5b9c8-51d4-41b2-8b7e-97720d0c6c42`): ETH y USDC en `0`.

Seed HU-11-04 vía API: SELL LIMIT 0.02 ETH @ 4000 USDC parcialmente cruzada (0.005) → `PARTIALLY_FILLED`; BUY LIMIT 0.02 @ 500 OPEN; 12 SELL @ 9000 creadas y canceladas para historial con más de una página (`limit=20`, `nextCursor` no nulo).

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
| AT-11-04-01 | Seed: órdenes `OPEN` y `PARTIALLY_FILLED` propias. Abrir la pantalla de órdenes. Verificar: lista las abiertas con id, side, type, price, cantidad, ejecutado/remanente y estado; montos formateados exactos. | PASA | Tab Órdenes. OPEN `61ea320e-…`: Compra LIMIT, precio 500.00, cant. 0.0200, ejec. 0.0000, rem. 0.0200, Abierta. PARTIALLY_FILLED `89659e2b-…`: Venta LIMIT, 4000.00 / 0.0200 / ejec. 0.0050 / rem. 0.0150, Parcialmente ejecutada. Sin notación científica ni decimales espurios. evidencia/AT-11-04-01-1.png y dump. |
| AT-11-04-02 | Cancelar una orden `OPEN` (con su confirmación). Verificar: pasa a `CANCELLED`, desaparece de "abiertas" y aparece en "historial". | PASA | Confirmación «¿Cancelar esta orden?» / «Sí, cancelar» (AT-11-04-02-1). Tras confirmar, `61ea320e-…` ya no está en Abiertas (AT-11-04-02-2). En Historial status Cancelada (AT-11-04-02-5). API `DELETE` → status CANCELLED. |
| AT-11-04-03 | Con una `OPEN` visible, generar un fill parcial desde la contraparte. Verificar: la fila pasa a `PARTIALLY_FILLED` y actualiza el remanente en vivo, sin recargar. | PASA | SELL `5910d8c2-…` visible Abierta, rem. 0.0200 (AT-11-04-03-1). Contraparte BUY 0.005 @ 4500. Sin recarga: Parcialmente ejecutada, ejec. 0.0050, rem. 0.0150 (AT-11-04-03-2). API PARTIALLY_FILLED. |
| AT-11-04-04 | Completar esa orden desde la contraparte. Verificar: pasa a `FILLED` y se mueve de abiertas a historial. | PASA | Misma `5910d8c2-…` aún en abiertas (AT-11-04-04-1). Contraparte completa 0.015. Desaparece de Abiertas (AT-11-04-04-2); en historial Ejecutada, ejec. 0.0200, rem. 0.0000 (AT-11-04-04-3). API FILLED filledWei=20000000000000000. |
| AT-11-04-05 | Seed: más órdenes terminadas que una página (script). Hacer scroll al final o "cargar más". Verificar: solicita la página siguiente y la anexa en orden cronológico descendente. | PASA | API página 1: 20 ítems + nextCursor; última `95ec1c1c` createdAt 13:42:12.904Z. Scroll al final dispara `GET /orders?status=FILLED&status=CANCELLED&status=REJECTED&limit=20&cursor=bzoyMDI2LTA5LTA5VDEzOjQyOjEyLjkwNFp8OTVlYzFjMWMt…` (evidencia/AT-11-04-05-log.txt). Página 2 arranca en 13:40:50 (más antigua). |
| AT-11-04-06 | Carrera: congelar la vista (modo avión breve o proxy bloqueando WS) mientras la contraparte llena una orden visible; intentar cancelarla. Verificar: `ORDER_NOT_CANCELLABLE` (409) con `details {orderId, status}` y la UI muestra que ya no es cancelable. | NO_EVALUABLE | (b) Sin proxy para bloquear sólo WS. Tres intentos: avión (vista sigue Abierta+confirm, AT-11-04-06-2, API FILLED) y tap al restaurar; fill+tap inmediato; background+tap. Al volver la red el resync/WS deja FILLED antes de emitir DELETE; no hubo 409 en el log ni aviso ORDER_NOT_CANCELLABLE. El avión también corta HTTP. |
| AT-11-04-07 | Con el proxy, reescribir el `orderId` de una cancelación por uno inexistente. Verificar: `ORDER_NOT_FOUND` (404) con `details {orderId}` (misma respuesta que para una orden ajena) y la UI lo informa por su `code`. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE | (b) No hay mitmproxy/mitmdump ni proxy interceptor en el entorno. La propia fila indica: Sin proxy → NO_EVALUABLE (b). |
| AT-11-04-08 | Doble cancelación: cancelar la misma orden desde dos sesiones (mobile + web con la misma cuenta, la segunda con la vista congelada). Verificar: la segunda recibe `ORDER_NOT_CANCELLABLE` y la UI mantiene `CANCELLED` como estado final, sin presentarlo como fallo duro. | NO_EVALUABLE | (b) Primera sesión API `DELETE` 200 CANCELLED (`d4f6cb16-…`, evidencia/AT-11-04-08-log.txt). Mobile no emitió segundo DELETE: el canal `orders` ya había pasado la fila a historial. Sin proxy para congelar sólo WS, no se provocó el 409 en la UI. AT-11-04-08-1/2. |
| AT-11-04-09 | Doble tap rápido en "cancelar" (red lenta/proxy retardando). Verificar: un único request de cancelación (log del backend). | PASA | Confirmación abierta (AT-11-04-09-1); tres taps rápidos en «Sí, cancelar». Log: un único `DELETE /api/v1/orders/0db34629-…` desde 10.0.2.2, status 200 (evidencia/AT-11-04-09-log.txt). |
| AT-11-04-10 | Con la pantalla abierta, background ≥60 s; mientras tanto, cambiar el estado de una orden desde la contraparte; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción, visible en el log del backend) y muestra el estado actual. | PASA | Home + `sleep 60` real. Contraparte llenó SELL abierta `7a458c06-…` (ya no figura en Abiertas). Al foreground: `GET /api/v1/ws` (re-suscripción), `GET /orders?status=OPEN…` y `GET /orders?status=FILLED…` más `GET /orders/7a458c06-…` (evidencia/AT-11-04-10-log.txt, AT-11-04-10-1/2). |
| AT-11-04-11 | Pull-to-refresh en la pantalla de órdenes. Verificar: recarga las órdenes abiertas y la primera página del historial (dos requests en el log). | PASA | Pull en cabecera. Log: `GET /orders?status=OPEN&status=PARTIALLY_FILLED&limit=200` y `GET /orders?status=FILLED&status=CANCELLED&status=REJECTED&limit=20` (evidencia/AT-11-04-11-log.txt). AT-11-04-11-1/2. |
| AT-11-04-12 | Invalidar el token y disparar un listado o cancelación. Verificar: al 401 limpia la sesión y redirige al login. | PASA | Sesiones del evaluador revocadas en el backend. La app deja Órdenes y muestra login con aviso «Tu sesión expiró, ingresá nuevamente» (AT-11-04-12-2.png). Campos login-email/password y botón Ingresar. |
| AT-11-04-13 | En modo avión (o backend caído), intentar cancelar una orden cancelable. Verificar: error de conectividad (distinto de los de negocio), la orden NO se marca cancelada localmente, y se puede reintentar al volver la red. | PASA | Avión + «Sí, cancelar»: aviso «No se pudo conectar, reintentá» / kind «Error de conexión»; sigue Abierta (AT-11-04-13-5). API sigue OPEN. Tras restaurar wifi, Cancelar disponible; reintento → API CANCELLED (AT-11-04-13-6). Corte anotado: airplane_mode_on=1 luego 0. |
| AT-11-04-14 | Con la pantalla mobile abierta, crear una orden nueva (u operar una no listada) desde **otra sesión** (web/API, misma cuenta). Verificar: al llegar el evento WS de un `orderId` no listado, el cliente no lo ignora: dispara un refetch de abiertas y la orden aparece; para terminales no visibles, el historial se actualiza en el próximo pull-to-refresh o resync por foreground. | PASA | Pantalla Órdenes abierta; POST API (host 127.0.0.1) crea `7a458c06-…` OPEN. Sin pull: aparece Abierta (AT-11-04-14-1). Log: `GET /orders?status=OPEN&status=PARTIALLY_FILLED&limit=200` desde 10.0.2.2 (evidencia/AT-11-04-14-log.txt). |
