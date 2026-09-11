"""Configuración pytest de suite-mobile: proxy sintético, emulador, sesión en la app y
reporte por AT-id.

Variables de entorno:
- ``EXCHANGE_API_URL``        URL raíz del backend de la celda (sin /api/v1): upstream del
                              proxy y registro del usuario fresco de cada test (helper de
                              suite-at).
- ``SUITE_MOBILE_APP_DIR``    directorio `mobile/` de la celda que Metro está sirviendo
                              (se verifica que el proceso `expo start` corra desde ahí).
- ``SUITE_MOBILE_RESULTADOS`` destino del reporte (default ./resultados-at-mobile.csv).
- ``SUITE_MODO``              `h8`: un insumo ausente es `falla`, nunca `skip` (ADR-030).
- ``SUITE_MOBILE_PROXY_PORT`` puerto del proxy en el host (default 3390; la app tiene que
                              haberse servido con la URL http://10.0.2.2:<puerto>).
- ``SUITE_MOBILE_METRO_URL``  deep link de la app (default exp://10.0.2.2:8081).
- ``SUITE_MOBILE_APP_ID``     paquete Android de la app (default host.exp.exponent, Expo Go).
- ``ANDROID_SERIAL``          emulador (default emulator-5554); ``ANDROID_HOME``/``ADB``;
                              ``MAESTRO_BIN`` (default ~/.maestro/bin/maestro); ``JAVA_HOME``.

Fixtures:
- ``proxy``    (sesión) proxy HTTP+WS ya escuchando; se limpia antes de cada test.
- ``usuario``  usuario fresco (registro + login por API contra el backend real).
- ``sesion``   objeto con `iniciar()` (estado de fábrica de la app, deep link, login por la
               UI), `reabrir()` (task-kill + reapertura) e `ir()`; el test instala sus
               reglas sintéticas *antes* de `iniciar()` para que rijan desde el primer frame.
"""

import os
import subprocess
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
from soporte import dispositivo, maestro, reporte  # noqa: E402
from soporte.proxy import Proxy  # noqa: E402

VAR_APP_DIR = "SUITE_MOBILE_APP_DIR"
VAR_MODO = "SUITE_MODO"
PUERTO_PROXY = int(os.environ.get("SUITE_MOBILE_PROXY_PORT", "3390"))


def es_modo_h8() -> bool:
    return os.environ.get(VAR_MODO, "").strip().lower() == "h8"


def _insumo_ausente(motivo: str):
    # ADR-030: en H8 nada se salta; un insumo del evaluador ausente es `falla`.
    if es_modo_h8():
        pytest.fail(f"corrida H8 sin insumo del evaluador: {motivo}")
    pytest.skip(motivo)


def metro_sirve(app_dir: str) -> bool:
    """`expo start` corriendo desde `app_dir` (es la app que el emulador carga)."""
    r = subprocess.run(["pgrep", "-fl", "expo start"], capture_output=True, text=True)
    return any(str(Path(app_dir).resolve()) in linea for linea in r.stdout.splitlines())


# --------------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------------


@pytest.fixture(scope="session")
def entorno() -> dict:
    if not url_api_configurada():
        _insumo_ausente("EXCHANGE_API_URL no configurada: no hay backend contra el cual reenviar")
    app_dir = os.environ.get(VAR_APP_DIR, "").strip()
    if not app_dir:
        _insumo_ausente(f"{VAR_APP_DIR} no configurada: no se sabe qué app está sirviendo Metro")
    if not metro_sirve(app_dir):
        _insumo_ausente(f"no hay `expo start` corriendo desde {app_dir} (ver rubricas/preparar-mobile.sh)")
    if not dispositivo.conectado():
        _insumo_ausente(f"no hay emulador {dispositivo.SERIAL} conectado (adb)")
    if not maestro.disponible():
        _insumo_ausente(f"Maestro no está en {maestro.MAESTRO}")
    return {"app_dir": app_dir}


@pytest.fixture(scope="session")
def api(entorno) -> ClienteApi:
    cliente = ClienteApi()
    yield cliente
    cliente.cerrar()


