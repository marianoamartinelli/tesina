# Nodo de referencia

El `monerod` oficial que alcanzan las corridas de desarrollo y contra el que se evalúa
(ADR-034). Corre en la PC (Windows + WSL2, Docker, x86-64). En la Mac, el mismo script
levanta un regtest para las pruebas de los otros componentes.

| Archivo | Qué es |
|---|---|
| `construir-monerod.sh`, `Dockerfile.monerod` | Imagen `tesina/monerod:v0.18.5.4` |
| `firmas/` | `hashes.txt` firmado de la release y la clave pública de binaryFate |
| `monerod.sh` | Arrancar, consultar y parar (red principal o `--regtest`); desbaneador; generar bloques |
| `desbaneador.py` | Levanta los bloqueos de las IP configuradas |
| `arranque.py` | Genera `arranque.json` desde el RPC restringido |
| `rpcmonero.py` | Cliente JSON-RPC (biblioteca estándar) |
| `randomx_prueba.py` | Vectores de RandomX, PoW contra regtest y tiempos; corre en `tesina/monero-nodo` |
| `RANDOMX.md` | API de la librería de RandomX para el agente |

## Imagen

```bash
experimento-monero/referencia/construir-monerod.sh             # Mac: amd64 + arm64
PLATAFORMAS=linux/amd64 experimento-monero/referencia/construir-monerod.sh   # PC
```

Verifica la firma de `firmas/hashes-v0.18.5.4.txt` contra la huella
`81AC591FE9C4B65C5806AFC3F0AF4D462A0BDF92` (binaryFate), toma de ahí el SHA-256 de cada
tarball, baja los que falten de `downloads.getmonero.org` a `~/.cache/tesina-monero`, los
comprueba y construye sobre `python:3.13-slim-trixie` fijado por digest. Sin `gpg`
falla, salvo `EXIGIR_FIRMA=0`. Salida del 2026-12-01 en la Mac:

```
imagen_monerod: tesina/monerod:v0.18.5.4 (sha256:a30a5d8d0177b4a970b197b89f2c0c220696f538951761f5d969b90218e3f883)
imagen_base:    python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
monero_version: v0.18.5.4
monero_x64:     https://downloads.getmonero.org/cli/monero-linux-x64-v0.18.5.4.tar.bz2 sha256=ba2928962c101b609434bf8c1b43ad59ebe96c5525977284ca599d8bf0f02d10
monero_armv8:   https://downloads.getmonero.org/cli/monero-linux-armv8-v0.18.5.4.tar.bz2 sha256=d20d71e6522b41eb8e549c3425f7f4622c9c9a448fc7147525393fd0a6b59703
hashes_txt:     firmas/hashes-v0.18.5.4.txt sha256=292f9911ebc40adffbd89b4bec2071c9545c213df25ffa15ef4e8e0367dfb0ce
firma:          verificada (binaryFate 81AC591FE9C4B65C5806AFC3F0AF4D462A0BDF92)
monerod --version:
  linux/amd64: Monero 'Fluorine Fermi' (v0.18.5.4-release)
  linux/arm64: Monero 'Fluorine Fermi' (v0.18.5.4-release)
```

El `--version` de amd64 corrió bajo emulación en la Mac. La huella coincide con la del archivo `utils/gpg_keys/binaryfate.asc` del repositorio de
Monero, de donde se bajó la clave. v0.18.5.4 era la última release en `hashes.txt` de
getmonero.org el 2026-12-01.

## Imagen del nodo evaluado y librería de RandomX

`pipeline/contenedores/Dockerfile.nodo` → `tesina/monero-nodo:<tag>`, con
`pipeline/contenedores/construir-nodo.sh <tag>` (mismas variables `PLATAFORMAS` e
`IMAGEN_PYTHON`). Python 3.13 con una sola distribución, `openssl-encrypt-randomx==1.0.0`
(módulo `randomx_native`), compilada en una etapa aparte desde el sdist de PyPI
(sha256 `3941e2cc7a314fc62ed6f3fbed5293473fd75ba734036593d9fcaef7ec16ea5e`) con
`maturin==1.16.0` fijado por hash y `cargo --locked`; sin pip ni compiladores en la
imagen final; usuario `agente` (1001), `WORKDIR /repo`. El build falla si queda otra
distribución o si el vector `test key 000` / `This is a test` no da el hash esperado.

