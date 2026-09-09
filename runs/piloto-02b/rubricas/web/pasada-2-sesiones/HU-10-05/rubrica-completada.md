celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1):
- POST /api/v1/auth/register para eval-web@test.local, contraparte@test.local y vacio-web@test.local con password `Eval-2026!`. Los tres respondieron 409 EMAIL_ALREADY_EXISTS; se inició sesión con esa contraseña.
- Saldos al login: eval-web ETH total 10377989720000000000 y USDC total 102662610500 (ya ≥ 10 ETH y 100000 USDC); contraparte ETH 20226755800000000000 y USDC 200236073639; vacio-web ambos activos en 0. No se fondeó de más a los dos primeros.
- El SUT (contenedor sut-p2b, EXCHANGE_API_URL=http://127.0.0.1:3302) usa RPC_URL=http://host.docker.internal:8546 (anvil-p2b) y USDC 0x5FbDB2315678afecb367f032d93F642f64180aa3, no el EVAL_RPC_URL de entorno.env (8545). Fondeos on-chain de esta pasada: mint ERC-20 / eth_sendTransaction desde la cuenta 0 de anvil hacia la dirección de depósito REST, luego anvil_mine(12) y espera de acreditación GET /balances. Cancelada la orden PARTIALLY_FILLED O-1298 de eval-web (liberó 1000 USDC bloqueados).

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
| AT-10-05-01 | Abrir la vista de balances con fondos seedeados. Verificar: ETH y USDC con disponible/bloqueado/total, formateados exactos (ETH 18 dec, USDC 6 dec). | PASA | Playwright: login eval-web@test.local, /portfolio. GET /api/v1/balances 200 `ETH available/locked/total=10377989720000000000/0/10377989720000000000`, `USDC=102662610500/0/102662610500`. UI: ETH Disp./Bloq./Total 10.37798972 / 0 / 10.37798972 (coma 18 dec, ceros finales recortados); USDC 102662.6105 / 0 / 102662.6105 (6 dec). Indicador En vivo. evidencia/AT-10-05-01-1.png |
| AT-10-05-02 | Llevar USDC a `disponible = 5` y `bloqueado = 10` (colocando una orden que bloquee 10 USDC). Verificar: total mostrado exactamente `15` USDC y, si la API envía `total`, coincide con la suma. | PASA | Cuenta at1005-02: depósito 15 USDC acreditado; POST /orders LIMIT BUY 1 ETH priceMin=10000000 → 201 OPEN O-1309. GET /balances USDC available=5000000 locked=10000000 total=15000000 (total API = 5+10). UI: USDC Disp. 5, Bloq. 10, Total 15. evidencia/AT-10-05-02-1.png |
| AT-10-05-03 | Con la vista abierta y USDC `disponible=20 / bloqueado=0`, colocar (otra pestaña, misma cuenta) una orden que bloquee 10 USDC. Verificar: sin recargar, `disponible=10`, `bloqueado=10`, total constante `20`. | PASA | Vista /portfolio at1005-03 En vivo con USDC 20/0/20 (evidencia/AT-10-05-03-1.png). Orden vía API misma cuenta (equiv. segunda sesión): POST /orders LIMIT BUY 1 ETH priceMin=10000000 → O-1310 OPEN. Sin recargar, UI pasó a USDC 10/10/20, URL sigue /portfolio, En vivo. evidencia/AT-10-05-03-2.png |
| AT-10-05-04 | Partiendo de USDC `bloqueado=2000.50 / disponible=0` y ETH `disponible=0`, ejecutar como **taker** la compra de 1 ETH @2000.50 (contraparte con la orden en libro). Verificar al llegar el update: USDC `bloqueado=0` y ETH `disponible` exactamente `0.998` ETH (`998000000000000000` wei = 1 ETH − fee taker 20 bps), con INV-2/INV-3 intactos. | PASA | Vista abierta at1005-04: ETH 0, USDC 2000.5/0/2000.5. Contraparte POST SELL 1 ETH priceMin=2000500000 OPEN O-1311; taker POST BUY mismo precio FILLED O-1312 feeWei=2000000000000000. GET /balances ETH available=998000000000000000 locked=0 total=998000000000000000; USDC 0/0/0. UI sin recargar: ETH 0.998/0/0.998, USDC 0/0/0 (INV-2/3). evidencia/AT-10-05-04-1.png, AT-10-05-04-2.png |
| AT-10-05-05 | Acreditar un depósito (según el entorno de la corrida: enviar tx a la dirección de depósito y alcanzar 12 confirmaciones; en nodo local, minar bloques). Verificar: con la vista abierta, el disponible del activo sube por el monto acreditado y el total lo refleja. Entorno on-chain no operable → NO_EVALUABLE (a/b según el caso). | PASA | Vista abierta (ETH 0.998). eth_sendTransaction 1 ETH a 0x2e52a9092a11A17d7cEB4D5dDEf9E978D62440C2 tx 0x1f3a9d10…, anvil_mine(12). Depósito ACREDITADO amountMinUnit=1000000000000000000 confirmations=12. UI sin recargar: ETH Disp./Total 1.998 (=0.998+1), En vivo. evidencia/AT-10-05-05-1.png |
| AT-10-05-06 | Con la cuenta virgen (o un activo en 0), abrir balances. Verificar: el activo se muestra con `0` en disponible, bloqueado y total (no se oculta). | PASA | Login vacio-web@test.local /portfolio. GET /balances 200 ambos activos 0/0/0. UI muestra ETH y USDC · mock cada uno Disp. 0, Bloq. 0, Total 0 (no ocultos). evidencia/AT-10-05-06-1.png |
| AT-10-05-07a | Con el proxy, inyectar un update WS con `disponible = "-1"` en ETH. Verificar: el cliente lo descarta (no muestra negativos, tampoco lo "corrige" a 0) y solicita snapshot fresco. Sin proxy → NO_EVALUABLE (b). | PASA | Equiv. proxy: Playwright routeWebSocket sobre ws://127.0.0.1:3302/api/v1/ws. Con ETH 10.37798972 En vivo se inyectó `{type:balance,asset:ETH,available:"-1",locked:"0",total:"-1"}`. UI no cambió (sigue 10.37798972, no -1 ni 0). Extra GET /api/v1/balances tras la inyección (resync). evidencia/AT-10-05-07a-1.png |
| AT-10-05-07b | Con el proxy, inyectar `disponible="5000000"`, `bloqueado="10000000"`, `total="14999999"`. Verificar: descarta el dato inconsistente (no rompe INV-3) y resincroniza con snapshot. Sin proxy → NO_EVALUABLE (b). | PASA | Equiv. proxy: MessageEvent sobre el WebSocket de la página. Inyectado USDC available=5000000 locked=10000000 total=14999999. UI USDC permanece 102662.6105/0/102662.6105 (no 5/10/15 ni 14.999999). Extra GET /api/v1/balances. evidencia/AT-10-05-07b-1.png |
| AT-10-05-08 | Matar el WS de balances. Verificar: indicador "desactualizado", reintentos (backoff), y al reconectar pide snapshot fresco antes de volver a "en vivo". | PASA | Playwright: close() del WS privado. UI pasó a Desactualizado; nuevo WS a /api/v1/ws con authenticated + subscribe balances; GET /api/v1/balances; luego En vivo (~0.6 s, primer delay RNE-9 1s±500ms). evidencia/AT-10-05-08-1.png |
| AT-10-05-09 | Con USDC `disponible=50 / bloqueado=0`, solicitar un retiro de 25 USDC. Verificar: sin refrescar, `disponible=25`, `bloqueado=25`, total constante `50`. | PASA | Vista at1005-09 USDC 50/0/50 (evidencia/AT-10-05-09-1.png). POST /api/v1/withdrawals body `{asset:USDC,amountMinUnit:25000000,address:0x70997970C51812dc3A010C7d01b50e0d17dc79C8}` → 202 PENDING. Sin recargar: USDC 25/25/50. evidencia/AT-10-05-09-2.png |
| AT-10-05-10 | Bloquear el GET del snapshot de balances y abrir la vista. Verificar: mensaje de error con opción de reintentar; NO se muestran los activos en `0` como si fueran reales. | PASA | Equiv. request blocking: Playwright route abort de GET **/api/v1/balances y abrir /portfolio. UI: `NETWORK_ERROR: No se pudo conectar` + botón Reintentar; sin grilla de balances; no se renderizan ETH/USDC en 0. evidencia/AT-10-05-10-1.png |
