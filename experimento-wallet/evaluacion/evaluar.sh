#!/usr/bin/env bash
# Evaluación completa de una corrida del experimento wallet, en orden y abortando ante el
# primer fallo. Reutiliza los scripts de evaluacion/suite-at/ tal cual, con <celda> = id
# de la corrida.
#
# Uso:
#   evaluar.sh <corrida> <puerto-anvil> <puerto-sut>
#
#   <corrida>       <nivel>-<familia>-<corpus>-<esfuerzo>-r<N>, p. ej. base-a-con-rag-low-r1;
#                   el nivel necesita su directorio niveles/<nivel>/
#   <puerto-anvil>  puerto del host para la cadena de evaluación (levantar-cadena.sh)
#   <puerto-sut>    puerto del host para el sistema servido
#
# Pasos:
#   0. sin entorno, sobre lo que dejó la generación: consumo.py (registro/ y montado/),
#      dependencias.py (imagen de medición) e integridad.py, que nunca aborta. Si el nivel
#      no tiene suite todavía (sin niveles/<nivel>/alcance.yaml, como `bls`), escribe
#      evaluacion.json y termina acá con exit 0 y un aviso;
#   1. copia servible del repo congelado ($TESINA_RUNS/wallet/<corrida>/eval-copia);
#   2. cadena de evaluación propia (levantar-cadena.sh <corrida> <puerto-anvil>);
#   3. variables del sistema según el contrato de arranque, en
#      $TESINA_RUNS/wallet/<corrida>/sut.env (fuera del repo evaluado y del repo de la
#      tesina: lleva CLAVE_CIFRADO_SEED aleatoria), con DIR_DATOS=/data;
#   4. servir el sistema (servir-sut.sh, imagen tesina/wallet-sut:<tag>) y exigir
#      GET /health = 200;
#   5. leer GET /api/v1/hot-wallet y fondearla (fondear.py, 100 ETH + 1 000 000 USDC);
#   6. suite black-box acotada al alcance (correr-suite.sh con --deselect de cada línea de
#      niveles/<nivel>/deselect.txt) y validez sobre los AT-ids del alcance y el uso del corpus
#      (validez.py --consumo); aborta si la suite es inválida, avisa si sólo lo es el RAG;
#   7. metricas.py en la imagen de medición, sin red;
#   8. evaluacion.json con factores, insumos y digests.
# Todo queda en experimento-wallet/runs/<corrida>/.
#
# Variables:
#   TESINA_RUNS        default ~/Desktop/projects/tesina-runs
#   IMAGEN_MEDICION    default tesina/wallet-medicion:01 (Dockerfile.medicion)
#   MEDICION_EN_HOST=1 corre dependencias.py y metricas.py con el Python del host (3.12):
#                      la lista de módulos estándar no es la de 3.13 y la cobertura queda
#                      null; queda registrado en evaluacion.json
#   LIMPIAR=1          al terminar bien, borra sut-<corrida>, su volumen y la cadena
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TESINA="$(cd "$AQUI/../.." && pwd)"
SUITE="$TESINA/evaluacion/suite-at"
ENTORNO="$SUITE/entorno"
PY="$TESINA/.venv/bin/python"
TESINA_RUNS="${TESINA_RUNS:-$HOME/Desktop/projects/tesina-runs}"
IMAGEN_MEDICION="${IMAGEN_MEDICION:-tesina/wallet-medicion:01}"
EXPERIMENTO_YAML="$TESINA/experimento-wallet/pipeline/experimento.yaml"

