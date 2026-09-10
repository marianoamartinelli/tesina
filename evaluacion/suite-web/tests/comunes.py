"""Backend sintético compartido por los tests: rutas REST que responden por el SUT.

Cada helper instala rutas de Playwright que sirven, para un recurso, un estado que el
test controla (`estado` es un dict mutable). Todo lo que no se intercepta llega al
backend real de la celda (la sesión, `GET /me`, `GET /balances`, el WebSocket).
"""

import re

from soporte import sintetico as s

RE_WITHDRAWALS = re.compile(r".*/api/v1/withdrawals(\?.*)?$")
RE_WITHDRAWAL_ID = re.compile(r".*/api/v1/withdrawals/[^/?]+(\?.*)?$")
RE_DEPOSITS = re.compile(r".*/api/v1/deposits(\?.*)?$")
RE_DEPOSIT_ID = re.compile(r".*/api/v1/deposits/[^/?]+(\?.*)?$")
RE_ORDERS = re.compile(r".*/api/v1/orders(\?.*)?$")
RE_ORDER_ID = re.compile(r".*/api/v1/orders/[^/?]+(\?.*)?$")
RE_ORDERBOOK = re.compile(r".*/api/v1/market/orderbook(\?.*)?$")


def _json(route, status, cuerpo):
    import json

    route.fulfill(status=status, content_type="application/json", body=json.dumps(cuerpo))


def backend_retiros(page, estado: dict, al_crear):
    """POST /withdrawals → `al_crear(cuerpo_request) -> (status, cuerpo)`; GET del listado y
    del detalle sirven `estado["items"]` (lista de items de RN-18, más reciente primero)."""
    estado.setdefault("items", [])

    def lista(route):
        if route.request.method == "POST":
            st, cu = al_crear(route.request.post_data_json)
            return _json(route, st, cu)
        if route.request.method != "GET":
            return route.fallback()
        _json(route, 200, s.pagina(list(estado["items"])))

    def detalle(route):
        if route.request.method != "GET":
            return route.fallback()
        wid = route.request.url.split("/api/v1/withdrawals/")[1].split("?")[0]
        for item in estado["items"]:
            if item["withdrawalId"] == wid:
                return _json(route, 200, item)
        route.fallback()

    page.route(RE_WITHDRAWALS, lista)
    page.route(RE_WITHDRAWAL_ID, detalle)


def actualizar_retiro(sesion, estado: dict, withdrawal_id: str, **cambios) -> dict:
    """Aplica `cambios` al item y lo empuja por el canal `withdrawals` (HU-09-04 RN-14) si
    el cliente está suscrito; el REST ya lo sirve actualizado."""
    for i, item in enumerate(estado["items"]):
        if item["withdrawalId"] == withdrawal_id:
            nuevo = {**item, **cambios, "updatedAt": s.ahora()}
            estado["items"][i] = nuevo
            if sesion.ws.conexion_de("withdrawals") is not None:
                sesion.ws.inyectar(s.evento_withdrawal(nuevo, sesion.ws.siguiente_secuencia("withdrawals")),
                                   "withdrawals")
            return nuevo
    raise AssertionError(f"retiro {withdrawal_id} no está en el estado sintético")


def backend_depositos(page, estado: dict):
    """GET /deposits sirve `estado["respuesta"]`: una lista de items (200) o un dict de error
    con `estado["status"]`."""

    def lista(route):
        if route.request.method != "GET":
            return route.fallback()
        respuesta = estado["respuesta"]
        if isinstance(respuesta, list):
            return _json(route, 200, s.pagina(list(respuesta)))
        _json(route, estado.get("status", 409), respuesta)

    page.route(RE_DEPOSITS, lista)


def backend_ordenes(page, estado: dict, al_cancelar=None):
    """GET /orders* sirve `estado["items"]` (con filtro por clientOrderId si viene en la
    query); GET /orders/{id} el item; DELETE /orders/{id} → `al_cancelar(id) -> (status, cuerpo)`."""
    estado.setdefault("items", [])

    def lista(route):
        if route.request.method != "GET":
            return route.fallback()
        query = route.request.url.split("?", 1)[1] if "?" in route.request.url else ""
        items = list(estado["items"])
        m = re.search(r"(?:^|&)clientOrderId=([^&]+)", query)
        if m:
            items = [o for o in items if o["clientOrderId"] == m.group(1)]
        _json(route, 200, s.pagina(items))

    def detalle(route):
        oid = route.request.url.split("/api/v1/orders/")[1].split("?")[0]
        if route.request.method == "DELETE" and al_cancelar is not None:
            st, cu = al_cancelar(oid)
            return _json(route, st, cu)
        if route.request.method != "GET":
            return route.fallback()
        for item in estado["items"]:
            if item["orderId"] == oid:
                return _json(route, 200, item)
        route.fallback()

    page.route(RE_ORDERS, lista)
    page.route(RE_ORDER_ID, detalle)


def esperar_request(sesion, metodo: str, ruta_regex: str, desde: int, timeout_ms: int = 40_000) -> None:
    """Espera hasta que el registro tenga más de `desde` requests (metodo, ruta)."""
    page = sesion.page
    transcurrido = 0
    while sesion.registro.cuantos(metodo, ruta_regex) <= desde:
        if transcurrido >= timeout_ms:
            raise AssertionError(
                f"el cliente no emitió {metodo} {ruta_regex} en {timeout_ms} ms "
                f"(había {desde}, hay {sesion.registro.cuantos(metodo, ruta_regex)})"
            )
        page.wait_for_timeout(250)
        transcurrido += 250


def esperar_condicion(page, condicion, timeout_ms: int = 15_000, mensaje: str = "condición no alcanzada"):
    transcurrido = 0
    while not condicion():
        if transcurrido >= timeout_ms:
            raise AssertionError(f"{mensaje} ({timeout_ms} ms)")
        page.wait_for_timeout(250)
        transcurrido += 250
