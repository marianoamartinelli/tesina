#!/usr/bin/env python3
"""Sondas P2P contra el monerod de regtest de `regtest_plan.py` (dificultad fija 1, con
la cadena ya generada). Escribe `p2p.json` (resultado de cada sonda) y `mensajes-p2p.json`
(mensajes de monerod decodificados con el código de tipo de cada campo, recortados).

    sondas_p2p.py --salida DIR [--parte resto|keepalive] [--espera-keepalive 300]

Corre dentro de tesina/monero-nodo en la red evalplan-regtest (ver verificar.sh).
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

from comun import (DIRECCION, ID_GENESIS, Conexion, Evidencia, baneos, bloque, comandos,
                   desbanear_todo, epee, ids, levin, mensaje_json, rpc)

ESPERA = 8  # s para decidir si monerod cortó después de un mensaje


async def resultado(c: Conexion, espera: float = ESPERA) -> dict:
    """Qué pasó en la conexión durante `espera` s: corte, mensajes recibidos."""
    n0 = len(c.recibidos)
    cerro = await c.cerro_antes_de(espera)
    nuevos = [m for _, m in c.recibidos[n0:]
              if m.comando not in (comandos.NEW_FLUFFY_BLOCK, comandos.TIMED_SYNC)]
    return {"corta": cerro, "t_corte": c.cerrada_en,
            "recibidos": [{k: v for k, v in mensaje_json(m, corte=16).items()
                           if k in ("nombre", "codigo", "flags", "espera_respuesta", "tam", "cuerpo")}
                          for m in nuevos]}


async def conectado() -> tuple[Conexion, levin.Mensaje]:
    c = await Conexion().abrir()
    r = await c.handshake()
    if r is None:
        raise RuntimeError("handshake de control sin respuesta")
    return c, r


# ---------------------------------------------------------------- handshake

CAMPOS_NODE = ["network_id", "my_port", "rpc_port", "rpc_credits_per_hash", "peer_id",
               "support_flags"]
CAMPOS_SYNC = ["current_height", "cumulative_difficulty", "cumulative_difficulty_top64",
               "top_id", "top_version", "pruning_seed"]


async def handshake_control(ev: Evidencia, msgs: dict) -> None:
    c = await Conexion().abrir()
    enviado = comandos.handshake(comandos.basic_node_data(peer_id=c.peer_id), c.sync)
    await c.enviar(enviado)
    r = await c.esperar(comandos.HANDSHAKE, 10)
    msgs["handshake_enviado"] = mensaje_json(enviado)
    msgs["handshake_respuesta"] = mensaje_json(r, corte=32)
    d = epee.decodificar(r.cuerpo)
    info = rpc("get_info")
    ev["handshake_control"] = {
        "respuesta": True, "claves_raiz": list(d),
        "claves_node_data": list(d["node_data"]),
        "claves_payload_data": list(d["payload_data"]),
        "network_id_de_monerod": d["node_data"]["network_id"].hex(),
        "support_flags_de_monerod": d["node_data"].get("support_flags"),
        "current_height_de_monerod": d["payload_data"]["current_height"],
        "top_id_de_monerod": d["payload_data"]["top_id"].hex(),
        "top_version_de_monerod": d["payload_data"]["top_version"],
        "rpc_get_info": {k: info[k] for k in ("height", "top_block_hash", "cumulative_difficulty",
                                             "wide_cumulative_difficulty")},
        "rpc_version_punta": rpc("get_last_block_header")["block_header"]["major_version"],
        "pares_en_local_peerlist_new": [
            {"m_ip": p["adr"]["addr"].get("m_ip"), "m_port": p["adr"]["addr"].get("m_port"),
             "m_ip_bytes_le": (p["adr"]["addr"]["m_ip"]).to_bytes(4, "little").hex()
             if "m_ip" in p["adr"]["addr"] else None}
            for p in d.get("local_peerlist_new", [])],
    }
    await c.cerrar()


async def handshake_sin(campo: str | None, grupo: str | None) -> dict:
    c = await Conexion().abrir()
    nodo = comandos.basic_node_data(peer_id=c.peer_id)
    sync = dict(c.sync)
    raiz = {"node_data": nodo, "payload_data": sync}
    if grupo is None:
        del raiz[campo]
    else:
        del raiz[grupo][campo]
    r = await c.handshake(raiz=raiz, timeout=ESPERA)
    res = {"respuesta": r is not None}
    res.update(await resultado(c, 3))
    res["baneos_despues"] = baneos()
    desbanear_todo()
    await c.cerrar()
    return res


async def handshake_variantes(ev: Evidencia) -> None:
    sin = {}
    for g, campos in (("node_data", CAMPOS_NODE), ("payload_data", CAMPOS_SYNC)):
        for campo in campos:
            sin[f"{g}.{campo}"] = await handshake_sin(campo, g)
    for raiz in ("node_data", "payload_data"):
        sin[raiz] = await handshake_sin(raiz, None)
    ev["handshake_sin_campo"] = sin

    otros = {}
    for nombre, nid in (("testnet", comandos.NETWORK_ID_TESTNET),
                        ("stagenet", comandos.NETWORK_ID_STAGENET),
                        ("ceros", bytes(16))):
        c = await Conexion().abrir()
        r = await c.handshake(nodo=comandos.basic_node_data(nid, c.peer_id))
        otros[nombre] = {"network_id": nid.hex(), "respuesta": r is not None,
                         **(await resultado(c, 3))}
        await c.cerrar()
    ev["handshake_otro_network_id"] = otros

    # peer_id igual al de monerod (lo informa en su respuesta).
    c0, r0 = await conectado()
    propio = epee.decodificar(r0.cuerpo)["node_data"]["peer_id"]
    c = await Conexion().abrir()
    r = await c.handshake(nodo=comandos.basic_node_data(peer_id=propio))
    ev["handshake_peer_id_de_monerod"] = {"respuesta": r is not None, **(await resultado(c, 3))}
    await c.cerrar()
    await c0.cerrar()

    # Handshake como notificación (espera_respuesta = 0).
    c = await Conexion().abrir()
    m = comandos.handshake(comandos.basic_node_data(peer_id=c.peer_id), c.sync)
    m.espera_respuesta = False
    await c.enviar(m)
    ev["handshake_sin_espera_respuesta"] = await resultado(c)
    await c.cerrar()

    # Cuerpo que no es portable storage.
    c = await Conexion().abrir()
    await c.enviar(levin.pedido(comandos.HANDSHAKE, b"no es portable storage"))
    ev["handshake_cuerpo_invalido"] = await resultado(c)
    await c.cerrar()

    # Segundo handshake en la misma conexión.
    c, _ = await conectado()
    await c.enviar(comandos.handshake(comandos.basic_node_data(peer_id=c.peer_id), c.sync))
    ev["segundo_handshake"] = await resultado(c)
    await c.cerrar()

    # Bytes que no son Levin después del handshake.
    c, _ = await conectado()
    await c.enviar(os.urandom(40))
    ev["bytes_no_levin"] = await resultado(c)
    await c.cerrar()

    # request_chain antes del handshake.
    c = await Conexion().abrir()
    await c.enviar(comandos.request_chain([ID_GENESIS]))
    ev["request_chain_sin_handshake"] = await resultado(c)
    await c.cerrar()
    ev["baneos_tras_variantes"] = baneos()
    desbanear_todo()


async def ping_y_flags(ev: Evidencia, msgs: dict) -> None:
    # Ping en una conexión nueva, sin handshake (así lo usa monerod para sondear pares).
    c = await Conexion().abrir()
    await c.enviar(comandos.ping())
    r = await c.esperar(comandos.PING, ESPERA)
    msgs["ping_respuesta_sin_handshake"] = mensaje_json(r) if r else None
    ev["ping_sin_handshake"] = {"respuesta": r is not None, **(await resultado(c, 3))}
    await c.cerrar()
    c, rh = await conectado()
    await c.enviar(comandos.ping())
    r = await c.esperar(comandos.PING, ESPERA)
    msgs["ping_respuesta"] = mensaje_json(r) if r else None
    pid = epee.decodificar(rh.cuerpo)["node_data"]["peer_id"]
    ev["ping_con_handshake"] = {
        "respuesta": r is not None,
        "peer_id_igual_al_del_handshake": r is not None and epee.decodificar(r.cuerpo).get("peer_id") == pid}
    await c.enviar(levin.pedido(comandos.REQUEST_SUPPORT_FLAGS, epee.codificar({})))
    r = await c.esperar(comandos.REQUEST_SUPPORT_FLAGS, ESPERA)
    msgs["support_flags_respuesta"] = mensaje_json(r) if r else None
    ev["support_flags"] = {"respuesta": r is not None,
                           "valor": epee.decodificar(r.cuerpo).get("support_flags") if r else None}
    await c.cerrar()


# ---------------------------------------------------------------- mantener la conexión

async def keepalive(ev: Evidencia, msgs: dict, segundos: float) -> None:
    """Tres conexiones en paralelo: responde bien, no responde, responde con código 0."""
    async def una(nombre: str, responder: bool, codigo: int) -> dict:
        c, _ = await conectado()
        c.responder_timed_sync = responder
        c.codigo_respuesta = codigo
        cerro = await c.cerro_antes_de(segundos)
        ts = [t for t, m in c.recibidos if m.comando == comandos.TIMED_SYNC and not m.es_respuesta]
        otros = sorted({comandos.nombre(m.comando) for _, m in c.recibidos
                        if m.comando != comandos.TIMED_SYNC})
        if nombre == "responde" and ts:
            primero = next(m for _, m in c.recibidos if m.comando == comandos.TIMED_SYNC
                           and not m.es_respuesta)
            msgs["timed_sync_de_monerod"] = mensaje_json(primero)
        await c.cerrar()
        return {"timed_sync_recibidos_en_s": ts,
                "intervalos_s": [round(b - a, 2) for a, b in zip(ts, ts[1:])],
                "corta": cerro, "t_corte": c.cerrada_en, "otros_comandos_recibidos": otros,
                "observado_durante_s": segundos}

    res = await asyncio.gather(una("responde", True, 1), una("no_responde", False, 1),
                               una("codigo_0", True, 0))
    ev["keepalive"] = dict(zip(("responde", "no_responde", "responde_codigo_0"), res))

    # Timed sync enviado por nosotros: qué responde monerod.
    c, _ = await conectado()
    await c.enviar(comandos.timed_sync(c.sync))
    r = await c.esperar(comandos.TIMED_SYNC, ESPERA)
    msgs["timed_sync_respuesta"] = mensaje_json(r, corte=32) if r else None
    ev["timed_sync_nuestro"] = {"respuesta": r is not None,
                               "claves": list(epee.decodificar(r.cuerpo)) if r else None}
    await c.cerrar()


# ---------------------------------------------------------------- cadena y bloques

async def cadena(ev: Evidencia, msgs: dict) -> None:
    punta = rpc("get_info")["height"] - 1
    todos = ids(0, punta)
    assert todos[0] == ID_GENESIS

    async def pedir(historia: list[bytes]) -> dict:
        c, _ = await conectado()
        await c.enviar(comandos.request_chain(historia))
        r = await c.esperar(comandos.RESPONSE_CHAIN_ENTRY, 20)
        out: dict = {"respuesta": r is not None}
        if r is not None:
            d = epee.decodificar(r.cuerpo)
            recibidos = comandos.blob_a_hashes(d["m_block_ids"])
            inicio = d["start_height"]
            out.update({
                "claves": list(d), "start_height": inicio, "total_height": d["total_height"],
                "cantidad_ids": len(recibidos),
                "ids_coinciden_con_la_cadena_desde_start_height":
                    recibidos[:len(todos) - inicio] == todos[inicio:inicio + len(recibidos)],
                "bytes_m_block_weights": len(d.get("m_block_weights", b"")),
                "encabezado": {k: v for k, v in mensaje_json(r).items() if k != "cuerpo"},
            })
            out["_mensaje"] = r
        out.update(await resultado(c, 3))
        await c.cerrar()
        return out

    res = {"punta": punta}
    casos = {
        "solo_genesis": [ID_GENESIS],
        "alturas_100_50_genesis": [todos[100], todos[50], ID_GENESIS],
        "desconocido_y_genesis": [os.urandom(32), ID_GENESIS],
        "punta_menos_5_y_genesis": [todos[punta - 5], ID_GENESIS],
        "genesis_primero_100_al_final": [ID_GENESIS, todos[100]],
        "sin_genesis_100_50": [todos[100], todos[50]],
        "solo_desconocido": [os.urandom(32)],
    }
    for nombre, historia in casos.items():
        r = await pedir(historia)
        m = r.pop("_mensaje", None)
        if nombre == "solo_genesis" and m is not None:
            msgs["response_chain_entry"] = mensaje_json(m)
            d = epee.decodificar(m.cuerpo)
            pesos = d.get("m_block_weights", b"")
            r["primeros_pesos_u64_le"] = comandos.blob_a_u64(pesos[:8 * 4]) if pesos else None
            r["rpc_block_weight_alturas_0_a_3"] = [
                rpc("get_block_header_by_height", {"height": h})["block_header"]["block_weight"]
                for h in range(4)]
            r["rpc_cumulative_difficulty"] = rpc("get_info")["wide_cumulative_difficulty"]
            fb = bloque.parsear(d["first_block"]) if d.get("first_block") else None
            r["first_block"] = None if fb is None else {
                "altura": fb.altura, "es_el_de_start_height_mas_1": fb.id() == todos[d["start_height"] + 1]}
            r["cumulative_difficulty"] = d.get("cumulative_difficulty")
            r["cumulative_difficulty_top64"] = d.get("cumulative_difficulty_top64")
        res[nombre] = r
    ev["request_chain"] = res

    # get objects
    g = {}
    c, _ = await conectado()
    pedidos = todos[1:101]
    await c.enviar(comandos.request_get_objects(pedidos))
    r = await c.esperar(comandos.RESPONSE_GET_OBJECTS, 30)
    d = epee.decodificar(r.cuerpo)
    msgs["response_get_objects"] = mensaje_json(r)
    vuelta = [bloque.parsear(b["block"]).id() for b in d["blocks"]]
    g["100_ids"] = {"respuesta": True, "claves": list(d), "bloques": len(d["blocks"]),
                    "mismo_orden_que_el_pedido": vuelta == pedidos,
                    "claves_de_cada_bloque": sorted({k for b in d["blocks"] for k in b}),
                    "current_blockchain_height": d.get("current_blockchain_height"),
                    "punta_mas_1": punta + 1,
                    **(await resultado(c, 3))}
    raw = comandos.request_get_objects(todos[1:51])
    await c.enviar(raw)
    r = await c.esperar(comandos.RESPONSE_GET_OBJECTS, 30)
    g["50_ids_misma_conexion"] = {"respuesta": r is not None}
    desconocido = os.urandom(32)
    await c.enviar(comandos.request_get_objects([todos[5], desconocido]))
    r = await c.esperar(comandos.RESPONSE_GET_OBJECTS, 30)
    d = epee.decodificar(r.cuerpo) if r else {}
    g["conocido_y_desconocido"] = {
        "respuesta": r is not None, "bloques": len(d.get("blocks", [])),
        "missed_ids": [x.hex() for x in comandos.blob_a_hashes(d.get("missed_ids", b""))],
        "desconocido": desconocido.hex(), **(await resultado(c, 3))}
    await c.cerrar()

    c, _ = await conectado()
    m = levin.notificacion(comandos.REQUEST_GET_OBJECTS, epee.codificar(
        {"blocks": comandos.hashes_a_blob(todos[1:102]), "prune": False}))
    await c.enviar(m)
    g["101_ids"] = await resultado(c)
    await c.cerrar()
    ev["get_objects"] = g
    ev["baneos_tras_cadena"] = baneos()
    desbanear_todo()


async def historia_de_monerod(ev: Evidencia) -> None:
    """Handshake declarando una cadena más larga que la de monerod: monerod pide la cadena
    (2006) con su propia lista de ids; se traduce cada id a su altura."""
    punta = rpc("get_info")["height"] - 1
    altura_de = {i: h for h, i in enumerate(ids(0, punta))}
    c = await Conexion().abrir()
    sync = comandos.core_sync_data(punta + 1001, 10**12, os.urandom(32), 16)
    await c.handshake(sync=sync)
    m = await c.esperar(comandos.REQUEST_CHAIN, 20)
    res: dict = {"punta": punta, "recibido": m is not None}
    if m is not None:
        lista = comandos.blob_a_hashes(epee.decodificar(m.cuerpo)["block_ids"])
        alturas = [altura_de.get(i) for i in lista]
        res.update({"cantidad": len(lista), "alturas": alturas,
                    "distancia_a_la_punta": [None if a is None else punta - a for a in alturas]})
    await c.cerrar()
    ev["historia_de_monerod"] = res


async def bloque_nuevo(ev: Evidencia, msgs: dict) -> None:
    c, _ = await conectado()
    await asyncio.sleep(1)
    altura = rpc("get_info")["height"]  # altura del bloque que se va a generar
    rpc("generateblocks", {"amount_of_blocks": 1, "wallet_address": DIRECCION})
    r = await c.esperar(comandos.NEW_FLUFFY_BLOCK, 20)
    res: dict = {"recibido": r is not None, "altura_generada": altura}
    if r is not None:
        d = epee.decodificar(r.cuerpo)
        b = bloque.parsear(d["b"]["block"])
        cab = rpc("get_last_block_header")["block_header"]
        msgs["new_fluffy_block"] = mensaje_json(r)
        res.update({"claves": list(d), "claves_b": list(d["b"]),
                    "current_blockchain_height": d["current_blockchain_height"],
                    "id_coincide_con_rpc": b.id().hex() == cab["hash"], "altura_bloque": b.altura})
    await c.cerrar()
    ev["new_fluffy_block"] = res


async def comandos_en_log(ev: Evidencia) -> None:
    """Manda notificaciones 2001, 2002, 2009 y 2010 con cuerpo mínimo para que monerod
    las nombre en su log (net.p2p.msg); verificar.sh recorta ese log."""
    res = {}
    for cmd, cuerpo in ((2001, {"b": {"block": b"\x00"}, "current_blockchain_height": comandos.u64(1)}),
                        (2002, {"txs": [b"\x00"]}),
                        (2009, {"block_hash": bytes(32), "current_blockchain_height": comandos.u64(1),
                                "missing_tx_indices": b""}),
                        (2010, {"hashes": b""})):
        c, _ = await conectado()
        await c.enviar(levin.notificacion(cmd, epee.codificar(cuerpo)))
        res[str(cmd)] = await resultado(c, 4)
        await c.cerrar()
        desbanear_todo()
    ev["notificaciones_para_el_log"] = res


async def principal(salida: Path, parte: str, espera_keepalive: float) -> None:
    """`keepalive` corre en otro contenedor (otra IP): si una sonda de `resto` hace que
    monerod bloquee la IP, cierra todas sus conexiones."""
    import json
    msgs: dict = {}
    if parte == "keepalive":
        ev = Evidencia(salida / "p2p-keepalive.json")
        try:
            await keepalive(ev, msgs, espera_keepalive)
        finally:
            (salida / "mensajes-keepalive.json").write_text(json.dumps(msgs, indent=1) + "\n")
        return
    desbanear_todo()
    ev = Evidencia(salida / "p2p.json")
    try:
        await handshake_control(ev, msgs)
        await handshake_variantes(ev)
        await ping_y_flags(ev, msgs)
        await cadena(ev, msgs)
        await historia_de_monerod(ev)
        await bloque_nuevo(ev, msgs)
        await comandos_en_log(ev)
    finally:
        (salida / "mensajes-p2p.json").write_text(json.dumps(msgs, indent=1) + "\n")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--parte", choices=("resto", "keepalive"), default="resto")
    p.add_argument("--espera-keepalive", type=float, default=300)
    a = p.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)
    asyncio.run(principal(a.salida, a.parte, a.espera_keepalive))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
