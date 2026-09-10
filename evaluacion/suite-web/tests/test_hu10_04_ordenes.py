"""HU-10-04 — Órdenes abiertas e historial: fila que exige un 404 que el backend sano no da
para una orden propia listada."""

import re

import pytest

from soporte import sintetico as s
from soporte.ui import RE_CANCELAR, cuerpo, ir_a, ruta_termina
from tests.comunes import backend_ordenes, esperar_condicion


@pytest.mark.at("AT-10-04-06")
def test_cancelar_orden_inexistente_informa_y_refresca(sesion):
    """HU-10-04 Escenario 6 (error): cancelar orden inexistente o ajena.

    - Dado una orden OPEN listada (sintética) cuya cancelación el backend responde como
      inexistente/ajena (equivale a reescribir el orderId de la cancelación)
    - Cuando el usuario presiona "Cancelar" y la API responde ORDER_NOT_FOUND (404)
    - Entonces el cliente informa el error y refresca el listado
    """
    page = sesion.page
    orden = s.orden(client_order_id="c-404", status="OPEN")
    estado = {"items": [orden]}
    backend_ordenes(page, estado, al_cancelar=lambda oid: (404, s.error(
        "ORDER_NOT_FOUND", "La orden no existe o no pertenece a la cuenta", {"orderId": oid})))
    page.reload()

    # Dado: la orden se lista con su botón "Cancelar"
    boton = ir_a(page, lambda p: p.get_by_role("button", name=RE_CANCELAR))
    gets = sesion.registro.cuantos("GET", r"orders")

    # Cuando
    with page.expect_response(lambda r: ruta_termina(r.url, f"orders/{orden['orderId']}")
                              and r.request.method == "DELETE") as resp:
        boton.click()
    assert resp.value.status == 404

    # Entonces: informa por code y refresca el listado
    esperar_condicion(page, lambda: re.search(r"ORDER_NOT_FOUND|no existe|inexistente|no pertenece|no es tuya|not found",
                                              cuerpo(page), re.I) is not None, 10_000, "no informa ORDER_NOT_FOUND")
    esperar_condicion(page, lambda: sesion.registro.cuantos("GET", r"orders") > gets, 10_000,
                      "no refrescó el listado tras el 404")
    page.wait_for_timeout(1_000)
    assert sesion.registro.cuantos("DELETE", r"orders/.*") == 1, "reintentó la cancelación"
