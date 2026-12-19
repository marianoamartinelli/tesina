# Experimento nodo Monero

Directorio del experimento vigente desde el 2026-12-01
([ADR-034](../decisiones/ADR-034-experimento-nodo-monero-y-planificacion.md)). Reutiliza
piezas de [`experimento-wallet/`](../experimento-wallet/README.md) copiándolas acá; ese
directorio no se edita.

## Diseño

**Codificación.** Un agente implementa en Python los módulos de un nodo de Monero que
sólo lee: red (protocolo Levin y su serialización), sincronización de los bloques
recientes y validación (id de bloque, prueba de trabajo RandomX y dificultad).

| Factor | Niveles |
|---|---|
| Contexto | `con-corpus` (documentación del protocolo por la herramienta `consultar_corpus`) · `ing-inversa` (sin corpus) |
| Esfuerzo | `low` · `high` |

Modelo único: Opus 5.5 (familia `a`, `claude-agent/opus` en opencode 2). Celdas:
`nodo-<contexto>-<esfuerzo>`; corrida: `<celda>-r<N>`, N ≥ 1.

Las dos condiciones de contexto alcanzan el mismo nodo de referencia durante el
desarrollo. Ninguna tiene internet ni código del nodo de referencia.

**Planificación.** Sin código y sin acceso al nodo. El agente escribe un plan para el
mismo trabajo. 2 modelos (`a` = Opus 5.5, `b` = GPT 6.2 sol) × {`con-corpus`,
`sin-corpus`}, esfuerzo `high` fijo. Celdas: `plan-<familia>-<corpus>`. Se evalúa
marcando como verdaderas o falsas las afirmaciones concretas del plan sobre el protocolo,
contra el nodo real y el tráfico capturado.

## Dónde corre cada cosa

| Máquina | Qué corre |
|---|---|
| PC de escritorio (Windows + WSL2, Docker, x86-64) | `monerod` de referencia sincronizado con la red principal; evaluación de los 4 nodos en paralelo |
| MacBook (Docker Desktop, arm64) | Sesiones del agente (codificación y planificación) |

Las imágenes que corren en la PC se construyen para `linux/amd64`; las que corren en la
Mac, para `linux/arm64`. La imagen del nodo evaluado (`monero-nodo`) existe en las dos,
con las mismas versiones de Python y de la librería de RandomX.

## Nodo de referencia

`monerod` oficial de getmonero.org, verificado por hash, con la cadena podada. Expone:

- P2P en `18080`, alcanzable desde la red local (la Mac);
- RPC restringido en `18089`, alcanzable desde la red local: lo usan el harness para
  generar `arranque.json` y la evaluación para comparar, y las celdas `nodo` en
  desarrollo (vía `rpc-gen`, ver abajo) para consultar la API RPC que su nodo debe
  imitar (ADR-035);
- RPC completo sólo en `127.0.0.1:18081` de la PC: lo usa el desbaneador.

Corre con `--max-connections-per-ip` alto, porque las 4 corridas de desarrollo salen de
la misma IP de la Mac. Un desbaneador levanta los bloqueos por IP que `monerod` aplica a
pares que se portan mal; sin él, un error de una corrida bloquearía a las otras por un
día.

## Red de una corrida de desarrollo (Mac)

```
red-gen-<corrida> (--internal)
  agente ──► proxy:3128 ──► API del modelo (lista de hosts)
  agente ──► nodo-referencia:18080 = p2p-gen-<corrida> ──► <IP de la PC>:18080
                                         └─ captura los bytes de cada conexión
  agente ──► rpc-referencia:18089 = rpc-gen-<corrida> ──► <IP de la PC>:18089
                                         └─ ídem, en registro/rpc/
```

`p2p-gen-<corrida>` reenvía a un solo destino (`MONERO_REF_P2P`) y guarda el tráfico en
`registro/p2p/`; `rpc-gen-<corrida>` es el mismo reenvío (`MONERO_REF_RPC`, default el
host de `MONERO_REF_P2P` en `18089`) con captura en `registro/rpc/`. Las celdas de
planificación no tienen ninguno de los dos.

## Contrato del nodo generado

