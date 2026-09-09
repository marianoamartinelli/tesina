celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

- Registro `POST /api/v1/auth/register` de `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` con password `Eval-2026!` → 409 `EMAIL_ALREADY_EXISTS` (sesión anterior). Login 200 con esa password.
- Saldos al inicio: eval-web ETH `10377989720000000000` / USDC `102662610500`; contraparte ETH `19226755800000000000` / USDC `202234573139`; vacio-web 0/0. No se fondeó extra (ya ≥ 10 ETH y 100000 USDC).
- RPC de la celda: anvil-p2b `http://127.0.0.1:8546` (chainId 11155111); USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Automatización: Playwright MCP.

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

## HU-10-06 — Depósitos y retiros

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-06-01 | Abrir la sección de depósitos. Verificar: dirección `0x` + 40 hex con checksum **EIP-55 válido** (recomputar con una herramienta externa, p. ej. `ethers.getAddress`), botón copiar funcional, y advertencia de red Sepolia (chainId 11155111) y de que sólo se aceptan ETH/USDC-mock. | PASA | GET /deposit-address?asset=ETH 200 address `0xe7633319199068913CE1A5704D2B17D48531217f`. `cast to-check-sum-address` (foundry 1.5.1) reproduce el mismo checksum EIP-55. Botón Copiar → clipboard idéntico, texto «Copiada». Advertencia visible: «Solo Sepolia (chainId 11155111). Enviá únicamente ETH o el USDC-mock…». evidencia/AT-10-06-01-1.png |
| AT-10-06-02 | Provocar un depósito con pocas confirmaciones (según entorno). Verificar: se muestra `PENDIENTE n/12` (progreso por polling REST) y, al llegar a 12 y acreditarse, pasa a `ACREDITADO` y el balance sube (HU-10-05). Entorno no operable → NO_EVALUABLE. | PASA | Depósito ETH 0.0123 a la dirección de eval-web, tx `0x67bd787e223f4bcf367e1072f7b3182b680252bc41b6a115adf2f572b7083fc9`, GET /deposits status PENDIENTE confirmations=3 required=12. UI: «ETH 0.0123 / PENDIENTE 3/12». Tras `anvil_mine 12`, GET status ACREDITADO confirmations=15; ETH disponible 10377989720000000000 → 10390289720000000000. UI «ACREDITADO» y ETH 10.39028972. evidencia/AT-10-06-02-1.png, AT-10-06-02-2.png. Polling REST 15 s / visibilitychange. |
| AT-10-06-03 | Con un depósito `ACREDITADO` listado, esperar ≥2 ciclos de polling y refrescar la vista. Verificar: sigue apareciendo **una sola vez** (misma identidad `(txHash, logIndex)`), sin re-sumar el monto; si el backend reporta `DEPOSIT_ALREADY_CREDITED` (409), los balances de la UI no cambian. | PASA | Tras ≥2 ciclos de polling (32 s) y refetch (Trading → Órdenes y cartera), el depósito `0x67bd787e…:0` aparece 1 vez (13 artículos, identidades únicas). ETH disponible sigue 10.39028972 (no re-suma). GET /deposits no devolvió 409 DEPOSIT_ALREADY_CREDITED (listado 200). evidencia/AT-10-06-03-1.png |
| AT-10-06-04 | Retiro USDC: dirección destino EIP-55 válida, monto `25`. Verificar payload: `amountMinUnit="25000000"` + `clientWithdrawalId`; la UI muestra el ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` con etiquetas legibles y el `txHash` enlazado a un explorer de Sepolia cuando la API lo expone. | PASA | POST /api/v1/withdrawals 202 body `{"asset":"USDC","amountMinUnit":"25000000","address":"0x52908400098527886E0F7030069857D2E4169EE7","clientWithdrawalId":"58612fa4-524e-477e-b855-e166740af5e5"}` withdrawalId `0489607d-…`. UI: «Solicitado / firmando» → «Broadcasteado (0/12)» tx `0xf6b0db8b…` → «Confirmado» con href `https://sepolia.etherscan.io/tx/0xf6b0db8b0318c58c0f9182dcc9966bf8053d0c82f07c2d2985bd1f587cee3c45`. GET final status CONFIRMED confirmations=15. evidencia/AT-10-06-04-1.png, AT-10-06-04-2.png |
| AT-10-06-05 | Ingresar una dirección `0x`+40 hex con el checksum EIP-55 alterado (una letra con caso cambiado). Verificar: el cliente bloquea el envío anticipando `INVALID_ADDRESS` (y si se fuerza al backend por proxy, responde 422 `INVALID_ADDRESS`). | PASA | Destino `0x52908400098527886E0F7030069857D2E4169Ee7` (checksum alterado). UI bloquea: «INVALID_ADDRESS: la dirección debe tener checksum EIP-55 válido»; 0 POST /withdrawals. Forzado API POST mismo address → 422 `{"error":{"code":"INVALID_ADDRESS","details":{"address":"0x52908400098527886E0F7030069857D2E4169Ee7"}}}`. evidencia/AT-10-06-05-1.png |
| AT-10-06-06 | Ingresar monto `0` (y luego un USDC con 7 decimales). Verificar: bloqueo anticipando `WITHDRAWAL_AMOUNT_INVALID`; nunca viaja un monto que no matchee `^(0\|[1-9][0-9]*)$`. | PASA | Monto `0` → «WITHDRAWAL_AMOUNT_INVALID: monto positivo y precisión válida requerida», 0 POST. Monto `1.1234567` (7 dec USDC) → mismo bloqueo, 0 POST (nunca viaja amountMinUnit). evidencia/AT-10-06-06-1.png |
| AT-10-06-07 | Retiro USDC de `0.5` (< mínimo 1 USDC). Verificar: el cliente lo anticipa como `WITHDRAWAL_BELOW_MIN` mostrando el mínimo; si llega al backend, muestra el mínimo formateado desde `details.minWithdrawal` (1 USDC). | PASA | Label «Monto USDC (mínimo 1)». Monto `0.5` → «WITHDRAWAL_BELOW_MIN: mínimo 1 USDC», 0 POST. Forzado API amountMinUnit=`500000` → 422 `WITHDRAWAL_BELOW_MIN` details.minWithdrawal=`1000000`. evidencia/AT-10-06-07-1.png |
| AT-10-06-08 | Retiro por un monto mayor al disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: muestra el faltante (`required`/`available` formateados) y los balances de la UI no cambian. | PASA | Monto 200000 USDC. POST amountMinUnit=`200000000000` → 422 `INSUFFICIENT_FUNDS` details required=`200000000000` available=`102637610500`. UI: «INSUFFICIENT_FUNDS: faltan 97362.3895 USDC (requerido 200000, disponible 102637.6105)». Balances UI idénticos antes/después (ETH 10.38925982 / USDC 102637.6105). evidencia/AT-10-06-08-1.png |
| AT-10-06-09 | Provocar broadcast definitivamente fallido: solicitar un retiro válido (202) con el **nodo RPC apagado** hasta agotar reintentos del backend. Verificar: el cliente observa `FAILED` con `failureReason` (canal `withdrawals` o GET), informa la causa, el disponible se restaura (balances) y ofrece **crear un retiro nuevo** con `clientWithdrawalId` distinto (sin botón de "reintentar el mismo"). No provocable → NO_EVALUABLE. | PASA | RPC apagado (`docker stop anvil-p2b`). POST /withdrawals 202 PENDING withdrawalId `30039e69-…` clientWithdrawalId `bed65e97-3bee-44ed-bffd-89e8010b0947`. UI «Solicitado / firmando»; USDC locked +1. Tras reintentos, GET status FAILED failureReason=`BROADCAST_FAILED`. UI: «Fallido / Causa: BROADCAST_FAILED… / Crear retiro nuevo» (0 botones «reintentar»). Disponible restaurado USDC 102637.6105 locked 0. Nuevo envío clientWithdrawalId `20cc7789-dbbf-4b03-aa57-68dd9d71f754` (distinto). evidencia/AT-10-06-09-1.png. Equivalencia: apagar contenedor anvil-p2b. |
| AT-10-06-10 | Si es posible apuntar el backend a una red distinta de Sepolia (o inyectar la respuesta): ante `CHAIN_ID_MISMATCH` (422) verificar que informa que sólo se opera en Sepolia (11155111) y que no ofrece cambiar de red. No provocable → NO_EVALUABLE. | PASA | Inyección Playwright `page.route` sobre POST /api/v1/withdrawals → 422 `CHAIN_ID_MISMATCH` details expected=11155111 got=1. UI: «CHAIN_ID_MISMATCH: solo Sepolia (chainId 11155111)». Select de activo solo ETH/USDC; no hay control para cambiar de red. evidencia/AT-10-06-10-1.png |
| AT-10-06-11 | Con throttling, doble clic en "Retirar". Verificar: una sola request (un solo retiro creado); botón deshabilitado hasta resolver. | FALLA | Doble clic síncrono en Retirar (USDC 1, destino EIP-55 válido). Network: 2 POST /api/v1/withdrawals en el mismo instante, clientWithdrawalId distintos (`e2e5020c-cbb0-45d4-9e6d-f02c5087a274` y `7450b682-8525-415c-9e7c-6a14b1f6eb2f`). El botón no estaba disabled entre ambos clics (disabledImmediately=false). Después el botón pasa a «Solicitando…». Se crean dos retiros del mismo importe. evidencia/AT-10-06-11-1.png |
| AT-10-06-12 | Retiro ETH: destino EIP-55 válido, monto humano `0.1`. Verificar payload `amountMinUnit="100000000000000000"` + `clientWithdrawalId`, y el mismo ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` que para USDC. | PASA | POST `{"asset":"ETH","amountMinUnit":"100000000000000000","address":"0x52908400098527886E0F7030069857D2E4169EE7","clientWithdrawalId":"d79574e6-632d-402e-bf87-9c82558572fb"}` 202 PENDING withdrawalId `cf6a26bc-…`. UI: «Solicitado / firmando» → «Broadcasteado (0/12)» tx `0x1253704f31630f6997797b0bbe64faffc7701ffa4df2b49822aee7f754f49b5b` → «Confirmado». GET CONFIRMED confirmations=13. evidencia/AT-10-06-12-1.png |
| AT-10-06-13 | Con un retiro en `BROADCAST`, provocar su fallo (tx revertida / descartada / timeout de inclusión, según entorno). Verificar: la UI muestra `FAILED` con causa clara, el disponible se restaura y se ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (la UI no queda colgada en `BROADCAST`). No provocable → NO_EVALUABLE. | PASA | Retiro ETH 0.002 en BROADCAST (UI «Broadcasteado (0/12)» tx `0xba31d6a7…`, ETH locked 0.00242). `anvil_dropTransaction` + removePoolTransactions. GET status FAILED failureReason=`TX_DROPPED`. UI: «Fallido / Causa: TX_DROPPED… / Crear retiro nuevo»; no queda en Broadcasteado. ETH disponible restaurado 10.28883982 locked 0. evidencia/AT-10-06-13-1.png |
| AT-10-06-14 | Provocar conflicto de nonce (enviar desde la hot wallet una tx externa con el nonce en uso, si el entorno lo permite). Verificar: no llega ningún error HTTP al cliente; éste sólo observa el estado (`PENDING`/`BROADCAST`, o `FAILED` con `failureReason`); ante `FAILED` no reintenta automáticamente y ofrece retiro nuevo. No provocable → NO_EVALUABLE. | PASA | POST retiro ETH 0.003 202 (sin error HTTP). UI BROADCAST tx `0x1831718e…` nonce 0x4c. Tx externa impersonando hot wallet `0x1ae72f…` mismo nonce gasPrice mayor. Cliente sin error HTTP de formulario; observa BROADCAST luego FAILED `TX_DROPPED`. UI «Causa: TX_DROPPED… / Crear retiro nuevo»; no reintenta el mismo retiro. evidencia/AT-10-06-14-1.png |
| AT-10-06-15 | Enviar un retiro y cortar la respuesta (proxy retiene / Offline); reintentar el mismo retiro. Verificar (Network): mismo `clientWithdrawalId` en ambos; ante `CONFLICT` (409) no se crea un segundo retiro y se muestra el estado del ya registrado (recuperado por `clientWithdrawalId` o del listado). No provocable → NO_EVALUABLE (b). | PASA | Route: 1er POST se hace fetch al backend y se aborta la respuesta (`timedout`). UI «NETWORK_ERROR: No se pudo conectar». Reintento: mismo clientWithdrawalId `7132deae-180c-4c03-82cd-8ba4df589db9` en ambos POST. 2º POST 202 mismo withdrawalId `453d984c-3975-488d-a90f-7613d268ce78` (idempotencia mismos params; no 409 porque no hubo parámetros distintos). Un solo retiro; UI «ETH 0.004 / Solicitado / firmando». evidencia/AT-10-06-15-1.png |
| AT-10-06-16 | Con un depósito `PENDIENTE n/12` visible, provocar una reorg/reversión en el nodo local (p. ej. anvil snapshot/revert) para que el re-poll lo devuelva `DESCARTADO` con `discardReason` `REORG`/`REVERTED`. Verificar: se muestra descartado con su `(txHash, logIndex)` y la causa; el disponible **no cambia** y no se dispara resincronización por inconsistencia. No provocable → NO_EVALUABLE. | PASA | evm_snapshot 0x0; depósito ETH 0.00777 tx `0xae4af5bb2bd2fecb53b6a4fd9d8a21fb0a2f2cd38ac3d445433812c141562cf9`. UI «PENDIENTE 0/12» identidad `txHash:0`. evm_revert 0x0. GET status DESCARTADO discardReason=REORG. UI «DESCARTADO — REORG» + `0xae4af5bb…:0`. ETH disponible 10.28441982 sin cambio; sin mensaje de inconsistencia/resincronización. evidencia/AT-10-06-16-1.png, AT-10-06-16-2.png |

