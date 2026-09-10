# Pipeline — orquestación de los CLI de agentes

Código y configuración de los dos harnesses del experimento factorial 2×2 (hito H4,
reescrito en la ventana H6). La arquitectura la fijan
[ADR-009](../decisiones/ADR-009-harnesses-como-cli-y-orquestador-de-roles.md) y
[ADR-010](../decisiones/ADR-010-delegacion-contexto-y-evaluador.md), ambos Aceptados,
que reemplazan a [ADR-005](../decisiones/ADR-005-arquitectura-pipeline-y-model-ids.md):

- **Harness A:** Claude Code CLI (`claude -p`), modelo `claude-opus-5`.
- **Harness B:** Codex CLI (`codex exec`), modelo `gpt-5.6-sol`.
- **Effort `medium`** en las 4 celdas (ADR-027; hasta piloto-01, `xhigh`); los defaults
  de cada CLI no coinciden.

> Ninguno de los dos orquestadores se ejecutó todavía contra los CLI de verdad: lo
> validado hasta hoy son los dry-runs de las 6 configs en las 3 etapas, la paridad
> mecánica, las verificaciones de flags contra `claude --help` / `codex exec --help` /
> `codex debug prompt-input` de las versiones instaladas (2.1.233 y 0.146.0), el
> servidor MCP hablado a mano por stdio, y el **bucle de ejecución completo corrido
> contra un CLI simulado** (un script que emite el stream JSON esperado): eso ejercita
> el registro del JSONL, la atribución a subagentes, el handoff bajo `.pipeline/` y el
> corte por código de salida ≠ 0, sin gastar suscripción. Lo que queda es el
> comportamiento de los CLI reales; la corrida piloto es esa validación (ver
> "Pendiente para la piloto").

## Arquitectura

```
pipeline/
├── comun/                      # TODO lo compartido entre celdas (la paridad vive acá)
│   ├── etapas.yaml             # etapas, roles, secuencia y config RAG (única fuente)
│   ├── prompts/                # prompt de sistema + uno por etapa (verbatim)
│   │   └── roles/              # orquestador.md (con las consignas de implementador y revisor)
│   ├── rag/indice.py           # índice BM25 determinista sobre el corpus (con tests)
│   ├── rag/servidor_mcp.py     # servidor MCP stdio que expone el índice
│   └── nucleo.py               # config, prompts, pasos, bucle de ejecución, log JSONL
├── harness_a/orquestar.py      # arma la línea de comandos de `claude -p`
├── harness_b/orquestar.py      # arma la línea de comandos de `codex exec`
├── config/<celda>.yaml         # una config declarativa por celda
├── verificar_paridad.py        # chequeo mecánico (correr antes de cada corrida)
├── crear-repo-satelite.sh      # repo satélite limpio con la spec pinneada (protocolo §3)
├── lanzar-etapa.sh             # lanza una etapa con nohup, desacoplada de la terminal (H4-02)
├── requirements.txt            # dependencias Python pinneadas (los CLI van aparte)
├── harness_a/correr.py         # pipeline SDK anterior — no se borra (ver abajo)
└── harness_b/correr.py         # ídem
```

**Paridad estructural:** ningún `orquestar.py` define prompts, etapas, parámetros de
RAG ni lógica de carga propios, y tampoco su propio bucle de ejecución: todo eso vive
una sola vez en `comun/` y ambos adaptadores lo consumen vía `comun/nucleo.py`. Lo
único que aporta cada orquestador es `construir_comando` —la traducción a la línea de
comandos de su proveedor—; quién lanza el proceso, escribe el prompt por stdin, lee el
stream, crea `.pipeline/` y registra el JSONL es `nucleo.correr_etapa` /
`nucleo.ejecutar_paso`, idéntico para las dos familias. El stack agéntico que corre
adentro es el nativo de cada CLI (ADR-009, Decisión 1).

## Los dos orquestadores

Cada invocación de rol es una **sesión fresca** del CLI (no se usa `--resume` ni
`codex exec resume`): el estado compartido entre pasos es el repo satélite y el
handoff son archivos bajo `.pipeline/` pasados por puntero en el prompt.

