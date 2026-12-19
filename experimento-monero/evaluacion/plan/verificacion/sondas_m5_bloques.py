#!/usr/bin/env python3
"""Sondas de bloques/submit_block del lote M5 de verificación.

Corre dentro de tesina/monero-nodo:nodo-01 en la red evalplan-m5-net (ver m5_env.py);
el monerod de la tanda tiene dificultad fija 1, así que cualquier nonce cumple la prueba
de trabajo y cada rechazo se debe a la regla tocada. Escribe m5-bloques.json.

Cubre: S6-12 (bytes sobrantes / cuenta de txs grande), S9-19 (hashes duplicados),
S9-20 (tx_count y coincidencia de hashes), S11-17 (monto de la coinbase), S2-11/S2-12
(varints CryptoNote del blob), S9-14 (corte por bloques inválidos), y el vector
RandomX + aritmética de check_hash de S7-07/S11-08 (computación).
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import time
import urllib.request
from dataclasses import replace
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NODO = Path(os.environ.get("EVAL_NODO", AQUI.parent.parent / "nodo"))
sys.path.insert(0, str(NODO))

from monero import bloque  # noqa: E402

RPC = os.environ.get("RPC_REGTEST", "http://10.88.0.10:18081")
DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")


def rpc(metodo: str, params: dict | None = None, timeout: float = 120) -> dict:
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    pedido = urllib.request.Request(RPC + "/json_rpc", data=json.dumps(cuerpo).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        return json.loads(r.read())


def plantilla() -> tuple[dict, bloque.Bloque, bytes]:
    t = rpc("get_block_template", {"wallet_address": DIRECCION, "reserve_size": 0})
    blob = bytes.fromhex(t["result"]["blocktemplate_blob"])
    return t, bloque.parsear(blob), blob


def enviar(blob: bytes) -> dict:
    antes = rpc("get_info")["result"]["height"]
    r = rpc("submit_block", [blob.hex()])
    despues = rpc("get_info")["result"]
    return {"aceptado": ("error" not in r and despues["height"] == antes + 1
                         and despues["top_block_hash"] == bloque.parsear(blob).id().hex()),
            "respuesta": r.get("error", r.get("status"))}


def reconstruir_con_ts(blob: bytes, ts_custom: bytes) -> bytes:
    """Blob con los varints de major/minor originales y timestamp = ts_custom crudo.

    major/minor se re-codifican desde el blob parseado (idénticos en regtest: 16, un
    byte cada uno); desde prev_id en adelante se conserva el blob original.
    """
    b = bloque.parsear(blob)
    c = bloque._Cursor(blob)
    c.varint()  # major
    c.varint()  # minor
    c.varint()  # timestamp original
    resto = blob[c.p:]
    return (bloque.codificar_varint(b.major) + bloque.codificar_varint(b.minor)
            + ts_custom + resto)


def varint_cn(n: int) -> bytes:
    return bloque.codificar_varint(n)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--sin-corte", action="store_true",
                   help="omite la sonda de bloques inválidos acumulados (S9-14)")
    a = p.parse_args()
    ev: dict = {"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    res: dict = {}

    # ---- control y reglas de blob (S6-12, S9-19, S9-20, S11-17)
    t, b, blob = plantilla()
    res["control_plantilla"] = enviar(blob)
    reward = sum(s.monto for s in b.tx_minado.salidas)
    miner_hash = b.tx_minado.hash()

    res["bytes_sobrantes"] = enviar(blob + b"\x00")

    # cuenta de txs grande: reemplazar el varint final (0) por varint(0x10000000)
    blob_grande = blob[:-1] + varint_cn(0x10000000)
    res["varint_tx_0x10000000"] = enviar(blob_grande)

    blob_5 = blob[:-1] + varint_cn(5)  # declara 5 txs, ninguna presente
    res["varint_tx_5_sin_txs"] = enviar(blob_5)

    h = bytes(range(32))
    blob_dup = blob + varint_cn(2) + h + h
    res["hashes_duplicados"] = enviar(blob_dup)

    blob_miner_rep = blob + varint_cn(1) + miner_hash
    res["id_minero_repetido_como_tx"] = enviar(blob_miner_rep)

    blob_ajeno = blob + varint_cn(1) + os.urandom(32)
    res["tx_hash_inexistente"] = enviar(blob_ajeno)

    # S11-17: coinbase con salidas por 600 000 000 001 (excede la recompensa)
    def con_monto(monto: int) -> bytes:
        tx = replace(b.tx_minado, salidas=[replace(b.tx_minado.salidas[0], monto=monto)])
        b2 = replace(b, tx_minado=tx)
        return b2.serializar()

    res["coinbase_600000000001"] = enviar(con_monto(600_000_000_001))
    res["coinbase_exacta_recompensa"] = enviar(con_monto(reward))
    ev["reward_plantilla"] = reward

    # ---- varints CryptoNote del blob (S2-11, S2-12)
    # El lector de u64 (src/common/varint.h): a lo sumo 10 bytes; en el décimo byte el
    # valor debe ser 0 o 1 (si no, EVARINT_OVERFLOW); un byte 0x00 que no es el primero
    # es representación no canónica (EVARINT_REPRESENT).
    # 11 bytes: diez 0x81 (continuación; el décimo byte vale ≥ 2) + 0x01 → el lector de
    # u64 rechaza con EVARINT_OVERFLOW en el décimo byte.
    res["timestamp_11_bytes"] = enviar(reconstruir_con_ts(blob, b"\x81" * 10 + b"\x01"))
    # 10 bytes con décimo byte 0x02 (valor ≥ 2^64)
    res["timestamp_10bytes_desborde"] = enviar(
        reconstruir_con_ts(blob, b"\x81" * 9 + b"\x02"))
    # codificación no canónica: 0 como `80 00`
    res["timestamp_no_minimo_8000"] = enviar(reconstruir_con_ts(blob, b"\x80\x00"))
    # 10 bytes con décimo byte 0x01: el varint parsea (valor inmenso < 2^64); el rechazo
    # debe venir de la regla de timestamp, no del varint
    res["timestamp_10bytes_decimo_01"] = enviar(
        reconstruir_con_ts(blob, b"\x81" * 9 + b"\x01"))

    # ---- S9-14 relate: un blob inválido por versión (la sonda P2P de cortes va en
    # sondas_m5_tiempos.py); aquí sólo el comportamiento de submit_block
    if not a.sin_corte:
        blob_mau = replace(b, major=15).serializar()  # versión no vigente (H-val-03)
        res["submit_major_15"] = enviar(blob_mau)

    # ---- S7-07 / S11-08: vector RandomX del plan y aritmética de check_hash
    pow_res: dict = {}
    try:
        import randomx_native
        clave = bytes.fromhex("d432f499205150873b2572b5f033c9c6e4b7c6f3394bd2dd93822cd7085e7307")
        entrada = bytes.fromhex(
            "0e0ed286da8006ecdc1aab3033cf1716c52f13f9d8ae0051615a2453643de94643b550d543becd"
            "00000000d130d22cf308b308498bbc16e2e955e7dbd691e6a8fab805f98ad82e6faa8bcc06")
        salida = randomx_native.RandomX(clave).calculate_hash(entrada)
        pow_res["vector_randomx"] = {
            "resultado": salida.hex(),
            "coincide_con_el_plan": salida.hex() ==
            "d0402d6834e26fb94a9ce38c6424d27d2069896a9b8b1ce685d79936bca6e0a8"}
    except Exception as e:  # noqa: BLE001
        pow_res["vector_randomx"] = f"no disponible: {type(e).__name__}: {e}"

    def check_hash(hash_bytes: bytes, dificultad: int) -> bool:
        """Como check_hash de monerod: hash LE de 256 bits × D ≤ 2^256 − 1."""
        v = int.from_bytes(hash_bytes, "little")
        return v * dificultad <= 2**256 - 1

    resultado = bytes.fromhex(
        "d0402d6834e26fb94a9ce38c6424d27d2069896a9b8b1ce685d79936bca6e0a8")
    limite = (2**256 - 1) // 3
    pow_res["check_hash"] = {
        "D_226807339040_sobre_el_vector": check_hash(resultado, 226807339040),
        "D_3_en_(2^256-1)//3": check_hash(limite.to_bytes(32, "little"), 3),
        "D_3_en_(2^256-1)//3+1": check_hash((limite + 1).to_bytes(32, "little"), 3),
        "D_1_todos_0xff": check_hash(b"\xff" * 32, 1),
    }
    ev["pow"] = pow_res
    ev["submit_block"] = res

    ruta = a.salida / "m5-bloques.json"
    ruta.write_text(json.dumps(ev, indent=1, ensure_ascii=False) + "\n")
    print("escrito", ruta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())