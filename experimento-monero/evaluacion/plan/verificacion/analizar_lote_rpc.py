#!/usr/bin/env python3
"""Analiza la evidencia del lote monerod-rpc (capturas M5 + sonda en vivo) y escribe
resultados/evidencia-rpc/analisis-lote-rpc.json con cada dato comprobado del lote:
génesis, bloques 2751506 / 2751210 / 2285568 / recientes, alias, errores, tamaños,
tx_count, tipos de firma y fórmulas derivadas. No consulta la red."""

from __future__ import annotations

import json
import os
import statistics
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "..", "nodo"))
from monero import bloque  # noqa: E402

EV = os.path.join(AQUI, "..", "resultados", "evidencia-rpc")

COINBASE_GENESIS_HEX = (
    "013c01ff0001ffffffffffff03029b2e4c0281c0b02e7c53291a94d1d0cbff8883f8024f51"
    "42ee494ffbbd08807121017767aafcde9be00dcfd098715ebcf7f410daebc582fda69d24a28"
    "e9d0bc890d1")
B_EJEMPLO_HEX = ("0e0ed286da8006ecdc1aab3033cf1716c52f13f9d8ae0051615a2453643de94643b55"
                 "0d543becd00000000d130d22cf308b308498bbc16e2e955e7dbd691e6a8fab805f98"
                 "ad82e6faa8bcc06")
ID_GENESIS = "418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3"


def varint(b: bytes, pos: int) -> tuple[int, int]:
    return bloque.leer_varint(b, pos)


def parsear_tx_v2(blob: bytes) -> dict:
    """Prefijo + byte de tipo RingCT de una tx v2 (para leer el rct_type)."""
    c = bloque._Cursor(blob, 0)
    version = c.varint()
    unlock = c.varint()
    out = {"version": version, "unlock_time": unlock}
    if version != 2:
        out["error"] = "no es v2"
        return out
    n_in = c.varint()
    vins = []
    for _ in range(n_in):
        tag = c.u8()
        entrada = {"tag": tag}
        if tag == 0xFF:
            entrada["gen"] = c.varint()
        elif tag == 0x02:
            amount = c.varint()
            n_off = c.varint()
            offs = [c.varint() for _ in range(n_off)]
            k_image = c.tomar(32).hex()
            entrada.update({"amount": amount, "n_offsets": n_off,
                            "offsets": offs, "k_image": k_image})
        else:
            out["error"] = f"tag vin desconocido {tag:#x}"
            return out
        vins.append(entrada)
    n_out = c.varint()
    vouts = []
    for _ in range(n_out):
        amount = c.varint()
        tag = c.u8()
        key = c.tomar(32).hex()
        vt = c.u8() if tag == 0x03 else None
        vouts.append({"amount": amount, "tag": tag, "key": key, "view_tag": vt})
    extra_len = c.varint()
    extra = list(c.tomar(extra_len))
    rct_type = c.u8()
    out.update({"n_vins": n_in, "vins": vins, "n_vouts": n_out, "vouts": vouts,
                "extra": extra, "rct_type": rct_type})
    if rct_type != 0:
        out["txn_fee"] = c.varint()
    return out


