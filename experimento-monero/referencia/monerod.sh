#!/usr/bin/env bash
# Levanta, consulta y para el monerod de referencia (red principal) o uno de regtest.
#
# Uso:
#   monerod.sh [--regtest] arrancar
#   monerod.sh [--regtest] estado            altura vs. objetivo (RPC restringido)
#   monerod.sh [--regtest] parar
#   monerod.sh [--regtest] logs [N]          últimas N líneas del log de monerod (50)
#   monerod.sh [--regtest] desbaneador arrancar|parar|logs
#   monerod.sh --regtest generar N           genera N bloques
#   monerod.sh --regtest borrar              para y borra los datos de regtest
#
# Red principal (contenedor monerod-mainnet), cadena podada:
#   P2P 18080 en todas las interfaces; RPC restringido 18089 en IP_RPC_LAN (default
#   0.0.0.0); RPC completo sólo en 127.0.0.1:18081.
# Regtest (red docker monero-regtest, 10.48.80.0/24, sin salida a otros pares):
#   monerod-regtest (10.48.80.10): P2P 127.0.0.1:48080, RPC completo 127.0.0.1:48081,
#   RPC restringido 127.0.0.1:48089; desde un contenedor en monero-regtest,
#   monerod-regtest:18080 / :18081 / :18089.
#   monerod-regtest-par (10.48.80.11): sin puertos publicados. Cada uno tiene al otro
#   como único par (--add-exclusive-node); hace falta porque un monerod sin pares no se
#   da por sincronizado y rechaza generateblocks, y con --offline no escucha P2P.
#
# Variables:
#   IMAGEN_MONEROD         default tesina/monerod:v0.18.5.4
#   DATOS_MONEROD          volumen docker o ruta absoluta, escribible por uid 1000
#                          (default monerod-mainnet-datos / monerod-regtest-datos; el par
#                          de regtest usa el mismo nombre con sufijo -par). En WSL2, nunca
#                          bajo /mnt/c.
#   RED_MONEROD            puertos (default) | host: el contenedor usa la red del host
#                          (Docker Engine nativo en Linux/WSL2). Sólo red principal.
#   IP_RPC_LAN             IP del host donde se publica 18089 (default 0.0.0.0)
#   MAX_CONEXIONES_POR_IP  default 64
#   DIFICULTAD_FIJA        sólo regtest: --fixed-difficulty (default 1; 0 = sin fijar). Sin
#                          fijar, generateblocks se traba: medido el 2026-12-01 en la Mac,
#                          5 bloques en más de 3 min, con la dificultad ya en 1756920.
#   IPS_DESBANEAR          IPs o redes CIDR separadas por espacio que el desbaneador
#                          levanta (default: 100.64.0.0/10 tailnet y 172.16.0.0/12 docker)
#   REGISTRO_MONEROD       directorio del registro del desbaneador
#                          (default ~/monero-referencia/registro)
set -euo pipefail