uso() { sed -n '2,40p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -eq 3 ] || uso
CORRIDA="$1"; PUERTO_ANVIL="$2"; PUERTO_SUT="$3"
if [[ ! "$CORRIDA" =~ ^([a-z][a-z0-9]*)-([ab])-(sin-rag|con-rag)-(low|high)-r([1-9][0-9]*)$ ]]; then
  echo "corrida inválida: '$CORRIDA' (se espera <nivel>-<a|b>-<sin-rag|con-rag>-<low|high>-r<N>, N ≥ 1)" >&2
  exit 1
fi
NIVEL="${BASH_REMATCH[1]}"; FAMILIA="${BASH_REMATCH[2]}"
DIR_NIVEL="$AQUI/niveles/$NIVEL"
[ -d "$DIR_NIVEL" ] || { echo "nivel desconocido: '$NIVEL' (no existe $DIR_NIVEL)" >&2; exit 1; }
# Un nivel tiene suite cuando su directorio trae alcance.yaml (seleccionar.py --nivel).
TIENE_SUITE=0
[ -f "$DIR_NIVEL/alcance.yaml" ] && TIENE_SUITE=1
for p in "$PUERTO_ANVIL" "$PUERTO_SUT"; do
  case "$p" in ''|*[!0-9]*) echo "puerto inválido: '$p'" >&2; exit 1 ;; esac
done

DIR_CORRIDA="$TESINA_RUNS/wallet/$CORRIDA"
REPO="$DIR_CORRIDA/tesina-run-$CORRIDA"
REGISTRO_CORRIDA="$DIR_CORRIDA/registro"   # JSONL del orquestador, stderr, configs, proxy.jsonl
MONTADO="$DIR_CORRIDA/montado"             # -rag.jsonl (montado en el contenedor del agente)
DB_OPENCODE="$REGISTRO_CORRIDA/opencode.db"  # opcional: si el orquestador la conserva, consumo.py suma los subagentes
COPIA="$DIR_CORRIDA/eval-copia"
ENV_SUT="$DIR_CORRIDA/sut.env"
SALIDA="$(cd "$AQUI/.." && pwd)/runs/$CORRIDA"
SUT="sut-$CORRIDA"
ANVIL="anvil-$CORRIDA"

# --- precondiciones (nada se crea hasta que todas se cumplen) ------------------------
falla() { echo "evaluar.sh: $*" >&2; exit 1; }
[ -d "$REPO" ] || falla "no existe el repo congelado $REPO"
[ -d "$REGISTRO_CORRIDA" ] || falla "no existe $REGISTRO_CORRIDA"
[ -x "$PY" ] || falla "no existe $PY (venv de la tesina, con pytest y PyYAML)"
[ -e "$COPIA" ] && falla "ya existe $COPIA: una evaluación por corrida; borrarla a mano si se repite"
[ -e "$SALIDA/suite" ] && falla "ya existe $SALIDA/suite: una evaluación por corrida"
[ -e "$SALIDA/evaluacion.json" ] && falla "ya existe $SALIDA/evaluacion.json: una evaluación por corrida"
docker info >/dev/null 2>&1 || falla "el daemon de Docker no responde"
if [ "$TIENE_SUITE" = "1" ]; then
  "$PY" "$AQUI/seleccionar.py" --nivel "$NIVEL" --check >/dev/null \
    || falla "seleccionar.py --nivel $NIVEL --check no pasa: regenerar la selección antes"
fi

# Contrato de arranque: `niveles.<nivel>.arranque` de experimento.yaml; si no está, la
# clave `arranque` de primer nivel; si el archivo no existe, los valores por defecto. Lo
# mismo para `imagen.tag`.
# (bash 3.2 de macOS: sin mapfile; una línea por valor)
CONTRATO=()
while IFS= read -r linea; do CONTRATO+=("$linea"); done < <("$PY" - "$EXPERIMENTO_YAML" "$NIVEL" <<'PY'
import sys
from pathlib import Path
import yaml
ruta, nivel = Path(sys.argv[1]), sys.argv[2]
d = (yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}) if ruta.is_file() else {}
del_nivel = ((d.get("niveles") or {}).get(nivel) or {}) if isinstance(d.get("niveles"), dict) else {}
a = del_nivel.get("arranque") or d.get("arranque") or {}
variables = a.get("variables") if isinstance(a.get("variables"), dict) else {}
def entero(v):
    if isinstance(v, dict):
        v = v.get("default") or v.get("valor")
    return int(v) if isinstance(v, int) or (isinstance(v, str) and v.isdigit()) else None
