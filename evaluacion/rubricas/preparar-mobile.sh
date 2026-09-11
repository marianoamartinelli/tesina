#!/usr/bin/env bash
# Prepara el entorno de la rúbrica mobile para una celda (H2-11; ADR-025 D4).
#
# Uso:
#   preparar-mobile.sh <celda> <copia-servible> <puerto-sut> [--var NOMBRE] [--url VALOR]
#
#   <celda>            nombra el log de Metro: <copia>/../logs/metro-<celda>.out
#   <copia-servible>   la copia del repo satélite congelado que ya sirve el SUT (mobile/ adentro)
#   <puerto-sut>       puerto del SUT en el host; el emulador lo ve como http://10.0.2.2:<puerto>
#   --var NOMBRE       variable EXPO_PUBLIC_* de la URL del backend; si no se pasa, se toma
#                      del README del cliente (mobile/README.md o README.md del SUT) y tiene
#                      que ser única
#   --url VALOR        valor de esa variable (default http://10.0.2.2:<puerto-sut>; si el
#                      README del SUT dice que la URL lleva /api/v1, pasarlo con --url)
#
# Pasos mecánicos, en orden (cada implementación fija dos cosas a su manera: la versión
# de Expo y el nombre de la variable de URL; en pre-piloto-2b una pasada entera de la
# rúbrica se invalidó por usar la variable de A y Expo Go 57 contra un SDK 54):
#   1. lee `expo` de mobile/package.json → SDK N;
#   2. obtiene la URL del APK de Expo Go de ese SDK
#      (https://exp.host/--/api/v2/versions/latest → sdkVersions["N.0.0"].androidClientUrl),
#      lo descarga a ~/.cache/tesina/expo-go-<version>.apk si no está;
#   3. levanta el emulador `tesina-eval` si no hay ninguno y lo instala con `adb install -r -d`;
#   4. resuelve la variable de URL (--var o README del SUT);
#   5. instala dependencias si faltan y lanza Metro en el host, con nohup y CI=1,
#      REACT_NATIVE_PACKAGER_HOSTNAME=10.0.2.2 y <VAR>=<url>, puerto 8081;
#   6. abre la app en Expo Go con el deep link exp://10.0.2.2:8081.
# Después, y antes de lanzar la rúbrica, verificar un login desde el emulador (a mano o
# con `adb shell uiautomator dump`): si el cliente no llega al backend, la rúbrica
# entera sale FALLA con nota global (ADR-030 D3).
set -euo pipefail

ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-/opt/homebrew/share/android-commandlinetools}}"
ADB="${ADB:-$ANDROID_HOME/platform-tools/adb}"
EMULATOR="${EMULATOR:-$ANDROID_HOME/emulator/emulator}"
AVD="${AVD:-tesina-eval}"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/tesina"
PUERTO_METRO=8081

uso() { sed -n '2,31p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-1}"; }
[ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ] && uso 0
[ $# -ge 3 ] || uso
CELDA="$1"; COPIA="$2"; PUERTO_SUT="$3"; shift 3
VAR=""; URL=""
while [ $# -gt 0 ]; do
  case "$1" in
    --var) VAR="$2"; shift 2 ;;
    --url) URL="$2"; shift 2 ;;
    *) echo "argumento desconocido: $1" >&2; uso ;;
  esac
done
[ -d "$COPIA/mobile" ] || { echo "no existe $COPIA/mobile" >&2; exit 1; }
[ -x "$ADB" ] || { echo "no encuentro adb en $ADB (ANDROID_HOME=…)" >&2; exit 1; }
COPIA="$(cd "$COPIA" && pwd)"
MOBILE="$COPIA/mobile"
LOGS="$(dirname "$COPIA")/logs"; mkdir -p "$LOGS" "$CACHE"
[ -n "$URL" ] || URL="http://10.0.2.2:$PUERTO_SUT"

# 1. SDK de Expo del SUT
SDK="$(python3 -c '
import json,re,sys
d=json.load(open(sys.argv[1]))
v=(d.get("dependencies",{}).get("expo") or d.get("devDependencies",{}).get("expo") or "")
m=re.search(r"(\d+)\.", v); print(m.group(1) if m else "")' "$MOBILE/package.json")"
[ -n "$SDK" ] || { echo "no pude leer la versión de expo de $MOBILE/package.json" >&2; exit 1; }
echo "Expo SDK $SDK (mobile/package.json)"

