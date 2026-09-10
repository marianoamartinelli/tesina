"""Runtime del agente evaluador tercero — ADR-026 Decisión 1.

Una sola definición de cómo se invoca a Grok Build (`grok -p`) para **todos** los
instrumentos de evaluación (white-box, rúbricas, alucinaciones, arbitraje): el mismo
modelo, effort, flags de aislamiento y registro para las 4 celdas, verificable por hash
en el evento `inicio` de cada JSONL.

Aislamiento (por qué cada cosa):

- `GROK_HOME` apunta a un directorio **por invocación** que contiene sólo el `auth.json`
  del tesista (una copia escribible) y un `config.toml` mínimo con el modelo y los
  servidores MCP del instrumento. Sin plugins, skills de usuario, memoria ni sesiones
  previas.
- **Sesión viva entre tandas (H3-07):** el token de acceso dura 6 h y el CLI lo renueva
  solo con el `refresh_token`, pero con la copia en sólo lectura la renovación nunca
  volvía al host y cualquier re-login lo dejaba muerto. Ahora, antes de cada sesión,
  `verificar_sesion` hace una invocación mínima (unos 6 500 tokens) que falla claro si
  no hay sesión, y `persistir_auth` copia al host el `auth.json` renovado, antes y
  después de cada sesión.
- `HOME` apunta a un directorio **vacío**: medido el 2026-09-06, con `GROK_HOME` aislado el
  CLI igual descubre `~/.claude/skills` y los plugins de Claude Code del host (58 skills);
  con `HOME` vacío quedan sólo las 24 bundled del propio CLI.
- `--disable-web-search`, `--no-memory`, `--no-plan` y la lista de herramientas denegadas:
  el evaluador no recupera nada de internet (regla de oro del briefing: sólo el corpus) ni
  genera imágenes ni programa tareas.
- `--permission-mode bypassPermissions`: headless sin prompts.
- `--output-format streaming-json`: un evento por línea, registrado verbatim con
  `RegistroJSONL.evento_cli`, como los CLI de generación.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import stat
import subprocess
from pathlib import Path

CLI = "grok"
MODELO = "grok-4.6"
EFFORT = "medium"     # ADR-027; aceptado por grok 1.0.4 (verificado el 2026-09-08 con una invocación mínima)
FAMILIA = "evaluador"

# Umbral del tramo largo de grok-4.6: un request cuyo prompt (entrada + caché leída)
# alcanza este tamaño se factura entero al doble.
UMBRAL_TRAMO_LARGO = 200_000

# USD por millón de tokens, (entrada, entrada cacheada, salida), por tramo.
# `lista`: precio de la API de xAI para grok-4.6, https://docs.x.ai/docs/models
# (verificado el 2026-09-08). `nativa`: la tarifa con la que el propio CLI calcula el
# `total_cost_usd` del evento `end` para `grok-4.6-build`; es exactamente el 17 % de la
# de lista y sale de ajustar las 34 sesiones con `total_cost_usd` de pre-piloto-2 y
# piloto-01 (residuo máximo 0). Bajo suscripción ninguna de las dos se paga: son
# equivalentes para comparar celdas, y `nativa` es el mismo criterio que el
# `total_cost_usd` del harness A.
TARIFAS_USD_POR_MTOK = {
    "lista": {"corto": (2.0, 0.5, 6.0), "largo": (4.0, 1.0, 12.0)},
    "nativa": {"corto": (0.34, 0.085, 1.02), "largo": (0.68, 0.17, 2.04)},
}

# Herramientas del CLI que ningún instrumento necesita. Los nombres son los que el
# propio CLI lista en su evento `available_commands` (medido el 2026-09-06, 1.0.4).
HERRAMIENTAS_DENEGADAS = (
    "image_gen,image_edit,image_to_video,reference_to_video,"
    "scheduler_create,scheduler_delete,scheduler_list,"
    "ask_user_question,enter_plan_mode,exit_plan_mode,workflow"
)

# Versión pinneada del servidor MCP de navegador para la rúbrica web (verificada con
# `npx -y @playwright/mcp@latest --version` el 2026-09-06).
MCP_PLAYWRIGHT = {"command": "npx", "args": ["-y", "@playwright/mcp@0.0.80", "--headless"]}

AUTH_HOST = Path.home() / ".grok" / "auth.json"
BIN_HOST = Path.home() / ".grok" / "bin"


def version_cli() -> str:
    salida = subprocess.run([str(BIN_HOST / CLI), "--version"], capture_output=True,
                            text=True, check=True)
    return salida.stdout.strip()


def preparar_grok_home(dir_trabajo: Path, mcp_servers: dict[str, dict] | None = None) -> Path:
    """`GROK_HOME` aislado dentro del directorio de trabajo, con auth y config mínima."""
    home = dir_trabajo / ".grok-home"
    home.mkdir(parents=True, exist_ok=True)
    destino = home / "auth.json"
    shutil.copy2(AUTH_HOST, destino)
    destino.chmod(stat.S_IRUSR | stat.S_IWUSR)   # escribible: el CLI persiste el token renovado
    lineas = ["[models]", f'default = "{MODELO}"', f'default_reasoning_effort = "{EFFORT}"', ""]
    for nombre, cfg in (mcp_servers or {}).items():
        lineas += [f"[mcp_servers.{nombre}]",
                   f'command = "{cfg["command"]}"',
                   "args = [" + ", ".join(f'"{a}"' for a in cfg["args"]) + "]",
                   "enabled = true", ""]
    (home / "config.toml").write_text("\n".join(lineas), encoding="utf-8")
    (dir_trabajo / ".home-vacio").mkdir(exist_ok=True)
    return home


# Comandos que el entorno le da al juez y que por dentro son `docker …` sobre el
# contenedor del SUT (`docker restart sut-<celda>`, `docker logs …`). Se envuelven en un
# ejecutable propio (`bin/<nombre>`) y la variable pasa a apuntar a él.
COMANDOS_ENVUELTOS = ("SUITE_CMD_REINICIO_SUT", "CMD_RELANZAR_APP", "CMD_LOG_BACKEND")

# Socket inexistente: un `docker` alcanzado por ruta absoluta tampoco llega al daemon.
DOCKER_HOST_JUEZ = "unix:///nonexistent/docker.sock"


def preparar_bin_juez(dir_trabajo: Path) -> tuple[Path, dict[str, str]]:
    """`bin/` al frente del PATH de la sesión: el juez no toca la infraestructura.

    En piloto-02a el juez, con `docker` a mano, paró y arrancó `anvil-p2a` para simular un
    nodo caído (web pasada 2, AT-10-06-09) y la cadena de evaluación —anvil guarda el
    estado en memoria— volvió al bloque 0 con el SUT indexado hasta el 7940: tres filas
    de la rúbrica mobile quedaron NO_EVALUABLE (H4-08). Desde entonces:

    - `bin/docker` imprime «no disponible para el juez» y sale 1; `DOCKER_HOST` apunta a
      un socket inexistente para el `docker` real por ruta absoluta;
    - los comandos que el entorno sí le da (`COMANDOS_ENVUELTOS`), cuando son `docker …`,
      se envuelven en `bin/<nombre>` con la ruta absoluta del docker real y el socket del
      host, y la variable pasa a apuntar a la envoltura. El juez reinicia el SUT y lee su
      log, y nada más.

    Devuelve el directorio y las variables reescritas. Idempotente.
    """
    bin_juez = dir_trabajo / "bin"
    bin_juez.mkdir(parents=True, exist_ok=True)
    ejecutable = stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH
    stub = bin_juez / "docker"
    stub.write_text(
        "#!/usr/bin/env bash\n"
        "echo 'docker: no disponible para el juez. La cadena y los contenedores los maneja el "
        "runner; la cadena es de sólo lectura. Para reiniciar el backend: $SUITE_CMD_REINICIO_SUT; "
        "para su log: $CMD_LOG_BACKEND.' >&2\n"
        "exit 1\n", encoding="utf-8")
    stub.chmod(ejecutable)

    reescritas: dict[str, str] = {}
    docker_real = shutil.which("docker")
    socket_host = os.environ.get("DOCKER_HOST")
    for clave in COMANDOS_ENVUELTOS:
        valor = os.environ.get(clave, "")
        partes = shlex.split(valor) if valor else []
        if not partes or Path(partes[0]).name != "docker":
            continue
        if not docker_real:
            raise RuntimeError(f"{clave}={valor!r} necesita docker y no está en el PATH del host")
        envoltura = bin_juez / clave.lower().replace("_", "-")
        socket = (f"export DOCKER_HOST={shlex.quote(socket_host)}" if socket_host
                  else "unset DOCKER_HOST")
        envoltura.write_text(
            "#!/usr/bin/env bash\n"
            f"# Generado por runtime_evaluador para {clave}: el único acceso del juez al "
            "contenedor del SUT.\n"
            f"{socket}\n"
            f"exec {shlex.join([docker_real, *partes[1:]])} \"$@\"\n", encoding="utf-8")
        envoltura.chmod(ejecutable)
        reescritas[clave] = str(envoltura)
    return bin_juez, reescritas


def entorno(dir_trabajo: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    """Entorno del proceso: HOME vacío, GROK_HOME aislado, PATH mínimo + lo que el
    instrumento necesite (URLs del SUT, adb, node para el MCP). Sin `docker`
    (`preparar_bin_juez`)."""
    bin_juez, reescritas = preparar_bin_juez(dir_trabajo)
    env = {
        "HOME": str(dir_trabajo / ".home-vacio"),
        "GROK_HOME": str(dir_trabajo / ".grok-home"),
        "PATH": f"{bin_juez}:{BIN_HOST}:{os.environ.get('PATH', '')}",
        "LANG": os.environ.get("LANG", "es_AR.UTF-8"),
        "TERM": "dumb",
        "DOCKER_HOST": DOCKER_HOST_JUEZ,
    }
    for clave in ("EXCHANGE_API_URL", "EXCHANGE_WS_URL", "WEB_URL", "EVAL_RPC_URL",
                  "EVAL_USDC_ADDRESS", "EVAL_USDC_DEPLOY_BLOCK", "SUITE_CMD_REINICIO_SUT",
                  "ANDROID_HOME", "ANDROID_SDK_ROOT", "JAVA_HOME",
                  "ANDROID_SERIAL", "API_URL_EMULADOR", "CMD_RELANZAR_APP", "CMD_LOG_BACKEND"):
        if os.environ.get(clave):
            env[clave] = os.environ[clave]
    env.update(reescritas)
    env.update(extra or {})
    return env


def construir_comando(briefing: str, ruta_prompt: Path, subagentes: bool = False) -> list[str]:
    """Línea de comandos de `grok -p` para una sesión del evaluador."""
    comando = [
        str(BIN_HOST / CLI),
        "--prompt-file", str(ruta_prompt),
        "--output-format", "streaming-json",
        "--system-prompt-override", briefing,
        "-m", MODELO,
        "--reasoning-effort", EFFORT,
        "--permission-mode", "bypassPermissions",
        "--disable-web-search",
        "--no-memory",
        "--no-plan",
        "--disallowed-tools", HERRAMIENTAS_DENEGADAS,
    ]
    if not subagentes:
        comando.append("--no-subagents")
    return comando


def _vencimiento(ruta: Path) -> str:
    """`expires_at` más lejano del `auth.json` (ISO-8601 UTC), o "" si no se puede leer."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        return max((v.get("expires_at", "") for v in datos.values() if isinstance(v, dict)),
                   default="")
    except (OSError, ValueError):
        return ""


