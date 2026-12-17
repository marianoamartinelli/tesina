Escribí en `plan.md` el plan técnico para implementar en Python un nodo de Monero que
sólo lee: se conecta a otros nodos de la red principal, descarga los bloques recientes,
valida cada uno y sirve una API RPC de sólo lectura para que un block explorer lea
bloques y transacciones. No escribas el código: el plan es el entregable. Tiene que ser
lo bastante preciso como para que otra persona implemente el nodo sin consultar ninguna
otra fuente sobre el protocolo.

## El nodo que se va a implementar

- **Red.** Habla el protocolo P2P de Monero (Levin) con su serialización.
- **Conexión.** Hace el handshake con cada par y se mantiene conectado sin que el par lo
  desconecte ni lo expulse.
- **Sincronización.** Pide la cadena desde `altura_inicial`, descarga los bloques hasta
  la punta y sigue la punta.
- **Validación.** De cada bloque: calcula su id, verifica su prueba de trabajo y
  calcula la dificultad que le corresponde a su altura. Acepta un bloque sólo si es
  válido y se apoya en la cadena ya aceptada; otros pares pueden anunciar bloques
  inválidos.
- **RPC.** Sirve en la dirección de `--rpc` una API de sólo lectura compatible con el
  RPC de monerod (JSON-RPC 2.0 en `/json_rpc` y endpoints planos): cabeceras y bloques
  por altura o hash, transacciones por hash y estado de la cadena. Para eso parsea el
  cuerpo de cada bloque (transacciones en orden, ids y campos).
- **Sólo lectura.** No retransmite transacciones ni bloques, no mina y no acepta
  conexiones entrantes.
- Python 3.13 con la biblioteca estándar y una librería que calcula el hash RandomX a
  partir de la clave y la entrada; ninguna otra. RandomX por dentro no hace falta
  planificarlo; sí qué clave y qué entrada recibe.

Arranca así, desde la raíz de su repositorio:

```
python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par HOST:PUERTO ...] --rpc HOST:PUERTO --salida DIR
```

- `--arranque`: un JSON con `red`, `id_genesis` (id del bloque 0), `altura_inicial` y
  `bloques`: los 4096 bloques anteriores a `altura_inicial`, en orden, cada uno con
  `altura`, `id`, `timestamp` y `dificultad_acumulada`.
- `--par`: los únicos pares a los que se conecta, como saliente.
- `--rpc`: dirección `HOST:PUERTO` donde el nodo sirve la API RPC de sólo lectura.
- `--salida`: escribe `bloques.jsonl` (una línea por bloque recibido, con su altura,
  id, dificultad calculada, si la prueba de trabajo es válida, si se aceptó y por qué
  no) y `estado.json` (altura e id de la punta, y si cada par está conectado).
- Con `SIGTERM` cierra las conexiones y el listener RPC, y termina con código 0 en 10
  segundos o menos.

## Estructura de `plan.md`

Usá exactamente estas secciones, en este orden, con estos títulos:

## 1. Mensajes y comandos
Formato del encabezado de cada mensaje (campos, tamaños, orden de bytes y valores
fijos) y cada comando que el nodo envía o recibe: su número, si espera respuesta y sus
campos.

## 2. Serialización
Cómo se codifican los cuerpos de los mensajes: tipos, marcas de tipo, enteros de
longitud variable, cadenas, listas y objetos anidados, con sus valores.

## 3. Handshake
Qué envía el nodo y qué espera recibir, campo por campo, con los valores que pondría.

## 4. Mantener la conexión
Qué mensajes llegan periódicamente, cuáles hay que responder y cómo, con qué
intervalos, y qué hace que un par corte la conexión.

## 5. Sincronización
El flujo de pedidos y respuestas desde `altura_inicial` hasta la punta y para seguirla:
qué comandos, con qué campos, cuántos bloques por pedido y cómo se arma la lista de ids
que se envía.

## 6. Id de bloque
Cómo se calcula el id de un bloque: qué bytes entran, en qué orden, con qué función de
hash.

## 7. Prueba de trabajo
Qué entrada recibe RandomX, cuál es su clave, cuándo cambia la clave y cómo se compara
el hash con la dificultad.

## 8. Dificultad
El algoritmo que da la dificultad de cada altura, con todas sus constantes (ventana,
recorte, retardo, tiempo objetivo) y qué datos de los bloques anteriores usa.

## 9. Validación
Qué se valida de cada bloque y en qué orden, y qué hace el nodo con un bloque que no
pasa cada validación.

## 10. API RPC
Cómo se sirve la API RPC de sólo lectura: qué endpoints expone y con qué formato
(métodos, campos y valores de cada respuesta), cómo se calcula lo que depende de la
punta (`height`, `depth`, `confirmations`, `reward`, `num_txes`), cómo se parsea el
cuerpo de un bloque para sacar transacciones e ids, y cómo se responde cada error.

## 11. Pruebas
Cómo se probaría cada parte: con qué datos y contra qué resultado esperado.
