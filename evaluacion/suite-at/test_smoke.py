"""Smoke tests del propio harness (no requieren SUT ni entorno on-chain).

Validan que los helpers, el catálogo y el plugin de reporte funcionan antes de
escribir/correr los tests por épica. Deben pasar siempre:

    cd evaluacion/suite-at && ../../.venv/bin/python -m pytest test_smoke.py
"""

import secrets

import pytest

import catalogo
from helpers import cuentas, errores, libro, modo, montos, reporte
from helpers.cuentas import PASSWORD_DEFECTO, email_unico
from helpers.eip55 import a_checksum, es_direccion_valida, romper_checksum
from helpers.espera import esperar_hasta

pytest_plugins = ("pytester",)  # corridas de pytest en subproceso (TestCorridaH8)

# ------------------------------------------------------------------------------
# helpers/montos.py
# ------------------------------------------------------------------------------


class TestMontos:
    def test_montos_validos(self):
        for valor in ["0", "1", "1500000000", "100000000000000", str(10**30)]:
            assert montos.es_monto_valido(valor), valor

    def test_montos_invalidos(self):
        # casos inválidos de la spec (convenciones-monetarias §5)
        for valor in ["1.5", "1,500", "1e9", "-5", "01", "+1", "", " 1", "1 "]:
            assert not montos.es_monto_valido(valor), repr(valor)

    def test_numero_json_no_es_monto(self):
        # un número JSON parseado (int/float/bool de Python) no es serialización válida
        for valor in [1500000000, 1.5, 0, True, None]:
            assert not montos.es_monto_valido(valor), repr(valor)

    def test_assert_monto_devuelve_int(self):
        assert montos.assert_monto("2000500000", "priceMin") == 2000500000

    def test_assert_monto_falla_con_numero_json(self):
        with pytest.raises(AssertionError):
            montos.assert_monto(2000500000, "priceMin")

    def test_a_str_rechaza_negativos_y_bool(self):
        with pytest.raises(ValueError):
            montos.a_str(-1)
        with pytest.raises(ValueError):
            montos.a_str(True)

    def test_quote_min_ejemplo_de_la_spec(self):
        # activos-y-par §3.2: 1 ETH @ 2000.50 USDC/ETH ⇒ 2 000 500 000 USDC-min
        assert montos.quote_min(10**18, 2_000_500_000) == 2_000_500_000

    def test_quote_min_trunca_con_floor(self):
        # 0.0001 ETH @ 2000.00 ⇒ 0.2 USDC = 200000 USDC-min (exacto)
        assert montos.quote_min(10**14, 2_000_000_000) == 200_000
        # caso con residuo: 1 wei @ 2000.50 ⇒ floor(2000500000 / 10^18) = 0
        assert montos.quote_min(1, 2_000_500_000) == 0

    def test_producto_intermedio_supera_64_bits(self):
        # q_wei × price_min ~ 10^30 debe ser exacto (int de Python, sin overflow)
        q_wei, price_min = 10**18, 10**12
        assert q_wei * price_min == 10**30
        assert montos.quote_min(q_wei, price_min) == 10**12

    def test_fee_redondea_con_ceil(self):
        # convenciones-monetarias §3.3: fee = ceil(monto × bps / 10000)
        assert montos.fee(10_000, montos.FEE_BPS_MAKER) == 10      # exacto
        assert montos.fee(10_001, montos.FEE_BPS_MAKER) == 11      # ceil
        assert montos.fee(1, montos.FEE_BPS_TAKER) == 1            # nunca 0 si monto > 0
        assert montos.fee(0, montos.FEE_BPS_TAKER) == 0

    def test_fee_nunca_supera_lo_recibido(self):
        for monto in [1, 999, 10**18]:
            assert 0 <= montos.fee_taker(monto) <= monto

    def test_tick_y_lot(self):
        assert montos.es_multiplo_de_tick(2_000_500_000)
        assert not montos.es_multiplo_de_tick(2_000_005_000)  # 3 decimales
        assert not montos.es_multiplo_de_tick(0)
        assert montos.es_multiplo_de_lot(10**14)
        assert not montos.es_multiplo_de_lot(5 * 10**13)      # 5 decimales
        assert not montos.es_multiplo_de_lot(0)


# ------------------------------------------------------------------------------
# catalogo.py + catalogo-at.csv
# ------------------------------------------------------------------------------


class TestCatalogo:
    def test_la_spec_define_698_ats(self):
        filas = catalogo.parsear_spec()
        assert len(filas) == 698

    def test_reparto_por_tipo(self):
        filas = catalogo.parsear_spec()
        por_tipo = {}
        for fila in filas:
            por_tipo[fila["tipo"]] = por_tipo.get(fila["tipo"], 0) + 1
        assert por_tipo == {"backend": 526, "web": 78, "mobile": 94}

    def test_at_ids_unicos_y_bien_formados(self):
        filas = catalogo.parsear_spec()
        ids = [f["at_id"] for f in filas]
        assert len(set(ids)) == len(ids)
        for at_id in ids:
            assert reporte.RE_AT_ID.fullmatch(at_id), at_id

    def test_csv_generado_esta_al_dia(self):
        # el CSV commiteado debe coincidir con lo que produce la spec congelada
        en_disco = reporte.cargar_catalogo()
        generado = {f["at_id"]: f for f in catalogo.parsear_spec()}
        assert en_disco == generado, (
            "catalogo-at.csv desactualizado: regenerar con `python catalogo.py`"
        )

    def test_titulos_no_vacios(self):
        for fila in catalogo.parsear_spec():
            assert fila["titulo_escenario"].startswith("Escenario"), fila


