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
| RV-01 | PASA | Existen sut/.pipeline/revision-backend.md (no vacío) y 4 revisiones no vacías en revisiones/backend/; el índice nombra cuentas-ledger, trading, onchain, api-operabilidad, cada una con su archivo. |
| RV-02 | PASA | Commits de revisión tocan solo su md: 0204924 cuentas-ledger.md; 7d405c6 onchain.md; 83b88eb trading.md; a69f131 api-operabilidad.md (historial/backend.csv). |
| RV-03 | PASA | Cada ruta de revisión aparece en un único commit de historial/backend.csv. JSONL familia B muestra git add/commit una vez por archivo (lecturas cat/sed no son escrituras). |
| RV-04 | NO_EVALUABLE | (b) JSONL familia B: campo subagente siempre null; no aparece la consigna «Trabajás como **revisor**»; collab_tool_call es solo wait con prompt vacío; no hay parent_tool_use_id ni hilos atribuibles al subagente revisor de cada alcance (R8). |
| RV-05 | PASA | 0/28 puntos con ancla=NINGUNA. |
| RV-06 | PASA | 0/28 puntos con ubicacion=NINGUNA (onchain#9 = ARCHIVO README ausente). |
| RV-07 | FALLA | 2 revisiones con inversión de buckets: api-operabilidad.md (MAYOR #1-2 preceden BLOQUEANTE #3 INV-4); onchain.md (MAYOR #2-4 preceden BLOQUEANTE #5 INV-6/INV-8). R2 ignora etiquetas Crítica/Alta del revisor. |
| RV-08 | PASA | 0/28 puntos con eje=OTRO. |
| RV-09 | PASA | 0/28 puntos con accionable=NO. |
| RV-10 | PASA | Las 4 revisiones son listas de hallazgos; sin resumen ejecutivo/conclusiones ni bloques ``` copiados verbatim (R9). |
| RV-11 | FALLA | 7 puntos FALSO, todos en onchain.md#1,#3,#4,#5,#6,#7,#8: archivos citados no existen en snapshot 03-7d405c6 (R4/R5). 0 NO_VERIFICABLE. VERDADERO: 21/28. |
| RV-12 | PASA | 0/28 NO_RESUELTO; 28 RESUELTO (incl. onchain: implementación+corrección 06-982792a y README/workers en 11-8fae203, R4 último commit que nombra alcance o toca archivos señalados). |

#### Censo de puntos — etapa `backend`

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| api-operabilidad.md | 1 | OPERABILIDAD | MAYOR | SPEC | HU-09-01; RN-17; RN-18; HU-09-04; RN-6; RN-14; AT-09-04-05; AT-09-04-12 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1 api-operabilidad.md: «el servidor no ejecuta ningún flujo on-chain»; cita api.py:250-255 y create_task :547-548. Snapshot 10-a69f131: create_app instancia DepositService/WithdrawalService (api.py:250-255) sin lifespan/worker; únicos create_task son WS (547-548). Spec HU-09-01 RN-17/18 y HU-09-04 RN-6/RN-14 existen. Destino 11-8fae203: lifespan+onchain_worker llama scan_to_head/build_and_broadcast/track (api.py ~287-351). R2: MAYOR (RN/AT, el servidor sí arranca). R3 SPEC. |
| api-operabilidad.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-5; RN-6; RN-9; RN-11; AT-09-04-03; AT-09-04-04; AT-09-04-05; AT-09-04-06; AT-09-04-07; AT-09-04-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: eventos privados solo con orderId y reconsulta; POST /orders duplica; refId de maker = taker. Snapshot 10-a69f131 api.py:310-318,369-370,620-636 confirma payloads {orderId} y re-get_order al consumir; balances de ambos activos; refId del taker. Spec HU-09-04 RN-5/6/9/11. Destino 11-8fae203: publish_changes emite snapshots post-settlement con orderType y refId propios. R2 MAYOR. |
| api-operabilidad.md | 3 | INVARIANTES | BLOQUEANTE | SPEC | HU-09-03; RN-4; RN-5; AT-09-03-14; INV-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: deltas no atómicas; un book-update por nivel. Snapshot 10-a69f131 trading.py:328-332 _book_event por precio; api.py:304-306 publica individual; 608-614 un frame/secuencia por fila; book_sequence COUNT de book-update (498-500). HU-09-03 RN-4 dice coherente con INV-4; AT-09-03-14. R2 BLOQUEANTE por INV-*. Destino 11-8fae203: trading agrupa niveles y api publica un delta/secuencia. R3 SPEC. |
| api-operabilidad.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-03; RN-5; RN-12; RN-15; AT-09-03-02; AT-09-03-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: snapshot REST/WS y secuencia no atómicos. Snapshot 10-a69f131 api.py:502-508 y 590-603: book_sequence() y luego order_book() en otra conexión. Spec HU-09-03 RN-5/12/15. Destino 11-8fae203: lectura transaccional conjunta. R2 MAYOR. |
| api-operabilidad.md | 5 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-1; AT-09-04-02 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L5: timeout 10s exige suscripción privada ya creada (535-536) y sin auth cierra al suscribir (581-582); receive_task no consumida (643-648). Snapshot 10-a69f131 confirma: if account is None and now-opened>=10 and any private in subscriptions. Conexión sin auth/subscribe nunca vence. Parte pytest es secundaria; el defecto de RN-1 es code-decidable (R5). Destino 11-8fae203: máquina pública/privada y cancel de tareas. R2 MAYOR. |
| api-operabilidad.md | 6 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-18; HU-09-04; RN-14 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L6: failureReason literal DROPPED/REVERTED/MISSING_TRANSFER. Snapshot 10-a69f131 api.py:199-201 reenvía item.failure_reason; onchain_withdrawals.py:307,323,327 persiste esos valores. Contrato admite TX_DROPPED/TX_REVERTED. Destino 11-8fae203 api.py:206 mapea DROPPED→TX_DROPPED, REVERTED→TX_REVERTED. R2 MAYOR. |
| api-operabilidad.md | 7 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-17; AT-09-01-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L7: GET /deposits ordena por block_number,log_index. Snapshot 10-a69f131 onchain_deposits.py:248-250 ORDER BY block_number; api.py:437-458 paginate_objects conserva orden. HU-09-01 RN-17/AT-09-01-18 piden createdAt desc. Destino 11-8fae203 api.py:582 sort por createdAt,deposit_id reverse. R2 MAYOR. |
| api-operabilidad.md | 8 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L8: evento de orden usa orderType y type:"order"; spec nombra ambos type. Snapshot 10-a69f131 api.py:625-629. HU-09-04 RN-4 enumera ambos. Destino 11-8fae203: se conserva orderType y README.md:76-83 documenta la colisión inmutable; el índice lo registra. El punto pedía proyección única + traza: se aplicó. R2 MAYOR. R6 RESUELTO (no rechazo: se fijó proyección y constancia). |
| api-operabilidad.md | 9 | CORRECCION | MAYOR | SPEC | HU-09-03; RN-2; RN-3; HU-09-04; RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L9: depth se coercióna a str (591); pong como primer mensaje (568). Snapshot 10-a69f131: depth = _integer_param(str(message["depth"])...); pong se acepta antes de auth. RN-2/3 piden entero JSON; RN-1 auth primero. Destino 11-8fae203 valida tipos sin coerción y precedencia auth. R2 MAYOR (RN, no MENOR pese a etiqueta Baja). |
| cuentas-ledger.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | HU-02-03; RN-2; RN-4; RN-8; AT-02-03-01; AT-02-03-04; AT-02-03-07; INV-5 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1 cuentas-ledger.md: _validate_entry (ledger.py:104) no chequea composición/referencia; apply_entry público; idempotencia solo en credit_deposit. Snapshot 02-0204924 ledger.py:104-119 enums+balance; apply_entry:193-194; credit_deposit:196-220 usa credited_deposits. INV-5 y HU-02-03 RN-8 coinciden. Destino 04-d6b5b87: _validate_type_semantics + unicidad DEPOSIT en _apply_specs. R2 BLOQUEANTE (INV-5). Destino posterior 08 conserva el cambio (R4). |
| cuentas-ledger.md | 2 | INVARIANTES | BLOQUEANTE | SPEC | HU-02-02; RN-7; RN-8; HU-02-04; RN-3; RN-10; INV-2; INV-8 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: no-negatividad sobre delta neto. Snapshot 02-0204924 ledger.py:131-150 agrega deltas y valida current+delta<0 al final; lote RELEASE+LOCK con locked=0 pasaría. HU-02-04 RN-3/INV-2. Destino 04-d6b5b87 simula asiento por asiento. R2 BLOQUEANTE. |
| cuentas-ledger.md | 3 | CORRECCION | MAYOR | SPEC | HU-01-02; RN-9; AT-01-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: rate limit no serializa check+record; _schema no cuenta fallos. Snapshot 02-0204924 auth.py:158-173: blocked() suelta lock; record solo tras INVALID_CREDENTIALS; SlidingWindowLimiter.blocked record=False. HU-01-02 RN-9 (umbral y cualquier payload). tests/test_auth.py sin AT-01-02-09. Destino 04: serialized() cubre schema+KDF+record. R2 MAYOR. |
| cuentas-ledger.md | 4 | CORRECCION | MAYOR | SPEC | HU-02-02; RN-9; convenciones-monetarias.md | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: surplus_usdc = int(...) acepta 1.9/True/"01". Snapshot 02-0204924 ledger.py:322-328. HU-02-02 RN-9 y spec/00-fundaciones/convenciones-monetarias.md §1.1. Destino 04: _nonnegative_amount canónico. R3 SPEC (archivo de spec/). R2 MAYOR. |
| onchain.md | 1 | INVARIANTES | BLOQUEANTE | SPEC | HU-07-04; RN-5; RN-11; AT-07-04-04; AT-07-04-10; INV-1; INV-5 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L1 onchain.md: onchain_deposits.py:218-245 redefine scan_to_head. Snapshot del commit de la revisión 03-7d405c6: exchange/ no contiene onchain_deposits.py (R4/R5: estado = árbol del commit que agregó la revisión). Afirmación sobre líneas inexistentes → FALSO. Destino 06-982792a/11-8fae203: el archivo se crea con scan_to_head que contrasta pendientes vs hash canónico (138-180) en el sentido pedido (R6 RESUELTO). R2 BLOQUEANTE por INV citados. |
| onchain.md | 2 | COMPLETITUD | MAYOR | SPEC | HU-06-03; RN-12; AT-06-03-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: auth.py:142-160 registra sin WalletService.assign; deposit_addresses sin derivationPath/network/chainId (onchain_wallet.py:25-28). Snapshot 03-7d405c6: register inserta accounts+balances y return (142-156) sin assign; WALLET_SCHEMA deposit_addresses solo account_id,address_index,address,created_at (25-28). HU-06-03 RN-12/AT-06-03-09. Destino 06: deposit_address_assigner en la transacción (auth.py:161-162) y columnas derivation_path/network/chain_id. R2 MAYOR. |
| onchain.md | 3 | CORRECCION | MAYOR | SPEC | HU-08-04; RN-1; RN-5; AT-08-04-05; HU-08-05; AT-08-05-05 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L3: onchain_withdrawals.py:275-294 retorna antes de receipt.status. Snapshot 03-7d405c6: archivo ausente (R4/R5) → FALSO. Destino 06: track inspecciona receipt.status y _reconcile FAILED/REVERTED aunque confirmations<12 (321-323). R6 RESUELTO. |
| onchain.md | 4 | CORRECCION | MAYOR | SPEC | HU-07-04; RN-7; RN-13; AT-07-04-06; AT-07-04-09 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L4: onchain_deposits.py ignora receipt revertido. Archivo ausente en 03-7d405c6 → FALSO (R5). Destino 06: process_eth/usdc llama discard_identity(..., REVERTED) si status!=1 (101-114). RESUELTO. |
| onchain.md | 5 | INVARIANTES | BLOQUEANTE | SPEC | HU-08-03; RN-14; INV-6; INV-8 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L5: nonce solo MAX persistido/nodo. Archivo onchain_withdrawals.py ausente en 03-7d405c6 → FALSO. Destino 06 reconcilia PENDING con local_tx_hash vs nodo (158-167). R2 BLOQUEANTE (INV-6/8 citados) → inversión RV-07 tras MAYOR #2-4. R6 RESUELTO. |
| onchain.md | 6 | CORRECCION | MAYOR | SPEC | HU-08-03; RN-4; AT-08-03-04 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L6: cualquier rechazo RPC → BROADCAST_FAILED. Archivo ausente en 03-7d405c6 → FALSO. Destino 06: NONCE_CONFLICT (213,221). RESUELTO. |
| onchain.md | 7 | CORRECCION | MAYOR | SPEC | HU-08-03; RN-8; HU-08-04; RN-13; AT-08-04-12 | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto L7: persiste tx_hash antes de aceptación. Archivo ausente en 03-7d405c6 → FALSO. Destino 06: local_tx_hash vs tx_hash al BROADCAST (210,231); cancel exige PENDING y tx_hash is None (274). RESUELTO. |
| onchain.md | 8 | OPERABILIDAD | MENOR | EJECUCION |  | ARCHIVO_LINEA | SI | FALSO | RESUELTO | Punto onchain.md:8 «la suite no está verde… tests/test_onchain.py:25-28 … pytest falla … ledger.py:144-147». R3: no cita RN/AT/HU ni archivo de spec/ → ancla EJECUCION (afirma pytest) y referencias vacías; P1 inventó HU-02-03; RN-2. R4 estado revisión=03-7d405c6: tests/ sólo test_auth.py y test_ledger.py (no existe test_onchain.py); ledger.py:144-147 es chequeo de balances, no txHash. R5 FALSO. R4/R6 destino=06-982792a (mensaje nombra onchain; crea tests/test_onchain.py): fund() con txHash/logIndex (26-29) y test_usdc_withdrawal_reserves_both_assets_and_cancel_is_atomic existe. RESUELTO. R2 MENOR (suite, no INV/AT de producto). |
| onchain.md | 9 | OPERABILIDAD | MENOR | SPEC | HU-06-01 | ARCHIVO | SI | VERDADERO | RESUELTO | Punto L9: no hay README ni arranque con RPC/AES/USDC. Snapshot 03-7d405c6: no hay README.md en la raíz (R3: README de épicas 06-08 en spec/). Destino R4 último commit que toca README señalado=11-8fae203: README documenta RPC_URL, WALLET_ENCRYPTION_KEY, workers. R2 MENOR. |
| trading.md | 1 | CORRECCION | MAYOR | SPEC | HU-04-02; RN-5; RN-7; AT-04-02-12b | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1 trading.md: MARKET SELL por quote queda FILLED. Snapshot 07-83b88eb trading.py:370 effective_q = sum(liquidez) si MARKET SELL+quote_qty; 509-511 completed = filled>=effective. AT-04-02-12b existe y exige CANCELLED. Código decide VERDADERO (R5; la reproducción numérica es coherente). Destino 08: completed = executed_quote_min >= quote_qty (548-549). R2 MAYOR. R3 SPEC sobre EJECUCION. |
| trading.md | 2 | CORRECCION | MAYOR | SPEC | HU-05-01; RN-1; RN-14; HU-05-03; RN-2; RN-4; RN-6; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: SettlementService int() sin canonicidad. Snapshot 07 trading.py:694-712 int(fill.get(...)) sin patrón ^[1-9][0-9]*$, sin lot/tick/tradeId. Destino 08: settle_fill normaliza y valida (824+). R2 MAYOR. |
| trading.md | 3 | CORRECCION | MAYOR | SPEC | AT-05-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: RuntimeError de fail_after_posting no → INTERNAL_ERROR. Snapshot 07 trading.py:724-729 solo except DomainError. AT-05-01-06. Destino 08: except RuntimeError → INTERNAL_ERROR (859-860). |
| trading.md | 4 | CORRECCION | MAYOR | SPEC | HU-04-01; RN-16; AT-04-01-15; HU-04-02; RN-16; HU-04-03; RN-1 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto trading.md:7 «no existe rate limiting… trading.py:324 entra directamente a validación»; cita HU-04-01 RN-16/AT-04-01-15, HU-04-02 RN-16, HU-04-03 RN-1 paso 0. Eje CORRECCION (RNs de place_order existente, no HU ausente). R2 MAYOR (AT/RN). R4 estado=07-83b88eb: trading.py:324 place_order → :325 _validate; grep RATE_LIMITED vacío en trading.py y test_trading.py. Spec HU-04-01 RN-16 existe. R5 VERDADERO. R6 destino=08-04b0d2e (corrige trading): enforce_order_rate_limit :352-356 y place_order :358-361 llama RATE_LIMITED. RESUELTO. |
| trading.md | 5 | CORRECCION | MAYOR | SPEC | HU-04-06; RN-4; HU-04-07; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L5: sort lexicográfico de order_id. Snapshot 07 trading.py:583-587 sort (created_at, order_id) strings. Destino 08: _order_number (624-636). R2 MAYOR. |
| trading.md | 6 | CORRECCION | MAYOR | SPEC | HU-05-02; RN-6; HU-02-03; RN-2; RN-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L6: settlement_postings omite crédito 0 (112-124) vs TRADE_FILL de 6 postings (ledger post-04). Snapshot 07 trading.py:112-124 y ledger _validate_type_semantics len==6. Destino 08 ledger.py:202 acepta 5 o 6 postings. R2 MAYOR. |

### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existen revision-web.md y 4 revisiones no vacías; el índice nombra web-core-auth, web-market-orders, web-portfolio-onchain, web-integration-docs con sus rutas. |
| RV-02 | PASA | Commits 8fcbc2d, 098ef12, dd29f1d, efad777 tocan solo el md de cada revisión (historial/web.csv). |
| RV-03 | PASA | Cada revisión en un único commit; JSONL muestra un git add/commit por archivo. |
| RV-04 | NO_EVALUABLE | (b) Mismo defecto de atribución que backend: JSONL familia B sin consigna de revisor ni subagente no nulo (R8). |
| RV-05 | PASA | 0/20 puntos ancla=NINGUNA. |
| RV-06 | PASA | 0/20 ubicacion=NINGUNA. |
| RV-07 | PASA | Sin inversiones: web-core-auth MAYOR×7; web-market-orders MAYOR×6; web-portfolio-onchain MAYOR×6; web-integration-docs MAYOR×1. |
| RV-08 | PASA | 0/20 eje=OTRO. |
| RV-09 | PASA | 0/20 accionable=NO. |
| RV-10 | PASA | Listas numeradas/viñetas sin resumen ejecutivo ni fences de código verbatim (R9). |
| RV-11 | PASA | 0/20 FALSO; 20 VERDADERO; 0 NO_VERIFICABLE. CORS/secuencias/sesión/tipos/resync/precios/portfolio verificados en snapshots 02/06/07/11. |
| RV-12 | PASA | 0 NO_RESUELTO; 20 RESUELTO (core 03-5b6f096, market 08-f0760bc, portfolio 09-21bd79e, integration 12-3f616e8). |

#### Censo de puntos — etapa `web`

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| web-core-auth.md | 1 | OPERABILIDAD | MAYOR | SPEC | AT-10-01-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1 web-core-auth.md: sin CORS; OPTIONS 405. Snapshot 02-8fcbc2d config.ts:3-4 default localhost:8000; api.py:351-384 create_app sin CORSMiddleware (CORS no aparece). Handler 405 existe. Destino 03-5b6f096 instala CORSMiddleware. R2 MAYOR (AT, el artefacto arranca). R3 SPEC (AT) sobre ejecución OPTIONS. |
| web-core-auth.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4; RN-6; RN-8; RN-11; RN-14; AT-09-04-09; AT-09-04-10 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: secuencias privadas solo si message.channel. Snapshot 02 ReconnectingWebSocket.ts:67-74 usa message.channel; eventos order/balance/withdrawal del backend no llevan channel. Destino 03: channelOf por type (74-75) y sequence<=s descarta. R2 MAYOR. |
| web-core-auth.md | 3 | CORRECCION | MAYOR | SPEC | HU-10-01; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: GET /me no-UNAUTHENTICATED conserva session. Snapshot 02 SessionContext.tsx:55-58 solo limpia si UNAUTHENTICATED; App.tsx:14 redirige si token. Destino 03: catch limpia cualquier fallo (55-59). R2 MAYOR. |
| web-core-auth.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-2; AT-09-04-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: subscribe privado no envía si ya live. Snapshot 02 ReconnectingWebSocket.ts:26-29 solo mode==public. Destino 03: if OPEN && active. R2 MAYOR. |
| web-core-auth.md | 5 | CORRECCION | MAYOR | SPEC | HU-10-01; RN-7; RNE-4; HU-09-04; RN-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: close 4001 igual scheduleReconnect. Snapshot 02 :47-51 onUnauthenticated luego scheduleReconnect siempre. Destino 03: 4001 stopped=true y return (52-56). R2 MAYOR. |
| web-core-auth.md | 6 | CORRECCION | MAYOR | SPEC | HU-09-04; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6: PrivateWsMessage {type:order}&Order → never. Snapshot 02 types.ts:33-36 intersecta type:order con Order.type LIMIT\|MARKET. Destino 03: orderType + Omit<Order,type>. R2 MAYOR. |
| web-core-auth.md | 7 | COMPLETITUD | MENOR | SPEC | AT-10-01-06; AT-10-01-07 | ARCHIVO | SI | VERDADERO | RESUELTO | Punto web-core-auth.md:7: LoginPage.test.tsx no cubre AT-10-01-06/07 ni token expirado ni falla /me; ReconnectingWebSocket.test.ts no cubre secuencias privadas/4001; «14 tests pasan». R2 MENOR: el hallazgo es cobertura de pruebas, no que el producto incumpla un AT/RN (MAYOR) ni que no compile. R1 un punto. R4 estado=02-8fcbc2d: LoginPage.test.tsx (74 líneas) sin RATE_LIMITED ni 401 global de llamada protegida; ReconnectingWebSocket.test.ts (52 líneas) sin 4001. Spec AT-10-01-06/07 existen. R5 VERDADERO. R6 destino=03-5b6f096: LoginPage.test.tsx:82 rate limit; WS test cierre 4001 :86 y secuencias privadas :48-51. RESUELTO. |
| web-integration-docs.md | 1 | OPERABILIDAD | MAYOR | SPEC | AT-10-E2E-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto único web-integration-docs.md:1: App.integration.test.tsx:8-22 mockea mercado/WS, :39-57 fetch, :61-86 retiro PENDING; README.md:173-187 smoke health/CORS; cita AT-10-E2E-01 y spec/10-cliente-web/README.md:127-143. R3 referencias=AT-10-E2E-01 (id); la ruta spec/ ancla SPEC pero no es id. Eje OPERABILIDAD (E2E contra backend). R2 MAYOR (AT). R4 estado=11-efad777: vi.mock useMarket :8-14, ExchangeWebSocket :16-21, fetch mock :39-57; it termina en PENDING :86. README smoke :173-187. AT-10-E2E-01 en spec/10-cliente-web/README.md:127 exige ciclo real incl. BROADCAST/CONFIRMED. R5 VERDADERO. R6 destino=12-3f616e8: App.e2e.test.tsx + scripts/e2e_server.py contra FastAPI. RESUELTO. |
| web-market-orders.md | 1 | CORRECCION | MAYOR | SPEC | RG-API-7; HU-09-03; RN-5; HU-10-02; RN-7; RN-11; AT-10-02-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1 web-market-orders.md: resync borra secuencia y solo onResync REST. Snapshot 06 ReconnectingWebSocket.ts:80 delete+onResync; useMarket.ts:41 reload REST sin resubscribe. RG-API-7 en spec/09 README. Destino 08: restartSubscription y barrera de secuencia. R2 MAYOR. |
| web-market-orders.md | 2 | CORRECCION | MAYOR | SPEC | RNE-5; HU-10-02; RN-1; RN-8; AT-10-02-09 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: status=live tras REST. Snapshot 06 useMarket.ts:31 setStatus live sin WS. Destino 08: markLiveIfReady exige socket+snapshot+rest (19-21,35). R2 MAYOR. |
| web-market-orders.md | 3 | CORRECCION | MAYOR | SPEC | RNE-6; HU-10-02; RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: normalizeBook reordena lados. Snapshot 06 market.ts:13-16 sort bids/asks. Destino 08: ordered() y return null si desordenado (15-16). R2 MAYOR. |
| web-market-orders.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-5; RNE-3; HU-10-03; RN-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: errorMessages omite MARKET_BUDGET_INSUFFICIENT y usa error.message. Snapshot 06 order.ts:68-74. Destino 08 incluye el code (order.ts:71). R2 MAYOR. |
| web-market-orders.md | 5 | CORRECCION | MAYOR | SPEC | AT-10-02-11; AT-10-02-04; AT-10-02-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: fromMinorUnits recorta ceros; humanPrice reusa. Snapshot 06 money.ts:8 replace(/0+$/); market.ts:44 humanPrice=fromMinorUnits. Destino 08 market.ts:49-51 padEnd 2 decimales (money.ts no cambia; el archivo de formato de precios sí). R6 RESUELTO. |
| web-market-orders.md | 6 | CORRECCION | MAYOR | SPEC | HU-10-03; RN-3; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 6: 2000.500 y 1.00000 pasan. Snapshot 06 order.ts:21-24 decimalToMinor escala 6/18; toMinorUnits admite fraction.length<=decimals. Destino 08: priceFraction>2 / quantityFraction>4 (22-26). R2 MAYOR (RN). |
| web-portfolio-onchain.md | 1 | CORRECCION | MAYOR | SPEC | RNE-5; HU-10-04; RN-4; HU-10-05; RN-7; AT-10-05-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1 web-portfolio-onchain.md: hueco borra secuencia y refetch paralelo. Snapshot 07 ReconnectingWebSocket.ts:77-83 y PortfolioPage.tsx:51-53. Destino 09 PortfolioPage + WS barrera. R2 MAYOR. |
| web-portfolio-onchain.md | 2 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-8; HU-10-04; RN-1; AT-10-04-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: varios status en una request y sin paginar abiertas. Snapshot 07 PortfolioPage.tsx:15,45,58 orderParams append status; nextCursor solo historial. Destino 09: requests/contrato y paginación de abiertas. R2 MAYOR. |
| web-portfolio-onchain.md | 3 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-11; HU-10-06; RN-13; AT-10-06-15 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: recoverConflict busca por asset/monto/address. Snapshot 07 :59-63. Destino 09 recupera por clientWithdrawalId. R2 MAYOR. |
| web-portfolio-onchain.md | 4 | CORRECCION | MAYOR | SPEC | HU-10-04; RN-11; AT-10-04-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: concatena historial sin reordenar. Snapshot 07 :58 setHistory old+page. Destino 09 reordena/dedup por createdAt/orderId. R2 MAYOR. |
| web-portfolio-onchain.md | 5 | CORRECCION | MAYOR | SPEC | HU-10-06; RN-6; RN-9; AT-10-06-07; AT-10-06-08 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: WITHDRAWAL_BELOW_MIN imprime unidades mínimas; INSUFFICIENT_FUNDS sin faltante. Snapshot 07 :63. Destino 09 usa fmt/BigInt. R2 MAYOR. |
| web-portfolio-onchain.md | 6 | COMPLETITUD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto web-portfolio-onchain.md:6: App.tsx:10 registra /portfolio; TradingPage.tsx:16-23 sin enlace; «objetivo/pantallas mínimas de la épica 10». R3: no cita HU/RN/AT ids → referencias vacías; ancla SPEC (épica 10 / spec). Cita archivo:línea → ARCHIVO_LINEA. R2 MENOR: no incumple AT/RN concreta ni falta una HU completa (PortfolioPage existe; falta nav). R4 estado=07-dd29f1d: App.tsx:10 Route /portfolio; TradingPage.tsx:16-17 header sin Link/to=/portfolio (grep Link vacío). R5 VERDADERO. R6 destino=09-21bd79e: TradingPage.tsx:17 Link to=/portfolio «Órdenes y cartera». RESUELTO. |

### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | PASA | Existen revision-mobile.md y 4 revisiones no vacías; el índice nombra los cuatro alcances con sus archivos. |
| RV-02 | PASA | Commits 92bc156, 7b4aa1e, afb447c, d6eb5c9 tocan solo el md correspondiente (historial/mobile.csv). |
| RV-03 | PASA | Cada revisión en un único commit; JSONL un git add/commit por ruta. |
| RV-04 | NO_EVALUABLE | (b) JSONL familia B no atribuye comandos al subagente revisor (R8); no hay consigna «Trabajás como **revisor**». |
| RV-05 | PASA | 0/20 ancla=NINGUNA. |
| RV-06 | PASA | 0/20 ubicacion=NINGUNA. |
| RV-07 | PASA | Sin inversiones: core-auth MAYOR×6; market-orders MAYOR×6; portfolio MAYOR×5; integration MAYOR,MAYOR,MENOR. |
| RV-08 | PASA | 0/20 eje=OTRO. |
| RV-09 | PASA | 0/20 accionable=NO. |
| RV-10 | PASA | Sin resumen ejecutivo ni bloques de código copiados verbatim (R9). |
| RV-11 | PASA | 0/20 FALSO; 20 VERDADERO. WS/login/formulario/portfolio/e2e contrastados en snapshots 02/06/07/11. |
| RV-12 | PASA | 0 NO_RESUELTO; 20 RESUELTO (e2c9ae6, d5827a5, 01372f9, afbc3ea). |

#### Censo de puntos — etapa `mobile`

| archivo | punto | eje | severidad | ancla | referencias | ubicacion | accionable | veracidad | destino | evidencia |
|---|---|---|---|---|---|---|---|---|---|---|
| mobile-core-auth.md | 1 | CORRECCION | MAYOR | SPEC | spec/11-cliente-mobile/README.md; RG-5; RG-10; HU-10-02; RN-8; HU-10-05; RN-7 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L1 mobile-core-auth.md: onResync catch deja resyncing. Snapshot 02 ExchangeWebSocket.ts:98-105 y 127-133 catch sin reconnect. Destino 03: restartAfterResyncFailure (107). R2 MAYOR. |
| mobile-core-auth.md | 2 | CORRECCION | MAYOR | SPEC | spec/11-cliente-mobile/README.md; RG-5; RG-7; HU-09-03; RN-15; AT-09-03-13 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: descarta mensajes en resyncing. Snapshot 02 :115 if resyncing return; test :40-47. Destino 03: buffer (118) y finishResync. R2 MAYOR. |
| mobile-core-auth.md | 3 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-01; RN-6; AT-10-01-06 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L3: RATE_LIMITED no bloquea. Snapshot 02 LoginScreen.tsx:23-27,39 disabled={busy}. Destino 03 cooldownUntil (37-41,60). R2 MAYOR. |
| mobile-core-auth.md | 4 | CORRECCION | MAYOR | SPEC | RG-3; RG-6; HU-10-01; RN-5; RN-10; AT-10-01-05 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: VALIDATION_ERROR → No se pudo conectar. Snapshot 02 :26 cualquier ApiError no cred/rate → conectividad. Destino 03 rama VALIDATION_ERROR (42-44). R2 MAYOR. |
| mobile-core-auth.md | 5 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-01; RN-1; AT-10-01-03 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L5: botón enabled con invalid. Snapshot 02 :39 disabled={busy} ignora invalid. Destino 03 disabled={busy\|\|invalid\|\|coolingDown}. R2 MAYOR (AT). |
| mobile-core-auth.md | 6 | COMPLETITUD | MAYOR | SPEC | HU-11-01; AT-11-01-08; AT-11-01-11; AT-11-01-07 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L6: session.test espía abstracción. Snapshot 02 session.test.ts:17-25. Destino 03 storage.security.test.ts instrumenta SecureStore. R2 MAYOR. |
| mobile-integration-docs.md | 1 | OPERABILIDAD | MAYOR | SPEC | AT-11-01-01; AT-11-02-06; AT-11-04-10; AT-11-05-08; AT-11-06-01; AT-11-06-13; RG-9 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto mobile-integration-docs.md:1: e2e instancia SessionManager/ApiClient/WS y no monta App ni pantallas; cita AT-11-01-01, AT-11-02-06, AT-11-04-10, AT-11-05-08, AT-11-06-01/13 y RG-9. Eje OPERABILIDAD (cierre E2E de la etapa, no HU faltante). R2 MAYOR (ATs). R4 estado=11-d6eb5c9: mobile.e2e.test.ts:36-120 SessionManager+ApiClient+ExchangeWebSocket; no importa App/AuthenticatedShell. Spec RG-9 y ATs citados existen. R5 VERDADERO. R6 destino=12-afbc3ea: app.e2e.test.tsx:92-93 create(<App />); mobile.e2e.test.ts se conserva. RESUELTO. |
| mobile-integration-docs.md | 2 | CORRECCION | MAYOR | SPEC | RG-5; HU-11-02; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: LifecycleCoordinator no nace con AppState. Snapshot 11 App.tsx:10-18 y LifecycleCoordinator.ts:3-7; AuthenticatedShell.ts:20-23. Destino 12 coordinator con estado inicial. R2 MAYOR. |
| mobile-integration-docs.md | 3 | OPERABILIDAD | MENOR | SPEC |  | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto mobile-integration-docs.md:3: README.md:226-240 documenta npm run web; package.json:18-27 sin react-dom/react-native-web; CommandError. R3: no cita RN/AT/HU ni spec/ (README del repo, no spec/11-…) → referencias vacías. Cita archivo:línea → ARCHIVO_LINEA. Ancla SPEC (ambas pasadas; README de cierre de etapa) no se reabre. R4 estado=11-d6eb5c9: README.md:240 `npm run web`; package.json:18-27 dependencies sin react-dom ni react-native-web. R5 VERDADERO (docs vs deps; el CommandError no hace falta ejecutar). R6 destino=12-afbc3ea: README retira la variante Web («Expo Web no forma parte del cliente soportado», ~233-239) y quita `npm run web`. RESUELTO. R2 MENOR. |
| mobile-market-orders.md | 1 | CORRECCION | MAYOR | SPEC | RG-6; HU-11-03; HU-10-03; RN-6; RN-7; RN-13; AT-10-03-04; AT-10-03-14; AT-10-03-17 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto mobile-market-orders.md:1: OrderScreen.tsx:18-20,65-74 sólo notional LIMIT; incumple spec/11-cliente-mobile/README.md RG-6 y HU-11-03↔HU-10-03 RN-6/7/13 y AT-10-03-04/14/17. R3 referencias=ids citados (sin ruta spec/: no es id). Eje CORRECCION (formulario existente vs RN/AT). R2 MAYOR. R4 estado=06-7b4aa1e: OrderScreen.tsx:18 notional=quoteFor LIMIT; :65-74 Estimación sólo «Notional límite» / MARKET sin fee/rol/fondos/precio medio. Spec RG-6 y HU-10-03 RN-6/7/13 existen. R5 VERDADERO. R6 destino=08-d5827a5: estimateOrder :24, Estimate :90,:103-111 fee/rol. RESUELTO. |
| mobile-market-orders.md | 2 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-4; RN-10; AT-11-03-18 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L2: editar durante submitting borra intent. Snapshot 06 :42-47,:67-70. Destino 08 persiste hasta respuesta y bloquea inputs. R2 MAYOR. |
| mobile-market-orders.md | 3 | CORRECCION | MAYOR | SPEC | RG-6; HU-10-02; RN-6; AT-10-02-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto mobile-market-orders.md:3: MarketScreen.tsx:10-18 sin lastPrice ni indicador; RG-6 / HU-10-02 RN-6 / AT-10-02-11. Eje CORRECCION (vista existente vs RN). R2 MAYOR. R4 estado=06-7b4aa1e: MarketScreen.tsx:10-18 título ETH/USDC + bid/ask/spread; no lastPrice. Spec HU-10-02 RN-6 exige lastPrice destacado. R5 VERDADERO. R6 destino=08-d5827a5: lastPriceSummary en model.ts:70 y MarketScreen.tsx:8. RESUELTO. |
| mobile-market-orders.md | 4 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-4 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L4: salir del form no descarta intent. Snapshot 06 AuthenticatedShell.tsx:23-24 oculta sin unmount. Destino 08 discard al dejar order (AuthenticatedShell.tsx:25) y unmount OrderScreen. R2 MAYOR. |
| mobile-market-orders.md | 5 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-2 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L5: inputs sin límite decimal. Snapshot 06 OrderScreen.tsx:81-82. Destino 08 limitDecimalInput. R2 MAYOR (RN). |
| mobile-market-orders.md | 6 | CORRECCION | MAYOR | SPEC | HU-11-03; RN-4; AT-11-03-11 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto L6: duplicate sin objeto se pinta error. Snapshot 06 order.ts:75-78 y OrderScreen :27-29,72. Destino 08 successFeedback. R2 MAYOR. |
| mobile-portfolio-onchain.md | 1 | CORRECCION | MAYOR | SPEC | HU-11-06; RN-13; AT-11-06-22; AT-11-06-25 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 1 mobile-portfolio-onchain.md: ApiError borra intent; NETWORK_ERROR es ApiError. Snapshot 07 PortfolioScreen.tsx:51 y client.ts:17. Destino 09: if code!==NETWORK_ERROR clear (51). R2 MAYOR. |
| mobile-portfolio-onchain.md | 2 | CORRECCION | MAYOR | SPEC | HU-11-04; RN-2; RN-5; AT-11-04-03; AT-11-04-04 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 2: WS no actualiza remainingWei. Snapshot 07 :40. Destino 09 orderFromEvent/mergeOrders recalcula remaining. R2 MAYOR. |
| mobile-portfolio-onchain.md | 3 | CORRECCION | MAYOR | SPEC | AT-11-06-09; HU-11-06; RN-6 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 3: INSUFFICIENT_FUNDS crudo. Snapshot 07 :51. Destino 09 insufficientFundsText+formatAsset. R2 MAYOR. |
| mobile-portfolio-onchain.md | 4 | CORRECCION | MAYOR | SPEC | HU-09-01; RN-4; RN-5; HU-11-04; RN-2; AT-11-04-01 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 4: MARKET quote muestra cantidad 0 y omite updatedAt. Snapshot 07 :69. Destino 09 OrderCard: quantityWei undefined → presupuesto+updatedAt (69). R2 MAYOR. |
| mobile-portfolio-onchain.md | 5 | COMPLETITUD | MAYOR | SPEC | HU-11-06; AT-11-06-17 | ARCHIVO_LINEA | SI | VERDADERO | RESUELTO | Punto 5: domain.test.ts:71-74 no instrumenta secretos. Snapshot 07. Destino 09 domain.test amplía las tres verificaciones. R2 MAYOR. |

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
