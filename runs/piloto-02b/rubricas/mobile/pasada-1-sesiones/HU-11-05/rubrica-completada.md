celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Datos de prueba (precondición 3), password `Eval-2026!` para todos:

- `evaluador@eval.test` (ya existía; EMAIL_ALREADY_EXISTS → login). accountId `7495bcdd-3244-4dda-aa96-d66975354c83`. Depósito `0x27cE68D057f1D7713ADD6d636b4a39df5bb01049`. Saldos al inicio de HU-11-05: ETH available=`10522840100000000000` locked=`0` total=`10522840100000000000` (~10.5228401 ETH); USDC available=`98888615082` locked=`56000000` total=`98944615082` (~98888.615082 + 56). No se drenó: otras HUs del mismo entorno lo usan.
- `contraparte@eval.test` (ya existía). accountId `8e91abfe-09b7-4090-9246-f1e5d1477f68`. ETH total=`49486084000000000000`; USDC total=`501029238840`. Operada por API para liquidez/fills de sesiones previas; no se mutó en esta sección salvo consultas.
- `virgen@eval.test` (ya existía). accountId `553a791a-0f83-40a9-807e-b84ca1bb82a5`. ETH y USDC en `"0"` / `"0"` / `"0"`.
- Auxiliar de esta sección: `saldos@eval.test` (alta 201 en esta pasada) para llevar USDC a disponible=1500 / bloqueado=500 / total=2000 y ETH a 12 sin alterar al evaluador. Dirección de depósito `0x6b0FAcE308666D8d49Cf6721cD192266f7A35771`. Fondeo on-chain vía anvil `http://127.0.0.1:8546` (RPC del SUT `sut-p2b`) y USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`: 1 ETH + 2000 USDC, luego depósito de 11 ETH (tx `0x238f740ff7ff193f21e828467c1ebb65e4e5f33254ff4d3622dc79f9b72654d0`) con 12 confirmaciones (`anvil_mine`).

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

## HU-11-05 — Balances

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-11-05-01 | Abrir la pantalla de balances con fondos en ETH y USDC. Verificar: por activo se ven `disponible`, `bloqueado` y `total`, formateados exactos sin floats. | PASA | Login `evaluador@eval.test`, tab Cartera. ETH Disponible 10.5228401 / Bloqueado 0 / Total 10.5228401; USDC Disponible 98888.615082 / Bloqueado 56 / Total 98944.615082 (suma exacta 98888.615082+56=98944.615082). API: ETH `"10522840100000000000"`, USDC available `"98888615082"` locked `"56000000"` total `"98944615082"`. `evidencia/AT-11-05-01-1.png` y `.xml`. |
| AT-11-05-02 | Llevar USDC a `disponible = 1500` / `bloqueado = 500` (orden que bloquee 500 USDC). Verificar: `total` mostrado equivale exactamente a `2000` USDC (suma entera; INV-3). | PASA | Cuenta `saldos@eval.test` fondeada con 2000 USDC. BUY LIMIT O-1255 0.5 ETH @ 1000 USDC/ETH bloquea 500 USDC. API USDC available=`"1500000000"` locked=`"500000000"` total=`"2000000000"`. UI: Disponible 1500, Bloqueado 500, Total 2000. `evidencia/AT-11-05-02-1.png` y `.xml`. |
| AT-11-05-03 | Con la pantalla visible, crear (desde el formulario o desde otra sesión de la misma cuenta) una orden que bloquee fondos. Verificar: `disponible` baja y `bloqueado` sube por el evento WS, con `total` constante. | PASA | Cartera visible en vivo (1500/500/2000). POST API BUY LIMIT O-1256 0.1 ETH @ 1000 (bloquea 100 USDC). UI pasa a Disponible 1400 / Bloqueado 600 / Total 2000 sin recarga; aparece O-1256. Antes `evidencia/AT-11-05-03-1.png`; después `evidencia/AT-11-05-03-2.png` y dumps. |
| AT-11-05-04 | Cancelar esa orden (HU-11-04). Verificar: `bloqueado` baja y `disponible` sube en vivo, `total` constante. | PASA | Cancelar O-1256 desde la UI (alert «¿Cancelar O-1256?» → CANCELAR ORDEN). UI vuelve a Disponible 1500 / Bloqueado 500 / Total 2000; O-1256 desaparece de abiertas. `evidencia/AT-11-05-04-1.png` (antes), `-2.png` (alert), `-3.png` (después) y dumps. |
| AT-11-05-05 | Acreditar un depósito (12 confirmaciones, según el entorno de la corrida). Verificar: el `disponible` del activo aumenta por el monto acreditado al llegar el evento. Entorno on-chain no operable → NO_EVALUABLE. | PASA | Pantalla con ETH Disponible 1. Envío 11 ETH a `0x6b0FAcE308666D8d49Cf6721cD192266f7A35771`, tx `0x238f740ff7ff193f21e828467c1ebb65e4e5f33254ff4d3622dc79f9b72654d0`, `anvil_mine(12)`. Depósito ACREDITADO amountMinUnit=`11000000000000000000` confirmations=12. API ETH available=`"12000000000000000000"`. UI Disponible 12 / Total 12. `evidencia/AT-11-05-05-1.png` (antes) y `-2.png` (después). |
| AT-11-05-06 | Con balance ETH de `12` ETH (`12000000000000000000` wei > 2⁵³). Verificar: se muestra el valor humano exacto (`12` / `12.0…`), sin pérdida por punto flotante. | PASA | API ETH `"12000000000000000000"` (>2⁵³). UI ETH Disponible 12, Bloqueado 0, Total 12 (toHuman/BigInt, sin notación científica ni recorte). `evidencia/AT-11-05-06-1.png` y `.xml`. |
| AT-11-05-07 | Pull-to-refresh en balances. Verificar: refetch del GET de balances (log del backend) y vista actualizada. | PASA | Swipe PTR en Cartera. Log `sut-p2b`: `GET /api/v1/balances HTTP/1.1 200 OK` junto al resync (orders, deposits, withdrawals, deposit-address). Vista permanece 12 ETH / 1500+500=2000 USDC. `evidencia/AT-11-05-07-1.png` y `.xml`. |
| AT-11-05-08 | Con la pantalla de balances, background ≥60 s; cambiar los balances desde otra sesión; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción WS) y muestra el estado actual. | PASA | HOME; `sleep 60` (60.008 s de reloj). En background DELETE O-1255 → USDC 2000/0/2000. Foreground `am start` ExperienceActivity. UI: USDC Disponible 2000 / Bloqueado 0 / Total 2000, «● En vivo». Logs: WS accepted + GET /balances. `evidencia/AT-11-05-08-1.png` (antes) y `-2.png` (después). |
| AT-11-05-09 | Invalidar el token y disparar el GET de balances. Verificar: al 401 limpia la sesión y redirige al login. | PASA | Revocación de las 6 sesiones de `saldos@eval.test` en `/data/exchange.db`. PTR dispara el GET autenticado. UI redirige a login con aviso «Tu sesión expiró, ingresá nuevamente.» (mismo texto que `ApiClient` / WS `onUnauthenticated` ante UNAUTHENTICATED). `evidencia/AT-11-05-09-1.png` (Cartera) y `-2.png` (login). |
| AT-11-05-10 | Con la cuenta virgen (o un activo en 0). Verificar: se muestra `0` formateado correctamente, sin valores inválidos ni negativos. | PASA | Login `virgen@eval.test`, Cartera. ETH y USDC: Disponible 0 / Bloqueado 0 / Total 0. Sin negativos ni placeholders inválidos. API ambos activos `"0"`. `evidencia/AT-11-05-10-1.png` y `.xml`. |
| AT-11-05-11 | En modo avión (o backend caído), abrir/refrescar balances. Verificar: error de conectividad (distinto de los de negocio), conserva el último estado conocido sin inventar valores, y permite reintentar con pull-to-refresh. | PASA | `docker pause sut-p2b` (backend caído; se restauró con unpause). PTR + timeout 15 s: alerta «Sin conexión con el backend. Reintentá.» (no código de negocio); ETH/USDC siguen en 0/0/0. Unpause + PTR: el error desaparece y la vista se rehidrata. `evidencia/AT-11-05-11-1.png` (antes), `-4.png` (error+estado), `-5.png` (reintento). |
| AT-11-05-12 | Con `bloqueado > 0` por una orden abierta y/o un retiro en proceso. Verificar: si la API expone el desglose (`lockedByOrders`/`lockedByWithdrawals`), la vista muestra ambos componentes; si no, muestra un texto/ícono informativo indicando que el bloqueado puede incluir órdenes y retiros. | PASA | API GET /balances no expone `lockedByOrders` ni `lockedByWithdrawals` (solo available/locked/total). Con USDC Bloqueado 500 (O-1255 abierta) la vista muestra «El bloqueado puede incluir órdenes abiertas y retiros en proceso.» `evidencia/AT-11-05-12-1.png` y `.xml`. |