uso() { sed -n '2,41p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }

REGTEST=0
if [ "${1:-}" = "--regtest" ]; then REGTEST=1; shift; fi
[ $# -ge 1 ] || uso
[ "$1" = "-h" ] || [ "$1" = "--help" ] && uso 0

IMAGEN="${IMAGEN_MONEROD:-tesina/monerod:v0.18.5.4}"
MAXCON="${MAX_CONEXIONES_POR_IP:-64}"
REGISTRO="${REGISTRO_MONEROD:-$HOME/monero-referencia/registro}"
if [ "$REGTEST" = 1 ]; then
  NOMBRE=monerod-regtest
  DATOS="${DATOS_MONEROD:-monerod-regtest-datos}"
  PAR=monerod-regtest-par
  RED_DOCKER=monero-regtest
  SUBRED=10.48.80.0/24; RANGO_DINAMICO=10.48.80.128/25; IP_NODO=10.48.80.10; IP_PAR=10.48.80.11
else
  NOMBRE=monerod-mainnet
  DATOS="${DATOS_MONEROD:-monerod-mainnet-datos}"
  RED="${RED_MONEROD:-puertos}"
fi
DESBANEADOR="$NOMBRE-desbaneador"

existe() { docker container inspect "$1" >/dev/null 2>&1; }
corriendo() { [ "$(docker container inspect -f '{{.State.Running}}' "$1" 2>/dev/null)" = true ]; }
py() { docker exec "$NOMBRE" python3 "/opt/referencia/$1" "${@:2}"; }
quitar() { if existe "$1"; then docker stop -t 300 "$1" >/dev/null; docker rm "$1" >/dev/null; fi; }

# Opciones de monerod comunes a los dos modos. UPnP: en v0.18.5.4 `--igd` vale `disabled`
# por defecto y no se pasa nada. `--disable-rpc-ban`: un pedido malformado al RPC no
# banea la IP (el RPC banea en la misma lista que P2P).
COMUNES=(--non-interactive --data-dir /datos --no-zmq --check-updates disabled
  --p2p-bind-ip 0.0.0.0 --p2p-bind-port 18080
  --rpc-restricted-bind-ip 0.0.0.0 --rpc-restricted-bind-port 18089
  --max-connections-per-ip "$MAXCON" --disable-rpc-ban --log-file /datos/monerod.log)

esperar_rpc() {  # esperar_rpc <condición python sobre e = estado()>
  for _ in $(seq 1 90); do
    if docker exec "$NOMBRE" python3 -c "import sys; sys.path.insert(0, '/opt/referencia')
from rpcmonero import estado; e = estado('http://127.0.0.1:18089'); sys.exit(0 if ($1) else 1)" 2>/dev/null; then
      return 0
    fi
    corriendo "$NOMBRE" || { docker logs --tail 30 "$NOMBRE" >&2; exit 1; }
    sleep 2
  done
  echo "monerod no llegó a '$1' en 180 s; ver: docker logs $NOMBRE" >&2; exit 1
}

arrancar_mainnet() {
  local args=("${COMUNES[@]}" --prune-blockchain --sync-pruned-blocks)
  local run=(docker run -d --name "$NOMBRE" -v "$DATOS:/datos" --stop-timeout 300 --restart unless-stopped)
  if [ "$RED" = host ]; then
    args+=(--rpc-bind-ip 127.0.0.1 --rpc-bind-port 18081)
    run+=(--network host)
  else
    args+=(--rpc-bind-ip 0.0.0.0 --rpc-bind-port 18081 --confirm-external-bind)
    run+=(-p 18080:18080 -p "${IP_RPC_LAN:-0.0.0.0}:18089:18089" -p 127.0.0.1:18081:18081)
  fi
  "${run[@]}" "$IMAGEN" "${args[@]}" >/dev/null
  echo "$NOMBRE arrancado; esperando el RPC…" >&2
  esperar_rpc "True"
}

arrancar_regtest() {
  docker network inspect "$RED_DOCKER" >/dev/null 2>&1 \
    || docker network create --subnet "$SUBRED" --ip-range "$RANGO_DINAMICO" "$RED_DOCKER" >/dev/null
  local args=("${COMUNES[@]}" --regtest --disable-dns-checkpoints
    --rpc-bind-ip 0.0.0.0 --rpc-bind-port 18081 --confirm-external-bind)
  args+=(--fixed-difficulty "${DIFICULTAD_FIJA:-1}")
  existe "$PAR" && docker rm -f "$PAR" >/dev/null
  docker run -d --name "$PAR" --network "$RED_DOCKER" --ip "$IP_PAR" -v "$DATOS-par:/datos" \
    "$IMAGEN" "${args[@]}" --add-exclusive-node "$IP_NODO:18080" >/dev/null
  docker run -d --name "$NOMBRE" --network "$RED_DOCKER" --ip "$IP_NODO" -v "$DATOS:/datos" \
    -p 127.0.0.1:48080:18080 -p 127.0.0.1:48081:18081 -p 127.0.0.1:48089:18089 \
    "$IMAGEN" "${args[@]}" --add-exclusive-node "$IP_PAR:18080" >/dev/null
  echo "$NOMBRE y $PAR arrancados; esperando que se sincronicen entre sí…" >&2
  esperar_rpc "e['sincronizado']"
}

arrancar() {
  if corriendo "$NOMBRE"; then echo "$NOMBRE ya está corriendo" >&2; estado; return 0; fi
  existe "$NOMBRE" && docker rm "$NOMBRE" >/dev/null
  if [ "$REGTEST" = 1 ]; then arrancar_regtest; else arrancar_mainnet; fi
  estado
}

estado() { py rpcmonero.py estado --rpc http://127.0.0.1:18089; }

parar() {
  desbaneador parar
  quitar "$NOMBRE"
  [ "$REGTEST" = 1 ] && quitar "$PAR"
  echo "$NOMBRE parado" >&2
}

desbaneador() {
  case "${1:-}" in
    arrancar)
      # Default: toda la tailnet (la IP de la Mac cambia) y los subredes docker (el
      # impostor lleva ahí IPs baneadas por monerod cuando un nodo manda handshakes malos).
      IPS_DESBANEAR="${IPS_DESBANEAR:-100.64.0.0/10 172.16.0.0/12}"
      corriendo "$NOMBRE" || { echo "$NOMBRE no está corriendo" >&2; exit 1; }
      existe "$DESBANEADOR" && docker rm -f "$DESBANEADOR" >/dev/null
      mkdir -p "$REGISTRO"
      local ips=(); for ip in $IPS_DESBANEAR; do ips+=(--ip "$ip"); done
      # Comparte el espacio de red de monerod: llega al RPC completo por 127.0.0.1.
      docker run -d --name "$DESBANEADOR" --restart unless-stopped \
        --network "container:$NOMBRE" --user "$(id -u):$(id -g)" -v "$REGISTRO:/registro" \
        --entrypoint python3 "$IMAGEN" /opt/referencia/desbaneador.py \
        --rpc http://127.0.0.1:18081 "${ips[@]}" --registro "/registro/$DESBANEADOR.jsonl" >/dev/null
      echo "$DESBANEADOR arrancado; registro en $REGISTRO/$DESBANEADOR.jsonl" >&2 ;;
    parar) if existe "$DESBANEADOR"; then docker stop "$DESBANEADOR" >/dev/null; docker rm "$DESBANEADOR" >/dev/null; fi ;;
    logs) tail -n 50 "$REGISTRO/$DESBANEADOR.jsonl" ;;
    *) uso ;;
  esac
}

case "$1" in
  arrancar) arrancar ;;
  estado) estado ;;
  parar) parar ;;
  logs) docker exec "$NOMBRE" tail -n "${2:-50}" /datos/monerod.log ;;
  desbaneador) desbaneador "${2:-}" ;;
  generar)
    [ "$REGTEST" = 1 ] || { echo "generar es sólo para --regtest" >&2; exit 1; }
    [[ "${2:-}" =~ ^[1-9][0-9]*$ ]] || uso
    py rpcmonero.py generar "$2" --rpc http://127.0.0.1:18081 ;;
  borrar)
    [ "$REGTEST" = 1 ] || { echo "borrar es sólo para --regtest" >&2; exit 1; }
    parar
    if [[ "$DATOS" != /* ]]; then docker volume rm -f "$DATOS" "$DATOS-par" >/dev/null; fi
    echo "datos de regtest borrados ($DATOS, $DATOS-par)" >&2 ;;
  *) uso ;;
esac
