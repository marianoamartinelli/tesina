"""HU-10-01 — Pantalla de login: fila que exige adulterar el payload / una respuesta 422."""

import re

import pytest
from playwright.sync_api import expect

from soporte import sintetico as s
from soporte.inyeccion import Registro, responder
from soporte.ui import completar_login, cuerpo, ruta_termina
from tests.comunes import esperar_condicion

TEXTO_ISSUE = "El campo email debe ser un string"


@pytest.mark.at("AT-10-01-05")
def test_validation_error_muestra_mensajes_por_campo_y_permanece_en_login(page, web_url, usuario):
    """HU-10-01 Escenario 5 (error): validación de esquema.

    - Dado un payload de login que no cumple el esquema (acá el backend sintético responde
      como si el email no fuera un string; el cliente sano no lo produce)
    - Cuando la API responde VALIDATION_ERROR (422) con details.issues
    - Entonces el cliente muestra los mensajes por campo derivados de details.issues
    - Y no navega fuera de login

    El item de `issues` no tiene esquema fijo en la spec: se envían `field`, `reason`,
    `message` y `code` con el mismo texto para que cualquier cliente lo encuentre.
    """
    registro = Registro(page)
    issue = {"field": "email", "reason": TEXTO_ISSUE, "message": TEXTO_ISSUE, "code": "invalid_type"}
    responder(page, re.compile(r".*/api/v1/auth/login$"), 422,
              s.error("VALIDATION_ERROR", "El payload no cumple el esquema", {"issues": [issue]}),
              metodo="POST")
    page.goto(web_url + "/")
    boton = completar_login(page, usuario.email, usuario.password)

    # Cuando
    with page.expect_response(lambda r: ruta_termina(r.url, "auth/login") and r.request.method == "POST") as resp:
        boton.click()
    assert resp.value.status == 422

    # Entonces: el texto del issue, asociado al campo, está en pantalla
    esperar_condicion(page, lambda: TEXTO_ISSUE in cuerpo(page), 10_000, "no muestra el mensaje del issue")
    # Y: sigue en login (formulario visible), sin llamadas autenticadas posteriores
    expect(page.locator("input[type=password]")).to_be_visible()
    assert registro.cuantos("GET", "balances") == 0 and registro.cuantos("GET", "orders") == 0
