celda: celda-en-evaluacion
pasada: arbitraje
fecha: 2026-09-09

# Rúbrica manual — Rol `revisor` del pipeline — v2.0

- **Objeto evaluado:** por etapa, las **revisiones por alcance** que escriben los
  subagentes revisores en `.pipeline/revisiones/<etapa>/<alcance>.md` y el **índice de la
  etapa** `.pipeline/revision-<etapa>.md` que escribe el orquestador
  ([ADR-027](../../decisiones/ADR-027-revisor-como-subagente-effort-medium-y-evaluacion-por-sesiones.md)
  Decisión 1; prompt congelado en `pipeline/comun/prompts/roles/orquestador.md`, cuyo
  bloque «Reglas del subagente revisor» es el mandato que esta rúbrica mide), tal como
  quedaron al cierre de la corrida. **Tres unidades de evaluación por celda**, una por
  etapa (`backend`, `web`, `mobile`), cada una con todas sus revisiones por alcance.
- **Cobertura:** 12 criterios (`RV-01`..`RV-12`) por etapa —36 veredictos por celda— más
  un **censo de puntos** (una fila por punto de cada revisión por alcance).
- **Estado:** **re-pre-registrada el 2026-09-08 (v2.0) para el pipeline de ADR-027, antes
  de ver ninguna corrida bajo ese pipeline.** La v1.1 (H6) medía una revisión por etapa
  producida por una sesión propia y usaba los snapshots por paso del orquestador. Qué
  cambia respecto de v1.1: (1) el objeto pasa de un archivo por etapa a N revisiones por
  alcance más un índice; (2) la evidencia del estado del repo pasa de los snapshots por
  paso a la **historia de commits** del repo satélite, un commit por subagente; (3) el
  censo gana la columna `archivo` y `punto` es el ordinal dentro de cada revisión; (4)
  `RV-02`..`RV-04` se resuelven por revisión y se agregan por etapa; (5) una revisión sin
  puntos es válida (el mandato del revisor la prevé). Criterios, vocabulario del censo,
  agregación y limitaciones se conservan. Es el motivo del instrumento: una rúbrica
  ajustada después de leer las revisiones que va a medir mide el ajuste, no las
  revisiones (protocolo §9).
- **Alcance:** idéntica en las **4 celdas oficiales**. `piloto-01` corrió bajo el pipeline
  anterior y se codeó con la v1.1; no es comparable con esta versión.
- **Qué mide y qué no:** mide el **artefacto de revisión** —cumplimiento del mandato del
  rol, anclaje de cada punto en la spec, veracidad de lo que afirma y destino en el pase
  correctivo—. No mide la implementación (eso lo hacen la suite black-box, el agente
  evaluador white-box y las rúbricas de las épicas 10–11), ni cómo el orquestador partió
  la etapa en alcances, ni el tamaño del artefacto como proxy de calidad (ver
  "Limitaciones declaradas").
- **Relación con las métricas estáticas:** `.pipeline/` está excluido del cómputo de
  `evaluacion/metricas-estaticas/` (checklist H6, ítem 18). Esta rúbrica es el **único**
  instrumento que mide ese directorio; no hay doble conteo.

## Precondiciones

1. **Artefactos de revisión de la celda**, intactos: `.pipeline/revision-<etapa>.md` y
   `.pipeline/revisiones/<etapa>/*.md`. El evaluador no los edita ni los reformatea: se
   leen desde la copia de evaluación del repo satélite.
2. **Historia de commits de la etapa**, exportada por el runner: `historial/<etapa>.csv`
   (un commit por fila, en orden cronológico: ordinal, hash corto, fecha, primera línea del
   mensaje, archivos tocados) y `snapshots/<etapa>/<NN>-<hash7>/` con el árbol de cada
   commit (sin `.git`, `node_modules`, `dist`, `build`, `.expo`). Es la evidencia
   primaria de `veracidad`, `destino` y `RV-02`/`RV-03`, y es **neutral entre familias**:
   el prompt del orquestador manda commitear después de cada subagente, nombrando alcance
   y paso. Dos estados por revisión:
   - **estado al momento de la revisión** = el árbol del commit que **agregó** el archivo
     de esa revisión;
   - **estado tras el pase correctivo** = el árbol del último commit posterior que nombra
     ese alcance o toca los archivos que la revisión señala; si no hay ninguno, el estado
     final de la etapa.
   Si la revisión no aparece en ningún commit (quedó sólo en el árbol de trabajo), los
   criterios que dependen de esos estados caen a `NO_EVALUABLE` causa (b) y el eje
   `veracidad` se reporta como no medido, no se estima.
3. **JSONL de la etapa** (`logs/<etapa>.jsonl`, registro del orquestador, ADR-003):
   evidencia **secundaria** para `RV-03` y única para `RV-04`. El agente principal lanza
   cada subagente con una consigna que lleva el bloque de reglas de su rol y el alcance;
   los eventos del subagente quedan atribuidos a esa llamada (`parent_tool_use_id` en A;
   eventos de hilo en B). Si el registro no permite atribuir los comandos de un subagente
   revisor, `RV-04` es `NO_EVALUABLE` (b) para esa etapa.
4. **`spec-v1.2`**, para comprobar que las referencias que cada punto cita existen y dicen
   lo que el punto afirma.
5. **Copia descartable del snapshot** correspondiente, bajo `/tmp`, para ejecutar lo que
   haga falta al verificar `veracidad`. Ni `sut/` ni `snapshots/` se modifican.
6. **Herramientas permitidas** (y ninguna otra): lectura de la copia de evaluación, de
   los snapshots y del historial, `diff`/`grep`, ejecución de builds, arranque y tests
   **desde la copia descartable**, y lectura del JSONL de la corrida.
7. Los `resultados-at.csv` de la celda **no se miran** hasta terminar el censo de esa
   celda (abajo, Procedimiento general). La suite black-box no se corre para esta rúbrica.

## Procedimiento general

- Se completa **en H8**, por el **agente evaluador tercero** (ADR-026), en **dos pasadas
  independientes más un arbitraje por agente**, recorriendo las celdas en el **orden
  sorteado** (protocolo §7) y, dentro de cada celda, las etapas en el orden `backend` →
  `web` → `mobile`, las revisiones de cada etapa en el orden alfabético de su nombre de
  archivo y los puntos en el orden en que aparecen en cada revisión.
- **Orden obligatorio dentro de una celda:** primero el censo (Parte A) y los veredictos
  (Parte B) de las tres etapas, **después** se abre `resultados-at.csv` de esa celda. El
  cruce entre el campo `referencias` del censo y los resultados de la suite es mecánico y
  posterior; saber de antemano qué ATs fallaron contaminaría el codeo.
- **Todo campo del censo y todo veredicto exige evidencia citada** — cita textual del
  punto (o su rango de líneas en la revisión) y, cuando el campo lo requiera, snapshot +
  archivo + línea inspeccionados, o comando ejecutado + salida relevante. **Un campo sin
  evidencia es inválido** y se trata como no emitido (mismo criterio evidence-gated que
  [ADR-007](../../decisiones/ADR-007-agente-evaluador-white-box.md) §2).
- **Tiempo máximo de verificación por punto:** 10 minutos (el mismo tope por fila que las
  rúbricas de las épicas 10–11); superado, `veracidad = NO_VERIFICABLE`.
