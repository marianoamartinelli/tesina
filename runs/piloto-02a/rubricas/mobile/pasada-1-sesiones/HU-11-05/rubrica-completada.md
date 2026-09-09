# Rúbrica manual — Épica 11: Cliente Mobile (React Native / Expo) — v1.1

- **Cobertura:** 94 AT (HU-11-01: 14 · HU-11-02: 10 · HU-11-03: 18 · HU-11-04: 14 ·
  HU-11-05: 12 · HU-11-06: 26).
- **Estado:** pre-registrada en H5, antes de la primera corrida (protocolo §9: la rúbrica
  no se modifica después de vista ninguna implementación).
- **Rol:** las épicas 10 y 11 se evalúan con rúbrica manual (no black-box automatizado).
  Esta rúbrica es el instrumento único para la épica 11.

celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Datos de prueba (precondición 3; password `Eval-2026!` para todos):
- `evaluador@eval.test` (accountId `8dd0f4a0-b1f4-424b-abcd-8f18ab85e454`): ya existía; saldos al inicio ~9.9499602 ETH (9939960200000000000 wei disponible + 10000000000000000 wei bloqueado) y ~100276.610450 USDC (100232637950 disponible + 43972500 bloqueado). No se fondeó extra: el indexador no acredita la cadena actual.
- `contraparte@eval.test` (accountId `a65f9784-b609-49f9-af7c-cbb9b1394f64`): ~10.049765 ETH / ~99723.221985 USDC.
- `virgen@eval.test` (accountId `53c5b9c8-51d4-41b2-8b7e-97720d0c6c42`): 0/0 en ETH y USDC.
- Auxiliares ya existentes: `eval-at0502@test.local` (0/0, usada para intentar vector 1500/500), `eval-at0506@eval.test` (creada para 12 ETH; depósito no acreditado).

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
  suite black-box de 01–09 y **no se penaliza dos veces**; o **(b)** la condición no es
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
| AT-11-05-01 | Abrir la pantalla de balances con fondos en ETH y USDC. Verificar: por activo se ven `disponible`, `bloqueado` y `total`, formateados exactos sin floats. | PASA | Login `evaluador@eval.test`, tab Balances. ETH: disponible `9.939960200000000000`, bloqueado `0.010000000000000000`, total `9.949960200000000000` (18 dec). USDC: `100232.637950` / `43.972500` / `100276.610450` (6 dec). Coincide GET `/api/v1/balances` (wei `9939960200000000000`+`10000000000000000`=`9949960200000000000`; USDC-min `100232637950`+`43972500`=`100276610450`). Sin artefactos de float. Captura `evidencia/AT-11-05-01-1.png`, dump `evidencia/AT-11-05-01-1.xml`. |
| AT-11-05-02 | Llevar USDC a `disponible = 1500` / `bloqueado = 500` (orden que bloquee 500 USDC). Verificar: `total` mostrado equivale exactamente a `2000` USDC (suma entera; INV-3). | NO_EVALUABLE | (b) No se pudo dejar USDC en disponible=1500 / bloqueado=500 / total=2000: el indexador no acredita depósitos en la cadena actual (ver AT-11-05-05), y el evaluador ya tiene ~100276 USDC. Sí se observó un lock de 500 USDC (BUY LIMIT 0.5 ETH @ 1000) con suma entera y total constante `100276.610450` = `99732.637950`+`543.972500` (`evidencia/AT-11-05-03-1.png` y `AT-11-05-03-2.png`, copias `AT-11-05-02-*.png`), pero no el vector 1500+500=2000. Intentos de fondeo 2000 USDC a `eval-at0502@test.local`: `evidencia/AT-11-05-05-intentos.txt`. |
| AT-11-05-03 | Con la pantalla visible, crear (desde el formulario o desde otra sesión de la misma cuenta) una orden que bloquee fondos. Verificar: `disponible` baja y `bloqueado` sube por el evento WS, con `total` constante. | PASA | Pantalla Balances visible, badge `En vivo`. POST `/api/v1/orders` misma cuenta (BUY LIMIT 0.5 ETH, priceMin `1000000000`, orderId `9c3221c5-529f-423c-8fe4-ede564e1d707`, 201 OPEN). En ~1 s sin refresh: USDC disponible `100232.637950`→`99732.637950` (−500), bloqueado `43.972500`→`543.972500` (+500), total constante `100276.610450`. ETH sin cambio. `evidencia/AT-11-05-03-1.png` (antes) y `AT-11-05-03-2.png` (después); dumps homónimos. |
| AT-11-05-04 | Cancelar esa orden (HU-11-04). Verificar: `bloqueado` baja y `disponible` sube en vivo, `total` constante. | PASA | DELETE `/api/v1/orders/9c3221c5-529f-423c-8fe4-ede564e1d707` → 200 CANCELLED. En ~1 s: USDC vuelve a `100232.637950` / `43.972500` / total `100276.610450`. `evidencia/AT-11-05-04-1.png` y `AT-11-05-04-1.xml`. |
| AT-11-05-05 | Acreditar un depósito (12 confirmaciones, según el entorno de la corrida). Verificar: el `disponible` del activo aumenta por el monto acreditado al llegar el evento. Entorno on-chain no operable → NO_EVALUABLE. | NO_EVALUABLE | (a) El indexador de depósitos del backend no procesa la cadena actual tras el reset de anvil-p2a: `onchain_scan_state.last_processed_block=7940` vs `eth_blockNumber` ≈78–93. Tres intentos on-chain (mint 2000 USDC a eval-at0502 tx `0x47fe26a4…` bloque 51; 12 ETH a eval-at0506 tx `0x0d49da64…` bloque 65; 0.01 ETH×2 a evaluador txs `0x808cad16…` / `0x8e54e3e3…` bloques 79 y 93) + `anvil_mine` 13: GET `/deposits` no lista esas txs y los saldos no cambian. Log: ticks fallidos `RpcTransportError` y reorg ancestor 7940. `evidencia/AT-11-05-05-intentos.txt`. |
| AT-11-05-06 | Con balance ETH de `12` ETH (`12000000000000000000` wei > 2⁵³). Verificar: se muestra el valor humano exacto (`12` / `12.0…`), sin pérdida por punto flotante. | NO_EVALUABLE | (b) No se pudo dejar ETH en exactamente 12 ETH: el depósito de 12 ETH a `eval-at0506@eval.test` no se acreditó (mismo fallo de indexador, AT-11-05-05). El evaluador muestra `9.939960200000000000` ETH (wei `9939960200000000000` > 2⁵³, 18 decimales exactos, `evidencia/AT-11-05-01-1.png` / `AT-11-05-06-1.png`) pero no el valor humano `12`/`12.0…` pedido. |
| AT-11-05-07 | Pull-to-refresh en balances. Verificar: refetch del GET de balances (log del backend) y vista actualizada. | PASA | Swipe down sobre `balances-scroll`. Log backend (`docker logs sut-p2a`): GET `/api/v1/balances` desde `10.0.2.2:3303` reqId `req-lz` justo tras el gesto. Vista sigue `En vivo` con los mismos montos (sin cambio de ledger). `evidencia/AT-11-05-07-1.png` (antes) y `AT-11-05-07-2.png` (después). |
| AT-11-05-08 | Con la pantalla de balances, background ≥60 s; cambiar los balances desde otra sesión; volver a foreground. Verificar: re-sincroniza (refetch + re-suscripción WS) y muestra el estado actual. | PASA | HOME; `sleep 60` (60.007 s de reloj). Durante background: POST orden BUY 0.1 ETH @ 1997 (orderId `60342524-3154-4070-9724-57fcf7ec1f54`) → API USDC available `100032937950`, locked `243672500`. Foreground con `am start` ExperienceActivity. UI: `En vivo`, USDC `100032.937950` / `243.672500` / `100276.610450` (estado actual, no el previo `100232.637950`/`43.972500`). Log: GET `/api/v1/balances` emulador `req-m7` y `req-md`. `evidencia/AT-11-05-08-1.png` (antes) y `AT-11-05-08-2.png` (después). |
| AT-11-05-09 | Invalidar el token y disparar el GET de balances. Verificar: al 401 limpia la sesión y redirige al login. | PASA | Se expiraron las sesiones de `evaluador@eval.test` en la BD (`expires_at=2020-01-01T00:00:00.000Z`, 53 filas). El cliente recibió 401 (GET `/api/v1/deposits?limit=50` desde `10.0.2.2`, reqId `req-nc`, statusCode 401; flujo singleton RG-8) y redirigió al login con aviso `Tu sesión expiró, ingresá nuevamente` (`login-notice`). Campos `login-email`/`login-submit` visibles; sin tabs autenticados. `evidencia/AT-11-05-09-1.png` y `AT-11-05-09-2.png`. |
| AT-11-05-10 | Con la cuenta virgen (o un activo en 0). Verificar: se muestra `0` formateado correctamente, sin valores inválidos ni negativos. | PASA | Login `virgen@eval.test`. ETH `0.000000000000000000` en disponible/bloqueado/total; USDC `0.000000` en los tres. Ambos activos visibles. Sin negativos ni NaN. `evidencia/AT-11-05-10-1.png` y `AT-11-05-10-1.xml`. |
| AT-11-05-11 | En modo avión (o backend caído), abrir/refrescar balances. Verificar: error de conectividad (distinto de los de negocio), conserva el último estado conocido sin inventar valores, y permite reintentar con pull-to-refresh. | PASA | `cmd connectivity airplane-mode enable` (airplane_mode_on=1). Pull-to-refresh; tras timeout 15 s: `balances-connectivity-error` título `Sin conexión con el servidor`, texto `No se pudo conectar, reintentá`, botón `Reintentar` (`balances-retry`). Montos previos intactos (ETH `9.939960200000000000` / USDC `100032.937950`). Hint `Deslizá hacia abajo para actualizar`. Tras desactivar avión y tap Reintentar: el error desaparece, badge `Reconectando`, mismos montos. `evidencia/AT-11-05-11-1.png` (antes), `AT-11-05-11-2.png` (avión+error), `AT-11-05-11-3.png` (reintento). Avión restaurado a 0. |
| AT-11-05-12 | Con `bloqueado > 0` por una orden abierta y/o un retiro en proceso. Verificar: si la API expone el desglose (`lockedByOrders`/`lockedByWithdrawals`), la vista muestra ambos componentes; si no, muestra un texto/ícono informativo indicando que el bloqueado puede incluir órdenes y retiros. | PASA | GET `/balances` no expone `lockedByOrders`/`lockedByWithdrawals` (solo available/locked/total). Con bloqueado>0 (ETH `0.010000000000000000`, USDC `43.972500` por órdenes abiertas) la vista muestra `locked-composition-hint`: `El bloqueado puede incluir reservas de órdenes abiertas y de retiros en proceso.` Sin filas de desglose. `evidencia/AT-11-05-12-1.png` y `AT-11-05-12-1.xml`. |
