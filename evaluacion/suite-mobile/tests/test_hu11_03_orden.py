"""HU-11-03 — Formulario de orden: 422 por precio en una MARKET, reintento con el mismo
clientOrderId, conversión exacta del payload y crash entre envío y respuesta.

Ninguna fila necesita fondos: `POST /orders` lo responde el proxy (sintético) y el
usuario fresco queda en 0.
"""

import time

import pytest

from soporte import dispositivo as d
from soporte import sintetico as s
from soporte.proxy import RETENER
from tests.comunes import (DESTINO_OPERAR, ESPERAR_OPERAR, RE_MONTO, RE_PRICE_NOT_ALLOWED, RE_YA_ENVIADA,
                           backend_ordenes, client_ids, esperar_condicion, orden_sintetica_echo, reintentar_orden)
from tests.comunes import enviar_orden as _enviar


@pytest.mark.at("AT-11-03-08")
def test_market_con_precio_rechazada_por_el_backend(sesion):
    """HU-11-03 Escenario 8 (error): MARKET con precio.

    - Dado type = MARKET con un precio especificado (acá: el cliente envía una MARKET
      válida y el backend sintético responde como si trajera precio)
    - Cuando se envía
    - Entonces el backend responde PRICE_NOT_ALLOWED (422) y la UI lo informa
    """
    proxy = sesion.proxy
    proxy.responder("POST", r"orders", 422, s.error("PRICE_NOT_ALLOWED", "Una orden MARKET no admite precio",
                                                      {"field": "priceMin"}))
    sesion.iniciar()
    sesion.ir(DESTINO_OPERAR, ESPERAR_OPERAR)
    antes = set(d.texto_completo().splitlines())

    _enviar(tipo="MARKET", precio="", cantidad="0.01")
    posts = proxy.esperar("POST", r"orders", 0, 20)
    assert posts[-1].status == 422
    d.esperar_texto(RE_PRICE_NOT_ALLOWED, timeout=15, nuevo_respecto=antes, entero=True)


@pytest.mark.at("AT-11-03-11")
def test_reintento_con_el_mismo_client_order_id(sesion):
    """HU-11-03 Escenario 11 (idempotencia): reintento con el mismo clientOrderId.

    - Dado un alta que ya fue aceptada por el backend con un clientOrderId dado (acá: el
      proxy retiene la respuesta del primer POST hasta que el cliente la da por perdida;
      el backend sintético la registró)
    - Cuando el cliente reintenta el envío con el mismo clientOrderId
    - Entonces el backend responde DUPLICATE_CLIENT_ORDER_ID (409)
    - Y la UI lo trata como "ya enviada" sin crear una segunda orden
    """
    proxy = sesion.proxy
    estado = {"items": []}
    backend_ordenes(proxy, estado)
    intentos = {"n": 0}

    def al_crear(p):
        intentos["n"] += 1
        c = p.cuerpo or {}
        if intentos["n"] == 1:
            estado["items"].append(s.orden(client_order_id=c.get("clientOrderId", ""), price_min=c.get("priceMin"),
                                           quantity_wei=c.get("quantityWei", "0")))
            return RETENER
        return 409, s.error("DUPLICATE_CLIENT_ORDER_ID", "clientOrderId ya usado", {"clientOrderId": c.get("clientOrderId")})

    proxy.regla("POST", r"orders", al_crear)
    sesion.iniciar()
    sesion.ir(DESTINO_OPERAR, ESPERAR_OPERAR)

    # Dado: primer envío sin respuesta
    _enviar(tipo="LIMIT", precio="2000.50", cantidad="0.01")
    proxy.esperar("POST", r"orders", 0, 20)
    d.esperar_texto(r"Reintentar", timeout=40)  # el cliente dio por perdido el envío

    # Cuando: reintento del mismo envío, sin editar campos (editar sería otro intento, RN-8)
    reintentar_orden()
    proxy.esperar("POST", r"orders", 1, 20)

    # Entonces
    ids = client_ids(proxy, r"orders", "clientOrderId")
    assert len(ids) == 2 and ids[0] and ids[0] == ids[1], ids
    assert proxy.los("POST", r"orders")[1].status == 409
    d.esperar_texto(RE_YA_ENVIADA, timeout=15)
    time.sleep(2)
    assert proxy.cuantos("POST", r"orders") == 2, "siguió reenviando"
    assert len(estado["items"]) == 1