| Aspecto | Harness A (`claude -p`) | Harness B (`codex exec`) |
|---|---|---|
| Modo headless | `-p --output-format stream-json --verbose` | `exec --json` |
| Modelo / effort | `--model` / `--effort medium` | `-m` / `-c model_reasoning_effort="medium"` |
| Prompt propio | `--append-system-prompt` (appendea) | `-c developer_instructions=…` (prependea) |
| Prompt del paso | por stdin | por stdin (`-` como prompt) |
| Aislamiento del host | `--setting-sources ""` + `--strict-mcp-config` | `--ignore-user-config` |
| ADR-008 (recuperación web) | `--disallowed-tools WebSearch,WebFetch` | `-c web_search="disabled"` + `--disable apps browser_use computer_use` |
| RAG (sólo celdas con RAG) | `--mcp-config <archivo>`; la herramienta es un `tool_use` directo | `-c mcp_servers.corpus.command/.args`; la herramienta es una función anidada y diferida de `exec`, invisible salvo por `ALL_TOOLS` (ADR-032) |
| Subagentes en el log | `--forward-subagent-text` | eventos de thread (mapeo sin verificar) |
| Contexto | ventana efectiva 1 000 000 | `-c model_context_window=1000000` (ADR-010 D2) |
| Confinamiento | `--dangerously-skip-permissions` (sin sandbox del SO) | `--dangerously-bypass-approvals-and-sandbox` (ADR-019) |
| cwd / workspace | `cwd` del proceso = repo satélite | ídem, más `-C <repo>` |
| Variables de entorno del contenedor (`contenedor.ENTORNO`) | `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`: sin ella, `-p` mata a los subagentes que sigan corriendo 600 s después del último turno y sale con 0 (H4-01, piloto-02a) | `CODEX_HOME=/home/agente/.codex` (dónde están `auth.json` y `sessions/`); `codex exec` espera a sus threads sin variable |

Detalles que no son obvios y están verificados en las versiones instaladas:

- **El sandbox nativo de Codex no funciona dentro del contenedor.** Con
  `-s workspace-write`, Codex confina cada comando con el `bwrap` embebido, y bubblewrap
  no puede crear user namespaces bajo el seccomp por default de Docker: **todo** comando
  del modelo falla con `bwrap: No permissions to create a new namespace` y el turno
  completa igual, o sea que la corrida se degrada en silencio. Medido en la pre-piloto;
  `-s danger-full-access` no lo cambia. [ADR-019](../decisiones/ADR-019-confinamiento-por-contenedor-en-ambas-familias.md)
  lo resuelve dejando el confinamiento en manos del contenedor en las dos familias, que
  es lo que ADR-015 ya había fijado. Con eso, el riesgo de red del ítem 2 de la checklist
  H6 (`«Network access is restricted»`) queda sin objeto.

- **La recuperación web de B no estaba desactivada.** ADR-009 D5 asumía que Codex la
  trae apagada por default; medido el 2026-08-17 sobre 0.146.0 es falso. `web_search`
  es una clave de config de tipo string (`disabled|cached|indexed|live`) cuyo default
  no es `disabled`: sin pasar `--search`, una corrida registró dos items `web_search`
  contra GitHub. Y `codex features list` con `CODEX_HOME` limpio da `apps`,
  `browser_use` y `computer_use` en `true`; `apps` expone el servidor MCP `codex_apps`
  con conectores de la cuenta, que en esa corrida devolvieron el perfil de GitHub del
  tesista y su lista de repos. `--ignore-user-config` no apaga nada de eso. Hacen falta
  las dos cosas: con los `--disable` solos, las búsquedas web siguen. Restringe
  herramientas, no red: un agente con shell y red puede recuperar igual, y eso vale
  también para A.

- **En B la herramienta del RAG no está a la vista del modelo.** Con `gpt-5.6-sol`
  (`tool_mode: code_mode_only` en el catálogo de 0.146.0 y de 0.153.4) el modelo recibe
  `exec` (JavaScript), `wait`, `request_user_input` y `collaboration`; las MCP se llaman
  como `tools.mcp__corpus__consultar_corpus(...)` dentro de `exec` y, por diferidas, no
  figuran ni en la descripción de `exec`: sólo aparecen filtrando `ALL_TOOLS`. Verificado
  el 2026-09-09 capturando el request con un proveedor falso local (`codex debug
  prompt-input` no muestra herramientas); ningún flag ni `-c` lo cambia, y reemplazar el
  catálogo (`-c model_catalog_json`) saca a B del code mode pero deja la MCP detrás de
  `tool_search`. Detalle y decisión en
  [ADR-032](../decisiones/ADR-032-rag-de-primer-nivel-en-el-harness-b.md). Desde ese ADR,
  el evento `fin` (y `corte`) del JSONL lleva `consultas_rag` y `arranques_servidor_rag`,
  leídos del `-rag.jsonl`, y el orquestador avisa por stdout si una celda con RAG cierra
  con 0 consultas, sin cortar.

- `--verbose` **no es opcional** en A: el CLI rechaza `--print` con
  `--output-format=stream-json` sin él.
- `--permission-mode bypassPermissions` requiere que la sesión se haya lanzado con
  `--dangerously-skip-permissions`, así que se usa directamente ese flag.
