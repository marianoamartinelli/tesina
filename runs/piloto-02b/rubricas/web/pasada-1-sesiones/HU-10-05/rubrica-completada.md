celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

Usuarios de la precondición 3 ya existían (sesión anterior). `POST /api/v1/auth/register` respondió `EMAIL_ALREADY_EXISTS` (409) para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local`. Login con contraseña `Eval-2026!` en los tres.

Saldos iniciales (GET `/api/v1/balances`):
- eval-web: ETH available=`9199600000000000000` locked=`0`; USDC available=`110976226175` locked=`0`. Dirección de depósito `0xe7633319199068913CE1A5704D2B17D48531217f`.
- contraparte: ETH `11386960000000000000`, USDC `90188400000` (ambos disponibles).
- vacio-web: ETH y USDC en `0`/`0`/`0`.

No se refondeó al target 10 ETH / 100000 USDC: eval-web ya tenía >100000 USDC y ~9.2 ETH; el excedente/déficit se ajustó por API de órdenes y depósitos on-chain (RPC del SUT `host.docker.internal:8546` = anvil-p2b:8546, USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`) minando 12 bloques con `cast rpc anvil_mine 12`. Automatización: Playwright MCP (navigate/snapshot/click/route/routeWebSocket/abort).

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
| AT-10-05-01 | Abrir la vista de balances con fondos seedeados. Verificar: ETH y USDC con disponible/bloqueado/total, formateados exactos (ETH 18 dec, USDC 6 dec). | PASA | Playwright: login eval-web → `/portfolio`. GET `/api/v1/balances` 200 `[{asset:ETH,available:"9199600000000000000",locked:"0",total:"9199600000000000000"},{asset:USDC,available:"110976226175",locked:"0",total:"110976226175"}]`. UI: ETH Disponible/Bloqueado/Total `9.1996`/`0`/`9.1996`; USDC `110976.226175`/`0`/`110976.226175` (desplazamiento de coma 18/6, sin floats). evidencia/AT-10-05-01-1.png |
| AT-10-05-02 | Llevar USDC a `disponible = 5` y `bloqueado = 10` (colocando una orden que bloquee 10 USDC). Verificar: total mostrado exactamente `15` USDC y, si la API envía `total`, coincide con la suma. | PASA | Seed: trade de drenaje (O-1144/O-1145) dejó USDC total=`15000000`; POST `/orders` O-1146 BUY LIMIT qty=`100000000000000` priceMin=`100000000000` (bloquea 10 USDC). GET `/balances` USDC `available:"5000000",locked:"10000000",total:"15000000"` (=suma). UI: Disponible `5`, Bloqueado `10`, Total `15`. evidencia/AT-10-05-02-1.png |
| AT-10-05-03 | Con la vista abierta y USDC `disponible=20 / bloqueado=0`, colocar (otra pestaña, misma cuenta) una orden que bloquee 10 USDC. Verificar: sin recargar, `disponible=10`, `bloqueado=10`, total constante `20`. | PASA | Vista abierta En vivo con USDC 20/0/20 (evidencia/AT-10-05-03-1.png). Orden vía API (sesión distinta, misma cuenta) POST `/orders` O-1147 201, GET `/balances` USDC `10000000`/`10000000`/`20000000`. Sin recargar (URL `/portfolio` intacta) UI: 10/10/20 En vivo. evidencia/AT-10-05-03-2.png |
| AT-10-05-04 | Partiendo de USDC `bloqueado=2000.50 / disponible=0` y ETH `disponible=0`, ejecutar como **taker** la compra de 1 ETH @2000.50 (contraparte con la orden en libro). Verificar al llegar el update: USDC `bloqueado=0` y ETH `disponible` exactamente `0.998` ETH (`998000000000000000` wei = 1 ETH − fee taker 20 bps), con INV-2/INV-3 intactos. | PASA | Precondición UI: ETH 0/0/0, USDC 0/2000.5/2000.5 (O-1150). Cancel + contraparte SELL O-1151 1 ETH @`2000500000`; eval BUY O-1152 FILLED `feeWei:"2000000000000000"` role TAKER. GET `/balances` ETH `available:"998000000000000000",locked:"0",total:"998000000000000000"`; USDC todo `"0"`. UI sin recargar: ETH Disponible `0.998` Bloqueado `0` Total `0.998`; USDC 0/0/0. INV-2/INV-3. evidencia/AT-10-05-04-2.png, AT-10-05-04-3.png |
| AT-10-05-05 | Acreditar un depósito (según el entorno de la corrida: enviar tx a la dirección de depósito y alcanzar 12 confirmaciones; en nodo local, minar bloques). Verificar: con la vista abierta, el disponible del activo sube por el monto acreditado y el total lo refleja. Entorno on-chain no operable → NO_EVALUABLE (a/b según el caso). | PASA | Vista abierta ETH `0.998`. Tx nativa `0xdf3374c8e670c9cae366eb5ffa68cf0103c4be6cfe58edf597b4a6c6dff12387` 0.123 ETH a `0xe763…1217f`; `anvil_mine 12`. GET `/deposits` ACREDITADO `amountMinUnit:"123000000000000000"` confirmations=12. GET `/balances` ETH `1121000000000000000`. UI sin recargar: Disponible/Total `1.121` (=0.998+0.123). evidencia/AT-10-05-05-1.png, AT-10-05-05-2.png |
| AT-10-05-06 | Con la cuenta virgen (o un activo en 0), abrir balances. Verificar: el activo se muestra con `0` en disponible, bloqueado y total (no se oculta). | PASA | Contexto Playwright aislado, login `vacio-web@test.local`. GET `/balances` 200 ambos activos `available:"0",locked:"0",total:"0"`. UI muestra ETH y USDC con 0/0/0 (no se ocultan). evidencia/AT-10-05-06-1.png |
| AT-10-05-07a | Con el proxy, inyectar un update WS con `disponible = "-1"` en ETH. Verificar: el cliente lo descarta (no muestra negativos, tampoco lo "corrige" a 0) y solicita snapshot fresco. Sin proxy → NO_EVALUABLE (b). | PASA | Proxy = Playwright `routeWebSocket` (adulterar payload ≡ interceptor). Inyectado `{"type":"balance","asset":"ETH","available":"-1","locked":"0","total":"-1","sequence":1}`. UI ETH permanece `1.121` (ni −1 ni 0). Segundo GET `/api/v1/balances` (resync) + unsubscribe/subscribe canal balances. evidencia/AT-10-05-07a-1.png |
| AT-10-05-07b | Con el proxy, inyectar `disponible="5000000"`, `bloqueado="10000000"`, `total="14999999"`. Verificar: descarta el dato inconsistente (no rompe INV-3) y resincroniza con snapshot. Sin proxy → NO_EVALUABLE (b). | PASA | Mismo proxy WS. Inyectado USDC available=`5000000` locked=`10000000` total=`14999999`. UI USDC permanece 0/0/0 (no aplica 5/10 ni total 15). GET `/balances` de resync + restartSubscription. INV-3 intacto. evidencia/AT-10-05-07b-1.png |
| AT-10-05-08 | Matar el WS de balances. Verificar: indicador "desactualizado", reintentos (backoff), y al reconectar pide snapshot fresco antes de volver a "en vivo". | PASA | `routeWebSocket.close()` (abort ≡ offline). Tras kill: indicador `Desactualizado` (evidencia/AT-10-05-08-1.png). Reopen WS a t=672 ms (banda 1 s ±500 ms, RNE-9). GET `/api/v1/balances` a t=4781 ms; `En vivo` recién a t=6881 ms (snapshot antes de en vivo; GET demorado 2 s ≡ throttling). evidencia/AT-10-05-08-2.png |
| AT-10-05-09 | Con USDC `disponible=50 / bloqueado=0`, solicitar un retiro de 25 USDC. Verificar: sin refrescar, `disponible=25`, `bloqueado=25`, total constante `50`. | PASA | UI 50/0/50 (evidencia/AT-10-05-09-1.png). POST `/api/v1/withdrawals` 202 body `{asset:"USDC",amountMinUnit:"25000000",address:"0x70997970C51812dc3A010C7d01b50e0d17dc79C8",clientWithdrawalId:"513ac74e-…"}`. Sin recargar: USDC 25/25/50; retiro «Solicitado / firmando». evidencia/AT-10-05-09-2.png |
| AT-10-05-10 | Bloquear el GET del snapshot de balances y abrir la vista. Verificar: mensaje de error con opción de reintentar; NO se muestran los activos en `0` como si fueran reales. | PASA | Playwright `page.route('**/api/v1/balances', abort)` (request blocking). Reload `/portfolio`: error `NETWORK_ERROR: No se pudo conectar` + botón `Reintentar`; sin `.balance-grid`; no se renderizan ETH/USDC en 0. evidencia/AT-10-05-10-1.png |
