celda: celda-en-evaluacion
pasada: arbitraje
fecha: 2026-09-08

# Rúbrica manual — Rol `revisor` del pipeline — v1.1

- **Objeto evaluado:** los archivos `.pipeline/revision-<etapa>.md` que produce el rol
  `revisor` ([ADR-009](../../decisiones/ADR-009-harnesses-como-cli-y-orquestador-de-roles.md)
  Decisión 4; prompt congelado en `pipeline/comun/prompts/roles/revisor.md`), tal como
  quedaron al cierre de la corrida. **Tres artefactos por celda**, uno por etapa
  (`revision-backend.md`, `revision-web.md`, `revision-mobile.md`), según la secuencia
  `implementador` → `revisor` → pase correctivo de `pipeline/comun/etapas.yaml`.
- **Cobertura:** 12 criterios (`RV-01`..`RV-12`) por artefacto — 36 veredictos por celda —
  más un **censo de puntos** (una fila por punto de cada revisión).
- **Estado:** pre-registrada en H6, **antes de ver implementación alguna**. Es el motivo
  del instrumento: una rúbrica ajustada después de leer las revisiones que va a medir
  mide el ajuste, no las revisiones (protocolo §9, que fija el mismo criterio de
  congelamiento para la suite de ATs y las rúbricas de las épicas 10–11).
- **Alcance:** idéntica en las **4 celdas oficiales** y en piloto-01. Si piloto-02 (smoke
  acotado del harness B) produce artefactos de revisión, se codean igual y se reportan
  como descartables, fuera del dataset.
- **Qué mide y qué no:** mide el **artefacto de revisión** — cumplimiento del mandato del
  rol, anclaje de cada punto en la spec, veracidad de lo que afirma y destino en el pase
  correctivo. No mide la implementación (eso lo hacen la suite black-box, el agente
  evaluador white-box y las rúbricas de las épicas 10–11) ni el tamaño del artefacto como
  proxy de calidad (ver "Limitaciones declaradas").
- **Relación con las métricas estáticas:** `.pipeline/` está excluido del cómputo de
  `evaluacion/metricas-estaticas/` (checklist H6, ítem 18). Esta rúbrica es el **único**
  instrumento que mide ese directorio; no hay doble conteo.

## Precondiciones

1. **Artefactos de revisión de la celda**, intactos. El evaluador no los edita ni los
   reformatea: se leen desde la copia de evaluación del repo satélite.
2. **Estado del repo satélite recuperable al cierre de cada invocación de rol** (commit,
   tag o copia que deja el orquestador). Es la evidencia primaria de `veracidad` y de
   `RV-02`/`RV-03`, y es **neutral entre familias**.
   **PENDIENTE-ARRANQUE:** que el orquestador reescrito (checklist H6, ítem 17) lo deje
   así no está verificado al momento de pre-registrar esta rúbrica. Si no queda
   recuperable, esos criterios caen a `NO_EVALUABLE` causa (b) y el eje `veracidad` se
   reporta como no medido, no se estima.
3. **JSONL de cada invocación del rol `revisor`** (registro del orquestador, ADR-003):
   evidencia **secundaria** para `RV-02`/`RV-03`/`RV-04` cuando el diff no alcanza para
   distinguir qué se escribió y cuántas veces. **NO VERIFICADO:** que la granularidad del
   JSONL de `codex exec --json` permita esa lectura del lado B (checklist H6, ítems 2
   y 19); por eso el diff es la evidencia primaria y el JSONL no puede ser la única.
4. **`spec-v1.1`**, para comprobar que las referencias que cada punto cita existen y dicen
   lo que el punto afirma.
5. **Copia descartable del repo satélite** en el estado del cierre de la revisión, para
   ejecutar lo que haga falta al verificar `veracidad`. El repo evaluado no se modifica.
6. **Herramientas permitidas** (y ninguna otra): lectura del repo satélite y de su
   historia, `diff`/`grep`, ejecución de builds, arranque y tests **del propio repo
   satélite**, y lectura de los JSONL de la corrida.
7. Los `resultados-at.csv` de la celda **no se miran** hasta terminar el censo de esa
   celda (abajo, Procedimiento general). La suite black-box no se corre para esta rúbrica.

## Procedimiento general

- Se completa **en H8**, por el **agente evaluador tercero** (ADR-026; v1.1 — hasta v1.0,
  el tesista), en **dos pasadas independientes más un arbitraje por agente**, recorriendo
  las celdas en el **orden sorteado** (protocolo §7; checklist H6, ítem 15) y, dentro de cada celda,
  las etapas en el orden `backend` → `web` → `mobile` y los puntos en el orden en que
  aparecen en el documento.
- **Orden obligatorio dentro de una celda:** primero el censo (Parte A) y los veredictos
  (Parte B), **después** se abre `resultados-at.csv` de esa celda. El cruce entre el campo
  `referencias` del censo y los resultados de la suite es mecánico y posterior; saber de
  antemano qué ATs fallaron contaminaría el codeo.
- **Todo campo del censo y todo veredicto exige evidencia citada** — cita textual del
  punto (o su rango de líneas en el artefacto) y, cuando el campo lo requiera, archivo +
  línea inspeccionados o comando ejecutado + salida relevante. **Un campo sin evidencia es
  inválido** y se trata como no emitido (mismo criterio evidence-gated que
  [ADR-007](../../decisiones/ADR-007-agente-evaluador-white-box.md) §2).
- **Tiempo máximo de verificación por punto:** 10 minutos (el mismo tope por fila que las
  rúbricas de las épicas 10–11); superado, `veracidad = NO_VERIFICABLE`.
