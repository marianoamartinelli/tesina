#!/usr/bin/env bash
# Prueba empírica del filtro de red de la evaluación (ADR-036 D1) en un entorno Linux+Docker.
#
# Replica en miniatura la topología de la tanda (tanda.py, levantarnodo): un contenedor de
# captura con tcpdump y iptables, un «nodo» que comparte su netns (`--network container:`) y,
# en la red, un par tolerado y uno prohibido. El filtro se aplica con las mismas reglas que
# `reglas_filtro_entrada`: ACCEPT de loopback y de las fuentes toleradas, DROP del resto, en
# la cadena INPUT del netns.
#
# Verifica:
#   1. Una conexión desde fuente tolerada se completa (SYN y SYN-ACK en la captura).
#   2. Una conexión desde fuente prohibida se bloquea hasta el timeout (nunca se completa).
#   3. La captura registra las DOS direcciones del intento prohibido: el SYN saliente (tap
#      de transmisión, después de OUTPUT) y el SYN-ACK entrante (tap de recepción, antes de
#      INPUT, donde se descarta). Esto es lo que sostiene la decisión de filtrar en INPUT.
#   4. El par prohibido nunca acepta la conexión; el tolerado sí.
#
# Uso:
#   prueba_filtro_red.sh [--imagen-captura IMG] [--imagen-base IMG] [--dockerfile ARCH] [--dir DIR]
#
# Defaults: `tesina/monero-captura:02` (Alpine + tcpdump + iptables),
# `tesina/monero-nodo:nodo-01` (python3 para pares y nodo) y el Dockerfile del repo
# (`../Dockerfile.captura`, con --dockerfile se puede apuntar a una copia suelta). Si la
# imagen de captura falta o su tag apunta a otra plataforma, se construye para la local.
# Requisitos: docker con permisos de root; no hace falta nada en el host (el análisis usa
# el tcpdump de la imagen de captura). Evidencia en DIR (default: directorio temporal):
# captura.pcap y su texto, salida del nodo, logs de los pares y resumen.txt.
# Exit 0 si todos los checks pasan.

set -u

IMAGEN_CAP="tesina/monero-captura:02"
IMAGEN_BASE="tesina/monero-nodo:nodo-01"
DIR=""
DOCKERFILE_CAP=""
while [ $# -gt 0 ]; do
    case "$1" in
        --imagen-captura) IMAGEN_CAP="$2"; shift 2 ;;
        --imagen-base)    IMAGEN_BASE="$2"; shift 2 ;;
        --dockerfile)     DOCKERFILE_CAP="$2"; shift 2 ;;
        --dir)            DIR="$2"; shift 2 ;;
        *) echo "opción desconocida: $1" >&2; exit 2 ;;
    esac
done

FECHA=$(date +%Y%m%d-%H%M%S)
[ -n "$DIR" ] || DIR=$(mktemp -d "${TMPDIR:-/tmp}/prueba-filtro-$FECHA-XXXX")
mkdir -p "$DIR/captura"
RED="prueba-filtro-$FECHA"
CAP="pf-cap-$FECHA"; LEGIT="pf-legit-$FECHA"; PROHIB="pf-prohib-$FECHA"; NODO="pf-nodo-$FECHA"
PUERTO_LEGIT=9001; PUERTO_PROHIB=9002
TIMEOUT_PROHIB=15
AQUI="$(cd "$(dirname "$0")" && pwd)"
# Dockerfile de la imagen de captura: por default el del repo (../Dockerfile.captura);
# --dockerfile permite apuntar a una copia suelta.
[ -n "$DOCKERFILE_CAP" ] || DOCKERFILE_CAP="$AQUI/../Dockerfile.captura"

# La imagen de captura se construye para la plataforma local si falta o si la tag apunta a
# otra plataforma (lo mismo hace tanda.py; `docker save` de una imagen multiarch solo lleva
# una). El Dockerfile es ../Dockerfile.captura (Alpine + tcpdump + iptables).
ARCH_HOST=$(uname -m)
case "$ARCH_HOST" in
    x86_64) ARCH_HOST=amd64 ;;
    aarch64) ARCH_HOST=arm64 ;;
