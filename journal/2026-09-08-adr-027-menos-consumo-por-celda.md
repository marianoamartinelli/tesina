# 2026-09-08 (segunda sesión) — Qué costó piloto-01 y qué cambia para gastar menos (ADR-027)

- **Hito:** H6, después de `piloto-01`. Sesión de Claude Code pedida por el tesista para
  proponer cómo bajar el consumo de las corridas; terminó en decisiones suyas y en su
  implementación. Registro estructural en
  [ADR-027](../decisiones/ADR-027-revisor-como-subagente-effort-medium-y-evaluacion-por-sesiones.md);
  protocolo **v1.8**.

## Qué se midió

Sobre los JSONL de `piloto-01` (USD 704,07 de equivalente API, 4 951 llamadas a la API):

- **65 % del costo son lecturas de caché**, 18 % salida con thinking, 16 % escrituras de
  caché. El contexto medio por llamada fue 186k tokens; el agente principal del backend
  llegó a 955k sin compactar nunca.
- **El ciclo de revisión costó más que la implementación inicial:** pasos 2+3 (revisor +
  correctivo) USD 376, paso 1 USD 328.
- **Los subagentes son casi la mitad del lado de entrada** (USD 281 de 575): 6 a 8 por
  paso, lanzados a la vez, con contextos de hasta 400k. En los tres pasos partieron el
  trabajo por épica o por HU.
- **Palancas simuladas y descartadas:** tope de contexto en 200k ahorraría a lo sumo USD 120
  (17 %) y en 300k USD 61; TTL de caché de 1 h a 5 min, ≤ USD 15; entrada sin caché USD 0,1
  (recortar prompts no rinde); RAG 47 consultas. El paso cortado por rate limit costó USD
  20,2 tirados.
- **Evaluador:** en una pasada 1 completa, las rúbricas web y mobile consumen 118M de 138M
  de tokens cacheados leídos (85 %); el contexto de cada sesión crece lineal hasta 386k
  (web) y 374k (mobile) y compacta una vez. Las 5 sesiones muertas del 402 y del token
  vencido quemaron 1,30M de entrada, 11,1M de caché y 94k de salida.

Scripts de la sesión (por paso, por tipo de token, main/subagente, simulación de tope de
contexto, listado de subagentes) quedaron en el scratchpad; la lógica reutilizable es la
de `analisis/tablas.py`.

## Decisiones del tesista (ADR-027)

1. **Un solo rol de sesión por etapa, `orquestador`**, que no implementa ni revisa: divide
   la etapa en alcances y por cada uno lanza implementador → revisor (mismo alcance) →
   pase correctivo como subagentes, con **no más de 3 en simultáneo**. Las reglas de cada
   subagente van como bloques en el mismo prompt, copiados textuales en cada consigna.
   Revisiones en `.pipeline/revisiones/<etapa>/<alcance>.md`, índice en
   `.pipeline/revision-<etapa>.md`, un commit por subagente.
2. **`effort medium`** para agente y subagentes en las 4 celdas.
3. **Evaluador en `effort medium`**, rúbricas web y mobile en **sesiones serializadas por
   sección** de la rúbrica (6 HU + escenario de integración en web; 6 HU en mobile), y
   **gasto del evaluador contabilizado**: costo nativo del CLI y equivalente a precio de
   lista de `grok-4.6`.

Propuestas que quedaron sin decidir: ventana de compactación común (272k) en las dos
familias, subagentes en un modelo más barato, segunda pasada muestreada, acotar
`piloto-02` a backend, y correr la suite contra el snapshot del paso 1 de `piloto-01` para
medir cuánto aportó el ciclo de revisión.

## Qué cambió en el repo

- `pipeline/comun/prompts/roles/orquestador.md` (nuevo); `implementador.md` y
  `revisor.md` pasan a `prompts/prepiloto/roles/` para que las configs de las pre-pilotos
  sigan cargando (mismos hashes que en los JSONL). `etapas.yaml`: un rol, un paso,
  `directorios` que el núcleo crea antes de invocar. `nucleo.py`, los dos `orquestar.py`
  y `verificar_paridad.py` (effort, secuencia, frases del orquestador, instrucción de la
  herramienta de estándares en las dos consignas): **146 chequeos, exit 0**; dry-run de las
  4 oficiales y de `piloto-02` en las 3 etapas, y de `pre-piloto-2a`, en verde.
- Configs oficiales y `piloto-02` en `medium`; `piloto-01` y las pre-pilotos quedan como
  corrieron.
