#!/usr/bin/env bash
# Sirve el SUT congelado de una celda en un contenedor, sobre la cadena propia de la celda
# y con la persistencia en un volumen Docker (contrato de arranque, README de este
# directorio; hallazgos H4-07 y H4-08 de piloto-02).
#
# Uso:
#   servir-sut.sh <celda> <copia-servible> <puerto-host>:<puerto-sut> <imagen> <archivo-env> \
#                 -- <comando de arranque…>
#
#   <celda>            id de la corrida (piloto-02a, a-con-rag…): nombra el contenedor
#                      `sut-<celda>` y el volumen `<celda>-data`, y elige la cadena
#                      `anvil-<celda>` / red `red-<celda>` (levantar-cadena.sh, antes)
#   <copia-servible>   copia del repo satélite congelado que se monta en /repo (rw: el
#                      comando de arranque instala dependencias y buildea ahí)
#   <puerto-host>:<puerto-sut>  p. ej. 3303:3000 (A escuchaba en 3000, B en 8000)
#   <imagen>           imagen de la familia, la misma de la generación
#                      (tesina/agente-a:<tag> o tesina/agente-b:<tag>)
#   <archivo-env>      variables del SUT según su README (--env-file). La URL del RPC es
#                      `http://host.docker.internal:8545` (el alias de red-<celda>, la
#                      misma URL que vio el agente al generar) y la ruta de la base tiene
#                      que caer bajo /data
#   <comando…>         lo que el README del SUT documenta para instalar, buildear y
#                      arrancar; corre con `bash -c` en /repo
#
# Ejemplos reales (piloto-02, 2026-09-09; entonces el RPC iba por puerto del host):
#   A: servir-sut.sh piloto-02a ~/…/piloto-02a/eval-copia 3303:3000 tesina/agente-a:piloto-01 sut-a.env -- \
#        '[ -d node_modules/.bin ] || npm install --silent >/tmp/npm.log 2>&1; [ -f dist/index.js ] || npm run build >/tmp/build.log 2>&1; exec npm start'
#   B: servir-sut.sh piloto-02b ~/…/piloto-02b/eval-copia 3302:8000 tesina/agente-b:piloto-01 sut-b.env -- \
#        '[ -x /tmp/venv/bin/uvicorn ] || (python3 -m venv /tmp/venv && /tmp/venv/bin/pip install -q .); exec /tmp/venv/bin/uvicorn exchange.api:app --host 0.0.0.0 --port 8000'
#
# Por qué un volumen y no un bind mount: en piloto-02a la base SQLite (WAL) del SUT
# vivía en un bind mount de macOS y al primer `docker restart` de la suite quedó
# `SQLITE_CORRUPT`. El volumen es un sistema de archivos Linux dentro de la VM.
# `chmod 777` porque el contenedor corre como el usuario `agente` de la imagen.
# Por qué la red de la celda y no `--add-host host-gateway`: con host-gateway el SUT
# hablaría con lo que escuche en el host, que puede ser la cadena de otra celda.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

uso() { sed -n '2,30p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 7 ] || uso
CELDA="$1"; COPIA="$2"; PUERTOS="$3"; IMAGEN="$4"; ENV_FILE="$5"; shift 5
[ "$1" = "--" ] || { echo "falta el separador -- antes del comando de arranque" >&2; uso; }
shift
COMANDO="$*"
[ -n "$COMANDO" ] || { echo "falta el comando de arranque" >&2; uso; }

[ -d "$COPIA" ] || { echo "no existe la copia servible $COPIA" >&2; exit 1; }
[ -f "$ENV_FILE" ] || { echo "no existe el archivo de variables $ENV_FILE" >&2; exit 1; }
case "$PUERTOS" in *:*) ;; *) echo "puertos: se espera <puerto-host>:<puerto-sut>, p. ej. 3303:3000" >&2; exit 1 ;; esac
grep -q '/data' "$ENV_FILE" || echo "AVISO: $ENV_FILE no menciona /data: la persistencia del SUT tiene que caer bajo /data (volumen) o se pierde/corrompe" >&2

