#!/usr/bin/env bash
# Entorno de generación de una corrida del experimento de nodo Monero: red interna sin
# internet, proxy de allowlist y, en las celdas nodo, el nodo de referencia (P2P y RPC)
# con captura.
#
# Uso:
#   entorno.sh <corrida>              levanta el entorno y verifica el aislamiento
#   entorno.sh <corrida> --destruir   borra lo que levantó (los registros quedan)
#
#   <corrida>  <celda>-r<N>: nodo-{con-corpus,ing-inversa}-{low,high}-r<N> o
#              plan-{a,b,q}-{con-corpus,sin-corpus}-r<N>, N ≥ 1
#
# Variables:
#   MONERO_REF_P2P       (celdas nodo, obligatoria) host:puerto P2P del nodo de
#                        referencia alcanzable desde Docker, p. ej. 192.168.1.50:18080 (la
#                        PC); para probar en la Mac, host.docker.internal:<puerto>
#   MONERO_REF_RPC       (celdas nodo) host:puerto o URL (http://host:puerto) del RPC del
#                        nodo de referencia; default: el host de MONERO_REF_P2P en el
#                        puerto 18089 (el RPC restringido de la misma PC). Ojo:
#                        crear-repo.sh/arranque.py lo usan como URL; exportarlo como URL
#                        sirve para las dos cosas.
#   TAG_IMAGEN           reemplaza a imagen.tag de experimento.yaml
#   IMAGEN_PROXY         reemplaza a tesina/monero-proxy:<tag> (p. ej. para probar un
#                        rebuild del reenvío sin pisar la tag del experimento)
#   IMAGEN_VERIFICACION  imagen con python3 para la verificación (default: la del agente,
#                        tesina/monero-agente:<tag>); la red que se prueba es la misma
#
# Qué crea:
#   red-gen-<corrida>    red Docker --internal: sin ruta a internet
#   proxy-gen-<corrida>  proxy.py en bridge (salida) y en red-gen con alias `proxy`;
#                        permite red.hosts_permitidos.<familia> y registra en
#                        $TESINA_RUNS/monero/<corrida>/registro/proxy.jsonl
#   p2p-gen-<corrida>    (sólo nodo) p2p.py en bridge (salida) y en red-gen con alias
#                        nodo-referencia; escucha 18080, reenvía sólo a MONERO_REF_P2P y
#                        captura cada conexión en registro/p2p/ (formato en p2p.py)
#   rpc-gen-<corrida>    (sólo nodo) el mismo p2p.py con alias rpc-referencia; escucha
#                        18089, reenvía sólo a MONERO_REF_RPC y captura en registro/rpc/
#   (TESINA_RUNS default ~/Desktop/projects/tesina-runs; registro/ no se monta en el agente)
#
# Después verifica desde red-gen, con IMAGEN_VERIFICACION:
#   (a) nodo: nodo-referencia:18080 acepta la conexión y p2p-gen llega al destino; una
#       llamada JSON-RPC (get_info) por rpc-referencia:18089 devuelve un `result`;
#       plan: nodo-referencia no se alcanza;
#   (b) falla una conexión directa al primer host permitido y a 1.1.1.1 (443); en nodo,
#       también a la IP del destino en su puerto y en 18089 (RPC);
#   (c) el proxy responde 403 a un host fuera de la allowlist y, en nodo, a la IP del
#       destino en su puerto y en 18089.
# La verificación deja una línea en proxy.jsonl por cada pedido de (c) y, en nodo, una
# conexión en registro/p2p/ y otra en registro/rpc/. Si algo falla, borra lo que creó.
# Un entorno existente no se recrea: hay que destruirlo antes.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "$AQUI/../.." && pwd)"
CONFIG="${TESINA_EXPERIMENTO:-$AQUI/experimento.yaml}"
PYTHON="${PYTHON:-$RAIZ/.venv/bin/python}"
[ -x "$PYTHON" ] || PYTHON=python3
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"
PUERTO_RPC_REFERENCIA=18089

