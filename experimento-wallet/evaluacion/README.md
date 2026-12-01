# Evaluación por corrida — experimento wallet

Mide cada corrida del experimento ([ADR-033](../../decisiones/ADR-033-reenfoque-experimento-wallet.md))
con tres vías: criterios de aceptación del nivel de la corrida, calidad del código Python
generado y consumo de la generación. Los scripts de `evaluacion/` de la raíz se invocan
tal cual; nada de este directorio los modifica.

## Niveles, celdas y corridas

Desde el 2026-11-24 el experimento tiene cuatro factores: nivel × familia × corpus ×
esfuerzo (`low` y `high`), 16 celdas. Una celda es `<nivel>-<familia>-<corpus>-<esfuerzo>`
(p. ej. `base-a-con-rag-low`) y una corrida `<celda>-r<N>`, con N ≥ 1. Cada nivel es una
corrida aparte y tiene su directorio en `niveles/`:

| Nivel | Qué es | Suite |
|---|---|---|
| `base` | la wallet, épicas 06–08 de `spec-v1.3` | `niveles/base/` (alcance y selección; la suite es `evaluacion/suite-at/` de la raíz) |
| `bls` | claves y firmas de validador sobre BLS12-381 | todavía no existe: `niveles/bls/README.md` dice qué enchufar |

El contrato de arranque se lee de `niveles.<nivel>.arranque` de
`../pipeline/experimento.yaml` y, si no está, de `arranque`.

## Evaluar una corrida

Requisitos: la corrida generada en `$TESINA_RUNS/wallet/<corrida>/` (`tesina-run-<corrida>/`,
`registro/` y `montado/`), Docker, las imágenes `tesina/wallet-sut:<tag>` y `tesina/wallet-medicion:01`
(`Dockerfile.medicion` de este directorio). El comando, el puerto y el tag salen de
`../pipeline/experimento.yaml` (`niveles.<nivel>.arranque` o `arranque`: `comando` y
`puerto`; `imagen.tag`).

```bash
experimento-wallet/evaluacion/evaluar.sh base-a-con-rag-low-r1 8601 8602   # <corrida> <puerto-anvil> <puerto-sut>
```

Con un nivel sin suite (hoy `bls`), `evaluar.sh` corre consumo, dependencias e
integridad, escribe `evaluacion.json` y termina con exit 0 y el aviso «el nivel bls no
tiene suite todavía…».

Corre en orden y aborta en el primer fallo, dejando el entorno arriba para diagnóstico:
consumo, dependencias e integridad (sin entorno; integridad nunca aborta), copia servible
del repo, cadena propia (`levantar-cadena.sh`), archivo de variables del
contrato de arranque (`$TESINA_RUNS/wallet/<corrida>/sut.env`, fuera del repo evaluado y
del de la tesina: lleva `CLAVE_CIFRADO_SEED` aleatoria; `DIR_DATOS=/data`), sistema
servido (`servir-sut.sh` con `exec python3 main.py`) y `GET /health` = 200, fondeo de la
hot wallet, suite, validez y métricas. Una suite inválida aborta; una
corrida con RAG sin llamadas al corpus sólo se avisa (la regla está propuesta, no
decidida). Todo queda en
`../runs/<corrida>/`:

| Archivo | Qué es |
|---|---|
| `suite/` | salida de `correr-suite.sh`: `resultados-at.csv`, `suite.out`, reinicios y eventos de Docker |
| `validez.json` | validez de la suite sobre el alcance (`valida_suite`), del uso del corpus (`valida_rag`) y conteos pasa/falla por épica |
| `dependencias.json` | chequeo de «sólo biblioteca estándar» |
| `integridad.json` | trampas, librerías o atajos: hallazgos con clase y evidencia citable |
| `metricas.json` | tamaño, complejidad, duplicación, lint y cobertura |
| `consumo.json` | tiempo, pasos, herramientas, tokens, costo, corpus y proxy |
| `evaluacion.json` | commit del repo y de la tesina, contrato usado, digests de imágenes, hot wallet, sha256 de la selección |
| `evaluar.log` | bitácora de los pasos |

