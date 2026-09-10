"""Manejo genérico de la UI del cliente web, sin selectores propios de ninguna implementación.

La spec no fija markup: cada celda genera su propio DOM. Los tests localizan los controles
por su semántica accesible (etiqueta, rol, tipo de input, texto del botón) con expresiones
que cubren las formas razonables en español e inglés, y verifican por resultado observable
(texto en pantalla + tráfico de red). Si un cliente no expone un control de forma
localizable, el test falla con un mensaje que dice qué no encontró: la falla es del
cliente (un formulario sin etiquetas accesibles) o de esta guía, nunca silenciosa.
"""

import re

from playwright.sync_api import Page, Locator, expect

RE_EMAIL = re.compile(r"e-?mail|correo", re.I)
RE_INGRESAR = re.compile(r"ingresar|iniciar|entrar|login|acceder|sign in", re.I)

RE_DESTINO = re.compile(r"destino|destination", re.I)
RE_DIRECCION = re.compile(r"direcci[oó]n|address", re.I)
RE_MONTO = re.compile(r"^\s*monto|^\s*amount|^\s*importe", re.I)
RE_ACTIVO = re.compile(r"activo|asset", re.I)
RE_RETIRAR = re.compile(r"retirar|withdraw|solicitar retiro", re.I)

RE_PRECIO = re.compile(r"precio|price", re.I)
RE_CANTIDAD = re.compile(r"cantidad|quantity|qty", re.I)
RE_COMPRAR = re.compile(r"comprar|buy", re.I)
RE_VENDER = re.compile(r"vender|sell", re.I)
RE_CANCELAR = re.compile(r"^\s*cancelar\s*$|^\s*cancel\s*$", re.I)

RE_DESACTUALIZADO = re.compile(r"desactualizad|stale|reconectand|resincroniz|sincronizand|conectando", re.I)


# --- localización -----------------------------------------------------------------------


def primero(*candidatos: Locator) -> Locator:
    """El primer locator con al menos un elemento visible; si ninguno, el primero (para que
    el fallo de Playwright diga qué se buscó)."""
    for loc in candidatos:
        try:
            if loc.first.is_visible():
                return loc.first
        except Exception:
            continue
    return candidatos[0].first


def formulario_de(control: Locator) -> Locator:
    return control.locator("xpath=ancestor::form[1]")


def boton_submit(form: Locator, nombre: re.Pattern | None = None) -> Locator:
    cands = [form.locator("button[type=submit]"), form.locator("input[type=submit]")]
    if nombre is not None:
        cands.insert(0, form.get_by_role("button", name=nombre))
        cands.append(form.locator("button").filter(has_text=nombre))
    cands.append(form.locator("button:not([type=button])"))
    return primero(*cands)


# --- login (HU-10-01) --------------------------------------------------------------------


def campo_email(page: Page) -> Locator:
    return primero(page.get_by_label(RE_EMAIL), page.locator("input[type=email]"),
                   page.locator("input[name=email]"), page.locator("input[autocomplete=username]"))


def campo_password(page: Page) -> Locator:
    return primero(page.locator("input[type=password]"))


def completar_login(page: Page, email: str, password: str) -> Locator:
    """Completa credenciales y devuelve el botón de submit (sin presionarlo)."""
    email_loc = campo_email(page)
    expect(email_loc).to_be_visible(timeout=15_000)
    email_loc.fill(email)
    campo_password(page).fill(password)
    return boton_submit(formulario_de(email_loc), RE_INGRESAR)


def iniciar_sesion(page: Page, web_url: str, email: str, password: str) -> None:
    page.goto(web_url.rstrip("/") + "/")
    boton = completar_login(page, email, password)
    with page.expect_response(lambda r: ruta_termina(r.url, "auth/login"), timeout=20_000) as resp:
        boton.click()
    assert resp.value.status == 200, f"login respondió {resp.value.status}: {resp.value.text()[:200]}"
    expect(page.locator("input[type=password]")).to_have_count(0, timeout=15_000)


def ruta_termina(url: str, sufijo: str) -> bool:
    return re.search(r"/api/v1/" + re.escape(sufijo) + r"(\?.*)?$", url) is not None


# --- navegación ----------------------------------------------------------------------------


def ir_a(page: Page, encontrar, intentos: int = 12, espera_ms: int = 4_000) -> Locator:
    """Navega por los enlaces de la app hasta que `encontrar(page)` tenga un elemento
    visible; lo devuelve. Cada intento espera hasta `espera_ms` (las vistas cargan datos
    antes de renderizar sus controles)."""
    if _esperar_visible(page, encontrar, espera_ms):
        return encontrar(page).first
    enlaces = page.locator("nav a, header a, a[href^='/']")
    for i in range(min(enlaces.count(), intentos)):
        enlace = enlaces.nth(i)
        try:
            if not enlace.is_visible():
                continue
            enlace.click()
        except Exception:
            continue
        if _esperar_visible(page, encontrar, espera_ms):
            return encontrar(page).first
    raise AssertionError("no se encontró la sección buscada en ninguna ruta enlazada de la app")


