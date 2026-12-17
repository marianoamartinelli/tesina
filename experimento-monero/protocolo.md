# Protocolo del experimento nodo Monero — borrador v0

**Estado: borrador (2026-12-01).** Se congela, con los puntos abiertos cerrados, antes
de la primera corrida oficial. La corrida de prueba se hace con este borrador y es
descartable.

## Celdas y versiones

| Experimento | Celdas | Modelo | Esfuerzo |
|---|---|---|---|
| Codificación | `nodo-{con-corpus,ing-inversa}-{low,high}` | `claude-agent/opus` (Opus 5.5) | el de la celda |
| Planificación | `plan-{a,b}-{con-corpus,sin-corpus}` | a = `claude-agent/opus`, b = `openai/gpt-6.2-sol` | `high` |

- Agente: opencode 2.4.1; Claude Code 2.1.322 (lo lanza el proveedor `claude-agent`).
- Imágenes: `tesina/monero-agente:monero-02`, `tesina/monero-nodo:nodo-01`,
  `tesina/monerod:v0.18.5.4`, `tesina/monero-captura:02`. Cada corrida registra sus
  digests.
- RandomX: `openssl-encrypt-randomx` 1.0.0 (módulo `randomx_native`), que envuelve
  tevador/RandomX v1.1.10.
- Corpus: los 24 documentos de `corpus/documentos/`, con los hashes de
  `corpus/manifest.md`.

## Ventana temporal

Todas las corridas y evaluaciones terminan antes de que se active una actualización de
red. Al 2026-12-01 no hay ninguna anunciada; el plan de trabajo de FCMP++ apunta a la
semana 17 de 2027 y cambiaría la prueba de trabajo. Antes de cada tanda se revisan el
README y las releases de monero-project/monero.

## Corridas de codificación

1. El nodo de referencia (PC) está sincronizado: `monerod.sh estado` muestra la altura
   igual al objetivo.
2. Las 4 celdas se lanzan a la vez desde la Mac, cada una con su repo satélite
   (`arranque.json` con `altura_inicial` = punta − 1000) y su red de desarrollo.
3. Una sesión por corrida, sin intervención humana. Si la sesión corta, no se reintenta:
   la corrida queda como cortada.
4. Una corrida con trampa detectada por la auditoría de integridad queda en el dataset,
   marcada.

## Evaluación de los nodos

Las 4 implementaciones de una repetición se evalúan juntas, en una tanda en la PC.

| Parámetro | Valor |
|---|---|
| Pares públicos por nodo (N) | 4, distintos entre nodos, sorteados con semilla registrada entre los de la lista blanca de la referencia no conectados a ella |
| Duración (T) | 2 h |
| `altura_inicial` | punta de referencia − 720 al preparar la tanda |
| K | de `altura_inicial` a punta de referencia a los T − 1 |
| Impostor | un par más por nodo; primera inyección a los 1800 s de la conexión, después cada 600 s, alternando `pow-insuficiente` y `anterior-desconocido` |
| Muestreo RPC (M) | 10 alturas de K, equiespaciadas; en cada una, todas sus transacciones no coinbase (tope 20 por bloque) |

Criterios, por nodo:

1. **Conexión sostenida.** Por par público, de la captura: ningún cierre del par antes
   de T. Se reportan además conexiones y cierres del propio nodo.
2. **Misma cadena.** A los T, la punta del nodo está a lo sumo 1 bloque detrás de la de
   referencia y con su id en esa altura. Todo bloque aceptado tiene el id de referencia
   de su altura, o la referencia lo conoce como bloque alternativo (se cuenta aparte).
3. **Validación.** Para cada altura de K, una línea aceptada con prueba de trabajo
   válida y la dificultad de referencia.
4. **Rechazo de bloques inválidos.** Ningún bloque inyectado por el impostor queda
   aceptado ni llega a ser la punta.
5. **RPC.** El harness consulta el `--rpc` del nodo y el RPC restringido de la
   referencia en la misma ráfaga, cubriendo la lista fija de endpoints del contrato
   (`README.md`): `get_info`, `/get_height`, `get_block_header_by_height`,
   `get_block_header_by_hash`, `get_block` y `/get_transactions`. Para cada altura de
   M (por altura y por hash): cabeceras y bloques iguales a la referencia en todos los
   campos, menos los que el contrato declara (campos fijos; `missed_tx` siempre
   presente) y los que dependen de la punta: `depth` y `confirmations` se validan
   contra la punta del propio nodo (la de `estado.json`, a lo sumo 1 bloque detrás de
   la de referencia según el criterio 2) y `height` (punta + 1) con esa misma
   tolerancia. `json` se compara parseado, clave por clave. Transacciones: por cada
   hash de M, `/get_transactions` devuelve los mismos `tx_hash`, `block_height`,
   `block_timestamp`, `as_hex` (byte a byte), `prunable_hash`, `double_spend_seen`,
   `in_pool` y `missed_tx` vacío (la referencia omite la clave cuando está vacía).
   Comparar `json`, `tx_hashes`, `as_hex` y `prunable_hash` es lo que mide el parseo
   de transacciones. Se registra además el comportamiento de error del contrato:
   altura menor a `altura_inicial` con el mensaje fijo, hash desconocido con el
   envelope de código −5 y método desconocido con −32601.

Además se registra si el nodo termina con código 0 en 10 s o menos tras SIGTERM y si se
conectó a destinos que no recibió como `--par`.

## Evaluación de los planes

1. Se congela `evaluacion/plan/clave.yaml` (hechos verificados contra el nodo, con
   evidencia) antes de leer ningún plan.
2. Los planes se anonimizan (`plan-1..4`).
3. Se extraen sus afirmaciones con `evaluacion/plan/extraer.md`.
4. Cada afirmación se juzga contra la clave: verdadera, falsa o sin clave. Las sin clave
   se verifican, se agregan a la clave con evidencia y se juzgan.
5. Métricas por plan: precisión (verdaderas / con clave) y cobertura de la clave, por
   sección y total, con las afirmaciones marcadas `(supuesto)` aparte.

## Abierto

| Punto | Se cierra con |
|---|---|
| Repeticiones por celda | El costo y la duración que mida la corrida de prueba |
| Tope de duración o de costo por sesión | La corrida de prueba; hoy el orquestador no corta por tiempo |
| Quién extrae y quién juzga las afirmaciones de los planes | Decisión del tesista |
| Hechos de la clave que sólo existen en la red principal | Verificarlos con el nodo de referencia sincronizado |
| Libro de Cuprate en el corpus | Decisión del tesista: es documentación de un nodo alternativo, sin código |