- `--disallowed-tools` y `--mcp-config` son variádicos: se les pasa **un solo valor**
  (lista separada por comas en el primero) para que no se traguen los flags
  siguientes.
- En B, el lado derecho de `-c clave=valor` se parsea como TOML: el orquestador lo
  serializa con `json.dumps`, que produce TOML válido para strings, listas y enteros,
  en vez de depender del fallback a literal crudo.
- `codex debug prompt-input` con los `-c` que arma el orquestador muestra el prompt
  compuesto (sistema + rol) como **primer** `input_text` del mensaje `developer`, y
  el resto del scaffolding nativo intacto.

## Cómo correr una etapa

```bash
# verificar paridad ANTES de cada corrida (protocolo §2)
.venv/bin/python pipeline/verificar_paridad.py

# lanzar una etapa de una celda, desacoplada de la terminal (protocolo §3 paso 3)
pipeline/lanzar-etapa.sh a-con-rag backend
pipeline/lanzar-etapa.sh b-con-rag backend
pipeline/lanzar-etapa.sh a-con-rag backend --desde-paso 1     # continuación (§5.8)
```

- **`lanzar-etapa.sh <celda> <etapa> [--desde-paso N] [--repo <ruta>]`** es la única
  forma de correr una etapa real. Lee `harness:` de `config/<celda>.yaml` y arranca el
  orquestador de esa familia con `nohup`, stdin cerrado y sin control de la terminal;
  stdout/stderr van a `<repo>/../logs/orquestador-<etapa>-<timestamp>.out` y el PID
  al `.pid` vecino (`tail -f` para seguirlo, `kill $(cat …pid)` para detenerlo). El
  repo por defecto es `$TESINA_RUNS/<celda>/tesina-run-<celda>` (`TESINA_RUNS`:
  `~/Desktop/projects/tesina-runs`), el layout de `crear-repo-satelite.sh`. Motivo
  (H4-02, piloto-02): la sesión de Claude Code que operaba la corrida mató a los dos
  orquestadores como procesos en segundo plano suyos, por «memoria baja» del host, y
  los contenedores `--rm` murieron con ellos. Desde una sesión de agente se invoca en
  una llamada en primer plano (vuelve al instante), nunca con `run_in_background`.
- El orquestador de Python no cambia y sigue siendo invocable a mano
  (`.venv/bin/python pipeline/harness_a/orquestar.py --config … --repo … --etapa …`),
  que es lo que hace el script. El contrato de CLI es idéntico en ambos:
  `--config <celda>.yaml --repo <repo-satelite> --etapa backend|web|mobile`, más
  `--desde-paso N` y `--dry-run`. Cada orquestador rechaza configs del harness ajeno.
- **Una invocación por etapa** (rol `orquestador`), definida en `comun/etapas.yaml`
  (ADR-027; hasta piloto-01 eran tres: implementador → revisor → implementador). Adentro,
  el agente reparte la etapa en alcances y por cada uno lanza implementador → revisor →
  pase correctivo como subagentes, con no más de 3 en simultáneo. El avance a la etapa
  siguiente lo decide el operador según el smoke-check del protocolo, no el orquestador.
- **Todo corre en contenedores** (ADR-015): el orquestador corre en el host, pero la
  invocación al CLI va envuelta en `docker run`. La envoltura la arma
  `comun/contenedor.py` **una sola vez para las dos familias**, así que montajes, red,
  usuario y workdir son idénticos por construcción y sólo difieren la imagen y el comando
  del CLI. Requiere las tres imágenes construidas desde `contenedores/` con el tag de
  `contenedor.TAG`.
  Se montan: el repo satélite en `/repo`, el directorio de logs (el servidor MCP del RAG
  corre **adentro** y escribe su JSONL ahí), y —sólo en celdas con RAG— `comun/` y el
  corpus, read-only. **`evaluacion/` nunca se monta**: la no-exposición del holdout la
  sostiene el mecanismo, no el procedimiento.
  El contenedor corre en la **red de la celda** (`--network red-<celda>`), donde el
  anvil `anvil-<celda>` lleva el alias `host.docker.internal`: la URL que fija el prompt
  (`http://host.docker.internal:8545`) resuelve a la cadena propia de la celda y no al
  host. Antes de cada paso el núcleo verifica que ese anvil esté corriendo en esa red
  (`contenedor.verificar_cadena`) y corta si no. Sin `--add-host`: con él `/etc/hosts`
  gana al alias y el nombre vuelve al host (medido el 2026-09-09).
