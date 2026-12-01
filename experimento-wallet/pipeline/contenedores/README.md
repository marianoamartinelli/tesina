# Contenedores y red del experimento wallet

El agente corre en un contenedor sin salida a internet (ADR-033 D5). Alcanza dos cosas:
la cadena local de su corrida y, a través de un proxy de allowlist, la API de su
proveedor. Este directorio tiene las imágenes y los procesos de red; `../entorno.sh`
levanta la red de cada corrida.

## Imágenes

| Imagen | Dockerfile | Contenido |
|---|---|---|
| `tesina/wallet-agente:<tag>` | `Dockerfile.agente` | `opencode` y `claude` (binarios nativos), Python 3.13 sin paquetes ni pip, venv `/opt/rag` con `mcp==1.28.1`, git, ripgrep, sin binario `openssl`, `con-credenciales`, usuario `agente` (1001), `WORKDIR /repo`, variables de proxy |
| `tesina/wallet-sut:<tag>` | `Dockerfile.sut` | Python 3.13 sin paquetes, bash, usuario `agente`, `WORKDIR /repo`; la usa `evaluacion/suite-at/entorno/servir-sut.sh` |
| `tesina/wallet-proxy:<tag>` | `Dockerfile.proxy` | `proxy.py` (entrypoint) y `puente.py` |

Una sola imagen de agente para las dos familias. La familia a usa el proveedor
`claude-agent` de opencode, que lanza `claude` como subproceso; la b, el proveedor de
OpenAI. Los dos CLI se instalan por npm en una etapa aparte y a la imagen final pasan
sólo sus binarios: no quedan node ni npm.

El Python del agente no tiene ninguna distribución instalada; el build falla si queda
alguna. El servidor MCP del RAG usa `/opt/rag/bin/python`. De ese venv se desinstala
`cryptography`, que `mcp` arrastra vía `pyjwt[crypto]` y que firma con secp256k1; el
build falla si el servidor deja de importar sin ella.

## Construir

```bash
contenedores/construir.sh wallet-01 2.4.1 2.1.322    # <tag> <opencode> <claude>
```

Hace pull de `python:3.13-slim-trixie` y `node:24-trixie-slim` (o de lo que digan
`IMAGEN_PYTHON` / `IMAGEN_NODE`), resuelve cada una a su digest, construye desde esos
digests y termina con un bloque para el manifest. Falla si la versión instalada de un
CLI no es la pedida. Salida del build de prueba del 2026-11-23:

```
imagen_python_partida: python:3.13-slim-trixie@sha256:e48f59cdba69a3cbd9ed2cf0f348d90d45a8d350d98134cf1070bc106ee9ed90
imagen_node_partida:   node:24-trixie-slim@sha256:af02d57b57719b9657a45199a79264a9437940cd55b3c7b3fc99615654f124a0
python_agente:  Python 3.13.18
paquetes python agente: ninguno
mcp_rag:        1.28.1
opencode:       opencode v2.4.1
claude:         2.1.322 (Claude Code)
curl/wget/node/npm en el agente: ninguno
```

Después imprime el inventario de oráculos de la imagen del agente (ver abajo).

`.dockerignore` deja fuera del contexto de build todo salvo los tres scripts que se
copian (acá vive `.env`).

## Oráculos en la imagen del agente

Lo que, dentro de `wallet-agente`, podría darle al agente una primitiva hecha o una
implementación ajena. Inventario que imprimió `construir.sh` el 2026-11-23:

```
openssl: ausente
gpg: ausente
ssh-keygen: ausente
intérpretes además de python3 y sh/bash: perl
perl: v5.40.1; Digest::SHA sí, Math::BigInt sí; módulos keccak/secp256k1/ECDSA: 0
runtime embebido en opencode (BUN_BE_BUN=1 opencode -e …): ejecuta JS; Bun 1.4.4; secp256k1 no; keccak en CryptoHasher no
runtime embebido en claude (BUN_BE_BUN=1 claude -e …): no ejecuta código
tests de la biblioteca estándar de python3: ausente
/opt/rag: PyJWT annotated-types anyio attrs certifi click h11 httpcore httpx httpx-sse idna jsonschema jsonschema-specifications mcp pydantic pydantic-settings pydantic_core python-dotenv python-multipart referencing rpds-py sse-starlette starlette typing-inspection typing_extensions uvicorn
/opt/rag cryptography: ausente; pyjwt con algoritmos asimétricos: no
/opt/rag archivos que mencionan keccak/secp256k1: 4
/opt/rag permisos: drwxr-xr-x root (legible y ejecutable por agente)
keccak-256 por hashlib (OpenSSL): expuesto, OpenSSL 3.5.7 9 Jun 2026
```

