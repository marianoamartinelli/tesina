"""Par de `monerod --regtest` en Docker para las pruebas de este paquete.

Repite la receta de `referencia/monerod.sh --regtest` (dos nodos que sólo se conocen
entre sí, porque un monerod sin pares no se da por sincronizado y rechaza
`generateblocks`), con nombres, red y puertos propios para no chocar con el regtest de
la referencia:

    contenedores  evalnodo-regtest (10.48.83.10) y evalnodo-regtest-par (10.48.83.11)
    red docker    evalnodo-regtest, 10.48.83.0/24
    puertos       P2P 127.0.0.1:49080, RPC completo 127.0.0.1:49081
    volúmenes     evalnodo-regtest-datos y evalnodo-regtest-par-datos

Ninguno de los dos tiene otros pares (`--add-exclusive-node`); no salen a la red
principal. Con `--keep-fakechain`: sin esa opción, monerod en regtest borra la cadena al
arrancar (medido: rearrancar el nodo lo dejó en génesis).
"""

from __future__ import annotations

import shutil
import subprocess
import time

from .rpc import DIRECCION, ErrorRPC, json_rpc, punta  # noqa: F401 (reexportados)

IMAGEN = "tesina/monerod:v0.18.5.4"
NOMBRE = "evalnodo-regtest"
PAR = "evalnodo-regtest-par"
RED = "evalnodo-regtest"
SUBRED, RANGO = "10.48.83.0/24", "10.48.83.128/25"
IP_NODO, IP_PAR = "10.48.83.10", "10.48.83.11"
PUERTO_P2P, PUERTO_RPC = 49080, 49081
RPC = f"http://127.0.0.1:{PUERTO_RPC}"


def generar(rpc: str, n: int) -> list[str]:
    r = json_rpc(rpc, "generateblocks", {"amount_of_blocks": n, "wallet_address": DIRECCION},
                 timeout=600)
    return r.get("blocks") or []


# ---------------------------------------------------------------- Docker

def hay_docker() -> bool:
    if not shutil.which("docker"):
        return False
    r = subprocess.run(["docker", "image", "inspect", IMAGEN], capture_output=True)
    return r.returncode == 0


def _docker(*args: str, verificar: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=verificar)


def _args(dificultad: int) -> list[str]:
    return ["--regtest", "--non-interactive", "--data-dir", "/datos", "--no-zmq",
            "--check-updates", "disabled", "--disable-dns-checkpoints",
            "--p2p-bind-ip", "0.0.0.0", "--p2p-bind-port", "18080",
            "--rpc-bind-ip", "0.0.0.0", "--rpc-bind-port", "18081", "--confirm-external-bind",
            "--disable-rpc-ban", "--max-connections-per-ip", "64",
            "--log-file", "/datos/monerod.log", "--log-level", "1",
            "--fixed-difficulty", str(dificultad), "--keep-fakechain"]


def arrancar_nodo(dificultad: int = 1) -> None:
    """(Re)arranca sólo el nodo principal, conservando su volumen."""
    _docker("rm", "-f", NOMBRE, verificar=False)
    _docker("run", "-d", "--name", NOMBRE, "--network", RED, "--ip", IP_NODO,
            "-v", f"{NOMBRE}-datos:/datos",
            "-p", f"127.0.0.1:{PUERTO_P2P}:18080", "-p", f"127.0.0.1:{PUERTO_RPC}:18081",
            IMAGEN, *_args(dificultad), "--add-exclusive-node", f"{IP_PAR}:18080")


def arrancar(dificultad: int = 1, espera_s: float = 180) -> None:
    """Levanta el par desde cero (borra datos anteriores) y espera a que esté
    sincronizado."""
    parar()
    _docker("network", "create", "--subnet", SUBRED, "--ip-range", RANGO, RED)
    _docker("run", "-d", "--name", PAR, "--network", RED, "--ip", IP_PAR,
            "-v", f"{PAR}-datos:/datos", IMAGEN, *_args(dificultad),
            "--add-exclusive-node", f"{IP_NODO}:18080")
    arrancar_nodo(dificultad)
    esperar_sincronizado(espera_s)


def esperar_sincronizado(espera_s: float = 180) -> dict:
    limite = time.monotonic() + espera_s
    ultimo = None
    while time.monotonic() < limite:
        try:
            info = json_rpc(RPC, "get_info", timeout=5)
            if info.get("synchronized"):
                return info
        except (OSError, ErrorRPC) as e:
            ultimo = e
        time.sleep(1)
    raise TimeoutError(f"regtest no se sincronizó en {espera_s} s ({ultimo})")


def log(lineas: int = 400) -> str:
    r = _docker("exec", NOMBRE, "tail", "-n", str(lineas), "/datos/monerod.log", verificar=False)
    return r.stdout


def parar() -> None:
    for c in (NOMBRE, PAR):
        _docker("rm", "-f", c, verificar=False)
    _docker("volume", "rm", "-f", f"{NOMBRE}-datos", f"{PAR}-datos", verificar=False)
    _docker("network", "rm", RED, verificar=False)
