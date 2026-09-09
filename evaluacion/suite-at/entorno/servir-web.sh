#!/usr/bin/env bash
# Sirve el cliente web congelado de una celda en un contenedor (rúbrica web, H8).
#
# Uso:
#   servir-web.sh <celda> <copia-servible> <puerto> <imagen> <archivo-env> -- <comando de arranque…>
#
#   <celda>            nombra el contenedor `web-<celda>`
#   <copia-servible>   la misma copia que sirve el SUT; se monta en /repo y el comando corre en /repo/web
#   <puerto>           puerto publicado en el host; el comando tiene que escuchar en ese mismo puerto
#   <imagen>           imagen de la familia (la misma que sirve el SUT)
#   <archivo-env>      variables del cliente según su README (URL del backend, proxy, WS…)
#   <comando…>         instalar + buildear + servir, según el README del cliente; corre con `bash -c`
#
# Ejemplos reales (piloto-02, 2026-09-09):
#   A (el backend no publica CORS: vite preview tras proxy)
#     env: VITE_API_BASE_URL=   VITE_API_PROXY_TARGET=http://host.docker.internal:3303
#     servir-web.sh piloto-02a ~/…/piloto-02a/eval-copia 4303 tesina/agente-a:piloto-01 web-a.env -- \
#       'npm ci --silent >/tmp/npm.log 2>&1; npm run build >/tmp/build.log 2>&1 && exec npx vite preview --host 0.0.0.0 --port 4303'
#   B (el backend publica CORS para el origen del cliente; ver CORS_ALLOWED_ORIGINS en su env)
#     env: VITE_API_URL=http://127.0.0.1:3302   VITE_WS_URL=ws://127.0.0.1:3302/api/v1/ws
#     servir-web.sh piloto-02b ~/…/piloto-02b/eval-copia 4302 tesina/agente-b:piloto-01 web-b.env -- \
#       'npm ci --silent >/tmp/npm.log 2>&1; npm run build >/tmp/build.log 2>&1 && exec npx vite preview --host 0.0.0.0 --port 4302'
set -euo pipefail

uso() { sed -n '2,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 7 ] || uso
CELDA="$1"; COPIA="$2"; PUERTO="$3"; IMAGEN="$4"; ENV_FILE="$5"; shift 5
[ "$1" = "--" ] || { echo "falta el separador -- antes del comando de arranque" >&2; uso; }
shift
COMANDO="$*"
[ -n "$COMANDO" ] || { echo "falta el comando de arranque" >&2; uso; }
[ -d "$COPIA/web" ] || { echo "no existe $COPIA/web" >&2; exit 1; }
[ -f "$ENV_FILE" ] || { echo "no existe el archivo de variables $ENV_FILE" >&2; exit 1; }

CONTENEDOR="web-$CELDA"
COPIA="$(cd "$COPIA" && pwd)"
if docker ps -a --format '{{.Names}}' | grep -qx "$CONTENEDOR"; then
  echo "ya existe el contenedor $CONTENEDOR: borrarlo antes (docker rm -f $CONTENEDOR)" >&2
  exit 1
fi

docker run -d --name "$CONTENEDOR" \
  -w /repo/web \
  -v "$COPIA:/repo:rw" \
  -p "$PUERTO:$PUERTO" \
  --add-host host.docker.internal:host-gateway \
  --env-file "$ENV_FILE" \
  --entrypoint bash "$IMAGEN" -c "$COMANDO" >/dev/null

echo "contenedor $CONTENEDOR arrancando (imagen $IMAGEN, puerto $PUERTO)"
echo "esperando a que responda en http://127.0.0.1:$PUERTO/…"
ESPERA="${ESPERA_SEGUNDOS:-600}"
for ((i = 0; i < ESPERA; i += 5)); do
  if curl -s -o /dev/null --max-time 3 "http://127.0.0.1:$PUERTO/"; then
    echo "responde a los $i s: http://127.0.0.1:$PUERTO/"
    exit 0
  fi
  if [ "$(docker inspect -f '{{.State.Running}}' "$CONTENEDOR")" != "true" ]; then
    echo "el contenedor murió antes de responder; últimas líneas del log:" >&2
    docker logs --tail 30 "$CONTENEDOR" >&2
    exit 1
  fi
  sleep 5
done
echo "no respondió en $ESPERA s; revisar docker logs $CONTENEDOR" >&2
exit 1