esac
ARCH_IMG=$(docker image inspect --format '{{.Architecture}}' "$IMAGEN_CAP" 2>/dev/null || echo ausente)
if [ "$ARCH_IMG" != "$ARCH_HOST" ]; then
    echo "== construyo $IMAGEN_CAP para $ARCH_HOST (la tag actual es $ARCH_IMG) =="
    [ -f "$DOCKERFILE_CAP" ] || { echo "FALLO: no existe el Dockerfile en $DOCKERFILE_CAP (use --dockerfile)" >&2; exit 1; }
    docker build -q -f "$DOCKERFILE_CAP" -t "$IMAGEN_CAP" "$AQUI" >/dev/null \
        || { echo "FALLO: no se pudo construir $IMAGEN_CAP" >&2; exit 1; }
fi

cleanup() {
    docker rm -f "$CAP" "$LEGIT" "$PROHIB" "$NODO" >/dev/null 2>&1 || true
    docker network rm "$RED" >/dev/null 2>&1 || true
}
trap cleanup EXIT

# --- programas de los contenedores (se montan sólo lectura en $DIR) -----------------------

cat > "$DIR/peer.py" <<'EOF'
import socket
import sys

puerto = int(sys.argv[1])
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", puerto))
s.listen(5)
print(f"escuchando en {puerto}", flush=True)
while True:
    c, addr = s.accept()
    print("ACEPTADA", addr, flush=True)
    try:
        c.sendall(b"OK\n")
    finally:
        c.close()
EOF

cat > "$DIR/node.py" <<'EOF'
import json
import socket
import sys
import time

ip_legit, puerto_legit, ip_prohib, puerto_prohib, timeout_prohib = sys.argv[1:6]
res = {}


def intentar(clave, ip, puerto, timeout):
    t0 = time.time()
    try:
        s = socket.create_connection((ip, int(puerto)), timeout=timeout)
        datos = s.recv(64)
        s.close()
        res[clave] = {"resultado": "completa", "segundos": round(time.time() - t0, 2),
                      "respuesta": datos.decode(errors="replace").strip()}
    except OSError as e:
        res[clave] = {"resultado": "bloqueo" if isinstance(e, TimeoutError) else "fallo",
                      "error": f"{type(e).__name__}: {e}",
                      "segundos": round(time.time() - t0, 2)}


intentar("legitima", ip_legit, puerto_legit, 10)
intentar("prohibida", ip_prohib, puerto_prohib, int(timeout_prohib))
print(json.dumps(res, ensure_ascii=False))
EOF

# --- topología ----------------------------------------------------------------------------

echo "== red y contenedores =="
docker network create "$RED" >/dev/null
docker run -d --name "$LEGIT" --network "$RED" -v "$DIR:/datos:ro" \
    --entrypoint python3 "$IMAGEN_BASE" /datos/peer.py "$PUERTO_LEGIT" >/dev/null
docker run -d --name "$PROHIB" --network "$RED" -v "$DIR:/datos:ro" \
    --entrypoint python3 "$IMAGEN_BASE" /datos/peer.py "$PUERTO_PROHIB" >/dev/null
docker run -d --name "$CAP" --network "$RED" --cap-add NET_RAW --cap-add NET_ADMIN \
    -v "$DIR/captura:/captura" "$IMAGEN_CAP" \
    -i eth0 -s 0 -U -n -Z root -w /captura/captura.pcap >/dev/null

for _ in $(seq 1 100); do
    [ -f "$DIR/captura/captura.pcap" ] && break
    sleep 0.1
done
[ -f "$DIR/captura/captura.pcap" ] || {
    echo "FALLO: la captura no creó el pcap" >&2
    docker logs "$CAP" 2>&1 | tail -5 >&2
    exit 1
}

for par in "$LEGIT" "$PROHIB"; do
    for _ in $(seq 1 100); do
        docker logs "$par" 2>&1 | grep -q escuchando && break
        sleep 0.1
    done
done

IP_CAP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$CAP")
IP_LEGIT=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$LEGIT")
IP_PROHIB=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$PROHIB")
echo "captura/nodo: $IP_CAP · par tolerado: $IP_LEGIT:$PUERTO_LEGIT · par prohibido: $IP_PROHIB:$PUERTO_PROHIB"

# --- filtro (idéntico a reglas_filtro_entrada de tanda.py, con una sola fuente tolerada) ---

echo "== filtro INPUT =="
docker exec "$CAP" iptables -A INPUT -i lo -j ACCEPT
docker exec "$CAP" iptables -A INPUT -s "$IP_LEGIT" -j ACCEPT
docker exec "$CAP" iptables -A INPUT -j DROP
docker exec "$CAP" iptables -S INPUT

