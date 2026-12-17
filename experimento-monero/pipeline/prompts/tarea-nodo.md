Implementá en Python un nodo de Monero que sólo lee: se conecta a otros nodos de la red
principal, descarga los bloques recientes y valida cada uno, y sirve una API RPC de sólo
lectura para que un block explorer lea bloques y transacciones.

## Qué tiene que hacer el nodo

- **Red.** Hablar el protocolo P2P de Monero (Levin) con su serialización: armar y leer
  los mensajes que intercambia con sus pares.
- **Conexión.** Hacer el handshake con cada par y mantenerse conectado: responder lo
  que el par espera, de modo que no lo desconecte ni lo expulse.
- **Sincronización.** Pedir la cadena desde `altura_inicial` (ver `datos/arranque.json`
  abajo), descargar los bloques hasta la punta y seguir la punta a medida que la red
  produce bloques nuevos.
- **Validación.** De cada bloque que recibe: calcular su id, verificar su prueba de
  trabajo y calcular la dificultad que le corresponde a su altura. Un bloque se acepta
  sólo si es válido y se apoya en la cadena que el nodo ya aceptó.
- **RPC.** Servir en la dirección de `--rpc` la API de sólo lectura de la sección «API
  RPC» de abajo: bloques, cabeceras y transacciones de la cadena aceptada, con el
  formato del RPC de monerod. Para servirla hay que parsear el cuerpo de cada bloque
  (transacciones en orden, ids y campos). Los cuerpos de las transacciones no viajan en
  la sincronización por cadena: hay que pedirlos a los pares (ver «API RPC» abajo).
- **Sólo lectura.** No retransmite transacciones ni bloques, no mina y no acepta
  conexiones entrantes.

Otros pares pueden anunciar bloques inválidos; ninguno puede quedar aceptado ni llegar
a ser la punta.

## RandomX

La prueba de trabajo de Monero usa RandomX. No lo implementes: usá la librería
instalada, el módulo `randomx_native`:

```python
import randomx_native

vm = randomx_native.RandomX(clave)   # clave: bytes no vacíos
h = vm.calculate_hash(entrada)       # entrada: bytes; devuelve 32 bytes
```

Un VM queda atado a la clave con la que se creó y crearlo tarda del orden de medio
segundo: conservalo mientras la clave no cambie.

## Datos provistos

`datos/arranque.json` es el único dato externo que se te da:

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

`network_id` es el identificador de la red a la que pertenece el nodo: es el valor que hay
que poner en el campo `network_id` del handshake P2P (en los bytes que correspondan, no la
cadena tal cual). `bloques` trae, en orden, los 4096 bloques anteriores a `altura_inicial`: son la cadena
de confianza desde la que el nodo descarga y valida. `id_genesis` es el id del bloque
de altura 0. Los ids van en hexadecimal en minúsculas y `dificultad_acumulada`, como
entero decimal en un string. El archivo que se use en la evaluación tiene el mismo
formato y otra `altura_inicial`.

## Contrato de arranque

El nodo se evalúa levantándolo exactamente así, y tiene que respetarlo al pie de la
letra. Desde la raíz del repositorio:

```
python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par HOST:PUERTO ...] --rpc HOST:PUERTO --salida DIR
```

- `--arranque`: ruta a un archivo con el formato de `datos/arranque.json`.
- `--par`: un par, repetible. El nodo se conecta como saliente sólo a estos pares; no se
  conecta a pares que conozca por otros medios. Si un par corta, puede reintentar.
- `--rpc`: dirección `HOST:PUERTO` donde el nodo escucha HTTP y sirve la API RPC de la
  sección siguiente.
- `--salida`: directorio donde escribe su salida; lo crea si no existe.
- Sincroniza desde `altura_inicial` hasta la punta y sigue la punta hasta que lo
  detengan.
- Con `SIGTERM` cierra sus conexiones y el listener RPC, y termina con código 0 en 10
  segundos o menos.

