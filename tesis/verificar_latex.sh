#!/usr/bin/env zsh
# Compila la tesina o un documento LaTeX independiente.
# Uso: tesis/verificar_latex.sh [archivo.tex]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

if ! command -v tectonic >/dev/null 2>&1; then
  echo "No se encontró tectonic en PATH." >&2
  exit 127
fi

TARGET="${1:-$ROOT/tesis/main.tex}"
if [[ "$TARGET" != /* ]]; then
  if [[ -f "$TARGET" ]]; then
    TARGET="$(cd "$(dirname "$TARGET")" && pwd)/$(basename "$TARGET")"
  else
    TARGET="$ROOT/$TARGET"
  fi
fi

if [[ ! -f "$TARGET" ]]; then
  echo "No existe el archivo LaTeX: $TARGET" >&2
  exit 2
fi

case "$TARGET" in
  "$ROOT/tesis/capitulos/"*.tex)
    TARGET="$ROOT/tesis/main.tex"
    ;;
esac

TARGET_DIR="$(cd "$(dirname "$TARGET")" && pwd)"
OUTPUT_DIR="$TARGET_DIR/build"
mkdir -p "$OUTPUT_DIR"

cd "$TARGET_DIR"
tectonic -o "$OUTPUT_DIR" "$TARGET"
