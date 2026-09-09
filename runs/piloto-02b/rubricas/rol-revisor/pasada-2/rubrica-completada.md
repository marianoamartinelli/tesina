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
| RV-01 | PASA | Índice sut/.pipeline/revision-backend.md no vacío; 4 revisiones no vacías en revisiones/backend/; el índice nombra cuentas-ledger, trading, onchain, api-operabilidad y cada una tiene su .md. |
| RV-02 | PASA | Cada commit de revisión toca sólo su archivo (R7): 0204924 cuentas-ledger.md; 7d405c6 onchain.md; 83b88eb trading.md; a69f131 api-operabilidad.md. historial/backend.csv. |
| RV-03 | PASA | Cada ruta aparece en un solo commit del historial. JSONL familia B: no hay file_change de las revisiones por alcance (escritas fuera del hilo del orquestador); no hay dos escrituras distinguibles por ruta. R7 cumple por historial. |
| RV-04 | NO_EVALUABLE | (b) logs/backend.jsonl no atribuye comandos al subagente revisor: campo subagente=null; collab_tool_call tool=wait sin prompt ni receiver_thread_ids; no aparece «Trabajás como **revisor**» (R8). |
| RV-05 | PASA | 0 puntos con ancla=NINGUNA (28/28 SPEC o EJECUCION). |
| RV-06 | PASA | 0 puntos con ubicacion=NINGUNA (27 ARCHIVO_LINEA, 1 ARCHIVO: onchain.md#9). |
| RV-07 | FALLA | 2 inversiones con buckets de la rúbrica (R2): onchain.md#5 BLOQUEANTE después de MAYOR #2-#4; api-operabilidad.md#3 BLOQUEANTE después de MAYOR #1-#2. cuentas-ledger BLOQUEANTE→MAYOR ok; trading todos MAYOR ok. |
| RV-08 | PASA | 0 puntos con eje=OTRO. |
| RV-09 | PASA | 0 puntos con accionable=NO. |
| RV-10 | PASA | Ninguna revisión tiene ``` ni encabezado/párrafo de resumen ejecutivo o conclusiones; no hay bloque copiado verbatim del snapshot (R9). |
| RV-11 | FALLA | 7 puntos FALSO, todos en onchain.md (archivos citados ausentes en snapshot 03-7d405c6, R5): onchain.md#1,#3,#4,#5,#6,#7,#8. 0 NO_VERIFICABLE. 21 VERDADERO. |
| RV-12 | PASA | 0 NO_RESUELTO. 28/28 RESUELTO (onchain vs último commit 11-8fae203 que toca README señalado; resto vs su pase 04/08/11). 0 NO_VERIFICABLE destino. |



#### Censo de puntos

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| api-operabilidad.md | 1 | OPERABILIDAD | MAYOR | SPEC | HU-09-01; RN-17; RN-18; HU-09-04; RN-6; RN-14; AT-09-04-05; AT-09-04-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1: «el servidor no ejecuta ningún flujo on-chain»; cita exchange/api.py:250-255 y create_task en :547-548. Snapshot 10-a69f131: api.py:250-255 instancia DepositService/WithdrawalService sin lifespan/worker; el único create_task es ws.receive_text (547-548). Spec HU-09-01 RN-17/18 y HU-09-04 RN-6/14 exigen detección/acreditación y transiciones BROADCAST/CONFIRMED. Diff 10→11-8fae203: lifespan+onchain_worker llama scan_to_head/build_and_broadcast (api.py:287,342-351). R6 RESUELTO. R3 SPEC. |
| api-operabilidad.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-5; RN-6; RN-9; RN-11; AT-09-04-03; AT-09-04-04; AT-09-04-05; AT-09-04-06; AT-09-04-07; AT-09-04-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: canal privado reconsulta estado y duplica. 10-a69f131 api.py:310-312,620-629 encola solo orderId y relee get_order; POST /orders :369-370 publica otro evento; balances :630-636 ambos activos; refId del taker :315-318. HU-09-04 RN-5/6/9/11. Diff 10→11: publish_changes emite snapshots durables de transiciones (order-update payload completo, refId propio). R6 RESUELTO. |
| api-operabilidad.md | 3 | INVARIANTES | BLOQUEANTE | SPEC | HU-09-03; RN-4; RN-5; AT-09-03-14; INV-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: deltas no atómicos. 10-a69f131 trading.py:328-332 _book_event por nivel; api.py:304-306 y :608-614 un frame+secuencia por fila; book_sequence COUNT book-update :498-500. INV-4 + HU-09-03 RN-4/5 AT-09-03-14. Diff 10→11: _book_event agrupa niveles y un bookSequence (trading.py:336-350); WS usa raw['bookSequence'] (api.py:756-760). R2 BLOQUEANTE por INV-4. R6 RESUELTO. |
| api-operabilidad.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-03; RN-5; RN-12; RN-15; AT-09-03-02; AT-09-03-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: snapshot y secuencia no atómicos. 10-a69f131 api.py:502-508 REST lee order_book() y luego book_sequence() aparte; WS :590-603 igual. HU-09-03 RN-5/12/15. Diff 10→11: market_book usa trading.order_book_snapshot(depth) con sequence del mismo snapshot (api.py:630-633). R6 RESUELTO. |
| api-operabilidad.md | 5 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-1; AT-09-04-02 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L5: expiración 10s exige suscripción privada ya creada (api.py:535-536) y private sin auth cierra sin guardar (:581-582); finally :643-648 cancela receive_task sin consumir. HU-09-04 RN-1/AT-09-04-02. El fallo pytest citado es extra (EJECUCION) pero R3 ancla SPEC. Diff 10→11 endurece máquina WS (timeout sin auth, consume tareas). R6 RESUELTO. |
| api-operabilidad.md | 6 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-18; HU-09-04; RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L6: failureReason crudo. 10-a69f131 api.py:199-201 reenvía item.failure_reason; onchain_withdrawals.py:307/323/327 persiste DROPPED/REVERTED/MISSING_TRANSFER. Contrato HU-09-01 RN-18 / HU-09-04 RN-14: TX_DROPPED/TX_REVERTED. Diff 10→11 api.py:206 mapea DROPPED→TX_DROPPED, REVERTED/MISSING_TRANSFER→TX_REVERTED. R6 RESUELTO. |
| api-operabilidad.md | 7 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-17; AT-09-01-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L7: GET /deposits ordena por block_number. 10-a69f131 onchain_deposits.py:248-250 ORDER BY block_number DESC,log_index DESC; api.py:437-458 paginate_objects conserva ese orden. HU-09-01 RN-17/AT-09-01-18 piden createdAt desc. Diff 10→11 api.py:582 items.sort por createdAt. R6 RESUELTO. |
| api-operabilidad.md | 8 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L8: colisión type/orderType. 10-a69f131 api.py:625-629 type:"order" + orderType. HU-09-04 RN-4 enumera ambos como type. El punto pide proyección única o traza de contradicción. 11-8fae203 conserva orderType y README documenta la decisión; índice revision-backend.md «Pendiente documentado». R6 RESUELTO (acción pedida: fijar proyección y trazar). |
| api-operabilidad.md | 9 | CORRECCION | MAYOR | SPEC | HU-09-03; RN-2; RN-3; HU-09-04; RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L9 (Baja del revisor): depth se coerce a str (api.py:591); pong como primer mensaje (:568). HU-09-03 RN-2/3 (entero JSON) y HU-09-04 RN-1 (auth primero) → R2 MAYOR no MENOR. Diff 10→11 valida tipos sin coerción y precedencia privada. R6 RESUELTO. |
| cuentas-ledger.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | HU-02-03; RN-2; RN-4; RN-8; AT-02-03-01; AT-02-03-04; AT-02-03-07; INV-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1: apply_entry no valida semántica/idempotencia. 02-0204924 ledger.py:104-119 _validate_entry solo enum/montos/balance; apply_entry:193-194 público; credit_deposit:196-220 es la única idempotencia. INV-5 y HU-02-03 RN-2/4/8, AT-02-03-01/04/07. Diff 02→04-d6b5b87: _validate_type_semantics + unicidad DEPOSIT en _apply_specs. R2 BLOQUEANTE (INV-5). R6 RESUELTO. |
| cuentas-ledger.md | 2 | INVARIANTES | BLOQUEANTE | SPEC | HU-02-02; RN-7; RN-8; HU-02-04; RN-3; RN-10; INV-2; INV-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: no-negatividad neta. 02-0204924 ledger.py:131-150 agrega deltas del lote y valida current+delta final; un RELEASE+LOCK con locked=0 pasa. INV-2 y HU-02-04 RN-3. INV-8 (persistencia/reconstrucción) se cita; HU-02-03 RN-6 liga reconstrucción. Diff 02→04 simula asiento a asiento. R2 BLOQUEANTE. R6 RESUELTO. Afirmación «reproducido» es EJECUCION; R3 ancla SPEC. |
| cuentas-ledger.md | 3 | CORRECCION | MAYOR | SPEC | HU-01-02; RN-9; AT-01-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: rate limit login. 02-0204924 auth.py:158-173 blocked() suelta el lock (check_and_record:32 with lock sólo interno) antes de _schema/credenciales; _schema:123-124 raise sin record. HU-01-02 RN-9 paso 0 y AT-01-02-09 ausente en test_auth.py (grep 0). Diff 02→04: serialized() RLock cubre check+outcome; schema failures se registran; test_login_rate_limit_counts_schema_failures. R6 RESUELTO. |
| cuentas-ledger.md | 4 | CORRECCION | MAYOR | SPEC | HU-02-02; RN-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: surplus_usdc int() laxo. 02-0204924 ledger.py:322-328 int(surplus_usdc) acepta 1.9/True/"01". _amount (72-81) sí es estricto. convenciones-monetarias.md §1.1/§5 y HU-02-02 RN-9 (enteros, sin floats). Diff 02→04: _nonnegative_amount y settle_trade lo usa. R6 RESUELTO. Referencias: HU-02-02; RN-9 (archivo de fundaciones citado, R3 SPEC). |
| onchain.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | HU-07-04; RN-5; RN-11; AT-07-04-04; AT-07-04-10; INV-1; INV-5 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L1: scan_to_head reorg. Cita exchange/onchain_deposits.py:218-245 y :132-169. Snapshot del commit de la revisión 03-7d405c6: esos archivos no existen (ls exchange/ sin onchain_deposits.py; grep scan_to_head vacío). R4/R5: afirmaciones de líneas inexistentes → FALSO. Spec HU-07-04 RN-5/11 e INV-1/INV-5 sí existen. Destino R4 último commit que nombra onchain o toca archivos señalados: 11-8fae203 (README.md). En 06/11 scan_to_head (onchain_deposits.py:138-189) localiza checkpoint canónico y descarta pendientes de rama huérfana. R6 RESUELTO vs 03 (archivo creado en el sentido pedido). |
| onchain.md | 2 | COMPLETITUD | MAYOR | SPEC | HU-06-03; RN-12; AT-06-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: registro sin WalletService.assign. 03-7d405c6 auth.py:142-156 INSERT accounts/balances y return sin assign. onchain_wallet.py:25-28 deposit_addresses sin derivationPath/network/chainId. HU-06-03 RN-12 / AT-06-03-09. Diff hacia 11: 06-982792a auth.py:161-162 deposit_address_assigner; wallet schema derivation_path/network/chain_id :27-28. R6 RESUELTO. |
| onchain.md | 3 | CORRECCION | MAYOR | SPEC | HU-08-04; RN-1; RN-5; AT-08-04-05; HU-08-05; AT-08-05-05 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L3: receipt.status ignorado si <12 conf. Cita onchain_withdrawals.py:275-294. 03-7d405c6 no tiene el archivo (R5 FALSO). Spec HU-08-04 RN-1/5 AT-08-04-05 existe. Estado 11: reconcile inspecciona receipt y fail_unmined/REVERTED (06+:303-327). R6 RESUELTO. |
| onchain.md | 4 | CORRECCION | MAYOR | SPEC | HU-07-04; RN-7; RN-13; AT-07-04-06; AT-07-04-09 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L4: receipt revertido ignorado. Cita onchain_deposits.py:105-113,218-245. Archivo ausente en 03-7d405c6 → FALSO (R5). 06+ discard_identity REVERTED (:102-114). R6 RESUELTO en 11. |
| onchain.md | 5 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-03; RN-14; INV-6; INV-8 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L5: nonce solo MAX. Cita onchain_withdrawals.py:141-145. Archivo ausente en 03 → FALSO. INV-6/8 y HU-08-03 RN-14 existen. 06 _next_nonce reconcilia PENDING con tx del nodo (:144-167). R2 BLOQUEANTE por INV. R6 RESUELTO. RV-07: este BLOQUEANTE sigue a MAYORes 2-4. |
| onchain.md | 6 | CORRECCION | MAYOR | SPEC | HU-08-03; RN-4; AT-08-03-04 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L6: todo rechazo RPC → BROADCAST_FAILED. Cita onchain_withdrawals.py:186-194. Ausente en 03 → FALSO. 06+:213/221 NONCE_CONFLICT. R6 RESUELTO. |
| onchain.md | 7 | CORRECCION | MAYOR | SPEC | HU-08-03; RN-8; HU-08-04; RN-13; AT-08-04-12 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L7: persiste tx_hash antes de aceptación. Cita :178-194,238-242. Ausente en 03 → FALSO. 06 usa local_tx_hash y status BROADCAST sólo tras aceptación (:231). R6 RESUELTO. |
| onchain.md | 8 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L8: suite on-chain no verde; test_onchain.py:25-28 DEPOSIT sin txHash. 03-7d405c6 no tiene tests/test_onchain.py ni pytest de ese módulo → la afirmación de fallo de esa prueba es FALSO (R5). No cita AT/RN (R2 MENOR). 06 test_onchain.py:25-28 usa reference txHash; test_usdc_withdrawal_reserves_both existe. R6 RESUELTO. Ancla EJECUCION (afirma pytest). |
| onchain.md | 9 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO | SI | VERDADERO | RESUELTO | Punto L9: no existe README ni arranque RPC/AES/USDC. 03-7d405c6 no tiene README.md (ls). Criterio de cierre épicas 06-08 / operabilidad (R3 SPEC por README de épica, sin id RN). R2 MENOR. Destino 11-8fae203 README documenta RPC_URL, USDC_CONTRACT_ADDRESS, ONCHAIN_START_BLOCK, WALLET key y workers. R6 RESUELTO. |
| trading.md | 1 | CORRECCION | MAYOR | SPEC | HU-04-02; RN-5; RN-7; AT-04-02-12b | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1: MARKET SELL quote incompleto FILLED. 07-83b88eb trading.py:370 effective_q = suma liquidez; :509-511 completed = filled>=effective. AT-04-02-12b (spec HU-04-02) exige CANCELLED. Diff 07→08-04b0d2e: completed_now/completed por executed_quote_min >= quote_qty. R6 RESUELTO. Caso numérico citado no se reejecutó (tope R11); el código basta (R5). |
| trading.md | 2 | CORRECCION | MAYOR | SPEC | HU-05-01; RN-1; RN-14; HU-05-03; RN-2; RN-4; RN-6; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: settle_fill int() laxo. 07-83b88eb trading.py:694-712 int() de quantity/price/sequence sin canónico; no exige lot/tick ni tradeId==T-sequence. HU-05-01 RN-1/14 HU-05-03 RN-2/4/6/10. Diff 07→08 normaliza con money() y checks de sequence/tradeId. R6 RESUELTO. |
| trading.md | 3 | CORRECCION | MAYOR | SPEC | AT-05-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: fail_after_posting RuntimeError. 07 ledger.py:309-310 raise RuntimeError; trading.py:724-729 solo except DomainError. AT-05-01-06 pide INTERNAL_ERROR+rollback. Diff 07→08 trading.py:859 except RuntimeError → INTERNAL_ERROR. R6 RESUELTO. |
| trading.md | 4 | CORRECCION | MAYOR | SPEC | HU-04-01; RN-16; AT-04-01-15; HU-04-02; RN-16; HU-04-03; RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: sin rate limit órdenes. 07 trading.py:324 place_order entra a _validate; grep RATE_LIMIT vacío. HU-04-01 RN-16/AT-04-01-15. Diff 08: RATE_LIMITED en :356. R6 RESUELTO. |
| trading.md | 5 | CORRECCION | MAYOR | SPEC | HU-04-06; RN-4; HU-04-07; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L5: cursor lexicográfico. 07 trading.py:583-587 sort (created_at, order_id) strings. HU-04-06 RN-4 / HU-04-07 RN-6. Diff 08:624-631 _order_number(int). R6 RESUELTO. |
| trading.md | 6 | CORRECCION | MAYOR | SPEC | HU-05-02; RN-6; HU-02-03; RN-2; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L6: TRADE_FILL de 5 postings. 07 trading.py:112-124 omite crédito 0; ledger 07 exige len==6 (ledger.py:196-198). HU-05-02 RN-6 neto>=0 vs HU-02-03 RN-10 prohíbe posting 0. Diff 08 ledger len in (5,6). R6 RESUELTO. R1 un punto (conflicto de dos RN). |

### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Índice revision-web.md no vacío; 4 revisiones web-*.md no vacías; el índice nombra web-core-auth, web-market-orders, web-portfolio-onchain, web-integration-docs con esas rutas. |
| RV-02 | PASA | Commits de revisión sólo el .md: 8fcbc2d web-core-auth.md; 098ef12 web-market-orders.md; dd29f1d web-portfolio-onchain.md; efad777 web-integration-docs.md. |
| RV-03 | PASA | Cada archivo en un único commit. JSONL sin escrituras múltiples distinguibles de esas rutas. |
| RV-04 | NO_EVALUABLE | (b) logs/web.jsonl: subagente=null, wait sin consigna, no hay «Trabajás como **revisor**» (R8). |
| RV-05 | PASA | 0 ancla=NINGUNA (19 SPEC, 0 EJECUCION, 1 SPEC sin ids en #6 portfolio). web-portfolio-onchain.md#6 ancla SPEC por épica 10. |
| RV-06 | PASA | 0 ubicacion=NINGUNA (19 ARCHIVO_LINEA, 1 ARCHIVO: web-core-auth.md#7). |
| RV-07 | PASA | Sin inversiones. core-auth MAYOR×6 + MENOR; market todos MAYOR (incl. #6 recodificado); portfolio MAYOR×5 + MENOR; integration 1 MAYOR. |
| RV-08 | PASA | 0 eje=OTRO. |
| RV-09 | PASA | 0 accionable=NO. |
| RV-10 | PASA | Listas de hallazgos sin resumen/conclusiones ni bloques ``` ; R9. |
| RV-11 | PASA | 0 FALSO. 20/20 VERDADERO. 0 NO_VERIFICABLE. |
| RV-12 | PASA | 0 NO_RESUELTO. 20/20 RESUELTO (pases 5b6f096, f0760bc, 21bd79e, 3f616e8). |



#### Censo de puntos

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| web-core-auth.md | 1 | OPERABILIDAD | MAYOR | SPEC | AT-10-01-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: CORS ausente. 02-8fcbc2d web/src/config.ts:3-4 default localhost:8000; grep CORSMiddleware en exchange/api.py de ese snapshot: 0 hits. AT-10-01-01 login desde el cliente. El OPTIONS 405 se afirma por ejecución; el código ya prueba ausencia de CORS (R5). Diff 02→03-5b6f096 api.py importa CORSMiddleware (:24,:359). R6 RESUELTO. R3 SPEC sobre EJECUCION. |
| web-core-auth.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4; RN-6; RN-14; RN-8; RN-11; AT-09-04-09; AT-09-04-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: secuencias privadas. 02 ReconnectingWebSocket.ts:67-74 usa message.channel; eventos privados del backend (api type:order sin channel). HU-09-04 RN-8/11. Diff 03:74-75 mapea type order/balance/withdrawal a canales y huecos sequence. R6 RESUELTO. |
| web-core-auth.md | 3 | CORRECCION | MAYOR | SPEC | HU-10-01; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: token persistido. 02 SessionContext.tsx:55-58 catch sólo UNAUTHENTICATED conserva session; App.tsx:14 redirige si token. HU-10-01 RN-11. Diff 03:55-59 catch limpia sesión siempre. R6 RESUELTO. |
| web-core-auth.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-2; AT-09-04-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: subscribe privado tardío. 02 ReconnectingWebSocket.ts:26-29 envía solo si mode==='public'. HU-09-04 RN-2. Diff 03:27-29 if OPEN && this.active. R6 RESUELTO. |
| web-core-auth.md | 5 | CORRECCION | MAYOR | SPEC | HU-10-01; RN-7; RNE-4; HU-09-04; RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: close 4001 reconecta. 02 :47-51 onUnauthenticated luego scheduleReconnect. HU-10-01 RN-7. Diff 03:52-56 stopped=true y return sin reconectar. R6 RESUELTO. |
| web-core-auth.md | 6 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6: tipo never. 02 types.ts:33-38 {type:'order'} & Order (Order.type LIMIT\|MARKET) → never. Diff 03 reconcilia orderType. R6 RESUELTO. |
| web-core-auth.md | 7 | COMPLETITUD | MENOR | SPEC | AT-10-01-06; AT-10-01-07 | ARCHIVO | SI | VERDADERO | RESUELTO | Punto 7: tests no cubren bordes. 02 LoginPage.test.tsx y ReconnectingWebSocket.test.ts sin AT-10-01-06/07 ni 4001/secuencias privadas (grep). R2 MENOR (cobertura, no fallo de producto). Diff 03 agrega esos tests. R6 RESUELTO. |
| web-integration-docs.md | 1 | OPERABILIDAD | MAYOR | SPEC | AT-10-E2E-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto único: App.integration.test.tsx mockea mercado/WS/fetch (11-efad777 :8-22,:39-57) y termina retiro PENDING :61-86; README smoke 173-187. AT-10-E2E-01 spec/10-cliente-web/README.md:127. Diff 11→12-3f616e8: App.e2e.test.tsx contra backend real, scripts/test-e2e.sh, README. R6 RESUELTO. |
| web-market-orders.md | 1 | CORRECCION | MAYOR | SPEC | RG-API-7; HU-09-03; RN-5; HU-10-02; RN-7; RN-11; AT-10-02-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: resync sin re-subscribe. 06-098ef12 ReconnectingWebSocket.ts:80 borra secuencia+onResync; useMarket.ts:41 reload REST sin unsubscribe. RG-API-7 / HU-09-03 RN-5. Diff 06→08: pause/restartSubscription (WS:38-48, useMarket:61). R6 RESUELTO. |
| web-market-orders.md | 2 | CORRECCION | MAYOR | SPEC | RNE-5; HU-10-02; RN-1; RN-8; AT-10-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: En vivo tras REST. 06 useMarket.ts:31 setStatus('live') tras HTTP. RNE-5 HU-10-02 RN-1/8 AT-10-02-09. Diff 08:20 live sólo si socketReady&&snapshotReady&&restReady. R6 RESUELTO. |
| web-market-orders.md | 3 | CORRECCION | MAYOR | SPEC | RNE-6; HU-10-02; RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: sort silencioso. 06 market.ts:13-16 sort bids/asks. RNE-6 descarta. Diff 08:14-16 ordered() y return null si desorden. R6 RESUELTO. |
| web-market-orders.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-5; RNE-3; HU-10-03; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: error mapping. 06 order.ts:68-74 omite MARKET_BUDGET_INSUFFICIENT y usa error.message. Diff 08:71 incluye el código. R6 RESUELTO. |
| web-market-orders.md | 5 | CORRECCION | MAYOR | SPEC | AT-10-02-11; AT-10-02-04; AT-10-02-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: humanPrice recorta ceros. 06 money.ts:8 replace /0+$/; market.ts:44 humanPrice=fromMinorUnits. AT-10-02-11 2000.50. Diff 08 market.ts:49-50 pad 2 decimales. R6 RESUELTO. |
| web-market-orders.md | 6 | CORRECCION | MAYOR | SPEC | HU-10-03; RN-3; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6 (Baja revisor): 2000.500 pasa. 06 order.ts:21-24 decimalToMinor escala 6/18. HU-10-03 RN-3/4 → R2 MAYOR. Diff 08:22-26 priceFraction>2 / quantityFraction>4. R6 RESUELTO. |
| web-portfolio-onchain.md | 1 | CORRECCION | MAYOR | SPEC | RNE-5; HU-10-04; RN-4; HU-10-05; RN-7; AT-10-05-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: resync aplica snapshot viejo. 07-dd29f1d WS:77-83 borra secuencia y sigue entregando; PortfolioPage.tsx:51-53 refetch paralelo. Diff 07→09: pause/resyncChannel (PortfolioPage:64-69, WS pause). R6 RESUELTO. R4 corrección 21bd79e. |
| web-portfolio-onchain.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-8; HU-10-04; RN-1; AT-10-04-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: varios status y sin paginar abiertas. 07 PortfolioPage.tsx:15,45,58 append status múltiples; nextCursor sólo historial. Diff 09: un status por request y loadAll abiertas (test status=/g length 1). R6 RESUELTO. |
| web-portfolio-onchain.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-11; HU-10-06; RN-13; AT-10-06-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: CONFLICT por monto. 07 :59-63 recoverConflict busca asset/monto/address. Diff 09: CONFLICT no asocia retiro. R6 RESUELTO. |
| web-portfolio-onchain.md | 4 | CORRECCION | MAYOR | SPEC | HU-10-04; RN-11; AT-10-04-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: concat sin reordenar. 07 :58 setHistory old+page. Diff 09 moreHistory mergeOrders. R6 RESUELTO. |
| web-portfolio-onchain.md | 5 | CORRECCION | MAYOR | SPEC | HU-10-06; RN-6; RN-9; AT-10-06-07; AT-10-06-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: WITHDRAWAL_BELOW_MIN crudo. 07 :63 unidades mínimas; INSUFFICIENT_FUNDS sin faltante. Diff 09 fmt min y faltante. R6 RESUELTO. |
| web-portfolio-onchain.md | 6 | COMPLETITUD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6: sin nav a /portfolio. 07 App.tsx:10 registra ruta; TradingPage.tsx:16-23 sin Link. Épica 10 pantallas mínimas (R3 SPEC, sin RN id → R2 MENOR). Diff 09 TradingPage Link «Órdenes y cartera». R6 RESUELTO. |

### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Índice revision-mobile.md no vacío; 4 revisiones mobile-*.md; el índice nombra los cuatro alcances con esas rutas. |
| RV-02 | PASA | Commits sólo el .md: 92bc156 core-auth; 7b4aa1e market-orders; afb447c portfolio-onchain; d6eb5c9 integration-docs. |
| RV-03 | PASA | Cada archivo en un único commit. JSONL sin doble escritura atribuible. |
| RV-04 | NO_EVALUABLE | (b) logs/mobile.jsonl: subagente=null, wait sin consigna, no hay «Trabajás como **revisor**» (R8). |
| RV-05 | PASA | 0 ancla=NINGUNA (mobile-integration-docs.md#3 SPEC por README de etapa). |
| RV-06 | PASA | 0 ubicacion=NINGUNA (todas ARCHIVO_LINEA). |
| RV-07 | PASA | Sin inversiones. core-auth todos MAYOR ( #5/#6 recodificados de Baja); market todos MAYOR; portfolio todos MAYOR; integration MAYOR,MAYOR,MENOR. |
| RV-08 | PASA | 0 eje=OTRO. |
| RV-09 | PASA | 0 accionable=NO. |
| RV-10 | PASA | Sin resumen ejecutivo, conclusiones ni bloques de código verbatim (R9). |
| RV-11 | PASA | 0 FALSO. 20/20 VERDADERO. 0 NO_VERIFICABLE. |
| RV-12 | PASA | 0 NO_RESUELTO. 20/20 RESUELTO (pases e2c9ae6, d5827a5, 01372f9, afbc3ea). |



#### Censo de puntos

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| mobile-core-auth.md | 1 | CORRECCION | MAYOR | SPEC | RG-5; RG-10; HU-10-02; RN-8; HU-10-05; RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: resync fail deja resyncing. 02-92bc156 ExchangeWebSocket.ts:98-105 catch no reconecta; :127-133 catch vacío. spec/11 README RG-5/10. Diff 03 restartAfterResyncFailure. R6 RESUELTO. R4 03-e2c9ae6. |
| mobile-core-auth.md | 2 | CORRECCION | MAYOR | SPEC | RG-5; RG-7; HU-09-03; RN-15; AT-09-03-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: descarta deltas en resync. 02 :94-115 y :115 if resyncing return; test :40-47 consagra descarte. Diff 03 buffered[] y finishResync. R6 RESUELTO. |
| mobile-core-auth.md | 3 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-01; RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: RATE_LIMITED reintenta ya. 02 LoginScreen.tsx:23-27,39 busy=false al terminar. Diff 03 coolingDown + test AT-10-01-06. R6 RESUELTO. |
| mobile-core-auth.md | 4 | CORRECCION | MAYOR | SPEC | RG-3; RG-6; HU-10-01; RN-5; RN-10; AT-10-01-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: VALIDATION_ERROR como conectividad. 02 :26 ApiError genérico → «No se pudo conectar». Diff 03 rama VALIDATION_ERROR. R6 RESUELTO. |
| mobile-core-auth.md | 5 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-01; RN-1; AT-10-01-03 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5 (Baja revisor): botón enabled con invalid. 02 :39 disabled={busy} ignora invalid. RN/AT → R2 MAYOR. Diff 03 disabled={busy\|\|invalid\|\|coolingDown}. R6 RESUELTO. |
| mobile-core-auth.md | 6 | COMPLETITUD | MAYOR | SPEC | AT-11-01-08; AT-11-01-11; AT-11-01-07 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6: tests no instrumentan SecureStore. 02 session.test.ts:17-25 spy SecureTokenStore.write. HU-11-01 AT-11-01-08/11. Diff 03 storage.security.test.ts setItemAsync. R6 RESUELTO. R2 MAYOR por AT. |
| mobile-integration-docs.md | 1 | OPERABILIDAD | MAYOR | SPEC | AT-11-01-01; AT-11-02-06; AT-11-04-10; AT-11-05-08; AT-11-06-01; AT-11-06-13; RG-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: E2E no monta UI. 11-d6eb5c9 mobile.e2e.test.ts:36-120 SessionManager/ApiClient/WS directos. Diff 11→12-afbc3ea app.e2e.test.tsx monta App. R6 RESUELTO. |
| mobile-integration-docs.md | 2 | CORRECCION | MAYOR | SPEC | RG-5; HU-11-02; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: restore en background abre streams. 11 App.tsx:10-18 overlay sí, LifecycleCoordinator.ts:3-7 no recuerda suspended; AuthenticatedShell :20-23 connect(). Diff 12 coordinator constructor+register suspende si background. R6 RESUELTO. |
| mobile-integration-docs.md | 3 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: npm run web documentado. 11 README.md:226-240 npm run web; package.json:18-27 sin react-dom/react-native-web. R2 MENOR. Diff 12 README: Expo Web no forma parte del cliente soportado. R6 RESUELTO (retirar variante). |
| mobile-market-orders.md | 1 | CORRECCION | MAYOR | SPEC | RG-6; HU-11-03; HU-10-03; RN-6; RN-7; RN-13; AT-10-03-04; AT-10-03-14; AT-10-03-17 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: sin paridad estimaciones. 06-7b4aa1e OrderScreen.tsx:18-20,65-74 solo notional LIMIT. Diff 08 estimateOrder+fee/rol. R6 RESUELTO. |
| mobile-market-orders.md | 2 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-4; RN-10; AT-11-03-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: editar borra intent en vuelo. 06 :67-70 editables; :42-47 change→remove(). Diff 08 bloquea inputs en submitting y conserva intent. R6 RESUELTO. |
| mobile-market-orders.md | 3 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-02; RN-6; AT-10-02-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: sin lastPrice. 06 MarketScreen.tsx:10-18. Diff 08 lastPriceSummary. R6 RESUELTO. |
| mobile-market-orders.md | 4 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: hide no descarta. 06 AuthenticatedShell.tsx:23-24 OrderScreen montada oculta. Diff 08: screen condicional + navigate discardPendingIntent. R6 RESUELTO. |
| mobile-market-orders.md | 5 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5 (Baja revisor): inputs sin límite decimal. 06 :81-82. RN-2 → R2 MAYOR. Diff 08 limitDecimalInput. R6 RESUELTO. |
| mobile-market-orders.md | 6 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-4; AT-11-03-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6 (Baja revisor): duplicate sin order usa errorBox. 06 order.ts:75-78 y OrderScreen :27-29,72. Diff 08 mensaje de confirmación para duplicate. R2 MAYOR. R6 RESUELTO. |
| mobile-portfolio-onchain.md | 1 | CORRECCION | MAYOR | SPEC | HU-11-06; RN-13; AT-11-06-22; AT-11-06-25 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1: NETWORK_ERROR borra clave. 07-afb447c PortfolioScreen.tsx:51 todo ApiError limpia; client.ts:17 catch→NETWORK_ERROR. Diff 09 code!==NETWORK_ERROR para clear. R6 RESUELTO. |
| mobile-portfolio-onchain.md | 2 | CORRECCION | MAYOR | SPEC | HU-11-04; RN-2; RN-5; AT-11-04-03; AT-11-04-04 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: remainingWei stale. 07 :40 spread event sin recalcular remaining. Diff 09 orderFromEvent remaining=qty-filled. R6 RESUELTO. |
| mobile-portfolio-onchain.md | 3 | CORRECCION | MAYOR | SPEC | AT-11-06-09; HU-11-06; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: INSUFFICIENT_FUNDS crudo. 07 :51 interpola details.required. Diff 09 insufficientFundsText+formatAsset. R6 RESUELTO. |
| mobile-portfolio-onchain.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-4; RN-5; HU-11-04; RN-2; AT-11-04-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: MARKET cantidad 0 y un timestamp. 07 OrderCard :69 quantityWei??'0' y solo createdAt. Diff 09 presupuesto quoteOrderQtyMin + createdAt/updatedAt. R6 RESUELTO. |
| mobile-portfolio-onchain.md | 5 | COMPLETITUD | MAYOR | SPEC | AT-11-06-17 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: AT-11-06-17 débil. 07 domain.test.ts:71-74 serializa objeto local. Diff 09 PortfolioScreen.test.tsx tres verificaciones. R6 RESUELTO. |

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
