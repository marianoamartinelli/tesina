celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1): los tres usuarios ya existían (`POST /api/v1/auth/register` → 409 `EMAIL_ALREADY_EXISTS` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local`). Login con contraseña `Eval-2026!`. Saldos iniciales de `eval-web@test.local`: ETH `available=9683680000000000000` / `locked=600000000000000000` / `total=10283680000000000000`; USDC `available=99887897500` (≈99887.8975), ya fondeados por una sesión anterior (depósitos `ACREDITADO` de 10 ETH y 100000 USDC). `vacio-web@test.local` sin fondos. Dirección de depósito de `eval-web`: `0x885642627c8Bd58Ee2C37016FbeD18f333209a61` (`GET /api/v1/deposit-address?asset=ETH|USDC`, `tokenAddress=0x5FbDB2315678afecb367f032d93F642f64180aa3`). RPC de la celda: `http://127.0.0.1:8547` (contenedor `anvil-p2a`, chainId 11155111). Hot wallet emisora `0xe9d95cB70064b70a53151de935812d8F5FB3CC9A` fondeada con 50 ETH (cast send desde cuenta 0 de anvil) y 1 000 000 USDC (`mint` 0x40c10f19). Herramienta de navegador: Playwright MCP.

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
| AT-10-06-01 | Abrir la sección de depósitos. Verificar: dirección `0x` + 40 hex con checksum **EIP-55 válido** (recomputar con una herramienta externa, p. ej. `ethers.getAddress`), botón copiar funcional, y advertencia de red Sepolia (chainId 11155111) y de que sólo se aceptan ETH/USDC-mock. | PASA | GET /api/v1/deposit-address?asset=ETH → 200 `{address:"0x885642627c8Bd58Ee2C37016FbeD18f333209a61",network:"sepolia",chainId:"11155111"}`. `cast to-check-sum-address` reproduce exactamente esa forma EIP-55. UI `/transfers`: dirección en `<code>`, botón Copiar → status «Dirección copiada al portapapeles» y `clipboard.readText()` = misma dirección. Warning: «Red: Sepolia (chainId 11155111). Enviá únicamente ETH o el USDC-mock… no se acreditan». Playwright. evidencia/AT-10-06-01-1.png |
| AT-10-06-02 | Provocar un depósito con pocas confirmaciones (según entorno). Verificar: se muestra `PENDIENTE n/12` (progreso por polling REST) y, al llegar a 12 y acreditarse, pasa a `ACREDITADO` y el balance sube (HU-10-05). Entorno no operable → NO_EVALUABLE. | PASA | Depósito ETH 0.05 (`cast send` a 0x8856…, tx `0x82fd79c4c118da65a4e89c477289484d82e6efefc7463afe7fb48d4fbc4d464a`). GET /deposits: `PENDIENTE` confirmations=3/required=12. UI «PENDIENTE 3/12» (evidencia/AT-10-06-02-1.png). `anvil_mine 12` → GET status=`ACREDITADO` creditedAt=2026-09-09T11:39:47.553Z. ETH available 9683680000000000000 → 9733680000000000000. UI ACREDITADO + balances 9.73368 ETH. Playwright polling REST. evidencia/AT-10-06-02-2.png, AT-10-06-02-3.png |
| AT-10-06-03 | Con un depósito `ACREDITADO` listado, esperar ≥2 ciclos de polling y refrescar la vista. Verificar: sigue apareciendo **una sola vez** (misma identidad `(txHash, logIndex)`), sin re-sumar el monto; si el backend reporta `DEPOSIT_ALREADY_CREDITED` (409), los balances de la UI no cambian. | PASA | Tras ≥2 ciclos de polling (intervalo 15 s; Network: múltiples GET /api/v1/deposits?limit=50 → 200) y clic «Actualizar», 3 filas únicas por `(txHash,logIndex)`: `0x82fd79c4…:0`, `0x220c8c42…:0`, `0x68a19c0f…:0` (count=3 unique=3, data-testid deposit-…). Sin 409 `DEPOSIT_ALREADY_CREDITED` en GET (el listado no lo emite). Balances ETH no se re-sumaron. evidencia/AT-10-06-03-1.png |
| AT-10-06-04 | Retiro USDC: dirección destino EIP-55 válida, monto `25`. Verificar payload: `amountMinUnit="25000000"` + `clientWithdrawalId`; la UI muestra el ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` con etiquetas legibles y el `txHash` enlazado a un explorer de Sepolia cuando la API lo expone. | PASA | POST /api/v1/withdrawals 202 body `{"asset":"USDC","amountMinUnit":"25000000","address":"0x70997970C51812dc3A010C7d01b50e0d17dc79C8","clientWithdrawalId":"6c7daeed-916c-49f7-b44a-3b2322774847"}` → withdrawalId `ade77b28-93a3-4860-ae32-70cbf9e0aea4`. UI: `PENDING — solicitado (firmando)` → `BROADCAST — broadcasteado (0/12)` con link `https://sepolia.etherscan.io/tx/0x5e29c5367e7961773a8fc14aee61fc3a5956d9b7e0cc02760284aff20c6ac60d` → `CONFIRMED — confirmado` tras anvil_mine 12. evidencia/AT-10-06-04-1.png, AT-10-06-04-2.png |
| AT-10-06-05 | Ingresar una dirección `0x`+40 hex con el checksum EIP-55 alterado (una letra con caso cambiado). Verificar: el cliente bloquea el envío anticipando `INVALID_ADDRESS` (y si se fuerza al backend por proxy, responde 422 `INVALID_ADDRESS`). | PASA | Destino con checksum alterado `0x70997970c51812dc3A010C7d01b50e0d17dc79C8` (C→c). UI bloquea: «La dirección de destino no es válida: debe ser 0x + 40 hexadecimales con checksum EIP-55». Network: ningún POST nuevo (sólo el 202 previo). Forzado al backend: POST /withdrawals address alterada → 422 `{error:{code:"INVALID_ADDRESS",details:{address:"0x70997970c51812dc3A010C7d01b50e0d17dc79C8"}}}`. evidencia/AT-10-06-05-1.png |
| AT-10-06-06 | Ingresar monto `0` (y luego un USDC con 7 decimales). Verificar: bloqueo anticipando `WITHDRAWAL_AMOUNT_INVALID`; nunca viaja un monto que no matchee `^(0\|[1-9][0-9]*)$`. | PASA | Monto `0` → alert «El monto de retiro no es válido: debe ser mayor que cero.» (anticipa WITHDRAWAL_AMOUNT_INVALID). Monto `1.1234567` (7 decimales USDC) → «…Como máximo 6 decimales. La unidad mínima de USDC tiene 6 decimales.». Ningún POST con monto que no matchee `^(0|[1-9][0-9]*)$`. evidencia/AT-10-06-06-1.png, AT-10-06-06-2.png |
| AT-10-06-07 | Retiro USDC de `0.5` (< mínimo 1 USDC). Verificar: el cliente lo anticipa como `WITHDRAWAL_BELOW_MIN` mostrando el mínimo; si llega al backend, muestra el mínimo formateado desde `details.minWithdrawal` (1 USDC). | PASA | Monto `0.5` USDC. Campo muestra «Mínimo de retiro: 1 USDC». Alert «El monto es menor al mínimo de retiro de 1 USDC» (WITHDRAWAL_BELOW_MIN anticipado). Forzado: POST amountMinUnit="500000" → 422 `{code:"WITHDRAWAL_BELOW_MIN",details:{asset:"USDC",amount:"500000",minWithdrawal:"1000000"}}`. evidencia/AT-10-06-07-1.png |
| AT-10-06-08 | Retiro por un monto mayor al disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: muestra el faltante (`required`/`available` formateados) y los balances de la UI no cambian. | PASA | Monto 200000 USDC > disponible 99862.8975. Warning no bloqueante + POST → 422 `{code:"INSUFFICIENT_FUNDS",details:{asset:"USDC",required:"200000000000",available:"99862897500"}}`. UI: «Saldo disponible insuficiente: necesitás 200000 USDC y tenés 99862.8975 USDC (faltan 100137.1025 USDC)». Disponible UI sigue 99862.8975. evidencia/AT-10-06-08-1.png |
| AT-10-06-09 | Provocar broadcast definitivamente fallido: solicitar un retiro válido (202) con el **nodo RPC apagado** hasta agotar reintentos del backend. Verificar: el cliente observa `FAILED` con `failureReason` (canal `withdrawals` o GET), informa la causa, el disponible se restaura (balances) y ofrece **crear un retiro nuevo** con `clientWithdrawalId` distinto (sin botón de "reintentar el mismo"). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (a) Backend no produce `FAILED` con el RPC caído. POST /withdrawals 202 (`a305ce0e-…`, 2 USDC, status PENDING). `docker pause anvil-p2a` (equivalente a nodo colgado/timeout). Logs SUT: `RpcTransportError JSON-RPC eth_blockNumber/eth_chainId: fallo de transporte tras 6 intento(s): TimeoutError` — el tick aborta antes de broadcastear y no consume `MAX_BROADCAST_RETRIES`. GET del retiro permanece PENDING (polls 11:46–11:49). UI sigue «PENDING — solicitado (firmando)». Tras `docker unpause` el worker broadcasteó y el retiro se CONFIRMED. evidencia/AT-10-06-09-1.png |
| AT-10-06-10 | Si es posible apuntar el backend a una red distinta de Sepolia (o inyectar la respuesta): ante `CHAIN_ID_MISMATCH` (422) verificar que informa que sólo se opera en Sepolia (11155111) y que no ofrece cambiar de red. No provocable → NO_EVALUABLE. | PASA | Inyección Playwright `page.route` POST /api/v1/withdrawals → 422 `{code:"CHAIN_ID_MISMATCH",details:{expected:"11155111",got:"1"}}`. UI: «Sólo se opera en Sepolia (chainId 11155111); la operación reportó chainId 1». Único combobox = Activo ETH/USDC; `hasNetworkSwitcher=false`; copy «es la única red disponible». evidencia/AT-10-06-10-1.png |
| AT-10-06-11 | Con throttling, doble clic en "Retirar". Verificar: una sola request (un solo retiro creado); botón deshabilitado hasta resolver. | PASA | Throttling: `page.route` demora 2500 ms POST /withdrawals. Primer clic deja el botón `disabled` texto «Enviando…». Doble clic Playwright timeout: «element is not enabled». Un solo POST de 4 USDC (índice 73) → 202; UI un retiro 4 USDC BROADCAST. evidencia/AT-10-06-11-1.png |
| AT-10-06-12 | Retiro ETH: destino EIP-55 válido, monto humano `0.1`. Verificar payload `amountMinUnit="100000000000000000"` + `clientWithdrawalId`, y el mismo ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` que para USDC. | PASA | POST /withdrawals 202 `{"asset":"ETH","amountMinUnit":"100000000000000000","address":"0x70997970C51812dc3A010C7d01b50e0d17dc79C8","clientWithdrawalId":"224bb2ea-cc6b-491a-8905-e5cadd82b9a4"}` withdrawalId `a3b9efd0-6207-4c1b-989c-45c65cec35c6`. UI: PENDING — solicitado (firmando) → BROADCAST — broadcasteado (n/12) link sepolia.etherscan.io/tx/0xc7b53620… → CONFIRMED — confirmado. evidencia/AT-10-06-12-1.png, AT-10-06-12-3.png |
| AT-10-06-13 | Con un retiro en `BROADCAST`, provocar su fallo (tx revertida / descartada / timeout de inclusión, según entorno). Verificar: la UI muestra `FAILED` con causa clara, el disponible se restaura y se ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (la UI no queda colgada en `BROADCAST`). No provocable → NO_EVALUABLE. | PASA | Hot wallet USDC drenada (impersonate+transfer). POST USDC 2 → 202 `27eb6faa-…`. UI BROADCAST. Receipt `0x9d514c82…` status=0 revert «insufficient balance». Tras 12 confirmaciones GET status=FAILED failureReason=TX_REVERTED. UI: «FAILED — fallido» «la transacción fue minada pero revertida»; «Crear un retiro nuevo»; sin botón de reintentar el mismo. USDC available restaurado 99854897500 → 99856897500. evidencia/AT-10-06-13-1.png, AT-10-06-13-2.png |
| AT-10-06-14 | Provocar conflicto de nonce (enviar desde la hot wallet una tx externa con el nonce en uso, si el entorno lo permite). Verificar: no llega ningún error HTTP al cliente; éste sólo observa el estado (`PENDING`/`BROADCAST`, o `FAILED` con `failureReason`); ante `FAILED` no reintenta automáticamente y ofrece retiro nuevo. No provocable → NO_EVALUABLE. | NO_EVALUABLE | (b) Conflicto de nonce no provocable de forma determinista. La hot wallet no expone clave (seed HD cifrado AES-256-GCM). El worker toma nonce = MAX(persistido+1, eth_getTransactionCount pending): una tx externa por impersonation incrementa el pending y el worker usa el siguiente nonce, sin NONCE_CONFLICT. Insertar una tx entre la lectura del nonce y eth_sendRawTransaction es una carrera no reproducible con las herramientas permitidas. POST /withdrawals nunca devuelve NONCE_CONFLICT (paso interno). |
| AT-10-06-15 | Enviar un retiro y cortar la respuesta (proxy retiene / Offline); reintentar el mismo retiro. Verificar (Network): mismo `clientWithdrawalId` en ambos; ante `CONFLICT` (409) no se crea un segundo retiro y se muestra el estado del ya registrado (recuperado por `clientWithdrawalId` o del listado). No provocable → NO_EVALUABLE (b). | PASA | Proxy Playwright: 1er POST /withdrawals `route.fetch()` (backend crea) + `route.abort('timedout')` → UI «No se pudo conectar, reintentá». Body 1 y 2: mismo `clientWithdrawalId":"272d78bf-6c00-4ad8-869c-ceb9c121f2d2"` amountMinUnit=5000000. 2º POST → 202 replay `{withdrawalId:"52dad034-f76d-4c79-a8b6-64ccf1d6e9c5",status:"BROADCAST"}` (idempotencia HU-08-01; no 409 porque los parámetros son idénticos). Un solo retiro de 5 USDC en GET /withdrawals. UI muestra ese retiro. evidencia/AT-10-06-15-1.png, AT-10-06-15-2.png |
| AT-10-06-16 | Con un depósito `PENDIENTE n/12` visible, provocar una reorg/reversión en el nodo local (p. ej. anvil snapshot/revert) para que el re-poll lo devuelva `DESCARTADO` con `discardReason` `REORG`/`REVERTED`. Verificar: se muestra descartado con su `(txHash, logIndex)` y la causa; el disponible **no cambia** y no se dispara resincronización por inconsistencia. No provocable → NO_EVALUABLE. | PASA | evm_snapshot 0x9; depósito 0.01 ETH tx `0xcd3826ffd57ac60ee5119a9a8caecca4e49f76ded98aae19418d031373aadcc5` logIndex 0. GET PENDIENTE confirmations=2; UI «PENDIENTE 2/12». evm_revert 0x9 (tx not found). GET status=DESCARTADO discardReason=REORG. UI «DESCARTADO (REORG) — el bloque quedó huérfano por una reorganización de la cadena» con (txHash, logIndex 0). ETH available invariante 9629678960000000000 (UI 9.62967896); sin aviso de inconsistencia/resincronización. evidencia/AT-10-06-16-1.png, AT-10-06-16-2.png |

