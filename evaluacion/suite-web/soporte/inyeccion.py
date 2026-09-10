"""Inyección determinista: rutas REST interceptadas y proxy del WebSocket.

Reemplaza al "proxy interceptor" que la rúbrica web permite (precondición 4) y que el
juez agéntico no tenía. Todo pasa por Playwright:

- ``page.route`` para responder por el backend (``responder``), adulterar un request antes
  de reenviarlo (``adulterar``) o cortar una respuesta (``abortar``);
- ``page.route_web_socket`` para sentarse entre el cliente y el servidor WS
  (``ProxyWs``): reenvía todo, registra lo que pasa en ambos sentidos, puede reescribir
  mensajes del servidor y permite inyectar mensajes hacia el cliente.

Convención de patrones: todas las rutas del contrato viven bajo ``/api/v1`` (RG-API-1);
los patrones usan ``**/api/v1/...`` para servir tanto al cliente que llama al backend
directo (piloto-02b) como al que lo hace tras el proxy del servidor estático (piloto-02a).
"""

import json
import re
import threading

RE_RUTA = re.compile(r"/api/v1/(?P<ruta>[^?]*)(\?(?P<query>.*))?$")


def ruta_de(url: str) -> str:
    """Ruta relativa a /api/v1 sin query (p. ej. 'withdrawals/abc')."""
    m = RE_RUTA.search(url)
    return m.group("ruta") if m else ""


def query_de(url: str) -> str:
    m = RE_RUTA.search(url)
    return (m.group("query") or "") if m else ""


class Registro:
    """Bitácora de requests del cliente (método, ruta, cuerpo JSON) para afirmar sobre el
    tráfico real: "una sola request", "mismo clientOrderId", "pidió snapshot fresco"."""

    def __init__(self, page):
        self.requests: list[dict] = []
        self._lock = threading.Lock()
        page.on("request", self._anotar)

    def _anotar(self, request):
        ruta = ruta_de(request.url)
        if not ruta:
            return
        cuerpo = None
        try:
            cuerpo = request.post_data_json
        except Exception:
            cuerpo = None
        with self._lock:
            self.requests.append({"metodo": request.method, "ruta": ruta, "query": query_de(request.url),
                                  "cuerpo": cuerpo, "url": request.url})

    def los(self, metodo: str, ruta_regex: str) -> list[dict]:
        patron = re.compile(ruta_regex)
        with self._lock:
            return [r for r in self.requests if r["metodo"] == metodo and patron.fullmatch(r["ruta"])]

    def cuantos(self, metodo: str, ruta_regex: str) -> int:
        return len(self.los(metodo, ruta_regex))


def _cuerpo(route):
    try:
        return route.request.post_data_json
    except Exception:
        return None


def responder(page, patron: str, status: int, cuerpo, *, metodo: str | None = None, veces: int | None = None):
    """Responde por el backend. `cuerpo` es un dict/list o un callable(route) -> (status, cuerpo).
    Con `metodo`, sólo intercepta ese método y deja pasar el resto (route.fallback)."""
    contador = {"n": 0}

    def manejar(route):
        if metodo and route.request.method != metodo:
            return route.fallback()
        if veces is not None and contador["n"] >= veces:
            return route.fallback()
        contador["n"] += 1
        if callable(cuerpo):
            st, cu = cuerpo(route)
        else:
            st, cu = status, cuerpo
        route.fulfill(status=st, content_type="application/json", body=json.dumps(cu))

    page.route(patron, manejar)
    return contador


def adulterar(page, patron: str, transformar, *, metodo: str | None = None):
    """Reenvía el request al backend con el cuerpo/URL transformados.
    `transformar(cuerpo_json, route) -> dict` con claves opcionales `post_data` (dict) y `url`."""

    def manejar(route):
        if metodo and route.request.method != metodo:
            return route.fallback()
        cambios = transformar(_cuerpo(route), route) or {}
        kwargs = {}
        if "post_data" in cambios:
            kwargs["post_data"] = json.dumps(cambios["post_data"])
        if "url" in cambios:
            kwargs["url"] = cambios["url"]
        route.continue_(**kwargs)

    page.route(patron, manejar)


def abortar(page, patron: str, *, metodo: str | None = None, veces: int = 1, motivo: str = "timedout"):
    """Corta la respuesta de los primeros `veces` requests que matcheen (el resto pasa).
    Equivale a "el proxy retiene la respuesta": el cliente ve un fallo de red, no un 4xx."""
    contador = {"n": 0, "cuerpos": []}

    def manejar(route):
        if metodo and route.request.method != metodo:
            return route.fallback()
        if contador["n"] >= veces:
            return route.fallback()
        contador["n"] += 1
        contador["cuerpos"].append(_cuerpo(route))
        route.abort(motivo)

    page.route(patron, manejar)
    return contador


