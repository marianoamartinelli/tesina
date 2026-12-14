"""Compara id y prueba de trabajo que calcula el nodo mínimo con los de monerod
(`get_block_header_by_height` con `fill_pow_hash`). Corre en tesina/monero-nodo con
nodo_minimo/ como cwd.

    python3 prueba/comparar_pow.py --rpc URL ALTURA [ALTURA ...]

Imprime un JSON con, por altura, si coinciden el id y el hash de PoW.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nodo import bloque, cadena  # noqa: E402


def rpc(url, metodo, params):
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": metodo, "params": params}).encode()
    pedido = urllib.request.Request(url + "/json_rpc", data=cuerpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=120) as r:
        return json.loads(r.read())["result"]


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--rpc", required=True)
    p.add_argument("alturas", type=int, nargs="+")
    a = p.parse_args(argv)
    hasher = cadena.HasherRandomX()
    salida = []
    for h in a.alturas:
        cab = rpc(a.rpc, "get_block_header_by_height", {"height": h, "fill_pow_hash": True})["block_header"]
        b = bloque.parsear(bytes.fromhex(rpc(a.rpc, "get_block", {"height": h})["blob"]))
        s = cadena.altura_semilla(h)
        clave = bytes.fromhex(rpc(a.rpc, "get_block_header_by_height", {"height": s})["block_header"]["hash"])
        pow_ = hasher(clave, b.hashing_blob()).hex()
        salida.append({"altura": h, "altura_semilla": s, "id": b.id().hex() == cab["hash"],
                       "pow": pow_ == cab["pow_hash"], "pow_nodo": pow_, "pow_monerod": cab["pow_hash"]})
    print(json.dumps(salida))


if __name__ == "__main__":
    main()