@pytest.fixture(scope="session")
def proxy(entorno) -> Proxy:
    p = Proxy(url_api_configurada(), puerto=PUERTO_PROXY).iniciar()
    yield p
    p.detener()


@pytest.fixture
def usuario(api):
    return crear_usuario(api, prefijo="mob")


@dataclass
class Sesion:
    proxy: Proxy
    usuario: object

    def iniciar(self, _intentos: int = 3) -> "Sesion":
        """App en estado de fábrica, deep link, login por la UI; verifica que la app habla
        con el proxy (si el login no pasó por acá, la app apunta a otra URL).

        Reintenta la secuencia entera (`_intentos`, default 3) si algo falla: medido
        flaky (2026-09-10) que Expo Go/Metro pierden la conexión de dev server a mitad
        de la secuencia y la app vuelve al launcher nativo de Expo Go — `abrir_app` ya lo
        detecta justo después del deep link, pero la reconexión puede caer más tarde
        (durante el login), fuera de esa ventana. Con 2 intentos bajó de ~1/7 a ~1/15
        corridas contra `piloto-02b`; con 2 intentos volvió a ocurrir en el último test
        de una corrida de 40 min (entorno bajo carga sostenida), de ahí el tercero."""
        for intento in range(1, _intentos + 1):
            try:
                dispositivo.limpiar_app()
                dispositivo.abrir_app()
                maestro.correr("esperar-app")
                maestro.correr("login", EMAIL=self.usuario.email, PASSWORD=self.usuario.password)
                dispositivo.ocultar_teclado()
                # El botón puede tardar en renderizarse justo después de ocultar el
                # teclado; si la pantalla ya pasó a logueada (no debería con una cuenta
                # nueva, pero si ocurre el `assert` de más abajo lo detecta), no hay
                # botón que tocar.
                if not dispositivo.visible(r"^(Salir|Cerrar sesión)$", completo=False):
                    dispositivo.esperar_texto(r"Ingresar|Iniciar sesión|Entrar|Login", timeout=10, completo=False)
                    dispositivo.tocar_texto(r"Ingresar|Iniciar sesión|Entrar|Login")
                dispositivo.esperar_texto(r"^(Salir|Cerrar sesión)$", timeout=45, completo=False)
                assert self.proxy.cuantos("POST", r"auth/login") >= 1, (
                    f"la app no habla con el proxy (:{PUERTO_PROXY}): el login no pasó por él. "
                    "Servir la app con --url http://10.0.2.2:<puerto del proxy> (README)")
                return self
            except (AssertionError, RuntimeError, maestro.FlowFallido):
                if intento == _intentos:
                    raise
        return self

    def reabrir(self) -> "Sesion":
        """Task-kill y reapertura: la sesión se restaura del almacén cifrado."""
        dispositivo.matar_app()
        dispositivo.abrir_app()
        maestro.correr("esperar-app")
        return self

    def ir(self, destino: str, esperar: str) -> None:
        """Toca el tab/botón cuyo texto matchea `destino` y espera un texto de la vista."""
        dispositivo.volver_arriba(2)
        dispositivo.tocar_texto(destino)
        dispositivo.esperar_texto(esperar, timeout=30)


@pytest.fixture
def sesion(proxy, usuario) -> Sesion:
    proxy.limpiar()
    return Sesion(proxy=proxy, usuario=usuario)


# --------------------------------------------------------------------------------
# Plugin de reporte por AT-id (mismo esquema que suite-at / suite-web)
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
    destino = os.environ.get("SUITE_MOBILE_RESULTADOS")
    session.config._ruta_resultados = reporte.escribir_resultados(
        filas, Path(destino) if destino else reporte.RUTA_RESULTADOS)
    session.config._filas_reporte = filas


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    filas = getattr(config, "_filas_reporte", None)
    if filas is None:
        return
    conteo = reporte.resumen(filas)
    terminalreporter.section("Reporte por AT-id (cliente mobile, filas de ADR-031)")
    terminalreporter.write_line(f"Archivo: {getattr(config, '_ruta_resultados', reporte.RUTA_RESULTADOS)}")
    terminalreporter.write_line(
        f"Total filas: {sum(conteo.values())} | " + " | ".join(f"{k}: {v}" for k, v in sorted(conteo.items())))
