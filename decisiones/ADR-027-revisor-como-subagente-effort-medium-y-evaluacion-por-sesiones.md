# ADR-027 — Menos consumo por celda: revisor como subagente por alcance, effort `medium` y evaluación por sesiones

- **Estado:** **Aceptado** (decidido por el tesista el 2026-09-08)
- **Fecha:** 2026-09-08
- **Contexto:** ventana H6, con `piloto-01` corrida y medida (`runs/piloto-01/`).
- **Enmienda a:** [ADR-009](ADR-009-harnesses-como-cli-y-orquestador-de-roles.md)
  Decisión 3 (effort) y Decisión 4 (secuencia de roles);
  [ADR-010](ADR-010-delegacion-contexto-y-evaluador.md) Decisión 1 (instrucción de
  delegación); [ADR-026](ADR-026-evaluacion-gestionada-por-agentes.md) Decisión 1
  (effort del evaluador) y Decisión 2 (una sesión por pasada). Ninguno se edita: lo que
  este ADR no nombra sigue vigente.

## Contexto

`piloto-01` costó USD 704,07 de equivalente API y 7 h 33 de pared por una celda A. Lo
que muestran sus JSONL (`analisis/tablas.py` y los scripts de la sesión del 2026-09-08):

- Dos tercios del costo son **lecturas de caché**: 4 951 llamadas a la API con un
  contexto medio de 186k tokens. El agente principal del backend llegó a 955k sin
  compactar.
- El **revisor más el pase correctivo** (USD 376) costaron más que la implementación
  inicial (USD 328).
- Los **subagentes** se llevaron USD 281 de los USD 575 del lado de entrada: 6 a 8 por
  paso, lanzados a la vez, cada uno releyendo spec y código desde cero.
- En la evaluación, las **rúbricas web y mobile** consumieron 118M de los 138M de tokens
  cacheados leídos en una pasada 1: sesiones únicas de 90 y 84 min cuyo contexto crece
  hasta 386k y 374k. El pool de Grok Build se agotó a los 50 min de evaluación (H3-06).
- El costo del evaluador no se contabilizaba: el manifest §6 sólo registra tokens, aunque
  el evento `end` del CLI de Grok Build trae un `total_cost_usd` nativo que nadie leía.

## Decisión 1 — Un solo rol de sesión: `orquestador`; implementador y revisor son subagentes por alcance

Reemplaza la secuencia implementador → revisor → implementador de ADR-009 D4 (tres
sesiones por etapa) por **una sesión por etapa** con el rol `orquestador`
(`pipeline/comun/prompts/roles/orquestador.md`), que:

1. divide la etapa en **alcances** (una HU, un módulo, un contrato) y no implementa ni
   revisa por sí mismo;
2. por cada alcance lanza, en orden, un subagente **implementador**, un subagente
   **revisor** con exactamente el mismo alcance, y, si la revisión trae puntos, un
   subagente implementador que aplica el **pase correctivo** (una sola vuelta);
3. nunca tiene **más de 3 subagentes** corriendo a la vez (el tesista pidió «2 o 3»; se
   fija 3, un número en una línea del prompt);
4. verifica y **commitea** lo que devuelve cada subagente, nombrando alcance y paso;
5. cierra la etapa con el índice `.pipeline/revision-<etapa>.md`; las revisiones por
   alcance quedan en `.pipeline/revisiones/<etapa>/<alcance>.md`.

Las reglas de los subagentes son dos bloques dentro del mismo prompt que el orquestador
copia textuales en cada consigna, porque un subagente no ve el prompt de sistema de la
sesión. Lo que ADR-010 D1 quería —foco del agente principal y trabajo repartido— se
conserva; lo que cambia es que la revisión ya no relee la etapa entera y que el fan-out
queda acotado. Sigue vigente de ADR-009 D4 todo lo demás: prompt único, vendor-neutral y
byte-idéntico entre las 4 celdas; el orquestador de Python no llama primitivas de
subagentes de ningún proveedor; handoff por archivos bajo `.pipeline/` pasados por
puntero. La instrucción condicional de la herramienta de estándares (ADR-025 D1) viaja
también en las dos consignas, porque los subagentes no reciben el prompt de sistema.

## Decisión 2 — `effort: medium` en las 4 celdas

Reemplaza el `xhigh` de ADR-009 D3, en las dos familias y para el agente principal y sus
subagentes (ninguno de los dos CLI expone un effort aparte para subagentes). Motivo:
consumo. Lo que se pierde se declara: el pareo deja de ser «flagship al effort que cada
proveedor recomienda para coding agéntico» y pasa a ser «flagship al mismo effort
intermedio». No hay medición del efecto: las pre-pilotos corrieron en `high` sobre un
universo reducido y `piloto-01` en `xhigh` sobre la spec completa, así que no hay dos
corridas comparables. Si se quiere el dato, se mide con una etapa descartable antes de H7.