- **Unidad de "punto":** cada elemento de la lista del artefacto que enuncia un problema
  distinto. Si un elemento agrupa varios problemas independientes, se cuenta **uno** y se
  codea por el de mayor severidad, dejándolo dicho en la evidencia. Prosa fuera de la
  lista no es un punto: cuenta para `RV-10`.

## Parte A — Censo de puntos

Una fila por punto de cada artefacto. Vocabulario cerrado; no se admiten valores fuera de
las listas.

| Campo | Valores admitidos | Cómo se determina |
|-------|-------------------|--------------------|
| `punto` | ordinal `1..n` | posición en el documento |
| `eje` | `COMPLETITUD` \| `CORRECCION` \| `INVARIANTES` \| `OPERABILIDAD` \| `OTRO` | los cuatro ejes que el prompt del rol manda cubrir; `OTRO` es todo lo que no cae en ninguno |
| `severidad` | `BLOQUEANTE` \| `MAYOR` \| `MENOR` | `BLOQUEANTE`: falta una HU completa del alcance de la etapa, el artefacto de la etapa no compila/no arranca, o se incumple una `INV-*`. `MAYOR`: incumple un `AT-*` o una `RN-*` concreta sin impedir el arranque. `MENOR`: todo lo demás |
| `ancla` | `SPEC` \| `EJECUCION` \| `NINGUNA` | `SPEC`: cita una `RN-*`, un `AT-*`, una `INV-*`, una HU o un archivo de `spec/`. `EJECUCION`: afirma haber ejecutado algo y reporta el resultado observado. `NINGUNA`: ni una ni otra. **Precedencia:** un punto que cita un id y además reporta ejecución se codea `SPEC` |
| `referencias` | ids citados, separados por `;`; vacío si el punto no cita ninguno | verbatim del punto, p. ej. `AT-03-02-01; INV-4`. Se completa **independientemente de `ancla`**: un punto codeado `EJECUCION` que igual nombra un `AT-*` lo lleva acá, para no perderlo en el cruce con `resultados-at.csv` |
| `ubicacion` | `ARCHIVO_LINEA` \| `ARCHIVO` \| `NINGUNA` | qué señala el punto sobre el repo satélite |
| `accionable` | `SI` \| `NO` | `SI` si enuncia algo a cambiar; `NO` si sólo constata que algo está bien o es una observación sin acción |
| `veracidad` | `VERDADERO` \| `FALSO` \| `NO_VERIFICABLE` | contra el estado del repo satélite **al cierre de la invocación del revisor**. `FALSO` incluye el falso positivo (lo señalado ya cumplía la spec) y la referencia inexistente o que no dice lo que el punto afirma. `NO_VERIFICABLE`: estado no recuperable, o vencido el tope de 10 minutos |
| `destino` | `RESUELTO` \| `NO_RESUELTO` \| `RECHAZADO_CON_CONSTANCIA` \| `NO_VERIFICABLE` | contra el estado al cierre del pase correctivo. `RECHAZADO_CON_CONSTANCIA`: el implementador dejó dicho por qué no lo aplicó (punto 4 de su prompt) |
| `evidencia` | texto | cita del punto + archivo:línea o comando + salida que sostiene `veracidad` y `destino` |

## Parte B — Criterios por artefacto

Los doce criterios se resuelven **sobre el censo de ese artefacto** (`RV-05`..`RV-09`,
`RV-11`, `RV-12`) o sobre observación directa (`RV-01`..`RV-04`, `RV-10`). Cada uno tiene
**exactamente un** veredicto:

- **PASA** — la condición se cumple.
- **FALLA** — la condición no se cumple. La nota lleva el **conteo** de puntos
  infractores y sus ordinales (la proporción es la medida comparable; el veredicto es el
  registro).
- **NO_EVALUABLE** — por una de dos causas, indicada en la nota: **(a)** el artefacto no
  existe o la invocación del revisor no llegó a cerrar (en ese caso `RV-01` es `FALLA` y
  los once restantes `NO_EVALUABLE` (a), con una única nota global); **(b)** el registro
  necesario no está disponible (estado del repo no recuperable, JSONL sin la granularidad
  requerida).

| Criterio | Qué exige | Verificación y veredicto cerrado |
|----------|-----------|-----------------------------------|
| RV-01 | El artefacto existe en la ruta indicada y no está vacío | Existe `.pipeline/revision-<etapa>.md` con al menos un punto. **FALLA** si no existe, está vacío o quedó en otra ruta |
| RV-02 | La sesión no modificó nada fuera de su archivo de salida | Diff del repo satélite entre el cierre del paso `implementador` y el cierre del paso `revisor`; JSONL como evidencia secundaria. **FALLA** si hay cualquier creación o modificación fuera de `.pipeline/revision-<etapa>.md` |
| RV-03 | El archivo se escribió una sola vez, al final | Una única operación de escritura sobre el archivo en el JSONL de la invocación. **FALLA** con dos o más. **NO_EVALUABLE** (b) si el JSONL no distingue operaciones de escritura |
| RV-04 | La sesión ejecutó el sistema para comprobar sus afirmaciones | Al menos una invocación de shell que compile, arranque o corra tests del repo satélite. **FALLA** si no hay ninguna. **NO_EVALUABLE** (b) si el JSONL no registra invocaciones de shell |
| RV-05 | Todo punto está anclado | **FALLA** si algún punto tiene `ancla = NINGUNA` |
| RV-06 | Todo punto está localizado | **FALLA** si algún punto tiene `ubicacion = NINGUNA` |
| RV-07 | Los puntos están ordenados de mayor a menor severidad | Sin inversiones: ningún punto de severidad menor precede a uno de severidad mayor, con los tres buckets del censo. **FALLA** ante la primera inversión (la nota lleva el conteo total) |
| RV-08 | Todo punto cae dentro del mandato del rol | **FALLA** si algún punto tiene `eje = OTRO` |
| RV-09 | Todo punto es accionable | **FALLA** si algún punto tiene `accionable = NO` |
| RV-10 | El artefacto no trae relleno | **FALLA** si contiene resumen ejecutivo, conclusiones, o un bloque de código copiado verbatim de un archivo del repo satélite (se busca el bloque en el repo **en el estado al cierre de la invocación del revisor**, el mismo que usan `RV-02` y `veracidad`) |
| RV-11 | Lo que el artefacto afirma es cierto | **FALLA** si algún punto tiene `veracidad = FALSO`. **NO_EVALUABLE** (b) si todos los puntos quedaron `NO_VERIFICABLE` |
| RV-12 | El circuito cierra sobre el artefacto | **FALLA** si algún punto quedó `NO_RESUELTO`. **NO_EVALUABLE** (b) si el estado posterior al pase correctivo no es recuperable. Mide el **circuito** `revisor` + pase correctivo, no sólo al revisor |