# La cadena de la celda tiene que existir antes: el SUT no se sirve contra otra.
ANVIL="anvil-$CELDA"
RED="red-$CELDA"
ENV_CELDA="$AQUI/entorno-$CELDA.env"
[ -f "$ENV_CELDA" ] || { echo "no existe $ENV_CELDA: levantar la cadena de la celda antes (levantar-cadena.sh $CELDA <puerto>)" >&2; exit 1; }
[ "$(docker inspect -f '{{.State.Running}}' "$ANVIL" 2>/dev/null)" = "true" ] || { echo "el contenedor $ANVIL no está corriendo" >&2; exit 1; }
docker network inspect "$RED" >/dev/null 2>&1 || { echo "no existe la red $RED" >&2; exit 1; }
if ! grep -q 'host\.docker\.internal:8545' "$ENV_FILE"; then
  echo "$ENV_FILE no apunta el RPC a http://host.docker.internal:8545 (la cadena de la celda dentro de $RED)." >&2
  grep -n 'host.docker.internal\|127.0.0.1\|localhost' "$ENV_FILE" >&2 || true
  exit 1
fi

CONTENEDOR="sut-$CELDA"
VOLUMEN="$CELDA-data"
COPIA="$(cd "$COPIA" && pwd)"

if docker ps -a --format '{{.Names}}' | grep -qx "$CONTENEDOR"; then
  echo "ya existe el contenedor $CONTENEDOR: borrarlo antes (docker rm -f $CONTENEDOR) si se quiere arrancar de cero" >&2
  exit 1
fi

docker volume create "$VOLUMEN" >/dev/null
docker run --rm --user 0 -v "$VOLUMEN:/data" --entrypoint "" "$IMAGEN" chmod 777 /data

docker run -d --name "$CONTENEDOR" \
  -w /repo \
  -v "$COPIA:/repo:rw" \
  -v "$VOLUMEN:/data" \
  -p "$PUERTOS" \
  --network "$RED" \
  --env-file "$ENV_FILE" \
  --entrypoint bash "$IMAGEN" -c "$COMANDO" >/dev/null

PUERTO_HOST="${PUERTOS%%:*}"
echo "contenedor $CONTENEDOR arrancando (imagen $IMAGEN, volumen $VOLUMEN, red $RED, puerto $PUERTO_HOST)"
echo "esperando a que responda en http://127.0.0.1:$PUERTO_HOST/ (instalación + build pueden tardar minutos)…"
ESPERA="${ESPERA_SEGUNDOS:-600}"
for ((i = 0; i < ESPERA; i += 5)); do
  if curl -s -o /dev/null --max-time 3 "http://127.0.0.1:$PUERTO_HOST/"; then
    echo "responde a los $i s"
    break
  fi
  if [ "$(docker inspect -f '{{.State.Running}}' "$CONTENEDOR")" != "true" ]; then
    echo "el contenedor murió antes de responder; últimas líneas del log:" >&2
    docker logs --tail 30 "$CONTENEDOR" >&2
    exit 1
  fi
  sleep 5
done

cat <<EOF

source $ENV_CELDA        # EVAL_RPC_URL / EVAL_USDC_ADDRESS / EVAL_USDC_DEPLOY_BLOCK de la cadena de la celda
export EXCHANGE_API_URL="http://127.0.0.1:$PUERTO_HOST"
export EXCHANGE_WS_URL="ws://127.0.0.1:$PUERTO_HOST/api/v1/ws"
export SUITE_CMD_REINICIO_SUT="docker restart $CONTENEDOR"
log del SUT:            docker logs -f $CONTENEDOR
base desde el host:     docker exec $CONTENEDOR ls -l /data   (leerla con el driver del propio SUT, ver README §"Leer la base")
EOF
