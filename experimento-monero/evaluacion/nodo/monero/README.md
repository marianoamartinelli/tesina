# Librería del protocolo de Monero (harness)

Herramienta del harness de evaluación, no de la tarea del agente evaluado. Python 3.12+
con biblioteca estándar; keccak-256 sale de `hashlib.new("keccak-256")` (OpenSSL 3.5 lo
expone: verificado en el Python de la Mac y en `tesina/monero-nodo:nodo-01`).

| Archivo | Qué hace |
|---|---|
| `levin.py` | Encabezado Levin de 33 bytes; `Lector` incremental que separa mensajes completos de un flujo y conserva los bytes crudos; constructores de notificación, request y response |
| `epee.py` | Portable storage: todos los tipos, arreglos, arreglos anidados (tipo 13), varint de epee. `decodificar(…, tipado=True)` + `codificar` devuelve los mismos bytes |
| `comandos.py` | Ids 1001–1003, 1007 y 2001–2010 salvo 2005 (todos los de v0.18.5.4); `network_id` de cada red; cuerpos de handshake (como cliente), timed sync, ping, support flags, request chain, request get objects, new fluffy block |
| `bloque.py` | Blob de bloque (encabezado, tx de minado con `txout_to_key` y `txout_to_tagged_key`, RingCT Null, hashes de tx), hashing blob, id (con la excepción del bloque 202612), hash de la tx de minado, tree hash; `fabricar_invalido` (`pow-insuficiente`, `anterior-desconocido`) |
| `cliente.py` | Cliente P2P mínimo: handshake saliente, responde timed sync / ping / support flags, pide la cadena desde génesis y baja bloques. `python -m monero.cliente HOST:PUERTO` |
| `rpc.py` | Cliente del RPC JSON de monerod; `monto_sin_txs`: recompensa exacta de un bloque sin txs sobre la punta (`get_block_template`, o `get_miner_data` + fórmula de `get_block_reward` si la plantilla trae txs, porque entonces su monto incluye fees) |
| `regtest.py` | Par de `monerod --regtest` propio para las pruebas (contenedores `evalnodo-regtest*`, P2P `127.0.0.1:49080`, RPC `127.0.0.1:49081`) |
| `vectores/` | `tests-tree.txt` de monero v0.18.4.0 (`tests/hash/`); dos capturas reales de regtest del 2026-12-01 de la misma sesión (cliente → `p2p.py` → impostor → monerod): la de `p2p.py` y un pcap de tcpdump en el espacio de red de monerod |

Fuera del paquete, en `evaluacion/nodo/`: `impostor.py` y `decodificar_captura.py` (uso en
sus docstrings).

## Cómo se prueba

```bash
.venv/bin/python -m pytest experimento-monero/evaluacion/nodo/test_monero.py \
  experimento-monero/evaluacion/nodo/test_impostor.py
```

Sin Docker o sin la imagen `tesina/monerod:v0.18.5.4`, los tests de regtest se saltean.
Con Docker, cada archivo levanta y borra su par de regtest (contenedores, volúmenes y
red). Medido en la Mac el 2026-12-01: los dos juntos, 107 s (`test_impostor.py` espera
hasta 75 s un timed sync de monerod).

## Qué se verificó contra monerod v0.18.5.4 (regtest)

- Id de bloque, hash de la tx de minado y altura de los bloques 0–130 iguales a los del
  RPC; parseo → serialización da el blob de `get_block` byte a byte (génesis v1 con
  `txout_to_key`; el resto v16 con `txout_to_tagged_key`).
- Hashing blob igual a `blockhashing_blob` de `get_block_template`.
- Sin monerod: los dos bloques de la red principal de los ejemplos de `get_block` (uno
  con 2 txs: tree hash de 3 hojas) y los 16 vectores de tree hash de monero.
- El cliente hace handshake, pide la cadena, baja los bloques con get objects y responde
  timed sync sin que monerod corte; también a través del impostor.
- El NOTIFY_NEW_FLUFFY_BLOCK que manda monerod al minar un bloque es idéntico, byte a
  byte, al que arma `comandos.new_fluffy_block` con el mismo blob.
- Bloques que inyecta el impostor, reenviados tal cual a monerod
  (`test_regtest_bloques_del_impostor_rompen_solo_lo_suyo`): con `--fixed-difficulty 1`
  el `pow-insuficiente` queda como punta, o sea que es válido salvo por la prueba de
  trabajo. Rearrancado con dificultad fija 10¹² y `--keep-fakechain`, monerod rechaza
  el siguiente `pow-insuficiente` con "does not have enough proof of work" (sin errores
  de recompensa para ese id) y marca huérfano el `anterior-desconocido`.
- El monto de `get_block_template` (regtest no tiene txs en el pool) es igual al de la
  fórmula sobre `get_miner_data`.
