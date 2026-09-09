"""Configuración pytest de la suite AT: fixtures black-box + reporte por AT-id.

Fixtures principales (ver HELPERS.md):
- ``api``       cliente REST sin token (endpoints públicos / registro).
- ``usuario``   usuario fresco registrado y logueado (``usuario.api`` autenticado).
- ``usuario_b`` segundo usuario fresco (tests de aislamiento entre cuentas).
- ``ws``        conexión WebSocket nueva contra EXCHANGE_WS_URL.
- ``rpc``       cliente JSON-RPC contra el anvil del entorno (control on-chain).

Plugin de reporte:
- cada test declara sus ATs con ``@pytest.mark.at("AT-EE-SS-NN", ...)``;
- al terminar la corrida se vuelca ``resultados-at.csv`` con una fila por AT
  backend del catálogo (pasa/falla/skip/no_automatizado/sin_test) y el resumen
  en la terminal lista aparte los no automatizables.
"""

import os
from pathlib import Path

import pytest

from helpers import reporte
from helpers.api import ClienteApi, url_api_configurada
from helpers.cuentas import crear_usuario
from helpers.onchain import ClienteRpc
from helpers.ws import ConexionWs, url_ws_configurada

# --------------------------------------------------------------------------------
# Corrida H8: las variables son obligatorias, no opcionales
# --------------------------------------------------------------------------------

# Con `SUITE_MODO=h8` la suite se niega a arrancar si falta alguna. Sin el modo, los
# tests que dependen de cada variable siguen saltando solos (test_smoke.py y usos
# parciales). Medido en piloto-02b (INT-05): una corrida completa sin
# `EXCHANGE_WS_URL` dejó los tests de WebSocket en `skip` sin ningún aviso.
VAR_MODO = "SUITE_MODO"
VARIABLES_H8 = (
    "EXCHANGE_API_URL",
    "EXCHANGE_WS_URL",
    "SUITE_CMD_REINICIO_SUT",
    "EVAL_RPC_URL",
    "EVAL_USDC_ADDRESS",
    "EVAL_USDC_DEPLOY_BLOCK",
    "SUITE_RESULTADOS_AT",
)


def variables_h8_faltantes(entorno=os.environ) -> list[str]:
    return [v for v in VARIABLES_H8 if not entorno.get(v, "").strip()]


def pytest_configure(config):
    if os.environ.get(VAR_MODO, "").strip().lower() != "h8":
        return
    faltantes = variables_h8_faltantes()
    if faltantes:
        raise pytest.UsageError(
            f"{VAR_MODO}=h8 exige todas las variables de una corrida H8; faltan: "
            + ", ".join(faltantes)
            + " (README de la suite, §\"Cómo se corre una evaluación\")"
        )


# --------------------------------------------------------------------------------
# Fixtures black-box
# --------------------------------------------------------------------------------


@pytest.fixture(scope="session")
def api() -> ClienteApi:
    """Cliente REST sin token contra EXCHANGE_API_URL. Salta si no hay SUT."""
    if not url_api_configurada():
        pytest.skip("EXCHANGE_API_URL no configurada: no hay SUT contra el cual correr")
    cliente = ClienteApi()
    yield cliente
    cliente.cerrar()


@pytest.fixture
def usuario(api):
    """Usuario fresco (registro + login). Usar `usuario.api` para llamadas autenticadas."""
    return crear_usuario(api)


@pytest.fixture
def usuario_b(api):
    """Segundo usuario fresco, para tests de aislamiento por cuenta (HU-09-02)."""
    return crear_usuario(api, prefijo="at-b")


@pytest.fixture
def ws():
    """Conexión WebSocket nueva contra EXCHANGE_WS_URL. Salta si no está configurada."""
    if not url_ws_configurada():
        pytest.skip("EXCHANGE_WS_URL no configurada: no hay SUT WebSocket")
    conexion = ConexionWs()
    yield conexion
    conexion.cerrar()


@pytest.fixture(scope="session")
def rpc() -> ClienteRpc:
    """Cliente JSON-RPC del entorno on-chain (anvil chainId 11155111).

    Salta si el nodo no responde o no es la red esperada.
    """
    cliente = ClienteRpc()
    if not cliente.disponible():
        pytest.skip(
            f"nodo RPC no disponible o chainId ≠ 11155111 en {cliente.url} "
            "(levantar evaluacion/suite-at/entorno/)"
        )
    return cliente


