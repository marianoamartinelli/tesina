#!/usr/bin/env python3
"""Cierra en la PC los hechos de la clave que sólo existen en la red principal. Corre
contra el monerod de referencia (nunca contra nodos públicos), dentro de
tesina/monero-nodo con `--network host`; ver README.md, «Pendientes de la red principal».

    mainnet.py handshake --par 127.0.0.1:18080 [--rpc-completo http://127.0.0.1:18081]
        Handshake con el network_id de la red principal; imprime node_data y
        payload_data de la respuesta, y cada entrada de local_peerlist_new con m_ip leído
        little-endian y big-endian. Con --rpc-completo, marca cuál de las dos lecturas está
        en /get_peer_list del nodo.
    mainnet.py bloques --rpc http://127.0.0.1:18089 --alturas H [H ...]
        Para cada altura: id calculado desde el blob (bloque.py, con la excepción del
        bloque 202612) y por la regla general vs. id del RPC, cantidad de transacciones,
        versión mayor y menor.
    mainnet.py dificultad-acumulada --rpc http://127.0.0.1:18089
        wide_cumulative_difficulty de get_info y si supera 2^64.

La dificultad se verifica con dificultad.py (mismo algoritmo que en regtest):

    dificultad.py --rpc http://127.0.0.1:18089 --desde PUNTA-1000 --hasta PUNTA \\
        --csv dificultad-mainnet.csv --json dificultad-mainnet.json
"""

from __future__ import annotations

import argparse
import asyncio
import ipaddress
import json
import os
import sys

os.environ.setdefault("RPC_REGTEST", "http://127.0.0.1:18089")
from comun import Conexion, bloque, comandos, epee, tipado_a_json  # noqa: E402
import comun  # noqa: E402


def _ip(n: int, orden: str) -> str:
    return str(ipaddress.IPv4Address(n.to_bytes(4, orden)))


async def handshake(par: str, rpc_completo: str | None) -> dict:
    host, _, puerto = par.rpartition(":")
    c = await Conexion().abrir(host, int(puerto))
    r = await c.handshake(nodo=comandos.basic_node_data(comandos.NETWORK_ID_MAINNET, c.peer_id))
    if r is None:
        await c.cerrar()
        return {"respuesta": False, "corta": c.cerrada_en is not None}
    d = epee.decodificar(r.cuerpo, tipado=True)
    plano = epee.decodificar(r.cuerpo)
    conocidas: set[str] = set()
    if rpc_completo:
        lista = comun._post(rpc_completo.rstrip("/") + "/get_peer_list", {}, 60)
        for grupo in ("white_list", "gray_list"):
            conocidas |= {p.get("host") for p in lista.get(grupo, [])}
    pares = []
    for p in plano.get("local_peerlist_new", []):
        a = p.get("adr", {}).get("addr", {})
        e = {"adr.type": p.get("adr", {}).get("type"), "m_port": a.get("m_port"),
             "otros_campos": sorted(k for k in p if k != "adr")}
        if "m_ip" in a:
            le, be = _ip(a["m_ip"], "little"), _ip(a["m_ip"], "big")
            e.update({"m_ip": a["m_ip"], "little_endian": le, "big_endian": be})
            if rpc_completo:
                e.update({"le_en_get_peer_list": le in conocidas, "be_en_get_peer_list": be in conocidas})
        pares.append(e)
    await c.cerrar()
    return {"respuesta": True, "encabezado": r.crudo[:33].hex(),
            "node_data": tipado_a_json(d["node_data"]), "payload_data": tipado_a_json(d["payload_data"]),
            "tipos_entrada_local_peerlist_new": tipado_a_json(d["local_peerlist_new"].valor[0])
            if "local_peerlist_new" in d and d["local_peerlist_new"].valor else None,
            "local_peerlist_new": pares}


def bloques(alturas: list[int]) -> list[dict]:
    salida = []
    for h in alturas:
        r = comun.rpc("get_block", {"height": h})
        b = bloque.parsear(bytes.fromhex(r["blob"]))
        hb = b.hashing_blob()
        general = bloque.keccak(bloque.codificar_varint(len(hb)) + hb).hex()
        salida.append({"altura": h, "id_rpc": r["block_header"]["hash"], "id_calculado": b.id().hex(),
                       "coincide": b.id().hex() == r["block_header"]["hash"],
                       "id_regla_general": general,
                       "regla_general_coincide": general == r["block_header"]["hash"],
                       "txs": len(b.tx_hashes), "major_minor": [b.major, b.minor]})
    return salida


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="accion", required=True)
    h = sub.add_parser("handshake")
    h.add_argument("--par", required=True)
    h.add_argument("--rpc-completo")
    b = sub.add_parser("bloques")
    b.add_argument("--rpc", required=True)
    b.add_argument("--alturas", type=int, nargs="+", required=True)
    d = sub.add_parser("dificultad-acumulada")
    d.add_argument("--rpc", required=True)
    a = p.parse_args()
    if a.accion == "handshake":
        res = asyncio.run(handshake(a.par, a.rpc_completo))
    else:
        comun.RPC = a.rpc
        if a.accion == "bloques":
            res = bloques(a.alturas)
        else:
            w = comun.rpc("get_info")["wide_cumulative_difficulty"]
            v = int(w, 16)
            res = {"wide_cumulative_difficulty": w, "supera_2_64": v >= 2**64,
                   "top64": v >> 64, "bajos64": v & (2**64 - 1)}
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