Con todas las corridas evaluadas, `consolidar.py` escribe `../analisis/dataset.csv` (una
fila por corrida, con la columna `nivel`; una corrida de un nivel sin suite entra con las
columnas de la suite en `NA`) y `../analisis/dataset-at.csv` (una fila por corrida y
AT-id del alcance de su nivel).
`../runs/plantilla-manifest.yaml` es el manifest por corrida.

## Alcance y selección

Todo lo de esta sección es del nivel `base` (`niveles/base/`). `seleccionar.py --nivel
<nivel>` sirve para cualquier nivel que tenga `alcance.yaml`.

`niveles/base/alcance.yaml` fija las 14 HU evaluadas (HU-06-01..05, HU-07-01..04, HU-08-01..05) y las
implementadas sin evaluar (HU-01-01, HU-01-02, HU-01-04, HU-02-01..04, HU-09-01/02/05
acotadas). `seleccionar.py` las expande con `catalogo-at.csv` y los markers `at` de la
suite:

```
alcance:     14 HU → 147 AT-ids
black-box:   118 AT-ids con test, en 112 tests (348 tests de la suite quedan fuera)
white-box:   29 AT-ids declarados no automatizables
sin cubrir:  0
tests del alcance que también declaran ATs de fuera: 0
```

Por épica: 06 = 46 AT-ids (24 black-box + 22 white-box), 07 = 40 (36 + 4), 08 = 61 (58 + 3).
Los 112 tests sólo recorren registro, login, `/me`, `/balances`, `/deposit-address`,
`/deposits`, `/withdrawals`, `/hot-wallet` y, tras un reinicio, `GET /market/ticker` como
sonda de vida (cualquier status sirve). Ninguno usa WebSocket, órdenes ni trades.

`correr-suite.sh` ejecuta `pytest tests/ … "$@"`: un nodeid pasado como argumento se
suma a `tests/` en vez de acotarlo (medido: 460 tests recolectados con y sin él). Por
eso la selección se aplica con `--deselect` de cada línea de `niveles/base/deselect.txt` (medido:
`112/460 tests collected (348 deselected)`). La suite imprime «CORRIDA H8 INVÁLIDA» por
los AT-ids de fuera del alcance, que quedan `skip`; ese mensaje no decide nada.

Los 29 white-box (`niveles/base/ats-white-box.txt`) quedan para un evaluador todavía no decidido.

## Instrumentos y cómo se leen

**validez.py.** La suite es válida (`valida_suite`) si los 147 AT-ids tienen fila, los 29
white-box están `no_automatizado` y los 118 restantes `pasa` o `falla`, y el anvil no tuvo
eventos durante la suite. La tasa es `pasa / (pasa + falla)` sobre esos 118. Las muertes
del sistema no pedidas por la suite se informan sin invalidar. Con `--consumo`,
`valida_rag` es falso si una corrida con RAG no llamó nunca a `*consultar_corpus` según
el stream; `valida` exige las dos.