@pytest.mark.at("AT-11-03-14")
def test_conversion_exacta_a_unidad_minima(sesion):
    """HU-11-03 Escenario 14 (borde): conversión exacta sin floats.

    - Dado entrada humana cantidad 0.0001 y precio 2000.50
    - Cuando el cliente convierte a unidad mínima
    - Entonces envía quantityWei = "100000000000000" y priceMin = "2000500000" como strings

    Un cliente conforme bloquea la orden 0.0001 @ 2000.50 antes de enviarla (notional
    0.20 USDC < mínimo, AT-11-03-06), así que los dos vectores se afirman en dos órdenes
    que superan el mínimo: 0.0001 ETH @ 150000.00 y 0.005 ETH @ 2000.50. El proxy acepta
    ambas (201 sintético) y registra el cuerpo.
    """
    proxy = sesion.proxy
    estado = {"items": []}
    backend_ordenes(proxy, estado, al_crear=orden_sintetica_echo(estado))
    sesion.iniciar()
    sesion.ir(DESTINO_OPERAR, ESPERAR_OPERAR)

    _enviar(tipo="LIMIT", precio="150000.00", cantidad="0.0001")
    primero = proxy.esperar("POST", r"orders", 0, 20)[0].cuerpo
    assert primero["quantityWei"] == "100000000000000", primero
    assert primero["priceMin"] == "150000000000", primero

    _enviar(tipo="LIMIT", precio="2000.50", cantidad="0.005")
    segundo = proxy.esperar("POST", r"orders", 1, 20)[1].cuerpo
    assert segundo["priceMin"] == "2000500000", segundo
    assert segundo["quantityWei"] == "5000000000000000", segundo
    for cuerpo in (primero, segundo):
        for campo in ("quantityWei", "priceMin"):
            assert isinstance(cuerpo[campo], str) and RE_MONTO.match(cuerpo[campo]), (campo, cuerpo[campo])


@pytest.mark.at("AT-11-03-18")
def test_crash_entre_envio_y_respuesta(sesion):
    """HU-11-03 Escenario 18 (recuperación): crash entre envío y respuesta.

    - Dado un order intent con clientOrderId persistido en estado pendiente antes del envío
    - Cuando el SO termina la app después de enviar pero antes de recibir respuesta (el
      proxy retiene la respuesta; task-kill), y el usuario reabre la app
    - Entonces el cliente detecta el registro pendiente y consulta/reintenta con el mismo
      clientOrderId
    - Y si la orden ya había sido aceptada, el backend responde DUPLICATE_CLIENT_ORDER_ID
      (409) y la UI lo trata como "ya enviada", luego limpia el registro
    """
    proxy = sesion.proxy
    estado = {"items": []}
    backend_ordenes(proxy, estado)
    fase = {"n": 1}

    def al_crear(p):
        c = p.cuerpo or {}
        if fase["n"] == 1:
            estado["items"].append(s.orden(client_order_id=c.get("clientOrderId", ""), price_min=c.get("priceMin"),
                                           quantity_wei=c.get("quantityWei", "0")))
            return RETENER
        return 409, s.error("DUPLICATE_CLIENT_ORDER_ID", "clientOrderId ya usado", {"clientOrderId": c.get("clientOrderId")})

    proxy.regla("POST", r"orders", al_crear)
    sesion.iniciar()
    sesion.ir(DESTINO_OPERAR, ESPERAR_OPERAR)
    _enviar(tipo="LIMIT", precio="2000.50", cantidad="0.01")
    primero = proxy.esperar("POST", r"orders", 0, 20)[0]
    clave = (primero.cuerpo or {}).get("clientOrderId")
    assert clave, primero.cuerpo

    # Cuando: task-kill con la respuesta en vuelo; reapertura
    d.matar_app()
    fase["n"] = 2
    proxy.liberar()
    sesion.reabrir()
    sesion.ir(DESTINO_OPERAR, ESPERAR_OPERAR)

    # Entonces: consulta o reintento con el mismo clientOrderId
    def consulto_o_reintento():
        posts = [p for p in proxy.los("POST", r"orders") if (p.cuerpo or {}).get("clientOrderId") == clave]
        gets = [p for p in proxy.los("GET", r"orders") if clave in p.parametro("clientOrderId")]
        return len(posts) >= 2 or gets

    esperar_condicion(consulto_o_reintento, 30, f"no consultó ni reintentó con clientOrderId={clave}")
    otros = [i for i in client_ids(proxy, r"orders", "clientOrderId") if i != clave]
    assert not otros, f"envió otro clientOrderId: {otros}"
    d.esperar_texto(RE_YA_ENVIADA, timeout=20)
    assert len(estado["items"]) == 1

    # Y: limpia el registro: otra reapertura no vuelve a consultar ni reenviar ese intent
    posts_antes = proxy.cuantos("POST", r"orders")
    gets_antes = len([p for p in proxy.los("GET", r"orders") if clave in p.parametro("clientOrderId")])
    sesion.reabrir()
    sesion.ir(DESTINO_OPERAR, ESPERAR_OPERAR)
    time.sleep(8)
    assert proxy.cuantos("POST", r"orders") == posts_antes, "reenvió el intent ya resuelto"
    assert len([p for p in proxy.los("GET", r"orders") if clave in p.parametro("clientOrderId")]) == gets_antes, \
        "volvió a consultar el intent ya resuelto: no limpió el registro"