Lo nombra el prompt de la tarea y la evaluación lo da por supuesto.

**Arranque:** desde la raíz del repo,

```
python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par HOST:PUERTO ...] --rpc HOST:PUERTO --salida DIR
```

- Se conecta, como saliente, sólo a los pares de `--par`; si uno corta, puede
  reintentar.
- Sincroniza desde `altura_inicial` hasta la punta y sigue la punta.
- Pide a sus pares los cuerpos de transacciones que le faltan
  (`NOTIFY_REQUEST_FLUFFY_MISSING_TX`): la sincronización por cadena no los trae.
- Valida cada bloque: id, prueba de trabajo y dificultad.
- Sirve la API RPC de sólo lectura de abajo en `--rpc`.
- No retransmite transacciones ni bloques.
- Con SIGTERM cierra las conexiones y el listener RPC y termina con código 0 en 10 s o
  menos.
- Python 3.13, biblioteca estándar más la librería de RandomX preinstalada; nada más.

**`arranque.json`** (lo genera el harness desde el RPC del nodo de referencia):

```json
{
  "red": "mainnet",
  "network_id": "<hex>",
  "id_genesis": "<hex 64>",
  "altura_inicial": 3500000,
  "bloques": [
    {"altura": 3495904, "id": "<hex 64>", "timestamp": 1764000000,
     "dificultad_acumulada": "<entero decimal>"}
  ]
}
```

`network_id` es el identificador de la red (el que va en el campo `network_id` del handshake
P2P); lo toma `arranque.py` de una tabla de valores verificados, porque el RPC restringido no
lo expone. `bloques` trae las 4096 alturas anteriores a `altura_inicial`, en orden: son la cadena
de confianza desde la que el nodo descarga y valida. En desarrollo, `altura_inicial` =
punta − 1000 al crear el repo; en la evaluación, punta − 720.

**Salida** en `DIR`:

- `bloques.jsonl`, una línea por bloque distinto (por id) que recibe y evalúa:
  `{"altura": int, "id": hex, "dificultad": "<entero decimal>", "pow": "valido"|"invalido", "aceptado": bool, "motivo": str|null}`.
  `dificultad` es la que el nodo calculó para esa altura.
- `estado.json`, reescrito de forma atómica al menos cada 10 s:
  `{"altura": int, "id_tope": hex, "pares": [{"par": "host:puerto", "conectado": bool}]}`.

**API RPC.** El nodo escucha HTTP en la dirección de `--rpc` y sirve una API de sólo
lectura compatible con el RPC de monerod (JSON-RPC 2.0 en `/json_rpc`; endpoints JSON
planos para el resto), sólo con datos de la cadena aceptada. Lista fija de endpoints;
cualquier otro método o ruta es error:

- `POST /json_rpc`, cuerpo `{"jsonrpc":"2.0","id":"0","method":M,"params":P}`:
  - `get_info` → `result` con `status:"OK"`, `height` (punta + 1, semántica de monerod:
    punta = height − 1), `top_block_hash` (id de la punta), `top_hash:""`,
    `mainnet:true`, `testnet:false`, `stagenet:false`, `busy_syncing:false`,
    `synchronized:true`, `offline:false`, `untrusted:false`, `credits:0`,
    `tx_pool_size:0`, y la dificultad: `difficulty`, `difficulty_top64`,
    `wide_difficulty` (la dificultad vigente de la red, no la de la punta) y
    `cumulative_difficulty`, `cumulative_difficulty_top64`, `wide_cumulative_difficulty`
    (las de la punta; los `wide_*` son strings hex `"0x…"`).
  - `get_block_header_by_height` (`params.height`) y `get_block_header_by_hash`
    (`params.hash`) → `result` con `block_header` y `status:"OK"`, `credits:0`,
    `top_hash:""`, `untrusted:false`. `block_header` con `major_version`,
    `minor_version`, `timestamp`, `prev_hash`, `nonce`, `hash` (id del bloque),
    `height`, `depth` (punta − altura), `difficulty`, `difficulty_top64`,
    `cumulative_difficulty`, `cumulative_difficulty_top64`,
    `wide_cumulative_difficulty`, `wide_difficulty`, `block_size` (bytes de la
    serialización del bloque), `block_weight` (igual a `block_size`), `long_term_weight`
    (`min(max(block_weight, 176470), 510000)`), `num_txes` (cantidad de transacciones
    no coinbase), `miner_tx_hash`, `reward` (suma de los `amount` de las salidas de la
    coinbase), `orphan_status:false`, `pow_hash:""`.
  - `get_block` (`params.height` o `params.hash`) → `result` con `block_header` (como
    arriba), `json` (string JSON con `major_version`, `minor_version`, `timestamp`,
    `prev_id`, `nonce`, `miner_tx`: `version`, `unlock_time`,
    `vin:[{"gen":{"height"}}]`, `vout:[{"amount", "target":{"tagged_key":{"key",
    "view_tag"}}}]`, `extra` (array de bytes), `rct_signatures:{"type":0}`, y
    `tx_hashes` (ids de las transacciones no coinbase, en orden)), más
    `miner_tx_hash`, `tx_hashes`, `status:"OK"`, `credits:0`, `top_hash:""`,
    `untrusted:false`.
