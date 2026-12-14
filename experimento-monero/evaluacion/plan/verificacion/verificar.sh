#!/usr/bin/env bash
# Regenera la evidencia de clave.yaml en regtest (Mac o PC, Docker con las imágenes
# tesina/monerod:v0.18.5.4 y tesina/monero-nodo:nodo-01). Tardó 17 min en la Mac (2026-12-01).
#
#   verificar.sh [DIR_SALIDA]        (default: ../evidencia)
#
# 1. Regtest con dificultad fija 1 y BLOQUES bloques (default 10600, más que los ids que
#    monerod devuelve en una respuesta de cadena): sondas_p2p.py (en dos contenedores,
#    keepalive aparte) y sondas_bloques.py; recorte del log de monerod.
# 2. Regtest sin dificultad fija: sondas_dificultad.py; get_bans desde la Mac.
# Al final borra contenedores, volúmenes y la red (también si falla).
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EVAL="$(cd "$AQUI/../.." && pwd)"
SALIDA="$(mkdir -p "${1:-$AQUI/../evidencia}" && cd "${1:-$AQUI/../evidencia}" && pwd)"
IMAGEN_NODO="${IMAGEN_NODO:-tesina/monero-nodo:nodo-01}"
BLOQUES="${BLOQUES:-10600}"
RT="python3 $AQUI/regtest_plan.py"

trap '$RT parar' EXIT

sonda() {  # sonda NOMBRE SCRIPT ARGS...
  docker run --rm --name "evalplan-sonda-$1" --network evalplan-regtest \
    -v "$EVAL":/ev:ro -v "$SALIDA":/salida -e EVAL_NODO=/ev/nodo -w /ev/plan/verificacion \
    --entrypoint python3 "$IMAGEN_NODO" "${@:2}"
}

echo "== regtest con dificultad fija 1, $BLOQUES bloques"
$RT arrancar --dificultad 1
$RT generar-hasta "$BLOQUES"

sonda keepalive sondas_p2p.py --salida /salida --parte keepalive --espera-keepalive 300 &
KA=$!
sleep 5
sonda p2p sondas_p2p.py --salida /salida --parte resto
sonda bloques sondas_bloques.py --salida /salida
wait "$KA"
# Lo que monerod registra sobre las conexiones de las sondas (no las del par), con los
# hashes y puertos normalizados y contado por línea distinta.
docker exec evalplan-regtest cat /datos/monerod.log \
  | grep -v -E "net\.p2p\.traffic|daemon\.rpc|perf\.|10\.48\.86\.11:|CLOSE CONNECTION|state: " \
  | grep -E "10\.48\.86\.1[2-9][0-9]" | cut -f3- \
  | sed -E 's/[0-9a-f]{64}/<hash>/g; s/10\.48\.86\.[0-9]+:[0-9]+( [0-9a-f-]{36})?/SONDA/g' \
  | sort | uniq -c | sort -rn > "$SALIDA/monerod-log-regtest-1.txt" || true

echo "== regtest sin dificultad fija"
$RT arrancar --dificultad 0
sonda dificultad sondas_dificultad.py --salida /salida
curl -s http://127.0.0.1:49281/json_rpc -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":"0","method":"get_bans"}' > "$SALIDA/get-bans-regtest-0.json"
docker exec evalplan-regtest grep -E "enough proof of work|blocked" /datos/monerod.log \
  | cut -f1,3- > "$SALIDA/monerod-log-regtest-0.txt" || true
echo "listo: $SALIDA"