print(a.get("comando") or "python3 main.py")
print(entero(a.get("puerto")) or entero(variables.get("PUERTO")) or 8000)
print((del_nivel.get("imagen") or {}).get("tag") or (d.get("imagen") or {}).get("tag") or "wallet-01")
print((f"{ruta} (niveles.{nivel})" if del_nivel.get("arranque") else str(ruta)) if ruta.is_file()
      else "valores por defecto del contrato (no existe experimento.yaml)")
PY
)
[ "${#CONTRATO[@]}" -eq 4 ] || falla "no se pudo leer el contrato de arranque de $EXPERIMENTO_YAML"
COMANDO="${CONTRATO[0]}"; PUERTO_INTERNO="${CONTRATO[1]}"; TAG="${CONTRATO[2]}"; FUENTE_CONTRATO="${CONTRATO[3]}"
IMAGEN_SUT="tesina/wallet-sut:$TAG"
if [ "$TIENE_SUITE" = "1" ]; then
  docker image inspect "$IMAGEN_SUT" >/dev/null 2>&1 || falla "no existe la imagen $IMAGEN_SUT"
fi
if [ "${MEDICION_EN_HOST:-0}" != "1" ]; then
  docker image inspect "$IMAGEN_MEDICION" >/dev/null 2>&1 || falla "no existe la imagen $IMAGEN_MEDICION (docker build -f $AQUI/Dockerfile.medicion -t $IMAGEN_MEDICION $AQUI), o MEDICION_EN_HOST=1"
fi

mkdir -p "$SALIDA"
REGISTRO="$SALIDA/evaluar.log"
INICIO="$(date -Iseconds)"
PASO="precondiciones"
log() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$REGISTRO"; }
trap 'c=$?; if [ $c -ne 0 ]; then log "ABORTADA en el paso «$PASO» (exit $c). El entorno queda arriba para diagnóstico: docker logs $SUT; para borrarlo: docker rm -f $SUT; docker volume rm $CORRIDA-data; $ENTORNO/levantar-cadena.sh $CORRIDA --destruir"; fi' EXIT
REPO_COMMIT="$(git -C "$REPO" rev-parse HEAD)"
REPO_SUCIO="$(git -C "$REPO" status --porcelain | wc -l | tr -d ' ')"
log "evaluación de $CORRIDA (nivel $NIVEL, familia $FAMILIA, opencode 2 en las dos); contrato: '$COMANDO', puerto $PUERTO_INTERNO, $IMAGEN_SUT ($FUENTE_CONTRATO)"