## Decisión 3 — Evaluador: `effort medium` y rúbricas en sesiones serializadas por sección

- `runtime_evaluador.EFFORT` pasa de `xhigh` a `medium` (ADR-026 D1). Es el mismo valor
  para las 4 celdas, así que no favorece a ningún generador. El CLI no lista los valores
  admitidos; `medium` se verificó el 2026-09-08 con una invocación headless mínima
  (`grok 1.0.4`, exit 0, `total_cost_usd` 0,0022).
- Las rúbricas web y mobile se ejecutan en **una sesión por sección de la rúbrica** (las 6
  HU de cada épica, más el escenario de integración en web), **una después de otra**, cada
  una con el briefing verbatim, el preámbulo de la rúbrica y sólo su sección. El mensaje
  de usuario agrega una nota que dice qué filas cubre la sesión y que los usuarios de
  prueba pueden existir de una sesión anterior. El runner ensambla `pasada-N/` con el
  mismo contenido que antes (rúbrica completada, CSV en el orden del documento,
  evidencia), así que el arbitraje y `tablas.py` no cambian de contrato. Ningún criterio
  de veredicto cambia; los briefings no se editan.
- Los demás instrumentos siguen en una sesión por pasada: sus sesiones son de 5 a 30 min.

## Decisión 4 — El gasto del evaluador se contabiliza, con dos cifras

Cada sesión del evaluador registra sus tokens y dos costos, sumados por pasada,
instrumento y celda en el manifest §6:

- `costo_usd`: el `total_cost_usd` **nativo** que el CLI reporta en su evento `end`, mismo
  criterio que el `total_cost_usd` de A. Ajustado sobre las 34 sesiones de pre-piloto-2 y
  piloto-01, corresponde a una tarifa de 0,34 / 0,085 / 1,02 USD/M (entrada / caché /
  salida) con prompt menor a 200k y el doble desde 200k, por request: el 17 % del precio
  de lista. Si el `end` falta o declara `usage_is_incomplete`, se estima con esa tarifa y
  se marca `costo_estimado: true`.
- `costo_lista_usd`: el equivalente a **precio de lista** de la API de `grok-4.6`
  (docs.x.ai/docs/models, capturado el 2026-09-08: 2,00 / 0,50 / 6,00 USD/M con prompt
  menor a 200k tokens; 4,00 / 1,00 / 12,00 cuando el prompt del request alcanza 200k, para
  todos los tokens de ese request), calculado por request.

Ninguna de las dos es lo facturado: la evaluación corre bajo suscripción y no se sabe qué
descuenta el pool. Lo corrido de `piloto-01` suma USD 26,60 nativos y 156,55 a lista; las
rúbricas web y mobile, con una sola pasada hecha, son el 73 %.

## Consecuencias

- `evaluacion/protocolo.md` pasa a **v1.8**: §2.3 (roles), §2.4 y §2.5 (effort), §3 paso
  6.4 (rúbricas por sección), §6 (gasto del evaluador), §9 y §10.
- `pipeline/comun/etapas.yaml` tiene un solo rol y un solo paso; `implementador.md` y
  `revisor.md` salen del árbol (quedan en el historial y por hash en los JSONL de las
  corridas anteriores). `verificar_paridad.py` chequea el effort nuevo, la secuencia de
  un paso y las frases clave del prompt del orquestador: 146 chequeos, exit 0.
- **La rúbrica del rol revisor cambia de objeto.** Medía `.pipeline/revision-<etapa>.md`
  y los snapshots por paso; ahora hay una revisión por alcance, un índice por etapa y un
  commit por subagente. Se re-pre-registró el mismo día como **v2.0** (briefing v1.1),
  antes de ver ninguna corrida bajo este ADR; `piloto-01`, codeada con v1.1, no es
  comparable.
- **Continuación por rate limit (§5.8):** con un paso por etapa, `--desde-paso 1` relanza
  la sesión; el prompt del orquestador prevé encontrar commits y revisiones previas y no
  rehacer los alcances cerrados.
- **Amenazas a la validez, declaradas:** (a) el prompt de rol y el runner de rúbricas se
  ajustaron después de ver `piloto-01`, misma condición que ADR-024 y ADR-026; (b) el
  effort `medium` es una desviación del pareo «al effort recomendado» y va al cap. 4;
  (c) las sesiones por sección repiten el armado de datos de prueba y pierden el estado
  entre secciones: una fila que dependía de algo hecho en otra HU tiene que rehacerlo.
- Lo que este ADR **no** decide y quedó propuesto en la sesión del 2026-09-08: ventana de
  compactación común (272k) en las dos familias, subagentes en un modelo más barato,
  segunda pasada muestreada, acotar `piloto-02` a la etapa backend, y correr la suite
  contra el snapshot del paso 1 de `piloto-01` para medir cuánto aportó el ciclo de
  revisión.
