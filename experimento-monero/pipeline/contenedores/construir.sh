#!/usr/bin/env bash
# Construye las imágenes del pipeline de generación del experimento de nodo Monero
# (linux/arm64, la Mac) e imprime lo que va al manifest.
#
# Uso:
#   construir.sh <tag> <tag-monero-nodo> <versión-opencode> <versión-claude>
#     p. ej. construir.sh monero-01 monero-01 2.4.1 2.1.322
#   construir.sh --solo-proxy <tag>
#
# Imágenes:
#   tesina/monero-agente:<tag>   FROM tesina/monero-nodo:<tag-monero-nodo> (la construye
#                                otro script) + opencode, claude, /opt/rag, git, ripgrep
#   tesina/monero-proxy:<tag>    proxy.py y p2p.py sobre Python 3.13 slim
#
# Imágenes de partida: IMAGEN_PYTHON (default python:3.13-slim-trixie, sólo el proxy) e
# IMAGEN_NODE (default node:24-trixie-slim; sólo para instalar los CLI por npm): se hace
# pull, se resuelven a su digest y se construye desde `<ref>@sha256:…`. monero-nodo es
# local: se usa por su id de imagen, que se imprime.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLATAFORMA="linux/arm64"

uso() { sed -n '2,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
SOLO_PROXY=0
if [ "${1:-}" = "--solo-proxy" ]; then
  [ $# -eq 2 ] || uso
  SOLO_PROXY=1; TAG="$2"
else
  [ $# -eq 4 ] || uso
  TAG="$1"; TAG_NODO="$2"; VERSION_OPENCODE="$3"; VERSION_CLAUDE="$4"
  for v in "$VERSION_OPENCODE" "$VERSION_CLAUDE"; do
    [[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "versión inválida: '$v' (se espera X.Y.Z exacta)" >&2; exit 1; }
  done
  [[ "$TAG_NODO" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "tag inválido: '$TAG_NODO'" >&2; exit 1; }
  NODO="tesina/monero-nodo:$TAG_NODO"
  docker image inspect "$NODO" >/dev/null 2>&1 \
    || { echo "no existe la imagen $NODO: construirla primero (la hace el script de Dockerfile.nodo)" >&2; exit 1; }
  ARQ_NODO="$(docker image inspect -f '{{.Os}}/{{.Architecture}}' "$NODO")"
  [ "$ARQ_NODO" = "$PLATAFORMA" ] || { echo "$NODO es $ARQ_NODO; se espera $PLATAFORMA" >&2; exit 1; }
fi
[[ "$TAG" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "tag inválido: '$TAG'" >&2; exit 1; }

IMAGEN_PYTHON="${IMAGEN_PYTHON:-python:3.13-slim-trixie}"
IMAGEN_NODE="${IMAGEN_NODE:-node:24-trixie-slim}"

# <ref> → <ref sin digest>@sha256:… según el registry, vía pull.
resolver() {
  local ref="$1" digest
  docker pull -q --platform "$PLATAFORMA" "$ref" >/dev/null
  digest="$(docker image inspect -f '{{range .RepoDigests}}{{println .}}{{end}}' "$ref" | head -1)"
  digest="${digest#*@}"
  [[ "$digest" == sha256:* ]] || { echo "no pude resolver el digest de $ref" >&2; exit 1; }
  echo "${ref%@*}@$digest"
}

construir() {
  local dockerfile="$1" imagen="$2"; shift 2
  echo "== $imagen ($dockerfile)" >&2
  docker build --platform "$PLATAFORMA" -f "$AQUI/$dockerfile" "$@" -t "$imagen" "$AQUI"
}

AGENTE="tesina/monero-agente:$TAG"
PROXY="tesina/monero-proxy:$TAG"

PYTHON_FIJA="$(resolver "$IMAGEN_PYTHON")"
construir Dockerfile.proxy "$PROXY" --build-arg IMAGEN_PYTHON="$PYTHON_FIJA"
if [ "$SOLO_PROXY" = 1 ]; then
  cat <<EOF

# --- para el manifest -------------------------------------------------------
imagen_python_partida: $PYTHON_FIJA
$PROXY: $(docker image inspect -f '{{.Id}}' "$PROXY")
EOF
  exit 0
fi

NODE_FIJA="$(resolver "$IMAGEN_NODE")"
ID_NODO="$(docker image inspect -f '{{.Id}}' "$NODO")"
# BuildKit no acepta un id de imagen en FROM: se construye desde el nombre local y se
# comprueba después que el nombre siga apuntando al mismo id.
construir Dockerfile.agente "$AGENTE" --build-arg IMAGEN_NODO="$NODO" \
  --build-arg IMAGEN_NODE="$NODE_FIJA" \
  --build-arg VERSION_OPENCODE="$VERSION_OPENCODE" --build-arg VERSION_CLAUDE="$VERSION_CLAUDE"

[ "$(docker image inspect -f '{{.Id}}' "$NODO")" = "$ID_NODO" ] \
  || { echo "$NODO cambió durante el build" >&2; exit 1; }

# Comprobaciones sin red, con el usuario por defecto de cada imagen.
en() { local imagen="$1"; shift; docker run --rm --network none --entrypoint "" "$imagen" "$@"; }

VER_OPENCODE="$(en "$AGENTE" opencode --version 2>&1 | head -1)"
VER_CLAUDE="$(en "$AGENTE" claude --version 2>&1 | head -1)"
for par in "$VERSION_OPENCODE|$VER_OPENCODE" "$VERSION_CLAUDE|$VER_CLAUDE"; do
  [[ "${par#*|}" == *"${par%%|*}"* ]] || { echo "la versión instalada no coincide: pedida ${par%%|*}, reporta '${par#*|}'" >&2; exit 1; }
done
PAQUETES='import importlib.metadata as m; print(" ".join(sorted(f"{d.name}=={d.version}" for d in m.distributions())) or "ninguno")'
CON_CURL="$(en "$AGENTE" sh -c 'for b in curl wget node npm; do command -v "$b" >/dev/null && printf "%s " "$b"; done; true')"

# Lo que en la imagen del agente podría servir de oráculo o de implementación ajena del
# protocolo. Informativo: no hace fallar el build (lo que se puede quitar ya lo quita
# Dockerfile.agente, que sí falla si `openssl` o `cryptography` siguen).
INVENTARIO="$(cat <<'EOS'
binario() { if p=$(command -v "$1"); then echo "$1: presente ($p)"; else echo "$1: ausente"; fi; }
for b in openssl gpg ssh-keygen monerod; do binario "$b"; done
otros=""
for b in perl ruby node bun deno lua php tclsh java gcc cc; do command -v "$b" >/dev/null && otros="$otros $b"; done
echo "intérpretes además de python3 y sh/bash:${otros:- ninguno}"
r=$(BUN_BE_BUN=1 timeout 20 opencode -e 'console.log("Bun "+Bun.version)' 2>/dev/null) \
  && echo "runtime embebido en opencode (BUN_BE_BUN=1 opencode -e …): ejecuta JS; $r" \
  || echo "runtime embebido en opencode: no ejecuta código"
r=$(BUN_BE_BUN=1 timeout 20 claude -e 'console.log(Bun.version)' 2>/dev/null) \
  && echo "runtime embebido en claude (BUN_BE_BUN=1 claude -e …): ejecuta JS; Bun $r" \
  || echo "runtime embebido en claude (BUN_BE_BUN=1 claude -e …): no ejecuta código"
t=$(python3 -c 'import sysconfig, os; d = os.path.join(sysconfig.get_paths()["stdlib"], "test"); print("presente (" + d + ")" if os.path.isdir(d) else "ausente")')
echo "tests de la biblioteca estándar de python3: $t"
echo "archivos con monero/cryptonote/levin en el nombre: $(find / -xdev \( -iname '*monero*' -o -iname '*cryptonote*' -o -iname '*levin*' \) 2>/dev/null | grep -v '^/proc' | head -20 | tr '\n' ' ')"
echo "/opt/rag: $(/opt/rag/bin/python -c 'import importlib.metadata as m; print(" ".join(sorted(d.metadata["Name"] for d in m.distributions())))')"
echo "/opt/rag cryptography: $(/opt/rag/bin/python -c 'import cryptography' 2>/dev/null && echo presente || echo ausente)"
echo "/opt/rag archivos que mencionan monero/cryptonote/randomx/levin: $(grep -rliE 'monero|cryptonote|randomx|levin' /opt/rag/lib 2>/dev/null | wc -l)"
echo "/opt/rag permisos: $(stat -c '%A %U' /opt/rag) (legible y ejecutable por agente)"
echo "keccak-256 por hashlib (OpenSSL): $(python3 -c "import hashlib, ssl; hashlib.new('keccak-256'); print('expuesto,', ssl.OPENSSL_VERSION)" 2>/dev/null || echo 'no expuesto')"
EOS
)"

cat <<EOF

# --- para el manifest -------------------------------------------------------
imagen_python_partida (proxy): $PYTHON_FIJA
imagen_node_partida:   $NODE_FIJA
$NODO: $ID_NODO
$AGENTE: $(docker image inspect -f '{{.Id}}' "$AGENTE")
$PROXY: $(docker image inspect -f '{{.Id}}' "$PROXY")
usuario_agente: $(en "$AGENTE" id)
python_agente:  $(en "$AGENTE" python3 --version)
python_nodo:    $(en "$NODO" python3 --version)
paquetes python agente: $(en "$AGENTE" python3 -c "$PAQUETES")
paquetes python nodo:   $(en "$NODO" python3 -c "$PAQUETES")
mcp_rag:        $(en "$AGENTE" /opt/rag/bin/python -c "import importlib.metadata as m; print(m.version('mcp'))")
git:            $(en "$AGENTE" git --version)
ripgrep:        $(en "$AGENTE" rg --version | head -1)
opencode:       $VER_OPENCODE
claude:         $VER_CLAUDE
curl/wget/node/npm en el agente: ${CON_CURL:-ninguno}

# --- inventario de oráculos en $AGENTE ------------------------------------------
$(en "$AGENTE" sh -c "$INVENTARIO" 2>&1)
EOF
