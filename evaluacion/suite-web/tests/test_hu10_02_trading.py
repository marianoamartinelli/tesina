"""HU-10-02 — Vista de trading: filas que exigen inyectar mensajes en el canal `orderbook`.

El libro se sirve sintético en los dos caminos que un cliente puede usar para el
snapshot (el mensaje `snapshot` del WS y `GET /market/orderbook`), con una `sequence`
que controla el test; las deltas reales del servidor se suprimen mientras dura el test.
Así el "Dado" no depende del estado del mercado de la celda.

Valores del escenario (2001.00 / 2002.00 / 2000.00) trasladados a la banda 3743.00 /
3744.00 / 3742.00 (hueco 3747.00, duplicado 3748.00) para que no coincidan con precios de
trades reales que la vista muestra al lado del libro; la propiedad (libro cruzado, hueco
de secuencia) es invariante al traslado.
"""

import re

import pytest

from soporte import sintetico as s
from soporte.ui import RE_DESACTUALIZADO, aparecio, cuerpo, ir_a, observar_texto
from tests.comunes import RE_ORDERBOOK, esperar_condicion

SEQ = 700_000
BIDS = [["3743000000", "1000000000000000000"]]
ASKS = [["3744000000", "1000000000000000000"]]
RE_VIVO = re.compile(r"en vivo|live|conectado", re.I)


def _libro_sintetico(sesion):
    """Sirve el libro sintético por REST y por WS (snapshot reescrito, deltas reales suprimidas)."""
    page = sesion.page
    import json

    def rest(route):
        if route.request.method != "GET":
            return route.fallback()
        route.fulfill(status=200, content_type="application/json", body=json.dumps(s.libro(SEQ, BIDS, ASKS)))

    page.route(RE_ORDERBOOK, rest)

    def reescribir(dato):
        if dato.get("channel") != "orderbook":
            return dato
        if dato.get("type") == "snapshot":
            return s.snapshot_ws(SEQ, BIDS, ASKS)
        if dato.get("type") == "update":
            return None
        return dato

    sesion.ws.reescribir = reescribir


def _vista_trading(sesion):
    page = sesion.page
    ir_a(page, lambda p: p.get_by_text(re.compile(r"3744\.00", re.I)))
    esperar_condicion(page, lambda: "3743.00" in cuerpo(page) and "3744.00" in cuerpo(page), 15_000,
                      "la vista no muestra el libro sintético")


def _snapshots(sesion) -> int:
    return sesion.registro.cuantos("GET", r"market/orderbook") + sesion.ws.suscripciones("orderbook")


@pytest.mark.at("AT-10-02-07")
def test_libro_cruzado_se_descarta_y_resincroniza(sesion):
    """HU-10-02 Escenario 7 (error/borde): libro cruzado se descarta y resincroniza.

    - Dado un orderbook con best_bid 3743.00 y best_ask 3744.00
    - Cuando llega un update que dejaría best_ask = 3742.00 < best_bid (viola INV-7)
    - Entonces el cliente descarta ese update sin aplicarlo
    - Y muestra "desactualizado" y pide un snapshot fresco antes de volver a "en vivo"
    """
    page = sesion.page
    _libro_sintetico(sesion)
    page.reload()
    _vista_trading(sesion)
    observar_texto(page)
    snapshots = _snapshots(sesion)

    # Cuando
    sesion.ws.inyectar(s.update_ws(SEQ + 1, asks=[["3742000000", "500000000000000000"]]), "orderbook")

    # Entonces: no se aplica; Y: pide snapshot y vuelve a "en vivo"
    esperar_condicion(page, lambda: _snapshots(sesion) > snapshots, 15_000, "no pidió un snapshot fresco")
    page.wait_for_timeout(1_500)
    texto = cuerpo(page)
    assert "3742.00" not in texto, "aplicó el update que cruza el libro"
    assert "3743.00" in texto and "3744.00" in texto
    assert aparecio(page, RE_DESACTUALIZADO), "no mostró el indicador de desactualizado"
    assert aparecio(page, RE_VIVO)


@pytest.mark.at("AT-10-02-08")
def test_hueco_de_secuencia_fuerza_resync_y_duplicado_se_descarta(sesion):
    """HU-10-02 Escenario 8 (error): gap de secuencia fuerza resync.

    - Dado un orderbook cuyo último mensaje procesado tiene sequence = s
    - Cuando llega un update con sequence = s+2 (hueco)
    - Entonces no lo aplica y fuerza snapshot + reconstrucción
    - Y un update posterior con sequence ≤ s se descarta sin aplicarse
    """
    page = sesion.page
    _libro_sintetico(sesion)
    page.reload()
    _vista_trading(sesion)
    snapshots = _snapshots(sesion)

    # Cuando: hueco
    sesion.ws.inyectar(s.update_ws(SEQ + 2, asks=[["3747000000", "1000000000000000000"]]), "orderbook")

    # Entonces
    esperar_condicion(page, lambda: _snapshots(sesion) > snapshots, 15_000, "el hueco no forzó un snapshot")
    page.wait_for_timeout(1_500)
    assert "3747.00" not in cuerpo(page), "aplicó el update con hueco de secuencia"

    # Y: duplicado / atrasado
    snapshots = _snapshots(sesion)
    sesion.ws.inyectar(s.update_ws(SEQ, asks=[["3748000000", "1000000000000000000"]]), "orderbook")
    page.wait_for_timeout(2_000)
    texto = cuerpo(page)
    assert "3748.00" not in texto, "aplicó un update con sequence ≤ s"
    assert "3743.00" in texto and "3744.00" in texto
