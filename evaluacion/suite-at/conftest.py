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
  en la terminal lista aparte los no automatizables;
- con ``SUITE_MODO=h8`` (corrida oficial), un ``skip`` o un ``sin_test`` en el
  reporte marca la corrida como **inválida**: mensaje al final y exit ≠ 0 (ADR-030);
- también la invalida que la cadena local deje de responder en cualquier momento
  (``helpers.onchain.primera_caida``): se anuncia el primer test afectado y la
  corrida entera se repite después de levantarla (`correr-suite.sh` la verifica
  además antes de pytest y al terminar).
"""

import os
from pathlib import Path

import pytest

from helpers import reporte
from helpers.api import ClienteApi, url_api_configurada
from helpers.cuentas import crear_usuario
from helpers.modo import VAR_MODO, es_modo_h8, no_verificable, variables_h8_faltantes
from helpers.onchain import CHAIN_ID_SEPOLIA, CadenaCaida, ClienteRpc, primera_caida
from helpers.ws import ConexionWs, url_ws_configurada

# --------------------------------------------------------------------------------
# Corrida H8: las variables son obligatorias, no opcionales
# --------------------------------------------------------------------------------

# Con `SUITE_MODO=h8` la suite se niega a arrancar si falta alguna variable de
# `helpers.modo.VARIABLES_H8`. Sin el modo, los tests que dependen de cada variable
# siguen saltando solos (test_smoke.py y usos parciales). Medido en piloto-02b
# (INT-05): una corrida completa sin `EXCHANGE_WS_URL` dejó los tests de WebSocket en
# `skip` sin ningún aviso.


def pytest_configure(config):
    if not es_modo_h8():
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
    """Cliente REST sin token contra EXCHANGE_API_URL. Sin SUT: salta (falla en h8)."""
    if not url_api_configurada():
        no_verificable("EXCHANGE_API_URL no configurada: no hay SUT contra el cual correr")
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
    """Conexión WebSocket nueva contra EXCHANGE_WS_URL. Sin ella: salta (falla en h8)."""
    if not url_ws_configurada():
        no_verificable("EXCHANGE_WS_URL no configurada: no hay SUT WebSocket")
    conexion = ConexionWs()
    yield conexion
    conexion.cerrar()


@pytest.fixture(scope="session")
def rpc() -> ClienteRpc:
    """Cliente JSON-RPC del entorno on-chain (anvil chainId 11155111).

    Si el nodo no responde o no es la red esperada: salta (falla en h8).
    """
    cliente = ClienteRpc()
    try:
        chain_id = cliente.chain_id()
    except CadenaCaida as exc:  # ya registrada en helpers.onchain.primera_caida()
        no_verificable(f"{exc} (entorno/levantar-cadena.sh <celda> <puerto>)")
    except Exception as exc:  # respondió algo que no es JSON-RPC: no es un nodo
        no_verificable(f"{cliente.url} no responde como nodo JSON-RPC: {exc}")
    if chain_id != CHAIN_ID_SEPOLIA:
        no_verificable(
            f"chainId {chain_id} ≠ {CHAIN_ID_SEPOLIA} en {cliente.url}: no es la cadena "
            "del entorno (entorno/levantar-cadena.sh fija --chain-id 11155111)"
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

    # Cadena caída: el primer test durante el cual el nodo dejó de responder por
    # transporte (aunque el test haya atrapado la excepción o esté fuera de h8).
    caida = primera_caida()
    if caida is not None and getattr(item.config, "_cadena_caida", None) is None:
        item.config._cadena_caida = {"test": item.nodeid, **caida}


def _motivo_cadena_caida(config) -> str | None:
    caida = getattr(config, "_cadena_caida", None)
    if caida is None:
        return None
    return (
        "la cadena local dejó de responder durante la corrida "
        f"(primer fallo en {caida['test']}); levantarla y repetir la corrida entera "
        f"[{caida['hora']} {caida['metodo']} en {caida['url']}: {caida['error']}]"
    )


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
    los 57 ATs no automatizables con su motivo completo, que son párrafos— y es razonable
    que el evaluador lo use; que de eso dependa el dato primario de la evaluación es un
    defecto, no una decisión.
    """
    filas = _filas_del_reporte(session.config, exitstatus)
    motivo_cadena = _motivo_cadena_caida(session.config) if es_modo_h8() else None
    if filas is None and motivo_cadena is None:
        return
    if filas is not None:
        destino = os.environ.get("SUITE_RESULTADOS_AT")
        session.config._ruta_resultados = reporte.escribir_resultados(
            filas, Path(destino) if destino else reporte.RUTA_RESULTADOS
        )
        session.config._filas_reporte = filas

    # Corrida H8 inválida (ADR-030): se anuncia acá —este hook corre aun con
    # `--no-summary`— y se fuerza exit ≠ 0 aunque ningún test haya fallado.
    # La cadena caída va primero: explica cualquier skip/falla posterior.
    motivos = [motivo_cadena] if motivo_cadena else []
    if filas is not None and es_modo_h8():
        motivos += reporte.motivos_de_invalidez(filas)
    session.config._motivos_invalidez = motivos
    if motivos:
        tr = session.config.pluginmanager.get_plugin("terminalreporter")
        if tr is not None:
            tr.write_sep("!", f"CORRIDA H8 INVÁLIDA ({VAR_MODO}=h8)", red=True, bold=True)
            for motivo in motivos:
                tr.write_line(f"CORRIDA H8 INVÁLIDA: {motivo}", red=True)
            tr.write_line(
                "  el reporte por AT se escribió igual, pero no vale como evaluación "
                "(README de la suite, §\"Cómo leer resultados-at.csv\")",
                red=True,
            )
        if session.exitstatus == pytest.ExitCode.OK:
            session.exitstatus = pytest.ExitCode.TESTS_FAILED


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
    motivos = getattr(config, "_motivos_invalidez", [])
    if motivos:
        tr.write_line("CORRIDA H8 INVÁLIDA: " + " | ".join(motivos), red=True, bold=True)
    no_automatizados = [f for f in filas if f["resultado"] == "no_automatizado"]
    if no_automatizados:
        tr.write_line("")
        tr.write_line("ATs declarados no automatizables (se evalúan por otra vía):")
        for fila in no_automatizados:
            tr.write_line(f"  {fila['at_id']}: {fila['detalle']}")
