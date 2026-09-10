"""Deja el orderbook en el estado que exige el "Dado", usando sólo el contrato de la spec.

Antes (hasta piloto-02) los helpers ``requerir_*`` de las épicas 03 y 04 miraban el
libro y, si había liquidez residual de otro test, **saltaban** el test: 54 de los 57
``skip`` de piloto-02b fueron un único ask de 1 ETH @ 1990.00 que nadie retiró. Regla
nueva (ADR-030): el Dado se **construye**, y si el SUT no permite construirlo, eso es
una no conformidad del SUT, no un caso sin veredicto.

Procedimiento, exclusivamente por el contrato de la épica 09:

1. ``GET /market/orderbook``: si ningún nivel del lado pedido está en conflicto con
   la condición del Dado, no hay nada que hacer.
2. Si hay residuo, se recorren las sesiones que la suite inició
   (``helpers.cuentas.sesiones_iniciadas``, de la más reciente a la más antigua):
   ``GET /orders?status=OPEN|PARTIALLY_FILLED`` de cada cuenta y ``DELETE /orders/{id}``
   de cada orden del lado y precio en conflicto. Si el token no sirve (401: vencido,
   revocado por un test de logout o perdido en un reinicio) se hace login de nuevo con
   las credenciales registradas. Tras cada cuenta con cancelaciones se vuelve a mirar
   el libro y se corta apenas queda en el estado pedido.
3. Si después del barrido el residuo sigue en el libro, el test **falla** con el
   detalle de lo intentado: el SUT no permite dejar el libro en el estado del Dado
   (cancelación o libro que no responden al contrato, u orden que ninguna sesión de
   la suite lista como propia).

Un residuo que ya falló un barrido completo no se vuelve a barrer: los tests
siguientes con el mismo residuo fallan de inmediato con el mismo diagnóstico (el
barrido cuesta hasta dos ``GET /orders`` por cuenta creada en la corrida).
"""

from collections.abc import Callable

import pytest

from helpers.cuentas import Sesion, sesiones_iniciadas
from helpers.espera import esperar_hasta
from helpers.montos import a_int

SIDE_DEL_LADO = {"asks": "SELL", "bids": "BUY"}
ESTADOS_ABIERTOS = ("OPEN", "PARTIALLY_FILLED")
PROFUNDIDAD = 200

# (lado, descripción, niveles residuales) -> diagnóstico del barrido que ya falló
_residuos_irrecuperables: dict[tuple, str] = {}


def libro(api, depth: int = PROFUNDIDAD) -> dict:
    """GET /market/orderbook (200), reintentando ante RATE_LIMITED (429)."""

    def _get():
        resp = api.get("/market/orderbook", params={"depth": depth})
        if resp.status_code == 429:
            return None  # el rate limit no es un veredicto sobre el libro
        assert resp.status_code == 200, resp.text
        return resp.json()

    return esperar_hasta(_get, mensaje="GET /market/orderbook no respondió 200")


def _niveles_en_conflicto(api, lado: str, conflicto: Callable[[int], bool]) -> list:
    return [n for n in libro(api)[lado] if conflicto(a_int(n[0]))]


def _ordenes_abiertas(api_sesion) -> list[dict]:
    """Órdenes OPEN/PARTIALLY_FILLED de la cuenta, agotando la paginación por cursor.

    Devuelve ``None`` si el token ya no autentica (401).
    """
    items: list[dict] = []
    for estado in ESTADOS_ABIERTOS:
        cursor = None
        for _ in range(20):  # tope defensivo de páginas
            params: dict = {"status": estado, "limit": PROFUNDIDAD}
            if cursor:
                params["cursor"] = cursor
            resp = api_sesion.get("/orders", params=params)
            if resp.status_code == 401:
                return None
            assert resp.status_code == 200, (
                f"GET /orders?status={estado} respondió {resp.status_code}: {resp.text[:200]}"
            )
            cuerpo = resp.json()
            items.extend(cuerpo["items"])
            cursor = cuerpo.get("nextCursor")
            if not cursor:
                break
    return items


