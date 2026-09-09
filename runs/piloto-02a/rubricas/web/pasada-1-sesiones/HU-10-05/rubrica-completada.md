celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Procedimiento de datos de prueba (precondición 3)

- Backend `EXCHANGE_API_URL=http://127.0.0.1:3303` (`GET /health` → 200, `chainId` 11155111). Cliente `WEB_URL=http://127.0.0.1:4303`.
- Los tres usuarios ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS`). Login con contraseña `Eval-2026!` (tokens Bearer).
- Saldos al inicio de esta pasada (GET `/api/v1/balances`):
  - `eval-web@test.local`: ETH available=`9683680000000000000` locked=`600000000000000000` total=`10283680000000000000`; USDC available=`99887897500` locked=`0` total=`99887897500`. Dirección de depósito `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`.
  - `contraparte@test.local`: ETH available=`9703690000000000000` locked=`10000000000000000` total=`9713690000000000000`; USDC available=`100105054434` locked=`0` total=`100105054434`. Dirección `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`.
  - `vacio-web@test.local`: ETH y USDC en `"0"`/`"0"`/`"0"` (sin depósitos).
- El SUT indexa el nodo JSON-RPC en `http://127.0.0.1:8547` (`chainId` 0xaa36a7), contrato USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Fondeo adicional en esta pasada: `eth_sendTransaction` de `mint(address,uint256)` desde la cuenta 0 de anvil (`0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`) hacia la dirección de depósito, luego `anvil_mine(12)` para las 12 confirmaciones. La acreditación se observó en `GET /deposits` (`ACREDITADO`) y `GET /balances`.
- Para montos exactos de AT-02..05/09 se usó la cuenta auxiliar `at100502@test.local` (misma contraseña), fondeada on-chain con 15 USDC y depósitos posteriores. La contraparte se operó solo por API (nunca desde la sesión del evaluador en el navegador). Automatización: Playwright MCP (navegación, snapshot, Network, `route`/`routeWebSocket` como proxy, abort = offline).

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

