"""Tests del propio harness de suite-mobile (sin emulador ni SUT): siempre deben pasar.

Levanta un backend falso (aiohttp) y el proxy delante, y verifica reenvío, respuesta
sintética, registro con cuerpo, retención/corte, reenvío WS, inyección y congelado.
"""

import asyncio
import json
import re
import socket
import threading

import httpx
import pytest
import websockets
from aiohttp import web

from soporte import reporte
from soporte import sintetico as s
from soporte.proxy import RETENER, Proxy

RE_MONTO = re.compile(r"^(0|[1-9][0-9]*)$")


def _puerto_libre() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class BackendFalso:
    """`GET /api/v1/eco` devuelve el método y la query; `POST` devuelve el cuerpo; el WS
    responde `subscribed` a cada `subscribe` y emite un `update` con sequence."""

    def __init__(self):
        self.puerto = _puerto_libre()
        self._listo = threading.Event()
        self._parar = None
        self.loop = None

    async def _eco(self, request):
        cuerpo = await request.text()
        return web.json_response({"metodo": request.method, "query": request.query_string,
                                  "cuerpo": json.loads(cuerpo) if cuerpo else None})

    async def _ws(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        async for msg in ws:
            dato = json.loads(msg.data)
            if dato.get("type") == "subscribe":
                await ws.send_json({"type": "subscribed", "channel": dato["channel"]})
                await ws.send_json({"type": "update", "channel": dato["channel"], "sequence": 41, "bids": [], "asks": []})
        return ws

    async def _servir(self):
        self._parar = asyncio.Event()
        app = web.Application()
        app.router.add_route("*", "/api/v1/ws", self._ws)
        app.router.add_route("*", "/{cola:.*}", self._eco)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", self.puerto).start()
        self._listo.set()
        await self._parar.wait()
        await runner.cleanup()

    def iniciar(self):
        def correr():
            self.loop = asyncio.new_event_loop()
            self.loop.run_until_complete(self._servir())

        threading.Thread(target=correr, daemon=True).start()
        assert self._listo.wait(10)
        return self

    def detener(self):
        self.loop.call_soon_threadsafe(self._parar.set)


@pytest.fixture(scope="module")
def entorno_falso():
    backend = BackendFalso().iniciar()
    proxy = Proxy(f"http://127.0.0.1:{backend.puerto}", puerto=_puerto_libre(), host="127.0.0.1").iniciar()
    yield backend, proxy
    proxy.detener()
    backend.detener()


def test_filas_yaml_es_valido_y_cubre_solo_epica_11():
    filas = reporte.cargar_filas()
    assert filas and all(a.startswith("AT-11-") for a in filas)
    assert all(f["clase"] in {"inyeccion_rest", "inyeccion_ws", "payload", "retencion"} for f in filas.values())
    assert len(filas) == 15


def test_reporte_agrega_por_at():
    filas = {"AT-11-06-10": {}, "AT-11-06-11": {}, "AT-11-06-12": {}}
    ats = {"t1": ["AT-11-06-10"], "t2": ["AT-11-06-11"]}
    resultados = {"t1": {"outcome": "passed", "duracion": 1.0}, "t2": {"outcome": "failed", "duracion": 2.0}}
    salida = {f["at_id"]: f["resultado"] for f in reporte.agregar_resultados(filas, resultados, ats)}
    assert salida == {"AT-11-06-10": "pasa", "AT-11-06-11": "falla", "AT-11-06-12": "sin_test"}


def test_validacion_de_markers():
    problemas = reporte.validar_ats_declarados({"t": ["AT-11-06-10", "AT-10-01-01", "X"]}, {"AT-11-06-10": {}})
    assert len(problemas) == 2


def test_cuerpos_sinteticos_respetan_el_contrato():
    r = s.retiro(withdrawal_id="w1", status="FAILED", failure_reason="BROADCAST_FAILED")
    assert RE_MONTO.match(r["amountMinUnit"]) and isinstance(r["confirmations"], int)
    assert set(s.respuesta_202(r)) == {"withdrawalId", "asset", "amountMinUnit", "address", "status",
                                       "createdAt", "updatedAt"}
    b = s.balances()
    assert [x["asset"] for x in b] == ["ETH", "USDC"]
    assert all(int(x["total"]) == int(x["available"]) + int(x["locked"]) for x in b)
    assert s.error("CHAIN_ID_MISMATCH", "x", {"expected": "11155111"})["error"]["details"]["expected"] == "11155111"


def test_proxy_reenvia_registra_y_responde_sintetico(entorno_falso):
    _, proxy = entorno_falso
    proxy.limpiar()
    base = f"http://127.0.0.1:{proxy.puerto}/api/v1"
    r = httpx.post(f"{base}/orders?x=1", json={"clientOrderId": "c-1"})
    assert r.status_code == 200 and r.json()["cuerpo"] == {"clientOrderId": "c-1"}
    p = proxy.los("POST", r"orders")[0]
    assert p.query == "x=1" and p.cuerpo == {"clientOrderId": "c-1"} and p.status == 200 and not p.sintetica

    proxy.responder("POST", r"orders", 422, s.error("PRICE_NOT_ALLOWED", "x"))
    r = httpx.post(f"{base}/orders", json={})
    assert r.status_code == 422 and r.json()["error"]["code"] == "PRICE_NOT_ALLOWED"
    assert proxy.los("POST", r"orders")[1].sintetica
    assert httpx.get(f"{base}/orders").status_code == 200   # otro método: pasa al backend


def test_proxy_retiene_y_corta(entorno_falso):
    _, proxy = entorno_falso
    proxy.limpiar()
    base = f"http://127.0.0.1:{proxy.puerto}/api/v1"
    proxy.retener("POST", r"withdrawals")
    with pytest.raises(httpx.TimeoutException):
        httpx.post(f"{base}/withdrawals", json={"a": 1}, timeout=1.5)
    assert proxy.los("POST", r"withdrawals")[0].status == "retenida"
    proxy.liberar()
    assert httpx.post(f"{base}/withdrawals", json={"a": 2}).status_code == 200   # sólo retiene una vez
    proxy.cortar("GET", r"me")
    with pytest.raises(httpx.HTTPError):
        httpx.get(f"{base}/me", timeout=3)


def test_proxy_ws_reenvia_inyecta_y_congela(entorno_falso):
    _, proxy = entorno_falso
    proxy.limpiar()
    url = f"ws://127.0.0.1:{proxy.puerto}/api/v1/ws"

    async def escenario():
        async with websockets.connect(url) as ws:
            await ws.send(json.dumps({"type": "subscribe", "channel": "orderbook", "symbol": "ETH-USDC"}))
            primero = json.loads(await asyncio.wait_for(ws.recv(), 5))
            segundo = json.loads(await asyncio.wait_for(ws.recv(), 5))
            assert primero["type"] == "subscribed" and segundo["sequence"] == 41
            assert proxy.ws.suscripciones("orderbook") == 1 and proxy.ws.siguiente_secuencia("orderbook") == 42
            proxy.ws.inyectar(s.update_ws(43, asks=[["1", "1"]]), "orderbook")
            inyectado = json.loads(await asyncio.wait_for(ws.recv(), 5))
            assert inyectado["sequence"] == 43 and proxy.ws.siguiente_secuencia("orderbook") == 44
            proxy.ws.congelar("orderbook")
            await ws.send(json.dumps({"type": "subscribe", "channel": "orderbook"}))
            with pytest.raises(asyncio.TimeoutError):
                await asyncio.wait_for(ws.recv(), 1.0)
            proxy.ws.descongelar("orderbook")
            proxy.ws.reescribir = lambda dato: {**dato, "reescrito": True}
            await ws.send(json.dumps({"type": "subscribe", "channel": "trades"}))
            assert json.loads(await asyncio.wait_for(ws.recv(), 5))["reescrito"] is True

    asyncio.run(escenario())
    assert RETENER == "retener"
