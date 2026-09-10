"""Configuración pytest de suite-web: fixtures de sesión en el navegador + reporte por AT-id.

Variables de entorno:
- ``WEB_URL``           URL del cliente web servido (p. ej. http://127.0.0.1:4303). Sin
                        ella, los tests contra el SUT se saltan.
- ``EXCHANGE_API_URL``  URL raíz del backend de la celda (sin /api/v1): registra el usuario
                        fresco de cada test por la API pública (mismo helper que suite-at).
- ``SUITE_WEB_RESULTADOS``  destino del reporte (default ./resultados-at-web.csv).

Fixtures:
- ``usuario``  usuario fresco (registro + login por API; `helpers.cuentas` de suite-at).
- ``sesion``   página de Playwright con la sesión iniciada por la UI, el registro de
               requests y un ProxyWs ya instalado (antes de cargar la app).
"""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

DIR_SUITE = Path(__file__).resolve().parent
DIR_SUITE_AT = DIR_SUITE.parent / "suite-at"
sys.path.insert(0, str(DIR_SUITE))
sys.path.insert(0, str(DIR_SUITE_AT))

from helpers.api import ClienteApi, url_api_configurada  # noqa: E402  (suite-at)
from helpers.cuentas import crear_usuario  # noqa: E402  (suite-at)
from soporte import reporte  # noqa: E402
from soporte.inyeccion import ProxyWs, Registro  # noqa: E402
from soporte.ui import iniciar_sesion  # noqa: E402

VAR_WEB_URL = "WEB_URL"


def url_web_configurada() -> str | None:
    valor = os.environ.get(VAR_WEB_URL, "").strip().rstrip("/")
    return valor or None


# --------------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------------


VAR_MODO = "SUITE_MODO"


def es_modo_h8() -> bool:
    return os.environ.get(VAR_MODO, "").strip().lower() == "h8"


def _insumo_ausente(motivo: str):
    # ADR-030: en una corrida H8 nada se salta; un insumo del evaluador ausente es `falla`
    # (misma regla que suite-at/helpers/modo.py). Fuera de h8 (uso parcial) se salta.
    if es_modo_h8():
        pytest.fail(f"corrida H8 sin insumo del evaluador: {motivo}")
    pytest.skip(motivo)


@pytest.fixture(scope="session")
def web_url() -> str:
    url = url_web_configurada()
    if not url:
        _insumo_ausente(f"{VAR_WEB_URL} no configurada: no hay cliente web contra el cual correr")
    return url


@pytest.fixture(scope="session")
def api() -> ClienteApi:
    if not url_api_configurada():
        _insumo_ausente("EXCHANGE_API_URL no configurada: no se pueden registrar usuarios de prueba")
    cliente = ClienteApi()
    yield cliente
    cliente.cerrar()


@pytest.fixture
def usuario(api):
    return crear_usuario(api, prefijo="web")


@dataclass
class Sesion:
    page: object
    usuario: object
    web_url: str
    registro: Registro
    ws: ProxyWs


@pytest.fixture
def sesion(page, web_url, usuario) -> Sesion:
    """Página con la sesión iniciada por la UI; el proxy WS y el registro de requests se
    instalan antes de cargar la app, así ven todo desde el primer frame."""
    page.set_default_timeout(15_000)
    registro = Registro(page)
    proxy = ProxyWs(page)
    iniciar_sesion(page, web_url, usuario.email, usuario.password)
    return Sesion(page=page, usuario=usuario, web_url=web_url, registro=registro, ws=proxy)


# --------------------------------------------------------------------------------
# Plugin de reporte por AT-id (mismo esquema que suite-at)
# --------------------------------------------------------------------------------


def _ats_del_item(item) -> list[str]:
    ats: list[str] = []
    for marker in item.iter_markers(name="at"):
        ats.extend(str(a) for a in marker.args)
    return ats


def pytest_collection_modifyitems(config, items):
    ats_por_test = {item.nodeid: _ats_del_item(item) for item in items if _ats_del_item(item)}
    config._ats_por_test = ats_por_test
    config._resultados_tests = {}
    if not ats_por_test:
        return
    problemas = reporte.validar_ats_declarados(ats_por_test, reporte.cargar_filas())
    if problemas:
        raise pytest.UsageError("AT-ids inválidos en markers @pytest.mark.at:\n  - " + "\n  - ".join(problemas))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    salida = yield
    report = salida.get_result()
    registro = item.config._resultados_tests.setdefault(item.nodeid, {"outcome": "passed", "duracion": 0.0})
    registro["duracion"] += report.duration
    if report.when == "call":
        if report.failed:
            registro["outcome"] = "failed"
        elif report.skipped:
            registro["outcome"] = "skipped"
        elif registro["outcome"] != "failed":
            registro["outcome"] = "passed"
    elif report.when == "setup":
        if report.failed:
            registro["outcome"] = "failed"
        elif report.skipped:
            registro["outcome"] = "skipped"
    elif report.when == "teardown" and report.failed:
        registro["outcome"] = "failed"


def pytest_sessionfinish(session, exitstatus):
    ats_por_test = getattr(session.config, "_ats_por_test", {})
    if not ats_por_test or exitstatus in (pytest.ExitCode.USAGE_ERROR, pytest.ExitCode.INTERRUPTED):
        return
    resultados = {n: d for n, d in session.config._resultados_tests.items() if n in ats_por_test}
    filas = reporte.agregar_resultados(reporte.cargar_filas(), resultados, ats_por_test)
    destino = os.environ.get("SUITE_WEB_RESULTADOS")
    session.config._ruta_resultados = reporte.escribir_resultados(
        filas, Path(destino) if destino else reporte.RUTA_RESULTADOS
    )
    session.config._filas_reporte = filas


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    filas = getattr(config, "_filas_reporte", None)
    if filas is None:
        return
    conteo = reporte.resumen(filas)
    terminalreporter.section("Reporte por AT-id (cliente web, filas de ADR-031)")
    terminalreporter.write_line(f"Archivo: {getattr(config, '_ruta_resultados', reporte.RUTA_RESULTADOS)}")
    terminalreporter.write_line(
        f"Total filas: {sum(conteo.values())} | " + " | ".join(f"{k}: {v}" for k, v in sorted(conteo.items()))
    )
