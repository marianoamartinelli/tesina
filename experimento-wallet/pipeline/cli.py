"""Comando y config de opencode 2 para una corrida, iguales en las dos familias salvo
el modelo efectivo (`<proveedor>/<modelo>#<esfuerzo>`).

Lo medido el 2026-11-23 con opencode 2.4.1 en el host (binario aislado de la tesina,
`--standalone`), con claude-agent/haiku#low y openai/gpt-6.2-sol#low:

- `opencode run` lee el mensaje de stdin si no recibe uno como argumento.
- Un archivo listado en `instructions` llega al modelo (haiku copió textuales reglas
  del sistema compuesto; gpt-6.2-sol se negó a copiarlas pero las resumió).
- Los permisos `deny` del agente sacan las herramientas de la lista del modelo, salvo
  `skill` (con `skills: []` y `skill.use` en `deny`, una llamada devolvió «Unable to
  load skill») y `opencode_worktree_remove` (haiku).
- `automations: false` saca `automation.*`.
- Con `codemode: false`, la herramienta MCP aparece directa como
  `corpus_consultar_corpus`, funciona con `execute` negada y cada llamada es un evento
  `tool_use` del stream con su entrada completa (`state.input`), igual que `shell`
  (`command`) y `read` (`path`).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import contenedor
import nucleo

AGENTE = "wallet"
DESCRIPCION_AGENTE = "Agente único de la corrida del experimento wallet"


def config_opencode(corrida: nucleo.Corrida) -> dict:
    """`opencode.json` de la corrida (lo lee el agente desde `/config`, read-only)."""
    c = corrida.celda
    config: dict = {
        "update": "disable",
        "share": "disabled",
        "websearch": False,
        "automations": False,
        "skills": [],
        "instructions": [contenedor.CONFIG_SISTEMA],
        "default_agent": AGENTE,
        "agents": {
            AGENTE: {
                "mode": "primary",
                "description": DESCRIPCION_AGENTE,
                "permissions": [{"action": h, "resource": "*", "effect": "deny"}
                                for h in c.herramientas_negadas],
            },
        },
        "policies": [
            {"action": "skill.use", "resource": "*", "effect": "deny"},
            {"action": "tool.use", "resource": "skill", "effect": "deny"},
        ],
    }
    if corrida.rag_config is not None:
        config["mcp"] = {"servers": {nucleo.SERVIDOR_MCP: {
            "type": "local",
            "codemode": False,
            "command": nucleo.comando_servidor_rag(corrida),
        }}}
    return config


def comando_opencode(corrida: nucleo.Corrida) -> list[str]:
    """`opencode run` headless; la tarea va por stdin.

    - `--standalone`: servidor privado, sin el servicio en segundo plano.
    - `--format json`: un evento JSON por línea.
    - `--archived`: la sesión no aparece en las listas (uso con scripts).
    - `--auto`: aprueba lo que no esté negado explícitamente; sin prompts.
    """
    return ["opencode", "run", "--standalone", "--format", "json", "--archived", "--auto",
            "-m", corrida.celda.modelo_efectivo]


def construir_comando(corrida: nucleo.Corrida) -> list[str]:
    """Comando efectivo: `opencode run …` envuelto en `docker run`."""
    return contenedor.envolver(comando_opencode(corrida), corrida)


def _json(datos: dict) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=2) + "\n"


def archivos_previos(corrida: nucleo.Corrida) -> dict[Path, str]:
    """Archivos de `registro/` que el contenedor monta en `/config`."""
    archivos = {
        corrida.ruta_config_opencode: _json(config_opencode(corrida)),
        corrida.ruta_sistema_compuesto: nucleo.sistema_compuesto(corrida.celda),
    }
    if corrida.rag_config is not None:
        archivos[corrida.ruta_config_rag] = _json(nucleo.config_servidor_rag(corrida))
    return archivos


def preparar(corrida: nucleo.Corrida) -> None:
    """Crea los directorios de la corrida y escribe los archivos previos."""
    contenedor.preparar_montajes(corrida)
    for ruta, contenido in archivos_previos(corrida).items():
        ruta.write_text(contenido, encoding="utf-8")


def version_agente(corrida: nucleo.Corrida, en_contenedor: bool = True) -> str:
    """Versión de opencode de la imagen; con `en_contenedor=False`, la de un binario
    local (`OPENCODE_LOCAL`, por defecto el aislado de la tesina), rotulada como tal."""
    import os
    if en_contenedor:
        argv = [contenedor.RUNTIME, "run", "--rm", "--network", "none", "--entrypoint", "",
                contenedor.imagen(corrida.celda.tag_imagen), "opencode", "--version"]
    else:
        argv = [os.environ.get("OPENCODE_LOCAL",
                               str(Path.home() / ".local/share/tesina-opencode2/oc2")),
                "--version"]
    try:
        salida = subprocess.run(argv, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        if en_contenedor:
            raise RuntimeError(f"no se pudo leer la versión de opencode en la imagen: {exc}")
        return f"no disponible ({exc})"
    return salida.stdout.strip()
