"""Ejecuta flows de Maestro (`flows/*.yaml`) con parámetros.

Cada `maestro test` es un proceso (JVM) nuevo; el estado de la app en el emulador
persiste entre flows, así que un test encadena varios (abrir, login, ir a una vista,
completar un formulario) y observa entre uno y otro con `dispositivo` y el proxy.
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from soporte import dispositivo

DIR_FLOWS = Path(__file__).resolve().parents[1] / "flows"
MAESTRO = os.environ.get("MAESTRO_BIN") or str(Path.home() / ".maestro" / "bin" / "maestro")
JAVA_HOME = os.environ.get("JAVA_HOME") or "/opt/homebrew/opt/openjdk@17"


def disponible() -> bool:
    return os.access(MAESTRO, os.X_OK)


def _entorno() -> dict:
    env = os.environ.copy()
    env["JAVA_HOME"] = JAVA_HOME
    env["PATH"] = f"{JAVA_HOME}/bin:{os.path.dirname(dispositivo.ADB)}:" + env.get("PATH", "")
    return env


class FlowFallido(AssertionError):
    pass


def correr(nombre: str, *, esperar: bool = True, timeout: int = 240, **params) -> tuple[bool, str]:
    """Corre `flows/<nombre>.yaml` con `-e K=V`. Con `esperar` (default) un flow fallido es
    AssertionError con la salida de Maestro; si no, devuelve (ok, salida)."""
    ruta = DIR_FLOWS / f"{nombre}.yaml"
    if not ruta.exists():
        raise FileNotFoundError(ruta)
    params = {"APP_ID": dispositivo.APP_ID, "METRO_URL": dispositivo.METRO_URL, **params}
    cmd = [MAESTRO, "--device", dispositivo.SERIAL, "test"]
    for clave, valor in params.items():
        cmd += ["-e", f"{clave}={valor}"]
    cmd.append(str(ruta))
    inicio = time.monotonic()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=_entorno())
    salida = (r.stdout + r.stderr).strip()
    ok = r.returncode == 0
    if not ok and esperar:
        raise FlowFallido(f"flow {nombre} falló en {time.monotonic() - inicio:.0f} s "
                          f"(params {dict((k, v) for k, v in params.items() if k != 'PASSWORD')}):\n"
                          + "\n".join(salida.splitlines()[-25:]))
    return ok, salida
