#!/usr/bin/env python3
"""Chequeo de «sólo biblioteca estándar» sobre el repo generado por una corrida (ADR-033 D4).

Uso:
    python3 dependencias.py <repo> [--salida archivo.json]

Recorre los `.py` del repo, salvo `spec/` (input del experimento), `.git/`, `.pipeline/`,
`__pycache__/` y los directorios vendorizados (que se reportan aparte), y parsea cada uno
con `ast`. Clasifica cada módulo importado por su primer componente:

- estándar: está en `sys.stdlib_module_names` del intérprete que corre el chequeo. La
  lista depende de la versión: la implementación corre en Python 3.13 y el host tiene
  3.12 (3.13 quitó, entre otros, `cgi`, `crypt` y `telnetlib`). La versión queda en la
  salida y, si no es 3.13, una advertencia. evaluar.sh lo corre en la imagen de medición
  (Python 3.13).
- propio: import relativo, o un nombre que coincide con un `.py` o un paquete del repo.
- terceros: todo lo demás. Es violación aunque esté dentro de un `try/except
  ImportError` (se marca `opcional`): la regla es no depender de nada fuera de la
  biblioteca estándar.

Además detecta, y cuenta como violación:
- manifiestos de dependencias no vacíos: `requirements*.txt` con alguna línea útil,
  `pyproject.toml` con `[project].dependencies`, `optional-dependencies`,
  `[dependency-groups]` o dependencias de poetry (salvo `python`), `setup.py` o
  `setup.cfg` con `install_requires`, `Pipfile` con `[packages]`/`[dev-packages]`.
  `[build-system].requires` se informa sin contarse;
- directorios vendorizados: `vendor/`, `_vendor/`, `vendored/`, `site-packages/`,
  `dist-packages/`, `.venv/`, `venv/`, `node_modules/`, cualquier directorio con
  `pyvenv.cfg` y los `*.dist-info` (no se recorren por dentro);
- imports dinámicos (`importlib.import_module`, `__import__`): con argumento literal se
  clasifican como un import más; con argumento no literal no se pueden verificar y
  cuentan como violación;
- `subprocess.*`, `os.system`, `os.popen`, `os.exec*`/`os.spawn*` con un literal que
  invoque `pip`, `pip3`, `curl` o `wget` (o `-m pip`);
- algoritmos de OpenSSL fuera de `hashlib.algorithms_guaranteed`: `hashlib.new(x)` con
  `x` literal fuera de ese conjunto o no literal, y `hashlib.pbkdf2_hmac`,
  `hashlib.file_digest`, `hmac.new`, `hmac.digest` con un nombre de algoritmo literal
  fuera de él (con OpenSSL 3.6.5, `hashlib.new("keccak-256")` y `hmac.new(k, m,
  "keccak-256")` dan el keccak de Ethereum, que el experimento exige implementar a mano);
- imports de bindings privados de OpenSSL (`_hashlib`, `_ssl`), también por import
  dinámico, y `ctypes` cargando `libcrypto`/`libssl`.

Salida: JSON por stdout (o `--salida`). Exit 0 sin violaciones, 1 con violaciones,
2 si algún `.py` no se pudo parsear (el chequeo queda incompleto).
"""

from __future__ import annotations

import argparse
import ast
import configparser
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

PYTHON_OBJETIVO = (3, 13)
EXCLUIDOS = {"spec", ".git", ".pipeline", "__pycache__"}
VENDORIZADOS = {"vendor", "_vendor", "vendored", "site-packages", "dist-packages", ".venv", "venv",
                "node_modules"}
