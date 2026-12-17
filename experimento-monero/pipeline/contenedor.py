"""Envoltura `docker run` de la sesión del agente, rutas host → contenedor y
verificación del entorno.

Una sola imagen (`tesina/monero-agente:<tag>`) y una sola envoltura para las 8 celdas:
cambian el modelo de la línea de comandos, la config de opencode y, según el
experimento, si la red tiene el nodo de referencia.

Lo que se monta, y sólo eso:

- el repo satélite en `/repo` (rw): el workspace del agente;
- `montado/` en `/logs` (rw): el servidor MCP corre adentro y escribe ahí su JSONL;
- las tres configs de `registro/` que el agente necesita, una por una y read-only, en
  `/config` (opencode.json, sistema compuesto y, con corpus, la config del servidor);
- con corpus, `experimento-monero/pipeline/rag` en `/rag` y el corpus en `/corpus` (ro);
- la credencial de opencode de la familia (`credenciales-<familia>.json`), read-only
  en `/run/credenciales/opencode.json`; el comando va precedido por `con-credenciales`,
  que la importa sin red. La familia a recibe además `CLAUDE_CODE_OAUTH_TOKEN` por
  `--env-file`; la b no.

`registro/` como directorio no se monta: el JSONL del orquestador, el stderr, la base
de opencode copiada al final, `proxy.jsonl` y las capturas `p2p/` y `rpc/` quedan fuera
del alcance del agente. Tampoco se monta `experimento-monero/evaluacion/` ni
`experimento-monero/referencia/`.

La red `red-gen-<corrida>` es interna (sin salida): el agente alcanza la API del modelo
por el proxy `proxy:3128`, que filtra por host, y en las celdas `nodo` al nodo de
referencia: el puerto P2P por `nodo-referencia:18080` (`p2p-gen-<corrida>`, reenvía sólo
a `MONERO_REF_P2P`) y el RPC por `rpc-referencia:18089` (`rpc-gen-<corrida>`, reenvía
sólo a `MONERO_REF_RPC`); los dos capturan el tráfico. Red, proxy, p2p-gen y rpc-gen los
crea `entorno.sh`; acá sólo se verifica que estén (y, en `plan`, que no existan).
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

RUNTIME = "docker"

RAIZ = Path(__file__).resolve().parent
DIR_RAG_HOST = RAIZ / "rag"
ARCHIVO_ENV = RAIZ / "contenedores" / ".env"     # CLAUDE_CODE_OAUTH_TOKEN; sólo familia a
FAMILIAS_CON_ENV_FILE = ("a",)
# Familias cuyo proveedor no requiere credencial importada: q (basalt/qwen4) lleva la
# API key en el bloque `provider` de opencode.json (medido el 2026-12-15: opencode 2.4.1
# responde sin `auth import` ni auth.json). No se monta `credenciales-q.json`.
FAMILIAS_SIN_CREDENCIAL = ("q",)

DIR_REPO = "/repo"
DIR_LOGS = "/logs"
DIR_RAG = "/rag"
DIR_CORPUS = "/corpus"
DIR_CONFIG = "/config"
CONFIG_OPENCODE = f"{DIR_CONFIG}/opencode.json"
CONFIG_SISTEMA = f"{DIR_CONFIG}/sistema.md"
CONFIG_RAG = f"{DIR_CONFIG}/rag.json"
HOME_AGENTE = "/home/agente"
PYTHON_RAG = "/opt/rag/bin/python"     # venv de la imagen con el paquete `mcp`

CREDENCIAL_CONTENEDOR = "/run/credenciales/opencode.json"
PREFIJO_CREDENCIALES = "con-credenciales"

HOST_PROXY = "proxy"
# El P2P del nodo de referencia es TCP crudo; el RPC es HTTP, así que las herramientas
# que respetan `no_proxy` (en mayúscula y en minúscula) necesitan los dos alias: si no,
# mandan el RPC al proxy, que lo deniega con 403.
NO_PROXY_BASE = "localhost,127.0.0.1"

XDG = {
    "XDG_CONFIG_HOME": f"{HOME_AGENTE}/.config",
    "XDG_DATA_HOME": f"{HOME_AGENTE}/.local/share",
    "XDG_STATE_HOME": f"{HOME_AGENTE}/.local/state",
    "XDG_CACHE_HOME": f"{HOME_AGENTE}/.cache",
}
DATOS_OPENCODE = f"{XDG['XDG_DATA_HOME']}/opencode"

# Variables de opencode 2.4.1; efecto medido en el experimento wallet (2026-11-23).
ENTORNO_OPENCODE = {
    "OPENCODE_CONFIG": CONFIG_OPENCODE,
    "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
    "OPENCODE_DISABLE_CLAUDE_CODE": "1",
    "OPENCODE_DISABLE_MODELS_FETCH": "1",
    "OPENCODE_DISABLE_AUTOUPDATE": "1",
}


def red(corrida) -> str:
    return f"red-gen-{corrida.id}"


def proxy(corrida) -> str:
    return f"proxy-gen-{corrida.id}"


def p2p(corrida) -> str:
    """Reenvío al puerto P2P del nodo de referencia con captura (`contenedores/p2p.py`)."""
    return f"p2p-gen-{corrida.id}"


def rpc(corrida) -> str:
    """Reenvío al RPC del nodo de referencia con captura (el mismo `contenedores/p2p.py`,
    con otra etiqueta y destino)."""
    return f"rpc-gen-{corrida.id}"


def no_proxy(corrida) -> str:
    return ",".join([corrida.exp.alias_nodo_referencia, corrida.exp.alias_rpc, NO_PROXY_BASE])


def ruta_credencial(familia: str, entorno_host: dict[str, str] | None = None) -> Path:
    """Credencial de opencode de la familia: `<dir>/credenciales-<familia>.json`.

    `<dir>` es `TESINA_CREDENCIALES_OPENCODE` (un directorio) o, por defecto, el del
    binario aislado de la tesina. Este módulo nunca lee su contenido.
    """
    import os
    entorno_host = os.environ if entorno_host is None else entorno_host
    directorio = Path(entorno_host.get("TESINA_CREDENCIALES_OPENCODE")
                      or Path.home() / ".local" / "share" / "tesina-opencode2")
    return directorio / f"credenciales-{familia}.json"


def nombre_agente(corrida) -> str:
    return f"agente-gen-{corrida.id}"


def imagen(tag: str) -> str:
    return f"tesina/monero-agente:{tag}"


def url_proxy(corrida) -> str:
    return f"http://{HOST_PROXY}:{corrida.exp.puerto_proxy}"


def entorno(corrida) -> dict[str, str]:
    url = url_proxy(corrida)
    sin_proxy = no_proxy(corrida)
    # Las minúsculas también: la imagen del agente las hornea y hay herramientas que las
    # respetan (y en Python conviven con las mayúsculas); hay que sobreescribirlas.
    return {"HTTPS_PROXY": url, "HTTP_PROXY": url, "NO_PROXY": sin_proxy,
            "https_proxy": url, "http_proxy": url, "no_proxy": sin_proxy,
            **XDG, **ENTORNO_OPENCODE}


@dataclass(frozen=True)
class Montaje:
    origen: Path
    destino: str
    ro: bool

    def a_flag(self) -> list[str]:
        return ["-v", f"{self.origen}:{self.destino}:{'ro' if self.ro else 'rw'}"]


def montajes(corrida) -> list[Montaje]:
    ms = [Montaje(corrida.ruta_repo, DIR_REPO, ro=False),
          Montaje(corrida.dir_montado, DIR_LOGS, ro=False),
          Montaje(corrida.dir_opencode, DATOS_OPENCODE, ro=False),
          Montaje(corrida.ruta_config_opencode, CONFIG_OPENCODE, ro=True),
          Montaje(corrida.ruta_sistema_compuesto, CONFIG_SISTEMA, ro=True)]
    if corrida.rag_config is not None:
        ms += [Montaje(corrida.ruta_config_rag, CONFIG_RAG, ro=True),
               Montaje(DIR_RAG_HOST, DIR_RAG, ro=True),
               Montaje(corrida.rag_config.ruta_corpus, DIR_CORPUS, ro=True)]
    if corrida.celda.familia not in FAMILIAS_SIN_CREDENCIAL:
        ms.append(Montaje(ruta_credencial(corrida.celda.familia), CREDENCIAL_CONTENEDOR, ro=True))
    return ms


def preparar_montajes(corrida) -> None:
    """Crea los directorios rw con el usuario del operador (Docker los crearía como root)."""
    for montaje in montajes(corrida):
        if not montaje.ro:
            Path(montaje.origen).mkdir(parents=True, exist_ok=True)
    corrida.dir_opencode.chmod(0o700)      # va a tener la credencial importada
    corrida.dir_registro.mkdir(parents=True, exist_ok=True)


# Calentamiento del proveedor claude-agent (familia a, medido el 2026-12-17): en datos
# frescos `opencode models` no enumera claude-agent hasta que el `claude` corrió una
# vez (crea su estado local) y pasan unos segundos más; sin eso la sesión muere con
# `provider.no-route`. La llamada mínima (haiku) y la espera son tolerantes a falla:
# si el calentamiento no funciona, la sesión falla después y eso queda en el registro.
CALENTAMIENTO_CLAUDE_AGENT = r"""
for M in haiku opus; do
  timeout 90 claude -p "Responde exactamente OK y nada mas" --model "$M" </dev/null >/dev/null 2>&1 && break
