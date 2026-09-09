#!/usr/bin/env bash
# Lanza una etapa de una celda desacoplada de la terminal (hallazgo H4-02 de piloto-02).
#
# El orquestador de Python no cambia: este script sólo decide qué orquestador corre
# (la familia sale de `harness:` en la config de la celda), lo arranca con `nohup`
# fuera del control del proceso que lo invoca, manda stdout/stderr a
# `<repo>/../logs/orquestador-<etapa>-<timestamp>.out` y deja el PID en el `.pid`
# vecino. En piloto-02 la sesión de Claude Code que operaba la corrida mató a los dos
# orquestadores como procesos en segundo plano suyos («memoria baja» del host): 48 min
# de trabajo por celda cortados sin evento `corte`. Un proceso lanzado así no es hijo
# controlado de ninguna sesión.
#
# Uso:
#   pipeline/lanzar-etapa.sh <celda> <etapa> [--desde-paso N] [--repo <repo-satelite>]
#
#   <celda>  nombre de `pipeline/config/<celda>.yaml` (a-con-rag, b-sin-rag, piloto-02a…)
#   <etapa>  backend | web | mobile
#   --repo   por defecto `$TESINA_RUNS/<celda>/tesina-run-<celda>`, el layout que fija
#            `crear-repo-satelite.sh` (TESINA_RUNS: $HOME/Desktop/projects/tesina-runs)
#
# Desde una sesión de Claude Code: invocarlo en una llamada de Bash en primer plano
# (vuelve al instante), nunca con `run_in_background`, que es lo que lo convertiría
# otra vez en un proceso de la sesión.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(dirname "$AQUI")"
PYTHON="${PYTHON:-$RAIZ/.venv/bin/python}"
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"

uso() { sed -n '2,23p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }

[ $# -ge 2 ] || uso
CELDA="$1"; ETAPA="$2"; shift 2
DESDE_PASO=1; REPO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --desde-paso) DESDE_PASO="$2"; shift 2 ;;
    --repo) REPO="$2"; shift 2 ;;
    -h|--help) uso 0 ;;
    *) echo "argumento desconocido: $1" >&2; uso ;;
  esac
done

case "$ETAPA" in backend|web|mobile) ;; *) echo "etapa inválida: $ETAPA" >&2; exit 1 ;; esac

CONFIG="$AQUI/config/$CELDA.yaml"
[ -f "$CONFIG" ] || { echo "no existe la config $CONFIG" >&2; exit 1; }
[ -x "$PYTHON" ] || { echo "no existe el intérprete $PYTHON (PYTHON=… para otro)" >&2; exit 1; }

# La familia sale de la config, no de un argumento: el script es el mismo para A y B.
FAMILIA="$(sed -n 's/^harness:[[:space:]]*\([ab]\).*/\1/p' "$CONFIG" | head -1)"
[ "$FAMILIA" = "a" ] || [ "$FAMILIA" = "b" ] || { echo "harness inválido en $CONFIG: '$FAMILIA'" >&2; exit 1; }
ORQUESTADOR="$AQUI/harness_$FAMILIA/orquestar.py"

[ -n "$REPO" ] || REPO="$TESINA_RUNS/$CELDA/tesina-run-$CELDA"
[ -d "$REPO/.git" ] || { echo "el repo satélite $REPO no existe o no es un repo git (crear-repo-satelite.sh)" >&2; exit 1; }
REPO="$(cd "$REPO" && pwd)"
LOGS="$(dirname "$REPO")/logs"      # mismo directorio donde el orquestador escribe el JSONL
mkdir -p "$LOGS"

TS="$(date +%Y%m%d-%H%M%S)"
SALIDA="$LOGS/orquestador-$ETAPA-$TS.out"
PIDFILE="$LOGS/orquestador-$ETAPA-$TS.pid"

{
  echo "# $(date -Iseconds) celda=$CELDA familia=$FAMILIA etapa=$ETAPA desde_paso=$DESDE_PASO"
  echo "# $PYTHON $ORQUESTADOR --config $CONFIG --repo $REPO --etapa $ETAPA --desde-paso $DESDE_PASO"
} > "$SALIDA"

cd "$RAIZ"
nohup "$PYTHON" "$ORQUESTADOR" --config "$CONFIG" --repo "$REPO" --etapa "$ETAPA" \
  --desde-paso "$DESDE_PASO" >> "$SALIDA" 2>&1 < /dev/null &
PID=$!
disown "$PID" 2>/dev/null || true
echo "$PID" > "$PIDFILE"

echo "orquestador $FAMILIA lanzado: pid $PID (celda $CELDA, etapa $ETAPA, desde paso $DESDE_PASO)"
echo "salida: $SALIDA"
echo "pid:    $PIDFILE"
echo "seguir: tail -f $SALIDA   |   detener: kill \$(cat $PIDFILE)"
