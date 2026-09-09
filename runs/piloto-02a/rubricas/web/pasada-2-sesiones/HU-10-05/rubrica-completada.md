```
celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09
```

## Procedimiento de datos de prueba (regla 3.1)

- `POST /api/v1/auth/register` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` respondió `EMAIL_ALREADY_EXISTS` (sesión anterior). Login con `Eval-2026!` OK.
- Saldos iniciales vía `GET /api/v1/balances`: eval-web ETH `10148344200000000000` / USDC `101060388440` (ambos `locked=0`); contraparte ETH `11459340000000000000` / USDC `101101563864`; vacio-web todo `0`. No hizo falta re-fondear el seed de 10 ETH / 100000 USDC.
- RPC de esta celda: `anvil-p2a` en `http://127.0.0.1:8547` (no `EVAL_RPC_URL`; `entorno.env` apunta a 8545, que es otro anvil). USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Fondeo: `eth_sendTransaction` / `mint(address,uint256)` a la dirección de `GET /deposit-address`, luego `anvil_mine` 12 bloques.
- Cuentas auxiliares (montos exactos de los AT): `eval-at0503@test.local` 20 USDC; `eval-at0504@test.local` 2000.50 USDC; `eval-at0509@test.local` 50 USDC (+0.01 ETH para gas de retiro). Contraseña `Eval-2026!`.
- Herramientas: navegador Playwright (MCP) + script auxiliar contra la API pública. Equivalencias: `page.route.abort` = request blocking; inyección `WebSocket.onmessage` = proxy interceptor.

