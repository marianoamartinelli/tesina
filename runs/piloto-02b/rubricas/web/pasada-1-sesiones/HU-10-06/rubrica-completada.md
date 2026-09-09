celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

Procedimiento de datos de prueba (regla 3.1): los tres usuarios ya existían (`EMAIL_ALREADY_EXISTS`); login con `Eval-2026!` (POST `/api/v1/auth/login` 200). Saldos iniciales: eval-web ETH `1121000000000000000` / USDC `50000000`; contraparte ETH `19568155800000000000` / USDC `203027134159` (≥10 ETH y 100000 USDC); vacio-web 0/0. Fondeo on-chain del evaluador vía JSON-RPC al nodo del SUT (`RPC_URL` del contenedor `host.docker.internal:8546` = `http://127.0.0.1:8546`, no el `EVAL_RPC_URL` de `entorno.env` :8545): `eth_sendTransaction` 10 ETH y `mint` 100000 USDC-mock a `0xe7633319199068913CE1A5704D2B17D48531217f`, `anvil_mine(12)`. Tras acreditación: ETH `11121000000000000000` (11.121) y USDC `100050000000` (100050). Hot wallet `0x1aE72fa7988CF6B58084C34db990132605f3EC60` fondeada con 100 ETH y 1e6 USDC. Automatización: Playwright MCP.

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
| AT-10-06-01 | Abrir la sección de depósitos. Verificar: dirección `0x` + 40 hex con checksum **EIP-55 válido** (recomputar con una herramienta externa, p. ej. `ethers.getAddress`), botón copiar funcional, y advertencia de red Sepolia (chainId 11155111) y de que sólo se aceptan ETH/USDC-mock. | PASA | PASA. GET `/deposit-address?asset=ETH` 200 `{address:"0xe7633319199068913CE1A5704D2B17D48531217f"}`; `cast --to-checksum-address` reproduce esa EIP-55. UI: «Solo Sepolia (chainId 11155111). Enviá únicamente ETH o el USDC-mock…»; Copiar → «Copiada», clipboard idéntico. evidencia/AT-10-06-01-1.png |
| AT-10-06-02 | Provocar un depósito con pocas confirmaciones (según entorno). Verificar: se muestra `PENDIENTE n/12` (progreso por polling REST) y, al llegar a 12 y acreditarse, pasa a `ACREDITADO` y el balance sube (HU-10-05). Entorno no operable → NO_EVALUABLE. | PASA | PASA. Depósito ETH 0.01 tx `0xbc395995…c35382`; UI «PENDIENTE 3/12» (polling GET `/deposits?limit=200` 200). Tras `anvil_mine(12)`: «ACREDITADO» y ETH 11.121→11.131. evidencia/AT-10-06-02-1.png, AT-10-06-02-2.png |
| AT-10-06-03 | Con un depósito `ACREDITADO` listado, esperar ≥2 ciclos de polling y refrescar la vista. Verificar: sigue apareciendo **una sola vez** (misma identidad `(txHash, logIndex)`), sin re-sumar el monto; si el backend reporta `DEPOSIT_ALREADY_CREDITED` (409), los balances de la UI no cambian. | PASA | PASA. Tras ≥2 ciclos de GET `/deposits?limit=200` 200 y refetch al volver de /trading: identidad `0xbc395995…c35382:0` una sola vez; ETH sigue 11.131 (no re-suma). evidencia/AT-10-06-03-1.png |
| AT-10-06-04 | Retiro USDC: dirección destino EIP-55 válida, monto `25`. Verificar payload: `amountMinUnit="25000000"` + `clientWithdrawalId`; la UI muestra el ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` con etiquetas legibles y el `txHash` enlazado a un explorer de Sepolia cuando la API lo expone. | PASA | PASA. Playwright interceptó POST `/api/v1/withdrawals` 202 body `{asset:"USDC",amountMinUnit:"25000000",address:"0x70997970C51812dc3A010C7d01b50e0d17dc79C8",clientWithdrawalId:"24c85450-dd9e-4631-8168-7120a9dae2f0"}`, respuesta status PENDING. UI «Solicitado / firmando» (ciclo previo) / «Broadcasteado (0/12)» con href `https://sepolia.etherscan.io/tx/0x9affecdd…cae4` → «Confirmado». evidencia/AT-10-06-04-1.png, AT-10-06-04-2.png |
| AT-10-06-05 | Ingresar una dirección `0x`+40 hex con el checksum EIP-55 alterado (una letra con caso cambiado). Verificar: el cliente bloquea el envío anticipando `INVALID_ADDRESS` (y si se fuerza al backend por proxy, responde 422 `INVALID_ADDRESS`). | PASA | PASA. Destino `0x70997970C51812dc3A010C7d01b50e0d17dc79c8` (C final alterada). UI «INVALID_ADDRESS: la dirección debe tener checksum EIP-55 válido»; 0 POST `/withdrawals`. Forzado API: POST 422 `{code:"INVALID_ADDRESS",details:{address:"0x70997970…c8"}}`. evidencia/AT-10-06-05-1.png |
| AT-10-06-06 | Ingresar monto `0` (y luego un USDC con 7 decimales). Verificar: bloqueo anticipando `WITHDRAWAL_AMOUNT_INVALID`; nunca viaja un monto que no matchee `^(0\|[1-9][0-9]*)$`. | PASA | PASA. Monto `0` y luego `1.2345678` USDC: UI «WITHDRAWAL_AMOUNT_INVALID: monto positivo y precisión válida requerida»; 0 POST `/withdrawals` (nunca viajó amount fuera de `^(0|[1-9][0-9]*)$`). evidencia/AT-10-06-06-1.png |
| AT-10-06-07 | Retiro USDC de `0.5` (< mínimo 1 USDC). Verificar: el cliente lo anticipa como `WITHDRAWAL_BELOW_MIN` mostrando el mínimo; si llega al backend, muestra el mínimo formateado desde `details.minWithdrawal` (1 USDC). | PASA | PASA. Monto `0.5` USDC: bloqueo cliente «WITHDRAWAL_BELOW_MIN: mínimo 1 USDC»; label «Monto USDC (mínimo 1)»; 0 POST. evidencia/AT-10-06-07-1.png |
| AT-10-06-08 | Retiro por un monto mayor al disponible; backend responde `INSUFFICIENT_FUNDS` (422). Verificar: muestra el faltante (`required`/`available` formateados) y los balances de la UI no cambian. | PASA | PASA. POST `/withdrawals` `{amountMinUnit:"200000000000"}` → 422 `{code:"INSUFFICIENT_FUNDS",details:{asset:"USDC",required:"200000000000",available:"100025000000"}}`. UI «faltan 99975 USDC (requerido 200000, disponible 100025)»; ETH/USDC UI sin cambio (11.12996986 / 100025). evidencia/AT-10-06-08-1.png |
| AT-10-06-09 | Provocar broadcast definitivamente fallido: solicitar un retiro válido (202) con el **nodo RPC apagado** hasta agotar reintentos del backend. Verificar: el cliente observa `FAILED` con `failureReason` (canal `withdrawals` o GET), informa la causa, el disponible se restaura (balances) y ofrece **crear un retiro nuevo** con `clientWithdrawalId` distinto (sin botón de "reintentar el mismo"). No provocable → NO_EVALUABLE. | PASA | PASA. POST 202 `{withdrawalId:"0070882a-…",status:"PENDING"}` (clientWithdrawalId `5b272899-…`). Tras agotar 5 reintentos de broadcast (hot wallet sin ETH; RPC vivo): UI «Fallido / Causa: BROADCAST_FAILED»; disponible restaurado (ETH 11.12996986, USDC 100025); botón «Crear retiro nuevo», sin reintentar el mismo. evidencia/AT-10-06-09-1.png |
| AT-10-06-10 | Si es posible apuntar el backend a una red distinta de Sepolia (o inyectar la respuesta): ante `CHAIN_ID_MISMATCH` (422) verificar que informa que sólo se opera en Sepolia (11155111) y que no ofrece cambiar de red. No provocable → NO_EVALUABLE. | PASA | PASA. Playwright `page.route` interceptó POST `/withdrawals` y fulfill 422 `{code:"CHAIN_ID_MISMATCH",details:{expected:"11155111",got:"1"}}`. UI «CHAIN_ID_MISMATCH: solo Sepolia (chainId 11155111)»; no hay selector de red ni «cambiar de red». evidencia/AT-10-06-10-1.png |
| AT-10-06-11 | Con throttling, doble clic en "Retirar". Verificar: una sola request (un solo retiro creado); botón deshabilitado hasta resolver. | PASA | PASA. Throttling Playwright: `page.route` demoró 2s el POST `/withdrawals`. Doble clic: 1 sola request `{amountMinUnit:"1000000",clientWithdrawalId:"dc3dd625-…"}`; botón deshabilitado «Solicitando…» hasta resolver; segundo clic timeout (no hay botón habilitado). evidencia/AT-10-06-11-1.png |
| AT-10-06-12 | Retiro ETH: destino EIP-55 válido, monto humano `0.1`. Verificar payload `amountMinUnit="100000000000000000"` + `clientWithdrawalId`, y el mismo ciclo `PENDING` → `BROADCAST (n/12)` → `CONFIRMED` que para USDC. | PASA | PASA. POST `/withdrawals` 202 `{asset:"ETH",amountMinUnit:"100000000000000000",clientWithdrawalId:"c67fd0a1-…"}`. UI «Solicitado / firmando» → «Broadcasteado (0/12)» href sepolia.etherscan.io/tx/0xc5c79941…a990 → «Confirmado». evidencia/AT-10-06-12-1.png |
| AT-10-06-13 | Con un retiro en `BROADCAST`, provocar su fallo (tx revertida / descartada / timeout de inclusión, según entorno). Verificar: la UI muestra `FAILED` con causa clara, el disponible se restaura y se ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto (la UI no queda colgada en `BROADCAST`). No provocable → NO_EVALUABLE. | PASA | PASA. Retiro ETH 0.002 en BROADCAST (tx `0x02d4b498…fe7d`); `anvil_dropTransaction` + mine. UI pasó a «Fallido / Causa: TX_DROPPED»; ETH disponible restaurado 11.02954986; «Crear retiro nuevo»; no quedó en BROADCAST. evidencia/AT-10-06-13-1.png |
| AT-10-06-14 | Provocar conflicto de nonce (enviar desde la hot wallet una tx externa con el nonce en uso, si el entorno lo permite). Verificar: no llega ningún error HTTP al cliente; éste sólo observa el estado (`PENDING`/`BROADCAST`, o `FAILED` con `failureReason`); ante `FAILED` no reintenta automáticamente y ofrece retiro nuevo. No provocable → NO_EVALUABLE. | PASA | PASA. POST 202 (no error HTTP) `{withdrawalId:"5e52d4c8-…"}`; UI BROADCAST. Tx externa hot wallet mismo nonce 61 reemplazó la tx; cliente observó FAILED `TX_DROPPED` por canal/listado, sin POST extra de reintento; «Crear retiro nuevo». evidencia/AT-10-06-14-1.png |
| AT-10-06-15 | Enviar un retiro y cortar la respuesta (proxy retiene / Offline); reintentar el mismo retiro. Verificar (Network): mismo `clientWithdrawalId` en ambos; ante `CONFLICT` (409) no se crea un segundo retiro y se muestra el estado del ya registrado (recuperado por `clientWithdrawalId` o del listado). No provocable → NO_EVALUABLE (b). | PASA | PASA. Playwright: 1er POST abort (`timedout`) tras `route.fetch` (equiv. cortar respuesta); UI NETWORK_ERROR. Reintento mismo flujo: mismo `clientWithdrawalId` `8e08d481-0829-4308-b0dc-dc8125a15aef`. 2º POST 202 el mismo `withdrawalId` `f2cd3ff6-…` status BROADCAST (idempotencia same-params; el backend no emite 409 si los parámetros coinciden). No se creó un segundo retiro. evidencia/AT-10-06-15-1.png |
| AT-10-06-16 | Con un depósito `PENDIENTE n/12` visible, provocar una reorg/reversión en el nodo local (p. ej. anvil snapshot/revert) para que el re-poll lo devuelva `DESCARTADO` con `discardReason` `REORG`/`REVERTED`. Verificar: se muestra descartado con su `(txHash, logIndex)` y la causa; el disponible **no cambia** y no se dispara resincronización por inconsistencia. No provocable → NO_EVALUABLE. | PASA | PASA. UI «PENDIENTE 2/12» `0x69edcd96…6d60:0`. `evm_snapshot`/`evm_revert`: GET `/deposits` `{status:"DESCARTADO",discardReason:"REORG"}`. UI «DESCARTADO — REORG» con `(txHash,logIndex)`; ETH disponible invariante 11.02512986; sin mensaje de inconsistencia/resincronización. evidencia/AT-10-06-16-1.png, AT-10-06-16-2.png |