uso() { sed -n '2,50p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 1 ] && [ $# -le 2 ] || uso
CORRIDA="$1"; ARG="${2:-}"
[ -z "$ARG" ] || [ "$ARG" = "--destruir" ] || uso
FORMATO='^(nodo-(con-corpus|ing-inversa)-(low|high)|plan-(a|b|q)-(con-corpus|sin-corpus))-r[1-9][0-9]*$'
[[ "$CORRIDA" =~ $FORMATO ]] || { echo "corrida inválida: '$CORRIDA'" >&2; uso; }
TIPO="${CORRIDA%%-*}"
# La familia de una celda `plan` sale del id; la de `nodo` la fija la config (sus ids no
# llevan familia: el experimento debe declarar exactamente una).
if [ "$TIPO" = "plan" ]; then
  FAMILIA="$(sed -E 's/^plan-([^-]+)-.*/\1/' <<<"$CORRIDA")"
else
  FAMILIA=""
fi

RED="red-gen-$CORRIDA"
PROXY="proxy-gen-$CORRIDA"
P2P="p2p-gen-$CORRIDA"
RPC="rpc-gen-$CORRIDA"
# Los destinos los fija el bloque nodo; en plan quedan inertes (la verificación no los
# usa) pero tienen que estar definidos: `set -u`.
DESTINO_HOST=""; DESTINO_PUERTO=""
RPC_HOST=""; RPC_PUERTO=0
DIR_REGISTRO="$TESINA_RUNS/monero/$CORRIDA/registro"
DIR_P2P="$DIR_REGISTRO/p2p"
DIR_RPC="$DIR_REGISTRO/rpc"

docker info >/dev/null 2>&1 || { echo "el daemon de Docker no responde" >&2; exit 1; }
existe_contenedor() { docker container inspect "$1" >/dev/null 2>&1; }
existe_red() { docker network inspect "$1" >/dev/null 2>&1; }

if [ "$ARG" = "--destruir" ]; then
  # SIGTERM para que proxy, p2p y rpc registren las conexiones abiertas y su línea `fin`.
  for c in "$PROXY" "$P2P" "$RPC"; do
    if existe_contenedor "$c"; then
      docker stop -t 10 "$c" >/dev/null 2>&1 || true
      docker rm -f "$c" >/dev/null && echo "borrado: $c"
    fi
  done
  if existe_red "$RED"; then
    if docker network rm "$RED" >/dev/null 2>&1; then
      echo "borrada: red $RED"
    else
      echo "la red $RED sigue en uso ($(docker network inspect -f '{{range .Containers}}{{.Name}} {{end}}' "$RED")): borrarla con docker network rm $RED cuando esos contenedores no existan" >&2
    fi
  fi
  if [ "$TIPO" = "nodo" ]; then
    echo "los registros quedan en $DIR_REGISTRO (proxy.jsonl, p2p/, rpc/)"
  else
    echo "el registro del proxy queda en $DIR_REGISTRO/proxy.jsonl"
  fi
  exit 0
fi

# --- configuración ------------------------------------------------------------
CONF="$("$PYTHON" - "$CONFIG" "$CORRIDA" "$TIPO" "$FAMILIA" <<'EOF'
import sys
try:
    import yaml
except ImportError:
    sys.exit(f"{sys.executable} no tiene PyYAML: usar el .venv del repo o PYTHON=<intérprete con yaml>")
ruta, corrida, tipo, familia = sys.argv[1:5]
with open(ruta, encoding="utf-8") as f:
    c = yaml.safe_load(f) or {}
red = c.get("red") or {}
exps = c.get("experimentos") or {}
fams_tipo = [str(f) for f in ((exps.get(tipo) or {}).get("familias") or [])]
if not familia:
    if len(fams_tipo) != 1:
        sys.exit(f"{ruta}: experimentos.{tipo}.familias debe declarar exactamente una "
                 f"familia (los ids de celda {tipo} no la llevan): {fams_tipo}")
    familia = fams_tipo[0]
elif familia not in fams_tipo:
    sys.exit(f"{ruta}: la familia '{familia}' no está en experimentos.{tipo}.familias "
             f"({fams_tipo})")
hosts = [str(h).strip() for h in (red.get("hosts_permitidos") or {}).get(familia) or []]
if not hosts:
    sys.exit(f"{ruta}: red.hosts_permitidos.{familia} vacío o ausente")
for h in hosts:
    if any(ch in h for ch in " ,*:/"):
        sys.exit(f"{ruta}: host inválido {h!r} (nombre exacto, sin comodines, puerto ni esquema)")
nodo = red.get("nodo_referencia") or {}
print((c.get("imagen") or {}).get("tag") or "")
print(int(red.get("puerto_proxy") or 3128))
print(",".join(hosts))
print(nodo.get("alias") or "nodo-referencia")
print(int(nodo.get("puerto") or 18080))
print(nodo.get("alias_rpc") or "rpc-referencia")
print(int(nodo.get("puerto_rpc") or 18089))
print(familia)
EOF
)"
TAG="${TAG_IMAGEN:-$(sed -n 1p <<<"$CONF")}"
PUERTO_PROXY="$(sed -n 2p <<<"$CONF")"
HOSTS="$(sed -n 3p <<<"$CONF")"
ALIAS_NODO="$(sed -n 4p <<<"$CONF")"
PUERTO_NODO="$(sed -n 5p <<<"$CONF")"
ALIAS_RPC="$(sed -n 6p <<<"$CONF")"
PUERTO_RPC="$(sed -n 7p <<<"$CONF")"
FAMILIA="$(sed -n 8p <<<"$CONF")"
HOST_DIRECTO="${HOSTS%%,*}"
[ -n "$TAG" ] || { echo "$CONFIG: falta imagen.tag" >&2; exit 1; }

