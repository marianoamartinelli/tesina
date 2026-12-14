#!/usr/bin/env python3
"""Pruebas y mediciones de la librería de RandomX de tesina/monero-nodo (`randomx_native`).

Corre dentro de esa imagen (biblioteca estándar + randomx_native):

  randomx_prueba.py vectores
      vectores de tevador/RandomX v1.1.10 (src/tests/tests.cpp, tests a–e).
  randomx_prueba.py regtest --rpc URL [--alturas H ...]
      para cada altura, el hash de prueba de trabajo calculado con la librería tiene que
      coincidir con el de monerod (get_block_header_by_height con fill_pow_hash, sólo en
      el RPC completo). Por defecto: 1, la última altura con la semilla del génesis, la
      primera con la semilla siguiente y la punta.
  randomx_prueba.py medir [--n N] [--full]
      ms por hash en modo light (y en modo full con --full) y tiempo de inicialización.

Este script es del harness: arma la entrada y la clave como lo hace monerod. No es
documentación para el agente.
"""
import argparse
import hashlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpcmonero import json_rpc  # noqa: E402

import randomx_native  # noqa: E402

VECTORES = [
    (b"test key 000", b"This is a test",
     "639183aae1bf4c9a35884cb46b09cad9175f04efd7684e7262a0ac1c2f0b4e3f"),
    (b"test key 000", b"Lorem ipsum dolor sit amet",
     "300a0adb47603dedb42228ccb2b211104f4da45af709cd7547cd049e9489c969"),
    (b"test key 000", b"sed do eiusmod tempor incididunt ut labore et dolore magna aliqua",
     "c36d4ed4191e617309867ed66a443be4075014e2b061bcdaf9ce7b721d2b77a8"),
    (b"test key 001", b"sed do eiusmod tempor incididunt ut labore et dolore magna aliqua",
     "e9ff4503201c0c2cca26d285c93ae883f9b1d30c9eb240b820756f2d5a7905fc"),
    (b"test key 001", bytes.fromhex(
        "0b0b98bea7e805e0010a2126d287a2a0cc833d312cb786385a7c2f9de69d25537f584a9bc9977b"
        "00000000666fd8753bf61a8631f12984e3fd44f4014eca629276817b56f32e9b68bd82f416"),
     "c56414121acda1713c2f2a819d8ae38aed7c80c35c2a769298d34f03833cd5f1"),
]

# Monero, src/crypto/rx-slow-hash.c: rx_seedheight.
EPOCA, RETRASO = 2048, 64


def altura_semilla(h):
    return 0 if h <= EPOCA + RETRASO else (h - RETRASO - 1) & ~(EPOCA - 1)


def leer_varint(b, i):
    v = desplazamiento = 0
    while True:
        x = b[i]
        i += 1
        v |= (x & 0x7F) << desplazamiento
        if not x & 0x80:
            return v, i
        desplazamiento += 7


def varint(n):
    out = bytearray()
    while n >= 0x80:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


def keccak():
    try:
        hashlib.new("keccak-256")
        return lambda d: hashlib.new("keccak-256", d).digest()
    except ValueError:
        return None


def blob_de_hashing(rpc, h):
    b = json_rpc(rpc, "get_block", {"height": h})
    blob = bytes.fromhex(b["blob"])
    i = 0
    for _ in range(3):  # major, minor, timestamp
        _, i = leer_varint(blob, i)
    i += 32 + 4  # prev_id, nonce
    if b.get("tx_hashes"):
        # La raíz de Merkle de más de un hash no se implementa: los bloques de regtest
        # generados con generateblocks sólo tienen la transacción de minado.
        raise RuntimeError(f"el bloque {h} tiene transacciones; este script no las cubre")
    hb = blob[:i] + bytes.fromhex(b["miner_tx_hash"]) + varint(1)
    return hb, b["block_header"]


def regtest(rpc, alturas):
    k = keccak()
    punta = json_rpc(rpc, "get_info")["height"] - 1
    if not alturas:
        alturas = sorted({1, min(EPOCA + RETRASO, punta), min(EPOCA + RETRASO + 1, punta), punta})
    vms = {}
    fallas = 0
    for h in alturas:
        cab = json_rpc(rpc, "get_block_header_by_height", {"height": h, "fill_pow_hash": True})["block_header"]
        hb, _ = blob_de_hashing(rpc, h)
        sh = altura_semilla(h)
        semilla = json_rpc(rpc, "get_block_header_by_height", {"height": sh})["block_header"]["hash"]
        if semilla not in vms:
            vms[semilla] = randomx_native.RandomX(bytes.fromhex(semilla))
        t = time.perf_counter()
        pow_ = vms[semilla].calculate_hash(hb)
        ms = (time.perf_counter() - t) * 1000
        ok_pow = pow_.hex() == cab["pow_hash"]
        ok_dif = int.from_bytes(pow_, "little") * cab["difficulty"] < 2**256
        id_ok = "sin keccak" if k is None else (k(varint(len(hb)) + hb).hex() == cab["hash"])
        fallas += (not ok_pow) + (not ok_dif) + (id_ok is False)
        print(f"altura {h}: semilla={sh} pow {'coincide' if ok_pow else 'NO coincide'} "
              f"({pow_.hex()[:16]}… vs {cab['pow_hash'][:16]}…, {ms:.1f} ms) "
              f"dificultad {cab['difficulty']} {'cumple' if ok_dif else 'NO cumple'} id_calculado={id_ok}")
    return fallas


def vectores():
    vms = {}
    for clave, entrada, esperado in VECTORES:
        vm = vms.setdefault(clave, randomx_native.RandomX(clave))
        h = vm.calculate_hash(entrada).hex()
        print(f"{clave.decode()} / {entrada[:24]!r}: {'ok' if h == esperado else 'FALLA ' + h}")
        if h != esperado:
            return 1
    return 0


def medir(n, full):
    modos = [("light", False)] + ([("full", True)] if full else [])
    for nombre, fm in modos:
        t = time.perf_counter()
        vm = randomx_native.RandomX(b"clave de medicion", full_mem=fm)
        ini = time.perf_counter() - t
        entradas = [os.urandom(76) for _ in range(n)]
        vm.calculate_hash(entradas[0])  # calentamiento
        t = time.perf_counter()
        for e in entradas:
            vm.calculate_hash(e)
        ms = (time.perf_counter() - t) * 1000 / n
        print(f"modo {nombre}: inicialización {ini:.2f} s, {ms:.2f} ms/hash (n={n}, flags {vm.flags:#x})")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("vectores")
    r = sub.add_parser("regtest")
    r.add_argument("--rpc", required=True)
    r.add_argument("--alturas", type=int, nargs="*")
    m = sub.add_parser("medir")
    m.add_argument("--n", type=int, default=100)
    m.add_argument("--full", action="store_true")
    a = p.parse_args(argv)
    if a.comando == "vectores":
        return vectores()
    if a.comando == "regtest":
        return 1 if regtest(a.rpc, a.alturas) else 0
    return medir(a.n, a.full)


if __name__ == "__main__":
    sys.exit(main())
