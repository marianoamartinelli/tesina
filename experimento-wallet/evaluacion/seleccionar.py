#!/usr/bin/env python3
"""Traduce el alcance de un nivel del experimento (niveles/<nivel>/alcance.yaml) a una
selección de su suite.

Cada nivel tiene su directorio `niveles/<nivel>/` con `alcance.yaml`: las HU evaluadas,
las implementadas sin evaluar y, opcional, `suite` (ruta relativa a la raíz de la tesina;
por defecto `evaluacion/suite-at`, la del nivel `base`). La suite no se toca: se recolecta
con pytest y se eligen los tests cuyos markers `@pytest.mark.at` declaran algún AT de las
HU evaluadas. Un nivel sin `alcance.yaml` no tiene suite todavía.

Salidas (en `niveles/<nivel>/`):
    nodeids.txt        tests del alcance, uno por línea
    deselect.txt       el resto de los tests de la suite. `correr-suite.sh` invoca
                       `pytest tests/ … "$@"`: un nodeid suelto como argumento se suma a
                       `tests/` en vez de acotarlo (medido: 460 tests recolectados con y
                       sin el nodeid), así que evaluar.sh acota con `--deselect` por cada
                       línea de este archivo
    ats-evaluados.txt  los AT-ids de las HU evaluadas (catálogo)
    ats-white-box.txt  los del alcance declarados en no-automatizables.yaml; van a un
                       evaluador white-box todavía no decidido

Uso:
    ../../.venv/bin/python experimento-wallet/evaluacion/seleccionar.py [--nivel base] [--check]

`--check` no escribe: imprime el resumen y sale con 1 si queda algún AT sin cubrir o si
los archivos escritos no coinciden con lo que generaría ahora. Determinista: mismas
entradas, mismos archivos byte a byte.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import os
import sys
from pathlib import Path

import pytest
import yaml

AQUI = Path(__file__).resolve().parent
TESINA = AQUI.parents[1]
SUITE = TESINA / "evaluacion" / "suite-at"
NIVELES = AQUI / "niveles"


def dir_nivel(nivel: str) -> Path:
    return NIVELES / nivel


def suite_del_nivel(alcance: dict) -> Path:
    return (TESINA / alcance["suite"]).resolve() if alcance.get("suite") else SUITE


def cargar_alcance(ruta: Path = NIVELES / "base" / "alcance.yaml") -> dict:
    alcance = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    evaluadas = alcance["hus_evaluadas"]
    soporte = alcance.get("hus_implementadas_sin_evaluar") or []
    if set(evaluadas) & set(soporte):
        raise SystemExit(f"HU a la vez evaluada y sin evaluar: {sorted(set(evaluadas) & set(soporte))}")
    return alcance


def ats_por_hu(hus: set[str], catalogo: Path = SUITE / "catalogo-at.csv") -> list[str]:
    with catalogo.open(encoding="utf-8") as archivo:
        ats = sorted(f["at_id"] for f in csv.DictReader(archivo) if f["hu"] in hus)
    if not ats:
        raise SystemExit("el alcance no expandió a ningún AT: revisar alcance.yaml")
    return ats


def cargar_white_box(ruta: Path = SUITE / "no-automatizables.yaml") -> set[str]:
    return {e["at_id"] for e in yaml.safe_load(ruta.read_text(encoding="utf-8"))}


class _Recolector:
    """Plugin que captura nodeid → AT-ids durante la recolección."""

    def __init__(self) -> None:
        self.por_nodeid: dict[str, list[str]] = {}
        self.todos: list[str] = []

    def pytest_collection_modifyitems(self, config, items):
        for item in items:
            self.todos.append(item.nodeid)
            ats = [str(a) for m in item.iter_markers(name="at") for a in m.args]
            if ats:
                self.por_nodeid[item.nodeid] = ats


def recolectar(suite: Path = SUITE) -> _Recolector:
    """`pytest --collect-only tests` desde el directorio de la suite (su pytest.ini)."""
    plugin = _Recolector()
    previo = os.getcwd()
    salida = io.StringIO()
    os.chdir(suite)
    try:
        with contextlib.redirect_stdout(salida):
            codigo = pytest.main(
                ["--collect-only", "-q", "--no-header", "--no-summary",
                 "-p", "no:cacheprovider", "tests"],
                plugins=[plugin],
            )
    finally:
        os.chdir(previo)
    if codigo not in (0, pytest.ExitCode.NO_TESTS_COLLECTED):
        sys.stderr.write(salida.getvalue())
        raise SystemExit(f"la recolección de pytest falló con código {codigo}")
    return plugin


def seleccionar(ats: list[str], white_box: set[str], rec: _Recolector) -> dict:
    alcance = set(ats)
    nodeids = sorted(n for n, sus in rec.por_nodeid.items() if alcance & set(sus))
    elegidos = set(nodeids)
    deselect = sorted(n for n in rec.todos if n not in elegidos)
    cubiertos = {a for n in nodeids for a in rec.por_nodeid[n]} & alcance
    wb = sorted(alcance & white_box)
    sin_cubrir = sorted(alcance - cubiertos - set(wb))
    # Tests del alcance que además declaran ATs de fuera: sus resultados para esos ATs
    # se ignoran, pero conviene saber cuántos son.
    mixtos = sorted(n for n in nodeids if set(rec.por_nodeid[n]) - alcance)
    return {
        "nodeids": nodeids,
        "deselect": deselect,
        "ats": ats,
        "cubiertos": sorted(cubiertos),
        "white_box": wb,
        "sin_cubrir": sin_cubrir,
        "mixtos": mixtos,
        "doble_via": sorted(cubiertos & set(wb)),
    }


def _texto(lineas: list[str]) -> str:
    return "\n".join(lineas) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nivel", default="base", help="nivel del experimento (default: base)")
    parser.add_argument("--check", action="store_true",
                        help="no escribe; compara con los archivos existentes")
    args = parser.parse_args()

    destino = dir_nivel(args.nivel)
    if not (destino / "alcance.yaml").is_file():
        print(f"el nivel {args.nivel!r} no tiene suite todavía: falta {destino / 'alcance.yaml'}",
              file=sys.stderr)
        return 2
    alcance = cargar_alcance(destino / "alcance.yaml")
    suite = suite_del_nivel(alcance)
    ats = ats_por_hu(set(alcance["hus_evaluadas"]), suite / "catalogo-at.csv")
    sel = seleccionar(ats, cargar_white_box(suite / "no-automatizables.yaml"), recolectar(suite))

    print(f"nivel:       {args.nivel} (suite {suite})")
    print(f"alcance:     {len(alcance['hus_evaluadas'])} HU → {len(sel['ats'])} AT-ids")
    print(f"black-box:   {len(sel['cubiertos'])} AT-ids con test, en {len(sel['nodeids'])} tests "
          f"({len(sel['deselect'])} tests de la suite quedan fuera)")
    print(f"white-box:   {len(sel['white_box'])} AT-ids declarados no automatizables")
    print(f"sin cubrir:  {len(sel['sin_cubrir'])}"
          + (f" → {', '.join(sel['sin_cubrir'])}" if sel["sin_cubrir"] else ""))
    if sel["doble_via"]:
        print(f"AVISO: con test y declarados white-box a la vez: {', '.join(sel['doble_via'])}")
    print(f"tests del alcance que también declaran ATs de fuera: {len(sel['mixtos'])}")
    for n in sel["mixtos"]:
        print(f"  {n}")

    salidas = {
        "nodeids.txt": _texto(sel["nodeids"]),
        "deselect.txt": _texto(sel["deselect"]),
        "ats-evaluados.txt": _texto(sel["ats"]),
        "ats-white-box.txt": _texto(sel["white_box"]),
    }
    fallo = bool(sel["sin_cubrir"] or sel["doble_via"])
    if args.check:
        distintos = [n for n, t in salidas.items()
                     if not (destino / n).is_file() or (destino / n).read_text(encoding="utf-8") != t]
        print("archivos:    " + ("al día" if not distintos
                                 else f"desactualizados: {', '.join(distintos)} (correr sin --check)"))
        return 1 if (fallo or distintos) else 0

    for nombre, texto in salidas.items():
        (destino / nombre).write_text(texto, encoding="utf-8")
    print(f"escritos en {destino}: {', '.join(salidas)}")
    return 1 if fallo else 0


if __name__ == "__main__":
    sys.exit(main())
