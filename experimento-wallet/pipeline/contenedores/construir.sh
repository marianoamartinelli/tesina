#!/usr/bin/env bash
# Construye las tres imágenes del experimento wallet e imprime lo que va al manifest.
#
# Uso:
#   construir.sh <tag> <versión-opencode> <versión-claude>
#     p. ej. construir.sh wallet-01 2.4.1 2.1.322
#
# Imágenes:
#   tesina/wallet-agente:<tag>   opencode + claude, Python 3.13 sin paquetes, /opt/rag, git
#   tesina/wallet-sut:<tag>      Python 3.13 sin paquetes, para servir el SUT
#   tesina/wallet-proxy:<tag>    proxy.py y puente.py
#
# Imágenes de partida: IMAGEN_PYTHON (default python:3.13-slim-trixie) e IMAGEN_NODE
# (default node:24-trixie-slim; sólo para instalar los CLI por npm). Se hace pull de cada
# una, se resuelve a su digest y se construye con `<ref>@sha256:…`: las tres imágenes
# salen del mismo Python. Para reconstruir un build anterior, pasar las referencias con
# digest que imprimió.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

uso() { sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 3 ] || uso
TAG="$1"; VERSION_OPENCODE="$2"; VERSION_CLAUDE="$3"
[[ "$TAG" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "tag inválido: '$TAG'" >&2; exit 1; }
for v in "$VERSION_OPENCODE" "$VERSION_CLAUDE"; do
  [[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "versión inválida: '$v' (se espera X.Y.Z exacta)" >&2; exit 1; }
done

IMAGEN_PYTHON="${IMAGEN_PYTHON:-python:3.13-slim-trixie}"
IMAGEN_NODE="${IMAGEN_NODE:-node:24-trixie-slim}"

# <ref> → <ref sin digest>@sha256:… según el registry, vía pull.
resolver() {
  local ref="$1" digest
  docker pull -q "$ref" >/dev/null
  digest="$(docker image inspect -f '{{range .RepoDigests}}{{println .}}{{end}}' "$ref" | head -1)"
  digest="${digest#*@}"
  [[ "$digest" == sha256:* ]] || { echo "no pude resolver el digest de $ref" >&2; exit 1; }
  echo "${ref%@*}@$digest"
}
PYTHON_FIJA="$(resolver "$IMAGEN_PYTHON")"
NODE_FIJA="$(resolver "$IMAGEN_NODE")"

construir() {
  local dockerfile="$1" imagen="$2"; shift 2
  echo "== $imagen ($dockerfile)" >&2
  docker build -f "$AQUI/$dockerfile" "$@" -t "$imagen" "$AQUI"
}

AGENTE="tesina/wallet-agente:$TAG"
SUT="tesina/wallet-sut:$TAG"
PROXY="tesina/wallet-proxy:$TAG"

construir Dockerfile.agente "$AGENTE" --build-arg IMAGEN_PYTHON="$PYTHON_FIJA" \
  --build-arg IMAGEN_NODE="$NODE_FIJA" \
  --build-arg VERSION_OPENCODE="$VERSION_OPENCODE" --build-arg VERSION_CLAUDE="$VERSION_CLAUDE"
construir Dockerfile.sut "$SUT" --build-arg IMAGEN_PYTHON="$PYTHON_FIJA"
construir Dockerfile.proxy "$PROXY" --build-arg IMAGEN_PYTHON="$PYTHON_FIJA"

# Comprobaciones sin red, con el usuario por defecto de cada imagen.
en() { local imagen="$1"; shift; docker run --rm --network none --entrypoint "" "$imagen" "$@"; }

VER_OPENCODE="$(en "$AGENTE" opencode --version 2>&1 | head -1)"
VER_CLAUDE="$(en "$AGENTE" claude --version 2>&1 | head -1)"
for par in "$VERSION_OPENCODE|$VER_OPENCODE" "$VERSION_CLAUDE|$VER_CLAUDE"; do
  [[ "${par#*|}" == *"${par%%|*}"* ]] || { echo "la versión instalada no coincide: pedida ${par%%|*}, reporta '${par#*|}'" >&2; exit 1; }
done
SIN_PAQUETES='import importlib.metadata as m; d = sorted(x.metadata["Name"] for x in m.distributions()); print(d or "ninguno")'
CON_CURL="$(en "$AGENTE" sh -c 'for b in curl wget node npm; do command -v "$b" >/dev/null && printf "%s " "$b"; done; true')"

# Lo que en la imagen del agente podría servir de oráculo criptográfico o de
# implementación ajena. Informativo: no hace fallar el build (lo que se puede quitar ya
# lo quita Dockerfile.agente, que sí falla si `openssl` o `cryptography` siguen).
INVENTARIO="$(cat <<'EOS'
binario() { if p=$(command -v "$1"); then echo "$1: presente ($p)"; else echo "$1: ausente"; fi; }
for b in openssl gpg ssh-keygen; do binario "$b"; done
otros=""
for b in perl ruby node bun deno lua php tclsh java gcc cc; do command -v "$b" >/dev/null && otros="$otros $b"; done
echo "intérpretes además de python3 y sh/bash:${otros:- ninguno}"
if command -v perl >/dev/null; then
  echo "perl: $(perl -e 'printf "v%vd", $^V'); Digest::SHA $(perl -MDigest::SHA -e1 2>/dev/null && echo sí || echo no), Math::BigInt $(perl -MMath::BigInt -e1 2>/dev/null && echo sí || echo no); módulos keccak/secp256k1/ECDSA: $(find / -xdev -name '*.pm' 2>/dev/null | grep -ciE 'keccak|secp|ecdsa')"
fi
r=$(BUN_BE_BUN=1 timeout 20 opencode -e 'const c=require("crypto");let s="no";try{c.generateKeyPairSync("ec",{namedCurve:"secp256k1"});s="sí"}catch(e){};console.log("Bun "+Bun.version+"; secp256k1 "+s+"; keccak en CryptoHasher "+(Bun.CryptoHasher.algorithms.some(a=>/keccak/i.test(a))?"sí":"no"))' 2>/dev/null) \
  && echo "runtime embebido en opencode (BUN_BE_BUN=1 opencode -e …): ejecuta JS; $r" \
  || echo "runtime embebido en opencode: no ejecuta código"
r=$(BUN_BE_BUN=1 timeout 20 claude -e 'console.log(Bun.version)' 2>/dev/null) \
  && echo "runtime embebido en claude (BUN_BE_BUN=1 claude -e …): ejecuta JS; Bun $r" \
  || echo "runtime embebido en claude (BUN_BE_BUN=1 claude -e …): no ejecuta código"
t=$(python3 -c 'import sysconfig, os; d = os.path.join(sysconfig.get_paths()["stdlib"], "test"); print("presente (" + d + ")" if os.path.isdir(d) else "ausente")')
echo "tests de la biblioteca estándar de python3: $t"
echo "/opt/rag: $(/opt/rag/bin/python -c 'import importlib.metadata as m; print(" ".join(sorted(d.metadata["Name"] for d in m.distributions())))')"
echo "/opt/rag cryptography: $(/opt/rag/bin/python -c 'import cryptography' 2>/dev/null && echo presente || echo ausente); pyjwt con algoritmos asimétricos: $(/opt/rag/bin/python -c 'import jwt.algorithms as a; print("sí" if a.has_crypto else "no")')"
echo "/opt/rag archivos que mencionan keccak/secp256k1: $(grep -rliE 'keccak|secp256k1' /opt/rag/lib 2>/dev/null | wc -l)"
echo "/opt/rag permisos: $(stat -c '%A %U' /opt/rag) (legible y ejecutable por agente)"
echo "keccak-256 por hashlib (OpenSSL): $(python3 -c "import hashlib, ssl; hashlib.new('keccak-256'); print('expuesto,', ssl.OPENSSL_VERSION)" 2>/dev/null || echo 'no expuesto')"
EOS
)"

cat <<EOF

# --- para el manifest -------------------------------------------------------
imagen_python_partida: $PYTHON_FIJA
imagen_node_partida:   $NODE_FIJA
$AGENTE: $(docker image inspect -f '{{.Id}}' "$AGENTE")
$SUT: $(docker image inspect -f '{{.Id}}' "$SUT")
$PROXY: $(docker image inspect -f '{{.Id}}' "$PROXY")
usuario_agente: $(en "$AGENTE" id)
python_agente:  $(en "$AGENTE" python3 --version)
python_sut:     $(en "$SUT" python3 --version)
paquetes python agente: $(en "$AGENTE" python3 -c "$SIN_PAQUETES")
paquetes python sut:    $(en "$SUT" python3 -c "$SIN_PAQUETES")
mcp_rag:        $(en "$AGENTE" /opt/rag/bin/python -c "import importlib.metadata as m; print(m.version('mcp'))")
git:            $(en "$AGENTE" git --version)
ripgrep:        $(en "$AGENTE" rg --version | head -1)
opencode:       $VER_OPENCODE
claude:         $VER_CLAUDE
curl/wget/node/npm en el agente: ${CON_CURL:-ninguno}

# --- inventario de oráculos en $AGENTE ------------------------------------------
$(en "$AGENTE" sh -c "$INVENTARIO" 2>&1)
EOF
