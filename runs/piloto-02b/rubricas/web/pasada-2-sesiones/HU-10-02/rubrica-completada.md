```
celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09
```

## Procedimiento de datos de prueba (regla 3.1)

- `POST /api/v1/auth/register` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` respondió **409** `EMAIL_ALREADY_EXISTS` (usuarios creados por una sesión anterior). Login con password `Eval-2026!` → **200** `{token, expiresAt}`.
- Saldos al inicio (GET `/api/v1/balances`): eval-web ETH `11024099720000000000` (~11.02) y USDC `100000000000` (100000 USDC); contraparte ETH `19558155800000000000` available + `10000000000000000` locked y USDC `203027134159`; vacio-web ETH/USDC `0`. No se fondeó on-chain (fondos ≥ 10 ETH / 100000 USDC ya acreditados).
- Seed del bloque HU-10-02 vía API de la contraparte: LIMIT BUY 1 ETH @ 2000.00 / 1999.50 / 1999.00 y LIMIT SELL 1 ETH @ 2000.50 / 2001.00 / 2001.50; tres fills taker BUY de 0.01 ETH (T-689..T-691) contra el ask 2000.50. Quedaron niveles residuales de sesiones previas (bids 1998–1800, asks 3000/8100) que no invalidan el seed (≥3 por lado).
- Contraparte operada por llamadas HTTP a la API pública (nunca desde la sesión del evaluador). Navegador automatizado: Playwright MCP. Equivalencia proxy: `page.routeWebSocket` sobre `ws://127.0.0.1:3302/api/v1/ws`. Equivalencia request blocking: `page.route` abort de `GET /api/v1/market/orderbook`.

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

## HU-10-02 — Vista de trading