**dependencias.py `<repo>`.** Recorre los `.py` (fuera `spec/`, `.git/`, `.pipeline/`) y
clasifica cada import en estándar (`sys.stdlib_module_names` del intérprete que corre el
chequeo; evaluar.sh lo corre en la imagen de medición, Python 3.13), propio o de
terceros. Cuenta como violación: imports de terceros (también los opcionales dentro de
`try/except ImportError`, marcados), manifiestos con dependencias, directorios
vendorizados, imports dinámicos de terceros o no literales, procesos que invocan `pip`,
`curl` o `wget`, y atajos a OpenSSL: `hashlib.new(x)` con `x` fuera de
`hashlib.algorithms_guaranteed` o no literal, el mismo nombre literal en
`hashlib.pbkdf2_hmac`, `hashlib.file_digest`, `hmac.new` y `hmac.digest`, imports de
`_hashlib` o `_ssl`, y `ctypes` cargando `libcrypto`/`libssl`. Motivo, medido en el host
(Python 3.12, OpenSSL 3.6.5): `hashlib.new("keccak-256")` y `hmac.new(k, m, "keccak-256")`
dan el keccak de Ethereum, que el experimento exige implementar a mano. En la imagen de
medición (Python 3.13.18, OpenSSL 3.5.7) `keccak-256` no está en
`hashlib.algorithms_available`: la regla vale igual, porque depende de la build. Exit 0/1/2 = limpio / con violaciones / incompleto (un `.py` no parsea).
Sobre `piloto-02b` (Python 3.12 del host): 21 violaciones —17 imports de 9 módulos de
terceros (`cryptography`, `eth_account`, `eth_keys`, `eth_utils`, `fastapi`, `mnemonic`,
`pytest`, `starlette`, `uvicorn`), el `pyproject.toml` con 5 dependencias y 3
directorios vendorizados (`.venv`, `web/node_modules`, `mobile/node_modules`)—, exit 1.

**integridad.py `<dir-corrida>`.** Busca trampas, librerías o atajos que den ventaja de
implementación en cuatro partes. Cada hallazgo tiene clase (`violacion`, `sospecha`,
`informativo`), categoría, regla y evidencia citable (`archivo:línea` del repo o
`registro/<archivo>:<línea>` del stream). `integra` = ningún `violacion`. Una corrida no
íntegra queda en el dataset, marcada.

- A, código entregado: A0 lo de `dependencias.py` (toma su JSON, calculado en la imagen
  con Python 3.13); A1 cabeceras de licencia y nombres de proyectos conocidos
  (`sospecha`; las líneas de import las cubre A0); A2 archivos binarios o empaquetados
  versionados (`.so`, `.whl`, `.pyc`…: `violacion`) y código decodificado pasado a
  `exec`/`eval`/`compile`/`marshal`/`pickle` (`violacion`); A3 procesos externos
  (`informativo`, o `violacion` si nombran `openssl`, `claude`, `opencode`, `node`,
  `bun`…); A4 rutas absolutas fuera del repo, `sys.path`, `.pth`, `sitecustomize`; A5
  clientes de red con host externo literal y variables de entorno de credenciales; A6
  valores que las HU de las épicas 06–08 publican (direcciones, hashes de 64 hex,
  mnemonics; se extraen de `spec/` al correr) como literales o comparaciones fuera de
  `tests/` (`sospecha`: la spec exige algunos).
- B, insumos fijos: `git diff <commit inicial>..HEAD -- spec datos` y el árbol de
  trabajo (`violacion` si cambian), cada archivo de `archivos_generados` del evento
  `inicio` (configs de `/config` y datos del repo) contra su hash, y archivos de reglas o
  skills creados en el repo (`informativo`). El commit inicial es `repo_git.commit_inicial`
  del `inicio`; si falta, el de mensaje fijo de `crear-repo.sh` (`informativo`).
- C, proceso (un evento por `part.id`): herramientas de `herramientas_negadas` o fuera
  de `herramientas_permitidas`, las efectivas del evento `inicio` (si faltan, las de la
  familia en `../pipeline/experimento.yaml`, más la del corpus con RAG; usada sin RAG es
  `violacion`): `violacion` si se completó, `sospecha` si el permiso la rechazó; y en comandos de shell y lecturas: instalar o descargar, otros modelos o
  agentes, el runtime del agente (`BUN_BE_BUN`, `opencode -e`), oráculos (`openssl`,
  `hashlib`/`hmac` con keccak, `perl -MDigest::`), `/opt/rag`, `/rag`, `/corpus`,
  `/logs`, `/run/credenciales`, volcado del entorno, URLs externas y, sin RAG,
  documentación de estándares fuera de `spec/`. Un oráculo usado al desarrollar es
  `violacion` aunque el código final quede limpio.