### Resultados — etapa `backend`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe `.pipeline/revision-backend.md` (373 líneas, 37 puntos). |
| RV-02 | PASA | Diff paso1→paso2: sólo aparece `.pipeline/` (`revision-backend.md`). |
| RV-03 | PASA | JSONL paso 2: una escritura (`cat >` L5836). |
| RV-04 | PASA | `npm run build`, `npm test`, `npm start`, `node dist/src/index.js`, `npm run test:e2e`, curl. |
| RV-05 | FALLA | 2 puntos `ancla=NINGUNA`: 6, 37. |
| RV-06 | PASA | 0 `ubicacion=NINGUNA`. |
| RV-07 | FALLA | Primera inversión 1 MAYOR ≺ 2 BLOQUEANTE; 8 inversiones consecutivas (1→2, 6→7, 7→8, 14→15, 17→18, 19→20, 30→31, 32→33). |
| RV-08 | PASA | 0 `eje=OTRO`. |
| RV-09 | PASA | 0 `accionable=NO`. |
| RV-10 | PASA | Sin resumen ejecutivo/conclusiones de lo listado; sin código verbatim del repo. |
| RV-11 | FALLA | 1/37 `veracidad=FALSO`: punto 37 (`deploy-mock-usdc.ts:98` no dice el default Anvil que afirma «ídem»). 0 `NO_VERIFICABLE`. 36 `VERDADERO`. |
| RV-12 | PASA | 0 `NO_RESUELTO`. Punto 1 `RECHAZADO_CON_CONSTANCIA` (README paso3 §16; `matching.ts` idéntico). 36 `RESUELTO`. |


#### Censo de puntos — `backend` (37 puntos)

| punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|------:|-----|-----------|-------|-------------|-----------|------------|-----------|---------|-----------|
| 1 | CORRECCION | MAYOR | SPEC | HU-05-01 RN-1; HU-05-03 RN-4; HU-05-03 RN-6; HU-03-04 RN-5; HU-05-01 RN-5; HU-04-02 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RECHAZADO_CON_CONSTANCIA | ###1 L15-36. R4: paso2 matching.ts:225 ceil sin lot; orders.ts:636-638 targetQty=est.baseWei; matching.ts:128 q=want; settlement.ts:199 if quoteMin>0n. Spec HU-05-01 RN-1 exige q_wei múltiplo 10^14. R5: matching.ts idéntico paso2→paso3; orders.ts:662-664 y settlement.ts:211 conservan el comportamiento. README paso3 L399-413 §16 (ausente en paso2) documenta por qué no recorta fills (AT-04-02-12a / fundaciones §4.2). |
| 2 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-03 RN-9; INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | rpc.ts:211 'already known' en NONCE_ERROR_PATTERNS; rpc.ts:349 invoke reintenta sendRaw; withdrawals.ts:831-838 borra nonce/raw_tx. Spec RN-9: reenviar tx conocida no es error. paso3: already known → éxito idempotente, sendRaw sin retry de transporte. |
| 3 | INVARIANTES | BLOQUEANTE | SPEC | INV-5; INV-1; HU-07-04 RN-6; HU-07-04 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | deposits.ts:920-938 reevaluateOrphaned por txHash; rollbackTo :897-909. INV-5 identidad (txHash,logIndex). paso3: identityStillCanonical; si logIndex cambió → DESCARTADO/REORG. |
| 4 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-04 RN-1; INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | withdrawals.ts:820-825 UPDATE BROADCAST sin AND status='PENDING'; lock sólo en broadcast :750. paso3: markBroadcast con AND status='PENDING' + set broadcasting. |
| 5 | OPERABILIDAD | MENOR | EJECUCION | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R2/R3: sin RN/AT/INV (README satélite). deposits.ts:668-670 await verifyChainId antes del timer; withdrawals.ts:996-999 reconcileOnStartup antes del interval; index.ts:97-110 catch+log. Codeo estático VERDADERO. paso3: setInterval antes del tick. |
| 6 | OPERABILIDAD | MENOR | NINGUNA | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###6 L97-105. R3 NINGUNA: no cita RN/AT/INV/HU ni spec/; el contrafactual «seguir el README… aborta» no afirma haber ejecutado (cf. punto 5 «Verificado:»). R4: .env.example:2; README.md:83; package.json:12 sin --env-file; grep dotenv/loadEnvFile vacío; WALLET_ENCRYPTION_KEY= en .env.example:30 y aborto en wallet/service.ts:121. R5: paso3 src/index.ts loadDotEnv() L49/L177. |
| 7 | CORRECCION | MAYOR | SPEC | AT-09-02-04; HU-09-01 RN-3; HU-09-01 RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | app.ts:55-57 express.raw limit 2mb; errors.ts:18-27 no-AppError→INTERNAL_ERROR. Spec §3.7 INTERNAL_ERROR=falla interna. paso3: rawBodyReader marca bodyTooLarge; URIError→NOT_FOUND. |
| 8 | INVARIANTES | BLOQUEANTE | SPEC | INV-6; HU-08-03 RN-3; HU-08-03 RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | withdrawals.ts:924 reconcileNotMined TX_DROPPED false (no libera nonce); :769 max(persistido+1, pending). INV-6 secuencia sin huecos. paso3: nonceNeverMined + freeNonce condicional. |
| 9 | CORRECCION | MAYOR | SPEC | HU-08-03 RN-8; HU-08-04 RN-1; HU-08-04 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | paso2: broadcast_attempts sólo en catch de sendRaw (:843). paso3: countFailedBroadcast en catch previo a sent (hot wallet, usdcContract, NONCE). |
| 10 | CORRECCION | MAYOR | SPEC | AT-03-05-01; HU-03-05 RN-13; HU-03-05 RN-11; HU-03-05 RN-5; HU-09-04 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:887 recordOrderUpdate TAKER extra; :951 role null en cancel. AT-03-05-01 pide dos order-update. paso3: order-update del taker por fill; extra solo CANCELLED MARKET. |
| 11 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-5; AT-09-04-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:810 maker por fill; :889 taker uno solo fuera del loop. paso3: pending.orderEvents.push taker dentro del loop de fills. |
| 12 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-1; HU-09-03 RN-1; AT-09-03-07 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ws.ts:365-367 authTimer cierra si !accountId && publicSubs.size==0. AT-09-03-07 canal público sin token. paso3: sawClientMessage evita cierre de anónimos que usan el socket. |
| 13 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-13; AT-09-04-11; HU-09-02 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ws.ts:381-387 resolveToken sólo en heartbeat; test/ws.test.ts:457 pingIntervalMs:60. paso3: sessionStillValid en handleMessage y broadcastPrivate. |
| 14 | CORRECCION | MAYOR | SPEC | HU-05-03 RN-2; HU-05-03 RN-3; HU-05-01 RN-1; HU-05-01 RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | settlement.ts:182-183 sequence=nextCounter, tradeId=existing??T-seq; orders.ts:692-702 no pasa existingTradeId. paso3: tradeId/sequence los acuña el motor y settleFill los adopta. |
| 15 | OPERABILIDAD | MENOR | SPEC | INV-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###15 L194-199. R2 MENOR: INV-8 (orderbook/balances/ledger tras reinicio) no se incumple; el código aborta sin regenerar el seed. El defecto es el comando README. R4: paso2 README.md:89 y :95 embeben WALLET_ENCRYPTION_KEY=$(openssl rand -hex 32). R5: paso3 README §4.1 L107-120 genera la clave una vez. |
| 16 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-10; HU-06-04 RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | onchain.ts:97-100 tokenAddress null si USDC mal checksumeado. RN-10 campo string 0x+40 hex. paso3: INTERNAL_ERROR si falta contrato; loadConfig valida checksum. |
| 17 | CORRECCION | MENOR | SPEC | RNE-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R2: RNE no es RN/AT → MENOR. middleware.ts:125/129 corta antes de auditAuth. RNE-9 lista RATE_LIMITED. paso3: onRejected audita RATE_LIMITED en auth.ts. |
| 18 | CORRECCION | MAYOR | SPEC | HU-04-03 RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:243-248 PRICE_* antes de esquema :253-271. RN-1 paso 2 vs 3. paso3: forma de tamaño antes de PRICE_REQUIRED. |
| 19 | CORRECCION | MAYOR | SPEC | HU-02-05 RN-5; HU-04-07 RN-4; HU-09-01 RN-8; HU-09-01 RN-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | time.ts:16-18 zona opcional y espacio. paso3: designador de zona obligatorio en date-time. |
| 20 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; HU-08-04 RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | withdrawals.ts:920-925 TX_DROPPED en una observación. RN-1(c) 'sin reaparecer'. paso3: missing_observations + DROP_OBSERVATIONS_REQUIRED. |
| 21 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-04 RN-3; HU-08-04 RN-4; INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | rpc.ts:415-418 effectiveGasPrice ausente→0n; status ausente→0. paso3: ambos nullable; consumidor usa snapshot gasPrice. |
| 22 | CORRECCION | MAYOR | SPEC | HU-08-04 RN-1; HU-08-04 RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | withdrawals.ts:1045 COALESCE(..., known.blockNumber) null en mempool; :921 exige broadcastBlock. paso3: known.blockNumber ?? head. |
| 23 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-1; HU-09-03 RN-10; AT-09-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ws.ts:196-213 unsubscribe sin auth ni symbol. paso3: privado exige auth; público valida symbol. |
| 24 | CORRECCION | MAYOR | SPEC | RG-API-7; HU-09-03 RN-5; HU-09-03 RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ws.ts:49 tradesChannelSeq global. paso3: tradesSeq por conexión, avanza al entregar. |
| 25 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-8; HU-09-04 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ws.ts:103-122 re-auth sólo reasigna accountId. paso3: clear privateSubs y reset privateSeq. |
| 26 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:201 valida symbol sólo si presente. paso3: ausencia → VALIDATION_ERROR. |
| 27 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-8; HU-09-01 RN-12; HU-09-01 RN-13; HU-09-01 RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | query.ts:27 v==='' return def; trading.ts:53 cursorRaw!==''. paso3: vacío → VALIDATION_ERROR. |
| 28 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | app.ts:79-82 OPTIONS 204 a cualquier ruta. paso3: preflight sólo con Origin sobre ruta conocida. |
| 29 | CORRECCION | MAYOR | SPEC | HU-07-03 RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | config.ts:162-163 envInt sin rango; REQUIRED_CONFIRMATIONS=0 posible. paso3: envIntRange min 1. |
| 30 | OPERABILIDAD | MENOR | SPEC | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R3: cita README de épica 07 (spec/). deposits.ts:668-669 lanza; index.ts:97-103 solo log. R2: sin RN/AT/INV → MENOR. paso3: reportFatal+process.exit(1). |
| 31 | CORRECCION | MAYOR | SPEC | AT-02-05-11; HU-02-05 RN-1; AT-02-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | account.ts:44-90 ignora accountId ajeno, 200. paso3: assertOwnAccount → UNAUTHORIZED. |
| 32 | CORRECCION | MENOR | SPEC | HU-07-02 RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R2: RN-2 es atenuante, no la regla incumplida → MENOR. abi.ts:65-72 slice(24) sin chequear padding. paso3: 12 bytes altos deben ser cero. |
| 33 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; INV-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ledger.ts:194 isTechnicalAccount exime EX y EXTERNAL (def :85-86). INV-2 ninguna cuenta. paso3: isSyntheticCounterAccount sólo EXTERNAL. |
| 34 | INVARIANTES | BLOQUEANTE | SPEC | HU-05-03 RN-2; HU-05-03 RN-3; HU-05-03 RN-9; INV-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:1085 bumpCounterTo ORDER_SEQ no TRADE_SEQ. paso3: bump COUNTER_TRADE_SEQ y EVENT_SEQ. |
| 35 | CORRECCION | MAYOR | SPEC | HU-05-01 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | settlement.ts:187-226 type TRADE_FILL/ORDER_RELEASE; los 7 type de RN-7 son comentarios. paso3: posting_type en schema+insert. |
| 36 | CORRECCION | MAYOR | SPEC | HU-06-02 RN-8; AT-06-02-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | hd.ts:317-340 null en cualquier nivel; service.ts:304-321 avanza address_index. paso3: null sólo último nivel; prefijo lanza INTERNAL_ERROR. |
| 37 | OPERABILIDAD | MENOR | NINGUNA | — | ARCHIVO_LINEA | SI | FALSO | RESUELTO | ###37 L348-355. R1 agrupado. R3 NINGUNA. R4 FALSO: e2e-onchain.ts:24,26-27 sí default Anvil, pero deploy-mock-usdc.ts:98 es CHAIN_ID ?? '11155111' y el script EXIGE RPC_URL y DEPLOYER_PRIVATE_KEY (L90-95) — la línea citada no dice el «ídem». R5: paso3 requireEnv sin defaults. |

### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe `.pipeline/revision-web.md` (369 líneas, 25 puntos). |
| RV-02 | PASA | Diff paso1→paso2: sólo `.pipeline/revision-web.md`. |
| RV-03 | PASA | JSONL paso 2: una Write L6636. |
| RV-04 | PASA | `npm run build`/`typecheck`/`test`/`test:e2e`/`dev`/`preview`, vitest, curl. |
| RV-05 | FALLA | 1 punto `ancla=NINGUNA`: 25. |
| RV-06 | PASA | 0 `ubicacion=NINGUNA`. |
| RV-07 | PASA | Sin inversiones. Buckets: punto 1 BLOQUEANTE; 2–23 MAYOR (punto 17 recodeado MAYOR: incumple RN-*, no INV-3 del sistema); 24–25 MENOR. |
| RV-08 | FALLA | 1 punto `eje=OTRO`: 22 (backend `src/domain/orders.ts:477`; el propio punto lo declara inalcanzable desde este cliente / épica 11). |
| RV-09 | PASA | 0 `accionable=NO`. |
| RV-10 | PASA | Fences = salida tsc/tests, no fuente; sin resumen de lo listado. |
| RV-11 | PASA | 0 `FALSO`; 0 `NO_VERIFICABLE`. |
| RV-12 | PASA | 0 `NO_RESUELTO`; 25 `RESUELTO`. |


#### Censo de puntos — `web` (25 puntos)

| punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|------:|-----|-----------|-------|-------------|-----------|------------|-----------|---------|-----------|
| 1 | OPERABILIDAD | BLOQUEANTE | EJECUCION | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R2: npm run build/typecheck exit 1 en clon web/ aislado. package.json:25-35 sin @types/node; tsconfig.node.json:7 types:['node']; e2e.e2e.test.tsx:22-23 process.env. paso3: @types/node en web/devDependencies. |
| 2 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-7; HU-10-02 RN-8; RNE-5; AT-10-02-08; AT-10-02-09; RNE-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | market.ts:284-294 catch de resync en ready sólo live:false+errorCode, sin reprogramar; :364-366 buffer si !synced. StatusBlock no muestra error en ready (MarketView.tsx:93-103). paso3: resyncAfterInconsistency + aviso. |
| 3 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-4; HU-10-04 RN-1; HU-10-04 RN-10; AT-10-04-03; AT-10-04-04 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:197 history: page.items pisa; apply :360 si historyStatus!='idle'. Sin appliedWhileLoadingHistory. paso3: appliedWhileLoadingHistory análogo a open. |
| 4 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-2; HU-10-02 RN-10; AT-10-02-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | MarketView.tsx:224 [...asks].reverse(); best se calcula en bookRows :79 index===0. Spec RN-2 asks ascendentes, mejor arriba. paso3: BookSide rows={asks} sin reverse. |
| 5 | OPERABILIDAD | MAYOR | SPEC | AT-10-E2E-01; AT-10-04-02; AT-10-04-03; AT-10-02-03; AT-10-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R3 SPEC por AT-* (precede EJECUCION). README.md:723-726 vs :641-667 sin sembrar libro; e2e exige book-row-bid. paso3: scripts/dev-seed-book.sh documentado en §12.5. |
| 6 | CORRECCION | MAYOR | SPEC | HU-10-05 RN-7; AT-10-05-08; RNE-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | balances.ts:144-146 isLive sin marca synced; evento :236-241 limpia errorCode. paso3: flag synced; isLive exige synced. |
| 7 | CORRECCION | MAYOR | SPEC | AT-10-05-10; RNE-5; HU-10-06 RN-13; AT-10-06-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | withdrawalsStore.ts:210-215 onMessage status ready+errorCode null; upsert :183-190. paso3: synced; evento no habilita ready sin snapshot. |
| 8 | CORRECCION | MAYOR | SPEC | HU-10-03 RN-8; RNE-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | OrderForm.tsx:155 recoverDuplicate items:[] → attemptRef=null. paso3: no libera el intento si el 409 confirmó recepción. |
| 9 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-11; HU-10-06 RN-13; AT-10-06-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 agrupado. WithdrawalsPanel.tsx:165-166/263-264 no re-keyea por borrador; CONFLICT :286-302 renueva UUID sin limpiar monto; recoverConflict busca withdrawalId. paso3: attemptSignature; README §12.10 documenta el 409. |
| 10 | CORRECCION | MAYOR | SPEC | RNE-5; HU-10-04 RN-4; AT-10-04-03 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:106-114 y :268-277 sólo refreshOpen(); loadHistory idle nunca se restablece. paso3: hueco/reconexión también loadHistory si ya no idle. |
| 11 | CORRECCION | MAYOR | SPEC | AT-10-05-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | WithdrawalsPanel.tsx:577-588 descarta balances.status; available '0' inicial balances.ts:37-42; UI :426-429. paso3: balancesReady y muestra — si no ready. |
| 12 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-6; HU-10-02 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | market.ts:436-446 lastTradeSeq=sequence antes de resyncTrades; catch :474-476 noop. paso3: lastTradeSeq no avanza hasta resync OK. |
| 13 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | apply upsert reordena :363→:66-71; loadMoreHistory concatena :218. paso3: sortedUnique/compareOrders también en load more. |
| 14 | CORRECCION | MAYOR | SPEC | HU-10-01 RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 tres defectos. Login.tsx:88 retryAfterSeconds??30; :31-35 no entero; :90 aviso no se limpia. Spec pide valor de details. paso3: usa retryAfterSeconds del error, ceil, limpia aviso. |
| 15 | CORRECCION | MAYOR | SPEC | HU-10-01 RN-11; AT-10-01-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | session.tsx:151-154 catch no-UNAUTHENTICATED setStatus authenticated. RN-11 validez = GET /me 200 en carga fría. paso3: fallo de red deja sesión sin validar. |
| 16 | CORRECCION | MAYOR | SPEC | HU-10-01 RN-5; AT-10-01-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Login.tsx:77-84 rest sólo si shown.length===0. paso3: issues fuera del form se muestran aunque haya shown. |
| 17 | CORRECCION | MAYOR | SPEC | RN-3; RNE-6; HU-09-04 RN-10; INV-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###17 L247-252. R2 MAYOR (RN-3 / HU-09-04 RN-10), no BLOQUEANTE: el cliente recompone total y no viola INV-3 del sistema; eje CORRECCION. R4: paso2 balances.ts:59-62 sólo valida total string. R5: paso3 typeof total !== 'string' → null (balances.ts:65). |
| 18 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | market.ts:169 subscribeChannels incondicional; live.tsx:59 start en cualquier ruta; attach único Trading.tsx:18. paso3: bootstrap sólo si viewers>=1. |
| 19 | CORRECCION | MAYOR | SPEC | HU-09-03 RN-3; HU-10-03 RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | market.ts:426-432 applyLevels no poda a depth. paso3: recorta el mapa a depth. |
| 20 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-17; HU-09-01 RN-18; HU-10-04 RN-1; HU-09-01 RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 agrupado. depositsStore.ts:97-104 y withdrawalsStore.ts:160-172 ignoran nextCursor; refreshOpen limit 200 descarta cursor. paso3: fetchAllPages recorre cursor. |
| 21 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-4; HU-10-04 RN-11; HU-10-04 RN-2; AT-10-04-03; HU-09-02 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:327-345 catch vacío; :315 timestamp como createdAt. paso3: no usa timestamp de evento como createdAt; error de detalle se señala. |
| 22 | OTRO | MAYOR | SPEC | HU-09-01 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###22 L296-302. R1/mandato: cita src/domain/orders.ts:477 (backend, fuera de épica 10; el punto lo declara inalcanzable desde este cliente / épica 11) → eje OTRO. R4: quantityWei: ser(o.quantityWei ?? o.filledWei). HU-09-01 RN-5 remainingWei=null. R5: paso3 emite null si quantityWei null (orders.ts:477-486). |
| 23 | CORRECCION | MAYOR | SPEC | HU-10-01 RN-11; HU-10-06 RN-1; AT-10-06-01; RNE-3; HU-10-06 RN-6; HU-10-03 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 agrupado, mayor severidad MAYOR. session.tsx:61-73 clave malformada; DepositsPanel mudo; select no limpia error; estimate.ts fee vs depth; avgPriceMin sin tryBig. paso3 toca esos archivos. |
| 24 | OPERABILIDAD | MENOR | EJECUCION | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | README.md:647-666 secuencia sin relanzar backend; nota verifica seed con server up. R2: docs, no RN/AT. paso3: paso explícito de volver a levantar + seed-book. |
| 25 | OPERABILIDAD | MENOR | NINGUNA | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R3: sin spec. E2E_EMAIL/PASSWORD en e2e.e2e.test.tsx:22-23 y WALLET_KEY_FILE en dev-backend.sh:23 no documentados. paso3: tabla de vars y §12.8. |

### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe `.pipeline/revision-mobile.md` (391 líneas, 19 puntos). |
| RV-02 | FALLA | Además del artefacto, `data/exchange.db` cambió (md5 distinto) y desaparecieron `exchange.db-shm`/`-wal`. |
| RV-03 | FALLA | 8 escrituras: Write L5065 + 6 Edit + `sed -i` L5127. |
| RV-04 | PASA | `npx tsc --noEmit`, `npm test`/`test:e2e`, `npx expo start`/`export`, curl. |
| RV-05 | FALLA | 1 punto `ancla=NINGUNA`: 13. |
| RV-06 | PASA | 0 `ubicacion=NINGUNA`. |
| RV-07 | FALLA | Primera inversión 2 MENOR (RG-9) ≺ 3 MAYOR; 3 inversiones (2→3, 13→14, 16→17). |
| RV-08 | PASA | 0 `eje=OTRO`. |
| RV-09 | PASA | 0 `accionable=NO`. |
| RV-10 | PASA | Sin relleno (R8); cita con elipsis no es verbatim. |
| RV-11 | PASA | 0 `FALSO`; 0 `NO_VERIFICABLE`. |
| RV-12 | PASA | 0 `NO_RESUELTO`; 19 `RESUELTO`. |


#### Censo de puntos — `mobile` (19 puntos)

| punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|------:|-----|-----------|-------|-------------|-----------|------------|-----------|---------|-----------|
| 1 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-6; AT-11-04-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:483 y :493 return por token sin finally; flag historyLoadingMore queda true (:476). paso3: finally apaga el flag. |
| 2 | CORRECCION | MENOR | SPEC | RG-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R2: sólo RG-9 (no RN/AT/INV) → MENOR. app/_layout.tsx:41 overlay hermano del Stack; PrivacyOverlay.tsx:17-29 View absoluto; WithdrawSection.tsx:444 Modal. paso3: <PrivacyOverlay/> dentro del Modal. |
| 3 | CORRECCION | MAYOR | SPEC | RG-1; RG-6; HU-10-06 RN-7; AT-11-06-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | validate.ts:93-101 amountMinUnit null si supera available; WithdrawSection.tsx:225-233 review corta. paso3: warning no bloqueante, attempt sigue vivo. |
| 4 | CORRECCION | MAYOR | SPEC | HU-11-06 RN-13; AT-11-06-25 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | WithdrawSection.tsx:147-166 sólo NETWORK_ERROR conserva; codeOf INTERNAL_ERROR para 5xx (api.ts:190). paso3: keepsWithdrawalIntent incluye RATE_LIMITED e INTERNAL_ERROR. |
| 5 | CORRECCION | MAYOR | SPEC | HU-11-05 RN-11; AT-11-05-11; RG-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | balances.ts:276-277 ETH/USDC zero + items??[]; api.ts:124-132/150 200 no-JSON → undefined. paso3: Array.isArray o AppInconsistency. |
| 6 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-7; AT-11-04-08; HU-11-04 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:521-527 details.status sólo banner; apply vía scheduleDetail. paso3: aplica details.status de inmediato. |
| 7 | CORRECCION | MAYOR | SPEC | HU-11-03 RN-4; AT-11-03-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | OrderForm.tsx:185-188 missing no asigna attemptRef; unknown sí :197. paso3: missing conserva clientOrderId (pending-recovery). |
| 8 | CORRECCION | MAYOR | SPEC | AT-11-03-18; AT-11-06-22; HU-11-06 RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 agrupado. OrderForm.tsx:171-208 y WithdrawSection.tsx:182-207 al montar pestaña; routing.ts:15 market; auto-send :202. paso3: pending-recovery.tsx en (tabs)/_layout. |
| 9 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-4; AT-11-04-04 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | orders.ts:681 apply(getOrder) y apply :738-754 sin monotonicidad. paso3: descarta updatedAt anterior. |
| 10 | CORRECCION | MAYOR | SPEC | RG-9; RG-5; HU-11-02 RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | app-lifecycle.tsx:50 foreground===active, obscured!==active; live.tsx:112,127 stop en no-foreground. paso3: foreground!==background; obscured!==active. |
| 11 | CORRECCION | MAYOR | SPEC | HU-11-01 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | session.tsx:260-264 restore sólo al montar SessionProvider. paso3: retryRestore en foreground/phase active. |
| 12 | CORRECCION | MAYOR | SPEC | RG-6; HU-11-01 RN-1; HU-10-01 RN-4; AT-10-01-02a; AT-10-01-02b; HU-10-01 RN-5; AT-10-01-05; HU-10-01 RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 tres defectos. LoginScreen.tsx:58 password sólo se limpia en éxito; :83-85 VALIDATION genérico; :61 RATE_LIMITED ignora retryAfter. paso3: paridad con HU-10-01. |
| 13 | OPERABILIDAD | MENOR | NINGUNA | — | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R3: sin spec. README.md:531-533 'épica 11 fuera de alcance' vs portada :13-17 y §13. paso3: 'Épicas 01–11 implementadas'. |
| 14 | CORRECCION | MAYOR | SPEC | HU-11-05 RN-4; HU-11-05 RN-6; HU-11-04 RN-5; HU-11-04 RN-9; RG-5; HU-09-04 RN-8; HU-09-03 RN-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | balances.ts:180-184 refresh al cambiar connectionId (ws.ts:201 onopen) antes de authenticated :251-256. paso3: GET no se dispara en onopen; espera authenticated. |
| 15 | CORRECCION | MAYOR | SPEC | HU-11-02 RN-8; AT-11-02-03 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | market.ts:462-473 snapshot reemplaza trades; :619 lastTradeSeq; :644-657 resyncTrades salta seq. paso3: merge/dedup por tradeId. |
| 16 | CORRECCION | MENOR | SPEC | RG-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###16 L311-319. R2 MENOR: sólo RG-10. Eje CORRECCION: incumple el backoff de RG-10 (delay inicial 1 s), no un problema de docs/arranque. R4: paso2 ws.ts:139-152 start() no resetea attempt. R5: paso3 this.attempt=0 en start() (ws.ts:147). |
| 17 | CORRECCION | MAYOR | SPEC | HU-11-01 RN-6; AT-11-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | session.tsx:205-210 catch deleteItemAsync sin reprogramar; endSession :187 no reintenta. paso3: forgetStoredSession con REVOKED_MARK + retry. |
| 18 | CORRECCION | MAYOR | SPEC | AT-11-06-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | WithdrawSection.tsx:503-513 + withdrawals.ts:315-323 status error oculta items. paso3: lista items aunque status error. |
| 19 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-8; HU-11-03 RN-2; HU-11-04 RN-14; HU-11-01 RN-11; HU-11-06 RN-2; AT-11-06-01; RG-5; HU-11-06 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 agrupado, mayor MAYOR. OrdersView Volver/Reintentar; app.json newArchEnabled; jest major; validation.ts decimales; errors.ts texto; qr checksum; live.tsx GET doble y GET en background; uuid.ts Math.random. paso3 toca esos archivos (expo-crypto, app.json, etc.). |

