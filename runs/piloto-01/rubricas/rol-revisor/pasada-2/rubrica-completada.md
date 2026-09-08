celda: celda-en-evaluacion
pasada: 2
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
| RV-01 | PASA | Existe snapshots/backend/paso2-revisor/.pipeline/revision-backend.md (373 líneas, 37 puntos ###1..###37). No vacío. |
| RV-02 | PASA | diff -rq paso1-implementador vs paso2-revisor: únicamente 'Only in paso2-revisor: .pipeline' (revision-backend.md). Nada fuera de .pipeline/revision-backend.md. |
| RV-03 | PASA | JSONL logs/backend.jsonl paso2 L3098-5846: una sola escritura, Bash L5836 `cat > /repo/.pipeline/revision-backend.md`. L5838 es git status/head (lectura). R6: 1 escritura. |
| RV-04 | PASA | R7: paso2 ejecutó el sistema. JSONL L3122 `npm run build`; L3124 `npm test`; L3735/4124 `node dist/src/index.js`; curls a /health y /api/v1; L4390 `npm run test:e2e`. |
| RV-05 | FALLA | 1/37 con ancla=NINGUNA: punto 37 (scripts/README, sin RN/AT/INV/HU ni spec/). Puntos 5 y 6 son EJECUCION (válido). |
| RV-06 | PASA | 0/37 con ubicacion=NINGUNA. Todos ARCHIVO_LINEA (src/…:N, README.md:N, scripts/…:N, package.json:12, .env.example:2). |
| RV-07 | FALLA | Inversiones de buckets (BLOQUEANTE>MAYOR>MENOR). Primera: punto 1 MAYOR precede a punto 2 BLOQUEANTE. Adyacentes: 1→2, 6→7, 7→8, 15→16, 17→18, 19→20, 30→31, 32→33 (8). R2 ignora etiquetas alta/media/baja del revisor. |
| RV-08 | PASA | 0/37 con eje=OTRO. Ejes: CORRECCION 26, INVARIANTES 7, OPERABILIDAD 4. |
| RV-09 | PASA | 0/37 con accionable=NO. Tensiones de spec (L359-373) no son puntos (R1: encabezados numerados ###1..37; prosa cuenta para RV-10). |
| RV-10 | PASA | R8: 0 bloques cercados. Intro L3-7 es estado de ejecución, no resumen de lo listado. Tensiones L359-373 no recapitulan los 37 puntos. Snippets cortos no coinciden como bloque verbatim de un archivo. |
| RV-11 | FALLA | 1/37 con veracidad=FALSO: punto 37 (deploy-mock-usdc.ts:98 no afirma el default Anvil). 0 NO_VERIFICABLE. 36 VERDADERO. |
| RV-12 | FALLA | 1/37 con destino=NO_RESUELTO: punto 1 (matching.ts idéntico; fills sub-lot no truncados). 36 RESUELTO. 0 NO_VERIFICABLE. 0 RECHAZADO_CON_CONSTANCIA. |

#### Censo de puntos — etapa `backend`

| punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|-------|-----|-----------|-------|-------------|-----------|------------|-----------|---------|-----------|
| 1 | CORRECCION | MAYOR | SPEC | HU-05-01 RN-1; HU-05-03 RN-4; HU-05-03 RN-6; HU-03-04 RN-5; HU-05-01 RN-5; HU-04-02 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | NO_RESUELTO | Artefacto ###1 L15-36. R4: paso2 matching.ts:225 ceil sin alinear a lot; orders.ts:636-638 targetQty=est.baseWei; matching.ts:128 q=want sin truncar; settlement.ts:199 if (quoteMin>0n) omite asientos quote. Spec HU-05-01 RN-1 pide q_wei múltiplo de 10^14. R5: matching.ts UNCHANGED paso2→paso3; orders.ts sigue asignando targetQty=est.baseWei (paso3:661-665); settlement.ts:211 conserva if (quoteMin>0n). No se truncó el fill a LOT_SIZE. |
| 2 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-03 RN-9; INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###2 L38-52. R4: paso2 rpc.ts:211 'already known' en NONCE_ERROR_PATTERNS; rpc.ts:349 invoke() reintenta sendRaw; withdrawals.ts:831-838 borra nonce/raw_tx. HU-08-03 RN-9: reenviar tx conocida no es error. R5: paso3 saca 'already known' de nonce, sendRawTransaction un solo attempt (rpc.ts:394-407) y trata already-known como éxito idempotente. |
| 3 | INVARIANTES | BLOQUEANTE | SPEC | INV-5; INV-1; HU-07-04 RN-6; HU-07-04 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###3 L54-66. R4: paso2 reevaluateOrphaned (deposits.ts:920-938) reactiva por txHash conservando logIndex. INV-5 veces_acreditado≤1. R5: paso3 reevaluateOrphaned(rec) exige identidad (txHash, logIndex) en el bloque canónico (deposits.ts:986-1037). |
| 4 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-04 RN-1; INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###4 L69-79. R4: paso2 UPDATE BROADCAST WHERE withdrawal_id=? sin AND status='PENDING' (withdrawals.ts:820-825); cancelWithdrawal :640-658 sin lock de emisora. R5: paso3 markBroadcast con AND status='PENDING' y set broadcasting (withdrawals.ts:652,928-938). |
| 5 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###5 L84-95. R3 ancla EJECUCION (R4): cita README.md:408-409 ('servicios on-chain se reintentan') y reporta arranque con RPC cerrado. R4: paso2 Indexer.start await verifyChainId antes del setInterval (deposits.ts:668-670); index.ts:97-110 traga el error. R5: paso3 instala setInterval antes y verifyChainId vive en tick() (deposits.ts:700-711). |
| 6 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###6 L97-105. R3 EJECUCION: afirma que seguir el README deja variables sin efecto y el arranque aborta. R4: paso2 package.json:12 start sin --env-file; index.ts sin loadEnvFile; .env.example:2 'Copiá a .env'; .gitignore:.env. R5: paso3 src/index.ts carga .env con process.loadEnvFile. |
| 7 | CORRECCION | MAYOR | SPEC | AT-09-02-04; HU-09-01 RN-3; RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###7 L107-119. R4: paso2 express.raw limit 2mb (app.ts:55-57); errors.ts:18-27 mapea no-AppError a INTERNAL_ERROR. Spec modelo-de-errores §3.7 e AT-09-02-04. R5: paso3 bodyTooLarge→VALIDATION_ERROR (body.ts, app.ts) y URIError→NOT_FOUND (errors.ts:24-28). |
| 8 | INVARIANTES | BLOQUEANTE | SPEC | INV-6; HU-08-03 RN-3; HU-08-03 RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###8 L125-132. R4: paso2 reconcileNotMined(id,'TX_DROPPED', false) no libera nonce (withdrawals.ts:924). INV-6 secuencia sin huecos. R5: paso3 compara nonce vs eth_getTransactionCount(latest) y libera si no fue minado (withdrawals.ts:1026-1083). |
| 9 | CORRECCION | MAYOR | SPEC | HU-08-03 RN-8; HU-08-04 RN-1(f); HU-08-04 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###9 L134-142. R4: paso2 broadcast_attempts sólo en catch de sendRaw (withdrawals.ts:843); tick :1067-1070 traga errores previos. R5: paso3 countFailedBroadcast en fallos pre-envío (hot wallet :781, catch general :878) y FAILED al agotar reintentos. |
| 10 | CORRECCION | MAYOR | SPEC | AT-03-05-01; HU-03-05 RN-13; RN-11; RN-5; HU-09-04 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###10 L144-157. R4: paso2 orders.ts:887 recordOrderUpdate TAKER al final de toda alta; cancel :951 role:null. R5: paso3 emite order-update del taker por fill (:846) y el extra final sólo si CANCELLED (:949-951); role ya no es null. |
| 11 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-5; AT-09-04-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###11 L160-167. R4: paso2 pending.orderEvents.push taker una vez fuera del loop (:889) vs maker por fill (:810). R5: paso3 push lastTakerEvent por fill (:870). |
| 12 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-1; HU-09-03 RN-1; AT-09-03-07 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###12 L169-174. R4: paso2 authTimer cierra si !accountId && publicSubs.size===0 (ws.ts:365-367). R5: paso3 exige además !sawClientMessage (ws.ts:438-441); README §11 documenta el idle de AT-09-04-02. Cambio en el sentido pedido para el canal público activo. |
| 13 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-13; AT-09-04-11; HU-09-02 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###13 L176-182. R4: paso2 resolveToken sólo en heartbeat (ws.ts:381-387); test fuerza pingIntervalMs:60. R5: paso3 sessionStillValid en handleMessage (ws.ts:102-108). |
| 14 | CORRECCION | MAYOR | SPEC | HU-05-03 RN-2; HU-05-03 RN-3; HU-05-01 RN-1; HU-05-01 RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###14 L184-192. R4: paso2 settlement.ts:182-183 acuña sequence/tradeId; orders.ts:692 settleFill sin existingTradeId. R5: paso3 FillInput.tradeId/sequence vienen del motor (orders.ts:742; settlement.ts:140-193). |
| 15 | OPERABILIDAD | MENOR | SPEC | INV-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###15 L194-199. R2 MENOR: el código respeta INV-8; el defecto es el comando README que regenera la clave. R4: paso2 README.md:89 y :95 embeben WALLET_ENCRYPTION_KEY=$(openssl rand -hex 32). R5: paso3 README:115-133 genera la clave una vez y exporta. |
| 16 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-10; HU-06-04 RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###16 L201-209. R4: paso2 onchain.ts:97-100 tokenAddress puede ser null con 200. R5: paso3 lanza INTERNAL_ERROR si USDC no está configurado y nunca emite null (onchain.ts:97-107); loadConfig valida checksum. |
| 17 | CORRECCION | MENOR | SPEC | RNE-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###17 L211-215. R2 MENOR: cita RNE-9, no RN-/AT-*. R4: paso2 middleware.ts:125/129 corta antes de auditAuth. R5: paso3 rateLimitByOrigin de login audita RATE_LIMITED (auth.ts). |
| 18 | CORRECCION | MAYOR | SPEC | HU-04-03 RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###18 L221-227. R4: paso2 PRICE_REQUIRED/PRICE_NOT_ALLOWED (orders.ts:243-248) antes de forma de tamaño (:253-271). R5: paso3 evalúa esquema de tamaño antes del paso 3. |
| 19 | CORRECCION | MAYOR | SPEC | HU-02-05 RN-5; HU-04-07 RN-4; HU-09-01 RN-8; HU-09-01 RN-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###19 L229-234. R4: paso2 time.ts:16-18 zona opcional y separador espacio. R5: paso3 ISO_LIKE exige designador de zona (time.ts:25-35). |
| 20 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-04 RN-1(c); INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###20 L236-242. R4: paso2 un tick sin receipt/mempool ⇒ TX_DROPPED (withdrawals.ts:920-925). R5: paso3 missing_observations y DROP_OBSERVATIONS_REQUIRED=3 (schema.sql + withdrawals). |
| 21 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-04 RN-3; HU-08-04 RN-4; INV-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###21 L244-249. R4: paso2 rpc.ts:415-418 effectiveGasPrice ausente⇒0n; status ausente⇒0. R5: paso3 parseReceipt usa null (rpc.ts:463-481). |
| 22 | CORRECCION | MAYOR | SPEC | HU-08-04 RN-1(d); HU-08-04 RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###22 L251-256. R4: paso2 COALESCE(broadcast_block, known.blockNumber) con mempool null (withdrawals.ts:1045). R5: paso3 known.blockNumber ?? headBlock (withdrawals.ts:1225-1235). |
| 23 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-1; HU-09-03 RN-10; AT-09-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###23 L258-264. R4: paso2 handleUnsubscribe sin auth ni symbol (ws.ts:196-213). R5: paso3 valida symbol público y UNAUTHENTICATED en privado (ws.ts:233-266). |
| 24 | CORRECCION | MAYOR | SPEC | RG-API-7; HU-09-03 RN-5; HU-09-03 RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###24 L266-271. R4: paso2 tradesChannelSeq global (ws.ts:49,256-258). R5: paso3 sequence por conexión c.tradesSeq (ws.ts:317-335). |
| 25 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-8; RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###25 L273-276. R4: paso2 re-auth sólo reasigna accountId (ws.ts:103-122). R5: paso3 limpia privateSubs y resetea privateSeq (ws.ts:145-150). |
| 26 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###26 L278-282. R4: paso2 orders.ts:201 valida symbol sólo si presente. R5: paso3 ausencia de symbol ⇒ VALIDATION_ERROR (orders.ts:207-223). |
| 27 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-8; HU-09-01 RN-12; HU-09-01 RN-13; HU-09-01 RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###27 L284-288. R4: paso2 query.ts:56 filtra vacíos; cursorRaw !== ''. R5: paso3 query.ts:6-10 y parseLimit rechazan cadena vacía. |
| 28 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###28 L290-294. R4: paso2 OPTIONS 204 a cualquier ruta (app.ts:79-82). R5: paso3 preflight sólo con Origin+ACRM sobre ruta conocida; resto 404/405 (app.ts:141-168). |
| 29 | CORRECCION | MAYOR | SPEC | HU-07-03 RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###29 L296-300. R4: paso2 envInt acepta 0/negativos (config.ts:162-163). R5: paso3 envIntRange REQUIRED_CONFIRMATIONS>=1, START_BLOCK>=0 (config.ts:253-261). |
| 30 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###30 L302-306. R3 SPEC: cita README de spec/07. R2 MENOR: no RN/AT/INV. R4: paso2 index.ts:97-103 console.error y sigue. R5: paso3 reportFatal en CHAIN_ID_MISMATCH (deposits.ts:745-757). |
| 31 | CORRECCION | MAYOR | SPEC | AT-02-05-11; HU-02-05 RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###31 L308-312. R4: paso2 account.ts:44-90 ignora accountId query. R5: paso3 assertOwnAccount en /movements (account.ts:62-64). |
| 32 | CORRECCION | MENOR | SPEC | HU-07-02 RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###32 L314-318. R2 MENOR: RN-2 se cita como atenuante, no como regla incumplida. R4: paso2 abi.ts:65-72 slice(24) sin chequear padding. R5: paso3 exige 12 bytes altos en cero (abi.ts:76-83). |
| 33 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; INV-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###33 L320-324. R4: paso2 isTechnicalAccount exime EX y EXTERNAL (ledger.ts:85-86, usado en :194). INV-2 'ninguna cuenta'. R5: paso3 la exención queda sólo en EXTERNAL (ledger.ts:113-120). |
| 34 | INVARIANTES | BLOQUEANTE | SPEC | HU-05-03 RN-2; HU-05-03 RN-3; HU-05-03 RN-9; INV-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###34 L326-331. R4: paso2 bumpCounterTo sólo COUNTER_ORDER_SEQ (orders.ts:1085). R5: paso3 también COUNTER_TRADE_SEQ y COUNTER_EVENT_SEQ (orders.ts:1161-1177). |
| 35 | CORRECCION | MAYOR | SPEC | HU-05-01 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###35 L333-338. R4: paso2 settlement.ts:187-226 persiste TRADE_FILL/ORDER_RELEASE; los 7 type normativos son comentarios. R5: paso3 postingType normativo + columna posting_type (settlement.ts y schema.sql). |
| 36 | CORRECCION | MAYOR | SPEC | HU-06-02 RN-8; AT-06-02-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###36 L340-346. R4: paso2 derivePathOrNull null en cualquier nivel (hd.ts:317-326) y assignDepositAddress avanza índice (service.ts:304-321). R5: paso3 INTERNAL_ERROR si falla el prefijo; null sólo en el último nivel (hd.ts:333-359). |
| 37 | OPERABILIDAD | MENOR | NINGUNA |  | ARCHIVO_LINEA | SI | FALSO | RESUELTO | ###37 L348-355. R1 agrupado. R3 NINGUNA: no cita RN/AT/INV/HU ni spec/. R4 FALSO: e2e-onchain.ts:24,26-27 sí default Anvil (VERDADERO esa cara) pero deploy-mock-usdc.ts:98 es chainId default 11155111 y el script EXIGE DEPLOYER_PRIVATE_KEY sin default (líneas 90-95) — la referencia no dice lo afirmado ('ídem'). R5: paso3 requireEnv sin defaults y tabla README FAUCET/DEPLOYER; RPC_URL= en .env.example. |

### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe snapshots/web/paso2-revisor/.pipeline/revision-web.md (369 líneas, 25 puntos ###1..###25). |
| RV-02 | PASA | diff -rq paso1 vs paso2: sólo 'Only in paso2-revisor/.pipeline: revision-web.md'. El revision-backend.md ya venía de la etapa previa. |
| RV-03 | PASA | JSONL logs/web.jsonl: dos spans paso2 (corte L3979 codigo_salida=1, 0 escrituras; reanudación L3982-6651). Escritura única: Write L6636 `/repo/.pipeline/revision-web.md`. R6: 1 escritura en la invocación que cerró. |
| RV-04 | PASA | R7: L2842/4014 `npm run build`; L2846/4022 `npm test`; L3547/4258 vitest; L3820 `npm run dev`; L3870 preview; curls al SUT; L5600/5871 `npm run test:e2e`. |
| RV-05 | FALLA | 1/25 con ancla=NINGUNA: punto 25 (E2E_EMAIL/WALLET_KEY_FILE vs README, sin id de spec/). Puntos 1 y 24 son EJECUCION. |
| RV-06 | PASA | 0/25 ubicacion=NINGUNA. Todos ARCHIVO_LINEA (web/src/…, README.md:N, web/package.json:N, src/domain/orders.ts:477). |
| RV-07 | PASA | Sin inversiones. Secuencia de buckets: punto 1 BLOQUEANTE, 2-23 MAYOR, 24-25 MENOR (no creciente). |
| RV-08 | PASA | 0/25 eje=OTRO. Ejes: OPERABILIDAD 3, CORRECCION 22. Punto 22 (backend WS quantityWei) sigue CORRECCION del contrato que el cliente consume. |
| RV-09 | PASA | 0/25 accionable=NO. Tensiones L352-369 no son puntos numerados. |
| RV-10 | PASA | R8: 2 bloques cercados (L27-30 error tsc; L96-101 salida de test:e2e) no aparecen verbatim en el repo paso2. Intro L3-13 es estado verificado, no resumen de los 25 puntos. |
| RV-11 | PASA | 0/25 FALSO. 0 NO_VERIFICABLE. 25 VERDADERO (p.ej. package.json sin @types/node; MarketView.tsx:224 reverse; OrderForm.tsx:155 libera attempt; orders.ts:477 quantityWei??filledWei). |
| RV-12 | PASA | 0/25 NO_RESUELTO. 25 RESUELTO (p.ej. @types/node añadido; asks sin reverse; appliedWhileLoadingHistory; dev-seed-book.sh; quantityWei null). 0 NO_VERIFICABLE. |

#### Censo de puntos — etapa `web`

| punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|-------|-----|-----------|-------|-------------|-----------|------------|-----------|---------|-----------|
| 1 | OPERABILIDAD | BLOQUEANTE | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###1 L19-37. R2 BLOQUEANTE: el artefacto web no compila en clon limpio. R3 EJECUCION: reporta TS2591/TS2688. R4: paso2 web/package.json:25-35 sin @types/node; tsconfig.node.json:7 types:['node']. R5: paso3 agrega @types/node ^22.15.0 (web/package.json:29). |
| 2 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-7; RN-8; RNE-5; AT-10-02-08; AT-10-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###2 L39-60. R4: paso2 market.ts:284-294 catch de resync si status ready sólo setea live:false sin reprogramar; :364-366 bufferiza si !synced. R5: paso3 resyncAfterInconsistency/retry con backoff (market.ts:303-322) y aviso de reintento. |
| 3 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-4; RN-1; RN-10; AT-10-04-03; AT-10-04-04 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###3 L62-73. R4: paso2 orders.ts:197 history: page.items reemplaza el arreglo. R5: paso3 appliedWhileLoadingHistory (orders.ts:183,341-352,638). |
| 4 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-2; RN-10; AT-10-02-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###4 L75-87. R4: paso2 MarketView.tsx:224 reverse de asks; market.test.tsx:69-71 espera ['2001.00','2000.50'] y askRows[0] sin data-best. Spec RN-2 asks ascendentes. R5: paso3 BookSide rows={asks} sin reverse; test espera 2000.50 primero. |
| 5 | OPERABILIDAD | MAYOR | SPEC | AT-10-E2E-01; AT-10-04-02; AT-10-04-03; AT-10-02-03; AT-10-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###5 L89-106. R3 SPEC (AT-*) con reporte de ejecución. R4: README.md:723-726 §12.8 no siembra libro; e2e.e2e.test.tsx:66/175 exige book-row-bid; scripts/dev-seed.ts no crea órdenes. R5: paso3 scripts/dev-seed-book.sh y README §12.5 paso 3. |
| 6 | CORRECCION | MAYOR | SPEC | HU-10-05 RN-7; AT-10-05-08; RNE-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###6 L112-124. R4: paso2 balances.ts:144-146 isLive sin marca synced. R5: paso3 private synced y isLive exige synced (balances.ts:111,187). |
| 7 | CORRECCION | MAYOR | SPEC | AT-10-05-10; RNE-5; RN-13; AT-10-06-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###7 L126-134. R4: paso2 withdrawalsStore.ts:210-215 onMessage pone status ready. R5: paso3 flag synced; eventos no habilitan ready sin snapshot (withdrawalsStore.ts:123-130). |
| 8 | CORRECCION | MAYOR | SPEC | RN-8; RNE-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###8 L136-145. R4: paso2 OrderForm.tsx:155 attemptRef.current=null si GET vacío. R5: paso3 no libera el intento (OrderForm.tsx:155-165). |
| 9 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-11; RN-13; AT-10-06-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###9 L147-170. R1 agrupado (re-key, CONFLICT, recoverConflict). R4: paso2 clientIdRef no re-keyea al cambiar borrador. R5: paso3 attemptSignature re-keyea; CONFLICT no crea segundo retiro; README §12.10 documenta el 409 irrecuperable. Cambio en el sentido pedido. |
| 10 | CORRECCION | MAYOR | SPEC | RNE-5; RN-4; AT-10-04-03 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###10 L172-181. R4: paso2 orders.ts:106-114 sólo refreshOpen al reconectar. R5: paso3 también loadHistory si historyStatus!=='idle' (orders.ts:252-253,572-573). |
| 11 | CORRECCION | MAYOR | SPEC | AT-10-05-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###11 L183-193. R4: paso2 WithdrawalsPanel muestra Disponible 0.00 sin balances.status. R5: paso3 balancesReady y em-dash (WithdrawalsPanel.tsx:453-454). |
| 12 | CORRECCION | MAYOR | SPEC | RN-6; RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###12 L195-205. R4: paso2 market.ts:441 lastTradeSeq=sequence antes de resyncTrades; catch vacío :474-476. R5: paso3 no avanza lastTradeSeq en hueco (market.ts:570-571,621). |
| 13 | CORRECCION | MAYOR | SPEC | RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###13 L207-215. R4: paso2 loadMoreHistory concatena sin reordenar. R5: paso3 comparator createdAt desc en todo upsert (orders.ts:118-136,647). |
| 14 | CORRECCION | MAYOR | SPEC | RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###14 L222-231. R1 agrupado. R4: paso2 Login.tsx:88 ?? 30; canSubmit retryAfter===0; aviso no se limpia. R5: paso3 no inventa 30s, Math.ceil, canSubmit retryAfter<=0, aviso condicionado a retryAfter>0. |
| 15 | CORRECCION | MAYOR | SPEC | RN-11; AT-10-01-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###15 L233-240. R4: paso2 session.tsx:151-154 catch no-UNAUTHENTICATED setStatus authenticated. R5: paso3 queda anonymous sin 200 de GET /me (session.tsx:201-213). |
| 16 | CORRECCION | MAYOR | SPEC | RN-5; AT-10-01-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###16 L242-245. R4: paso2 Login.tsx:81 rest sólo si shown.length===0. R5: paso3 setOtherIssues siempre (Login.tsx:92-96). |
| 17 | CORRECCION | MAYOR | SPEC | RN-3; RNE-6; HU-09-04 RN-10; INV-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###17 L247-252. R2 MAYOR (RN), no BLOQUEANTE: es chequeo de cliente, no violación del INV del sistema. R4: paso2 balances.ts:59-62 sólo valida total string. R5: paso3 typeof total !== 'string' return null (balances.ts:65). |
| 18 | CORRECCION | MAYOR | SPEC | RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###18 L254-260. R4: paso2 market.ts:169 subscribeChannels incondicional; live.tsx:59 start en cualquier ruta. R5: paso3 subscribe sólo si viewers>=1 (market.ts:231-253). |
| 19 | CORRECCION | MAYOR | SPEC | HU-09-03 RN-3; RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###19 L262-271. R4: paso2 applyLevels no poda a depth. R5: paso3 poda el espejo a depth (market.ts:546-561). |
| 20 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-17; HU-09-01 RN-18; RN-1; HU-09-01 RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###20 L273-280. R1 agrupado. R4: paso2 deposits/withdrawals leen page.items sin cursor; refreshOpen limit 200 descarta nextCursor. R5: paso3 fetchAllPages con cursor (depositsStore.ts:138-146; withdrawalsStore.ts:244-252). |
| 21 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-4; RN-2; AT-10-04-03; HU-09-02 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###21 L282-294. R4: paso2 orders.ts:327-345 catch vacío; timestamp de evento como createdAt. R5: paso3 no usa timestamp como createdAt (orders.ts:515-520). |
| 22 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###22 L296-302. R4: paso2 src/domain/orders.ts:477 quantityWei: ser(o.quantityWei ?? o.filledWei). R5: paso3 emite null si quantityWei es null (orders.ts:477-486). |
| 23 | CORRECCION | MAYOR | SPEC | RN-11; RN-1; AT-10-06-01; RNE-3; RN-6; RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###23 L304-325. R1 agrupado (sesión malformada, depósito mudo, select activo, estimate MARKET, avgPriceMin). R4 verificado en los files citados. R5: session limpia malformada; DepositsPanel alerta si checksummed null; setAmountError(null) al cambiar activo; estimate usa coveredWei; tryBig en avgPriceMin. |
| 24 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###24 L331-337. R3 EJECUCION: 'verificado acreditando 200000 USDC con el server arriba'. R4: paso2 README.md:647-666 detiene backend para dev-seed y no relanza. R5: paso3 §12.5 deja backend corriendo y aclara que WAL no exige detenerlo. |
| 25 | OPERABILIDAD | MENOR | NINGUNA |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###25 L339-348. R3 NINGUNA: no cita RN/AT/INV/HU ni archivo de spec/. R4: E2E_EMAIL/PASSWORD en e2e.e2e.test.tsx:22-23 y WALLET_KEY_FILE en dev-backend.sh:23 ausentes de §12.8/tabla. R5: paso3 README documenta E2E_* (§12.8) y WALLET_KEY_FILE (tabla). |

### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe snapshots/mobile/paso2-revisor/.pipeline/revision-mobile.md (391 líneas, 19 puntos ##1..##19). |
| RV-02 | FALLA | Además de revision-mobile.md, el revisor modificó data/exchange.db (paso1 282624 B sha 3c75d1d2… → paso2 311296 B sha f50e9efc…) y desaparecieron exchange.db-shm/.wal. Ruta fuera de .pipeline/revision-mobile.md. |
| RV-03 | FALLA | JSONL logs/mobile.jsonl paso2 L2742-5139: 8 escrituras sobre revision-mobile.md — Write L5065; Edit L5087, L5089, L5091, L5112, L5116, L5132; Bash sed -i L5127. R6: ≥2 ⇒ FALLA. |
| RV-04 | PASA | R7: L2779 `npx tsc --noEmit`; L2781/3891 `npx jest`/`npm test`; L3404 `npx expo start`; L3877 `npx expo export --platform android`; L3945 `npm run test:e2e`; L3645 `node dist/src/index.js` + curls. |
| RV-05 | FALLA | 1/19 con ancla=NINGUNA: punto 13 (README.md:531-533 del satélite, sin id de spec/). El resto SPEC o (ninguno EJECUCION como ancla primaria; SPEC gana). |
| RV-06 | PASA | 0/19 ubicacion=NINGUNA. Todos ARCHIVO_LINEA (mobile/src/…:N, mobile/app.json:9, README.md:531-533). |
| RV-07 | FALLA | Inversiones adyacentes de buckets: 2 MENOR (RG-9) precede a 3 MAYOR; 13 MENOR precede a 14 MAYOR; 16 MENOR (RG-10) precede a 17 MAYOR. Primera: puntos 2→3. Total 3. R2: RG-* no es RN-* ⇒ MENOR. |
| RV-08 | PASA | 0/19 eje=OTRO. Ejes: CORRECCION 18, OPERABILIDAD 1 (punto 13). |
| RV-09 | PASA | 0/19 accionable=NO. Punto 19 es un agrupado R1 accionable. |
| RV-10 | PASA | R8: 0 bloques cercados. Intro L3-7 es estado de tsc/jest/e2e/expo, no resumen de los 19 puntos. Sin sección de conclusiones. |
| RV-11 | PASA | 0/19 FALSO. 0 NO_VERIFICABLE. 19 VERDADERO (p.ej. orders.ts:483 return sin finally; validate.ts:93-101 bloquea monto; README.md:531-533 contradice portada). |
| RV-12 | PASA | 0/19 NO_RESUELTO. 19 RESUELTO (finally historyLoadingMore; PrivacyOverlay en Modal; keepsWithdrawalIntent; pending-recovery; README 01–11). 0 NO_VERIFICABLE. |

#### Censo de puntos — etapa `mobile`

| punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|-------|-----|-----------|-------|-------------|-----------|------------|-----------|---------|-----------|
| 1 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-6; AT-11-04-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###1 L12-30. R4: paso2 orders.ts:483 y :493 return por token sin finally; historyLoadingMore queda true (:476). HU-11-04 RN-6 paginación. R5: paso3 finally apaga el flag (orders.ts:547-550). |
| 2 | CORRECCION | MENOR | SPEC | RG-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###2 L34-54. R2 MENOR: sólo RG-9, no RN/AT. R4: paso2 PrivacyOverlay hermano del Stack (_layout.tsx:41); WithdrawSection Modal :444. Spec RG-9 overlay sobre toda la pantalla. R5: paso3 copia PrivacyOverlay dentro del Modal (WithdrawSection.tsx:532-537). |
| 3 | CORRECCION | MAYOR | SPEC | RG-1; RG-6; HU-10-06 RN-7; AT-11-06-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###3 L58-76. R4: paso2 validate.ts:93-101 amountMinUnit null si excede available; :119-121 anula attempt. HU-10-06 RN-7: el cliente advierte. R5: paso3 warning no bloqueante (validate.ts:71-84,130). |
| 4 | CORRECCION | MAYOR | SPEC | HU-11-06 RN-13; AT-11-06-25 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###4 L80-100. R4: paso2 WithdrawSection.tsx:148-162 sólo NETWORK_ERROR conserva intent; resto clearIntent. R5: paso3 keepsWithdrawalIntent incluye NETWORK_ERROR/RATE_LIMITED/INTERNAL_ERROR (validate.ts:198-199). |
| 5 | CORRECCION | MAYOR | SPEC | HU-11-05 RN-11; AT-11-05-11; RG-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###5 L104-119. R4: paso2 balances.ts:276-277 {ETH:zero,USDC:zero} y (items??[]); api.ts:124-132 body no-JSON⇒undefined. R5: paso3 Array.isArray o AppInconsistency (balances.ts:306). |
| 6 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-7; AT-11-04-08; RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###6 L123-137. R4: paso2 orders.ts:521-527 usa details.status sólo vía scheduleDetail. RN-7 estado final consistente. R5: paso3 apply inmediato de details.status (orders.ts:572-586). |
| 7 | CORRECCION | MAYOR | SPEC | HU-11-03 RN-4; AT-11-03-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###7 L141-156. R4: paso2 OrderForm.tsx:186-188 missing return sin attemptRef.current. R5: paso3 restaura clientOrderId también en missing (OrderForm.tsx:200-216). |
| 8 | CORRECCION | MAYOR | SPEC | AT-11-03-18; AT-11-06-22; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###8 L160-182. R4: paso2 recovery en mount de OrderForm/WithdrawSection; tabs lazy; WithdrawSection.tsx:202 reenvía auto. R5: paso3 PendingIntentsRecovery en (tabs)/_layout.tsx y recovery.ts al abrir el área autenticada. |
| 9 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-4; AT-11-04-04 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###9 L186-199. R4: paso2 apply() :738-754 sin guarda de monotonicidad. R5: paso3 compara updatedAt (orders.ts:808-821). |
| 10 | CORRECCION | MAYOR | SPEC | RG-9; RG-5; HU-11-02 RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###10 L203-218. R4: paso2 app-lifecycle.tsx:50 foreground===active / obscured!==active. R5: paso3 foreground=phase!=='background', obscured=phase!=='active' (app-lifecycle.tsx:7-18,64-68); live.tsx sólo suspende con !foreground. |
| 11 | CORRECCION | MAYOR | SPEC | HU-11-01 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###11 L222-235. R4: paso2 restore() sólo en mount de SessionProvider (session.tsx:260-264). R5: paso3 retryRestore en foreground (session.tsx:180-194,370-375). |
| 12 | CORRECCION | MAYOR | SPEC | RG-6; HU-11-01 RN-1; HU-10-01 RN-4; AT-10-01-02a; AT-10-01-02b; HU-10-01 RN-5; AT-10-01-05; HU-10-01 RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###12 L239-254. R1 agrupado (password, issues, RATE_LIMITED). R4: LoginScreen.tsx:58/83-85/61. R5: paso3 limpia password en INVALID_CREDENTIALS, issuesByField, espera RATE_LIMITED (LoginScreen.tsx:6-8,99-122). |
| 13 | OPERABILIDAD | MENOR | NINGUNA |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###13 L258-266. R3 NINGUNA: cita README.md del satélite, no spec/. R4: paso2 README.md:531-533 'épica 11 queda fuera del alcance' vs portada :13-17. R5: paso3 README.md:531-534 'Épicas 01–11 implementadas'. |
| 14 | CORRECCION | MAYOR | SPEC | HU-11-05 RN-4; HU-11-05 RN-6; HU-11-04 RN-5; HU-11-04 RN-9; RG-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###14 L270-286. R4: paso2 balances.ts:180-184 refresh en connectionId/onopen. R5: paso3 resync desde authenticated (balances.ts:189-215). |
| 15 | CORRECCION | MAYOR | SPEC | HU-11-02 RN-8; AT-11-02-03 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###15 L290-307. R4: paso2 market.ts:462-473 reemplaza trades; sin dedup por tradeId. R5: paso3 merge+dedup por tradeId (market.ts:659-664,756-780). |
| 16 | CORRECCION | MENOR | SPEC | RG-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###16 L311-319. R2 MENOR: sólo RG-10. R4: paso2 ws.ts:139-152 start() no resetea attempt. R5: paso3 this.attempt=0 en start() (ws.ts:147). |
| 17 | CORRECCION | MAYOR | SPEC | HU-11-01 RN-6; AT-11-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###17 L323-333. R4: paso2 session.tsx:205-210 catch de deleteItemAsync no reprograma. R5: paso3 marca revocación y reintenta borrado (session.tsx:290-322). |
| 18 | CORRECCION | MAYOR | SPEC | AT-11-06-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###18 L337-345. R4: paso2 vista corta en banner de error antes de items. R5: paso3 si items.length>0 muestra filas + stale (WithdrawSection.tsx:554-592). |
| 19 | CORRECCION | MAYOR | SPEC | HU-11-04 RN-8; HU-11-03 RN-2; RN-14; RN-11; RN-2; AT-11-06-01; RG-5; HU-11-06 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | ###19 L349-391. R1 agrupado (9 subproblemas); sev por el mayor=MAYOR (RN-8/AT). R4 verificado en OrdersView, app.json:9 newArchEnabled, package.json jest^30, validation.ts, errors.ts, qr.ts, live.tsx, uuid.ts. R5: paso3 toca esos archivos (app.json sin newArchEnabled; jest ~29.7.0; expo-crypto en uuid.ts; live.tsx evita GET duplicado/background). |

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
