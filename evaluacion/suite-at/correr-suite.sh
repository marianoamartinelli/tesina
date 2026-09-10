#!/usr/bin/env bash
# Corrida H8 de la suite black-box contra un SUT en contenedor (protocolo §3 paso 6.2).
#
# Uso:
#   correr-suite.sh <contenedor-sut> <dir-salida> [args de pytest…]
#
# Hace seis cosas que en piloto-02 dependían de la memoria del operador:
#   1. exige las variables de una corrida H8 (SUITE_MODO=h8; conftest.py las verifica
#      antes de colectar) — sin EXCHANGE_WS_URL los tests de WebSocket saltaban en
#      silencio (INT-05 de piloto-02b);
#   2. graba `docker events` del contenedor del SUT durante toda la corrida en
#      <dir-salida>/eventos-<contenedor>.log, para distinguir las muertes pedidas por la
#      suite de las espontáneas (INT-06 de piloto-02a/b);
#   3. deja en <dir-salida>: suite.out (salida completa), resultados-at.csv,
#      reinicios-sut.log (hora de cada reinicio, helpers/reinicios.py) y el log de eventos;
#   4. toma la cadena de la celda, no la de 8545: con <contenedor-sut> = sut-<celda> lee
#      entorno/entorno-<celda>.env (EVAL_RPC_URL / EVAL_USDC_ADDRESS / EVAL_USDC_DEPLOY_BLOCK,
#      escrito por levantar-cadena.sh), exige que anvil-<celda> esté corriendo y graba también
#      sus eventos: un `die`/`start` del anvil en ese log es una cadena reiniciada a mitad de
#      la suite (H4-08 de piloto-02a), y la corrida no vale;
#   5. precondición dura (ADR-029 D6): antes de pytest lee GET /api/v1/hot-wallet del SUT
#      (entorno/verificar-hot-wallet.py) y exige en esa dirección ≥ 100 ETH y ≥ 10¹² USDC-min
#      en la cadena de la celda; si no, aborta con exit ≠ 0. En piloto-02 la emisora de B no
#      se fondeó y la de A no tenía USDC: ep08 midió el entorno (ADR-029). La línea
#      HOT_WALLET=… ETH_WEI=… USDC_MIN=… queda en suite.out y va al manifest §6;
#   6. precondición dura de la cadena (entorno/verificar-cadena.py): antes de todo exige que
#      anvil-<celda> esté `running`, responda eth_chainId = 11155111 y eth_blockNumber y
#      tenga el USDC-mock desplegado (hasta 60 s de reintentos); si no, aborta con el
#      comando para levantarla y exit ≠ 0. Al terminar pytest la vuelve a verificar: si dejó
#      de responder, o si conftest.py anunció la caída durante la corrida, la corrida no vale
#      y se repite entera después de levantarla (exit ≠ 0; registrar en intervenciones.md).
#
# Variables que hay que exportar antes (README §"Cómo se corre una evaluación"):
#   EXCHANGE_API_URL EXCHANGE_WS_URL SUITE_CMD_REINICIO_SUT. Las EVAL_* salen del .env de la
#   celda; SUITE_RESULTADOS_AT y SUITE_LOG_REINICIOS las fija este script.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-$AQUI/../../.venv/bin/python}"

uso() { sed -n '2,34p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 2 ] || uso
SUT="$1"; SALIDA="$2"; shift 2

docker inspect "$SUT" >/dev/null 2>&1 || { echo "no existe el contenedor $SUT" >&2; exit 1; }
case "$SUT" in sut-*) ;; *) echo "el contenedor del SUT se llama sut-<celda> (servir-sut.sh): '$SUT'" >&2; exit 1 ;; esac
CELDA="${SUT#sut-}"
ANVIL="anvil-$CELDA"
ENV_CELDA="$AQUI/entorno/entorno-$CELDA.env"
[ -f "$ENV_CELDA" ] || { echo "no existe $ENV_CELDA: la suite corre sobre la cadena de la celda (levantar-cadena.sh $CELDA <puerto>)" >&2; exit 1; }
[ "$(docker inspect -f '{{.State.Running}}' "$ANVIL" 2>/dev/null)" = "true" ] || { echo "el contenedor $ANVIL no está corriendo" >&2; exit 1; }
set -a; . "$ENV_CELDA"; set +a
mkdir -p "$SALIDA"
SALIDA="$(cd "$SALIDA" && pwd)"
export SUITE_MODO=h8
export SUITE_RESULTADOS_AT="$SALIDA/resultados-at.csv"
export SUITE_LOG_REINICIOS="$SALIDA/reinicios-sut.log"
for v in EXCHANGE_API_URL EXCHANGE_WS_URL SUITE_CMD_REINICIO_SUT EVAL_RPC_URL EVAL_USDC_ADDRESS EVAL_USDC_DEPLOY_BLOCK; do
  [ -n "${!v:-}" ] || { echo "falta exportar $v" >&2; exit 1; }
done
[ -e "$SUITE_RESULTADOS_AT" ] && { echo "ya existe $SUITE_RESULTADOS_AT: una corrida H8 se corre una sola vez; usar otro directorio" >&2; exit 1; }

# Precondición dura: la cadena de la celda está arriba (contenedor running, chainId 11155111,
# bloque que responde, USDC-mock con código); hasta 60 s de reintentos.
CADENA_TIMEOUT="${CADENA_TIMEOUT:-60}"
if ! CADENA_LINEA="$("$PYTHON" "$AQUI/entorno/verificar-cadena.py" --celda "$CELDA" --timeout "$CADENA_TIMEOUT")"; then
  echo "cadena de la celda $CELDA no verificada: la suite no se corre. Levantarla (entorno/levantar-cadena.sh $CELDA <puerto>) y relanzar la suite" >&2
  exit 1
