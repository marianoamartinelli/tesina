#!/usr/bin/env bash
# Crea el repo satélite de una corrida del experimento de nodo Monero y el layout que el
# orquestador da por supuesto.
#
# Uso:
#   experimento-monero/pipeline/crear-repo.sh <corrida>
#
#   <corrida>  <celda>-r<N>, p. ej. nodo-con-corpus-low-r1 o plan-a-sin-corpus-r1
#
# Qué hace, en $TESINA_RUNS/monero/<corrida>/ (TESINA_RUNS: $HOME/Desktop/projects/tesina-runs):
#   1. tesina-run-<corrida>/ con git propio (rama main, identidad `agente`);
#   2. celdas nodo: genera datos/arranque.json con
#        <experimentos.nodo.arranque.script> --rpc $MONERO_REF_RPC --atras <atras> --salida …
#      (MONERO_REF_RPC: URL del RPC restringido del nodo de referencia, p. ej.
#      http://<IP de la PC>:18089), lo valida (nucleo.validar_arranque) y lo commitea;
#      celdas plan: el repo queda vacío, con un commit vacío;
#      el commit es «inicio: estado provisto por el experimento» en las 8 celdas;
#   3. crea montado/ y registro/.
# Imprime el commit del que parte el agente y, en nodo, el SHA-256 de arranque.json, su
# red y su altura_inicial. Se niega si el repo ya existe. No exige que la celda esté
# lista para correr (eso lo exige orquestar.py): sólo lo que necesita para crear el repo.
# Como arranque.json fija altura_inicial respecto de la punta del momento, crear el repo
# justo antes de lanzar la corrida.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "$AQUI/../.." && pwd)"
PYTHON="${PYTHON:-$RAIZ/.venv/bin/python}"
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"

uso() { sed -n '2,24p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 1 ] || uso
CORRIDA="$1"
[[ "$CORRIDA" =~ ^(nodo-(con-corpus|ing-inversa)-(low|high)|plan-(a|b|q)-(con-corpus|sin-corpus))-r[1-9][0-9]*$ ]] \
  || { echo "id de corrida inválido: '$CORRIDA'" >&2; exit 1; }
[ -x "$PYTHON" ] || { echo "no existe el intérprete $PYTHON (PYTHON=… para otro)" >&2; exit 1; }

DESTINO="$TESINA_RUNS/monero/$CORRIDA"
REPO="$DESTINO/tesina-run-$CORRIDA"
[ ! -e "$REPO" ] || { echo "error: $REPO ya existe; una corrida arranca sobre un repo limpio" >&2; exit 1; }

# Lo que la celda necesita, de experimento.yaml validado por nucleo (que además rechaza
# un id inválido). Una línea: `plan`, o `nodo<TAB>script<TAB>atras<TAB>destino`.
LECTURA="$(cd "$AQUI" && "$PYTHON" -c '
import sys
import nucleo
exp = nucleo.cargar_experimento()
try:
    celda, _ = nucleo.parsear_corrida(exp, sys.argv[1])
except ValueError as exc:
    sys.exit(f"error: {exc}")
falta = nucleo.faltantes_repo(celda)
if falta:
    sys.exit(f"error: celda {celda.id}: falta {chr(59).join(falta)}")
a = celda.arranque
print("plan" if a is None else f"nodo\t{a.script}\t{a.atras}\t{a.destino}")
' "$CORRIDA")"

mkdir -p "$REPO"
git -C "$REPO" init -q -b main
git -C "$REPO" config user.name "agente"
git -C "$REPO" config user.email "agente@tesina.local"

if [ "${LECTURA%%$'\t'*}" = "nodo" ]; then
  IFS=$'\t' read -r _ SCRIPT ATRAS DESTINO_ARRANQUE <<<"$LECTURA"
  if [ -z "${MONERO_REF_RPC:-}" ]; then
    rm -rf "$DESTINO"
    echo "error: falta MONERO_REF_RPC (URL del RPC restringido del nodo de referencia)" >&2
    exit 1
  fi
  mkdir -p "$REPO/$(dirname "$DESTINO_ARRANQUE")"
  if ! "$PYTHON" "$SCRIPT" --rpc "$MONERO_REF_RPC" --atras "$ATRAS" \
         --salida "$REPO/$DESTINO_ARRANQUE"; then
    rm -rf "$DESTINO"
    echo "error: falló $SCRIPT; no se creó el repo" >&2
    exit 1
  fi
  RESUMEN="$(cd "$AQUI" && "$PYTHON" -c '
import json, sys
from pathlib import Path
import nucleo
exp = nucleo.cargar_experimento()
celda, _ = nucleo.parsear_corrida(exp, sys.argv[1])
ruta = Path(sys.argv[2])
problemas = nucleo.validar_arranque(ruta, celda.arranque)
if problemas:
    sys.exit("error: arranque.json inválido: " + "; ".join(problemas))
datos = json.loads(ruta.read_text())
red, altura = datos["red"], datos["altura_inicial"]
print(f"{nucleo.sha256_archivo(ruta)}\t{red}\t{altura}")
' "$CORRIDA" "$REPO/$DESTINO_ARRANQUE")" || { rm -rf "$DESTINO"; exit 1; }
  IFS=$'\t' read -r SHA_ARRANQUE RED_ARRANQUE ALTURA_INICIAL <<<"$RESUMEN"
  git -C "$REPO" add -A
  git -C "$REPO" -c user.name="pipeline" -c user.email="pipeline@tesina.local" \
      commit -q -m "inicio: estado provisto por el experimento"
else
  git -C "$REPO" -c user.name="pipeline" -c user.email="pipeline@tesina.local" \
      commit -q --allow-empty -m "inicio: estado provisto por el experimento"
fi
COMMIT_INICIAL="$(git -C "$REPO" rev-parse HEAD)"

mkdir -p "$DESTINO/montado" "$DESTINO/registro"

echo "repo satélite:       $REPO"
echo "repo.commit_inicial: $COMMIT_INICIAL"
if [ -n "${SHA_ARRANQUE:-}" ]; then
  echo "dato $DESTINO_ARRANQUE sha256: $SHA_ARRANQUE"
  echo "arranque.red:            $RED_ARRANQUE"
  echo "arranque.altura_inicial: $ALTURA_INICIAL"
fi
