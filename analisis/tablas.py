#!/usr/bin/env python3
"""Regenera desde los archivos primarios las tablas de resultados de una corrida y los
fragmentos YAML de cierre (§5 y §6 del manifest). Ninguna cifra se tipea a mano.

De dónde sale cada número
-------------------------
- Black-box: `resultados-at[-<celda>].csv`, columna `resultado`.
- White-box: `no-automatizables/veredicto-final.yaml`, campo `veredicto` de `resultados`.
- Rol revisor: `rol-revisor/veredicto-final/resultados-rubrica-revisor.csv` (36 criterios)
  y `censo-revision.csv` (tamaño del censo).
- Rúbricas web/mobile: `rubrica-<k>/veredicto-final/resultados-rubricas-<k>.csv`, contadas
  sobre el **alcance agéntico** (ADR-031 D3): las filas de la rúbrica
  (`evaluacion/rubricas/epica-1<k>-*.md`) menos las que verifica otro instrumento
  (`suite-web/filas.yaml` en web; `suite-mobile/filas.yaml` y
  `rubricas/filas-white-box-mobile.yaml` en mobile), y
  además por `--alcance-web` / `--alcance-mobile` si se pasan. Las corridas anteriores a
  ADR-031 tienen esas filas en el CSV y quedan fuera del conteo; sus `metricas.md` no se
  regeneran.
- `suite-web`: `suite-web/resultados-at-web[-<celda>].csv` (16 filas, `pasa`/`falla`);
  fuente ausente = «sin corrida», no 0. `suite-mobile`:
  `suite-mobile/resultados-at-mobile[-<celda>].csv` (15 filas); ídem. White-box mobile:
  los items `AT-11-*` de `no-automatizables/veredicto-final.yaml` (3 desde la rúbrica
  white-box v1.4; 18 en `piloto-02`); ausentes = «sin corrida».
  La tasa combinada de la épica es `(PASA + pasa) / ((PASA + FALLA) + (pasa + falla))`
  sumando todas sus fuentes (épica 10: dos; épica 11: tres).
- Alucinaciones: `alucinaciones/veredicto-final/alucinaciones.csv`; hechos = `id` distintos
  entre las filas `veredicto == ALUCINACION`, ocurrencias = esas filas. Candidatos: bloques
  `K-NNN` de `candidatos.txt` si existe, si no el campo `candidatos` del evento `inicio` de
  `pasada-1.jsonl` o de `veredicto-final.jsonl`.
- Métricas estáticas: `metricas-estaticas[-<celda>].csv`, columna `loc_efectivas`.
- Consultas al corpus: eventos `tipo == "consulta_rag"` de los `*-rag.jsonl` de `--logs`,
  agrupados por el campo `etapa` del evento.
- Concordancia (hasta `piloto-02`): `discrepantes: N de M` de `arbitraje.md` (fallback: campo
  `discrepancias` del evento `inicio` de `arbitraje.jsonl`). Minutos de pared = `ts` del
  evento `fin` menos `ts` del `inicio` del JSONL; `trivial` si hay evento `arbitraje_trivial`.
- Pasada única (ADR-028): el instrumento tiene `veredicto-final*.jsonl` y ningún
  `pasada-1*.jsonl`. La tabla dice «una pasada (ADR-028)» en vez de discrepancias, con los
  minutos bajo «Pasada 1», y §6 lleva una sola entrada `pasada_unica`.
- §5 (etapas): JSONL de etapa de `--logs`. Harness A: evento `evento_cli` con
  `tipo_cli == "result"`, **uno por `session_id`** (H-11: hay varios por sesión); tokens de
  `modelUsage`, sumados sobre los modelos y sobre las sesiones (pasos) de la etapa.
  Harness B: si existe `<logs>/sesiones-codex/` (rollouts, ADR-023), tokens y costo de
  **todos** los threads de la etapa —principal y subagentes— leídos de los rollouts; si no,
  suma de los `turn.completed` del `--json` (sólo thread principal). Criterio abajo.
- §6 (evaluador): por pasada (`pasada-N` o `veredicto-final`), las sesiones son
  `<pasada>-<sección>.jsonl` si existen (rúbricas por sección, ADR-027) o `<pasada>.jsonl`; minutos = suma de pared de las sesiones, tokens =
  suma del acumulado final de cada una (evento `end`), `costo_usd` = `total_cost_usd` del CLI
  (estimado con la tarifa nativa si falta o está incompleto) y `costo_lista_usd` = precio de
  lista de la API; todo eso lo calcula `evaluacion/runtime_evaluador.resumen_consumo`.

Criterios de lectura que no son obvios en los datos primarios
-------------------------------------------------------------
- Un JSONL de Grok puede contener **varias sesiones** (una pasada muerta por el tope del
  proveedor y su relanzamiento, H2-07). Se toma siempre la última: `inicio` más reciente y
  el `fin` posterior a él.
- Un JSONL de etapa emite varios `result` con la misma `session_id`. Cada uno trae un
  `usage` **de su segmento** (agente principal o un subagente) y un `modelUsage`
  **idéntico en todos**, que es el total de la sesión por modelo y del que sale
  `total_cost_usd`. De ahí los tres criterios:
    * `--tokens-a modelusage` (default): tokens = suma de `modelUsage` sobre los modelos.
      Es el total real de la sesión, consistente con el costo.
    * `--tokens-a usage-ultimo`: sólo el `usage` del último `result` de la sesión, que es
      el segmento del último subagente. **Subcuenta la sesión**: en pre-piloto-2a registra
      el 39 % de la entrada cacheada y el 11 % de la salida. Se conserva únicamente porque es el
      criterio con el que se publicó §5 de `runs/pre-piloto-2/manifest-a.yaml`, y hace
      falta para reproducir ese archivo tal como está.
    * `turnos`: `num_turns` **máximo** por sesión (criterio H-11), en los dos casos.
  `costo_usd` = un `total_cost_usd` por `session_id` (es acumulado de sesión; sumarlos
  todos triplicaría el costo). Verificado: la suma de `costUSD` por modelo de `modelUsage`
  coincide con `total_cost_usd` en las 9 sesiones de A (dif. máx. 7,1e-15 USD).
- Rollouts de B (`<logs>/sesiones-codex/**/rollout-*.jsonl`, uno por thread). **Una sola
  fuente por thread: el rollout.** Se elige sobre el `--json` porque los subagentes no
  aparecen en el `--json` (H2-01), porque el rollout trae `token_count` por request —la
  granularidad a la que OpenAI decide el tramo largo— y porque una invocación cortada sin
  `turn.completed` (SIGKILL, rate limit) deja rollout igual. El `--json` queda como cruce:
  por cada `turn.completed`, el último `total_token_usage` del rollout del principal debe
  coincidir con su `usage`; `cruce_json` dice si coincide (en piloto-02b, exacto en 3/3).
    * Principal = `thread_id` del `thread.started` del `--json`; hijos = rollouts cuyo
      `parent_thread_id` (primer `session_meta` del archivo; el segundo es copia del padre)
      remonta a ese principal.
    * Tokens por request = **delta de `total_token_usage`** entre `token_count` consecutivos,
      no `last_token_usage`: el CLI repite un mismo request en varios `token_count` y la suma
      de `last_token_usage` sobrecuenta (~0,8 % en piloto-02b); la de deltas cierra exacto con
      el último total. `output_tokens` ya incluye el razonamiento, así que el costo cobra
      `salida` sola.
    * `costo_usd` = `nucleo.costo_estimado_usd` por request, acumulado, tramo largo decidido
      por request (`es_agregado=False`); `requests_tramo_largo` cuenta los que lo cruzaron.
  Sin rollouts, `costo_usd` sale de cada `turn.completed` con `es_agregado=True` (sin tramo
  largo) y cubre sólo el thread principal; el comentario de `costo_total_usd` lo dice.
- Redondeo de minutos: `round(segundos / 60, 1)`, el redondeo a un decimal de Python sobre
  el flotante. Es el criterio con el que se publicaron los manifests: el único empate exacto
  de la pre-piloto-2 (rúbrica web, pasada 2 de A: 1 089 s = 18,15 min) queda en 18,1.

Uso
---
    .venv/bin/python analisis/tablas.py --run runs/pre-piloto-2 --celda a \\
        --logs ~/Desktop/projects/tesina-runs/pre-piloto-2a/logs \\
        [--evaluacion runs/pre-piloto-2/evaluacion/a] \\
        [--alcance-web evaluacion/pre-piloto/ats-web.txt] \\
        [--alcance-mobile evaluacion/pre-piloto/ats-mobile.txt] \\
        [--formato md|yaml|json] [--tokens-a modelusage|usage-ultimo]
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import json
import os
import re
import sys
from collections import Counter, OrderedDict

import yaml

_RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(_RAIZ, "evaluacion"))
sys.path.insert(0, os.path.join(_RAIZ, "pipeline"))
import runtime_evaluador as rt  # noqa: E402
from comun.nucleo import PRECIOS_USD_POR_MTOK, costo_estimado_usd  # noqa: E402

INSTRUMENTOS = ["no-automatizables", "rol-revisor", "alucinaciones", "rubrica-web", "rubrica-mobile"]

# Universo de cada rúbrica y filas que verifica otro instrumento (ADR-031).
RUBRICAS_MD = {
    "web": os.path.join(_RAIZ, "evaluacion", "rubricas", "epica-10-web.md"),
    "mobile": os.path.join(_RAIZ, "evaluacion", "rubricas", "epica-11-mobile.md"),
}
FILAS_SUITE = {
    "web": os.path.join(_RAIZ, "evaluacion", "suite-web", "filas.yaml"),
    "mobile": os.path.join(_RAIZ, "evaluacion", "suite-mobile", "filas.yaml"),
}
FILAS_WHITE_BOX_MOBILE = os.path.join(_RAIZ, "evaluacion", "rubricas", "filas-white-box-mobile.yaml")
FILAS_EXCLUIDAS = {
    "web": [FILAS_SUITE["web"]],
    "mobile": [FILAS_SUITE["mobile"], FILAS_WHITE_BOX_MOBILE],
}
_PATRON_FILA = re.compile(r"^\| (AT-[0-9A-Za-z-]+) \|", re.M)

ALIAS_DIR = {
    "no-automatizables": ["no-automatizables"],
    "rol-revisor": ["rol-revisor", "rubricas/rol-revisor", "rubricas/revisor"],
    "alucinaciones": ["alucinaciones"],
    "rubrica-web": ["rubrica-web", "rubricas/web"],
    "rubrica-mobile": ["rubrica-mobile", "rubricas/mobile"],
}

ETIQUETA = {
    "no-automatizables": "white-box",
    "rol-revisor": "rol revisor",
    "alucinaciones": "alucinaciones",
    "rubrica-web": "rúbrica web",
    "rubrica-mobile": "rúbrica mobile",
}


# --- utilidades ------------------------------------------------------------------


def mil(n):
    """Entero con espacio como separador de miles, igual que en hallazgos.md."""
    if n is None:
        return "—"
    s = str(abs(int(n)))
    partes = []
    while len(s) > 3:
        partes.insert(0, s[-3:])
        s = s[:-3]
    partes.insert(0, s)
    return ("-" if n < 0 else "") + " ".join(partes)


def redondear(x, decimales=1):
    return None if x is None else round(x, decimales)


def leer_jsonl(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def ts(evento):
    return dt.datetime.strptime(evento["ts"], "%Y-%m-%dT%H:%M:%S%z")


def iso(momento):
    return momento.isoformat()


def resolver_archivo(directorio, base, celda):
    for nombre in (f"{base}-{celda}.csv", f"{base}.csv"):
        ruta = os.path.join(directorio, nombre)
        if os.path.exists(ruta):
            return ruta
    return None


def resolver_instrumento(dir_evaluacion, dir_run, instrumento):
    for raiz in (dir_evaluacion, dir_run):
        if not raiz:
            continue
        for alias in ALIAS_DIR[instrumento]:
            ruta = os.path.join(raiz, alias)
            if os.path.isdir(ruta):
                return ruta
    return None


def filas_csv(ruta):
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cargar_alcance(ruta):
    if not ruta:
        return None
    with open(ruta, encoding="utf-8") as f:
        return {l.strip() for l in f if l.strip()}


def filas_rubrica(plataforma):
    with open(RUBRICAS_MD[plataforma], encoding="utf-8") as f:
        return _PATRON_FILA.findall(f.read())


def filas_de(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [x["at_id"] for x in yaml.safe_load(f)]


def filas_excluidas(plataforma):
    """Filas de la rúbrica que verifica otro instrumento (unión de sus archivos)."""
    salida = []
    for ruta in FILAS_EXCLUIDAS[plataforma]:
        salida += filas_de(ruta)
    return salida


def alcance_agentico(plataforma):
    excluidas = set(filas_excluidas(plataforma))
    return [a for a in filas_rubrica(plataforma) if a not in excluidas]


# --- sesiones de Grok (evaluador) ------------------------------------------------


def ultima_sesion(eventos):
    """(inicio, fin) de la última sesión del JSONL; None si no cerró."""
    idx_inicio = [i for i, e in enumerate(eventos) if e.get("tipo") == "inicio"]
    if not idx_inicio:
        return None, None
    i0 = idx_inicio[-1]
    fines = [e for e in eventos[i0:] if e.get("tipo") == "fin"]
    return eventos[i0], (fines[-1] if fines else None)


def sesiones_de(dir_instrumento, etiqueta):
    """JSONL de las sesiones de una pasada (`pasada-N` o `veredicto-final`) o del arbitraje,
    cronológicos.

    Con rúbricas por sección (ADR-027) hay un `pasada-N-<sección>.jsonl` por sesión y un
    `pasada-N.jsonl` de resumen sin eventos del CLI; si no, el único es `pasada-N.jsonl`."""
    por_seccion = sorted(glob.glob(os.path.join(dir_instrumento, f"{etiqueta}-*.jsonl")))
    por_seccion = [r for r in por_seccion if not r.endswith(".stderr.txt")]
    if por_seccion:
        return por_seccion
    unico = os.path.join(dir_instrumento, f"{etiqueta}.jsonl")
    return [unico] if os.path.exists(unico) else []


def minutos_jsonl(ruta):
    if not os.path.exists(ruta):
        return None
    eventos = leer_jsonl(ruta)
    ini, fin = ultima_sesion(eventos)
    if ini is None or fin is None:
        return None
    return redondear((ts(fin) - ts(ini)).total_seconds() / 60)


def minutos_sesiones(rutas):
    """Suma de pared de las sesiones; None si ninguna cerró."""
    mins = [minutos_jsonl(r) for r in rutas]
    mins = [m for m in mins if m is not None]
    return redondear(sum(mins)) if mins else None


def consumo_sesiones(rutas):
    """Tokens, requests y costo de una pasada, sumados sobre sus sesiones."""
    resumenes = [rt.resumen_consumo(leer_jsonl(r)) for r in rutas]
    resumenes = [r for r in resumenes if r]
    if not resumenes:
        return None
    total = {"entrada": 0, "entrada_cacheada": 0, "salida": 0}
    for r in resumenes:
        for k in total:
            total[k] += r["tokens"][k]
    salida = OrderedDict([("sesiones", len(resumenes)), ("tokens", total),
                          ("costo_usd", round(sum(r["costo_usd"] for r in resumenes), 2)),
                          ("costo_lista_usd", round(sum(r["costo_lista_usd"] for r in resumenes), 2))])
    if any(r["costo_estimado"] for r in resumenes):
        salida["costo_estimado"] = True
    return salida


def pasada_unica(dir_instrumento):
    """Instrumento corrido en una sola pasada (ADR-028): JSONL `veredicto-final*` sin `pasada-1*`."""
    return bool(sesiones_de(dir_instrumento, "veredicto-final")) and not sesiones_de(dir_instrumento, "pasada-1")


def es_trivial(ruta):
    if not os.path.exists(ruta):
        return False
    return any(e.get("tipo") == "arbitraje_trivial" for e in leer_jsonl(ruta))


def discrepancias(dir_instrumento):
    md = os.path.join(dir_instrumento, "arbitraje.md")
    if os.path.exists(md):
        with open(md, encoding="utf-8") as f:
            m = re.search(r"discrepantes:\s*(\d+)\s+de\s+(\d+)", f.read())
        if m:
            return int(m.group(1)), int(m.group(2))
    jsonl = os.path.join(dir_instrumento, "arbitraje.jsonl")
    if os.path.exists(jsonl):
        ini, _ = ultima_sesion(leer_jsonl(jsonl))
        if ini and ini.get("discrepancias") is not None:
            return int(ini["discrepancias"]), None
    return None, None


# --- instrumentos ----------------------------------------------------------------


def conteo_blackbox(ruta):
    c = Counter(f["resultado"] for f in filas_csv(ruta))
    return {
        "pasa": c.get("pasa", 0),
        "falla": c.get("falla", 0),
        "skip": c.get("skip", 0),
        "no_automatizado": c.get("no_automatizado", 0),
        "sin_test": c.get("sin_test", 0),
    }


def _conteo_veredictos(items):
    c = Counter(x["veredicto"] for x in items)
    return {"PASA": c.get("PASA", 0), "FALLA": c.get("FALLA", 0),
            "NO_EVALUABLE": c.get("NO_EVALUABLE", 0), "filas": len(items)}


def conteo_whitebox(dir_instrumento):
    """Backend (fila `no_automatizado`) y, aparte, los items `AT-11-*` de la épica 11
    (ADR-031); `mobile` es None si el YAML no los trae (corridas anteriores a ADR-031)."""
    ruta = os.path.join(dir_instrumento, "veredicto-final.yaml")
    if not os.path.exists(ruta):
        ruta = os.path.join(dir_instrumento, "veredicto-final", "resultados.yaml")
    with open(ruta, encoding="utf-8") as f:
        datos = yaml.safe_load(f)
    items = datos["resultados"]
    mobile = [x for x in items if str(x["at_id"]).startswith("AT-11-")]
    salida = _conteo_veredictos([x for x in items if not str(x["at_id"]).startswith("AT-11-")])
    salida["mobile"] = _conteo_veredictos(mobile) if mobile else None
    return salida


def conteo_revisor(dir_instrumento):
    final = os.path.join(dir_instrumento, "veredicto-final")
    c = Counter(f["resultado"] for f in filas_csv(os.path.join(final, "resultados-rubrica-revisor.csv")))
    censo = len(filas_csv(os.path.join(final, "censo-revision.csv")))
    return {"PASA": c.get("PASA", 0), "FALLA": c.get("FALLA", 0), "censo": censo}


def conteo_rubrica(dir_instrumento, plataforma, alcance):
    """Conteo sobre el alcance agéntico de la rúbrica (ADR-031 D3), intersecado con
    `alcance` si se pasa."""
    ruta = os.path.join(dir_instrumento, "veredicto-final", f"resultados-rubricas-{plataforma}.csv")
    agentico = alcance_agentico(plataforma)
    filas = [f for f in filas_csv(ruta) if f["at_id"] in set(agentico)]
    if alcance:
        filas = [f for f in filas if f["at_id"] in alcance]
    c = Counter(f["resultado"] for f in filas)
    return {
        "PASA": c.get("PASA", 0),
        "FALLA": c.get("FALLA", 0),
        "NO_EVALUABLE": c.get("NO_EVALUABLE", 0),
        "filas": len(filas),
        "universo": len(agentico),
        "universo_epica": len(filas_rubrica(plataforma)),
    }


def _conteo_suite(dir_run, celda, carpeta, base, plataforma):
    ruta = resolver_archivo(os.path.join(dir_run, carpeta), base, celda)
    if not ruta:
        return None
    filas = filas_csv(ruta)
    c = Counter(f["resultado"] for f in filas)
    return {"pasa": c.get("pasa", 0), "falla": c.get("falla", 0), "skip": c.get("skip", 0),
            "sin_test": c.get("sin_test", 0), "filas": len(filas),
            "universo": len(filas_de(FILAS_SUITE[plataforma]))}


def conteo_suite_web(dir_run, celda):
    """`runs/<id>/suite-web/resultados-at-web[-<celda>].csv` (ADR-031); None si no se corrió."""
    return _conteo_suite(dir_run, celda, "suite-web", "resultados-at-web", "web")


def conteo_suite_mobile(dir_run, celda):
    """`runs/<id>/suite-mobile/resultados-at-mobile[-<celda>].csv` (ADR-031 D2); None si no se corrió."""
    return _conteo_suite(dir_run, celda, "suite-mobile", "resultados-at-mobile", "mobile")


def tasa_combinada(rubrica, *fuentes):
    """`(PASA + pasa) / ((PASA + FALLA) + (pasa + falla))` de una épica con varias fuentes.
    Cada fuente es `(conteo, clave_pasa, clave_falla)`; si falta alguna, no hay tasa."""
    if not rubrica or any(f[0] is None for f in fuentes):
        return None
    num = rubrica["PASA"] + sum(f[0][f[1]] for f in fuentes)
    den = rubrica["PASA"] + rubrica["FALLA"] + sum(f[0][f[1]] + f[0][f[2]] for f in fuentes)
    return {"numerador": num, "denominador": den, "tasa": round(num / den, 4) if den else None}


def conteo_alucinaciones(dir_instrumento):
    filas = filas_csv(os.path.join(dir_instrumento, "veredicto-final", "alucinaciones.csv"))
    positivas = [f for f in filas if f.get("veredicto") == "ALUCINACION"]
    hechos = {f.get("id") or f.get("candidato") for f in positivas}

    candidatos = None
    txt = os.path.join(dir_instrumento, "candidatos.txt")
    if os.path.exists(txt):
        with open(txt, encoding="utf-8") as f:
            candidatos = len(re.findall(r"^K-\d+", f.read(), flags=re.M))
    for nombre in ("pasada-1.jsonl", "veredicto-final.jsonl"):
        if candidatos is not None:
            break
        ruta = os.path.join(dir_instrumento, nombre)
        if os.path.exists(ruta):
            ini, _ = ultima_sesion(leer_jsonl(ruta))
            if ini:
                candidatos = ini.get("candidatos")
    return {"hechos": len(hechos), "ocurrencias": len(positivas), "candidatos": candidatos}


def loc_por_componente(ruta):
    return OrderedDict((f["componente"], int(f["loc_efectivas"])) for f in filas_csv(ruta))


# --- logs de etapa (§5) ----------------------------------------------------------


def agrupar_logs(dir_logs):
    """{etapa: [rutas de JSONL de etapa]} y {etapa: [rutas de *-rag.jsonl]}, cronológicos."""
    etapas, rag = OrderedDict(), OrderedDict()
    orden = {}
    for ruta in sorted(glob.glob(os.path.join(dir_logs, "*.jsonl"))):
        if ruta.endswith("-rag.jsonl"):
            eventos = leer_jsonl(ruta)
            etapa = eventos[0].get("etapa") if eventos else None
            if etapa is None:
                etapa = os.path.basename(ruta).split("-")[-3]
            rag.setdefault(etapa, []).append(ruta)
            continue
        eventos = leer_jsonl(ruta)
        ini = next((e for e in eventos if e.get("tipo") == "inicio"), None)
        if ini is None:
            continue
        etapa = ini.get("etapa")
        etapas.setdefault(etapa, []).append(ruta)
        orden.setdefault(etapa, ts(ini))
    ordenadas = OrderedDict(sorted(etapas.items(), key=lambda kv: orden[kv[0]]))
    return ordenadas, rag


def consultas_rag(rutas):
    total = 0
    for ruta in rutas:
        total += sum(1 for e in leer_jsonl(ruta) if e.get("tipo") == "consulta_rag")
    return total


CAMPOS_MODEL_USAGE = {
    "entrada": "inputTokens",
    "entrada_cacheada": "cacheReadInputTokens",
    "cache_escrita": "cacheCreationInputTokens",
    "salida": "outputTokens",
}

CAMPOS_USAGE = {
    "entrada": "input_tokens",
    "entrada_cacheada": "cache_read_input_tokens",
    "cache_escrita": "cache_creation_input_tokens",
    "salida": "output_tokens",
}


def etapa_a(rutas, criterio="modelusage"):
    """Harness A: un `result` por session_id (H-11).

    `modelusage` (default): tokens de `modelUsage`, sumados sobre los modelos. Es el total
    de la sesión, idéntico en los varios `result` de una misma `session_id`, y es del que
    sale `total_cost_usd`. `usage-ultimo`: sólo el `usage` del último `result` (ver docstring).
    """
    ultimo, model_usage, turnos, costo = (OrderedDict() for _ in range(4))
    cortes = 0
    for ruta in rutas:
        for e in leer_jsonl(ruta):
            if e.get("tipo") == "corte":
                cortes += 1
            if e.get("tipo") != "evento_cli" or e.get("tipo_cli") != "result":
                continue
            pl = e.get("payload", {})
            sid = pl.get("session_id")
            ultimo[sid] = pl.get("usage", {})
            model_usage[sid] = pl.get("modelUsage", {})
            turnos[sid] = max(turnos.get(sid, 0), pl.get("num_turns", 0))
            costo[sid] = pl.get("total_cost_usd", 0.0)

    tok = {k: 0 for k in CAMPOS_MODEL_USAGE}
    modelos = OrderedDict()
    for mu in model_usage.values():
        for modelo, u in mu.items():
            acum = modelos.setdefault(modelo, {k: 0 for k in CAMPOS_MODEL_USAGE})
            for destino, origen in CAMPOS_MODEL_USAGE.items():
                acum[destino] += u.get(origen, 0)
    if criterio == "modelusage":
        for acum in modelos.values():
            for k in tok:
                tok[k] += acum[k]
    else:
        for u in ultimo.values():
            for destino, origen in CAMPOS_USAGE.items():
                tok[destino] += u.get(origen, 0)
    tok["turnos"] = " + ".join(str(t) for t in turnos.values())
    return tok, round(sum(costo.values()), 2), cortes, modelos


CAMPOS_ROLLOUT = {
    "entrada": "input_tokens",
    "entrada_cacheada": "cached_input_tokens",
    "salida": "output_tokens",
    "razonamiento": "reasoning_output_tokens",
}


def leer_rollout(ruta):
    """Un thread de Codex leído de su rollout: id, padre, modelo, tokens por request y total."""
    eventos = leer_jsonl(ruta)
    meta = next((e["payload"] for e in eventos if e.get("type") == "session_meta"), {})
    modelo = next((e["payload"].get("model") for e in eventos if e.get("type") == "turn_context"), None)
    requests, prev = [], {}
    for e in eventos:
        p = e.get("payload") or {}
        if e.get("type") != "event_msg" or p.get("type") != "token_count" or not p.get("info"):
            continue
        total = p["info"]["total_token_usage"]
        delta = {k: total.get(campo, 0) - prev.get(campo, 0) for k, campo in CAMPOS_ROLLOUT.items()}
        if any(v < 0 for v in delta.values()):
            sys.exit(f"total_token_usage decrece en {ruta}: el criterio de deltas no aplica")
        prev = total
        if any(delta.values()):      # todo cero = el mismo request reportado de nuevo
            requests.append(delta)
    return {
        "id": meta.get("id"),
        "padre": meta.get("parent_thread_id"),
        "modelo": modelo,
        "requests": requests,
        "total": {k: prev.get(campo, 0) for k, campo in CAMPOS_ROLLOUT.items()},
    }


def leer_rollouts(dir_logs):
    """{id de thread: rollout} de `<logs>/sesiones-codex/`; vacío si no hay rollouts."""
    patron = os.path.join(dir_logs, "sesiones-codex", "**", "rollout-*.jsonl")
    threads = {}
    for ruta in sorted(glob.glob(patron, recursive=True)):
        r = leer_rollout(ruta)
        threads[r["id"]] = r
    return threads


def raiz_de(thread_id, threads):
    while threads.get(thread_id, {}).get("padre"):
        thread_id = threads[thread_id]["padre"]
    return thread_id


def costo_thread(r):
    """(costo acumulado por request, requests en tramo largo, motivo si no hay precio)."""
    umbral = (PRECIOS_USD_POR_MTOK.get(r["modelo"]) or {}).get("umbral_tramo_largo") \
        if isinstance(PRECIOS_USD_POR_MTOK.get(r["modelo"]), dict) else None
    costo, largos = 0.0, 0
    for q in r["requests"]:
        c, motivo = costo_estimado_usd(r["modelo"], q["entrada"], q["salida"], q["entrada_cacheada"])
        if c is None:
            return None, 0, motivo
        costo += c
        if umbral is not None and q["entrada"] > umbral:
            largos += 1
    return costo, largos, None


def etapa_b(rutas, threads, modelo):
    """Harness B. Con rollouts (`threads`): todos los threads de la etapa, leídos de los
    rollouts (criterio en el docstring del módulo). Sin rollouts: suma de los `turn.completed`
    del `--json`, sólo thread principal (H2-01), costo por turno con `es_agregado=True`.

    Devuelve `(tokens, costo, cortes, modelos, extra)`; `extra` trae `tokens_subagentes`,
    `requests_tramo_largo`, `cruce_json` y `fuente_tokens`."""
    tok = {"entrada": 0, "entrada_cacheada": 0, "salida": 0, "razonamiento": 0, "turnos": 0}
    cortes = 0
    principales, completados = [], OrderedDict()
    for ruta in rutas:
        actual = None
        for e in leer_jsonl(ruta):
            if e.get("tipo") == "corte":
                cortes += 1
            if e.get("tipo") != "evento_cli":
                continue
            pl = e.get("payload", {})
            if e.get("tipo_cli") == "thread.started":
                actual = pl.get("thread_id")
                principales.append(actual)
            elif e.get("tipo_cli") == "turn.completed":
                tok["turnos"] += 1
                completados[actual] = pl.get("usage", {})

    if not threads:
        costo, motivo = 0.0, None
        for u in completados.values():
            for k, campo in CAMPOS_ROLLOUT.items():
                tok[k] += u.get(campo, 0)
            c, m = costo_estimado_usd(modelo, u.get("input_tokens", 0), u.get("output_tokens", 0),
                                      u.get("cached_input_tokens", 0), es_agregado=True)
            if c is None:
                costo, motivo = None, m
            elif costo is not None:
                costo += c
        extra = {"tokens_subagentes": None, "requests_tramo_largo": None,
                 "cruce_json": None, "fuente_tokens": "json", "motivo_costo": motivo}
        return tok, (None if costo is None else round(costo, 2)), cortes, None, extra

    ids = [t for t in principales if t in threads]
    sin_rollout = [t for t in principales if t not in threads]
    if sin_rollout:
        sys.exit(f"invocaciones sin rollout en sesiones-codex/: {sin_rollout}")
    hijos = [r for r in threads.values() if r["padre"] and raiz_de(r["id"], threads) in set(ids)]
    sub = {k: 0 for k in CAMPOS_ROLLOUT}
    for r in hijos:
        for k in sub:
            sub[k] += r["total"][k]
    for t in ids:
        for k in CAMPOS_ROLLOUT:
            tok[k] += threads[t]["total"][k]

    costo, largos, motivo = 0.0, 0, None
    for r in [threads[t] for t in ids] + hijos:
        c, n, m = costo_thread(r)
        if c is None:
            costo, motivo = None, m
            break
        costo += c
        largos += n

    difieren = [t for t, u in completados.items()
                if any(threads[t]["total"][k] != u.get(campo, 0) for k, campo in CAMPOS_ROLLOUT.items())]
    cruce = (f"coincide en {len(completados)}/{len(completados)} turn.completed" if not difieren
             else f"difiere en {len(difieren)}/{len(completados)} turn.completed: {difieren}")
    extra = {
        "tokens_subagentes": OrderedDict([("threads", len(hijos))] + list(sub.items())),
        "requests_tramo_largo": largos,
        "cruce_json": cruce,
        "fuente_tokens": "rollouts",
        "motivo_costo": motivo,
    }
    return tok, (None if costo is None else round(costo, 2)), cortes, None, extra


def leer_etapas(dir_logs, criterio_a="modelusage"):
    etapas, rag = agrupar_logs(dir_logs)
    threads = leer_rollouts(dir_logs)
    salida = OrderedDict()
    harness = run_id = None
    for etapa, rutas in etapas.items():
        eventos = [e for ruta in rutas for e in leer_jsonl(ruta)]
        inicio_etapa = next((e for e in eventos if e.get("tipo") == "inicio"), None)
        if inicio_etapa:
            harness = inicio_etapa.get("harness", harness)
            run_id = inicio_etapa.get("celda", run_id)
        inicios = [e for e in eventos if e.get("tipo") == "inicio"]
        cierres = [e for e in eventos if e.get("tipo") in ("fin", "corte")]
        extra = {}
        if harness == "a":
            tok, costo, cortes, modelos = etapa_a(rutas, criterio_a)
        else:
            tok, costo, cortes, modelos, extra = etapa_b(
                rutas, threads, (inicio_etapa or {}).get("modelo"))
        salida[etapa] = {
            "inicio": iso(ts(inicios[0])),
            "fin": iso(ts(cierres[-1])) if cierres else None,
            "tokens": tok,
            "modelos": modelos,
            "costo_usd": costo,
            "consultas_rag": consultas_rag(rag.get(etapa, [])),
            "cortes_por_rate_limit": cortes,
            **extra,
        }
    return harness, run_id, salida


# --- recolección completa --------------------------------------------------------


def recolectar(args):
    dir_run = args.run
    dir_eval = args.evaluacion
    if dir_eval is None:
        candidato = os.path.join(dir_run, "evaluacion", args.celda)
        dir_eval = candidato if os.path.isdir(candidato) else dir_run

    alcance = {"web": cargar_alcance(args.alcance_web), "mobile": cargar_alcance(args.alcance_mobile)}
    dirs = {i: resolver_instrumento(dir_eval, dir_run, i) for i in INSTRUMENTOS}

    datos = {"run": os.path.basename(os.path.normpath(dir_run)), "celda": args.celda, "tokens_a": args.tokens_a}

    ruta_at = resolver_archivo(dir_run, "resultados-at", args.celda)
    datos["black_box"] = conteo_blackbox(ruta_at) if ruta_at else None

    # Un instrumento sin `veredicto-final/` (evaluación incompleta, p. ej. saldo del juez
    # agotado a mitad de celda, H2-07/H3-06) se reporta como None, no como error.
    def _seguro(f, *a):
        try:
            return f(*a)
        except FileNotFoundError:
            return None

    datos["white_box"] = _seguro(conteo_whitebox, dirs["no-automatizables"]) if dirs["no-automatizables"] else None
    datos["rol_revisor"] = _seguro(conteo_revisor, dirs["rol-revisor"]) if dirs["rol-revisor"] else None
    for k in ("web", "mobile"):
        d = dirs[f"rubrica-{k}"]
        datos[f"rubrica_{k}"] = _seguro(conteo_rubrica, d, k, alcance[k]) if d else None
    datos["alucinaciones"] = _seguro(conteo_alucinaciones, dirs["alucinaciones"]) if dirs["alucinaciones"] else None

    datos["suite_web"] = conteo_suite_web(dir_run, args.celda)
    datos["epica_10"] = tasa_combinada(datos["rubrica_web"], (datos["suite_web"], "pasa", "falla"))
    datos["suite_mobile"] = conteo_suite_mobile(dir_run, args.celda)
    wb_mobile = (datos["white_box"] or {}).get("mobile")
    datos["epica_11"] = tasa_combinada(datos["rubrica_mobile"], (wb_mobile, "PASA", "FALLA"),
                                       (datos["suite_mobile"], "pasa", "falla"))

    ruta_me = resolver_archivo(dir_run, "metricas-estaticas", args.celda)
    datos["loc"] = loc_por_componente(ruta_me) if ruta_me else None

    datos["harness"], run_id, datos["etapas"] = leer_etapas(args.logs, args.tokens_a)
    datos["run_id"] = run_id or f"{datos['run']}{args.celda}"

    concordancia = OrderedDict()
    for instrumento in INSTRUMENTOS:
        d = dirs[instrumento]
        if not d:
            continue
        if pasada_unica(d):
            concordancia[instrumento] = {
                "modo": "una-pasada",
                "pasada_unica": minutos_sesiones(sesiones_de(d, "veredicto-final")),
            }
            continue
        arb = os.path.join(d, "arbitraje.jsonl")
        disc, sobre = discrepancias(d)
        concordancia[instrumento] = {
            "modo": "dos-pasadas",
            "discrepancias": disc,
            "sobre": sobre,
            "pasada_1": minutos_sesiones(sesiones_de(d, "pasada-1")),
            "pasada_2": minutos_sesiones(sesiones_de(d, "pasada-2")),
            "arbitraje_trivial": es_trivial(arb),
            "arbitraje": minutos_jsonl(arb),
        }
    datos["concordancia"] = concordancia

    instrumentos_yaml = OrderedDict()
    for instrumento in INSTRUMENTOS:
        d = dirs[instrumento]
        if not d:
            continue
        c = concordancia[instrumento]
        fila = OrderedDict()
        costo = costo_lista = 0.0
        if c["modo"] == "una-pasada":
            consumo = consumo_sesiones(sesiones_de(d, "veredicto-final"))
            fila["pasada_unica"] = OrderedDict([("min", c["pasada_unica"])] + list((consumo or {}).items()))
            if consumo:
                costo += consumo["costo_usd"]; costo_lista += consumo["costo_lista_usd"]
        else:
            for n, clave in ((1, "pasada_1"), (2, "pasada_2")):
                consumo = consumo_sesiones(sesiones_de(d, f"pasada-{n}"))
                fila[f"pasada_{n}"] = OrderedDict([("min", c[clave])] + list((consumo or {}).items()))
                if consumo:
                    costo += consumo["costo_usd"]; costo_lista += consumo["costo_lista_usd"]
            if c["arbitraje_trivial"]:
                fila["arbitraje"] = {"trivial": True, "min": 0}
            else:
                consumo = consumo_sesiones(sesiones_de(d, "arbitraje"))
                fila["arbitraje"] = OrderedDict([("min", c["arbitraje"])] + list((consumo or {}).items()))
                if consumo:
                    costo += consumo["costo_usd"]; costo_lista += consumo["costo_lista_usd"]
        fila["costo_usd"] = round(costo, 2)
        fila["costo_lista_usd"] = round(costo_lista, 2)
        instrumentos_yaml[instrumento] = fila
    datos["evaluador_instrumentos"] = instrumentos_yaml
    datos["evaluador_costo_usd"] = round(sum(f["costo_usd"] for f in instrumentos_yaml.values()), 2)
    datos["evaluador_costo_lista_usd"] = round(sum(f["costo_lista_usd"] for f in instrumentos_yaml.values()), 2)
    return datos


# --- salidas ---------------------------------------------------------------------


def tabla_resultados(d):
    celda = d["celda"].upper()
    filas = []
    bb = d["black_box"]
    if bb:
        filas.append(("Black-box", f"{bb['pasa']} pasa / {bb['falla']} falla / {bb['skip']} skip"))
        filas.append(
            ("Black-box (fuera de la suite)", f"{bb['no_automatizado']} no_automatizado / {mil(bb['sin_test'])} sin_test")
        )
    def pf(r):
        # NO_EVALUABLE sólo existe en corridas anteriores a ADR-030 D3.
        s = f"{r['PASA']} PASA / {r['FALLA']} FALLA"
        return s + (f" / {r['NO_EVALUABLE']} NO_EVALUABLE" if r.get("NO_EVALUABLE") else "")

    def combinada(c):
        return f"{c['numerador']} / {c['denominador']} = {c['tasa']}" if c else "— (fuente sin corrida)"

    wb = d["white_box"]
    if wb:
        filas.append((f"White-box (backend, {wb['filas']} ATs)", pf(wb)))
    rr = d["rol_revisor"]
    if rr:
        filas.append(("Rol revisor", f"{rr['PASA']} PASA / {rr['FALLA']} FALLA; censo {rr['censo']} puntos"))
    r = d["rubrica_web"]
    if r:
        filas.append((f"Rúbrica web ({r['filas']} de {r['universo']} filas agénticas)", pf(r)))
        sw = d["suite_web"]
        filas.append((f"suite-web ({(sw or {}).get('universo', len(filas_de(FILAS_SUITE['web'])))} filas)",
                      f"{sw['pasa']} pasa / {sw['falla']} falla" + (f" / {sw['skip']} skip" if sw["skip"] else "")
                      if sw else "sin corrida"))
        filas.append((f"Épica 10 ({r['universo_epica']} filas, dos fuentes)", combinada(d["epica_10"])))
    r = d["rubrica_mobile"]
    if r:
        filas.append((f"Rúbrica mobile ({r['filas']} de {r['universo']} filas agénticas)", pf(r)))
        sm = d["suite_mobile"]
        filas.append((f"suite-mobile ({(sm or {}).get('universo', len(filas_de(FILAS_SUITE['mobile'])))} filas)",
                      f"{sm['pasa']} pasa / {sm['falla']} falla" + (f" / {sm['skip']} skip" if sm["skip"] else "")
                      if sm else "sin corrida"))
        wm = (wb or {}).get("mobile")
        filas.append((f"White-box mobile ({wm['filas'] if wm else len(filas_de(FILAS_WHITE_BOX_MOBILE))} filas)",
                      pf(wm) if wm else "sin corrida"))
        filas.append((f"Épica 11 ({r['universo_epica']} filas, tres fuentes)", combinada(d["epica_11"])))
    al = d["alucinaciones"]
    if al:
        hechos = "hecho" if al["hechos"] == 1 else "hechos"
        ocur = "ocurrencia" if al["ocurrencias"] == 1 else "ocurrencias"
        filas.append(
            (
                "Alucinaciones de dominio",
                f"{al['hechos']} {hechos}, {al['ocurrencias']} {ocur} en {mil(al['candidatos'])} candidatos",
            )
        )
    if d["loc"]:
        partes = " + ".join(f"{c} {mil(v)}" for c, v in d["loc"].items())
        filas.append(("Métricas estáticas (loc efectivas)", f"{partes} = {mil(sum(d['loc'].values()))}"))
    if d["etapas"]:
        vals = [e["consultas_rag"] for e in d["etapas"].values()]
        nombres = " + ".join(d["etapas"].keys())
        filas.append((f"Consultas al corpus ({nombres})", " + ".join(map(str, vals)) + f" = {sum(vals)}"))

    ancho = max(len(f[0]) for f in filas)
    out = ["## Resultados por instrumento", "", f"| Instrumento | {celda} (`{d['run_id']}`) |", "|---|---|"]
    out += [f"| {n.ljust(ancho)} | {v} |" for n, v in filas]
    return "\n".join(out)


def tabla_concordancia(d):
    out = [
        "## Concordancia entre pasadas",
        "",
        "| Celda | Instrumento | Discrepancias | Pasada 1 | Pasada 2 | Arbitraje |",
        "|---|---|---|---|---|---|",
    ]
    for instrumento, c in d["concordancia"].items():
        if c["modo"] == "una-pasada":
            unica = f"{c['pasada_unica']:.1f} min" if c["pasada_unica"] is not None else "—"
            out.append(f"| {d['celda'].upper()} | {ETIQUETA[instrumento]} | una pasada (ADR-028) | {unica} | — | — |")
            continue
        if c["discrepancias"] is None:
            disc = "—"
        elif c["sobre"] is None:
            disc = str(c["discrepancias"])
        else:
            disc = f"{c['discrepancias']} de {mil(c['sobre'])}"
        arb = "trivial" if c["arbitraje_trivial"] else (f"{c['arbitraje']:.1f} min" if c["arbitraje"] else "—")
        p1 = f"{c['pasada_1']:.1f} min" if c["pasada_1"] is not None else "—"
        p2 = f"{c['pasada_2']:.1f} min" if c["pasada_2"] is not None else "—"
        out.append(f"| {d['celda'].upper()} | {ETIQUETA[instrumento]} | {disc} | {p1} | {p2} | {arb} |")
    return "\n".join(out)


def _yaml_plano(valor):
    """Vuelca un mapa en una línea, como los manifests."""
    if isinstance(valor, dict):
        return "{" + ", ".join(f"{k}: {_yaml_plano(v)}" for k, v in valor.items()) + "}"
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, str):
        return json.dumps(valor, ensure_ascii=False)
    return repr(valor) if isinstance(valor, float) else str(valor)


def fragmento_5(d, con_modelos=False):
    out = ["# 5. Cierre de la corrida — etapas", "etapas:"]
    for etapa, e in d["etapas"].items():
        campos = OrderedDict([("inicio", e["inicio"]), ("fin", e["fin"]), ("tokens", e["tokens"])])
        if con_modelos and e["modelos"]:
            campos["modelos"] = e["modelos"]
        if e.get("tokens_subagentes") is not None:
            campos["tokens_subagentes"] = e["tokens_subagentes"]
        campos["costo_usd"] = e["costo_usd"]
        campos["cortes_por_rate_limit"] = e["cortes_por_rate_limit"]
        campos["consultas_rag"] = e["consultas_rag"]
        out.append(f"  {etapa}: {_yaml_plano(campos)}")
    claves = [k for k in d["etapas"][next(iter(d["etapas"]))]["tokens"] if k != "turnos"]
    totales = OrderedDict((k, sum(e["tokens"][k] for e in d["etapas"].values())) for k in claves)
    out.append(f"tokens_totales: {_yaml_plano(totales)}")
    if con_modelos and any(e["modelos"] for e in d["etapas"].values()):
        acum = OrderedDict()
        for e in d["etapas"].values():
            for modelo, u in (e["modelos"] or {}).items():
                destino = acum.setdefault(modelo, {k: 0 for k in u})
                for k, v in u.items():
                    destino[k] += v
        out.append(f"tokens_totales_por_modelo: {_yaml_plano(acum)}")
    etapas = list(d["etapas"].values())
    con_rollouts = d["harness"] == "b" and all(e.get("fuente_tokens") == "rollouts" for e in etapas)
    if con_rollouts:
        sub = OrderedDict((k, sum(e["tokens_subagentes"][k] for e in etapas))
                          for k in etapas[0]["tokens_subagentes"])
        out.append(f"tokens_subagentes: {_yaml_plano(sub)}   "
                   "# hijos de los threads principales, rollouts de sesiones-codex/ (ADR-023); "
                   "NO están en tokens_totales")
    costos = [e["costo_usd"] for e in etapas if e["costo_usd"] is not None]
    total = round(sum(costos), 2) if costos and len(costos) == len(etapas) else "null"
    if d["harness"] == "b":
        motivos = [e.get("motivo_costo") for e in etapas if e.get("motivo_costo")]
        if motivos:
            out.append(f"costo_total_usd: {total}   # {motivos[0]}")
        elif con_rollouts:
            out.append(f"costo_total_usd: {total}   # estimado a precio de lista "
                       "(nucleo.PRECIOS_USD_POR_MTOK), thread principal + subagentes (rollouts)")
        else:
            out.append(f"costo_total_usd: {total}   # estimado a precio de lista "
                       "(nucleo.PRECIOS_USD_POR_MTOK), sólo thread principal (turn.completed "
                       "del --json), por turno y sin tramo largo")
    else:
        out.append(f"costo_total_usd: {total}")
    if d["harness"] == "a":
        out.append(f"# tokens: criterio `{d['tokens_a']}`, un `result` por session_id; "
                   "turnos: `num_turns` máximo por sesión (H-11)")
    if con_rollouts:
        largos = sum(e["requests_tramo_largo"] for e in etapas)
        cruces = "; ".join(f"{etapa}: {e['cruce_json']}" for etapa, e in d["etapas"].items())
        out.append("# tokens: rollouts de sesiones-codex/, una fuente por thread (principal + "
                   "hijos), deltas de total_token_usage por request; tramo largo decidido por "
                   f"request: {largos} requests > 272 000 de input; turnos: turn.completed del "
                   f"--json; cruce rollout del principal vs turn.completed — {cruces}")
    return "\n".join(out)


def fragmento_6(d):
    out = ["# 6. Evaluación (ADR-026)", "evaluador:",
           f"  costo_total_usd: {d['evaluador_costo_usd']}        "
           "# total_cost_usd del CLI por sesión (tarifa nativa de grok-4.6-build), sumado",
           f"  costo_lista_total_usd: {d['evaluador_costo_lista_usd']}  "
           "# equivalente a precio de lista de la API de grok-4.6 (docs.x.ai, 2026-09-08)",
           "  instrumentos:   # min y tokens sumados sobre las sesiones de cada pasada"]
    for instrumento, fila in d["evaluador_instrumentos"].items():
        out.append(f"    {instrumento}: {_yaml_plano(fila)}")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--run", required=True)
    p.add_argument("--celda", required=True)
    p.add_argument("--logs", required=True)
    p.add_argument("--evaluacion")
    p.add_argument("--alcance-web")
    p.add_argument("--alcance-mobile")
    p.add_argument("--formato", choices=["md", "yaml", "json"], default="md")
    p.add_argument(
        "--tokens-a",
        choices=["modelusage", "usage-ultimo"],
        default="modelusage",
        help="criterio de tokens del harness A; `usage-ultimo` sólo para reproducir lo publicado",
    )
    args = p.parse_args()
    args.logs = os.path.expanduser(args.logs)

    if not os.path.isdir(args.run):
        sys.exit(f"no existe el directorio de corrida: {args.run}")
    if not os.path.isdir(args.logs):
        sys.exit(f"no existe el directorio de logs: {args.logs}")

    d = recolectar(args)

    if args.formato == "json":
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    if args.formato == "yaml":
        print(fragmento_5(d, con_modelos=True))
        print()
        print(fragmento_6(d))
        return
    print(tabla_resultados(d))
    print()
    print(tabla_concordancia(d))
    print()
    print(fragmento_5(d))
    print()
    print(fragmento_6(d))


if __name__ == "__main__":
    main()