- Credenciales (suscripción, no API keys), por mecanismos distintos según la familia
  —**asimetría de plataforma**, ADR-017—: **A** por `CLAUDE_CODE_OAUTH_TOKEN` en
  `contenedores/.env`, que el orquestador pasa con `--env-file` a las 4 celdas; el token
  lo genera `claude setup-token`. **B** por bind-mount read-only de `~/.codex/auth.json`
  (ADR-015 D3), que sí es un archivo vigente. En macOS la credencial viva de Claude Code
  está en el Keychain, que un contenedor no puede leer: montar el archivo da
  `Not logged in`. `.env.example` es la plantilla versionada; el `.env` real no se
  commitea.
- **Registro**: cada etapa escribe
  `<repo-satelite>/../logs/<celda>-<etapa>-<timestamp>.jsonl`, un evento por línea con
  flush inmediato: `inicio` (modelo, effort, versión del CLI, SHA-256 de los prompts,
  config RAG), `paso_inicio`/`paso_fin` por invocación, un `evento_cli` por cada línea
  del stream del CLI —payload completo y verbatim, más el tipo y la atribución a
  subagente— y `fin`. Las consultas RAG las escribe el servidor MCP en un archivo
  aparte, con sufijo `-rag.jsonl`, porque corre como proceso hijo del CLI; el stderr
  de cada invocación va a su propio `-stderr-paso<N>.txt` (a un archivo y no a un
  pipe, para que una etapa larga no trabe al CLI llenando el buffer).
- **Snapshot por invocación de rol**: al cerrar cada paso —haya terminado bien o
  cortado— el núcleo copia el repo satélite a
  `<...>-snapshots/paso<N>-<rol>/`, al lado del JSONL, excluyendo `.git`,
  `node_modules`, `dist`, `build` y `.expo`, y registra el evento `snapshot`. Es la
  evidencia primaria del eje `veracidad` de `evaluacion/rubricas/rol-revisor.md`
  (su precondición 2 admite «commit, tag o copia que deja el orquestador»); se copia
  en vez de commitear para no escribir en el historial del repo generado, que es
  dato del experimento. Un fallo de la copia se registra y no corta la etapa.
- Si un paso termina con código ≠ 0, el orquestador registra `corte` y no sigue: una
  falla del CLI es una intervención del operador (protocolo §5), no algo que el
  orquestador decida.

### Dry-run (sin invocar a ningún CLI)

```bash
.venv/bin/python pipeline/harness_a/orquestar.py --config pipeline/config/a-con-rag.yaml \
    --repo /tmp/repo-prueba --etapa backend --dry-run
```

Carga config + etapas + prompts + índice RAG e imprime qué ejecutaría: modelo, effort,
prompts con hash, secuencia de pasos con sus archivos de handoff, comando del servidor
MCP y la línea de comandos completa de cada invocación. Verificado para las 6 configs
(4 oficiales + 2 de piloto) en las 3 etapas.

### Smoke check del backend (entorno on-chain)

El criterio de avance de la etapa backend (`etapas.yaml`) es que el backend levante y
responda el health-check que su README documenta. La spec exige verificar
`eth_chainId == 11155111` al iniciar (`spec/07-depositos-on-chain/README.md`): con el
nodo caído aplica **reintentos con backoff** (el proceso puede llegar a servir HTTP
igual), pero un `chainId` distinto ⇒ **terminación con error**. La cadena de la celda
se levanta **antes de la primera etapa** (si no está, el orquestador registra
`error_orquestador` en el primer paso y sale) y es la misma para el smoke:

```bash
evaluacion/suite-at/entorno/levantar-cadena.sh <celda> <puerto>   # anvil-<celda> en red-<celda>, USDC-mock en el bloque 1
```

El operador configura el SUT según el README del repo satélite con esos valores: URL RPC
`http://host.docker.internal:8545` (desde el host, `http://127.0.0.1:<puerto>`), la
dirección del USDC-mock y el bloque de inicio de `entorno-<celda>.env`. La cadena es
**propia de la celda y de la fase** (contrato: `evaluacion/suite-at/entorno/README.md`
§"Reglas de aislamiento"): dos celdas en paralelo no comparten nada, y la de generación
se destruye (`--destruir`) al congelar el repo; la evaluación levanta otra. Usar el
entorno durante la generación **no expone la suite de ATs** — los tests del holdout
nunca entran al repo satélite ni al contexto del agente.

### Monitoreo de consumo durante la corrida

Con suscripciones, el tope vinculante son los **rate limits** de cada proveedor y no el
`costo_max_usd` del protocolo (ADR-009, Consecuencias). Lo que hay para vigilar:

- **A** informa costo nativo: `total_cost_usd` y `modelUsage` viajan en los eventos del
  `stream-json` y quedan verbatim en el JSONL.