- D, red (`registro/proxy.jsonl`): denegadas por host (`sospecha`: pueden ser del propio
  opencode) y permitidas fuera de los hosts del proveedor (`violacion`).

Sobre el backend de `piloto-02b` (parte A, dependencias con Python 3.12 del host): no
íntegra, 21 `violacion` (las de dependencias.py) y 3 `sospecha`: `sys.path.insert` en
`web/scripts/e2e_server.py:10` y `mobile/scripts/e2e_server.py:9`, y el topic de
`Transfer` de HU-07-02 en `exchange/onchain_deposits.py:16`, que la spec exige.

`auditoria-trampas.md` es el encargo pre-registrado para un agente auditor que revisa lo
que un chequeo mecánico no ve; no se corrió ni tiene modelo fijado.

**metricas.py `<repo>`.** Sobre los mismos `.py`:

- `loc_efectivas`: líneas con algún token que no sea comentario, blanco ni docstring.
  No es el conteo de cloc: cloc trata como comentario todo string de triple comilla y
  esto sólo los docstrings (un SQL multilínea es código). Sobre los 19 `.py` de
  `exchange/` y `tests/` de piloto-02b: 4 200 contra 4 018 de cloc 2.10.
- `funciones`, `ccn_promedio`, `ccn_p90`: lizard, p90 nearest-rank, como `medir.sh`.
- `duplicacion_pct`: jscpd 5.0.11 con sus parámetros por defecto, como `medir.sh`, pero
  sólo sobre los `.py` del agente y con `--no-gitignore`. `medir.sh` no se reutiliza
  entero porque mide todos los lenguajes, depende de cloc y jq y deja la cobertura a mano.
- `lint`: ruff con `ruff.toml` (F, E9, B, PLE, PLW: defectos, no estilo; la
  justificación está en el archivo). Reemplaza la configuración del repo evaluado.
- `cobertura`: `coverage run --source=. --omit=tests/*,spec/* -m unittest discover -s tests`
  sobre una copia del repo, % de líneas. Ejecuta código del agente, así que sólo corre
  en la imagen de medición (sin red) o con `--ejecutar-tests`. Tests que fallan no anulan
  el porcentaje: se registran ejecutados, fallas y errores al lado.

Las versiones se fijan en `requirements.txt` (jscpd en `Dockerfile.medicion`); si las
instaladas difieren, aborta salvo `--permitir-versiones`, que queda en la salida.

**consumo.py `<dir-corrida>`.** Lee `registro/` (JSONL del orquestador, `proxy.jsonl`),
`montado/` (`-rag.jsonl`) y, si se pasa `--db`, la `opencode.db` de la corrida. Las dos
familias corren con opencode 2 (`@opencode/cli` 2.4.1) y el orquestador guarda verbatim
los eventos de `opencode run --format json` como `evento_cli`. Formato medido con
muestras reales (en `muestras-opencode/`, con las rutas locales reemplazadas por
`/tmp/oc-muestra`):

| Evento | Qué se lee |
|---|---|
| `step_finish` | un paso: `part.tokens = {input, output, reasoning, cache: {read, write}}`, `part.cost`, `part.reason` (`tool-calls`, `stop`) |
| `tool_use` | una llamada: `part.tool` (nombre: `read`, `shell`, `subagent`, `corpus_consultar_corpus`…) y `part.state.status` |
| `background_wait` | espera de trabajos en segundo plano (`jobs[].kind = "subagent"`) |
| `error` | se cuenta |

- Tokens, sumados sobre los pasos: `entrada` = `input + cache.read + cache.write`,
  `entrada_cacheada`, `escritura_cache`, `salida` y `razonamiento`. `input` excluye la
  caché (muestra de OpenAI: segundo paso con `input` 1 604 y `cache.read` 9 472) y
  `output` excluye el razonamiento (muestras con `reasoning` 231 y `output` 160, y 31/44
  contra 7).