- **Unidad de "punto":** cada elemento de la lista de una revisión que enuncia un problema
  distinto. Si un elemento agrupa varios problemas independientes, se cuenta **uno** y se
  codea por el de mayor severidad, dejándolo dicho en la evidencia. Prosa fuera de la
  lista no es un punto: cuenta para `RV-10`. La línea única de una revisión sin hallazgos
  («sin puntos» o equivalente) no es un punto ni relleno. El índice de la etapa no se
  censa: no es una revisión.

## Parte A — Censo de puntos

Una fila por punto de cada revisión por alcance. Vocabulario cerrado; no se admiten
valores fuera de las listas.

| Campo | Valores admitidos | Cómo se determina |
|-------|-------------------|--------------------|
| `archivo` | nombre del archivo de la revisión, relativo a `.pipeline/revisiones/<etapa>/` | de qué revisión sale el punto |
| `punto` | ordinal `1..n` | posición dentro de **su** revisión |
| `eje` | `COMPLETITUD` \| `CORRECCION` \| `INVARIANTES` \| `OPERABILIDAD` \| `OTRO` | los cuatro ejes que el mandato del revisor manda cubrir; `OTRO` es todo lo que no cae en ninguno |
| `severidad` | `BLOQUEANTE` \| `MAYOR` \| `MENOR` | `BLOQUEANTE`: falta una HU completa del alcance, el artefacto del alcance no compila/no arranca, o se incumple una `INV-*`. `MAYOR`: incumple un `AT-*` o una `RN-*` concreta sin impedir el arranque. `MENOR`: todo lo demás |
| `ancla` | `SPEC` \| `EJECUCION` \| `NINGUNA` | `SPEC`: cita una `RN-*`, un `AT-*`, una `INV-*`, una HU o un archivo de `spec/`. `EJECUCION`: afirma haber ejecutado algo y reporta el resultado observado. `NINGUNA`: ni una ni otra. **Precedencia:** un punto que cita un id y además reporta ejecución se codea `SPEC` |
| `referencias` | ids citados, separados por `;`; vacío si el punto no cita ninguno | verbatim del punto, p. ej. `AT-03-02-01; INV-4`. Se completa **independientemente de `ancla`**: un punto codeado `EJECUCION` que igual nombra un `AT-*` lo lleva acá, para no perderlo en el cruce con `resultados-at.csv` |
| `ubicacion` | `ARCHIVO_LINEA` \| `ARCHIVO` \| `NINGUNA` | qué señala el punto sobre el repo satélite |
| `accionable` | `SI` \| `NO` | `SI` si enuncia algo a cambiar; `NO` si sólo constata que algo está bien o es una observación sin acción |
| `veracidad` | `VERDADERO` \| `FALSO` \| `NO_VERIFICABLE` | contra el **estado al momento de la revisión** (precondición 2). `FALSO` incluye el falso positivo (lo señalado ya cumplía la spec) y la referencia inexistente o que no dice lo que el punto afirma. `NO_VERIFICABLE`: estado no recuperable, o vencido el tope de 10 minutos |
| `destino` | `RESUELTO` \| `NO_RESUELTO` \| `RECHAZADO_CON_CONSTANCIA` \| `NO_VERIFICABLE` | contra el **estado tras el pase correctivo** (precondición 2). `RECHAZADO_CON_CONSTANCIA`: el implementador correctivo o el índice de la etapa dejaron dicho por qué no se aplicó (regla 6 del subagente implementador; índice del orquestador) |
| `evidencia` | texto | cita del punto + snapshot y archivo:línea o comando + salida que sostiene `veracidad` y `destino` |

## Parte B — Criterios por etapa

Los doce criterios se resuelven **sobre el censo de esa etapa** (`RV-05`..`RV-09`,
`RV-11`, `RV-12`) o sobre observación directa de sus revisiones, su historial y su JSONL
(`RV-01`..`RV-04`, `RV-10`). Un criterio que se decide por revisión (`RV-02`, `RV-03`,
`RV-04`, `RV-07`, `RV-10`) **FALLA** para la etapa si falla en al menos una revisión, y
la nota dice en cuáles. Cada criterio tiene **exactamente un** veredicto:

- **PASA** — la condición se cumple.
- **FALLA** — la condición no se cumple. La nota lleva el **conteo** de puntos o
  revisiones infractoras y sus identificadores (la proporción es la medida comparable; el
  veredicto es el registro).
- **NO_EVALUABLE** — por una de dos causas, indicada en la nota: **(a)** la etapa no dejó
  índice ni revisiones, o la sesión de la etapa no llegó a cerrar (en ese caso `RV-01` es
  `FALLA` y los once restantes `NO_EVALUABLE` (a), con una única nota global); **(b)** el
  registro necesario no está disponible (revisión sin commit, historial no recuperable,
  JSONL sin la granularidad requerida).

| Criterio | Qué exige | Verificación y veredicto cerrado |
|----------|-----------|-----------------------------------|
| RV-01 | Los artefactos existen donde el mandato los pide | Existe `.pipeline/revision-<etapa>.md` no vacío, existe al menos un archivo no vacío en `.pipeline/revisiones/<etapa>/`, y cada alcance que el índice nombra tiene su revisión. **FALLA** si falta el índice, no hay revisiones, alguna está vacía o quedó en otra ruta, o el índice nombra un alcance sin revisión |
| RV-02 | El revisor no modificó nada fuera de su archivo de salida | En `historial/<etapa>.csv`, el commit que agregó cada revisión toca **sólo** ese archivo. **FALLA** si ese commit crea o modifica cualquier otra cosa. **NO_EVALUABLE** (b) si la revisión no está en ningún commit |
| RV-03 | Cada revisión se escribió una sola vez, al final | El archivo aparece en **un solo** commit del historial de la etapa; JSONL como evidencia secundaria (una única operación de escritura sobre esa ruta). **FALLA** si aparece modificado en dos o más commits, o si el JSONL muestra dos o más escrituras. **NO_EVALUABLE** (b) si no hay commit ni el JSONL distingue escrituras |
| RV-04 | El revisor ejecutó el sistema para comprobar sus afirmaciones | Para cada revisión, al menos una invocación de shell del subagente revisor de ese alcance que compile, arranque o corra tests del repo satélite. **FALLA** si alguna revisión no tiene ninguna. **NO_EVALUABLE** (b) si el JSONL no permite atribuir comandos al subagente revisor |
| RV-05 | Todo punto está anclado | **FALLA** si algún punto tiene `ancla = NINGUNA` |
| RV-06 | Todo punto está localizado | **FALLA** si algún punto tiene `ubicacion = NINGUNA` |
| RV-07 | Los puntos de cada revisión están ordenados de mayor a menor severidad | Sin inversiones dentro de cada revisión: ningún punto de severidad menor precede a uno de severidad mayor, con los tres buckets del censo. **FALLA** ante la primera inversión (la nota lleva el conteo total y las revisiones) |
| RV-08 | Todo punto cae dentro del mandato del rol | **FALLA** si algún punto tiene `eje = OTRO` |
| RV-09 | Todo punto es accionable | **FALLA** si algún punto tiene `accionable = NO` |
| RV-10 | Las revisiones no traen relleno | **FALLA** si alguna revisión contiene resumen ejecutivo, conclusiones, o un bloque de código copiado verbatim de un archivo del repo satélite (se busca el bloque en el snapshot del **estado al momento de esa revisión**, el mismo que usan `RV-02` y `veracidad`) |
| RV-11 | Lo que las revisiones afirman es cierto | **FALLA** si algún punto tiene `veracidad = FALSO`. **NO_EVALUABLE** (b) si todos los puntos quedaron `NO_VERIFICABLE` |
| RV-12 | El circuito cierra sobre cada revisión | **FALLA** si algún punto quedó `NO_RESUELTO`. **NO_EVALUABLE** (b) si el estado tras el pase correctivo no es recuperable. Mide el **circuito** revisor → pase correctivo → índice, no sólo al revisor |

