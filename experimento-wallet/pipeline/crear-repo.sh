#!/usr/bin/env bash
# Crea el repo satélite de una corrida del experimento wallet y el layout que el
# orquestador da por supuesto.
#
# Uso:
#   experimento-wallet/pipeline/crear-repo.sh <corrida>
#
#   <corrida>  <nivel>-<familia>-<corpus>-<esfuerzo>-r<N>, p. ej. base-a-con-rag-low-r1
#
# Qué hace, en $TESINA_RUNS/wallet/<corrida>/ (TESINA_RUNS: $HOME/Desktop/projects/tesina-runs):
#   1. tesina-run-<corrida>/ con sólo spec/, git propio y commit inicial, según
#      `niveles.<nivel>.spec` de experimento.yaml:
#      - `tag`: `pipeline/crear-repo-satelite.sh <corrida> <ese dir> <tag>`;
#      - `directorio`: copia ese directorio como spec/ sin lo que diga `excluir`, y avisa
#        si tiene cambios sin commitear en el repo de la tesina;
#   2. copia cada `niveles.<nivel>.datos[].origen` de experimento.yaml a su `destino`
#      dentro del repo y lo commitea con un mensaje fijo, igual en todas las celdas;
#   3. crea montado/ y registro/.
# Imprime el origen de la spec (commit del tag, o directorio), el SHA-256 del árbol
# spec/ copiado, el commit del que parte el agente y el SHA-256 de cada dato. Se niega
# si el repo ya existe o si al nivel de la celda le falta algo.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "$AQUI/../.." && pwd)"
PYTHON="${PYTHON:-$RAIZ/.venv/bin/python}"
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"

uso() { sed -n '2,21p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 1 ] || uso
CORRIDA="$1"
[[ "$CORRIDA" =~ ^[a-z][a-z0-9]*-[ab]-(sin|con)-rag-[a-z]+-r[1-9][0-9]*$ ]] \
  || { echo "id de corrida inválido: '$CORRIDA'" >&2; exit 1; }
[ -x "$PYTHON" ] || { echo "no existe el intérprete $PYTHON (PYTHON=… para otro)" >&2; exit 1; }

DESTINO="$TESINA_RUNS/wallet/$CORRIDA"
REPO="$DESTINO/tesina-run-$CORRIDA"
[ ! -e "$REPO" ] || { echo "error: $REPO ya existe; una corrida arranca sobre un repo limpio" >&2; exit 1; }

# Spec y datos del nivel salen de experimento.yaml, validados por nucleo, que además
# rechaza un id inválido y un nivel al que le falta algo. Primera línea: `tag <tag>` o
# `directorio`.
LECTURA="$(cd "$AQUI" && "$PYTHON" -c '
import sys
import nucleo
exp = nucleo.cargar_experimento()
try:
    celda, _ = nucleo.parsear_corrida(exp, sys.argv[1])
    nucleo.exigir_nivel_listo(exp, celda.nivel)
except ValueError as exc:
    sys.exit(f"error: {exc}")
spec = exp.niveles[celda.nivel].spec
print(f"tag {spec.tag}" if spec.tag is not None else "directorio")
for d in exp.niveles[celda.nivel].datos:
    print(f"{d.origen}\t{d.destino}")
' "$CORRIDA")"
SPEC="$(sed -n 1p <<<"$LECTURA")"

if [ "${SPEC%% *}" = "tag" ]; then
  SPEC_TAG="${SPEC#tag }"
  "$RAIZ/pipeline/crear-repo-satelite.sh" "$CORRIDA" "$DESTINO" "$SPEC_TAG" >/dev/null
  ORIGEN_SPEC="tag $SPEC_TAG, commit $(git -C "$RAIZ" rev-parse "$SPEC_TAG^{commit}")"
else
  # Mismo layout, identidad de commit y mensaje que crear-repo-satelite.sh.
  ORIGEN_SPEC="$(cd "$AQUI" && "$PYTHON" -c '
import subprocess, sys
from pathlib import Path
import nucleo
exp = nucleo.cargar_experimento()
celda, _ = nucleo.parsear_corrida(exp, sys.argv[1])
spec = exp.niveles[celda.nivel].spec
repo = Path(sys.argv[2])
sucios = nucleo.spec_sin_commitear(spec)
if sucios:
    print(f"aviso: {spec.describir()} tiene {len(sucios)} archivo(s) con cambios sin "
          f"commitear (p. ej. {sucios[0]}); la copia es del árbol de trabajo", file=sys.stderr)
arbol = nucleo.copiar_spec(spec, repo / "spec")
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
git("init", "-q", "-b", "main")
git("config", "user.name", "agente")
git("config", "user.email", "agente@tesina.local")
git("add", "-A")
git("-c", "user.name=pipeline", "-c", "user.email=pipeline@tesina.local", "commit", "-q",
    "-m", f"spec: {spec.describir()} (sha256 {arbol}) — estado inicial del repo satélite {sys.argv[1]}")
print(f"{spec.describir()}, sin commitear: {len(sucios)} archivo(s)")
' "$CORRIDA" "$REPO")"
fi
ARBOL_SPEC="$(cd "$AQUI" && "$PYTHON" -c 'import sys, nucleo; from pathlib import Path; print(nucleo.sha256_arbol(Path(sys.argv[1])))' "$REPO/spec")"

while IFS=$'\t' read -r ORIGEN DESTINO_DATO; do
  [ -n "$ORIGEN" ] || continue
  mkdir -p "$REPO/$(dirname "$DESTINO_DATO")"
  cp "$ORIGEN" "$REPO/$DESTINO_DATO"
done < <(sed -n '2,$p' <<<"$LECTURA")

git -C "$REPO" add -A
git -C "$REPO" -c user.name="pipeline" -c user.email="pipeline@tesina.local" \
    commit -q -m "datos: archivos provistos por el experimento"
COMMIT_INICIAL="$(git -C "$REPO" rev-parse HEAD)"

mkdir -p "$DESTINO/montado" "$DESTINO/registro"

echo "repo satélite:       $REPO"
echo "spec:                $ORIGEN_SPEC"
echo "spec.sha256_arbol:   $ARBOL_SPEC"
echo "repo.commit_inicial: $COMMIT_INICIAL"
while IFS=$'\t' read -r ORIGEN DESTINO_DATO; do
  [ -n "$ORIGEN" ] || continue
  echo "dato $DESTINO_DATO sha256: $(shasum -a 256 "$REPO/$DESTINO_DATO" | cut -d' ' -f1)"
done < <(sed -n '2,$p' <<<"$LECTURA")
