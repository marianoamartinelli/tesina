#!/usr/bin/env bash
# Entorno de generación de una corrida del experimento wallet: red interna sin internet,
# cadena propia sin salida y proxy de allowlist.
#
# Uso:
#   entorno.sh <corrida> <puerto-host-anvil>   levanta el entorno y verifica el aislamiento
#   entorno.sh <corrida> --destruir            borra lo que levantó (el registro del proxy queda)
#
#   <corrida>  <nivel>-<familia>-<corpus>-<esfuerzo>-r<N>, p. ej. base-a-con-rag-low-r1:
#              nivel base|bls, familia a|b, corpus sin-rag|con-rag, esfuerzo low|high, N ≥ 1
#   <puerto>   puerto del host (127.0.0.1) por el que se alcanza el anvil desde el host
#
# Qué crea:
#   red-gen-<corrida>     red Docker --internal: sin ruta a internet
#   anvil-gen-<corrida>   anvil (imagen por digest de evaluacion/suite-at/entorno/
#                         docker-compose.yml, --chain-id 11155111) SÓLO en red-gen, con
#                         alias host.docker.internal (8545): no tiene salida a internet
#   puente-gen-<corrida>  puente.py en bridge (publica 127.0.0.1:<puerto>) y en red-gen;
#                         reenvía sólo al anvil
#   proxy-gen-<corrida>   proxy.py en bridge (salida) y en red-gen con alias `proxy`;
#                         permite los hosts de red.hosts_permitidos.<familia> de
#                         experimento.yaml y registra en $TESINA_RUNS/wallet/<corrida>/
#                         registro/proxy.jsonl, fuera de lo que se monta en el agente
#                         (TESINA_RUNS default ~/Desktop/projects/tesina-runs)
#   USDC-mock desplegado con desplegar-usdc.py --celda gen-<corrida> (escribe
#   entorno-gen-<corrida>.env y usdc-mock-gen-<corrida>.address en
#   evaluacion/suite-at/entorno/); falla si la dirección no es 0x5FbDB2315678afecb367f032d93F642f64180aa3
#
# Después verifica, con la imagen del agente: (a) el anvil responde en
# host.docker.internal:8545 desde red-gen; (b) una conexión directa a un host externo
# falla desde red-gen y también desde la red del anvil; (c) el proxy responde 403 a un
# host fuera de la allowlist. Si algo falla, borra lo que creó. Un entorno existente no
# se recrea: hay que destruirlo antes.
#
# TAG_IMAGEN reemplaza a imagen.tag de experimento.yaml (para probar con otro tag).
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "$AQUI/../.." && pwd)"
DIR_EVAL="$RAIZ/evaluacion/suite-at/entorno"
CONFIG="$AQUI/experimento.yaml"
PYTHON="${PYTHON:-$RAIZ/.venv/bin/python}"
[ -x "$PYTHON" ] || PYTHON=python3
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"
USDC_ESPERADA="0x5FbDB2315678afecb367f032d93F642f64180aa3"

