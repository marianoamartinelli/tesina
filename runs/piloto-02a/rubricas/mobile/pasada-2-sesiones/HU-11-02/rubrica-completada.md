celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Cuentas ya existentes (sesión anterior); login con `Eval-2026!` (el registro respondió que el email existe). Saldos verificados por `GET /api/v1/balances` al inicio del bloque; no se fondeó on-chain (los saldos ya cubrían el seed):

- **evaluador@eval.test** (accountId `8dd0f4a0-b1f4-424b-abcd-8f18ab85e454`): ETH total `9949960200000000000` wei (disponible `9939960200000000000` + bloqueado `10000000000000000`); USDC total `100276610450` (disponible `100232637950` + bloqueado `43972500`).
- **contraparte@eval.test** (accountId `a65f9784-b609-49f9-af7c-cbb9b1394f64`): ETH `10049765000000000000` disponible; USDC `99723221985` disponible.
- **virgen@eval.test** (accountId `53c5b9c8-51d4-41b2-8b7e-97720d0c6c42`): ETH 0 / USDC 0 (sin fondeo).

Seed del bloque HU-11-02 (API pública `POST /api/v1/orders`): ≥3 bids (2000.50 / 2000.00 / 1998.00 / 1997.00) y ≥3 asks (2001.00 / 2002.00 / 2003.00); `GET /market/trades?limit=50` ya traía 50 trades públicos (T-735…T-686).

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

## HU-11-02 — Vista de trading

