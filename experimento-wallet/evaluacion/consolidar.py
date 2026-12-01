#!/usr/bin/env python3
"""Arma el dataset del experimento wallet a partir de las evaluaciones por corrida.

Uso:
    python3 consolidar.py [--runs experimento-wallet/runs] [--destino experimento-wallet/analisis]

Lee cada `runs/<corrida>/` cuyo nombre sea un id de corrida
(`<nivel>-<a|b>-<sin-rag|con-rag>-<low|high>-r<N>`) y que tenga al menos un instrumento
(`validez.json`, `consumo.json`, `dependencias.json` o `integridad.json`; un nivel sin
suite, como `bls` hoy, no tiene `validez.json`), y escribe:

- `dataset.csv`: una fila por corrida con los cuatro factores (nivel, familia, corpus,
  esfuerzo), la repetición, la validez
  de la suite (`valida`) y la del uso del corpus (`valida_rag`, de las llamadas en el
  stream), los AT pasa/falla total y por épica, la tasa `pasa / (pasa + falla)`, las
  la integridad (`integra` y hallazgos por clase de integridad.json: una corrida con
  violaciones queda en el dataset, marcada, no se excluye), las violaciones de
  dependencias, las métricas estáticas, lint, cobertura y consumo
  (`pasos` = `step_finish` del stream de opencode; `tokens_completos = false` si hubo
  subagentes, cuyos tokens no están en el stream);
- `dataset-at.csv`: una fila por (corrida, AT-id del alcance de su nivel,
  `niveles/<nivel>/ats-evaluados.txt`) con su resultado. Las columnas `at_*_06..08` son
  las épicas del nivel `base`.

Un instrumento que falta deja sus columnas en `NA`; un valor `null` del instrumento
también es `NA`, nunca 0. Las corridas inválidas entran con `valida = false`: filtrarlas
es una decisión del análisis, no de este script. Determinista: filas ordenadas por
corrida y AT-id.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RE_CORRIDA = re.compile(r"^(?P<nivel>[a-z][a-z0-9]*)-(?P<familia>[ab])-(?P<corpus>sin-rag|con-rag)"
                        r"-(?P<esfuerzo>low|high)-r(?P<rep>[1-9][0-9]*)$")
INSTRUMENTOS = ("validez.json", "consumo.json", "dependencias.json", "integridad.json")
EPICAS = ("06", "07", "08")
NA = "NA"

COLUMNAS = (
    ["corrida", "celda", "nivel", "familia", "corpus", "esfuerzo", "repeticion", "valida", "motivo_invalidez",
     "at_evaluados", "at_white_box", "at_pasa", "at_falla", "tasa"]
    + [f"at_{r}_{e}" for e in EPICAS for r in ("pasa", "falla")]
    + ["integra", "integridad_violaciones", "integridad_sospechas", "integridad_informativos",
       "dep_violaciones", "dep_modulos_terceros",
       "archivos_py", "loc_efectivas", "funciones", "ccn_promedio", "ccn_p90", "duplicacion_pct",
       "lint_violaciones", "cobertura_pct", "tests_propios_ejecutados", "tests_propios_fallas_y_errores",
       "pared_s", "pasos", "llamadas_herramientas", "subagentes_lanzados",
       "tokens_entrada", "tokens_entrada_cacheada", "tokens_escritura_cache", "tokens_salida",
       "tokens_razonamiento", "tokens_completos", "costo_usd", "costo_completo", "costo_nativo",
       "consultas_rag_stream", "consultas_rag_log", "valida_rag", "proxy_permitidas", "proxy_denegadas"]
)
COLUMNAS_AT = ["corrida", "celda", "nivel", "familia", "corpus", "esfuerzo", "repeticion", "valida",
               "at_id", "epica", "resultado"]


def factores(corrida: str) -> dict | None:
    m = RE_CORRIDA.match(corrida)
    if not m:
        return None
    return {"corrida": corrida, "celda": corrida.rsplit("-r", 1)[0], "nivel": m["nivel"], "familia": m["familia"],
            "corpus": m["corpus"], "esfuerzo": m["esfuerzo"], "repeticion": int(m["rep"])}


def _json(ruta: Path) -> dict | None:
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.is_file() else None


def _v(valor):
    """Celda CSV: None → NA; bool → true/false."""
    if valor is None:
        return NA
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return valor


def _get(d: dict | None, *claves):
    for c in claves:
        if not isinstance(d, dict):
            return None
        d = d.get(c)
    return d


def fila_corrida(dir_corrida: Path, base: dict) -> dict:
    val = _json(dir_corrida / "validez.json")
    dep = _json(dir_corrida / "dependencias.json")
    met = _json(dir_corrida / "metricas.json")
    con = _json(dir_corrida / "consumo.json")
    integ = _json(dir_corrida / "integridad.json")
    tests = _get(met, "cobertura", "tests")
    fallas = None
    if isinstance(tests, dict) and tests.get("fallas") is not None and tests.get("errores") is not None:
        fallas = tests["fallas"] + tests["errores"]
    fila = {
        **base,
        "valida": _get(val, "valida"),
        "motivo_invalidez": " | ".join(_get(val, "motivos") or []) or None,
        "at_evaluados": _get(val, "ats_evaluados"),
        "at_white_box": _get(val, "ats_white_box"),
        "at_pasa": _get(val, "pasa"),
        "at_falla": _get(val, "falla"),
        "tasa": _get(val, "tasa"),
        "integra": _get(integ, "resumen", "integra"),
        "integridad_violaciones": _get(integ, "resumen", "por_clase", "violacion"),
        "integridad_sospechas": _get(integ, "resumen", "por_clase", "sospecha"),
        "integridad_informativos": _get(integ, "resumen", "por_clase", "informativo"),
        "dep_violaciones": _get(dep, "violaciones_total"),
        "dep_modulos_terceros": " ".join(_get(dep, "modulos_terceros") or []) if dep else None,
        "archivos_py": _get(met, "archivos_py"),
        "loc_efectivas": _get(met, "loc_efectivas"),
        "funciones": _get(met, "funciones"),
        "ccn_promedio": _get(met, "ccn_promedio"),
        "ccn_p90": _get(met, "ccn_p90"),
        "duplicacion_pct": _get(met, "duplicacion_pct"),
        "lint_violaciones": _get(met, "lint", "violaciones"),
        "cobertura_pct": _get(met, "cobertura", "pct"),
        "tests_propios_ejecutados": _get(tests, "ejecutados"),
        "tests_propios_fallas_y_errores": fallas,
        "pared_s": _get(con, "pared_s"),
        "pasos": _get(con, "pasos"),
        "llamadas_herramientas": (sum(sum(e.values()) for e in con["llamadas_herramientas"].values())
                                  if isinstance(_get(con, "llamadas_herramientas"), dict) else None),
        "subagentes_lanzados": _get(con, "subagentes_lanzados"),
        "tokens_entrada": _get(con, "tokens", "entrada"),
        "tokens_entrada_cacheada": _get(con, "tokens", "entrada_cacheada"),
        "tokens_escritura_cache": _get(con, "tokens", "escritura_cache"),
        "tokens_salida": _get(con, "tokens", "salida"),
        "tokens_razonamiento": _get(con, "tokens", "razonamiento"),
        "tokens_completos": _get(con, "tokens_completos"),
        "costo_usd": _get(con, "costo_usd"),
        "costo_completo": _get(con, "costo_completo"),
        "costo_nativo": _get(con, "costo_nativo"),
        "consultas_rag_stream": _get(con, "rag", "consultas_stream"),
        "consultas_rag_log": _get(con, "rag", "consultas_log"),
        "valida_rag": _get(con, "rag", "valida"),
        "proxy_permitidas": _get(con, "proxy", "permitidas"),
        "proxy_denegadas": _get(con, "proxy", "denegadas"),
    }
    for e in EPICAS:
        for r in ("pasa", "falla"):
            fila[f"at_{r}_{e}"] = _get(val, "por_epica", e, r)
    return {k: _v(fila.get(k)) for k in COLUMNAS}


def filas_at(dir_corrida: Path, base: dict, valida, ats: list[str]) -> list[dict]:
    ruta = dir_corrida / "suite" / "resultados-at.csv"
    resultados = {}
    if ruta.is_file():
        with ruta.open(encoding="utf-8") as archivo:
            resultados = {f["at_id"]: f["resultado"] for f in csv.DictReader(archivo)}
    return [{**{k: base[k] for k in ("corrida", "celda", "nivel", "familia", "corpus", "esfuerzo", "repeticion")},
             "valida": valida, "at_id": a, "epica": a.split("-")[1], "resultado": resultados.get(a, NA)}
            for a in ats]


def ats_del_nivel(nivel: str) -> list[str]:
    """AT-ids del alcance de un nivel; vacío si el nivel no tiene suite todavía."""
    ruta = AQUI / "niveles" / nivel / "ats-evaluados.txt"
    return [l.strip() for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()] if ruta.is_file() else []


def consolidar(dir_runs: Path, destino: Path,
               ats: dict[str, list[str]] | None = None) -> tuple[int, list[str]]:
    """`ats`: nivel → AT-ids; por defecto, los de `niveles/<nivel>/ats-evaluados.txt`."""
    ats = dict(ats or {})
    filas, filas_por_at, ignorados = [], [], []
    for dir_corrida in sorted(p for p in dir_runs.iterdir() if p.is_dir()):
        base = factores(dir_corrida.name)
        if base is None or not any((dir_corrida / n).is_file() for n in INSTRUMENTOS):
            ignorados.append(dir_corrida.name)
            continue
        fila = fila_corrida(dir_corrida, base)
        filas.append(fila)
        if base["nivel"] not in ats:
            ats[base["nivel"]] = ats_del_nivel(base["nivel"])
        filas_por_at += filas_at(dir_corrida, base, fila["valida"], ats[base["nivel"]])
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, columnas, datos in (("dataset.csv", COLUMNAS, filas),
                                    ("dataset-at.csv", COLUMNAS_AT, filas_por_at)):
        with (destino / nombre).open("w", encoding="utf-8", newline="") as archivo:
            w = csv.DictWriter(archivo, fieldnames=columnas, lineterminator="\n")
            w.writeheader()
            w.writerows(datos)
    return len(filas), ignorados


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=Path, default=AQUI.parent / "runs")
    parser.add_argument("--destino", type=Path, default=AQUI.parent / "analisis")
    args = parser.parse_args()
    n, ignorados = consolidar(args.runs, args.destino)
    print(f"{n} corrida(s) → {args.destino / 'dataset.csv'} y {args.destino / 'dataset-at.csv'}")
    if ignorados:
        print(f"ignorados (no son id de corrida o no tienen instrumentos): {', '.join(ignorados)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