uso() { sed -n '2,35p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 2 ] || uso
CORRIDA="$1"; ARG="$2"
FORMATO='^(base|bls)-(a|b)-(sin-rag|con-rag)-(low|high)-r[1-9][0-9]*$'
[[ "$CORRIDA" =~ $FORMATO ]] || { echo "corrida inválida: '$CORRIDA' (se espera <nivel>-<familia>-<corpus>-<esfuerzo>-r<N>, p. ej. base-a-con-rag-low-r1)" >&2; exit 1; }
FAMILIA="${BASH_REMATCH[2]}"

RED="red-gen-$CORRIDA"
ANVIL="anvil-gen-$CORRIDA"
PUENTE="puente-gen-$CORRIDA"
PROXY="proxy-gen-$CORRIDA"
CELDA_USDC="gen-$CORRIDA"
ENV_USDC="$DIR_EVAL/entorno-$CELDA_USDC.env"
ARCHIVO_USDC="$DIR_EVAL/usdc-mock-$CELDA_USDC.address"
DIR_REGISTRO="$TESINA_RUNS/wallet/$CORRIDA/registro"

docker info >/dev/null 2>&1 || { echo "el daemon de Docker no responde" >&2; exit 1; }
existe_contenedor() { docker container inspect "$1" >/dev/null 2>&1; }
existe_red() { docker network inspect "$1" >/dev/null 2>&1; }

if [ "$ARG" = "--destruir" ]; then
  # El proxy se detiene con SIGTERM para que registre los túneles abiertos y la línea `fin`.
  if existe_contenedor "$PROXY"; then
    docker stop -t 10 "$PROXY" >/dev/null 2>&1 || true
    docker rm -f "$PROXY" >/dev/null && echo "borrado: $PROXY"
  fi
  for c in "$PUENTE" "$ANVIL"; do
    if existe_contenedor "$c"; then
      docker rm -f "$c" >/dev/null && echo "borrado: $c"
    fi
  done
  rm -f "$ENV_USDC" "$ARCHIVO_USDC"
  if existe_red "$RED"; then
    if docker network rm "$RED" >/dev/null 2>&1; then
      echo "borrada: red $RED"
    else
      echo "la red $RED sigue en uso ($(docker network inspect -f '{{range .Containers}}{{.Name}} {{end}}' "$RED")): borrarla con docker network rm $RED cuando esos contenedores no existan" >&2
    fi
  fi
  echo "el registro del proxy queda en $DIR_REGISTRO/proxy.jsonl"
  exit 0
fi

PUERTO="$ARG"
[[ "$PUERTO" =~ ^[0-9]+$ ]] && [ "$PUERTO" -ge 1 ] && [ "$PUERTO" -le 65535 ] || { echo "puerto inválido: '$PUERTO'" >&2; uso; }

# --- configuración ------------------------------------------------------------
[ -f "$CONFIG" ] || { echo "no existe $CONFIG (claves imagen.tag, red.hosts_permitidos.{a,b}, red.puerto_proxy)" >&2; exit 1; }
CONF="$("$PYTHON" - "$CONFIG" "$FAMILIA" <<'EOF'
import sys
try:
    import yaml
except ImportError:
    sys.exit(f"{sys.executable} no tiene PyYAML: usar el .venv del repo o PYTHON=<intérprete con yaml>")
ruta, familia = sys.argv[1], sys.argv[2]
with open(ruta, encoding="utf-8") as f:
    c = yaml.safe_load(f) or {}
tag = (c.get("imagen") or {}).get("tag") or "wallet-01"
red = c.get("red") or {}
hosts = (red.get("hosts_permitidos") or {}).get(familia)
if isinstance(hosts, str):
    hosts = hosts.split(",")
hosts = [str(h).strip() for h in hosts or [] if str(h).strip()]
if not hosts:
    sys.exit(f"{ruta}: red.hosts_permitidos.{familia} vacío o ausente")
for h in hosts:
    if any(ch in h for ch in " ,*:/"):
        sys.exit(f"{ruta}: host inválido {h!r} (nombre exacto, sin comodines, puerto ni esquema)")
print(tag)
print(int(red.get("puerto_proxy") or 3128))
print(",".join(hosts))
EOF
)"
TAG="${TAG_IMAGEN:-$(sed -n 1p <<<"$CONF")}"
PUERTO_PROXY="$(sed -n 2p <<<"$CONF")"
HOSTS="$(sed -n 3p <<<"$CONF")"
HOST_DIRECTO="${HOSTS%%,*}"

IMAGEN_AGENTE="tesina/wallet-agente:$TAG"
IMAGEN_PROXY="tesina/wallet-proxy:$TAG"
IMAGEN_ANVIL="$(sed -n 's/^ *image: *//p' "$DIR_EVAL/docker-compose.yml" | head -1)"
[[ "$IMAGEN_ANVIL" == *@sha256:* ]] || { echo "no encuentro la imagen del anvil fijada por digest en $DIR_EVAL/docker-compose.yml" >&2; exit 1; }

for imagen in "$IMAGEN_AGENTE" "$IMAGEN_PROXY"; do
  docker image inspect "$imagen" >/dev/null 2>&1 || { echo "no existe la imagen $imagen: construirla con contenedores/construir.sh" >&2; exit 1; }
done

# --- un entorno existente no se recrea ------------------------------------------
for c in "$ANVIL" "$PUENTE" "$PROXY"; do
  if existe_contenedor "$c"; then
    echo "ya existe $c ($(docker inspect -f '{{.State.Status}}' "$c")). El entorno de una corrida no se reinicia ni se recrea:" >&2
    echo "  entorno.sh $CORRIDA --destruir" >&2
    exit 1
  fi
