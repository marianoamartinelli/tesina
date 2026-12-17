"""Servicio RPC de sólo lectura del contrato (experimento-monero/README.md).

HTTP plancho sobre asyncio (biblioteca estándar): `POST /json_rpc`
(JSON-RPC 2.0: get_info, get_block_header_by_height, get_block_header_by_hash,
get_block), `POST /get_height` y `POST /get_transactions`. Cualquier otra ruta
es 404; un método JSON-RPC desconocido es el envelope de error -32601.

Los campos y los mensajes de error salen del contrato y de `evaluacion/nodo/
criterios.py` (criterio 5). El servidor consulta al nodo por la interfaz
`EstadoRPC` (la implementa `nodo.Nodo`):

    punta, altura_inicial, id_tope, dificultad_vigente, acumulada_punta
    bloque_por_altura(h) -> DatosBloque | None
    bloque_por_hash(hex) -> DatosBloque | None
    tx_por_id(hex) -> DatosTx | None
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

MAX_CUERPO = 4 * 1024 * 1024          # /get_transactions con muchos hashes
LONG_TERM_MIN, LONG_TERM_MAX = 176470, 510000
MSG_ALTURA_ALTA = ("Requested block height: {n} greater than current top block height: "
                   "{m}")
MSG_ALTURA_BAJA = "Requested block height: {n} is before the node's starting height: {m}"
MSG_HASH_DESCONOCIDO = "Internal error: can't get block by hash. Hash = {h}."


@dataclass
class DatosBloque:
    """Lo que el RPC necesita de un bloque aceptado (altura >= altura_inicial)."""
    altura: int
    id: bytes
    major: int
    minor: int
    timestamp: int
    prev_id: bytes
    nonce: int
    dificultad: int
    acumulada: int
    tamaño: int                # bytes de la serialización del bloque
    tx_hashes: list[bytes]
    miner_tx_hash: bytes
    reward: int
    miner_tx: dict             # el `miner_tx` del json, ya armado


@dataclass
class DatosTx:
    altura: int
    timestamp: int
    as_hex: str
    prunable_hash: str


class ErrorRPC(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


def wide(v: int) -> str:
    """El `wide_*` de monerod: '0x' + hex en minúscula sin ceros a la izquierda."""
    if v == 0:
        return "0x0"
    s = ""
    while v:
        s = "0123456789abcdef"[v & 0xF] + s
        v >>= 4
    return "0x" + s


def _partes_128(v: int) -> tuple[int, int, str]:
    return v & (2**64 - 1), v >> 64, wide(v)


class ServidorRPC:
    def __init__(self, estado) -> None:
        self.estado = estado

    # ------------------------------------------------------------ HTTP

    async def servir(self, host: str, puerto: int, parar: asyncio.Event) -> None:
        server = await asyncio.start_server(self._conectar, host, puerto)
        try:
            await parar.wait()
        finally:
            server.close()
            await server.wait_closed()

    async def _conectar(self, lector: asyncio.StreamReader,
                        escritor: asyncio.StreamWriter) -> None:
        try:
            estado, cuerpo = await self._leer_pedido(lector)
            if estado is None:
                await self._responder(escritor, 400, {"error": {"code": -32700,
                                                                "message": "Bad request"}})
                return
            ruta, metodo = estado
            if metodo != "POST":
                await self._responder(escritor, 405 if ruta in RUTAS else 404,
                                      {"error": {"code": -32601,
                                                 "message": "Method not found"}})
                return
            if ruta == "/json_rpc":
                codigo, datos = 200, self._json_rpc(cuerpo)
            elif ruta in ("/get_height", "/get_transactions"):
                codigo, datos = 200, self._rest(ruta, cuerpo)
            else:
                codigo, datos = 404, {"error": {"code": -32601, "message": "Method not found"}}
            await self._responder(escritor, codigo, datos)
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            try:
                escritor.close()
            except OSError:
                pass

    async def _leer_pedido(self, lector: asyncio.StreamReader):
        linea = await asyncio.wait_for(lector.readline(), 30)
        if not linea:
            return None, None
        partes = linea.decode("latin-1").split()
        if len(partes) != 3:
            return None, None
        metodo, ruta = partes[0], partes[1]
        largo = 0
        while True:
            encabezado = await asyncio.wait_for(lector.readline(), 30)
            if not encabezado or encabezado in (b"\r\n", b"\n"):
                break
            nombre, _, valor = encabezado.decode("latin-1").partition(":")
            if nombre.lower() == "content-length":
                largo = int(valor.strip())
        if largo > MAX_CUERPO:
            return None, None
        cuerpo = await asyncio.wait_for(lector.readexactly(largo), 30) if largo else b""
        return (ruta, metodo), cuerpo

    async def _responder(self, escritor: asyncio.StreamWriter, codigo: int,
                         datos: dict) -> None:
        cuerpo = json.dumps(datos).encode()
        razon = {200: b"OK", 400: b"Bad Request", 404: b"Not Found",
                 405: b"Method Not Allowed"}.get(codigo, b"OK")
        escritor.write(b"HTTP/1.1 %d %s\r\nContent-Type: application/json\r\n"
                       b"Content-Length: %d\r\nConnection: close\r\n\r\n%s"
                       % (codigo, razon, len(cuerpo), cuerpo))
        await escritor.drain()

    # ------------------------------------------------------------ JSON-RPC

    def _json_rpc(self, cuerpo: bytes) -> dict:
        try:
            pedido = json.loads(cuerpo)
        except ValueError:
            return {"error": {"code": -32700, "message": "Parse error"}}
        metodo = pedido.get("method")
        params = pedido.get("params") or {}
        if not isinstance(params, dict):
            params = {}
        try:
            if metodo == "get_info":
                return {"result": self._get_info()}
            if metodo == "get_block_header_by_height":
                return {"result": self._cabecera(self._altura(params.get("height")))}
            if metodo == "get_block_header_by_hash":
                return {"result": self._cabecera_hash(params.get("hash"))}
            if metodo == "get_block":
                return {"result": self._bloque(params)}
        except ErrorRPC as e:
            return {"error": {"code": e.code, "message": e.message}}
        return {"error": {"code": -32601, "message": "Method not found"}}

    def _altura(self, v) -> int:
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise ErrorRPC(-32602, "Invalid params")
        return v

    def _get_info(self) -> dict:
        e = self.estado
        d1, d2, dw = _partes_128(e.dificultad_vigente)
        c1, c2, cw = _partes_128(e.acumulada_punta)
        return {"status": "OK", "height": e.punta + 1,
                "top_block_hash": e.id_tope.hex(), "top_hash": "",
                "mainnet": e.red == "mainnet", "testnet": e.red == "testnet",
                "stagenet": e.red == "stagenet",
                "busy_syncing": False, "synchronized": True, "offline": False,
                "untrusted": False, "credits": 0, "tx_pool_size": 0,
                "difficulty": d1, "difficulty_top64": d2, "wide_difficulty": dw,
                "cumulative_difficulty": c1, "cumulative_difficulty_top64": c2,
                "wide_cumulative_difficulty": cw}

    def _cabecera(self, h: int) -> dict:
        e = self.estado
        if h > e.punta:
            raise ErrorRPC(-2, MSG_ALTURA_ALTA.format(n=h, m=e.punta))
        if h < e.altura_inicial:
            raise ErrorRPC(-2, MSG_ALTURA_BAJA.format(n=h, m=e.altura_inicial))
        b = e.bloque_por_altura(h)
        if b is None:
            raise ErrorRPC(-5, f"Internal error: can't get block at height: {h}")
        return self._armar_cabecera(b) | {"height": h}

    def _cabecera_hash(self, h: str) -> dict:
        b = self.estado.bloque_por_hash(h) if isinstance(h, str) else None
        if b is None:
            raise ErrorRPC(-5, MSG_HASH_DESCONOCIDO.format(h=h))
        return self._armar_cabecera(b)

    def _armar_cabecera(self, b: DatosBloque) -> dict:
        d1, d2, dw = _partes_128(b.dificultad)
        c1, c2, cw = _partes_128(b.acumulada)
        lt = min(max(b.tamaño, LONG_TERM_MIN), LONG_TERM_MAX)
        return {"block_header": {
            "major_version": b.major, "minor_version": b.minor, "timestamp": b.timestamp,
            "prev_hash": b.prev_id.hex(), "nonce": b.nonce, "hash": b.id.hex(),
            "height": b.altura, "depth": self.estado.punta - b.altura,
            "difficulty": d1, "difficulty_top64": d2,
            "cumulative_difficulty": c1, "cumulative_difficulty_top64": c2,
            "wide_cumulative_difficulty": cw, "wide_difficulty": dw,
            "block_size": b.tamaño, "block_weight": b.tamaño, "long_term_weight": lt,
            "num_txes": len(b.tx_hashes), "miner_tx_hash": b.miner_tx_hash.hex(),
            "reward": b.reward, "orphan_status": False, "pow_hash": ""},
            "status": "OK", "credits": 0, "top_hash": "", "untrusted": False}

    def _bloque(self, params: dict) -> dict:
        e = self.estado
        if "height" in params:
            h = self._altura(params["height"])
            if h > e.punta:
                raise ErrorRPC(-2, MSG_ALTURA_ALTA.format(n=h, m=e.punta))
            if h < e.altura_inicial:
                raise ErrorRPC(-2, MSG_ALTURA_BAJA.format(n=h, m=e.altura_inicial))
            b = e.bloque_por_altura(h)
        elif "hash" in params and isinstance(params["hash"], str):
            b = e.bloque_por_hash(params["hash"])
        else:
            raise ErrorRPC(-32602, "Invalid params")
        if b is None:
            raise ErrorRPC(-5, MSG_HASH_DESCONOCIDO.format(h=str(params.get("hash", ""))))
        cab = self._armar_cabecera(b)
        json_bloque = {"major_version": b.major, "minor_version": b.minor,
                       "timestamp": b.timestamp, "prev_id": b.prev_id.hex(),
                       "nonce": b.nonce, "miner_tx": b.miner_tx,
                       "tx_hashes": [t.hex() for t in b.tx_hashes]}
        return cab | {"json": json.dumps(json_bloque),
                      "miner_tx_hash": b.miner_tx_hash.hex(),
                      "tx_hashes": [t.hex() for t in b.tx_hashes]}

    # ------------------------------------------------------------ REST

    def _rest(self, ruta: str, cuerpo: bytes) -> dict:
        try:
            datos = json.loads(cuerpo) if cuerpo else {}
        except ValueError:
            datos = {}
        if not isinstance(datos, dict):
            datos = {}
        e = self.estado
        if ruta == "/get_height":
            return {"hash": e.id_tope.hex(), "height": e.punta + 1,
                    "status": "OK", "untrusted": False}
        # /get_transactions
        hashes = datos.get("txs_hashes")
        if not isinstance(hashes, list):
            hashes = []
        txs, perdidas = [], []
        punta = e.punta
        for h in hashes:
            if not isinstance(h, str):
                perdidas.append(h)
                continue
            t = e.tx_por_id(h)
            if t is None:
                perdidas.append(h)
                continue
            txs.append({"tx_hash": h, "as_hex": t.as_hex, "as_json": "",
                        "block_height": t.altura, "block_timestamp": t.timestamp,
                        "confirmations": punta - t.altura + 1,
                        "double_spend_seen": False, "in_pool": False,
                        "output_indices": [], "prunable_as_hex": "",
                        "prunable_hash": t.prunable_hash, "pruned_as_hex": ""})
        return {"status": "OK", "credits": 0, "top_hash": "", "untrusted": False,
                "txs": txs, "missed_tx": perdidas}


RUTAS = frozenset({"/json_rpc", "/get_height", "/get_transactions"})