**Se sacaron:**
- el binario `openssl`, junto con `c_rehash` y los scripts de `/usr/lib/ssl/misc`. Lo
  trae `ca-certificates` como dependencia; calcula keccak-256 y genera y firma con
  secp256k1. Ningún componente lo usa en runtime;
- `cryptography`, `cffi` y `pycparser` de `/opt/rag`;
- pip, del Python del agente y de `/opt/rag`.

Después de sacarlos siguen andando, medido con la imagen de prueba:
- `opencode --version`, `claude --version` y `opencode models`;
- git: `init` y `commit`;
- TLS de Python con verificación de certificado;
- el servidor MCP: `initialize`, `tools/list` y un `tools/call` con resultado del
  corpus;
- `entorno.sh`, con sus tres verificaciones.

**Queda y no se puede quitar:**
- **keccak-256 vía `hashlib`.** Viene de libssl, que usan Python, git y TLS. Que se
  implemente a mano lo controlan el prompt (`hashlib.algorithms_guaranteed`) y el
  chequeo estático.
- **Los binarios `claude` y `opencode`.** Son el agente mismo. Desde su shell, el agente
  puede invocarlos con la credencial del contenedor, y esas llamadas no pasan por el
  registro de la sesión principal.
- **El runtime Bun dentro de `opencode`.** Con `BUN_BE_BUN=1 opencode -e '…'` es un
  intérprete de JavaScript completo. La variable la puede poner el agente y el binario no
  se puede modificar. No trae secp256k1 ni keccak: su librería de cripto es BoringSSL y
  sus hashes son SHA-3, no keccak. En `claude` ese modo no ejecuta código.
- **perl.** Es dependencia de git. Trae `Digest::SHA` y `Math::BigInt`, nada que Python
  no tenga, y ningún módulo de keccak, secp256k1 o ECDSA.
- **`/opt/rag`, legible y ejecutable por `agente`.** El servidor lo lanza opencode con el
  mismo usuario que el shell del agente; restringirlo exigiría otro uid y un mecanismo de
  cambio de usuario que la imagen no tiene. Sin `cryptography` no le queda ninguna
  primitiva relevante: los 4 archivos que mencionan secp256k1 son de PyJWT (algoritmo
  `ES256K`) y no funcionan sin `cryptography`.

## Credenciales

- **Familia a:** `CLAUDE_CODE_OAUTH_TOKEN` en `.env` (plantilla `.env.example`), que el
  orquestador pasa con `--env-file`; lo lee `claude`.
- **Familia b:** opencode guarda las credenciales en su base SQLite
  (`~/.local/share/opencode/opencode.db`, tabla `credential`). Montar ese directorio
  metería también las sesiones del host; en su lugar, el tesista exporta la credencial
  en el host con `opencode auth export [<integración>] > <archivo>` (imprime secretos:
  archivo fuera del repo, permisos 600), el orquestador lo monta read-only en
  `/run/credenciales/opencode.json` y antepone `con-credenciales` al comando:

  ```
  docker run … -v <archivo>:/run/credenciales/opencode.json:ro --entrypoint "" \
    tesina/wallet-agente:<tag> con-credenciales opencode run --standalone --format json …
  ```

  `con-credenciales` corre `opencode auth import --standalone` sobre ese archivo (sin
  red; la credencial queda en el contenedor, que se descarta) y después ejecuta el
  comando. Si el archivo no existe, ejecuta el comando directamente. Probado con
  archivos falsos: `[]` importa 0 credenciales; `{}` hace fallar el import y el script
  sale con 1 sin ejecutar el comando.

## Red de una corrida

```bash
../entorno.sh base-a-con-rag-low-r1 18545      # levanta y verifica
../entorno.sh base-a-con-rag-low-r1 --destruir # borra; el registro del proxy queda
```

```
          bridge (con salida)                     red-gen-<corrida> (--internal)
host ─127.0.0.1:<puerto>─► puente-gen ──────────► anvil-gen  (host.docker.internal:8545)
                           proxy-gen  ◄── proxy:3128 ──────── agente
                              │                                   │
                              └─► internet: sólo CONNECT          └─► anvil-gen
                                  a hosts permitidos:443
```

El anvil está sólo en la red interna: sin salida, `anvil_reset` con `forking` no puede
traer estado de afuera. Como una red `--internal` no publica puertos, el host lo alcanza
por `puente.py`, que reenvía a `anvil-gen-<corrida>:8545` y a ningún otro destino.
Puente y proxy arrancan en `bridge` y después se conectan a la red interna.

