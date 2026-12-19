#!/usr/bin/env python3
"""Sonda en vivo del RPC restringido de referencia (lote monerod-rpc, M5).

Consultas cortas y secuenciales (una cada ~0.5 s) contra
http://100.100.126.74:18089. Guarda todo en
resultados/evidencia-rpc/sonda-vivo-20261218.json.

Cubre: bloques 2751506 / 2751210 / 2285568 / recientes, la tx excepción 6f2f…,
on_get_block_hash con params inválidos, los alias de S10-35, la cadena de alturas
consecutivas de S9-01 y los tipos de firma de bloques recientes (S10-45).
"""

from __future__ import annotations

import json
import os
import time
import urllib.request

RPC = "http://100.100.126.74:18089"
AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "resultados", "evidencia-rpc",
                      "sonda-vivo-20261218.json")
PAUSA = 0.5

ID_GENESIS = "418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3"
TX_EXCEPCION = "6f2f117cde6fbcf8d4a6ef8974fcac744726574ac38cf25d3322c996b21edd4c"


def post(ruta: str, cuerpo: dict) -> tuple[int, dict | None, str | None]:
    req = urllib.request.Request(RPC + ruta, data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read()), None
    except urllib.error.HTTPError as e:
        return e.code, None, e.read()[:300].decode("latin-1")
    except Exception as e:  # noqa: BLE001
        return None, None, f"{type(e).__name__}: {e}"


def jr(metodo: str, params: dict | list | None = None) -> tuple[int, dict | None, str | None]:
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    return post("/json_rpc", cuerpo)


def main() -> int:
    datos: dict = {"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "rpc": RPC, "llamadas": []}

    def registrar(clave: str, metodo: str, params, salida):
        status, cuerpo, err = salida
        res = cuerpo.get("result") if isinstance(cuerpo, dict) else None
        error = cuerpo.get("error") if isinstance(cuerpo, dict) else None
        entrada = {"clave": clave, "metodo": metodo, "params": params,
                   "http": status, "error": err, "resultado": res, "error_rpc": error}
        datos["llamadas"].append(entrada)
        print(f"-- {clave} ({metodo}): http={status} "
              f"{'error ' + json.dumps(error) if error else 'ok'}")
        time.sleep(PAUSA)
        return res, error

    # 1. altura actual de referencia
    res, _ = registrar("get_height", "POST /get_height", {}, post("/get_height", {}))
    punta = res["height"] if res else None

    # 2. bloques históricos del lote
    for h in (2751506, 2751210, 2285568):
        registrar(f"get_block-{h}", "get_block", {"height": h}, jr("get_block", {"height": h}))
    for h in (2751506, 2751210):
        registrar(f"header-{h}", "get_block_header_by_height", {"height": h},
                  jr("get_block_header_by_height", {"height": h}))

    # 3. tx excepción de tipo 4 (S10-08)
    registrar("get_transaction-excepcion", "get_transaction", {"hashes": [TX_EXCEPCION]},
              jr("get_transaction", {"hashes": [TX_EXCEPCION]}))

    # 4. on_get_block_hash con params inválidos (S10-39)
    registrar("on_get_block_hash-params-malo", "on_get_block_hash", {"foo": 1},
              jr("on_get_block_hash", {"foo": 1}))
    registrar("on_get_block_hash-string", "on_get_block_hash", ["abc"],
              jr("on_get_block_hash", ["abc"]))

    # 5. alias (S10-35)
    registrar("alias-getblockcount", "getblockcount", None, jr("getblockcount"))
    registrar("alias-on_getblockhash", "on_getblockhash", [0], jr("on_getblockhash", [0]))
    registrar("alias-getlastblockheader", "getlastblockheader", {}, jr("getlastblockheader", {}))
    registrar("get_last_block_header", "get_last_block_header", {},
              jr("get_last_block_header", {}))
    registrar("alias-getblockheaderbyhash", "getblockheaderbyhash", {"hash": ID_GENESIS},
              jr("getblockheaderbyhash", {"hash": ID_GENESIS}))
    registrar("alias-getblockheaderbyheight", "getblockheaderbyheight", {"height": 0},
              jr("getblockheaderbyheight", {"height": 0}))
    registrar("alias-getblockheadersrange", "getblockheadersrange",
              {"start_height": 0, "end_height": 1},
              jr("getblockheadersrange", {"start_height": 0, "end_height": 1}))
    registrar("alias-getblock", "getblock", {"height": 0}, jr("getblock", {"height": 0}))
    registrar("getblockheaderbyheight-fill_pow_hash", "getblockheaderbyheight",
              {"height": 0, "fill_pow_hash": True},
              jr("getblockheaderbyheight", {"height": 0, "fill_pow_hash": True}))

    # 6. get_short_chain_history como método RPC (extra de revisión-dudosa S5-04)
    registrar("get_short_chain_history", "get_short_chain_history", {},
              jr("get_short_chain_history", {}))

    # 7. alturas consecutivas (S9-01): cadena de prev_hash en un rango chico
    base = max(1, (punta or 3830490) - 90)
    registrar("headers-range-consecutivos", "get_block_headers_range",
              {"start_height": base, "end_height": base + 2},
              jr("get_block_headers_range",
                 {"start_height": base, "end_height": base + 2}))

    # 8. bloque reciente con txs (S10-36 campos, S6-14 hashing blob, S10-45 tipos)
    hr = max(1, (punta or 3830490) - 60)
    res, _ = registrar(f"get_block-{hr}", "get_block", {"height": hr},
                       jr("get_block", {"height": hr}))
    if res and res.get("tx_hashes"):
        hashes = res["tx_hashes"][:2]
        registrar("get_transaction-recientes", "get_transaction", {"hashes": hashes},
                  jr("get_transaction", {"hashes": hashes}))

    out = os.path.normpath(SALIDA)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(datos, f, indent=1)
    print("guardado en", out, "| llamadas:", len(datos["llamadas"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())