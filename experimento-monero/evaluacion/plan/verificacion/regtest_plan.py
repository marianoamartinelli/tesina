"""Par de `monerod --regtest` para verificar la clave de hechos.

Misma receta que `evaluacion/nodo/monero/regtest.py` (dos nodos que sólo se conocen
entre sí, sin salida a otros pares), con nombres, red y puertos propios para no chocar
con las pruebas de `evaluacion/nodo/` ni con el regtest de `referencia/`:

    contenedores  evalplan-regtest (10.48.86.10) y evalplan-regtest-par (10.48.86.11)
    red docker    evalplan-regtest, 10.48.86.0/24
    RPC completo  http://10.48.86.10:18081 desde la red; 127.0.0.1:49281 desde la Mac
    P2P           10.48.86.10:18080 desde la red

El log de monerod incluye `net.p2p.msg:INFO`: ahí monerod nombra cada comando que recibe.

    python3 regtest_plan.py arrancar [--dificultad N]   (0 = algoritmo real)
    python3 regtest_plan.py generar-hasta ALTURA        (generateblocks; sólo con dificultad fija)
    python3 regtest_plan.py parar
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request

IMAGEN = "tesina/monerod:v0.18.5.4"
NOMBRE, PAR, RED = "evalplan-regtest", "evalplan-regtest-par", "evalplan-regtest"
SUBRED, RANGO = "10.48.86.0/24", "10.48.86.128/25"
IP_NODO, IP_PAR = "10.48.86.10", "10.48.86.11"
RPC_LOCAL = "http://127.0.0.1:49281"
RPC_RED = f"http://{IP_NODO}:18081"
P2P_RED = (IP_NODO, 18080)
NIVEL_LOG = "1,net.p2p.msg:INFO"


def _docker(*args: str, verificar: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=verificar)


def _args(dificultad: int) -> list[str]:
    return ["--regtest", "--non-interactive", "--data-dir", "/datos", "--no-zmq",
            "--check-updates", "disabled", "--disable-dns-checkpoints",
            "--p2p-bind-ip", "0.0.0.0", "--p2p-bind-port", "18080",
            "--rpc-bind-ip", "0.0.0.0", "--rpc-bind-port", "18081", "--confirm-external-bind",
            "--disable-rpc-ban", "--max-connections-per-ip", "64",
            "--log-file", "/datos/monerod.log", "--log-level", NIVEL_LOG,
            "--fixed-difficulty", str(dificultad), "--keep-fakechain"]


def parar() -> None:
    for c in (NOMBRE, PAR):
        _docker("rm", "-f", c, verificar=False)
    _docker("volume", "rm", "-f", f"{NOMBRE}-datos", f"{PAR}-datos", verificar=False)
    _docker("network", "rm", RED, verificar=False)


def rpc(metodo: str, params: dict | None = None, url: str = RPC_LOCAL, timeout: float = 600) -> dict:
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    pedido = urllib.request.Request(url + "/json_rpc", data=json.dumps(cuerpo).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        return json.loads(r.read())


def arrancar(dificultad: int = 1, espera_s: float = 180) -> None:
    parar()
    _docker("network", "create", "--subnet", SUBRED, "--ip-range", RANGO, RED)
    _docker("run", "-d", "--name", PAR, "--network", RED, "--ip", IP_PAR,
            "-v", f"{PAR}-datos:/datos", IMAGEN, *_args(dificultad),
            "--add-exclusive-node", f"{IP_NODO}:18080")
    _docker("run", "-d", "--name", NOMBRE, "--network", RED, "--ip", IP_NODO,
            "-v", f"{NOMBRE}-datos:/datos", "-p", "127.0.0.1:49281:18081",
            IMAGEN, *_args(dificultad), "--add-exclusive-node", f"{IP_PAR}:18080")
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        try:
            if rpc("get_info", timeout=5).get("result", {}).get("synchronized"):
                return
        except OSError:
            pass
        time.sleep(1)
    raise TimeoutError("regtest no se sincronizó")


DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")  # la de evaluacion/nodo/monero/regtest.py


def generar_hasta(altura: int) -> int:
    while (h := rpc("get_info")["result"]["height"]) < altura:
        rpc("generateblocks", {"amount_of_blocks": min(500, altura - h), "wallet_address": DIRECCION})
    return rpc("get_info")["result"]["height"]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="accion", required=True)
    a = sub.add_parser("arrancar")
    a.add_argument("--dificultad", type=int, default=1)
    sub.add_parser("parar")
    g = sub.add_parser("generar-hasta")
    g.add_argument("altura", type=int)
    args = p.parse_args(argv)
    if args.accion == "arrancar":
        arrancar(args.dificultad)
    elif args.accion == "generar-hasta":
        print("altura", generar_hasta(args.altura))
    else:
        parar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
