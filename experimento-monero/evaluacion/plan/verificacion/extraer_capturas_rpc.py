#!/usr/bin/env python3
"""Indexa las capturas RPC de las corridas M5 (nodo-*/registro/rpc/*.jsonl) y guarda
evidencia recortada de las respuestas que interesan al lote monerod-rpc.

Uso:
    extraer_capturas_rpc.py --saldir resultados/evidencia-rpc

Recorre las capturas, rearma por conexión el stream de peticiones (al_destino) y de
respuestas (al_cliente), parsea los mensajes HTTP y emite:
  - capturas-resumen.json: inventario por método (conteo, errores, alturas pedidas).
  - capturas-<tema>.json: una captura completa (o recortada) por cada interés declarado
    en INTERES (get_block por altura, get_transaction, errores, alias, etc.).
"""

from __future__ import annotations

import argparse
import base64
import glob
import json
import os
import sys
from collections import defaultdict

RAIZ = os.path.expanduser("~/Desktop/projects/tesina-runs/monero")

# Métodos cuya respuesta completa se guarda (primera ocurrencia por clave de interés).
GUARDAR_COMPLETOS = {
    "get_block", "get_transaction", "get_block_header_by_height",
    "get_block_header_by_hash", "get_block_headers_range", "get_block_template",
    "on_get_block_hash", "get_block_count", "get_info", "get_version",
    "getblockcount", "getblockheaderbyhash", "getblockheaderbyheight",
    "getblockheadersrange", "getblock", "getlastblockheader",
    "get_last_block_header", "on_getblockhash", "getblockhash",
    "get_transactions", "get_sh_chain_history", "get_short_chain_history",
    "get_fee_estimate", "get_info_json", "rpc_get_access_token",
    "get_last_block_header", "getblockheaderbyheight",
}

# Alturas de get_block cuyo resultado se guarda completo.
ALTURAS_INTERES = {0, 2285568, 2751210, 2751506}
# Hashes de get_transaction de interés.
HASHES_INTERES = {
    "6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c",
    "c88ce9783b4f11190d7b9c17a69c1c52200f9faaee8e98dd07e6811175177139",
}


