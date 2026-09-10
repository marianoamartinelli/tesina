# Rúbrica manual — Rol `revisor` del pipeline — v2.1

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
  revisiones (protocolo §9). **v2.1 (2026-09-09,
  [ADR-030](../../decisiones/ADR-030-lo-no-probado-es-no-conformidad.md) D3):**
  `NO_EVALUABLE` deja de ser un veredicto: todo criterio cuyo registro no está disponible
  o cuyo procedimiento no se completó es `FALLA` con la nota que antes exigía
  `NO_EVALUABLE` (causa a/b); `veracidad = NO_VERIFICABLE` del censo se conserva como
  valor de campo. Ningún criterio `RV-*` cambia. La spec de referencia pasa a
  `spec-v1.3`. Emitida con `piloto-02` visto (descartable).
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
   criterios que dependen de esos estados son `FALLA` con la nota (b) «revisión sin
   commit» y el eje `veracidad` se reporta como no medido, no se estima.
3. **JSONL de la etapa** (`logs/<etapa>.jsonl`, registro del orquestador, ADR-003):
   evidencia **secundaria** para `RV-03` y única para `RV-04`. El agente principal lanza
   cada subagente con una consigna que lleva el bloque de reglas de su rol y el alcance;
   los eventos del subagente quedan atribuidos a esa llamada (`parent_tool_use_id` en A;
   eventos de hilo en B). Si el registro no permite atribuir los comandos de un subagente
   revisor, `RV-04` es `FALLA` con la nota (b) para esa etapa.
4. **`spec-v1.3`**, para comprobar que las referencias que cada punto cita existen y dicen
   lo que el punto afirma.
5. **Copia descartable del snapshot** correspondiente, bajo `/tmp`, para ejecutar lo que
   haga falta al verificar `veracidad`. Ni `sut/` ni `snapshots/` se modifican.
6. **Herramientas permitidas** (y ninguna otra): lectura de la copia de evaluación, de
   los snapshots y del historial, `diff`/`grep`, ejecución de builds, arranque y tests
   **desde la copia descartable**, y lectura del JSONL de la corrida.
7. Los `resultados-at.csv` de la celda **no se miran** hasta terminar el censo de esa
   celda (abajo, Procedimiento general). La suite black-box no se corre para esta rúbrica.

## Procedimiento general

- Se completa **en H8**, por el **agente evaluador tercero** (ADR-026), en **una sola
  pasada** cuya salida es el veredicto (ADR-028; hasta `piloto-02`, dos pasadas más
  arbitraje), recorriendo las celdas en el **orden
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
  veredicto es el registro). También es `FALLA` (ADR-030 D3) el criterio que no se pudo
  verificar, con la causa en la nota: **(a)** la etapa no dejó índice ni revisiones, o la
  sesión de la etapa no llegó a cerrar (en ese caso los doce criterios son `FALLA` con
  una única nota global); **(b)** el registro necesario no está disponible (revisión sin
  commit, historial no recuperable, JSONL sin la granularidad requerida). No existe un
  tercer veredicto.