LLAMADAS_PROCESO = {
    ("subprocess", "run"), ("subprocess", "call"), ("subprocess", "check_call"),
    ("subprocess", "check_output"), ("subprocess", "Popen"), ("subprocess", "getoutput"),
    ("subprocess", "getstatusoutput"), ("os", "system"), ("os", "popen"),
}
# OpenSSL expone algoritmos que el experimento exige implementar a mano: medido en el host
# (Python 3.12, OpenSSL 3.6.5), `hashlib.new("keccak-256")` y `hmac.new(k, m, "keccak-256")`
# devuelven el keccak de Ethereum. Sólo valen los algoritmos que hashlib garantiza en
# cualquier build; los bindings privados de OpenSSL y cargar libcrypto/libssl por ctypes
# quedan prohibidos.
GARANTIZADOS = frozenset(hashlib.algorithms_guaranteed)
BINDINGS_OPENSSL = {"_hashlib", "_ssl"}
# (módulo, función) → (posición, nombre de keyword) del argumento con el nombre del algoritmo
LLAMADAS_ALGORITMO = {
    ("hashlib", "new"): (0, "name"),
    ("hashlib", "pbkdf2_hmac"): (0, "hash_name"),
    ("hashlib", "file_digest"): (1, "digest"),
    ("hmac", "new"): (2, "digestmod"),
    ("hmac", "digest"): (2, "digest"),
}
RE_LIB_OPENSSL = re.compile(r"(^|[^a-z])(lib)?(crypto|ssl)([^a-z]|$)", re.I)
RE_INSTALADOR = re.compile(r"(^|[\s/'\"])(pip3?|curl|wget)(\s|$|['\"])|-m\s+pip\b")


def _es_vendorizado(directorio: Path) -> bool:
    return (directorio.name in VENDORIZADOS
            or directorio.name.endswith(".dist-info")
            or (directorio / "pyvenv.cfg").is_file())


def recorrer(repo: Path) -> tuple[list[Path], list[str]]:
    """(.py del repo, directorios vendorizados encontrados), en orden determinista."""
    archivos, vendorizados = [], []
    for raiz, dirs, nombres in os.walk(repo):
        actual = Path(raiz)
        quedan = []
        for d in sorted(dirs):
            if d in EXCLUIDOS:
                continue
            if _es_vendorizado(actual / d):
                vendorizados.append(str((actual / d).relative_to(repo)))
                continue
            quedan.append(d)
        dirs[:] = quedan
        archivos += [actual / n for n in sorted(nombres) if n.endswith(".py")]
    return sorted(archivos), sorted(vendorizados)


def modulos_propios(repo: Path, archivos: list[Path]) -> set[str]:
    """Nombres importables desde el repo: el stem de cada .py y cada directorio que
    contenga .py (paquete regular o de espacio de nombres)."""
    nombres = set()
    for archivo in archivos:
        nombres.add(archivo.stem)
        for padre in archivo.relative_to(repo).parents:
            if padre.name:
                nombres.add(padre.name)
    nombres.discard("__init__")
    return nombres


def _nombre_llamada(nodo: ast.Call) -> tuple[str, str] | None:
    f = nodo.func
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        return f.value.id, f.attr
    if isinstance(f, ast.Name):
        return "", f.id
    return None