- `evaluacion/runtime_evaluador.py`: `EFFORT = "medium"`; tarifas y cálculo de costo por
  request. `agente-instrumentos/correr.py`: rúbricas web y mobile en sesiones por sección
  (web 6 HU + escenario de integración = 7 sesiones, 79 filas; mobile 6 sesiones, 94
  filas), cada una con `rubrica.md` recortado a su sección, JSONL propio y una nota de
  alcance en el mensaje; el runner ensambla `pasada-N/` y valida filas y orden; flag
  `--sesion-unica` para el comportamiento anterior. El runner fija además la contraseña de
  los usuarios de prueba (`Eval-2026!`), porque la rúbrica dice «password conocida» sin
  fijarla y varias sesiones sobre el mismo backend la necesitan igual. `analisis/tablas.py`:
  varias sesiones por pasada y costos en §6. Verificado sin lanzar Grok: dry-run de web y
  mobile sobre el satélite congelado; ensamblado probado partiendo la pasada 1 real de web
  en 7 secciones, con resultado byte-idéntico al original; `tablas.py` sobre piloto-01
  reproduce los minutos y tokens ya publicados.
- **Hallazgo del subagente:** el evento `end` de Grok Build trae `total_cost_usd` nativo.
  Ajustado sobre 34 sesiones sale una tarifa exacta de 0,34 / 0,085 / 1,02 USD/M (el 17 %
  del precio de lista), doble desde 200k de prompt. Por eso §6 lleva dos cifras: nativa y a
  lista. Lo corrido de piloto-01: **USD 26,60 nativos / 156,55 a lista**; las rúbricas son
  el 73 %. La pasada 1 del rol revisor declara `usage_is_incomplete`, así que su costo se
  estima y queda marcado.
- `evaluacion/protocolo.md` v1.8; ADR-027 e índice; `pipeline/README.md`,
  `evaluacion/rubricas/README.md`, `runs/plantillas/manifest.template.yaml`, `README.md`.

## Cierre de la sesión (noche)

- **Grok:** el tesista renovó `grok login`; una invocación mínima con `--reasoning-effort
  medium` respondió con exit 0 (USD 0,0022 nativos): el valor queda verificado. Sobre la
  «sesión corta»: el token de acceso dura 6 h pero el CLI lo renueva solo con el refresh
  token, que dura mucho más (el del 07-09 renovó 26 h después). Lo que mataba las sesiones
  era la copia de credenciales en sólo lectura del runner, que nunca devolvía el token
  renovado al host, más el `grok login` nuevo que invalidó el refresh token viejo (H3-07).
  `runtime_evaluador.py` ahora copia las credenciales escribibles, hace una invocación
  mínima antes de cada sesión (falla en segundos si no hay sesión o saldo) y devuelve al
  host el token renovado al terminar, también si la sesión se aborta.
- **Rúbrica del rol revisor re-pre-registrada como v2.0** (briefing v1.1), contra
  revisiones por alcance, índice por etapa e historia de commits. El runner exporta por
  etapa `historial/<etapa>.csv` (mensajes sin trailers ni menciones a proveedor) y un
  snapshot por commit sin `.git`; el censo gana la columna `archivo` y las discrepancias
  se casan por clave (etapa, archivo, punto), reproduciendo las 11 de 117 de piloto-01.
  Dry-run sobre piloto-01: 60 commits, 178 MB, 6,5 s. `piloto-01` se codeó con v1.1 y no
  es comparable con v2.0.
- **piloto-01 descartada** por decisión del tesista: no se completan las pasadas 2 de las
  rúbricas; lo corrido queda como dato. Contenedores `sut-p1`, `web-p1`, `metro-p1` y
  `anvil-ref-wb2` detenidos, no borrados; el emulador sigue arriba.

## Pendientes

- Elegir la celda de la corrida nueva con el pipeline de ADR-027: A con RAG (comparable
  con piloto-01) o B con RAG (`piloto-02`, Codex con la spec completa por primera vez).
  Propuesto: A con RAG.
- Decidir el resto de las propuestas sin decidir (compactación común, subagentes en un
  modelo más barato, segunda pasada muestreada).

## Observaciones para el meta-análisis

- El tesista rechazó la primera respuesta por ilegible («no se entiende un carajo como
  redactas») y aceptó la versión corta: pidió ese tono para toda comunicación y esconder
  la burocracia del proyecto al lector. Quedó como regla de sesión.
- La estructura de costo de un agente de coding con contexto de 1M es contexto × llamadas:
  el 65 % se va en releer lo ya leído. Ninguna palanca de prompt lo toca; las que sí son
  cuántas llamadas hace (effort), cuánto contexto arrastra (compactación, subagentes
  chicos) y cuántas veces se relee la etapa entera (el revisor de etapa completa).
- Los subagentes de `piloto-01` partieron el trabajo por épica/HU sin que nadie se lo
  pidiera: el orquestador nuevo formaliza lo que el modelo ya hacía y le agrega el revisor
  pegado a cada alcance y el tope de concurrencia.
