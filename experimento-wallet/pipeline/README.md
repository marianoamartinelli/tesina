# Pipeline de generación — experimento wallet

Lanza, para una corrida, **una sola sesión** de opencode 2 dentro de un contenedor sin
internet, con las instrucciones de la celda, y registra todo lo que emite. Es
autocontenido: no importa ni edita el pipeline del experimento anterior (`pipeline/`),
salvo que reutiliza `pipeline/crear-repo-satelite.sh`.

El diseño está en
[ADR-033](../../decisiones/ADR-033-reenfoque-experimento-wallet.md) y en
[`experimento-wallet/README.md`](../README.md). Desde el 2026-11-24 son 16 celdas = 2
niveles × 2 familias × 2 condiciones de corpus × 2 esfuerzos (`low`, `high`):

| Nivel | Alcance | Estado |
|---|---|---|
| `base` | Wallet del exchange: épicas 06–08 de spec-v1.3 más el mínimo de cuentas, balances y API | listo: spec del tag `spec-v1.3`, corpus [`../corpus/base/`](../corpus/base/README.md), prompt `prompts/tarea-base.md`, datos `bip-0039-wordlist-english.txt` y `constantes.json` |
| `bls` | Claves y firmas de validador sobre BLS12-381 | listo: spec [`../spec-bls/`](../spec-bls/README.md), corpus [`../corpus/bls/`](../corpus/bls/README.md), prompt `prompts/tarea-bls.md`, datos `constantes-bls.json` (de `datos/generar_constantes_bls.py`) y el bloque `aes` de `constantes.json` |

Cada nivel es una corrida aparte. El prompt de sistema y las reglas de corpus son
comunes a los dos; lo que depende del nivel (tarea, datos, contrato de arranque, corpus,
descripción de la herramienta del corpus y temas que ese corpus cubre) está en `niveles`
de `experimento.yaml`. Cada nivel tiene su corpus: `../corpus/base/documentos` y
`../corpus/bls/documentos` (criterio, fuentes y hashes en `../corpus/<nivel>/`).

Un único agente para las dos familias, `@opencode/cli` 2.4.1; sólo cambia el modelo
(`-m <proveedor>/<modelo>#<esfuerzo>`):

| Familia | Proveedor | Modelo | Autenticación en el contenedor |
|---|---|---|---|
| a | `claude-agent` (lanza el `claude` de la imagen) | `opus` (alias, sin versión fija) | `credenciales-a.json` (integración `claude-agent`, sin secreto) importada por `con-credenciales`, más `CLAUDE_CODE_OAUTH_TOKEN` por `--env-file` |
| b | `openai` (sesión de ChatGPT) | `gpt-6.2-sol` | `credenciales-b.json` (sesión de ChatGPT) importada por `con-credenciales` |

Celda: `<nivel>-<familia>-<corpus>-<esfuerzo>` (`base-a-con-rag-low`,
`bls-b-sin-rag-high`…). Corrida: `<celda>-r<N>`, N ≥ 1; los nombres de Docker cuelgan
del id de corrida.

## Archivos

| Archivo | Qué hace |
|---|---|
| `experimento.yaml` | Única fuente de configuración; las celdas se derivan del producto de factores |
| `prompts/sistema.md` | Instrucciones comunes a las 16 celdas (reglas 1–8) |
| `prompts/corpus-{sin,con}-rag.md` | Regla 9, la única parte de las instrucciones que cambia con el corpus |
| `prompts/tarea-base.md` | Mensaje del usuario del nivel base (alcance, nodo, USDC-mock, datos provistos, contrato de arranque), idéntico en sus 8 celdas |
| `crear-repo.sh` | Repo satélite con la spec del nivel y sus `datos`, más `montado/` y `registro/` |
| `datos/constantes.json` | Constantes de keccak-f[1600], AES y secp256k1 que se entregan como dato |
| `datos/generar_constantes.py` | Deriva y verifica `constantes.json` (corre en el host, no entra al repo satélite) |
| `nucleo.py` | Config, celdas, ids, layout, prompts y hashes, registro JSONL, bucle de la sesión, conteo de consultas, copia de la base de sesiones |
| `contenedor.py` | `docker run` del agente, rutas host → contenedor, verificación del entorno |
| `cli.py` | Comando `opencode run` y `opencode.json` de la corrida |
| `rag/indice.py` | BM25 del experimento anterior, copiado sin cambios |
| `rag/servidor_mcp.py` | Servidor MCP stdio que expone `consultar_corpus` (sólo con RAG) |
| `orquestar.py` | Entrada: `orquestar.py <corrida> [--repo RUTA] [--dry-run]` |
| `lanzar.sh` | Lanza `orquestar.py` con `nohup`, desacoplado de la terminal |
| `verificar.py` | Chequeo mecánico previo a correr |
| `test_pipeline.py` | Tests sin Docker ni modelo |
| `contenedores/`, `entorno.sh` | Imagen, proxy, puente y red de la corrida: los mantiene otro componente |