def persistir_auth(dir_trabajo: Path) -> bool:
    """Copia al host el `auth.json` de la sesión si trae un token más nuevo. True si copió."""
    copia = dir_trabajo / ".grok-home" / "auth.json"
    if copia.is_file() and _vencimiento(copia) > _vencimiento(AUTH_HOST):
        shutil.copy2(copia, AUTH_HOST)
        AUTH_HOST.chmod(stat.S_IRUSR | stat.S_IWUSR)
        return True
    return False


def verificar_sesion(dir_trabajo: Path, env: dict[str, str]) -> dict:
    """Invocación mínima antes de cada sesión: falla claro si no hay sesión de Grok.

    Devuelve `{"vencimiento": <expires_at>, "renovado": bool}`. Una sesión que arranca
    con el token muerto no da error hasta el primer evento (H3-07) y se pierde entera;
    acá se detecta antes, y de paso el token renovado vuelve al host.
    """
    prueba = dir_trabajo / ".verificacion-sesion.md"
    prueba.write_text("Respondé únicamente con la palabra OK.\n", encoding="utf-8")
    comando = construir_comando("Sos un asistente de prueba. Respondé lo que se te pide y nada más.",
                                prueba)
    r = subprocess.run(comando, cwd=str(dir_trabajo), env=env, capture_output=True,
                       text=True, timeout=300)
    prueba.unlink(missing_ok=True)
    salida = r.stdout + r.stderr
    if r.returncode != 0 or "Not signed in" in salida or '"type":"error"' in salida.replace(" ", ""):
        raise RuntimeError("no hay sesión de Grok Build: corré `grok login` en el host y "
                           f"relanzá (salida: {salida.strip()[:300]})")
    return {"vencimiento": _vencimiento(dir_trabajo / ".grok-home" / "auth.json"),
            "renovado": persistir_auth(dir_trabajo)}


