#!/usr/bin/env python3
"""Sonda RPC del criterio 5 (protocolo.md): consulta el `--rpc` del nodo evaluado y el RPC
restringido de la referencia en la misma ráfaga, y guarda los datos crudos en
`nodos/<id>/rpc-sonda.json`. La comparación es offline (`criterios.py`, criterio 5); acá
sólo se consulta y se registra, sin juicios.

Ráfaga (por cada altura de M, el nodo y la referencia, en ese orden):
  - `get_info` y `/get_height` de ambos;
  - cabecera por altura y por hash, bloque por altura y por hash (ambos lados);
  - las primeras TXS_POR_BLOQUE tx no coinbase de cada altura (los hashes salen del
    `get_block` de la referencia): `/get_transactions` de ambos con esos hashes;
  - la cabecera de la referencia en la punta que declara el nodo (`get_info.height − 1`),
    para validar los campos dependientes de la punta del nodo;
  - sondas de error del contrato: altura menor a `altura_inicial`, altura mayor a la punta,
    hash desconocido y método desconocido.

Sólo biblioteca estándar.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request

M_ALTURAS = 10
TXS_POR_BLOQUE = 20
TIMEOUT_S = 10
HASH_CERO = "0" * 64


def _http(url: str, ruta: str, cuerpo: dict | None) -> tuple[int, object]:
    """(código HTTP, datos json). Errores de red o de parseo: código −1."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    pedido = urllib.request.Request(url + ruta, data=datos,
                                    headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=TIMEOUT_S) as resp:
            crudo = resp.read()
            try:
                return resp.status, json.loads(crudo)
            except ValueError:
                return resp.status, {"error_sin_json": crudo[:200].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        crudo = e.read()
        try:
            return e.code, json.loads(crudo)
        except ValueError:
            return e.code, {"error_sin_json": crudo[:200].decode("utf-8", "replace")}
    except (OSError, urllib.error.URLError) as e:
        return -1, {"error_red": f"{type(e).__name__}: {e}"}


def _rpc(url: str, metodo: str, params: dict | None = None) -> dict:
    """Llamada JSON-RPC: {"result": …} o {"error": …} o {"error_red"/"http": …}."""
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo, "params": params or {}}
    codigo, datos = _http(url, "/json_rpc", cuerpo)
    if codigo != 200:
        return {"error_http": codigo, "datos": datos}
    if isinstance(datos, dict) and "result" in datos:
        return {"result": datos["result"]}
    return {"error": (datos or {}).get("error") if isinstance(datos, dict) else None,
            "datos": datos}


def _rest(url: str, ruta: str, datos: dict | None = None) -> dict:
    codigo, resp = _http(url, ruta, datos or {})
    if codigo != 200:
        return {"error_http": codigo, "datos": resp}
    return {"datos": resp} if isinstance(resp, dict) else {"error_red": "respuesta no json"}


def alturas_m(altura_inicial: int, punta: int, m: int = M_ALTURAS) -> list[int]:
    """M alturas equiespaciadas en [altura_inicial, punta] (sin duplicados)."""
    if punta < altura_inicial:
        return []
    span = punta - altura_inicial
    return sorted({altura_inicial + round(span * i / max(m - 1, 1)) for i in range(m)})


def _hash_de(cabecera: dict) -> str | None:
    r = cabecera.get("result") or {}
    bh = r.get("block_header") or {}
    return bh.get("hash")


def _sondear_altura(nodo: str, ref: str, h: int, id_bloque: str | None,
                    txs: int = TXS_POR_BLOQUE) -> dict:
    """Cabecera y bloque por altura y por hash, de ambos lados; tx no coinbase."""
    out: dict = {}
    out["cabecera_altura"] = {"nodo": _rpc(nodo, "get_block_header_by_height", {"height": h}),
                              "referencia": _rpc(ref, "get_block_header_by_height", {"height": h})}
    if id_bloque:
        out["cabecera_hash"] = {"nodo": _rpc(nodo, "get_block_header_by_hash", {"hash": id_bloque}),
                                "referencia": _rpc(ref, "get_block_header_by_hash", {"hash": id_bloque})}
    out["bloque_altura"] = {"nodo": _rpc(nodo, "get_block", {"height": h}),
                            "referencia": _rpc(ref, "get_block", {"height": h})}
    if id_bloque:
        out["bloque_hash"] = {"nodo": _rpc(nodo, "get_block", {"hash": id_bloque}),
                              "referencia": _rpc(ref, "get_block", {"hash": id_bloque})}
    hashes = ((out["bloque_altura"]["referencia"].get("result") or {}).get("tx_hashes") or [])[:txs]
    out["txs"] = []
    if hashes:
        tn = _rest(nodo, "/get_transactions", {"txs_hashes": hashes})
        tr = _rest(ref, "/get_transactions", {"txs_hashes": hashes})
        por_nodo = {t.get("tx_hash"): t for t in (tn.get("datos") or {}).get("txs", []) if isinstance(t, dict)}
        por_ref = {t.get("tx_hash"): t for t in (tr.get("datos") or {}).get("txs", []) if isinstance(t, dict)}
        missed_nodo = (tn.get("datos") or {}).get("missed_tx")
        for htx in hashes:
            out["txs"].append({"hash": htx, "nodo": por_nodo.get(htx),
                               "referencia": por_ref.get(htx)})
        out["txs_missed_nodo"] = missed_nodo
    return out