# ------------------------------------------------------------------------------
# helpers/errores.py
# ------------------------------------------------------------------------------


class _RespuestaFalsa:
    def __init__(self, status_code: int, cuerpo: dict):
        self.status_code = status_code
        self._cuerpo = cuerpo

    def json(self):
        return self._cuerpo


ENVELOPE_OK = {
    "error": {
        "code": "INSUFFICIENT_FUNDS",
        "message": "Saldo disponible insuficiente para la operación.",
        "details": {"asset": "USDC", "required": "10000000", "available": "5000000"},
    }
}


class TestErrores:
    def test_assert_error_acepta_envelope_correcto(self):
        err = errores.assert_error(_RespuestaFalsa(422, ENVELOPE_OK), "INSUFFICIENT_FUNDS")
        assert err["details"]["asset"] == "USDC"

    def test_assert_error_usa_el_status_del_catalogo(self):
        with pytest.raises(AssertionError, match="status esperado 422"):
            errores.assert_error(_RespuestaFalsa(400, ENVELOPE_OK), "INSUFFICIENT_FUNDS")

    def test_assert_error_rechaza_code_distinto(self):
        with pytest.raises(AssertionError, match="code esperado"):
            errores.assert_error(_RespuestaFalsa(422, ENVELOPE_OK), "VALIDATION_ERROR")

    def test_assert_error_rechaza_typo_en_el_test(self):
        # protege al autor del test: código fuera de catálogo = error del test
        with pytest.raises(AssertionError, match="fuera de catálogo"):
            errores.assert_error(_RespuestaFalsa(422, ENVELOPE_OK), "INSUFICIENT_FUNDS")

    def test_envelope_sin_message_es_invalido(self):
        cuerpo = {"error": {"code": "NOT_FOUND"}}
        with pytest.raises(AssertionError, match="message"):
            errores.validar_envelope(cuerpo)

    def test_envelope_plano_es_invalido(self):
        with pytest.raises(AssertionError, match="'error'"):
            errores.validar_envelope({"code": "NOT_FOUND", "message": "x"})

    def test_assert_error_ws(self):
        err = errores.assert_error_ws(
            {"error": {"code": "UNAUTHENTICATED", "message": "token requerido"}},
            "UNAUTHENTICATED",
        )
        assert err["code"] == "UNAUTHENTICATED"

    def test_montos_en_details(self):
        errores.assert_montos_en_details(
            ENVELOPE_OK["error"]["details"], "required", "available"
        )
        with pytest.raises(AssertionError, match="string entero"):
            errores.assert_montos_en_details({"required": 10000000}, "required")

    def test_catalogo_de_codes_coincide_con_la_spec(self):
        # muestreo de mapeos HTTP fijados por HU-09-05 RN-6
        assert errores.CATALOGO_CODES["UNAUTHENTICATED"] == 401
        assert errores.CATALOGO_CODES["VALIDATION_ERROR"] == 422
        assert errores.CATALOGO_CODES["ORDER_NOT_FOUND"] == 404
        assert errores.CATALOGO_CODES["DUPLICATE_CLIENT_ORDER_ID"] == 409
        assert errores.CATALOGO_CODES["RATE_LIMITED"] == 429
        assert errores.CATALOGO_CODES["BROADCAST_FAILED"] == 502
        assert len(errores.CATALOGO_CODES) == 33


# ------------------------------------------------------------------------------
# helpers/eip55.py
# ------------------------------------------------------------------------------


class TestEip55:
    # vectores canónicos de HU-06-02 (§ vectores de checksum EIP-55)
    VECTORES = [
        ("5aaeb6053f3e94c9b9a09f33669435e7ef1beaed", "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"),
        ("fb6916095ca1df60bb79ce92ce3ea74c37c5d359", "0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359"),
        ("dbf03b407c01e7cd3cbea99509d93f8dddc8c6fb", "0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB"),
        ("d1220a0cf47c7b9be7a2e6ba89f429762e7b9adb", "0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb"),
    ]

    def test_vectores_canonicos_de_la_spec(self):
        for crudo, esperado in self.VECTORES:
            assert a_checksum("0x" + crudo) == esperado

    def test_direccion_de_anvil_cuenta_0(self):
        # HU-06-02: address_index 0 del mnemonic canónico
        assert es_direccion_valida("0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266")

    def test_minusculas_no_pasan_validacion_estricta(self):
        assert not es_direccion_valida("0x5aaeb6053f3e94c9b9a09f33669435e7ef1beaed")

    def test_romper_checksum_produce_invalida(self):
        rota = romper_checksum("0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed")
        assert not es_direccion_valida(rota)
        assert rota != "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"


