celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1): los tres usuarios ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS`). Login con `Eval-2026!` en `POST /api/v1/auth/login` (200, campo `token`). Saldos al inicio de la sesión: `eval-web@test.local` total ≈10.60 ETH / 99997 USDC; `contraparte@test.local` total ≈10.01 ETH / 102104 USDC; `vacio-web@test.local` 0/0. No hizo falta fondeo on-chain. Se cancelaron órdenes residuales (`DELETE /api/v1/orders/{id}`) y se seedeó el libro vía API de la contraparte: bids 2000.00/1999.50/1999.00 y asks 2000.50/2001.00/2001.50 (0.2 ETH c/u); tres `MARKET BUY` de 0.01 ETH del evaluador generaron T-704..T-706. Navegador automatizado Playwright contra `WEB_URL=http://127.0.0.1:4303`; API `EXCHANGE_API_URL=http://127.0.0.1:3303`.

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
| AT-10-02-01 | Abrir la vista de trading con el libro seedeado. Verificar: bids ordenados por precio **descendente**, asks **ascendente**, lista de trades con el más reciente primero, y best bid/ask coinciden con la primera fila de cada lado. | PASA | Playwright: login `eval-web@test.local` → `/trading`, status En vivo. Bids 2000.00 / 1999.50 / 1999.00 (desc); asks 2000.50 / 2001.00 / 2001.50 (asc). Mejor bid 2000.00 y mejor ask 2000.50 coinciden con la 1ª fila de cada lado. Primer trade T-706 2000.50 12:23:53. evidencia/AT-10-02-01-1.png |
| AT-10-02-02 | Con la vista abierta, desde la contraparte agregar/modificar/cancelar un nivel. Verificar: el libro refleja el cambio sin recargar, mantiene el ordenamiento y recalcula top of book y spread. | PASA | Sin recargar (`url` sigue `/trading`). Contraparte `POST /orders` BUY LIMIT 2000.25 0.1 ETH: UI pasa a mejor bid 2000.25 y spread 0.25 (antes 0.50). Luego +0.05 ETH al mismo nivel (0.1→0.15) y `DELETE` del ask 2001.50: asks quedan 2000.50 / 2001.00, bids siguen desc. evidencia/AT-10-02-02-1.png, AT-10-02-02-2.png |
| AT-10-02-03 | Generar ≥50 trades (script contra la API con la contraparte) y, con la lista llena, generar uno más. Verificar: se inserta como primer elemento y la lista mantiene **exactamente 50** filas (contar en el DOM), descartando el más antiguo. | PASA | DOM `[data-testid=trade-row]`: 50 filas, primero T-706, último T-657. `POST /orders` MARKET BUY 0.01 ETH del evaluador → T-707. Tras el WS: count=50, firstId=T-707, lastId=T-658, T-657 ausente. evidencia/AT-10-02-03-1.png |
| AT-10-02-04 | Dejar `best_bid = 2000.00` y `best_ask = 2000.50`. Verificar: spread mostrado exactamente `0.50` USDC (resta entera 500000 USDC-min desplazada), sin residuos de float. | PASA | Tras cancelar el bid 2000.25: mejor bid 2000.00, mejor ask 2000.50, spread texto `0.50`, atributo `data-spread-min="500000"` (2000500000−2000000000). HTML: `<strong data-testid="spread" data-spread-min="500000">0.50</strong>`. evidencia/AT-10-02-04-1.png |
| AT-10-02-05 | Cancelar todas las órdenes de venta (lado ask vacío). Verificar: el lado ask se muestra vacío (sin filas inventadas) y el spread como "—". | PASA | Contraparte `DELETE` de todas las SELL. REST `asks: []`. UI: askRows=0, texto "Sin órdenes en este lado", mejor ask "—", spread "—". Bids intactos (3 filas). evidencia/AT-10-02-05-1.png |
| AT-10-02-06 | Seedear un nivel con cantidad `1.5` ETH y otro con `0.1` ETH. Verificar: se muestran exactamente `1.5` y `0.1` (ni `1.4999…8` ni `0.1000…5` ni otra aproximación). | PASA | Contraparte SELL 1.5 ETH @ 2001.00 (`quantityWei=1500000000000000000`) y 0.1 ETH @ 2002.00 (`100000000000000000`). Celdas de cantidad exactamente `1.5` y `0.1`. evidencia/AT-10-02-06-1.png |
| AT-10-02-07 | Con el proxy, inyectar un update WS que deje `best_ask < best_bid` (libro cruzado). Verificar: el cliente NO aplica el update, muestra "desactualizado" y solicita snapshot fresco (Network) antes de volver a "en vivo". Sin proxy viable → NO_EVALUABLE (b). | PASA | Playwright `page.routeWebSocket` (equiv. proxy interceptor) inyectó `update` orderbook `sequence=1570` con ask `1999000000` (1999.00 < bid 2000.00). Libro no cambió (asks siguen 2001.00/2002.00). Indicador "Desactualizado". Luego `GET /api/v1/market/orderbook?depth=50` y vuelve a "En vivo". evidencia/AT-10-02-07-1.png |
| AT-10-02-08 | Con el proxy, tras un update con `sequence = s`, inyectar uno con `sequence = s+2` (gap) y luego uno con `sequence ≤ s`. Verificar: el gap no se aplica y fuerza snapshot + reconstrucción; el duplicado se descarta sin aplicarse. Sin proxy → NO_EVALUABLE (b). | PASA | `s=1569`. Inyectado `sequence=1571` con ask distintivo 5000.00: no se aplicó (`has5000=false`), "Desactualizado", `GET /api/v1/market/orderbook?depth=50`. Luego `sequence=1569` con bid 1000.00: no se aplicó (`has1000=false`). Reconstrucción al snapshot original y "En vivo". evidencia/AT-10-02-08-1.png |
| AT-10-02-09 | Con la vista en vivo, matar la conexión WS (apagar backend o bloquear la URL del WS). Verificar: indicador "desactualizado" y reintentos; al restaurar, resuscribe, pide snapshot fresco (Network) y recién entonces vuelve a "en vivo". | PASA | Cierre de los sockets WS vía el intercept Playwright (equiv. matar la URL WS). Mid: "Desactualizado". Reintento: c2s `subscribe` orderbook+trades; Network `GET /api/v1/market/orderbook?depth=50` y `GET /api/v1/market/trades?limit=50`; después "En vivo". evidencia/AT-10-02-09-1.png |
| AT-10-02-10 | Bloquear la URL REST del snapshot (DevTools → request blocking) y abrir la vista. Verificar: mensaje de error no técnico con opción de reintentar; NO se muestra un orderbook vacío como si fuera el estado real. | PASA | Playwright `page.route` abort de `GET /api/v1/market/orderbook` y `/market/trades` (equiv. request blocking) al recargar `/trading`. UI: "No se pudo conectar, reintentá" + botón Reintentar; "No podemos mostrar el estado del mercado en este momento."; `hasOrderbook=false` (no hay tablas vacías). evidencia/AT-10-02-10-1.png |
| AT-10-02-11 | Generar (contraparte) un trade a `2000.00`, luego uno a `2000.50`, luego uno a `2000.00`. Verificar: el header muestra `lastPrice` 2000.50 con indicador **verde** tras el segundo, **rojo** al tercero; el primer elemento de la lista coincide con el `lastPrice` del header. | PASA | T-708 SELL @ 2000.00; T-709 BUY @ 2000.50: header `2000.50`, `data-direction=up`, clase `price-up`, color `rgb(110, 231, 168)`; 1ª fila `2000.50`. T-710 SELL @ 2000.00: header `2000.00`, `data-direction=down`, clase `price-down`, color `rgb(255, 107, 107)`; 1ª fila coincide. evidencia/AT-10-02-11-1.png, AT-10-02-11-2.png |