# 2. APK de Expo Go para ese SDK
LEER_APK='
import json,sys,urllib.request
d=json.load(urllib.request.urlopen("https://exp.host/--/api/v2/versions/latest", timeout=30))
sv=d.get("data",d)["sdkVersions"].get(sys.argv[1]+".0.0")
if not sv: sys.exit("exp.host no lista el SDK "+sys.argv[1]+"; disponibles: "+", ".join(sorted(d.get("data",d)["sdkVersions"])))
print(sv["androidClientUrl"]); print(sv.get("androidClientVersion",""))'
read -r APK_URL APK_VERSION < <(python3 -c "$LEER_APK" "$SDK" | tr '\n' ' '; echo)  # el echo cierra la línea: sin él, read devuelve 1 y set -e aborta
APK="$CACHE/expo-go-${APK_VERSION:-sdk$SDK}.apk"
if [ ! -s "$APK" ]; then
  echo "descargando Expo Go $APK_VERSION: $APK_URL"
  curl -fL --progress-bar -o "$APK" "$APK_URL"
else
  echo "Expo Go $APK_VERSION ya descargado: $APK"
fi

# 3. emulador + instalación
if ! "$ADB" devices | grep -q 'emulator-.*device$'; then
  [ -x "$EMULATOR" ] || { echo "no hay emulador corriendo y no encuentro $EMULATOR" >&2; exit 1; }
  echo "levantando el AVD $AVD…"
  nohup "$EMULATOR" -avd "$AVD" -no-boot-anim > "$LOGS/emulador.out" 2>&1 < /dev/null &
  disown 2>/dev/null || true
  "$ADB" wait-for-device
  until [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do sleep 3; done
fi
SERIAL="$("$ADB" devices | awk '/emulator-.*device$/ {print $1; exit}')"
echo "emulador: $SERIAL"
"$ADB" -s "$SERIAL" install -r -d "$APK" | tail -1

# 4. variable de URL del cliente
if [ -z "$VAR" ]; then
  # la variable de la URL HTTP del backend: termina en URL y no es la del WebSocket
  CANDIDATAS="$(cat "$MOBILE/README.md" "$COPIA/README.md" 2>/dev/null | grep -o 'EXPO_PUBLIC_[A-Z0-9_]*URL' | grep -v '_WS_' | sort -u || true)"
  N="$(printf '%s\n' "$CANDIDATAS" | sed '/^$/d' | wc -l | tr -d ' ')"
  if [ "$N" != "1" ]; then
    echo "no pude decidir la variable de URL del cliente (candidatas en los README: ${CANDIDATAS:-ninguna}); pasar --var NOMBRE" >&2
    exit 1
  fi
  VAR="$CANDIDATAS"
fi
echo "variable de URL: $VAR=$URL"

# 5. Metro en el host
if pgrep -f "expo start.*--port $PUERTO_METRO" >/dev/null; then
  echo "ya hay un Metro en el puerto $PUERTO_METRO; detenerlo antes (pkill -f 'expo start')" >&2
  exit 1
fi
cd "$MOBILE"
[ -d node_modules ] || { echo "npm ci en mobile/…"; npm ci --silent; }
METRO_OUT="$LOGS/metro-$CELDA.out"
nohup env CI=1 REACT_NATIVE_PACKAGER_HOSTNAME=10.0.2.2 "$VAR=$URL" \
  npx expo start --port "$PUERTO_METRO" --clear > "$METRO_OUT" 2>&1 < /dev/null &
disown 2>/dev/null || true
echo "Metro lanzado (log: $METRO_OUT); esperando a que escuche en :${PUERTO_METRO}…"
for _ in $(seq 1 60); do
  curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$PUERTO_METRO/status" && break
  sleep 2
done

# 6. abrir la app en Expo Go
"$ADB" -s "$SERIAL" shell am start -a android.intent.action.VIEW -d "exp://10.0.2.2:$PUERTO_METRO" >/dev/null
cat <<EOF

app abierta en Expo Go $APK_VERSION (SDK $SDK) contra $URL
export ANDROID_SERIAL=$SERIAL
export API_URL_EMULADOR=http://10.0.2.2:$PUERTO_SUT
export CMD_RELANZAR_APP="$ADB -s $SERIAL shell am start -a android.intent.action.VIEW -d exp://10.0.2.2:$PUERTO_METRO"
Antes de la rúbrica: hacer un login desde el emulador y confirmar que el backend lo recibe
(docker logs del SUT). Captura: $ADB -s $SERIAL exec-out screencap -p > captura.png
EOF