fi
echo "$CADENA_LINEA"

# Precondición dura: hot wallet publicada (HU-06-05 RN-4) y fondeada (≥ 100 ETH, ≥ 10¹² USDC-min)
HOT_WALLET_MIN_ETH="${HOT_WALLET_MIN_ETH:-100}"
HOT_WALLET_MIN_USDC="${HOT_WALLET_MIN_USDC:-1000000}"
if ! HOT_WALLET_LINEA="$("$PYTHON" "$AQUI/entorno/verificar-hot-wallet.py" --min-eth "$HOT_WALLET_MIN_ETH" --min-usdc "$HOT_WALLET_MIN_USDC")"; then
  echo "hot wallet no verificada: la suite no se corre (ADR-029 D6). Publicarla (GET /api/v1/hot-wallet) y fondearla con entorno/fondear.py <hot-wallet> --eth $HOT_WALLET_MIN_ETH --usdc $HOT_WALLET_MIN_USDC" >&2
  exit 1
fi
echo "$HOT_WALLET_LINEA"

EVENTOS="$SALIDA/eventos-$SUT.log"
docker events --filter "container=$SUT" --filter "container=$ANVIL" \
  --format '{{.Time}} {{index .Actor.Attributes "name"}} {{.Action}} exit={{index .Actor.Attributes "exitCode"}} signal={{index .Actor.Attributes "signal"}}' \
  > "$EVENTOS" 2>&1 &
EVENTOS_PID=$!
trap 'kill $EVENTOS_PID 2>/dev/null || true' EXIT

{
  echo "# $(date -Iseconds) sut=$SUT anvil=$ANVIL EXCHANGE_API_URL=$EXCHANGE_API_URL EXCHANGE_WS_URL=$EXCHANGE_WS_URL"
  echo "# SUITE_CMD_REINICIO_SUT=$SUITE_CMD_REINICIO_SUT EVAL_RPC_URL=$EVAL_RPC_URL EVAL_USDC_ADDRESS=$EVAL_USDC_ADDRESS EVAL_USDC_DEPLOY_BLOCK=$EVAL_USDC_DEPLOY_BLOCK"
  echo "# $CADENA_LINEA (verificado antes de pytest)"
  echo "# $HOT_WALLET_LINEA (verificado antes de pytest: ≥ $HOT_WALLET_MIN_ETH ETH y ≥ $HOT_WALLET_MIN_USDC USDC)"
} > "$SALIDA/suite.out"

cd "$AQUI"
set +e
"$PYTHON" -m pytest tests/ -q "$@" 2>&1 | tee -a "$SALIDA/suite.out"
CODIGO=${PIPESTATUS[0]}
set -e
echo "# $(date -Iseconds) pytest exit=$CODIGO" >> "$SALIDA/suite.out"
sleep 1

# Cierre: la cadena tiene que seguir arriba. Si no responde ahora, o si conftest.py anunció
# que dejó de responder a mitad de la corrida, la corrida no vale y se repite entera.
CADENA_CAIDA=""
if CADENA_FINAL="$("$PYTHON" "$AQUI/entorno/verificar-cadena.py" --celda "$CELDA" --timeout 10 2>&1)"; then
  echo "# $CADENA_FINAL (verificado al terminar pytest)" >> "$SALIDA/suite.out"
else
  CADENA_CAIDA="al terminar pytest: $CADENA_FINAL"
fi
if grep -q "CORRIDA H8 INVÁLIDA: la cadena local dejó de responder" "$SALIDA/suite.out"; then
  CADENA_CAIDA="${CADENA_CAIDA:-durante pytest: $(grep -m1 "la cadena local dejó de responder" "$SALIDA/suite.out")}"
fi

echo
echo "salida:     $SALIDA/suite.out (pytest exit=$CODIGO)"
echo "resultados: $SUITE_RESULTADOS_AT"
echo "reinicios:  $SUITE_LOG_REINICIOS ($( [ -f "$SUITE_LOG_REINICIOS" ] && grep -c $'\tantes\t' "$SUITE_LOG_REINICIOS" || echo 0 ) pedidos por la suite)"
echo "eventos:    $EVENTOS ($(grep -c " $SUT die " "$EVENTOS" || true) die del SUT; comparar con los reinicios: un die de más es una muerte espontánea)"
if grep -q " $ANVIL " "$EVENTOS"; then
  echo "ATENCIÓN: $ANVIL tuvo eventos durante la suite (cadena tocada a mitad de corrida; la corrida no vale):"
  grep " $ANVIL " "$EVENTOS"
fi
echo "hot wallet:  $HOT_WALLET_LINEA (manifest §6 evaluador.hot_wallet)"
if [ -n "$CADENA_CAIDA" ]; then
  echo "CORRIDA H8 INVÁLIDA: la cadena local dejó de responder durante la corrida ($CADENA_CAIDA); levantarla (entorno/levantar-cadena.sh $CELDA --destruir; entorno/levantar-cadena.sh $CELDA <puerto>) y repetir la corrida entera. Registrarlo en intervenciones.md" | tee -a "$SALIDA/suite.out" >&2
  exit 3
fi
echo "copiar los cuatro archivos a runs/<id>/"
