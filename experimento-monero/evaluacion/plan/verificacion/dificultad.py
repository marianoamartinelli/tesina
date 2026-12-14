#!/usr/bin/env python3
"""Algoritmo de dificultad de Monero (bloques v2 en adelante) y su verificación contra los
encabezados de un monerod.

El algoritmo está escrito desde la documentación del corpus (Zero to Monero §7.2, libro de
Cuprate «Difficulty») y se da por verificado si reproduce la dificultad de cada bloque que
informa monerod. Las variantes (`VARIANTES`) cambian una constante o un paso a la vez:
si una variante también reprodujera todo, los datos no alcanzarían para fijar ese paso.

    dificultad.py --rpc URL --desde H --hasta H [--csv RUTA] [--json RUTA]
    dificultad.py --csv-entrada RUTA [--json RUTA]

Con `--rpc`, baja los encabezados [desde − 735, hasta] con get_block_headers_range (el
RPC restringido también lo sirve, de a 1000 por pedido) y, con `--csv`, los guarda
(altura, timestamp, dificultad, dificultad acumulada). Con `--csv-entrada` verifica
desde un CSV guardado. Sale con código 1 si la variante `monero` no reproduce todo.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.request
from pathlib import Path

OBJETIVO, VENTANA, CORTE, RETRASO = 120, 720, 60, 15

# nombre: (objetivo, ventana, corte, retraso, ordenar, excluir_genesis, redondeo_arriba)
VARIANTES = {
    "monero": (120, 720, 60, 15, True, True, True),
    "objetivo_60": (60, 720, 60, 15, True, True, True),
    "objetivo_240": (240, 720, 60, 15, True, True, True),
    "ventana_735_sin_retraso": (120, 735, 60, 0, True, True, True),
    "sin_retraso": (120, 720, 60, 0, True, True, True),
    "retraso_10": (120, 720, 60, 10, True, True, True),
    "sin_corte": (120, 720, 0, 15, True, True, True),
    "corte_30": (120, 720, 30, 15, True, True, True),
    "sin_ordenar_timestamps": (120, 720, 60, 15, False, True, True),
    "con_genesis": (120, 720, 60, 15, True, False, True),
    "redondeo_abajo": (120, 720, 60, 15, True, True, False),
}


def siguiente(timestamps: list[int], acumuladas: list[int], objetivo: int = OBJETIVO,
              ventana: int = VENTANA, corte: int = CORTE, ordenar: bool = True,
              redondeo_arriba: bool = True) -> int:
    """Dificultad del bloque siguiente a partir de los timestamps y las dificultades
    acumuladas de los bloques anteriores (del más viejo al más nuevo), ya sin los
    `retraso` más recientes."""
    ts = list(timestamps[:ventana])
    cd = list(acumuladas[:ventana])
    n = len(ts)
    if n <= 1:
        return 1
    if ordenar:
        ts.sort()
    util = ventana - 2 * corte
    if n <= util:
        ini, fin = 0, n
    else:
        ini = (n - util + 1) // 2
        fin = ini + util
    lapso = ts[fin - 1] - ts[ini]
    if lapso <= 0:
        lapso = 1
    trabajo = cd[fin - 1] - cd[ini]
    if redondeo_arriba:
        return (trabajo * objetivo + lapso - 1) // lapso
    return trabajo * objetivo // lapso


def dificultad_de_altura(h: int, ts: dict[int, int], cd: dict[int, int],
                         variante: str = "monero") -> int:
    """Dificultad del bloque de altura `h` con los datos de las alturas < h."""
    objetivo, ventana, corte, retraso, ordenar, excluir_genesis, arriba = VARIANTES[variante]
    total = ventana + retraso
    desde = h - min(h, total)
    if desde == 0 and excluir_genesis:
        desde = 1
    alturas = range(desde, h)
    # los `retraso` más recientes quedan afuera: se toma el prefijo de largo `ventana`
    t = [ts[a] for a in alturas][:ventana]
    c = [cd[a] for a in alturas][:ventana]
    return siguiente(t, c, objetivo, ventana, corte, ordenar, arriba)


# ---------------------------------------------------------------- datos

def _entero(h: dict, ancho: str, angosto: str) -> int:
    v = h.get(ancho)
    if isinstance(v, str) and v:
        return int(v, 16) if v.startswith("0x") else int(v)
    return int(h[angosto])


def bajar(rpc: str, desde: int, hasta: int) -> list[dict]:
    filas = []
    for a in range(desde, hasta + 1, 1000):
        b = min(hasta, a + 999)
        cuerpo = {"jsonrpc": "2.0", "id": "0", "method": "get_block_headers_range",
                  "params": {"start_height": a, "end_height": b}}
        pedido = urllib.request.Request(rpc.rstrip("/") + "/json_rpc",
                                        data=json.dumps(cuerpo).encode(),
                                        headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=120) as r:
            res = json.loads(r.read())["result"]
        for h in res["headers"]:
            filas.append({"altura": h["height"], "timestamp": h["timestamp"],
                          "dificultad": _entero(h, "wide_difficulty", "difficulty"),
                          "acumulada": _entero(h, "wide_cumulative_difficulty",
                                               "cumulative_difficulty")})
    return filas


def leer_csv(ruta: Path) -> list[dict]:
    with open(ruta, newline="") as f:
        return [{k: int(v) for k, v in fila.items()} for fila in csv.DictReader(f)]


def escribir_csv(filas: list[dict], ruta: Path) -> None:
    with open(ruta, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["altura", "timestamp", "dificultad", "acumulada"])
        w.writeheader()
        w.writerows(filas)


def verificar(filas: list[dict], desde: int | None = None) -> dict:
    """Para cada variante, alturas en las que la dificultad calculada difiere de la de
    monerod. Sólo se evalúan alturas con todos sus anteriores necesarios en `filas`."""
    ts = {f["altura"]: f["timestamp"] for f in filas}
    cd = {f["altura"]: f["acumulada"] for f in filas}
    dif = {f["altura"]: f["dificultad"] for f in filas}
    primera = min(ts)
    evaluables = [h for h in sorted(dif) if h >= 1 and (primera == 0 or h - 735 >= primera)
                  and (desde is None or h >= desde)]
    res: dict = {"alturas": [evaluables[0], evaluables[-1]] if evaluables else None,
                 "evaluadas": len(evaluables),
                 "dificultad_min_max": [min(dif[h] for h in evaluables),
                                        max(dif[h] for h in evaluables)] if evaluables else None,
                 "variantes": {}}
    res["acumulada_distinta_de_anterior_mas_dificultad"] = sum(
        1 for h in evaluables if h - 1 in cd and cd[h] != cd[h - 1] + dif[h])
    for v in VARIANTES:
        malas = [h for h in evaluables if dificultad_de_altura(h, ts, cd, v) != dif[h]]
        res["variantes"][v] = {"no_coinciden": len(malas), "primeras": malas[:5]}
    return res


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rpc")
    p.add_argument("--desde", type=int)
    p.add_argument("--hasta", type=int)
    p.add_argument("--csv", type=Path, help="guardar los encabezados bajados")
    p.add_argument("--csv-entrada", type=Path)
    p.add_argument("--json", type=Path, help="guardar el resultado")
    a = p.parse_args(argv)
    if a.csv_entrada:
        filas = leer_csv(a.csv_entrada)
        desde = a.desde
    else:
        if not (a.rpc and a.desde is not None and a.hasta is not None):
            p.error("--rpc, --desde y --hasta, o --csv-entrada")
        filas = bajar(a.rpc, max(0, a.desde - 735), a.hasta)
        desde = a.desde
        if a.csv:
            escribir_csv(filas, a.csv)
    res = verificar(filas, desde)
    texto = json.dumps(res, indent=1)
    print(texto)
    if a.json:
        a.json.write_text(texto + "\n")
    return 0 if res["evaluadas"] and res["variantes"]["monero"]["no_coinciden"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
