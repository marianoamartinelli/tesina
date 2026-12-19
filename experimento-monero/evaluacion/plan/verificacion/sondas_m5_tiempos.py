#!/usr/bin/env python3
"""Sondas de tiempos y comportamiento de conexión del lote M5 de verificación.

Corre dentro de tesina/monero-nodo:nodo-01 en la red evalplan-m5-net (ver m5_env.py).
Tarda ~12 min (las sondas de 300 s y 240 s dominan); corré en background:

    docker run --rm --name evalplan-m5-sonda-tiempos --network evalplan-m5-net \
      -v <EVAL>:/ev:ro -v <plan>/resultados/evidencia-regtest:/salida \
      -e EVAL_NODO=/ev/nodo -w /ev/plan/verificacion --entrypoint python3 \
      tesina/monero-nodo:nodo-01 sondas_m5_tiempos.py --salida /salida

Cubre: S4-03, S4-04, S4-05, S4-06, S4-07, S4-08, S4-10, S4-11, S4-12, S4-13, S4-17,
S3-12, S9-14. Escribe m5-tiempos.json.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from sondas_m5_levin import (CUERPO_VACIO, FIRMA, ID_GENESIS, Sonda, marco,  # noqa: E402
                             resumen_marco, sync)

from monero import bloque, comandos, epee  # noqa: E402

RPC = os.environ.get("RPC_REGTEST", "http://10.88.0.10:18081")
SUELTO = ("10.88.0.12", 18080)
PUERTO_ESCHA = 31880
ALTURA_ACTUAL = int(os.environ.get("M5_ALTURA", "220"))  # punta; current_height = +1


def rpc(metodo: str, params: dict | None = None) -> dict:
    import urllib.request
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    pedido = urllib.request.Request(RPC + "/json_rpc", data=json.dumps(cuerpo).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return json.loads(r.read())


def headers(hasta: int, desde: int = 0) -> list[bytes]:
    hs = rpc("get_block_headers_range",
             {"start_height": desde, "end_height": hasta})["result"]["headers"]
    return [bytes.fromhex(h["hash"]) for h in hs]


async def esperar_cierre(s: Sonda, limite: float) -> float | None:
    """Espera hasta `limite` segundos (relativos a ahora) a que monerod cierre."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < limite:
        if s.cerrada_en is not None:
            return s.cerrada_en
        await asyncio.sleep(1)
    return None


# ---------------------------------------------------------------- sondas

async def sonda_sin_datos() -> dict:
    """S4-03/S4-04: conexión entrante que no envía nada (10 s? 5 s?)."""
    res: dict = {}
    s = await Sonda.abrir()
    t = await esperar_cierre(s, 25)
    res["sin_nada"] = {"cerrada_en": s.cerrada_en, "t_espera": t}
    await s.cerrar()
    # encabezado parcial (20 bytes de un handshake) y nada más
    s = await Sonda.abrir()
    await s.enviar(FIRMA[:20])
    t = await esperar_cierre(s, 25)
    res["header_parcial"] = {"cerrada_en": s.cerrada_en}
    await s.cerrar()
    return res


async def sonda_inactivo() -> dict:
    """S4-05: handshake y silencio total; ¿corte a los 300 s o antes por invoke 1002?"""
    s = await Sonda.abrir()
    hs = await _handshake(s)
    res: dict = {"handshake": hs}
    t0 = time.monotonic()
    while time.monotonic() - t0 < 330 and s.cerrada_en is None:
        await asyncio.sleep(2)
    res["timed_syncs_recibidos_en_s"] = sorted({
        round(t, 1) for t, m in s.recibidos
        if m[:8] == FIRMA and resumen_marco(m)["comando"] == 1002})
    res["cerrada_en"] = s.cerrada_en
    res["marcos_recibidos"] = [resumen_marco(m)["comando"]
                               for _, m in s.recibidos if m[:8] == FIRMA]
    await s.cerrar()
    return res


