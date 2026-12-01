"""Envoltura `docker run` de la sesión del agente, rutas host → contenedor y
verificación del entorno.

Una sola imagen (`tesina/wallet-agente:<tag>`) y una sola envoltura para las dos
familias: sólo cambian el modelo de la línea de comandos y la config de opencode.

Lo que se monta, y sólo eso:

- el repo satélite en `/repo` (rw): el workspace del agente;
- `montado/` en `/logs` (rw): el servidor MCP corre adentro y escribe ahí su JSONL;
- las tres configs de `registro/` que el agente necesita, una por una y read-only, en
  `/config` (opencode.json, sistema compuesto y, con RAG, la config del servidor);
- con RAG, `experimento-wallet/pipeline/rag` en `/rag` y el corpus en `/corpus` (ro);
- la credencial de opencode de la familia, exportada en el host con
  `opencode auth export <integración>` (`credenciales-a.json`: `claude-agent`;
  `credenciales-b.json`: `openai`), read-only en `/run/credenciales/opencode.json`; el
  comando va precedido por `con-credenciales`, que la importa sin red y ejecuta el resto
  (`contenedores/con-credenciales.sh`). La familia a recibe además
  `CLAUDE_CODE_OAUTH_TOKEN` por `--env-file`; la b no. Cada familia ve sólo lo suyo.

`registro/` como directorio no se monta: el JSONL del orquestador, el stderr, los datos
de opencode copiados al final y el `proxy.jsonl` de `entorno.sh` quedan fuera del
alcance del agente. Tampoco se montan `evaluacion/` ni `experimento-wallet/evaluacion/`.

La red `red-gen-<corrida>` es interna (sin salida): el agente alcanza el anvil por el
alias `host.docker.internal` y la API del modelo por el proxy `proxy:3128`, que filtra
por host. Red, anvil y proxy los crea `entorno.sh`; acá sólo se verifica que estén. Sin
`--add-host`: con él, `/etc/hosts` le gana al alias de red (medido el 2026-09-09).

El directorio de datos de opencode (`$XDG_DATA_HOME/opencode`: base SQLite con las
sesiones, log, snapshots y, tras `con-credenciales`, la credencial importada) cae en un
montaje propio, `<corrida>/opencode-datos/`, ni en `montado/` ni en `registro/`. Al
terminar, el orquestador copia la base a `registro/opencode.db` sin credenciales
(`nucleo.guardar_base_opencode`) y borra ese directorio.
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

HOST_ANFITRION = "host.docker.internal"
HOST_PROXY = "proxy"
NO_PROXY = "host.docker.internal,localhost,127.0.0.1"

# XDG fijos: los datos de opencode quedan en un lugar conocido para copiarlos.
XDG = {
    "XDG_CONFIG_HOME": f"{HOME_AGENTE}/.config",
    "XDG_DATA_HOME": f"{HOME_AGENTE}/.local/share",
    "XDG_STATE_HOME": f"{HOME_AGENTE}/.local/state",
    "XDG_CACHE_HOME": f"{HOME_AGENTE}/.cache",
}
DATOS_OPENCODE = f"{XDG['XDG_DATA_HOME']}/opencode"

# Variables de opencode 2.4.1 (leídas del binario; el efecto de las cuatro primeras se
# midió en el host el 2026-11-23 con claude-agent/haiku#low):
# - OPENCODE_CONFIG: la config del experimento, montada ro fuera del repo;
# - OPENCODE_DISABLE_PROJECT_CONFIG: ignora un opencode.json que aparezca en /repo;
# - OPENCODE_DISABLE_CLAUDE_CODE: no carga CLAUDE.md, skills ni reglas de ~/.claude;
# - OPENCODE_DISABLE_MODELS_FETCH: no baja el catálogo de modelos (no hay internet);
# - OPENCODE_DISABLE_AUTOUPDATE: además de `update: "disable"` en la config.
ENTORNO_OPENCODE = {
    "OPENCODE_CONFIG": CONFIG_OPENCODE,
    "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
    "OPENCODE_DISABLE_CLAUDE_CODE": "1",
    "OPENCODE_DISABLE_MODELS_FETCH": "1",
    "OPENCODE_DISABLE_AUTOUPDATE": "1",
}


def red(corrida) -> str:
    return f"red-gen-{corrida.id}"


def anvil(corrida) -> str:
    return f"anvil-gen-{corrida.id}"


def proxy(corrida) -> str:
    return f"proxy-gen-{corrida.id}"


def puente(corrida) -> str:
    """Publica el anvil en 127.0.0.1:<puerto> del host (`contenedores/puente.py`)."""
    return f"puente-gen-{corrida.id}"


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
    return f"tesina/wallet-agente:{tag}"


def url_proxy(corrida) -> str:
    return f"http://{HOST_PROXY}:{corrida.exp.puerto_proxy}"


def entorno(corrida) -> dict[str, str]:
    url = url_proxy(corrida)
    return {"HTTPS_PROXY": url, "HTTP_PROXY": url, "NO_PROXY": NO_PROXY,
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
    ms.append(Montaje(ruta_credencial(corrida.celda.familia), CREDENCIAL_CONTENEDOR, ro=True))
    return ms


def preparar_montajes(corrida) -> None:
    """Crea los directorios rw con el usuario del operador (Docker los crearía como root)."""
    for montaje in montajes(corrida):
        if not montaje.ro:
            Path(montaje.origen).mkdir(parents=True, exist_ok=True)
    corrida.dir_opencode.chmod(0o700)      # va a tener la credencial importada
    corrida.dir_registro.mkdir(parents=True, exist_ok=True)


def envolver(comando_agente: list[str], corrida) -> list[str]:
    """`docker run --rm -i …`: `-i` porque la tarea va por stdin.

    El entrypoint de la imagen es `opencode`: se anula y el comando arranca con
    `con-credenciales`, que en la familia a (sin archivo montado) sólo lo ejecuta.
    """
    flags = [RUNTIME, "run", "--rm", "-i", "--name", nombre_agente(corrida), "-w", DIR_REPO]
    if corrida.celda.familia in FAMILIAS_CON_ENV_FILE:
        flags += ["--env-file", str(ARCHIVO_ENV)]
    flags += ["--network", red(corrida)]
    for montaje in montajes(corrida):
        flags += montaje.a_flag()
    for clave, valor in entorno(corrida).items():
        flags += ["-e", f"{clave}={valor}"]
    flags += ["--entrypoint", "", imagen(corrida.celda.tag_imagen)]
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
    for nombre, alias in ((anvil(corrida), HOST_ANFITRION), (proxy(corrida), HOST_PROXY)):
        problema = _verificar_contenedor(nombre, red_, alias, ejecutar)
        if problema:
            problemas.append(problema)
    salida = ejecutar([RUNTIME, "inspect", "-f", "{{.State.Running}}", puente(corrida)])
    if salida.returncode != 0:
        problemas.append(f"no existe el contenedor {puente(corrida)}")
    elif salida.stdout.strip() != "true":
        problemas.append(f"el contenedor {puente(corrida)} no está corriendo")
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
    # Sólo stat: el archivo tiene secretos y no se lee.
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
            f"experimento-wallet/pipeline/entorno.sh):\n  - " + "\n  - ".join(problemas))


def descripcion_verificacion(corrida) -> str:
    return (f"red {red(corrida)} interna; {anvil(corrida)} corriendo en ella con alias "
            f"{HOST_ANFITRION}; {proxy(corrida)} con alias {HOST_PROXY}; "
            f"{puente(corrida)} corriendo; {nombre_agente(corrida)} y opencode-datos/ "
            f"inexistentes; imagen "
            f"{imagen(corrida.celda.tag_imagen)}"
            + (f"; {ARCHIVO_ENV.name}" if corrida.celda.familia in FAMILIAS_CON_ENV_FILE else "")
            + f"; credencial {ruta_credencial(corrida.celda.familia)} con permisos 0600")
