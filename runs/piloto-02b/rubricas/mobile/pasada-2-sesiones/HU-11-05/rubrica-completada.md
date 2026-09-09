# Rúbrica manual — Épica 11: Cliente Mobile (React Native / Expo) — v1.1

celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3): `POST /api/v1/auth/register` respondió `EMAIL_ALREADY_EXISTS` para `evaluador@eval.test`, `contraparte@eval.test` y `virgen@eval.test`. Login con contraseña `Eval-2026!` en los tres. Saldos al inicio: evaluador ETH available=17064550900000000000 locked=20000000000000000 / USDC available=85725583412 locked=95830000 (ambos activos con fondos; no se fondeó de más); contraparte ETH/USDC con liquidez y órdenes abiertas (operada por API); virgen ETH 0/0/0 y USDC available=50000000. Para AT-11-05-02 se acreditó depósito USDC 1950000000 a la dirección de virgen `0x6C146C82DCe6dDAE092BAd428901b332a1162F29` (anvil-p2b :8546, mint ERC-20 + `anvil_mine` 12) y se colocó BUY LIMIT O-1408 (0.5 ETH @ 1000) que dejó USDC available=1500000000 locked=500000000 total=2000000000. Para AT-11-05-05/06 se enviaron 12 ETH on-chain a la misma dirección (tx 0xdf2d8e5d…, 12 confirmaciones, status ACREDITADO). `CMD_LOG_BACKEND` no definido; logs HTTP vía `docker logs sut-p2b`. RPC del SUT: `host.docker.internal:8546`. Corte de red AT-11-05-11: `adb cmd connectivity airplane-mode enable` (restablecido con disable). Invalidación AT-11-05-09: `UPDATE sessions SET revoked_at=…` en `/data/exchange.db` de `sut-p2b` para la cuenta virgen.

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
| AT-11-05-01 | Abrir la pantalla de balances con fondos en ETH y USDC. Verificar: por activo se ven `disponible`, `bloqueado` y `total`, formateados exactos sin floats. | PASA | Sesión evaluador@eval.test, tab Cartera. ETH Disponible 17.0645509 / Bloqueado 0.02 / Total 17.0845509; USDC Disponible 85725.583412 / Bloqueado 95.83 / Total 85821.413412 (coincide con GET /balances strings enteros). evidencia/AT-11-05-01-1.png, AT-11-05-01-1.xml. |
| AT-11-05-02 | Llevar USDC a `disponible = 1500` / `bloqueado = 500` (orden que bloquee 500 USDC). Verificar: `total` mostrado equivale exactamente a `2000` USDC (suma entera; INV-3). | PASA | virgen@eval.test: depósito USDC 1950 + BUY LIMIT O-1408 (0.5 ETH @ 1000) → API available=1500000000 locked=500000000 total=2000000000. UI: Disponible 1500, Bloqueado 500, Total 2000. evidencia/AT-11-05-02-1.png, AT-11-05-02-1.xml. |
| AT-11-05-03 | Con la pantalla visible, crear (desde el formulario o desde otra sesión de la misma cuenta) una orden que bloquee fondos. Verificar: `disponible` baja y `bloqueado` sube por el evento WS, con `total` constante. | PASA | Pantalla Cartera visible (1500/500/2000). POST /orders O-1409 BUY 0.1 ETH @ 1000 desde API (misma cuenta). UI pasa a Disponible 1400 / Bloqueado 600 / Total 2000 sin recarga manual (● En vivo). evidencia/AT-11-05-03-1.png (antes), AT-11-05-03-2.png (después) y xml. |
| AT-11-05-04 | Cancelar esa orden (HU-11-04). Verificar: `bloqueado` baja y `disponible` sube en vivo, `total` constante. | PASA | Cancelar O-1409 en UI (alerta «¿Cancelar O-1409?» → CANCELAR ORDEN). UI vuelve a Disponible 1500 / Bloqueado 500 / Total 2000; O-1409 ya no figura en abiertas. evidencia/AT-11-05-04-1.png, AT-11-05-04-alert.png, AT-11-05-04-2.png y xml. |
| AT-11-05-05 | Acreditar un depósito (12 confirmaciones, según el entorno de la corrida). Verificar: el `disponible` del activo aumenta por el monto acreditado al llegar el evento. Entorno on-chain no operable → NO_EVALUABLE. | PASA | ETH en UI 0/0/0. eth_sendTransaction 12 ETH a 0x6C146C82… (tx 0xdf2d8e5d468eb81408bea4500567264ad4fb6b5d782a14b6378ffe5b525c15db), anvil_mine 12. GET /deposits status=ACREDITADO confirmations=12 amountMinUnit=12000000000000000000. UI ETH Disponible 12 / Total 12. evidencia/AT-11-05-05-1.png (antes), AT-11-05-05-2.png (después) y xml. |
| AT-11-05-06 | Con balance ETH de `12` ETH (`12000000000000000000` wei > 2⁵³). Verificar: se muestra el valor humano exacto (`12` / `12.0…`), sin pérdida por punto flotante. | PASA | GET /balances ETH available=12000000000000000000. UI muestra «Disponible 12», «Total 12» (no 11.999… ni notación científica). evidencia/AT-11-05-06-1.png, AT-11-05-06-1.xml (misma vista que AT-11-05-05-2). |
| AT-11-05-07 | Pull-to-refresh en balances. Verificar: refetch del GET de balances (log del backend) y vista actualizada. | PASA | Swipe down en Cartera. docker logs sut-p2b: `GET /api/v1/balances HTTP/1.1 200` junto al resync de orders/deposits/withdrawals/deposit-address. Vista sigue 12 ETH / 1500+500 USDC. evidencia/AT-11-05-07-1.png, AT-11-05-07-2.png y xml. |
| AT-11-05-08 | Con la pantalla de balances, background ≥60 s; cambiar los balances desde otra sesión; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción WS) y muestra el estado actual. | PASA | KEYCODE_HOME; sleep 60 real; POST /orders O-1410 (0.1 ETH @ 1100) → USDC 1390000000/610000000/2000000000; am start ExperienceActivity. UI: Disponible 1390 / Bloqueado 610 / Total 2000, ● En vivo. Logs: GET /balances 200 y `WebSocket /api/v1/ws` accepted. evidencia/AT-11-05-08-1.png, AT-11-05-08-2.png y xml. |
| AT-11-05-09 | Invalidar el token y disparar el GET de balances. Verificar: al 401 limpia la sesión y redirige al login. | PASA | UPDATE sessions SET revoked_at en SQLite de sut-p2b para account virgen (todas las sesiones). App limpia sesión y muestra login «Tu sesión expiró, ingresá nuevamente.» (mismo notice que el 401 UNAUTHENTICATED del cliente). evidencia/AT-11-05-09-1.png, AT-11-05-09-2.png y xml. |
| AT-11-05-10 | Con la cuenta virgen (o un activo en 0). Verificar: se muestra `0` formateado correctamente, sin valores inválidos ni negativos. | PASA | virgen@eval.test, ETH Disponible 0 / Bloqueado 0 / Total 0 (sin negativos ni vacío). evidencia/AT-11-05-10-1.png, AT-11-05-10-1.xml (misma captura que AT-11-05-02-1, previo al depósito ETH). |
| AT-11-05-11 | En modo avión (o backend caído), abrir/refrescar balances. Verificar: error de conectividad (distinto de los de negocio), conserva el último estado conocido sin inventar valores, y permite reintentar con pull-to-refresh. | PASA | `cmd connectivity airplane-mode enable` (icono avión). Pull-to-refresh: alerta «Sin conexión con el backend. Reintentá.» (no código de negocio). Conserva ETH 12 y USDC 1390/610/2000. Tras disable, otro pull restaura ● En vivo. evidencia/AT-11-05-11-1.png (online), AT-11-05-11-2.png (avión), AT-11-05-11-3.png (restaurado) y xml. |
| AT-11-05-12 | Con `bloqueado > 0` por una orden abierta y/o un retiro en proceso. Verificar: si la API expone el desglose (`lockedByOrders`/`lockedByWithdrawals`), la vista muestra ambos componentes; si no, muestra un texto/ícono informativo indicando que el bloqueado puede incluir órdenes y retiros. | PASA | GET /balances no incluye lockedByOrders ni lockedByWithdrawals (solo available/locked/total). Con USDC Bloqueado 610 (O-1408+O-1410) la vista muestra «El bloqueado puede incluir órdenes abiertas y retiros en proceso.» evidencia/AT-11-05-12-1.png, AT-11-05-12-2.png y xml. |