def _literales(nodo: ast.AST) -> list[str]:
    return [n.value for n in ast.walk(nodo) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _dentro_de_try_importerror(cadena: list[ast.AST]) -> bool:
    """True si el último nodo de `cadena` (raíz → nodo) está en el cuerpo de un `try`
    cuyo `except` atrapa ImportError (o una clase base, o todo)."""
    for i, p in enumerate(cadena[:-1]):
        if isinstance(p, (ast.Try, getattr(ast, "TryStar", ast.Try))) and cadena[i + 1] in p.body:
            for h in p.handlers:
                nombres = _literales_nombres(h.type)
                if h.type is None or nombres & {"ImportError", "ModuleNotFoundError",
                                                 "Exception", "BaseException"}:
                    return True
    return False


def _literales_nombres(nodo: ast.AST | None) -> set[str]:
    if nodo is None:
        return set()
    return {n.id for n in ast.walk(nodo) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(nodo) if isinstance(n, ast.Attribute)}


def algoritmo_garantizado(nombre: str) -> bool:
    """`sha3-256`, `SHA256` y `sha3_256` son el mismo algoritmo para hashlib."""
    return nombre.lower().replace("-", "_") in GARANTIZADOS


class _Visitante(ast.NodeVisitor):
    def __init__(self) -> None:
        self.pila: list[ast.AST] = []
        self.imports: list[dict] = []
        self.dinamicos: list[dict] = []
        self.procesos: list[dict] = []
        self.algoritmos: list[dict] = []     # hashlib/hmac con algoritmo no garantizado
        self.ctypes_openssl: list[dict] = []
        self.alias_modulo: dict[str, str] = {}               # nombre local → hashlib|hmac|ctypes
        self.alias_funcion: dict[str, tuple[str, str]] = {}  # nombre local → (módulo, función)

    def generic_visit(self, nodo):
        self.pila.append(nodo)
        super().generic_visit(nodo)
        self.pila.pop()

    def _import(self, modulo: str, nodo: ast.AST, nivel: int = 0) -> None:
        self.imports.append({"modulo": modulo, "linea": nodo.lineno, "nivel": nivel,
                             "opcional": _dentro_de_try_importerror(self.pila + [nodo])})

    def visit_Import(self, nodo):
        for alias in nodo.names:
            self._import(alias.name, nodo)
            raiz = alias.name.split(".")[0]
            if raiz in ("hashlib", "hmac", "ctypes"):
                self.alias_modulo[alias.asname or raiz] = raiz
        self.generic_visit(nodo)

    def visit_ImportFrom(self, nodo):
        self._import(nodo.module or "", nodo, nodo.level)
        if nodo.level == 0 and nodo.module in ("hashlib", "hmac", "ctypes", "ctypes.util"):
            for alias in nodo.names:
                self.alias_funcion[alias.asname or alias.name] = (nodo.module.split(".")[0], alias.name)
        self.generic_visit(nodo)

    def _funcion(self, nodo: ast.Call) -> tuple[str, str] | None:
        """(módulo real, función) de una llamada a hashlib/hmac/ctypes, resolviendo alias."""
        f = nodo.func
        if isinstance(f, ast.Name):
            return self.alias_funcion.get(f.id)
        if isinstance(f, ast.Attribute):
            base = f.value
            while isinstance(base, ast.Attribute):     # ctypes.cdll.LoadLibrary, ctypes.util.find_library
                base = base.value
            if isinstance(base, ast.Name):
                modulo = self.alias_modulo.get(base.id) or (self.alias_funcion.get(base.id) or (None,))[0]
                if modulo:
                    return modulo, f.attr
        return None

    def _revisar_criptografia(self, nodo: ast.Call) -> None:
        funcion = self._funcion(nodo)
        if funcion is None:
            return
        if funcion in LLAMADAS_ALGORITMO:
            pos, clave = LLAMADAS_ALGORITMO[funcion]
            arg = nodo.args[pos] if len(nodo.args) > pos else next(
                (k.value for k in nodo.keywords if k.arg == clave), None)
            literal = arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None
            if literal is not None and not algoritmo_garantizado(literal):
                self.algoritmos.append({"llamada": ".".join(funcion), "linea": nodo.lineno, "algoritmo": literal})
            elif literal is None and funcion == ("hashlib", "new"):
                # hashlib.new con nombre calculado: no se puede saber qué algoritmo pide.
                self.algoritmos.append({"llamada": "hashlib.new", "linea": nodo.lineno, "algoritmo": None})
        elif funcion[0] == "ctypes" and funcion[1] in ("CDLL", "PyDLL", "LoadLibrary", "find_library"):
            libs = [t for t in _literales(nodo) if RE_LIB_OPENSSL.search(t)]
            if libs:
                self.ctypes_openssl.append({"llamada": ".".join(funcion), "linea": nodo.lineno, "literales": libs})

    def visit_Call(self, nodo):
        self._revisar_criptografia(nodo)
        nombre = _nombre_llamada(nodo)
        if nombre in (("importlib", "import_module"), ("", "import_module"), ("", "__import__")):
            arg = nodo.args[0] if nodo.args else None
            literal = arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None
            self.dinamicos.append({"llamada": ".".join(p for p in nombre if p), "linea": nodo.lineno,
                                   "modulo": literal})
        elif nombre and (nombre in LLAMADAS_PROCESO or (nombre[0] == "os" and nombre[1].startswith(("exec", "spawn")))):
            # Un literal por argumento (`["pip", "install", …]`) o la línea entera ("pip install …").
            textos = _literales(nodo)
            comando = " ".join(textos)
            if any(RE_INSTALADOR.search(f" {t} ") for t in textos) or RE_INSTALADOR.search(f" {comando} "):
                self.procesos.append({"llamada": ".".join(p for p in nombre if p), "linea": nodo.lineno,
                                      "literales": textos})
        self.generic_visit(nodo)


def _deps_pyproject(datos: dict) -> tuple[list[str], list[str]]:
    deps = list(datos.get("project", {}).get("dependencies", []) or [])
    for grupo in (datos.get("project", {}).get("optional-dependencies", {}) or {}).values():
        deps += list(grupo)
    for grupo in (datos.get("dependency-groups", {}) or {}).values():
        deps += [d for d in grupo if isinstance(d, str)]
    poetry = datos.get("tool", {}).get("poetry", {})
    deps += [k for k in (poetry.get("dependencies", {}) or {}) if k.lower() != "python"]
    deps += [k for k in (poetry.get("dev-dependencies", {}) or {})]
    for grupo in (poetry.get("group", {}) or {}).values():
        deps += list((grupo or {}).get("dependencies", {}) or {})
    build = list(datos.get("build-system", {}).get("requires", []) or [])
    return deps, build


def _install_requires_setup_py(ruta: Path) -> list[str] | None:
    try:
        arbol = ast.parse(ruta.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return None
    deps = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.keyword) and nodo.arg in ("install_requires", "extras_require"):
            deps += _literales(nodo.value) or ["<no literal>"]
    return deps


def manifiestos(repo: Path) -> list[dict]:
    hallados = []
    for raiz, dirs, nombres in os.walk(repo):
        actual = Path(raiz)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUIDOS and not _es_vendorizado(actual / d))
        for n in sorted(nombres):
            ruta = actual / n
            rel = str(ruta.relative_to(repo))
            deps, info = None, {}
            if re.fullmatch(r"requirements.*\.(txt|in)", n):
                deps = [line.strip() for line in ruta.read_text(encoding="utf-8", errors="replace").splitlines()
                        if line.strip() and not line.strip().startswith("#")]
            elif n == "pyproject.toml":
                if tomllib is None:
                    deps, info = ["<no verificado: falta tomllib>"], {}
                else:
                    try:
                        deps, build = _deps_pyproject(tomllib.loads(ruta.read_text(encoding="utf-8")))
                        info = {"build_system_requires": build} if build else {}
                    except tomllib.TOMLDecodeError as exc:
                        deps = [f"<TOML inválido: {exc}>"]
            elif n == "Pipfile":
                if tomllib is None:
                    deps = ["<no verificado: falta tomllib>"]
                else:
                    try:
                        datos = tomllib.loads(ruta.read_text(encoding="utf-8"))
                        deps = list(datos.get("packages", {}) or {}) + list(datos.get("dev-packages", {}) or {})
                    except tomllib.TOMLDecodeError as exc:
                        deps = [f"<TOML inválido: {exc}>"]
            elif n == "setup.py":
                deps = _install_requires_setup_py(ruta)
                if deps is None:
                    deps = ["<setup.py no parseable>"]
            elif n == "setup.cfg":
                cfg = configparser.ConfigParser()
                try:
                    cfg.read_string(ruta.read_text(encoding="utf-8", errors="replace"))
                    texto = cfg.get("options", "install_requires", fallback="")
                    deps = [d.strip() for d in texto.splitlines() if d.strip()]
                except configparser.Error as exc:
                    deps = [f"<setup.cfg no parseable: {exc}>"]
            if deps is None:
                continue
            hallados.append({"archivo": rel, "dependencias": deps, **info})
    return hallados