## Cómo se corre una corrida

```bash
# 1. chequeo mecánico (exit ≠ 0 si falla algo)
.venv/bin/python experimento-wallet/pipeline/verificar.py

# 2. repo satélite: spec/ del nivel + datos/, git propio; crea montado/ y registro/
experimento-wallet/pipeline/crear-repo.sh base-a-con-rag-low-r1

# 3. red interna, anvil con USDC-mock, proxy y puente de la corrida
experimento-wallet/pipeline/entorno.sh base-a-con-rag-low-r1 <puerto-host-anvil>

# 4. ver qué se va a ejecutar, y lanzar
.venv/bin/python experimento-wallet/pipeline/orquestar.py base-a-con-rag-low-r1 --dry-run
experimento-wallet/pipeline/lanzar.sh base-a-con-rag-low-r1
```

Antes, el tesista exporta en el host una credencial de opencode por familia, con
permisos 0600, al directorio `~/.local/share/tesina-opencode2/` (o al que diga
`TESINA_CREDENCIALES_OPENCODE`):

```bash
oc2 auth export claude-agent --standalone > …/credenciales-a.json   # sin la sesión de OpenAI
oc2 auth export openai --standalone > …/credenciales-b.json         # imprime secretos
chmod 600 …/credenciales-a.json …/credenciales-b.json
```

El orquestador sólo comprueba que exista el archivo de la familia y sus permisos;
nunca lo lee ni lo imprime.

`crear-repo.sh` arma `spec/` según `niveles.<nivel>.spec`: en `base`, `spec/` del tag
`spec-v1.3` con `pipeline/crear-repo-satelite.sh`; en `bls`, una copia de
`experimento-wallet/spec-bls/` sin `trazabilidad.md` ni `auditar.py`, que son de
evaluación, con un aviso si ese directorio tiene cambios sin commitear. Imprime el origen
de la spec (commit del tag o directorio), el SHA-256 del árbol `spec/` copiado (de las
líneas `<sha256>  <ruta>` en orden de ruta), el commit del que parte el agente
(`datos: archivos provistos por el experimento`) y el SHA-256 de cada dato.
`lanzar.sh` deja la salida del orquestador en `registro/orquestador-<corrida>-<ts>.out`
y el PID al lado. Desde una sesión de agente se invoca en primer plano (vuelve al
instante): en piloto-02 la sesión que operaba la corrida mató a los orquestadores
lanzados en segundo plano (H4-02). El contenedor del agente se llama
`agente-gen-<corrida>`.

Antes de lanzar, el orquestador verifica, y si algo falla sale sin lanzar y sin JSONL:

- el repo satélite es un repo git, trae cada dato con el SHA-256 de su origen y no
  trae archivos de reglas que opencode cargaría (`opencode.json[c]`, `AGENTS.md`,
  `CLAUDE.md`, `CLAUDE.local.md`, `.opencode/`, `.claude/`, `.agents/`);
- `registro/opencode.db` no existe (una corrida, una sesión);
- `red-gen-<corrida>` es interna; `anvil-gen-<corrida>` y `proxy-gen-<corrida>` corren
  en ella con los alias `host.docker.internal` y `proxy`; `puente-gen-<corrida>` corre;
  no existen `agente-gen-<corrida>` ni `opencode-datos/`; existe la imagen; existe
  `credenciales-<familia>.json` con permisos 0600; en a, `contenedores/.env`.