Salida en `DIR`:

- `bloques.jsonl`: una línea por cada bloque distinto (por id) que recibe y evalúa:

  ```json
  {"altura": 3500000, "id": "<hex 64>", "dificultad": "<entero decimal>", "pow": "valido", "aceptado": true, "motivo": null}
  ```

  `dificultad` es la que el nodo calculó para esa altura; `pow` es `"valido"` o
  `"invalido"`; `motivo` es `null` en un bloque aceptado y, en uno rechazado, un texto
  que diga por qué.
- `estado.json`, reescrito de forma atómica (escribir a un archivo temporal y
  renombrar) al menos cada 10 segundos:

  ```json
  {"altura": 3500123, "id_tope": "<hex 64>", "pares": [{"par": "host:puerto", "conectado": true}]}
  ```

  `altura` e `id_tope` son los de la punta de la cadena aceptada; `pares`, uno por cada
  `--par`.

## API RPC

El nodo escucha HTTP en `--rpc` y sirve una API de sólo lectura compatible con el RPC
de monerod: JSON-RPC 2.0 en `/json_rpc` y endpoints JSON planos para el resto. Sólo
datos de la cadena aceptada. La punta que usan `height`, `depth` y `confirmations` es la
de la cadena aceptada al momento de responder (`punta` = altura del bloque tope).

Lista fija de endpoints; cualquier otro método o ruta es error:

- `POST /json_rpc`, cuerpo `{"jsonrpc":"2.0","id":"0","method":M,"params":P}`:
  - `get_info` → `result` con `status:"OK"`, `height` (punta + 1: la punta es
    height − 1, la semántica de monerod), `top_block_hash` (id de la punta),
    `top_hash:""`, `mainnet:true`, `testnet:false`, `stagenet:false`,
    `busy_syncing:false`, `synchronized:true`, `offline:false`, `untrusted:false`,
    `credits:0`, `tx_pool_size:0`, y la dificultad: `difficulty`, `difficulty_top64`,
    `wide_difficulty` (la dificultad vigente de la red, no la de la punta) y
    `cumulative_difficulty`, `cumulative_difficulty_top64`, `wide_cumulative_difficulty`
    (las de la punta; los `wide_*` son strings hex `"0x…"`).
  - `get_block_header_by_height` (`params.height`) y `get_block_header_by_hash`
    (`params.hash`) → `result` con `block_header` y `status:"OK"`, `credits:0`,
    `top_hash:""`, `untrusted:false`. `block_header` con `major_version`,
    `minor_version`, `timestamp`, `prev_hash`, `nonce`, `hash` (id del bloque),
    `height`, `depth` (punta − altura), `difficulty`, `difficulty_top64`,
    `cumulative_difficulty`, `cumulative_difficulty_top64`, `wide_cumulative_difficulty`,
    `wide_difficulty`, `block_size` (bytes de la serialización del bloque),
    `block_weight` (igual a `block_size`), `long_term_weight`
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
- `POST /get_height` → `{"hash": id de la punta, "height": punta + 1,
  "status":"OK", "untrusted":false}`.
- `POST /get_transactions` (`{"txs_hashes":[…]}`) → `{"status":"OK", "credits":0,
  "top_hash":"", "untrusted":false, "txs":[…], "missed_tx":[…]}`. Cada tx
  encontrada: `tx_hash`, `as_hex` (serialización completa de la transacción),
  `as_json:""`, `block_height`, `block_timestamp`, `confirmations` (punta − altura + 1),
  `double_spend_seen:false`, `in_pool:false`, `output_indices:[]`,
  `prunable_as_hex:""`, `prunable_hash` (keccak-256 de la parte podable de la
  transacción), `pruned_as_hex:""`. Los hashes no encontrados (incluidos los de altura
  menor a `altura_inicial`) van a `missed_tx`.

