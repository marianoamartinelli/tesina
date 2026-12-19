#!/usr/bin/env python3
"""Sondas Levin/epee/handshake/cadena del lote M5 de verificación (resultados/verificacion-regtest.md).

Corre dentro de tesina/monero-nodo:nodo-01 en la red evalplan-m5-net (ver m5_env.py):

    docker run --rm --name evalplan-m5-sonda-levin --network evalplan-m5-net \
      -v <EVAL>:/ev:ro -v <plan>/resultados/evidencia-regtest:/salida \
      -e EVAL_NODO=/ev/nodo -w /ev/plan/verificacion --entrypoint python3 \
      tesina/monero-nodo:nodo-01 sondas_m5_levin.py --salida /salida

Cada sonda abre conexiones nuevas a monerod (10.88.0.10:18080) y guarda la observación
cruda en m5-levin.json. No modifica nada del nodo. Variables de entorno:
M5_ALTURA (altura de la punta, default 221), M5_TOP_ID (id de la punta), M5_IDS (ids
separados por coma, para la sonda de 2004).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import struct
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NODO = Path(os.environ.get("EVAL_NODO", AQUI.parent.parent / "nodo"))
sys.path.insert(0, str(NODO))

from monero import comandos, epee  # noqa: E402

P2P = (os.environ.get("P2P_HOST", "10.88.0.10"), int(os.environ.get("P2P_PUERTO", "18080")))
ID_GENESIS = bytes.fromhex("418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3")
FIRMA = b"\x01\x21\x01\x01\x01\x01\x01\x01"
FIRMA_PS = bytes.fromhex("011101010101020101")
CUERPO_VACIO = FIRMA_PS + b"\x00"  # sección raíz de 0 entradas: 10 bytes


def marco(comando: int, cuerpo: bytes = b"", espera: int = 1, codigo: int = 0,
          flags: int = 1, version: int = 1) -> bytes:
    """Un marco Levin crudo (encabezado de 33 bytes + cuerpo)."""
    return (FIRMA + struct.pack("<Q", len(cuerpo)) + bytes([espera])
            + struct.pack("<IiII", comando, codigo, flags, version) + cuerpo)


def sync(altura: int | None = None, top_version: int = 16, top_id: bytes | None = None) -> dict:
    altura = altura or int(os.environ.get("M5_ALTURA", "221")) + 1
    return comandos.core_sync_data(altura, 1, top_id or bytes(32), top_version)


def sync_body() -> bytes:
    """Sección CORE_SYNC_DATA codificada (sin la firma PS): varint de entradas + entradas."""
    return epee.codificar(sync())[len(FIRMA_PS):]


def handshake_body(nodo: dict | None = None, sync_: dict | None = None) -> bytes:
    return epee.codificar({"node_data": nodo or comandos.basic_node_data(peer_id=0x5EED1234),
                           "payload_data": sync_ or sync()})


def _blob_u64(vals: list[int]) -> bytes:
    return b"".join(struct.pack("<Q", v) for v in vals)


def _a_bytes(v) -> bytes:
    return bytes.fromhex(v) if isinstance(v, str) else bytes(v)


async def esperar_2006(s: "Sonda", timeout: float = 15) -> bytes | None:
    """Barre los marcos nuevos hasta encontrar un 2006 (puede llegar antes o después
    de la respuesta de handshake en el cable)."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        nuevos, _ = s.marcos_desde()
        pedido = next((m for m in nuevos if m[:8] == FIRMA
                       and resumen_marco(m)["comando"] == 2006), None)
        if pedido:
            return pedido
        if s.cerrada_en is not None:
            return None
        await asyncio.sleep(0.3)
    return None


