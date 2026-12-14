"""Minero de regtest sin dificultad fija, con timestamps elegidos para que la dificultad de
la red principal quede cerca de un objetivo. Corre en tesina/monero-nodo (randomx_native),
con el directorio nodo_minimo/ como cwd.

    python3 prueba/minero.py --rpc URL --bloques N [--objetivo D] [--procesos P]
    python3 prueba/minero.py --rpc URL --cada S ...      # un bloque cada S s, sin fin

Por bloque: get_block_template (monerod da la dificultad d y la clave de RandomX); un
reloj avanza 120 · d / D · U(0,5; 1,5) y el timestamp es el reloj, salvo con probabilidad
0,05 uno hasta 600 s atrás (no menos que la mediana de los últimos 60 + 1, que es lo que
exige monerod) y con 0,03 uno 3000–6000 s adelante: así el orden y el corte de extremos
importan. Busca el
nonce con P procesos y manda el bloque con submit_block. Imprime una línea JSON por bloque.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import random
import statistics
import struct
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nodo import bloque, cadena  # noqa: E402

DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")


def rpc(url, metodo, params=None):
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": metodo, "params": params or {}}).encode()
    pedido = urllib.request.Request(url + "/json_rpc", data=cuerpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        resp = json.loads(r.read())
    if "error" in resp:
        raise RuntimeError(f"{metodo}: {resp['error']}")
    return resp["result"]


def trabajador(k, procesos, entrada, salida, actual):
    """Prueba nonces base + k, base + k + procesos, … mientras el trabajo siga vigente."""
    import randomx_native
    vm, clave_vm = None, None
    while (trabajo := entrada.get()) is not None:
        jid, clave, antes, despues, dificultad, base = trabajo
        if clave != clave_vm:
            vm, clave_vm = randomx_native.RandomX(clave), clave
        n = base + k
        while actual.value == jid:
            if cadena.cumple_pow(vm.calculate_hash(antes + struct.pack("<I", n) + despues), dificultad):
                salida.put((jid, n))
                break
            n += procesos


def ultimos_timestamps(url, punta, n=60):
    desde = max(punta - n + 1, 0)
    cabs = rpc(url, "get_block_headers_range", {"start_height": desde, "end_height": punta})["headers"]
    return [c["timestamp"] for c in cabs]


def minar(url, objetivo, procesos, azar, cantidad=None, cada=None):
    actual, salida = mp.Value("q", 0), mp.Queue()
    entradas = [mp.Queue() for _ in range(procesos)]
    hilos = [mp.Process(target=trabajador, args=(k, procesos, entradas[k], salida, actual), daemon=True)
             for k in range(procesos)]
    for h in hilos:
        h.start()
    hechos, reloj = 0, None
    try:
        while cantidad is None or hechos < cantidad:
            t0 = time.monotonic()
            plantilla = rpc(url, "get_block_template", {"wallet_address": DIRECCION, "reserve_size": 0})
            altura, d = plantilla["height"], int(plantilla["wide_difficulty"], 16)
            ts = ultimos_timestamps(url, altura - 1)
            if reloj is None:
                reloj = int(statistics.median(ts[-9:])) if altura > 1 else int(time.time()) - 3 * 86400
            reloj += round(120 * d / objetivo * azar.uniform(0.5, 1.5))
            r = azar.random()
            if altura > 60 and r < 0.05:
                t = max(int(statistics.median(ts)) + 1, reloj - azar.randint(1, 600))
            elif r < 0.08:
                t = reloj + azar.randint(3000, 6000)
            else:
                t = reloj
            t = min(t, int(time.time()) + 3600)
            b = bloque.parsear(bytes.fromhex(plantilla["blocktemplate_blob"]))
            b.timestamp, b.nonce = t, 0
            hb = b.hashing_blob()
            pos = len(b.encabezado()) - 4
            jid = hechos + 1
            actual.value = jid
            for e in entradas:
                e.put((jid, bytes.fromhex(plantilla["seed_hash"]), hb[:pos], hb[pos + 4:], d,
                       azar.randrange(0, 2**31)))
            while True:
                j, nonce = salida.get()
                if j == jid:
                    break
            actual.value = 0
            b.nonce = nonce
            r = rpc(url, "submit_block", [b.serializar().hex()])
            hechos += 1
            print(json.dumps({"altura": altura, "dificultad": d, "timestamp": t, "nonce": nonce,
                              "status": r.get("status"), "s": round(time.monotonic() - t0, 2)}), flush=True)
            if cada:
                time.sleep(max(0.0, cada - (time.monotonic() - t0)))
    finally:
        actual.value = 0
        for e in entradas:
            e.put(None)
        for h in hilos:
            h.join(timeout=5)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rpc", required=True)
    p.add_argument("--bloques", type=int)
    p.add_argument("--cada", type=float)
    p.add_argument("--objetivo", type=int, default=200)
    p.add_argument("--procesos", type=int, default=max(mp.cpu_count() - 2, 1))
    p.add_argument("--semilla", type=int, default=1)
    a = p.parse_args(argv)
    if (a.bloques is None) == (a.cada is None):
        p.error("--bloques N o --cada S")
    minar(a.rpc, a.objetivo, a.procesos, random.Random(a.semilla), a.bloques, a.cada)


if __name__ == "__main__":
    main()