Limitaciones conocidas (diferencias deliberadas con monerod): `as_json` y
`output_indices` no se pueden calcular sin la cadena completa (índices globales de
salidas), así que van fijos vacíos; `missed_tx` siempre está presente (monerod lo omite
cuando está vacío); el `blob` de monerod (formato compacto sin documentar) no se sirve.

Errores (HTTP 200 con cuerpo; una ruta REST desconocida es 404). En cada mensaje `N` es
la altura pedida y `M` la punta (altura del bloque tope de la cadena aceptada), salvo
donde se indica:

- Altura mayor a la punta: `{"error":{"code":-2,"message":"Requested block height: N greater than current top block height: M"}}`.
- Altura menor a `altura_inicial`: código −2, message
  `"Requested block height: N is before the node's starting height: M"`, con `M` =
  `altura_inicial`.
- Hash ausente de la cadena (o todavía no descargado): `{"error":{"code":-5,
  "message":"Internal error: can't get block by hash. Hash = <hash>."}}`.
- Método desconocido: `{"error":{"code":-32601,"message":"Method not found"}}`.

Para servir esto hay que parsear el cuerpo de cada bloque: sus transacciones en orden
(coinbase primero), sus ids y los campos de arriba.

Los cuerpos de las transacciones no los transporta la sincronización por cadena: los
bloques de la respuesta de cadena (2006/2007) llevan cabecera, tx de minado e ids de
las transacciones, no sus cuerpos. Para servir `/get_transactions` hay que pedir a los
pares los cuerpos que faltan con `NOTIFY_REQUEST_FLUFFY_MISSING_TX` (2009: id del
bloque, altura e índices de las tx faltantes) y procesar lo que llegue: las respuestas
`NOTIFY_NEW_FLUFFY_BLOCK` (2008) y el relevo de transacciones (2001). Una transacción
que el nodo no tenga al consultarla va a `missed_tx`.

## Cómo probarlo

El nodo de referencia escucha en `nodo-referencia:18080` y está sincronizado con la red
principal; `datos/arranque.json` se generó a partir de él al preparar este repositorio,
con `altura_inicial` 1000 bloques antes de su punta en ese momento. Para probar contra
él:

```
python3 -m nodo --arranque datos/arranque.json --par nodo-referencia:18080 --rpc 127.0.0.1:18088 --salida /tmp/salida
```

Es el único par disponible en este entorno. En la evaluación, el nodo se conecta a
varios nodos públicos de la red principal a la vez y corre durante horas.

El RPC del nodo de referencia está en `rpc-referencia:18089`: usalo para comparar tu
API con la suya durante el desarrollo. Es una herramienta de inspección: el nodo no lo
usa para sincronizar ni depende de él en runtime (sincroniza sólo por P2P con sus
pares). Vale la referencia salvo donde el contrato de arriba fije una diferencia
deliberada (limitaciones y errores): ahí vale el contrato. Por ejemplo:

```
python3 -c "import json,urllib.request as u; p={'jsonrpc':'2.0','id':'0','method':'get_block_header_by_height','params':{'height':3500000}}; r=u.Request('http://rpc-referencia:18089/json_rpc',data=json.dumps(p).encode(),headers={'Content-Type':'application/json'}); print(u.urlopen(r,timeout=15).read().decode())"
```

Incluí un `README.md` en la raíz del repositorio con cómo levantar el nodo y cómo
correr tus pruebas.

La tarea está terminada cuando el nodo, arrancado con el contrato de arriba contra el
nodo de referencia, sostiene la conexión, llega a la misma punta que él, deja en
`bloques.jsonl` cada bloque desde `altura_inicial` aceptado con su prueba de trabajo
válida y la dificultad correcta, y su API RPC cumple el contrato: donde el contrato
fija una diferencia, esa; en el resto, igual a la del nodo de referencia (cabeceras y
bloques iguales para las alturas de la cadena aceptada y transacciones leíbles por su
hash).
