#!/usr/bin/env bash
# Mini red de 3 monerod en regtest para probar la tanda de evaluación sin la red principal.
#
# Uso:
#   minired.sh arrancar [BLOQUES_INICIALES]   levanta la red y genera bloques (default 40)
#   minired.sh generador arrancar|parar        genera 1 bloque cada INTERVALO_BLOQUES s
#   minired.sh matar ev-regtest-par-a|ev-regtest-par-b   SIGKILL a un par (expulsión)
#   minired.sh parar                           borra contenedores, volúmenes y la red
#
# Red docker ev-regtest (10.48.91.0/24), con nombres propios para no chocar con
# `referencia/monerod.sh --regtest` (monero-regtest, 10.48.80.0/24):
#   ev-regtest-ref   10.48.91.10  hace de referencia; RPC completo publicado en
#                                 127.0.0.1:${PUERTO_RPC_REF:-48181}, restringido en
#                                 127.0.0.1:${PUERTO_RPC_REF_R:-48189}
#   ev-regtest-par-a 10.48.91.11  "par público"
#   ev-regtest-par-b 10.48.91.12  "par público"
# Cadena: ref ↔ par-a ↔ par-b, con --add-exclusive-node (un monerod sin pares no se da por
# sincronizado y rechaza generateblocks). Dificultad fija 1.
#
# Variables: IMAGEN_MONEROD (default tesina/monerod:v0.18.5.4), INTERVALO_BLOQUES (default 10).
set -euo pipefail

IMAGEN="${IMAGEN_MONEROD:-tesina/monerod:v0.18.5.4}"
RED=ev-regtest
SUBRED=10.48.91.0/24
IP_REF=10.48.91.10; IP_A=10.48.91.11; IP_B=10.48.91.12
PUERTO_RPC_REF="${PUERTO_RPC_REF:-48181}"
PUERTO_RPC_REF_R="${PUERTO_RPC_REF_R:-48189}"
INTERVALO="${INTERVALO_BLOQUES:-10}"

uso() { sed -n '2,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ $# -ge 1 ] || uso
[ "$1" = "-h" ] || [ "$1" = "--help" ] && uso 0

COMUNES=(--regtest --fixed-difficulty 1 --non-interactive --data-dir /datos --no-zmq
  --check-updates disabled --disable-dns-checkpoints --disable-rpc-ban
  --p2p-bind-ip 0.0.0.0 --p2p-bind-port 18080
  --rpc-bind-ip 0.0.0.0 --rpc-bind-port 18081 --confirm-external-bind
  --rpc-restricted-bind-ip 0.0.0.0 --rpc-restricted-bind-port 18089
  --max-connections-per-ip 64)

monerod() {  # monerod <nombre> <ip> [args docker extra…] -- [args monerod extra…]
  local nombre="$1" ip="$2"; shift 2
  local docker_extra=() ; while [ "$1" != "--" ]; do docker_extra+=("$1"); shift; done; shift
  docker run -d --name "$nombre" --network "$RED" --ip "$ip" ${docker_extra[@]+"${docker_extra[@]}"} \
    "$IMAGEN" "${COMUNES[@]}" "$@" >/dev/null
}

rpc_ref() {
  docker exec ev-regtest-ref python3 -c "import sys, json; sys.path.insert(0, '/opt/referencia')
from rpcmonero import json_rpc; print(json.dumps(json_rpc('http://127.0.0.1:18081', *sys.argv[1:2], *(json.loads(a) for a in sys.argv[2:]))))" "$@"
}

generar() {
  docker exec ev-regtest-ref python3 /opt/referencia/rpcmonero.py generar "$1" --rpc http://127.0.0.1:18081
}

arrancar() {
  docker network inspect "$RED" >/dev/null 2>&1 || docker network create --subnet "$SUBRED" "$RED" >/dev/null
  monerod ev-regtest-par-b "$IP_B" -- --add-exclusive-node "$IP_A:18080"
  monerod ev-regtest-par-a "$IP_A" -- --add-exclusive-node "$IP_REF:18080" --add-exclusive-node "$IP_B:18080"
  monerod ev-regtest-ref "$IP_REF" -p "127.0.0.1:$PUERTO_RPC_REF:18081" -p "127.0.0.1:$PUERTO_RPC_REF_R:18089" \
    -- --add-exclusive-node "$IP_A:18080"
  # generateblocks falla mientras el nodo no se da por sincronizado (necesita un par).
  for _ in $(seq 1 60); do
    if generar "${1:-40}" >/dev/null 2>&1; then
      echo "ev-regtest arriba; ref: $(rpc_ref get_last_block_header | python3 -c 'import sys, json; h = json.load(sys.stdin)["block_header"]; print("altura", h["height"])')" >&2
      return 0
    fi
    sleep 2
  done
  echo "ev-regtest-ref no aceptó generateblocks en 120 s" >&2; docker logs --tail 20 ev-regtest-ref >&2; exit 1
}

generador() {
  case "${1:-}" in
    arrancar)
      docker rm -f ev-regtest-generador >/dev/null 2>&1 || true
      docker run -d --name ev-regtest-generador --network "$RED" --entrypoint python3 "$IMAGEN" -c "
import sys, time; sys.path.insert(0, '/opt/referencia')
from rpcmonero import generar
while True:
    time.sleep($INTERVALO)
    try: print(generar('http://$IP_REF:18081', 1), flush=True)
    except Exception as e: print('error', e, flush=True)
" >/dev/null ;;
    parar) docker rm -f ev-regtest-generador >/dev/null 2>&1 || true ;;
    *) uso ;;
  esac
}

parar() {
  for c in ev-regtest-generador ev-regtest-ref ev-regtest-par-a ev-regtest-par-b; do
    docker rm -f -v "$c" >/dev/null 2>&1 || true
  done
  docker network rm "$RED" >/dev/null 2>&1 || true
}

case "$1" in
  arrancar) arrancar "${2:-40}" ;;
  generador) generador "${2:-}" ;;
  matar) [[ "${2:-}" =~ ^ev-regtest-par-[ab]$ ]] || uso; docker kill "$2" >/dev/null ;;
  parar) parar ;;
  *) uso ;;
esac