class Sonda:
    """Conexión cruda; recolecta los bytes recibidos con instante y parsea marcos."""

    def __init__(self) -> None:
        self.recibidos: list[tuple[float, bytes]] = []
        self.cerrada_en: float | None = None
        self.t0 = time.monotonic()
        self.buffer = b""
        self.consumido = 0
        self.tarea: asyncio.Task | None = None

    @classmethod
    async def abrir(cls, timeout: float = 10) -> "Sonda":
        s = cls()
        s.r, s.w = await asyncio.wait_for(asyncio.open_connection(*P2P), timeout)
        s.t0 = time.monotonic()
        s.tarea = asyncio.create_task(s._leer())
        return s

    def t(self) -> float:
        return round(time.monotonic() - self.t0, 2)

    @classmethod
    async def abrir_en(cls, host: str, puerto: int, timeout: float = 10) -> "Sonda":
        s = cls()
        s.r, s.w = await asyncio.wait_for(asyncio.open_connection(host, puerto), timeout)
        s.t0 = time.monotonic()
        s.tarea = asyncio.create_task(s._leer())
        return s

    async def _leer(self) -> None:
        try:
            while datos := await self.r.read(1 << 20):
                self.buffer += datos
                self.recibidos.append((self.t(), datos))
        except (ConnectionError, OSError):
            pass
        finally:
            self.cerrada_en = self.t()

    async def enviar(self, datos: bytes) -> None:
        self.w.write(datos)
        await self.w.drain()

    def marcos_desde(self, offset: int | None = None) -> tuple[list[bytes], int]:
        """Marcos Levin completos desde `offset` (default: `consumido`) y nuevo offset."""
        offset = self.consumido if offset is None else offset
        salida, pos = [], offset
        while pos + 33 <= len(self.buffer):
            if self.buffer[pos:pos + 8] != FIRMA:
                break
            cb = struct.unpack("<Q", self.buffer[pos + 8:pos + 16])[0]
            if pos + 33 + cb > len(self.buffer):
                break
            salida.append(self.buffer[pos:pos + 33 + cb])
            pos += 33 + cb
        return salida, pos

    def marcos_completos(self) -> list[bytes]:
        """Todos los marcos completos del buffer (desde el inicio)."""
        return self.marcos_desde(0)[0]

    async def esperar_marcos(self, n: int = 1, timeout: float = 8) -> list[bytes]:
        """Espera n marcos nuevos (después de `consumido`) y lo avanza hasta el último."""
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            nuevos, pos = self.marcos_desde()
            if len(nuevos) >= n:
                self.consumido = pos
                return nuevos[:n]
            try:
                await asyncio.wait_for(asyncio.shield(self.tarea), 0.5)
                nuevos, _ = self.marcos_desde()
                self.consumido = len(self.buffer)
                return nuevos
            except asyncio.TimeoutError:
                continue
        nuevos, pos = self.marcos_desde()
        self.consumido = pos
        return nuevos

    async def cerrar(self) -> None:
        try:
            self.w.close()
            await self.w.wait_closed()
        except OSError:
            pass
        if self.tarea:
            self.tarea.cancel()
            await asyncio.gather(self.tarea, return_exceptions=True)


def resumen_marco(m: bytes) -> dict:
    if len(m) < 33 or m[:8] != FIRMA:
        return {"crudo_hex": m[:64].hex(), "tam": len(m)}
    cb = struct.unpack("<Q", m[8:16])[0]
    return {"comando": struct.unpack("<I", m[17:21])[0], "tam": len(m), "cb": cb,
            "espera": m[16], "codigo": struct.unpack("<i", m[21:25])[0],
            "flags": struct.unpack("<I", m[25:29])[0], "version": struct.unpack("<I", m[29:33])[0],
            "cuerpo_hex": m[33:33 + min(cb, 96)].hex()}


async def handshake_ok(s: Sonda, **kw) -> dict:
    await s.enviar(marco(1001, handshake_body(**kw)))
    ms = await s.esperar_marcos(1, 8)
    return {"respuesta": resumen_marco(ms[0]) if ms and ms[0][:8] == FIRMA else None,
            "t": s.t()}


def fragmentar(interno: bytes, tamaños: list[int]) -> list[bytes]:
    """Fragmenta un mensaje Levin interno en tramas BEGIN/CONTINUE/END de esos tamaños."""
    trozos, pos = [], 0
    for t in tamaños:
        trozos.append(interno[pos:pos + t])
        pos += t
    if pos != len(interno):
        raise ValueError("los tamaños no cubren el mensaje interno")
    salida = []
    for i, tr in enumerate(trozos):
        flags = 4 if i == 0 else (8 if i == len(trozos) - 1 else 0)
        salida.append(marco(0, tr, espera=0, flags=flags))
    return salida


# ---------------------------------------------------------------- sondas

