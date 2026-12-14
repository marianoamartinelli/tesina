"""Monerod en regtest para las pruebas del nodo mínimo, con nombres, red y puertos propios
(no choca con referencia/monerod.sh --regtest, monero/regtest.py ni prueba/minired.sh).

Red docker `nodomin`, 10.48.87.0/24. Dos cadenas independientes:

    fija  dificultad fija 1      nodomin-fija-ref (.10) ↔ nodomin-fija-par (.11)
          RPC 127.0.0.1:49381; P2P desde la red docker 10.48.87.10:18080
    real  dificultad de la red   nodomin-real-ref (.20) ↔ nodomin-real-a (.21) ↔ nodomin-real-b (.22)
          RPC 127.0.0.1:49391, restringido 127.0.0.1:49399; P2P 10.48.87.20:18080

Cada monerod sólo conoce a sus vecinos (`--add-exclusive-node`); no salen a la red
principal. La cadena `real` se mina con `prueba/minero.py` (timestamps elegidos), porque
con `generateblocks` la dificultad sube sin control.
"""

from __future__ import annotations

import json
import subprocess
import time
import urllib.request

IMAGEN_MONEROD = "tesina/monerod:v0.18.5.4"
IMAGEN_NODO = "tesina/monero-nodo:nodo-01"
RED, SUBRED = "nodomin", "10.48.87.0/24"
DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")

CADENAS = {
    "fija": {"dificultad": 1, "rpc": "http://127.0.0.1:49381", "rpc_r": None,
             "nodos": [("nodomin-fija-ref", "10.48.87.10", ["49381:18081"]),
                       ("nodomin-fija-par", "10.48.87.11", [])],
             "enlaces": [(0, 1)]},
    "real": {"dificultad": 0, "rpc": "http://127.0.0.1:49391", "rpc_r": "http://127.0.0.1:49399",
             "nodos": [("nodomin-real-ref", "10.48.87.20", ["49391:18081", "49399:18089"]),
                       ("nodomin-real-a", "10.48.87.21", []),
                       ("nodomin-real-b", "10.48.87.22", [])],
             "enlaces": [(0, 1), (1, 2)]},
}


def docker(*args: str, check: bool = True, timeout: float = 120) -> str:
    p = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])}: {p.stderr.strip()}")
    return p.stdout.strip()


def hay_docker() -> bool:
    try:
        return all(subprocess.run(["docker", "image", "inspect", i], capture_output=True,
                                  timeout=30).returncode == 0 for i in (IMAGEN_MONEROD, IMAGEN_NODO))
    except (OSError, subprocess.TimeoutExpired):
        return False


def json_rpc(url: str, metodo: str, params=None, timeout: float = 60) -> dict:
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": metodo,
                         **({"params": params} if params is not None else {})}).encode()
    pedido = urllib.request.Request(url + "/json_rpc", data=cuerpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        resp = json.loads(r.read())
    if "error" in resp:
        raise RuntimeError(f"{metodo}: {resp['error']}")
    return resp["result"]


def red() -> None:
    if subprocess.run(["docker", "network", "inspect", RED], capture_output=True).returncode != 0:
        docker("network", "create", "--subnet", SUBRED, "--ip-range", "10.48.87.128/25", RED)


def arrancar(cadena: str, espera_s: float = 180) -> dict:
    """Levanta la cadena desde cero (borra lo anterior) y espera a que el primero esté
    sincronizado (sin eso monerod rechaza generateblocks y get_block_template)."""
    c = CADENAS[cadena]
    parar(cadena, red_tambien=False)
    red()
    ips = [ip for _, ip, _ in c["nodos"]]
    for i, (nombre, ip, puertos) in enumerate(c["nodos"]):
        vecinos = [ips[b if a == i else a] for a, b in c["enlaces"] if i in (a, b)]
        args = ["--regtest", "--non-interactive", "--data-dir", "/datos", "--no-zmq",
                "--check-updates", "disabled", "--disable-dns-checkpoints",
                "--p2p-bind-ip", "0.0.0.0", "--p2p-bind-port", "18080",
                "--rpc-bind-ip", "0.0.0.0", "--rpc-bind-port", "18081", "--confirm-external-bind",
                "--rpc-restricted-bind-ip", "0.0.0.0", "--rpc-restricted-bind-port", "18089",
                "--disable-rpc-ban", "--max-connections-per-ip", "64", "--keep-fakechain",
                "--fixed-difficulty", str(c["dificultad"]), "--log-level", "0"]
        for v in vecinos:
            args += ["--add-exclusive-node", f"{v}:18080"]
        publicar = [x for p in puertos for x in ("-p", f"127.0.0.1:{p}")]
        docker("run", "-d", "--name", nombre, "--network", RED, "--ip", ip, *publicar,
               IMAGEN_MONEROD, *args)
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        try:
            info = json_rpc(c["rpc"], "get_info", timeout=5)
            if info.get("synchronized") and info.get("outgoing_connections_count", 0) + \
                    info.get("incoming_connections_count", 0) > 0:
                return info
        except (OSError, RuntimeError):
            pass
        time.sleep(1)
    raise TimeoutError(f"{cadena}: monerod no se sincronizó en {espera_s} s")


def generar(cadena: str, n: int) -> list[str]:
    hechos: list[str] = []
    while len(hechos) < n:
        r = json_rpc(CADENAS[cadena]["rpc"], "generateblocks",
                     {"amount_of_blocks": min(500, n - len(hechos)), "wallet_address": DIRECCION}, timeout=600)
        hechos += r.get("blocks") or []
    return hechos


def punta(cadena: str) -> dict:
    return json_rpc(CADENAS[cadena]["rpc"], "get_last_block_header")["block_header"]


def esperar_altura(nombre_ip_rpc: str, altura: int, espera_s: float = 120) -> None:
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        try:
            if json_rpc(nombre_ip_rpc, "get_info", timeout=5)["height"] - 1 >= altura:
                return
        except (OSError, RuntimeError):
            pass
        time.sleep(1)
    raise TimeoutError(f"{nombre_ip_rpc} no llegó a {altura}")


def parar(cadena: str | None = None, red_tambien: bool = True) -> None:
    for nombre_cadena, c in CADENAS.items():
        if cadena in (None, nombre_cadena):
            for nombre, _, _ in c["nodos"]:
                docker("rm", "-f", "-v", nombre, check=False)
    if red_tambien:
        docker("network", "rm", RED, check=False)
