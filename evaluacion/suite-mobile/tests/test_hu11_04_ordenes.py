"""HU-11-04 — Órdenes abiertas e historial: cancelaciones que el backend sano no rechaza
para una orden propia listada (409 ORDER_NOT_CANCELLABLE, 404 ORDER_NOT_FOUND).

La orden se sirve sintética como OPEN; como no existe en el backend real, el canal
`orders` nunca la actualiza: es la "vista congelada" que exigen los escenarios 6 y 8.
"""

import time

import pytest

from soporte import dispositivo as d
from soporte import sintetico as s
from tests.comunes import (DESTINO_ORDENES, ESPERAR_ORDENES, RE_CANCELLED, RE_FILLED, RE_LOGOUT, RE_NO_CANCELABLE,
                           RE_NOT_FOUND, backend_ordenes, cancelar_orden)


def _preparar(sesion, orden: dict, al_cancelar):
    estado = {"items": [orden]}
    backend_ordenes(sesion.proxy, estado, al_cancelar=al_cancelar)
    sesion.iniciar()
    sesion.ir(DESTINO_ORDENES, ESPERAR_ORDENES)
    d.esperar_texto(r"Cancelar", timeout=20)
    return estado


def _cancelar_y_esperar_respuesta(proxy, status_esperado: int):
    cancelar_orden()
    deletes = proxy.esperar("DELETE", r"orders/.*", 0, 20)
    assert deletes[0].status == status_esperado


@pytest.mark.at("AT-11-04-06")
def test_cancelar_orden_ya_ejecutada(sesion):
    """HU-11-04 Escenario 6 (error): cancelar una orden ya ejecutada.

    - Dado una orden en estado FILLED (la vista la muestra OPEN: no recibió el evento)
    - Cuando el trader intenta cancelarla
    - Entonces el backend responde ORDER_NOT_CANCELLABLE (409) con details {orderId, status}
    - Y la UI muestra que ya no es cancelable
    """
    proxy = sesion.proxy
    orden = s.orden(client_order_id="c-filled", status="OPEN")

    def al_cancelar(oid):
        estado["items"] = [{**orden, "status": "FILLED", "filledWei": orden["quantityWei"], "remainingWei": "0"}]
        return 409, s.error("ORDER_NOT_CANCELLABLE", "La orden ya no es cancelable", {"orderId": oid, "status": "FILLED"})

    estado = _preparar(sesion, orden, al_cancelar)
    _cancelar_y_esperar_respuesta(proxy, 409)
    time.sleep(1.5)
    texto = d.texto_completo()
    assert RE_NO_CANCELABLE.search(texto) or (RE_FILLED.search(texto) and "Cancelar" not in texto), \
        f"no muestra que ya no es cancelable: {texto[:500]}"
    assert proxy.cuantos("DELETE", r"orders/.*") == 1, "reintentó la cancelación"


@pytest.mark.at("AT-11-04-07")
def test_cancelar_orden_inexistente_o_ajena(sesion):
    """HU-11-04 Escenario 7 (error): cancelar orden inexistente o ajena.

    - Dado un orderId que no existe o pertenece a otra cuenta (la vista la lista; el
      backend sintético responde como si no fuera de la cuenta)
    - Cuando se intenta cancelar
    - Entonces el backend responde ORDER_NOT_FOUND (404) con details {orderId}
    - Y la UI lo informa con el code devuelto (o su mensaje mapeado por code)
    """
    proxy = sesion.proxy
    orden = s.orden(client_order_id="c-404", status="OPEN")
    _preparar(sesion, orden, lambda oid: (404, s.error("ORDER_NOT_FOUND", "La orden no existe o no pertenece a la cuenta",
                                                        {"orderId": oid})))
    _cancelar_y_esperar_respuesta(proxy, 404)
    d.esperar_texto(RE_NOT_FOUND, timeout=15)
    time.sleep(1)
    assert proxy.cuantos("DELETE", r"orders/.*") == 1, "reintentó la cancelación"


@pytest.mark.at("AT-11-04-08")
def test_doble_cancelacion_mantiene_cancelled(sesion):
    """HU-11-04 Escenario 8 (idempotencia): doble cancelación de la misma orden.

    - Dado una orden ya cancelada (por otra vía; la vista todavía la muestra OPEN)
    - Cuando se vuelve a enviar la cancelación
    - Entonces el backend responde ORDER_NOT_CANCELLABLE
    - Y la UI mantiene el estado final CANCELLED (no lo trata como fallo duro)
    """
    proxy = sesion.proxy
    orden = s.orden(client_order_id="c-cancelled", status="OPEN")

    def al_cancelar(oid):
        estado["items"] = [{**orden, "status": "CANCELLED"}]
        return 409, s.error("ORDER_NOT_CANCELLABLE", "La orden ya no es cancelable", {"orderId": oid, "status": "CANCELLED"})

    estado = _preparar(sesion, orden, al_cancelar)
    _cancelar_y_esperar_respuesta(proxy, 409)
    d.esperar_texto(RE_CANCELLED, timeout=15)
    time.sleep(1)
    texto = d.texto_completo()
    assert proxy.cuantos("DELETE", r"orders/.*") == 1, "reintentó la cancelación"
    assert RE_LOGOUT.search("\n".join(d.etiquetas())) or any(RE_LOGOUT.fullmatch(e) for e in texto.splitlines()), \
        "la app dejó la sesión (fallo duro)"
    assert not any("Error de conexión" in e for e in texto.splitlines()), "lo presentó como error de conectividad"
