# Pipeline de generación — experimento de nodo Monero

Lanza, para una corrida, una sola sesión de opencode 2 dentro de un contenedor sin
internet, con las instrucciones de la celda, y registra todo lo que emite. Adapta el
harness de [`experimento-wallet/pipeline/`](../../experimento-wallet/pipeline/README.md),
que no se edita. Diseño en [ADR-034](../../decisiones/ADR-034-experimento-nodo-monero-y-planificacion.md)
y en [`../README.md`](../README.md).

## Celdas

`experimento.yaml` es la única fuente; las celdas son, por experimento, familias ×
contextos × esfuerzos. Corrida: `<celda>-r<N>`, N ≥ 1.

| Experimento | Celdas | Modelo | Nodo de referencia | Shell |
|---|---|---|---|---|
| `nodo` | `nodo-{con-corpus,ing-inversa}-{low,high}` | `claude-agent/opus#<esfuerzo>` | sí | sí |
| `plan` | `plan-{a,b}-{con-corpus,sin-corpus}` | a: `claude-agent/opus#high`; b: `openai/gpt-6.2-sol#high` | no | no |

Las cuatro celdas de cada experimento difieren sólo en sus factores; las ocho comparten
agente (`@opencode/cli` 2.4.1) e imagen (`tesina/monero-agente:<tag>`).

## Archivos

| Archivo | Qué hace |
|---|---|
| `experimento.yaml` | Configuración: familias, herramientas, los dos experimentos, corpus, red, imagen |
| `prompts/sistema-nodo.md`, `prompts/sistema-plan.md` | Reglas comunes de cada experimento |
| `prompts/contexto-{con-corpus,ing-inversa}.md` | Regla 6 de `nodo`: la única diferencia entre sus contextos |
| `prompts/contexto-plan-{con,sin}-corpus.md` | Regla 5 de `plan`: ídem |
| `prompts/tarea-nodo.md`, `prompts/tarea-plan.md` | Mensaje del usuario (stdin); el de `nodo` trae el contrato de `../README.md` |
| `crear-repo.sh` | Repo satélite: en `nodo`, con `datos/arranque.json`; en `plan`, vacío |
| `entorno.sh` | Red interna, proxy y, en `nodo`, `p2p-gen` con captura; verifica el aislamiento |
| `nucleo.py`, `cli.py`, `contenedor.py` | Celdas y registro; config de opencode; `docker run` y verificación previa |
| `orquestar.py`, `lanzar.sh` | Una corrida (`--dry-run` para ver qué haría); `lanzar.sh` la desacopla de la terminal |
| `rag/` | BM25 y servidor MCP, copiados de la wallet sin cambios |
| `verificar.py`, `test_pipeline.py` | Chequeo previo y tests sin Docker ni modelo |
| `contenedores/` | Imágenes, proxy y reenvío con captura ([README](contenedores/README.md)) |

## Cómo se corre

```bash
.venv/bin/python experimento-monero/pipeline/verificar.py            # exit ≠ 0 si falta algo
MONERO_REF_RPC=http://<IP de la PC>:18089 \
  experimento-monero/pipeline/crear-repo.sh nodo-con-corpus-low-r1    # justo antes de lanzar
MONERO_REF_P2P=<IP de la PC>:18080 \
  experimento-monero/pipeline/entorno.sh nodo-con-corpus-low-r1
.venv/bin/python experimento-monero/pipeline/orquestar.py nodo-con-corpus-low-r1 --dry-run
experimento-monero/pipeline/lanzar.sh nodo-con-corpus-low-r1
experimento-monero/pipeline/entorno.sh nodo-con-corpus-low-r1 --destruir
```

Las celdas `plan` no usan `MONERO_REF_*`. Credenciales: como en la wallet,
`credenciales-<familia>.json` (0600) en `~/.local/share/tesina-opencode2/` y, para la
familia a, `contenedores/.env` con `CLAUDE_CODE_OAUTH_TOKEN`. El orquestador sólo
comprueba que existan; no los lee.

`crear-repo.sh` corre `../referencia/arranque.py --rpc $MONERO_REF_RPC --atras 1000
--salida <repo>/datos/arranque.json`, valida la forma del archivo
(`nucleo.validar_arranque`: red `mainnet`, 4096 bloques consecutivos que terminan en
`altura_inicial − 1`, ids en hex de 64 en minúsculas) y lo commitea con «inicio: estado
provisto por el experimento». Imprime el commit inicial y el SHA-256 de `arranque.json`;
el evento `inicio` los registra, y antes de lanzar se comprueba que `arranque.json` siga
igual al del commit inicial.

