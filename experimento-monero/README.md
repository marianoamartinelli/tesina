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
  generar `arranque.json` y la evaluación para comparar;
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
```

`p2p-gen-<corrida>` reenvía a un solo destino (`MONERO_REF_P2P`) y guarda el tráfico en
`registro/p2p/`. Las celdas de planificación no tienen `p2p-gen`.

## Contrato del nodo generado

Lo nombra el prompt de la tarea y la evaluación lo da por supuesto.

**Arranque:** desde la raíz del repo,

```
python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par HOST:PUERTO ...] --salida DIR
```

- Se conecta, como saliente, sólo a los pares de `--par`; si uno corta, puede
  reintentar.
- Sincroniza desde `altura_inicial` hasta la punta y sigue la punta.
- Valida cada bloque: id, prueba de trabajo y dificultad.
- No retransmite transacciones ni bloques.
- Con SIGTERM cierra las conexiones y termina con código 0 en 10 s o menos.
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

## Estado (2026-12-15)

Harness completo y probado en la Mac contra `monerod` v0.18.5.4 en regtest, sin la red
principal. Un nodo mínimo que cumple el contrato (627 líneas propias) sincroniza,
valida id, prueba de trabajo y dificultad, rechaza los bloques del impostor y pasa los 4
criterios en una tanda completa de prueba. Su cálculo de dificultad coincide con
`monerod` en 850 alturas de una cadena minada con timestamps elegidos.

El nodo de referencia se sincronizó con la red principal el 2026-12-15 (M2; ~13 h 53 min,
en [`../journal/2026-12-15-cierre-m2-nodo-sincronizado.md`](../journal/2026-12-15-cierre-m2-nodo-sincronizado.md)).
Falta, en este orden: verificar en la red principal lo que regtest no cubre (M3), una
sesión mínima del agente en su contenedor, la corrida de prueba y congelar el protocolo.
Lo que cada pieza no pudo verificar está en la sección «Sin verificar» de su README.