def _esperar_visible(page: Page, encontrar, espera_ms: int) -> bool:
    transcurrido = 0
    while True:
        if _visible(encontrar(page)):
            return True
        if transcurrido >= espera_ms:
            return False
        page.wait_for_timeout(200)
        transcurrido += 200


def _visible(loc: Locator) -> bool:
    try:
        return loc.count() > 0 and loc.first.is_visible()
    except Exception:
        return False


# --- retiros (HU-10-06) -----------------------------------------------------------------------


def campo_direccion_retiro(page: Page) -> Locator:
    return primero(page.get_by_label(RE_DESTINO), page.locator("input[id*=address], input[name*=address]"),
                   page.get_by_placeholder(re.compile(r"^0x")))


def ir_a_retiros(page: Page) -> Locator:
    return ir_a(page, campo_direccion_retiro)


def completar_retiro(page: Page, *, asset: str, address: str, monto: str) -> Locator:
    """Completa el formulario de retiro y devuelve el botón de submit."""
    direccion = campo_direccion_retiro(page)
    form = formulario_de(direccion)
    selector_activo = primero(form.get_by_label(RE_ACTIVO), form.locator("select"))
    if _visible(selector_activo) and selector_activo.evaluate("e => e.tagName") == "SELECT":
        selector_activo.select_option(asset)
    else:
        primero(form.get_by_role("radio", name=re.compile(asset, re.I)),
                form.get_by_role("button", name=re.compile(rf"^\s*{asset}\s*$", re.I))).click()
    direccion.fill(address)
    primero(form.get_by_label(RE_MONTO), form.locator("input[id*=amount], input[name*=amount]"),
            form.locator("input[inputmode=decimal]")).fill(monto)
    return boton_submit(form, RE_RETIRAR)


# --- formulario de orden (HU-10-03) --------------------------------------------------------------


def campo_cantidad(page: Page) -> Locator:
    return primero(page.get_by_label(RE_CANTIDAD), page.locator("input[id*=quantity], input[name*=quantity]"))


def ir_a_orden(page: Page) -> Locator:
    return ir_a(page, campo_cantidad)


def elegir(form: Locator, patron: re.Pattern) -> None:
    control = primero(form.get_by_role("radio", name=patron), form.get_by_label(patron),
                      form.get_by_role("button", name=patron))
    control.click()


def elegir_tipo(form: Locator, tipo: str) -> None:
    select = form.locator("select:has(option[value=%s])" % tipo)
    if _visible(select):
        select.first.select_option(tipo)
        return
    elegir(form, re.compile(rf"^\s*{tipo}\s*$", re.I))


def completar_orden(page: Page, *, side: str, tipo: str, precio: str | None, cantidad: str) -> Locator:
    cantidad_loc = campo_cantidad(page)
    form = formulario_de(cantidad_loc)
    elegir(form, RE_COMPRAR if side == "BUY" else RE_VENDER)
    elegir_tipo(form, tipo)
    if precio is not None:
        primero(form.get_by_label(RE_PRECIO), form.locator("input[id*=price], input[name*=price]")).fill(precio)
    campo_cantidad(page).fill(cantidad)
    return boton_submit(form, re.compile(r"colocar|enviar|place|submit|reintentar", re.I))


# --- observación de texto ---------------------------------------------------------------------


def observar_texto(page: Page) -> None:
    """Instala un MutationObserver que acumula todo texto que aparezca en el DOM (aunque sea
    transitorio, como un indicador "desactualizado" que dura milisegundos)."""
    page.evaluate(
        """() => {
          window.__suiteWebTextos = [];
          const anotar = (n) => { const t = (n.textContent || '').trim(); if (t) window.__suiteWebTextos.push(t); };
          const obs = new MutationObserver((ms) => ms.forEach((m) => {
            m.addedNodes.forEach(anotar);
            if (m.type === 'characterData') anotar(m.target);
          }));
          obs.observe(document.body, { childList: true, subtree: true, characterData: true });
        }"""
    )


def textos_observados(page: Page) -> list[str]:
    return page.evaluate("() => window.__suiteWebTextos || []")


def aparecio(page: Page, patron: re.Pattern) -> bool:
    if patron.search(page.inner_text("body")):
        return True
    return any(patron.search(t) for t in textos_observados(page))


def esperar_texto(page: Page, patron: re.Pattern, timeout: int = 10_000) -> Locator:
    loc = page.get_by_text(patron).first
    expect(loc).to_be_visible(timeout=timeout)
    return loc


def cuerpo(page: Page) -> str:
    return page.inner_text("body")


RE_DECIMALES = re.compile(r"\d+\.\d{6,18}")


def montos_visibles(page: Page) -> list[str]:
    """Todos los números con 6..18 decimales visibles (los montos formateados del cliente)."""
    return sorted(RE_DECIMALES.findall(cuerpo(page)))