async def _handshake(s: Sonda, current_height: int | None = None,
                     my_port: int = 0) -> dict:
    nodo = comandos.basic_node_data(peer_id=0x5EED4321, my_port=my_port)
    await s.enviar(marco(1001, epee.codificar(
        {"node_data": nodo,
         "payload_data": sync(current_height or ALTURA_ACTUAL + 1, 16)})))
    ms = await s.esperar_marcos(1, 8)
    return resumen_marco(ms[0]) if ms and ms[0][:8] == FIRMA else None


async def sonda_sync_sin_respuesta() -> dict:
    """S4-06/S4-10/S3-12: anunciamos cadena más larga; monerod pide historia (2006);
    no respondemos: ¿corte? ¿a los 20 s (NON_RESPONSIVE_PEER_KICK_TIME)?"""
    s = await Sonda.abrir()
    hs = await _handshake(s, current_height=10000)
    res: dict = {"handshake": hs}
    pedido_en = None
    t0 = time.monotonic()
    while time.monotonic() - t0 < 150:
        for m in s.marcos_completos():
            if m[:8] == FIRMA and resumen_marco(m)["comando"] == 2006 and pedido_en is None:
                pedido_en = s.t()
        if s.cerrada_en is not None or pedido_en is not None:
            break
        await asyncio.sleep(1)
    res["pedido_2006_en_s"] = pedido_en
    if pedido_en is not None:
        t_cierre = await esperar_cierre(s, 120)
        res["cerrada_en"] = s.cerrada_en
        res["t_cierre_despues_del_2006"] = (s.cerrada_en - pedido_en
                                            if s.cerrada_en is not None else None)
        res["marcos_despues"] = [resumen_marco(m)["comando"]
                                 for _, m in s.recibidos if m[:8] == FIRMA]
    await s.cerrar()
    return res


async def sonda_idle_240() -> dict:
    """S4-07/S3-12: handshake a la altura real (top_id 0 => cadena distinta => monerod
    pide 2006); respondemos el 2006 con los últimos 10 ids reales y total_height = la
    altura de monerod (queda sincronizado, sin pedidos pendientes) y luego silencio:
    ¿kick a los 240 s (IDLE_PEER_KICK_TIME)? Respondemos los 1002 para no caer en el
    invoke timeout de 120 s.

    Corrección 2026-12-18: la primera versión anunciaba current_height=10000 y servía
    m_block_weights con epee.arreglo(UINT64) (arreglo tipado); monerod espera ambos
    contenedores POD como blob (KV_SERIALIZE_CONTAINER_POD_AS_BLOB => std::string) y
    rechazó el 2007 como «received/corrupt» a los 0.5 s. Ahora: total_height coherente
    con el handshake y weights omitidos (son opcionales)."""
    ids = headers(ALTURA_ACTUAL, ALTURA_ACTUAL - 9)  # 10 ids reales, ascendentes
    s = await Sonda.abrir()
    hs = await _handshake(s, current_height=ALTURA_ACTUAL + 1)
    res: dict = {"handshake": hs, "ids_sirvidos": [i.hex()[:12] for i in ids]}
    pedido = None
    t0 = time.monotonic()
    while time.monotonic() - t0 < 90:
        for m in s.marcos_completos():
            r = resumen_marco(m)
            if r.get("comando") == 2006 and pedido is None:
                pedido = m
        if pedido or s.cerrada_en is not None:
            break
        await asyncio.sleep(1)
    res["recibio_2006"] = pedido is not None
    if pedido is None:
        await s.cerrar()
        return res
    # respondemos el 2006: start_height = altura del primer id; ids reales;
    # total_height = la altura que anuncia monerod (queda sincronizado y sin pedidos)
    cuerpo = epee.codificar({
        "start_height": epee.u64(ALTURA_ACTUAL - 9),
        "total_height": epee.u64(ALTURA_ACTUAL + 1),
        "cumulative_difficulty": epee.u64(ALTURA_ACTUAL + 1),
        "cumulative_difficulty_top64": epee.u64(0),
        "m_block_ids": b"".join(ids)})
    await s.enviar(marco(2007, cuerpo, espera=0))
    res["envio_2007_en_s"] = s.t()
    # ahora: responder 1002, ignorar el resto (2003 u otros pedidos), hasta 300 s
    t0 = time.monotonic()
    procesado = 0
    while time.monotonic() - t0 < 300:
        if s.cerrada_en is not None:
            break
        buf = s.buffer
        pos = 0
        while pos + 33 <= len(buf) and buf[pos:pos + 8] == FIRMA:
            cb = int.from_bytes(buf[pos + 8:pos + 16], "little")
            if pos + 33 + cb > len(buf):
                break
            m = buf[pos:pos + 33 + cb]
            pos += 33 + cb
            if pos <= procesado:
                continue
            r = resumen_marco(m)
            if r.get("comando") == 1002 and r.get("espera"):
                await s.enviar(marco(1002, epee.codificar(
                    {"payload_data": sync(ALTURA_ACTUAL + 1, 16)}),
                    espera=0, codigo=1, flags=2))
        procesado = max(procesado, pos)
        await asyncio.sleep(2)
    res["cerrada_en"] = s.cerrada_en
    res["comandos_recibidos"] = [resumen_marco(m)["comando"]
                                 for _, m in s.recibidos if m[:8] == FIRMA]
    await s.cerrar()
    return res