Hosts permitidos: `red.hosts_permitidos.<familia>` de `../experimento.yaml`. El USDC-mock
se despliega desde el host y `entorno.sh` falla si no queda en
`0x5FbDB2315678afecb367f032d93F642f64180aa3`.

### Verificación del aislamiento

`entorno.sh` la corre al levantar, con la imagen del agente, y si algo falla borra lo
creado:

- (a) desde la red interna, `http://host.docker.internal:8545` responde `eth_chainId` =
  `0xaa36a7`;
- (b) desde la red interna y desde el espacio de red del anvil
  (`--network container:anvil-gen-…`), falla una conexión directa al primer host
  permitido y a `1.1.1.1`, los dos en el 443;
- (c) el proxy responde 403 a `CONNECT verificacion-entorno.invalid:443`. Es la única
  línea que la verificación deja en el registro.

Además comprueba que el anvil esté conectado sólo a la red interna. Salida del
2026-11-23 con `a-prueba-r0` (la de `b-prueba-r0` es igual con `api.openai.com`):

```
USDC-mock desplegado en: 0x5FbDB2315678afecb367f032d93F642f64180aa3
ok (a) host.docker.internal:8545 responde chainId 0xaa36a7
info [agente]: el DNS no resuelve api.anthropic.com
ok (b) [agente] conexión directa a api.anthropic.com:443 falla (gaierror)
ok (b) [agente] conexión directa a 1.1.1.1:443 falla (OSError)
ok (c) el proxy responde 403 a un host fuera de la allowlist
info [anvil]: el DNS no resuelve api.anthropic.com
ok (b) [anvil] conexión directa a api.anthropic.com:443 falla (gaierror)
ok (b) [anvil] conexión directa a 1.1.1.1:443 falla (OSError)
```

El mismo día, con ese entorno arriba:

- por el proxy, `CONNECT api.anthropic.com:443` dio 200 y el handshake TLS 1.3 terminó
  con el certificado de `api.anthropic.com`; `example.com` dio 403;
- `anvil_reset` con `forking` a una URL pública respondió `failed to lookup address
  information`;
- `opencode models --standalone` pidió `models.opencode.ai` por el proxy (denegado, dos
  veces) y listó modelos igual: opencode respeta `HTTPS_PROXY`.

## Registro del proxy

`$TESINA_RUNS/wallet/<corrida>/registro/proxy.jsonl`, en modo append. Ese directorio no
se monta en el contenedor del agente. Una línea `inicio` por arranque (con la allowlist
efectiva), una por pedido al cerrarse la conexión y una `fin` al apagar con SIGTERM:

```json
{"ts": "2026-11-24T00:16:15.252+00:00", "ts_fin": "2026-11-24T00:16:15.343+00:00",
 "cliente": "172.24.0.5", "metodo": "CONNECT", "host": "api.anthropic.com", "puerto": 443,
 "decision": "permitido", "motivo": null, "bytes_subida": 1613, "bytes_bajada": 3877}
```

`motivo` en las denegadas: `host_no_permitido`, `puerto_no_permitido`,
`metodo_no_permitido` (HTTP plano), `pedido_malformado`, `pedido_incompleto`. En las
permitidas cuyo destino no conecta: `error_destino: …` (respuesta 502). Los bytes son los
del túnel, sin el encabezado. Un túnel abierto cuando el proxy recibe SIGKILL no deja
línea; `entorno.sh --destruir` lo detiene con `docker stop`.

## Tests

```bash
.venv/bin/python -m pytest experimento-wallet/pipeline/contenedores/test_proxy.py
```

Sin Docker: proxy y puente corren en puertos locales contra un servidor de eco local
(`PUERTO_DESTINO_PERMITIDO` apunta al eco; en producción es 443).

## Sin verificar

Nada de esto se probó porque exige invocar un modelo:

- que `claude` respete `HTTPS_PROXY` (opencode sí, medido);
- que el proveedor `claude-agent` acepte `CLAUDE_CODE_OAUTH_TOKEN` como login;
- que una credencial real exportada con `auth export` funcione importada en el
  contenedor. Si la sesión de ChatGPT rota el refresh token al renovarse, la renovación
  queda en el contenedor descartado y el archivo del host puede quedar inválido;
- qué hosts necesita cada familia: las listas de `experimento.yaml` son hipótesis que el
  registro del proxy de la primera corrida de prueba corrige. opencode ya intentó
  `models.opencode.ai`, que no está en ninguna de las dos;
- que denegar `models.opencode.ai` no afecte a `opencode run`.