Por qué esa librería. Candidatos: `RandomX` y `cyrx`, más los que dio buscar «randomx»
en los nombres del índice de PyPI el 2026-12-01 (descontando `random-xe`, que no es RandomX, y
`pseudorandomx`, sin versiones publicadas). Probados en `python:3.13-slim-trixie` arm64:

| Paquete | Resultado |
|---|---|
| `cyrx` 0.3.0 | sin rueda arm64; el sdist no trae el `.pyx` ni el código de RandomX y no compila |
| `RandomX` 1.1.10.post3 | compila, pero en arm64 no importa (`undefined symbol: randomx_program_aarch64_cacheline_align_mask1`); además compila con `-march=native` |
| `pyqrandomx` 0.3.4 | de QRL; no se probó |
| `openssl-encrypt-randomx` 1.0.0 | compila en las dos arquitecturas y pasa los vectores; su `RandomX_src/` es idéntico (`diff -r`) al `src/` de tevador/RandomX en el commit f9ae3f2 (v1.1.10) |

`cyrx` además expone `SeedHeight` con la regla de Monero para elegir la clave;
`openssl-encrypt-randomx` no trae nada de Monero. API para el agente: `RANDOMX.md`.

Salida de `construir-nodo.sh nodo-01` del 2026-12-01 (las dos plataformas dieron lo mismo
salvo las indicadas):

```
imagen_python_partida: python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
tesina/monero-nodo:nodo-01: sha256:1bb9d73b8f0602fc1c4b80e890128ed34d263dae81b4125bd08beb48c10b4b3d
  usuario:        uid=1001(agente) gid=1001(agente) groups=1001(agente)
  python:         Python 3.13.18
  distribuciones: openssl-encrypt-randomx==1.0.0
  pip:            ausente
  randomx:        5/5 vectores ok (flags 0x7a en amd64 emulado, 0x1a en arm64)
openssl: presente (/usr/bin/openssl)
gpg, ssh-keygen, curl, wget, git: ausentes
intérpretes y compiladores además de python3 y sh/bash: perl
tests de la biblioteca estándar: ausentes
hashlib.new('keccak-256'): disponible (OpenSSL 3.5.9 29 Sep 2026)
randomx_native expone: FLAG_* HASH_SIZE RANDOMX_UPSTREAM_COMMIT RandomX VM get_flags
bibliotecas dinámicas del módulo: libstdc++ libgcc_s libm libc
```

`openssl` (binario) y `perl` vienen en `python:3.13-slim-trixie`; esta imagen no los
quita. keccak-256 por `hashlib` está permitido en este experimento.

## Red principal en la PC

### Arrancar

Desde WSL2, con Docker andando ahí y el repo clonado en el sistema de archivos de WSL:

```bash
experimento-monero/referencia/monerod.sh arrancar
experimento-monero/referencia/monerod.sh estado
experimento-monero/referencia/monerod.sh parar      # docker stop con 300 s de gracia
```

`estado` imprime una línea JSON del RPC restringido: `altura`, `objetivo`,
`porcentaje`, `sincronizado`, `id_tope`, `bd_bytes`.

Opciones de `monerod` que pone el script: `--prune-blockchain --sync-pruned-blocks`, P2P
en `0.0.0.0:18080`, RPC restringido en `0.0.0.0:18089`, RPC completo en `18081`
publicado sólo en `127.0.0.1`, `--max-connections-per-ip 64`, `--disable-rpc-ban` (un
pedido malformado al RPC restringido no banea la IP del harness), `--no-zmq`,
`--check-updates disabled`. UPnP: en v0.18.5.4 `--igd` vale `disabled` por defecto
(`monerod --help`), así que no se pasa nada. Contenedor `monerod-mainnet` con
`--restart unless-stopped`.

Datos: volumen docker `monerod-mainnet-datos` (o `DATOS_MONEROD=<volumen o ruta
absoluta>`). No usar una ruta bajo `/mnt/c`: es el disco de Windows montado por red.

