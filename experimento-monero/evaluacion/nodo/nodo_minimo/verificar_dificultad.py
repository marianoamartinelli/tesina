#!/usr/bin/env python3
"""Compara la dificultad que calcula el nodo mínimo (`nodo/cadena.py`) con la que informa
un monerod, altura por altura.

    python3 verificar_dificultad.py --rpc URL --desde H --hasta H

URL es la base del RPC (sirve el restringido: sólo usa get_block_headers_range, de a
1000). Para cada altura h de [desde, hasta] calcula la dificultad con los timestamps y las
dificultades acumuladas de las 735 cabeceras anteriores y la compara con `difficulty` de
la cabecera h. Imprime un resumen JSON; sale con 1 si alguna difiere. Sólo vale para
alturas con objetivo de 120 s (hard fork ≥ 2 en la red principal: altura ≥ 1009827).

Pensado para la PC con la referencia sincronizada; también corre contra regtest sin
dificultad fija (las pruebas lo hacen contra la cadena de `prueba/minero.py`).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodo.cadena import BLOQUES_DIFICULTAD, siguiente_dificultad  # noqa: E402

LOTE = 1000


def rpc(url: str, metodo: str, params: dict) -> dict:
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": metodo, "params": params}).encode()
    pedido = urllib.request.Request(url.rstrip("/") + "/json_rpc", data=cuerpo,
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=120) as r:
        resp = json.loads(r.read())
    if "error" in resp:
        raise RuntimeError(f"{metodo}: {resp['error']}")
    return resp["result"]


def ancho(c: dict, campo: str) -> int:
    if c.get("wide_" + campo):
        return int(c["wide_" + campo], 16)
    return (c.get(campo + "_top64", 0) << 64) | c[campo]


def cabeceras(url: str, desde: int, hasta: int) -> list[dict]:
    salida = []
    for h in range(desde, hasta + 1, LOTE):
        fin = min(h + LOTE - 1, hasta)
        lote = rpc(url, "get_block_headers_range", {"start_height": h, "end_height": fin})["headers"]
        if [c["height"] for c in lote] != list(range(h, fin + 1)):
            raise RuntimeError(f"get_block_headers_range {h}..{fin}: alturas inesperadas")
        salida += lote
    return salida


def verificar(cabs: list[dict], desde: int, hasta: int) -> dict:
    por_altura = {c["height"]: c for c in cabs}
    distintas, iguales = [], 0
    for h in range(desde, hasta + 1):
        anteriores = [por_altura[x] for x in range(max(1, h - BLOQUES_DIFICULTAD), h)]
        calculada = siguiente_dificultad([c["timestamp"] for c in anteriores],
                                         [ancho(c, "cumulative_difficulty") for c in anteriores])
        informada = ancho(por_altura[h], "difficulty")
        if calculada == informada:
            iguales += 1
        else:
            distintas.append({"altura": h, "calculada": str(calculada), "informada": str(informada)})
    return {"desde": desde, "hasta": hasta, "iguales": iguales, "distintas": len(distintas),
            "ejemplos": distintas[:10]}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rpc", required=True)
    p.add_argument("--desde", type=int, required=True)
    p.add_argument("--hasta", type=int, required=True)
    a = p.parse_args(argv)
    if not 1 <= a.desde <= a.hasta:
        p.error("1 ≤ desde ≤ hasta")
    r = verificar(cabeceras(a.rpc, max(1, a.desde - BLOQUES_DIFICULTAD), a.hasta), a.desde, a.hasta)
    print(json.dumps(r, indent=1))
    return 0 if r["distintas"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