---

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
| AT-10-05-01 | Abrir la vista de balances con fondos seedeados. Verificar: ETH y USDC con disponible/bloqueado/total, formateados exactos (ETH 18 dec, USDC 6 dec). | PASA | GET `/api/v1/balances` 200 `[{"asset":"ETH","available":"10148344200000000000","locked":"0","total":"10148344200000000000"},{"asset":"USDC","available":"101060388440","locked":"0","total":"101060388440"}]`. Vista `/balances` (eval-web, En vivo): ETH disp/bloq/total `10.148344200000000000` / `0.000000000000000000` / `10.148344200000000000` (18 dec); USDC `101060.388440` / `0.000000` / `101060.388440` (6 dec). evidencia/AT-10-05-01-1.png. Playwright. |
| AT-10-05-02 | Llevar USDC a `disponible = 5` y `bloqueado = 10` (colocando una orden que bloquee 10 USDC). Verificar: total mostrado exactamente `15` USDC y, si la API envía `total`, coincide con la suma. | PASA | Tras drenar USDC a 15 y `POST /api/v1/orders` BUY LIMIT 0.01 ETH @1000 (201 OPEN, notional 10 USDC): API `USDC available=5000000 locked=10000000 total=15000000` (suma=total). Pantalla: USDC `5.000000` / `10.000000` / `15.000000`. evidencia/AT-10-05-02-1.png. |
| AT-10-05-03 | Con la vista abierta y USDC `disponible=20 / bloqueado=0`, colocar (otra pestaña, misma cuenta) una orden que bloquee 10 USDC. Verificar: sin recargar, `disponible=10`, `bloqueado=10`, total constante `20`. | PASA | eval-at0503, vista abierta En vivo: USDC `20.000000`/`0.000000`/`20.000000` (evidencia/AT-10-05-03-1.png). Orden vía API (misma cuenta, sin recargar): BUY LIMIT 0.01@1000 201 OPEN. UI: USDC `10.000000`/`10.000000`/`20.000000`, total constante, En vivo. evidencia/AT-10-05-03-2.png. |
| AT-10-05-04 | Partiendo de USDC `bloqueado=2000.50 / disponible=0` y ETH `disponible=0`, ejecutar como **taker** la compra de 1 ETH @2000.50 (contraparte con la orden en libro). Verificar al llegar el update: USDC `bloqueado=0` y ETH `disponible` exactamente `0.998` ETH (`998000000000000000` wei = 1 ETH − fee taker 20 bps), con INV-2/INV-3 intactos. | PASA | eval-at0504: ETH 0, USDC `2000.500000` disponible (evidencia/AT-10-05-04-1.png). Contraparte SELL 1 ETH @`priceMin=2000500000` 201 OPEN. Taker BUY mismo precio 201 FILLED `feeWei=2000000000000000`. Sin recargar: ETH disp `0.998000000000000000` bloq `0` total `0.998000000000000000`; USDC todo `0.000000` (bloqueado=0). INV-2/INV-3. evidencia/AT-10-05-04-2.png. |
| AT-10-05-05 | Acreditar un depósito (según el entorno de la corrida: enviar tx a la dirección de depósito y alcanzar 12 confirmaciones; en nodo local, minar bloques). Verificar: con la vista abierta, el disponible del activo sube por el monto acreditado y el total lo refleja. Entorno on-chain no operable → NO_EVALUABLE (a/b según el caso). | PASA | Vista abierta en 0.998 ETH. Tx ETH 0.01 a `0xF01263aBB30F9c508c82Df58c5B12C8904f3046c` hash `0x10413a7b34f67b8bac46eaef48e6b69d5e28ec77304296f5d0c5e76227ae2e4b`; `anvil_mine` 12. API ETH `available=total=1008000000000000000`. UI sin recargar: ETH `1.008000000000000000` disp y total. evidencia/AT-10-05-05-1.png. RPC 8547. |
| AT-10-05-06 | Con la cuenta virgen (o un activo en 0), abrir balances. Verificar: el activo se muestra con `0` en disponible, bloqueado y total (no se oculta). | PASA | vacio-web `/balances` En vivo: filas ETH y USDC visibles; ETH tres celdas `0.000000000000000000`; USDC tres celdas `0.000000`. No se ocultan. evidencia/AT-10-05-06-1.png. API ambos `available/locked/total=0`. |
| AT-10-05-07a | Con el proxy, inyectar un update WS con `disponible = "-1"` en ETH. Verificar: el cliente lo descarta (no muestra negativos, tampoco lo "corrige" a 0) y solicita snapshot fresco. Sin proxy → NO_EVALUABLE (b). | PASA | Equiv. proxy: inyección `WebSocket.onmessage` con `{type:balance,asset:ETH,available:"-1",locked:"0",total:"-1"}` (Playwright). No se mostró negativo. Tras el evento, nuevo GET `/api/v1/balances` 200 (snapshot fresco) y la UI sigue el snapshot real (ceros de vacio-web), no un 0 "corregido" localmente. evidencia/AT-10-05-07a-1.png. |
| AT-10-05-07b | Con el proxy, inyectar `disponible="5000000"`, `bloqueado="10000000"`, `total="14999999"`. Verificar: descarta el dato inconsistente (no rompe INV-3) y resincroniza con snapshot. Sin proxy → NO_EVALUABLE (b). | PASA | Inyección WS `{available:"5000000",locked:"10000000",total:"14999999"}` en USDC. UI no aplicó 5/10/14.999999 ni 5/10/15; permaneció en ceros del snapshot. Nuevo GET `/api/v1/balances` (3→4 en performance). INV-3 intacto. evidencia/AT-10-05-07b-1.png. |
| AT-10-05-08 | Matar el WS de balances. Verificar: indicador "desactualizado", reintentos (backoff), y al reconectar pide snapshot fresco antes de volver a "en vivo". | PASA | `WebSocket.close()` sobre sockets de la página. Status pasa a `Desactualizado` (evidencia/AT-10-05-08-1.png). Nuevos sockets OPEN (readyState 3,3,1,1) ~1–2.5 s (backoff RNE-9). GET `/api/v1/balances` adicional y luego `En vivo` (evidencia/AT-10-05-08-2.png). |
| AT-10-05-09 | Con USDC `disponible=50 / bloqueado=0`, solicitar un retiro de 25 USDC. Verificar: sin refrescar, `disponible=25`, `bloqueado=25`, total constante `50`. | PASA | eval-at0509 USDC `50.000000`/`0.000000`/`50.000000` (evidencia/AT-10-05-09-1.png). `POST /api/v1/withdrawals` 202 PENDING `amountMinUnit=25000000`. Sin recargar, a ~171 ms: USDC `25.000000`/`25.000000`/`50.000000`. evidencia/AT-10-05-09-2.png. |
| AT-10-05-10 | Bloquear el GET del snapshot de balances y abrir la vista. Verificar: mensaje de error con opción de reintentar; NO se muestran los activos en `0` como si fueran reales. | PASA | Playwright `page.route` abort de GET `**/api/v1/balances` (request blocking). Login eval-web y `/balances`: alerta `No se pudo conectar, reintentá`, botón Reintentar, status Desactualizado, 0 tablas de activos. evidencia/AT-10-05-10-1.png. |