async def sonda_frag_ping() -> dict:
    """S1-10..S1-14: marcadores de fragmentación y reensamblado, con ping interno."""
    res: dict = {}
    interno = marco(1003, CUERPO_VACIO)  # pedido 1003 de cuerpo vacío (43 bytes)

    async def caso(nombre: str, tramas: list[bytes], espera_respuesta: bool = True) -> None:
        s = await Sonda.abrir()
        hs = await handshake_ok(s)
        entrada: dict = {"handshake_codigo": (hs["respuesta"] or {}).get("codigo")}
        await s.enviar(b"".join(tramas))
        if espera_respuesta:
            ms = await s.esperar_marcos(1, 8)
            entrada["respuesta"] = (resumen_marco(ms[0])
                                    if ms and ms[0][:8] == FIRMA else None)
            entrada["t_respuesta"] = s.t()
        else:
            await asyncio.sleep(2)
        # prueba de vida: ping válido; si responde, la conexión sigue
        await s.enviar(marco(1003, CUERPO_VACIO))
        ms = await s.esperar_marcos(1, 5)
        entrada["vida_despues"] = bool(ms and ms[0][:8] == FIRMA
                                       and resumen_marco(ms[0])["comando"] == 1003)
        entrada["cerrada_en"] = s.cerrada_en
        await s.cerrar()
        res[nombre] = entrada

    await caso("frag2_begin_end", fragmentar(interno, [20, 23]))
    await caso("frag3_begin_cont_end", fragmentar(interno, [10, 10, 23]))
    frag2 = fragmentar(interno, [20, 23])
    frag2[1] = marco(0, interno[20:] + bytes(16), espera=0, flags=8)  # padding externo
    await caso("frag_con_padding", frag2)
    await caso("frag_command_no_cero",
               [marco(12345, interno[:20], espera=0, flags=4),
                marco(12345, interno[20:], espera=0, flags=8)])
    await caso("frag_htrd_1",
               [marco(0, interno[:20], espera=1, flags=4),
                marco(0, interno[20:], espera=1, flags=8)])
    await caso("ruido_command_0", [marco(0, bytes(40), espera=0, flags=12)],
               espera_respuesta=False)
    await caso("ruido_command_5555", [marco(5555, bytes(40), espera=0, flags=12)],
               espera_respuesta=False)
    interno_mau = interno[:8] + struct.pack("<Q", 100) + interno[16:]  # cb=100, datos 43
    await caso("frag_cb_grande_que_datos", fragmentar(interno_mau, [20, 23]),
               espera_respuesta=False)
    await caso("frag_menos_de_33_bytes", [marco(0, bytes(10), espera=0, flags=8)],
               espera_respuesta=False)
    return res


async def sonda_comando_desconocido() -> dict:
    """S1-21: invoke de comando desconocido (discrepancia −6 vs −3)."""
    res: dict = {}
    s = await Sonda.abrir()
    await handshake_ok(s)
    for cmd in (1099, 999999):
        await s.enviar(marco(cmd, CUERPO_VACIO))
        ms = await s.esperar_marcos(1, 6)
        res[f"request_{cmd}"] = (resumen_marco(ms[0])
                                 if ms and ms[0][:8] == FIRMA else None)
    n_antes = s.consumido
    await s.enviar(marco(1098, CUERPO_VACIO, espera=0))
    await asyncio.sleep(3)
    nuevos, _ = s.marcos_desde()
    res["notify_1098"] = {"marcos_nuevos": len(nuevos), "cerrada_en": s.cerrada_en,
                          "consumido_antes": n_antes}
    await s.enviar(marco(1003, CUERPO_VACIO))
    ms = await s.esperar_marcos(1, 5)
    res["vida_despues"] = bool(ms and ms[0][:8] == FIRMA)
    await s.cerrar()
    return res


