"""HU-10-05 — Balances: filas que exigen inyectar un evento `balance` inconsistente.

El usuario es fresco (balances en 0): cualquier monto distinto de 0 que aparezca tras la
inyección sólo puede venir del evento inyectado.
"""

import re

import pytest

from soporte import sintetico as s
from soporte.ui import cuerpo, ir_a
from tests.comunes import esperar_condicion

RE_NEGATIVO = re.compile(r"(?<![\w/:])-\s?\d")
RE_DISPONIBLE = re.compile(r"disponible|available", re.I)


def _vista_balances(sesion):
    page = sesion.page
    ir_a(page, lambda p: p.get_by_text(RE_DISPONIBLE))
    esperar_condicion(page, lambda: sesion.ws.suscripciones("balances") >= 1, 15_000,
                      "el cliente no se suscribió al canal balances")
    page.wait_for_timeout(1_000)


def _inyectar_balance(sesion, **campos):
    sesion.ws.inyectar(s.evento_balance(sequence=sesion.ws.siguiente_secuencia("balances"), **campos), "balances")


@pytest.mark.at("AT-10-05-07a")
def test_update_con_disponible_negativo_se_descarta(sesion):
    """HU-10-05 Escenario 7a (error/borde): update con disponible negativo se descarta.

    - Dado un update que establecería el disponible de ETH en "-1" (viola INV-2)
    - Cuando el cliente lo recibe
    - Entonces descarta el dato inconsistente (no muestra negativos ni lo corrige a 0)
    - Y solicita un snapshot fresco para resincronizar
    """
    page = sesion.page
    _vista_balances(sesion)
    snapshots = sesion.registro.cuantos("GET", "balances")

    # Cuando
    _inyectar_balance(sesion, asset="ETH", available="-1", locked="0", total="-1")

    # Y: snapshot fresco; Entonces: nada negativo en pantalla
    esperar_condicion(page, lambda: sesion.registro.cuantos("GET", "balances") > snapshots, 15_000,
                      "no pidió un snapshot fresco de balances")
    page.wait_for_timeout(1_000)
    assert not RE_NEGATIVO.search(cuerpo(page)), "muestra un monto negativo"


@pytest.mark.at("AT-10-05-07b")
def test_update_con_total_incoherente_se_descarta(sesion):
    """HU-10-05 Escenario 7b (error/borde): update con total incoherente se descarta.

    - Dado un update con available = 5000000, locked = 10000000 y total = 14999999 (viola INV-3)
    - Cuando el cliente lo recibe
    - Entonces descarta el dato inconsistente (no rompe INV-3 en pantalla)
    - Y resincroniza con un snapshot fresco
    """
    page = sesion.page
    _vista_balances(sesion)
    snapshots = sesion.registro.cuantos("GET", "balances")

    # Cuando
    _inyectar_balance(sesion, asset="USDC", available="5000000", locked="10000000", total="14999999")

    # Y / Entonces
    esperar_condicion(page, lambda: sesion.registro.cuantos("GET", "balances") > snapshots, 15_000,
                      "no pidió un snapshot fresco de balances")
    page.wait_for_timeout(1_000)
    texto = cuerpo(page)
    for monto in ("5.000000", "10.000000", "14.999999", "15.000000"):
        assert monto not in texto, f"aplicó el update inconsistente ({monto} visible)"