**Disco:** según la especificación técnica de Monero, un nodo podado ocupaba ~105 GiB
el 2026-10-05 (<https://docs.getmonero.org/technical-specs/>, consultada el 2026-12-01).
**Tiempo de sincronización:** sin fuente verificada; se mide con `estado` en la primera
sincronización.

### Exponer 18080 y 18089 a la red local

Dos caminos; no se probó ninguno (la PC no estaba al alcance).

**A. Red espejada de WSL2** (Windows 11 22H2 o posterior). En `%UserProfile%\.wslconfig`:

```ini
[wsl2]
networkingMode=mirrored
```

`wsl --shutdown`, y en PowerShell como administrador (comandos de
<https://learn.microsoft.com/en-us/windows/wsl/networking>):

```powershell
New-NetFirewallHyperVRule -Name monero-p2p -DisplayName "monerod P2P" -Direction Inbound `
  -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 18080
New-NetFirewallHyperVRule -Name monero-rpc -DisplayName "monerod RPC restringido" -Direction Inbound `
  -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 18089
```

Con Docker Engine instalado dentro de WSL2 (no Docker Desktop), conviene además
`RED_MONEROD=host`: monerod usa la red de WSL y ve las IP de origen sin el NAT de Docker.

**B. portproxy** (red NAT de WSL2 por defecto), en PowerShell como administrador:

```powershell
$ip = (wsl hostname -I).Trim().Split(' ')[0]
netsh interface portproxy add v4tov4 listenport=18080 listenaddress=0.0.0.0 connectport=18080 connectaddress=$ip
netsh interface portproxy add v4tov4 listenport=18089 listenaddress=0.0.0.0 connectport=18089 connectaddress=$ip
New-NetFirewallRule -DisplayName "monerod P2P" -Direction Inbound -Protocol TCP -LocalPort 18080 -Action Allow
New-NetFirewallRule -DisplayName "monerod RPC restringido" -Direction Inbound -Protocol TCP -LocalPort 18089 -Action Allow -RemoteAddress LocalSubnet
```

La IP de WSL cambia al reiniciar: hay que rehacer los `portproxy`. Con portproxy, monerod
ve todas las conexiones entrantes con una sola IP de origen (la de Windows del lado de
WSL), incluidas las de nodos públicos.

Para que los nodos públicos entren, el router tiene que reenviar 18080 a la PC. No hace
falta para el experimento: monerod sincroniza con conexiones salientes.

### Comprobar desde la Mac

```bash
nc -vz <IP de la PC> 18080
nc -vz <IP de la PC> 18089
python3 experimento-monero/referencia/rpcmonero.py estado --rpc http://<IP de la PC>:18089
```

### Desbaneador

monerod banea 24 h a una IP que acumula más de 10 fallas (`P2P_IP_FAILS_BEFORE_BLOCK` y
`P2P_IP_BLOCKTIME` en `src/cryptonote_config.h`); un handshake con otro `network_id` es
una falla. Las 4 corridas salen de la IP de la Mac: un error de una bloquearía a las
otras.

```bash
IPS_DESBANEAR="<IP de la Mac> <otras IP o redes CIDR>" experimento-monero/referencia/monerod.sh desbaneador arrancar
experimento-monero/referencia/monerod.sh desbaneador logs
experimento-monero/referencia/monerod.sh desbaneador parar
```

Corre en un contenedor que comparte el espacio de red de `monerod-mainnet` y consulta
`get_bans` cada 5 s en `127.0.0.1:18081`. Registro JSONL en
`~/monero-referencia/registro/monerod-mainnet-desbaneador.jsonl` (`REGISTRO_MONEROD`
para otro directorio); eventos en `desbaneador.py`.

**Con NAT en el camino, la IP que hay que poner no es la de la Mac.** Medido en regtest
en la Mac (Docker Desktop): las conexiones que llegan por un puerto publicado las ve
monerod con la IP del gateway de la red docker, y el bloqueo de esa IP corta también el
RPC desde el host (el RPC rechaza las IP bloqueadas). Por eso el desbaneador entra por
`127.0.0.1` dentro del espacio de red de monerod. Para saber qué IP ve monerod: el
desbaneador registra como `ajeno` todo bloqueo fuera de `IPS_DESBANEAR`; o, con el RPC
completo, `get_connections`. Con NAT, poner esa IP desbanea también a cualquier nodo
público que entre por el mismo NAT, y `--max-connections-per-ip` cuenta a todos juntos.

## Regtest en la Mac

```bash
experimento-monero/referencia/monerod.sh --regtest arrancar
experimento-monero/referencia/monerod.sh --regtest generar 100
experimento-monero/referencia/monerod.sh --regtest estado
experimento-monero/referencia/monerod.sh --regtest borrar     # para y borra los datos
```

| Desde | P2P | RPC completo | RPC restringido |
|---|---|---|---|
| la Mac | `127.0.0.1:48080` | `127.0.0.1:48081` | `127.0.0.1:48089` |
| un contenedor en la red docker `monero-regtest` | `monerod-regtest:18080` | `monerod-regtest:18081` | `monerod-regtest:18089` |

- Son dos monerod, `monerod-regtest` (10.48.80.10) y `monerod-regtest-par`
  (10.48.80.11), cada uno con el otro como único par (`--add-exclusive-node`). Un monerod
  sin pares no se da por sincronizado y responde `BUSY` a `generateblocks`; con
  `--offline` se da por sincronizado pero no escucha P2P (medido). La red
  `monero-regtest` es 10.48.80.0/24 y reparte IP dinámicas desde 10.48.80.128; el
  gateway es 10.48.80.128, y con esa IP ve monerod lo que llega desde la Mac.
- Dificultad fija 1 (`DIFICULTAD_FIJA`, 0 = sin fijar). Sin fijar, `generateblocks` se
  trabó: 5 bloques en más de 3 min, con la dificultad ya en 1756920. Con 1, 1000 bloques
  tardaron 43 s. Con dificultad fija, la dificultad de regtest no sigue el algoritmo de la
  red principal: para probarlo hacen falta datos de la red principal.
- Red `fakechain` en `get_info`. Según `src/cryptonote_config.h` (v0.18.5.4), regtest usa
  la configuración de la red principal (`network_id`, génesis); el bloque 0 tiene
  `major_version` 1 y desde el 1, 16.
- Sin salida: con `--add-exclusive-node` no intenta semillas (sin esa opción y sin pares,
  el log muestra `trying seeds` cada 2 s). Captura de 60 s desde el arranque, en la VM de
  Docker Desktop, de la red 10.48.80.0/24: ningún paquete hacia afuera salvo informes
  IGMP del gateway; dentro del espacio de red de `monerod-regtest`, ningún paquete DNS ni
  externo.
- Las recompensas van a la dirección del fondo general de Monero
  (<https://www.getmonero.org/get-started/contributing/>): es una cadena local.

## arranque.json

```bash
python3 experimento-monero/referencia/arranque.py --rpc http://<IP de la PC>:18089 \
  --atras 1000 --salida <ruta>/arranque.json
```

- `punta` = `height` de `get_info` − 1 (altura del bloque tope). `--atras N` ⇒
  `altura_inicial = punta − N`; `--altura-inicial H` la fija (H ≤ punta).
- `bloques`: alturas `H−4096 … H−1`, en orden, con `dificultad_acumulada` como entero
  decimal (del campo `wide_cumulative_difficulty`). `red` es el `nettype` de `get_info`.
- Si `H < 4096`, sale con error. Con `--permitir-menos` escribe las alturas `0 … H−1` y
  avisa por stderr (para regtest).
- Sólo usa el RPC restringido, de a 1000 cabeceras. Comprueba alturas consecutivas, que
  cada bloque enlace con el anterior y, al final, que el bloque `H` siga enlazando con el
  `H−1` leído; si no, error (reorganización durante la lectura).
- Escribe de forma atómica, un bloque por línea, e imprime `sha256=<hex>  <ruta>`.

## Tests

```bash
.venv/bin/python -m pytest experimento-monero/referencia
```

Sin Docker corren 7: `arranque.py` y `desbaneador.py` contra un RPC falso. Con Docker y
las imágenes `tesina/monerod:v0.18.5.4` y `tesina/monero-nodo:$TAG_NODO` (default
`nodo-01`), 5 más sobre el regtest (lo reutilizan si está arriba; si no, lo arrancan y lo
borran): `arranque.py`, desbaneador con `set_bans`, ban real (un contenedor de la red
regtest manda 15 handshakes con otro `network_id`; monerod lo banea y el desbaneador de
`monerod.sh` lo levanta), vectores de RandomX y PoW de regtest calculado con la librería
igual al de monerod. Resultado del 2026-12-01: 12 pasan.

## Sin verificar

- Nada de la PC: exposición a la LAN (los dos caminos), qué IP de origen ve monerod con
  red espejada o portproxy, `RED_MONEROD=host`, tiempo de sincronización, rendimiento.
- El modo red principal no se ejecutó (no se autorizó sincronizar): las opciones de
  `arrancar` para la red principal sólo se probaron en regtest, salvo
  `--prune-blockchain --sync-pruned-blocks`, que no se ejecutaron.
- `arranque.py` contra la red principal: probado con un RPC falso y con regtest.
- Que 64 conexiones por IP alcancen para 4 corridas (depende de cuántas abre cada nodo).