def _trocear(buf: bytes) -> list[bytes]:
    salida, pos = [], 0
    while pos + 33 <= len(buf):
        if buf[pos:pos + 8] != FIRMA:
            break
        cb = int.from_bytes(buf[pos + 8:pos + 16], "little")
        if pos + 33 + cb > len(buf):
            break
        salida.append(buf[pos:pos + 33 + cb])
        pos += 33 + cb
    return salida


async def sonda_my_port() -> dict:
    """S4-13/S4-17/S4-08: anunciamos my_port con un listener propio; ¿monerod se
    conecta de vuelta y manda ping (1003)? ¿qué pasa si no respondemos?"""
    entrantes: list = []

    async def aceptar(r, w):
        entrantes.append(time.monotonic())
        w.close()

    servidor = await asyncio.start_server(aceptar, "0.0.0.0", PUERTO_ESCHA)

    s = await Sonda.abrir()
    hs = await _handshake(s, my_port=PUERTO_ESCHA)
    res: dict = {"handshake": hs, "puerto_anunciado": PUERTO_ESCHA}
    await asyncio.sleep(130)  # monerod tarda un ciclo en pingear/1007 al par
    res["monerod_se_conecto_de_vuelta"] = bool(entrantes)
    res["conexiones_de_vuelta_en_s"] = [round(e - s.t0, 1) for e in entrantes]
    res["comandos_en_la_conexion"] = [resumen_marco(m)["comando"]
                                      for _, m in s.recibidos if m[:8] == FIRMA]
    res["cerrada_en"] = s.cerrada_en
    await s.cerrar()
    servidor.close()

    # control: my_port 0, 70 s (H-ka-08 fija 300 s; acá sólo una ventana corta)
    entrantes.clear()
    s = await Sonda.abrir()
    hs = await _handshake(s, my_port=0)
    res["control_my_port_0"] = {"handshake": hs}
    await asyncio.sleep(70)
    res["control_my_port_0"]["monerod_se_conecto_de_vuelta"] = bool(entrantes)
    res["control_my_port_0"]["comandos_en_la_conexion"] = [
        resumen_marco(m)["comando"] for _, m in s.recibidos if m[:8] == FIRMA]
    res["control_my_port_0"]["cerrada_en"] = s.cerrada_en
    await s.cerrar()
    return res