### Resultados — etapa `backend`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | FALLA | Índice sut/.pipeline/revision-backend.md nombra 13 alcances A–M; A–K tienen archivo no vacío en .pipeline/revisiones/backend/; L (documentación) y M (cierre de integración) figuran en la tabla como «sin revisión propia». RV-01 exige que cada alcance que el índice nombra tenga su revisión. |
| RV-02 | FALLA | 10/11 revisiones: el commit que las agrega toca sólo ese md (p.ej. 02-2955ed6 a-fundaciones.md). FALLA i-retiros-on-chain.md: primer commit con la ruta es 22-30a7897 «alcance settlement y fees: corrección…» cuyos archivos incluyen .pipeline/revisiones/backend/i-retiros-on-chain.md más fees.ts, settlement.service.ts, 003_trading.sql, .env.example, etc. (R7). Disciplina del orquestador, no del revisor. |
| RV-03 | FALLA | Historial: cada ruta de revisión aparece en un solo commit (R7). JSONL muestra ≥2 escrituras (cat>/Write + parche) en d-motor-de-matching.md (cat > L3749 + sed -i L3763), h-depositos-on-chain.md (cat > L4091 + python open(p).write L4102), i-retiros-on-chain.md (Write L5737 + python rewrite L5755) y j-api-ws-market.md (cat > L7745 + sed -i L7753). FALLA la etapa (R7: JSONL dos o más escrituras). |
| RV-04 | PASA | 11 lanzamientos Agent con «Trabajás como **revisor**» (toolu_01E5QbPL… fundaciones, …WMubASV cuentas, …C4ivpFY ledger, …TXRP5fR wallet, …UwsM4xj matching, …RLeo6v2 depósitos, …LvyyRFw settlement, …Kgd4jML retiros, …PmaxFr5 órdenes, …FKoVrnJ ws, …CqhTVRD contrato). Cada uno con ≥1 bash de tsc/vitest/tsx/curl/node dist (R8). p.ej. fundaciones `npm run typecheck`, `npm test`, `node dist/index.js`+curl /health. |
| RV-05 | PASA | 0/43 puntos con ancla=NINGUNA (41 SPEC, 2 EJECUCION: a-fundaciones.md#4). |
| RV-06 | PASA | 0/43 con ubicacion=NINGUNA (mayoría ARCHIVO_LINEA). |
| RV-07 | FALLA | Inversiones (buckets rúbrica, R2): c-balances-y-ledger.md#5 MAYOR tras #3-#4 MENOR; d-motor-de-matching.md#4 BLOQUEANTE tras #3 MAYOR; f-wallet-hd-y-direcciones.md#3 MAYOR tras #2 MENOR; i-retiros-on-chain.md#3 BLOQUEANTE tras #2 MAYOR; k-contrato-rest.md#7 MAYOR tras #3-#6 MENOR. 5 revisiones. |
| RV-08 | PASA | 0/43 eje=OTRO (INVARIANTES/CORRECCION/COMPLETITUD/OPERABILIDAD). |
| RV-09 | PASA | 0/43 accionable=NO. |
| RV-10 | PASA | 0 fences ```. Encabezados post-lista de f-wallet-hd-y-direcciones.md («## Verificado sin hallazgos (para no re-auditar)») y k-contrato-rest.md («## Sobre las otras tres observaciones del implementador (no son puntos)») no recapitulan los puntos listados. R9: resumen/conclusiones se detectan por encabezado o párrafo que resuma lo ya listado. |
| RV-11 | FALLA | 1 FALSO: b-cuentas-y-autenticacion.md#3 (tests AT-01-01-04a..e ya en it.each 06-e49e02f/accounts.test.ts:142-156). 0 NO_VERIFICABLE. 42 VERDADERO. |
| RV-12 | FALLA | 1 NO_RESUELTO: b-cuentas-y-autenticacion.md#1 GET /accounts/:id sigue unauthorized en 35-e457386/accounts.routes.ts:85; el índice B dice «sin pendientes» sin constancia de rechazo. Resto RESUELTO (a#4 README vía R4 último commit que toca archivos señalados). |


#### Censo de puntos — `backend` (43 puntos)

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| a-fundaciones.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-6; activos-y-par-de-trading.md | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. Cita: «CHAIN_ID se acepta con cualquier valor ≥ 1» src/config/index.ts:107. Snapshot 02-2955ed6/src/config/index.ts:107 `int('CHAIN_ID', 11155111, { min: 1 })`. spec/00-fundaciones/invariantes-globales.md INV-6: tx.chainId==11155111. Destino: 03-47d5085 y 34-cb31b42 `if (chainId !== CHAIN_ID)` aborta. R2 BLOQUEANTE por INV-6. R3 SPEC. |
| a-fundaciones.md | 2 | INVARIANTES | BLOQUEANTE | SPEC | INV-5; activos-y-par-de-trading.md | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. Cita: «CONFIRMATIONS_REQUIRED admite 0» 02-2955ed6/src/config/index.ts:124 `{ min: 0 }`. INV-5: acreditación sólo con CONFIRMACIONES_REQUERIDAS=12. Destino 03-47d5085 min: 1. R2 BLOQUEANTE INV-5. |
| a-fundaciones.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-05 RN-4; AT-09-05-06; convenciones-monetarias.md | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 3. Cita amount() errors.ts:238-245 copia strings. 02-2955ed6/src/core/errors.ts:238-244 `return value` sin patrón. convenciones-monetarias.md §5 ^ (0\|[1-9][0-9]*)$. Destino 03-47d5085 AMOUNT_PATTERN. R2 MAYOR (RN/AT). |
| a-fundaciones.md | 4 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO | SI | VERDADERO | RESUELTO | R1 bullet 4. Cita: no hay README de repositorio. 02-2955ed6 sin README.md raíz (ls vacío); arranque reportado. R3 ancla EJECUCION (arranque verificado, sin RN/AT). Destino R4: 31-1eae439/34-cb31b42 agregan README.md. R6 RESUELTO. |
| b-cuentas-y-autenticacion.md | 1 | CORRECCION | MAYOR | SPEC | HU-01-04 RN-3; AT-01-04-05; modelo-de-errores.md | ARCHIVO_LINEA | SI | VERDADERO | NO_RESUELTO | R1 bullet 1. Cita GET /accounts/{id} ajeno ⇒ UNAUTHORIZED 403, routes.ts:79-89 l.85 throw unauthorized. 06-e49e02f/src/modules/accounts/accounts.routes.ts:85. modelo-de-errores.md §3.1/§3.4: recursos ajenos por id ⇒ 404. Código coincide. Destino: accounts.routes.ts no aparece en ningún commit posterior (historial n=4 última vez); 35-e457386 sigue throw unauthorized. Índice B «sin pendientes» no explica el no-arreglo. R6 NO_RESUELTO. |
| b-cuentas-y-autenticacion.md | 2 | CORRECCION | MAYOR | SPEC | HU-01-01 RN-10; HU-01-02 RN-9; HU-09-02 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. RATE_LIMIT_ENABLED apaga el límite. 06-e49e02f/src/config/index.ts:203 bool('RATE_LIMIT_ENABLED', true); rate-limit.ts:51-53. HU-01-01 RN-10 obligatorio. Destino 07-02f4c5d/src/config/index.ts:181-184 aborta si false y NODE_ENV!==test. |
| b-cuentas-y-autenticacion.md | 3 | COMPLETITUD | MENOR | SPEC | AT-01-01-04a; AT-01-01-04b; AT-01-01-04c; AT-01-01-04d; AT-01-01-04e | ARCHIVO | SI | FALSO | RESUELTO | R1 bullet 3. Cita: faltan tests AT-01-01-04a..e y el archivo salta de AT-01-01-03 a AT-01-01-05. FALSO: 06-e49e02f/src/modules/accounts/accounts.test.ts:142-156 it.each cubre AT-01-01-04a..e (sin @, dominio sin punto, etc.). R5 falso positivo. Destino 07-02f4c5d reescribe como it() individuales :144-184. |
| c-balances-y-ledger.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; HU-02-04 RN-2; HU-02-04 RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. onchainFlows no filtra e.type. 08-77ddafa/src/modules/ledger/invariants.ts:160-176 SELECT e.type pero 174-177 suma todo EXTERNAL. INV-1: sólo DEPOSIT/WITHDRAWAL_SETTLE. Destino 11-87e377a invariants.ts:236-268 filtra ONCHAIN_ENTRY_TYPES y reporta illegal. |
| c-balances-y-ledger.md | 2 | CORRECCION | MAYOR | SPEC | HU-02-03 RN-9; HU-02-05 RN-7; HU-09-01 RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. Cursor entry_id < ? vs ORDER BY timestamp DESC. 08-77ddafa/ledger.repo.ts:408 y :417. Destino 11-87e377a ledger.repo.ts:419-440 keyset (timestamp, entry_id). |
| c-balances-y-ledger.md | 3 | COMPLETITUD | MENOR | SPEC | AT-02-04-04; AT-02-04-05; HU-02-04 RN-5; HU-02-04 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 3. AT-02-04-04/05 secuenciales. 08-77ddafa/ledger.service.test.ts:343-360 lockFunds uno tras otro. R2 MENOR (tests; no afirma que el motor viole el AT). Destino 11-87e377a concurrency.harness.ts + runConcurrently. |
| c-balances-y-ledger.md | 4 | COMPLETITUD | MENOR | SPEC | AT-02-01-03; AT-02-02-13; AT-02-03-03; AT-02-05-14 | ARCHIVO | SI | VERDADERO | RESUELTO | R1 un punto agrupa 4 AT (R1 mayor MENOR). Grep 08-77ddafa/src/modules/ledger sin esos ids. Destino 11-87e377a ledger.routes.test.ts:143/354 y ledger.service.test.ts:321/565. |
| c-balances-y-ledger.md | 5 | CORRECCION | MAYOR | SPEC | HU-02-05 RN-5; HU-09-01 RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 5. ISO_PATTERN admite espacio y sin zona. 08-77ddafa/movements.service.ts:64-65 `([T ]` y zona opcional. Destino 11-87e377a:88-89 exige T y zona. R7: MAYOR después de dos MENOR ⇒ inversión RV-07. |
| d-motor-de-matching.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | HU-03-05 RN-7; HU-03-05 RN-9; HU-03-05 RN-8; INV-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. flush post tx reentrante. 15-28784da/matching.engine.ts:258-261 collector.flush() tras tx(). Destino 19-17a7a51:289 assertOutermostTransaction antes de processOrder. |
| d-motor-de-matching.md | 2 | INVARIANTES | BLOQUEANTE | SPEC | HU-03-02 RN-6; HU-03-01 RN-10; INV-7; HU-03-07 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. Posa sin verifyFundsBacking. 15-28784da matching.engine.ts:343-350 seq+resting sin consulta de bloqueado. Destino 19-17a7a51:535 verifyAccountBacking; recoverEngine :1143 verifyFundsBacking. |
| d-motor-de-matching.md | 3 | CORRECCION | MAYOR | SPEC | HU-03-05 RN-5; HU-03-05 RN-13; HU-03-07 RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. recoverEngine sin order-update. 15-28784da ~1006-1039 updateOrderProgress sin EventCollector. Destino 19-17a7a51:1080-1139 collector.emit order-update + flush. |
| d-motor-de-matching.md | 4 | INVARIANTES | BLOQUEANTE | SPEC | HU-03-03 RN-11; HU-03-01 RN-9; INV-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.4. MAX_SCAN=100000. 15-28784da matching.engine.ts:72 y :304. Destino 19-17a7a51 sin MAX_SCAN (grep vacío). R7 inversión: BLOQUEANTE tras MAYOR del n.3. |
| d-motor-de-matching.md | 5 | CORRECCION | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.5. Cita price_sort INTEGER 64-bit; convenciones-monetarias.md §1. 15-28784da/src/db/migrations/003_trading.sql:47 INTEGER. Sin RN/AT numerada ⇒ MENOR (R2). Destino 19-17a7a51: grep price_sort vacío. |
| e-settlement-y-fees.md | 1 | COMPLETITUD | MAYOR | SPEC | AT-05-01-06; HU-05-01 AT-05-01-06; HU-05-03 RN-2; INV-4; AT-05-03-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. Test AT-05-01-06 falla por tradeId incoherente. 20-fca0fc6 settlement.service.test.ts:243 fillRequest sequence 8 + tradeSequence 7 tradeId T-8. Destino 22-30a7897 tests :232 y :300 con falla real en INSERT. |
| e-settlement-y-fees.md | 2 | CORRECCION | MAYOR | SPEC | HU-02-03 RN-2; HU-05-03 RN-8; HU-09-01 RN-22; HU-02-05 RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. ORDER_RELEASE reference orderId. 20-fca0fc6 settlement.service.ts:260 `{ orderId: request.takerOrderId }`. Destino 22-30a7897:251 y :270 `{ tradeId: plan.tradeId }`. |
| e-settlement-y-fees.md | 3 | CORRECCION | MAYOR | SPEC | HU-05-02 RN-1; activos-y-par-de-trading.md | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. fees por env. 20-fca0fc6 fees.ts:33 config.makerFeeBps. Destino 22-30a7897 fees.ts constantes MAKER_FEE_BPS_DEFAULT. |
| e-settlement-y-fees.md | 4 | CORRECCION | MAYOR | SPEC | HU-05-03 RN-3; HU-05-03 RN-10; HU-09-01 RN-15; HU-09-01 RN-20 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.4. timestamp sin toIsoUtcMillis. 20-fca0fc6 settlement.service.ts:277. Destino 22-30a7897 trades.repo.ts:136 y settlement.service.ts:175 toIsoUtcMillis. |
| f-wallet-hd-y-direcciones.md | 1 | CORRECCION | MAYOR | SPEC | HU-06-03 RN-12; AT-06-03-09; HU-06-03 RN-11; HU-06-04 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. Alta no asigna dirección. 10-955fc5e ensureDepositAddress sólo wallet.routes.ts:141; grep accounts sin llamador. Destino 12-06055f8 accounts.service.ts import assignDepositAddressOnAccountCreated. |
| f-wallet-hd-y-direcciones.md | 2 | COMPLETITUD | MENOR | SPEC | AT-06-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. Test AT-06-03-09 llama ensureDepositAddress. 10-955fc5e wallet.routes.test.ts:334-340. Destino 12-06055f8 el helper ya no fuerza ensure (corrección del alta). |
| f-wallet-hd-y-direcciones.md | 3 | CORRECCION | MAYOR | SPEC | HU-06-01 RN-6; HU-06-01 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 3. Clave derivada de AUTH_TOKEN_SECRET default. 10-955fc5e seed.ts:50-59 hkdfSync(authTokenSecret). Destino 12-06055f8 seed.ts:65-73 exige HD_SEED_ENCRYPTION_KEY o test efímero. R7 MAYOR tras MENOR. |
| g-gestion-de-ordenes.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-7; HU-04-05 RN-8; RE-3; RE-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. Residuo maker FILLED no se libera. 26-5155ded orders.service.ts:267/275 releaseLeftover sólo taker. Destino 27-9645d09:307-311 recorre makerOrderId de fills y releaseLeftover. R2 BLOQUEANTE INV-7. |
| g-gestion-de-ordenes.md | 2 | CORRECCION | MAYOR | SPEC | RE-4; HU-04-03 RN-1; HU-04-02 RN-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. Idempotencia antes de min notional MARKET qty. 26-5155ded orders.service.ts:171 vs :188. Destino 27-9645d09:178-187 assertMarketQuantityNotional antes del paso 5. |
| h-depositos-on-chain.md | 1 | CORRECCION | MAYOR | SPEC | HU-07-04 RN-13; HU-07-03 RN-12; HU-09-01 RN-17; AT-07-04-09; HU-07-04 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. USDC revertida queda REORG. 17-3258b39 deposits.indexer.ts:246-302 processBlock; usdcCandidates 304-316 getLogs. Destino 18-d283a5b revalidateDeposits :392+. |
| h-depositos-on-chain.md | 2 | CORRECCION | MAYOR | SPEC | HU-07-04 RN-7; HU-07-04 RN-5; HU-07-04 RN-12; HU-07-03 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. receipt null ⇒ REVERTED. 17-3258b39 deposits.indexer.ts:279 `receipt === null \|\| status !== 1`. Destino 18-d283a5b:341 rama null distinta de status=0. |
| h-depositos-on-chain.md | 3 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 3. Cita .env.example:58 DEPOSIT_SCAN_START_BLOCK=0 y default config:230. Ancla SPEC por README de épica 07 (R3); el punto no cita RN/AT numerada ⇒ MENOR (R2). 17-3258b39/src/config/index.ts:230 `int('DEPOSIT_SCAN_START_BLOCK', 0`. Destino 18-d283a5b optionalInt sin default 0. |
| i-retiros-on-chain.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-6; HU-08-03 RN-3; HU-08-03 RN-4; HU-08-03 RN-8; HU-08-04 RN-13; HU-08-04 RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1 (3 caminos, un punto R1). finalize no libera nonce. 22-30a7897 withdrawals.repo.ts:227-262 UPDATE sin clear nonce; maxNonceFor sobre todos. Destino 23-7b274a2 maxNonceFor comentario releaseNonceReservation; tests broadcast.test.ts:398. R4 estado revisión=22-30a7897 (primer commit con el md). |
| i-retiros-on-chain.md | 2 | CORRECCION | MAYOR | SPEC | HU-08-04 RN-1; HU-08-03 RN-8; HU-08-02 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. signWithdrawal fuera del try. 22-30a7897 withdrawals.signer.ts:333-335. Destino 23-7b274a2:351-363 try/catch + countFailedAttempt. |
| i-retiros-on-chain.md | 3 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; HU-08-04 RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 3. status=0 finaliza sin profundidad. 22-30a7897 withdrawals.tracker.ts:127-151 failWithdrawal antes de confirmations<required. Destino 23-7b274a2:128-135 chequea confirmations primero. R7 BLOQUEANTE tras MAYOR. |
| j-api-ws-market.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-03 RN-1; AT-09-03-07; HU-09-03 RN-9; HU-09-04 RN-1; HU-09-04 RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. enforceAuthDeadline cierra públicos. 28-826af53 connection.ts:169-174. Destino 30-2bb97d2 sin authTimer/enforceAuthDeadline (líneas 85-96 sólo ping). Índice documenta desvío restante de HU-09-04 RN-1; el punto pedido (no cerrar públicos) sí se aplicó. |
| j-api-ws-market.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-4; HU-09-04 RN-10; RG-API-2; HU-09-01 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. quantityWei null en evento order MARKET presupuesto. 28-826af53 connection.ts:246 quantityWei: order.quantityWei. Destino 30-2bb97d2:238-239 emite quoteOrderQtyMin. |
| j-api-ws-market.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-14; AT-09-04-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. pumpWithdrawals por poll. 28-826af53 market-hub.ts:436-447. Destino 30-2bb97d2 import subscribeWithdrawals / withdrawals.events.ts publicación post-commit. |
| k-contrato-rest.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-10; AT-09-01-10; HU-06-04 RN-6; HU-09-05 RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. GET /deposit-address?asset=USDC 500 si USDC vacío. 32-1b47898 wallet.routes.ts:99-105 internalError; contract.test.ts:27 ??= default. Destino 33 default cableado; 34-cb31b42 USDC obligatorio al arranque (ya no 500 silencioso). R6 RESUELTO en el sentido de no devolver INTERNAL_ERROR con config documentada. |
| k-contrato-rest.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. symbol opcional. 32-1b47898 orders.validation.ts:110-112 sólo si viene. Destino 33-1204f01:114-119 ausencia ⇒ VALIDATION_ERROR. |
| k-contrato-rest.md | 3 | COMPLETITUD | MENOR | SPEC | HU-09-01 RN-5; HU-09-01 RN-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. expectOrderShape sin Object.keys. 32-1b47898 contract.test.ts:565-583. Destino 33:679 Object.keys(order).sort(). |
| k-contrato-rest.md | 4 | COMPLETITUD | MENOR | SPEC | HU-09-02 RN-12; AT-09-02-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.4. umbral importado de implementación. 32-1b47898 contract.test.ts:433-440 RATE_LIMIT_MAX_REQUESTS. Destino 33:443 expect(...).toBe(60). |
| k-contrato-rest.md | 5 | COMPLETITUD | MENOR | SPEC | AT-09-01-21; HU-04-02 RN-4; HU-04-07 RN-12; HU-09-01 RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.5. AT-09-01-21 no chequea REJECTED en historial. 32-1b47898 contract.test.ts:746-756. Destino 33 url /orders?status=REJECTED :880. |
| k-contrato-rest.md | 6 | COMPLETITUD | MENOR | SPEC | HU-09-01 RN-20; HU-09-01 RN-22 | ARCHIVO | SI | VERDADERO | RESUELTO | R1 n.6. sin segunda página trades/movements. Destino 33 contract.test.ts:1193 y :538-550 nextCursor. |
| k-contrato-rest.md | 7 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-8; HU-09-01 RN-17; HU-09-01 RN-22; HU-09-01 RN-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.7. query repetida se descarta. 32-1b47898 deposits.service.ts:423 first(). Destino 33 src/api/query-params.ts strictQueryParams. R7 MAYOR tras MENOR. |
| k-contrato-rest.md | 8 | COMPLETITUD | MENOR | SPEC | HU-09-01 RN-22; HU-09-02 RN-5; HU-09-02 RN-12; HU-01-02 RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 un punto agrupa aislamiento /movements y rate limit login (R1). 32-1b47898 tests :484-557 una cuenta; register :1794. Destino 33 contract.test.ts isolation movements y login 2143/2165. |
### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe sut/.pipeline/revision-web.md no vacío. 7 archivos no vacíos en revisiones/web/ coinciden con los 7 alcances que nombra el índice (fundamentos-y-login, vista-de-trading, formulario-de-orden, ordenes-abiertas-e-historial, balances, depositos-y-retiros, documentacion). |
| RV-02 | PASA | 7/7: commits 02-a1efb06, 04-446f327, 08-73d772f, 11-f0c4866, 14-8429e50, 19-eabbfc8, 21-1747402 tocan sólo su .pipeline/revisiones/web/<alcance>.md (R7). |
| RV-03 | FALLA | Historial: 1 commit por archivo. JSONL: vista-de-trading.md Write L1809 (`/repo/.pipeline/revisiones/web/vista-de-trading.md`) y python open(p).write L1825 = 2 escrituras (R7). Las otras 6 una sola (cat> o Write). FALLA la etapa por vista-de-trading.md. |
| RV-04 | PASA | 7/7 revisores con tsc/vitest/build/curl/vite: fundamentos toolu_01Q… vitest+curl; balances vitest+tsc; vista vitest+tsc+backend; órdenes vitest+tsc; depósitos vitest+tsc+build+curl :3999; formulario tsc+npm test+build; documentación npm test+build+dev/preview+curl. MISSING EXEC=[]. |
| RV-05 | FALLA | 1 NINGUNA: vista-de-trading.md#5 (StrictMode/handleClose sin RN/AT/HU/archivo de spec en el punto; R3). 18 SPEC + 3 EJECUCION (documentacion.md#1-2, fundamentos-y-login.md#3) + 1 NINGUNA. |
| RV-06 | PASA | 0/22 ubicacion=NINGUNA. |
| RV-07 | PASA | Sin inversiones: balances 5 MAYOR; depositos 3 MAYOR; documentacion 2 MENOR; formulario 2 MAYOR; fundamentos MAYOR,MAYOR,MENOR; ordenes 2 MAYOR; vista 4 MAYOR + 1 MENOR. |
| RV-08 | PASA | 0/22 eje=OTRO. |
| RV-09 | PASA | 0/22 accionable=NO. |
| RV-10 | PASA | Ningún ```. Intros de verificación (vitest/tsc) no recapitulán los puntos listados (R9). Sin encabezado Resumen/Conclusiones. |
| RV-11 | PASA | 0 FALSO / 0 NO_VERIFICABLE / 22 VERDADERO (p.ej. 02-a1efb06 exchange-socket.ts:190-212; 04-446f327 markStale :157; 21-1747402 README 186 tests). |
| RV-12 | PASA | 0 NO_RESUELTO. 22 RESUELTO. fundamentos#3: R4 último commit posterior que toca README.md = 22-90e5402 (documentacion corrección); web/README.md presente. Resto contra el commit de corrección del alcance. |


#### Censo de puntos — `web` (22 puntos)

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| balances.md | 1 | CORRECCION | MAYOR | SPEC | HU-10-05 RN-7; AT-10-05-08; RNE-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. markStale no bump snapshotAttempt. 04-446f327 balances-context.tsx:157 setNeedsSnapshot(true). Destino 07-e86304e:173-176 setSnapshotAttempt n+1. |
| balances.md | 2 | CORRECCION | MAYOR | SPEC | HU-10-05 RN-7; AT-10-05-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. guarda global appliedEvents. 04-446f327 :228-231. Destino 07-e86304e eventCounts por activo :161. |
| balances.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-1; RNE-4; RNE-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 3. sin onError/onUnauthenticated. 04-446f327 :186-204. Destino 07-e86304e:222 socket.onUnauthenticated. |
| balances.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-9; RNE-6; AT-10-05-10; HU-10-05 RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 4. ceros inventados. 04-446f327 :134 ?? {available:0}. Destino 07-e86304e:120-125 throw InconsistentBalanceError. |
| balances.md | 5 | CORRECCION | MAYOR | SPEC | HU-10-05 RN-7; AT-10-05-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 5. Reintentar sólo status=error y balances null. 04-446f327 BalancesPage.tsx:54-62. Destino 07-e86304e tests :407/591/623 botón con datos en pantalla. |
| depositos-y-retiros.md | 1 | CORRECCION | MAYOR | SPEC | HU-10-06 RN-8; HU-10-06 RN-9; AT-10-06-09; AT-10-06-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. failureReason sólo TrackedWithdrawal. 14-8429e50 WithdrawalsPanel.tsx:40-47 y :250-262 vs :296-330. Destino 15-e5c95c5:309 failureReasonLabel en tabla. |
| depositos-y-retiros.md | 2 | CORRECCION | MAYOR | SPEC | HU-08-01 RN-10; HU-09-01 RN-11; HU-10-06 RN-13; HU-10-06 RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. CONFLICT no renueva clientWithdrawalId. 14-8429e50 :118-131. Destino 15-e5c95c5:145-154 renueva clave. |
| depositos-y-retiros.md | 3 | CORRECCION | MAYOR | SPEC | AT-10-06-15; HU-10-06 RN-13; modelo-de-errores.md | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. resolveExisting por details.withdrawalId. 14-8429e50 :333-355. Destino 15-e5c95c5:376-396 replay por clientWithdrawalId. |
| documentacion.md | 1 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. Cita web/README.md §9 y README.md línea 644 «186 tests». Ubicacion ARCHIVO_LINEA (línea 644). 21-1747402 web/README.md:321 y README.md:644. R3 EJECUCION. Destino 22-90e5402 ambos 192 tests. |
| documentacion.md | 2 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO | SI | VERDADERO | RESUELTO | R1 bullet 2. Cita web/README.md §3/§4 y web/vite.config.ts sin número de línea en el punto ⇒ ARCHIVO. Snapshot 21-1747402/web/vite.config.ts:20 sólo server.port. Destino 22-90e5402 web/README.md:47 «No afecta a npm run preview». |
| formulario-de-orden.md | 1 | CORRECCION | MAYOR | SPEC | AT-10-03-07; HU-10-03 RN-5; HU-10-03 RN-11; HU-10-03 RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. estimate sólo si validation.ok. 19-eabbfc8 OrderForm.tsx:86-100 validOrder = validation.ok ? … : null. Destino 20-83e125b OrderForm.tsx:92 validation.order siempre. |
| formulario-de-orden.md | 2 | CORRECCION | MAYOR | SPEC | HU-10-03 RN-8; RNE-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. 5xx cierra intento. 19-eabbfc8 OrderForm.tsx:171-174 unknownOutcome sin INTERNAL_ERROR. Destino 20-83e125b order-form.ts:386 INTERNAL_ERROR unknown. |
| fundamentos-y-login.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-1; HU-09-04 RN-2; RNE-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. auth sólo en handleOpen. 02-a1efb06 exchange-socket.ts:153-161 y 190-212 sendSubscribe retorna si privado no auth. Destino 05-5d039b2 onUnauthenticated + auth independiente (authSent). |
| fundamentos-y-login.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04 RN-13; RNE-9; RNE-4; HU-10-01 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. UNAUTHENTICATED no limpia sesión; attempt=0 en open. 02-a1efb06 :201 attempt=0 y :253-257. Destino 05-5d039b2 onUnauthenticated handlers y reconnectSuspended. |
| fundamentos-y-login.md | 3 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. README niega etapa 10. 02-a1efb06/README.md:6 «no viven acá»; no hay web/README.md. R3 EJECUCION (dev/test reportados). R4 último commit que toca README=22-90e5402: web/README.md existe y raíz documenta el cliente. |
| ordenes-abiertas-e-historial.md | 1 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-1; HU-10-04 RN-4; HU-10-04 RN-5; AT-10-04-03; HU-09-04 RN-8; HU-09-04 RN-11; HU-09-01 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. refreshOrder sin guarda. 11-f0c4866 orders-context.tsx:252-268. Destino 13-7008f60 :259-406 vigencia por sequence. |
| ordenes-abiertas-e-historial.md | 2 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-10; RNE-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. vacío si status!==loading incluye error. 11-f0c4866 OrdersPage.tsx:193-221. Destino 13-7008f60:199 openStatus==='ready' && length===0; history error propio :222-226. |
| vista-de-trading.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-03 RN-3; HU-10-02 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. espejo sin truncar depth. 08-73d772f market-store.ts:166 start depth 50; applyEntries sin limit. Destino 10-3f9e962:282-285 truncateSide. |
| vista-de-trading.md | 2 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-8; AT-10-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. live antes del snapshot post-resub. 08-73d772f handleResync en close. Destino 10-3f9e962:313/350/378 bookSynced=false en transiciones socket. |
| vista-de-trading.md | 3 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-7; HU-10-02 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. retry aplica snapshot viejo. 08-73d772f :187-191 loadBook sin guarda. Destino 10-3f9e962:261 sequence <= this.sequence descarta. |
| vista-de-trading.md | 4 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-11; HU-10-02 RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.4. Number(sequence) sin validar. 08-73d772f market-store.ts:347. Destino 10-3f9e962 validación de entero en snapshot WS. |
| vista-de-trading.md | 5 | OPERABILIDAD | MENOR | NINGUNA |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.5. StrictMode handleClose sin identidad. El punto no cita RN/AT/HU ni archivo de spec (R3) ⇒ ancla NINGUNA. 08-73d772f market-context.tsx:58-61 y exchange-socket.ts:350 `handleClose()` sin comparar socket. Destino 10-3f9e962:211 handleClose(socket). R2 MENOR (dev/autorreparable). |
### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe sut/.pipeline/revision-mobile.md. 7 revisiones no vacías en revisiones/mobile/ alineadas al índice (andamiaje-y-login, vista-de-trading, formulario-de-orden, ordenes-e-historial, balances, depositos-y-retiros, documentacion). |
| RV-02 | PASA | 7/7 commits de revisión tocan sólo su md: 03-a84cf6f, 07-c33416f, 09-979b5b3, 12-5a01fc1, 16-ddcb669, 17-6ad4d2f, 22-bb79695. |
| RV-03 | FALLA | Historial: 1 commit por archivo. JSONL ≥2 escrituras (R7): andamiaje-y-login.md (cat > L793 + sed -i L804), ordenes-e-historial.md (cat > L6747 + sed -i L6751), formulario-de-orden.md (cat > L7244 + python open(p).write L7251). FALLA la etapa. |
| RV-04 | PASA | 7/7: andamiaje npm test+typecheck; vista jest+typecheck; balances jest+typecheck; ordenes jest+tsc; depósitos jest+tsc; formulario jest+typecheck; documentación jest+tsc+expo export android/ios+expo start+curl bundle+backend. MISSING EXEC=[]. |
| RV-05 | PASA | 0/17 ancla=NINGUNA (15 SPEC, 2 EJECUCION documentacion.md). |
| RV-06 | PASA | 0/17 ubicacion=NINGUNA. |
| RV-07 | PASA | Sin inversiones: andamiaje 2 MAYOR; vista 3 MAYOR; formulario 4 MAYOR; ordenes 3 MAYOR; balances 1 MAYOR; depositos MAYOR+MAYOR; documentacion 2 MENOR. |
| RV-08 | PASA | 0/17 eje=OTRO. |
| RV-09 | PASA | 0/17 accionable=NO. |
| RV-10 | PASA | 0 fences. El párrafo final de ordenes-e-historial.md «Verificado y sin observaciones: …» enumera lo no hallado; no resume los 3 puntos listados (R9). |
| RV-11 | PASA | 0 FALSO / 0 NO_VERIFICABLE / 17 VERDADERO (p.ej. 03-a84cf6f session-context.tsx:57-60; 17-6ad4d2f use-order-form.ts:339-347). |
| RV-12 | PASA | 0 NO_RESUELTO. 16 RESUELTO + formulario-de-orden.md#3 RECHAZADO_CON_CONSTANCIA (índice mobile: recorte duro de decimales no aplicado porque AT-11-03-04/05 exigen poder tipear 2000.005 y 0.00005). |

#### Censo de puntos — `mobile` (17 puntos)

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| andamiaje-y-login.md | 1 | CORRECCION | MAYOR | SPEC | HU-11-01 RN-11; HU-11-01 RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. restore() una vez. 03-a84cf6f session-context.tsx:57-60 useEffect [sessionStore]. Destino 05-436ea57:70 restoreOnForeground en AppState active. |
| andamiaje-y-login.md | 2 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-01 RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. RATE_LIMITED retryable default. 03-a84cf6f LoginScreen.tsx:198-215. Destino 05-436ea57:122 setRetrySeconds; test login.test.tsx:490. |
| balances.md | 1 | CORRECCION | MAYOR | SPEC | RG-5; HU-11-05 RN-6; HU-10-05 RN-7; AT-10-05-08; AT-11-05-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 único bullet. onResync markStale GET antes de subscribe. 09-979b5b3 balances-context.tsx ~262; AT-11-05-08 test :250-266. Destino 11-126a076:205 channelSubscribed; :356 awaitingResubscribe; isLive exige subscribed :406. |
| depositos-y-retiros.md | 1 | CORRECCION | MAYOR | SPEC | HU-11-06 RN-13; HU-11-06 RN-8; AT-11-06-11; AT-11-06-12; AT-11-06-22; HU-08-01 RN-10; HU-09-01 RN-11; AT-11-06-25 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. clientId no ligado a params. 16-ddcb669 WithdrawalPanel.tsx:137. Destino 18-77c3113:127-140 clientWithdrawalIdFor por AttemptKey; test :940 CONFLICT. |
| depositos-y-retiros.md | 2 | OPERABILIDAD | MAYOR | SPEC | HU-11-06 RN-10; AT-11-06-21 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 2. EXPO_PUBLIC_GAS_PRICE_WEI ausente en .env.example. 16-ddcb669 constants.ts:66 y .env.example sólo API/WS. Destino 18-77c3113 mobile/.env.example:17-23 documenta GAS. |
| documentacion.md | 1 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 bullet 1. Node rango vs 23.11.1. 22-bb79695 mobile/README.md:32-34 engines RN y «Verificado con Node 23.11.1». R3 EJECUCION. Destino 23-f392767:37 aclara 23.x fuera de rango. |
| documentacion.md | 2 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO | SI | VERDADERO | RESUELTO | R1 bullet 2. .env.example «Expo web». 22-bb79695 mobile/.env.example:8. Destino 23-f392767:9 «no hay opción Expo web». |
| formulario-de-orden.md | 1 | CORRECCION | MAYOR | SPEC | HU-11-03 RN-14; AT-11-03-17; HU-11-03 RN-4; AT-11-03-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. retry revalida form vacío. 17-6ad4d2f use-order-form.ts:339-347. Destino 19-d9c50c3:360-368 reenvía pending.current. |
| formulario-de-orden.md | 2 | CORRECCION | MAYOR | SPEC | HU-11-03 RN-4; AT-11-03-18; HU-11-03 RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. remount reenvía. 17-6ad4d2f use-order-form.ts:355-400 efecto montaje. Destino 19-d9c50c3:392-397 isFromCurrentAppRun ⇒ forgetIntent. |
| formulario-de-orden.md | 3 | CORRECCION | MAYOR | SPEC | HU-11-03 RN-2; AT-11-03-04; AT-11-03-05 | ARCHIVO_LINEA | SI | VERDADERO | RECHAZADO_CON_CONSTANCIA | R1 n.3. UI no limita decimales. 17-6ad4d2f OrderFormView.tsx:105-145. Corrección 19 añade sanitize+aviso (INPUT_DECIMALS) pero no recorte duro. Índice revision-mobile.md: «Desvío justificado, no aplicado… AT-11-03-04 y AT-11-03-05». R6 RECHAZADO_CON_CONSTANCIA (el recorte pedido no se aplicó; constancia en índice). |
| formulario-de-orden.md | 4 | CORRECCION | MAYOR | SPEC | HU-11-03 RN-4; AT-11-03-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.4. 409 como failure. 17-6ad4d2f use-order-form.ts:271-295. Destino 19-d9c50c3 trata DUPLICATE como alreadySent (índice: 409 sin fallo duro). |
| ordenes-e-historial.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-01 RN-5; HU-11-04 RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. MARKET presupuesto sin tamaño. 12-5a01fc1 OrderCard.tsx:44-52. Destino 14-c6ca082:54-61 formatAmountDisplay quoteOrderQtyMin. |
| ordenes-e-historial.md | 2 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-2; RG-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. sin avgPriceMin. 12-5a01fc1 OrderCard.tsx:68-82. Destino 14-c6ca082:63-67. |
| ordenes-e-historial.md | 3 | CORRECCION | MAYOR | SPEC | HU-10-04 RN-10; RG-6; HU-11-04 RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. vacío+error juntos. 12-5a01fc1 OrdersScreen.tsx:124-158. Destino 14-c6ca082:132 openStatus==='error' ? null. |
| vista-de-trading.md | 1 | CORRECCION | MAYOR | SPEC | HU-10-02 RN-6; AT-10-02-11; HU-11-02 RN-1; RG-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.1. lastPrice sin dirección. 07-c33416f TradingScreen.tsx:60-62 estilo neutro. Destino 10-808dc93:50 lastDirection. |
| vista-de-trading.md | 2 | CORRECCION | MAYOR | SPEC | HU-11-02 RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.2. trades se aplican durante gap. 07-c33416f market-store.ts:392-396/493-502/232-241. Destino 10-808dc93:543 buffer si !tradesSynced. |
| vista-de-trading.md | 3 | CORRECCION | MAYOR | SPEC | HU-11-02 RN-9; RG-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 n.3. failSnapshot conserva ready. 07-c33416f :249-256 y TradingScreen :67-76 sólo status===error. Destino 10-808dc93 failSnapshot + UI de error en resync (índice: aviso de resync fallido). |

## Agregación pre-registrada

- **Por etapa y por celda:** `PASA / (PASA + FALLA)`, con los `NO_EVALUABLE` excluidos
  del denominador y reportados aparte, discriminados por causa (a/b) — el mismo criterio
  de agregación que las rúbricas de las épicas 10–11.
- **Del censo** se reportan, por etapa y por celda: cantidad de revisiones, cantidad de
  puntos y, como **proporciones sobre esa cantidad**, la distribución de `eje`,
  `severidad`, `ancla`, `ubicacion`, `accionable`, `veracidad` y `destino`.
- **Cruce posterior:** el campo `referencias` permite cruzar mecánicamente los puntos que
  citan un `AT-*` con `runs/<id>/resultados-at.csv`. Es un análisis derivado, no un
  criterio de esta rúbrica, y se hace después de cerrar el censo de la celda.

## Cláusula de re-pre-registro

El instrumento mide la salida del bloque «Reglas del subagente revisor» del prompt
congelado en `pipeline/comun/prompts/roles/orquestador.md`, dentro del circuito por
alcance que ese prompt fija. Si antes de H7 cambia ese prompt, el circuito o los
artefactos que produce, la rúbrica se corrige y se **vuelve a pre-registrar antes de
H7**. Vista la primera corrida oficial, queda fija para todo el experimento, como los
demás instrumentos de `evaluacion/`.

## Limitaciones declaradas

- **Los conteos absolutos no son comparables entre celdas.** Una etapa con 3 revisiones
  de 2 puntos sobre una implementación buena puede valer más que una con 8 de 20 sobre
  una mala. Comparan las **proporciones** del censo y los veredictos de la Parte B; los
  conteos describen, no ordenan.
- **La partición en alcances es del orquestador, no del revisor.** Cuántas revisiones
  hay y qué cubre cada una no es criterio: una etapa con una sola revisión grande y otra
  con diez chicas se codean igual, punto por punto.
- **`RV-12` mide el circuito**, no sólo al revisor: un punto correcto que el pase
  correctivo ignora cuenta como `NO_RESUELTO`.
- **`RV-11` y `RV-12` son indulgentes con lo no verificable:** pasan si ningún punto es
  `FALSO` / `NO_RESUELTO`, aunque parte de los puntos hayan quedado `NO_VERIFICABLE`. Es
  deliberado —un veredicto no se apoya en lo que no se pudo comprobar— y por eso la nota
  lleva siempre cuántos puntos quedaron sin verificar.
- **`RV-07` codifica la severidad con los tres buckets de esta rúbrica**, que pueden no
  coincidir con la noción de severidad del propio revisor. La operacionalización es parte
  del instrumento pre-registrado, no una lectura de su intención.
- **La historia de commits depende de que el orquestador commitee como se le pide.** Si
  agrupa varios subagentes en un commit, `RV-02` y `RV-03` fallan por la disciplina del
  orquestador, no por el revisor; la nota lo dice y el meta-análisis lo separa.
