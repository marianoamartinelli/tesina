celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

- `GET /health` del backend `EXCHANGE_API_URL=http://127.0.0.1:3303` → 200 `{"status":"ok","chainId":11155111,"symbol":"ETH-USDC",...}`; cliente `WEB_URL=http://127.0.0.1:4303` → 200.
- Los tres usuarios de la precondición 3 ya existían. `POST /api/v1/auth/register` con password `Eval-2026!` respondió `EMAIL_ALREADY_EXISTS` (409) para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local`. Login con esa misma contraseña: 200 `{token, expiresAt}`.
- Saldos al inicio (GET `/api/v1/balances`): evaluador ETH available=`10043988920000000000` locked=`0` total=`10043988920000000000` (~10.044 ETH), USDC available=`99979000000` locked=`0` total=`99979000000` (99979 USDC); contraparte ETH `10459339800000000000` / USDC `204044206315`; virgen ETH `0` / USDC `0`. El evaluador ya tenía ≥10 ETH; faltaban 21 USDC respecto de 100000.
- RPC efectivo del SUT: `RPC_URL=http://host.docker.internal:8547` (contenedor `anvil-p2a`, no el 8545 de `entorno.env`). USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Dirección de depósito del evaluador `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`. Transfer de 21 USDC-min×10⁶ desde la tesorería anvil `0xf39F…` + `anvil_mine(15)` sobre :8547. Hot wallet emisora `0xe9d95cb70064b70a53151de935812d8f5fb3cc9a` fondeada con 100 ETH y 1_000_000 USDC; `anvil_setNonce(hot, 86)` para alinear el nonce on-chain con `MAX(nonce)` persistido (85) tras el reset de anvil. El crédito extra de 21 USDC no llegó a verse en el ledger antes de este AT (el evaluador operó con 99979 USDC, suficiente para el ciclo).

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

## Escenario de integración (fuera del conteo de 78; se reporta por separado)

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-E2E-01 | Ciclo completo con el usuario evaluador: (1) login → llega a trading; (2) orderbook y trades en vivo visibles; (3) colocar LIMIT BUY válida con `clientOrderId` que quede `OPEN`; (4) aparece en abiertas; (5) balances: USDC disponible↓ / bloqueado↑ / total constante; (6) cancelar → `CANCELLED` en historial; (7) balances: bloqueado↓ / disponible↑; (8) solicitar retiro USDC válido → bloqueo reflejado y ciclo `PENDING`→`BROADCAST`→`CONFIRMED`; (9) invalidar el token y disparar una llamada protegida → limpia sesión y vuelve a login. Verificar cada eslabón en orden; FALLA si cualquiera se rompe (anotar cuál). | PASA | Playwright contra WEB_URL. (1) POST `/api/v1/auth/login` 200; navega a `/trading` (evidencia/AT-10-E2E-01-1.png). (2) Status «En vivo»; bids 2000.50 / asks 2500.00; últimos trades con 2000.00 SELL. (3) POST `/api/v1/orders` 201 body `{"clientOrderId":"b0efb7e2-0121-433b-a18d-d57a24ed3b68","symbol":"ETH-USDC","side":"BUY","type":"LIMIT","priceMin":"1500000000","quantityWei":"10000000000000000"}` resp. orderId `8afbcbeb-3a77-466a-8348-fe27f2511876` status OPEN; UI «Orden … estado OPEN (abierta en el libro)» (AT-10-E2E-01-2.png). (4) `/orders` fila abierta LIMIT Compra 1500 / 0.01 estado Abierta (AT-10-E2E-01-3.png). (5) `/balances` USDC disponible 99964.000000 bloqueado 15.000000 total 99979.000000 (antes 99979/0/99979) (AT-10-E2E-01-4.png). (6) DELETE `/api/v1/orders/8afbcbeb-…` 200 status CANCELLED; abiertas vacías; historial «Cancelada» (AT-10-E2E-01-5.png). (7) USDC 99979 / 0 / 99979 (AT-10-E2E-01-6.png). (8) POST `/api/v1/withdrawals` 202 `{"asset":"USDC","amountMinUnit":"1000000","address":"0x70997970C51812dc3A010C7d01b50e0d17dc79C8","clientWithdrawalId":"fad676dd-cf65-4410-8106-246087278882"}` withdrawalId `96522b22-c414-4e20-a957-3761190829c7` PENDING; balances USDC locked `1000000` ETH locked `2000000000000000`; UI PENDING luego BROADCAST — broadcasteado (0/12) tx `0x4b0eef7028d2234e83d87949949a90934308baaed733ea665f19417ac6fdf1f7` (AT-10-E2E-01-7.png); tras `anvil_mine(15)` en :8547 GET withdrawal status CONFIRMED confirmations=15; seguimiento «CONFIRMED — confirmado» (AT-10-E2E-01-8.png). (9) Token de `localStorage` clave `exchange.web.session`; `POST /api/v1/auth/logout` 204; `GET /api/v1/me` 401 `UNAUTHENTICATED`; SPA a `/login` aviso «Tu sesión expiró, ingresá nuevamente»; storage `exchange.web.session=null` (AT-10-E2E-01-9.png). |