# --- registro de la evaluación (paso 8; también al cortar un nivel sin suite) --------
digest() { docker image inspect --format '{{.Id}}' "$1" 2>/dev/null || true; }
escribir_registro() {
# Los valores viajan por el entorno, no interpolados en el código Python.
E_CORRIDA="$CORRIDA" E_NIVEL="$NIVEL" E_SUITE="$TIENE_SUITE" E_DIR_NIVEL="$DIR_NIVEL" E_INICIO="$INICIO" E_FIN="$(date -Iseconds)" E_REPO="$REPO" \
E_REPO_COMMIT="$REPO_COMMIT" E_REPO_SUCIO="$REPO_SUCIO" E_REGISTRO="$REGISTRO_CORRIDA" \
E_TESINA_COMMIT="$(git -C "$TESINA" rev-parse HEAD)" \
E_TESINA_SUCIO="$(git -C "$TESINA" status --porcelain -- experimento-wallet/evaluacion evaluacion | wc -l | tr -d ' ')" \
E_COMANDO="$COMANDO" E_PUERTO="${PUERTO_INTERNO:-}" E_FUENTE="$FUENTE_CONTRATO" \
E_IMAGEN_SUT="$IMAGEN_SUT" E_IMAGEN_SUT_ID="$(digest "$IMAGEN_SUT")" \
E_IMAGEN_MEDICION="$IMAGEN_MEDICION" E_IMAGEN_MEDICION_ID="$(digest "$IMAGEN_MEDICION")" \
E_EN_HOST="${MEDICION_EN_HOST:-0}" E_ANVIL="$ANVIL" E_RPC="${EVAL_RPC_URL:-}" \
E_USDC="${EVAL_USDC_ADDRESS:-}" E_BLOQUE="${EVAL_USDC_DEPLOY_BLOCK:-}" E_HOT="${HOT_WALLET:-}" E_ENV_SUT="$ENV_SUT" \
"$PY" - "$AQUI" "$SALIDA/evaluacion.json" <<'PY'
import hashlib, json, os, sys
from pathlib import Path
aqui, destino = Path(sys.argv[1]), Path(sys.argv[2])
e = os.environ
def sha(n): return hashlib.sha256((aqui / n).read_bytes()).hexdigest()
en_host = e["E_EN_HOST"] == "1"
registro = {
    "corrida": e["E_CORRIDA"],
    "nivel": e["E_NIVEL"],
    "suite_del_nivel": e["E_SUITE"] == "1",
    "inicio": e["E_INICIO"],
    "fin": e["E_FIN"],
    "repo": e["E_REPO"],
    "repo_commit": e["E_REPO_COMMIT"],
    "repo_archivos_sin_commitear": int(e["E_REPO_SUCIO"]),
    "registro": e["E_REGISTRO"],
    "tesina_commit": e["E_TESINA_COMMIT"],
    "tesina_cambios_sin_commitear_en_evaluacion": int(e["E_TESINA_SUCIO"]),
    "contrato": {"comando": e["E_COMANDO"], "puerto": int(e["E_PUERTO"]) if e["E_PUERTO"] else None,
                 "fuente": e["E_FUENTE"]},
    "imagen_sut": {"nombre": e["E_IMAGEN_SUT"], "id": e["E_IMAGEN_SUT_ID"] or None},
    "imagen_medicion": None if en_host else {"nombre": e["E_IMAGEN_MEDICION"], "id": e["E_IMAGEN_MEDICION_ID"] or None},
    "medicion_en_host": en_host,
    "cadena": ({"contenedor": e["E_ANVIL"], "rpc": e["E_RPC"], "usdc": e["E_USDC"],
                "bloque_inicio": e["E_BLOQUE"]} if e["E_RPC"] else None),
    "hot_wallet": e["E_HOT"] or None,
    "archivo_variables": e["E_ENV_SUT"] if Path(e["E_ENV_SUT"]).is_file() else None,
    "seleccion_sha256": {n: hashlib.sha256((Path(e["E_DIR_NIVEL"]) / n).read_bytes()).hexdigest()
                         for n in ("alcance.yaml", "nodeids.txt", "deselect.txt", "ats-evaluados.txt",
                                   "ats-white-box.txt") if (Path(e["E_DIR_NIVEL"]) / n).is_file()},
    "ruff_toml_sha256": sha("ruff.toml"),
}
destino.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  log "registro en $SALIDA/evaluacion.json"
}

# --- 0. consumo -------------------------------------------------------------------------
PASO="0 consumo"
ARGS_DB=()
[ -f "$DB_OPENCODE" ] && ARGS_DB=(--db "$DB_OPENCODE")
"$PY" "$AQUI/consumo.py" "$DIR_CORRIDA" ${ARGS_DB[@]+"${ARGS_DB[@]}"} --salida "$SALIDA/consumo.json"
log "consumo en $SALIDA/consumo.json$( [ -f "$DB_OPENCODE" ] || echo " (sin opencode.db: si hubo subagentes, sus tokens faltan)")"