- **B** informa tokens (`turn.completed`) pero no USD. `nucleo.costo_estimado_usd`
  estima localmente con los precios de lista verificados el 2026-08-16 y re-verificados
  el 2026-09-09, cuando `gpt-5.6-sol` bajó a 4,00 / 0,40 / 20,00 USD por millón
  ([`runs/piloto-01/precio-gpt-5-6-sol.md`](../runs/piloto-01/precio-gpt-5-6-sol.md) §6),
  pero **hoy el orquestador no lo llama**: se computa sobre
  los `evento_cli` ya registrados en el JSONL, por fuera del bucle de ejecución. El
  cableado en vivo espera a que la piloto pinnee los nombres exactos de los campos de
  `turn.completed` (ítem 19); inventarlos ahora sería adivinar el esquema.
  La estimación se hace **por request y se acumula**, nunca sobre el total de la etapa:
  arriba de 272 000 tokens de input OpenAI factura el request *completo* al doble de
  entrada y 1,5x de salida, y con `model_context_window` en 1 000 000 (ADR-010 D2)
  cruzar ese umbral es esperable, no un borde. Un modelo sin precio verificado se
  registra con el motivo en vez de un número, y el estimador devuelve `(None, motivo)`.
- La entrada **cacheada** se cobra a su tarifa (0,40 USD/M en el tramo corto, 0,80 en el
  largo; `entrada_cacheada` en `PRECIOS_USD_POR_MTOK`, cargada el 2026-09-09 por H4-04).
  En piloto-02b, 60,6 M de los 61,1 M tokens de entrada del thread principal fueron
  cacheados: cobrarlos como frescos daba USD 307,61 de piso. La escritura de caché no
  se estima aparte.
- La verdad final, en ambos casos, son los dashboards de cada proveedor.

## Roles y handoff

`comun/etapas.yaml` define un solo rol de sesión y una secuencia de un paso, idénticos
para las 3 etapas y las 4 celdas (ADR-027):

| Paso | Rol | Entrada | Salida |
|---|---|---|---|
| 1 | orquestador | prompt de etapa + spec | código en el repo satélite, `.pipeline/revisiones/<etapa>/<alcance>.md` por alcance y el índice `.pipeline/revision-<etapa>.md` |

El orquestador no implementa ni revisa: divide la etapa en alcances y por cada uno lanza
tres subagentes, implementador → revisor (mismo alcance) → implementador correctivo si la
revisión trajo puntos, con no más de 3 subagentes en simultáneo. Las reglas de cada
subagente son dos bloques dentro de `roles/orquestador.md` que el agente copia textuales
en cada consigna, porque un subagente no ve el prompt de sistema de la sesión. Commitea
después de cada subagente, nombrando alcance y paso: esa historia es la evidencia del
estado del repo al momento de cada revisión. Hasta piloto-01 (ADR-009 D4 / ADR-010 D1)
eran tres sesiones por etapa; el cambio está medido en `runs/piloto-01/`: el revisor y el
pase correctivo costaron más que la implementación inicial y los subagentes casi la mitad
del total.

El prompt de rol se compone con el de sistema (`nucleo.sistema_compuesto`) y se inyecta
por el mecanismo de cada CLI; el prompt de etapa va como mensaje del usuario. El texto es
vendor-neutral y byte-idéntico entre celdas: la delegación la ejecuta cada CLI con su
maquinaria nativa, el orquestador de Python no llama `Task` ni `spawn_agent`.

El handoff son archivos bajo `.pipeline/` del repo satélite, pasados **por puntero**
(ruta) y no pegando su contenido. Los directorios (`.pipeline/` y
`.pipeline/revisiones/<etapa>/`) los crea `nucleo.ejecutar_paso` antes de la invocación,
idénticos en las 4 celdas. No se usan archivos de carga automática (`AGENTS.md`,
`CLAUDE.md`): Codex carga `AGENTS.md` del workspace y Claude Code no, lo que inyectaría
contexto de forma asimétrica. Si una etapa se corta y se relanza (`--desde-paso 1`), el
orquestador encuentra los commits y las revisiones ya hechas y sigue desde ahí: el prompt
lo prevé.

## El conmutador RAG

En celdas con `rag: true`, ambos orquestadores lanzan **el mismo** servidor MCP stdio
(`comun/rag/servidor_mcp.py`, nombre `corpus`), con el mismo comando construido por
`nucleo.comando_servidor_rag`: una sola implementación de la herramienta
`consultar_corpus` para las dos familias (ADR-009, Decisión 2). El nombre, la
descripción, el corpus y el `k` salen de `comun/etapas.yaml`; el algoritmo (BM25 puro,
k1=1.5, b=0.75, k=6 sobre los 9 documentos congelados en H3) no cambió respecto de
ADR-005. Los prompts **no mencionan la herramienta**: su disponibilidad es la única
diferencia entre celdas con y sin RAG. En celdas con `rag: false` el servidor no se
lanza y el índice ni se construye.

