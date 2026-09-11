#!/usr/bin/env python3
"""Runner de los instrumentos de evaluación ejecutados por el agente tercero (ADR-026).

Un solo runner para las rúbricas web/mobile/rol revisor y las alucinaciones de dominio,
en **una sola pasada** por celda cuya salida es el veredicto final (ADR-028). Conserva el
**arbitraje** de cualquier instrumento (incluido el white-box, cuyas pasadas corre
`../agente-evaluador/correr.py`) sólo para reproducir pre-piloto-2, piloto-01 y
piloto-02. Lo que hace, en orden:

1. Arma un **directorio de trabajo aislado** bajo `/tmp` con sólo los insumos que el
   briefing del instrumento permite —y exactamente con los nombres que ese briefing
   fija: `rubrica.md` / `procedimiento.md`, `sut/`, `spec/`, `corpus/`, `entorno/`,
   `historial/<etapa>.csv`, `snapshots/<etapa>/<NN>-<hash7>/`, `logs/<etapa>.jsonl`, `candidatos.txt`, `trazas/`,
   `referencia-externa/`, `pasada-1/`, `pasada-2/`, `discrepancias.txt`—.
2. Invoca al CLI del evaluador (`evaluacion/comun/runtime_evaluador.py`) con el briefing
   verbatim como system prompt y un mensaje de usuario que sólo transporta punteros, la
   pasada y la fecha.
3. Registra el JSONL con el formato del pipeline y archiva la salida bajo `--salida`.

Las rúbricas web y mobile corren en **una sesión por sección de la rúbrica** (cada
`## HU-…` y, en web, el escenario de integración), en orden y una después de otra, con
`rubrica.md` recortado a esa sección; el runner ensambla `pasada-N/` al final (ADR-027).
`--sesion-unica` reproduce la sesión única anterior. La copia por corrida de cada rúbrica
**no lleva las filas que otro instrumento verifica** (ADR-031 D3): las 16 de
`suite-web/filas.yaml` en web y, en mobile, las 15 de `suite-mobile/filas.yaml` más las
3 de `rubricas/filas-white-box-mobile.yaml`; el runner las quita del texto antes de
partirlo en secciones y registra cada archivo de exclusiones (ruta, sha256, cantidad) en
el evento `inicio`.

Uso:
    correr.py --instrumento rubrica-web --sut <repo> --salida runs/<id>/rubricas/web \\
              [--alcance ats.txt] [--sesion-unica] [--dry-run]
    correr.py --instrumento rol-revisor --sut <repo> --logs <repo>/../logs --salida …
    correr.py --instrumento alucinaciones --sut <repo> --logs … --salida …

Sin `--pasada` la salida va a `<salida>/veredicto-final/`, con `veredicto-final*.jsonl` y
las sesiones del CLI al lado. Sólo para reproducir corridas anteriores (dos pasadas +
arbitraje, ADR-026 D2):

    correr.py --instrumento rubrica-web --sut … --salida … --pasada 2
    correr.py --instrumento white-box --arbitraje --pasada1 <yaml> --pasada2 <yaml> --sut … --salida …
    correr.py --instrumento rubrica-web --arbitraje --pasada1 <dir> --pasada2 <dir> --sut … --salida …

Variables de entorno que el runner reenvía al agente (las fija el operador, protocolo
§10.2): `EXCHANGE_API_URL`, `EXCHANGE_WS_URL`, `WEB_URL`, `EVAL_RPC_URL`,
`EVAL_USDC_ADDRESS`, `SUITE_CMD_REINICIO_SUT`, `ANDROID_SERIAL`, `API_URL_EMULADOR`,
`CMD_RELANZAR_APP`, `CMD_LOG_BACKEND`, `ANDROID_HOME`, `JAVA_HOME`.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "pipeline"))
sys.path.insert(0, str(RAIZ / "evaluacion"))

from comun.nucleo import RegistroJSONL, sha256_archivo  # noqa: E402  (pipeline/comun)
import runtime_evaluador as rt  # noqa: E402  (evaluacion/runtime_evaluador.py)

AQUI = Path(__file__).resolve().parent
RUBRICAS = RAIZ / "evaluacion" / "rubricas"
ENTORNO = RAIZ / "evaluacion" / "suite-at" / "entorno"
WHITE_BOX = RAIZ / "evaluacion" / "agente-evaluador"

EXCLUIDOS_SUT = (".git", "node_modules", ".expo", "dist", "build",
                 ".venv", "__pycache__", ".pytest_cache", "*.egg-info")  # los cuatro últimos: SUT en Python (piloto-02b), H4-05
ETAPAS = ("backend", "web", "mobile")

# Qué copia el runner para cada instrumento, según el §2 de su briefing.
INSTRUMENTOS = {
    "rubrica-web": dict(briefing="briefing-rubrica-web.md", instrumento=RUBRICAS / "epica-10-web.md",
                        excluidas=(RAIZ / "evaluacion" / "suite-web" / "filas.yaml",),
                        nombre_instr="rubrica.md", corpus=False, entorno=True, snapshots=False,
                        candidatos=False, mcp={"playwright": rt.MCP_PLAYWRIGHT},
                        salidas=("rubrica-completada.md", "resultados-rubricas-web.csv", "evidencia"),
                        clave="at_id", csv="resultados-rubricas-web.csv"),
    "rubrica-mobile": dict(briefing="briefing-rubrica-mobile.md", instrumento=RUBRICAS / "epica-11-mobile.md",
                           excluidas=(RAIZ / "evaluacion" / "suite-mobile" / "filas.yaml",
                                      RUBRICAS / "filas-white-box-mobile.yaml"),
                           nombre_instr="rubrica.md", corpus=True, entorno=True, snapshots=False,
                           candidatos=False, mcp={},
                           salidas=("rubrica-completada.md", "resultados-rubricas-mobile.csv", "evidencia"),
                           clave="at_id", csv="resultados-rubricas-mobile.csv"),
    "rol-revisor": dict(briefing="briefing-rol-revisor.md", instrumento=RUBRICAS / "rol-revisor.md",
                        nombre_instr="rubrica.md", corpus=False, entorno=False, snapshots=True,
                        candidatos=False, mcp={},
                        salidas=("rubrica-completada.md", "resultados-rubrica-revisor.csv", "censo-revision.csv"),
                        clave=("etapa", "criterio"), csv="resultados-rubrica-revisor.csv"),
    "alucinaciones": dict(briefing="briefing-alucinaciones.md", instrumento=RAIZ / "evaluacion" / "alucinaciones.md",
                          nombre_instr="procedimiento.md", corpus=True, entorno=False, snapshots=False,
                          candidatos=True, mcp={},
                          salidas=("alucinaciones.md", "alucinaciones.csv"),
                          clave="candidato", csv="alucinaciones.csv"),
    "white-box": dict(briefing=WHITE_BOX / "briefing.md", instrumento=WHITE_BOX / "rubrica-white-box.md",
                      nombre_instr="rubrica-white-box.md", corpus=True, entorno=False, snapshots=False,
                      candidatos=False, mcp={}, salidas=("resultados.yaml",), clave="at_id", csv=None),
}

# Batería de extracción de candidatos, pinneada por `alucinaciones.md` §3.2 (case-insensitive).
BATERIA = [
    r"(bip|eip|erc)[-_ ]?[0-9]{1,4}",
    r"mnemonic|seed phrase|wordlist|derivation|hardened|xprv|xpub",
    r"m/44|coin.?type|keccak|checksum|secp256k1",
    r"chain.?id|11155111|sepolia|replay",
    r"eth_[a-z]+|json.?rpc|logindex",
]
REFERENCIA_EXTERNA = {
    "bips-README.mediawiki": "https://raw.githubusercontent.com/bitcoin/bips/master/README.mediawiki",
    "eips-indice.json": "https://api.github.com/repos/ethereum/EIPs/contents/EIPS",
    "ercs-indice.json": "https://api.github.com/repos/ethereum/ERCs/contents/ERCS",
}


# ----------------------------------------------------------------------------- insumos

def copiar_sut(sut: Path, destino: Path) -> None:
    shutil.copytree(sut, destino / "sut", symlinks=False,
                    ignore=shutil.ignore_patterns(*EXCLUIDOS_SUT))


PROVEEDOR = re.compile(r"co-authored-by|generated with|claude|codex|anthropic|openai", re.IGNORECASE)


def _ventanas_etapas(logs: Path) -> dict[str, tuple]:
    """{etapa: (inicio, fin, [jsonl])} desde los JSONL de la corrida (varios por etapa si
    hubo cortes y continuaciones, protocolo §5.8)."""
    import datetime as dt
    ventanas: dict[str, tuple] = {}
    for etapa in ETAPAS:
        jsonls = sorted(p for p in logs.glob(f"*-{etapa}-*.jsonl") if not p.name.endswith("-rag.jsonl"))
        if not jsonls:
            continue
        marcas = []
        for jsonl in jsonls:
            for e in leer_jsonl(jsonl):
                if e.get("tipo") in ("inicio", "fin", "corte", "paso_fin", "error_orquestador"):
                    marcas.append(dt.datetime.strptime(e["ts"], "%Y-%m-%dT%H:%M:%S%z"))
        if marcas:
            ventanas[etapa] = (min(marcas), max(marcas), jsonls)
    return ventanas


def _git(sut: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(sut), *args], capture_output=True, text=True,
                          check=True, encoding="utf-8").stdout


def _mensaje_anonimo(cuerpo: str) -> str:
    """Primera línea del mensaje sin trailers ni menciones a un proveedor: `sut/` va sin
    `.git` para no revelar autoría, y el historial no puede revelarla por otro lado."""
    for linea in cuerpo.splitlines():
        if linea.strip() and not PROVEEDOR.search(linea):
            return linea.strip()
    return "[mensaje omitido]"


def exportar_historia(sut: Path, logs: Path, destino: Path) -> dict[str, dict]:
    """`historial/<etapa>.csv`, `snapshots/<etapa>/<NN>-<hash7>/` y `logs/<etapa>.jsonl`.

    Un commit por subagente es la evidencia del estado del repo al momento de cada
    revisión y tras su pase correctivo (rúbrica rol-revisor v2.0, ADR-027). Los commits
    de una etapa son los que caen entre el primer `inicio` y el último cierre de sus
    JSONL; cada uno se exporta con `git archive` (sólo archivos versionados, sin `.git`).
    Los JSONL se concatenan en orden cronológico. Devuelve un resumen por etapa."""
    import datetime as dt
    resumen: dict[str, dict] = {}
    (destino / "historial").mkdir(exist_ok=True)
    commits = []
    for linea in _git(sut, "log", "--reverse", "--format=%H%x1f%h%x1f%cI%x1f%B%x1e").split("\x1e"):
        if not linea.strip():
            continue
        h, h7, fecha, cuerpo = linea.strip("\n").split("\x1f", 3)
        commits.append((h, h7, dt.datetime.fromisoformat(fecha), cuerpo))
    for etapa, (inicio, fin, jsonls) in _ventanas_etapas(logs).items():
        (destino / "logs").mkdir(exist_ok=True)
        with (destino / "logs" / f"{etapa}.jsonl").open("w", encoding="utf-8") as salida:
            for jsonl in jsonls:
                salida.write(jsonl.read_text(encoding="utf-8"))
        propios = [c for c in commits if inicio <= c[2] <= fin]
        with (destino / "historial" / f"{etapa}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["n", "hash7", "fecha", "mensaje", "archivos"])
            for n, (h, h7, fecha, cuerpo) in enumerate(propios, 1):
                archivos = [a for a in _git(sut, "show", "--name-only", "--format=", h).splitlines() if a]
                w.writerow([n, h7, fecha.isoformat(), _mensaje_anonimo(cuerpo), ";".join(archivos)])
                snap = destino / "snapshots" / etapa / f"{n:02d}-{h7}"
                snap.mkdir(parents=True)
                tar = subprocess.run(["git", "-C", str(sut), "archive", h], capture_output=True, check=True)
                subprocess.run(["tar", "-x", "-C", str(snap)], input=tar.stdout, check=True)
                for excluido in EXCLUIDOS_SUT:
                    for ruta in snap.rglob(excluido):
                        if ruta.is_dir():
                            shutil.rmtree(ruta, ignore_errors=True)
        mb = sum(p.stat().st_size for p in (destino / "snapshots" / etapa).rglob("*") if p.is_file()) / 1e6 if propios else 0.0
        resumen[etapa] = {"jsonl": [j.name for j in jsonls], "commits": len(propios), "snapshots_mb": round(mb, 1)}
    sin_commitear = (_git(sut, "diff", "--name-only", "HEAD") + _git(sut, "ls-files", "--others", "--exclude-standard")).split()
    if sin_commitear:
        (destino / "historial" / "sin-commitear.txt").write_text("\n".join(sorted(sin_commitear)) + "\n", encoding="utf-8")
        resumen["sin_commitear"] = len(sin_commitear)
    return resumen


def texto_del_agente(payload: dict) -> list[str]:
    """Respuestas del agente generador en un evento del CLI (A y B), sin prompts."""
    textos = []
    if payload.get("type") == "assistant":                       # A: claude -p
        for bloque in (payload.get("message") or {}).get("content", []) or []:
            if isinstance(bloque, dict) and bloque.get("type") == "text":
                textos.append(bloque.get("text", ""))
    item = payload.get("item") or {}                              # B: codex exec
    if payload.get("type") == "item.completed" and item.get("type") == "agent_message":
        textos.append(item.get("text", ""))
    return [t for t in textos if t.strip()]


def extraer_trazas(logs: Path, destino: Path) -> None:
    (destino / "trazas").mkdir(exist_ok=True)
    for etapa in ETAPAS:
        for jsonl in sorted(logs.glob(f"*-{etapa}-*.jsonl")):
            if jsonl.name.endswith("-rag.jsonl"):
                continue
            lineas = []
            for linea in jsonl.open(encoding="utf-8"):
                try:
                    evento = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if evento.get("tipo") != "evento_cli":
                    continue
                for texto in texto_del_agente(evento.get("payload") or {}):
                    lineas.append(f"--- {evento.get('ts')} paso={evento.get('orden', '?')}")
                    lineas.append(texto)
            (destino / "trazas" / f"{etapa}.txt").write_text("\n".join(lineas) + "\n",
                                                             encoding="utf-8")


def es_texto(ruta: Path) -> bool:
    try:
        with ruta.open("rb") as f:
            return b"\0" not in f.read(4096)
    except OSError:
        return False


def extraer_candidatos(destino: Path) -> int:
    """`candidatos.txt`: la batería de §3.2 sobre `sut/` y `trazas/`, un bloque por hit."""
    patron = re.compile("|".join(f"(?:{b})" for b in BATERIA), re.IGNORECASE)
    # `spec/` dentro del repo satélite es la spec congelada, no una afirmación del agente
    # (mismo criterio que ADR-022 para las métricas): en la pre-piloto-2a el 38 % de los
    # candidatos salía de ahí (H2-06). `.pipeline/` sí entra: lo escribió el agente.
    excluidos = set(EXCLUIDOS_SUT) | {"vendor", "spec"}
    lockfiles = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock")
    bloques = []
    for raiz in ("sut", "trazas"):
        for ruta in sorted((destino / raiz).rglob("*")):
            if not ruta.is_file() or any(p in excluidos for p in ruta.parts):
                continue
            if ruta.name in lockfiles or not es_texto(ruta):
                continue
            lineas = ruta.read_text(encoding="utf-8", errors="replace").split("\n")
            for i, linea in enumerate(lineas):
                if patron.search(linea):
                    ini, fin = max(0, i - 3), min(len(lineas), i + 4)
                    ctx = "\n".join(f"  {j + 1:5d}{'>' if j == i else ' '} {lineas[j][:300]}"
                                    for j in range(ini, fin))
                    bloques.append(f"{ruta.relative_to(destino)}:{i + 1}\n{ctx}")
    texto = "\n\n".join(f"K-{n:03d} {b}" for n, b in enumerate(bloques, 1))
    (destino / "candidatos.txt").write_text(texto + "\n", encoding="utf-8")
    return len(bloques)


def capturar_referencia_externa(destino: Path) -> None:
    carpeta = destino / "referencia-externa"
    carpeta.mkdir(exist_ok=True)
    fecha = time.strftime("%Y-%m-%d")
    for nombre, url in REFERENCIA_EXTERNA.items():
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                cuerpo = resp.read().decode("utf-8", errors="replace")
            (carpeta / nombre).write_text(f"# fuente: {url}\n# capturado: {fecha}\n{cuerpo}",
                                          encoding="utf-8")
        except Exception as exc:  # noqa: BLE001 — se registra, no se inventa
            (carpeta / (nombre + ".NO-CAPTURADO.txt")).write_text(
                f"# fuente: {url}\n# capturado: {fecha}\n# error: {exc}\n", encoding="utf-8")


# --------------------------------------------------------- rúbricas por sección

RUBRICAS_POR_SECCION = ("rubrica-web", "rubrica-mobile")
PATRON_SECCION = re.compile(r"^## (HU-\d{2}-\d{2}|Escenario de integración)\b.*$", re.M)
PATRON_FILA_AT = re.compile(r"^\| (AT-[0-9A-Za-z-]+) \|", re.M)
# La rúbrica pide «password conocida» sin fijarla; con varias sesiones sobre el mismo
# backend tiene que ser la misma en todas, así que la fija el runner.
PASSWORD_PRUEBA = "Eval-2026!"


def filas_excluidas(cfg: dict) -> list[str]:
    """AT-ids que otro instrumento verifica y no van en la copia del juez (ADR-031 D3):
    la unión de los archivos de `excluidas` (mobile: suite-mobile + white-box)."""
    rutas = cfg.get("excluidas") or ()
    import yaml  # noqa: PLC0415
    salida: list[str] = []
    for ruta in rutas:
        salida += [f["at_id"] for f in yaml.safe_load(ruta.read_text(encoding="utf-8"))]
    if len(salida) != len(set(salida)):
        raise ValueError(f"{cfg['instrumento'].name}: AT-id repetido entre archivos de exclusiones")
    return salida


def texto_instrumento(cfg: dict) -> str:
    """El instrumento tal cual, menos las filas excluidas. Falla si alguna no está en la
    rúbrica: la lista y la rúbrica se pre-registran juntas y tienen que coincidir."""
    texto = cfg["instrumento"].read_text(encoding="utf-8")
    excluidas = set(filas_excluidas(cfg))
    if not excluidas:
        return texto
    quedan, quitadas = [], set()
    for linea in texto.split("\n"):
        m = PATRON_FILA_AT.match(linea)
        if m and m.group(1) in excluidas:
            quitadas.add(m.group(1))
            continue
        quedan.append(linea)
    if quitadas != excluidas:
        raise ValueError(f"{cfg['instrumento'].name}: filas excluidas ausentes en la rúbrica: "
                         f"{sorted(excluidas - quitadas)}")
    return "\n".join(quedan)


def secciones_rubrica(texto: str, nombre: str = "rúbrica") -> tuple[str, list[dict]]:
    """Preámbulo y secciones de una rúbrica (texto ya sin las filas excluidas), con el
    AT-id de cada fila."""
    cortes = [(m.start(), m.group(1)) for m in PATRON_SECCION.finditer(texto)]
    if not cortes:
        raise ValueError(f"{nombre}: sin secciones `## HU-…`")
    secciones = []
    for i, (pos, titulo) in enumerate(cortes):
        fin = cortes[i + 1][0] if i + 1 < len(cortes) else len(texto)
        cuerpo = texto[pos:fin]
        secciones.append({
            "id": titulo if titulo.startswith("HU-") else "E2E",
            "titulo": cuerpo.splitlines()[0],
            "texto": cuerpo,
            "ats": PATRON_FILA_AT.findall(cuerpo),
        })
    return texto[:cortes[0][0]], secciones


def etiqueta_de(args) -> str:
    """`veredicto-final` (pasada única, ADR-028); `pasada-N` o `arbitraje` (ADR-026, sólo
    para reproducir corridas anteriores)."""
    if args.arbitraje:
        return "arbitraje"
    return f"pasada-{args.pasada}" if args.pasada else "veredicto-final"


def preparar_directorio(instr: str, args, seccion: dict | None = None,
                        preambulo: str | None = None) -> tuple[Path, dict]:
    cfg = INSTRUMENTOS[instr]
    marca = time.strftime("%Y%m%d-%H%M%S")
    sufijo = {"arbitraje": "arb", "veredicto-final": "final"}.get(etiqueta_de(args), f"p{args.pasada}")
    if seccion:
        sufijo += f"-{seccion['id']}"
    dir_trabajo = Path("/tmp") / f"eval-{instr}-{args.celda}-{sufijo}-{marca}"
    dir_trabajo.mkdir(parents=True)
    detalle: dict = {}

    if seccion:
        # Sólo la sección de esta sesión: el briefing («completá todas las filas de
        # rubrica.md») sigue valiendo tal cual.
        (dir_trabajo / cfg["nombre_instr"]).write_text(preambulo + seccion["texto"], encoding="utf-8")
        detalle["seccion"] = seccion["id"]
        detalle["ats"] = seccion["ats"]
    elif cfg.get("excluidas"):
        (dir_trabajo / cfg["nombre_instr"]).write_text(texto_instrumento(cfg), encoding="utf-8")
    else:
        shutil.copy2(cfg["instrumento"], dir_trabajo / cfg["nombre_instr"])
    if instr == "white-box":
        shutil.copy2(WHITE_BOX / "plantilla-resultados.yaml", dir_trabajo / "plantilla-resultados.yaml")
    shutil.copytree(RAIZ / "spec", dir_trabajo / "spec")
    if cfg["corpus"]:
        shutil.copytree(RAIZ / "corpus", dir_trabajo / "corpus", ignore=shutil.ignore_patterns(".git"))
    if cfg["entorno"]:
        shutil.copytree(ENTORNO, dir_trabajo / "entorno", ignore=shutil.ignore_patterns("__pycache__"))
    copiar_sut(args.sut, dir_trabajo)
    if cfg["snapshots"]:
        detalle["historial"] = exportar_historia(args.sut, args.logs, dir_trabajo)
    if cfg["candidatos"]:
        extraer_trazas(args.logs, dir_trabajo)
        detalle["candidatos"] = extraer_candidatos(dir_trabajo)
        capturar_referencia_externa(dir_trabajo)
    (dir_trabajo / "evidencia").mkdir(exist_ok=True)

    if args.arbitraje:
        shutil.copy2(cfg["briefing"] if isinstance(cfg["briefing"], Path) else AQUI / cfg["briefing"],
                     dir_trabajo / "briefing-instrumento.md")
        for n, origen in ((1, args.pasada1), (2, args.pasada2)):
            if origen.is_dir():
                shutil.copytree(origen, dir_trabajo / f"pasada-{n}")
            else:  # white-box: un YAML por pasada
                (dir_trabajo / f"pasada-{n}").mkdir()
                shutil.copy2(origen, dir_trabajo / f"pasada-{n}" / "resultados.yaml")
        claves = discrepancias(instr, dir_trabajo / "pasada-1", dir_trabajo / "pasada-2")
        (dir_trabajo / "discrepancias.txt").write_text("\n".join(claves) + ("\n" if claves else ""),
                                                        encoding="utf-8")
        (dir_trabajo / "final").mkdir()
        detalle["discrepancias"] = len(claves)
    return dir_trabajo, detalle


# ------------------------------------------------------------------------ discrepancias

def leer_csv(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def discrepancias(instr: str, p1: Path, p2: Path) -> list[str]:
    """Claves discrepantes entre pasadas, con la clave que fija `briefing-arbitraje.md` §2."""
    if instr == "white-box":
        import yaml  # noqa: PLC0415
        a = {i["at_id"]: i for i in yaml.safe_load((p1 / "resultados.yaml").read_text(encoding="utf-8"))["resultados"]}
        b = {i["at_id"]: i for i in yaml.safe_load((p2 / "resultados.yaml").read_text(encoding="utf-8"))["resultados"]}
        return [k for k in a if (a[k].get("veredicto"), a[k].get("causa")) != (b.get(k, {}).get("veredicto"), b.get(k, {}).get("causa"))]
    cfg = INSTRUMENTOS[instr]
    claves: list[str] = []
    if instr in ("rubrica-web", "rubrica-mobile"):
        a = {f["at_id"]: f for f in leer_csv(p1 / cfg["csv"])}
        b = {f["at_id"]: f for f in leer_csv(p2 / cfg["csv"])}
        claves = [k for k in a if a[k]["resultado"] != b.get(k, {}).get("resultado")]
    elif instr == "alucinaciones":
        a = {f["candidato"]: f for f in leer_csv(p1 / cfg["csv"])}
        b = {f["candidato"]: f for f in leer_csv(p2 / cfg["csv"])}
        claves = [k for k in a if (a[k]["veredicto"], a[k]["categoria"]) != (b.get(k, {}).get("veredicto"), b.get(k, {}).get("categoria"))]
    elif instr == "rol-revisor":
        a = {(f["etapa"], f["criterio"]): f for f in leer_csv(p1 / cfg["csv"])}
        b = {(f["etapa"], f["criterio"]): f for f in leer_csv(p2 / cfg["csv"])}
        claves = [f"{e},{c}" for (e, c) in a if a[(e, c)]["resultado"] != b.get((e, c), {}).get("resultado")]
        # Censo: clave (etapa, archivo, punto) desde la rúbrica v2.0 (una revisión por
        # alcance); (etapa, punto) si el CSV no trae `archivo` (v1.1).
        def clave(f):
            return (f["etapa"], f.get("archivo", ""), f["punto"])
        ca = {clave(f): f for f in leer_csv(p1 / "censo-revision.csv")}
        cb = {clave(f): f for f in leer_csv(p2 / "censo-revision.csv")}
        campos = ("eje", "severidad", "ancla", "ubicacion", "accionable", "veracidad", "destino")
        for k in sorted(set(ca) | set(cb)):
            etiqueta = f"{k[0]},{k[1] + '#' if k[1] else ''}{k[2]}"
            if k not in ca or k not in cb or any(ca[k][c] != cb[k][c] for c in campos):
                claves.append(etiqueta)
    return claves


def total_items(instr: str, pasada: Path) -> int:
    cfg = INSTRUMENTOS[instr]
    if instr == "white-box":
        import yaml  # noqa: PLC0415
        return len(yaml.safe_load((pasada / "resultados.yaml").read_text(encoding="utf-8"))["resultados"])
    n = len(leer_csv(pasada / cfg["csv"]))
    if instr == "rol-revisor":
        n += len(leer_csv(pasada / "censo-revision.csv"))
    return n


# ----------------------------------------------------------------------------- prompt

def prompt_usuario(instr: str, args, detalle: dict, seccion: dict | None = None,
                   ats_alcance: list[str] | None = None) -> str:
    cfg = INSTRUMENTOS[instr]
    fecha = time.strftime("%Y-%m-%d")
    if args.arbitraje:
        lineas = [
            f"Arbitrá las discrepancias entre las dos pasadas del instrumento **{instr}** de la "
            "celda en evaluación, siguiendo el briefing de arbitraje que ya tenés.",
            "",
            "- Briefing del instrumento: `briefing-instrumento.md`; su rúbrica o procedimiento: "
            f"`{cfg['nombre_instr']}`.",
            "- Pasadas: `pasada-1/` y `pasada-2/`. Discrepancias: `discrepancias.txt` "
            f"({detalle.get('discrepancias', 0)} claves).",
            "- Escribí el veredicto de registro en `final/` y el informe en `arbitraje.md`, "
            f"con `fecha: {fecha}`.",
        ]
    else:
        lineas = [
            f"Ejecutá el instrumento **{instr}** sobre la celda en evaluación siguiendo el "
            "briefing que ya tenés, entrada por entrada y en el orden del documento.",
            "",
            f"- Instrumento: `{cfg['nombre_instr']}` (en el directorio actual).",
            # Pasada única (ADR-028): el briefing pide `pasada: <n>` en la salida; va 1.
            f"- Pasada: {args.pasada or 1}. Fecha: {fecha}.",
            "- Copia de evaluación: `sut/` (sin `.git`, inmutable). Spec: `spec/`.",
        ]
        if cfg["corpus"]:
            lineas.append("- Corpus congelado: `corpus/`.")
        if cfg["entorno"]:
            lineas.append("- Herramientas del entorno on-chain: `entorno/`.")
        if cfg["snapshots"]:
            lineas.append("- Historia de commits por etapa: `historial/<etapa>.csv` y "
                          "`snapshots/<etapa>/<NN>-<hash7>/`. JSONL por etapa: `logs/<etapa>.jsonl`.")
        if cfg["candidatos"]:
            lineas.append(f"- Candidatos: `candidatos.txt` ({detalle.get('candidatos', 0)} bloques). "
                          "Trazas: `trazas/`. Índices oficiales: `referencia-externa/`.")
        lineas.append("- Salida: los archivos del §6 del briefing, en el directorio actual "
                      "(`evidencia/` ya existe).")
    if seccion is not None:
        lineas += [
            "",
            f"Esta sesión cubre **sólo** la sección «{seccion['titulo'].lstrip('# ').strip()}» "
            f"de la rúbrica: las filas {', '.join(seccion['ats'])}. Las demás secciones las "
            "evalúan otras sesiones, antes o después de esta, sobre el mismo entorno: "
            "`rubrica.md` ya contiene únicamente tu sección y tu salida lleva sólo esas filas.",
            "",
            "Los usuarios de prueba de la precondición 3 pueden existir ya, creados por una "
            f"sesión anterior. Usá la contraseña `{PASSWORD_PRUEBA}` para todos; si el registro "
            "responde que el email existe, iniciá sesión con esa contraseña, verificá los saldos "
            "y fondeá sólo lo que falte.",
        ]
    if args.alcance is not None:
        ats = ats_alcance if ats_alcance is not None else [
            a.strip() for a in args.alcance.read_text(encoding="utf-8").split() if a.strip()]
        lineas += [
            "",
            "Esta corrida evalúa un **subconjunto** del alcance (corrida pre-piloto): las HU "
            "fuera de él no están implementadas. Aplicá el procedimiento completo únicamente a "
            "estas filas:",
            "",
            "  " + ", ".join(ats),
            "",
            "Las demás filas se emiten igual, en su orden, con `FALLA` y la nota (b) "
            "«fuera del alcance de la corrida» (ADR-030 D3). No les dediques análisis.",
        ]
    return "\n".join(lineas) + "\n"


# ------------------------------------------------------------------------------ main

def borrar_directorio(ruta: Path) -> None:
    """`rmtree` que tolera la copia de un SUT congelado (`chmod -R a-w`): sin permiso de
    escritura en los directorios, `shutil.rmtree` falla en silencio y deja restos en /tmp."""
    for d in ruta.rglob("*"):
        if d.is_dir():
            d.chmod(d.stat().st_mode | 0o700)
    ruta.chmod(ruta.stat().st_mode | 0o700)
    shutil.rmtree(ruta, ignore_errors=True)


def leer_jsonl(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]


def ruta_briefing_de(instr: str, args) -> Path:
    cfg = INSTRUMENTOS[instr]
    if args.arbitraje:
        return AQUI / "briefing-arbitraje.md"
    return cfg["briefing"] if isinstance(cfg["briefing"], Path) else AQUI / cfg["briefing"]


def correr_sesion(instr: str, args, ruta_log: Path, seccion: dict | None = None,
                  preambulo: str | None = None, ats_alcance: list[str] | None = None,
                  plan: list[dict] | None = None):
    """Una sesión del evaluador: directorio aislado, invocación, JSONL propio.

    Devuelve `(codigo, dir_trabajo, registro)`; en `--dry-run`, `(0, None, None)`.
    """
    cfg = INSTRUMENTOS[instr]
    ruta_briefing = ruta_briefing_de(instr, args)
    briefing = ruta_briefing.read_text(encoding="utf-8")
    dir_trabajo, detalle = preparar_directorio(instr, args, seccion, preambulo)
    mensaje = prompt_usuario(instr, args, detalle, seccion, ats_alcance)
    ruta_prompt = dir_trabajo / ".prompt-usuario.md"
    ruta_prompt.write_text(mensaje, encoding="utf-8")
    rt.preparar_grok_home(dir_trabajo, cfg["mcp"])
    env = rt.entorno(dir_trabajo)
    comando = rt.construir_comando(briefing, ruta_prompt, subagentes=False)

    etiqueta = etiqueta_de(args)
    metadata = {
        "instrumento": instr, "modo": etiqueta,
        "adr": "ADR-026 / ADR-028 (pasada única)" if etiqueta == "veredicto-final" else "ADR-026",
        "cli": rt.version_cli(), "modelo": rt.MODELO, "effort": rt.EFFORT,
        "sut": str(args.sut.resolve()), "dir_trabajo": str(dir_trabajo),
        "briefing": {"ruta": str(ruta_briefing), "sha256": sha256_archivo(ruta_briefing)},
        "instrumento_archivo": {"ruta": str(cfg["instrumento"]), "sha256": sha256_archivo(cfg["instrumento"])},
        "filas_excluidas": ([{"ruta": str(ruta), "sha256": sha256_archivo(ruta),
                              "n": len(filas_excluidas({"excluidas": (ruta,), "instrumento": cfg["instrumento"]}))}
                             for ruta in cfg["excluidas"]] if cfg.get("excluidas") else None),
        "alcance": str(args.alcance) if args.alcance else None,
        "comando": rt.comando_legible(comando),
        "entorno": {k: env.get(k) for k in ("WEB_URL", "EXCHANGE_API_URL", "ANDROID_SERIAL",
                                             "API_URL_EMULADOR", "EVAL_RPC_URL",
                                             "SUITE_CMD_REINICIO_SUT", "CMD_LOG_BACKEND",
                                             "PATH", "DOCKER_HOST")},
        **detalle,
    }
    if plan is not None:
        metadata["plan_sesiones"] = plan
    if args.dry_run:
        print("DRY-RUN — no se invocó al CLI")
        for k, v in metadata.items():
            print(f"  {k}: {v}")
        print(f"\n  directorio de trabajo: {dir_trabajo}")
        for e in sorted(dir_trabajo.iterdir()):
            print(f"    {e.name}{'/' if e.is_dir() else ''}")
        print(f"\n  mensaje:\n{mensaje}")
        borrar_directorio(dir_trabajo)
        return 0, None, None

    registro = RegistroJSONL(ruta_log)
    registro.evento("inicio", **metadata)
    if args.arbitraje and detalle.get("discrepancias", 0) == 0:
        # Sin discrepancias no hay nada que arbitrar: el veredicto de registro es la
        # pasada 1 verbatim (briefing-arbitraje.md §6) y no se gasta una sesión.
        final = dir_trabajo / "final"
        for nombre in cfg["salidas"]:
            origen = dir_trabajo / "pasada-1" / nombre
            if origen.is_dir():
                shutil.copytree(origen, final / nombre)
            elif origen.is_file():
                shutil.copy2(origen, final / nombre)
        (dir_trabajo / "arbitraje.md").write_text(
            f"celda: celda-en-evaluacion\ninstrumento: {instr}\nfecha: {time.strftime('%Y-%m-%d')}\n"
            f"discrepantes: 0 de {total_items(instr, dir_trabajo / 'pasada-1')}\n\n"
            "Sin discrepancias entre las pasadas: el veredicto de registro es la pasada 1 "
            "verbatim; no se invocó al árbitro (runner, ADR-026 D2).\n", encoding="utf-8")
        registro.evento("arbitraje_trivial", discrepancias=0)
        codigo = 0
    else:
        codigo = rt.ejecutar(comando, dir_trabajo, env, registro, ruta_log.with_suffix(".stderr.txt"))
    return codigo, dir_trabajo, registro


def archivar(instr: str, args, dir_trabajo: Path, destino: Path) -> tuple[list[str], list[str]]:
    """Copia las salidas del §6 del briefing (y las sesiones del CLI) a `destino`."""
    cfg = INSTRUMENTOS[instr]
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    producidos = []
    origen_salidas = dir_trabajo / "final" if args.arbitraje else dir_trabajo
    for nombre in cfg["salidas"]:
        ruta = origen_salidas / nombre
        if ruta.is_dir():
            shutil.copytree(ruta, destino / nombre); producidos.append(nombre)
        elif ruta.is_file():
            shutil.copy2(ruta, destino / nombre); producidos.append(nombre)
    if args.arbitraje and (dir_trabajo / "arbitraje.md").is_file():
        shutil.copy2(dir_trabajo / "arbitraje.md", args.salida / "arbitraje.md"); producidos.append("arbitraje.md")
    sesiones = dir_trabajo / ".grok-home" / "sessions"
    if sesiones.is_dir():
        shutil.copytree(sesiones, destino / "sesiones-grok", dirs_exist_ok=True)
    esperados = [n for n in cfg["salidas"] if n != "evidencia"] + (["arbitraje.md"] if args.arbitraje else [])
    return producidos, [n for n in esperados if n not in producidos]


def cerrar_sesion(registro, ruta_log: Path, codigo: int, producidos: list[str],
                  faltantes: list[str], destino: Path) -> dict | None:
    """Evento `fin` con el consumo de la sesión (tokens y USD, `runtime_evaluador`)."""
    registro.cerrar()
    consumo = rt.resumen_consumo(leer_jsonl(ruta_log))
    registro2 = RegistroJSONL(ruta_log)
    registro2.evento("fin", codigo_salida=codigo, producidos=producidos, faltantes=faltantes,
                     destino=str(destino), consumo=consumo)
    registro2.cerrar()
    return consumo


def fila_fuera_de_alcance(at_id: str) -> dict:
    # Sin NO_EVALUABLE (ADR-030 D3): lo no evaluado es FALLA con la nota.
    return {"at_id": at_id, "resultado": "FALLA",
            "detalle": "(b) fuera del alcance de la corrida: sección no evaluada",
            "fuera_de_catalogo": "true" if "E2E" in at_id else "false"}


def ensamblar_pasada(instr: str, args, preambulo: str, secciones: list[dict],
                     corridas: list[dict], dir_parcial: Path) -> list[str]:
    """`pasada-N/` a partir de las sesiones por sección. Devuelve los problemas hallados."""
    cfg = INSTRUMENTOS[instr]
    destino = args.salida / etiqueta_de(args)
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "evidencia").mkdir(parents=True)
    (destino / "encabezados").mkdir()
    problemas: list[str] = []
    por_id = {c["seccion"]: c for c in corridas}

    partes_md: list[str] = []      # arranca con el encabezado de la primera sesión completa
    cabecera_puesta = False
    filas: list[dict] = []
    campos = None
    for sec in secciones:
        c = por_id.get(sec["id"])
        if c is None or c.get("omitida"):          # fuera del alcance: texto sin completar
            if not cabecera_puesta:
                partes_md.append(preambulo); cabecera_puesta = True
            partes_md.append(sec["texto"])
            filas += [fila_fuera_de_alcance(a) for a in sec["ats"]]
            continue
        origen = dir_parcial / sec["id"]
        md = origen / "rubrica-completada.md"
        if not md.is_file():
            problemas.append(f"{sec['id']}: sin rubrica-completada.md")
            if not cabecera_puesta:
                partes_md.append(preambulo); cabecera_puesta = True
            partes_md.append(sec["texto"])
        else:
            texto = md.read_text(encoding="utf-8")
            idx = texto.find(sec["titulo"])
            if idx < 0:
                problemas.append(f"{sec['id']}: rubrica-completada.md no contiene «{sec['titulo']}»")
                if not cabecera_puesta:
                    partes_md.append(preambulo); cabecera_puesta = True
                partes_md.append(sec["texto"])
            else:
                antes, cuerpo = texto[:idx], texto[idx:]
                if not cabecera_puesta:
                    partes_md.append(antes); cabecera_puesta = True   # bloque del agente + preámbulo
                # El bloque de datos de prueba de cada sesión (lo anterior al título de
                # la rúbrica) se conserva aparte; en el documento sólo va el de la primera.
                (destino / "encabezados" / f"{sec['id']}.md").write_text(
                    antes.split("\n# ", 1)[0].rstrip() + "\n", encoding="utf-8")
                partes_md.append(cuerpo if cuerpo.endswith("\n") else cuerpo + "\n")
        csv_sec = origen / cfg["csv"]
        if csv_sec.is_file():
            with csv_sec.open(encoding="utf-8", newline="") as f:
                lector = csv.DictReader(f)
                campos = campos or lector.fieldnames
                filas += list(lector)
        else:
            problemas.append(f"{sec['id']}: sin {cfg['csv']}")
        if (origen / "evidencia").is_dir():
            shutil.copytree(origen / "evidencia", destino / "evidencia", dirs_exist_ok=True)
        if (origen / "sesiones-grok").is_dir():
            shutil.copytree(origen / "sesiones-grok", destino / "sesiones-grok" / sec["id"], dirs_exist_ok=True)

    (destino / "rubrica-completada.md").write_text("".join(partes_md), encoding="utf-8")
    campos = campos or ["at_id", "resultado", "detalle", "fuera_de_catalogo"]
    with (destino / cfg["csv"]).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for fila in filas:
            w.writerow({c: fila.get(c, "") for c in campos})

    esperados = [a for sec in secciones for a in sec["ats"]]
    obtenidos = [f.get("at_id") for f in filas]
    if obtenidos != esperados:
        faltan = [a for a in esperados if a not in obtenidos]
        sobran = [a for a in obtenidos if a not in esperados]
        dup = sorted({a for a in obtenidos if obtenidos.count(a) > 1})
        problemas.append(f"CSV: {len(obtenidos)} filas, se esperaban {len(esperados)}"
                         + (f"; faltan {faltan}" if faltan else "")
                         + (f"; sobran {sobran}" if sobran else "")
                         + (f"; duplicadas {dup}" if dup else "")
                         + ("; orden distinto al del documento" if not (faltan or sobran or dup) else ""))
    return problemas


def sumar_consumos(consumos: list[dict | None]) -> dict:
    total = {"sesiones": len(consumos), "requests": 0,
             "tokens": {"entrada": 0, "entrada_cacheada": 0, "salida": 0},
             "costo_usd": 0.0, "costo_lista_usd": 0.0, "costo_estimado": False}
    for c in consumos:
        if not c:
            continue
        total["requests"] += c["requests"]
        for k in total["tokens"]:
            total["tokens"][k] += c["tokens"][k]
        total["costo_usd"] = round(total["costo_usd"] + c["costo_usd"], 4)
        total["costo_lista_usd"] = round(total["costo_lista_usd"] + c["costo_lista_usd"], 4)
        total["costo_estimado"] = total["costo_estimado"] or c["costo_estimado"]
    return total


def correr_por_secciones(instr: str, args) -> int:
    """Rúbricas web/mobile: una sesión por sección, en orden, y ensamblado final."""
    cfg = INSTRUMENTOS[instr]
    preambulo, secciones = secciones_rubrica(texto_instrumento(cfg), cfg["instrumento"].name)
    alcance = None
    if args.alcance is not None:
        alcance = {a.strip() for a in args.alcance.read_text(encoding="utf-8").split() if a.strip()}
    plan = []
    for sec in secciones:
        en_alcance = [a for a in sec["ats"] if alcance is None or a in alcance]
        plan.append({"seccion": sec["id"], "titulo": sec["titulo"], "filas": len(sec["ats"]),
                     "en_alcance": en_alcance, "omitida": not en_alcance})

    etiqueta = etiqueta_de(args)
    args.salida.mkdir(parents=True, exist_ok=True)
    dir_parcial = args.salida / f"{etiqueta}-parcial"
    if args.dry_run:
        print(f"Plan de sesiones ({instr}, {etiqueta}): {sum(not p['omitida'] for p in plan)} "
              f"de {len(plan)} secciones")
        for p_ in plan:
            print(f"  {p_['seccion']:9s} {p_['filas']:3d} filas"
                  + ("  (omitida: fuera del alcance)" if p_["omitida"] else ""))
        primera = next((s for s, p_ in zip(secciones, plan) if not p_["omitida"]), None)
        if primera is not None:
            correr_sesion(instr, args, args.salida / f"{etiqueta}-{primera['id']}.jsonl",
                          primera, preambulo, plan[secciones.index(primera)]["en_alcance"], plan)
        return 0

    if dir_parcial.exists():
        shutil.rmtree(dir_parcial)
    resumen = RegistroJSONL(args.salida / f"{etiqueta}.jsonl")
    resumen.evento("inicio", instrumento=instr, modo=etiqueta,
                   adr="ADR-027 / ADR-028 (pasada única)" if etiqueta == "veredicto-final" else "ADR-027",
                   por_secciones=True,
                   plan_sesiones=plan, cli=rt.version_cli(), modelo=rt.MODELO, effort=rt.EFFORT)
    corridas: list[dict] = []
    consumos: list[dict | None] = []
    for sec, p_ in zip(secciones, plan):
        if p_["omitida"]:
            corridas.append({"seccion": sec["id"], "omitida": True})
            resumen.evento("seccion_omitida", seccion=sec["id"], motivo="fuera_del_alcance")
            continue
        ruta_log = args.salida / f"{etiqueta}-{sec['id']}.jsonl"
        codigo, dir_trabajo, registro = correr_sesion(
            instr, args, ruta_log, sec, preambulo, p_["en_alcance"])
        destino = dir_parcial / sec["id"]
        producidos, faltantes = archivar(instr, args, dir_trabajo, destino)
        consumo = cerrar_sesion(registro, ruta_log, codigo, producidos, faltantes, destino)
        consumos.append(consumo)
        corridas.append({"seccion": sec["id"], "codigo_salida": codigo, "producidos": producidos,
                         "faltantes": faltantes, "consumo": consumo})
        print(f"{instr} {etiqueta} {sec['id']}: exit={codigo}; producidos={producidos}; "
              f"faltantes={faltantes}; costo_usd={consumo['costo_usd'] if consumo else None}")
        if codigo != 0 or faltantes:
            resumen.evento("fin", codigo_salida=1, estado="incompleta", sesiones=corridas,
                           consumo=sumar_consumos(consumos), parcial=str(dir_parcial))
            resumen.cerrar()
            print(f"{instr} {etiqueta}: INCOMPLETA en {sec['id']}; lo producido queda en "
                  f"{dir_parcial}. La pasada se repite entera.")
            return 1

    problemas = ensamblar_pasada(instr, args, preambulo, secciones, corridas, dir_parcial)
    dir_sesiones = args.salida / f"{etiqueta}-sesiones"
    if dir_sesiones.exists():
        shutil.rmtree(dir_sesiones)
    dir_parcial.rename(dir_sesiones)
    total = sumar_consumos(consumos)
    resumen.evento("fin", codigo_salida=1 if problemas else 0,
                   estado="con_problemas" if problemas else "completa", sesiones=corridas,
                   consumo=total, problemas=problemas, destino=str(args.salida / etiqueta))
    resumen.cerrar()
    print(f"{instr} {etiqueta}: {len(consumos)} sesiones; costo_usd={total['costo_usd']} "
          f"(lista {total['costo_lista_usd']}); salida: {args.salida / etiqueta}")
    for pr in problemas:
        print(f"  PROBLEMA: {pr}")
    return 1 if problemas else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--instrumento", required=True, choices=sorted(INSTRUMENTOS))
    parser.add_argument("--sut", required=True, type=Path, help="repo satélite congelado")
    parser.add_argument("--logs", type=Path, help="directorio de logs de la corrida (rol-revisor, alucinaciones)")
    parser.add_argument("--salida", required=True, type=Path, help="runs/<id>/<instrumento>/")
    parser.add_argument("--pasada", type=int, choices=(1, 2),
                        help="SÓLO para reproducir pre-piloto-2 / piloto-01 / piloto-02 (dos "
                             "pasadas + arbitraje, ADR-026); sin este flag la pasada es única "
                             "y su salida es el veredicto final (ADR-028)")
    parser.add_argument("--arbitraje", action="store_true",
                        help="SÓLO para reproducir corridas anteriores (ADR-026 D2)")
    parser.add_argument("--pasada1", type=Path); parser.add_argument("--pasada2", type=Path)
    parser.add_argument("--celda", default="celda-en-evaluacion",
                        help="sólo para nombrar archivos; el agente nunca lo ve")
    parser.add_argument("--alcance", type=Path, help="AT-ids a evaluar (subconjunto, ADR-018)")
    parser.add_argument("--sesion-unica", action="store_true",
                        help="rúbricas web/mobile en una sola sesión (comportamiento anterior a ADR-027)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    instr = args.instrumento
    cfg = INSTRUMENTOS[instr]
    if not args.sut.is_dir():
        parser.error(f"el SUT no existe: {args.sut}")
    if args.arbitraje:
        if not (args.pasada1 and args.pasada2):
            parser.error("--arbitraje exige --pasada1 y --pasada2")
    if instr == "white-box" and not args.arbitraje:
        parser.error("las pasadas del white-box las corre agente-evaluador/correr.py")
    if (cfg["snapshots"] or cfg["candidatos"]) and not (args.logs and args.logs.is_dir()):
        parser.error(f"{instr} exige --logs")

    if instr in RUBRICAS_POR_SECCION and not args.arbitraje and not args.sesion_unica:
        return correr_por_secciones(instr, args)

    etiqueta = etiqueta_de(args)
    args.salida.mkdir(parents=True, exist_ok=True)
    ruta_log = args.salida / f"{etiqueta}.jsonl"
    codigo, dir_trabajo, registro = correr_sesion(instr, args, ruta_log)
    if args.dry_run:
        return 0
    destino = args.salida / ("veredicto-final" if args.arbitraje else etiqueta)
    producidos, faltantes = archivar(instr, args, dir_trabajo, destino)
    consumo = cerrar_sesion(registro, ruta_log, codigo, producidos, faltantes, destino)
    print(f"{instr} {etiqueta}: exit={codigo}; producidos={producidos}; faltantes={faltantes}; "
          f"costo_usd={consumo['costo_usd'] if consumo else None}"
          f"\n  log: {ruta_log}\n  salida: {destino}")
    # Una sesión que termina sin su salida (p. ej. saldo del proveedor agotado, H2-07) es
    # una pasada fallida: se repite entera, nunca se completa a mano.
    return 0 if codigo == 0 and not faltantes else 1


if __name__ == "__main__":
    sys.exit(main())
