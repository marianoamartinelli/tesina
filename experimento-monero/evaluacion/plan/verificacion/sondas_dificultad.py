#!/usr/bin/env python3
"""Sondas de dificultad y prueba de trabajo contra el monerod de regtest SIN dificultad
fija (`regtest_plan.py arrancar --dificultad 0`): monerod aplica el algoritmo real.

Mina bloques con `get_block_template` + `submit_block`, poniendo timestamps elegidos
(espaciado variable, algunos fuera de orden, algunos extremos) para que la dificultad se
mueva sin crecer, y buscando el nonce con randomx_native. Después:

- compara la dificultad de cada altura con `dificultad.py` (escribe `dificultad-regtest.csv`
  y `dificultad-regtest.json`);
- orden de bytes del chequeo de la prueba de trabajo: un nonce que cumple leyendo el hash
  como entero big-endian pero no little-endian, y otro al revés;
- regla de la mediana de los últimos 60 timestamps, con un timestamp entre medianas de
  ventanas distintas;
- al final, por P2P: un NOTIFY_NEW_FLUFFY_BLOCK sin prueba de trabajo suficiente (corte y
  bloqueo de la IP; `verificar.sh` lee `get_bans` desde la Mac).

    sondas_dificultad.py --salida DIR [--bloques 1100]
"""

from __future__ import annotations

import argparse
import asyncio
import random
import statistics
import time
from dataclasses import replace
from pathlib import Path

import randomx_native

import dificultad
from comun import DIRECCION, RPC, Conexion, Evidencia, bloque, comandos, rpc

LIMITE = 2**256


def cumple_le(h: bytes, d: int) -> bool:
    return int.from_bytes(h, "little") * d < LIMITE


def cumple_be(h: bytes, d: int) -> bool:
    return int.from_bytes(h, "big") * d < LIMITE


class Minero:
    def __init__(self) -> None:
        self.vms: dict[str, randomx_native.RandomX] = {}
        self.hashes = 0

    def pow(self, semilla: str, b: bloque.Bloque) -> bytes:
        if semilla not in self.vms:
            self.vms.clear()  # un VM a la vez (256 MB cada uno)
            self.vms[semilla] = randomx_native.RandomX(bytes.fromhex(semilla))
        self.hashes += 1
        return self.vms[semilla].calculate_hash(b.hashing_blob())

    def buscar(self, t: dict, b: bloque.Bloque, condicion, maximo: int = 20000) -> tuple[bloque.Bloque, bytes]:
        d = int(t["wide_difficulty"], 16) if "wide_difficulty" in t else t["difficulty"]
        for _ in range(maximo):
            b = replace(b, nonce=random.getrandbits(32))
            h = self.pow(t["seed_hash"], b)
            if condicion(h, d):
                return b, h
        raise RuntimeError("no se encontró nonce")


def plantilla() -> tuple[dict, bloque.Bloque]:
    t = rpc("get_block_template", {"wallet_address": DIRECCION, "reserve_size": 0})
    return t, bloque.parsear(bytes.fromhex(t["blocktemplate_blob"]))


def enviar(b: bloque.Bloque) -> bool:
    antes = rpc("get_info")["height"]
    r = rpc("submit_block", [b.serializar().hex()])
    return "error" not in r and rpc("get_info")["height"] == antes + 1


def timestamps_recientes(h: int, n: int) -> list[int]:
    hs = rpc("get_block_headers_range", {"start_height": max(0, h - n), "end_height": h - 1})["headers"]
    return [x["timestamp"] for x in hs]


