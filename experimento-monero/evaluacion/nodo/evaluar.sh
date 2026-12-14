#!/usr/bin/env bash
# Evalúa una tanda de nodos en la PC: prepara, corre T segundos y calcula los criterios.
#
# Uso:
#   IMAGEN_NODO=tesina/monero-nodo:<tag> evaluar.sh <corrida|ruta-repo> [<corrida|ruta-repo> …]
#
#   <corrida>    p. ej. nodo-con-corpus-low-r1: usa $TESINA_RUNS/monero/<corrida>/tesina-run-<corrida>
#   <ruta-repo>  un directorio con el repo satélite (el id del nodo sale del nombre)
#
# Variables (default entre paréntesis; quedan en el manifest de la tanda):
#   IMAGEN_NODO        obligatoria; también corre el impostor (IMAGEN_IMPOSTOR para otra)
#   TANDA              id de la tanda (t<AAAAMMDD-HHMMSS>)
#   PARES_POR_NODO     N (4)
#   DURACION           T en segundos (7200)
#   ATRAS              altura_inicial = punta − ATRAS (720)
#   SEMILLA            semilla del sorteo de pares (al azar, se registra)
#   INYECTAR_DESDE     segundos hasta la primera inyección del impostor (1800)
#   INTERVALO_INYECCION segundos entre inyecciones (600)
#   RPC_COMPLETO       (http://127.0.0.1:18081)   RPC_RESTRINGIDO (http://127.0.0.1:18089)
#   REF_P2P_CONTENEDOR (host.docker.internal:18080)  REF_RPC_CONTENEDOR (http://host.docker.internal:18089)
#   TESINA_RUNS        (~/Desktop/projects/tesina-runs); las tandas van a $TESINA_RUNS/monero/tandas/
#   PYTHON             (python3, ≥ 3.10)
#
# Corre en primer plano durante T: lanzarlo dentro de tmux o con nohup (ver README).
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"
export TESINA_RUNS

uso() { sed -n '2,25p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 1 ] || uso
[ -n "${IMAGEN_NODO:-}" ] || { echo "falta IMAGEN_NODO" >&2; exit 1; }
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || { echo "$PYTHON tiene que ser ≥ 3.10" >&2; exit 1; }
[ -f "$AQUI/impostor.py" ] || { echo "falta $AQUI/impostor.py" >&2; exit 1; }

RPC_COMPLETO="${RPC_COMPLETO:-http://127.0.0.1:18081}"
RPC_RESTRINGIDO="${RPC_RESTRINGIDO:-http://127.0.0.1:18089}"

# La referencia tiene que estar sincronizada: si no, la punta no es la de la red.
ESTADO="$("$PYTHON" "$AQUI/../../referencia/rpcmonero.py" estado --rpc "$RPC_RESTRINGIDO")" \
  || { echo "el RPC de referencia ($RPC_RESTRINGIDO) no responde" >&2; exit 1; }
echo "referencia: $ESTADO" >&2
echo "$ESTADO" | "$PYTHON" -c 'import json, sys; e = json.load(sys.stdin); sys.exit(0 if e["sincronizado"] and e["red"] == "mainnet" else 1)' \
  || { echo "la referencia no está sincronizada con la red principal" >&2; exit 1; }

NODOS=()
for x in "$@"; do
  if [ -d "$x" ]; then
    NODOS+=(--nodo "$x")
  elif [[ "$x" =~ ^nodo-(con-corpus|ing-inversa)-(low|high)-r[1-9][0-9]*$ ]]; then
    repo="$TESINA_RUNS/monero/$x/tesina-run-$x"
    [ -d "$repo" ] || { echo "no existe $repo" >&2; exit 1; }
    NODOS+=(--nodo "$x=$repo")
  else
    echo "'$x' no es un directorio ni un id de corrida nodo-*" >&2; exit 1
  fi
done

TANDA="${TANDA:-t$(date +%Y%m%d-%H%M%S)}"
OPC=(--tanda "$TANDA" --imagen-nodo "$IMAGEN_NODO"
  --pares-por-nodo "${PARES_POR_NODO:-4}" --duracion "${DURACION:-7200}" --atras "${ATRAS:-720}"
  --inyectar-desde "${INYECTAR_DESDE:-1800}" --intervalo-inyeccion "${INTERVALO_INYECCION:-600}"
  --rpc-completo "$RPC_COMPLETO" --rpc-restringido "$RPC_RESTRINGIDO"
  --ref-p2p-contenedor "${REF_P2P_CONTENEDOR:-host.docker.internal:18080}"
  --ref-rpc-contenedor "${REF_RPC_CONTENEDOR:-http://host.docker.internal:18089}")
[ -n "${SEMILLA:-}" ] && OPC+=(--semilla "$SEMILLA")
[ -n "${IMAGEN_IMPOSTOR:-}" ] && OPC+=(--imagen-impostor "$IMAGEN_IMPOSTOR")

"$PYTHON" "$AQUI/tanda.py" preparar "${NODOS[@]}" "${OPC[@]}"
"$PYTHON" "$AQUI/tanda.py" correr --tanda "$TANDA"
echo "tanda: $TESINA_RUNS/monero/tandas/$TANDA" >&2
