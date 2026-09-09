celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3): usuarios ya existentes; login con contraseña `Eval-2026!` (el registro no fue necesario).
- evaluador@eval.test — ETH available 10566000100000000000 wei (~10.57 ETH) + locked 2000000000000000; USDC available 98886615082 (~98886 USDC). Dirección de depósito 0x27cE68D057f1D7713ADD6d636b4a39df5bb01049.
- contraparte@eval.test — ETH available 49486084000000000000 wei; USDC available 491076222840. Dirección 0xf84118b239ddbF3f373427B5a677649f3D418475. Operada por API para liquidez, fills y cambios de libro.
- virgen@eval.test — ETH 0; USDC 50000000. No se fondeó (no requerido en HU-11-02).
Seed del bloque: ≥3 niveles por lado y ≥3 trades (asks 2001/2002/2003 sembrados desde la contraparte; el libro ya tenía bids y el historial de trades ≥50).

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
| AT-11-02-01 | Abrir la vista de trading. Verificar: bids por precio descendente, asks ascendente; best bid/ask y spread = resta entera exacta; precios/cantidades formateados a humano sin residuos de float. | PASA | Captura evidencia/AT-11-02-01-1.png y dump evidencia/AT-11-02-01-1-dump.xml. Bids descendentes 1999.00, 1998.00, 1997.00, 1996.00, 1990.00, 1810.00, 1800.00, 10.00; asks ascendentes 2001.00, 2002.00, 2003.00. Mejor bid 1999.00, mejor ask 2001.00, spread 2.00 (resta entera 2001000000-1999000000=2000000). Precios a 2 decimales y cantidades a 4 (0.4840, 0.5000, 0.6000, 0.7000) sin residuos de float. Indicador ● En vivo. |
| AT-11-02-02 | Desde la contraparte, modificar la cantidad de un nivel. Verificar: la vista actualiza ese nivel sin recargar, conserva el orden y recalcula best bid/ask y spread. | PASA | Contraparte POST SELL +0.3000 ETH al nivel 2001.00 (O-1316). Sin recargar, 2001.00 pasó de 0.5000 a 0.8000. Orden asks 2001.00 / 2002.00 / 2003.00 conservado. Mejor bid/ask 1999.00/2001.00 y spread 2.00 recalculados. Captura evidencia/AT-11-02-02-1.png y dump evidencia/AT-11-02-02-1-dump.xml (comparar con evidencia/AT-11-02-01-1-dump.xml). |
| AT-11-02-03 | Con la lista de trades en 50 entradas (seed por script), generar un trade nuevo. Verificar: aparece al tope (cronológico descendente), la lista mantiene **exactamente 50** (se descarta el más antiguo), montos con precio a 2 decimales y cantidad a 4. | PASA | GET /market/trades?limit=50 devolvía 50 (T-703..T-654). LIMIT BUY 0.1111 ETH a 2001.00 (O-1317 FILLED → T-704). REST sigue en 50 (T-704..T-655); T-654 ausente. UI tope: 2001.00 / 0.1111 / BUY 10:56:47 (evidencia/AT-11-02-03-2.png, dump evidencia/AT-11-02-03-2-dump.xml). Al fondo desapareció 2002.50 6:40:08; último visible 2003.00 0.0100 6:40:08 (evidencia/AT-11-02-03-3.png). Precio 2 decimales, cantidad 4. |
| AT-11-02-04 | Vaciar un lado del libro (cancelar todos los asks). Verificar: spread mostrado como "—", la vista no se rompe ni inventa valores. | PASA | DELETE de las SELL abiertas de la contraparte (O-1313, O-1314, O-1315, O-1316). REST asks []. UI: Mejor ask "—", Spread "—", Asks "Vacío"; bids intactos; ● En vivo. evidencia/AT-11-02-04-1.png y dump evidencia/AT-11-02-04-1-dump.xml. |
| AT-11-02-05 | Seedear un nivel con `5` ETH (`5000000000000000000` wei > 2⁵³). Verificar: se muestra exactamente `5.0000` (4 decimales), sin pérdida de precisión. | PASA | SELL 5 ETH a 2010.00 (quantityWei 5000000000000000000, O-1318 OPEN). UI muestra ask 2010.00 con cantidad exactamente 5.0000. evidencia/AT-11-02-05-1.png y dump evidencia/AT-11-02-05-1-dump.xml. |
| AT-11-02-06 | Con la vista suscrita, mandar la app a background ≥60 s (la conexión se cierra) y volver a foreground; mientras estaba en background, cambiar el libro desde la contraparte. Verificar: al volver reconecta, pide snapshot fresco (log del backend/proxy) y muestra el estado actualizado antes de aplicar deltas. | PASA | KEYCODE_HOME; sleep 60 real (10:58:48–10:59:48 UTC). En background: O-1319 (+1 ETH a 2010, 5→6) y O-1320 (ask 2005.00 / 0.2500). am start ExperienceActivity. Log: GET /api/v1/market/orderbook?depth=50 y GET /api/v1/market/trades?limit=50 (evidencia/AT-11-02-06-backend.log). UI post-fg: 2005.00 0.2500, 2010.00 6.0000, spread 6.00, ● En vivo. evidencia/AT-11-02-06-2.png y dump evidencia/AT-11-02-06-2-dump.xml. |
| AT-11-02-07 | Con el stream activo, apagar el backend. Verificar: indicador "reconectando" y reintentos; al levantar el backend, solicita snapshot y vuelve a "en vivo". | PASA | docker stop sut-p2b: dump evidencia/AT-11-02-07-1-dump.xml muestra "◌ Reconectando" (Estado del mercado) y captura evidencia/AT-11-02-07-1.png. docker start: health ok; log GET /api/v1/market/orderbook?depth=50 y GET /api/v1/market/trades?limit=50 (evidencia/AT-11-02-07-backend.log). UI "● En vivo" evidencia/AT-11-02-07-3.png y dump evidencia/AT-11-02-07-3-dump.xml. |
| AT-11-02-08 | Con el proxy, inyectar un delta con `sequence = s + 2` (hueco) en el mismo canal. Verificar: descarta el delta, re-solicita snapshot y reemplaza el estado local antes de seguir aplicando deltas. Sin proxy → NO_EVALUABLE (b). | NO_EVALUABLE (b) | No hay proxy interceptor en el entorno (mitmproxy/mitmdump ausentes; CMD_LOG_BACKEND no inyecta frames WS). La fila indica explícitamente: sin proxy → NO_EVALUABLE (b). No es provocable inyectar un delta con sequence = s+2 en el canal de la app. |
| AT-11-02-09 | Hacer pull-to-refresh en la vista. Verificar: se solicita un snapshot fresco (log/proxy) y la vista se actualiza. | PASA | input swipe pull-to-refresh. Log inmediato: GET /api/v1/market/orderbook?depth=50 y GET /api/v1/market/trades?limit=50 (evidencia/AT-11-02-09-backend.log). Vista con asks 2005.00 / 2010.00 / 2020.00 0.1234 y ● En vivo. evidencia/AT-11-02-09-1.png y dump evidencia/AT-11-02-09-1-dump.xml. |
| AT-11-02-10 | Seedear un nivel `price_min = 2000500000`, `q_wei = 100000000000000`. Verificar: precio mostrado `2000.50` (exactamente 2 decimales) y cantidad `0.0001` (exactamente 4); nunca más decimales que tick (2) y lot (4). | PASA | REST ask [["2000500000","100000000000000"]] (rest O-1322 0.0051 ETH, take O-1323 0.0050). UI: precio 2000.50 y cantidad 0.0001, sin decimales extra. evidencia/AT-11-02-10-1.png y dump evidencia/AT-11-02-10-1-dump.xml. |