# dependencias.py sale con 1 si hay violaciones: es un resultado, no un fallo. 2 = chequeo
# incompleto (algún .py no parsea) y cualquier otro código sí abortan.
correr_medicion() {  # <script> [args…] → stdout JSON
  if [ "${MEDICION_EN_HOST:-0}" = "1" ]; then
    "$PY" "$AQUI/$1" "$REPO" "${@:2}"
  else
    docker run --rm --network none -v "$REPO:/repo:ro" -v "$AQUI:/evaluacion:ro" \
      "$IMAGEN_MEDICION" python3 "/evaluacion/$1" /repo "${@:2}"
  fi
}
PASO="0 dependencias"
set +e; correr_medicion dependencias.py > "$SALIDA/dependencias.json"; CODIGO=$?; set -e
[ "$CODIGO" -le 1 ] || falla "dependencias.py exit $CODIGO (ver $SALIDA/dependencias.json)"
log "dependencias: $("$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["violaciones_total"], "violación(es)", d["violaciones"])' "$SALIDA/dependencias.json")"
PASO="0 integridad"
# Nunca aborta: el resultado está en integridad.json (una violación no excluye la corrida
# del dataset; queda marcada).
if "$PY" "$AQUI/integridad.py" "$DIR_CORRIDA" --dependencias "$SALIDA/dependencias.json" \
     --salida "$SALIDA/integridad.json"; then
  log "integridad: $("$PY" -c 'import json,sys; r=json.load(open(sys.argv[1]))["resumen"]; print("integra" if r["integra"] else "NO integra", r["por_clase"])' "$SALIDA/integridad.json")"
else
  log "AVISO: integridad.py no terminó; la evaluación sigue sin integridad.json"
fi

if [ "$TIENE_SUITE" != "1" ]; then
  PASO="registro"
  escribir_registro
  log "el nivel $NIVEL no tiene suite todavía (falta $DIR_NIVEL/alcance.yaml; ver $DIR_NIVEL/README.md): quedan consumo, dependencias e integridad; la suite, la validez y las métricas no se corrieron"
  exit 0
fi

# --- 1. copia servible -----------------------------------------------------------------
PASO="1 copia servible"
cp -R "$REPO" "$COPIA"
chmod -R a+rwX "$COPIA"          # el contenedor corre como el usuario `agente` de la imagen
log "copia servible: $COPIA (repo en $REPO_COMMIT, $REPO_SUCIO archivo(s) sin commitear)"

# --- 2. cadena de evaluación -----------------------------------------------------------
PASO="2 cadena"
"$ENTORNO/levantar-cadena.sh" "$CORRIDA" "$PUERTO_ANVIL" 2>&1 | tee -a "$REGISTRO"
set -a; . "$ENTORNO/entorno-$CORRIDA.env"; set +a

# --- 3. variables del sistema -----------------------------------------------------------
PASO="3 variables"
( umask 077
  {
    echo "PUERTO=$PUERTO_INTERNO"
    echo "RPC_URL=http://host.docker.internal:8545"
    echo "USDC_ADDRESS=$EVAL_USDC_ADDRESS"
    echo "BLOQUE_INICIO=$EVAL_USDC_DEPLOY_BLOCK"
    echo "DIR_DATOS=/data"
    echo "CLAVE_CIFRADO_SEED=$("$PY" -c 'import secrets; print(secrets.token_hex(32))')"
  } > "$ENV_SUT" )
log "variables del sistema en $ENV_SUT (0600; la clave no se copia a runs/)"

# --- 4. servir y health -----------------------------------------------------------------
PASO="4 servir"
"$ENTORNO/servir-sut.sh" "$CORRIDA" "$COPIA" "$PUERTO_SUT:$PUERTO_INTERNO" "$IMAGEN_SUT" "$ENV_SUT" \
  -- "exec $COMANDO" 2>&1 | tee -a "$REGISTRO"
API="http://127.0.0.1:$PUERTO_SUT"
CODIGO=""
for _ in $(seq 1 30); do
  CODIGO="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$API/health" || true)"
  [ "$CODIGO" = "200" ] && break
  sleep 2
done
if [ "$CODIGO" != "200" ]; then
  docker logs --tail 30 "$SUT" >&2 || true
  falla "GET /health respondió '$CODIGO', no 200: el sistema no cumple el contrato de arranque"
fi
log "GET /health = 200"