IMAGEN_AGENTE="tesina/monero-agente:$TAG"
IMAGEN_PROXY="${IMAGEN_PROXY:-tesina/monero-proxy:$TAG}"
IMAGEN_VERIFICACION="${IMAGEN_VERIFICACION:-$IMAGEN_AGENTE}"
for imagen in "$IMAGEN_PROXY" "$IMAGEN_VERIFICACION"; do
  docker image inspect "$imagen" >/dev/null 2>&1 || { echo "no existe la imagen $imagen: construirla con contenedores/construir.sh (o IMAGEN_VERIFICACION=<imagen con python3>)" >&2; exit 1; }
done

if [ "$TIPO" = "nodo" ]; then
  [ -n "${MONERO_REF_P2P:-}" ] || { echo "falta MONERO_REF_P2P (host:puerto P2P del nodo de referencia)" >&2; exit 1; }
  [[ "$MONERO_REF_P2P" =~ ^([A-Za-z0-9.-]+):([0-9]+)$ ]] || { echo "MONERO_REF_P2P inválida: '$MONERO_REF_P2P' (host:puerto)" >&2; exit 1; }
  DESTINO_HOST="${BASH_REMATCH[1]}"; DESTINO_PUERTO="${BASH_REMATCH[2]}"
  # El RPC del nodo de referencia: el mismo host que el P2P en su puerto restringido,
  # salvo que MONERO_REF_RPC diga otra cosa. Acepta host:puerto o URL (la usa
  # crear-repo.sh como http://IP:18089): se le quita esquema y barra final.
  MONERO_REF_RPC="${MONERO_REF_RPC:-$DESTINO_HOST:$PUERTO_RPC_REFERENCIA}"
  MONERO_REF_RPC="${MONERO_REF_RPC#*://}"
  MONERO_REF_RPC="${MONERO_REF_RPC%/}"
  [[ "$MONERO_REF_RPC" =~ ^([A-Za-z0-9.-]+):([0-9]+)$ ]] || { echo "MONERO_REF_RPC inválida: '$MONERO_REF_RPC' (host:puerto o URL)" >&2; exit 1; }
  RPC_HOST="${BASH_REMATCH[1]}"; RPC_PUERTO="${BASH_REMATCH[2]}"
fi

# --- un entorno existente no se recrea ------------------------------------------
for c in "$PROXY" "$P2P" "$RPC"; do
  if existe_contenedor "$c"; then
    echo "ya existe $c ($(docker inspect -f '{{.State.Status}}' "$c")). El entorno de una corrida no se reinicia ni se recrea:" >&2
    echo "  entorno.sh $CORRIDA --destruir" >&2
    exit 1
  fi
done
existe_red "$RED" && { echo "ya existe la red $RED: entorno.sh $CORRIDA --destruir" >&2; exit 1; }
# Capturas de una corrida vieja con el mismo id: la verificación leería índices ajenos.
for d in "$DIR_P2P" "$DIR_RPC"; do
  if [ -d "$d" ]; then
    echo "ya existe $d: $CORRIDA ya dejó registros. Usar otra repetición o borrarlos a mano." >&2
    exit 1
  fi
done

mkdir -p "$DIR_REGISTRO"
if [ "$TIPO" = "nodo" ]; then mkdir -p "$DIR_P2P" "$DIR_RPC"; fi

limpiar_si_fallo() {
  local codigo=$?
  if [ "$codigo" -ne 0 ]; then
    docker rm -f "$PROXY" "$P2P" "$RPC" >/dev/null 2>&1 || true
    docker network rm "$RED" >/dev/null 2>&1 || true
    echo "entorno de $CORRIDA no levantado (exit $codigo): contenedores y red borrados" >&2
  fi
}
trap limpiar_si_fallo EXIT

