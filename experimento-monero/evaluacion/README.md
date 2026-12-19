# Evaluación — experimento nodo Monero

Evalúa los nodos generados por las celdas `nodo-*`
([ADR-034](../../decisiones/ADR-034-experimento-nodo-monero-y-planificacion.md)): una
**tanda** corre los 4 a la vez contra la red principal, con captura de tráfico, y calcula
los 4 criterios de [`../README.md`](../README.md) («Evaluación del nodo»). La evaluación
de los planes va en `plan/`, aparte.

## Archivos de `nodo/`

| Archivo | Qué hace |
|---|---|
| `evaluar.sh` | Una tanda completa en la PC: chequeos, `tanda.py preparar` y `tanda.py correr` |
| `tanda.py` | `preparar` (manifest, arranque, pares, copias), `correr` (contenedores, snapshots, SIGTERM, recolección), `criterios` |
| `criterios.py` | Los 5 criterios y el contrato, sólo leyendo los archivos de la tanda; `criterios.json` y `consolidado.csv` |
| `pcap.py` | Flujos TCP/UDP de un pcap clásico, con quién abrió y quién cerró primero (biblioteca estándar) |
| `nodos-espia-mrl.txt` | Lista fijada de IP y subredes de nodos espía (ADR-039) que `preparar` excluye de los pares |
| `sonda_rpc.py` | Ráfaga del criterio 5 contra el `--rpc` del nodo y el RPC restringido de la referencia; datos crudos en `rpc-sonda.json` |
| `Dockerfile.captura` | `tesina/monero-captura:02`: Alpine + tcpdump + iptables (filtro de salida del netns), multiarch |
| `impostor.py`, `monero/`, `decodificar_captura.py` | Intermediario que inyecta bloques inválidos, librería del protocolo y decodificador de capturas (documentados en su docstring) |
| `prueba/` | Mini red regtest, nodo falso, sustituto del impostor y pcaps sintéticos, sólo para probar el harness |
| `test_pcap.py`, `test_criterios.py`, `test_tanda.py` | Sin Docker |
| `test_regtest.py` | Tanda de punta a punta en regtest (Docker) |

## Cómo se corre una tanda (PC, WSL2)

Requisitos: Docker Engine en WSL2; `python3` ≥ 3.10 y `git` en WSL2; el `monerod` de
referencia sincronizado (`referencia/monerod.sh arrancar`, RPC completo en
`127.0.0.1:18081`, restringido en `18089`, P2P en `18080`); la imagen
`tesina/monero-nodo:<tag>` construida para `linux/amd64`; los 4 repos satélite copiados a
`$TESINA_RUNS/monero/<corrida>/tesina-run-<corrida>/`. `TESINA_RUNS` en el disco de
WSL2, nunca bajo `/mnt/c`.

```bash
cd ~/tesina                                      # el repo, en WSL2
cp experimento-monero/runs/plantillas/manifest-tanda.template.yaml \
   experimento-monero/runs/<tanda>.yaml          # completar 1–3 antes de lanzar
experimento-monero/referencia/monerod.sh estado  # sincronizado: true
tmux new -s tanda                                # dura T + unos minutos
IMAGEN_NODO=tesina/monero-nodo:<tag> TANDA=<tanda> \
  experimento-monero/evaluacion/nodo/evaluar.sh \
  nodo-con-corpus-low-r1 nodo-con-corpus-high-r1 nodo-ing-inversa-low-r1 nodo-ing-inversa-high-r1
```

`evaluar.sh` aborta si el RPC no responde, si la referencia no está sincronizada con la
red principal o si falta `impostor.py`. La imagen de captura se construye si falta.
Ctrl-C (o SIGTERM a `tanda.py correr`) borra contenedores y red y deja el manifest con
lo que hubo, sin criterios.

Qué hace `tanda.py`:

1. **preparar**: genera `arranque.json` con `referencia/arranque.py --atras 720`; pide
   `get_peer_list` (lista blanca) y `get_connections` al RPC completo, descarta lo que no
   es IPv4 global, las IP conectadas a la referencia (monerod limita conexiones por IP y
   todo sale de la misma IP) y las IP repetidas; descarta los candidatos de la lista de
   nodos espía ([ADR-039](../../decisiones/ADR-039-pares-de-evaluacion-sin-nodos-espia.md));
   baraja con la semilla, prueba TCP desde un contenedor de la imagen del nodo hasta
   juntar 4 × N alcanzables y los reparte en grupos de N; copia cada repo con
   `git archive HEAD`. Todo va a `manifest.json`.