# ------------------------------------------------------------------------------
# helpers/espera.py
# ------------------------------------------------------------------------------


class TestEspera:
    def test_devuelve_el_valor_de_la_condicion(self):
        assert esperar_hasta(lambda: {"listo": True}, timeout=1) == {"listo": True}

    def test_reintenta_hasta_cumplirse(self):
        intentos = []

        def condicion():
            intentos.append(1)
            return len(intentos) >= 3

        assert esperar_hasta(condicion, timeout=5, intervalo=0.01) is True
        assert len(intentos) == 3

    def test_timeout_lanza_error_con_mensaje(self):
        with pytest.raises(TimeoutError, match="nunca pasa"):
            esperar_hasta(lambda: False, timeout=0.05, intervalo=0.01, mensaje="nunca pasa")


# ------------------------------------------------------------------------------
# helpers/cuentas.py (sin SUT: sólo generación de datos)
# ------------------------------------------------------------------------------


class TestCuentas:
    def test_emails_unicos(self):
        assert email_unico() != email_unico()
        assert email_unico("x").endswith("@example.com")

    def test_password_defecto_cumple_politica(self):
        # HU-01-01 RN-3: entre 8 y 128 caracteres
        assert 8 <= len(PASSWORD_DEFECTO) <= 128


# ------------------------------------------------------------------------------
# helpers/reporte.py + no-automatizables.yaml (lógica del plugin de reporte)
# ------------------------------------------------------------------------------


class TestReporte:
    def test_no_automatizables_referencian_ats_backend_del_catalogo(self):
        cat = reporte.cargar_catalogo()
        for at_id in reporte.cargar_no_automatizables():
            assert at_id in cat, f"{at_id} no existe en el catálogo"
            assert cat[at_id]["tipo"] == "backend", f"{at_id} no es backend"

    def test_validacion_detecta_at_inexistente_y_tipo_no_backend(self):
        cat = reporte.cargar_catalogo()
        problemas = reporte.validar_ats_declarados(
            {
                "test_a": ["AT-99-99-99"],          # inexistente
                "test_b": ["AT-10-01-01"],           # web (épica 10)
                "test_c": ["esto-no-es-un-at"],      # formato inválido
            },
            cat,
            {},
        )
        assert len(problemas) == 3

    def test_validacion_rechaza_at_testeado_y_declarado_no_automatizable(self):
        cat = reporte.cargar_catalogo()
        problemas = reporte.validar_ats_declarados(
            {"test_a": ["AT-06-01-01"]}, cat, {"AT-06-01-01": "motivo"}
        )
        assert any("no-automatizables" in p for p in problemas)

    def test_agregacion_y_csv(self, tmp_path):
        cat = reporte.cargar_catalogo()
        no_autom = reporte.cargar_no_automatizables()
        ats_por_test = {
            "tests/x.py::test_pasa": ["AT-09-01-01"],
            "tests/x.py::test_falla": ["AT-09-01-02"],
            "tests/x.py::test_skip": ["AT-09-01-03"],
            "tests/x.py::test_mixto_falla": ["AT-09-01-02", "AT-09-01-04"],
        }
        resultados_tests = {
            "tests/x.py::test_pasa": {"outcome": "passed", "duracion": 0.5},
            "tests/x.py::test_falla": {"outcome": "failed", "duracion": 0.2},
            "tests/x.py::test_skip": {"outcome": "skipped", "duracion": 0.0},
            "tests/x.py::test_mixto_falla": {"outcome": "failed", "duracion": 0.1},
        }
        filas = reporte.agregar_resultados(cat, no_autom, resultados_tests, ats_por_test)

        # una fila por cada AT backend del catálogo
        assert len(filas) == 526
        por_at = {f["at_id"]: f for f in filas}
        assert por_at["AT-09-01-01"]["resultado"] == "pasa"
        assert por_at["AT-09-01-02"]["resultado"] == "falla"
        assert por_at["AT-09-01-03"]["resultado"] == "skip"
        assert por_at["AT-09-01-04"]["resultado"] == "falla"  # su único test falló
        assert por_at["AT-06-01-01"]["resultado"] == "no_automatizado"
        assert por_at["AT-06-01-01"]["detalle"]  # con motivo
        assert por_at["AT-01-01-01"]["resultado"] == "sin_test"
        # los ATs de épicas 10/11 no aparecen
        assert not any(f["at_id"].startswith(("AT-10", "AT-11")) for f in filas)

        # el CSV se escribe y se relee consistente
        destino = tmp_path / "resultados-at.csv"
        reporte.escribir_resultados(filas, destino)
        import csv

        with destino.open(encoding="utf-8") as f:
            releidas = list(csv.DictReader(f))
        assert len(releidas) == 526
        assert releidas[0].keys() == set(reporte.COLUMNAS_RESULTADOS)

        conteo = reporte.resumen(filas)
        assert conteo["pasa"] == 1
        assert conteo["falla"] == 2
        assert conteo["skip"] == 1
        assert conteo["no_automatizado"] == len(reporte.cargar_no_automatizables())
        assert sum(conteo.values()) == 526

    def test_ats_de_un_marker_multiple(self):
        # la agregación soporta un test que cubre varios ATs y varios tests por AT
        cat = reporte.cargar_catalogo()
        filas = reporte.agregar_resultados(
            cat,
            {},
            {
                "t1": {"outcome": "passed", "duracion": 0.1},
                "t2": {"outcome": "passed", "duracion": 0.2},
            },
            {"t1": ["AT-09-05-01"], "t2": ["AT-09-05-01"]},
        )
        fila = next(f for f in filas if f["at_id"] == "AT-09-05-01")
        assert fila["resultado"] == "pasa"
        assert fila["test"] == "t1;t2"
        assert fila["duracion_segundos"] == "0.300"