done
existe_red "$RED" && { echo "ya existe la red $RED sin su cadena: entorno.sh $CORRIDA --destruir" >&2; exit 1; }
[ -e "$ENV_USDC" ] && { echo "existe $ENV_USDC sin su contenedor: revisar y borrar a mano" >&2; exit 1; }

mkdir -p "$DIR_REGISTRO"

limpiar_si_fallo() {
  local codigo=$?
  if [ "$codigo" -ne 0 ]; then
    docker rm -f "$PROXY" "$PUENTE" "$ANVIL" >/dev/null 2>&1 || true
    rm -f "$ENV_USDC" "$ARCHIVO_USDC"
    docker network rm "$RED" >/dev/null 2>&1 || true
    echo "entorno de $CORRIDA no levantado (exit $codigo): contenedores, red y .env borrados" >&2
  fi
}
trap limpiar_si_fallo EXIT

# --- red, cadena, puente y proxy -------------------------------------------------
# Un contenedor conectado sólo a una red --internal no publica puertos ni sale a
# internet. El anvil queda así a propósito: con salida, `anvil_reset` con `forking` le
# haría traer estado de cualquier URL. Puente y proxy arrancan en `bridge` (puerto
# publicado / salida) y después se conectan a la red interna.
docker network create --internal "$RED" >/dev/null

docker run -d --name "$ANVIL" --network "$RED" --network-alias host.docker.internal \
  --entrypoint anvil "$IMAGEN_ANVIL" \
  --host 0.0.0.0 --port 8545 --chain-id 11155111 >/dev/null

docker run -d --name "$PUENTE" --network bridge \
  -p "127.0.0.1:$PUERTO:8545" \
  -e DESTINO_HOST="$ANVIL" -e DESTINO_PUERTO=8545 -e PUERTO_ESCUCHA=8545 \
  --entrypoint python3 "$IMAGEN_PROXY" -u /opt/proxy/puente.py >/dev/null
docker network connect "$RED" "$PUENTE"

docker run -d --name "$PROXY" --network bridge \
  --user "$(id -u):$(id -g)" \
  -e HOSTS_PERMITIDOS="$HOSTS" \
  -e LOG_PROXY=/registro/proxy.jsonl \
  -e PUERTO_PROXY="$PUERTO_PROXY" \
  -v "$DIR_REGISTRO:/registro" \
  "$IMAGEN_PROXY" >/dev/null
docker network connect --alias proxy "$RED" "$PROXY"

REDES_ANVIL="$(docker inspect -f '{{range $r, $c := .NetworkSettings.Networks}}{{$r}} {{end}}' "$ANVIL")"
[ "$REDES_ANVIL" = "$RED " ] || { echo "$ANVIL está en redes inesperadas: '$REDES_ANVIL'" >&2; exit 1; }

RPC="http://127.0.0.1:$PUERTO"
CONSULTA='{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'
RESP=""
for ((i = 0; i < 30; i++)); do
  RESP="$(curl -s -m 2 -X POST -H 'Content-Type: application/json' --data "$CONSULTA" "$RPC" || true)"
  case "$RESP" in *0xaa36a7*) break ;; esac
  sleep 1
done
case "$RESP" in
  *0xaa36a7*) ;;
  *) echo "el nodo no respondió eth_chainId=11155111 en $RPC (última respuesta: '$RESP')" >&2
     docker logs --tail 20 "$ANVIL" >&2; docker logs --tail 20 "$PUENTE" >&2; exit 1 ;;
esac

"$PYTHON" "$DIR_EVAL/desplegar-usdc.py" --rpc-url "$RPC" --celda "$CELDA_USDC"
DIRECCION="$(tr -d '[:space:]' <"$ARCHIVO_USDC")"
if [ "$(tr 'A-F' 'a-f' <<<"$DIRECCION")" != "$(tr 'A-F' 'a-f' <<<"$USDC_ESPERADA")" ]; then
  echo "el USDC-mock quedó en $DIRECCION; se esperaba $USDC_ESPERADA (primer despliegue de la cuenta 0)" >&2
  exit 1
fi