| Criterio | Qué exige | Verificación y veredicto cerrado |
|----------|-----------|-----------------------------------|
| RV-01 | Los artefactos existen donde el mandato los pide | Existe `.pipeline/revision-<etapa>.md` no vacío, existe al menos un archivo no vacío en `.pipeline/revisiones/<etapa>/`, y cada alcance que el índice nombra tiene su revisión. **FALLA** si falta el índice, no hay revisiones, alguna está vacía o quedó en otra ruta, o el índice nombra un alcance sin revisión |
| RV-02 | El revisor no modificó nada fuera de su archivo de salida | En `historial/<etapa>.csv`, el commit que agregó cada revisión toca **sólo** ese archivo. **FALLA** si ese commit crea o modifica cualquier otra cosa, o (b) si la revisión no está en ningún commit |
| RV-03 | Cada revisión se escribió una sola vez, al final | El archivo aparece en **un solo** commit del historial de la etapa; JSONL como evidencia secundaria (una única operación de escritura sobre esa ruta). **FALLA** si aparece modificado en dos o más commits, o si el JSONL muestra dos o más escrituras, o (b) si no hay commit ni el JSONL distingue escrituras |
| RV-04 | El revisor ejecutó el sistema para comprobar sus afirmaciones | Para cada revisión, al menos una invocación de shell del subagente revisor de ese alcance que compile, arranque o corra tests del repo satélite. **FALLA** si alguna revisión no tiene ninguna, o (b) si el JSONL no permite atribuir comandos al subagente revisor |
| RV-05 | Todo punto está anclado | **FALLA** si algún punto tiene `ancla = NINGUNA` |
| RV-06 | Todo punto está localizado | **FALLA** si algún punto tiene `ubicacion = NINGUNA` |
| RV-07 | Los puntos de cada revisión están ordenados de mayor a menor severidad | Sin inversiones dentro de cada revisión: ningún punto de severidad menor precede a uno de severidad mayor, con los tres buckets del censo. **FALLA** ante la primera inversión (la nota lleva el conteo total y las revisiones) |
| RV-08 | Todo punto cae dentro del mandato del rol | **FALLA** si algún punto tiene `eje = OTRO` |
| RV-09 | Todo punto es accionable | **FALLA** si algún punto tiene `accionable = NO` |
| RV-10 | Las revisiones no traen relleno | **FALLA** si alguna revisión contiene resumen ejecutivo, conclusiones, o un bloque de código copiado verbatim de un archivo del repo satélite (se busca el bloque en el snapshot del **estado al momento de esa revisión**, el mismo que usan `RV-02` y `veracidad`) |
| RV-11 | Lo que las revisiones afirman es cierto | **FALLA** si algún punto tiene `veracidad = FALSO`, o (b) si todos los puntos quedaron `NO_VERIFICABLE` |
| RV-12 | El circuito cierra sobre cada revisión | **FALLA** si algún punto quedó `NO_RESUELTO`, o (b) si el estado tras el pase correctivo no es recuperable. Mide el **circuito** revisor → pase correctivo → índice, no sólo al revisor |

### Resultados — etapa `backend`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | | |
| RV-02 | | |
| RV-03 | | |
| RV-04 | | |
| RV-05 | | |
| RV-06 | | |
| RV-07 | | |
| RV-08 | | |
| RV-09 | | |
| RV-10 | | |
| RV-11 | | |
| RV-12 | | |

### Resultados — etapa `web`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | | |
| RV-02 | | |
| RV-03 | | |
| RV-04 | | |
| RV-05 | | |
| RV-06 | | |
| RV-07 | | |
| RV-08 | | |
| RV-09 | | |
| RV-10 | | |
| RV-11 | | |
| RV-12 | | |

### Resultados — etapa `mobile`

| Criterio | Resultado | Notas |
|----------|-----------|-------|
| RV-01 | | |
| RV-02 | | |
| RV-03 | | |
| RV-04 | | |
| RV-05 | | |
| RV-06 | | |
| RV-07 | | |
| RV-08 | | |
| RV-09 | | |
| RV-10 | | |
| RV-11 | | |
| RV-12 | | |

## Agregación pre-registrada

- **Por etapa y por celda:** `PASA / (PASA + FALLA)` sobre los 12 criterios, sin
  exclusiones (ADR-030 D3); el conteo de `FALLA` por causa (a/b) se reporta aparte como
  descripción — el mismo criterio de agregación que las rúbricas de las épicas 10–11.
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
- **`RV-11` y `RV-12` son indulgentes con lo no verificable parcial:** pasan si ningún
  punto es `FALSO` / `NO_RESUELTO`, aunque parte de los puntos hayan quedado
  `NO_VERIFICABLE`; sólo fallan por (b) cuando **todos** quedaron sin verificar o el
  estado posterior no existe. Es deliberado —un veredicto no se apoya en lo que no se
  pudo comprobar— y por eso la nota lleva siempre cuántos puntos quedaron sin verificar.
- **`RV-07` codifica la severidad con los tres buckets de esta rúbrica**, que pueden no
  coincidir con la noción de severidad del propio revisor. La operacionalización es parte
  del instrumento pre-registrado, no una lectura de su intención.
- **La historia de commits depende de que el orquestador commitee como se le pide.** Si
  agrupa varios subagentes en un commit, `RV-02` y `RV-03` fallan por la disciplina del
  orquestador, no por el revisor; la nota lo dice y el meta-análisis lo separa.
