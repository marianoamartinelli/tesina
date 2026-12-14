#!/usr/bin/env bash
# Construye tesina/monero-nodo:<tag> (Dockerfile.nodo) e imprime lo que va al manifest y
# el inventario de oráculos de la imagen.
#
# Uso:
#   construir-nodo.sh <tag>            p. ej. construir-nodo.sh nodo-01
#
# Variables:
#   PLATAFORMAS   default linux/amd64,linux/arm64. Más de una exige el almacén de imágenes
#                 containerd de Docker; en la PC alcanza con linux/amd64.
#   IMAGEN_PYTHON default python:3.13-slim-trixie; se resuelve a su digest de índice, así
#                 las dos arquitecturas salen de la misma referencia.
#
# Para cada plataforma corre, sin red y con el usuario de la imagen: la versión de Python,
# las distribuciones instaladas, los vectores de prueba de RandomX y el inventario.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
uso() { sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 1 ] || uso
TAG="$1"
[[ "$TAG" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "tag inválido: '$TAG'" >&2; exit 1; }

PLATAFORMAS="${PLATAFORMAS:-linux/amd64,linux/arm64}"
IMAGEN_PYTHON="${IMAGEN_PYTHON:-python:3.13-slim-trixie}"
IMAGEN="tesina/monero-nodo:$TAG"

DIGEST="$(docker buildx imagetools inspect "$IMAGEN_PYTHON" | awk '/^Digest:/ && !d {print $2; d=1}')"
[[ "$DIGEST" == sha256:* ]] || { echo "no pude resolver el digest de $IMAGEN_PYTHON" >&2; exit 1; }
PYTHON_FIJA="${IMAGEN_PYTHON%@*}@$DIGEST"

# El Dockerfile no copia nada: contexto vacío (en este directorio puede haber un .env).
CONTEXTO="$(mktemp -d)"; trap 'rmdir "$CONTEXTO"' EXIT
echo "== $IMAGEN ($PLATAFORMAS)" >&2
docker buildx build -f "$AQUI/Dockerfile.nodo" --build-arg IMAGEN_PYTHON="$PYTHON_FIJA" \
  --platform "$PLATAFORMAS" --load -t "$IMAGEN" "$CONTEXTO"

# Vectores de tevador/RandomX v1.1.10, src/tests/tests.cpp (tests a–e).
VECTORES="$(cat <<'EOS'
import randomx_native as r
casos = [
    (b"test key 000", b"This is a test", "639183aae1bf4c9a35884cb46b09cad9175f04efd7684e7262a0ac1c2f0b4e3f"),
    (b"test key 000", b"Lorem ipsum dolor sit amet", "300a0adb47603dedb42228ccb2b211104f4da45af709cd7547cd049e9489c969"),
    (b"test key 000", b"sed do eiusmod tempor incididunt ut labore et dolore magna aliqua", "c36d4ed4191e617309867ed66a443be4075014e2b061bcdaf9ce7b721d2b77a8"),
    (b"test key 001", b"sed do eiusmod tempor incididunt ut labore et dolore magna aliqua", "e9ff4503201c0c2cca26d285c93ae883f9b1d30c9eb240b820756f2d5a7905fc"),
    (b"test key 001", bytes.fromhex("0b0b98bea7e805e0010a2126d287a2a0cc833d312cb786385a7c2f9de69d25537f584a9bc9977b00000000666fd8753bf61a8631f12984e3fd44f4014eca629276817b56f32e9b68bd82f416"), "c56414121acda1713c2f2a819d8ae38aed7c80c35c2a769298d34f03833cd5f1"),
]
vms = {}
for clave, entrada, esperado in casos:
    vm = vms.setdefault(clave, r.RandomX(clave))
    assert vm.calculate_hash(entrada).hex() == esperado, (clave, entrada)
print(f"{len(casos)}/{len(casos)} vectores ok (flags {vms[b'test key 000'].flags:#x})")
EOS
)"

INVENTARIO="$(cat <<'EOS'
binario() { if p=$(command -v "$1"); then echo "$1: presente ($p)"; else echo "$1: ausente"; fi; }
for b in openssl gpg ssh-keygen curl wget git; do binario "$b"; done
otros=""
for b in perl ruby node bun deno lua php tclsh java gcc cc g++ rustc cargo make; do command -v "$b" >/dev/null && otros="$otros $b"; done
echo "intérpretes y compiladores además de python3 y sh/bash:${otros:- ninguno}"
python3 - <<'EOP'
import hashlib, os, ssl, sysconfig
d = os.path.join(sysconfig.get_paths()["stdlib"], "test")
print("tests de la biblioteca estándar:", "presentes (" + d + ")" if os.path.isdir(d) else "ausentes")
print("hashlib.algorithms_guaranteed:", " ".join(sorted(hashlib.algorithms_guaranteed)))
print("hashlib.algorithms_available:", " ".join(sorted(hashlib.algorithms_available)))
for alg in ("keccak-256", "keccak256", "KECCAK-256"):
    try:
        hashlib.new(alg, b"")
        print(f"hashlib.new({alg!r}): disponible ({ssl.OPENSSL_VERSION}); keccak256('') = {hashlib.new(alg, b'').hexdigest()}")
    except ValueError:
        print(f"hashlib.new({alg!r}): no disponible")
import randomx_native as r
print("randomx_native:", r.__version__ if hasattr(r, "__version__") else "?", "| commit RandomX", r.RANDOMX_UPSTREAM_COMMIT)
print("randomx_native expone:", " ".join(n for n in dir(r) if not n.startswith("_")))
print("randomx_native.VM expone:", " ".join(n for n in dir(r.VM) if not n.startswith("_")))
EOP
so="$(python3 -c 'import randomx_native.randomx_native as m; print(m.__file__)')"
echo "bibliotecas dinámicas del módulo: $(ldd "$so" | awk '{print $1}' | tr '\n' ' ')"
EOS
)"

en() { local p="$1"; shift; docker run --rm --network none --platform "$p" --entrypoint "" "$IMAGEN" "$@"; }

echo
echo "# --- para el manifest -------------------------------------------------------"
echo "imagen_python_partida: $PYTHON_FIJA"
echo "$IMAGEN: $(docker image inspect -f '{{.Id}}' "$IMAGEN")"
IFS=',' read -ra PLATS <<< "$PLATAFORMAS"
for p in "${PLATS[@]}"; do
  dists="$(en "$p" python3 -c 'import importlib.metadata as m; print(" ".join(sorted(f"{d.name}=={d.version}" for d in m.distributions())))')"
  [ "$dists" = "openssl-encrypt-randomx==1.0.0" ] || { echo "distribuciones en $p: '$dists'" >&2; exit 1; }
  echo "[$p]"
  echo "  usuario:        $(en "$p" id)"
  echo "  directorio:     $(en "$p" pwd)"
  echo "  python:         $(en "$p" python3 --version)"
  echo "  distribuciones: $dists"
  echo "  pip:            $(en "$p" python3 -m pip --version >/dev/null 2>&1 && echo presente || echo ausente)"
  echo "  randomx:        $(en "$p" python3 -c "$VECTORES")"
done
for p in "${PLATS[@]}"; do
  echo
  echo "# --- inventario de oráculos en $IMAGEN [$p] ---------------------------"
  en "$p" sh -c "$INVENTARIO" 2>&1
done