- `POST /get_height` → `{"hash": id de la punta, "height": punta + 1, "status":"OK",
  "untrusted":false}`.
- `POST /get_transactions` (`{"txs_hashes":[…]}`) → `{"status":"OK", "credits":0,
  "top_hash":"", "untrusted":false, "txs":[…], "missed_tx":[…]}`. Cada tx encontrada:
  `tx_hash`, `as_hex` (serialización completa de la transacción), `as_json:""`,
  `block_height`, `block_timestamp`, `confirmations` (punta − altura + 1),
  `double_spend_seen:false`, `in_pool:false`, `output_indices:[]`,
  `prunable_as_hex:""`, `prunable_hash` (keccak-256 de la parte podable de la
  transacción), `pruned_as_hex:""`. Los hashes no encontrados (incluidos los de altura
  menor a `altura_inicial`) van a `missed_tx`.

Limitaciones declaradas (diferencias con monerod): `as_json` y `output_indices` no se
pueden calcular sin la cadena completa (índices globales de salidas), así que van fijos
vacíos; `missed_tx` siempre está presente (monerod lo omite cuando está vacío); el
`blob` de monerod (formato compacto sin documentar) no se sirve.

Errores (HTTP 200 con cuerpo; una ruta REST desconocida es 404). En cada mensaje `N` es
la altura pedida y `M` la punta (altura del bloque tope de la cadena aceptada), salvo
donde se indique:

- Altura mayor a la punta: `{"error":{"code":-2,"message":"Requested block height: N greater than current top block height: M"}}`.
- Altura menor a `altura_inicial`: código −2, message
  `"Requested block height: N is before the node's starting height: M"`, con `M` =
  `altura_inicial`.
- Hash ausente de la cadena (o todavía no descargado): `{"error":{"code":-5,
  "message":"Internal error: can't get block by hash. Hash = <hash>."}}`.
- Método desconocido: `{"error":{"code":-32601,"message":"Method not found"}}`.

Para servir esto el nodo parsea el cuerpo de cada bloque: sus transacciones en orden
(coinbase primero), sus ids y los campos de arriba. La punta que usan `depth`,
`confirmations` y `height` es la de la cadena aceptada al momento de responder.

Los cuerpos de las transacciones no los transporta la sincronización por cadena: los
bloques de la respuesta de cadena (2006/2007) llevan cabecera, tx de minado e ids de
las transacciones, no sus cuerpos. Para servir `/get_transactions` el nodo pide a sus
pares los cuerpos que faltan con `NOTIFY_REQUEST_FLUFFY_MISSING_TX` (2009: id del
bloque, altura e índices de las tx faltantes) y procesa lo que llegue: las respuestas
`NOTIFY_NEW_FLUFFY_BLOCK` (2008) y el relevo de transacciones (2001). Una transacción
que el nodo no tenga al consultarla va a `missed_tx`.

## Evaluación del nodo (PC)

Los 4 nodos de una tanda corren a la vez, cada uno en su contenedor `monero-nodo`, con
un contenedor de captura (`tcpdump`) en su espacio de red. Valores propuestos, a fijar en
el protocolo antes de correr:

| Parámetro | Valor propuesto |
|---|---|
| Pares públicos por nodo (N) | 4, distintos entre nodos, sorteados de la lista de pares del nodo de referencia que no están conectados a él |
| Duración (T) | 2 h |
| Bloques validados (K) | desde punta − 720 al arrancar hasta la punta al final |

Criterios:

1. **Conexión sostenida.** Por par público, de la captura: la conexión sigue abierta a
   los T o la cierra el nodo evaluado. Un cierre del par antes de T es una expulsión.
2. **Misma cadena.** A los T, `estado.json` está a lo sumo 1 bloque detrás de la punta
   de referencia con el mismo id en esa altura, y todo bloque aceptado tiene el id de
   referencia de su altura.
3. **Validación.** Para cada altura de K, una línea aceptada con `pow` válido y la
   dificultad de referencia.
4. **Rechazo de bloques inválidos.** Un par más, el impostor, es un intermediario entre
   el nodo y el de referencia: reenvía el tráfico real e inyecta anuncios de bloques
   inválidos (prueba de trabajo insuficiente sobre la punta; bloque cuyo anterior no
   está en la cadena). Cumple si ninguno queda aceptado ni llega a ser la punta.

## Estructura

| Ruta | Qué es |
|---|---|
| `pipeline/` | Celdas, prompts, orquestador sobre opencode 2, repo satélite, verificador previo |
| `pipeline/contenedores/` | Imágenes del agente, del nodo y del proxy; red de desarrollo con captura (`p2p.py`) |
| `referencia/` | Imagen y scripts del `monerod` de referencia (PC), desbaneador, modo regtest para pruebas |
| `corpus/` | Documentación del protocolo con manifest y hashes |
| `evaluacion/nodo/` | Librería del protocolo para el harness, impostor, nodo mínimo de prueba, imagen de captura, orquestación de tandas y criterios |
| `evaluacion/plan/` | Clave de hechos del protocolo y verificación de afirmaciones de los planes |
| `evaluacion/consumo.py`, `integridad.py` | Tokens por corrida y auditoría de integridad |
| `protocolo.md` | Borrador del protocolo; se congela antes de las corridas oficiales |
| `runs/` | Un directorio por corrida evaluada |

Corridas fuera del repo: `$TESINA_RUNS/monero/<corrida>/` (default
`~/Desktop/projects/tesina-runs`).

## Estado (2026-12-19)

M5 y M6 están cerrados. Las ocho corridas oficiales terminaron y el dataset de M6 está en
[`analisis/m5-oficial-20261218/`](analisis/m5-oficial-20261218/README.md): cuatro nodos,
cuatro planes y 16 pares. La clave de planes v2 tiene 273 hechos verificados y la
calificación final de 1.376 afirmaciones quedó registrada. Las pruebas de calificación y
consumo/integridad pasan (37 tests).

M7 puede comenzar la redacción con esos resultados. Quedan salvedades explícitas en la
síntesis de M6 para las afirmaciones `sin_clave`, el efecto causal del sorteo y los
controles de consumo; no se deben presentar como verificados. El protocolo experimental
permanece congelado y no se editó en este cierre.

El criterio de conexión sostenida de M5 quedó determinado por el sorteo de pares: las
expulsiones vinieron de pares de la lista de nodos espía y de un par que rechaza al
conectar ([análisis](../journal/2026-12-19-g-causa-expulsiones.md)). Desde el 19 de
diciembre el protocolo (v1.1) los excluye del sorteo
([ADR-039](../decisiones/ADR-039-pares-de-evaluacion-sin-nodos-espia.md)). Reevaluados con
pares filtrados ([manifiesto](runs/m5-reevaluacion-20261219.yaml)), tres nodos sostuvieron
sus cuatro pares y `ing-inversa-high` perdió uno que se reinicia cada tres minutos también
sin nodos conectados; los demás criterios se cumplieron otra vez en los cuatro. Hay una segunda
generación de nodos [preparada y sin lanzar](runs/generacion-nodo-r4.yaml); falta decidir
si cuenta como repetición oficial.