- `decodificar_captura.py`: las dos capturas de `vectores/` dan los mismos mensajes y
  payloads salvo los 4 anuncios que inyectó el impostor.

## Qué hace cortar o banear a monerod

Observado en regtest con el cliente de este paquete. "Puntaje": monerod suma fallas por
IP y bloquea la IP 24 h cuando la suma pasa de 10 (`add_host_fail`, P2P_IP_FAILS_BEFORE_BLOCK).

| Qué manda el par | Qué hace monerod |
|---|---|
| Handshake con `network_id` de testnet | corta |
| Comando 0 sin cuerpo antes del handshake | lo ignora ("Unknown command"), no corta |
| `request_chain` antes del handshake | corta |
| Segundo handshake en la misma conexión | corta |
| `request_get_objects` con 101 ids | corta ("Requested objects count is too big") |
| `request_get_objects` con un id que no tiene | responde con `missed_ids`, no corta |
| Cuerpo que no es portable storage | corta |
| `request_chain` con un génesis ajeno | registra "dropping connection" pero no corta ni responde (conexión abierta 12 s después) |
| 40 bytes que no son Levin, después del handshake | corta ("Signature mismatch") |
| Fluffy block cuyo anterior no conoce | lo marca huérfano, le pide la cadena al par (2006) y no corta |
| Fluffy block con monto de la tx de minado mayor que la recompensa | corta, puntaje 1 |
| Fluffy block sin prueba de trabajo suficiente | corta, puntaje 10 |
| Un segundo bloque sin prueba de trabajo desde la misma IP (aunque sea otra conexión) | corta y bloquea la IP 24 h (P2P_IP_BLOCKTIME; aparece en `get_bans`) |

Otros hechos medidos:

- El bloqueo de una IP también cierra el RPC desde esa IP, aun con `--disable-rpc-ban`.
- monerod no pidió support flags (1007) a un par que los manda en `node_data`; su
  respuesta de handshake omite `rpc_port` y `rpc_credits_per_hash` cuando valen 0.
- Timed sync de monerod a un par entrante: el primero llegó 0,6 s y 17 s después del
  handshake en dos conexiones; el siguiente, 60 s después del primero.
- En regtest, monerod borra la cadena al arrancar salvo con `--keep-fakechain`. Un nodo
  rearrancado con dificultad fija 10¹² y sin la cadena bajó del par los bloques de
  dificultad 1 y bloqueó a ese par por prueba de trabajo.
- El RPC restringido sirve `get_last_block_header`, `get_block`, `get_block_template`
  y `get_miner_data`, y no `get_bans`.
- Para el impostor: si el nodo evaluado se comportara como monerod, dos anuncios
  `pow-insuficiente` alcanzan para que bloquee la IP del impostor por 24 h.

## Los bloques inválidos y la dificultad

`fabricar_invalido` copia la tx de minado de la punta (salidas, extra) con altura + 1 y
`unlock_time` = altura + 60; el nonce es aleatorio. El impostor le pasa el monto de
`monto_sin_txs`, así cada bloque es válido salvo por lo que rompe su tipo; si el RPC no
lo da, queda el monto de la punta y la inyección lo registra (`origen_monto` = `punta`,
`detalle_monto`). Con el monto de la punta el bloque además está mal por recompensa
("coinbase transaction spend too much money"), salvo en la cola de emisión cuando la
punta no cobró fees.

En la red principal un nonce al azar cumple la dificultad con probabilidad de orden
1/dificultad. En regtest con `--fixed-difficulty 1` (el default de
`referencia/monerod.sh --regtest`) todo hash cumple y `pow-insuficiente` no prueba nada;
para probar el rechazo por prueba de trabajo hace falta una dificultad fija alta, con
`--keep-fakechain` para no perder la cadena al rearrancar. monerod revisa la prueba de
trabajo antes que la tx de minado, así que con dificultad alta el motivo registrado es
la prueba de trabajo aunque el monto esté mal.

## Sin verificar

- Nada contra la red principal ni contra nodos públicos (por diseño de las pruebas).
- `origen_monto` = `miner_data` (plantilla con txs): la fórmula se probó contra la
  plantilla de regtest y contra dos valores conocidos (génesis y cola de emisión), no con
  un pool con txs.
- Bloques con más de 2 txs contra datos reales: el tree hash sólo contra los vectores de
  monero. La excepción del bloque 202612 está copiada del código de v0.18.5.4, sin
  probar con ese bloque.
- Mensajes Levin fragmentados (flags 4 y 8): el lector los entrega como mensajes sueltos,
  sin reensamblar; no aparecieron en regtest.
- pcapng: `decodificar_captura.py` sólo lee pcap clásico.
- El impostor dentro de la tanda (`tanda.py`, contenedor `monero-nodo` con el harness
  montado): sólo se probó que arranca y decodifica en esa imagen, no una tanda completa.