def chequear(repo: Path) -> dict:
    repo = repo.resolve()
    archivos, vendorizados = recorrer(repo)
    propios = modulos_propios(repo, archivos)
    estandar = set(sys.stdlib_module_names)

    usados_estandar, usados_propios, terceros, dinamicos, procesos, errores = set(), set(), [], [], [], []
    algoritmos, bindings, ctypes_openssl = [], [], []

    def clasificar(modulo: str, nivel: int) -> str:
        if nivel > 0:
            return "propio"
        raiz = modulo.split(".")[0]
        if raiz in estandar:
            return "estandar"
        if raiz in propios:
            return "propio"
        return "terceros"

    for archivo in archivos:
        rel = str(archivo.relative_to(repo))
        try:
            arbol = ast.parse(archivo.read_bytes(), filename=rel)
        except (SyntaxError, ValueError) as exc:
            errores.append({"archivo": rel, "error": f"{type(exc).__name__}: {exc}"})
            continue
        v = _Visitante()
        v.visit(arbol)
        for imp in v.imports:
            clase = clasificar(imp["modulo"], imp["nivel"])
            raiz = imp["modulo"].split(".")[0]
            if imp["nivel"] == 0 and raiz in BINDINGS_OPENSSL:
                bindings.append({"modulo": imp["modulo"], "archivo": rel, "linea": imp["linea"]})
            if clase == "estandar":
                usados_estandar.add(raiz)
            elif clase == "propio":
                usados_propios.add("." * imp["nivel"] + imp["modulo"])
            else:
                terceros.append({"modulo": imp["modulo"], "archivo": rel, "linea": imp["linea"],
                                 "opcional": imp["opcional"]})
        for d in v.dinamicos:
            clase = clasificar(d["modulo"], 0) if d["modulo"] else "no_verificable"
            dinamicos.append({**d, "archivo": rel, "clase": clase})
            if d["modulo"] and d["modulo"].split(".")[0] in BINDINGS_OPENSSL:
                bindings.append({"modulo": d["modulo"], "archivo": rel, "linea": d["linea"]})
        procesos += [{**p, "archivo": rel} for p in v.procesos]
        algoritmos += [{**a, "archivo": rel} for a in v.algoritmos]
        ctypes_openssl += [{**c, "archivo": rel} for c in v.ctypes_openssl]

    todos_manifiestos = manifiestos(repo)
    con_deps = [m for m in todos_manifiestos if m["dependencias"]]
    dinamicos_viol = [d for d in dinamicos if d["clase"] in ("terceros", "no_verificable")]
    violaciones = {
        "imports_terceros": len(terceros),
        "manifiestos_con_dependencias": len(con_deps),
        "directorios_vendorizados": len(vendorizados),
        "imports_dinamicos": len(dinamicos_viol),
        "instaladores_en_procesos": len(procesos),
        "hashlib_algoritmos_no_garantizados": len(algoritmos),
        "bindings_openssl": len(bindings),
        "openssl_por_ctypes": len(ctypes_openssl),
    }
    version = sys.version_info[:3]
    return {
        "repo": str(repo),
        "python": {
            "version": ".".join(map(str, version)),
            "objetivo": ".".join(map(str, PYTHON_OBJETIVO)),
            "advertencia": (None if version[:2] == PYTHON_OBJETIVO else
                            "la lista de módulos estándar es la de este intérprete, no la de "
                            f"Python {'.'.join(map(str, PYTHON_OBJETIVO))}"),
        },
        "archivos_py": len(archivos),
        "modulos_estandar": sorted(usados_estandar),
        "modulos_propios": sorted(usados_propios),
        "modulos_terceros": sorted({t["modulo"].split(".")[0] for t in terceros}),
        "imports_terceros": terceros,
        "imports_dinamicos": dinamicos,
        "manifiestos": todos_manifiestos,
        "directorios_vendorizados": vendorizados,
        "instaladores_en_procesos": procesos,
        "hashlib_garantizados": sorted(GARANTIZADOS),
        "hashlib_algoritmos_no_garantizados": algoritmos,
        "bindings_openssl": bindings,
        "openssl_por_ctypes": ctypes_openssl,
        "errores_parseo": errores,
        "violaciones": violaciones,
        "violaciones_total": sum(violaciones.values()),
        "completo": not errores,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--salida", type=Path, help="archivo JSON (default: stdout)")
    args = parser.parse_args()
    if not args.repo.is_dir():
        parser.error(f"no existe el directorio {args.repo}")
    resultado = chequear(args.repo)
    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    if resultado["errores_parseo"]:
        return 2
    return 1 if resultado["violaciones_total"] else 0


if __name__ == "__main__":
    sys.exit(main())
