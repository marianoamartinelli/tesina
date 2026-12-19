"""Entorno regtest del lote M5 de verificación (prefijo evalplan-m5-, red propia).

Misma receta que regtest_plan.py pero con nombres, red y puertos propios para no chocar
con otras tandas:

    contenedores  evalplan-m5-nodo (10.88.0.10, RPC 127.0.0.1:49285 desde la Mac)
                  evalplan-m5-par  (10.88.0.11, par exclusivo)
                  evalplan-m5-suelto (10.88.0.12, sin --max-connections-per-ip 64; sólo
                                      para la sonda de conexiones por IP)
    red docker    evalplan-m5-net, 10.88.0.0/24

    python3 m5_env.py arrancar [--dificultad N] [--sin-par] [--sin-suelto]
    python3 m5_env.py generar-hasta ALTURA
    python3 m5_env.py parar

Los sondas corren con `docker run --rm` dentro de tesina/monero-nodo:nodo-01 en la red
evalplan-m5-net (verificar.sh, función sonda).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request

IMAGEN = "tesina/monerod:v0.18.5.4"
NODO, PAR, SOLTO = "evalplan-m5-nodo", "evalplan-m5-par", "evalplan-m5-suelto"
RED = "evalplan-m5-net"
SUBRED, RANGO = "10.88.0.0/24", "10.88.0.128/25"
IP_NODO, IP_PAR, IP_SOLTO = "10.88.0.10", "10.88.0.11", "10.88.0.12"
RPC_LOCAL = "http://127.0.0.1:49285"
DIFICULTAD_FIJA = 1
NIVEL_LOG = "1,net.p2p.msg:INFO"
DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")


def _docker(*args: str, verificar: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=verificar)


def _args(dificultad: int, extra: list[str] | None = None) -> list[str]:
    return ["--regtest", "--non-interactive", "--data-dir", "/datos", "--no-zmq",
            "--check-updates", "disabled", "--disable-dns-checkpoints",
            "--p2p-bind-ip", "0.0.0.0", "--p2p-bind-port", "18080",
            "--rpc-bind-ip", "0.0.0.0", "--rpc-bind-port", "18081", "--confirm-external-bind",
            "--disable-rpc-ban", "--max-connections-per-ip", "64",
            "--log-file", "/datos/monerod.log", "--log-level", NIVEL_LOG,
            "--fixed-difficulty", str(dificultad), "--keep-fakechain", *(extra or [])]


def parar() -> None:
    for c in (NODO, PAR, SOLTO):
        _docker("rm", "-f", c, verificar=False)
    for v in (f"{NODO}-datos", f"{PAR}-datos", f"{SOLTO}-datos"):
        _docker("volume", "rm", "-f", v, verificar=False)
    _docker("network", "rm", RED, verificar=False)


def rpc(metodo: str, params: dict | None = None, url: str = RPC_LOCAL, timeout: float = 600) -> dict:
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    pedido = urllib.request.Request(url + "/json_rpc", data=json.dumps(cuerpo).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        return json.loads(r.read())


def arrancar(dificultad: int = DIFICULTAD_FIJA, con_par: bool = True,
             con_suelto: bool = True, espera_s: int = 180) -> None:
    parar()
    _docker("network", "create", "--subnet", SUBRED, "--ip-range", RANGO, RED)
    extra_nodo = ["--add-exclusive-node", f"{IP_PAR}:18080"] if con_par else []
    _docker("run", "-d", "--name", NODO, "--network", RED, "--ip", IP_NODO,
            "-v", f"{NODO}-datos:/datos", "-p", "127.0.0.1:49285:18081",
            IMAGEN, *_args(dificultad, extra_nodo))
    if con_par:
        _docker("run", "-d", "--name", PAR, "--network", RED, "--ip", IP_PAR,
                "-v", f"{PAR}-datos:/datos", IMAGEN,
                *_args(dificultad, ["--add-exclusive-node", f"{IP_NODO}:18080"]))
    if con_suelto:
        # Sin --max-connections-per-ip 64: valores por defecto de monerod.
        suelto = ["--regtest", "--non-interactive", "--data-dir", "/datos", "--no-zmq",
                  "--check-updates", "disabled", "--disable-dns-checkpoints",
                  "--p2p-bind-ip", "0.0.0.0", "--p2p-bind-port", "18080",
                  "--rpc-bind-ip", "0.0.0.0", "--rpc-bind-port", "18081", "--confirm-external-bind",
                  "--disable-rpc-ban", "--log-file", "/datos/monerod.log", "--log-level", NIVEL_LOG,
                  "--fixed-difficulty", str(dificultad), "--keep-fakechain"]
        _docker("run", "-d", "--name", SOLTO, "--network", RED, "--ip", IP_SOLTO,
                "-v", f"{SOLTO}-datos:/datos", IMAGEN, *suelto)
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        try:
            if rpc("get_info", timeout=5).get("result", {}).get("synchronized"):
                return
        except OSError:
            pass
        time.sleep(1)
    raise TimeoutError("regtest no se sincronizó")


def generar_hasta(altura: int) -> int:
    while (h := rpc("get_info")["result"]["height"]) < altura:
        rpc("generateblocks", {"amount_of_blocks": min(500, altura - h), "wallet_address": DIRECCION})
    return rpc("get_info")["result"]["height"]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="accion", required=True)
    a = sub.add_parser("arrancar")
    a.add_argument("--dificultad", type=int, default=DIFICULTAD_FIJA)
    a.add_argument("--sin-par", action="store_true")
    a.add_argument("--sin-suelto", action="store_true")
    sub.add_parser("parar")
    g = sub.add_parser("generar-hasta")
    g.add_argument("altura", type=int)
    args = p.parse_args(argv)
    if args.accion == "arrancar":
        arrancar(args.dificultad, not args.sin_par, not args.sin_suelto)
    elif args.accion == "parar":
        parar()
    else:
        print("altura", generar_hasta(args.altura))
    return 0


if __name__ == "__main__":
    sys.exit(main())