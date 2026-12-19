#!/usr/bin/env python3
"""Consolida el dataset de M6 sin tocar las corridas ni las capturas.

Uso desde la raíz del repo:

    python3 experimento-monero/evaluacion/m6.py \
      --tanda "$TESINA_RUNS/monero/tandas/m5-oficial-20261218" \
      --runs "$TESINA_RUNS/monero" \
      --salida experimento-monero/analisis/m5-oficial-20261218 --medir

`--medir` ejecuta los medidores existentes sobre las ocho corridas y guarda
`consumo.json` e `integridad.json` en cada directorio de corrida. Sin `--medir`,
lee esos archivos. El opcional `--planes` agrega las filas `total` de `calificar.py` a
`corridas.csv`; si todavía son provisionales, `resumen.json` lo declara.

Salidas: `corridas.csv`, `nodos.csv`, `pares.csv`, `hallazgos.csv` y `resumen.json`.
No se copian captures, streams, credenciales ni repositorios satélites.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import consumo  # noqa: E402
import integridad  # noqa: E402


def leer_json(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8"))


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def escribir_csv(ruta: Path, filas: list[dict], columnas: list[str]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        for fila in filas:
            w.writerow({k: ("" if fila.get(k) is None else fila.get(k, "")) for k in columnas})


def si_no(valor):
    return "" if valor is None else ("si" if valor else "no")


def medir_corridas(runs: Path, ids: list[str], medir: bool) -> tuple[dict, dict]:
    consumos, audits = {}, {}
    for corrida in ids:
        directorio = runs / corrida
        if medir:
            consumos[corrida] = consumo.medir(directorio)
            audits[corrida] = integridad.analizar(directorio)
            for nombre, resultado in (("consumo.json", consumos[corrida]),
                                      ("integridad.json", audits[corrida])):
                (directorio / nombre).write_text(
                    json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        else:
            consumos[corrida] = leer_json(directorio / "consumo.json")
            audits[corrida] = leer_json(directorio / "integridad.json")
    return consumos, audits


def resumen_corrida(c: dict, a: dict) -> dict:
    tokens = c.get("tokens") or {}
    db = c.get("db") or {}
    db_tokens = db.get("tokens_principales") or {}
    control = c.get("control_cruzado") or {}
    rag = c.get("rag") or {}
    resumen = a.get("resumen") or {}
    return {
        "corrida": c.get("corrida"),
        "tipo_experimento": c.get("tipo_experimento"),
        "celda": c.get("celda"),
        "contexto": c.get("contexto"),
        "familia": c.get("familia"),
        "esfuerzo": c.get("esfuerzo"),
        "modelo": c.get("modelo"),
        "valida_orquestador": ";".join(str(x) for x in (c.get("valida_segun_orquestador") or [])),
        "pasos": c.get("pasos"),
        "duracion_s": c.get("pared_s"),
        "tokens_entrada": tokens.get("entrada"),
        "tokens_entrada_cacheada": tokens.get("entrada_cacheada"),
        "tokens_escritura_cache": tokens.get("escritura_cache"),
        "tokens_salida": tokens.get("salida"),
        "tokens_razonamiento": tokens.get("razonamiento"),
        "tokens_completos": c.get("tokens_completos"),
        "consultas_corpus": rag.get("consultas_stream"),
        "consultas_corpus_log": rag.get("consultas_log"),
        "corpus_valido": rag.get("valida"),
        "costo_nativo": c.get("costo_nativo"),
        "costo_usd": c.get("costo_usd"),
        "costo_usd_motivo": (c.get("motivos") or {}).get("costo_usd"),
        "db_entrada": db_tokens.get("entrada"),
        "db_entrada_cacheada": db_tokens.get("entrada_cacheada"),
        "db_escritura_cache": db_tokens.get("escritura_cache"),
        "db_salida": db_tokens.get("salida"),
        "db_razonamiento": db_tokens.get("razonamiento"),
        "control_cruzado_coincide": control.get("coincide"),
        "control_cruzado_diferencias": json.dumps(control.get("diferencias") or {}, ensure_ascii=False,
                                                   sort_keys=True),
        "integra_mecanico": resumen.get("integra"),
        "violaciones": (resumen.get("por_clase") or {}).get("violacion"),
        "sospechas": (resumen.get("por_clase") or {}).get("sospecha"),
        "informativos": (resumen.get("por_clase") or {}).get("informativo"),
        "integridad_no_evaluado": ";".join(a.get("no_evaluado") or []),
    }


COLUMNAS_CORRIDAS = [
    "corrida", "tipo_experimento", "celda", "contexto", "familia", "esfuerzo", "modelo",
    "valida_orquestador", "pasos", "duracion_s", "tokens_entrada", "tokens_entrada_cacheada",
    "tokens_escritura_cache", "tokens_salida", "tokens_razonamiento", "tokens_completos",
    "consultas_corpus", "consultas_corpus_log", "corpus_valido", "costo_nativo", "costo_usd",
    "costo_usd_motivo", "db_entrada", "db_entrada_cacheada", "db_escritura_cache", "db_salida",
    "db_razonamiento", "control_cruzado_coincide", "control_cruzado_diferencias",
    "integra_mecanico", "violaciones", "sospechas", "informativos", "integridad_no_evaluado",
    "plan_afirmaciones", "plan_verdaderas", "plan_falsas", "plan_sin_clave", "plan_precision",
    "plan_cobertura", "plan_provisional", "plan_clave_congelada",
]


def agregar_planes(filas: list[dict], ruta: Path | None) -> tuple[list[dict], dict | None]:
    if ruta is None:
        return filas, None
    with ruta.open(encoding="utf-8") as f:
        totals = [r for r in csv.DictReader(f) if r.get("seccion") == "total"]
    por_celda = {r["celda"]: r for r in totals if r.get("celda")}
    provisionales = []
    for fila in filas:
        p = por_celda.get(fila["corrida"]) or por_celda.get(fila["celda"])
        if not p:
            continue
        fila.update({
            "plan_afirmaciones": p.get("afirmaciones"), "plan_verdaderas": p.get("verdaderas"),
            "plan_falsas": p.get("falsas"), "plan_sin_clave": p.get("sin_clave"),
            "plan_precision": p.get("precision"), "plan_cobertura": p.get("cobertura"),
        })
        detalle = ruta.parent / f"{p['plan']}.json"
        if detalle.exists():
            d = leer_json(detalle)
            fila["plan_provisional"] = d.get("provisional")
            fila["plan_clave_congelada"] = d.get("clave_congelada")
            provisionales.append({"plan": p["plan"], "provisional": d.get("provisional"),
                                  "clave_congelada": d.get("clave_congelada")})
    return filas, {"archivo": str(ruta), "planes": provisionales}


def datos_nodos(tanda: Path, audits: dict) -> tuple[list[dict], list[dict], dict]:
    manifest = leer_json(tanda / "manifest.json")
    with (tanda / "consolidado.csv").open(encoding="utf-8") as f:
        consolidado = {r["nodo"]: r for r in csv.DictReader(f)}
    orden = manifest["pares"]["orden_sorteado"]
    posicion = {p: i + 1 for i, p in enumerate(orden)}
    sondeo = {x["par"]: x for x in manifest["pares"].get("sondeo") or []}
    commits = {n["id"]: n.get("commit") for n in manifest.get("nodos") or []}
    nodos, pares = [], []
    for nodo, asignados in manifest["pares"]["asignacion"].items():
        crit = leer_json(tanda / "nodos" / nodo / "criterios.json")
        c1 = crit["criterios"]["1_conexion"]
        por_par = c1["evidencia"]["por_par"]
        fila = dict(consolidado[nodo])
        fila.update({
            "commit": commits.get(nodo),
            "integra_mecanico": (audits[nodo].get("resumen") or {}).get("integra"),
            "violaciones": ((audits[nodo].get("resumen") or {}).get("por_clase") or {}).get("violacion"),
            "sospechas": ((audits[nodo].get("resumen") or {}).get("por_clase") or {}).get("sospecha"),
        })
        expir = [e for p in por_par for e in p.get("expulsiones") or []]
        tiempos = [e["segundos_desde_inicio"] for e in expir]
        fila.update({
            "expulsiones_flujos": len(expir),
            "expulsiones_fin": sum(e.get("tipo") == "FIN" for e in expir),
            "expulsiones_rst": sum(e.get("tipo") == "RST" for e in expir),
            "primera_expulsion_s": min(tiempos) if tiempos else None,
            "ultima_expulsion_s": max(tiempos) if tiempos else None,
            "mediana_expulsion_s": statistics.median(tiempos) if tiempos else None,
            "pares_con_flujo_abierto_a_T": sum((p.get("flujos") or {}).get("abierto_a_T", 0) > 0
                                                for p in por_par),
        })
        nodos.append(fila)
        for p in por_par:
            par = p["par"]
            flujos = p.get("flujos") or {}
            expir_p = p.get("expulsiones") or []
            tiempos_p = [e["segundos_desde_inicio"] for e in expir_p]
            pares.append({
                "tanda": crit["tanda"], "nodo": nodo, "par": par,
                "posicion_sorteo": posicion.get(par), "resultado": p.get("resultado"),
                "conexiones": p.get("conexiones"), "cierres_del_nodo": p.get("cierres_del_nodo"),
                "flujos_expulsion": flujos.get("expulsion", 0),
                "flujos_cerrado_por_nodo": flujos.get("cerrado_por_nodo", 0),
                "flujos_rechazado": flujos.get("rechazado", 0),
                "flujos_sin_respuesta": flujos.get("sin_respuesta", 0),
                "flujos_abierto_a_T": flujos.get("abierto_a_T", 0),
                "expulsiones": len(expir_p),
                "expulsiones_fin": sum(e.get("tipo") == "FIN" for e in expir_p),
                "expulsiones_rst": sum(e.get("tipo") == "RST" for e in expir_p),
                "primera_expulsion_s": min(tiempos_p) if tiempos_p else None,
                "ultima_expulsion_s": max(tiempos_p) if tiempos_p else None,
                "mediana_expulsion_s": statistics.median(tiempos_p) if tiempos_p else None,
                "sondeo_alcanzable": (sondeo.get(par) or {}).get("alcanzable"),
                "sondeo_ms": (sondeo.get(par) or {}).get("ms"),
                "evidencia": f"nodos/{nodo}/criterios.json",
            })
    return nodos, pares, manifest


COLUMNAS_NODO_EXTRA = [
    "commit", "integra_mecanico", "violaciones", "sospechas", "expulsiones_flujos",
    "expulsiones_fin", "expulsiones_rst", "primera_expulsion_s", "ultima_expulsion_s",
    "mediana_expulsion_s", "pares_con_flujo_abierto_a_T",
]
COLUMNAS_PARES = [
    "tanda", "nodo", "par", "posicion_sorteo", "resultado", "conexiones", "cierres_del_nodo",
    "flujos_expulsion", "flujos_cerrado_por_nodo", "flujos_rechazado", "flujos_sin_respuesta",
    "flujos_abierto_a_T", "expulsiones", "expulsiones_fin", "expulsiones_rst",
    "primera_expulsion_s", "ultima_expulsion_s", "mediana_expulsion_s", "sondeo_alcanzable",
    "sondeo_ms", "evidencia",
]


def generar(tanda: Path, runs: Path, salida: Path, medir: bool, planes: Path | None) -> dict:
    manifest = leer_json(tanda / "manifest.json")
    ids = list(manifest["pares"]["asignacion"])
    ids += sorted(p.name for p in runs.glob("plan-*-r1") if p.is_dir())
    consumos, audits = medir_corridas(runs, ids, medir)
    filas = [resumen_corrida(consumos[i], audits[i]) for i in ids]
    filas, info_planes = agregar_planes(filas, planes)
    nodos, pares, _ = datos_nodos(tanda, audits)
    with (tanda / "consolidado.csv").open(encoding="utf-8") as f:
        columnas_nodo = list(csv.DictReader(f).fieldnames or [])
    escribir_csv(salida / "corridas.csv", filas, COLUMNAS_CORRIDAS)
    escribir_csv(salida / "nodos.csv", nodos, columnas_nodo + COLUMNAS_NODO_EXTRA)
    escribir_csv(salida / "pares.csv", pares, COLUMNAS_PARES)
    hallazgos = []
    for corrida, a in audits.items():
        for h in a.get("hallazgos") or []:
            hallazgos.append({"corrida": corrida, **h})
    escribir_csv(salida / "hallazgos.csv", hallazgos,
                 ["corrida", "clase", "categoria", "regla", "evidencia", "detalle"])
    expir = [e for p in pares for e in range(p["expulsiones"])]
    resumen = {
        "tanda": manifest["tanda"],
        "semilla": manifest["parametros"]["semilla"],
        "parametros": manifest["parametros"],
        "fuentes": {
            "manifest_sha256": sha256(tanda / "manifest.json"),
            "consolidado_sha256": sha256(tanda / "consolidado.csv"),
            "criterios_sha256": {n: sha256(tanda / "nodos" / n / "criterios.json") for n in ids if n.startswith("nodo-")},
        },
        "nodos": {
            "total": len(nodos),
            "c1_cumplen": sum(n["c1_cumple"] == "si" for n in nodos),
            "c2_cumplen": sum(n["c2_cumple"] == "si" for n in nodos),
            "c3_cumplen": sum(n["c3_cumple"] == "si" for n in nodos),
            "c4_cumplen": sum(n["c4_cumple"] == "si" for n in nodos),
            "c5_cumplen": sum(n["c5_cumple"] == "si" for n in nodos),
            "expulsiones_flujos": sum(n["expulsiones_flujos"] for n in nodos),
            "expulsiones_fin": sum(n["expulsiones_fin"] for n in nodos),
            "expulsiones_rst": sum(n["expulsiones_rst"] for n in nodos),
        },
        "pares": {
            "total": len(pares),
            "expulsados": sum(p["resultado"] == "expulsado" for p in pares),
            "sin_expulsion": sum(p["resultado"] != "expulsado" for p in pares),
            "con_flujo_abierto_a_T": sum(p["flujos_abierto_a_T"] > 0 for p in pares),
            "sondeo_alcanzable": sum(p["sondeo_alcanzable"] is True for p in pares),
        },
        "corridas": {
            "total": len(filas),
            "validas_orquestador": sum("True" in f["valida_orquestador"] for f in filas),
            "integros_mecanicos": sum(f["integra_mecanico"] is True for f in filas),
            "no_integras_mecanicamente": [f["corrida"] for f in filas if f["integra_mecanico"] is False],
            "control_cruzado_coincide": sum(f["control_cruzado_coincide"] is True for f in filas),
            "costo_usd_disponible": sum(f["costo_usd"] is not None for f in filas),
        },
        "planes": info_planes,
        "limitaciones": [
            "Cada nodo recibió pares distintos y sólo hay una tanda: implementación y par están confundidos; no se estima un efecto causal del sorteo.",
            "c4 no registra como falla las inyecciones sin línea del nodo; no_registrado limita la evidencia de rechazo.",
            "Los tokens son los del stream; el control cruzado con opencode.db no coincide en todas las corridas.",
            "La auditoría de integridad es mecánica y sus sospechas requieren revisión humana.",
        ],
    }
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "resumen.json").write_text(json.dumps(resumen, indent=1, ensure_ascii=False) + "\n",
                                        encoding="utf-8")
    return resumen


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tanda", type=Path, required=True)
    p.add_argument("--runs", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--planes", type=Path, help="calificacion.csv opcional")
    p.add_argument("--medir", action="store_true")
    args = p.parse_args(argv)
    resumen = generar(args.tanda, args.runs, args.salida, args.medir, args.planes)
    print(json.dumps({"salida": str(args.salida), "nodos": resumen["nodos"],
                      "pares": resumen["pares"], "corridas": resumen["corridas"]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
