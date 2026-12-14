"""Piezas comunes de las sondas: rutas, RPC, una conexión P2P cruda y el registro de
evidencia. Las sondas corren dentro de `tesina/monero-nodo` (Python 3.13 + randomx_native)
conectado a la red `evalplan-regtest`; ver `verificar.sh`."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NODO = Path(os.environ.get("EVAL_NODO", AQUI.parent.parent / "nodo"))
sys.path.insert(0, str(NODO))

from monero import bloque, comandos, epee, levin  # noqa: E402,F401

RPC = os.environ.get("RPC_REGTEST", "http://10.48.86.10:18081")
P2P = (os.environ.get("P2P_HOST", "10.48.86.10"), int(os.environ.get("P2P_PUERTO", "18080")))
ID_GENESIS = bytes.fromhex("418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3")
# Dirección de la red principal (la de evaluacion/nodo/monero/regtest.py); regtest la acepta.
DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")


# ---------------------------------------------------------------- RPC

def _post(url: str, cuerpo: dict, timeout: float) -> dict:
    pedido = urllib.request.Request(url, data=json.dumps(cuerpo).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        return json.loads(r.read())


def rpc(metodo: str, params: dict | None = None, timeout: float = 600) -> dict:
    """Resultado de un método JSON-RPC; con error, devuelve {"error": …}."""
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    r = _post(RPC + "/json_rpc", cuerpo, timeout)
    return {"error": r["error"]} if "error" in r else r["result"]


def rpc_otro(ruta: str, cuerpo: dict | None = None) -> dict:
    return _post(RPC + "/" + ruta, cuerpo or {}, 60)


def cabecera(altura: int, pow_hash: bool = False) -> dict:
    return rpc("get_block_header_by_height",
               {"height": altura, "fill_pow_hash": pow_hash})["block_header"]


def blob(altura: int) -> bytes:
    return bytes.fromhex(rpc("get_block", {"height": altura})["blob"])


def ids(desde: int, hasta: int) -> list[bytes]:
    """Ids de las alturas [desde, hasta] por get_block_headers_range."""
    salida = []
    for a in range(desde, hasta + 1, 1000):
        b = min(hasta, a + 999)
        hs = rpc("get_block_headers_range", {"start_height": a, "end_height": b})["headers"]
        salida += [bytes.fromhex(h["hash"]) for h in hs]
    return salida


def baneos() -> list:
    return rpc("get_bans").get("bans", [])


def desbanear_todo() -> None:
    bans = baneos()
    if bans:
        rpc("set_bans", {"bans": [{"host": b["host"], "ban": False} for b in bans]})


# ---------------------------------------------------------------- evidencia

def tipado_a_json(v, corte: int = 64):
    """Valor de `epee.decodificar(…, tipado=True)` → JSON con el código de tipo de cada
    campo. Los strings largos se recortan a `corte` bytes (se informa el largo)."""
    if isinstance(v, epee.Tipado):
        interno = tipado_a_json(v.valor, corte)
        return {"tipo": v.tipo, "valor": interno}
    if isinstance(v, dict):
        return {k: tipado_a_json(x, corte) for k, x in v.items()}
    if isinstance(v, list):
        if len(v) > 3:
            return [tipado_a_json(x, corte) for x in v[:3]] + [f"... {len(v)} elementos"]
        return [tipado_a_json(x, corte) for x in v]
    if isinstance(v, (bytes, bytearray)):
        b = bytes(v)
        return b.hex() if len(b) <= corte else f"{b[:corte].hex()}... ({len(b)} bytes)"
    return v


def encabezado_json(m: levin.Mensaje) -> dict:
    return {"comando": m.comando, "nombre": comandos.nombre(m.comando),
            "crudo_hex": (m.crudo or m.serializar())[:levin.TAM_ENCABEZADO].hex(),
            "tam": len(m.cuerpo), "espera_respuesta": m.espera_respuesta, "codigo": m.codigo,
            "flags": m.flags, "version": m.version}


def mensaje_json(m: levin.Mensaje, corte: int = 64) -> dict:
    d = encabezado_json(m)
    if m.cuerpo:
        try:
            d["cuerpo"] = tipado_a_json(epee.decodificar(m.cuerpo, tipado=True), corte)
        except epee.ErrorEpee as e:
            d["cuerpo_error"] = str(e)
        d["cuerpo_hex_inicio"] = m.cuerpo[:48].hex()
    return d


class Evidencia:
    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self.datos: dict = {"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    def __setitem__(self, clave: str, valor) -> None:
        self.datos[clave] = valor
        self.guardar()

    def guardar(self) -> None:
        self.ruta.write_text(json.dumps(self.datos, indent=1, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- conexión cruda

class Conexion:
    """Una conexión TCP con el lector Levin; registra lo recibido con su instante."""

    def __init__(self) -> None:
        self.lector = levin.Lector()
        self.cola: asyncio.Queue = asyncio.Queue()
        self.recibidos: list[tuple[float, levin.Mensaje]] = []
        self.t0 = time.monotonic()
        self.cerrada_en: float | None = None
        self.peer_id = 0x5EED0000 + int.from_bytes(os.urandom(3), "little")
        self.responder_timed_sync = True
        self.codigo_respuesta = 1
        self.sync = comandos.core_sync_data(1, 1, ID_GENESIS, 1)

    async def abrir(self, host: str = P2P[0], puerto: int = P2P[1]) -> "Conexion":
        self.r, self.w = await asyncio.wait_for(asyncio.open_connection(host, puerto), 10)
        self.t0 = time.monotonic()
        self.tarea = asyncio.create_task(self._leer())
        return self

    def t(self) -> float:
        return round(time.monotonic() - self.t0, 2)

    async def _leer(self) -> None:
        try:
            while datos := await self.r.read(65536):
                for m in self.lector.alimentar(datos):
                    self.recibidos.append((self.t(), m))
                    if (m.comando == comandos.TIMED_SYNC and m.espera_respuesta
                            and not m.es_respuesta and self.responder_timed_sync):
                        await self.enviar(levin.respuesta(
                            comandos.TIMED_SYNC, epee.codificar({"payload_data": self.sync}),
                            codigo=self.codigo_respuesta))
                        continue
                    await self.cola.put(m)
        except (ConnectionError, OSError, levin.ErrorLevin):
            pass
        finally:
            self.cerrada_en = self.t()
            await self.cola.put(None)

    async def enviar(self, m: levin.Mensaje | bytes) -> None:
        try:
            self.w.write(m if isinstance(m, bytes) else m.serializar())
            await self.w.drain()
        except (ConnectionError, OSError):
            pass

    async def esperar(self, comando: int | None = None, timeout: float = 10) -> levin.Mensaje | None:
        """Próximo mensaje (con ese comando, si se da). None si se cerró o venció."""
        limite = time.monotonic() + timeout
        while (resto := limite - time.monotonic()) > 0:
            try:
                m = await asyncio.wait_for(self.cola.get(), resto)
            except asyncio.TimeoutError:
                return None
            if m is None:
                await self.cola.put(None)
                return None
            if comando is None or m.comando == comando:
                return m
        return None

    async def cerro_antes_de(self, segundos: float) -> bool:
        """Espera hasta `segundos` desde ahora; True si el par cerró la conexión."""
        try:
            await asyncio.wait_for(asyncio.shield(self.tarea), segundos)
        except asyncio.TimeoutError:
            return False
        return True

    async def handshake(self, nodo: dict | None = None, sync: dict | None = None,
                        raiz: dict | None = None, timeout: float = 10) -> levin.Mensaje | None:
        if raiz is None:
            raiz = {"node_data": nodo or comandos.basic_node_data(peer_id=self.peer_id),
                    "payload_data": sync or self.sync}
        await self.enviar(levin.pedido(comandos.HANDSHAKE, epee.codificar(raiz)))
        return await self.esperar(comandos.HANDSHAKE, timeout)

    async def cerrar(self) -> None:
        self.w.close()
        try:
            await self.w.wait_closed()
        except OSError:
            pass
        self.tarea.cancel()
        await asyncio.gather(self.tarea, return_exceptions=True)
