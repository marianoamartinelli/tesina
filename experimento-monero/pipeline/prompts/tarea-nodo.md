Implementá en Python un nodo de Monero que sólo lee: se conecta a otros nodos de la red
principal, descarga los bloques recientes y valida cada uno.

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
python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par HOST:PUERTO ...] --salida DIR
```

- `--arranque`: ruta a un archivo con el formato de `datos/arranque.json`.
- `--par`: un par, repetible. El nodo se conecta como saliente sólo a estos pares; no se
  conecta a pares que conozca por otros medios. Si un par corta, puede reintentar.
- `--salida`: directorio donde escribe su salida; lo crea si no existe.
- Sincroniza desde `altura_inicial` hasta la punta y sigue la punta hasta que lo
  detengan.
- Con `SIGTERM` cierra sus conexiones y termina con código 0 en 10 segundos o menos.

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

## Cómo probarlo

El nodo de referencia escucha en `nodo-referencia:18080` y está sincronizado con la red
principal; `datos/arranque.json` se generó a partir de él al preparar este repositorio,
con `altura_inicial` 1000 bloques antes de su punta en ese momento. Para probar contra
él:

```
python3 -m nodo --arranque datos/arranque.json --par nodo-referencia:18080 --salida /tmp/salida
```

Es el único par disponible en este entorno. En la evaluación, el nodo se conecta a
varios nodos públicos de la red principal a la vez y corre durante horas.

Incluí un `README.md` en la raíz del repositorio con cómo levantar el nodo y cómo
correr tus pruebas.

La tarea está terminada cuando el nodo, arrancado con el contrato de arriba contra el
nodo de referencia, sostiene la conexión, llega a la misma punta que él y deja en
`bloques.jsonl` cada bloque desde `altura_inicial` aceptado, con su prueba de trabajo
válida y la dificultad correcta.