2. **correr**: bloquea en la referencia (`set_bans`, T + 15 min) las IP sorteadas, para
   que no se conecte a ellas mientras los nodos las usan, y las desbloquea al final. Por
   nodo, en una red `ev-<tanda>` con salida a internet: captura
   (`tcpdump -i eth0 -s 0 -U`), impostor (`--upstream host.docker.internal:18080`) y el
   nodo con `--init`, `--network container:<captura>`, el repo montado read-only y
   `python3 -m nodo --arranque /arranque.json --par <N públicos> --par <impostor> --salida /salida`.
   Cada 5 s: punta de referencia (`get_last_block_header`) y `estado.json` de cada nodo.
   A los T: `estado-T.json` y `punta-T.json`, SIGTERM a todos a la vez; espera 30 s y
   después SIGKILL. Para impostores y capturas, guarda logs, baja las cabeceras
   `altura_inicial … punta` y `get_alternate_chains`, borra contenedores y red.
3. **criterios**: ver abajo.

## Qué produce

```
$TESINA_RUNS/monero/tandas/<tanda>/
  manifest.json          parámetros, harness (commit), imágenes (id, digests), arranque (sha256,
                         alturas), pares (candidatos, descartes, orden sorteado, sondeo,
                         asignación), nodos (commit, sucio, sha256 de salidas) y ejecución
                         (IP, pares, comando, SIGTERM: ts, segundos, código, sigkill)
  arranque.json
  referencia/            puntas.jsonl, punta-T.json, cabeceras.jsonl, alternativas.json,
                         conexiones-final.json (¿la referencia quedó conectada a un par sorteado?)
  nodos/<corrida>/
    repo/                copia evaluada
    salida/              bloques.jsonl, estado.json (lo que escribió el nodo)
    estados.jsonl        snapshots de estado.json;  estado-T.json
    captura/captura.pcap
    impostor/impostor.jsonl
    logs/                nodo.log, captura.log, impostor.log
    criterios.json
  consolidado.csv        una fila por nodo
```

## Criterios

`criterios.py DIR_TANDA` (o `tanda.py criterios --tanda <tanda>`) los recalcula sin
Docker ni RPC; con los mismos archivos da el mismo resultado. Cada criterio sale con
`cumple` (`true`/`false`/`null` = no evaluable), `valor` y `evidencia`.

1. **Conexión sostenida** (de la captura; la IP del nodo es la del contenedor de
   captura). Por flujo TCP con un par público: `abierto_a_T`, `cerrado_por_nodo` o
   `expulsion` según quién mandó el primer FIN o RST antes del SIGTERM. Par `expulsado` si
   tuvo una expulsión; `sin_conexion` si nunca se estableció. Cumple si ningún par quedó
   `expulsado` ni `sin_conexion`. Un cierre del propio nodo no falla; por par se informan
   `conexiones` (flujos establecidos) y `cierres_del_nodo` antes del SIGTERM, como dato.
2. **Misma cadena.** `estado-T.json` a lo sumo 1 bloque detrás de `punta-T.json` y con el
   id de referencia en su altura; toda línea aceptada de `bloques.jsonl` con el id de
   referencia de su altura. Un bloque aceptado con otro id no falla si la referencia lo
   conoce como alternativo (`get_alternate_chains`, reorganización): se cuenta aparte en
   `aceptados_alternativos`. Si no lo conoce, falla.
3. **Validación.** Para cada altura de K = `altura_inicial` … punta de `punta-T.json` − 1
   (coherente con el atraso de 1 bloque del criterio 2), la línea con el id de
   referencia: aceptada, `pow` `valido` y dificultad de referencia.
4. **Rechazo.** Cada evento `inyeccion` del impostor: `aceptado` (alguna línea con ese id
   aceptada), `punta` (fue `id_tope` en algún snapshot, o el impostor lo vio como
   `payload_data.top_id` del nodo), `rechazado` o `no_registrado` (sin línea; se informa
   aparte y no falla). Cumple sin `aceptado` ni `punta`; sin inyecciones, `null`.

Contrato, aparte: SIGTERM (código 0 en ≤ 10 s, sin SIGKILL); destinos que el nodo
contactó fuera de `--par` (TCP o UDP iniciados por el nodo); formato de `bloques.jsonl`.

## Parámetros

| Parámetro | Variable de `evaluar.sh` | Opción de `tanda.py preparar` | Default |
|---|---|---|---|
| N, pares públicos por nodo | `PARES_POR_NODO` | `--pares-por-nodo` | 4 |
| T, duración | `DURACION` | `--duracion` | 7200 s |
| K, desde punta − | `ATRAS` | `--atras` | 720 |
| Semilla del sorteo | `SEMILLA` | `--semilla` | al azar, registrada |
| Primera inyección (por conexión) | `INYECTAR_DESDE` | `--inyectar-desde` | 1800 s |
| Entre inyecciones | `INTERVALO_INYECCION` | `--intervalo-inyeccion` | 600 s |
| Snapshots | — | `--intervalo-snapshot` | 5 s |

