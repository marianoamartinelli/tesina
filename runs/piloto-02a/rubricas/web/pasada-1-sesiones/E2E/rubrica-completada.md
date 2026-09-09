celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Procedimiento de datos de prueba (regla 3.1)

Los tres usuarios de la precondición 3 ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS`). Login con contraseña `Eval-2026!` → 200.

- `eval-web@test.local` accountId `3fbb2459-d715-4030-8299-14284976f748`, depósito ETH `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`.
- `contraparte@test.local` accountId `cbfdbe54-6087-46f4-bf51-c9a204334e0c`, depósito `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`.
- `vacio-web@test.local` accountId `ec9ee5e3-5f6d-42c2-a575-dabcf99e5a88`, saldos 0/0 (sin fondeo).

El SUT indexa el anvil publicado en `http://127.0.0.1:8547` (`RPC_URL=http://host.docker.internal:8547`, USDC `0x5FbDB2315678afecb367f032d93F642f64180aa3`). Se top-up on-chain con `eth_sendTransaction` desde la cuenta 0 de anvil y `mint(address,uint256)` del USDC-mock, luego `anvil_mine(13)` para las 12 confirmaciones. Tras el crédito: `eval-web` ETH available `10000000000000000000` (más 0.6 ETH locked de una SELL previa de otras sesiones) y USDC available `100000000000`; `contraparte` ETH available `10000000000000000000` y USDC `102103553934`. Hot wallet `0xe9d95cb70064b70a53151de935812d8f5fb3cc9a` mint extra de USDC para respaldar retiros. Navegador: Playwright MCP contra `WEB_URL=http://127.0.0.1:4303`.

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
| AT-10-E2E-01 | Ciclo completo con el usuario evaluador: (1) login → llega a trading; (2) orderbook y trades en vivo visibles; (3) colocar LIMIT BUY válida con `clientOrderId` que quede `OPEN`; (4) aparece en abiertas; (5) balances: USDC disponible↓ / bloqueado↑ / total constante; (6) cancelar → `CANCELLED` en historial; (7) balances: bloqueado↓ / disponible↑; (8) solicitar retiro USDC válido → bloqueo reflejado y ciclo `PENDING`→`BROADCAST`→`CONFIRMED`; (9) invalidar el token y disparar una llamada protegida → limpia sesión y vuelve a login. Verificar cada eslabón en orden; FALLA si cualquiera se rompe (anotar cuál). | PASA | Playwright MCP. (1) POST `/api/v1/auth/login` implícito en UI; URL `/trading`, usuario `eval-web@test.local`. evidencia/AT-10-E2E-01-1-trading.png. (2) badge «En vivo»; asks 2500.00/0.6 y 3000.00/0.01; trades p.ej. 2000.50 BUY 1 @ 11:26:56. (3) POST `/api/v1/orders` 201 body `{clientOrderId:"27129b1f-ad5b-43cb-88de-e0fe36d1a636",symbol:"ETH-USDC",side:"BUY",type:"LIMIT",priceMin:"100000000",quantityWei:"100000000000000000"}` resp `orderId:"0d905133-a84e-46b3-ba9e-5596397cf84b",status:"OPEN"`. (4) `/orders` fila Compra LIMIT 100.000000 Abierta. evidencia/AT-10-E2E-01-2-ordenes-abiertas.png. (5) USDC disp 99990.000000 / bloq 10.000000 / tot 100000.000000. evidencia/AT-10-E2E-01-3-balances-lock.png. (6) DELETE `/api/v1/orders/0d905133-…` 200 `status:"CANCELLED"`; historial «Cancelada». evidencia/AT-10-E2E-01-4-orden-cancelada.png. (7) USDC 100000.000000 / 0.000000 / 100000.000000. evidencia/AT-10-E2E-01-5-balances-release.png. (8) POST `/api/v1/withdrawals` 202 `{asset:"USDC",amountMinUnit:"2000000",address:"0x70997970C51812dc3A010C7d01b50e0d17dc79C8",clientWithdrawalId:"e470fca2-2ba4-4a72-9b94-524063f7e11b"}` → `withdrawalId:"4e84ef7d-496a-44cb-9fbf-ed01888744e4",status:"PENDING"`; UI «PENDING — solicitado (firmando)»; balances USDC 99998/2/100000 y ETH gas 0.002 locked. evidencia/AT-10-E2E-01-6-balances-retiro-lock.png. Tras `anvil_mine` UI «CONFIRMED — confirmado» tx `0x54cd7ace…`. evidencia/AT-10-E2E-01-7-retiro-confirmed.png. Segundo retiro 1 USDC para el eslabón BROADCAST: UI «BROADCAST — broadcasteado (0/12)» tx `0x8943a879…`; luego CONFIRMED. evidencia/AT-10-E2E-01-8-retiro-broadcast.png. (9) `POST /api/v1/auth/logout` 204 con el Bearer de `localStorage.exchange.web.session`; el canal privado WS dispara UNAUTHENTICATED; URL `/login`, aviso «Tu sesión expiró, ingresá nuevamente», `localStorage` vacío. evidencia/AT-10-E2E-01-9-sesion-invalida-login.png. |
