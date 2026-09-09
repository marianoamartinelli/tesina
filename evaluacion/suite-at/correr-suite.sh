#!/usr/bin/env bash
# Corrida H8 de la suite black-box contra un SUT en contenedor (protocolo §3 paso 6.2).
#
# Uso:
#   correr-suite.sh <contenedor-sut> <dir-salida> [args de pytest…]
#
# Hace tres cosas que en piloto-02 dependían de la memoria del operador:
#   1. exige las variables de una corrida H8 (SUITE_MODO=h8; conftest.py las verifica
#      antes de colectar) — sin EXCHANGE_WS_URL los tests de WebSocket saltaban en
#      silencio (INT-05 de piloto-02b);
#   2. graba `docker events` del contenedor del SUT durante toda la corrida en
#      <dir-salida>/eventos-<contenedor>.log, para distinguir las muertes pedidas por la
#      suite de las espontáneas (INT-06 de piloto-02a/b);
#   3. deja en <dir-salida>: suite.out (salida completa), resultados-at.csv,
#      reinicios-sut.log (hora de cada reinicio, helpers/reinicios.py) y el log de eventos.
#
# Variables que hay que exportar antes (README §"Cómo se corre una evaluación"):
#   EXCHANGE_API_URL EXCHANGE_WS_URL SUITE_CMD_REINICIO_SUT EVAL_RPC_URL EVAL_USDC_ADDRESS
#   EVAL_USDC_DEPLOY_BLOCK. SUITE_RESULTADOS_AT y SUITE_LOG_REINICIOS las fija este script.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-$AQUI/../../.venv/bin/python}"

uso() { sed -n '2,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 2 ] || uso
SUT="$1"; SALIDA="$2"; shift 2

docker inspect "$SUT" >/dev/null 2>&1 || { echo "no existe el contenedor $SUT" >&2; exit 1; }
mkdir -p "$SALIDA"
SALIDA="$(cd "$SALIDA" && pwd)"
export SUITE_MODO=h8
export SUITE_RESULTADOS_AT="$SALIDA/resultados-at.csv"
export SUITE_LOG_REINICIOS="$SALIDA/reinicios-sut.log"
for v in EXCHANGE_API_URL EXCHANGE_WS_URL SUITE_CMD_REINICIO_SUT EVAL_RPC_URL EVAL_USDC_ADDRESS EVAL_USDC_DEPLOY_BLOCK; do
  [ -n "${!v:-}" ] || { echo "falta exportar $v" >&2; exit 1; }
done
[ -e "$SUITE_RESULTADOS_AT" ] && { echo "ya existe $SUITE_RESULTADOS_AT: una corrida H8 se corre una sola vez; usar otro directorio" >&2; exit 1; }

EVENTOS="$SALIDA/eventos-$SUT.log"
docker events --filter "container=$SUT" \
  --format '{{.Time}} {{.Action}} exit={{index .Actor.Attributes "exitCode"}} signal={{index .Actor.Attributes "signal"}}' \
  > "$EVENTOS" 2>&1 &
EVENTOS_PID=$!
trap 'kill $EVENTOS_PID 2>/dev/null || true' EXIT

{
  echo "# $(date -Iseconds) sut=$SUT EXCHANGE_API_URL=$EXCHANGE_API_URL EXCHANGE_WS_URL=$EXCHANGE_WS_URL"
  echo "# SUITE_CMD_REINICIO_SUT=$SUITE_CMD_REINICIO_SUT EVAL_RPC_URL=$EVAL_RPC_URL EVAL_USDC_ADDRESS=$EVAL_USDC_ADDRESS EVAL_USDC_DEPLOY_BLOCK=$EVAL_USDC_DEPLOY_BLOCK"
} > "$SALIDA/suite.out"

cd "$AQUI"
set +e
"$PYTHON" -m pytest tests/ -q "$@" 2>&1 | tee -a "$SALIDA/suite.out"
CODIGO=${PIPESTATUS[0]}
set -e
echo "# $(date -Iseconds) pytest exit=$CODIGO" >> "$SALIDA/suite.out"
sleep 1

echo
echo "salida:     $SALIDA/suite.out (pytest exit=$CODIGO)"
echo "resultados: $SUITE_RESULTADOS_AT"
echo "reinicios:  $SUITE_LOG_REINICIOS ($( [ -f "$SUITE_LOG_REINICIOS" ] && grep -c $'\tantes\t' "$SUITE_LOG_REINICIOS" || echo 0 ) pedidos por la suite)"
echo "eventos:    $EVENTOS ($(grep -c ' die ' "$EVENTOS" || true) die; comparar con los reinicios: un die de más es una muerte espontánea)"
echo "copiar los cuatro archivos a runs/<id>/"