Seed previo del bloque: igual que en la rúbrica web (≥3 niveles por lado, ≥3 trades).

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-11-02-01 | Abrir la vista de trading. Verificar: bids por precio descendente, asks ascendente; best bid/ask y spread = resta entera exacta; precios/cantidades formateados a humano sin residuos de float. | PASA | Login evaluador@eval.test; tab Trading connection=en vivo. Asks 2001.00, 2002.00, 2003.00, 5500.00 (asc); bids 2000.50, 2000.00, 1998.00, 1997.00, 1000.00 (desc). best-bid=2000.50, best-ask=2001.00, spread=0.50 (= 2001000000−2000500000 en priceMin). Precios 2 dec y qty 4 dec (p.ej. 0.0100 / 0.0200 / 0.0300 / 0.0050). Snapshot REST evidencia/AT-11-02-01-orderbook.json. Captura+dump: evidencia/AT-11-02-01-1.png, evidencia/AT-11-02-01-1.xml, evidencia/AT-11-02-01-1.txt. |
| AT-11-02-02 | Desde la contraparte, modificar la cantidad de un nivel. Verificar: la vista actualiza ese nivel sin recargar, conserva el orden y recalcula best bid/ask y spread. | PASA | Sin recargar: SELL extra 0.0100 @ 2002.00 (contraparte) → ask-qty-1 0.0200→0.0300; orden 2001/2002/2003/5500 y bids intactos; spread siguió 0.50. Luego BUY 0.0050 @ 2000.60 (contraparte) → best-bid 2000.50→2000.60, spread 0.50→0.40 (2001.00−2000.60), bids reordenados 2000.60, 2000.50, 2000.00. connection=en vivo. evidencia/AT-11-02-02-1.png (antes), evidencia/AT-11-02-02-2.png (qty), evidencia/AT-11-02-02-3.png (spread), dumps evidencia/AT-11-02-02-before.txt, evidencia/AT-11-02-02-after.txt, evidencia/AT-11-02-02-after-spread.txt. |
| AT-11-02-03 | Con la lista de trades en 50 entradas (seed por script), generar un trade nuevo. Verificar: aparece al tope (cronológico descendente), la lista mantiene **exactamente 50** (se descarta el más antiguo), montos con precio a 2 decimales y cantidad a 4. | PASA | GET /market/trades ya traía 50 (tope T-735, más antiguo T-686). BUY 0.0050 @ 2001.00 (evaluador) FILLED → T-736. API sigue en 50: tope T-736 priceMin 2001000000 / quantityWei 5000000000000000 taker BUY 15:56:30Z; T-686 sale, nuevo más antiguo T-687. UI tope: trade-price-0=2001.00, trade-qty-0=0.0050, Compra, 15:56:30. Scroll: índices 0..49 (count=50, max=49, no hay trade-row-50). evidencia/AT-11-02-03-1.png, evidencia/AT-11-02-03-2.png, evidencia/AT-11-02-03-trades-before.json, evidencia/AT-11-02-03-trades-after.json, evidencia/AT-11-02-03-count.txt, evidencia/AT-11-02-03-top.txt, evidencia/AT-11-02-03-bottom.txt. |
| AT-11-02-04 | Vaciar un lado del libro (cancelar todos los asks). Verificar: spread mostrado como "—", la vista no se rompe ni inventa valores. | PASA | Cancel OPEN/PF SELL de evaluador (5500.00) y contraparte (2001/2002/2003). REST asks=[]. UI: asks-empty="Sin asks", spread="—", best-ask="—", best-bid=2000.60 y bids visibles; connection=en vivo. evidencia/AT-11-02-04-1.png, evidencia/AT-11-02-04-1.xml, evidencia/AT-11-02-04-1.txt, evidencia/AT-11-02-04-orderbook.json. |
| AT-11-02-05 | Seedear un nivel con `5` ETH (`5000000000000000000` wei > 2⁵³). Verificar: se muestra exactamente `5.0000` (4 decimales), sin pérdida de precisión. | PASA | SELL contraparte quantityWei=5000000000000000000 @ 2010.00 (OPEN). REST asks[0]=["2010000000","5000000000000000000"]. UI ask-price-0=2010.00, ask-qty-0=5.0000, ask-cumulative-0=5.0000 (no 4.999… ni notación científica). evidencia/AT-11-02-05-1.png, evidencia/AT-11-02-05-1.xml, evidencia/AT-11-02-05-1.txt, evidencia/AT-11-02-05-orderbook.json. |
| AT-11-02-06 | Con la vista suscrita, mandar la app a background ≥60 s (la conexión se cierra) y volver a foreground; mientras estaba en background, cambiar el libro desde la contraparte. Verificar: al volver reconecta, pide snapshot fresco (log del backend/proxy) y muestra el estado actualizado antes de aplicar deltas. | PASA | KEYCODE_HOME; sleep 60 reales (15:59:14.919Z–16:00:15.260Z, evidencia/AT-11-02-06-times.txt); launcher en foco (evidencia/AT-11-02-06-focus-bg.txt). En background: SELL 0.0200 @ 2020.00 (evidencia/AT-11-02-06-book-while-bg.json). am start ExperienceActivity. UI: ask-price-1=2020.00 qty 0.0200 (antes no estaba) y connection=en vivo. Log backend host=10.0.2.2: GET /api/v1/ws, GET /market/trades y GET /market/orderbook?depth=50 a 16:00:15.46–.89Z (req-12t/12u/12v); sin requests del emulador durante el sleep. evidencia/AT-11-02-06-1.png, evidencia/AT-11-02-06-2.png, evidencia/AT-11-02-06-backend-log.txt, evidencia/AT-11-02-06-after.txt. |
| AT-11-02-07 | Con el stream activo, apagar el backend. Verificar: indicador "reconectando" y reintentos; al levantar el backend, solicita snapshot y vuelve a "en vivo". | PASA | `docker stop sut-p2a`: connection-status="reconectando" (content-desc Estado de conexión: reconectando). `docker start sut-p2a` (health ok). UI vuelve a "en vivo" con el libro (ask 2010.00 / 5.0000). Log: GET /api/v1/ws, GET /market/orderbook?depth=50 y GET /market/trades?limit=50 desde 10.0.2.2 (req-2/req-3/req-4, pid nuevo). Corte anotado: backend detenido y re-levantado entre filas; red del emulador no se tocó. evidencia/AT-11-02-07-1.png, evidencia/AT-11-02-07-2.png, evidencia/AT-11-02-07-reconnecting.txt, evidencia/AT-11-02-07-after.txt, evidencia/AT-11-02-07-backend-log.txt. |
| AT-11-02-08 | Con el proxy, inyectar un delta con `sequence = s + 2` (hueco) en el mismo canal. Verificar: descarta el delta, re-solicita snapshot y reemplaza el estado local antes de seguir aplicando deltas. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE | (b) No hay proxy interceptor (mitmproxy) en el entorno: `CMD_LOG_BACKEND` vacío y ningún listener mitm. Sin MITM no se puede inyectar un `update` con `sequence = s+2` en el mismo canal WS de la app. La fila prescribe "Sin proxy → NO_EVALUABLE (b)". evidencia/AT-11-02-08-no-proxy.txt. |
| AT-11-02-09 | Hacer pull-to-refresh en la vista. Verificar: se solicita un snapshot fresco (log/proxy) y la vista se actualiza. | PASA | `adb input swipe 540 700 540 1600 600` sobre el ScrollView (RefreshControl) a 16:02:18Z. Inmediatamente: GET /api/v1/market/trades?limit=50 y GET /api/v1/market/orderbook?depth=50 host=10.0.2.2:3303 a 16:02:19.126Z/128Z (req-5/req-6). Vista permanece en vivo con el libro. evidencia/AT-11-02-09-1.png, evidencia/AT-11-02-09-1.xml, evidencia/AT-11-02-09-1.txt, evidencia/AT-11-02-09-backend-log.txt. |
| AT-11-02-10 | Seedear un nivel `price_min = 2000500000`, `q_wei = 100000000000000`. Verificar: precio mostrado `2000.50` (exactamente 2 decimales) y cantidad `0.0001` (exactamente 4); nunca más decimales que tick (2) y lot (4). | PASA | Nivel resting vía fill parcial (min notional): REST bids[0]=["2000500000","100000000000000"]. UI bid-price-0=2000.50, bid-qty-0=0.0001, bid-cumulative-0=0.0001, best-bid=2000.50 (2 y 4 decimales, sin extra 2000.500 ni 0.00010). evidencia/AT-11-02-10-1.png, evidencia/AT-11-02-10-1.xml, evidencia/AT-11-02-10-1.txt, evidencia/AT-11-02-10-orderbook.json. |

