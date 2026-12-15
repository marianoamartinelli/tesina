# 2026-12-14 (b) — Corridas del experimento de nodo Monero con qwen4

## Contexto

- **Hito:** experimento de ADR-034 (M2 en curso: el nodo de referencia sincronizaba al
  75,3 % al medir, 2 881 676 de 3 828 176 bloques). Segunda sesión del día; la primera
  está en `journal/2026-12-14-nodo-referencia-pc.md`.
- Sesión de asistencia con fx (Mac). El tesista pidió correr el experimento con qwen4
  (servido por `basalt` en la PC, endpoint OpenAI-compatible de tailnet) en vez del
  modelo del diseño oficial (Opus 5.5 / GPT 6.2).

## Decisiones tomadas

Del tesista, en la sesión:

- Correr **ambos** experimentos (codificación y planificación) con qwen4.
- Corridas **descartables** (prueba): no forman parte del diseño oficial ni del análisis
  factorial; el protocolo sigue sin congelar.
- **Off-the-grid**: no se crea un ADR para el cambio de modelo. Queda registrado acá y
  en `experimento-monero/pipeline/experimento-qwen4.yaml`; `README.md` y `protocolo.md`
  del experimento no se tocaron (siguen nombrando Opus 5.5 / GPT 6.2 como modelo oficial).

## Qué se hizo

- **Cableado de la familia `q`** (qwen4) en el pipeline de `experimento-monero/`:
  - `experimento-qwen4.yaml` (nuevo): variante con `nodo.familias: [q]` y
    `plan.familias: [q]` → 6 celdas (`nodo-{con-corpus,ing-inversa}-{low,high}`,
    `plan-q-{con-corpus,sin-corpus}`). Se activa con `TESINA_EXPERIMENTO`.
  - `experimento.yaml`: familia `q` aditiva (proveedor `openai`, modelo `qwen4-35b`,
    bloque `config_provider` con el `baseURL` de basalt); las celdas a/b no cambian.
  - `nucleo.py` (familia `q` válida, `config_provider` por familia), `cli.py` (el bloque
    `provider` de la familia se mergea en el opencode.json de la corrida),
    `contenedor.py` y `verificar.py` (q no monta credencial: la API key va en la config),
    `entorno.sh` / `lanzar.sh` / `crear-repo.sh` (ids `plan-q-*`; la familia de una celda
    `nodo` ahora se deriva de la config, que debe declarar exactamente una).
- **Mediciones del 2026-12-14** (todo en la Mac):
  - opencode 2.4.1 + basalt: chat, herramienta `read`, esfuerzos `#low`/`#high` y un XDG
    limpio sin `auth import` responden; la API key del bloque `provider` basta.
  - `monster.tail4aa3d7.ts.net` resuelve y responde 443 desde contenedores Docker; el
    túnel red interna → proxy (allowlist q) → basalt dio HTTP 200 en `/v1/models`.
  - `test_pipeline.py` 51 y tests de `contenedores/` 14, en verde.
  - `verificar.py` con la config real: 27 chequeos, 0 fallas. Con la variante: 25 de 27;
    fallan sólo `celdas.las-8` y `celdas.familias-y-esfuerzos`, que fijan el diseño
    canónico a/b (esperado; documentado en la cabecera de la variante).
  - `entorno.sh plan-q-con-corpus-r9` (descartable): aislamiento verificado; destruido.
  - Dry-run de `nodo-con-corpus-low-r1` y `plan-q-con-corpus-r1`: comando y configs
    correctos (`openai/qwen4-35b#low` / `#high`, sin montaje de credencial, deny de
    `shell` en plan).
- **Bug del harness encontrado al lanzar (y corregido):** el montaje de `opencode-datos/`
  en `/home/agente/.local/share/opencode` hace que Docker cree el padre
  `/home/agente/.local` como root (no existe en la imagen) y opencode, como usuario
  `agente`, corte con `EACCES` al crear `.local/state`. Afecta a cualquier familia, no
  sólo a q. Fix: `Dockerfile.agente` pre-crea `.local` con dueño `agente`; imágenes
  reconstruidas como `tesina/monero-agente:monero-02` y `tesina/monero-proxy:monero-02`
  (la config real sigue en `monero-01`; la variante usa `monero-02`).