Seed previo del bloque: con la contraparte, poblar el libro con ≥3 niveles por lado
(p. ej. bids 2000.00/1999.50/1999.00; asks 2000.50/2001.00/2001.50) y generar ≥3 trades.

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-02-01 | Abrir la vista de trading con el libro seedeado. Verificar: bids ordenados por precio **descendente**, asks **ascendente**, lista de trades con el más reciente primero, y best bid/ask coinciden con la primera fila de cada lado. | PASA | Playwright: POST `/api/v1/auth/login` 200; GET `/api/v1/market/orderbook?depth=50` 200 sequence=1667 bids `[2000000000,1999500000,1999000000,…]` asks `[2000500000,2001000000,2001500000,…]`. UI `/trading` «En vivo»: bids 2000.00, 1999.50, 1999.00… (desc); asks 2000.50, 2001.00, 2001.50… (asc); Mejor bid 2000.00 = 1ª fila bid; Mejor ask 2000.50 = 1ª fila ask; trades T-691/T-690/T-689 2000.50 primero. evidencia/AT-10-02-01-1.png |
| AT-10-02-02 | Con la vista abierta, desde la contraparte agregar/modificar/cancelar un nivel. Verificar: el libro refleja el cambio sin recargar, mantiene el ordenamiento y recalcula top of book y spread. | PASA | Sin recargar. Contraparte POST `/orders` O-1269 BUY 0.5 @ 2000250000 → UI Mejor bid 2000.25, Spread 0.25, 1ª fila bid 2000.25 0.5 (evidencia/AT-10-02-02-1.png). POST O-1270 +0.25 @ mismo precio → cantidad 0.75. DELETE O-1270 y O-1269 200 CANCELLED → desaparece 2000.25, Mejor bid 2000.00, Spread 0.50, orden bids/asks intacto (evidencia/AT-10-02-02-2.png). Indicador «En vivo». |
| AT-10-02-03 | Generar ≥50 trades (script contra la API con la contraparte) y, con la lista llena, generar uno más. Verificar: se inserta como primer elemento y la lista mantiene **exactamente 50** filas (contar en el DOM), descartando el más antiguo. | PASA | DOM `.trades-panel .table-row` = 50; primero `2000.50 0.01 BUY 6:29:43 AM`, último `2000.00 0.01 BUY 3:01:14 AM`. Contraparte SELL + eval BUY 0.005 @ 2000400000 → T-692. Tras WS: count=50, primero `2000.40 0.005 BUY 6:31:34 AM`, segundo el 2000.50 previo, último ahora `2000.00 0.01 SELL 3:01:22 AM` (el más antiguo se descartó). evidencia/AT-10-02-03-1.png |
| AT-10-02-04 | Dejar `best_bid = 2000.00` y `best_ask = 2000.50`. Verificar: spread mostrado exactamente `0.50` USDC (resta entera 500000 USDC-min desplazada), sin residuos de float. | PASA | Snapshot REST bids[0]=`2000000000` asks[0]=`2000500000`. UI top-book: Mejor bid 2000.00, Mejor ask 2000.50, Spread exactamente `0.50` (no 0.4999… ni 0.5000001). 2000500000−2000000000=500000 USDC-min → 0.50. evidencia/AT-10-02-04-1.png |
| AT-10-02-05 | Cancelar todas las órdenes de venta (lado ask vacío). Verificar: el lado ask se muestra vacío (sin filas inventadas) y el spread como "—". | PASA | DELETE sells de contraparte (O-1260..O-1267) + BUY eval O-1273 FILLED contra ask residual 8100000000. GET orderbook asks=`[]`. UI: Asks 0 filas + «Sin niveles»; Spread `—`; Mejor ask `—`; bids siguen (2000.00…). evidencia/AT-10-02-05-1.png |
| AT-10-02-06 | Seedear un nivel con cantidad `1.5` ETH y otro con `0.1` ETH. Verificar: se muestran exactamente `1.5` y `0.1` (ni `1.4999…8` ni `0.1000…5` ni otra aproximación). | PASA | Contraparte POST SELL `quantityWei=1500000000000000000` @ 2002000000 (O-1274) y `100000000000000000` @ 2003000000 (O-1275). DOM asks: precio 2002.00 qty exactamente `1.5`; 2003.00 qty exactamente `0.1`. evidencia/AT-10-02-06-1.png |
| AT-10-02-07 | Con el proxy, inyectar un update WS que deje `best_ask < best_bid` (libro cruzado). Verificar: el cliente NO aplica el update, muestra "desactualizado" y solicita snapshot fresco (Network) antes de volver a "en vivo". Sin proxy viable → NO_EVALUABLE (b). | PASA | Proxy Playwright `routeWebSocket` `/api/v1/ws` (equiv. interceptor). Libro vivo sequence=1682, bid 2000.00 / ask 2002.00. Inyectado `update` sequence=1683 asks=`[["1999000000","1000000000000000000"]]` (best_ask 1999&lt;best_bid). Asks UI no cambiaron (siguen 2002.00 1.5 / 2003.00 0.1). MutationObserver `.connection`: En vivo → Desactualizado → En vivo. Outbound WS `unsubscribe`+`subscribe` orderbook; inbound snapshot sequence=1682. evidencia/AT-10-02-07-1.png |
| AT-10-02-08 | Con el proxy, tras un update con `sequence = s`, inyectar uno con `sequence = s+2` (gap) y luego uno con `sequence ≤ s`. Verificar: el gap no se aplica y fuerza snapshot + reconstrucción; el duplicado se descarta sin aplicarse. Sin proxy → NO_EVALUABLE (b). | PASA | Mismo proxy WS; s=1682. Inyectado update sequence=1684 asks 2500.00 qty 9: no aparece 2500; status Desactualizado; outbound unsubscribe+subscribe; inbound snapshot 1682; vuelve En vivo con asks 2002/2003. Luego sequence=1682 asks 2600.00 qty 8: no aparece 2600, sin nuevo resubscribe. evidencia/AT-10-02-08-1.png |
| AT-10-02-09 | Con la vista en vivo, matar la conexión WS (apagar backend o bloquear la URL del WS). Verificar: indicador "desactualizado" y reintentos; al restaurar, resuscribe, pide snapshot fresco (Network) y recién entonces vuelve a "en vivo". | PASA | Playwright: close del WS ruteado (equiv. bloquear URL WS). Status pasa a Desactualizado. Reconnect: outbound `subscribe` orderbook depth=50 y trades; inbound subscribed+snapshot sequence=1682; fetch GET `/api/v1/market/orderbook?depth=50` 200 y GET `/api/v1/market/trades?limit=50` 200; después «En vivo». evidencia/AT-10-02-09-1.png |
| AT-10-02-10 | Bloquear la URL REST del snapshot (DevTools → request blocking) y abrir la vista. Verificar: mensaje de error no técnico con opción de reintentar; NO se muestra un orderbook vacío como si fuera el estado real. | PASA | Playwright `page.route` abort de `/api/v1/market/orderbook` (equiv. request blocking) + reload `/trading`. UI: error «No pudimos cargar el mercado. Intentá nuevamente.» + botón Reintentar; `hasBook=false` (no hay `.book-panel` ni lados vacíos como mercado). Status Desactualizado. evidencia/AT-10-02-10-1.png. Unroute + Reintentar restaura En vivo. |
| AT-10-02-11 | Generar (contraparte) un trade a `2000.00`, luego uno a `2000.50`, luego uno a `2000.00`. Verificar: el header muestra `lastPrice` 2000.50 con indicador **verde** tras el segundo, **rojo** al tercero; el primer elemento de la lista coincide con el `lastPrice` del header. | PASA | T-694 SELL 0.005 @ 2000000000; T-695 BUY 0.005 @ 2000500000 (maker contraparte O-1277); T-696 SELL 0.005 @ 2000000000. Tras T-695: header `2000.50 USDC ▲` class `last-price up` color rgb(104, 224, 190); 1ª fila lista `2000.50 0.005 BUY` (evidencia/AT-10-02-11-1.png). Tras T-696: `2000.00 USDC ▼` class `last-price down` color rgb(255, 130, 144); 1ª fila `2000.00 0.005 SELL` coincide con header (evidencia/AT-10-02-11-2.png). |