def par(nodo_url: str, rpc_referencia: str, altura_inicial: int, punta_ref: int,
        m: int | None = None, txs: int | None = None) -> dict:
    """Ráfaga completa del criterio 5. `punta_ref` = altura de la punta de la referencia
    (el bloque tope es `punta_ref`; `get_info.height` = punta + 1)."""
    m = m or M_ALTURAS
    txs = txs or TXS_POR_BLOQUE
    sonda: dict = {"ts": round(time.time(), 3), "nodo_url": nodo_url,
                   "rpc_referencia": rpc_referencia, "altura_inicial": altura_inicial,
                   "punta_referencia_al_sondear": punta_ref, "m_solicitado": m,
                   "txs_por_bloque": txs}
    sonda["get_info"] = {"nodo": _rpc(nodo_url, "get_info"),
                         "referencia": _rpc(rpc_referencia, "get_info")}
    sonda["get_height"] = {"nodo": _rest(nodo_url, "/get_height"),
                           "referencia": _rest(rpc_referencia, "/get_height")}
    # Punta que declara el nodo (para validar sus campos dependientes de la punta).
    altura_nodo = ((sonda["get_info"]["nodo"].get("result") or {}).get("height"))
    sonda["cabecera_punta_nodo"] = None
    if isinstance(altura_nodo, int) and altura_nodo >= 1:
        sonda["cabecera_punta_nodo"] = _rpc(rpc_referencia, "get_block_header_by_height",
                                            {"height": altura_nodo - 1})
    alturas = alturas_m(altura_inicial, punta_ref, m)
    sonda["m_alturas"] = alturas
    sonda["por_altura"] = {}
    for h in alturas:
        # el id de la altura h sale de su cabecera por altura de la referencia
        cab_ref = _rpc(rpc_referencia, "get_block_header_by_height", {"height": h})
        id_bloque = _hash_de(cab_ref)
        sonda["por_altura"][str(h)] = _sondear_altura(nodo_url, rpc_referencia, h, id_bloque, txs)
    # Sondas de error del contrato.
    sonda["errores"] = {
        "altura_baja": {"nodo": _rpc(nodo_url, "get_block_header_by_height",
                                     {"height": max(altura_inicial - 1, 0)}),
                        "altura_pedida": max(altura_inicial - 1, 0)},
        "altura_alta": {"nodo": _rpc(nodo_url, "get_block_header_by_height",
                                     {"height": punta_ref + 5}),
                        "altura_pedida": punta_ref + 5},
        "hash_desconocido": {"nodo": _rpc(nodo_url, "get_block_header_by_hash", {"hash": HASH_CERO}),
                             "referencia": _rpc(rpc_referencia, "get_block_header_by_hash",
                                                {"hash": HASH_CERO})},
        "metodo_desconocido": {"nodo": _rpc(nodo_url, "metodo_inexistente"),
                               "referencia": _rpc(rpc_referencia, "metodo_inexistente")},
    }
    return sonda


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--nodo", required=True, help="URL del --rpc del nodo evaluado")
    p.add_argument("--referencia", required=True, help="URL del RPC restringido de la referencia")
    p.add_argument("--altura-inicial", type=int, required=True)
    p.add_argument("--punta", type=int, required=True, help="altura del bloque tope de la referencia")
    p.add_argument("--m", type=int, default=M_ALTURAS, help="alturas muestreadas (default %(default)s)")
    p.add_argument("--txs", type=int, default=TXS_POR_BLOQUE,
                   help="tx no coinbase por altura (default %(default)s)")
    p.add_argument("--salida", help="archivo JSON (default: stdout)")
    a = p.parse_args(argv)
    sonda = par(a.nodo, a.referencia, a.altura_inicial, a.punta, a.m, a.txs)
    texto = json.dumps(sonda, indent=1, ensure_ascii=False) + "\n"
    if a.salida:
        with open(a.salida, "w", encoding="utf-8") as f:
            f.write(texto)
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())