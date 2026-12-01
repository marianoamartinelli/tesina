#!/usr/bin/env python3
"""Métricas de código de una corrida del experimento wallet.

Uso:
    python3 metricas.py <repo> [--salida archivo.json] [--ejecutar-tests]
                        [--timeout-tests 900] [--permitir-versiones]

Mide sobre los `.py` del agente: los mismos archivos que recorre dependencias.py (fuera
`spec/`, `.git/`, `.pipeline/`, `__pycache__/` y los directorios vendorizados). Código de
terceros y `spec/` nunca cuentan.

- archivos y líneas efectivas: líneas con al menos un token que no sea comentario,
  blanco ni docstring (`tokenize` + `ast`, de la biblioteca estándar).
- funciones, complejidad ciclomática promedio y p90 (nearest-rank, ⌈0,9·n⌉): lizard,
  la misma definición que evaluacion/metricas-estaticas/medir.sh.
- duplicación: jscpd con sus parámetros por defecto (min-tokens 50), como medir.sh, pero
  sólo sobre los `.py` del agente y sin leer `.gitignore`, para que mida exactamente los
  archivos de las demás métricas. `% de líneas duplicadas` = `statistics.total.percentage`.
- lint: ruff con `ruff.toml` de este directorio, que reemplaza cualquier configuración
  del repo. Se cuentan violaciones totales y por regla.
- cobertura de los tests propios: `coverage run --source=. --omit=tests/*
  -m unittest discover -s tests` sobre una copia del repo, % de líneas. Ejecuta código
  del agente: sólo corre dentro de la imagen de medición (`TESINA_MEDICION=1`, sin red)
  o con `--ejecutar-tests`. `null` con motivo si no hay `tests/`, si no corre ningún
  test, si se agota el tiempo o si falta coverage. Tests que fallan no anulan la medición:
  se registran ejecutados, fallas y errores junto al porcentaje.

Las versiones instaladas se comparan con requirements.txt (y jscpd con la fijada en
Dockerfile.medicion); si difieren, aborta con exit 3 salvo `--permitir-versiones`, que
queda en la salida. Salida JSON por stdout o `--salida`. Lo que no se pudo medir va
`null` con su motivo en `motivos`, nunca 0.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import importlib.metadata
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from dependencias import recorrer  # noqa: E402

RUFF_TOML = AQUI / "ruff.toml"
JSCPD_FIJADA = "5.0.11"
TOKENS_NO_CODIGO = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
                    tokenize.DEDENT, tokenize.ENDMARKER, tokenize.ENCODING}


# --- versiones ---------------------------------------------------------------------


def versiones_fijadas() -> dict[str, str]:
    fijadas = {"jscpd": JSCPD_FIJADA}
    for cruda in (AQUI / "requirements.txt").read_text(encoding="utf-8").splitlines():
        linea = cruda.split("#")[0].strip()
        if "==" in linea:
            nombre, version = linea.split("==", 1)
            fijadas[nombre.strip()] = version.strip()
    return fijadas


def _version_pip(nombre: str) -> str | None:
    try:
        return importlib.metadata.version(nombre)
    except importlib.metadata.PackageNotFoundError:
        return None


def _version_cli(comando: list[str]) -> str | None:
    if shutil.which(comando[0]) is None:
        return None
    try:
        salida = subprocess.run(comando, capture_output=True, text=True, timeout=30, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"\d+\.\d+\.\d+", salida)
    return m.group(0) if m else None


def versiones_instaladas() -> dict[str, str | None]:
    return {
        "lizard": _version_pip("lizard"),
        "ruff": _version_cli(["ruff", "--version"]),
        "coverage": _version_pip("coverage"),
        "jscpd": _version_cli(["jscpd", "--version"]),
    }


# --- líneas efectivas ----------------------------------------------------------------


def lineas_docstring(arbol: ast.AST) -> set[int]:
    lineas = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            cuerpo = nodo.body
            if (cuerpo and isinstance(cuerpo[0], ast.Expr) and isinstance(cuerpo[0].value, ast.Constant)
                    and isinstance(cuerpo[0].value.value, str)):
                lineas.update(range(cuerpo[0].lineno, cuerpo[0].end_lineno + 1))
    return lineas


def lineas_efectivas(fuente: bytes) -> int | None:
    """Líneas con código: algún token que no sea comentario ni blanco, fuera de docstrings.
    None si el archivo no tokeniza o no parsea."""
    try:
        docstrings = lineas_docstring(ast.parse(fuente))
        con_codigo = set()
        for tok in tokenize.tokenize(io.BytesIO(fuente).readline):
            if tok.type in TOKENS_NO_CODIGO:
                continue
            con_codigo.update(range(tok.start[0], tok.end[0] + 1))
    except (SyntaxError, tokenize.TokenError, ValueError):
        return None
    return len(con_codigo - docstrings)


def p90_nearest_rank(valores: list[int]) -> int | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    return ordenados[math.ceil(0.9 * len(ordenados)) - 1]


# --- herramientas ------------------------------------------------------------------


def medir_lizard(archivos: list[Path], motivos: dict) -> dict:
    try:
        import lizard
    except ImportError:
        motivos["complejidad"] = "lizard no instalado en este intérprete"
        return {"funciones": None, "ccn_promedio": None, "ccn_p90": None}
    ccn = []
    for archivo in archivos:
        ccn += [f.cyclomatic_complexity for f in lizard.analyze_file(str(archivo)).function_list]
    if not ccn:
        motivos["complejidad"] = "lizard no encontró funciones"
        return {"funciones": 0, "ccn_promedio": None, "ccn_p90": None}
    return {"funciones": len(ccn), "ccn_promedio": round(sum(ccn) / len(ccn), 2),
            "ccn_p90": p90_nearest_rank(ccn)}


def medir_jscpd(repo: Path, archivos: list[Path], motivos: dict) -> dict:
    nulo = {"duplicacion_pct": None, "duplicacion": None}
    if shutil.which("jscpd") is None:
        motivos["duplicacion"] = "jscpd no instalado"
        return nulo
    if not archivos:
        motivos["duplicacion"] = "sin archivos .py"
        return nulo
    with tempfile.TemporaryDirectory() as tmp:
        comando = ["jscpd", "--format", "python", "--reporters", "json", "--output", tmp,
                   "--no-gitignore", *[str(a.relative_to(repo)) for a in archivos]]
        proc = subprocess.run(comando, cwd=repo, capture_output=True, text=True, timeout=600,
                          check=False)
        reporte = Path(tmp) / "jscpd-report.json"
        if not reporte.is_file():
            motivos["duplicacion"] = f"jscpd sin reporte (exit {proc.returncode}): {proc.stderr.strip()[:300]}"
            return nulo
        total = json.loads(reporte.read_text(encoding="utf-8"))["statistics"]["total"]
    return {
        "duplicacion_pct": round(float(total["percentage"]), 2),
        "duplicacion": {"clones": total.get("clones"), "lineas_duplicadas": total.get("duplicatedLines"),
                        "lineas": total.get("lines"), "archivos": total.get("sources")},
    }


def medir_ruff(repo: Path, archivos: list[Path], motivos: dict) -> dict:
    nulo = {"violaciones": None, "por_regla": None}
    if shutil.which("ruff") is None:
        motivos["lint"] = "ruff no instalado"
        return nulo
    if not archivos:
        return {"violaciones": 0, "por_regla": {}}
    comando = ["ruff", "check", "--config", str(RUFF_TOML), "--no-cache", "--output-format", "json",
               "--exit-zero", *[str(a.relative_to(repo)) for a in archivos]]
    proc = subprocess.run(comando, cwd=repo, capture_output=True, text=True, timeout=600,
                          check=False)
    try:
        hallazgos = json.loads(proc.stdout)
    except json.JSONDecodeError:
        motivos["lint"] = f"ruff no devolvió JSON (exit {proc.returncode}): {proc.stderr.strip()[:300]}"
        return nulo
    por_regla: dict[str, int] = {}
    for h in hallazgos:
        codigo = h.get("code") or "sin-codigo"   # errores de sintaxis vienen sin código
        por_regla[codigo] = por_regla.get(codigo, 0) + 1
    return {"violaciones": len(hallazgos), "por_regla": dict(sorted(por_regla.items()))}


RE_RAN = re.compile(r"^Ran (\d+) tests? in", re.M)
RE_FALLO = re.compile(r"^FAILED \((.*)\)$", re.M)


def resumen_unittest(texto: str) -> dict:
    ran = RE_RAN.findall(texto)
    datos = {"ejecutados": int(ran[-1]) if ran else None, "fallas": 0, "errores": 0, "saltados": 0}
    m = RE_FALLO.findall(texto)
    if m:
        for parte in m[-1].split(","):
            clave, _, valor = parte.strip().partition("=")
            campo = {"failures": "fallas", "errors": "errores", "skipped": "saltados"}.get(clave)
            if campo and valor.isdigit():
                datos[campo] = int(valor)
    else:
        s = re.findall(r"^OK \(skipped=(\d+)\)", texto, re.M)
        datos["saltados"] = int(s[-1]) if s else 0
    if datos["ejecutados"] is None:
        datos.update(fallas=None, errores=None, saltados=None)
    return datos


def medir_cobertura(repo: Path, ejecutar: bool, timeout: int, motivos: dict) -> dict:
    nulo = {"pct": None, "tests": None}
    if not (repo / "tests").is_dir():
        motivos["cobertura"] = "el repo no tiene tests/"
        return nulo
    if not ejecutar:
        motivos["cobertura"] = ("no ejecutada: corre código del agente; sólo dentro de la imagen de "
                                "medición (TESINA_MEDICION=1) o con --ejecutar-tests")
        return nulo
    if _version_pip("coverage") is None:
        motivos["cobertura"] = "coverage no instalado en este intérprete"
        return nulo
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "repo"
        shutil.copytree(repo, copia, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", ".pipeline", "__pycache__"))
        entorno = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": tmp, "LANG": "C.UTF-8",
                   "PYTHONDONTWRITEBYTECODE": "1", "COVERAGE_FILE": str(Path(tmp) / ".coverage")}
        correr = [sys.executable, "-m", "coverage", "run", "--source=.", "--omit=tests/*,spec/*",
                  "-m", "unittest", "discover", "-s", "tests"]
        inicio = dt.datetime.now()
        try:
            proc = subprocess.run(correr, cwd=copia, env=entorno, capture_output=True, text=True,
                                  timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            motivos["cobertura"] = f"los tests no terminaron en {timeout} s"
            return nulo
        duracion = round((dt.datetime.now() - inicio).total_seconds(), 1)
        tests = {**resumen_unittest(proc.stderr + proc.stdout), "exit": proc.returncode,
                 "duracion_s": duracion}
        if not tests["ejecutados"]:
            motivos["cobertura"] = ("no corrió ningún test (`Ran 0 tests` o sin resumen de unittest): "
                                    + (proc.stderr.strip().splitlines() or [""])[-1][:300])
            return {"pct": None, "tests": tests}
        reporte = Path(tmp) / "cobertura.json"
        proc_json = subprocess.run([sys.executable, "-m", "coverage", "json", "-o", str(reporte)],
                                   cwd=copia, env=entorno, capture_output=True, text=True, timeout=300,
                                   check=False)
        if not reporte.is_file():
            motivos["cobertura"] = f"coverage json falló: {proc_json.stderr.strip()[:300]}"
            return {"pct": None, "tests": tests}
        totales = json.loads(reporte.read_text(encoding="utf-8"))["totals"]
    return {"pct": round(float(totales["percent_covered"]), 2), "tests": tests,
            "lineas": totales.get("num_statements"), "lineas_cubiertas": totales.get("covered_lines")}


# --- principal ---------------------------------------------------------------------


def medir(repo: Path, ejecutar_tests: bool, timeout_tests: int) -> dict:
    repo = repo.resolve()
    archivos, vendorizados = recorrer(repo)
    motivos: dict[str, str] = {}
    loc, sin_parsear = 0, []
    for archivo in archivos:
        n = lineas_efectivas(archivo.read_bytes())
        if n is None:
            sin_parsear.append(str(archivo.relative_to(repo)))
        else:
            loc += n
    if sin_parsear:
        motivos["loc_efectivas"] = f"{len(sin_parsear)} archivo(s) no parsean y no cuentan: {sin_parsear[:5]}"
    return {
        "repo": str(repo),
        "fecha": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": ".".join(map(str, sys.version_info[:3])),
        "en_imagen_medicion": os.environ.get("TESINA_MEDICION") == "1",
        "archivos_py": len(archivos),
        "excluidos_vendorizados": vendorizados,
        "loc_efectivas": loc,
        **medir_lizard(archivos, motivos),
        **medir_jscpd(repo, archivos, motivos),
        "lint": {**medir_ruff(repo, archivos, motivos),
                 "config_sha256": hashlib.sha256(RUFF_TOML.read_bytes()).hexdigest()},
        "cobertura": medir_cobertura(repo, ejecutar_tests, timeout_tests, motivos),
        "motivos": motivos,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--ejecutar-tests", action="store_true",
                        help="ejecuta los tests del agente fuera de la imagen de medición")
    parser.add_argument("--timeout-tests", type=int, default=900)
    parser.add_argument("--permitir-versiones", action="store_true",
                        help="sigue aunque las versiones instaladas difieran de las fijadas")
    args = parser.parse_args()
    if not args.repo.is_dir():
        parser.error(f"no existe el directorio {args.repo}")

    fijadas, instaladas = versiones_fijadas(), versiones_instaladas()
    distintas = {k: {"fijada": v, "instalada": instaladas.get(k)}
                 for k, v in fijadas.items() if instaladas.get(k) != v}
    if distintas and not args.permitir_versiones:
        sys.stderr.write(f"versiones distintas de las fijadas: {json.dumps(distintas)} "
                         "(usar la imagen de medición, o --permitir-versiones)\n")
        return 3
    resultado = medir(args.repo, args.ejecutar_tests or os.environ.get("TESINA_MEDICION") == "1",
                      args.timeout_tests)
    resultado["herramientas"] = {"fijadas": fijadas, "instaladas": instaladas,
                                 "distintas_permitidas": distintas or None}
    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