async def sonda_admin_pre_handshake() -> dict:
    """S1-42: 1003/1007 antes del handshake; el handshake no se invierte."""
    s = await Sonda.abrir()
    res: dict = {}
    await s.enviar(marco(1003, CUERPO_VACIO))
    ms = await s.esperar_marcos(1, 6)
    res["ping_sin_handshake"] = (resumen_marco(ms[0])
                                 if ms and ms[0][:8] == FIRMA else None)
    await s.enviar(marco(1007, CUERPO_VACIO))
    ms = await s.esperar_marcos(1, 6)
    res["support_flags_sin_handshake"] = (resumen_marco(ms[0])
                                          if ms and ms[0][:8] == FIRMA else None)
    await s.enviar(marco(1001, handshake_body()))
    ms = await s.esperar_marcos(1, 8)
    res["handshake"] = resumen_marco(ms[0]) if ms and ms[0][:8] == FIRMA else None
    await asyncio.sleep(3)
    res["comandos_recibidos"] = [
        {"comando": resumen_marco(m).get("comando"), "espera": resumen_marco(m).get("espera"),
         "flags": resumen_marco(m).get("flags")}
        for _, m in s.recibidos if m[:8] == FIRMA]
    # una invitación sería un 1001 PEDIDO (espera=1) enviado por monerod; la respuesta
    # del nuestro es un 1001 con espera=0 y flags=2
    res["monerod_envio_1001_como_invitacion"] = any(
        resumen_marco(m).get("comando") == 1001 and resumen_marco(m).get("espera")
        for _, m in s.recibidos if m[:8] == FIRMA)
    await s.cerrar()
    return res


async def sonda_htrd() -> dict:
    """S1-43: lectura de have_to_return_data (00 falso; cualquier otro byte verdadero)."""
    res: dict = {}
    for byte in (0x02, 0xFF, 0x00):
        s = await Sonda.abrir()
        await s.enviar(marco(1001, handshake_body(), espera=byte))
        ms = await s.esperar_marcos(1, 8)
        res[f"htrd_{byte:02x}"] = {
            "respuesta": resumen_marco(ms[0]) if ms and ms[0][:8] == FIRMA else None,
            "cerrada_en": s.cerrada_en, "t": s.t()}
        await s.cerrar()
    return res


async def sonda_limite_pre_handshake() -> dict:
    """S1-18: límite global pre-handshake (262144) y límites por comando.

    El chequeo de tamaño ocurre al parsear el encabezado: `m_cb > min(m_max_packet_size,
    get_max_bytes(comando))` ⇒ corte inmediato. Pre-handshake m_max_packet_size =
    LEVIN_INITIAL_MAX_PACKET_SIZE = 262144; get_max_bytes(2006) = 512 KiB,
    get_max_bytes(1001) = 64 KiB.
    """
    res: dict = {}

    async def caso(nombre: str, comando: int, cb: int, espera_cierre: float = 4) -> None:
        s = await Sonda.abrir()
        cab = (FIRMA + struct.pack("<Q", cb) + b"\x01"
               + struct.pack("<IiII", comando, 0, 1, 1))
        await s.enviar(cab)
        t = await esperar_cierre_local(s, espera_cierre)
        res[nombre] = {"comando": comando, "cb": cb, "cerrada_en": s.cerrada_en,
                       "marcos": len(s.marcos_completos())}
        await s.cerrar()

    async def esperar_cierre_local(s: Sonda, limite: float) -> float | None:
        t0 = time.monotonic()
        while time.monotonic() - t0 < limite and s.cerrada_en is None:
            await asyncio.sleep(0.2)
        return s.cerrada_en

    # 2006 (tope por comando 512 KiB): el límite global 262144 decide
    await caso("pre_hs_2006_cb_262144", 2006, 262144)   # pasa el chequeo de tamaño
    await caso("pre_hs_2006_cb_262145", 2006, 262145)   # supera el global → corte
    # 1001 (tope por comando 64 KiB): corte antes incluso que el global
    await caso("pre_hs_1001_cb_65536", 1001, 65536)
    await caso("pre_hs_1001_cb_65537", 1001, 65537)
    return res


async def sonda_limite_post_handshake() -> dict:
    """S1-17: límite global post-handshake (100 000 000) y límites por comando.

    Post-handshake m_max_packet_size = LEVIN_DEFAULT_MAX_PACKET_SIZE = 100 000 000.
    2001 tiene tope por comando de 128 MB: el global decide. 1003 tiene 4096: el
    comando decide (corte por debajo del global).
    """
    res: dict = {}

    async def caso(nombre: str, comando: int, cb: int) -> None:
        s = await Sonda.abrir()
        await handshake_ok(s)
        cab = (FIRMA + struct.pack("<Q", cb) + b"\x01"
               + struct.pack("<IiII", comando, 0, 1, 1))
        await s.enviar(cab)
        t0 = time.monotonic()
        while time.monotonic() - t0 < 4 and s.cerrada_en is None:
            await asyncio.sleep(0.2)
        res[nombre] = {"comando": comando, "cb": cb, "cerrada_en": s.cerrada_en}
        await s.cerrar()

    await caso("post_hs_2001_cb_100000000", 2001, 100_000_000)  # igual al global: pasa
    await caso("post_hs_2001_cb_100000001", 2001, 100_000_001)   # supera el global → corte
    await caso("post_hs_1003_cb_4096", 1003, 4096)               # igual al tope del comando
    await caso("post_hs_1003_cb_4097", 1003, 4097)               # supera el tope → corte
    return res


