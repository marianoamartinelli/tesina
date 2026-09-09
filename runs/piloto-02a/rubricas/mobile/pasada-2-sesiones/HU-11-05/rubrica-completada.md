# Rúbrica manual — Épica 11: Cliente Mobile (React Native / Expo) — v1.1

celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Password común: `Eval-2026!`. Los tres usuarios de seed ya existían (`EMAIL_ALREADY_EXISTS`); se inició sesión por API, se verificaron saldos y **no se fondeó al evaluador/contraparte/virgen**. Para AT-11-05-02/05/06 se creó un auxiliar y se fondeó por el anvil de la celda (`RPC_URL` del SUT = `http://host.docker.internal:8547` = host `127.0.0.1:8547`; `CMD_LOG_BACKEND` no estaba definido: se usó `docker logs sut-p2a`).

- `evaluador@eval.test` — ya existía. Balances al inicio de esta sección: ETH total `10049830200000000000` (10.0498302 ETH), USDC available `99921812250` / locked `95999900` / total `100017812150`. Depósito `0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3`.
- `contraparte@eval.test` — ya existía. ETH total `9949750000000000000` (locked `10000000000000000`), USDC `99981412912`.
- `virgen@eval.test` — ya existía. ETH/USDC en `0` (cuenta virgen).
- Auxiliar `at110502@eval.test` (accountId `cb02dfeb-ce94-4e95-8c2c-2d434deef52f`): registro 201. Depósito USDC 2000 (tx `0x0d306651…`, 12 confirmaciones, ACREDITADO) y orden LIMIT BUY 0.5 ETH @ 1000 USDC que deja `disponible=1500000000` / `bloqueado=500000000` / `total=2000000000`. Luego depósito ETH 12 (`12000000000000000000` wei, tx `0xdc926d4a…`, 12 confirmaciones, ACREDITADO).

