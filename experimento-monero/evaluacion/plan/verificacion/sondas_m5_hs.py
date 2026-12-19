#!/usr/bin/env python3
"""Sondas de handshake del lote M5: top_version y tipos de node_data.

Corre dentro de tesina/monero-nodo:nodo-01 en la red evalplan-m5-net; escribe
m5-handshake.json. Cubre S3-02 (rpc_port u16 / rpc_credits_per_hash u32), S3-07
(regla general de top_version) y S3-09 (omisión de top_version a baja altura).

    docker run --rm --name evalplan-m5-sonda-hs --network evalplan-m5-net \
      -v <EVAL>:/ev:ro -v <plan>/resultados/evidencia-regtest:/salida \
      -e EVAL_NODO=/ev/nodo -w /ev/plan/verificacion --entrypoint python3 \
      tesina/monero-nodo:nodo-01 sondas_m5_hs.py --salida /salida
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import struct
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from sondas_m5_levin import (FIRMA, Sonda, marco, resumen_marco,  # noqa: E402
                             handshake_body, sync)

from monero import comandos, epee  # noqa: E402


async def handshake_crudo(s: Sonda, nodo: dict, sync_: dict) -> dict:
    await s.enviar(marco(1001, epee.codificar({"node_data": nodo,
                                               "payload_data": sync_})))
    ms = await s.esperar_marcos(1, 8)
    if ms and ms[0][:8] == FIRMA:
        return {"respuesta": resumen_marco(ms[0]), "cerrada_en": s.cerrada_en}
    return {"respuesta": None, "cerrada_en": s.cerrada_en, "t": s.t()}


async def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    res: dict = {"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    top_id = bytes.fromhex(os.environ.get("M5_TOP_ID", "0" * 64))

    # ---- S3-07: top_version contra la versión ideal de current_height−1
    # En regtest la versión de punta es 16 (ideal(220) = 16 ≥ 6 ⇒ la verificación aplica)
    res["top_version_altura_221"] = {}
    for tv in (0, 15, 16, 17, None):
        s = await Sonda.abrir()
        sync_ = sync(221, 16, top_id)
        if tv is None:
            sync_ = {k: v for k, v in sync_.items() if k != "top_version"}  # omitido
        elif tv != 16:
            sync_ = dict(sync_, top_version=epee.u8(tv))
        r = await handshake_crudo(s, comandos.basic_node_data(peer_id=0x5EED0000 + (tv or 0)),
                                  sync_)
        await asyncio.sleep(1)
        res["top_version_altura_221"][str(tv)] = {
            "codigo": (r["respuesta"] or {}).get("codigo"),
            "cerrada_en": r.get("cerrada_en"), "t": r.get("t")}
        await s.cerrar()

    # ---- S3-09: omisión de top_version a baja altura (ideal(0) = 1 < 6 ⇒ sin verificación)
    res["top_version_omitido_altura_1"] = {}
    for ch, tv in ((1, None), (1, 0), (1, 16)):
        s = await Sonda.abrir()
        sync_ = sync(ch, 16, top_id)
        if tv is None:
            sync_ = {k: v for k, v in sync_.items() if k != "top_version"}
        elif tv != 16:
            sync_ = dict(sync_, top_version=epee.u8(tv))
        r = await handshake_crudo(s, comandos.basic_node_data(peer_id=0x5EED00F0), sync_)
        await asyncio.sleep(1)
        res["top_version_omitido_altura_1"][f"ch{ch}_tv{tv}"] = {
            "codigo": (r["respuesta"] or {}).get("codigo"),
            "cerrada_en": r.get("cerrada_en"), "t": r.get("t")}
        await s.cerrar()

    # ---- S3-02: tipos de rpc_port (u16) y rpc_credits_per_hash (u32) en node_data
    res["tipos_node_data"] = {}

    async def caso_tipos(nombre: str, rpc_port, rpc_credits) -> None:
        s = await Sonda.abrir()
        nodo = {"network_id": bytes(comandos.NETWORK_ID_MAINNET),
                "my_port": epee.u32(0),
                "peer_id": epee.u64(0x5EED0123),
                "support_flags": epee.u32(1)}
        if rpc_port is not None:
            nodo["rpc_port"] = rpc_port
        if rpc_credits is not None:
            nodo["rpc_credits_per_hash"] = rpc_credits
        r = await handshake_crudo(s, nodo, sync(221, 16, top_id))
        await asyncio.sleep(1)
        res["tipos_node_data"][nombre] = {
            "codigo": (r["respuesta"] or {}).get("codigo"),
            "cerrada_en": r.get("cerrada_en"), "t": r.get("t")}
        await s.cerrar()

    await caso_tipos("rpc_port_u16_1234_rpc_credits_u32_5678",
                     epee.u16(1234), epee.u32(5678))
    await caso_tipos("rpc_port_u32_1234", epee.u32(1234), None)   # tipo equivocado
    await caso_tipos("rpc_port_u8_1234?", epee.u8(200), None)     # tipo equivocado
    await caso_tipos("rpc_credits_u16", None, epee.u16(5678))     # tipo equivocado
    await caso_tipos("ambos_omitidos", None, None)

    ruta = a.salida / "m5-handshake.json"
    ruta.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print("escrito", ruta)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))