"""Envoltura en contenedor de la invocación al CLI — ADR-015.

Toda invocación de rol de las 4 celdas ocurre dentro de un contenedor, en las dos
familias, independientemente del sandbox nativo de cada CLI. Este módulo arma esa
envoltura **una sola vez**: los dos orquestadores la consumen sin parametrizar
nada propio, así que las diferencias entre A y B se reducen a la imagen y al
comando de su CLI — el resto (montajes, red, usuario, workdir) es idéntico por
construcción y verificable como tal.

Lo que el contenedor monta, y sólo eso:

- el **repo satélite** en `/repo`, read-write: es el workspace del agente;
- el **directorio de logs**, read-write: el JSONL del servidor MCP del RAG lo
  escribe un proceso que corre adentro (ver `MONTAJE_LOGS`);
- el **código del RAG** (`comun/`) y el **corpus**, read-only, sólo en celdas con
  RAG. `comun/` y no `pipeline/` entero: `config/` y `verificar_paridad.py` son
  instrumentos del experimento y el agente no los ve;
- las **credenciales** de la familia: por bind-mount read-only en B (ADR-015 Decisión 3)
  y por `--env-file` en A, que en macOS no tiene un archivo de credencial vigente que
  montar (ver `CREDENCIALES` y `ARCHIVO_ENV`);
- el **estado de sesión del CLI de B** (`$CODEX_HOME/sessions`), read-write, bajo el
  directorio de logs de la corrida (ADR-023): es el único registro de los subagentes
  que `codex exec` lanza, porque su stream `--json` no los emite (ver `ESTADO_CLI`).

`evaluacion/` NO se monta, en ninguna celda: es el holdout, y ese es el motivo por
el que ADR-015 cierra el ítem 11 de la checklist H6 — la no-exposición pasa a
sostenerla el mecanismo en vez del procedimiento (protocolo §9).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

RUNTIME = "docker"

# Tag de las imágenes, **único para las 4 celdas de una corrida**. Vive acá y no
# en la config por celda a propósito: si fuera por celda podría divergir, y dos
# celdas con toolchain distinto dejarían de ser comparables. Se fija por corrida
# y su digest efectivo se registra en el manifest (§3), con el mismo criterio que
# el pin del anvil: el tag es flotante, el digest no.
TAG = "piloto-01"

# Punto de montaje del repo satélite adentro. Coincide con el WORKDIR de
# `Dockerfile.base`: el agente ve `/repo` como su cwd, igual en las 4 celdas.
DIR_REPO = "/repo"

# Los logs se montan porque el servidor MCP del RAG corre **adentro** del
# contenedor: lo lanza el CLI como subproceso stdio, no el orquestador. Sin este
# montaje, `consulta_rag` escribiría su JSONL en el filesystem efímero del
# contenedor y se perdería al cerrar el paso — que es registro que ADR-003 exige.
DIR_LOGS = "/logs"

# Código del RAG, read-only: el servidor MCP corre adentro y necesita su propio
# fuente más `etapas.yaml`. Se montan **sólo** `comun/`, no `pipeline/` entero:
# `config/` (las 4 celdas) y `verificar_paridad.py` son instrumentos del
# experimento, no insumos del agente.
DIR_COMUN = "/pipeline/comun"

# Corpus RAG, read-only. Vive fuera de `pipeline/` (`corpus/documentos`), así que
# necesita su propio montaje: sin esto el servidor MCP levanta adentro con un
# corpus vacío.
#
# El destino **no es arbitrario**: `nucleo.cargar_rag` resuelve el corpus como
# `<etapas.yaml>.parent.parent / "../corpus/documentos"`, y con `etapas.yaml` en
# `/pipeline/comun` eso da `/corpus/documentos` —el corpus es hermano de `pipeline/`
# en el árbol del repo, de ahí el `../`—. Montarlo en otro lado obligaría a parchear
# la resolución, que es código compartido con el host.
#
# Verificado el 2026-08-23 arrancando el servidor adentro: con el destino mal alineado
# muere con `FileNotFoundError: /corpus/documentos`. El dry-run no lo detecta porque
# resuelve rutas del host.
DIR_CORPUS = "/corpus/documentos"

# Nombre por el que el agente alcanza al **host** desde adentro del contenedor
# (ADR-020). El entorno on-chain de evaluación —anvil -> 127.0.0.1:8545— corre en el
# host, y la red del contenedor es propia: sin esto, `127.0.0.1:8545` no responde
# adentro y el agente no puede ejercitar ningún camino on-chain durante la generación,
# aunque la spec le exija verificar `eth_chainId` al iniciar.
#
# Docker Desktop ya provee este nombre; el `--add-host … :host-gateway` de `envolver`
# lo hace explícito y portable, y deja la resolución idéntica en las dos familias en vez
# de depender de un default de plataforma.
HOST_ANFITRION = "host.docker.internal"

# Credenciales de suscripción, read-only (ADR-015 Decisión 3). Cada familia monta
# sólo la suya: el contenedor de A nunca ve las credenciales de B ni al revés.
#
# **A no está acá.** Medido el 2026-08-23: en macOS la credencial vigente de Claude Code
# vive en el Keychain y `~/.claude/.credentials.json` quedó con un token vencido el
# 2026-06-23, así que montarlo da `Not logged in` adentro. A se autentica por variable de
# entorno (`CLAUDE_CODE_OAUTH_TOKEN`, de `claude setup-token`), vía ARCHIVO_ENV. B sí
# conserva el bind-mount: su `auth.json` es un archivo real y vigente.
CREDENCIALES = {
    "b": (Path.home() / ".codex" / "auth.json", "/home/agente/.codex/auth.json"),
}

# Credenciales por entorno, iguales para las dos familias (`--env-file`). El archivo no
# se versiona; su plantilla es `contenedores/.env.example`. Se pasa a las dos aunque hoy
# sólo A lo necesite: un `--env-file` por familia sería una asimetría de invocación, y el
# archivo es el mismo para las 4 celdas.
ARCHIVO_ENV = Path(__file__).resolve().parent.parent / "contenedores" / ".env"

# Estado de sesión del CLI, persistido en los logs de la corrida (ADR-023). Sólo B:
# `codex exec --json` **no** emite la llamada `spawn_agent` ni ningún evento del
# subagente —sólo un `collab_tool_call` de `wait` con `receiver_thread_ids: []`—, y el
# único registro de esa actividad son los rollouts que el CLI escribe en
# `$CODEX_HOME/sessions/` (un archivo por thread, el del subagente con
# `session_meta.source.subagent.thread_spawn.parent_thread_id`). Medido el 2026-09-06
# con CLI 0.146.0 (runs/pre-piloto/hallazgos.md, H-23). En la pre-piloto ese directorio
# vivía en el contenedor efímero y se perdió con cada paso.
#
# A no está acá: su stream (`--forward-subagent-text`) ya trae los mensajes de
# subagente con `parent_tool_use_id`, que es lo que `nucleo.es_de_subagente` lee.
#
# Origen relativo al directorio de logs de la corrida; el destino tiene que ser
# **hermano** de `auth.json` bajo `CODEX_HOME` (`Dockerfile.b` crea ese directorio
# del usuario `agente`; un montaje anidado dentro de otro montaje falla en docker).
ESTADO_CLI = {
    "b": ("sesiones-codex", "/home/agente/.codex/sessions"),
}

# Variables de entorno por familia. `CODEX_HOME` apunta al montaje para que el CLI
# encuentre `auth.json` sin que le pasemos un HOME distinto: ADR-009 Decisión 5
# preserva las credenciales a propósito, y `--ignore-user-config` ya se encarga de
# ignorar la config que viva ahí.
#
# `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`: en modo `-p`, el CLI de A espera a lo sumo 600 s
# a los subagentes que sigan corriendo cuando el agente principal termina su turno, y
# después los mata y sale con 0 («Background tasks still running after 600s; terminating»,
# stderr de 2.1.241). Medido en piloto-02a (2026-09-08 22:32): tres subagentes cortados a
# mitad de alcance, etapa cerrada sin índice de revisión ni README. Con 0 espera sin
# tope, que es lo que ADR-027 D1 presupone (el orquestador verifica y commitea lo que
# devuelve cada subagente). B no tiene equivalente: `codex exec` espera a sus threads.
ENTORNO = {
    "a": {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0"},
    "b": {"CODEX_HOME": "/home/agente/.codex"},
}


@dataclass(frozen=True)
class Montaje:
    """Un bind-mount. `ro=True` es read-only."""

    origen: Path
    destino: str
    ro: bool

    def a_flag(self) -> list[str]:
        modo = "ro" if self.ro else "rw"
        return ["-v", f"{self.origen}:{self.destino}:{modo}"]


def imagen(familia: str, tag: str = TAG) -> str:
    """Nombre de la imagen de una familia. `Dockerfile.a` / `Dockerfile.b`."""
    if familia not in ("a", "b"):
        raise ValueError(f"familia desconocida: {familia!r}")
    return f"tesina/agente-{familia}:{tag}"


def montajes(corrida, familia: str) -> list[Montaje]:
    """Montajes de una invocación, en orden estable.

    Idénticos entre familias salvo el archivo de credenciales, que es el único
    que no puede serlo. El corpus entra sólo si la celda tiene RAG: montarlo en
    las celdas sin RAG pondría el corpus al alcance de un agente que no debe
    tenerlo, que es exactamente el factor que el 2×2 manipula.
    """
    dir_comun = Path(__file__).resolve().parent
    ms = [
        Montaje(corrida.ruta_repo, DIR_REPO, ro=False),
        Montaje(corrida.ruta_log.parent, DIR_LOGS, ro=False),
    ]
    if corrida.rag_config is not None:
        ms.append(Montaje(dir_comun, DIR_COMUN, ro=True))
        ms.append(Montaje(corrida.rag_config.ruta_corpus, DIR_CORPUS, ro=True))
    if familia in CREDENCIALES:
        origen, destino = CREDENCIALES[familia]
        ms.append(Montaje(origen, destino, ro=True))
    if familia in ESTADO_CLI:
        subdir, destino = ESTADO_CLI[familia]
        ms.append(Montaje(corrida.ruta_log.parent / subdir, destino, ro=False))
    return ms


def preparar_montajes(corrida, familia: str) -> None:
    """Crea en el host los orígenes read-write que todavía no existan.

    Docker crea un origen faltante por su cuenta, pero como `root` y sin aviso; acá
    se crea antes, con el usuario del orquestador, para que el CLI pueda escribir
    (el motivo es el mismo de H-03). Idempotente; se llama por paso.
    """
    for montaje in montajes(corrida, familia):
        if not montaje.ro:
            Path(montaje.origen).mkdir(parents=True, exist_ok=True)


def envolver(comando_cli: list[str], corrida, familia: str,
             tag: str = TAG) -> list[str]:
    """`docker run …` que ejecuta `comando_cli` adentro del contenedor.

    - `--rm`: el contenedor es descartable; lo que persiste son los montajes.
    - `-i`: el prompt del paso sigue yendo por stdin (`nucleo.ejecutar_paso`).
    - `--network host` **no** se usa: red del contenedor, abierta pero propia.
      ADR-015 Decisión 4 deja la red abierta en la piloto —la necesitan
      `npm install` y `expo export`— y la piloto registra qué hosts se tocan.
    - `--env-file`: credenciales por entorno; el mismo archivo para las 4 celdas.
    - `--add-host`: hace resoluble `HOST_ANFITRION` desde adentro, para que el agente
      pueda hablar con el nodo JSON-RPC que corre en el host (ADR-020). No es un
      permiso del contenedor —no afloja seccomp ni agrega capabilities—, y va en las
      dos familias por igual.
    - `--entrypoint ""`: la imagen trae el CLI como entrypoint para uso manual,
      pero acá el comando completo lo arma el orquestador, que es quien conoce
      los flags de ADR-008/009/010.
    """
    flags: list[str] = [RUNTIME, "run", "--rm", "-i", "-w", DIR_REPO,
                        "--env-file", str(ARCHIVO_ENV),
                        "--add-host", f"{HOST_ANFITRION}:host-gateway"]
    for montaje in montajes(corrida, familia):
        flags += montaje.a_flag()
    for clave, valor in sorted(ENTORNO[familia].items()):
        flags += ["-e", f"{clave}={valor}"]
    flags += ["--entrypoint", "", imagen(familia, tag)]
    return flags + comando_cli


def traducir(ruta: Path | str, corrida) -> str:
    """Ruta del host → ruta equivalente adentro del contenedor.

    Necesaria porque el orquestador corre en el host y arma rutas del host, pero
    el comando se ejecuta adentro. Sin esto, `-C /Users/.../repo-satelite` o el
    `--log` del servidor MCP apuntarían a rutas que adentro no existen.
    """
    ruta = Path(ruta).resolve()
    dir_comun = Path(__file__).resolve().parent
    destinos = [(corrida.ruta_repo.resolve(), DIR_REPO),
                (corrida.ruta_log.parent.resolve(), DIR_LOGS),
                (dir_comun, DIR_COMUN)]
    if corrida.rag_config is not None:
        destinos.append((corrida.rag_config.ruta_corpus.resolve(), DIR_CORPUS))
    for origen, destino in destinos:
        try:
            relativa = ruta.relative_to(origen)
        except ValueError:
            continue
        return destino if str(relativa) == "." else f"{destino}/{relativa}"
    raise ValueError(
        f"la ruta {ruta} no cae bajo ningún montaje del contenedor: agregarla a "
        f"`montajes` o no pasarla al CLI (ADR-015 Decisión 5: el holdout no se monta)"
    )