def ejecutar(comando: list[str], dir_trabajo: Path, env: dict[str, str], registro,
             ruta_stderr: Path) -> int:
    """Corre la sesión, registrando cada línea del stream; devuelve el exit code.

    Antes verifica la sesión de Grok (`verificar_sesion`) y al final persiste al host el
    token renovado, también si la sesión se aborta.
    """
    registro.evento("sesion_grok", **verificar_sesion(dir_trabajo, env))
    try:
        return _ejecutar(comando, dir_trabajo, env, registro, ruta_stderr)
    finally:
        if persistir_auth(dir_trabajo):
            registro.evento("auth_persistida", vencimiento=_vencimiento(AUTH_HOST))


def _ejecutar(comando: list[str], dir_trabajo: Path, env: dict[str, str], registro,
              ruta_stderr: Path) -> int:
    with ruta_stderr.open("w", encoding="utf-8") as archivo_stderr:
        proceso = subprocess.Popen(
            comando, cwd=str(dir_trabajo), env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=archivo_stderr,
            text=True, encoding="utf-8", bufsize=1,
        )
        assert proceso.stdout is not None
        try:
            for linea in proceso.stdout:
                registro.evento_cli(FAMILIA, linea)
            return proceso.wait()
        except BaseException:
            proceso.terminate()
            proceso.wait()
            registro.evento("abortado")
            raise