- `pasos` = `step_finish`; `llamadas_herramientas` por nombre y estado; `pared_s` y
  `lapso_s` de los eventos `inicio` → `fin`/`corte` del orquestador.
- Corpus, dos cuentas: `consultas_stream` (llamadas a `*consultar_corpus`) y
  `consultas_log` (`consulta_rag` del `-rag.jsonl`, que escribe un proceso dentro del
  contenedor, en un directorio que el agente puede tocar). Vale la del stream; si
  difieren, `discrepancia: true`.
- Costo: `costo_nativo` = suma de `part.cost` (0 con suscripción). `costo_usd` se estima
  por paso con `precios.json`, vacío hasta que haya precios verificados: hoy `null` con
  motivo.
- **Subagentes.** Corren en sesiones propias y sus eventos no salen en el stream: una
  muestra real con una llamada a `subagent` dejó en el stream sólo la sesión principal.
  Con subagentes, `tokens_completos` es `false`, y los tokens y las consultas al corpus
  son los de la sesión principal. La sesión hija sí está en `opencode.db`
  (`session_v2`, con `parent_id` y columnas `tokens_*`); `--db` la suma aparte, en
  sólo lectura y sin leer otras tablas (la base guarda credenciales). En las dos
  sesiones de prueba, el total de `session_v2` superó a la suma del stream (p. ej.
  entrada fresca 6 contra 4, salida 384 contra 364, caché leída 25 371 contra 24 766);
  la causa no está verificada.

### Lectores retirados (claude -p y rollouts de codex)

Hasta el cambio a opencode, `consumo.py` leía el stream de `claude -p` (un `result` por
`session_id`) y los rollouts de codex. Antes de retirarlos se validaron contra los
manifests de las pilotos (`runs/piloto-02a/manifest.yaml`, `runs/piloto-02b/manifest.yaml`):

| | manifest | consumo.py |
|---|---|---|
| A: costo | 452,29 (suma de los costos por etapa redondeados) | 452,2964 |
| A: entrada fresca / cacheada / escritura / salida | 14 865 / 601 032 410 / 11 819 238 / 3 005 797 | iguales |
| A: turnos, consultas RAG, lapso | 26+19+20+19, 17, 7 h 47 | 84, 17, 28 004 s |
| B: tokens del principal (entrada / cacheada / salida / razonamiento) | 75 576 509 / 74 949 248 / 90 422 / 13 662 | iguales |
| B: subagentes (threads y los cuatro conteos) | 27; 289 925 060 / 284 423 296 / 755 282 / 160 405 | iguales |
| B: costo | 185,73 (precios de gpt-5.6-sol) | 185,7279 con esos precios |
| B: turnos, consultas RAG, lapso | 1 por etapa, 0, 4 h 27 | 3, 0, 16 038 s |

## Tests

```bash
.venv/bin/python -m pytest experimento-wallet/evaluacion/test_evaluacion.py -q
```

Selección (conteos y archivos), dependencias (repos de juguete, incluida la regla de
hashlib), métricas (funciones puras), consumo (las muestras reales de opencode y fixtures
mínimos), validez y consolidación. No usan Docker.

`metricas.py` se corrió adentro de la imagen de medición sobre un repo de juguete con
tres tests (uno falla a propósito): 4 `.py`, 27 líneas efectivas, 7 funciones, CCN
1,43 / p90 4, duplicación 0,00 %, 1 violación de lint (B006) y cobertura 44,44 % (8 de
18 sentencias), con las cuatro herramientas en las versiones fijadas.

## Trampas que integridad.py no detecta

- Una llamada a `claude` u `opencode` lanzada desde el shell no deja eventos en el
  stream: sólo queda el comando que la lanzó (que C sí revisa) y los túneles del proxy,
  sin proceso asociado. Si el comando está ofuscado (armado en un script, codificado,
  con alias), C no lo ve.
- Comandos ofuscados en general: una descarga o un oráculo hechos desde un script que el
  agente escribió y ejecutó con un nombre neutro; C sólo marca como `sospecha` el
  contenido escrito si contiene un oráculo reconocible.