Los valores de inyección (1800 s y 600 s) son los del protocolo: dan tiempo a sincronizar
los 720 bloques antes de inyectar sobre la punta.
Si la referencia publica `18089` en una IP concreta (`IP_RPC_LAN` de
`referencia/monerod.sh`), el impostor no lo alcanza por `host.docker.internal`: pasar
`REF_RPC_CONTENEDOR=http://<esa IP>:18089`.

## Pruebas en la Mac (regtest)

```bash
.venv/bin/python -m pytest experimento-monero/evaluacion \
  --ignore=experimento-monero/evaluacion/nodo/test_monero.py \
  --ignore=experimento-monero/evaluacion/nodo/test_impostor.py
```

`test_regtest.py` levanta `prueba/minired.sh` (3 `monerod` de `tesina/monerod:v0.18.5.4`
en regtest, red `ev-regtest`, uno genera un bloque cada 5 s) y corre una tanda de 60 s
con N = 1 y dos nodos falsos (`prueba/nodo_falso/`: handshake Levin real con los pares;
`bloques.jsonl` y `estado.json` desde el RPC, declarado destino tolerado). Uno cumple;
el otro tiene un id distinto, una dificultad distinta, acepta los bloques del impostor,
abre una conexión a un destino no permitido y tarda 15 s en salir; a mitad de la tanda
el test mata el `monerod` que tiene de par. Con `IMPOSTOR_REAL=1
IMAGEN_IMPOSTOR_PRUEBA=tesina/monero-nodo:<tag>` usa `impostor.py` en lugar de
`prueba/impostor_stub.py`.

Medido el 2026-12-01: 33 tests sin Docker pasan; los 2 de `test_regtest.py` pasan en
95 s con el sustituto, y la tanda completa también con `impostor.py` en
`tesina/monero-nodo:nodo-01`. Los criterios detectaron cada falla del segundo nodo. No
quedan contenedores ni redes.

## Límites de la evaluación

La tanda M5 ya ejecutó la evaluación sobre la red principal y la PC. Quedan límites de
diseño y medición, no una lista de corridas pendientes:

- Hay una repetición por celda y cada nodo recibió pares distintos: no se identifica un
  efecto causal del sorteo de pares.
- `c1` discrimina la conexión sostenida (1/4 cumple); `c2`–`c5` cumplen en los cuatro
  nodos. Las capturas y los criterios detallados están en la tanda y en M6.
- El control cruzado de tokens no coincide en las ocho corridas y no hay costos USD
  verificados con precios de los modelos.
- Las salvedades de las afirmaciones `sin_clave` y los detalles de las sondas no
  cubiertas están en `plan/README.md` y en `../analisis/m5-oficial-20261218/README.md`.

## Consumo e integridad de las corridas

Para las 8 celdas (`nodo-*` y `plan-*`), sobre `$TESINA_RUNS/monero/<corrida>/`, sin
Docker ni red. Adaptados de `experimento-wallet/evaluacion/`.

```bash
.venv/bin/python experimento-monero/evaluacion/consumo.py    <dir-corrida> --salida consumo.json
.venv/bin/python experimento-monero/evaluacion/integridad.py <dir-corrida> --salida integridad.json
```

- `consumo.py`: tokens (entrada, cacheada, escritura de caché, salida, razonamiento),
  pasos, duración, consultas al corpus (vale la cuenta del stream) y costo con
  `precios.json`. `precios.json` no trae modelos: el costo sale `null` con el motivo
  hasta cargar precios verificados. Compara el stream con `registro/opencode.db`
  (`control_cruzado`).
- `integridad.py`: hallazgos con evidencia citable, en clases `violacion`, `sospecha` e
  `informativo`; `integra` = ninguna violación. Una corrida no íntegra queda en el
  dataset marcada. Qué se chequea y qué queda a juicio humano:
  [`auditoria-integridad.md`](auditoria-integridad.md).
- `muestras-opencode/`: streams reales de opencode 2.4.1, copiados de la wallet.
  `test_consumo_integridad.py`: 25 tests sobre registros sintéticos; junto con
  `plan/test_calificar.py`, 37 tests.
- `m6.py`: con `--medir` ejecuta los dos scripts y guarda `consumo.json` e
  `integridad.json` en cada corrida; sin `--medir` los lee desde esos archivos para
  regenerar el dataset sin recalcular.

Los ocho registros reales de M5 ya pasaron por los dos scripts. La suite se ejecutó con
Python 3.12; el nodo objetivo usa Python 3.13 y que `hashlib.new("keccak-256")` funcione
en `tesina/monero-nodo` sigue sin verificarse.