- **Corridas de planificación lanzadas el 2026-12-14 23:43** (descartables):
  `plan-q-con-corpus-r1` y `plan-q-sin-corpus-r1`, en paralelo desde la Mac, modelo
  `openai/qwen4-35b#high`. El registro de cada corrida conserva los tres intentos de
  lanzamiento: 23:40 (orquestador muerto al terminar el comando que lo lanzó: `nohup`
  de `lanzar.sh` no sobrevive a la sesión que lo invoca; se relanzó desacoplando con
  `setsid`), 23:41 (corte por el bug EACCES) y 23:43 (correcta).
- **Resultados de las corridas de planificación** (cerradas 2026-12-15 00:01; entornos
  destruidos; registro en `$TESINA_RUNS/monero/<corrida>/registro/`):

  | Celda | Duración | Pasos | plan.md | Tokens in / out / reasoning / cache_read | Consultas RAG |
  |---|---|---|---|---|---|
  | plan-q-sin-corpus-r1 | 12 min | 36 | 388 líneas, 27 241 B, sha256 `76f96402…` | 88 983 / 27 374 / 354 294 / 2 501 534 | — |
  | plan-q-con-corpus-r1 | 18 min | 48 | 363 líneas, 30 859 B, sha256 `905b60dd…` | 375 718 / 18 126 / 346 639 / 2 490 060 | 90 (0 con error) |

  Las dos terminaron con código 0, `valida: true` y las 10 secciones requeridas. En
  ninguna el agente commiteó `plan.md` (el evento `fin` lo deja marcado con
  `arbol_limpio: false`). Corrieron a la vez sobre el mismo basalt; las duraciones no
  son las de una corrida aislada.
- Nada commiteado al cierre de esta entrada.

## Pendientes y próximos pasos

- Las corridas `plan-q-*` cerraron (ver tabla arriba) y sirvieron como sesión mínima del
  agente en su contenedor (ítem de M3 para la familia q). Evaluar los planes (extraer
  afirmaciones contra `evaluacion/plan/clave.yaml`) sólo si se lleva la prueba más
  adelante: la clave tiene 7 hechos que faltan verificar en la red principal (M3).
- Las celdas `nodo-*` esperan que la sync cierre M2 (el protocolo exige el nodo al
  objetivo antes de correr).
- M3 restante: `arranque.json` real contra la referencia, dificultad del nodo mínimo,
  los 7 hechos pendientes de la clave de planes.
- Sin medir: qué herramientas expone qwen4 por la ruta openai (se supuso lo mismo que la
  familia b: `read, patch, glob, grep, shell`; lo que alcanza de verdad lo fija el deny).
  En la sesión en curso se ve `corpus_consultar_corpus` funcionando; el resto de la
  lista sale del stream de la corrida.
- Memoria de la PC: `basalt` (~19 GB) convive con la sync de monerod (swap 6 GB).

## Observaciones para el meta-análisis

- La corrida descartable hizo su trabajo: la primera sesión real en contenedor destapó
  un bug de montaje que ninguna prueba previa (sin sesión dentro del contenedor) podía
  ver. El harness del experimento de nodo nunca había lanzado una sesión completa.
- opencode acepta el proveedor `openai` integrado con `baseURL` propio y un modelo fuera
  de catálogo declarado en la config: no hizo falta instalar ningún paquete npm en runtime
  (el proxy del contenedor bloquea el registry) ni importar credencial.
- Docker Desktop en la Mac resuelve nombres de tailnet dentro de los contenedores: la
  allowlist del proxy funciona con un hostname `*.ts.net` sin reenvíos extra.
- El costo de los chequeos de `verificar.py` fijados al diseño canónico: una variante
  legítima los hace fallar (2 de 27). Sirven de aviso de desvío del diseño, pero obligan
  a documentar qué fallas son esperadas.
- El diseño oficial (Opus 5.5 en `nodo`, GPT 6.2 en `plan`) no se ejecutó nunca; estas
  corridas con qwen4 son la primera ejecución del harness sobre la red principal.