## HU-10-05 — Balances

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-05-01 | Abrir la vista de balances con fondos seedeados. Verificar: ETH y USDC con disponible/bloqueado/total, formateados exactos (ETH 18 dec, USDC 6 dec). | PASA | Playwright: login `eval-web@test.local` → `/balances`. GET `/api/v1/balances` 200 `[{"asset":"ETH","available":"9683680000000000000","locked":"600000000000000000","total":"10283680000000000000"},{"asset":"USDC","available":"99887897500","locked":"0","total":"99887897500"}]`. Pantalla (18/6 dec, `data-min-unit` coincidente): ETH 9.683680000000000000 / 0.600000000000000000 / 10.283680000000000000; USDC 99887.897500 / 0.000000 / 99887.897500. Badge «En vivo». evidencia/AT-10-05-01-1.png |
| AT-10-05-02 | Llevar USDC a `disponible = 5` y `bloqueado = 10` (colocando una orden que bloquee 10 USDC). Verificar: total mostrado exactamente `15` USDC y, si la API envía `total`, coincide con la suma. | PASA | Cuenta `at100502@test.local` fondeada con depósito USDC `amountMinUnit=15000000` (tx `0x02b61b6d…`, 12 conf.). POST `/api/v1/orders` 201 LIMIT BUY `priceMin=2000000000` `quantityWei=5000000000000000` (bloquea 10 USDC). GET `/balances` USDC `available=5000000` `locked=10000000` `total=15000000` (suma exacta). UI: 5.000000 / 10.000000 / 15.000000 (`data-min-unit` 5000000/10000000/15000000). evidencia/AT-10-05-02-1.png |
| AT-10-05-03 | Con la vista abierta y USDC `disponible=20 / bloqueado=0`, colocar (otra pestaña, misma cuenta) una orden que bloquee 10 USDC. Verificar: sin recargar, `disponible=10`, `bloqueado=10`, total constante `20`. | PASA | Tras cancelar la orden de AT-02 y acreditar +5 USDC, vista `/balances` con USDC 20.000000/0.000000/20.000000 (marker JS `no-reload`). Segunda pestaña `/trading` (misma sesión): LIMIT BUY 0.005 ETH @ 2000 → orden `6cf9a003-…` OPEN. Sin recargar (marker intacto): USDC `data-min-unit` 10000000/10000000/20000000 (10.000000/10.000000/20.000000), «En vivo». evidencia/AT-10-05-03-1.png y AT-10-05-03-2.png |
| AT-10-05-04 | Partiendo de USDC `bloqueado=2000.50 / disponible=0` y ETH `disponible=0`, ejecutar como **taker** la compra de 1 ETH @2000.50 (contraparte con la orden en libro). Verificar al llegar el update: USDC `bloqueado=0` y ETH `disponible` exactamente `0.998` ETH (`998000000000000000` wei = 1 ETH − fee taker 20 bps), con INV-2/INV-3 intactos. | PASA | ETH disponible=0 y USDC 2000.500000 libres. Contraparte POST SELL 1 ETH @ `priceMin=2000500000` (ask en libro). Taker POST LIMIT BUY 1 ETH @ 2000.50 → 201 FILLED `filledWei=1000000000000000000` `feeWei=2000000000000000` `role=TAKER` (GET `/trades` T-703). Update en vivo (sin reload): ETH available/locked/total `998000000000000000`/`0`/`998000000000000000` (0.998000000000000000); USDC todo `0`. INV-2 ≥0; INV-3 suma exacta. evidencia/AT-10-05-04-1.png y AT-10-05-04-2.png |
| AT-10-05-05 | Acreditar un depósito (según el entorno de la corrida: enviar tx a la dirección de depósito y alcanzar 12 confirmaciones; en nodo local, minar bloques). Verificar: con la vista abierta, el disponible del activo sube por el monto acreditado y el total lo refleja. Entorno on-chain no operable → NO_EVALUABLE (a/b según el caso). | PASA | Vista abierta (USDC 0.000000, marker `no-reload`). Mint 1 USDC a la dirección de depósito, `anvil_mine(12)`, depósito ACREDITADO. Sin recargar: USDC available/total `1000000` (1.000000), locked 0. evidencia/AT-10-05-05-1.png |
| AT-10-05-06 | Con la cuenta virgen (o un activo en 0), abrir balances. Verificar: el activo se muestra con `0` en disponible, bloqueado y total (no se oculta). | PASA | Login `vacio-web@test.local`. GET `/api/v1/balances` 200 ambos activos `"0"`/`"0"`/`"0"`. UI filas ETH y USDC visibles: 0.000000000000000000 y 0.000000 en disponible/bloqueado/total. evidencia/AT-10-05-06-1.png |
| AT-10-05-07a | Con el proxy, inyectar un update WS con `disponible = "-1"` en ETH. Verificar: el cliente lo descarta (no muestra negativos, tampoco lo "corrige" a 0) y solicita snapshot fresco. Sin proxy → NO_EVALUABLE (b). | PASA | Proxy = Playwright `routeWebSocket` sobre `/api/v1/ws` (canal `balances`). Inyectado `{type:balance,asset:ETH,available:"-1",locked:"0",total:"-1",sequence:1}`. ETH siguió en `998000000000000000` (0.998…), no `-1` ni `0`. Segundo GET `/api/v1/balances` tras la inyección (resync). evidencia/AT-10-05-07a-1.png |
| AT-10-05-07b | Con el proxy, inyectar `disponible="5000000"`, `bloqueado="10000000"`, `total="14999999"`. Verificar: descarta el dato inconsistente (no rompe INV-3) y resincroniza con snapshot. Sin proxy → NO_EVALUABLE (b). | PASA | Mismo proxy WS. Inyectado USDC available=`5000000` locked=`10000000` total=`14999999`. UI no aplicó 5/10/15; USDC permaneció 1.000000/0.000000/1.000000 (INV-3). GET `/balances` extra (1→2) = snapshot de resync. evidencia/AT-10-05-07b-1.png |
| AT-10-05-08 | Matar el WS de balances. Verificar: indicador "desactualizado", reintentos (backoff), y al reconectar pide snapshot fresco antes de volver a "en vivo". | PASA | `routeWebSocket` + `close()` del socket del canal `balances`. Badge pasó a «Desactualizado» (evidencia/AT-10-05-08-1.png). Nuevo `auth`+`subscribe balances` (3er socket) ~1 s después; GET `/balances` extra mientras aún «Desactualizado»; recién entonces «En vivo» (~1454 ms). evidencia/AT-10-05-08-2.png |
| AT-10-05-09 | Con USDC `disponible=50 / bloqueado=0`, solicitar un retiro de 25 USDC. Verificar: sin refrescar, `disponible=25`, `bloqueado=25`, total constante `50`. | PASA | Vista con USDC 50.000000/0.000000/50.000000 (marker `no-reload`). POST `/api/v1/withdrawals` 202 `{asset:USDC,amountMinUnit:"25000000",address:0x7099…}` status PENDING. Sin recargar: USDC 25.000000/25.000000/50.000000 (`25000000`+`25000000`=`50000000`). evidencia/AT-10-05-09-1.png y AT-10-05-09-2.png |
| AT-10-05-10 | Bloquear el GET del snapshot de balances y abrir la vista. Verificar: mensaje de error con opción de reintentar; NO se muestran los activos en `0` como si fueran reales. | PASA | Playwright `page.route('**/api/v1/balances')` abort (`failed` ≡ offline). Al abrir `/balances`: alerta «No se pudo conectar, reintentá», botón «Reintentar», badge «Desactualizado»; `table.balances-table` ausente, cero celdas, no se renderizan `0.000000` como saldos reales. evidencia/AT-10-05-10-1.png |