async def sonda_limite_fragmentos() -> dict:
    """S1-16: buffer de reensamblado de fragmentos > 100 000 000 → corte.

    Tramas CONTINUE (flags 0, comando 0) de 1 MiB de cuerpo; el buffer acumula y el
    chequeo de handle_recv (`cb > max - cache - fragment_buffer`) corta al superarlo.
    """
    s = await Sonda.abrir()
    await handshake_ok(s)
    mib = 1 << 20
    await s.enviar(marco(0, bytes(mib), espera=0, flags=4))  # BEGIN de 1 MiB
    enviados = mib
    trozo = bytes(mib)
    n_frames = 1
    while enviados <= 102 * mib and s.cerrada_en is None:
        await s.enviar(marco(0, trozo, espera=0, flags=0))  # CONTINUE
        enviados += mib
        n_frames += 1
        await asyncio.sleep(0.01)
    await asyncio.sleep(2)
    res = {"frames_1mib_enviados": n_frames, "bytes_cuerpo_aprox": enviados,
           "cerrada_en": s.cerrada_en}
    await s.cerrar()
    return res


async def sonda_cadena_genesis() -> dict:
    """S1-50: 2006 con sólo el génesis → 2007 con total_height 1 y sin cuerpos."""
    s = await Sonda.abrir()
    await handshake_ok(s)
    await s.enviar(marco(2006, epee.codificar({"block_ids": ID_GENESIS, "prune": False}),
                         espera=0))
    ms = await s.esperar_marcos(1, 10)
    res: dict = {}
    if ms and ms[0][:8] == FIRMA:
        m = ms[0]
        cb = struct.unpack("<Q", m[8:16])[0]
        res["marco"] = resumen_marco(m)
        try:
            cuerpo = epee.decodificar(m[33:33 + cb], tipado=True)
            res["cuerpo"] = json.loads(json.dumps(epee.a_json(cuerpo)))
            res["cuerpo_tipos"] = ({k: v.tipo for k, v in cuerpo.items()}
                                   if isinstance(cuerpo, dict) else None)
        except Exception as e:  # noqa: BLE001
            res["cuerpo_error"] = f"{type(e).__name__}: {e}"
    else:
        res["sin_respuesta"] = True
    await s.cerrar()
    return res


async def sonda_cadena_sin_genesis() -> dict:
    """S1-51: (a) nuestro 2006 sin génesis; (b) el 2006 de monerod respondido sin génesis."""
    res: dict = {}
    # (a) pedimos la cadena con un locator que no termina en génesis
    s = await Sonda.abrir()
    await handshake_ok(s)
    await s.enviar(marco(2006, epee.codificar({"block_ids": bytes(range(32)),
                                               "prune": False}), espera=0))
    await asyncio.sleep(6)
    res["a_locator_sin_genesis"] = {"marcos": len(s.marcos_completos()),
                                    "cerrada_en": s.cerrada_en}
    await s.cerrar()
    # (b) anunciamos una cadena más larga; monerod pide historia; respondemos sin génesis
    s = await Sonda.abrir()
    top_id = bytes.fromhex(os.environ.get("M5_TOP_ID", "0" * 64))
    await s.enviar(marco(1001, handshake_body(sync_=sync(10000, 16, top_id))))
    ms = await s.esperar_marcos(1, 8)
    res["b_handshake"] = resumen_marco(ms[0]) if ms and ms[0][:8] == FIRMA else None
    pedido = await esperar_2006(s, 80)
    res["b_recibio_2006"] = bool(pedido)
    res["b_cerrada_en"] = s.cerrada_en
    if pedido:
        cuerpo = epee.codificar({
            "start_height": epee.u64(9999), "total_height": epee.u64(10000),
            "cumulative_difficulty": epee.u64(10000),
            "cumulative_difficulty_top64": epee.u64(0),
            "m_block_ids": bytes(32),  # un id falso (no génesis)
            "m_block_weights": _blob_u64([1])})
        await s.enviar(marco(2007, cuerpo, espera=0))
        await asyncio.sleep(5)
        res["b_tras_2007_sin_genesis"] = {
            "marcos": [resumen_marco(m) for m in s.marcos_completos()][-2:],
            "cerrada_en": s.cerrada_en}
    await s.cerrar()
    return res