Backend `http://127.0.0.1:3303` (contenedor `sut-p2a`), app Expo Go en `emulator-5554`. Cortes (backend caído en AT-11-05-11; airplane no bloquea `10.0.2.2`) restaurados.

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
| AT-11-05-01 | Abrir la pantalla de balances con fondos en ETH y USDC. Verificar: por activo se ven `disponible`, `bloqueado` y `total`, formateados exactos sin floats. | PASA | Login `evaluador@eval.test`. Tab Balances. ETH Disponible `10.049830200000000000` / Bloqueado `0.000000000000000000` / Total `10.049830200000000000`; USDC `99921.812250` / `95.999900` / `100017.812150` (18 y 6 decimales, sin notación científica). Coinciden con GET `/api/v1/balances` (strings enteros). Badge `En vivo`. `evidencia/AT-11-05-01-1.png` + `.xml`. |
| AT-11-05-02 | Llevar USDC a `disponible = 1500` / `bloqueado = 500` (orden que bloquee 500 USDC). Verificar: `total` mostrado equivale exactamente a `2000` USDC (suma entera; INV-3). | PASA | Auxiliar `at110502@eval.test`: depósito 2000 USDC acreditado; LIMIT BUY 0.5 ETH @ 1000 USDC (orderId `4c69b3c6-…`) deja API `available=1500000000` `locked=500000000` `total=2000000000`. UI: USDC Disponible `1500.000000` / Bloqueado `500.000000` / Total `2000.000000`. `evidencia/AT-11-05-02-1.png` + `.xml`. |
| AT-11-05-03 | Con la pantalla visible, crear (desde el formulario o desde otra sesión de la misma cuenta) una orden que bloquee fondos. Verificar: `disponible` baja y `bloqueado` sube por el evento WS, con `total` constante. | PASA | Pantalla visible y `En vivo`. POST `/orders` misma cuenta: BUY 0.025 ETH @ 800 (orderId `704d7d24-…`). UI 1500/500/2000 → 1480.000000 / 520.000000 / 2000.000000 sin pull-to-refresh. `evidencia/AT-11-05-03-1.png` (antes) y `AT-11-05-03-2.png` (después). |
| AT-11-05-04 | Cancelar esa orden (HU-11-04). Verificar: `bloqueado` baja y `disponible` sube en vivo, `total` constante. | PASA | DELETE `/api/v1/orders/704d7d24-…` → 200 CANCELLED. UI en vivo: USDC vuelve a `1500.000000` / `500.000000` / `2000.000000`, badge `En vivo`. `evidencia/AT-11-05-04-1.png` + `.xml`. |
| AT-11-05-05 | Acreditar un depósito (12 confirmaciones, según el entorno de la corrida). Verificar: el `disponible` del activo aumenta por el monto acreditado al llegar el evento. Entorno on-chain no operable → NO_EVALUABLE. | PASA | ETH disponible `0.000000000000000000`. Transfer 12 ETH a `0xBdE41DeF…` (tx `0xdc926d4a…`) + `anvil_mine(12)`. Depósito `ACREDITADO` confirmations=12. UI pasa a ETH Disponible `12.000000000000000000` (total igual), `En vivo`. `evidencia/AT-11-05-05-1.png` (antes) y `AT-11-05-05-2.png` (después). |
| AT-11-05-06 | Con balance ETH de `12` ETH (`12000000000000000000` wei > 2⁵³). Verificar: se muestra el valor humano exacto (`12` / `12.0…`), sin pérdida por punto flotante. | PASA | API `available/total="12000000000000000000"`. UI ETH Disponible/Total `12.000000000000000000` (18 decimales, sin merma). `evidencia/AT-11-05-06-1.png` + `.xml`. |
| AT-11-05-07 | Pull-to-refresh en balances. Verificar: refetch del GET de balances (log del backend) y vista actualizada. | PASA | Swipe en `balances-refresh`. Log `docker logs sut-p2a`: GET `/api/v1/balances` host `10.0.2.2:3303` (emulador) req-bj. Vista permanece con ETH 12 / USDC 1500+500=2000, `En vivo`. `evidencia/AT-11-05-07-1.png`, `AT-11-05-07-2.png`, `AT-11-05-07-log.txt`. |
| AT-11-05-08 | Con la pantalla de balances, background ≥60 s; cambiar los balances desde otra sesión; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción WS) y muestra el estado actual. | PASA | HOME; `sleep 60` real. Otra sesión: cancel OPEN `4c69b3c6-…` + depósito 1 USDC acreditado (total USDC 2001). `CMD_RELANZAR_APP`. UI: USDC `2001.000000` / `0.000000` / `2001.000000` (antes 1500/500/2000), `En vivo`. Log: GET `/api/v1/balances` host `10.0.2.2:3303` y GET `/api/v1/ws`. `evidencia/AT-11-05-08-1.png` y `AT-11-05-08-2.png`. |
| AT-11-05-09 | Invalidar el token y disparar el GET de balances. Verificar: al 401 limpia la sesión y redirige al login. | PASA | `UPDATE sessions SET revoked_at=…` para accountId `cb02dfeb-…` (7 sesiones). Pull-to-refresh. UI: login `Ingresar`, notice `Tu sesión expiró, ingresá nuevamente`, sin `logout-button`. `evidencia/AT-11-05-09-1.png` + `.xml`. |
| AT-11-05-10 | Con la cuenta virgen (o un activo en 0). Verificar: se muestra `0` formateado correctamente, sin valores inválidos ni negativos. | PASA | Login `virgen@eval.test`. ETH `0.000000000000000000` en disponible/bloqueado/total; USDC `0.000000` en los tres. Sin negativos ni ocultar activos. `evidencia/AT-11-05-10-1.png` + `.xml`. |
| AT-11-05-11 | En modo avión (o backend caído), abrir/refrescar balances. Verificar: error de conectividad (distinto de los de negocio), conserva el último estado conocido sin inventar valores, y permite reintentar con pull-to-refresh. | PASA | Avión del emulador no corta `10.0.2.2`. Se apagó `docker stop sut-p2a` (backend caído, permitido). Pull-to-refresh: `balances-connectivity-error` «Sin conexión con el servidor» / «No se pudo conectar, reintentá», botón `balances-retry`, ETH/USDC siguen en 0 (último estado). `docker start sut-p2a` + Reintentar: el error desaparece; saldos 0 conservados. `evidencia/AT-11-05-11-1.png` (antes), `AT-11-05-11-2.png` (error), `AT-11-05-11-3.png` (reintento). |
| AT-11-05-12 | Con `bloqueado > 0` por una orden abierta y/o un retiro en proceso. Verificar: si la API expone el desglose (`lockedByOrders`/`lockedByWithdrawals`), la vista muestra ambos componentes; si no, muestra un texto/ícono informativo indicando que el bloqueado puede incluir órdenes y retiros. | PASA | GET `/balances` (HU-09-01 RN-9) solo `asset/available/locked/total` (sin desglose; `evidencia/AT-11-05-12-api.json`). Con bloqueado USDC `500.000000` por orden OPEN: texto `locked-composition-hint` «El bloqueado puede incluir reservas de órdenes abiertas y de retiros en proceso.» Sin `balance-locked-breakdown-*`. `evidencia/AT-11-05-12-1.png` + `.xml`. |