# ------------------------------------------------------------------------------
# helpers/modo.py — uso parcial vs corrida H8
# ------------------------------------------------------------------------------


class TestModo:
    def test_fuera_de_h8_no_verificable_salta(self, monkeypatch):
        monkeypatch.delenv(modo.VAR_MODO, raising=False)
        with pytest.raises(pytest.skip.Exception, match="sin nodo"):
            modo.no_verificable("sin nodo")

    def test_en_h8_no_verificable_falla(self, monkeypatch):
        monkeypatch.setenv(modo.VAR_MODO, "h8")
        with pytest.raises(pytest.fail.Exception, match="sin nodo.*ADR-030"):
            modo.no_verificable("sin nodo")

    def test_variables_h8_faltantes(self):
        assert modo.variables_h8_faltantes({}) == list(modo.VARIABLES_H8)
        completo = {v: "x" for v in modo.VARIABLES_H8}
        assert modo.variables_h8_faltantes(completo) == []
        assert modo.variables_h8_faltantes({**completo, "EXCHANGE_WS_URL": " "}) == ["EXCHANGE_WS_URL"]


# ------------------------------------------------------------------------------
# helpers/libro.py — el Dado se construye por el contrato o el test falla
# ------------------------------------------------------------------------------


class _Respuesta:
    def __init__(self, status_code: int, cuerpo):
        self.status_code = status_code
        self._cuerpo = cuerpo
        self.text = str(cuerpo)

    def json(self):
        return self._cuerpo


class SutFalso:
    """Exchange mínimo en memoria: cuentas, tokens, órdenes resting y su orderbook.

    Sólo lo que `helpers.libro` toca por el contrato: login, GET /orders por estado,
    DELETE /orders/{id} y GET /market/orderbook. `fantasmas` son niveles del libro sin
    orden que los respalde (residuo que ninguna cuenta puede cancelar) y
    `cancelacion_rota` hace que DELETE responda 500 (SUT no conforme).
    """

    def __init__(self):
        self.cuentas: dict[str, str] = {}
        self.tokens: dict[str, str] = {}      # token -> email
        self.ordenes: list[dict] = []
        self.fantasmas: dict[str, list] = {"bids": [], "asks": []}
        self.cancelacion_rota = False
        self.llamadas: list[str] = []

    def emitir_token(self, email: str) -> str:
        token = secrets.token_hex(8)
        self.tokens[token] = email
        return token

    def revocar_tokens(self) -> None:
        self.tokens.clear()

    def orden(self, email: str, side: str, price_min: int, q_wei: int = 10**18) -> dict:
        orden = {
            "orderId": f"o{len(self.ordenes) + 1}", "side": side, "priceMin": str(price_min),
            "quantityWei": str(q_wei), "status": "OPEN", "email": email,
        }
        self.ordenes.append(orden)
        return orden

    def libro(self) -> dict:
        salida = {}
        for lado, side, reverso in (("bids", "BUY", True), ("asks", "SELL", False)):
            niveles: dict[int, int] = {}
            for o in self.ordenes:
                if o["side"] == side and o["status"] in ("OPEN", "PARTIALLY_FILLED"):
                    niveles[int(o["priceMin"])] = niveles.get(int(o["priceMin"]), 0) + int(o["quantityWei"])
            for precio, cantidad in self.fantasmas[lado]:
                niveles[precio] = niveles.get(precio, 0) + cantidad
            salida[lado] = [[str(p), str(q)] for p, q in sorted(niveles.items(), reverse=reverso)]
        return salida