async def sonda_epee_tipos() -> dict:
    """S2-02/03/04/07/09/15/14: marcas de tipo, versión inválida, conteos, profundidad."""

    async def caso(nombre: str, cuerpo: bytes) -> None:
        s = await Sonda.abrir()
        hs = await handshake_ok(s)
        entrada: dict = {"handshake_codigo": (hs["respuesta"] or {}).get("codigo")}
        await s.enviar(marco(1002, cuerpo))
        ms = await s.esperar_marcos(1, 6)
        entrada["respuesta"] = (resumen_marco(ms[0])
                                if ms and ms[0][:8] == FIRMA else None)
        entrada["cerrada_en"] = s.cerrada_en
        await s.cerrar()
        res[nombre] = entrada

    res: dict = {}

    def seccion_1002(campo_x: bytes) -> bytes:
        """Cuerpo 1002: payload_data válido + una entrada extra `x` con el campo crudo."""
        return (FIRMA_PS + b"\x04"                       # varint(1): una entrada
                + b"\x0cpayload_data" + b"\x0c" + sync_body()
                + campo_x)

    def entrada(tipo: int, valor: bytes) -> bytes:
        return b"\x01x" + bytes([tipo]) + valor

    # marcas 1-4 (enteros con signo), 7 (uint16), 9 (double) en el campo extra `x`
    await caso("tipo1_int64", seccion_1002(entrada(epee.INT64, struct.pack("<q", -5))))
    await caso("tipo2_int32", seccion_1002(entrada(epee.INT32, struct.pack("<i", -5))))
    await caso("tipo3_int16", seccion_1002(entrada(epee.INT16, struct.pack("<h", -5))))
    await caso("tipo4_int8", seccion_1002(entrada(epee.INT8, struct.pack("<b", -5))))
    await caso("tipo7_uint16", seccion_1002(entrada(epee.UINT16, struct.pack("<H", 5))))
    await caso("tipo9_double", seccion_1002(entrada(epee.DOUBLE, struct.pack("<d", 1.5))))
    # tipo 13 (ARRAY) como valor de un campo: con flag de arreglo adentro y sin él
    await caso("tipo13_array_u64", seccion_1002(
        entrada(epee.ARRAY, b"\x85\x08" + struct.pack("<QQ", 7, 8))))
    await caso("tipo13_sin_flag_adentro", seccion_1002(
        entrada(epee.ARRAY, b"\x05\x08" + struct.pack("<QQ", 7, 8))))
    # firma/version inválida de portable storage (el encabezado PS es firma 4+4 y versión 1;
    # load_from_binary rechaza firma que no coincida o versión ≠ PORTABLE_STORAGE_FORMAT_VER)
    bueno = seccion_1002(entrada(epee.UINT64, struct.pack("<Q", 5)))
    await caso("version_ps_invalida", bueno[:8] + b"\x02")
    await caso("firma_ps_invalida", b"\x02" + bueno[1:])
    # cantidad de elementos mayor que los bytes restantes
    await caso("arreglo_cuenta_grande", seccion_1002(
        entrada(epee.UINT64 | 0x80, b"\x3c" + struct.pack("<Q", 7))))  # varint(15) > bytes

    # profundidad de anidamiento de secciones en el campo `x`
    def objeto_anidado(prof: int) -> bytes:
        # base: sección de 1 entrada "v" uint64; cada nivel agrega una sección "n" object
        valor = b"\x04\x01v\x06" + struct.pack("<Q", 5)
        for _ in range(prof - 1):
            valor = b"\x04\x01n\x0c" + valor
        return b"\x01x\x0c" + valor  # campo x: object

    for prof in (2, 50, 99, 100, 101, 120):
        await caso(f"anidamiento_{prof}", seccion_1002(objeto_anidado(prof)))
    return res