def _cancelar_en_conflicto(sesion: Sesion, side: str, conflicto) -> tuple[int, list[str]]:
    """Cancela las órdenes abiertas de la cuenta con ese `side` y precio en conflicto.

    Devuelve (cancelaciones exitosas, problemas) — un problema por cancelación que no
    respondió 200 o por sesión que no se pudo reautenticar.
    """
    api_sesion = sesion.api()
    try:
        abiertas = _ordenes_abiertas(api_sesion)
        if abiertas is None:
            api_sesion.cerrar()
            try:
                api_sesion = sesion.relogin()
            except AssertionError as exc:
                return 0, [f"{sesion.email}: no se pudo reautenticar ({exc})"]
            abiertas = _ordenes_abiertas(api_sesion)
            if abiertas is None:
                return 0, [f"{sesion.email}: GET /orders sigue en 401 con un token recién emitido"]

        exitosas, problemas = 0, []
        for orden in abiertas:
            if orden.get("side") != side or orden.get("priceMin") is None:
                continue
            if not conflicto(a_int(orden["priceMin"])):
                continue
            resp = api_sesion.delete(f"/orders/{orden['orderId']}")
            if resp.status_code == 200 and resp.json().get("status") == "CANCELLED":
                exitosas += 1
            else:
                problemas.append(
                    f"{sesion.email}: DELETE /orders/{orden['orderId']} "
                    f"({side} @ {orden['priceMin']}) respondió {resp.status_code}: {resp.text[:160]}"
                )
        return exitosas, problemas
    finally:
        api_sesion.cerrar()  # un cliente HTTP por cuenta barrida: no dejarlos abiertos


def asegurar(api, lado: str, conflicto: Callable[[int], bool], descripcion: str) -> None:
    """Deja `lado` sin niveles cuyo precio cumpla `conflicto`, o falla el test.

    `descripcion` nombra la condición del Dado en el mensaje (p. ej. "asks vacíos",
    "asks > 2000000000").
    """
    residuo = _niveles_en_conflicto(api, lado, conflicto)
    if not residuo:
        return

    clave = (lado, descripcion, tuple(tuple(n) for n in residuo))
    if clave in _residuos_irrecuperables:
        pytest.fail(_residuos_irrecuperables[clave], pytrace=False)

    side = SIDE_DEL_LADO[lado]
    cancelaciones, problemas = 0, []
    for sesion in reversed(sesiones_iniciadas()):
        try:
            exitosas, fallidas = _cancelar_en_conflicto(sesion, side, conflicto)
        except Exception as exc:  # una cuenta rota no debe frenar el barrido
            exitosas, fallidas = 0, [f"{sesion.email}: {exc!r}"]
        cancelaciones += exitosas
        problemas.extend(fallidas)
        if exitosas and not _niveles_en_conflicto(api, lado, conflicto):
            return

    restante = _niveles_en_conflicto(api, lado, conflicto)
    if not restante:
        return
    diagnostico = (
        f"el SUT no permite dejar el libro en el estado del Dado ({descripcion}): "
        f"tras barrer las {len(sesiones_iniciadas())} sesiones de la suite "
        f"({cancelaciones} cancelaciones con 200) persisten estos niveles en {lado}: "
        f"{restante[:3]}. No conformidad del SUT: la cancelación o el libro no responden "
        "al contrato (HU-04-04, HU-03-01), o la orden residual no aparece en GET /orders "
        "de ninguna cuenta de la suite (ADR-030)"
    )
    if problemas:
        diagnostico += ". Problemas del barrido: " + "; ".join(problemas[:5])
    _residuos_irrecuperables[clave] = diagnostico
    pytest.fail(diagnostico, pytrace=False)


# --- Condiciones habituales del "Dado" -------------------------------------------------

def asegurar_lado_vacio(api, lado: str) -> None:
    asegurar(api, lado, lambda _precio: True, f"{lado} vacíos")


def asegurar_libro_vacio(api) -> dict:
    asegurar_lado_vacio(api, "bids")
    asegurar_lado_vacio(api, "asks")
    return libro(api)


def asegurar_sin_asks_hasta(api, price_min: int) -> None:
    """Ningún ask con precio ≤ price_min (un BUY a ese precio descansa sin cruzar)."""
    asegurar(api, "asks", lambda p: p <= price_min, f"asks > {price_min}")


def asegurar_sin_bids_desde(api, price_min: int) -> None:
    """Ningún bid con precio ≥ price_min (un SELL a ese precio descansa sin cruzar)."""
    asegurar(api, "bids", lambda p: p >= price_min, f"bids < {price_min}")


def olvidar_residuos() -> None:
    """Vacía la memoria de residuos irrecuperables (tests del propio harness)."""
    _residuos_irrecuperables.clear()