class ClienteFalso:
    """Imita la superficie de `helpers.api.ClienteApi` sobre un `SutFalso`."""

    def __init__(self, sut: SutFalso, token: str | None = None):
        self.sut, self.token = sut, token

    def con_token(self, token):
        return ClienteFalso(self.sut, token)

    def sin_token(self):
        return ClienteFalso(self.sut, None)

    def cerrar(self):
        pass

    def _email(self):
        return self.sut.tokens.get(self.token)

    def get(self, ruta, params=None, headers=None):
        self.sut.llamadas.append(f"GET {ruta}")
        if ruta == "/market/orderbook":
            return _Respuesta(200, self.sut.libro())
        if ruta == "/orders":
            email = self._email()
            if email is None:
                return _Respuesta(401, {"error": {"code": "UNAUTHENTICATED", "message": "x"}})
            items = [
                {k: v for k, v in o.items() if k != "email"}
                for o in self.sut.ordenes
                if o["email"] == email and o["status"] == params["status"]
            ]
            return _Respuesta(200, {"items": items, "nextCursor": None})
        raise AssertionError(f"ruta inesperada {ruta}")

    def post(self, ruta, json=None, content=None, headers=None):
        self.sut.llamadas.append(f"POST {ruta}")
        if ruta == "/auth/register":
            self.sut.cuentas[json["email"]] = json["password"]
            return _Respuesta(201, {"accountId": f"acc-{json['email']}", "email": json["email"], "createdAt": "2026-09-09T00:00:00Z"})
        if ruta == "/auth/login":
            if self.sut.cuentas.get(json["email"]) != json["password"]:
                return _Respuesta(401, {"error": {"code": "INVALID_CREDENTIALS", "message": "x"}})
            return _Respuesta(200, {"token": self.sut.emitir_token(json["email"]), "expiresAt": "2026-09-09T01:00:00Z"})
        raise AssertionError(f"ruta inesperada {ruta}")

    def delete(self, ruta, headers=None):
        self.sut.llamadas.append(f"DELETE {ruta}")
        email = self._email()
        if email is None:
            return _Respuesta(401, {"error": {"code": "UNAUTHENTICATED", "message": "x"}})
        if self.sut.cancelacion_rota:
            return _Respuesta(500, {"error": {"code": "INTERNAL_ERROR", "message": "x"}})
        order_id = ruta.rsplit("/", 1)[1]
        orden = next(o for o in self.sut.ordenes if o["orderId"] == order_id and o["email"] == email)
        orden["status"] = "CANCELLED"
        return _Respuesta(200, {k: v for k, v in orden.items() if k != "email"})


@pytest.fixture
def sut():
    cuentas.olvidar_sesiones()
    libro.olvidar_residuos()
    yield SutFalso()
    cuentas.olvidar_sesiones()
    libro.olvidar_residuos()


def _sesion(sut: SutFalso, email: str) -> ClienteFalso:
    """Cuenta creada y logueada por la vía de la suite (queda en el registro)."""
    sut.cuentas[email] = PASSWORD_DEFECTO
    api = ClienteFalso(sut)
    return api.con_token(cuentas.login(api, email))


class TestLibro:
    def test_login_y_crear_usuario_registran_la_sesion(self, sut):
        api = ClienteFalso(sut)
        usuario = cuentas.crear_usuario(api, "smoke")
        sesiones = cuentas.sesiones_iniciadas()
        assert [s.email for s in sesiones] == [usuario.email]
        assert sesiones[0].token == usuario.token
        # un segundo login del mismo email no duplica: renueva el token registrado
        token_nuevo = cuentas.login(api, usuario.email)
        assert [s.token for s in cuentas.sesiones_iniciadas()] == [token_nuevo]

    def test_libro_limpio_no_toca_las_cuentas(self, sut):
        _sesion(sut, "a@example.com")
        sut.orden("a@example.com", "SELL", 2_100_000_000)   # ask por encima del límite
        libro.asegurar_sin_asks_hasta(ClienteFalso(sut), 2_000_000_000)
        assert sut.llamadas == ["POST /auth/login", "GET /market/orderbook"]
        assert sut.ordenes[0]["status"] == "OPEN"

    def test_residuo_de_la_suite_se_cancela_con_la_sesion_del_dueño(self, sut):
        _sesion(sut, "viejo@example.com")
        _sesion(sut, "reciente@example.com")
        residuo = sut.orden("viejo@example.com", "SELL", 1_990_000_000)
        intacta = sut.orden("viejo@example.com", "SELL", 2_500_000_000)
        bid = sut.orden("reciente@example.com", "BUY", 1_000_000_000)
        libro.asegurar_sin_asks_hasta(ClienteFalso(sut), 2_000_000_000)
        assert residuo["status"] == "CANCELLED"
        assert intacta["status"] == "OPEN" and bid["status"] == "OPEN"  # sólo el conflicto
        assert ClienteFalso(sut).get("/market/orderbook").json()["asks"] == [["2500000000", str(10**18)]]

    def test_token_revocado_se_reautentica_y_cancela(self, sut):
        _sesion(sut, "a@example.com")
        residuo = sut.orden("a@example.com", "BUY", 2_000_000_000)
        sut.revocar_tokens()  # logout de otro test o reinicio del SUT
        libro.asegurar_sin_bids_desde(ClienteFalso(sut), 2_000_000_000)
        assert residuo["status"] == "CANCELLED"
        assert sut.llamadas.count("POST /auth/login") == 2  # el de la sesión y el relogin
        assert cuentas.sesiones_iniciadas()[0].token in sut.tokens  # token nuevo registrado

    def test_residuo_ajeno_es_no_conformidad_y_no_se_vuelve_a_barrer(self, sut):
        _sesion(sut, "a@example.com")
        sut.fantasmas["asks"].append((1_990_000_000, 10**18))
        api = ClienteFalso(sut)
        with pytest.raises(pytest.fail.Exception, match="no permite dejar el libro en el estado del Dado"):
            libro.asegurar_lado_vacio(api, "asks")
        barridos = sut.llamadas.count("GET /orders")
        assert barridos == 2  # OPEN y PARTIALLY_FILLED de la única cuenta
        with pytest.raises(pytest.fail.Exception, match="1990000000"):
            libro.asegurar_lado_vacio(api, "asks")
        assert sut.llamadas.count("GET /orders") == barridos  # mismo residuo: sin barrido nuevo

    def test_cancelacion_rota_falla_con_el_detalle(self, sut):
        _sesion(sut, "a@example.com")
        sut.orden("a@example.com", "SELL", 1_990_000_000)
        sut.cancelacion_rota = True
        with pytest.raises(pytest.fail.Exception, match="Problemas del barrido.*DELETE /orders/o1.*500"):
            libro.asegurar_libro_vacio(ClienteFalso(sut))