def mensajes_http(stream: bytes, marcas: list[tuple]) -> list[dict]:
    """Parte un stream HTTP concatenable en mensajes {head, body}."""
    out = []
    pos = 0
    while True:
        idx = stream.find(b"\r\n\r\n", pos)
        if idx < 0:
            break
        head = stream[pos:idx]
        # El cuerpo se extiende hasta la próxima cabecera o al fin; se recorta por
        # Content-Length cuando existe.
        cl = None
        for linea in head.split(b"\r\n")[1:]:
            if linea.lower().startswith(b"content-length:"):
                cl = int(linea.split(b":")[1].strip())
        if cl is None:
            sig = stream.find(b"HTTP/1.1 ", idx + 4)
            fin = sig if sig >= 0 else len(stream)
        else:
            fin = idx + 4 + cl
        body = stream[idx + 4:fin]
        out.append({"head": head.decode("latin-1"), "body": body})
        pos = fin
        # Salta delimitadores espurios.
        while pos < len(stream) and stream[pos:pos + 2] in (b"\r\n", b"\n"):
            pos += 2
        if pos >= len(stream):
            break
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--saldir", required=True)
    ap.add_argument("--nodos", default=os.path.join(RAIZ, "nodo-*"))
    args = ap.parse_args()
    os.makedirs(args.saldir, exist_ok=True)

    archivos = sorted(glob.glob(os.path.join(args.nodos, "registro", "rpc", "*.jsonl")))
    inventario: dict[str, dict] = defaultdict(lambda: {"llamadas": 0, "errores": 0,
                                                       "alturas": set(), "ejemplo": None})
    guardados: dict[str, list] = defaultdict(list)
    errores: list[dict] = []
    rutas_rest: list[dict] = []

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
            head = rq["head"]
            primera = head.split("\r\n")[0]
            metodo, params, cuerpo = None, None, None
            if primera.startswith("POST "):
                ruta_http = primera.split(" ")[1]
                try:
                    cuerpo = json.loads(rq["body"])
                except Exception:
                    cuerpo = None
                if isinstance(cuerpo, dict) and "method" in cuerpo:
                    metodo = cuerpo["method"]
                    params = cuerpo.get("params")
                if metodo is None:
                    clave = "REST:" + ruta_http
                else:
                    clave = metodo
            else:
                clave = "OTRO:" + primera.split(" ")[0] + " " + primera.split(" ")[1]
            inv = inventario[clave]
            inv["llamadas"] += 1
            if isinstance(params, dict):
                for k in ("height", "start_height", "end_height"):
                    if k in params:
                        inv["alturas"].add(params[k])
            # emparejar respuesta por orden
            resp = resps[i] if i < len(resps) else None
            datos = None
            if resp is not None:
                try:
                    datos = json.loads(resp["body"])
                except Exception:
                    datos = {"_body_head": resp["body"][:200].decode("latin-1")}
            if isinstance(datos, dict) and "error" in datos:
                inv["errores"] += 1
                errores.append({"nodo": nodo, "archivo": os.path.basename(ruta), "ts": ts0,
                                "clave": clave, "params": _rec(params), "respuesta": datos})
            elif clave.startswith("REST:"):
                rutas_rest.append({"nodo": nodo, "archivo": os.path.basename(ruta), "ts": ts0,
                                   "clave": clave, "params": _rec(params),
                                   "status": (resp or {}).get("head", "").split("\r\n")[0],
                                   "respuesta": _rec(datos)})
            if inv["ejemplo"] is None and datos is not None:
                inv["ejemplo"] = {"archivo": os.path.basename(ruta), "ts": ts0,
                                  "params": _rec(params), "respuesta": _rec(datos, 4000)}
            # guardados de interés
            if metodo in GUARDAR_COMPLETOS and datos is not None:
                tema = None
                if metodo == "get_block" and isinstance(params, dict):
                    h = params.get("height")
                    if h in ALTURAS_INTERES:
                        tema = f"get_block-altura-{h}"
                if metodo == "get_transaction" and isinstance(params, dict):
                    hs = params.get("hashes") or params.get("txs_hashes") or []
                    if isinstance(hs, str):
                        hs = [hs]
                    if any(h in HASHES_INTERES for h in hs):
                        tema = "get_transaction-interes"
                if (metodo == "get_transactions" or clave == "REST:/get_transactions"):
                    p = params if isinstance(params, dict) else (cuerpo if isinstance(cuerpo, dict) else {})
                    hs = p.get("txs_hashes") or []
                    if isinstance(hs, str):
                        hs = [hs]
                    if len(hs) > 100:
                        tema = "get_transactions-mas-de-100"
                if tema:
                    guardados[tema].append({"nodo": nodo, "archivo": os.path.basename(ruta),
                                            "ts": ts0, "params": _rec(params, 2000),
                                            "respuesta": datos})
        if resps and len(resps) != len(reqs):
            pass  # emparejamiento imperfecto; el resumen lo refleja

    resumen = {}
    for clave, inv in sorted(inventario.items()):
        resumen[clave] = {"llamadas": inv["llamadas"], "errores": inv["errores"],
                          "alturas": sorted(inv["alturas"], key=repr)[:50],
                          "ejemplo": inv["ejemplo"]}
    with open(os.path.join(args.saldir, "capturas-resumen.json"), "w") as f:
        json.dump(resumen, f, indent=1)
    with open(os.path.join(args.saldir, "capturas-errores.json"), "w") as f:
        json.dump(errores, f, indent=1)
    with open(os.path.join(args.saldir, "capturas-rest.json"), "w") as f:
        json.dump(rutas_rest, f, indent=1)
    for tema, lst in guardados.items():
        with open(os.path.join(args.saldir, f"capturas-{tema}.json"), "w") as f:
            json.dump(lst, f, indent=1)
    print(f"archivos: {len(archivos)}; métodos: {len(inventario)}; "
          f"errores: {len(errores)}; guardados: {sorted(guardados)}")
    return 0


def _rec(x, limite=800):
    s = json.dumps(x, sort_keys=True) if not isinstance(x, str) else x
    return s if len(s) <= limite else s[:limite] + "…"


if __name__ == "__main__":
    sys.exit(main())