# --------------------------------------------------------------------------------
# Plugin de reporte por AT-id
# --------------------------------------------------------------------------------


def _ats_del_item(item) -> list[str]:
    """AT-ids declarados por un test vía @pytest.mark.at (acumula múltiples markers)."""
    ats: list[str] = []
    for marker in item.iter_markers(name="at"):
        ats.extend(str(a) for a in marker.args)
    return ats


def pytest_collection_modifyitems(config, items):
    """Valida los AT-ids declarados contra el catálogo y no-automatizables.yaml."""
    ats_por_test = {}
    for item in items:
        ats = _ats_del_item(item)
        if ats:
            ats_por_test[item.nodeid] = ats

    config._ats_por_test = ats_por_test
    config._resultados_tests = {}

    if not ats_por_test:
        return

    catalogo = reporte.cargar_catalogo()
    no_autom = reporte.cargar_no_automatizables()
    problemas = reporte.validar_ats_declarados(ats_por_test, catalogo, no_autom)
    if problemas:
        raise pytest.UsageError(
            "AT-ids inválidos en markers @pytest.mark.at:\n  - " + "\n  - ".join(problemas)
        )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Acumula outcome y duración por test para el reporte por AT."""
    salida = yield
    report = salida.get_result()
    registro = item.config._resultados_tests.setdefault(
        item.nodeid, {"outcome": "passed", "duracion": 0.0}
    )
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
            registro["outcome"] = "failed"   # error de fixture cuenta como falla
        elif report.skipped:
            registro["outcome"] = "skipped"  # skip por falta de SUT/entorno
    elif report.when == "teardown" and report.failed:
        registro["outcome"] = "failed"


def _filas_del_reporte(config, exitstatus):
    """Filas del reporte por AT, o None si esta corrida no debe reportar."""
    ats_por_test = getattr(config, "_ats_por_test", {})
    if not ats_por_test:
        return None  # corrida sin tests de AT (p. ej. sólo smoke): no se reporta
    if exitstatus in (pytest.ExitCode.USAGE_ERROR, pytest.ExitCode.INTERRUPTED):
        return None  # corrida abortada (p. ej. marker inválido): no se reporta

    catalogo = reporte.cargar_catalogo()
    no_autom = reporte.cargar_no_automatizables()
    resultados_tests = {
        nodeid: datos
        for nodeid, datos in config._resultados_tests.items()
        if nodeid in ats_por_test
    }
    return reporte.agregar_resultados(catalogo, no_autom, resultados_tests, ats_por_test)


def pytest_sessionfinish(session, exitstatus):
    """Escribe resultados-at.csv — el dato primario de H8.

    Va acá y **no** en `pytest_terminal_summary` porque ese hook no corre con
    `--no-summary`: medido en la pre-piloto, una corrida con ese flag terminaba en verde
    y **no dejaba CSV**, sin ningún aviso. El flag es de presentación —el resumen imprime
    los 56 ATs no automatizables con su motivo completo, que son párrafos— y es razonable
    que el evaluador lo use; que de eso dependa el dato primario de la evaluación es un
    defecto, no una decisión.
    """
    filas = _filas_del_reporte(session.config, exitstatus)
    if filas is None:
        return
    destino = os.environ.get("SUITE_RESULTADOS_AT")
    session.config._ruta_resultados = reporte.escribir_resultados(
        filas, Path(destino) if destino else reporte.RUTA_RESULTADOS
    )
    session.config._filas_reporte = filas


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """Resume por categoría en la terminal (el CSV ya lo escribió `sessionfinish`)."""
    filas = getattr(config, "_filas_reporte", None)
    if filas is None:
        return
    ruta = getattr(config, "_ruta_resultados", reporte.RUTA_RESULTADOS)

    conteo = reporte.resumen(filas)
    total = sum(conteo.values())
    tr = terminalreporter
    tr.section("Reporte por AT-id (backend, épicas 01–09)")
    tr.write_line(f"Archivo: {ruta}")
    tr.write_line(
        f"Total ATs backend: {total} | "
        + " | ".join(f"{k}: {v}" for k, v in sorted(conteo.items()))
    )
    no_automatizados = [f for f in filas if f["resultado"] == "no_automatizado"]
    if no_automatizados:
        tr.write_line("")
        tr.write_line("ATs declarados no automatizables (se evalúan por otra vía):")
        for fila in no_automatizados:
            tr.write_line(f"  {fila['at_id']}: {fila['detalle']}")
