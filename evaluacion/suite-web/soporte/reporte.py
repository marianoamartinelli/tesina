"""Reporte por AT-id de suite-web (lógica pura; el wiring pytest está en conftest.py).

Mismo modelo que `suite-at/helpers/reporte.py`, con otro universo: las filas de
`filas.yaml` (las de la rúbrica web reclasificadas a esta suite por ADR-031).

Resultado por AT (columna ``resultado`` de resultados-at-web.csv):
- ``pasa``     todos los tests que lo declaran pasaron (≥ 1 test).
- ``falla``    al menos un test que lo declara falló (o error de setup).
- ``skip``     tiene tests pero todos se saltaron (sin SUT configurado).
- ``sin_test`` fila de filas.yaml sin test: hueco de cobertura de la suite.
"""

import csv
import re
from pathlib import Path

import yaml

DIR_SUITE = Path(__file__).resolve().parents[1]
RUTA_FILAS = DIR_SUITE / "filas.yaml"
RUTA_RESULTADOS = DIR_SUITE / "resultados-at-web.csv"

RE_AT_ID = re.compile(r"^AT-10-\d{2}-\d{2}[a-z]?$")
COLUMNAS = ["at_id", "resultado", "test", "duracion_segundos", "detalle"]


def cargar_filas(ruta: Path = RUTA_FILAS) -> dict[str, dict]:
    """Universo de la suite: at_id -> {clase, provocacion}. Valida formato y unicidad."""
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


def agregar_resultados(
    filas: dict[str, dict], resultados_tests: dict[str, dict], ats_por_test: dict[str, list[str]]
) -> list[dict]:
    """Agrega outcome por test a resultado por AT: algún failed ⇒ falla; si no, algún
    passed ⇒ pasa; si no ⇒ skip."""
    tests_por_at: dict[str, list[str]] = {}
    for test, ats in ats_por_test.items():
        for at_id in ats:
            tests_por_at.setdefault(at_id, []).append(test)

    salida = []
    for at_id in sorted(filas):
        tests = sorted(tests_por_at.get(at_id, []))
        if not tests:
            salida.append({"at_id": at_id, "resultado": "sin_test", "test": "", "duracion_segundos": "",
                           "detalle": "fila de filas.yaml sin test"})
            continue
        outcomes = [resultados_tests[t]["outcome"] for t in tests if t in resultados_tests]
        duracion = sum(resultados_tests[t]["duracion"] for t in tests if t in resultados_tests)
        if not outcomes:
            resultado, detalle = "skip", "tests declarados pero no ejecutados"
        elif "failed" in outcomes:
            resultado, detalle = "falla", ""
        elif "passed" in outcomes:
            resultado, detalle = "pasa", ""
        else:
            resultado, detalle = "skip", ""
        salida.append({"at_id": at_id, "resultado": resultado, "test": ";".join(tests),
                       "duracion_segundos": f"{duracion:.3f}", "detalle": detalle})
    return salida


def escribir_resultados(filas: list[dict], destino: Path = RUTA_RESULTADOS) -> Path:
    with destino.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(filas)
    return destino


def resumen(filas: list[dict]) -> dict[str, int]:
    conteo: dict[str, int] = {}
    for fila in filas:
        conteo[fila["resultado"]] = conteo.get(fila["resultado"], 0) + 1
    return conteo
