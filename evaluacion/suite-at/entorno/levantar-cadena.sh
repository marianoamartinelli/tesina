#!/usr/bin/env bash
# Levanta la cadena propia de una celda: un anvil por celda y por fase, nunca compartido
# (contrato de arranque, README de este directorio; piloto-02: las dos celdas generaron
# contra el mismo anvil y el juez de A reinició la cadena de evaluación a mitad de corrida).
#
# Uso:
#   levantar-cadena.sh <celda> <puerto>       crea anvil-<celda> y red-<celda>, despliega el
#                                             USDC-mock y escribe entorno-<celda>.env
#   levantar-cadena.sh <celda> --destruir     borra la cadena (y sus instrumentos ya corridos
#                                             quedan inválidos: hay que repetirlos)
#
#   <celda>   id de la celda o corrida (a-con-rag, piloto-02a…). Es el mismo nombre que
#             usan `pipeline/lanzar-etapa.sh` (generación) y `servir-sut.sh` (evaluación).
#   <puerto>  puerto del host que publica el nodo (los scripts del harness lo usan como
#             http://127.0.0.1:<puerto>). Adentro de red-<celda> el nodo es siempre
#             http://host.docker.internal:8545, tanto para el agente que genera como para
#             el SUT servido: el alias de red resuelve ese nombre al contenedor del anvil.
#
# Qué crea:
#   - red Docker `red-<celda>`;
#   - contenedor `anvil-<celda>` en esa red, con alias `host.docker.internal`, la imagen
#     por digest de docker-compose.yml y `--chain-id 11155111`;
#   - USDC-mock desplegado en el bloque 1 (`desplegar-usdc.py --celda`);
#   - `entorno-<celda>.env` con EVAL_RPC_URL / EVAL_USDC_ADDRESS / EVAL_USDC_DEPLOY_BLOCK
#     (`entorno.env` no se toca: es el del compose, sin celda).
#
# Reglas que hace cumplir:
#   - una cadena viva no se reinicia ni se recrea: si ya existe `anvil-<celda>` (corriendo o
#     no) el script se niega; la única salida es `--destruir`, explícita;
#   - `--destruir` borra el contenedor, la red y el .env; si la red tiene otros contenedores
#     (el SUT de la celda), avisa y deja la red.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-$AQUI/../../../.venv/bin/python}"
[ -x "$PYTHON" ] || PYTHON=python3

uso() { sed -n '2,31p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 2 ] || uso
CELDA="$1"; ARG="$2"
case "$CELDA" in ''|*[!A-Za-z0-9._-]*) echo "celda inválida: '$CELDA'" >&2; exit 1 ;; esac

CONTENEDOR="anvil-$CELDA"
RED="red-$CELDA"
ENV_CELDA="$AQUI/entorno-$CELDA.env"
IMAGEN="$(sed -n 's/^ *image: *//p' "$AQUI/docker-compose.yml" | head -1)"
[ -n "$IMAGEN" ] || { echo "no encuentro la imagen en docker-compose.yml" >&2; exit 1; }

existe() { docker ps -a --format '{{.Names}}' | grep -qx "$1"; }

if [ "$ARG" = "--destruir" ]; then
  existe "$CONTENEDOR" || { echo "no existe el contenedor $CONTENEDOR" >&2; exit 1; }
  docker rm -f "$CONTENEDOR" >/dev/null
  rm -f "$ENV_CELDA" "$AQUI/usdc-mock-$CELDA.address"
  echo "borrados: $CONTENEDOR, $(basename "$ENV_CELDA"). Los instrumentos corridos sobre esa cadena quedan inválidos."
  if docker network inspect "$RED" >/dev/null 2>&1; then
    if docker network rm "$RED" >/dev/null 2>&1; then
      echo "borrada: red $RED"
    else
      echo "la red $RED sigue en uso ($(docker network inspect -f '{{range .Containers}}{{.Name}} {{end}}' "$RED")): borrarla con docker network rm $RED cuando esos contenedores no existan" >&2
    fi
  fi
  exit 0
fi

PUERTO="$ARG"
case "$PUERTO" in ''|*[!0-9]*) echo "puerto inválido: '$PUERTO'" >&2; uso ;; esac

if existe "$CONTENEDOR"; then
  echo "ya existe $CONTENEDOR ($(docker inspect -f '{{.State.Status}}' "$CONTENEDOR")). Una cadena viva no se reinicia ni se recrea:" >&2
  echo "  levantar-cadena.sh $CELDA --destruir   la borra (e invalida lo ya evaluado sobre ella)" >&2
  exit 1
fi
[ -e "$ENV_CELDA" ] && { echo "existe $ENV_CELDA sin su contenedor: revisar y borrar a mano" >&2; exit 1; }

docker network inspect "$RED" >/dev/null 2>&1 || docker network create "$RED" >/dev/null
# Si algo falla después de crear el contenedor (nodo que no responde, despliegue del mock),
# no queda una cadena a medias que la regla de arriba impediría volver a levantar.
limpiar_si_fallo() {
  local codigo=$?
  if [ "$codigo" -ne 0 ]; then
    docker rm -f "$CONTENEDOR" >/dev/null 2>&1 || true
    rm -f "$ENV_CELDA" "$AQUI/usdc-mock-$CELDA.address"
    echo "cadena de $CELDA no levantada (exit $codigo): contenedor y .env borrados" >&2
  fi
}
trap limpiar_si_fallo EXIT
docker run -d --name "$CONTENEDOR" \
  --network "$RED" --network-alias host.docker.internal \
  -p "$PUERTO:8545" \
  --entrypoint anvil "$IMAGEN" \
  --host 0.0.0.0 --port 8545 --chain-id 11155111 >/dev/null

RPC="http://127.0.0.1:$PUERTO"
CONSULTA='{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'
for ((i = 0; i < 30; i++)); do
  RESP="$(curl -s -m 2 -X POST -H 'Content-Type: application/json' --data "$CONSULTA" "$RPC" || true)"
  case "$RESP" in *0xaa36a7*) break ;; esac
  sleep 1
done
case "$RESP" in
  *0xaa36a7*) ;;
  *) echo "el nodo no respondió eth_chainId=11155111 en $RPC (última respuesta: '$RESP')" >&2
     docker logs --tail 20 "$CONTENEDOR" >&2; exit 1 ;;
esac

"$PYTHON" "$AQUI/desplegar-usdc.py" --rpc-url "$RPC" --celda "$CELDA"

cat <<EOF

cadena de la celda $CELDA lista:
  contenedor  $CONTENEDOR   (imagen $IMAGEN)
  red         $RED          (adentro: http://host.docker.internal:8545)
  host        $RPC
  variables   source $ENV_CELDA
No reiniciar ni recrear este contenedor mientras la celda se genera o evalúa; para
borrarlo: levantar-cadena.sh $CELDA --destruir.
EOF