async def sonda_2007_fuera_de_rango() -> dict:
    """S5-02: monerod valida rangos de un 2007 recibido (start_height + N ≤ total_height)."""
    res: dict = {}

    def cuerpo_2007(start: int, total: int, n_ids: int) -> bytes:
        return epee.codificar({
            "start_height": epee.u64(start), "total_height": epee.u64(total),
            "cumulative_difficulty": epee.u64(total), "cumulative_difficulty_top64": epee.u64(0),
            "m_block_ids": ID_GENESIS + bytes(32) * (n_ids - 1),
            "m_block_weights": _blob_u64([1000] * n_ids)})

    # (a) 2007 no solicitado (sin 2006 previo)
    s = await Sonda.abrir()
    await handshake_ok(s)
    await s.enviar(marco(2007, cuerpo_2007(0, 1, 1), espera=0))
    await asyncio.sleep(3)
    res["a_no_solicitado"] = {
        "marcos_nuevos": [resumen_marco(m) for m in s.marcos_desde()[0]],
        "cerrada_en": s.cerrada_en}
    await s.cerrar()
    # (b) solicitado, con rango inválido: start_height + N > total_height
    s = await Sonda.abrir()
    top_id = bytes.fromhex(os.environ.get("M5_TOP_ID", "0" * 64))
    await s.enviar(marco(1001, handshake_body(sync_=sync(10000, 16, top_id))))
    ms = await s.esperar_marcos(1, 8)
    res["b_handshake"] = resumen_marco(ms[0]) if ms and ms[0][:8] == FIRMA else None
    pedido = await esperar_2006(s, 80)
    res["b_recibio_2006"] = bool(pedido)
    res["b_cerrada_en"] = s.cerrada_en
    if pedido:
        await s.enviar(marco(2007, cuerpo_2007(9000, 9001, 2), espera=0))
        await asyncio.sleep(4)
        res["b_rango_invalido"] = {"cerrada_en": s.cerrada_en,
                                   "marcos": [resumen_marco(m)
                                              for m in s.marcos_completos()][-2:]}
    await s.cerrar()
    return res


async def sonda_2004_orden() -> dict:
    """S5-06/S5-09: orden de las entradas de 2004 y presencia de txs con prune=false."""
    res: dict = {}
    ids = [bytes.fromhex(h) for h in os.environ.get("M5_IDS", "").split(",") if h]
    if len(ids) < 11:
        res["omitido"] = "faltan M5_IDS (se necesitan al menos 11 ids de la punta)"
        return res
    s = await Sonda.abrir()
    await handshake_ok(s)
    pedido = (ids[10], ids[2], ids[5])  # fuera de orden de altura
    await s.enviar(marco(2003, epee.codificar({"blocks": b"".join(pedido), "prune": False}),
                         espera=0))
    ms = await s.esperar_marcos(1, 15)
    res["pedido"] = [i.hex()[:16] for i in pedido]
    if ms and ms[0][:8] == FIRMA:
        m = ms[0]
        cb = struct.unpack("<Q", m[8:16])[0]
        try:
            cuerpo = epee.decodificar(m[33:33 + cb])
            blocks = cuerpo.get("blocks", [])
            res["comando"] = resumen_marco(m)["comando"]
            res["n_blocks"] = len(blocks)
            res["txs_presentes"] = ([bool(b.get("txs")) for b in blocks]
                                    if isinstance(blocks, list) else None)
            res["current_blockchain_height"] = cuerpo.get("current_blockchain_height")
            # orden de las entradas: id de cada blob devuelto
            from monero import bloque
            res["ids_devueltos"] = [
                bloque.parsear(_a_bytes(b["block"])).id().hex()[:16]
                for b in blocks if isinstance(b, dict) and "block" in b]
        except Exception as e:  # noqa: BLE001
            res["cuerpo_error"] = f"{type(e).__name__}: {e}"
    await s.cerrar()
    return res


