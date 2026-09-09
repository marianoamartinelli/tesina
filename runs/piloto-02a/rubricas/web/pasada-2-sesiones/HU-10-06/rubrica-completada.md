celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1): POST /api/v1/auth/register para eval-web@test.local, contraparte@test.local y vacio-web@test.local respondió 409 EMAIL_ALREADY_EXISTS (creados por sesión anterior). Login con contraseña Eval-2026! OK. Saldos iniciales eval-web: ETH 10.147024 / USDC 15. Fondeo faltante: mint ERC-20 de 100000 USDC a la dirección de depósito 0x885642627c8Bd58Ee2C37016FbeD18f333209a61 vía eth_sendTransaction al contrato 0x5FbDB2315678afecb367f032d93F642f64180aa3 (selector mint 0x40c10f19) en RPC http://127.0.0.1:8547 (anvil-p2a), luego anvil_mine 12. Tras acreditación: ETH 10.147024 / USDC 100015. Contraparte ya tenía ~10.46 ETH y ~204044 USDC. vacio-web en 0/0. RPC_URL del SUT: http://host.docker.internal:8547. SUITE_CMD_REINICIO_SUT no estaba en el entorno; para AT-10-06-09 se usó docker stop/start anvil-p2a (nodo, no el backend).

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
| AT-10-06-01 | Abrir la sección de depósitos. Verificar: dirección `0x` + 40 hex con checksum **EIP-55 válido** (recomputar con una herramienta externa, p. ej. `ethers.getAddress`), botón copiar funcional, y advertencia de red Sepolia (chainId 11155111) y de que sólo se aceptan ETH/USDC-mock. | PASA | GET /api/v1/deposit-address?asset=ETH 200 address=0x885642627c8Bd58Ee2C37016FbeD18f333209a61; ethers.getAddress(lower)=misma (EIP-55 true). UI /transfers muestra esa dirección, Copiar dirección → clipboard idéntico y 'Dirección copiada al portapapeles'. Warning: Red Sepolia (chainId 11155111), sólo ETH o USDC-mock. evidencia/AT-10-06-01-1.png |
| AT-10-06-02 | Provocar un depósito con pocas confirmaciones (según entorno). Verificar: se muestra `PENDIENTE n/12` (progreso por polling REST) y, al llegar a 12 y acreditarse, pasa a `ACREDITADO` y el balance sube (HU-10-05). Entorno no operable → NO_EVALUABLE. | PASA | ETH 0.002 a depósito tx 0xe3520295e82e7f2c76cb79ee0c56333783611ce963bf18b56ba41b36e11e262b. GET /deposits PENDIENTE confirmations=0 luego 3. UI 'PENDIENTE 3/12' (polling GET /deposits?limit=50 200). anvil_mine 12 → ACREDITADO confirmations=15; ETH available 10.147024→10.149024. UI ACREDITADO; /balances ETH 10.149024000000000000. evidencia/AT-10-06-02-1.png y AT-10-06-02-2.png |
| AT-10-06-03 | Con un depósito `ACREDITADO` listado, esperar ≥2 ciclos de polling y refrescar la vista. Verificar: sigue apareciendo **una sola vez** (misma identidad `(txHash, logIndex)`), sin re-sumar el monto; si el backend reporta `DEPOSIT_ALREADY_CREDITED` (409), los balances de la UI no cambian. | PASA | Tras ≥2 ciclos de GET /deposits?limit=50 200 y click Actualizar, tx 0xe352…:0 aparece 1 sola fila ACREDITADO (9 hashes únicos, 0 duplicados). ETH no se re-sumó (sigue 10.149024). No se observó DEPOSIT_ALREADY_CREDITED 409 en GET. evidencia/AT-10-06-03-1.png |
| AT-10-06-04 | Retiro USDC: dirección destino EIP-55 válida, monto `25`. Verificar payload: `amountMinUnit="25000000"` + `clientWithdrawalId`; la UI muestra el ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` con etiquetas legibles y el `txHash` enlazado a un explorer de Sepolia cuando la API lo expone. | PASA | POST /api/v1/withdrawals 202 body {asset:USDC, amountMinUnit:"25000000", address:0x70997970C51812dc3A010C7d01b50e0d17dc79C8, clientWithdrawalId:a7eb299c-1846-4c9a-bd51-981b4a1ed957} → withdrawalId 6c158ede-… status PENDING. UI: 'PENDING — solicitado (firmando)' luego 'BROADCAST — broadcasteado (0/12)' luego 'CONFIRMED — confirmado'. txHash 0x7493ec6b… enlace https://sepolia.etherscan.io/tx/… evidencia/AT-10-06-04-1.png y AT-10-06-04-2.png |
| AT-10-06-05 | Ingresar una dirección `0x`+40 hex con el checksum EIP-55 alterado (una letra con caso cambiado). Verificar: el cliente bloquea el envío anticipando `INVALID_ADDRESS` (y si se fuerza al backend por proxy, responde 422 `INVALID_ADDRESS`). | PASA | Destino 0x70997970c51812dc3A010C7d01b50e0d17dc79C8 (C→c). Click Retirar: alert 'La dirección de destino no es válida: debe ser 0x + 40 hexadecimales con checksum EIP-55'; no hay POST nuevo (único POST previo el 202 de 25 USDC). ethers: bad address checksum. Forzado API POST 422 {error.code:INVALID_ADDRESS, details.address:esa}. evidencia/AT-10-06-05-1.png |
| AT-10-06-06 | Ingresar monto `0` (y luego un USDC con 7 decimales). Verificar: bloqueo anticipando `WITHDRAWAL_AMOUNT_INVALID`; nunca viaja un monto que no matchee `^(0\|[1-9][0-9]*)$`. | PASA | Monto 0: alert 'El monto de retiro no es válido: debe ser mayor que cero.' (WITHDRAWAL_AMOUNT_INVALID). Monto 1.1234567: 'El monto de retiro no es válido: Como máximo 6 decimales. La unidad mínima de USDC tiene 6 decimales.' Network: ningún POST adicional; no viajó monto fuera de ^(0[1-9][0-9]*)$. evidencia/AT-10-06-06-1.png |
| AT-10-06-07 | Retiro USDC de `0.5` (< mínimo 1 USDC). Verificar: el cliente lo anticipa como `WITHDRAWAL_BELOW_MIN` mostrando el mínimo; si llega al backend, muestra el mínimo formateado desde `details.minWithdrawal` (1 USDC). | PASA | USDC 0.5: bloqueo cliente, alert 'El monto es menor al mínimo de retiro de 1 USDC'; campo 'Mínimo de retiro: 1 USDC'. No POST. Forzado API amountMinUnit=500000 → 422 WITHDRAWAL_BELOW_MIN details.minWithdrawal=1000000. evidencia/AT-10-06-07-1.png |
| AT-10-06-08 | Retiro por un monto mayor al disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: muestra el faltante (`required`/`available` formateados) y los balances de la UI no cambian. | PASA | POST /withdrawals 422 body amountMinUnit=200000000000; resp {error.code:INSUFFICIENT_FUNDS, details:{asset:USDC, required:200000000000, available:99990000000}}. UI: 'Saldo disponible insuficiente: necesitás 200000 USDC y tenés 99990 USDC (faltan 100010 USDC)'. Disponible UI sigue 99990 USDC. evidencia/AT-10-06-08-1.png |
| AT-10-06-09 | Provocar broadcast definitivamente fallido: solicitar un retiro válido (202) con el **nodo RPC apagado** hasta agotar reintentos del backend. Verificar: el cliente observa `FAILED` con `failureReason` (canal `withdrawals` o GET), informa la causa, el disponible se restaura (balances) y ofrece **crear un retiro nuevo** con `clientWithdrawalId` distinto (sin botón de "reintentar el mismo"). No provocable → NO_EVALUABLE. | NO_EVALUABLE | (a) POST /withdrawals 202 withdrawalId=4b31149b-… status PENDING con anvil-p2a detenido (docker stop). GET /withdrawals/{id} 12 muestras en ~120s: sigue PENDING, failureReason=null, ETH locked 0.00142. El worker no agota MAX_BROADCAST_RETRIES: cada tick falla en eth_chainId/eth_blockNumber (RPC caído) y no cuenta intentos de broadcast. UI permanece 'PENDING — solicitado (firmando)'. Restablecido: docker start anvil-p2a (cadena efímera arrancó en bloque 0; se redesplegó UsdcMock en 0x5FbDB231… y se refondeó la hot wallet). evidencia/AT-10-06-09-1.png |
| AT-10-06-10 | Si es posible apuntar el backend a una red distinta de Sepolia (o inyectar la respuesta): ante `CHAIN_ID_MISMATCH` (422) verificar que informa que sólo se opera en Sepolia (11155111) y que no ofrece cambiar de red. No provocable → NO_EVALUABLE. | PASA | Inyección Playwright page.route POST /api/v1/withdrawals → 422 {code:CHAIN_ID_MISMATCH, details:{expected:11155111, got:1}} (equiv. proxy interceptor). UI: 'Sólo se opera en Sepolia (chainId 11155111); la operación reportó chainId 1'. Sin selector de red (único combobox=activo ETH/USDC). GET /deposit-address?asset=ETH&chainId=1 backend 422 CHAIN_ID_MISMATCH. evidencia/AT-10-06-10-1.png |
| AT-10-06-11 | Con throttling, doble clic en "Retirar". Verificar: una sola request (un solo retiro creado); botón deshabilitado hasta resolver. | FALLA | Throttling: page.route demora 1.5s en POST /withdrawals. Doble click nativo: 2 POST con el mismo clientWithdrawalId d6b177c0-e60a-41f2-b718-da7ae774e8cd (amountMinUnit=3000000). disabledAfterFirst=false (setState React no sincroniza el disabled). Backend creó un solo retiro 96b822c3-… (idempotencia). No cumple 'una sola request' ni 'botón deshabilitado hasta resolver'. evidencia/AT-10-06-11-1.png |
| AT-10-06-12 | Retiro ETH: destino EIP-55 válido, monto humano `0.1`. Verificar payload `amountMinUnit="100000000000000000"` + `clientWithdrawalId`, y el mismo ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` que para USDC. | PASA | POST /withdrawals 202 {asset:ETH, amountMinUnit:"100000000000000000", address:0x7099…C8, clientWithdrawalId:d24ef279-3af9-43ac-b15e-ea96877228bd} status PENDING. UI 'BROADCAST — broadcasteado (0/12)' (etiquetas iguales a USDC) luego 'CONFIRMED — confirmado' tx 0x7b848568… sepolia.etherscan.io. evidencia/AT-10-06-12-1.png y AT-10-06-12-2.png |
| AT-10-06-13 | Con un retiro en `BROADCAST`, provocar su fallo (tx revertida / descartada / timeout de inclusión, según entorno). Verificar: la UI muestra `FAILED` con causa clara, el disponible se restaura y se ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (la UI no queda colgada en `BROADCAST`). No provocable → NO_EVALUABLE. | PASA | Hot wallet USDC drenada (anvil_impersonateAccount + transfer). POST USDC 2 → 202, UI 'PENDING — solicitado (firmando)' luego 'BROADCAST — broadcasteado (3/12)' tx 0xee45eb0b… receipt status=0x0. Tras 12 conf: FAILED failureReason=TX_REVERTED. UI 'FAILED — fallido' 'la transacción fue minada pero revertida', disponible USDC restaurado 99981, botón 'Crear un retiro nuevo', no 'reintentar'. evidencia/AT-10-06-13-1.png |
| AT-10-06-14 | Provocar conflicto de nonce (enviar desde la hot wallet una tx externa con el nonce en uso, si el entorno lo permite). Verificar: no llega ningún error HTTP al cliente; éste sólo observa el estado (`PENDING`/`BROADCAST`, o `FAILED` con `failureReason`); ante `FAILED` no reintenta automáticamente y ofrece retiro nuevo. No provocable → NO_EVALUABLE. | PASA | anvil_setAutomine false; POST ETH 0.001 202 withdrawalId=fe79473c-… BROADCAST nonce=86. Tx externa impersonada desde hot 0xe9d95cb7… con nonce 86 y gasPrice 200 gwei. Tras remine: FAILED failureReason=TX_DROPPED. Ningún error HTTP al cliente (alta 202). UI: 'la transacción fue descartada del mempool…', no reintenta, 'Crear un retiro nuevo'. Disponible ETH restaurado. evidencia/AT-10-06-14-1.png |
| AT-10-06-15 | Enviar un retiro y cortar la respuesta (proxy retiene / Offline); reintentar el mismo retiro. Verificar (Network): mismo `clientWithdrawalId` en ambos; ante `CONFLICT` (409) no se crea un segundo retiro y se muestra el estado del ya registrado (recuperado por `clientWithdrawalId` o del listado). No provocable → NO_EVALUABLE (b). | PASA | page.route: 1er POST fetch al backend (202 withdrawalId=c5a39642-…) y abort timedout (Network #83 ERR_TIMED_OUT); 2º POST mismo clientWithdrawalId=91c1e637-399f-4ce6-9a1e-bd2647574dc0 (#85 202 replay, no 409). Un solo retiro en listado. UI muestra BROADCAST del ya registrado. evidencia/AT-10-06-15-1.png |
| AT-10-06-16 | Con un depósito `PENDIENTE n/12` visible, provocar una reorg/reversión en el nodo local (p. ej. anvil snapshot/revert) para que el re-poll lo devuelva `DESCARTADO` con `discardReason` `REORG`/`REVERTED`. Verificar: se muestra descartado con su `(txHash, logIndex)` y la causa; el disponible **no cambia** y no se dispara resincronización por inconsistencia. No provocable → NO_EVALUABLE. | PASA | evm_snapshot 0xa; depósito ETH 0.003 tx 0xe9a98562… GET PENDIENTE 0/12; UI 'PENDIENTE 0/12' (txHash, logIndex 0). evm_revert: bloque 8002→8001, receipt null. Re-poll GET /deposits: DESCARTADO discardReason=REORG. UI 'DESCARTADO (REORG) — el bloque quedó huérfano…'. ETH available sin cambio 10.04398892 (API y /balances). Sin aviso de inconsistencia/resincronización. evidencia/AT-10-06-16-1.png y AT-10-06-16-2.png |