Cada consulta queda registrada con su celda, etapa, rol y número de paso en el archivo
`-rag.jsonl` de la corrida.

## Qué garantiza `verificar_paridad.py`

Corre **146 chequeos** (al 2026-09-08) y sale con código ≠ 0 si falla cualquiera:

1. Las 4 configs oficiales tienen exactamente los campos
   `{celda, harness, modelo, effort, rag, etapas}` y **sólo difieren** en los factores
   (`celda`, `harness`, `modelo`, `rag`).
2. Los pares (harness, modelo) son exactamente los de ADR-009 Decisión 3
   (`a`/`claude-opus-5`, `b`/`gpt-5.6-sol`), el `effort` es `medium` en las 4 (ADR-027)
   y cada harness tiene una celda con RAG y una sin.
3. Las 4 configs resuelven al **mismo** `etapas.yaml`, cuya secuencia es un único paso
   `orquestador` por etapa, y los 5 prompts que referencia (sistema, 3 etapas, 1 rol)
   existen y no están vacíos.
4. Los prompts que el CLI recibiría —sistema, etapa y rol, ya compuestos por el mismo
   código que usan los orquestadores— son **byte-idénticos** entre las 4 celdas en las
   3 etapas.
5. El prompt del orquestador trae la secuencia por alcance, el tope de 3 subagentes en
   simultáneo y los dos bloques de consigna con la instrucción condicional de la
   herramienta de estándares (ADR-027 / ADR-025), y ningún prompt nombra herramientas o
   productos de un proveedor ni menciona el RAG.
6. El RAG es un único servidor MCP con la misma config y el mismo comando en las dos
   familias, y ni ese comando ni el bucle de ejecución de los pasos se reimplementan
   en un orquestador (ninguno de los dos contiene un `Popen` propio); las celdas sin
   RAG no registran la herramienta.
7. Los parámetros BM25 de `etapas.yaml` coinciden con las constantes de
   `comun/rag/indice.py`.
8. Los SHA-256 de `corpus/documentos/*` coinciden con el manifest congelado de H3
   (`corpus/manifest.md`), sin archivos de más ni de menos.
9. La restricción de recuperación web está en la **línea de comandos efectiva** de las
   dos familias: `--disallowed-tools WebSearch,WebFetch` en A; `web_search=disabled`,
   `--disable apps/browser_use/computer_use` y ausencia de `--search` en B (ADR-014
   Decisión 2). Se chequea el comando que arma cada orquestador, no su fuente: un grep
   pasaría igual con un flag escrito que nunca llega al comando.
10. Toda invocación va envuelta en `docker run --rm -i` (ADR-015); los montajes de A y B
    difieren **sólo** en el `auth.json` de B; las 4 celdas apuntan al mismo `--env-file`
    de credenciales (ADR-017); no se monta el holdout (`evaluacion/`) ni `pipeline/`
    entero; las 4 celdas usan el mismo tag de imagen; y ambas capas (`Dockerfile.a`,
    `Dockerfile.b`) parten de la misma base.

Estado al 2026-08-23: los 117 chequeos pasan. El camino negativo se probó sobre copias
del repo con seis adulteraciones (model ID viejo, `effort` distinto en una celda, prompt
de rol sin la instrucción de delegación, prompt de rol nombrando un proveedor y la
herramienta RAG, un documento del corpus modificado, y un orquestador con su propio bucle
`Popen`), y los chequeos 9 y 10 con dos más: `web_search` en `live` y un montaje del
holdout agregado a mano. Las ocho dan exit 1 nombrando el chequeo exacto que se rompió.

Los chequeos 9 y 10 son de ADR-014/015 (2026-08-23). Antes de eso el verificador **no
inspeccionaba ninguna línea de comandos**: el traslado de ADR-008 se daba por hecho en las
dos familias sin nada que lo sostuviera, que es cómo un default falso del lado B pasó
inadvertido.

## La corrida pre-piloto (ADR-018)

Antes de `piloto-01` corre una **pre-piloto**: dos celdas descartables —`pre-piloto-a` y
`pre-piloto-b`, una por familia— sobre un **universo reducido** de la spec, para que cada
componente se ejecute al menos una vez antes de gastar una corrida completa depurando
infraestructura. Lo fija [ADR-018](../decisiones/ADR-018-corrida-pre-piloto.md); el
procedimiento y el estado de cada componente están en
[`runs/pre-piloto/`](../runs/pre-piloto/).

Del lado del pipeline son tres archivos y ningún cambio de código:

- `config/pre-piloto-a.yaml` y `config/pre-piloto-b.yaml` — mismos model IDs y `effort`
  que las oficiales, las dos con RAG (el alcance incluye la épica 06, la única que fuerza
  consultas al corpus).
