"""Tests del propio harness de suite-web (sin SUT): siempre deben pasar."""

import re

from soporte import reporte
from soporte import sintetico as s
from soporte.ui import aparecio, observar_texto

RE_MONTO = re.compile(r"^(0|[1-9][0-9]*)$")


def test_filas_yaml_es_valido_y_cubre_solo_epica_10():
    filas = reporte.cargar_filas()
    assert filas and all(a.startswith("AT-10-") for a in filas)
    assert all(f["clase"] for f in filas.values())


def test_reporte_agrega_por_at():
    filas = {"AT-10-06-09": {}, "AT-10-06-10": {}, "AT-10-06-13": {}}
    ats = {"t1": ["AT-10-06-09"], "t2": ["AT-10-06-10"]}
    resultados = {"t1": {"outcome": "passed", "duracion": 1.0}, "t2": {"outcome": "failed", "duracion": 2.0}}
    salida = {f["at_id"]: f["resultado"] for f in reporte.agregar_resultados(filas, resultados, ats)}
    assert salida == {"AT-10-06-09": "pasa", "AT-10-06-10": "falla", "AT-10-06-13": "sin_test"}


def test_validacion_de_markers():
    problemas = reporte.validar_ats_declarados({"t": ["AT-10-06-09", "AT-11-01-01", "X"]}, {"AT-10-06-09": {}})
    assert len(problemas) == 2


def test_cuerpos_sinteticos_respetan_el_contrato():
    r = s.retiro(withdrawal_id="w1", status="FAILED", failure_reason="BROADCAST_FAILED")
    assert RE_MONTO.match(r["amountMinUnit"]) and isinstance(r["confirmations"], int)
    assert r["txHash"] is None and r["failureReason"] == "BROADCAST_FAILED"
    assert set(s.respuesta_202(r)) == {"withdrawalId", "asset", "amountMinUnit", "address", "status",
                                       "createdAt", "updatedAt"}
    d = s.deposito(status="DESCARTADO", discard_reason="REORG")
    assert d["depositId"] == f"{d['txHash']}:{d['logIndex']}" and d["required"] == 12
    assert "creditedAt" not in d and d["discardReason"] == "REORG"
    o = s.orden(client_order_id="c-1")
    assert o["avgPriceMin"] is None and o["remainingWei"] == o["quantityWei"]
    e = s.evento_balance("USDC", "5000000", "10000000", "15000000", 7)
    assert int(e["total"]) == int(e["available"]) + int(e["locked"]) and e["sequence"] == 7
    assert s.error("CONFLICT", "x", {"reason": "r"})["error"]["details"]["reason"] == "r"


def test_el_navegador_arranca_y_observa_texto(page):
    page.set_content("<body><main id='m'>hola</main></body>")
    observar_texto(page)
    page.evaluate("() => { const p = document.createElement('p'); p.textContent = 'Desactualizado'; "
                  "document.getElementById('m').appendChild(p); p.remove(); }")
    assert aparecio(page, re.compile("desactualizad", re.I))
    assert not aparecio(page, re.compile("en vivo", re.I))