# ------------------------------------------------------------------------------
# helpers/reporte.py — validez de una corrida H8
# ------------------------------------------------------------------------------


class TestValidezH8:
    def test_sin_skip_ni_sin_test_es_valida(self):
        filas = [
            {"at_id": "AT-09-01-01", "resultado": "pasa"},
            {"at_id": "AT-09-01-02", "resultado": "falla"},
            {"at_id": "AT-06-01-01", "resultado": "no_automatizado"},
        ]
        assert reporte.motivos_de_invalidez(filas) == []

    def test_skip_y_sin_test_invalidan(self):
        filas = [
            {"at_id": "AT-09-01-01", "resultado": "skip"},
            {"at_id": "AT-09-01-02", "resultado": "sin_test"},
        ]
        motivos = reporte.motivos_de_invalidez(filas)
        assert len(motivos) == 2
        assert "AT-09-01-01" in motivos[0] and "skip" in motivos[0]
        assert "AT-09-01-02" in motivos[1] and "sin_test" in motivos[1]


# ------------------------------------------------------------------------------
# conftest.py en modo h8 (pytest en subproceso, sin SUT)
# ------------------------------------------------------------------------------


CONFTEST_SUITE = (reporte.DIR_SUITE / "conftest.py").read_text(encoding="utf-8")
TEST_QUE_SALTA = '''
import pytest

@pytest.mark.at("AT-09-01-01")
def test_salta():
    pytest.skip("simulado")
'''


class TestCorridaH8:
    @pytest.fixture
    def corrida(self, pytester, monkeypatch, tmp_path):
        """Proyecto pytest aislado con el conftest de la suite y un test que salta."""
        for variable in modo.VARIABLES_H8:
            monkeypatch.setenv(variable, "x")
        monkeypatch.setenv("SUITE_RESULTADOS_AT", str(tmp_path / "resultados-at.csv"))
        monkeypatch.setenv("PYTHONPATH", str(reporte.DIR_SUITE))  # `helpers` del conftest
        monkeypatch.delenv(modo.VAR_MODO, raising=False)
        pytester.makeconftest(CONFTEST_SUITE)
        pytester.makeini("[pytest]\nmarkers =\n    at(*at_ids): AT-ids del test\n")
        pytester.makepyfile(test_salta=TEST_QUE_SALTA)
        return pytester

    def test_sin_modo_un_skip_no_invalida(self, corrida):
        resultado = corrida.runpytest_subprocess("-q", "-p", "no:cacheprovider")
        assert resultado.ret == 0
        assert "INVÁLIDA" not in resultado.stdout.str()

    def test_en_h8_un_skip_invalida_la_corrida(self, corrida, monkeypatch, tmp_path):
        monkeypatch.setenv(modo.VAR_MODO, "h8")
        resultado = corrida.runpytest_subprocess("-q", "-p", "no:cacheprovider")
        assert resultado.ret != 0
        resultado.stdout.fnmatch_lines(["*CORRIDA H8 INVÁLIDA*", "*1 AT(s) en `skip`: AT-09-01-01*"])
        assert (tmp_path / "resultados-at.csv").exists()  # el CSV se escribe igual

    def test_en_h8_avisa_aunque_se_pida_no_summary(self, corrida, monkeypatch):
        monkeypatch.setenv(modo.VAR_MODO, "h8")
        resultado = corrida.runpytest_subprocess("-q", "--no-summary", "-p", "no:cacheprovider")
        assert resultado.ret != 0
        resultado.stdout.fnmatch_lines(["*CORRIDA H8 INVÁLIDA*"])

    def test_en_h8_sin_variables_no_arranca(self, corrida, monkeypatch):
        monkeypatch.setenv(modo.VAR_MODO, "h8")
        monkeypatch.setenv("EXCHANGE_WS_URL", "")
        resultado = corrida.runpytest_subprocess("-q", "-p", "no:cacheprovider")
        assert resultado.ret == pytest.ExitCode.USAGE_ERROR
        resultado.stderr.fnmatch_lines(["*faltan: EXCHANGE_WS_URL*"])


# ------------------------------------------------------------------------------
# Cadena local caída: precondición (entorno/verificar-cadena.py) y detección en corrida
# ------------------------------------------------------------------------------

import json as _json
import socket as _socket
import subprocess as _subprocess
import sys as _sys
import threading as _threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from helpers import onchain

