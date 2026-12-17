#!/usr/bin/env bash
# Lanza una corrida del experimento de nodo Monero desacoplada de la terminal.
#
# Arranca `orquestar.py <corrida>` en sesión propia (`setsid`; en macOS, un fork de perl
# con `setsid`), stdin cerrado; stdout/stderr van a `registro/orquestador-<corrida>-<ts>.out`
# y el PID al `.pid` vecino.
# Motivo (H4-02, piloto-02): la sesión que operaba la corrida mató a los orquestadores
# en segundo plano; nohup+disown no alcanzó (2026-12-16) y una sesión nueva sí sobrevive.
#
# Uso:
#   experimento-monero/pipeline/lanzar.sh <corrida> [--repo <repo-satelite>]
#
#   <corrida>  <celda>-r<N>, p. ej. nodo-con-corpus-low-r1 o plan-a-sin-corpus-r1
#   --repo     por defecto $TESINA_RUNS/monero/<corrida>/tesina-run-<corrida>
#              (TESINA_RUNS: $HOME/Desktop/projects/tesina-runs)
#
# Desde una sesión de agente: invocarlo en primer plano (vuelve al instante), nunca en
# segundo plano de la sesión.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ_TESINA="$(cd "$AQUI/../.." && pwd)"
PYTHON="${PYTHON:-$RAIZ_TESINA/.venv/bin/python}"
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"

uso() { sed -n '2,18p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }

[ $# -ge 1 ] || uso
case "$1" in -h|--help) uso 0 ;; esac
CORRIDA="$1"; shift
REPO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) REPO="$2"; shift 2 ;;
    -h|--help) uso 0 ;;
    *) echo "argumento desconocido: $1" >&2; uso ;;
  esac
done

[[ "$CORRIDA" =~ ^(nodo-(con-corpus|ing-inversa)-(low|high)|plan-(a|b|q)-(con-corpus|sin-corpus))-r[1-9][0-9]*$ ]] \
  || { echo "id de corrida inválido: '$CORRIDA'" >&2; exit 1; }
[ -x "$PYTHON" ] || { echo "no existe el intérprete $PYTHON (PYTHON=… para otro)" >&2; exit 1; }

[ -n "$REPO" ] || REPO="$TESINA_RUNS/monero/$CORRIDA/tesina-run-$CORRIDA"
[ -d "$REPO/.git" ] || { echo "el repo satélite $REPO no existe o no es un repo git (crear-repo.sh)" >&2; exit 1; }
REPO="$(cd "$REPO" && pwd)"
LOGS="$(dirname "$REPO")/registro"  # no se monta en el contenedor del agente
mkdir -p "$LOGS"

TS="$(date +%Y%m%d-%H%M%S)"
SALIDA="$LOGS/orquestador-$CORRIDA-$TS.out"
PIDFILE="$LOGS/orquestador-$CORRIDA-$TS.pid"

{
  echo "# $(date -Iseconds) corrida=$CORRIDA"
  echo "# $PYTHON $AQUI/orquestar.py $CORRIDA --repo $REPO"
} > "$SALIDA"

cd "$AQUI"
# setsid en vez de solo nohup+disown: la limpieza de procesos de la sesión que lanza mató
# orquestadores así (2026-12-16, dos intentos muertos de las r2); sesión propia sobrevive.
# macOS no trae `setsid`: el equivalente es un fork de perl que hace setsid y exec. En los
# dos casos $! es el orquestador (perl bifurca y el padre muere antes del exec).
if command -v setsid >/dev/null 2>&1; then
  setsid "$PYTHON" "$AQUI/orquestar.py" "$CORRIDA" --repo "$REPO" >> "$SALIDA" 2>&1 < /dev/null &
else
  perl -MPOSIX -e 'fork && exit; setsid; exec @ARGV' \
    "$PYTHON" "$AQUI/orquestar.py" "$CORRIDA" --repo "$REPO" >> "$SALIDA" 2>&1 < /dev/null &
fi
PID=$!
disown "$PID" 2>/dev/null || true
sleep 0.5
if ! kill -0 "$PID" 2>/dev/null; then
  # setsid bifurca cuando el lanzador es líder de grupo: $! es el padre efímero; se relee
  # el pid real. Si tampoco hay orquestador, el lanzador falló: el motivo está en $SALIDA.
  REAL="$(pgrep -f "orquestar.py $CORRIDA" | head -n 1)" || true
  [ -n "$REAL" ] || { echo "el orquestador murió al lanzarse; ver $SALIDA" >&2; exit 1; }
  PID="$REAL"
fi
echo "$PID" > "$PIDFILE"

echo "orquestador lanzado: pid $PID (corrida $CORRIDA)"
echo "salida: $SALIDA"
echo "pid:    $PIDFILE"
echo "seguir: tail -f $SALIDA   |   detener: kill \$(cat $PIDFILE); docker stop agente-gen-$CORRIDA"
