#!/usr/bin/env python3
"""Segunda pasada sobre las capturas RPC M5: extrae lo específico que necesita el lote
monerod-rpc (get_version, serie de get_info, tamaños de bloque de get_block_headers_range,
campos de /get_transactions y de get_block con txs). Escribe resultados/evidencia-rpc/
capturas-paso2.json."""

from __future__ import annotations

import base64
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extraer_capturas_rpc import mensajes_http, RAIZ  # noqa: E402

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                      "resultados", "evidencia-rpc", "capturas-paso2.json")


def main() -> int:
    archivos = sorted(glob.glob(os.path.join(RAIZ, "nodo-*", "registro", "rpc", "*.jsonl")))
    get_version = []
    serie_info = []          # (ts, nodo, height, tx_count, version)
    tamanos = []             # (altura, block_size, block_weight) de headers
    get_txs = []             # (ts, n_hashes, claves_respuesta, missed?, status?)
    get_block_con_txs = []   # primeras respuestas de get_block con tx_hashes no vacío
    for ruta in archivos:
        nodo = ruta.split("/monero/")[1].split("/")[0]
        req_raw = b""
        res_raw = b""
        ts0 = None
        for linea in open(ruta):
            d = json.loads(linea)
            if d.get("tipo") == "inicio":
                ts0 = d.get("ts")
            elif d.get("tipo") == "datos":
                raw = base64.b64decode(d["b64"])
                if d.get("sentido") == "al_destino":
                    req_raw += raw
                else:
                    res_raw += raw
        if not req_raw:
            continue
        reqs = mensajes_http(req_raw, None)
        resps = mensajes_http(res_raw, None) if res_raw else []
        for i, rq in enumerate(reqs):
            primera = rq["head"].split("\r\n")[0]
            try:
                cuerpo = json.loads(rq["body"])
            except Exception:
                continue
            if not isinstance(cuerpo, dict):
                continue
            metodo = cuerpo.get("method")
            params = cuerpo.get("params") if isinstance(cuerpo.get("params"), dict) else cuerpo
            resp = resps[i] if i < len(resps) else None
            if resp is None:
                continue
            try:
                datos = json.loads(resp["body"])
            except Exception:
                continue
            res = datos.get("result") if isinstance(datos, dict) else None
            if metodo == "get_version" and isinstance(res, dict):
                get_version.append({"nodo": nodo, "ts": ts0, "respuesta": res})
            if metodo == "get_info" and isinstance(res, dict):
                serie_info.append({"nodo": nodo, "ts": ts0, "height": res.get("height"),
                                   "tx_count": res.get("tx_count"),
                                   "version": res.get("version"),
                                   "tx_pool_size": res.get("tx_pool_size")})
            if metodo == "get_block_headers_range" and isinstance(res, dict):
                for h in res.get("headers", []):
                    tamanos.append((h.get("height"), h.get("block_size"),
                                    h.get("block_weight")))
            if primera.startswith("POST /get_transactions") and isinstance(datos, dict):
                hs = params.get("txs_hashes") or []
                missed = datos.get("missed_tx")
                get_txs.append({"nodo": nodo, "ts": ts0, "n_hashes": len(hs),
                                "claves": sorted(datos.keys()),
                                "status": datos.get("status"),
                                "n_txs": len(datos.get("txs", []) or []),
                                "missed": (len(missed) if isinstance(missed, list) else missed)})
            if metodo == "get_block" and isinstance(res, dict) and res.get("tx_hashes") \
                    and len(get_block_con_txs) < 3:
                get_block_con_txs.append({"nodo": nodo, "ts": ts0,
                                          "params": params,
                                          "claves": sorted(res.keys()),
                                          "n_tx_hashes": len(res["tx_hashes"]),
                                          "respuesta": res})
    datos = {
        "get_version": get_version,
        "serie_get_info": serie_info,
        "tamanos_bloques_headers_range": tamanos,
        "get_transactions": get_txs,
        "get_block_con_txs": get_block_con_txs,
    }
    out = os.path.normpath(SALIDA)
    with open(out, "w") as f:
        json.dump(datos, f, indent=1)
    print("get_version:", len(get_version), "| serie_info:", len(serie_info),
          "| tamanos:", len(tamanos), "| get_txs:", len(get_txs),
          "| get_block_con_txs:", len(get_block_con_txs))
    return 0


if __name__ == "__main__":
    sys.exit(main())