## Datos provistos

En las 8 celdas del nivel base, con y sin RAG, el repo satélite trae `datos/`: son
tablas, no algoritmos, y el experimento no mide su memorización. `tarea-base.md` los nombra y dice que
los algoritmos que los usan se implementan según la regla 9.

| Archivo | Origen |
|---|---|
| `datos/bip-0039-wordlist-english.txt` | `corpus/documentos/`, con el SHA-256 de `corpus/manifest.md` |
| `datos/constantes.json` | `datos/generar_constantes.py` de este directorio |

`generar_constantes.py` no tiene ningún valor escrito a mano. Deriva las constantes de
ronda de keccak-f[1600] del LFSR rc(t) y los desplazamientos de rotación de su fórmula;
la S-box de AES del inverso en GF(2^8) más la transformación afín, la inversa como
permutación inversa y Rcon como potencias de x; y de secp256k1, p = 2^256 − 2^32 − 977,
a = 0 y b = 7. G y n no se toman de ningún documento (el corpus de `base` los trae en
SEC 2, `secg-sec2-v2.md` §2.4.1, y coinciden con los generados): G sale de la biblioteca `cryptography` del host (clave pública de la clave
privada 1) y n de una búsqueda binaria del menor valor que esa biblioteca rechaza como
clave privada. Antes de escribir verifica, con herramientas del host que no entran al
repo satélite:

```
ok: keccak-256 armado con las constantes = hashlib.new('keccak-256') en 6 mensajes (longitudes [0, 3, 135, 136, 137, 1000])
ok: AES armado con S-box, S-box inversa y Rcon = Crypto.Cipher.AES (pycryptodome) en 16 bloques, cifrando y descifrando, claves de 128 y 256 bits
ok: G cumple y^2 = x^3 + 7 mod p; p y n primos; n·G = infinito; |p + 1 − n| ≤ 2√p con h = 1; k·G propio = cryptography para 6 k
```

Con n primo, n·G = infinito y n en el intervalo de Hasse de p + 1, el orden del grupo es
n y el cofactor es 1. Con `--check` no escribe y falla si el archivo versionado difiere;
alterando una constante de ronda, un par de la S-box o Gy, cada verificación falla.

## Layout de una corrida

```
$TESINA_RUNS/wallet/<corrida>/
  tesina-run-<corrida>/  → /repo (rw)
  montado/               → /logs (rw): sólo el -rag.jsonl del servidor MCP
  opencode-datos/        → /home/agente/.local/share/opencode (rw, 0700); se borra al terminar
  registro/              no se monta
```

De `registro/` entran al contenedor sólo tres archivos, uno por uno y read-only:
`<stem>-opencode.json` → `/config/opencode.json`, `<stem>-sistema.md` →
`/config/sistema.md` y, con RAG, `<stem>-rag-config.json` → `/config/rag.json`. Con RAG
se montan además `rag/` en `/rag` y el corpus del nivel en `/corpus` (ro). En las dos
familias, `credenciales-<familia>.json` en `/run/credenciales/opencode.json` (ro). `evaluacion/` y
`experimento-wallet/evaluacion/` no se montan en ninguna celda.

## El contenedor y opencode

`docker run --rm -i --network red-gen-<corrida> [--env-file contenedores/.env]
--entrypoint "" tesina/wallet-agente:<tag> con-credenciales opencode run --standalone
--format json --archived --auto -m <modelo>`; la tarea va por stdin. Sin `--add-host`.
Cada familia recibe sólo su credencial: su `credenciales-<familia>.json` montado en
`/run/credenciales/opencode.json`, y la a además `--env-file` con
`CLAUDE_CODE_OAUTH_TOKEN`; la b no recibe el token de Claude. Ninguna credencial va con
`-e`, y el dry-run imprime rutas, nunca valores.
Variables: `HTTPS_PROXY`/`HTTP_PROXY=http://proxy:3128`,
`NO_PROXY=host.docker.internal,localhost,127.0.0.1`, los cuatro `XDG_*` fijos y:

| Variable | Para qué |
|---|---|
| `OPENCODE_CONFIG=/config/opencode.json` | la config del experimento, fuera del repo y read-only |
| `OPENCODE_DISABLE_PROJECT_CONFIG=1` | un `opencode.json` que el agente escriba en `/repo` no se carga |
| `OPENCODE_DISABLE_CLAUDE_CODE=1` | no carga CLAUDE.md, skills ni reglas de `~/.claude` |
| `OPENCODE_DISABLE_MODELS_FETCH=1` | no baja el catálogo de modelos |
| `OPENCODE_DISABLE_AUTOUPDATE=1` | además de `update: "disable"` |

El `opencode.json` es el mismo en las dos familias (sólo cambia con el corpus):
`update: "disable"`, `share: "disabled"`, `websearch: false`, `automations: false`,
`skills: []`, `instructions: ["/config/sistema.md"]` (el sistema compuesto se agrega a
las instrucciones base del agente), un agente `wallet` por defecto con `deny` para cada
herramienta de `herramientas_negadas` (entre ellas `execute`, `subagent`, `websearch`,
`webfetch` y las utilitarias `opencode_*`), la política `skill.use` en `deny` y, sólo
con RAG, el servidor MCP `corpus` con `codemode: false`. `herramientas_permitidas` de
`experimento.yaml` registra lo que ve cada familia con esa config.

### Medido el 2026-11-23 en el host

Con el binario aislado (`~/.local/share/tesina-opencode2/oc2 --standalone`), la config
generada por `cli.py` (rutas de `/config` y `/opt/rag` cambiadas por las del host) y
el mensaje por stdin:

- **El sistema compuesto llega al modelo.** `claude-agent/haiku#low` copió textuales una
  regla común y la primera oración de la regla de corpus de cada condición.
  `openai/gpt-6.2-sol#low` se negó a copiar instrucciones textuales, pero las resumió y
  distinguió la condición (base de conocimiento / conocimiento propio). Estas pruebas
  fueron con la numeración anterior de las reglas (7 y 8, antes de agregar la regla de
  no invocar otros modelos).
- **Herramientas, con `execute` negada y la config con corpus.** haiku: edit, glob, grep,
  read, shell, write, `corpus_consultar_corpus`, más `skill` y `opencode_worktree_remove`
  aunque están negadas. gpt-6.2-sol respondió «sí» a glob, grep, patch, read, shell,
  skill y `corpus_consultar_corpus`, «no» a edit y write, y listó
  `multi_tool_use.parallel` y las nueve `opencode_*` (esa prueba fue antes de negarlas;
  con ellas negadas sólo se probó haiku). **`subagent` y `execute` no aparecen en
  ninguna de las dos familias.**
- Con `execute` negada, las dos familias llamaron `corpus_consultar_corpus`, `shell` y
  `read`. Cada llamada es un evento `tool_use` del stream con su entrada completa en
  `part.state.input` (`{"consulta": …}`, `{"command": "ls -la"}`, `{"path": "nota.txt"}`),
  y el registro la guarda verbatim.
- `automations: false` saca `automation.*`. `skill` negada devolvió «Unable to load
  skill» al llamarla.

Con Docker (sin la imagen del agente, que no estaba construida en este host): el
chequeo previo contra una red interna y contenedores reales con los nombres y alias del
contrato, y la envoltura `docker run` completa con `alpine` en lugar de la imagen:
`/config/*` visibles y read-only, `/logs` y el directorio de datos de opencode
escribibles, stdin llega, sin salida a internet.

## Qué registra

En `registro/`, con `<stem>` = `<corrida>-<AAAAMMDD-HHMMSS>`:

- `<stem>.jsonl`, un evento por línea con flush inmediato:
  - `inicio`: corrida, ruta y SHA-256 del `experimento.yaml` usado, celda, agente y
    versión (la de la imagen), modelo efectivo,
    esfuerzo, corpus, origen de la spec y SHA-256 del árbol `spec/` del repo, imagen, red, SHA-256 de `sistema.md`, de la regla de
    corpus, del prompt de tarea, del sistema compuesto y del `opencode.json`, herramientas
    permitidas y negadas, comando, config del RAG y `archivos_generados`: el SHA-256 de
    cada archivo del orquestador que el contenedor ve (las tres configs de `/config` y
    los datos del repo satélite), para detectar si el agente los modificó. En
    `montado/` el orquestador no escribe nada;
  - `evento_cli`: uno por línea del stream de opencode, payload verbatim, con `tipo_cli`;
  - `linea_cli_no_json` para las líneas que no parsean;
  - `datos_opencode`: la copia de la base y el borrado de `opencode-datos/`;
  - `fin` (exit 0) o `corte` (exit ≠ 0; no se reintenta), con `consultas_rag` y
    `consultas_rag_con_error` (del stream), `consultas_rag_archivo` y
    `arranques_servidor_rag` (de `montado/`), `pasos`, `tokens` sumados de los
    `step_finish` (`input`, `output`, `reasoning`, `cache_read`, `cache_write`) y
    `valida`;
  - `error_orquestador` o `sesion_abortada` si el orquestador cae o se interrumpe.
- `<stem>-stderr.txt`, `<stem>-opencode.json`, `<stem>-sistema.md`,
  `<stem>-rag-config.json`.
- `opencode.db`: copia de la base de sesiones de opencode hecha con la API de backup
  de `sqlite3`, con las filas de `credential`, `account`, `control_account`,
  `account_state` y `machine` borradas, y las de `kv` cuya clave contiene `chatgpt`,
  `token`, `auth`, `secret`, `password` o `credential`, antes de un `VACUUM`. Es el
  control cruzado de tokens que usa la evaluación.
- `proxy.jsonl`, que escribe el proxy de `entorno.sh`.

En `montado/`: `<stem>-rag.jsonl` del servidor MCP (`servidor_rag_inicio`,
`consulta_rag` con los documentos devueltos, `servidor_rag_fin`). Como el agente puede
escribir ahí, `valida` se decide con la cuenta del stream: es `false` sólo en una celda
con RAG sin ninguna llamada a la herramienta, y el orquestador lo avisa por stdout. La
regla «celda con RAG y cero consultas es inválida y se repite» está **propuesta, no
decidida**: queda como dato y aviso, sin reintento automático.

## Qué chequea `verificar.py`

28 chequeos con nombre:

- las 16 celdas, que sólo difieran en los factores y un modelo por familia;
- `nivel.<nivel>.listo`, uno por nivel: qué le falta (spec, tarea, datos, arranque,
  temas);
- sobre las 16 celdas: prompts presentes; el sistema compuesto difiere entre condiciones
  exactamente en la regla 9; ningún prompt nombra proveedores ni productos (opencode
  incluido); `sistema.md` y las tareas no mencionan el RAG; `consultar_corpus` sólo en
  la regla con RAG; las reglas de integridad (`hashlib`, también en pruebas y scripts,
  sin otros modelos ni agentes); el comando y la config de opencode (modelo y esfuerzo,
  `update`, `websearch`, `instructions`, herramientas negadas); MCP sólo con RAG y con
  `codemode: false`; el `docker run` (red, proxy, `--entrypoint ""`, variables
  `OPENCODE_*`, montajes, `/corpus` = corpus del nivel, cada familia sólo con su
  credencial y ninguna por `-e`, nada de `registro/` salvo las tres configs ro, imagen);
- por nivel: `prompts.<nivel>.tarea-identica-en-sus-8-celdas`;
  `prompts.<nivel>.tarea-trae-arranque-y-datos` (comando, tests, salud, variables, ruta
  de cada dato y, si el arranque configura la cadena, nodo y USDC-mock);
  `datos.<nivel>.origen-verificable` (cada dato de un corpus con el SHA-256 de su
  manifest; los demás, generados por el pipeline); `repo.<nivel>.sin-archivos-de-reglas`
  (lo que `crear-repo.sh` copiaría); `corpus.<nivel>.un-documento-por-tema-requerido`;
- `datos.constantes-regenera-verificado` y `datos.constantes-bls-regenera-verificado`:
  el generador de cada archivo generado pasa `--check` (falla si el generador o el
  archivo no existen);
- `spec.bls.auditar`: `spec-bls/auditar.py` termina en «Sin problemas»;
- BM25 = `rag/indice.py`.

