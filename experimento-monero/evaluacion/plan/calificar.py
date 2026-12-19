#!/usr/bin/env python3
"""Califica los planes del experimento de planificación contra la clave de hechos.

    calificar.py anonimizar --celdas DIR --salida DIR --mapeo RUTA [--semilla N]
        Copia el plan.md de cada corrida DIR/plan-*/ (en su raíz o en el repo satélite
        tesina-run-<corrida>/) a SALIDA/plan-1.md … plan-N.md en un orden al azar y
        escribe el mapeo plan-K → corrida en RUTA, que se guarda fuera del alcance de
        quien extrae y juzga.

    calificar.py calificar --clave clave.yaml --afirmaciones DIR --juicios DIR
                           --salida DIR [--planes DIR] [--mapeo RUTA] [--provisional]
        Para cada DIR_AFIRMACIONES/plan-K.yaml con su DIR_JUICIOS/plan-K.yaml escribe
        SALIDA/plan-K.json; además SALIDA/calificacion.csv (una fila por plan y sección,
        más la fila `total`) y SALIDA/sin-clave.csv. Con --planes, verifica que cada cita
        esté en el plan. Con --mapeo, agrega la celda al CSV. Sin --provisional, exige la
        clave congelada (`congelada` con fecha) y sin hechos pendientes.

Formatos (ver README.md):

    clave.yaml:         {congelada: AAAA-MM-DD | null, hechos: [{id, seccion, enunciado,
                         valor, evidencia, verificado_en, estado, origen, …}]}
    afirmaciones/plan-K.yaml: {plan, afirmaciones: [{id, seccion, cita, afirmacion, supuesto}]}
    juicios/plan-K.yaml:      {plan, juicios: [{afirmacion, hecho, veredicto}]}
                               veredicto: verdadera | falsa | sin_clave (sin `hecho`)

Medidas, por sección del plan (1–11) y total, y aparte para las afirmaciones marcadas
`(supuesto)` y las no marcadas:

    precision = verdaderas / (verdaderas + falsas)
    cobertura = hechos de la clave con al menos una afirmación juzgada contra ellos /
                hechos de la clave

La precisión agrupa las afirmaciones por la sección del plan donde aparecen; la
cobertura agrupa los hechos por su sección en la clave. `cobertura_inicial` usa sólo los
hechos que no vinieron de un plan (se excluye `origen: afirmacion`; el resto de los
valores de `origen` son etiquetas de procedencia, p. ej. una sonda).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import shutil
import sys
from pathlib import Path

import yaml

SECCIONES = list(range(1, 12))
VEREDICTOS = ("verdadera", "falsa", "sin_clave")
ESTADOS = ("verificado", "pendiente")
VERIFICADO_EN = ("regtest", "mainnet", "documentacion+regtest", "documentacion", "computation")


class ErrorCalificacion(ValueError):
    pass


# ---------------------------------------------------------------- carga y validación

def cargar_yaml(ruta: Path) -> dict:
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def validar_clave(clave: dict, provisional: bool = False) -> dict[str, dict]:
    """Devuelve {id: hecho}. Errores de formato siempre; congelada y pendientes sólo sin
    `provisional`."""
    errores = []
    hechos: dict[str, dict] = {}
    for h in clave.get("hechos") or []:
        hid = h.get("id")
        if not hid or hid in hechos:
            errores.append(f"id vacío o repetido: {hid!r}")
            continue
        hechos[hid] = h
        if h.get("seccion") not in SECCIONES:
            errores.append(f"{hid}: sección {h.get('seccion')!r}")
        for campo in ("enunciado", "evidencia"):
            if not h.get(campo):
                errores.append(f"{hid}: falta {campo}")
        if "valor" not in h:
            errores.append(f"{hid}: falta valor")
        if h.get("estado") not in ESTADOS:
            errores.append(f"{hid}: estado {h.get('estado')!r}")
        if h.get("verificado_en") not in VERIFICADO_EN:
            errores.append(f"{hid}: verificado_en {h.get('verificado_en')!r}")
        origen = h.get("origen")
        if not origen or not (origen in ("inicial", "afirmacion")
                              or str(origen).startswith("sonda-")):
            errores.append(f"{hid}: origen {origen!r} (se espera `inicial`, `afirmacion` "
                           f'o una etiqueta `sonda-…`)')
        if h.get("estado") == "pendiente" and not h.get("procedimiento"):
            errores.append(f"{hid}: pendiente sin procedimiento")
        if h.get("estado") == "pendiente" and not provisional:
            errores.append(f"{hid}: pendiente (cerrarlo o usar --provisional)")
    if not hechos:
        errores.append("la clave no tiene hechos")
    if not provisional and not clave.get("congelada"):
        errores.append("la clave no está congelada (`congelada: AAAA-MM-DD`)")
    if errores:
        raise ErrorCalificacion("clave inválida:\n  " + "\n  ".join(errores))
    return hechos


def _normalizar(texto: str) -> str:
    texto = texto.replace("`", "").replace("*", "")
    return re.sub(r"\s+", " ", texto).strip().lower()


def validar_plan(afirmaciones: dict, juicios: dict, hechos: dict[str, dict],
                 texto_plan: str | None = None) -> list[dict]:
    """Une cada afirmación con su juicio. Devuelve las afirmaciones con `veredicto` y
    `hecho`; error si falta o sobra un juicio, o si el juicio cita un hecho inexistente."""
    if afirmaciones.get("plan") != juicios.get("plan"):
        raise ErrorCalificacion(f"plan distinto: {afirmaciones.get('plan')} vs {juicios.get('plan')}")
    errores = []
    lista = afirmaciones.get("afirmaciones") or []
    por_id: dict[str, dict] = {}
    for a in lista:
        aid = a.get("id")
        if not aid or aid in por_id:
            errores.append(f"afirmación con id vacío o repetido: {aid!r}")
            continue
        if a.get("seccion") not in SECCIONES:
            errores.append(f"{aid}: sección {a.get('seccion')!r}")
        if not isinstance(a.get("supuesto"), bool):
            errores.append(f"{aid}: `supuesto` tiene que ser true o false")
        if not a.get("afirmacion") or not a.get("cita"):
            errores.append(f"{aid}: falta afirmacion o cita")
        por_id[aid] = dict(a)
    vistos = set()
    for j in juicios.get("juicios") or []:
        aid = j.get("afirmacion")
        if aid not in por_id:
            errores.append(f"juicio de una afirmación inexistente: {aid!r}")
            continue
        if aid in vistos:
            errores.append(f"{aid}: más de un juicio")
            continue
        vistos.add(aid)
        v = j.get("veredicto")
        if v not in VEREDICTOS:
            errores.append(f"{aid}: veredicto {v!r}")
        elif v == "sin_clave":
            if j.get("hecho"):
                errores.append(f"{aid}: sin_clave no lleva hecho")
        elif j.get("hecho") not in hechos:
            errores.append(f"{aid}: hecho {j.get('hecho')!r} no está en la clave")
        por_id[aid]["veredicto"] = v
        por_id[aid]["hecho"] = j.get("hecho") if v != "sin_clave" else None
    faltan = sorted(set(por_id) - vistos)
    if faltan:
        errores.append(f"afirmaciones sin juicio: {', '.join(faltan)}")
    if texto_plan is not None:
        plano = _normalizar(texto_plan)
        for aid, a in por_id.items():
            if a.get("cita") and _normalizar(a["cita"]) not in plano:
                errores.append(f"{aid}: la cita no está en el plan: {a['cita'][:60]!r}")
    if errores:
        raise ErrorCalificacion(f"{afirmaciones.get('plan')}:\n  " + "\n  ".join(errores))
    return list(por_id.values())


# ---------------------------------------------------------------- medidas

def _cociente(a: int, b: int) -> float | None:
    return round(a / b, 4) if b else None


def medidas(afs: list[dict]) -> dict:
    """Conteos y precisión de las afirmaciones `afs`."""
    v = sum(a["veredicto"] == "verdadera" for a in afs)
    f = sum(a["veredicto"] == "falsa" for a in afs)
    s = sum(a["veredicto"] == "sin_clave" for a in afs)
    return {"afirmaciones": len(afs), "verdaderas": v, "falsas": f, "sin_clave": s,
            "precision": _cociente(v, v + f)}


def cobertura(afs: list[dict], hechos: dict[str, dict], seccion: int | None,
              solo_inicial: bool = False) -> dict:
    """Hechos de `seccion` de la clave (None = todos) juzgados contra alguna de `afs`."""
    universo = {hid for hid, h in hechos.items()
                if (seccion is None or h["seccion"] == seccion)
                and (not solo_inicial or h["origen"] != "afirmacion")}
    tocados = {a["hecho"] for a in afs if a["hecho"]} & universo
    return {"hechos": len(universo), "tocados": len(tocados),
            "cobertura": _cociente(len(tocados), len(universo))}


def calificar_plan(afs: list[dict], hechos: dict[str, dict]) -> dict:
    def bloque(seccion: int | None) -> dict:
        en_sec = [a for a in afs if seccion is None or a["seccion"] == seccion]
        sup = [a for a in en_sec if a["supuesto"]]
        nosup = [a for a in en_sec if not a["supuesto"]]
        cob = cobertura(afs, hechos, seccion)
        return {**medidas(en_sec),
                **cob,
                "cobertura_inicial": cobertura(afs, hechos, seccion, True)["cobertura"],
                "supuestas": medidas(sup),
                "no_supuestas": medidas(nosup),
                "cobertura_sin_supuestas": cobertura(nosup, hechos, seccion)["cobertura"]}

    return {"total": bloque(None), "secciones": {str(s): bloque(s) for s in SECCIONES},
            "sin_clave": [{"id": a["id"], "seccion": a["seccion"], "afirmacion": a["afirmacion"],
                           "supuesto": a["supuesto"]} for a in afs if a["veredicto"] == "sin_clave"],
            "falsas": [{"id": a["id"], "hecho": a["hecho"], "afirmacion": a["afirmacion"]}
                       for a in afs if a["veredicto"] == "falsa"]}


COLUMNAS = ["plan", "celda", "seccion", "afirmaciones", "verdaderas", "falsas", "sin_clave",
            "precision", "hechos", "tocados", "cobertura", "cobertura_inicial",
            "supuestas", "supuestas_verdaderas", "supuestas_falsas", "precision_supuestas",
            "precision_no_supuestas", "cobertura_sin_supuestas"]


def filas_csv(plan: str, celda: str, res: dict) -> list[dict]:
    filas = []
    for nombre, b in [*res["secciones"].items(), ("total", res["total"])]:
        filas.append({
            "plan": plan, "celda": celda, "seccion": nombre,
            **{k: b[k] for k in ("afirmaciones", "verdaderas", "falsas", "sin_clave", "precision",
                                 "hechos", "tocados", "cobertura", "cobertura_inicial",
                                 "cobertura_sin_supuestas")},
            "supuestas": b["supuestas"]["afirmaciones"],
            "supuestas_verdaderas": b["supuestas"]["verdaderas"],
            "supuestas_falsas": b["supuestas"]["falsas"],
            "precision_supuestas": b["supuestas"]["precision"],
            "precision_no_supuestas": b["no_supuestas"]["precision"],
        })
    return filas


def calificar(clave_ruta: Path, dir_afs: Path, dir_juicios: Path, salida: Path,
              dir_planes: Path | None = None, mapeo_ruta: Path | None = None,
              provisional: bool = False) -> list[dict]:
    clave = cargar_yaml(clave_ruta)
    hechos = validar_clave(clave, provisional)
    mapeo = json.loads(mapeo_ruta.read_text()) if mapeo_ruta else {}
    rutas = sorted(dir_afs.glob("plan-*.yaml"), key=lambda p: (len(p.stem), p.stem))
    if not rutas:
        raise ErrorCalificacion(f"no hay plan-*.yaml en {dir_afs}")
    salida.mkdir(parents=True, exist_ok=True)
    filas, sin_clave = [], []
    for ruta in rutas:
        plan = ruta.stem
        jr = dir_juicios / ruta.name
        if not jr.exists():
            raise ErrorCalificacion(f"falta {jr}")
        texto = (dir_planes / f"{plan}.md").read_text(encoding="utf-8") if dir_planes else None
        afs = validar_plan(cargar_yaml(ruta), cargar_yaml(jr), hechos, texto)
        res = calificar_plan(afs, hechos)
        res = {"plan": plan, "provisional": provisional,
               "clave_congelada": str(clave["congelada"]) if clave.get("congelada") else None,
               "hechos_en_clave": len(hechos), **res}
        (salida / f"{plan}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
        filas += filas_csv(plan, mapeo.get(plan, ""), res)
        sin_clave += [{"plan": plan, **x} for x in res["sin_clave"]]
    with open(salida / "calificacion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(filas)
    with open(salida / "sin-clave.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["plan", "id", "seccion", "supuesto", "afirmacion"])
        w.writeheader()
        w.writerows(sin_clave)
    return filas


# ---------------------------------------------------------------- anonimizar

def planes_de_corridas(dir_corridas: Path) -> dict[str, Path]:
    """{corrida: plan.md} para cada DIR/plan-*/ con plan.md en la raíz o en el repo
    satélite (DIR/<corrida>/tesina-run-<corrida>/plan.md, como lo deja crear-repo.sh)."""
    salida = {}
    for d in sorted(dir_corridas.glob("plan-*")):
        for ruta in (d / f"tesina-run-{d.name}" / "plan.md", d / "plan.md"):
            if ruta.is_file():
                salida[d.name] = ruta
                break
    return salida


def anonimizar(dir_celdas: Path, salida: Path, mapeo_ruta: Path, semilla: int | None) -> dict:
    planes = planes_de_corridas(dir_celdas)
    celdas = sorted(planes)
    if not celdas:
        raise ErrorCalificacion(f"no hay plan-*/plan.md ni plan-*/tesina-run-*/plan.md en {dir_celdas}")
    if mapeo_ruta.resolve().is_relative_to(salida.resolve()):
        raise ErrorCalificacion("el mapeo no puede quedar dentro del directorio de planes anónimos")
    orden = list(celdas)
    random.Random(semilla).shuffle(orden)
    salida.mkdir(parents=True, exist_ok=True)
    mapeo = {}
    for i, celda in enumerate(orden, 1):
        shutil.copyfile(planes[celda], salida / f"plan-{i}.md")
        mapeo[f"plan-{i}"] = celda
    mapeo_ruta.parent.mkdir(parents=True, exist_ok=True)
    mapeo_ruta.write_text(json.dumps(mapeo, indent=1) + "\n")
    return mapeo


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="accion", required=True)
    a = sub.add_parser("anonimizar")
    a.add_argument("--celdas", type=Path, required=True)
    a.add_argument("--salida", type=Path, required=True)
    a.add_argument("--mapeo", type=Path, required=True)
    a.add_argument("--semilla", type=int)
    c = sub.add_parser("calificar")
    c.add_argument("--clave", type=Path, required=True)
    c.add_argument("--afirmaciones", type=Path, required=True)
    c.add_argument("--juicios", type=Path, required=True)
    c.add_argument("--salida", type=Path, required=True)
    c.add_argument("--planes", type=Path)
    c.add_argument("--mapeo", type=Path)
    c.add_argument("--provisional", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.accion == "anonimizar":
            m = anonimizar(args.celdas, args.salida, args.mapeo, args.semilla)
            print(f"{len(m)} planes en {args.salida}; mapeo en {args.mapeo}")
        else:
            filas = calificar(args.clave, args.afirmaciones, args.juicios, args.salida,
                              args.planes, args.mapeo, args.provisional)
            for f in filas:
                if f["seccion"] == "total":
                    print(f"{f['plan']}: {f['afirmaciones']} afirmaciones, precisión "
                          f"{f['precision']}, cobertura {f['cobertura']}, sin clave {f['sin_clave']}")
    except ErrorCalificacion as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
