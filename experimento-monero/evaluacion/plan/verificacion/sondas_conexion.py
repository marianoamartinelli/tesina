#!/usr/bin/env python3
"""Sondas de mantenimiento de conexión: dialecto del 1002 y variantes de handshake.

Continuación del keepalive de `sondas_p2p.py` (H-ka-04..12), con los casos que
quedaron abiertos tras el diagnóstico de la piloto del 2026-12-16:

  * `variantes` (rápidas): handshake con flags de Levin 0 (el caso de high-r1) y
    handshake con `top_version: 0` contra el valor correcto (la mayor versión de
    la punta) a altura real del regtest.
  * `dialecto` (paralelo, `--espera-dialecto` s): conexiones que responden bien
    los timed syncs del par. Una además manda su propio 1002 como notificación
    (lo que hacían los nodos generados; el `Unknown command:1002` del log de
    mainnet), otra como pedido, y una responde con los campos de `payload_data`
    en orden inverso.

    sondas_conexion.py --salida DIR [--espera-dialecto 200]

Escribe `p2p-conexion.json` (resultado de cada caso) y `mensajes-conexion.json`
(mensajes decodificados). Corre dentro de tesina/monero-nodo en la red
evalplan-regtest (ver verificar.sh).
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from comun import (Conexion, Evidencia, comandos, epee, ids, levin, mensaje_json,
                   rpc)

ESPERA = 8          # s para esperar la respuesta de monerod a un pedido nuestro
OBS_VARIANTES = 30  # s para observar qué hace monerod con un handshake variante


def _orden_reverso(sync: dict) -> dict:
    """Los mismos campos en orden inverso (¿importa el orden en portable storage?)."""
    return dict(reversed(list(sync.items())))


def _resumen(c: Conexion) -> dict:
    """Timed syncs del par, respuestas 1002 recibidas y otros comandos."""
    syncs = [t for t, m in c.recibidos
             if m.comando == comandos.TIMED_SYNC and not m.es_respuesta]
    resp = next(((t, m) for t, m in c.recibidos
                 if m.comando == comandos.TIMED_SYNC and m.es_respuesta), None)
    otros = sorted({comandos.nombre(m.comando) for _, m in c.recibidos
                    if m.comando not in (comandos.TIMED_SYNC, comandos.HANDSHAKE)})
    return {"timed_sync_de_monerod_en_s": [round(t, 2) for t in syncs],
            "respuesta_1002": ({"t": round(resp[0], 2), "codigo": resp[1].codigo,
                                "flags": resp[1].flags} if resp else None),
            "otros_comandos": otros}


# ---------------------------------------------------------------- variantes

async def variantes(ev: Evidencia, msgs: dict) -> dict:
    """G: flags 0. H1/H2: top_version 0 contra la versión real de la punta."""
    altura = rpc("get_info")["height"] - 1  # punta: get_info.height cuenta punta+1
    punta_id = ids(altura, altura)[0]
    version_punta = rpc("get_last_block_header")["block_header"]["major_version"]
    ev["contexto_variantes"] = {"altura_regtest": altura, "version_punta": version_punta}
    out: dict = {}

    async def una(nombre: str, version_tope: int | None, flags: int | None) -> None:
        c = await Conexion().abrir()
        sync = comandos.core_sync_data(altura + 1, 1, punta_id,
                                       version_tope if version_tope is not None else 1)
        m = (levin.pedido(comandos.HANDSHAKE,
                          epee.codificar({"node_data":
                                          comandos.basic_node_data(peer_id=c.peer_id),
                                          "payload_data": sync}))
             if flags is None else
             levin.Mensaje(comandos.HANDSHAKE,
                           epee.codificar({"node_data":
                                           comandos.basic_node_data(peer_id=c.peer_id),
                                           "payload_data": sync}),
                           espera_respuesta=True, codigo=0, flags=flags))
        msgs[f"{nombre}_enviado"] = mensaje_json(m)
        await c.enviar(m)
        r = await c.esperar(comandos.HANDSHAKE, ESPERA)
        cerro = await c.cerro_antes_de(OBS_VARIANTES)
        d = {"respuesta": r is not None,
             "codigo_respuesta": r.codigo if r is not None else None,
             "corta": cerro, "t_corte": c.cerrada_en,
             "observado_durante_s": OBS_VARIANTES}
        if r is not None:
            msgs[f"{nombre}_respuesta"] = mensaje_json(r, corte=32)
        out[nombre] = d
        await c.cerrar()

    await una("handshake_flags0", None, 0)
    await una("handshake_top_version0", 0, None)
    await una("handshake_top_version_real", version_punta, None)
    return out


# ---------------------------------------------------------------- dialecto

async def _dialecto(modo: str, segundos: float, msgs: dict) -> dict:
    c, r = await _conectada_safe()
    envios: list[tuple[float, str]] = []

    async def _mandar(en: float) -> None:
        await asyncio.sleep(en)
        m = (levin.notificacion(comandos.TIMED_SYNC,
                                epee.codificar({"payload_data": c.sync}))
             if modo == "notificacion" else comandos.timed_sync(c.sync))
        msgs[f"nuestro_1002_{modo}"] = mensaje_json(m)
        await c.enviar(m)
        envios.append((c.t(), modo))

    if modo == "orden":
        c.sync = _orden_reverso(c.sync)
        msgs["respuesta_ordenada_enviada"] = mensaje_json(
            levin.respuesta(comandos.TIMED_SYNC, epee.codificar({"payload_data": c.sync})))
    else:
        await _mandar(2.0)
        if modo == "notificacion":
            asyncio.create_task(_mandar(62.0))  # segundo intento, tras un ciclo
    cerro = await c.cerro_antes_de(segundos)
    d = {"modo": modo, "envios_propios": envios, "corta": cerro,
         "t_corte": c.cerrada_en, "observado_durante_s": segundos, **_resumen(c)}
    await c.cerrar()
    return d


async def _conectada_safe() -> tuple[Conexion, levin.Mensaje]:
    c = await Conexion().abrir()
    r = await c.handshake()
    if r is None:
        raise RuntimeError("handshake de control sin respuesta")
    return c, r


async def principal(salida: Path, espera_dialecto: float) -> None:
    salida.mkdir(parents=True, exist_ok=True)
    ev = Evidencia(salida / "p2p-conexion.json")
    msgs: dict = {}

    def guardar_msgs() -> None:
        (salida / "mensajes-conexion.json").write_text(
            json.dumps(msgs, indent=1, ensure_ascii=False) + "\n")

    ev["variantes"] = await variantes(ev, msgs)
    guardar_msgs()
    res = await asyncio.gather(_dialecto("notificacion", espera_dialecto, msgs),
                               _dialecto("pedido", espera_dialecto, msgs),
                               _dialecto("orden", espera_dialecto, msgs))
    ev["dialecto"] = dict(zip(("notificacion", "pedido", "orden_reverso"), res))
    guardar_msgs()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--espera-dialecto", type=float, default=200.0)
    a = p.parse_args()
    asyncio.run(principal(a.salida, a.espera_dialecto))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())