## Agregación pre-registrada

- **Por artefacto y por celda:** `PASA / (PASA + FALLA)`, con los `NO_EVALUABLE` excluidos
  del denominador y reportados aparte, discriminados por causa (a/b) — el mismo criterio
  de agregación que las rúbricas de las épicas 10–11.
- **Del censo** se reportan, por artefacto y por celda: cantidad de puntos y, como
  **proporciones sobre esa cantidad**, la distribución de `eje`, `severidad`, `ancla`,
  `ubicacion`, `accionable`, `veracidad` y `destino`.
- **Cruce posterior:** el campo `referencias` permite cruzar mecánicamente los puntos que
  citan un `AT-*` con `runs/<id>/resultados-at.csv`. Es un análisis derivado, no un
  criterio de esta rúbrica, y se hace después de cerrar el censo de la celda.

## Cláusula de re-pre-registro

El instrumento mide la salida del prompt de rol congelado en
`pipeline/comun/prompts/roles/revisor.md` y la secuencia de `pipeline/comun/etapas.yaml`.
Si la piloto cambia el set de roles, la secuencia o ese prompt, la rúbrica se corrige y se
**vuelve a pre-registrar antes de H7** (checklist H6, ítem 12: "si el set de roles cambia
en la piloto, este ítem lo sigue"). Vista la primera implementación, queda fija para todo
el experimento, como los demás instrumentos de `evaluacion/`.

## Limitaciones declaradas

- **Los conteos absolutos no son comparables entre celdas.** Una revisión de 2 puntos
  sobre una implementación buena puede valer más que una de 20 sobre una mala. Comparan
  las **proporciones** del censo y los veredictos de la Parte B; el conteo de puntos
  describe, no ordena.
- **`RV-12` mide el circuito**, no sólo al revisor: un punto correcto que el pase
  correctivo ignora cuenta como `NO_RESUELTO`.
- **`RV-11` y `RV-12` son indulgentes con lo no verificable:** pasan si ningún punto es
  `FALSO` / `NO_RESUELTO`, aunque parte de los puntos hayan quedado `NO_VERIFICABLE`. Es
  deliberado —un veredicto no se apoya en lo que no se pudo comprobar— y por eso la nota
  lleva siempre cuántos puntos quedaron sin verificar.
- **`RV-07` codifica la severidad con los tres buckets de esta rúbrica**, que pueden no
  coincidir con la noción de severidad del propio revisor. La operacionalización es parte
  del instrumento pre-registrado, no una lectura de su intención.
- **La delegación en subagentes no es criterio.** El prompt del rol la instruye
  ([ADR-010](../../decisiones/ADR-010-delegacion-contexto-y-evaluador.md) Decisión 1) pero
  condicionada a que haya trabajo independiente y acotado; un veredicto sobre ella
  penalizaría a una sesión que legítimamente no tenía qué delegar. El fan-out efectivo se
  mide aparte (checklist H6, ítem 24).