done
i=0
while [ "$i" -lt 6 ]; do
  opencode models </dev/null 2>/dev/null | grep -q '^claude-agent/opus' && break
  i=$((i + 1))
  sleep 5
done
exec "$@"
"""


def envolver(comando_agente: list[str], corrida) -> list[str]:
    """`docker run --rm -i …`: `-i` porque la tarea va por stdin. El entrypoint de la
    imagen es `opencode`: se anula y el comando arranca con `con-credenciales`. La
    familia a pasa por el calentamiento de `claude-agent` antes del agente."""
    flags = [RUNTIME, "run", "--rm", "-i", "--name", nombre_agente(corrida), "-w", DIR_REPO]
    if corrida.celda.familia in FAMILIAS_CON_ENV_FILE:
        flags += ["--env-file", str(ARCHIVO_ENV)]
    flags += ["--network", red(corrida)]
    for montaje in montajes(corrida):
        flags += montaje.a_flag()
    for clave, valor in entorno(corrida).items():
        flags += ["-e", f"{clave}={valor}"]
    flags += ["--entrypoint", "", imagen(corrida.celda.tag_imagen)]
    if corrida.celda.familia in FAMILIAS_CON_ENV_FILE:
        return (flags + [PREFIJO_CREDENCIALES, "sh", "-c", CALENTAMIENTO_CLAUDE_AGENT,
                         "calentamiento"] + comando_agente)
    return flags + [PREFIJO_CREDENCIALES] + comando_agente


def traducir(ruta: Path | str, corrida) -> str:
    """Ruta del host → ruta adentro del contenedor; error si no cae en un montaje."""
    ruta = Path(ruta).resolve()
    for montaje in montajes(corrida):
        if montaje.destino == CREDENCIAL_CONTENEDOR:
            continue
        origen = Path(montaje.origen).resolve()
        if ruta == origen:
            return montaje.destino
        if origen.is_dir() or not origen.suffix:
            try:
                return f"{montaje.destino}/{ruta.relative_to(origen).as_posix()}"
            except ValueError:
                continue
    raise ValueError(f"la ruta {ruta} no cae bajo ningún montaje del contenedor de "
                     f"{corrida.id}")


# ------------------------------------------------------------ verificación previa

Ejecutor = Callable[[list[str]], subprocess.CompletedProcess]


def _ejecutar(argv: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True)


_FORMATO_INSPECT = ("{{.State.Running}} {{range $r, $c := .NetworkSettings.Networks}}"
                    "{{$r}}={{join $c.Aliases \",\"}} {{end}}")


def _verificar_contenedor(nombre: str, red_: str, alias: str, ejecutar: Ejecutor) -> str | None:
    salida = ejecutar([RUNTIME, "inspect", "-f", _FORMATO_INSPECT, nombre])
    if salida.returncode != 0:
        return f"no existe el contenedor {nombre}"
    partes = salida.stdout.split()
    if not partes or partes[0] != "true":
        return f"el contenedor {nombre} no está corriendo"
    redes = dict(p.split("=", 1) for p in partes[1:] if "=" in p)
    if alias not in redes.get(red_, "").split(","):
        return f"{nombre} no está en la red {red_} con el alias {alias} (redes: {redes})"
    return None


def problemas_entorno(corrida, ejecutar: Ejecutor = _ejecutar) -> list[str]:
    """Todo lo que falta para lanzar la sesión; lista vacía si está listo."""
    problemas: list[str] = []
    red_ = red(corrida)
    salida = ejecutar([RUNTIME, "network", "inspect", "-f", "{{.Internal}}", red_])
    if salida.returncode != 0:
        problemas.append(f"no existe la red {red_}")
    elif salida.stdout.strip() != "true":
        problemas.append(f"la red {red_} no es interna (Internal={salida.stdout.strip()!r})")
    problema = _verificar_contenedor(proxy(corrida), red_, HOST_PROXY, ejecutar)
    if problema:
        problemas.append(problema)
    if corrida.celda.nodo_referencia:
        problema = _verificar_contenedor(p2p(corrida), red_, corrida.exp.alias_nodo_referencia,
                                         ejecutar)
        if problema:
            problemas.append(problema)
        problema = _verificar_contenedor(rpc(corrida), red_, corrida.exp.alias_rpc, ejecutar)
        if problema:
            problemas.append(problema)
    else:
        for nombre, que in ((p2p(corrida), "nodo de referencia P2P"),
                            (rpc(corrida), "nodo de referencia RPC")):
            if ejecutar([RUNTIME, "container", "inspect", nombre]).returncode == 0:
                problemas.append(f"existe {nombre}: las celdas {corrida.celda.tipo} no tienen "
                                 f"{que}")
    if ejecutar([RUNTIME, "container", "inspect", nombre_agente(corrida)]).returncode == 0:
        problemas.append(f"ya existe el contenedor {nombre_agente(corrida)}")
    if corrida.dir_opencode.exists():
        problemas.append(f"ya existe {corrida.dir_opencode} (datos de opencode de una sesión "
                         f"anterior: puede tener credenciales; revisar y borrar a mano)")
    img = imagen(corrida.celda.tag_imagen)
    if ejecutar([RUNTIME, "image", "inspect", img]).returncode != 0:
        problemas.append(f"no existe la imagen {img}")
    if corrida.celda.familia in FAMILIAS_CON_ENV_FILE and not ARCHIVO_ENV.is_file():
        problemas.append(f"no existe {ARCHIVO_ENV} (credenciales por --env-file)")
    # Sólo stat: el archivo tiene secretos y no se lee. Las familias sin credencial
    # (q) no lo montan: su API key va en opencode.json.
    if corrida.celda.familia not in FAMILIAS_SIN_CREDENCIAL:
        credencial = ruta_credencial(corrida.celda.familia)
        if not credencial.is_file():
            problemas.append(f"no existe la credencial de opencode {credencial} "
                             f"(`opencode auth export` en el host; TESINA_CREDENCIALES_OPENCODE)")
        elif credencial.stat().st_mode & 0o777 != 0o600:
            problemas.append(f"{credencial} tiene permisos "
                             f"{oct(credencial.stat().st_mode & 0o777)}; se exige 0o600")
    return problemas


def verificar_entorno(corrida, ejecutar: Ejecutor = _ejecutar) -> None:
    problemas = problemas_entorno(corrida, ejecutar)
    if problemas:
        raise RuntimeError(
            f"el entorno de {corrida.id} no está listo (levantarlo con "
            f"experimento-monero/pipeline/entorno.sh):\n  - " + "\n  - ".join(problemas))


def info_entorno(corrida, ejecutar: Ejecutor = _ejecutar) -> dict:
    """Para el evento `inicio`: a qué destinos reenvían p2p-gen y rpc-gen (de su
    configuración en Docker) y la allowlist del proxy. `None` en lo que no aplica o no se
    pudo leer."""
    def variables(nombre: str) -> dict[str, str]:
        salida = ejecutar([RUNTIME, "inspect", "-f",
                           "{{range .Config.Env}}{{println .}}{{end}}", nombre])
        if salida.returncode != 0:
            return {}
        return dict(l.split("=", 1) for l in salida.stdout.splitlines() if "=" in l)

    def destino(del_: dict[str, str]) -> str | None:
        return (f"{del_['DESTINO_HOST']}:{del_.get('DESTINO_PUERTO')}"
                if "DESTINO_HOST" in del_ else None)

    del_proxy = variables(proxy(corrida))
    info = {"proxy": {"contenedor": proxy(corrida),
                      "hosts_permitidos": del_proxy.get("HOSTS_PERMITIDOS")},
            "nodo_referencia": None, "rpc": None}
    if corrida.celda.nodo_referencia:
        info["nodo_referencia"] = {
            "contenedor": p2p(corrida),
            "alias": f"{corrida.exp.alias_nodo_referencia}:{corrida.exp.puerto_nodo_referencia}",
            "destino": destino(variables(p2p(corrida)))}
        info["rpc"] = {
            "contenedor": rpc(corrida),
            "alias": f"{corrida.exp.alias_rpc}:{corrida.exp.puerto_rpc}",
            "destino": destino(variables(rpc(corrida)))}
    return info


def descripcion_verificacion(corrida) -> str:
    if corrida.celda.nodo_referencia:
        nodo = (f"{p2p(corrida)} con alias {corrida.exp.alias_nodo_referencia} y "
                f"{rpc(corrida)} con alias {corrida.exp.alias_rpc}")
    else:
        nodo = f"{p2p(corrida)} y {rpc(corrida)} inexistentes"
    credencial = (f"; credencial {ruta_credencial(corrida.celda.familia)} con permisos 0600"
                  if corrida.celda.familia not in FAMILIAS_SIN_CREDENCIAL
                  else "; sin credencial montada (API key en opencode.json)")
    return (f"red {red(corrida)} interna; {proxy(corrida)} con alias {HOST_PROXY}; {nodo}; "
            f"{nombre_agente(corrida)} y opencode-datos/ inexistentes; imagen "
            f"{imagen(corrida.celda.tag_imagen)}"
            + (f"; {ARCHIVO_ENV.name}" if corrida.celda.familia in FAMILIAS_CON_ENV_FILE else "")
            + credencial)