async def sonda_2007_respondido() -> dict:
    """S1-51/S5-02: respondemos el 2006 que monerod pide tras el handshake.

    (a) 2007 con ids que no son la cadena de monerod (sin génesis): ¿corte?
    (b) 2007 con rango inválido: start_height + N > total_height: ¿corte?
    Además registra el invariant start+N ≤ total del 2006 recibido... (el 2006 es un
    pedido; el invariant se chequea en los 2007 que monerod emite, evidencia previa).
    """
    res: dict = {}

    async def conectar() -> tuple[Sonda, bytes | None]:
        s = await Sonda.abrir()
        await handshake_ok(s)
        # el 2006 puede llegar antes o después de la respuesta de handshake en el
        # cable: se barren los marcos nuevos hasta encontrarlo
        t0 = time.monotonic()
        while time.monotonic() - t0 < 15:
            nuevos, _ = s.marcos_desde()
            pedido = next((m for m in nuevos if m[:8] == FIRMA
                           and resumen_marco(m)["comando"] == 2006), None)
            if pedido:
                return s, pedido
            if s.cerrada_en is not None:
                return s, None
            await asyncio.sleep(0.3)
        return s, None

    def cuerpo_2007(start: int, total: int, ids_: list[bytes]) -> bytes:
        return epee.codificar({
            "start_height": epee.u64(start), "total_height": epee.u64(total),
            "cumulative_difficulty": epee.u64(total), "cumulative_difficulty_top64": epee.u64(0),
            "m_block_ids": b"".join(ids_),
            "m_block_weights": epee.arreglo(epee.UINT64, [epee.u64(1000)] * len(ids_))})

    # (a) ids ajenos (no la cadena de monerod, sin génesis)
    s, pedido = await conectar()
    res["a_recibio_2006"] = pedido is not None
    if pedido:
        await s.enviar(marco(2007, cuerpo_2007(0, 1, [bytes(range(32))]), espera=0))
        t0 = time.monotonic()
        while time.monotonic() - t0 < 6 and s.cerrada_en is None:
            await asyncio.sleep(0.5)
        res["a_ids_ajenos"] = {"cerrada_en": s.cerrada_en,
                               "marcos_nuevos": [resumen_marco(m)
                                                 for m in s.marcos_desde()[0]]}
    await s.cerrar()

    # (b) rango inválido: start + N > total (con ids plausibles para pasar los chequeos
    # previos: start_height=0, y N=2 con total_height=1)
    ids = [bytes.fromhex(h) for h in os.environ.get("M5_IDS", "").split(",") if h]
    s, pedido = await conectar()
    res["b_recibio_2006"] = pedido is not None
    if pedido:
        await s.enviar(marco(2007, cuerpo_2007(0, 1, ids[:1] + [bytes(range(32))]),
                            espera=0))
        t0 = time.monotonic()
        while time.monotonic() - t0 < 6 and s.cerrada_en is None:
            await asyncio.sleep(0.5)
        res["b_rango_invalido"] = {"cerrada_en": s.cerrada_en,
                                   "marcos_nuevos": [resumen_marco(m)
                                                     for m in s.marcos_desde()[0]]}
    await s.cerrar()
    return res


SONDAS = {
    "frag_ping": sonda_frag_ping,
    "comando_desconocido": sonda_comando_desconocido,
    "admin_pre_handshake": sonda_admin_pre_handshake,
    "htrd": sonda_htrd,
    "limite_pre_handshake": sonda_limite_pre_handshake,
    "limite_post_handshake": sonda_limite_post_handshake,
    "limite_fragmentos": sonda_limite_fragmentos,
    "cadena_genesis": sonda_cadena_genesis,
    "cadena_sin_genesis": sonda_cadena_sin_genesis,
    "epee_tipos": sonda_epee_tipos,
    "2007_fuera_de_rango": sonda_2007_fuera_de_rango,
    "2007_respondido": sonda_2007_respondido,
    "2004_orden": sonda_2004_orden,
}


async def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--sonda", action="append", help="sólo estas sondas (default: todas)")
    a = p.parse_args()
    nombres = a.sonda or list(SONDAS)
    ruta = a.salida / "m5-levin.json"
    datos: dict = {}
    if ruta.exists():
        try:  # conserva las sondas de corridas anteriores (fusión)
            previos = json.loads(ruta.read_text())
            datos = {k: v for k, v in previos.items() if k not in ("generado", "p2p")}
        except Exception:  # noqa: BLE001
            pass
    datos["generado"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    datos["p2p"] = f"{P2P[0]}:{P2P[1]}"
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