class ProxyWs:
    """Proxy transparente del WebSocket del cliente, con inyección hacia el cliente.

    - `del_cliente` / `del_servidor`: mensajes vistos (str), en orden, con la conexión.
    - `secuencia[canal]`: última `sequence` vista del servidor por canal.
    - `reescribir`: callable(dict) -> dict | None aplicado a cada mensaje JSON del servidor
      (None lo suprime). Sirve para servir un snapshot sintético o filtrar deltas reales.
    - `inyectar(obj, canal)`: envía `obj` al cliente por la conexión suscrita a `canal`.
    """

    def __init__(self, page, patron: str = "**/api/v1/ws*"):
        self.conexiones: list[dict] = []
        self.del_cliente: list[tuple[int, str]] = []
        self.del_servidor: list[tuple[int, str]] = []
        self.secuencia: dict[str, int] = {}
        self.reescribir = None
        self._lock = threading.Lock()
        page.route_web_socket(patron, self._manejar)

    # -- wiring ------------------------------------------------------------------------

    def _manejar(self, ws):
        servidor = ws.connect_to_server()
        conexion = {"ws": ws, "servidor": servidor, "canales": set()}
        indice = len(self.conexiones)
        self.conexiones.append(conexion)

        def desde_cliente(mensaje):
            with self._lock:
                self.del_cliente.append((indice, mensaje))
            try:
                dato = json.loads(mensaje)
                if isinstance(dato, dict) and dato.get("type") == "subscribe" and dato.get("channel"):
                    conexion["canales"].add(dato["channel"])
            except (ValueError, TypeError):
                pass
            servidor.send(mensaje)

        def desde_servidor(mensaje):
            with self._lock:
                self.del_servidor.append((indice, mensaje))
            salida = mensaje
            try:
                dato = json.loads(mensaje)
            except (ValueError, TypeError):
                dato = None
            if isinstance(dato, dict):
                canal = self._canal_de(dato)
                if canal and isinstance(dato.get("sequence"), int):
                    self.secuencia[canal] = dato["sequence"]
                if self.reescribir is not None:
                    nuevo = self.reescribir(dato)
                    if nuevo is None:
                        return
                    salida = json.dumps(nuevo)
            ws.send(salida)

        ws.on_message(desde_cliente)
        servidor.on_message(desde_servidor)
        # Sin handlers de cierre: Playwright reenvía el cierre al otro extremo por sí solo
        # (con un handler propio, playwright 1.62.0 falla con KeyError 'code' cuando el
        # cierre llega sin código).

    @staticmethod
    def _canal_de(dato: dict) -> str | None:
        if dato.get("channel"):
            return dato["channel"]
        tipo = dato.get("type")
        return {"balance": "balances", "order": "orders", "withdrawal": "withdrawals"}.get(tipo)

    # -- consultas ---------------------------------------------------------------------

    def suscripciones(self, canal: str) -> int:
        """Cuántos `subscribe` al canal envió el cliente (un resync WS los incrementa)."""
        n = 0
        with self._lock:
            mensajes = list(self.del_cliente)
        for _, m in mensajes:
            try:
                d = json.loads(m)
            except (ValueError, TypeError):
                continue
            if isinstance(d, dict) and d.get("type") == "subscribe" and d.get("channel") == canal:
                n += 1
        return n

    def conexion_de(self, canal: str) -> dict | None:
        for c in reversed(self.conexiones):
            if canal in c["canales"]:
                return c
        return self.conexiones[-1] if self.conexiones else None

    def siguiente_secuencia(self, canal: str) -> int:
        return self.secuencia.get(canal, 0) + 1

    # -- inyección ---------------------------------------------------------------------

    def inyectar(self, obj: dict, canal: str) -> None:
        """Envía `obj` al cliente. Si trae `sequence`, pasa a ser la última vista del canal:
        la siguiente inyección la incrementa (el cliente descarta sequence ≤ s, RN-11)."""
        conexion = self.conexion_de(canal)
        assert conexion is not None, f"no hay conexión WS suscrita a {canal!r}"
        if isinstance(obj.get("sequence"), int):
            self.secuencia[canal] = obj["sequence"]
        conexion["ws"].send(json.dumps(obj))
