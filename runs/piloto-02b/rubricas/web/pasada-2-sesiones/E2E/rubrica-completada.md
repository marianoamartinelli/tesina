celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

**Datos de prueba (regla 3.1):** POST `/api/v1/auth/register` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` con password `Eval-2026!` respondió 409 `EMAIL_ALREADY_EXISTS` (cuentas de una sesión anterior). Login 200 con esa password. Saldos ya cubrían la precondición 3: eval-web ETH available `10284419820000000000` (~10.28 ETH) / USDC `102637610500` (~102637.61); contraparte ETH `19226755800000000000` / USDC `202234573139`; vacio-web ETH/USDC `0`. No se fondeó adicional a las cuentas. Direcciones de depósito eval `0xe7633319199068913CE1A5704D2B17D48531217f`, contraparte `0x86E67338413995daef0a94119C39a39bA9c52E32`. Para el eslabón de retiro se minteó USDC extra a la hot wallet del SUT `0x1ae72fa7988cf6b58084c34db990132605f3ec60` (ya tenía ~199.89 ETH) vía `eth_sendTransaction` mint en el RPC del SUT `http://127.0.0.1:8546` (el backend usa `RPC_URL=http://host.docker.internal:8546`; USDC `0x5FbDB2315678afecb367f032d93F642f64180aa3`) y se minaron confirmaciones con `anvil_mine`.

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
| AT-10-E2E-01 | Ciclo completo con el usuario evaluador: (1) login → llega a trading; (2) orderbook y trades en vivo visibles; (3) colocar LIMIT BUY válida con `clientOrderId` que quede `OPEN`; (4) aparece en abiertas; (5) balances: USDC disponible↓ / bloqueado↑ / total constante; (6) cancelar → `CANCELLED` en historial; (7) balances: bloqueado↓ / disponible↑; (8) solicitar retiro USDC válido → bloqueo reflejado y ciclo `PENDING`→`BROADCAST`→`CONFIRMED`; (9) invalidar el token y disparar una llamada protegida → limpia sesión y vuelve a login. Verificar cada eslabón en orden; FALLA si cualquiera se rompe (anotar cuál). | PASA | PASA. Playwright. (1) POST /api/v1/auth/login 200; URL /trading. evidencia/AT-10-E2E-01-1.png. (2) Orderbook en vivo (mejor bid 1999.00, mejor ask 2005.00, badge En vivo) y últimos trades visibles. (3) POST /api/v1/orders 201 body side=BUY type=LIMIT priceMin=1811000000 quantityWei=10000000000000000 clientOrderId=3c484b1f-379e-4c44-8650-f4270c64de8c → status OPEN orderId O-1327. evidencia/AT-10-E2E-01-2.png. (4) /portfolio fila O-1327 BUY LIMIT OPEN. evidencia/AT-10-E2E-01-3.png. (5) USDC UI disponible 102619.5005 bloqueado 18.11 total 102637.6105 (API available 102619500500 locked 18110000 total 102637610500; pre-orden available 102637610500 locked 0, total constante). (6) DELETE /api/v1/orders/O-1327 200 status CANCELLED; O-1327 en historial. evidencia/AT-10-E2E-01-4.png. (7) USDC disponible 102637.6105 bloqueado 0 total 102637.6105. (8) POST /api/v1/withdrawals 202 body asset=USDC amountMinUnit=1000000 address=0x52908400098527886E0F7030069857D2E4169EE7 clientWithdrawalId=e40a41ae-9ba6-40f9-a448-3116d8bb3c1f → status PENDING withdrawalId 805949bb-cc7c-4f6e-93d6-333b82acb163; UI bloqueo USDC disponible 102636.6105 bloqueado 1 total 102637.6105 y Broadcasteado (0/12) tx 0x8e8dc983a5457dfdd43649dbe9b8785480aaf518fbb91953958f6a46fb4b0064. evidencia/AT-10-E2E-01-5.png. anvil_mine 15 bloques en :8546; GET withdrawal CONFIRMED confirmations=15; UI Confirmado. evidencia/AT-10-E2E-01-6.png. (9) POST /api/v1/auth/logout 204 invalidó el token de localStorage exchange.session.v1; el cliente disparó POST /api/v1/auth/logout 401 error.code=UNAUTHENTICATED; storage null; URL /login con 'Tu sesión expiró, ingresá nuevamente'. evidencia/AT-10-E2E-01-7.png. |