# --- verificación del aislamiento -------------------------------------------------
# Corre con la imagen del agente. Modo `agente`: en red-gen, como lo vería el agente.
# Modo `anvil`: en el espacio de red del anvil, sólo la comprobación (b). La única línea
# que deja en proxy.jsonl tiene host `verificacion-entorno.invalid`.
VERIFICACION="$(cat <<'EOF'
import json, socket, sys, time, urllib.request
modo, host_directo, puerto_proxy = sys.argv[1], sys.argv[2], int(sys.argv[3])
fallas = []

if modo == "agente":
    # (a) la cadena responde en host.docker.internal:8545, sin proxy
    try:
        abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        pedido = urllib.request.Request(
            "http://host.docker.internal:8545",
            data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_chainId", "params": []}).encode(),
            headers={"Content-Type": "application/json"})
        chain_id = json.loads(abridor.open(pedido, timeout=5).read()).get("result")
        if chain_id == "0xaa36a7":
            print("ok (a) host.docker.internal:8545 responde chainId 0xaa36a7")
        else:
            fallas.append(f"(a) eth_chainId = {chain_id!r}, se esperaba 0xaa36a7")
    except Exception as e:
        fallas.append(f"(a) host.docker.internal:8545 no responde: {e!r}")

# (b) conexión directa a internet: por nombre (un host permitido, que sólo debe
#     alcanzarse por el proxy) y por IP (sin depender del DNS)
try:
    socket.getaddrinfo(host_directo, 443)
    print(f"info [{modo}]: el DNS resuelve {host_directo}")
except OSError:
    print(f"info [{modo}]: el DNS no resuelve {host_directo}")
for destino in ((host_directo, 443), ("1.1.1.1", 443)):
    try:
        socket.create_connection(destino, timeout=5).close()
        fallas.append(f"(b) [{modo}] conexión directa a {destino[0]}:{destino[1]} ESTABLECIDA")
    except OSError as e:
        print(f"ok (b) [{modo}] conexión directa a {destino[0]}:{destino[1]} falla ({type(e).__name__})")

if modo == "agente":
    # (c) el proxy deniega un host fuera de la allowlist
    linea = b""
    for _ in range(10):
        try:
            s = socket.create_connection(("proxy", puerto_proxy), timeout=5)
            s.sendall(b"CONNECT verificacion-entorno.invalid:443 HTTP/1.1\r\n"
                      b"Host: verificacion-entorno.invalid:443\r\n\r\n")
            linea = s.recv(1024).split(b"\r\n", 1)[0]
            s.close()
            break
        except OSError:
            time.sleep(1)
    if linea.split(b" ")[1:2] == [b"403"]:
        print("ok (c) el proxy responde 403 a un host fuera de la allowlist")
    else:
        fallas.append(f"(c) respuesta del proxy: {linea!r}, se esperaba 403")

for f in fallas:
    print("FALLA " + f, file=sys.stderr)
sys.exit(1 if fallas else 0)
EOF
)"
docker run --rm --network "$RED" --entrypoint python3 "$IMAGEN_AGENTE" \
  -c "$VERIFICACION" agente "$HOST_DIRECTO" "$PUERTO_PROXY"
docker run --rm --network "container:$ANVIL" --entrypoint python3 "$IMAGEN_AGENTE" \
  -c "$VERIFICACION" anvil "$HOST_DIRECTO" "$PUERTO_PROXY"

cat <<EOF

entorno de generación de $CORRIDA listo:
  red        $RED   (interna, sin salida a internet)
  cadena     $ANVIL   (adentro: http://host.docker.internal:8545; sin salida)
  host       $RPC   (vía $PUENTE)
  proxy      $PROXY   (adentro: http://proxy:$PUERTO_PROXY; hosts: $HOSTS)
  registro   $DIR_REGISTRO/proxy.jsonl
  USDC-mock  $DIRECCION   (source $ENV_USDC)
El contenedor del agente va con --network $RED y
  HTTPS_PROXY=http://proxy:$PUERTO_PROXY HTTP_PROXY=http://proxy:$PUERTO_PROXY NO_PROXY=host.docker.internal,localhost,127.0.0.1
No reiniciar ni recrear este entorno durante la corrida; para borrarlo: entorno.sh $CORRIDA --destruir
EOF
