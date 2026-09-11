"""Reporte por AT-id de suite-mobile: mismo modelo que `suite-web/soporte/reporte.py`
(de donde se importan la agregación y la escritura), con otro universo (`filas.yaml`,
`AT-11-*`) y otro archivo de salida (`resultados-at-mobile.csv`).

Resultado por AT (columna ``resultado``): ``pasa`` / ``falla`` / ``skip`` / ``sin_test``.
"""

import importlib.util
import re
from pathlib import Path

import yaml

DIR_SUITE = Path(__file__).resolve().parents[1]
RUTA_FILAS = DIR_SUITE / "filas.yaml"
RUTA_RESULTADOS = DIR_SUITE / "resultados-at-mobile.csv"
RE_AT_ID = re.compile(r"^AT-11-\d{2}-\d{2}[a-z]?$")

_RUTA_WEB = DIR_SUITE.parent / "suite-web" / "soporte" / "reporte.py"
_spec = importlib.util.spec_from_file_location("suite_web_reporte", _RUTA_WEB)
_web = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_web)

COLUMNAS = _web.COLUMNAS
agregar_resultados = _web.agregar_resultados
resumen = _web.resumen


def cargar_filas(ruta: Path = RUTA_FILAS) -> dict[str, dict]:
    entradas = yaml.safe_load(ruta.read_text(encoding="utf-8")) or []
    filas: dict[str, dict] = {}
    for entrada in entradas:
        at_id = str(entrada.get("at_id", ""))
        if not RE_AT_ID.fullmatch(at_id):
            raise ValueError(f"{ruta}: at_id con formato inválido: {at_id!r}")
        if at_id in filas:
            raise ValueError(f"{ruta}: at_id duplicado: {at_id}")
        filas[at_id] = {"clase": entrada.get("clase", ""), "provocacion": entrada.get("provocacion", "")}
    return filas


def validar_ats_declarados(ats_por_test: dict[str, list[str]], filas: dict[str, dict]) -> list[str]:
    problemas = []
    for test, ats in ats_por_test.items():
        if not ats:
            problemas.append(f"{test}: marker 'at' sin AT-ids")
        for at_id in ats:
            if not RE_AT_ID.fullmatch(at_id):
                problemas.append(f"{test}: AT-id con formato inválido: {at_id!r}")
            elif at_id not in filas:
                problemas.append(f"{test}: {at_id} no está en filas.yaml (universo de la suite)")
    return problemas


def escribir_resultados(filas: list[dict], destino: Path = RUTA_RESULTADOS) -> Path:
    return _web.escribir_resultados(filas, destino)
