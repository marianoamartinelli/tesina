"""HU-10-03 — Formulario de orden: filas que exigen una respuesta que el backend sano no da
(422 por precio en un payload válido) o cortar la respuesta de un alta."""

import json
import re

import pytest
from playwright.sync_api import expect

from soporte import sintetico as s
from soporte.ui import (boton_submit, campo_cantidad, completar_orden, cuerpo, formulario_de,
                        ir_a_orden, ruta_termina)
from tests.comunes import RE_ORDERS, backend_ordenes, esperar_condicion

RE_PRECIO = re.compile(r"precio|price", re.I)


def _enviar(sesion, *, tipo: str, precio: str | None):
    page = sesion.page
    boton = completar_orden(page, side="BUY", tipo=tipo, precio=precio, cantidad="0.01")
    with page.expect_response(lambda r: ruta_termina(r.url, "orders") and r.request.method == "POST") as resp:
        boton.click()
    return resp.value


def _afirmar_error_en_formulario(sesion, code: str, url_antes: str):
    page = sesion.page
    esperar_condicion(page, lambda: re.search(code, cuerpo(page)) or RE_PRECIO.search(_errores(page)), 10_000,
                      f"no muestra el error {code} mapeado por code")
    expect(campo_cantidad(page)).to_be_visible()
    assert page.url == url_antes, "navegó fuera del formulario"


def _errores(page) -> str:
    """Texto de los elementos de error/estado (role=alert/status o clase con 'error')."""
    return " ".join(page.locator("[role=alert], [role=status], [class*=error]").all_inner_texts())


@pytest.mark.at("AT-10-03-08b")
def test_backend_rechaza_limit_sin_precio(sesion):
    """HU-10-03 Escenario 8b (manejo de servidor): backend rechaza LIMIT sin precio.

    - Dado que la validación de cliente se omite y una LIMIT sin precio llega al backend
      (acá: el cliente envía una LIMIT válida y el backend sintético responde como si no
      trajera precio)
    - Cuando la API responde PRICE_REQUIRED (422)
    - Entonces el cliente muestra el error mapeado por code y no navega fuera del formulario
    """
    page = sesion.page
    page.route(RE_ORDERS, lambda route: route.fulfill(
        status=422, content_type="application/json",
        body=json.dumps(s.error("PRICE_REQUIRED", "Una orden LIMIT requiere precio")))
        if route.request.method == "POST" else route.fallback())
    ir_a_orden(page)
    url = page.url
    assert _enviar(sesion, tipo="LIMIT", precio="2000.50").status == 422
    _afirmar_error_en_formulario(sesion, "PRICE_REQUIRED", url)


@pytest.mark.at("AT-10-03-08c")
def test_backend_rechaza_market_con_precio(sesion):
    """HU-10-03 Escenario 8c (manejo de servidor): backend rechaza MARKET con precio.

    - Dado un MARKET cuyo payload llega con precio (acá: backend sintético)
    - Cuando la API responde PRICE_NOT_ALLOWED (422)
    - Entonces el cliente muestra el error mapeado por code y sigue en el formulario
    """
    page = sesion.page
    page.route(RE_ORDERS, lambda route: route.fulfill(
        status=422, content_type="application/json",
        body=json.dumps(s.error("PRICE_NOT_ALLOWED", "Una orden MARKET no admite precio")))
        if route.request.method == "POST" else route.fallback())
    ir_a_orden(page)
    url = page.url
    assert _enviar(sesion, tipo="MARKET", precio=None).status == 422
    _afirmar_error_en_formulario(sesion, "PRICE_NOT_ALLOWED", url)


@pytest.mark.at("AT-10-03-12")
def test_reintento_reutiliza_client_order_id_y_recupera_la_orden(sesion):
    """HU-10-03 Escenario 12 (idempotencia/concurrencia): reintento reutiliza clientOrderId.

    - Dado un alta cuya respuesta se corta (el backend la registró)
    - Cuando el cliente reintenta el mismo envío
    - Entonces ambos requests llevan el mismo clientOrderId
    - Y ante DUPLICATE_CLIENT_ORDER_ID (409) consulta GET /orders?clientOrderId=<id> y
      muestra una única orden con el estado recuperado
    """
    page = sesion.page
    estado = {"items": []}
    intentos = {"n": 0}

    def manejar(route):
        if route.request.method != "POST":
            return route.fallback()
        intentos["n"] += 1
        cuerpo_request = route.request.post_data_json
        if intentos["n"] == 1:
            estado["items"].append(s.orden(client_order_id=cuerpo_request["clientOrderId"],
                                           price_min=cuerpo_request.get("priceMin"),
                                           quantity_wei=cuerpo_request["quantityWei"]))
            return route.abort("timedout")
        route.fulfill(status=409, content_type="application/json", body=json.dumps(
            s.error("DUPLICATE_CLIENT_ORDER_ID", "clientOrderId ya usado",
                    {"clientOrderId": cuerpo_request["clientOrderId"]})))

    backend_ordenes(page, estado)          # GET /orders?clientOrderId=… sirve la registrada
    page.route(RE_ORDERS, manejar)         # POST: 1º cortado, 2º 409 (última ruta registrada gana)
    ir_a_orden(page)

    # Dado: primer envío sin respuesta
    boton = completar_orden(page, side="BUY", tipo="LIMIT", precio="2000.50", cantidad="0.01")
    with page.expect_request(lambda r: ruta_termina(r.url, "orders") and r.method == "POST"):
        boton.click()
    esperar_condicion(page, lambda: sesion.registro.cuantos("POST", "orders") == 1, 5_000)
    page.wait_for_timeout(1_000)

    # Cuando: reintento del mismo envío (mismo formulario, sin editar campos: editar sería
    # otro intento lógico, RN-8)
    reintento = boton_submit(formulario_de(campo_cantidad(page)),
                             re.compile(r"reintentar|retry|colocar|enviar|place|submit", re.I))
    with page.expect_response(lambda r: ruta_termina(r.url, "orders") and r.request.method == "POST") as resp:
        reintento.click()
    assert resp.value.status == 409

    # Entonces
    ids = [(r["cuerpo"] or {}).get("clientOrderId") for r in sesion.registro.los("POST", "orders")]
    assert len(ids) == 2 and ids[0] and ids[0] == ids[1], ids

    # Y: consulta por clientOrderId y muestra una única orden OPEN
    esperar_condicion(
        page, lambda: any(f"clientOrderId={ids[0]}" in r["query"] for r in sesion.registro.los("GET", "orders")),
        10_000, "no consultó GET /orders?clientOrderId=<id>")
    esperar_condicion(page, lambda: re.search(r"OPEN|abierta", cuerpo(page)) is not None, 10_000,
                      "no muestra el estado recuperado")
    page.wait_for_timeout(1_000)
    assert sesion.registro.cuantos("POST", "orders") == 2
    assert len(estado["items"]) == 1