- `comun/etapas-prepiloto.yaml` — idéntico a `comun/etapas.yaml` salvo las tres rutas de
  prompt de etapa; el `diff` que lo comprueba está en su encabezado.
- `comun/prompts/prepiloto/etapa-{1-backend,2-web,3-mobile}.md` — mismo formato que los
  oficiales, con un bloque de alcance que enumera las HU a implementar.

El prompt de sistema, el prompt de rol, la secuencia por etapa, los criterios de avance y
la config del RAG son **los mismos archivos** que usan las celdas oficiales.
`verificar_paridad.py` sigue mirando sólo las 4 oficiales: la pre-piloto no entra a la
paridad y no la altera.

### El repo satélite

```bash
pipeline/crear-repo-satelite.sh <id-corrida> <destino> [tag-de-spec]
```

Extrae `spec/` del tag (`spec-v1.3` por default) con `git archive` —ni el historial ni el
resto del árbol de la tesina llegan al agente—, le hace `git init` y commitea el estado
inicial. Imprime el commit del tag y el del satélite, los dos campos que el manifest
necesita antes de que el agente ejecute nada (§2 `spec.commit`, §4 `repo.commit_inicial`).

Fija también el layout que el orquestador da por supuesto, porque el JSONL se escribe en
`<repo>/../logs/`:

```
<destino>/
  tesina-run-<id>/   repo satélite
  logs/              lo crea el orquestador en la primera etapa
```

## Pendiente para la piloto (H6)

Lo que **no** se puede validar sin ejecutar los CLI de verdad. Los ítems numerados son
de [`runs/piloto-01/checklist-h6.md`](../runs/piloto-01/checklist-h6.md):

- **Ejecución real end-to-end** de ambos orquestadores, con `config/piloto-01.yaml` (A)
  y `config/piloto-02.yaml` (B), las dos descartables.
- **Ítem 19 — verificaciones de los CLI:** que `-c developer_instructions=…` llega
  efectivamente al modelo en un `codex exec` real (hoy sólo verificado con el oráculo
  `codex debug prompt-input`), y qué hace cada CLI ante un rate limit a mitad de etapa.
- **Ítem 20 — precio por token de `gpt-5.6-sol`: ratificado el 2026-08-23**, cargado en
  `nucleo.PRECIOS_USD_POR_MTOK` con decisión de tramo por request; la tarifa de entrada
  cacheada se cargó el 2026-09-09 (H4-04) y ese mismo día la tabla se re-verificó contra
  la página de OpenAI (bajó a 4,00 / 0,40 / 20,00). Lo que la piloto valida es la
  estimación contra el dashboard de billing (ítem 2), no el precio de lista.
- **Ítem 22 — compactación de B con historia larga:** el efecto de
  `model_context_window=1000000` no está verificado; hay que correr una etapa cuya
  historia supere los ≈258 400 tokens y registrar si compacta.
- **Ítem 23 — techo de 1 048 576 caracteres por input en Codex:** si un revisor produce
  una revisión enorme, el pase correctivo puede chocar con ese límite. Como el handoff
  se pasa por puntero y no pegado, el riesgo es que el propio CLI lo lea entero.
- **Verificado el 2026-08-23 dentro del contenedor** (no queda pendiente): `claude -p`
  autentica con `CLAUDE_CODE_OAUTH_TOKEN` y responde contra `claude-opus-5`; el servidor
  MCP del RAG levanta adentro, indexa el corpus montado y devuelve sus 6 pasajes, con la
  consulta registrada en el JSONL con celda/etapa/rol/paso. Falta la etapa completa, que
  son los ítems 1 y 2.
- **Canal residual de red, demostrado:** con `WebSearch`/`WebFetch` denegadas, se le pidió
  al agente la última versión de Node.js y la obtuvo con `Bash` + `curl` contra
  `nodejs.org`, sin que nadie le sugiriera rodear la restricción. ADR-008 acota la
  recuperación cómoda, no la posible; está en `analisis/amenazas-validez.md` y es el dato
  que alimenta la decisión de allowlist de ADR-015 D4.
- **Ítem 24 — fan-out de la delegación:** medir cuántos subagentes abre cada familia y
  verificar que el JSONL los capture. En A la atribución sale de `parent_tool_use_id`
  con `--forward-subagent-text`; en B el mapeo de los eventos de thread a subagentes
  **no está verificado** y `nucleo.es_de_subagente` devuelve `None`.