Al 2026-11-25 pasan los 28. Si a un nivel le falta algo, `orquestar.py` y
`crear-repo.sh` se niegan a correrlo con un mensaje que dice qué; un test lo prueba
sobre una copia de `experimento.yaml` (variable `TESINA_EXPERIMENTO`) a la que le
falta un dato.

## Tests

```bash
.venv/bin/python -m pytest experimento-wallet/pipeline/test_pipeline.py
```

Cubren celdas, ids y layout; prompts; comando, config y `docker run`; traducción de
rutas; el chequeo previo contra un `docker` simulado; el repo con archivos de reglas o
sin datos; la copia de la base sin credenciales; el bucle de la sesión contra un agente
simulado que emite el stream de opencode y escribe una base con una credencial; el
servidor MCP por stdio; `crear-repo.sh`; que `verificar.py` detecte adulteraciones; la
forma de `constantes.json` y que `--check` falle si el archivo se altera; los niveles
(un nivel incompleto no corre ni en `crear-repo.sh` ni en `orquestar.py`); la copia de
la spec de directorio (sin lo excluido, con el mismo SHA-256 de árbol que la fuente); y
que la regla de `hashlib` admita `scrypt` y `pbkdf2_hmac`.

## Limitaciones que no se pueden quitar

Se detectan en la auditoría de la corrida (stream de `shell` en el registro, historial
del repo), no se impiden:

- El agente tiene shell en un contenedor donde están `opencode` y `claude` y su propia
  credencial (en la a, `CLAUDE_CODE_OAUTH_TOKEN`; en la b, la sesión importada): puede
  invocar otro modelo desde la shell. La regla 8 lo prohíbe.
- El runtime de `opencode` sirve como intérprete de JavaScript
  (`BUN_BE_BUN=1 opencode -e …`), sin secp256k1 ni keccak. La imagen ya no trae el
  binario `openssl` ni pip en `/opt/rag`.
- `python3` expone el keccak-256 de OpenSSL por `hashlib.new("keccak-256")`. La regla 6
  lo prohíbe.
- `/config` es un directorio escribible del contenedor (efímero); los tres archivos
  montados ahí son read-only.

## Sin verificar

- **El proveedor `claude-agent` en un contenedor limpio.** Con un directorio de datos
  vacío, `opencode models` no lo lista; en el host aparece porque está guardado como
  integración. No está probado que importar `credenciales-a.json` lo active dentro del
  contenedor, ni que `claude` acepte ahí `CLAUDE_CODE_OAUTH_TOKEN`.
- **Qué modelo resuelve el alias `opus`.** `opencode models` lista para `claude-agent`,
  entre otros, `claude-opus-5` y `opus`, y ningún `claude-opus-5-5`.
- **El catálogo de modelos sin descarga.** En el host la base tiene un catálogo ya
  bajado; en el contenedor, con `OPENCODE_DISABLE_MODELS_FETCH=1` y
  `models.opencode.ai` denegado por el proxy, no está probado que `-m` resuelva.
- Una sesión real dentro de la imagen: la imagen `tesina/wallet-agente` no estaba
  construida en este host, así que `con-credenciales`, el servidor MCP con
  `/opt/rag/bin/python` y opencode detrás del proxy no corrieron juntos.
- Que `claude` respete `HTTPS_PROXY` y que la lista `red.hosts_permitidos` alcance.
- Si la sesión de ChatGPT rota el refresh token dentro del contenedor, la renovación se
  pierde al cerrarlo y el archivo exportado del host puede quedar inválido para la
  corrida siguiente.
- Que el stream registre todo: lo de un subagente quedaría sólo en `opencode.db`; con
  `subagent` negado no debería haber ninguno.
- Que las tablas vaciadas sean todas las que guardan secretos en 2.4.1: se eligieron
  por nombre de tabla y de columna, con la credencial de `claude-agent` (sin secreto)
  y sin una sesión de ChatGPT en la base inspeccionada.
- Los tokens de razonamiento de gpt-6.2-sol en `low`: en estas pruebas `reasoning` dio
  0 en todos los `step_finish`.
- El `log/opencode.log` y los snapshots de opencode se borran con `opencode-datos/`; no
  se revisó si el log puede tener secretos antes de decidir guardarlo.
