"""Proxy HTTP + WebSocket local entre la app Expo y el backend de la celda (ADR-031 D2).

Escucha en el host (``0.0.0.0:<puerto>``; el emulador lo alcanza como
``http://10.0.2.2:<puerto>``) y reenvía todo al backend real (``EXCHANGE_API_URL``),
incluido el WebSocket de ``/api/v1/ws``. Es el "proxy interceptor" que la rúbrica mobile
permitía y el juez agéntico no tenía. Tres hooks, todos desde el hilo de pytest:

- **Reglas REST** (``regla``/``responder``/``retener``/``cortar``): para un método y una
  ruta (regex sobre la ruta relativa a ``/api/v1``, sin query) el proxy responde por el
  backend con un cuerpo sintético, retiene la respuesta (la conexión queda abierta hasta
  ``liberar()`` o hasta que el cliente la corte) o corta la conexión. Lo que ninguna regla
  atiende llega al backend real. La última regla instalada gana.
- **Registro** (``registro``, ``los``, ``cuantos``, ``esperar``): cada request del cliente
  con método, ruta, query, cuerpo JSON y status de la respuesta. Es lo que permite afirmar
  "una sola request", "mismo clientOrderId", "pidió snapshot fresco".
- **WebSocket** (``ws``): reenvío transparente en ambos sentidos, registro de mensajes,
  ``sequence`` por canal, ``reescribir`` para servir un snapshot sintético, ``congelar``
  para retener sólo los mensajes de un canal e ``inyectar`` mensajes hacia el cliente.

Corre en un hilo propio con su loop de asyncio (aiohttp servidor + cliente).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
from dataclasses import dataclass, field
from urllib.parse import parse_qs

import aiohttp
from aiohttp import web

RE_RUTA = re.compile(r"^/api/v1/(?P<ruta>[^?]*)")
HOP_BY_HOP = {"host", "content-length", "transfer-encoding", "connection", "keep-alive",
              "upgrade", "proxy-connection", "te", "trailer", "accept-encoding"}
RETENER = "retener"
CORTAR = "cortar"

logging.getLogger("aiohttp.server").setLevel(logging.CRITICAL)


@dataclass
class Peticion:
    """Una request del cliente vista por el proxy."""

    metodo: str
    ruta: str          # relativa a /api/v1, sin query (p. ej. "orders/abc")
    query: str
    cuerpo: object     # JSON decodificado o None
    url: str
    momento: float
    status: object = None   # int de la respuesta, o "retenida"/"cortada"
    sintetica: bool = False

    def parametro(self, nombre: str) -> list[str]:
        return parse_qs(self.query).get(nombre, [])


def canal_de(dato: dict) -> str | None:
    if dato.get("channel"):
        return dato["channel"]
    return {"balance": "balances", "order": "orders", "withdrawal": "withdrawals"}.get(dato.get("type"))


class Ws:
    """Estado y hooks del lado WebSocket del proxy."""

    def __init__(self, proxy: "Proxy"):
        self._proxy = proxy
        self.conexiones: list[dict] = []
        self.del_cliente: list[tuple[int, str]] = []
        self.del_servidor: list[tuple[int, str]] = []
        self.secuencia: dict[str, int] = {}
        self.reescribir = None          # callable(dict) -> dict | None (None suprime)
        self.congelados: set[str] = set()
        self._lock = threading.Lock()

    def limpiar(self) -> None:
        with self._lock:
            self.del_cliente.clear()
            self.del_servidor.clear()
            self.secuencia.clear()
        self.reescribir = None
        self.congelados.clear()

    # -- wiring (hilo del loop) ------------------------------------------------------

    def _desde_cliente(self, conexion: dict, mensaje: str) -> None:
        with self._lock:
            self.del_cliente.append((conexion["indice"], mensaje))
        try:
            dato = json.loads(mensaje)
        except (ValueError, TypeError):
            return
        if isinstance(dato, dict) and dato.get("type") == "subscribe" and dato.get("channel"):
            conexion["canales"].add(dato["channel"])

    def _desde_servidor(self, conexion: dict, mensaje: str) -> str | None:
        with self._lock:
            self.del_servidor.append((conexion["indice"], mensaje))
        try:
            dato = json.loads(mensaje)
        except (ValueError, TypeError):
            return mensaje
        if not isinstance(dato, dict):
            return mensaje
        canal = canal_de(dato)
        if canal and isinstance(dato.get("sequence"), int):
            self.secuencia[canal] = dato["sequence"]
        if canal and canal in self.congelados:
            return None
        if self.reescribir is not None:
            nuevo = self.reescribir(dato)
            return None if nuevo is None else json.dumps(nuevo)
        return mensaje

    # -- consultas ----------------------------------------------------------------------

    def mensajes_del_cliente(self) -> list[dict]:
        with self._lock:
            crudos = list(self.del_cliente)
        salida = []
        for _, m in crudos:
            try:
                d = json.loads(m)
            except (ValueError, TypeError):
                continue
            if isinstance(d, dict):
                salida.append(d)
        return salida

    def suscripciones(self, canal: str) -> int:
        """Cuántos `subscribe` al canal envió el cliente (un resync WS los incrementa)."""
        return sum(1 for d in self.mensajes_del_cliente()
                   if d.get("type") == "subscribe" and d.get("channel") == canal)

    def conexion_de(self, canal: str) -> dict | None:
        for c in reversed(self.conexiones):
            if canal in c["canales"] and not c.get("cerrada"):
                return c
        return None

    def siguiente_secuencia(self, canal: str) -> int:
        return self.secuencia.get(canal, 0) + 1

    # -- hooks --------------------------------------------------------------------------

    def congelar(self, canal: str) -> None:
        """Retiene (descarta) los mensajes del servidor de ese canal: el cliente deja de
        enterarse de los cambios por WS sin perder la conexión."""
        self.congelados.add(canal)

    def descongelar(self, canal: str) -> None:
        self.congelados.discard(canal)

    def inyectar(self, obj: dict, canal: str) -> None:
        """Envía `obj` al cliente por la conexión suscrita a `canal`. Si trae `sequence`,
        pasa a ser la última vista del canal."""
        conexion = self.conexion_de(canal)
        assert conexion is not None, f"no hay conexión WS suscrita a {canal!r}"
        if isinstance(obj.get("sequence"), int):
            self.secuencia[canal] = obj["sequence"]
        self._proxy.loop.call_soon_threadsafe(conexion["cola"].put_nowait, json.dumps(obj))


class Proxy:
    def __init__(self, upstream: str, puerto: int = 3390, host: str = "0.0.0.0"):
        self.upstream = upstream.rstrip("/")
        self.upstream_ws = re.sub(r"^http", "ws", self.upstream)
        self.puerto = puerto
        self.host = host
        self.registro: list[Peticion] = []
        self.reglas: list[tuple] = []
        self.ws = Ws(self)
        self.loop: asyncio.AbstractEventLoop | None = None
        self._retenidas: list[asyncio.Event] = []
        self._hilo: threading.Thread | None = None
        self._listo = threading.Event()
        self._parar: asyncio.Event | None = None
        self._error: BaseException | None = None
        self._sesion: aiohttp.ClientSession | None = None

    # -- ciclo de vida ------------------------------------------------------------------

    def iniciar(self) -> "Proxy":
        self._hilo = threading.Thread(target=self._correr, name="suite-mobile-proxy", daemon=True)
        self._hilo.start()
        if not self._listo.wait(15):
            raise RuntimeError("el proxy no arrancó en 15 s")
        if self._error is not None:
            raise RuntimeError(f"el proxy no pudo escuchar en {self.host}:{self.puerto}: {self._error}")
        return self

    def detener(self) -> None:
        if self.loop is not None and self._parar is not None:
            self.loop.call_soon_threadsafe(self._parar.set)
        if self._hilo is not None:
            self._hilo.join(15)

    def _correr(self) -> None:
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._servir())
        finally:
            self.loop.close()

    async def _servir(self) -> None:
        self._parar = asyncio.Event()
        self._sesion = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90))
        app = web.Application(client_max_size=8 * 1024 * 1024)
        app.router.add_route("*", "/{cola:.*}", self._manejar)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner, self.host, self.puerto).start()
        except OSError as exc:
            self._error = exc
            self._listo.set()
            await self._sesion.close()
            return
        self._listo.set()
        await self._parar.wait()
        await runner.cleanup()
        await self._sesion.close()

    # -- reglas -------------------------------------------------------------------------

    def regla(self, metodo: str | None, ruta_regex: str, manejador) -> None:
        """`manejador(peticion) -> (status, cuerpo) | RETENER | CORTAR | None` (None: pasa a
        la regla siguiente o al backend real)."""
        self.reglas.insert(0, (metodo, re.compile(ruta_regex), manejador))

    def responder(self, metodo: str | None, ruta_regex: str, status: int, cuerpo, veces: int | None = None) -> dict:
        contador = {"n": 0}

        def manejador(_):
            if veces is not None and contador["n"] >= veces:
                return None
            contador["n"] += 1
            return status, (cuerpo(_) if callable(cuerpo) else cuerpo)

        self.regla(metodo, ruta_regex, manejador)
        return contador

    def retener(self, metodo: str | None, ruta_regex: str, veces: int = 1) -> dict:
        """Retiene la respuesta de los primeros `veces` requests: el cliente no recibe nada
        hasta `liberar()` (que corta la conexión) o hasta que él mismo la corte (timeout,
        task-kill). Equivale a "el proxy retiene la respuesta"."""
        contador = {"n": 0}

        def manejador(_):
            if contador["n"] >= veces:
                return None
            contador["n"] += 1
            return RETENER

        self.regla(metodo, ruta_regex, manejador)
        return contador

    def cortar(self, metodo: str | None, ruta_regex: str, veces: int = 1) -> dict:
        contador = {"n": 0}

        def manejador(_):
            if contador["n"] >= veces:
                return None
            contador["n"] += 1
            return CORTAR

        self.regla(metodo, ruta_regex, manejador)
        return contador

    def liberar(self) -> None:
        """Suelta las respuestas retenidas (cortando esas conexiones)."""
        if self.loop is None:
            return
        for ev in list(self._retenidas):
            self.loop.call_soon_threadsafe(ev.set)
        self._retenidas.clear()

    def limpiar(self) -> None:
        """Entre tests: sin reglas, sin registro, sin hooks WS (las conexiones siguen)."""
        self.reglas.clear()
        self.liberar()
        self.registro.clear()
        self.ws.limpiar()

    # -- consultas ----------------------------------------------------------------------

    def los(self, metodo: str, ruta_regex: str) -> list[Peticion]:
        patron = re.compile(ruta_regex)
        return [p for p in list(self.registro) if p.metodo == metodo and patron.fullmatch(p.ruta)]

    def cuantos(self, metodo: str, ruta_regex: str) -> int:
        return len(self.los(metodo, ruta_regex))

    def esperar(self, metodo: str, ruta_regex: str, desde: int = 0, timeout: float = 30.0) -> list[Peticion]:
        """Espera hasta que haya más de `desde` requests (metodo, ruta); devuelve la lista."""
        limite = time.monotonic() + timeout
        while self.cuantos(metodo, ruta_regex) <= desde:
            if time.monotonic() > limite:
                raise AssertionError(
                    f"el cliente no emitió {metodo} {ruta_regex} en {timeout:.0f} s "
                    f"(había {desde}, hay {self.cuantos(metodo, ruta_regex)})")
            time.sleep(0.25)
        return self.los(metodo, ruta_regex)

    # -- HTTP ---------------------------------------------------------------------------

    async def _manejar(self, request: web.Request):
        if request.headers.get("Upgrade", "").lower() == "websocket":
            return await self._websocket(request)
        datos = await request.read()
        cuerpo = None
        if datos:
            try:
                cuerpo = json.loads(datos)
            except ValueError:
                cuerpo = None
        m = RE_RUTA.match(request.path)
        ruta = m.group("ruta") if m else request.path.lstrip("/")
        peticion = Peticion(metodo=request.method, ruta=ruta, query=request.query_string, cuerpo=cuerpo,
                            url=str(request.url), momento=time.time())
        self.registro.append(peticion)
        for metodo, patron, manejador in list(self.reglas):
            if metodo and metodo != request.method:
                continue
            if not patron.fullmatch(ruta):
                continue
            resultado = manejador(peticion)
            if resultado is None:
                continue
            if resultado == RETENER:
                ev = asyncio.Event()
                self._retenidas.append(ev)
                peticion.status = "retenida"
                await ev.wait()
                return await self._cortar(request, peticion)
            if resultado == CORTAR:
                return await self._cortar(request, peticion)
            status, cu = resultado
            peticion.status = status
            peticion.sintetica = True
            return web.json_response(cu, status=status)
        return await self._reenviar(request, datos, peticion)

    async def _cortar(self, request: web.Request, peticion: Peticion):
        peticion.status = "cortada"
        if request.transport is not None:
            request.transport.close()
        raise ConnectionResetError("cortada por el proxy")

    async def _reenviar(self, request: web.Request, datos: bytes, peticion: Peticion):
        headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP}
        try:
            async with self._sesion.request(request.method, self.upstream + request.path_qs, headers=headers,
                                            data=datos if datos else None, allow_redirects=False) as r:
                contenido = await r.read()
                peticion.status = r.status
                salida = {"Content-Type": r.headers.get("Content-Type", "application/json")}
                return web.Response(status=r.status, body=contenido, headers=salida)
        except aiohttp.ClientError as exc:
            peticion.status = 502
            return web.json_response({"error": {"code": "PROXY_UPSTREAM", "message": str(exc), "details": {}}},
                                     status=502)

    # -- WebSocket ----------------------------------------------------------------------

    async def _websocket(self, request: web.Request):
        cliente = web.WebSocketResponse(autoping=True, heartbeat=None)
        await cliente.prepare(request)
        conexion = {"cliente": cliente, "canales": set(), "indice": len(self.ws.conexiones),
                    "cola": asyncio.Queue(), "cerrada": False}
        self.ws.conexiones.append(conexion)
        try:
            async with self._sesion.ws_connect(self.upstream_ws + request.path_qs, autoping=True) as servidor:
                conexion["servidor"] = servidor

                async def escritor():
                    while True:
                        mensaje = await conexion["cola"].get()
                        if mensaje is None:
                            return
                        await cliente.send_str(mensaje)

                async def cliente_a_servidor():
                    async for msg in cliente:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            self.ws._desde_cliente(conexion, msg.data)
                            await servidor.send_str(msg.data)
                        elif msg.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSING,
                                          aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                            break
                    await servidor.close()

                async def servidor_a_cliente():
                    async for msg in servidor:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            salida = self.ws._desde_servidor(conexion, msg.data)
                            if salida is not None:
                                conexion["cola"].put_nowait(salida)
                        elif msg.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSING,
                                          aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                            break
                    conexion["cola"].put_nowait(None)

                tarea_escritor = asyncio.ensure_future(escritor())
                await asyncio.gather(cliente_a_servidor(), servidor_a_cliente(), return_exceptions=True)
                conexion["cola"].put_nowait(None)
                await asyncio.wait_for(tarea_escritor, 5)
        except Exception:  # backend caído o conexión cortada: se cierra el lado del cliente
            pass
        finally:
            conexion["cerrada"] = True
            if not cliente.closed:
                await cliente.close()
        return cliente
