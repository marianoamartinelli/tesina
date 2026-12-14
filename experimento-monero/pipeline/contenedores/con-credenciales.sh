#!/bin/sh
# Uso: con-credenciales <comando…>
#
# Si existe el archivo de credenciales de opencode (default
# /run/credenciales/opencode.json, o el que diga OPENCODE_CREDENCIALES), lo importa con
# `opencode auth import` y después ejecuta el comando. Si no existe, ejecuta el comando
# directamente (familia a: su credencial es CLAUDE_CODE_OAUTH_TOKEN, por --env-file).
#
# El archivo lo produce el tesista en el host con `opencode auth export` y el orquestador
# lo monta read-only: la credencial no entra a la imagen. Se importa en el almacenamiento
# del contenedor, que se descarta con él. La salida de import se descarta entera porque
# no está verificado que no repita secretos.
set -eu
ARCHIVO="${OPENCODE_CREDENCIALES:-/run/credenciales/opencode.json}"
if [ -f "$ARCHIVO" ]; then
  if ! opencode auth import --standalone "$ARCHIVO" >/dev/null 2>&1; then
    echo "con-credenciales: falló opencode auth import de $ARCHIVO" >&2
    exit 1
  fi
fi
exec "$@"