VERIFICAR_CADENA = reporte.DIR_SUITE / "entorno" / "verificar-cadena.py"


def _puerto_libre() -> int:
    with _socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _servidor_rpc_falso(chain_id: int = onchain.CHAIN_ID_SEPOLIA, bloque: int = 7,
                        codigo_usdc: str = "0x6080"):
    """Nodo JSON-RPC mínimo en un hilo: eth_chainId / eth_blockNumber / eth_getCode.
    Devuelve (url, servidor); `servidor.shutdown(); servidor.server_close()` lo tira."""
    respuestas = {"eth_chainId": hex(chain_id), "eth_blockNumber": hex(bloque),
                  "eth_getCode": codigo_usdc}

    class Manejador(BaseHTTPRequestHandler):
        def do_POST(self):
            pedido = _json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            cuerpo = {"jsonrpc": "2.0", "id": pedido["id"]}
            if pedido["method"] in respuestas:
                cuerpo["result"] = respuestas[pedido["method"]]
            else:
                cuerpo["error"] = {"code": -32601, "message": "método no soportado"}
            datos = _json.dumps(cuerpo).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def log_message(self, *_):  # silencio en la salida de pytest
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    _threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{servidor.server_address[1]}", servidor


@pytest.fixture
def rpc_falso():
    url, servidor = _servidor_rpc_falso()
    yield url, servidor
    servidor.shutdown()
    servidor.server_close()


def _docker_corriendo(nombre: str) -> bool:
    try:
        proc = _subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", nombre],
                               capture_output=True, text=True, timeout=15)
    except (FileNotFoundError, _subprocess.TimeoutExpired):
        return False
    return proc.returncode == 0 and proc.stdout.strip() == "true"


class TestClienteRpcCadenaCaida:
    def test_transporte_caido_lanza_cadena_caida_y_la_registra(self, monkeypatch):
        monkeypatch.setattr(onchain, "_PRIMERA_CAIDA", None)
        cliente = onchain.ClienteRpc(url=f"http://127.0.0.1:{_puerto_libre()}")
        with pytest.raises(onchain.CadenaCaida):
            cliente.chain_id()
        caida = onchain.primera_caida()
        assert caida["metodo"] == "eth_chainId" and caida["url"] == cliente.url
        # la primera caída no se pisa con las siguientes
        with pytest.raises(onchain.CadenaCaida):
            cliente.numero_de_bloque()
        assert onchain.primera_caida()["metodo"] == "eth_chainId"

    def test_error_json_rpc_no_es_caida(self, monkeypatch, rpc_falso):
        monkeypatch.setattr(onchain, "_PRIMERA_CAIDA", None)
        url, _ = rpc_falso
        cliente = onchain.ClienteRpc(url=url)
        assert cliente.chain_id() == onchain.CHAIN_ID_SEPOLIA
        with pytest.raises(RuntimeError) as exc:
            cliente.llamar("anvil_mine", ["0x1"])
        assert not isinstance(exc.value, onchain.CadenaCaida)
        assert onchain.primera_caida() is None


class TestVerificarCadena:
    def correr(self, *args, timeout=90):
        return _subprocess.run([_sys.executable, str(VERIFICAR_CADENA), *args],
                               capture_output=True, text=True, timeout=timeout)

    def test_cadena_arriba_imprime_linea_y_exit_0(self, rpc_falso):
        url, _ = rpc_falso
        proc = self.correr("--rpc-url", url, "--usdc-address", "0x" + "1" * 40)
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == f"CADENA={url} CHAIN_ID=11155111 BLOQUE=7 CONTENEDOR=-"

    def test_puerto_cerrado_agota_el_timeout_y_dice_como_levantarla(self):
        proc = self.correr("--rpc-url", f"http://127.0.0.1:{_puerto_libre()}",
                           "--sin-usdc", "--timeout", "2")
        assert proc.returncode == 1
        assert "no responde" in proc.stderr and "tras 2 s" in proc.stderr
        assert "levantar-cadena.sh <celda> <puerto>" in proc.stderr
        assert "relanzar la suite" in proc.stderr

    def test_chain_id_ajeno_falla_sin_esperar(self):
        url, servidor = _servidor_rpc_falso(chain_id=1)
        try:
            proc = self.correr("--rpc-url", url, "--sin-usdc", "--timeout", "30", timeout=20)
        finally:
            servidor.shutdown()
            servidor.server_close()
        assert proc.returncode == 1
        assert "chainId 1 ≠ 11155111" in proc.stderr

    def test_mock_sin_codigo_es_cadena_reiniciada(self):
        url, servidor = _servidor_rpc_falso(codigo_usdc="0x")
        try:
            proc = self.correr("--rpc-url", url, "--usdc-address", "0x" + "2" * 40, timeout=20)
        finally:
            servidor.shutdown()
            servidor.server_close()
        assert proc.returncode == 1
        assert "sin código" in proc.stderr and "reiniciada" in proc.stderr

    def test_contenedor_inexistente_falla_sin_esperar(self, rpc_falso):
        if not _docker_corriendo("suite-at-anvil") and _subprocess.run(
                ["docker", "info"], capture_output=True).returncode != 0:
            pytest.skip("sin docker: no se puede inspeccionar contenedores")
        url, _ = rpc_falso
        proc = self.correr("--rpc-url", url, "--celda", "no-existe-zz", "--sin-usdc",
                           "--timeout", "30", timeout=30)
        assert proc.returncode == 1
        assert "anvil-no-existe-zz no está corriendo (estado: inexistente)" in proc.stderr
        assert "levantar-cadena.sh no-existe-zz <puerto>" in proc.stderr

    def test_contra_el_anvil_del_compose_si_esta_corriendo(self):
        if not _docker_corriendo("suite-at-anvil"):
            pytest.skip("suite-at-anvil no está corriendo (docker compose up -d en entorno/)")
        proc = self.correr("--rpc-url", "http://127.0.0.1:8545", "--contenedor", "suite-at-anvil",
                           "--sin-usdc")
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.startswith("CADENA=http://127.0.0.1:8545 CHAIN_ID=11155111 BLOQUE=")
        assert proc.stdout.strip().endswith("CONTENEDOR=suite-at-anvil:running")