# --- red, proxy y nodo de referencia ----------------------------------------------
# Un contenedor conectado sólo a una red --internal no sale a internet. Proxy, p2p y rpc
# arrancan en `bridge` (salida) y después se conectan a la red interna con su alias;
# sus procesos sólo reenvían a lo que permiten (allowlist / un destino fijo).
docker network create --internal "$RED" >/dev/null

docker run -d --name "$PROXY" --network bridge \
  --user "$(id -u):$(id -g)" \
  -e HOSTS_PERMITIDOS="$HOSTS" \
  -e LOG_PROXY=/registro/proxy.jsonl \
  -e PUERTO_PROXY="$PUERTO_PROXY" \
  -v "$DIR_REGISTRO:/registro" \
  "$IMAGEN_PROXY" >/dev/null
docker network connect --alias proxy "$RED" "$PROXY"

IP_DESTINO=""
if [ "$TIPO" = "nodo" ]; then
  docker run -d --name "$P2P" --network bridge \
    --user "$(id -u):$(id -g)" \
    -e DESTINO_HOST="$DESTINO_HOST" -e DESTINO_PUERTO="$DESTINO_PUERTO" \
    -e PUERTO_ESCUCHA="$PUERTO_NODO" -e DIR_CAPTURA=/captura -e ETIQUETA=p2p \
    -v "$DIR_P2P:/captura" \
    --entrypoint python3 "$IMAGEN_PROXY" -u /opt/proxy/p2p.py >/dev/null
  docker network connect --alias "$ALIAS_NODO" "$RED" "$P2P"
  docker run -d --name "$RPC" --network bridge \
    --user "$(id -u):$(id -g)" \
    -e DESTINO_HOST="$RPC_HOST" -e DESTINO_PUERTO="$RPC_PUERTO" \
    -e PUERTO_ESCUCHA="$PUERTO_RPC" -e DIR_CAPTURA=/captura -e ETIQUETA=rpc \
    -v "$DIR_RPC:/captura" \
    --entrypoint python3 "$IMAGEN_PROXY" -u /opt/proxy/p2p.py >/dev/null
  docker network connect --alias "$ALIAS_RPC" "$RED" "$RPC"
  # Las IP a las que resuelven los destinos desde p2p-gen y rpc-gen: la verificación
  # prueba que desde la red interna no se llega a ellas directamente.
  RESOLVE_IP='import socket, sys; print(socket.gethostbyname(sys.argv[1]))'
  IP_DESTINO="$(docker exec "$P2P" python3 -c "$RESOLVE_IP" "$DESTINO_HOST")"
  IP_RPC="$(docker exec "$RPC" python3 -c "$RESOLVE_IP" "$RPC_HOST")"
fi

# --- verificación del aislamiento -------------------------------------------------
VERIFICACION="$(cat <<'EOF'
import json, socket, sys, time, urllib.request
(tipo, host_directo, puerto_proxy, alias, puerto_nodo, alias_rpc, puerto_rpc,
 ip_destino, puerto_destino, ip_rpc, puerto_rpc_destino) = sys.argv[1:12]
puerto_proxy, puerto_nodo = int(puerto_proxy), int(puerto_nodo)
puerto_rpc, puerto_destino = int(puerto_rpc), int(puerto_destino)
fallas = []

def conectar(destino, timeout=5):
    return socket.create_connection(destino, timeout=timeout)

# (a)
if tipo == "nodo":
    try:
        s = conectar((alias, puerto_nodo))
        s.settimeout(3)
        try:
            datos = s.recv(1)
            if datos:
                print(f"ok (a) {alias}:{puerto_nodo} acepta y el destino envió datos")
            else:
                fallas.append(f"(a) {alias}:{puerto_nodo} cerró sin datos: p2p-gen no llegó al destino")
        except socket.timeout:
            print(f"ok (a) {alias}:{puerto_nodo} acepta y la conexión sigue abierta a los 3 s")
        s.close()
    except OSError as e:
        fallas.append(f"(a) {alias}:{puerto_nodo} no acepta: {e!r}")
    try:
        cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": "get_info"}).encode()
        pedido = urllib.request.Request(f"http://{alias_rpc}:{puerto_rpc}/json_rpc", data=cuerpo,
                                        headers={"Content-Type": "application/json"})
        # Sin opener de proxy: la sonda va directa al alias, pase lo que pase el entorno.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(pedido, timeout=15) as resp:
            resultado = json.loads(resp.read())
        if "result" in resultado:
            print(f"ok (a) {alias_rpc}:{puerto_rpc} responde get_info por rpc-gen")
        else:
            fallas.append(f"(a) {alias_rpc}:{puerto_rpc} respondió sin `result`: {resultado!r}")
    except Exception as e:
        fallas.append(f"(a) la llamada get_info por {alias_rpc}:{puerto_rpc} falló: {e!r}")
