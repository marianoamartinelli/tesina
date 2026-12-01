#!/usr/bin/env python3
"""Validez y conteos de la suite black-box de una corrida, sobre el alcance del experimento.

Uso:
    python3 validez.py <resultados-at.csv> [--eventos eventos-sut-<corrida>.log
                       --anvil anvil-<corrida> --sut sut-<corrida>
                       --reinicios reinicios-sut.log] [--consumo consumo.json]
                       [--salida validez.json]

`correr-suite.sh` corre con `SUITE_MODO=h8`, y la suite declara «CORRIDA H8 INVÁLIDA»
porque los AT-ids fuera del alcance quedan `skip` o `sin_test`. Ese mensaje no decide
nada acá. La corrida es válida si:

1. cada AT-id de `niveles/<nivel>/ats-evaluados.txt` tiene fila en el CSV;
2. los de `niveles/<nivel>/ats-white-box.txt` están `no_automatizado` y todos los demás del alcance están
   `pasa` o `falla` (ninguno `skip` ni `sin_test`);
3. si se pasa `--eventos`, el anvil de la corrida no tuvo eventos durante la suite (una
   cadena tocada a mitad de corrida la anula; `correr-suite.sh` sólo lo avisa).

Las muertes del SUT que la suite no pidió (`die` de más respecto de los reinicios
registrados) se informan pero no invalidan: son un defecto del SUT, no del entorno.

Con `--consumo` se agrega la validez del uso del corpus: una corrida con RAG sin
ninguna llamada a `*consultar_corpus` en el stream de opencode no lo usó (regla
PROPUESTA en experimento-wallet/README.md, no decidida). Vale la cuenta del stream, no
la del `-rag.jsonl` (consumo.py). Salen tres campos: `valida_suite` (1–3), `valida_rag`
y `valida` = las dos; `motivos` sólo lista los de la suite y `motivos_rag` los otros.

Exit 0 si `valida`, 1 si no.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NIVELES = AQUI / "niveles"


def leer_lista(ruta: Path) -> list[str]:
    return [linea.strip() for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]


def evaluar(filas: dict[str, str], ats: list[str], white_box: set[str]) -> dict:
    motivos = []
    faltan = [a for a in ats if a not in filas]
    if faltan:
        motivos.append(f"{len(faltan)} AT-id(s) del alcance sin fila en el CSV: {faltan[:10]}")
    mal_wb = [a for a in ats if a in white_box and a in filas and filas[a] != "no_automatizado"]
    if mal_wb:
        motivos.append(f"white-box con otro resultado: {mal_wb[:10]}")
    no_concluyentes = [a for a in ats if a not in white_box and filas.get(a) not in (None, "pasa", "falla")]
    if no_concluyentes:
        motivos.append(f"{len(no_concluyentes)} AT-id(s) del alcance sin veredicto "
                       f"(skip/sin_test u otro): {no_concluyentes[:10]}")

    conteo = {"pasa": 0, "falla": 0, "no_automatizado": 0, "otro": 0}
    # Las épicas salen de los AT-ids del alcance del nivel (06–08 en `base`).
    por_epica = {e: {"pasa": 0, "falla": 0, "no_automatizado": 0}
                 for e in sorted({a.split("-")[1] for a in ats})}
    for a in ats:
        r = filas.get(a)
        clave = r if r in ("pasa", "falla", "no_automatizado") else "otro"
        conteo[clave] += 1
        epica = a.split("-")[1]
        if epica in por_epica and clave != "otro":
            por_epica[epica][clave] += 1
    decididos = conteo["pasa"] + conteo["falla"]
    return {
        "valida": not motivos,
        "motivos": motivos,
        "ats_evaluados": len(ats),
        "ats_white_box": len([a for a in ats if a in white_box]),
        **conteo,
        "tasa": round(conteo["pasa"] / decididos, 4) if decididos else None,
        "por_epica": por_epica,
    }


def revisar_eventos(eventos: Path, anvil: str, sut: str | None, reinicios: Path | None) -> dict:
    lineas = eventos.read_text(encoding="utf-8", errors="replace").splitlines() if eventos.is_file() else None
    if lineas is None:
        return {"eventos_leidos": False, "eventos_anvil": None, "die_sut": None, "reinicios_pedidos": None}
    del_anvil = [l for l in lineas if f" {anvil} " in l]
    die_sut = sum(1 for l in lineas if sut and f" {sut} die " in l)
    pedidos = None
    if reinicios is not None and reinicios.is_file():
        pedidos = sum(1 for l in reinicios.read_text(encoding="utf-8").splitlines() if "\tantes\t" in l)
    return {"eventos_leidos": True, "eventos_anvil": del_anvil, "die_sut": die_sut if sut else None,
            "reinicios_pedidos": pedidos,
            "muertes_no_pedidas": (die_sut - pedidos) if sut and pedidos is not None else None}


def validez_rag(consumo: dict) -> tuple[bool | None, list[str]]:
    """(válida, motivos) del uso del corpus según consumo.json; None si no se sabe."""
    rag = consumo.get("rag") or {}
    if consumo.get("corpus") is None or rag.get("valida") is None:
        return None, ["consumo.json no dice la condición de corpus o la cuenta del stream"]
    motivos = []
    if rag["valida"] is False:
        motivos.append("corrida con RAG sin llamadas a *consultar_corpus en el stream")
    if rag.get("discrepancia"):
        motivos.append(f"el -rag.jsonl cuenta {rag.get('consultas_log')} consultas y el stream "
                       f"{rag.get('consultas_stream')}; vale el stream")
    if consumo.get("subagentes_lanzados"):
        motivos.append("hubo subagentes: sus consultas no están en el stream")
    return rag["valida"], motivos


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("resultados", type=Path)
    parser.add_argument("--nivel", default="base",
                        help="nivel del experimento: toma niveles/<nivel>/ats-*.txt (default: base)")
    parser.add_argument("--ats", type=Path, help="default: niveles/<nivel>/ats-evaluados.txt")
    parser.add_argument("--white-box", type=Path, help="default: niveles/<nivel>/ats-white-box.txt")
    parser.add_argument("--eventos", type=Path)
    parser.add_argument("--anvil")
    parser.add_argument("--sut")
    parser.add_argument("--reinicios", type=Path)
    parser.add_argument("--consumo", type=Path, help="consumo.json de la corrida")
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()

    with args.resultados.open(encoding="utf-8") as archivo:
        filas = {f["at_id"]: f["resultado"] for f in csv.DictReader(archivo)}
    ats = args.ats or NIVELES / args.nivel / "ats-evaluados.txt"
    white_box = args.white_box or NIVELES / args.nivel / "ats-white-box.txt"
    if not ats.is_file():
        parser.error(f"no existe {ats}: el nivel {args.nivel!r} no tiene suite todavía")
    resultado = evaluar(filas, leer_lista(ats), set(leer_lista(white_box)))
    resultado["nivel"] = args.nivel
    if args.eventos:
        if not args.anvil:
            parser.error("--eventos requiere --anvil")
        ev = revisar_eventos(args.eventos, args.anvil, args.sut, args.reinicios)
        resultado["entorno"] = ev
        if not ev["eventos_leidos"]:
            resultado["motivos"].append(f"no se pudo leer {args.eventos}")
        elif ev["eventos_anvil"]:
            resultado["motivos"].append(f"{args.anvil} tuvo eventos durante la suite: {ev['eventos_anvil'][:3]}")
        resultado["valida"] = not resultado["motivos"]
    resultado["valida_suite"] = resultado["valida"]
    resultado["valida_rag"], resultado["motivos_rag"] = None, []
    if args.consumo:
        resultado["valida_rag"], resultado["motivos_rag"] = validez_rag(
            json.loads(args.consumo.read_text(encoding="utf-8")))
        resultado["valida"] = resultado["valida_suite"] and resultado["valida_rag"] is not False
    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    sys.stdout.write(texto)
    return 0 if resultado["valida"] else 1


if __name__ == "__main__":
    sys.exit(main())