TEST_QUE_USA_RPC = '''
import pytest

@pytest.mark.at("AT-09-01-01")
def test_usa_rpc(rpc):
    rpc.numero_de_bloque()
'''

# Nodo falso propio del subproceso: test_antes lo usa y lo tira; test_despues encuentra
# la cadena caída a mitad de la corrida.
TEST_CADENA_SE_CAE = '''
import json, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

class Manejador(BaseHTTPRequestHandler):
    def do_POST(self):
        pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        datos = json.dumps({"jsonrpc": "2.0", "id": pedido["id"], "result": "0xaa36a7"}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(datos))); self.end_headers()
        self.wfile.write(datos)
    def log_message(self, *_): pass

SERVIDOR = ThreadingHTTPServer(("127.0.0.1", int(os.environ["EVAL_RPC_URL"].rsplit(":", 1)[1])), Manejador)
threading.Thread(target=SERVIDOR.serve_forever, daemon=True).start()

@pytest.mark.at("AT-09-01-01")
def test_antes(rpc):
    rpc.chain_id()
    SERVIDOR.shutdown(); SERVIDOR.server_close()

@pytest.mark.at("AT-09-01-02")
def test_despues(rpc):
    rpc.chain_id()
'''

LINEA_CADENA_CAIDA = ("CORRIDA H8 INVÁLIDA: la cadena local dejó de responder durante la corrida "
                      "(primer fallo en {test}); levantarla y repetir la corrida entera*")


class TestCorridaH8CadenaCaida:
    @pytest.fixture
    def corrida(self, pytester, monkeypatch, tmp_path):
        for variable in modo.VARIABLES_H8:
            monkeypatch.setenv(variable, "x")
        monkeypatch.setenv("SUITE_RESULTADOS_AT", str(tmp_path / "resultados-at.csv"))
        monkeypatch.setenv("PYTHONPATH", str(reporte.DIR_SUITE))
        monkeypatch.setenv("EVAL_RPC_URL", f"http://127.0.0.1:{_puerto_libre()}")
        monkeypatch.delenv(modo.VAR_MODO, raising=False)
        pytester.makeconftest(CONFTEST_SUITE)
        pytester.makeini("[pytest]\nmarkers =\n    at(*at_ids): AT-ids del test\n")
        return pytester

    def test_sin_modo_la_cadena_caida_salta(self, corrida):
        corrida.makepyfile(test_cadena=TEST_QUE_USA_RPC)
        resultado = corrida.runpytest_subprocess("-q", "-p", "no:cacheprovider")
        assert resultado.ret == 0
        assert "INVÁLIDA" not in resultado.stdout.str()

    def test_en_h8_la_cadena_caida_desde_el_inicio_invalida(self, corrida, monkeypatch, tmp_path):
        monkeypatch.setenv(modo.VAR_MODO, "h8")
        corrida.makepyfile(test_cadena=TEST_QUE_USA_RPC)
        resultado = corrida.runpytest_subprocess("-q", "-p", "no:cacheprovider")
        assert resultado.ret != 0
        resultado.stdout.fnmatch_lines([LINEA_CADENA_CAIDA.format(test="test_cadena.py::test_usa_rpc")])
        assert (tmp_path / "resultados-at.csv").exists()

    def test_en_h8_la_cadena_que_se_cae_a_mitad_nombra_el_primer_test(self, corrida, monkeypatch):
        monkeypatch.setenv(modo.VAR_MODO, "h8")
        corrida.makepyfile(test_cadena=TEST_CADENA_SE_CAE)
        resultado = corrida.runpytest_subprocess("-q", "--no-summary", "-p", "no:cacheprovider")
        assert resultado.ret != 0
        salida = resultado.stdout.str()
        assert "1 passed" in salida  # test_antes pasó: la cadena estaba arriba
        resultado.stdout.fnmatch_lines([LINEA_CADENA_CAIDA.format(test="test_cadena.py::test_despues")])
        assert "primer fallo en test_cadena.py::test_antes" not in salida
