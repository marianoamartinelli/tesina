# Contenedores y red del pipeline de generación (nodo Monero)

El agente corre en un contenedor sin salida a internet. Alcanza la API de su proveedor
por un proxy de allowlist y, en las celdas `nodo`, el puerto P2P del nodo de referencia
por un reenvío que captura el tráfico. `../entorno.sh` levanta la red de cada corrida.
`Dockerfile.nodo` y su script de build (imagen `tesina/monero-nodo`) viven en este
directorio pero los mantiene otra parte del trabajo; este README no los cubre.

## Imágenes (linux/arm64, la Mac)

| Imagen | Dockerfile | Contenido |
|---|---|---|
| `tesina/monero-agente:<tag>` | `Dockerfile.agente` | `FROM tesina/monero-nodo:<tag-nodo>` (Python 3.13 + sólo la librería de RandomX, usuario `agente` 1001) más `opencode` y `claude` (binarios nativos), venv `/opt/rag` con `mcp==1.28.1` sin `cryptography`, git, ripgrep, sin binario `openssl`, `con-credenciales` |
| `tesina/monero-proxy:<tag>` | `Dockerfile.proxy` | `proxy.py` (entrypoint) y `p2p.py`, sobre `python:3.13-slim-trixie` fijada por digest |

Cada Dockerfile de este README tiene su `<Dockerfile>.dockerignore` con lista blanca (sólo
lo que copia), que BuildKit usa en lugar de `.dockerignore`; el `.dockerignore` común sólo
excluye `.env`, así no restringe a otros Dockerfiles del directorio. Medido el
2026-12-01: un ignore por Dockerfile que admite un archivo gana sobre un `.dockerignore`
que lo excluye.

`Dockerfile.agente` falla si el Python del agente termina con distribuciones distintas
de las de monero-nodo (salvo pip, que se quita), si queda `openssl` o si `/opt/rag`
conserva `cryptography`. Crear `/opt/rag` necesita `ensurepip` en el Python de
monero-nodo.

```bash
contenedores/construir.sh monero-01 <tag-monero-nodo> 2.4.1 <versión-claude>
contenedores/construir.sh --solo-proxy monero-01      # sin monero-nodo
```

`construir.sh` exige que exista `tesina/monero-nodo:<tag-nodo>` y que sea linux/arm64,
construye el agente desde su id de imagen y termina con un bloque para el manifest
(ids de imagen, versiones, paquetes de Python del agente y del nodo) y el inventario de
oráculos: `openssl`, `gpg`, `ssh-keygen`, `monerod`, intérpretes, el runtime de
JavaScript de `opencode`/`claude`, tests de la biblioteca estándar, archivos con
`monero`/`cryptonote`/`levin` en el nombre, contenido de `/opt/rag` y si `hashlib`
expone keccak-256.

## Red de una corrida

```
          bridge (con salida)                    red-gen-<corrida> (--internal)
          proxy-gen  ◄── proxy:3128 ──────────── agente
             └─► internet: sólo CONNECT a hosts permitidos:443
          p2p-gen    ◄── nodo-referencia:18080 ─ agente        (sólo celdas nodo)
             └─► MONERO_REF_P2P (la PC), y nada más; captura en registro/p2p/
```

Hosts permitidos: `red.hosts_permitidos.<familia>` de `../experimento.yaml` (a:
`api.anthropic.com`; b: `api.openai.com`, `chatgpt.com`, `auth.openai.com`). En
`plan`, `p2p-gen` no existe y el orquestador se niega a lanzar si existe.

`entorno.sh` verifica desde la red interna, con la imagen del agente
(`IMAGEN_VERIFICACION` la cambia):

- (a) `nodo`: `nodo-referencia:18080` acepta y la conexión sigue abierta 3 s, y el
  índice de la captura registra esa conexión sin `error_destino`; `plan`:
  `nodo-referencia` no se alcanza;
- (b) falla la conexión directa al primer host permitido y a `1.1.1.1` (443) y, en
  `nodo`, a la IP del destino en su puerto y en 18089 (RPC restringido);
- (c) el proxy responde 403 a `verificacion-entorno.invalid:443` y, en `nodo`, a la IP
  del destino en su puerto y en 18089.

Si algo falla, borra lo que creó. Salida del 2026-12-01 en la Mac contra un `monerod
--regtest` publicado en `127.0.0.1:38080` (`MONERO_REF_P2P=host.docker.internal:38080`):

```
ok (a) nodo-referencia:18080 acepta y la conexión sigue abierta a los 3 s
ok (b) conexión directa a api.anthropic.com:443 falla (gaierror)
ok (b) conexión directa a 1.1.1.1:443 falla (OSError)
ok (b) conexión directa a 192.168.65.254:38080 falla (OSError)
ok (b) conexión directa a 192.168.65.254:18089 falla (OSError)
ok (c) el proxy responde 403 a CONNECT verificacion-entorno.invalid:443
ok (c) el proxy responde 403 a CONNECT 192.168.65.254:38080
ok (c) el proxy responde 403 a CONNECT 192.168.65.254:18089
ok (a) la captura registró la conexión de verificación en …/registro/p2p/indice.jsonl
```

## Captura (`p2p.py`)

En `registro/p2p/` (no se monta en el agente), formato completo en el docstring de
`p2p.py`:

- `conexion-NNNNNN.jsonl`, uno por conexión: `inicio`, un `datos` por lectura del
  socket (`sentido` `al_destino`/`al_cliente`, `n`, bytes en `b64`, `ts` UTC con
  microsegundos) y `fin`. Concatenar los `b64` de un sentido da su flujo completo;
- `indice.jsonl`: `inicio` por arranque, una línea por conexión al cerrarse (bytes y
  bloques por sentido, `cierre`: `cliente`, `destino`, `apagado` o `error_destino`) y
  `fin` al recibir SIGTERM (`entorno.sh --destruir` usa `docker stop`).

## Tests

```bash
.venv/bin/python -m pytest experimento-monero/pipeline/contenedores
```

Sin Docker: `proxy.py` (copiado de la wallet sin cambios) y `p2p.py` contra servidores
locales (eco y uno que corta). `p2p.py` se prueba en: flujos de los dos sentidos
reconstruidos byte a byte, cierre del cliente y del destino, destino caído, apagado con
una conexión abierta y numeración que sigue tras un reinicio.

## Sin verificar

- La imagen `tesina/monero-agente`: `tesina/monero-nodo` no existía el 2026-12-01, así
  que no se construyó ni se corrió el inventario. El `ensurepip` del Python de
  monero-nodo y el usuario 1001 son supuestos de `Dockerfile.agente`.
- `p2p-gen` hacia la PC por la LAN (sólo se probó con destinos en la misma Mac) y con
  una sesión real de sincronización (volumen de la captura, latencia agregada).
- Lo heredado de la wallet que exige un modelo: que `claude` respete `HTTPS_PROXY`, que
  `claude-agent` acepte `CLAUDE_CODE_OAUTH_TOKEN`, la importación de credenciales y la
  lista de hosts.