async def sonda_conexiones_ip() -> dict:
    """S4-12: máximo de conexiones entrantes por IP (default 1; la tanda usa 64)."""
    res: dict = {}
    for nombre, (host, puerto) in (("suelto_default", SUELTO), ("nodo_64", ("10.88.0.10", 18080))):
        conns = []
        sondas = []
        errores = []
        for i in range(2):
            try:
                con = await Sonda.abrir_en(host, puerto)
                hs = await _handshake(con)
                sondas.append(con)
                conns.append({"handshake": (hs or {}).get("codigo"), "t": con.t()})
            except Exception as e:  # noqa: BLE001
                errores.append(f"{type(e).__name__}: {e}")
        await asyncio.sleep(5)
        res[nombre] = {"conexiones": conns, "errores": errores,
                       "cerradas_en": [c.cerrada_en for c in sondas]}
        for c in sondas:
            await c.cerrar()
    return res


async def sonda_bloques_invalidos() -> dict:
    """S4-11/S9-14: bloques inválidos por 2008 y 2004 no solicitado; ¿corte y ban?"""
    from dataclasses import replace
    res: dict = {}
    # blob inválido: versión no vigente (major 15)
    t = rpc("get_block_template",
            {"wallet_address": "44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7f2wfn3RVGQBEP3A",
             "reserve_size": 0})
    blob = bytes.fromhex(t["result"]["blocktemplate_blob"])
    b = bloque.parsear(blob)
    blob_mau = replace(b, major=b.major - 1).serializar()

    s = await Sonda.abrir()
    await _handshake(s)
    for i in range(3):
        await s.enviar(comandos.new_fluffy_block(blob_mau, ALTURA_ACTUAL + 100).serializar())
        await asyncio.sleep(4)
        res[f"2008_invalido_{i + 1}"] = {"cerrada_en": s.cerrada_en,
                                         "marcos": len(s.marcos_completos())}
        if s.cerrada_en is not None:
            break
    await s.cerrar()
    bans = rpc("get_bans")
    res["get_bans"] = bans
    if "result" in bans and bans["result"].get("bans"):
        rpc("set_bans", {"bans": [{"host": x["host"], "ban": False}
                                  for x in bans["result"]["bans"]]})
        res["desbaneado"] = True

    # 2004 no solicitado
    s = await Sonda.abrir()
    await _handshake(s)
    ids = headers(ALTURA_ACTUAL, ALTURA_ACTUAL - 1)
    cuerpo = epee.codificar({
        "blocks": epee.arreglo(epee.OBJECT, [{"block": blob}]),
        "current_blockchain_height": epee.u64(ALTURA_ACTUAL + 1)})
    await s.enviar(marco(2004, cuerpo, espera=0))
    await asyncio.sleep(4)
    res["2004_no_solicitado"] = {"cerrada_en": s.cerrada_en}
    await s.cerrar()
    return res


SONDAS = {
    "sin_datos": sonda_sin_datos,
    "inactivo_300": sonda_inactivo,
    "sync_sin_respuesta": sonda_sync_sin_respuesta,
    "idle_240": sonda_idle_240,
    "my_port": sonda_my_port,
    "conexiones_ip": sonda_conexiones_ip,
    "bloques_invalidos": sonda_bloques_invalidos,
}


async def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--sonda", action="append")
    a = p.parse_args()
    nombres = a.sonda or list(SONDAS)
    ruta = a.salida / "m5-tiempos.json"
    datos: dict = {}
    if ruta.exists():
        try:  # conserva las sondas de corridas anteriores (fusión)
            previos = json.loads(ruta.read_text())
            datos = {k: v for k, v in previos.items() if k != "generado"}
        except Exception:  # noqa: BLE001
            pass
    datos["generado"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for nombre in nombres:
        t0 = time.monotonic()
        try:
            datos[nombre] = await SONDAS[nombre]()
        except Exception as e:  # noqa: BLE001
            datos[nombre] = {"error": f"{type(e).__name__}: {e}"}
        print(f"== {nombre}: {round(time.monotonic() - t0, 1)} s", flush=True)
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False) + "\n")
    print("escrito", ruta)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))