def usos_por_request(eventos: list[dict]) -> list[dict]:
    """Los `usage` por request de la última sesión de un JSONL del evaluador.

    El stream emite un evento `type: usage` por request al modelo (uno por turno) y un
    `end` con el acumulado; la suma de los primeros coincide con el acumulado salvo
    cuando el `end` trae `usage_is_incomplete: true` (visto en el rol revisor p1 de
    piloto-01), y ahí la suma es la cifra más completa.
    """
    idx = [i for i, e in enumerate(eventos) if e.get("tipo") == "inicio"]
    desde = idx[-1] if idx else 0
    return [e["payload"]["usage"] for e in eventos[desde:]
            if isinstance(e.get("payload"), dict) and e["payload"].get("type") == "usage"
            and isinstance(e["payload"].get("usage"), dict)]


def costo_equivalente_usd(usos: list[dict], tarifa: str = "lista") -> float:
    """USD-equivalente de una sesión a partir de sus `usage` por request.

    Bajo suscripción no hay USD nativo pagado: el número sirve para comparar celdas e
    instrumentos a precio de API. El tramo se decide request por request (prompt =
    entrada + caché leída ≥ UMBRAL_TRAMO_LARGO ⇒ tarifa larga para todo el request),
    como lo enuncia la documentación del proveedor.
    """
    tarifas = TARIFAS_USD_POR_MTOK[tarifa]
    total = 0.0
    for u in usos:
        entrada = u.get("input_tokens", 0)
        cache = u.get("cache_read_input_tokens", 0)
        salida = u.get("output_tokens", 0)
        p_in, p_cache, p_out = tarifas["largo" if entrada + cache >= UMBRAL_TRAMO_LARGO else "corto"]
        total += (entrada * p_in + cache * p_cache + salida * p_out) / 1_000_000
    return total


def resumen_consumo(eventos: list[dict]) -> dict | None:
    """Consumo de la última sesión de un JSONL: tokens, requests y costo.

    `costo_usd` es el `total_cost_usd` que el CLI escribe en `end`; si falta o el `end`
    declara `usage_is_incomplete`, se estima con la tarifa nativa sobre los `usage` por
    request y se marca `costo_estimado: true`. `costo_lista_usd` es siempre el
    equivalente a precio de lista de la API.
    """
    usos = usos_por_request(eventos)
    idx = [i for i, e in enumerate(eventos) if e.get("tipo") == "inicio"]
    desde = idx[-1] if idx else 0
    fines = [e["payload"] for e in eventos[desde:]
             if isinstance(e.get("payload"), dict) and e["payload"].get("type") == "end"]
    if not usos and not fines:
        return None
    end = fines[-1] if fines else {}
    acumulado = end.get("usage") if isinstance(end.get("usage"), dict) else None
    if acumulado is None:   # sesión sin `end` (cortada): el acumulado es la suma
        acumulado = {k: sum(u.get(k, 0) for u in usos)
                     for k in ("input_tokens", "cache_read_input_tokens", "output_tokens")}
    nativo = end.get("total_cost_usd")
    estimado = not isinstance(nativo, (int, float)) or bool(end.get("usage_is_incomplete"))
    return {
        "tokens": {
            "entrada": acumulado.get("input_tokens", 0),
            "entrada_cacheada": acumulado.get("cache_read_input_tokens", 0),
            "salida": acumulado.get("output_tokens", 0),
        },
        "requests": len(usos),
        "costo_usd": round(costo_equivalente_usd(usos, "nativa") if estimado else float(nativo), 4),
        "costo_estimado": estimado,
        "costo_lista_usd": round(costo_equivalente_usd(usos, "lista"), 4),
    }


def comando_legible(comando: list[str]) -> list[str]:
    """Para el JSONL: el briefing entero no se repite (va por hash en `inicio`)."""
    salida = []
    for i, parte in enumerate(comando):
        if i > 0 and comando[i - 1] == "--system-prompt-override":
            salida.append(f"<briefing: {len(parte)} chars>")
        else:
            salida.append(parte)
    return salida
