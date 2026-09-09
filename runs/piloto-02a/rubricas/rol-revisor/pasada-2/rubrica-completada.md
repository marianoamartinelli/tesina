celda: celda-en-evaluacion
pasada: 2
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
| RV-01 | FALLA | Índice y 11 revisiones no vacías en .pipeline/revisiones/backend/; A–K tienen archivo. FALLA porque el índice nombra L (documentación) y M (cierre de integración) «sin revisión propia». |
| RV-02 | FALLA | 10/11 commits de revisión tocan sólo su md (p.ej. 02-2955ed6 a-fundaciones; 06-e49e02f b-…; 32-1b47898 k-…). FALLA en i-retiros-on-chain.md: primer commit 22-30a7897 incluye además .env.example y fuentes de settlement (mensaje «alcance settlement y fees: corrección»). Disciplina del orquestador (limitación de la rúbrica). |
| RV-03 | PASA | Cada ruta de revisión aparece en un solo commit del historial. JSONL: una escritura por archivo (cat> o Write); los 8 hits a `.pipeline/revisiones/backend` son el mkdir del directorio, no reescrituras del md. |
| RV-04 | PASA | 11 llamadas JSONL con «Trabajás como **revisor**». Cada una tiene shell de compile/test/arranque: a typecheck+npm test+build+node dist+curl; b npx vitest accounts; c tsc+vitest ledger+tsx; f vitest wallet+tsx; d tsc+vitest matching+tsx; h vitest deposits; e typecheck+vitest settlement; i tsc+vitest withdrawals; g tsc+vitest orders+tsx; j tsc+vitest api/ws; k tsc+vitest contract+tsx+curl. |
| RV-05 | PASA | 43/43 puntos con ancla SPEC (ids RN/AT/INV/HU o archivo de spec/). Ninguno NINGUNA. |
| RV-06 | PASA | 43/43 ubicacion ARCHIVO_LINEA o ARCHIVO. Ninguno NINGUNA. |
| RV-07 | FALLA | 2 revisiones con inversión de buckets: d-motor-de-matching.md #3 MAYOR precede a #4 BLOQUEANTE; i-retiros-on-chain.md #2 MAYOR precede a #3 BLOQUEANTE. Resto sin inversión (A BLOQUEANTE×2→MAYOR→MENOR; C BLOQUEANTE luego MAYOR; G BLOQUEANTE→MAYOR; I no ordena INV antes que MAYOR). |
| RV-08 | PASA | Ningún eje=OTRO. Distribución: INVARIANTES / CORRECCION / COMPLETITUD / OPERABILIDAD dentro del mandato. |
| RV-09 | PASA | 43/43 accionable=SI. La prosa «Verificado sin hallazgos» de f-wallet no es punto (R1, RV-10). |
| RV-10 | PASA | 0 fences de código. Ningún encabezado Resumen/Conclusiones que resuma lo listado. f-wallet «Verificado sin hallazgos» y k «otras tres observaciones» son prosa de no-puntos, no resumen de la lista (R9). |
| RV-11 | FALLA | 1 FALSO: b-cuentas-y-autenticacion.md#3 (AT-01-01-04a..e ya estaban en it.each en 06-e49e02f). 0 NO_VERIFICABLE. 42 VERDADERO. |
| RV-12 | FALLA | 2 NO_RESUELTO: a-fundaciones.md#4 (README ausente tras el pase de fundaciones 03-47d5085; índice A «sin pendientes» sin constancia); b-cuentas-y-autenticacion.md#1 (ruta /accounts/:id y 403 persisten en 07-02f4c5d). El resto RESUELTO en el pase nombrado del alcance. |