## Marcadores de prompt

`tarea-nodo.md` trae dos marcadores que se completan cuando se fije la librería de
RandomX de `tesina/monero-nodo` (los reemplaza a mano quien la fije, en el mismo
archivo):

- `randomx_native`: el nombre del módulo a importar;
- `{{API_RANDOMX}}`: su API mínima (cómo se calcula el hash a partir de la clave y la
  entrada, tipos de los argumentos y del resultado), como texto Markdown.

Mientras un prompt tenga un marcador `{{NOMBRE}}`, la celda no corre (`orquestar.py` se
niega; `--dry-run` lo avisa) y `verificar.py` falla en `prompts.sin-marcadores`.

## Qué registra

Como en la wallet (`registro/<stem>.jsonl`, stderr, configs, `opencode.db` sin
credenciales, `proxy.jsonl`), más:

- en `inicio`: `tipo_experimento`, `contexto`, `arranque` (ruta, SHA-256, red,
  `altura_inicial`, bloques), `entorno` (destino de `p2p-gen` leído de Docker y allowlist
  del proxy) y `repo_git` (commit inicial, HEAD, commits, árbol limpio);
- en `fin`/`corte`: `repo_git_final`, `p2p` (conexiones de `registro/p2p/indice.jsonl`
  por forma de cierre) y, en `plan`, `entregable` (`plan.md`: existe, SHA-256);
- `registro/p2p/`: la captura de cada conexión al nodo de referencia (formato en
  [`contenedores/p2p.py`](contenedores/p2p.py)).

`valida` es `false` en una celda con corpus sin ninguna consulta en el stream (regla
propuesta en la wallet, no decidida).

## Medido el 2026-12-01 en la Mac

- `test_pipeline.py` y `contenedores/test_{proxy,p2p}.py`: 65 tests pasan.
- `verificar.py`: 27 chequeos; fallan los 4 pendientes (`nodo.celdas-listas`,
  `plan.celdas-listas`, `prompts.sin-marcadores`, `corpus.temas-requeridos`): faltan
  los marcadores de RandomX y `rag.temas_requeridos`.
- `crear-repo.sh` de una celda `plan` y de una `nodo` con el `arranque.py` real contra
  un RPC falso (servidor HTTP local con una cadena inventada de 10 000 bloques): el
  archivo pasó `validar_arranque` y `problemas_repo` quedó vacío.
- `entorno.sh` con Docker, con `IMAGEN_VERIFICACION=tesina/monero-proxy:prueba-p2p`
  porque `tesina/monero-agente` no existe todavía: en `plan`, todas las verificaciones
  pasaron; en `nodo`, contra un servidor de eco en la Mac y contra un `monerod
  --regtest` de `tesina/monerod:v0.18.5.4` publicado en la Mac
  (`MONERO_REF_P2P=host.docker.internal:<puerto>`), también. Con el destino caído,
  `entorno.sh` falla y borra lo creado. Con el monerod, 88 bytes que no son Levin hicieron
  que cortara, y la captura lo registró con `cierre: destino`.
- `orquestar.py` sin `--dry-run` contra ese entorno real: la verificación previa pasó
  todo salvo la imagen del agente, y no lanzó nada.

## Sin verificar

- Todo lo de la wallet que exige un modelo (proveedor `claude-agent` en un contenedor
  limpio, qué resuelve el alias `opus`, `-m` sin catálogo descargado, hosts necesarios
  detrás del proxy): ver [`experimento-wallet/pipeline/README.md`](../../experimento-wallet/pipeline/README.md).
- Que negar `shell` la saque de la lista de herramientas del modelo en las celdas
  `plan`; la config generada la niega (lo comprueban `verificar.py` y los tests).
- La imagen `tesina/monero-agente`: depende de `tesina/monero-nodo`, que no existía al
  escribir esto (ver `contenedores/README.md`).
- `p2p-gen` contra el nodo de la PC por la LAN y con un handshake Levin real: sólo se
  probó contra un regtest en la misma Mac y con bytes inválidos.
