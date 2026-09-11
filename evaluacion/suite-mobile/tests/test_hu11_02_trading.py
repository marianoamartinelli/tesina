"""HU-11-02 — Vista de trading: fila que exige inyectar un delta en el canal `orderbook`.

El libro se sirve sintético por los dos caminos (snapshot WS reescrito y `GET
/market/orderbook`) con una `sequence` que controla el test, y las deltas reales del
servidor se suprimen. Banda 3743.00 / 3744.00 (bid/ask), hueco con 3747.00.
"""

import re
import time

import pytest

from soporte import dispositivo as d
from soporte import sintetico as s
from tests.comunes import DESTINO_TRADING, ESPERAR_TRADING, esperar_condicion

SEQ = 700_000
BIDS = [["3743000000", "1000000000000000000"]]
ASKS = [["3744000000", "1000000000000000000"]]


def _libro_sintetico(proxy, estado):
    proxy.regla("GET", r"market/orderbook", lambda p: (200, s.libro(estado["seq"], BIDS, ASKS)))

    def reescribir(dato):
        if dato.get("channel") != "orderbook":
            return dato
        if dato.get("type") == "snapshot":
            return s.snapshot_ws(estado["seq"], BIDS, ASKS)
        if dato.get("type") == "update":
            return None
        return dato

    proxy.ws.reescribir = reescribir


def _snapshots(proxy) -> int:
    return proxy.cuantos("GET", r"market/orderbook") + proxy.ws.suscripciones("orderbook")


@pytest.mark.at("AT-11-02-08")
def test_hueco_de_secuencia_descarta_y_resincroniza(sesion):
    """HU-11-02 Escenario 8 (borde): resync por deltas fuera de secuencia.

    - Dado un orderbook en vivo cuyo último mensaje procesado tenía sequence = s
    - Cuando llega un delta con sequence = s + 2 (hueco) en el mismo canal
    - Entonces el cliente descarta ese delta, solicita un nuevo snapshot y reemplaza el
      estado local por el snapshot antes de seguir aplicando deltas
    """
    proxy = sesion.proxy
    estado = {"seq": SEQ}
    _libro_sintetico(proxy, estado)
    sesion.iniciar()
    sesion.ir(DESTINO_TRADING, ESPERAR_TRADING)
    d.esperar_texto(r"3744\.00", timeout=30)
    esperar_condicion(lambda: proxy.ws.conexion_de("orderbook") is not None, 15, "no hay suscripción WS a orderbook")
    snapshots = _snapshots(proxy)

    # Cuando: hueco (el snapshot fresco que pida será más nuevo que el hueco)
    estado["seq"] = SEQ + 5
    proxy.ws.inyectar(s.update_ws(SEQ + 2, asks=[["3747000000", "1000000000000000000"]]), "orderbook")

    # Entonces
    esperar_condicion(lambda: _snapshots(proxy) > snapshots, 15, "el hueco no forzó un snapshot fresco")
    time.sleep(2)
    etiquetas = d.etiquetas()
    texto = "\n".join(etiquetas)
    assert not re.search(r"3747\.00", texto), "aplicó el delta con hueco de secuencia"
    assert re.search(r"3743\.00", texto) and re.search(r"3744\.00", texto), f"el libro no muestra el snapshot: {texto[:400]}"
