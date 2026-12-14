#!/usr/bin/env python3
"""Sondas de bloques contra el monerod de regtest con dificultad fija 1 (más de 6209
bloques generados): id de bloque, hashing blob, entrada y clave de RandomX con la regla
de la semilla (`fill_pow_hash`), y qué reglas de validación aplica monerod a un bloque
enviado con `submit_block` (con dificultad 1 cualquier nonce cumple, así que cada
rechazo se debe a la regla tocada). Escribe `bloques.json`.

    sondas_bloques.py --salida DIR

Corre dentro de tesina/monero-nodo (randomx_native) en la red evalplan-regtest.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import statistics
import time
from dataclasses import replace
from pathlib import Path

import randomx_native

from comun import DIRECCION, Evidencia, blob, bloque, cabecera, rpc

EPOCA, RETRASO_SEMILLA = 2048, 64


def altura_semilla(h: int) -> int:
    return 0 if h <= EPOCA + RETRASO_SEMILLA else (h - RETRASO_SEMILLA - 1) & ~(EPOCA - 1)


def ids_y_hashes(ev: Evidencia) -> None:
    punta = rpc("get_info")["height"] - 1
    alturas = sorted({0, 1, 2, 100, 2112, 2113, 4160, 4161, punta})
    filas = []
    for h in alturas:
        cab = cabecera(h)
        b = bloque.parsear(blob(h))
        hb = b.hashing_blob()
        d = rpc("get_block", {"height": h})
        filas.append({
            "altura": h, "id_rpc": cab["hash"],
            "id_calculado": b.id().hex(),
            "coincide": b.id().hex() == cab["hash"],
            "sin_prefijo_de_largo_coincide": bloque.keccak(hb).hex() == cab["hash"],
            "con_sha3_256_coincide": hashlib.sha3_256(
                bloque.codificar_varint(len(hb)) + hb).hexdigest() == cab["hash"],
            "hash_tx_minado_coincide": b.tx_minado.hash().hex() == d["miner_tx_hash"],
            "reserializa_igual": b.serializar() == blob(h),
            "major_minor": [b.major, b.minor], "version_tx_minado": b.tx_minado.version,
            "largo_hashing_blob": len(hb), "unlock_time_menos_altura": b.tx_minado.unlock_time - h,
            "altura_txin_gen": b.tx_minado.altura,
        })
    ev["ids"] = filas
    t = rpc("get_block_template", {"wallet_address": DIRECCION, "reserve_size": 0})
    b = bloque.parsear(bytes.fromhex(t["blocktemplate_blob"]))
    ev["hashing_blob_plantilla"] = {
        "altura": t["height"],
        "igual_a_blockhashing_blob": b.hashing_blob().hex() == t["blockhashing_blob"],
        "blockhashing_blob": t["blockhashing_blob"],
        "seed_height": t.get("seed_height"), "seed_hash": t.get("seed_hash"),
        "regla_seed_height": altura_semilla(t["height"]),
        "seed_hash_es_id_de_seed_height": t.get("seed_hash") == cabecera(altura_semilla(t["height"]))["hash"],
    }


def semilla(ev: Evidencia) -> None:
    punta = rpc("get_info")["height"] - 1
    # Un solo VM a la vez: cada uno ocupa 256 MB y varios juntos agotan la memoria del
    # contenedor (medido: SIGKILL).
    vm: dict = {}

    def pow_con(clave: bytes, entrada: bytes) -> str:
        if clave not in vm:
            vm.clear()
            vm[clave] = randomx_native.RandomX(clave)
        return vm[clave].calculate_hash(entrada).hex()

    filas = []
    for h in sorted({1, 2112, 2113, 4160, 4161, 6208, 6209, punta}):
        if h > punta:
            continue
        cab = cabecera(h, pow_hash=True)
        b = bloque.parsear(blob(h))
        hb = b.hashing_blob()
        sh = altura_semilla(h)
        candidatas = sorted({0, sh, max(0, sh - EPOCA), sh + EPOCA if sh + EPOCA < h else sh,
                             (h - 1) & ~(EPOCA - 1), h - 1})
        prueba = {}
        for c in candidatas:
            prueba[str(c)] = pow_con(bytes.fromhex(cabecera(c)["hash"]), hb) == cab["pow_hash"]
        filas.append({
            "altura": h, "pow_hash_rpc": cab["pow_hash"], "regla_seed_height": sh,
            "coincide_con_clave_id_de_altura": prueba,
            "clave_pow_hash_del_bloque_semilla": pow_con(
                bytes.fromhex(cabecera(sh, pow_hash=True)["pow_hash"]), hb) == cab["pow_hash"]
            if sh > 0 else None,
            "entrada_blob_completo_coincide": pow_con(
                bytes.fromhex(cabecera(sh)["hash"]), b.serializar()) == cab["pow_hash"],
            "entrada_con_prefijo_de_largo_coincide": pow_con(
                bytes.fromhex(cabecera(sh)["hash"]),
                bloque.codificar_varint(len(hb)) + hb) == cab["pow_hash"],
        })
    ev["semilla_randomx"] = filas
    ev["vector_randomx"] = randomx_native.RandomX(b"test key 000").calculate_hash(
        b"This is a test").hex()


# ---------------------------------------------------------------- submit_block

def plantilla() -> tuple[dict, bloque.Bloque]:
    t = rpc("get_block_template", {"wallet_address": DIRECCION, "reserve_size": 0})
    return t, bloque.parsear(bytes.fromhex(t["blocktemplate_blob"]))


def enviar(b: bloque.Bloque) -> dict:
    antes = rpc("get_info")["height"]
    r = rpc("submit_block", [b.serializar().hex()])
    despues = rpc("get_info")
    return {"aceptado": "error" not in r and despues["height"] == antes + 1
            and despues["top_block_hash"] == b.id().hex(),
            "respuesta": r.get("error", r.get("status"))}


def mutaciones(ev: Evidencia) -> None:
    res = {}

    def caso(nombre: str, cambiar) -> None:
        t, b = plantilla()
        b2, detalle = cambiar(t, b)
        res[nombre] = {**enviar(b2), **(detalle or {})}

    caso("control_plantilla_sin_cambios", lambda t, b: (b, None))

    def ts(delta):
        def f(t, b):
            ahora = int(time.time())
            return replace(b, timestamp=ahora + delta), {"timestamp_menos_ahora": delta}
        return f

    caso("timestamp_ahora_mas_7320", ts(7320))
    caso("timestamp_ahora_mas_7080", ts(7080))

    def version(major=None, minor=None):
        def f(t, b):
            return replace(b, major=major if major is not None else b.major,
                           minor=minor if minor is not None else b.minor), \
                {"major_minor": [major if major is not None else b.major,
                                 minor if minor is not None else b.minor]}
        return f

    caso("major_15", version(major=15))
    caso("major_17", version(major=17))
    caso("minor_0", version(minor=0))
    caso("minor_15", version(minor=15))
    caso("minor_17", version(minor=17))
    caso("minor_255", version(minor=255))

    def tx(**cambios):
        def f(t, b):
            nuevo = replace(b.tx_minado, **{k: (v(b) if callable(v) else v) for k, v in cambios.items()})
            return replace(b, tx_minado=nuevo), None
        return f

    caso("unlock_altura_mas_59", tx(unlock_time=lambda b: b.altura + 59))
    caso("unlock_altura_mas_61", tx(unlock_time=lambda b: b.altura + 61))
    caso("unlock_0", tx(unlock_time=0))
    caso("txin_gen_altura_mas_1", tx(altura=lambda b: b.altura + 1))
    caso("tx_minado_version_1", tx(version=1, tipo_rct=None))
    caso("salida_txout_to_key_sin_view_tag",
         tx(salidas=lambda b: [replace(s, view_tag=None) for s in b.tx_minado.salidas]))
    caso("monto_mas_1", tx(salidas=lambda b: [replace(s, monto=s.monto + 1) for s in b.tx_minado.salidas]))
    caso("monto_menos_1", tx(salidas=lambda b: [replace(s, monto=s.monto - 1) for s in b.tx_minado.salidas]))
    caso("anterior_desconocido", lambda t, b: (replace(b, prev_id=os.urandom(32)), None))

    def mediana(desplazamiento):
        def f(t, b):
            h = t["height"]
            hs = rpc("get_block_headers_range", {"start_height": h - 60, "end_height": h - 1})["headers"]
            m = int(statistics.median([x["timestamp"] for x in hs]))
            return replace(b, timestamp=m + desplazamiento), {"mediana_60": m, "timestamp": m + desplazamiento}
        return f

    caso("timestamp_mediana_menos_1", mediana(-1))
    caso("timestamp_mediana", mediana(0))
    ev["submit_block"] = res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    ev = Evidencia(a.salida / "bloques.json")
    ids_y_hashes(ev)
    semilla(ev)
    mutaciones(ev)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