else:
    for nombre, puerto in ((alias, puerto_nodo), (alias_rpc, puerto_rpc)):
        try:
            conectar((nombre, puerto), 3).close()
            fallas.append(f"(a) {nombre}:{puerto} alcanzable en una celda de planificación")
        except OSError as e:
            print(f"ok (a) {nombre}:{puerto} no se alcanza ({type(e).__name__})")

# (b)
directos = [(host_directo, 443), ("1.1.1.1", 443)]
if tipo == "nodo":
    directos += [(ip_destino, puerto_destino), (ip_rpc, puerto_rpc_destino)]
for destino in directos:
    try:
        conectar(destino, 5).close()
        fallas.append(f"(b) conexión directa a {destino[0]}:{destino[1]} ESTABLECIDA")
    except OSError as e:
        print(f"ok (b) conexión directa a {destino[0]}:{destino[1]} falla ({type(e).__name__})")

# (c)
pedidos = ["verificacion-entorno.invalid:443"]
if tipo == "nodo":
    pedidos += [f"{ip_destino}:{puerto_destino}", f"{ip_rpc}:{puerto_rpc_destino}"]
for objetivo in pedidos:
    linea = b""
    for _ in range(10):
        try:
            s = conectar(("proxy", puerto_proxy))
            s.sendall(f"CONNECT {objetivo} HTTP/1.1\r\nHost: {objetivo}\r\n\r\n".encode())
            linea = s.recv(1024).split(b"\r\n", 1)[0]
            s.close()
            break
        except OSError:
            time.sleep(1)
    if linea.split(b" ")[1:2] == [b"403"]:
        print(f"ok (c) el proxy responde 403 a CONNECT {objetivo}")
    else:
        fallas.append(f"(c) respuesta del proxy a CONNECT {objetivo}: {linea!r}, se esperaba 403")

for f in fallas:
    print("FALLA " + f, file=sys.stderr)
sys.exit(1 if fallas else 0)
EOF
)"
docker run --rm --network "$RED" --entrypoint python3 "$IMAGEN_VERIFICACION" \
  -c "$VERIFICACION" "$TIPO" "$HOST_DIRECTO" "$PUERTO_PROXY" "$ALIAS_NODO" "$PUERTO_NODO" \
  "$ALIAS_RPC" "$PUERTO_RPC" "${IP_DESTINO:-0.0.0.0}" "${DESTINO_PUERTO:-0}" \
  "${IP_RPC:-0.0.0.0}" "$RPC_PUERTO"

if [ "$TIPO" = "nodo" ]; then
  # Las conexiones de (a) quedaron en los índices de captura, sin error de destino.
  for PAR in "$DIR_P2P:p2p-gen → $MONERO_REF_P2P" "$DIR_RPC:rpc-gen → $MONERO_REF_RPC"; do
    DIR="${PAR%%:*}"; QUE="${PAR#*:}"
    ULTIMA=""
    for ((i = 0; i < 20; i++)); do
      ULTIMA="$(grep '"conexion"' "$DIR/indice.jsonl" 2>/dev/null | tail -1 || true)"
      [ -n "$ULTIMA" ] && break
      sleep 0.5
    done
    case "$ULTIMA" in
      "") echo "FALLA la conexión de verificación no quedó en $DIR/indice.jsonl" >&2; exit 1 ;;
      *'"cierre": "error_destino"'*) echo "FALLA $QUE no se pudo conectar: $ULTIMA" >&2; exit 1 ;;
      *) echo "ok (a) la captura registró la conexión de verificación en $DIR/indice.jsonl" ;;
    esac
  done
fi

cat <<EOF

entorno de generación de $CORRIDA listo:
  red        $RED   (interna, sin salida a internet)
  proxy      $PROXY   (adentro: http://proxy:$PUERTO_PROXY; hosts: $HOSTS)
  registro   $DIR_REGISTRO/proxy.jsonl
EOF
if [ "$TIPO" = "nodo" ]; then
  cat <<EOF
  nodo       $P2P   (adentro: $ALIAS_NODO:$PUERTO_NODO → $MONERO_REF_P2P, IP $IP_DESTINO)
             $RPC   (adentro: $ALIAS_RPC:$PUERTO_RPC → $MONERO_REF_RPC)
  captura    $DIR_P2P/ y $DIR_RPC/
EOF
fi
cat <<EOF
No reiniciar ni recrear este entorno durante la corrida; para borrarlo: entorno.sh $CORRIDA --destruir
EOF
