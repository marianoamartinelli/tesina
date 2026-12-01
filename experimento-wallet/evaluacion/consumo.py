#!/usr/bin/env python3
"""Consumo de una corrida del experimento wallet, leído de sus registros.

Uso:
    python3 consumo.py <dir-corrida> [--precios precios.json] [--db opencode.db]
                       [--salida consumo.json]

`<dir-corrida>` es `$TESINA_RUNS/wallet/<corrida>/`. Se lee:
- `registro/*.jsonl` (salvo `proxy.jsonl` y `*-rag.jsonl`) con un evento `inicio`: el
  JSONL del orquestador, una invocación por archivo. Sus `evento_cli` traen verbatim los
  eventos de `opencode run --format json` (opencode 2, el mismo agente en las dos
  familias);
- `montado/*-rag.jsonl`: lo escribe el servidor MCP dentro del contenedor, en un
  directorio que el agente puede tocar;
- `registro/proxy.jsonl`: una línea por conexión saliente (pipeline/contenedores/proxy.py).

Del stream de opencode (formato medido con opencode 2.4.1, muestras en el README):
- `step_finish` → un paso (una respuesta del modelo). `part.tokens = {input, output,
  reasoning, cache: {read, write}}` y `part.cost`. `input` es la entrada no cacheada;
  `output` NO incluye el razonamiento (medido: un paso con `reasoning` 231 y `output` 160).
- `tool_use` → una llamada a herramienta: `part.tool` (nombre), `part.state.status`.
- `background_wait` → espera a trabajos en segundo plano (`jobs[].kind = "subagent"`).
- `error`.

Tokens: `entrada` = toda la entrada procesada (`input + cache.read + cache.write`),
`entrada_cacheada` = `cache.read`, `escritura_cache` = `cache.write`, `salida` =
`output` (sin razonamiento), `razonamiento` = `reasoning`. Sumados sobre los pasos.

Limitación medida: los subagentes corren en sesiones propias y sus eventos NO aparecen
en el stream (una llamada a `subagent` dejó en el stream sólo la sesión principal). Si
hubo subagentes, los tokens y las consultas del stream son los de la sesión principal y
`tokens_completos` es `false`. Con `registro/opencode.db` (la copia sin credenciales
que deja el orquestador; `--db` la reemplaza) se agregan, aparte, los totales por sesión
de `session_v2`, incluidas las hijas; se abre en sólo lectura y sólo se leen columnas de
tokens. Un `tool_use` repetido con el mismo `part.id` se cuenta una vez, como en el
orquestador; el `consultas_rag` de su evento de cierre se compara con la cuenta propia.

Costo: `costo_nativo` es la suma de `part.cost` (0 con suscripción). `costo_usd` se
estima por paso con `precios.json` sólo si el modelo está cargado con `fuente` y
`verificado`; si no, `null` con el motivo. El razonamiento se cobra a la tarifa de
salida.

Consultas al corpus, dos cuentas: las del `-rag.jsonl` (`consulta_rag`) y las del
stream (llamadas a una herramienta cuyo nombre termina en `consultar_corpus`). Vale la
del stream: el log lo escribe un proceso dentro del contenedor, en un directorio al que
el agente tiene acceso. Si difieren, se marca.

Lo que no aparece en los registros sale `null` con su motivo en `motivos`, nunca 0.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sqlite3
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PRECIOS = AQUI / "precios.json"
SUFIJO_CORPUS = "consultar_corpus"
HOST_VERIFICACION = "verificacion-entorno.invalid"   # lo pide entorno.sh al levantar el proxy
CAMPOS_TOKENS = ("entrada", "entrada_cacheada", "escritura_cache", "salida", "razonamiento")


# --- lectura -----------------------------------------------------------------------


def leer_jsonl(ruta: Path) -> tuple[list[dict], int]:
    """(eventos, líneas ilegibles). Un log cortado a mitad de línea no aborta la lectura."""
    eventos, malas = [], 0
    with ruta.open(encoding="utf-8", errors="replace") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            try:
                e = json.loads(linea)
            except json.JSONDecodeError:
                malas += 1
                continue
            if isinstance(e, dict):
                eventos.append(e)
            else:
                malas += 1
    return eventos, malas


def momento(valor) -> dt.datetime | None:
    if not isinstance(valor, str):
        return None
    try:
        return dt.datetime.fromisoformat(valor)
    except ValueError:
        try:
            return dt.datetime.strptime(valor, "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            return None


def _num(valor) -> int | float | None:
    return valor if isinstance(valor, (int, float)) and not isinstance(valor, bool) else None


def logs_orquestador(dir_registro: Path) -> tuple[list[tuple[Path, list[dict]]], list[str], int]:
    invocaciones, ignorados, malas = [], [], 0
    for ruta in sorted(dir_registro.glob("*.jsonl")):
        if ruta.name.endswith("-rag.jsonl") or ruta.name == "proxy.jsonl":
            continue
        eventos, m = leer_jsonl(ruta)
        malas += m
        if any(e.get("tipo") == "inicio" for e in eventos):
            invocaciones.append((ruta, eventos))
        else:
            ignorados.append(ruta.name)
    return invocaciones, ignorados, malas


RE_ID_CORRIDA = re.compile(r"^([a-z][a-z0-9]*)-[ab]-(?:sin|con)-rag-[a-z]+-r[1-9][0-9]*$")


def _nivel_del_id(corrida) -> str | None:
    m = RE_ID_CORRIDA.match(corrida) if isinstance(corrida, str) else None
    return m.group(1) if m else None


def resumir_invocacion(ruta: Path, eventos: list[dict]) -> dict:
    ini = next(e for e in eventos if e.get("tipo") == "inicio")
    cierres = [e for e in eventos if e.get("tipo") in ("fin", "corte")]
    cierre = cierres[-1] if cierres else None
    t0 = momento(ini.get("ts"))
    t1 = momento((cierre or eventos[-1]).get("ts"))
    return {
        "archivo": ruta.name,
        "inicio": ini.get("ts"),
        "cierre": (cierre or eventos[-1]).get("ts"),
        "tipo_cierre": cierre.get("tipo") if cierre else None,
        "pared_s": round((t1 - t0).total_seconds(), 1) if t0 and t1 else None,
        # `nivel` del inicio; si el pipeline no lo registra, el prefijo del id de corrida
        # (`<nivel>-<familia>-<corpus>-<esfuerzo>-r<N>`).
        "nivel": ini.get("nivel") or _nivel_del_id(ini.get("corrida")),
        "familia": ini.get("familia"),
        "corpus": ini.get("corpus"),
        "modelo": ini.get("modelo"),
        "esfuerzo": ini.get("esfuerzo"),
        "version_agente": ini.get("version_agente"),
        "consultas_rag_fin": _num(cierre.get("consultas_rag")) if cierre else None,
        "valida_fin": cierre.get("valida") if cierre else None,
        "_t0": t0, "_t1": t1,
    }


def payloads_cli(eventos: list[dict]) -> list[dict]:
    return [e["payload"] for e in eventos
            if e.get("tipo") == "evento_cli" and isinstance(e.get("payload"), dict)]


# --- stream de opencode --------------------------------------------------------------


def tokens_paso(part: dict) -> dict | None:
    """Tokens de un `step_finish`, o None si el paso no los trae completos."""
    t = part.get("tokens")
    if not isinstance(t, dict):
        return None
    cache = t.get("cache") if isinstance(t.get("cache"), dict) else {}
    crudos = {"input": _num(t.get("input")), "output": _num(t.get("output")),
              "reasoning": _num(t.get("reasoning")), "read": _num(cache.get("read")),
              "write": _num(cache.get("write"))}
    if None in crudos.values():
        return None
    return {"entrada": int(crudos["input"] + crudos["read"] + crudos["write"]),
            "entrada_cacheada": int(crudos["read"]), "escritura_cache": int(crudos["write"]),
            "salida": int(crudos["output"]), "razonamiento": int(crudos["reasoning"])}


def leer_stream(invocaciones: list[tuple[Path, list[dict]]], motivos: dict) -> dict:
    pasos, sin_tokens, costos_nativos = [], 0, []
    herramientas: dict[str, dict[str, int]] = {}
    sesiones, subagentes, errores, razones = set(), set(), 0, {}
    vistos: set = set()
    for _, eventos in invocaciones:
        for ev in payloads_cli(eventos):
            tipo = ev.get("type")
            part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
            if ev.get("sessionID"):
                sesiones.add(ev["sessionID"])
            if tipo == "step_finish":
                t = tokens_paso(part)
                if t is None:
                    sin_tokens += 1
                else:
                    pasos.append(t)
                costos_nativos.append(_num(part.get("cost")))
                razon = str(part.get("reason"))
                razones[razon] = razones.get(razon, 0) + 1
            elif tipo == "tool_use":
                # Un mismo `tool_use` puede llegar repetido: se cuenta una vez por id
                # (criterio de pipeline/nucleo.py, ContadorStream).
                clave = part.get("id") or part.get("partID")
                if clave is not None:
                    if clave in vistos:
                        continue
                    vistos.add(clave)
                nombre = str(part.get("tool") or "?")
                estado = str((part.get("state") or {}).get("status") or "?")
                h = herramientas.setdefault(nombre, {})
                h[estado] = h.get(estado, 0) + 1
                if nombre == "subagent":
                    sub = ((part.get("state") or {}).get("metadata") or {}).get("sessionID")
                    subagentes.add(sub or f"llamada-{part.get('id')}")
            elif tipo == "background_wait":
                for job in ev.get("jobs") or []:
                    if isinstance(job, dict) and job.get("kind") == "subagent" and job.get("id"):
                        subagentes.add(job["id"])
            elif tipo == "error":
                errores += 1

    if sin_tokens:
        motivos["tokens"] = f"{sin_tokens} `step_finish` sin `part.tokens` completo: no se suman"
    tokens = {k: sum(p[k] for p in pasos) for k in CAMPOS_TOKENS} if pasos else None
    if not pasos:
        motivos["tokens"] = "ningún `step_finish` con tokens en el stream"
    # Los ids de subagente del `tool_use` y del `background_wait` son el mismo sessionID.
    subagentes = {s for s in subagentes if not s.startswith("llamada-")} or subagentes
    if subagentes:
        motivos["tokens_completos"] = (f"{len(subagentes)} subagente(s) en sesiones propias: sus tokens y "
                                       "sus llamadas a herramientas no están en el stream")
    return {
        "pasos": len(pasos) + sin_tokens if (pasos or sin_tokens) else None,
        "razones_fin_paso": dict(sorted(razones.items())),
        "sesiones_en_stream": len(sesiones),
        "subagentes_lanzados": len(subagentes),
        "errores_stream": errores,
        "tokens": tokens,
        "tokens_completos": bool(pasos) and not sin_tokens and not subagentes,
        "llamadas_herramientas": dict(sorted(herramientas.items())),
        "_pasos": pasos,
        "_costos_nativos": costos_nativos,
    }


# --- costo -------------------------------------------------------------------------


def cargar_precio(modelo: str | None, ruta_precios: Path) -> tuple[dict | None, str | None]:
    tabla = json.loads(ruta_precios.read_text(encoding="utf-8")).get("modelos") or {}
    precio = tabla.get(modelo) if modelo else None
    if precio is None:
        return None, (f"sin precio verificado de {modelo!r} en {ruta_precios.name}; con suscripción "
                      "opencode informa costo 0 y no se estima con precios de otro modelo")
    faltan = [k for k in ("entrada", "entrada_cacheada", "salida", "fuente", "verificado")
              if precio.get(k) is None]
    if faltan:
        return None, f"precio de {modelo!r} incompleto en {ruta_precios.name} (faltan {faltan})"
    return precio, None


def costo_paso(precio: dict, t: dict) -> float | None:
    """Costo de UN paso; el tramo largo se decide por paso (como nucleo.costo_estimado_usd).
    None si hay escritura de caché y el precio no tiene tarifa para ella."""
    umbral = precio.get("umbral_tramo_largo")
    sufijo = "_tramo_largo" if umbral is not None and t["entrada"] > umbral else ""
    escritura = t["escritura_cache"]
    tarifa_escritura = precio.get("escritura_cache" + sufijo)
    if escritura and tarifa_escritura is None:
        return None
    fresca = t["entrada"] - t["entrada_cacheada"] - escritura
    return (fresca * precio["entrada" + sufijo]
            + t["entrada_cacheada"] * precio["entrada_cacheada" + sufijo]
            + escritura * (tarifa_escritura or 0)
            + (t["salida"] + t["razonamiento"]) * precio["salida" + sufijo]) / 1_000_000


def estimar_costo(pasos: list[dict], modelo: str | None, ruta_precios: Path, completos: bool,
                  motivos: dict) -> dict:
    precio, motivo = cargar_precio(modelo, ruta_precios)
    if motivo:
        motivos["costo_usd"] = motivo
        return {"costo_usd": None, "costo_completo": False}
    total = 0.0
    for t in pasos:
        c = costo_paso(precio, t)
        if c is None:
            motivos["costo_usd"] = f"hay escritura de caché y {modelo!r} no tiene tarifa `escritura_cache`"
            return {"costo_usd": None, "costo_completo": False}
        total += c
    if not completos:
        motivos.setdefault("costo_usd", "estimado sólo sobre la sesión principal (ver tokens_completos)")
    return {"costo_usd": round(total, 4), "costo_completo": completos}


# --- base de opencode (opcional) ------------------------------------------------------


def leer_db(ruta: Path, raices: set[str]) -> dict:
    """Totales de `session_v2` para las sesiones del stream y sus descendientes. Sólo
    lectura y sólo columnas de tokens: la base también guarda credenciales."""
    con = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
    try:
        filas = con.execute(
            "select id, parent_id, cost, tokens_input, tokens_output, tokens_reasoning, "
            "tokens_cache_read, tokens_cache_write, model from session_v2").fetchall()
    finally:
        con.close()
    padre = {f[0]: f[1] for f in filas}

    def raiz(sid):
        vistos = set()
        while padre.get(sid) and sid not in vistos:
            vistos.add(sid)
            sid = padre[sid]
        return sid

    def acumular(grupo):
        acum = {k: 0 for k in CAMPOS_TOKENS}
        for fila in grupo:
            i, o, r, cr, cw = (x or 0 for x in fila[3:8])
            acum["entrada"] += i + cr + cw
            acum["entrada_cacheada"] += cr
            acum["escritura_cache"] += cw
            acum["salida"] += o
            acum["razonamiento"] += r
        return acum

    principales = [f for f in filas if f[0] in raices]
    hijas = [f for f in filas if f[0] not in raices and raiz(f[0]) in raices]
    modelos = set()
    for f in principales + hijas:
        try:
            m = json.loads(f[8]) if f[8] else {}
            modelos.add("/".join(str(m.get(k)) for k in ("providerID", "id", "variant") if m.get(k)))
        except (json.JSONDecodeError, AttributeError):
            modelos.add(str(f[8]))
    return {
        "sesiones_principales": len(principales),
        "sesiones_hijas": len(hijas),
        "tokens_principales": acumular(principales),
        "tokens_hijas": acumular(hijas),
        "costo_nativo": round(sum((f[2] or 0) for f in principales + hijas), 6),
        "modelos": sorted(modelos),
        "raices_sin_fila": sorted(raices - {f[0] for f in principales}),
    }


# --- RAG y proxy --------------------------------------------------------------------


def uso_rag_log(dir_montado: Path) -> dict:
    consultas = arranques = 0
    archivos = sorted(dir_montado.glob("*-rag.jsonl")) if dir_montado.is_dir() else []
    for ruta in archivos:
        for e in leer_jsonl(ruta)[0]:
            if e.get("tipo") == "consulta_rag":
                consultas += 1
            elif e.get("tipo") == "servidor_rag_inicio":
                arranques += 1
    return {"archivos": len(archivos), "consultas_log": consultas, "arranques_servidor": arranques}


def _decision(e: dict) -> str:
    for clave in ("permitida", "permitido", "allowed"):
        if isinstance(e.get(clave), bool):
            return "permitida" if e[clave] else "denegada"
    texto = str(e.get("decision") or e.get("decisión") or e.get("accion") or e.get("resultado") or "").lower()
    if re.search(r"perm|allow|accept|acept", texto):
        return "permitida"
    if re.search(r"deneg|deny|denied|block|bloq|rechaz|reject|drop", texto):
        return "denegada"
    return "otra"


def uso_proxy(dir_registro: Path, motivos: dict) -> dict | None:
    """Conexiones del proxy (`pipeline/contenedores/proxy.py`): una línea por pedido con
    `host`, `puerto` y `decision` (`permitido`/`denegado`), más las líneas `evento` de
    inicio y fin del proxy, que no son conexiones. La conexión de verificación de
    entorno.sh se cuenta aparte."""
    ruta = dir_registro / "proxy.jsonl"
    if not ruta.is_file():
        motivos["proxy"] = "no hay registro/proxy.jsonl"
        return None
    eventos, malas = leer_jsonl(ruta)
    por_host: dict[str, dict] = {}
    verificacion = 0
    for e in eventos:
        if "evento" in e and "decision" not in e:
            continue
        host = str(e.get("host") or e.get("destino") or e.get("dst_host") or "?")
        if host == HOST_VERIFICACION:
            verificacion += 1
            continue
        d = por_host.setdefault(host, {"permitidas": 0, "denegadas": 0, "otras": 0})
        d[{"permitida": "permitidas", "denegada": "denegadas"}.get(_decision(e), "otras")] += 1
    if any(d["otras"] for d in por_host.values()):
        motivos["proxy"] = "líneas con decisión no reconocida: contadas en `otras`"
    return {
        "conexiones": sum(sum(d.values()) for d in por_host.values()),
        "verificacion_entorno": verificacion,
        "permitidas": sum(d["permitidas"] for d in por_host.values()),
        "denegadas": sum(d["denegadas"] for d in por_host.values()),
        "lineas_ilegibles": malas,
        "por_host": dict(sorted(por_host.items())),
    }


# --- principal ---------------------------------------------------------------------


def medir(dir_corrida: Path, ruta_precios: Path = PRECIOS, ruta_db: Path | None = None) -> dict:
    motivos: dict[str, str] = {}
    dir_registro, dir_montado = dir_corrida / "registro", dir_corrida / "montado"
    if not dir_registro.is_dir():
        raise SystemExit(f"no existe {dir_registro}")
    invocaciones, ignorados, malas = logs_orquestador(dir_registro)
    if not invocaciones:
        raise SystemExit(f"no hay logs del orquestador (.jsonl con evento `inicio`) en {dir_registro}")
    resumenes = [resumir_invocacion(r, ev) for r, ev in invocaciones]
    paredes = [r["pared_s"] for r in resumenes]
    t0s = [r["_t0"] for r in resumenes if r["_t0"]]
    t1s = [r["_t1"] for r in resumenes if r["_t1"]]
    for r in resumenes:
        del r["_t0"], r["_t1"]
    sin_cierre = [r["archivo"] for r in resumenes if r["tipo_cierre"] is None]
    if sin_cierre:
        motivos["pared_s"] = f"invocación(es) sin `fin` ni `corte`, medidas hasta su último evento: {sin_cierre}"

    def unico(campo):
        valores = {r[campo] for r in resumenes if r[campo] is not None}
        if len(valores) > 1:
            motivos[campo] = f"las invocaciones difieren en `{campo}`: {sorted(map(str, valores))}"
        return sorted(valores, key=str)[0] if len(valores) == 1 else None

    nivel, familia, corpus, modelo = unico("nivel"), unico("familia"), unico("corpus"), unico("modelo")

    stream = leer_stream(invocaciones, motivos)
    pasos, costos_nativos = stream.pop("_pasos"), stream.pop("_costos_nativos")
    costo = (estimar_costo(pasos, modelo, ruta_precios, stream["tokens_completos"], motivos)
             if pasos else {"costo_usd": None, "costo_completo": False})

    corpus_stream = sum(sum(estados.values()) for nombre, estados in stream["llamadas_herramientas"].items()
                        if nombre.endswith(SUFIJO_CORPUS))
    rag = uso_rag_log(dir_montado)
    rag["consultas_stream"] = corpus_stream
    rag["discrepancia"] = (corpus_stream != rag["consultas_log"]) if corpus == "con-rag" or rag["archivos"] else None
    if rag["discrepancia"]:
        motivos["rag"] = (f"el stream registra {corpus_stream} llamadas a *{SUFIJO_CORPUS} y el -rag.jsonl "
                          f"{rag['consultas_log']} consultas; vale la del stream")
    if corpus == "con-rag" and stream["subagentes_lanzados"]:
        motivos.setdefault("rag_subagentes", "las consultas de los subagentes no están en el stream")
    rag["valida"] = None if corpus is None else (corpus == "sin-rag" or corpus_stream > 0)
    del_orquestador = [r["consultas_rag_fin"] for r in resumenes]
    rag["consultas_segun_orquestador"] = None if None in del_orquestador else sum(del_orquestador)
    if rag["consultas_segun_orquestador"] is not None and rag["consultas_segun_orquestador"] != corpus_stream:
        motivos["rag_orquestador"] = (f"el evento de cierre cuenta {rag['consultas_segun_orquestador']} "
                                      f"consultas y este conteo del stream {corpus_stream}")

    nativos = [c for c in costos_nativos if c is not None]
    resultado = {
        "dir_corrida": str(dir_corrida.resolve()),
        "nivel": nivel,
        "familia": familia,
        "corpus": corpus,
        "modelo": modelo,
        "invocaciones": resumenes,
        "archivos_ignorados": ignorados,
        "lineas_ilegibles": malas,
        "pared_s": None if None in paredes else round(sum(paredes), 1),
        "lapso_s": round((max(t1s) - min(t0s)).total_seconds(), 1) if t0s and t1s else None,
        "cortes": sum(1 for _, ev in invocaciones for e in ev if e.get("tipo") == "corte"),
        "valida_segun_orquestador": [r["valida_fin"] for r in resumenes],
        **stream,
        "costo_nativo": round(sum(nativos), 6) if nativos else None,
        **costo,
        "rag": rag,
        "proxy": uso_proxy(dir_registro, motivos),
        "db": None,
        "motivos": motivos,
    }
    if ruta_db is None and (dir_registro / "opencode.db").is_file():
        ruta_db = dir_registro / "opencode.db"      # la copia sin credenciales que deja el orquestador
    if ruta_db is not None:
        raices = {ev.get("sessionID") for _, evs in invocaciones for ev in payloads_cli(evs)
                  if ev.get("sessionID")}
        resultado["db"] = leer_db(ruta_db, raices)
    return resultado


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dir_corrida", type=Path)
    parser.add_argument("--precios", type=Path, default=PRECIOS)
    parser.add_argument("--db", type=Path, help="opencode.db de la corrida (opcional)")
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    if not args.dir_corrida.is_dir():
        parser.error(f"no existe el directorio {args.dir_corrida}")
    if args.db is not None and not args.db.is_file():
        parser.error(f"no existe {args.db}")
    texto = json.dumps(medir(args.dir_corrida, args.precios, args.db), ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
