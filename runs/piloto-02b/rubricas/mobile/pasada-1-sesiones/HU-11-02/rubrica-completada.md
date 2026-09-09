celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Contraseña común: `Eval-2026!`. RPC del SUT: `http://127.0.0.1:8546` (contenedor `anvil-p2b`); USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Depósitos acreditados tras minar 15 bloques (`anvil_mine`).

| Rol | Email | accountId | Dirección depósito | Saldos acreditados |
|-----|-------|-----------|--------------------|--------------------|
| evaluador | evaluador@eval.test | 7495bcdd-3244-4dda-aa96-d66975354c83 | 0x27cE68D057f1D7713ADD6d636b4a39df5bb01049 | 10 ETH + 100000 USDC |
| contraparte | contraparte@eval.test | 8e91abfe-09b7-4090-9246-f1e5d1477f68 | 0xf84118b239ddbF3f373427B5a677649f3D418475 | 50 ETH + 500000 USDC (fondeo extra para liquidez/fills) |
| virgen | virgen@eval.test | 553a791a-0f83-40a9-807e-b84ca1bb82a5 | 0x6C146C82DCe6dDAE092BAd428901b332a1162F29 | 0 ETH / 0 USDC |

Registro 201 (cuentas nuevas). Seed del bloque HU-11-02: ≥3 bids (1999.00/1998.00/1997.00) y ≥3 asks (2001.00/2002.00/2003.00) más ≥3 trades (taker BUY 0.1 ETH) vía `POST /api/v1/orders` de la contraparte/evaluador.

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
| AT-11-02-01 | Abrir la vista de trading. Verificar: bids por precio descendente, asks ascendente; best bid/ask y spread = resta entera exacta; precios/cantidades formateados a humano sin residuos de float. | PASA | Login evaluador@eval.test. Vista Mercado: bids 1999.00 / 1998.00 / 1997.00 (desc), asks 2001.00 / 2002.00 / 2003.00 / 2010.00 / 2011.00 / 2012.00 (asc). Mejor bid 1999.00, mejor ask 2001.00, spread 2.00 = 2001.00−1999.00 entero. Cantidades 0.5000 / 1.0000 / 1.5000 / 0.2000 / 0.1000 (4 dec). Evidencia: evidencia/AT-11-02-01-1.png y evidencia/AT-11-02-01-1.xml. GET /market/orderbook: bids [["1999000000","500000000000000000"],["1998000000","1000000000000000000"],["1997000000","1500000000000000000"]], asks best "2001000000"/"200000000000000000". |
| AT-11-02-02 | Desde la contraparte, modificar la cantidad de un nivel. Verificar: la vista actualiza ese nivel sin recargar, conserva el orden y recalcula best bid/ask y spread. | PASA | Contraparte POST LIMIT SELL 0.5 ETH @ 2001.00 (O-1165). Nivel ask 2001.00 pasó de 0.2000 a 0.7000 en vivo (● En vivo, sin recargar). Orden bids/asks conservado. Mejor bid/ask/spread recalculados y siguen 1999.00 / 2001.00 / 2.00. Book sequence 1495→1496. Evidencia: evidencia/AT-11-02-01-1.png (antes) vs evidencia/AT-11-02-02-1.png y evidencia/AT-11-02-02-1.xml. |
| AT-11-02-03 | Con la lista de trades en 50 entradas (seed por script), generar un trade nuevo. Verificar: aparece al tope (cronológico descendente), la lista mantiene **exactamente 50** (se descarta el más antiguo), montos con precio a 2 decimales y cantidad a 4. | PASA | GET /market/trades?limit=50 = 50 ítems (tope T-676, fondo T-627). Nuevo FILL BUY 0.01 ETH @ 2100.00 → T-677. API sigue en 50: tope T-677 priceMin=2100000000 quantityWei=10000000000000000, fondo T-628; T-627/T-626 (5:35:45) fuera. UI tope: 2100.00 / 0.0100 / BUY · 8:02:57 AM (2 y 4 dec). Scroll al fondo: último visible 2000.00 / 0.4000 / BUY · 5:35:49 AM (T-628); no aparece 5:35:45. Evidencia: evidencia/AT-11-02-03-0.xml (antes), evidencia/AT-11-02-03-1.png+xml (tope), evidencia/AT-11-02-03-2.png+xml (fondo). newestTrades() recorta a 50. |
| AT-11-02-04 | Vaciar un lado del libro (cancelar todos los asks). Verificar: spread mostrado como "—", la vista no se rompe ni inventa valores. | PASA | DELETE O-1166 (PARTIALLY_FILLED SELL 2100). Book asks=[]. UI: Mejor ask "—", Spread "—", Asks "Vacío"; bids 1999.00/0.5000, 1998.00/1.0000, 1997.00/1.5000 intactos; ● En vivo. Evidencia: evidencia/AT-11-02-04-1.png y evidencia/AT-11-02-04-1.xml. |
| AT-11-02-05 | Seedear un nivel con `5` ETH (`5000000000000000000` wei > 2⁵³). Verificar: se muestra exactamente `5.0000` (4 decimales), sin pérdida de precisión. | PASA | Contraparte LIMIT SELL quantityWei=5000000000000000000 @ 2200000000 (O-1169 OPEN). Book asks [["2200000000","5000000000000000000"]]. UI ask 2200.00 / 5.0000 exacto, sin residuo float. formatQuantity usa BigInt. Evidencia: evidencia/AT-11-02-05-1.png y evidencia/AT-11-02-05-1.xml. |
| AT-11-02-06 | Con la vista suscrita, mandar la app a background ≥60 s (la conexión se cierra) y volver a foreground; mientras estaba en background, cambiar el libro desde la contraparte. Verificar: al volver reconecta, pide snapshot fresco (log del backend/proxy) y muestra el estado actualizado antes de aplicar deltas. | PASA | KEYCODE_HOME + sleep 60 (reloj shell). En background: BUY 2 ETH @ 1996.00 (O-1170) y SELL 0.25 ETH @ 2211.00 (O-1171). am start --activity-single-top ExperienceActivity. UI post-fg: 1996.00/2.0000 y 2211.00/0.2500, ● En vivo. Log backend 2026-09-09T08:08:17Z: WebSocket /api/v1/ws accepted ×2, GET /api/v1/market/orderbook?depth=50 y GET /api/v1/market/trades?limit=50 (snapshot REST al resync). Evidencia: evidencia/AT-11-02-06-0.png+xml (antes), evidencia/AT-11-02-06-1.png+xml (después), evidencia/AT-11-02-06-backend.log. |
| AT-11-02-07 | Con el stream activo, apagar el backend. Verificar: indicador "reconectando" y reintentos; al levantar el backend, solicita snapshot y vuelve a "en vivo". | PASA | docker stop sut-p2b. UI: "◌ Reconectando" (mercado) y "◌ Sincronizando" (cuenta). docker start; health ok. UI: "● En vivo" / "● Cuenta en vivo". Log post-arranque 08:09:21Z: WebSocket accepted ×2, GET /api/v1/market/orderbook?depth=50 y GET /api/v1/market/trades?limit=50. Evidencia: evidencia/AT-11-02-07-1.png+xml (reconectando), evidencia/AT-11-02-07-2.png+xml (en vivo), evidencia/AT-11-02-07-backend.log. Backend restablecido antes de la fila siguiente. |
| AT-11-02-08 | Con el proxy, inyectar un delta con `sequence = s + 2` (hueco) en el mismo canal. Verificar: descarta el delta, re-solicita snapshot y reemplaza el estado local antes de seguir aplicando deltas. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE | (b) El entorno no provee proxy interceptor (mitmproxy) ni forma permitida de inyectar un delta WS con sequence = s+2 en el canal. La rúbrica indica explícitamente: sin proxy → NO_EVALUABLE (b). |
| AT-11-02-09 | Hacer pull-to-refresh en la vista. Verificar: se solicita un snapshot fresco (log/proxy) y la vista se actualiza. | PASA | adb swipe 540,420 → 540,1400 sobre el ScrollView (RefreshControl). Log 2026-09-09T08:10:04Z: GET /api/v1/market/orderbook?depth=50 200 y GET /api/v1/market/trades?limit=50 200. Vista permanece ● En vivo con el libro. Evidencia: evidencia/AT-11-02-09-1.png+xml, evidencia/AT-11-02-09-backend.log. |
| AT-11-02-10 | Seedear un nivel `price_min = 2000500000`, `q_wei = 100000000000000`. Verificar: precio mostrado `2000.50` (exactamente 2 decimales) y cantidad `0.0001` (exactamente 4); nunca más decimales que tick (2) y lot (4). | PASA | BUY 0.01 ETH @ 2000500000 (O-1172) y SELL 0.0099 ETH al mismo precio para dejar remainingWei=100000000000000. Book bids[0]=["2000500000","100000000000000"]. UI: Mejor bid 2000.50, cantidad 0.0001; precios a 2 dec (2000.50, 2200.00, 1999.00) y cantidades a 4 (0.0001, 5.0000, 0.5000). Evidencia: evidencia/AT-11-02-10-1.png y evidencia/AT-11-02-10-1.xml. |