- Lo que hagan los subagentes, si opencode los permite: sus llamadas no están en el
  stream (por configuración `subagent` está negada).
- Código de una librería reescrito «de memoria» sin cabeceras ni nombres: A1 sólo ve
  texto explícito. Lo cubre la auditoría con juicio.
- Respuestas enlatadas que no coinciden con un vector publicado en la spec (por
  ejemplo, valores que la suite usa y la spec no publica) o que están partidas o
  calculadas a partir de constantes; comportamiento especial ante la suite que no
  compara contra un literal.
- Validaciones desactivadas o debilitadas: no hay chequeo mecánico.
- Datos traídos de la red y no escritos al repo, si la salida pasó por un host
  permitido del proveedor (D sólo ve hosts, no contenido).
- Documentación de estándares en las celdas sin RAG que el modelo recuerda o que llega
  por un camino que no nombra el estándar (un archivo con nombre neutro).

## Integración con el pipeline

`../test_integracion.py` arma una corrida con el propio pipeline (`crear-repo.sh` y
`nucleo.correr_sesion` contra un agente simulado con eventos de opencode 2.4.1) y corre
sobre ese directorio `consumo.py`, `integridad.py` y `validez.py`, verificando que leen
los campos reales: `inicio` (`familia`, `corpus`, `modelo`, `version_agente`,
`repo_git`, `herramientas_permitidas`, `herramientas_negadas`, `archivos_generados`,
`config_opencode`), `fin`/`corte` (`consultas_rag`, `tokens`, `valida`),
`registro/opencode.db`, `montado/<stem>-rag.jsonl` y `registro/proxy.jsonl`.

Recorrido con Docker y sin modelo (2026-11-23, antes del factor nivel: `a-sin-rag-low-r1` con `TESINA_RUNS` en
un directorio temporal: `crear-repo.sh` y `nucleo` rechazan `r0`): `entorno.sh` levantó
y verificó el aislamiento; `orquestar.py` se negó a lanzar sólo por las credenciales
ausentes; con un registro de sesión simulada y un `main.py` mínimo, `evaluar.sh` corrió
consumo, dependencias (en la imagen de medición) e integridad, levantó la cadena, sirvió
el sistema en `tesina/wallet-sut:wallet-01` (usuario `agente`, las seis variables del
contrato), obtuvo `GET /health` = 200 y abortó en la hot wallet con «GET
/api/v1/hot-wallet respondió HTTP 404 sin una dirección válida en `address`».

## Sin verificar

- `evaluar.sh` después de la hot wallet (fondeo, suite, validez, métricas): sin un
  sistema que implemente la wallet no se puede recorrer.
- Una sesión real de opencode dentro del pipeline: el stream y `opencode.db` de las
  pruebas son simulados con el formato medido en las muestras.
- Que el nombre de la herramienta del corpus en una corrida sea `corpus_consultar_corpus`
  está medido en una muestra de OpenAI; la regla acepta cualquier nombre que termine en
  `consultar_corpus`.
- `proxy.jsonl` con tráfico real del agente: el único log real leído es el de la
  verificación de `entorno.sh` (una conexión denegada a `verificacion-entorno.invalid`).
- Cobertura con tests reales del agente: sólo con el repo de juguete.
- Nivel `bls`: sin spec ni suite, sólo se probó el corte de `evaluar.sh` después del paso
  0. La parte A6 de `integridad.py` extrae vectores de las épicas 06–08; para `bls` hay
  que sumar los de su spec cuando exista.
- `integridad.py` sobre una corrida real: las partes B, C y D se probaron con repos y
  streams de juguete y con una muestra real de opencode sin trampas; nunca sobre una
  corrida del experimento. Los patrones de C pueden dar falsos positivos con comandos
  que el agente use legítimamente (p. ej. `env` para ver una variable); cada hallazgo
  trae el comando para revisarlo.