- **Red del sandbox de B (NO VERIFICADO):** el orquestador fija `-s workspace-write`, el
  mínimo que permite al implementador escribir en su workspace. En ese modo el propio CLI
  le anuncia al modelo que *"Network access is restricted"* (verificado con
  `codex debug prompt-input -c sandbox_mode=…`), lo que puede impedir instalar
  dependencias (`npm install`, `pip install`). Si la piloto lo confirma, la corrección es
  `-c sandbox_workspace_write.network_access=true` en las dos celdas B.
  La **asimetría de confinamiento ya no aplica**: desde ADR-015 las dos familias corren
  en contenedores. Lo que queda es este anuncio de red dentro del sandbox propio de B,
  que es del CLI y no del contenedor.
- **El repo satélite tiene que ser un repositorio git para B:** `codex exec --help`
  (0.146.0) documenta `--skip-git-repo-check` como *"Allow running Codex outside a Git
  repository"*, o sea que por default hay un chequeo. El orquestador **no** pasa ese
  flag: el repo satélite es un repo git propio por ADR-001, y saltear el chequeo
  ocultaría un error de setup. Confirmar en la piloto que con el repo inicializado no
  hay fricción; A no tiene un requisito equivalente.
- **`--mcp-config` en A (NO VERIFICADO end-to-end):** el archivo que genera el
  orquestador usa la forma `{"mcpServers": {"corpus": {"command", "args"}}}`, pero no
  hay manera de comprobar que el CLI conecta el servidor sin lanzar `claude -p`: los
  subcomandos `claude mcp *` no aceptan `--mcp-config`. El servidor sí está probado por
  stdio de forma independiente.
- **Builds de etapa dentro del contenedor (NO VERIFICADO):** que `npm install`,
  `npx tsc` y `expo export` funcionen adentro de la imagen es parte de lo que la piloto
  valida; ninguna imagen se construyó todavía. También hay que registrar **qué hosts
  toca** cada celda: la red del contenedor queda abierta en la piloto y ese dato decide
  si va una allowlist antes de H7 (ADR-015 D4).
- **Confinamiento del harness A: resuelto por ADR-015.** Sigue corriendo con
  `--dangerously-skip-permissions` —el CLI rechaza `--permission-mode bypassPermissions`
  si la sesión no se lanzó con ese flag— pero ya no importa para la no-exposición del
  holdout: el contenedor no monta `evaluacion/`, así que `Bash` y `Read` no tienen qué
  leer. Antes eso lo sostenía sólo el procedimiento.
- **Ítem 16 — serialización de eventos exóticos:** `nucleo.serializar` degrada a
  `str()` lo que no reconoce; revisar en los logs de la piloto que no se pierda
  información relevante.
- **Granularidad del log:** hoy se registra **cada** línea del stream de cada CLI, con
  el payload completo. Si el volumen resulta impracticable para el meta-análisis, se
  ajusta después de ver los logs de la piloto.

## El pipeline SDK anterior

`harness_a/correr.py` y `harness_b/correr.py` implementan la arquitectura de ADR-005
(Claude Agent SDK / OpenAI Agents SDK). **No se borran hasta que la piloto valide el
reemplazo** (ADR-009, Consecuencias): son el camino de vuelta si la reescritura no
funciona. No comparten código con los orquestadores nuevos salvo `comun/`, así que
quedaron desactualizados respecto de `comun/nucleo.py` (que ya no exporta `MAX_TURNS`
ni `funcion_consultar_corpus`) y **no corren tal como están**; su encabezado lo dice.

`requirements.txt` sí se actualizó: pinnea `mcp==1.28.1` (el servidor MCP del RAG, que
antes entraba como transitiva de `claude-agent-sdk`), PyYAML y pytest, y ya no pinnea
los dos SDK. Los paquetes siguen instalados en el `.venv`, así que el camino de vuelta
no se rompe mientras el venv no se recree.

## Principios de diseño (paridad entre condiciones)

1. **Sólo varían los dos factores:** modelo subyacente y disponibilidad de RAG. Todo lo
   demás —etapas, roles, prompts, herramienta RAG, presupuestos— es equivalente entre
   celdas y auditable en este directorio.
2. **Model IDs y effort pinneados** por ADR-009 Decisión 3; se registran junto con la
   versión exacta de cada CLI en el manifest de cada corrida.
3. **Asimetrías que no se igualan artificialmente** (ADR-009 Decisión 1 y ADR-010): el
   reporte de costo, el confinamiento del shell, el punto de inserción del prompt propio
   y la respuesta de cada familia a la instrucción de delegación. Se declaran como
   limitación en el cap. 4 y se miden en la piloto.
4. **RAG conmutable** por configuración, sin cambiar el resto del pipeline.
5. Todo cambio al pipeline posterior a la corrida piloto y anterior a las oficiales se
   registra en el journal; después de la primera corrida oficial, el pipeline queda
   **congelado** hasta terminar las 4.