def minar(ev: Evidencia, n: int, semilla_azar: int) -> dict:
    rnd = random.Random(semilla_azar)
    minero = Minero()
    ahora = int(time.time())
    ts = ahora - 400_000
    pruebas_orden: list[dict] = []
    prueba_mediana: dict | None = None
    inicio = time.time()
    while rpc("get_info")["height"] <= n:
        t, b = plantilla()
        h, d = t["height"], int(t["wide_difficulty"], 16)
        # espaciado según la dificultad, para que oscile entre ~10 y ~60
        if d > 60:
            paso = rnd.randint(300, 900)
        elif d < 10:
            paso = rnd.randint(5, 40)
        else:
            paso = rnd.randint(30, 300)
        if rnd.random() < 0.04:
            paso = rnd.randint(1500, 4000)      # extremo hacia adelante
        ts = min(ts + paso, int(time.time()) + 3600)
        ts_bloque = ts
        if h > 61 and rnd.random() < 0.08:
            # fuera de orden: anterior al último, sin bajar de la mediana de 60
            recientes = timestamps_recientes(h, 60)
            ts_bloque = max(int(statistics.median(recientes)), recientes[-1] - rnd.randint(1, 900))
        b = replace(b, timestamp=ts_bloque)

        if d >= 2 and len(pruebas_orden) < 3 and h > 50 and rnd.random() < 0.01:
            # El hash leído big-endian cumple y little-endian no: monerod no debería aceptarlo.
            malo, hm = minero.buscar(t, b, lambda x, dd: cumple_be(x, dd) and not cumple_le(x, dd))
            acepta_malo = enviar(malo)
            bueno, hb = minero.buscar(t, b, lambda x, dd: cumple_le(x, dd) and not cumple_be(x, dd))
            acepta_bueno = enviar(bueno) if not acepta_malo else None
            pruebas_orden.append({"altura": h, "dificultad": d,
                                  "solo_big_endian_cumple": {"pow": hm.hex(), "aceptado": acepta_malo},
                                  "solo_little_endian_cumple": {"pow": hb.hex(), "aceptado": acepta_bueno}})
            continue

        if prueba_mediana is None and h > 400 and rnd.random() < 0.05:
            recientes = timestamps_recientes(h, 61)
            med = {k: statistics.median(recientes[-k:]) for k in (11, 59, 60, 61)}
            m60 = int(med[60])
            if m60 != med[60] or len({med[59], med[60], med[61]}) < 2:
                pass  # mediana no entera o ventanas iguales: probar en otra altura
            else:
                abajo, _ = minero.buscar(t, replace(b, timestamp=m60 - 1), cumple_le)
                acepta_abajo = enviar(abajo)
                igual, _ = minero.buscar(t, replace(b, timestamp=m60), cumple_le)
                acepta_igual = enviar(igual) if not acepta_abajo else None
                prueba_mediana = {"altura": h, "medianas_por_ventana": med,
                                  "timestamp_mediana_60_menos_1_aceptado": acepta_abajo,
                                  "timestamp_mediana_60_aceptado": acepta_igual}
                if acepta_igual:
                    continue

        nuevo, _ = minero.buscar(t, b, cumple_le)
        if not enviar(nuevo):
            raise RuntimeError(f"monerod rechazó un bloque válido en {h}")
    ev["orden_de_bytes_pow"] = pruebas_orden
    ev["mediana_timestamps"] = prueba_mediana
    ev["minado"] = {"bloques": n, "hashes": minero.hashes, "segundos": round(time.time() - inicio)}
    return {}


async def fluffy_sin_pow(ev: Evidencia) -> None:
    """Dos NOTIFY_NEW_FLUFFY_BLOCK sobre la punta con prueba de trabajo insuficiente."""
    minero = Minero()
    res = []
    for i in range(2):
        t, b = plantilla()
        d = int(t["wide_difficulty"], 16)
        malo, h = minero.buscar(t, b, lambda x, dd: not cumple_le(x, dd))
        c = Conexion()
        try:
            await c.abrir()
        except OSError as e:
            res.append({"intento": i + 1, "conecta": False, "error": str(e)})
            continue
        r = await c.handshake()
        if r is None:
            res.append({"intento": i + 1, "conecta": True, "handshake": False,
                        "corta": c.cerrada_en is not None})
            await c.cerrar()
            continue
        await c.enviar(comandos.new_fluffy_block(malo.serializar(), t["height"] + 1))
        cerro = await c.cerro_antes_de(8)
        await c.cerrar()
        try:
            bans = rpc("get_bans", timeout=5).get("bans", [])
        except OSError as e:
            bans = f"RPC no responde: {e}"
        res.append({"intento": i + 1, "conecta": True, "handshake": True, "dificultad": d,
                    "pow": h.hex(), "corta": cerro, "t_corte": c.cerrada_en,
                    "get_bans_despues": bans})
    try:
        rpc("get_info", timeout=5)
        rpc_ok = True
    except OSError:
        rpc_ok = False
    ev["fluffy_sin_pow"] = {"intentos": res, "rpc_responde_a_esta_ip_despues": rpc_ok}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--bloques", type=int, default=1100)
    p.add_argument("--semilla", type=int, default=20261201)
    a = p.parse_args()
    ev = Evidencia(a.salida / "dificultad-sondas.json")
    minar(ev, a.bloques, a.semilla)
    punta = rpc("get_info")["height"] - 1
    filas = dificultad.bajar(RPC, 0, punta)
    dificultad.escribir_csv(filas, a.salida / "dificultad-regtest.csv")
    res = dificultad.verificar(filas)
    (a.salida / "dificultad-regtest.json").write_text(__import__("json").dumps(res, indent=1) + "\n")
    asyncio.run(fluffy_sin_pow(ev))
    return 0 if res["variantes"]["monero"]["no_coinciden"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