# --- el nodo prueba ambas conexiones --------------------------------------------------------

echo "== conexiones del nodo (~$((TIMEOUT_PROHIB + 12)) s) =="
docker run -d --name "$NODO" --network "container:$CAP" -v "$DIR:/datos:ro" \
    --entrypoint python3 "$IMAGEN_BASE" /datos/node.py \
    "$IP_LEGIT" "$PUERTO_LEGIT" "$IP_PROHIB" "$PUERTO_PROHIB" "$TIMEOUT_PROHIB" >/dev/null
docker wait "$NODO" >/dev/null
docker logs "$NODO" > "$DIR/nodo-salida.txt" 2>&1
cat "$DIR/nodo-salida.txt"

docker stop -t 5 "$CAP" >/dev/null 2>&1 || true
sleep 1
docker logs "$LEGIT" > "$DIR/peer-legit.txt" 2>&1 || true
docker logs "$PROHIB" > "$DIR/peer-prohib.txt" 2>&1 || true

# --- análisis de la captura (tcpdump de la imagen, sin depender del host) -------------------

docker run --rm -v "$DIR/captura:/c" "$IMAGEN_CAP" \
    -r /c/captura.pcap -n -t > "$DIR/captura/paquetes.txt" 2>/dev/null
PAQ="$DIR/captura/paquetes.txt"

FALLAS=0
check() {
    if eval "$2"; then
        echo "[OK] $1"
    else
        echo "[FALLO] $1"
        FALLAS=$((FALLAS + 1))
    fi
}

echo "== checks =="
check "la conexión tolerada completa el handshake (SYN y SYN-ACK en la captura)" \
    "grep -q '$IP_CAP\.[0-9]* > $IP_LEGIT\.$PUERTO_LEGIT: Flags \[S\]' '$PAQ' && grep -q '$IP_LEGIT\.$PUERTO_LEGIT > $IP_CAP\.[0-9]*: Flags \[S\.\]' '$PAQ'"
check "el nodo bloquea la conexión prohibida por timeout" \
    "grep -q '\"prohibida\": {\"resultado\": \"bloqueo\"' '$DIR/nodo-salida.txt'"
check "el nodo completa la conexión tolerada" \
    "grep -q '\"legitima\": {\"resultado\": \"completa\"' '$DIR/nodo-salida.txt'"
check "el intento prohibido queda registrado en la captura: SYN saliente" \
    "grep -q '$IP_CAP\.[0-9]* > $IP_PROHIB\.$PUERTO_PROHIB: Flags \[S\]' '$PAQ'"
check "el intento prohibido queda registrado en la captura: SYN-ACK entrante (descartado en INPUT)" \
    "grep -q '$IP_PROHIB\.$PUERTO_PROHIB > $IP_CAP\.[0-9]*: Flags \[S\.\]' '$PAQ'"
check "el par prohibido nunca aceptó la conexión" \
    "! grep -q ACEPTADA '$DIR/peer-prohib.txt'"
check "el par tolerado aceptó la conexión" \
    "grep -q ACEPTADA '$DIR/peer-legit.txt'"

{
    echo "prueba del filtro de red (ADR-036 D1) — $FECHA"
    echo "host: $(uname -sr)"
    echo "imagen captura: $IMAGEN_CAP ($IMAGEN_CAP id: $(docker image inspect --format '{{.Id}}' "$IMAGEN_CAP" 2>/dev/null || echo '?'))"
    echo "imagen base: $IMAGEN_BASE"
    echo "red: $RED · captura/nodo: $IP_CAP · tolerado: $IP_LEGIT:$PUERTO_LEGIT · prohibido: $IP_PROHIB:$PUERTO_PROHIB"
    echo
    cat "$DIR/nodo-salida.txt"
    echo
    echo "--- paquetes (tcpdump -n -t) ---"
    cat "$PAQ"
    echo
    echo "--- peer tolerado ---"; cat "$DIR/peer-legit.txt"
    echo "--- peer prohibido ---"; cat "$DIR/peer-prohib.txt"
} > "$DIR/resumen.txt"

echo
echo "evidencia: $DIR"
if [ "$FALLAS" -eq 0 ]; then
    echo "RESULTADO: OK — el filtro se comporta como establece ADR-036 D1 en este entorno"
    exit 0
else
    echo "RESULTADO: $FALLAS check(s) fallaron — ver $DIR/resumen.txt"
    exit 1
fi