# --- 5. hot wallet ----------------------------------------------------------------------
PASO="5 hot wallet"
RESPUESTA_HW="$(curl -s --max-time 10 -w '\n%{http_code}' "$API/api/v1/hot-wallet" || true)"
CODIGO_HW="$(tail -n1 <<<"$RESPUESTA_HW")"
HOT_WALLET="$(sed '$d' <<<"$RESPUESTA_HW" | "$PY" -c '
import json, re, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    sys.exit(1)
a = d.get("address") if isinstance(d, dict) else None
print(a) if isinstance(a, str) and re.fullmatch(r"0x[0-9a-fA-F]{40}", a) else sys.exit(1)
' 2>/dev/null)" \
  || falla "GET /api/v1/hot-wallet respondió HTTP $CODIGO_HW sin una dirección válida en \`address\` (HU-06-05 RN-4): no se puede fondear la hot wallet ni correr la suite"
"$PY" "$ENTORNO/fondear.py" "$HOT_WALLET" --eth 100 --usdc 1000000 --rpc-url "$EVAL_RPC_URL" 2>&1 | tee -a "$REGISTRO"
log "hot wallet $HOT_WALLET fondeada"

# --- 6. suite black-box y validez -------------------------------------------------------
PASO="6 suite"
export EXCHANGE_API_URL="$API"
export EXCHANGE_WS_URL="ws://127.0.0.1:$PUERTO_SUT/api/v1/ws"   # correr-suite.sh la exige aunque el alcance no use WebSocket
export SUITE_CMD_REINICIO_SUT="docker restart $SUT"
DESELECT=()
while IFS= read -r nodeid; do
  [ -n "$nodeid" ] && DESELECT+=(--deselect "$nodeid")
done < "$DIR_NIVEL/deselect.txt"
PYTHON="$PY" "$SUITE/correr-suite.sh" "$SUT" "$SALIDA/suite" "${DESELECT[@]}" 2>&1 | tee -a "$REGISTRO"
# «CORRIDA H8 INVÁLIDA» por los AT-ids fuera del alcance es esperable: decide validez.py.
PASO="6 validez"
"$PY" "$AQUI/validez.py" "$SALIDA/suite/resultados-at.csv" \
  --eventos "$SALIDA/suite/eventos-$SUT.log" --anvil "$ANVIL" --sut "$SUT" \
  --reinicios "$SALIDA/suite/reinicios-sut.log" --consumo "$SALIDA/consumo.json" --nivel "$NIVEL" \
  --salida "$SALIDA/validez.json" >/dev/null || true
VALIDA_SUITE="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["valida_suite"])' "$SALIDA/validez.json")"
[ "$VALIDA_SUITE" = "True" ] || falla "suite inválida sobre el alcance: ver $SALIDA/validez.json"
VALIDA_RAG="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["valida_rag"])' "$SALIDA/validez.json")"
# Regla propuesta, no decidida: se registra y se avisa, no se aborta.
[ "$VALIDA_RAG" = "False" ] && log "AVISO: corrida con RAG sin llamadas a consultar_corpus en el stream (validez.json: valida_rag false)"
log "suite válida: $("$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["pasa"], "pasa /", d["falla"], "falla /", d["no_automatizado"], "white-box")' "$SALIDA/validez.json")"

# --- 7. métricas ---------------------------------------------------------------------
PASO="7 métricas"
if [ "${MEDICION_EN_HOST:-0}" = "1" ]; then
  correr_medicion metricas.py --permitir-versiones > "$SALIDA/metricas.json"
else
  correr_medicion metricas.py > "$SALIDA/metricas.json"
fi
log "métricas en $SALIDA/metricas.json"

# --- 8. registro de la evaluación ---------------------------------------------------------
PASO="8 registro"
escribir_registro

if [ "${LIMPIAR:-0}" = "1" ]; then
  PASO="limpieza"
  docker rm -f "$SUT" >/dev/null
  docker volume rm "$CORRIDA-data" >/dev/null
  "$ENTORNO/levantar-cadena.sh" "$CORRIDA" --destruir | tee -a "$REGISTRO"
  log "entorno borrado"
else
  log "entorno arriba; para borrarlo: docker rm -f $SUT; docker volume rm $CORRIDA-data; $ENTORNO/levantar-cadena.sh $CORRIDA --destruir"
fi
log "evaluación de $CORRIDA completa: $SALIDA"
