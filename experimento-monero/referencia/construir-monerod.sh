#!/usr/bin/env bash
# Construye tesina/monerod:v<versión> con el monerod oficial e imprime lo que va al manifest.
#
# Uso:
#   construir-monerod.sh
#
# Variables:
#   PLATAFORMAS   default linux/amd64,linux/arm64 (en la PC alcanza con linux/amd64).
#                 Más de una exige el almacén de imágenes containerd de Docker.
#   IMAGEN_BASE   default python:3.13-slim-trixie; se resuelve a su digest de índice.
#   DESCARGAS     dónde quedan los tarballs (default ~/.cache/tesina-monero).
#   EXIGIR_FIRMA  1 (default): falla si no puede verificar la firma GPG de hashes.txt.
#
# Pasos: verifica la firma de firmas/hashes-v<versión>.txt con la clave de binaryFate
# (firmas/binaryfate.asc, huella fijada abajo), toma de ahí el SHA-256 de cada tarball,
# baja los que falten de downloads.getmonero.org, comprueba el SHA-256, construye y
# corre `monerod --version` en cada plataforma (las ajenas, por emulación).
set -euo pipefail

VERSION_MONERO="0.18.5.4"
HUELLA_BINARYFATE="81AC591FE9C4B65C5806AFC3F0AF4D462A0BDF92"
URL_BASE="https://downloads.getmonero.org/cli"

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && { sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0; }

PLATAFORMAS="${PLATAFORMAS:-linux/amd64,linux/arm64}"
IMAGEN_BASE="${IMAGEN_BASE:-python:3.13-slim-trixie}"
DESCARGAS="${DESCARGAS:-$HOME/.cache/tesina-monero}"
EXIGIR_FIRMA="${EXIGIR_FIRMA:-1}"
IMAGEN="tesina/monerod:v$VERSION_MONERO"
HASHES="$AQUI/firmas/hashes-v$VERSION_MONERO.txt"

sha256() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

# --- 1. firma de hashes.txt -----------------------------------------------------------
FIRMA="no verificada (gpg ausente)"
if command -v gpg >/dev/null; then
  GNUPGHOME="$(mktemp -d /tmp/gpg-monero.XXXXXX)"; export GNUPGHOME
  trap 'gpgconf --kill all >/dev/null 2>&1 || true; rm -rf "$GNUPGHOME"' EXIT
  gpg --batch --quiet --import "$AQUI/firmas/binaryfate.asc" 2>/dev/null
  if gpg --batch --status-fd 1 --verify "$HASHES" 2>/dev/null | grep -q "^\[GNUPG:\] VALIDSIG $HUELLA_BINARYFATE "; then
    FIRMA="verificada (binaryFate $HUELLA_BINARYFATE)"
  else
    echo "la firma de $HASHES no es válida para $HUELLA_BINARYFATE" >&2; exit 1
  fi
elif [ "$EXIGIR_FIRMA" = 1 ]; then
  echo "gpg no está instalado: no puedo verificar la firma (EXIGIR_FIRMA=0 para seguir sin ella)" >&2; exit 1
fi

# --- 2. tarballs ----------------------------------------------------------------------
hash_de() {
  local h; h="$(sed -n '/^-----BEGIN PGP SIGNATURE-----$/q;p' "$HASHES" | awk -v f="$1" '$2 == f {print $1}')"
  [[ "$h" =~ ^[0-9a-f]{64}$ ]] || { echo "no encuentro el hash de $1 en $HASHES" >&2; exit 1; }
  echo "$h"
}
mkdir -p "$DESCARGAS"
SHA_X64="$(hash_de "monero-linux-x64-v$VERSION_MONERO.tar.bz2")"
SHA_ARMV8="$(hash_de "monero-linux-armv8-v$VERSION_MONERO.tar.bz2")"
for par in "linux-x64 $SHA_X64" "linux-armv8 $SHA_ARMV8"; do
  nombre="${par% *}"; esperado="${par#* }"
  archivo="monero-$nombre-v$VERSION_MONERO.tar.bz2"
  if [ ! -f "$DESCARGAS/$archivo" ]; then
    echo "== bajando $URL_BASE/$archivo" >&2
    curl -fL --proto '=https' -o "$DESCARGAS/$archivo.parcial" "$URL_BASE/$archivo"
    mv "$DESCARGAS/$archivo.parcial" "$DESCARGAS/$archivo"
  fi
  real="$(sha256 "$DESCARGAS/$archivo")"
  [ "$real" = "$esperado" ] || { echo "SHA-256 de $archivo: $real, se esperaba $esperado" >&2; exit 1; }
done

# --- 3. imagen ------------------------------------------------------------------------
DIGEST="$(docker buildx imagetools inspect "$IMAGEN_BASE" | awk '/^Digest:/ && !d {print $2; d=1}')"
[[ "$DIGEST" == sha256:* ]] || { echo "no pude resolver el digest de $IMAGEN_BASE" >&2; exit 1; }
BASE_FIJA="${IMAGEN_BASE%@*}@$DIGEST"

echo "== $IMAGEN ($PLATAFORMAS)" >&2
docker buildx build -f "$AQUI/Dockerfile.monerod" \
  --build-context descargas="$DESCARGAS" \
  --build-arg IMAGEN_BASE="$BASE_FIJA" \
  --build-arg VERSION_MONERO="$VERSION_MONERO" \
  --build-arg SHA256_AMD64="$SHA_X64" \
  --build-arg SHA256_ARM64="$SHA_ARMV8" \
  --platform "$PLATAFORMAS" --load -t "$IMAGEN" "$AQUI"

VERSIONES=""
IFS=',' read -ra PLATS <<< "$PLATAFORMAS"
for p in "${PLATS[@]}"; do
  v="$(docker run --rm --network none --platform "$p" "$IMAGEN" --version 2>&1 | tail -1)"
  [[ "$v" == *"v$VERSION_MONERO"* ]] || { echo "monerod --version en $p: '$v'" >&2; exit 1; }
  VERSIONES+="  $p: $v"$'\n'
done

cat <<EOF

# --- para el manifest -------------------------------------------------------
imagen_monerod: $IMAGEN ($(docker image inspect -f '{{.Id}}' "$IMAGEN"))
imagen_base:    $BASE_FIJA
monero_version: v$VERSION_MONERO
monero_x64:     $URL_BASE/monero-linux-x64-v$VERSION_MONERO.tar.bz2 sha256=$SHA_X64
monero_armv8:   $URL_BASE/monero-linux-armv8-v$VERSION_MONERO.tar.bz2 sha256=$SHA_ARMV8
hashes_txt:     firmas/hashes-v$VERSION_MONERO.txt sha256=$(sha256 "$HASHES")
firma:          $FIRMA
monerod --version:
${VERSIONES%$'\n'}
EOF