def main() -> int:
    sonda = json.load(open(os.path.join(EV, "sonda-vivo-20261218.json")))
    gen = json.load(open(os.path.join(EV, "capturas-get_block-altura-0.json")))
    paso2 = json.load(open(os.path.join(EV, "capturas-paso2.json")))
    L = {e["clave"]: e for e in sonda["llamadas"]}
    res: dict = {}

    # ---------------------------------------------------------------- génesis (capturas)
    g = gen[0]["respuesta"]["result"]
    blob = bytes.fromhex(g["blob"])
    b = bloque.parsear(blob)
    hb = b.hashing_blob()
    prefijo = bloque.codificar_varint(len(hb))
    id_calc = bloque.keccak(prefijo + hb).hex()
    json_coinbase = json.loads(g["json"])
    miner = json_coinbase["miner_tx"]
    res["genesis"] = {
        "fuente": "captura M5 get_block altura 0 (nodo de referencia)",
        "blob_len": len(blob),
        "blob_hex": g["blob"],
        "encabezado_len": len(b.encabezado()),
        "encabezado_hex": b.encabezado().hex(),
        "hashing_blob_len": len(hb),
        "prefijo_varint_hex": prefijo.hex(),
        "id_calculado": id_calc,
        "id_rpc": g["block_header"]["hash"],
        "id_coincide": id_calc == g["block_header"]["hash"],
        "id_coincide_con_clave": id_calc == ID_GENESIS,
        "coinbase_en_blob": blob[len(b.encabezado()):len(b.encabezado())
                                + len(bytes.fromhex(COINBASE_GENESIS_HEX))].hex()
        if len(blob) >= len(b.encabezado()) else None,
        "coinbase_hex_esperado": COINBASE_GENESIS_HEX,
        "coinbase_largo_esperado": len(bytes.fromhex(COINBASE_GENESIS_HEX)),
        "tx_vector_varint": blob[-1],
        "num_txes_rpc": g["block_header"]["num_txes"],
        "reward_rpc": g["block_header"]["reward"],
        "difficulty_rpc": g["block_header"]["difficulty"],
        "cumulative_difficulty_rpc": g["block_header"]["cumulative_difficulty"],
        "miner_tx_hash_rpc": g["miner_tx_hash"],
        "json": {"version": miner["version"], "unlock_time": miner["unlock_time"],
                 "vin_gen_height": miner["vin"][0]["gen"]["height"],
                 "vout": miner["vout"], "extra_len": len(miner["extra"]),
                 "extra_primeros": miner["extra"][:4],
                 "tx_hashes": json_coinbase.get("tx_hashes")},
        "header_bytes": {"primeros_3": g["blob"][:6],
                         "nonce_hex": g["blob"][35:39],
                         "nonce": g["block_header"]["nonce"]},
    }
    cb = bytes.fromhex(COINBASE_GENESIS_HEX)
    res["genesis"]["coinbase_coincide"] = cb.hex() in g["blob"]
    res["genesis"]["prefijo_valor_decimal"] = prefijo[0]

    # ---------------------------------------------------------------- 2751506 / 2751210 / 2285568
    def bloque_info(clave: str) -> dict:
        e = L[clave]
        r = e["resultado"]
        bh = r["block_header"]
        j = json.loads(r["json"]) if isinstance(r.get("json"), str) else r.get("json")
        miner = (j or {}).get("miner_tx", {})
        return {"id": bh["hash"], "miner_tx_hash": r.get("miner_tx_hash"),
                "major": bh["major_version"], "minor": bh["minor_version"],
                "timestamp": bh["timestamp"], "nonce": bh["nonce"],
                "reward": bh["reward"], "num_txes": bh["num_txes"],
                "block_weight": bh["block_weight"], "block_size": bh["block_size"],
                "difficulty": bh["difficulty"],
                "cumulative_difficulty": bh["cumulative_difficulty"],
                "depth": bh["depth"], "tx_hashes": r.get("tx_hashes"),
                "json_indent2": isinstance(r.get("json"), str)
                and r["json"].split("\n")[1].startswith("  "),
                "coinbase_unlock_time": miner.get("unlock_time"),
                "coinbase_vout": miner.get("vout"),
                "coinbase_rct": miner.get("rct_signatures"),
                "coinbase_extra_len": len(miner.get("extra", [])),
                "claves_result": sorted(r.keys())}

    res["bloque_2751506"] = bloque_info("get_block-2751506")
    res["header_2751506"] = L["header-2751506"]["resultado"]["block_header"]
    res["bloque_2751210"] = bloque_info("get_block-2751210")
    res["header_2751210"] = L["header-2751210"]["resultado"]["block_header"]
    res["bloque_2285568"] = {"id": L["get_block-2285568"]["resultado"]["block_header"]["hash"]}

    # fórmulas del plan sobre los datos de los fixtures
    res["formulas"] = {
        "merkle_2751506_n": 1 + res["bloque_2751506"]["num_txes"],
        "merkle_2751210_n": 1 + res["bloque_2751210"]["num_txes"],
        "depth_2751506_en_H_2751547": 2751547 - 1 - 2751506,   # punta = H − 1 (H-rpc-02)
        "confirmations_2751506_en_H_2751547": (2751547 - 1 - 2751506) + 1,
        "semilla_2286447": 2048 * ((2286447 - 65) // 2048),
        "b_ejemplo_len": len(bytes.fromhex(B_EJEMPLO_HEX)),
        "b_ejemplo_ultimo_byte": bytes.fromhex(B_EJEMPLO_HEX)[-1],
        "b_ejemplo_varint_valor": bytes.fromhex(B_EJEMPLO_HEX)[-1],
    }

    # ---------------------------------------------------------------- altura = padre + 1
    hr = L["headers-range-consecutivos"]["resultado"]["headers"]
    res["cadena_consecutiva"] = {
        "alturas": [h["height"] for h in hr],
        "hashes": [h["hash"] for h in hr],
        "prev_hashes": [h.get("prev_hash") or h.get("previous_block_hash") for h in hr],
        "encadenan": all(hr[i + 1].get("prev_hash", hr[i + 1].get("previous_block_hash"))
                         == hr[i]["hash"] for i in range(len(hr) - 1)),
        "campos_cabecera": sorted(hr[0].keys()),
    }

    # ---------------------------------------------------------------- alias (S10-35)
    def forma(clave: str) -> dict:
        e = L[clave]
        r = e["resultado"]
        if isinstance(r, dict) and "block_header" in r:
            return {"claves": sorted(r.keys()),
                    "cabecera_altura": r["block_header"].get("height"),
                    "pow_hash": r["block_header"].get("pow_hash", "<ausente>")[:16]}
        return {"claves": sorted(r.keys()) if isinstance(r, dict) else type(r).__name__,
                "valor": r if not isinstance(r, dict) else {
                    k: (v[:20] + "…" if isinstance(v, str) and len(v) > 20 else v)
                    for k, v in r.items()}}

    res["alias"] = {c: forma(c) for c in (
        "alias-getblockcount", "alias-on_getblockhash", "alias-getlastblockheader",
        "get_last_block_header", "alias-getblockheaderbyhash",
        "alias-getblockheaderbyheight", "alias-getblockheadersrange", "alias-getblock",
        "getblockheaderbyheight-fill_pow_hash")}
    res["alias"]["on_getblockhash_valor"] = L["alias-on_getblockhash"]["resultado"]

    # ---------------------------------------------------------------- errores (S10-39/40/41)
    res["errores"] = {
        "on_get_block_hash_params_dict": L["on_get_block_hash-params-malo"]["error_rpc"],
        "on_get_block_hash_lista_string": L["on_get_block_hash-string"]["error_rpc"],
    }
    for e in sonda.get("llamadas_extra", []):
        if e.get("metodo") == "on_get_block_hash":
            res["errores"][f"on_get_block_hash{e['params']}"] = e["respuesta"].get("error")
    res["errores"]["get_short_chain_history"] = L["get_short_chain_history"]["error_rpc"]

    # ---------------------------------------------------------------- hashing blob actual (S6-14)
    gb = L["get_block-3830430"]
    blob_rec = bytes.fromhex(gb["resultado"]["blob"])
    br = bloque.parsear(blob_rec)
    hbr = br.hashing_blob()
    res["hashing_blob_actual"] = {
        "altura": 3830430, "tx_hashes": len(gb["resultado"].get("tx_hashes", [])),
        "hashing_blob_len": len(hbr), "encabezado_len": len(br.encabezado()),
        "varint_len": len(bloque.codificar_varint(1 + len(gb["resultado"].get("tx_hashes", [])))),
        "n_hojas": 1 + len(gb["resultado"].get("tx_hashes", [])),
        "id_calculado": br.id().hex(), "id_rpc": gb["resultado"]["block_header"]["hash"],
        "id_coincide": br.id().hex() == gb["resultado"]["block_header"]["hash"],
    }

    # ---------------------------------------------------------------- tipos de firma recientes
    tipos = {}
    for e in sonda.get("llamadas_extra", []):
        if e.get("endpoint") != "/get_transactions" or "txs" not in e:
            continue
        for t in e["txs"]:
            hexb = t.get("as_hex") or t.get("pruned_as_hex")
            if not hexb:
                continue
            try:
                parsed = parsear_tx_v2(bytes.fromhex(hexb))
            except Exception as err:  # noqa: BLE001
                parsed = {"error": str(err)}
            tipos[e["nombre"]] = tipos.get(e["nombre"], [])
            tipos[e["nombre"]].append(parsed.get("rct_type"))
    from collections import Counter
    res["tipos_firma"] = {k: dict(Counter(v)) for k, v in tipos.items()}
    exc = next((e for e in sonda.get("llamadas_extra", [])
                if e.get("nombre") == "excepcion"), None)
    if exc and exc.get("txs"):
        t0 = exc["txs"][0]
        blob_exc = bytes.fromhex(t0.get("as_hex") or t0.get("pruned_as_hex"))
        p = parsear_tx_v2(blob_exc)
        res["tx_excepcion"] = {"rct_type": p.get("rct_type"), "version": p.get("version"),
                               "n_vins": p.get("n_vins"), "n_vouts": p.get("n_vouts"),
                               "txn_fee": p.get("txn_fee"),
                               "tx_hash": t0.get("tx_hash"),
                               "block_height": t0.get("block_height"),
                               "block_timestamp": t0.get("block_timestamp"),
                               "parseado_de": "as_hex" if t0.get("as_hex") else "pruned_as_hex",
                               "k_image_0": p["vins"][0].get("k_image") if p.get("vins") else None,
                               "error": p.get("error")}

    # ---------------------------------------------------------------- serie tx_count y tamaños
    si = sorted(paso2["serie_get_info"], key=lambda x: x["ts"])
    res["tx_count"] = {
        "n_muestras": len(si), "primero": si[0], "ultimo": si[-1],
        "monotonas": all(si[i]["tx_count"] <= si[i + 1]["tx_count"] for i in range(len(si) - 1)),
        "version_campo_get_info": sorted({x["version"] for x in si}),
    }
    t = [x[1] for x in paso2["tamanos_bloques_headers_range"] if x[1] is not None]
    res["tamanos_bloques"] = {"n": len(t), "media": round(statistics.mean(t)),
                              "mediana": statistics.median(t), "min": min(t), "max": max(t),
                              "mb_dia_720_bloques": round(720 * statistics.mean(t) / 1e6, 1)}

    # ---------------------------------------------------------------- get_version (captura)
    gv = paso2["get_version"][0]["respuesta"]
    res["get_version"] = {"version": gv["version"], "release": gv["release"],
                          "esperado_afirmacion": 196622,
                          "coincide": gv["version"] == 196622,
                          "descomposicion": f"({gv['version']} >> 16) = {gv['version'] >> 16}, "
                                            f"& 0xffff = {gv['version'] & 0xffff}",
                          "hard_forks_n": len(gv["hard_forks"]),
                          "hard_forks_ultimos": gv["hard_forks"][-2:]}

    # ---------------------------------------------------------------- /get_transactions (capturas)
    gt = paso2["get_transactions"]
    res["get_transactions_capturas"] = {
        "n_llamadas": len(gt),
        "status": dict(Counter(x["status"] for x in gt)),
        "rechazados": [{"n_hashes": x["n_hashes"], "status": x["status"]}
                       for x in gt if x["status"] != "OK"],
        "max_hashes_aceptados": max((x["n_hashes"] for x in gt if x["status"] == "OK"),
                                    default=None),
        "ok_sin_missed_tx": sum(1 for x in gt if x["status"] == "OK"
                                and "missed_tx" not in x["claves"]),
        "con_missed_tx": [{"n_hashes": x["n_hashes"], "n_txs": x["n_txs"],
                           "claves": x["claves"]} for x in gt if "missed_tx" in x["claves"]],
    }

    out = os.path.join(EV, "analisis-lote-rpc.json")
    with open(out, "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print(json.dumps({k: (v if not isinstance(v, dict) else "…") for k, v in res.items()},
                     indent=1, ensure_ascii=False)[:200])
    print("guardado en", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())