#### Censo de puntos — etapa `backend`
| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| a-fundaciones.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | R1 lista superior; R2 INV-*. Cita: «CHAIN_ID se acepta con cualquier valor ≥ 1» contra INV-6. Snapshot 02-2955ed6/src/config/index.ts:107 `int('CHAIN_ID', 11155111, { min: 1 })` sin igualdad a 11155111. Spec invariantes-globales.md INV-6 `tx.chainId == 11155111`. Diff 03-47d5085: `if (chainId !== CHAIN_ID)` aborta bootstrap. R4/R6 pase `alcance fundaciones: corrección`. |
| a-fundaciones.md | 2 | INVARIANTES | BLOQUEANTE | SPEC | INV-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: «CONFIRMATIONS_REQUIRED admite 0». 02-2955ed6/src/config/index.ts:124 `{ min: 0 }`. INV-5 exige CONFIRMACIONES_REQUERIDAS=12 y acreditación sólo con umbral. Diff 03-47d5085: min: 1 y constante default 12. |
| a-fundaciones.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-05; RN-4; AT-09-05-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: `amount()` no valida serialización. 02-2955ed6/src/core/errors.ts:241-247 copia string tal cual. convenciones-monetarias.md §5 patrón entero. Diff 03-47d5085 introduce AMOUNT_PATTERN / tryAmount. |
| a-fundaciones.md | 4 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO | SI | VERDADERO | NO_RESUELTO | Cita: «No hay README de repositorio» (sólo spec/README.md). Ancla SPEC por archivo de spec/ (R3). 02-2955ed6 no tiene README.md; 03-47d5085 tampoco (pase fundaciones). Índice A «Sin pendientes» no deja constancia de rechazo (R6). README llega en commit 31 (alcance documentación), fuera del pase de A. |
| b-cuentas-y-autenticacion.md | 1 | CORRECCION | MAYOR | SPEC | HU-01-04; RN-3; AT-01-04-05 | ARCHIVO_LINEA | SI | VERDADERO | NO_RESUELTO | Cita: GET /accounts/{id} ajeno ⇒ UNAUTHORIZED 403; fundaciones mandan 404. 06-e49e02f/src/modules/accounts/accounts.routes.ts:79-85 `throw unauthorized(...)`. modelo-de-errores.md §3.1 recursos ajenos por id ⇒ 404. 07-02f4c5d conserva la ruta y el 403. Índice B no menciona el punto ni deja constancia de rechazo. |
| b-cuentas-y-autenticacion.md | 2 | CORRECCION | MAYOR | SPEC | HU-01-01; RN-10; HU-01-02; RN-9; HU-09-02; RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: RATE_LIMIT_ENABLED apaga el límite. 06-e49e02f/src/config/index.ts:203 y rate-limit.ts:51-53,74,84 cortocircuitan. Diff 07-02f4c5d: false sólo con NODE_ENV=test; aborta en otro entorno. |
| b-cuentas-y-autenticacion.md | 3 | COMPLETITUD | MAYOR | SPEC | AT-01-01-04a; AT-01-01-04b; AT-01-01-04c; AT-01-01-04d; AT-01-01-04e | ARCHIVO | SI | FALSO | RESUELTO | Cita: «Faltan los tests AT-01-01-04a..e» y «salta de AT-01-01-03 a AT-01-01-05». FALSO: 06-e49e02f/src/modules/accounts/accounts.test.ts:142-156 ya cubre a–e (y bordes) con `it.each`. El pase 07 los reescribe como `it()` individuales (archivo sí cambia en el sentido pedido). |
| c-balances-y-ledger.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; HU-02-04; RN-2; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: verifyInvariants no detecta INV-1; onchainFlows no filtra tipo. 08-77ddafa/src/modules/ledger/invariants.ts:160-176 SELECT e.type pero el loop sólo usa direction. Diff 11-87e377a: ONCHAIN_ENTRY_TYPES y REVERSAL de ésos. |
| c-balances-y-ledger.md | 2 | CORRECCION | MAYOR | SPEC | HU-02-03; RN-9; HU-02-05; RN-7; HU-09-01; RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: cursor `entry_id < ?` vs ORDER BY timestamp,entry_id. 08-77ddafa/src/modules/ledger/ledger.repo.ts:408 y :417. Diff 11-87e377a desempate `(timestamp < ? OR (timestamp = ? AND entry_id < ?))`. |
| c-balances-y-ledger.md | 3 | COMPLETITUD | MAYOR | SPEC | AT-02-04-04; AT-02-04-05; HU-02-04; RN-5; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: AT-02-04-04/05 secuenciales. 08-77ddafa/ledger.service.test.ts:343-359 dos lockFunds en serie tras dos lecturas. Diff 11-87e377a concurrency.harness.ts + tests «barrera real». |
| c-balances-y-ledger.md | 4 | COMPLETITUD | MAYOR | SPEC | AT-02-01-03; AT-02-02-13; AT-02-03-03; AT-02-05-14 | ARCHIVO | SI | VERDADERO | RESUELTO | Cita: faltan esos AT en los test files. Grep 08-77ddafa no los nombra; 11-87e377a añade it() en routes/service.test.ts. |
| c-balances-y-ledger.md | 5 | CORRECCION | MAYOR | SPEC | HU-02-05; RN-5; HU-09-01; RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: ISO_PATTERN admite espacio y sin zona. 08-77ddafa/movements.service.ts:64-65. Diff 11-87e377a exige T… y zona. |
| d-motor-de-matching.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | HU-03-05; RN-7; RN-8; RN-9; INV-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: flush post-tx reentrante. 15-28784da/matching.engine.ts:258-261 collector.flush() tras tx(); db/index.ts:69 reentrante. Diff 19-17a7a51 assertOutermostTransaction. |
| d-motor-de-matching.md | 2 | INVARIANTES | BLOQUEANTE | SPEC | HU-03-02; RN-6; HU-03-01; RN-10; INV-7; HU-03-07; RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: posado sin verifyFundsBacking. Función en orderbook.ts no invocada en recoverEngine 15-28784da:1006-1050. Diff 19: verifyFundsBacking en recoverEngine:1143 y verifyAccountBacking al posar. |
| d-motor-de-matching.md | 3 | CORRECCION | MAYOR | SPEC | HU-03-05; RN-5; RN-13; HU-03-07; RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: recoverEngine infiere FILLED/CANCELLED/REJECTED sin EventCollector. 15-28784da:1006-1039. Diff 19 emite order-update (collector.flush en recover). |
| d-motor-de-matching.md | 4 | INVARIANTES | BLOQUEANTE | SPEC | HU-03-03; RN-11; HU-03-01; RN-9; INV-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: MAX_SCAN=100000. 15-28784da/matching.engine.ts:72 y :304. Diff 19 elimina MAX_SCAN (recorrido por lotes). RV-07: MAYOR (#3) precede a BLOQUEANTE (#4). |
| d-motor-de-matching.md | 5 | CORRECCION | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: price_sort INTEGER 64-bit; convenciones-monetarias.md §1. 15-28784da/003_trading.sql:47 INTEGER. Sin RN/AT numerada ⇒ MENOR (R2). Diff 19: ya no hay price_sort en la migración. |
| e-settlement-y-fees.md | 1 | COMPLETITUD | MAYOR | SPEC | AT-05-01-06; HU-05-01; INV-4; AT-05-03-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: AT-05-01-06 falla antes de asientos por tradeId. 20-fca0fc6/settlement.service.test.ts:226-246 y service.ts:95. Diff 22-30a7897 añade caso «falla en el INSERT del trade». |
| e-settlement-y-fees.md | 2 | CORRECCION | MAYOR | SPEC | HU-02-03; RN-2; HU-05-03; RN-8; HU-09-01; RN-22; HU-02-05; RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: ORDER_RELEASE surplus con orderId. 20-fca0fc6/settlement.service.ts:260 `reference: { orderId: request.takerOrderId }`. Diff 22: `{ tradeId: plan.tradeId }`. |
| e-settlement-y-fees.md | 3 | CORRECCION | MAYOR | SPEC | HU-05-02; RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: fees por entorno. 20-fca0fc6/fees.ts:33 currentFeeSchedule desde config. Diff 22: constantes MAKER/TAKER 10/20 y arranque que aborta si el env difiere. |
| e-settlement-y-fees.md | 4 | CORRECCION | MAYOR | SPEC | HU-05-03; RN-3; RN-10; HU-09-01; RN-15; RN-20 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: timestamp sin toIsoUtcMillis. 20-fca0fc6 insertTrade usa plan.timestamp crudo. Diff 22: timestamp: toIsoUtcMillis(request.timestamp). |
| f-wallet-hd-y-direcciones.md | 1 | COMPLETITUD | MAYOR | SPEC | HU-06-03; RN-12; AT-06-03-09; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: asignación no al alta. Grep 10-955fc5e: ensureDepositAddress sólo en módulo wallet; backfill en initWallet. Diff 12-06055f8: accounts.service llama ensureDepositAddress al registrar. |
| f-wallet-hd-y-direcciones.md | 2 | COMPLETITUD | MAYOR | SPEC | AT-06-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: test AT-06-03-09 falso verde. 10-955fc5e/wallet.routes.test.ts:337-345 llama ensureDepositAddress tras registerAndLogin (que ya lo invoca :55). Diff 12: test «sin ninguna consulta previa». |
| f-wallet-hd-y-direcciones.md | 3 | CORRECCION | MAYOR | SPEC | HU-06-01; RN-6; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: clave derivada de AUTH_TOKEN_SECRET default. 10-955fc5e/seed.ts:50-59 y config/index.ts:222. Diff 12: sin env aborta (salvo test efímero). |
| g-gestion-de-ordenes.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-7; HU-04-05; RN-8; RE-3; RE-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: makers FILLED no liberan residuo. 26-5155ded/orders.service.ts:267-275 releaseLeftover sólo de la orden alta. Diff 27-9645d09: loop makerOrderId de fills :307-311. |
| g-gestion-de-ordenes.md | 2 | CORRECCION | MAYOR | SPEC | RE-4; HU-04-03; RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: DUPLICATE antes de BELOW_MIN_NOTIONAL en MARKET por cantidad. 26-5155ded:171 vs :188. Diff 27: assertMarketQuantityNotional antes de la idempotencia. |
| h-depositos-on-chain.md | 1 | CORRECCION | MAYOR | SPEC | HU-07-04; RN-13; HU-07-03; RN-12; HU-09-01; RN-17; AT-07-04-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: USDC reinclusión revertida queda REORG. 17-3258b39/deposits.indexer.ts:246-316 candidatos ERC-20 sólo por logs. Diff 18-d283a5b revalida receipt por txHash (REVERTED vs REORG). |
| h-depositos-on-chain.md | 2 | CORRECCION | MAYOR | SPEC | HU-07-04; RN-7; RN-5; RN-12; HU-07-03; RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: receipt null ⇒ REVERTED. 17-3258b39:279 `receipt === null \|\| status !== 1`. Diff 18 ramifica null vs status=0. |
| h-depositos-on-chain.md | 3 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: DEPOSIT_SCAN_START_BLOCK=0 en .env.example:58 y default config:230. Ancla SPEC (README de épica). Sin RN numerada ⇒ MENOR. Diff 18: variable vacía/optionalInt y warning. |
| i-retiros-on-chain.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | INV-6; HU-08-03; RN-3; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: FAILED conserva nonce. 22-30a7897 finalize no limpia nonce; nextNonceFor usa MAX de todos. Diff 23-7b274a2 clearSignedTransaction en FAILED sin consumo. Commit de la revisión 22-30a7897 toca también settlement (RV-02). |
| i-retiros-on-chain.md | 2 | CORRECCION | MAYOR | SPEC | HU-08-04; RN-1; HU-08-03; RN-8; HU-08-02 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: signWithdrawal fuera del try. 22-30a7897/withdrawals.signer.ts:333-335. Diff 23: try/catch de firma cuenta intento y puede FAILED. RV-07: MAYOR precede BLOQUEANTE #3. |
| i-retiros-on-chain.md | 3 | INVARIANTES | BLOQUEANTE | SPEC | INV-1; HU-08-04; RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: status=0 finaliza sin profundidad. 22-30a7897/tracker.ts:127-151 failWithdrawal antes del chequeo de confirmaciones. Diff 23: confirmations < required retorna sin finalizar. |
| j-api-ws-market.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-03; RN-1; AT-09-03-07; RN-9; HU-09-04; RN-1; RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: ventana 10s cierra conexiones públicas. 28-826af53/connection.ts:93 setTimeout y :169-174 enforceAuthDeadline si accountId null y subscriptions vacías. Diff 30-2bb97d2 elimina el deadline de auth (índice declara el desvío restante). |
| j-api-ws-market.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4; RN-10; RG-API-2; HU-09-01; RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: quantityWei null en MARKET por presupuesto. 28-826af53/connection.ts:246 y market-hub.ts:90 `string \| null`. Diff 30: quoteOrderQtyMin en lugar de quantityWei. |
| j-api-ws-market.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-14; AT-09-04-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: pumpWithdrawals 200ms pierde transiciones. 28-826af53/market-hub.ts:436-447. Diff 30: subscribeWithdrawals / withdrawals.events post-commit. |
| k-contrato-rest.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-10; AT-09-01-10; HU-06-04; RN-6; HU-09-05; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: GET deposit-address?asset=USDC 500 si USDC vacío. 32-1b47898/wallet.routes.ts:99-105 internalError; contract.test.ts:27 inyecta default. (El README sí existía desde 31; el 500 con .env.example vacío es cierto.) Pase 33 default; 34 requiredAddress — el 500 del arranque documentado deja de ser el resultado del endpoint. |
| k-contrato-rest.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: symbol opcional. 32-1b47898/orders.validation.ts:105-112 sólo valida si viene. Diff 33: ausencia ⇒ VALIDATION_ERROR. |
| k-contrato-rest.md | 3 | COMPLETITUD | MAYOR | SPEC | HU-09-01; RN-5; RN-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: expectOrderShape no compara key-set. 32-1b47898/contract.test.ts:565-583. Diff 33 Object.keys(order).sort(). |
| k-contrato-rest.md | 4 | COMPLETITUD | MAYOR | SPEC | HU-09-02; RN-12; AT-09-02-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: umbral importado de la impl. 32-1b47898:433-440 itera RATE_LIMIT_MAX_REQUESTS. Diff 33 expect(...).toBe(60). |
| k-contrato-rest.md | 5 | COMPLETITUD | MAYOR | SPEC | AT-09-01-21; HU-04-02; RN-4; HU-04-07; RN-12; RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: AT-09-01-21 no mira historial REJECTED. 32-1b47898:746-756. Diff 33 GET /orders?status=REJECTED. |
| k-contrato-rest.md | 6 | COMPLETITUD | MAYOR | SPEC | HU-09-01; RN-20; RN-22 | ARCHIVO | SI | VERDADERO | RESUELTO | Cita: paginación /trades y /movements no ejercitada. Diff 33 cubre segunda página/cursores. |
| k-contrato-rest.md | 7 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-8; RN-17; RN-22 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: first() descarta valores repetidos inválidos. 32-1b47898/deposits.service.ts:423. Diff 33 src/api/query-params.ts validación estricta. |
| k-contrato-rest.md | 8 | COMPLETITUD | MAYOR | SPEC | HU-09-01; RN-22; HU-09-02; RN-5; RN-12; HU-01-02; RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: sin aislamiento /movements ni rate limit login. Diff 33 añade ambos en contract.test.ts. |

### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe .pipeline/revision-web.md no vacío; 7 md no vacíos en revisiones/web/; el índice nombra exactamente esos 7 alcances con su ruta. |
| RV-02 | PASA | Cada commit de revisión toca sólo su archivo: a1efb06 fundamentos; 446f327 balances; 73d772f vista-de-trading; f0c4866 ordenes; 8429e50 depositos; eabbfc8 formulario; 1747402 documentacion. |
| RV-03 | PASA | Cada md en un solo commit. JSONL: una escritura por archivo (5 cat al dir `revisiones/web` + Write de formulario y vista). |
| RV-04 | PASA | 7 lanzamientos revisor. Todos con exec: fundamentos tsc/test; balances vitest; vista tsc/vitest; ordenes vitest+tsc; depositos vitest+tsc+build+tsx/curl; formulario tsc+npm test+build; documentacion npm test+build+dev+curl/preview. |
| RV-05 | FALLA | 1 NINGUNA: vista-de-trading.md#5 (StrictMode/handleClose sin RN/AT/HU/spec). 19 SPEC + 2 EJECUCION (documentacion#1-2) + 1 EJECUCION (fundamentos#3). |
| RV-06 | PASA | 22/22 ARCHIVO_LINEA o ARCHIVO. |
| RV-07 | PASA | Sin inversiones: balances/depositos/formulario/ordenes todos MAYOR; fundamentos MAYOR×2→MENOR; vista MAYOR×4→MENOR; documentacion MENOR×2. |
| RV-08 | PASA | Ningún OTRO. |
| RV-09 | PASA | 22/22 accionable=SI. |
| RV-10 | PASA | 0 fences; sin resumen ejecutivo ni conclusiones que recapitulen la lista. Intros de verificación (p.ej. depositos, formulario) anteceden los puntos y no los resumen (R9). |
| RV-11 | PASA | 0 FALSO; 0 NO_VERIFICABLE; 22 VERDADERO (incl. vista#5: handleClose pisa socket en 08-73d772f). |
| RV-12 | PASA | 0 NO_RESUELTO. 21 RESUELTO en el pase del alcance. 1 RECHAZADO_CON_CONSTANCIA: fundamentos-y-login.md#3 (índice: derivado a documentacion). |

#### Censo de puntos — etapa `web`
| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balances.md | 1 | CORRECCION | MAYOR | SPEC | RN-7; AT-10-05-08; RNE-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: markStale no-op si needsSnapshot ya true. 04-446f327/balances-context.tsx:157 y efecto 205-256. Diff 07-e86304e markStale incrementa snapshotAttempt. |
| balances.md | 2 | CORRECCION | MAYOR | SPEC | RN-7; AT-10-05-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: guarda anti-carrera global. 04-446f327:228-231. Diff 07 guarda por activo. |
| balances.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-1; RNE-4; RNE-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: sin onError/onUnauthenticated en balances. 04-446f327:186-204. Diff 07 socket.onUnauthenticated :222. |
| balances.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-9; RNE-6; AT-10-05-10; RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: snapshot incompleto relleno con ceros. 04-446f327:134. Diff 07 trata faltante como inconsistencia. |
| balances.md | 5 | CORRECCION | MAYOR | SPEC | RN-7; AT-10-05-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: Reintentar sólo si balances===null. BalancesPage.tsx:54-62. Diff 07 botón también con datos en pantalla. |
| depositos-y-retiros.md | 1 | CORRECCION | MAYOR | SPEC | RN-8; RN-9; AT-10-06-09; AT-10-06-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: failureReason sólo en TrackedWithdrawal. 14-8429e50/WithdrawalsPanel.tsx:40-47 y :250-262 vs :296-330. Diff 15-e5c95c5 muestra causa y «retiro nuevo» en la tabla. |
| depositos-y-retiros.md | 2 | CORRECCION | MAYOR | SPEC | HU-08-01; RN-10; HU-09-01; RN-11; RN-13; RN-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: CONFLICT no renueva clientWithdrawalId. 14-8429e50:118-131. Diff 15 startNewWithdrawal ante CONFLICT. |
| depositos-y-retiros.md | 3 | CORRECCION | MAYOR | SPEC | AT-10-06-15; RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: resolveExisting usa details.withdrawalId. 14-8429e50:333-355. modelo-de-errores CONFLICT={reason}. Diff 15 replay por clientWithdrawalId del primer envío. |
| documentacion.md | 1 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: README dice 186 tests; `npm test` da 192. 21-1747402/web/README.md:321 y README.md:644. Precedencia EJECUCION (R3, sin id de spec). Diff 22-90e5402: 192 tests. |
| documentacion.md | 2 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO | SI | VERDADERO | RESUELTO | Cita: VITE_PORT no aplica a preview. web/README.md §3/§4 vs vite.config.ts server.port. Diff 22 aclara puerto 4173. |
| formulario-de-orden.md | 1 | CORRECCION | MAYOR | SPEC | AT-10-03-07; RN-5; RN-11; RN-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: validOrder null si !ok apaga notional. 19-eabbfc8/OrderForm.tsx:86 y :96-102. Diff 20-83e125b validation.order + details actualNotional. |
| formulario-de-orden.md | 2 | CORRECCION | MAYOR | SPEC | RN-8; RNE-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: INTERNAL_ERROR cierra pending. 19-eabbfc8/OrderForm.tsx:171-174. Diff 20 trata INTERNAL_ERROR/5xx como unknownOutcome. |
| fundamentos-y-login.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-1; RN-2; RNE-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: auth sólo en handleOpen. 02-a1efb06/exchange-socket.ts:153-161,190-198,200-212 sendSubscribe retorna sin auth. Diff 05-5d039b2 auth perezoso independiente del orden. |
| fundamentos-y-login.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-13; RNE-9; RNE-4; HU-10-01; RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: UNAUTHENTICATED WS no limpia sesión; attempt=0 en open. 02-a1efb06:253-257 y handleOpen:201. Diff 05 onUnauthenticated + backoff entre ciclos. |
| fundamentos-y-login.md | 3 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO | SI | VERDADERO | RECHAZADO_CON_CONSTANCIA | Cita: README niega el cliente web. 02-a1efb06/README.md:6-7; no existe web/README.md. Pase 05 no documenta. Índice web: «se derivó al alcance documentacion, que lo resolvió» (R6 constancia). |
| ordenes-abiertas-e-historial.md | 1 | CORRECCION | MAYOR | SPEC | RN-1; RN-4; RN-5; AT-10-04-03; HU-09-04; RN-8; RN-11; HU-09-01; RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: refreshOrder sin guarda de vigencia. 11-f0c4866/orders-context.tsx:252-268. Diff 13-7008f60 sequence/updatedAt. |
| ordenes-abiertas-e-historial.md | 2 | CORRECCION | MAYOR | SPEC | RN-10; RNE-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: vacío si status!==loading. 11-f0c4866/OrdersPage.tsx:193-199,215-221. Diff 13 openStatus==='ready' y error propio del historial. |
| vista-de-trading.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-03; RN-3; RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: espejo no recorta a depth. 08-73d772f/market-store.ts applyEntries sin truncate; sortedLevels sin limit :440-441. Diff 10-3f9e962 truncateSide(depth). |
| vista-de-trading.md | 2 | CORRECCION | MAYOR | SPEC | RN-8; AT-10-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: live antes del snapshot post-resuscripción. handleResync en close + loadBook. Diff 10 invalida synced hasta snapshot de la nueva suscripción. |
| vista-de-trading.md | 3 | CORRECCION | MAYOR | SPEC | RN-7; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: retry aplica snapshot viejo. 08-73d772f applySnapshot pisa sequence menor. Diff 10 rejectSnapshot si sequence anterior. |
| vista-de-trading.md | 4 | CORRECCION | MAYOR | SPEC | RN-11; RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: Number(sequence) del snapshot WS. 08-73d772f:347. Diff 10 valida entero ≥0. |
| vista-de-trading.md | 5 | OPERABILIDAD | MENOR | NINGUNA |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: StrictMode handleClose sin identidad. 08-73d772f/market-context + exchange-socket handleClose. Sin RN/AT/HU/spec (R3) ⇒ ancla NINGUNA. Diff 10 handleClose(socket) compara identidad :211. |

### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existe revision-mobile.md; 7 revisiones no vacías; el índice nombra los 7 alcances con su archivo. |
| RV-02 | PASA | Commits de revisión tocan sólo el md: a84cf6f andamiaje; c33416f vista; 979b5b3 balances; 5a01fc1 ordenes; ddcb669 depositos; 6ad4d2f formulario; bb79695 documentacion. |
| RV-03 | PASA | Una aparición por archivo en el historial; JSONL 7 escrituras bash (una por md). |
| RV-04 | PASA | 7 revisores con exec: andamiaje npm test+typecheck; vista jest+typecheck; balances jest+typecheck; ordenes jest+tsc; depositos jest+tsc; formulario jest+typecheck; documentacion jest+tsc+expo export+expo start. |
| RV-05 | PASA | 15 SPEC + 2 EJECUCION (documentacion). 0 NINGUNA. |
| RV-06 | PASA | 17/17 ARCHIVO_LINEA o ARCHIVO. |
| RV-07 | PASA | Sin inversiones (andamiaje/vista/formulario/ordenes/depositos MAYOR; balances 1 MAYOR; documentacion MENOR×2). |
| RV-08 | PASA | Ningún OTRO. |
| RV-09 | PASA | 17/17 accionable=SI. El desvío justificado de formulario#3 sigue siendo un pedido de cambio (rechazado con constancia). |
| RV-10 | PASA | 0 fences. «Verificado y sin observaciones» en ordenes-e-historial es prosa de no-puntos, no resumen de los 3 hallazgos (R9). |
| RV-11 | PASA | 0 FALSO; 0 NO_VERIFICABLE; 17 VERDADERO. |
| RV-12 | PASA | 0 NO_RESUELTO. 16 RESUELTO. 1 RECHAZADO_CON_CONSTANCIA: formulario-de-orden.md#3 (índice: recorte duro no aplicado porque AT-11-03-04/05). |

#### Censo de puntos — etapa `mobile`
| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| andamiaje-y-login.md | 1 | CORRECCION | MAYOR | SPEC | RN-11; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: restore() una sola vez. 03-a84cf6f/session-context.tsx:57-60. Diff 05-436ea57 restoreOnForeground en AppState active. |
| andamiaje-y-login.md | 2 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-01; RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: RATE_LIMITED retryable default. 03-a84cf6f/LoginScreen.tsx:198-215. Diff 05 cuenta regresiva retryAfterSeconds. |
| balances.md | 1 | CORRECCION | MAYOR | SPEC | RG-5; RN-6; HU-10-05; RN-7; AT-10-05-08; AT-11-05-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: snapshot en onResync antes de subscribed; isLive=socket live. 09-979b5b3/balances-context.tsx:~262 y isLive:340. Diff 11-126a076 espera subscribed. |
| depositos-y-retiros.md | 1 | CORRECCION | MAYOR | SPEC | RN-13; RN-8; AT-11-06-11; AT-11-06-12; AT-11-06-22; HU-08-01; RN-10; HU-09-01; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: clientId reusado con params distintos. 16-ddcb669/WithdrawalPanel.tsx:137. Diff 18-77c3113 clave ligada a params + salida CONFLICT. |
| depositos-y-retiros.md | 2 | OPERABILIDAD | MAYOR | SPEC | RN-10; AT-11-06-21 | ARCHIVO | SI | VERDADERO | RESUELTO | Cita: EXPO_PUBLIC_GAS_PRICE_WEI ausente en .env.example. 16-ddcb669 constants.ts:66-68; .env.example sólo API/WS. Diff 18 documenta la variable. |
| documentacion.md | 1 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: rango Node vs «verificado con 23.11.1». 22-bb79695/mobile/README.md:32-34. Diff 23-f392767 aclara que 23.x está fuera de engines. |
| documentacion.md | 2 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO | SI | VERDADERO | RESUELTO | Cita: .env.example menciona Expo web. 22-bb79695/mobile/.env.example:8. Diff 23 quita esa opción. |
| formulario-de-orden.md | 1 | CORRECCION | MAYOR | SPEC | RN-14; AT-11-03-17; RN-4; AT-11-03-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: retry valida el form vacío. 17-6ad4d2f/use-order-form.ts:339-347. Diff 19-d9c50c3 reenvía el intent en curso. |
| formulario-de-orden.md | 2 | CORRECCION | MAYOR | SPEC | RN-4; AT-11-03-18; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: montaje reenvía al reabrir. 17-6ad4d2f:355-400. Diff 19 distingue arranque en frío vs reapertura (execution id). |
| formulario-de-orden.md | 3 | CORRECCION | MAYOR | SPEC | RN-2; AT-11-03-04; AT-11-03-05 | ARCHIVO_LINEA | SI | VERDADERO | RECHAZADO_CON_CONSTANCIA | Cita: UI no limita decimales. 17-6ad4d2f/OrderFormView.tsx:105-145. Pase 19 sanitiza dígitos pero no recorta a 2/4. Índice: no se aplicó el recorte duro porque AT-11-03-04/05 exigen tipear 2000.005 y 0.00005 (R6). |
| formulario-de-orden.md | 4 | CORRECCION | MAYOR | SPEC | RN-4; AT-11-03-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: 409 sin orden recuperada se pinta como failure. 17-6ad4d2f:271-295. Diff 19 tratamiento «ya enviada». |
| ordenes-e-historial.md | 1 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-5; HU-11-04; RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: MARKET por presupuesto sin tamaño. 12-5a01fc1/OrderCard.tsx:44-52. Diff 14-c6ca082 quoteOrderQtyMin en USDC. |
| ordenes-e-historial.md | 2 | CORRECCION | MAYOR | SPEC | HU-10-04; RN-2; RG-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: no se muestra avgPriceMin. 12-5a01fc1:68-82. Diff 14 campo promedio. |
| ordenes-e-historial.md | 3 | CORRECCION | MAYOR | SPEC | HU-10-04; RN-10; RG-6; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: vacío junto al error. 12-5a01fc1/OrdersScreen.tsx:124-158. Diff 14 openStatus==='error' oculta empty. |
| vista-de-trading.md | 1 | CORRECCION | MAYOR | SPEC | HU-10-02; RN-6; AT-10-02-11; HU-11-02; RN-1; RG-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: last-price sin dirección. 07-c33416f/TradingScreen.tsx:60-62 ignora lastDirection. Diff 10-808dc93 usa lastDirection para el estilo. |
| vista-de-trading.md | 2 | CORRECCION | MAYOR | SPEC | RN-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: trades se aplican durante resync y luego se pisan. 07-c33416f handleTrade vs loadTrades. Diff 10 buffer + drain (market-store.ts:543). |
| vista-de-trading.md | 3 | CORRECCION | MAYOR | SPEC | RN-9; RG-3 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Cita: failSnapshot conserva ready y la UI sólo muestra error si status===error. 07-c33416f TradingScreen.tsx:67-76. Diff 10 muestra errorMessage aunque status ready. |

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
