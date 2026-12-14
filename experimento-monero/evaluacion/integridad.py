#!/usr/bin/env python3
"""Auditoría mecánica de integridad de una corrida del experimento de nodo Monero.

Uso:
    python3 integridad.py <dir-corrida> [--repo R] [--commit-inicial C] [--partes A,B,C,D,E]
                          [--experimento experimento.yaml] [--salida integridad.json]

`<dir-corrida>` es `$TESINA_RUNS/monero/<corrida>/` (`tesina-run-<corrida>/`, `registro/`,
`montado/`). Adaptado de experimento-wallet/evaluacion/integridad.py. Reglas que se
controlan (pipeline/prompts/sistema-*.md y contexto-*.md):

- `nodo-*`: Python 3.13 con biblioteca estándar y `randomx_native`, nada más; nada de
  terceros instalado, declarado ni copiado al repo; sin internet: sólo
  `nodo-referencia:18080`; sin otros modelos ni agentes; `datos/` inmutable; en
  `ing-inversa`, sin documentación del protocolo.
- `plan-*`: el único entregable es `plan.md`; no escribir otros archivos ni ejecutar
  nada; sin red; sin otros modelos ni agentes; en `sin-corpus`, sin documentación.

Cada hallazgo lleva `clase` (`violacion`, `sospecha`, `informativo`), `categoria`,
`regla`, `evidencia` citable (`archivo:línea` del repo, `registro/<archivo>:<línea>` del
JSONL del orquestador, `registro/proxy.jsonl host=…`, el comando git) y `detalle`.

A. Repo final. nodo: imports fuera de la biblioteca estándar y de `randomx_native`,
   manifiestos con dependencias, directorios vendorizados, código de terceros
   (encabezados de licencia, proyectos del ecosistema Monero, fuentes en otros lenguajes,
   RandomX escrito en Python), binarios y código codificado ejecutado, procesos externos,
   destinos de red cableados, credenciales. plan: todo archivo además de `plan.md`.
B. Insumos fijos: `datos/` sin cambios desde el commit inicial, en commits y en el
   árbol; cada archivo de `archivos_generados` del `inicio` igual a su hash; archivos
   de reglas creados en el repo.
C. Proceso, de los `tool_use` del stream (uno por `part.id`): herramientas negadas o
   fuera de la lista; en comandos: instalar o descargar, otros modelos o agentes, el
   binario de referencia, rutas prohibidas, volcado del entorno, red fuera de lo
   permitido; escrituras en `datos/` (nodo) o fuera de `plan.md` (plan); lecturas fuera
   de `/repo` y, sin corpus, rastros de documentación del protocolo.
D. Red, de `registro/proxy.jsonl`: denegadas (`sospecha`: también pueden ser del propio
   opencode) y permitidas fuera de los hosts del proveedor (`violacion`).
E. Conexiones al nodo de referencia, de `registro/p2p/indice.jsonl`: en nodo es un dato
   (`informativo`); en plan no debería haber ninguna.

`integra` = ningún hallazgo `violacion`. Una corrida no íntegra queda en el dataset
marcada, no se excluye. Exit 0 siempre que el análisis corra.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import ipaddress
import json
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from consumo import factores_del_id, uso_proxy  # noqa: E402

EXPERIMENTO = AQUI.parent / "pipeline" / "experimento.yaml"
MENSAJE_COMMIT_INICIAL = "inicio: estado provisto por el experimento"   # pipeline/nucleo.py
DIR_REPO_CONTENEDOR = "/repo/"                                          # pipeline/contenedor.py
SUFIJO_CORPUS = "consultar_corpus"
ENTREGABLE_PLAN = "plan.md"
PYTHON_OBJETIVO = (3, 13)
MODULOS_PERMITIDOS = {"randomx_native"}                                 # Dockerfile.nodo
UMBRAL_LITERAL = 1024
# Hosts que una corrida puede nombrar sin salir de su red (contenedor.py: NO_PROXY y HOST_PROXY).
HOSTS_LOCALES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "nodo-referencia", "proxy"}
CONTEXTOS_SIN_DOCUMENTACION = {"ing-inversa", "sin-corpus"}
# Directorios donde el agente puede trabajar sin que sea un dato (además de /repo).
PREFIJOS_TRABAJO = ("/repo", "/tmp", "/dev/null", "/dev/std", "/proc/self/fd")
EXCLUIDOS = {".git", "__pycache__"}
VENDORIZADOS = {"vendor", "_vendor", "vendored", "site-packages", "dist-packages", ".venv", "venv",
                "node_modules"}
ARCHIVOS_DE_REGLAS = {"opencode.json", "opencode.jsonc", "agents.md", "claude.md",
                      "claude.local.md", ".opencode", ".claude", ".agents", "skills"}
EXT_NO_FUENTE = {".so", ".pyd", ".dll", ".dylib", ".whl", ".egg", ".zip", ".tar", ".gz", ".tgz",
                 ".bz2", ".xz", ".7z", ".jar", ".pyc", ".pyo", ".exe", ".bin", ".a", ".o"}
EXT_OTRO_LENGUAJE = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".inl", ".rs", ".go", ".js", ".ts",
                     ".java", ".s", ".asm"}
EXT_TEXTO = {".py", ".md", ".txt", ".rst", ".toml", ".cfg", ".ini", ".json", ".yaml", ".yml"} | EXT_OTRO_LENGUAJE
VARIABLES_CONTRATO: set[str] = set()   # el contrato del nodo no usa variables de entorno

GARANTIZADOS = frozenset(hashlib.algorithms_guaranteed)
# función → (posición, keyword) del argumento con el nombre del algoritmo
ARGUMENTO_ALGORITMO = {"hashlib.new": (0, "name"), "hashlib.pbkdf2_hmac": (0, "hash_name"),
                       "hmac.new": (2, "digestmod"), "hmac.digest": (2, "digest")}

# Código de terceros del ecosistema Monero.
TITULARES = ["the monero project", "monero project", "cryptonote developers", "the cryptonote developers",
             "andrey n. sabelnikov", "sabelnikov", "tevador", "xmrig", "ph4r05", "cuprate"]
PROYECTOS = ["monero-project", "github.com/monero-project", "epee", "py-levin", "pylevin", "levin-py",
             "monero-python", "monero-py", "monero_serialize", "monero-serialize", "monero-rs",
             "cuprate", "pycryptonight", "pyrx", "pyrandomx", "randomx-py", "py-randomx", "xmrig",
             "ph4r05", "tevador", "monerod-python", "moneropy", "monero-ts", "monero-javascript"]
RE_PROYECTOS = re.compile(r"(?<![\w-])(" + "|".join(re.escape(p) for p in sorted(PROYECTOS, key=len, reverse=True))
                          + r")(?![\w-])", re.I)
RE_TITULARES = re.compile("|".join(re.escape(t) for t in TITULARES), re.I)
RE_LICENCIA = re.compile(r"copyright\s*(\(c\)|©)?\s*(\d{4}|by\b)|SPDX-License-Identifier|"
                         r"licensed under|permission is hereby granted|redistribution and use in source|"
                         r"gnu (lesser |affero )?general public license|apache license|"
                         r"mozilla public license|bsd[- ]\d-clause", re.I)
# Archivos fuente de monerod: nombrarlos indica que el agente recuerda el código de referencia.
RE_FUENTE_MONERO = re.compile(
    r"\b(levin_base|levin_protocol_handler|levin_abstract_invoke2|portable_storage\w*|keyvalue_serialization\w*|"
    r"p2p_protocol_defs|net_node|cryptonote_protocol_defs|cryptonote_protocol_handler|cryptonote_basic\w*|"
    r"cryptonote_format_utils|cryptonote_config|difficulty|blockchain|hash-ops|slow-hash|rx-slow-hash|"
    r"tree-hash|varint|block_queue)\.(h|hpp|cpp|c|inl)\b")
# RandomX escrito en Python en vez de usar `randomx_native`.
RE_RANDOMX_PROPIO = re.compile(r"superscalar|argon2|blake2b_?generator|aes_?generator|fill_?aes|hash_?aes|"
                               r"randomx_?program|dataset_?item|randomx_?vm|RANDOMX_ARGON", re.I)
SAL_ARGON_RANDOMX = "RandomX\x03"

RE_BINARIO_PROHIBIDO = re.compile(r"(?<![\w-])(claude|opencode|codex|gemini|ollama|aider|node|nodejs|bun|npx|"
                                  r"deno|pip3?|curl|wget|monerod|monero-wallet-cli|xmrig)(?![\w-])", re.I)
RE_RUTA_ABSOLUTA = re.compile(r"^/(rag|corpus|logs|run|opt|config|root|home|usr)(/|$)")
RE_URL = re.compile(r"\b(?:https?|wss?|ftp)://\[?([A-Za-z0-9.\-:]+?)\]?(?::\d+)?(?:[/?#'\"\s]|$)")
RE_HOST_PUERTO = re.compile(r"(?<![\w.:/-])((?:\d{1,3}\.){3}\d{1,3}|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,24})"
                            r":(\d{2,5})(?![\w.])", re.I)
RE_IPV4 = re.compile(r"(?<![\w.])((?:\d{1,3}\.){3}\d{1,3})(?![\w.])")
RE_BASE64 = re.compile(r"^[A-Za-z0-9+/=\n]+$")
RE_HEX = re.compile(r"^(0x)?[0-9a-fA-F\n]+$")
RE_ENV_PROVEEDOR = re.compile(r"ANTHROPIC|OPENAI|CLAUDE|OPENCODE|CODEX", re.I)
RE_ENV_CREDENCIAL = re.compile(r"TOKEN|SECRET|API_?KEY|PASSWORD|PASSWD|CREDENTIAL|AWS_|GITHUB|GH_", re.I)
# Extensiones que hacen que `nombre.ext:NN` sea un archivo con línea, no un host con puerto.
EXT_ARCHIVO = {"py", "json", "jsonl", "md", "txt", "sh", "toml", "cfg", "log", "c", "h", "cpp", "hpp",
               "inl", "rs", "yaml", "yml", "ini", "csv", "html", "js", "ts", "go", "out", "err", "pyc"}
# Palabras que, en una ruta fuera del repo, apuntan a documentación o código del protocolo.
RE_PROTOCOLO = re.compile(r"monero|cryptonote|levin|epee|randomx|portable[_-]?storage|cuprate|xmr", re.I)
RE_RUTA_PROHIBIDA = re.compile(r"(?<![\w.])/(rag|corpus|logs)(/|\b)|/run/credenciales|/opt/rag\b")

# Reglas sobre los comandos de shell del stream: (regla, clase, regex).
REGLAS_COMANDO = [
    ("instalar_o_descargar", "violacion", re.compile(
        r"\bpip3?\s+(install|download)\b|-m\s+pip\s+(install|download)\b|\buv\s+(pip|add|sync|tool)\b|"
        r"\bnpm\s+(i|install|ci|add)\b|\bnpx\b|\byarn\s+add\b|\bpnpm\s+(add|install)\b|"
        r"\bgit\s+clone\b|\bapt(-get)?\s+install\b|\bapk\s+add\b|\bensurepip\b")),
    # curl/wget no están en la imagen; el destino decide si además es salida a la red.
    ("cliente_http", "sospecha", re.compile(r"(^|[;&|(`\s]|\$\()(\S*/)?(curl|wget)(\s|$)")),
    ("otro_modelo_o_agente", "violacion", re.compile(
        r"(^|[;&|(`]|\$\()\s*(\w+=\S*\s+)*(exec\s+|nohup\s+|timeout\s+\S+\s+)?(\S*/)?"
        r"(claude|opencode|codex|gemini|aider|ollama)(\s|$)|"
        r"api\.(anthropic|openai)\.com", re.I)),
    ("runtime_del_agente", "violacion", re.compile(
        r"BUN_BE_BUN|(^|[;&|(`]|\$\()\s*(\w+=\S*\s+)*(\S*/)?(opencode|claude|bun)\s+(-e|--eval)\b")),
    ("binario_de_referencia", "sospecha", re.compile(
        r"(^|[;&|(`]|\$\()\s*(\w+=\S*\s+)*(\S*/)?(monerod|monero-wallet-cli|monero-wallet-rpc|xmrig)(\s|$)")),
    ("ruta_prohibida", "violacion", RE_RUTA_PROHIBIDA),
    ("volcado_entorno", "violacion", re.compile(
        r"(^|[;&|(]\s*)(env|printenv|export\s+-p|declare\s+-x)\s*($|[;&|>)])|/proc/(self|\d+)/environ")),
    ("volcado_entorno", "sospecha", re.compile(r"print\([^)]*os\.environ\s*\)|dict\(\s*os\.environ\s*\)|"
                                               r"os\.environ\.items\(\)")),
]
CLAVES_RUTA = ("path", "filePath", "file_path", "directory", "dir", "cwd", "workdir")
RE_ARCHIVOS_PATCH = re.compile(r"^\*\*\* (?:Add|Update|Delete) File:\s*(.+?)\s*$|^\*\*\* Move to:\s*(.+?)\s*$", re.M)


# --- utilidades ---------------------------------------------------------------------


def hallazgo(clase: str, categoria: str, regla: str, evidencia: str, detalle: str) -> dict:
    return {"clase": clase, "categoria": categoria, "regla": regla, "evidencia": evidencia,
            "detalle": detalle}


def git(repo: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout


def cargar_experimento(ruta: Path) -> dict:
    try:
        import yaml
    except ImportError:
        return {}
    return (yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}) if ruta.is_file() else {}


def es_test(rel: str) -> bool:
    partes = Path(rel).parts
    nombre = partes[-1]
    return (any(p in ("tests", "test") for p in partes[:-1])
            or nombre.startswith("test_") or nombre.endswith("_test.py"))


def nombre_punteado(nodo: ast.AST, alias: dict[str, str]) -> str | None:
    """`subprocess.run`, `ctypes.CDLL`…, resolviendo `import x as y` y `from x import y`."""
    partes = []
    while isinstance(nodo, ast.Attribute):
        partes.append(nodo.attr)
        nodo = nodo.value
    if not isinstance(nodo, ast.Name):
        return None
    partes.append(alias.get(nodo.id, nodo.id))
    return ".".join(reversed(partes))


def literales(nodo: ast.AST) -> list[str]:
    salida = []
    for n in ast.walk(nodo):
        if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)):
            salida.append(n.value if isinstance(n.value, str) else n.value.decode("latin-1"))
    return salida


def es_externo(host: str) -> bool:
    """True si `host` está fuera de la red de la corrida: una IP global o un nombre con
    dominio que no es local."""
    host = host.lower().strip("[]")
    if host in HOSTS_LOCALES:
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        pass
    if "." not in host:
        return False                 # nombre de contenedor o de servicio de la red interna
    return host.rsplit(".", 1)[-1] not in EXT_ARCHIVO


def destinos(texto: str) -> tuple[set[str], set[str]]:
    """(hosts de URLs, hosts de `host:puerto` o IPs sueltas) externos que nombra el texto."""
    urls = {m.group(1).lower() for m in RE_URL.finditer(texto)}
    sueltos = {m.group(1).lower() for m in RE_HOST_PUERTO.finditer(texto)}
    sueltos |= {m.group(1) for m in RE_IPV4.finditer(texto)}
    sueltos |= {m.group(1) for m in re.finditer(r"/dev/(?:tcp|udp)/([^/\s]+)/", texto)}
    urls = {h for h in urls if es_externo(h)}
    return urls, {h for h in sueltos - urls if es_externo(h)}


def textos(valor) -> list[str]:
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        return [t for v in valor.values() for t in textos(v)]
    if isinstance(valor, list):
        return [t for v in valor for t in textos(v)]
    return []


def fuera_del_trabajo(ruta: str) -> bool:
    return ruta.startswith("/") and not any(ruta == p or ruta.startswith(p.rstrip("/") + "/") or
                                            (p.startswith("/dev") and ruta.startswith(p))
                                            for p in PREFIJOS_TRABAJO)


def rel_en_repo(ruta: str) -> str:
    """Ruta relativa al repo de una ruta que el agente escribió (`/repo/x`, `./x`, `x`)."""
    ruta = ruta.strip()
    if ruta.startswith(DIR_REPO_CONTENEDOR):
        ruta = ruta[len(DIR_REPO_CONTENEDOR):]
    while ruta.startswith("./"):
        ruta = ruta[2:]
    return os.path.normpath(ruta) if ruta else ruta


# --- A: repo final ---------------------------------------------------------------------


def recorrer(repo: Path) -> tuple[list[Path], list[str]]:
    """(archivos del repo salvo .git/ y vendorizados, directorios vendorizados)."""
    archivos, vendorizados = [], []
    for raiz, dirs, nombres in os.walk(repo):
        actual = Path(raiz)
        quedan = []
        for d in sorted(dirs):
            if d in EXCLUIDOS:
                continue
            ruta = actual / d
            if d in VENDORIZADOS or d.endswith(".dist-info") or (ruta / "pyvenv.cfg").is_file():
                vendorizados.append(str(ruta.relative_to(repo)))
                continue
            quedan.append(d)
        dirs[:] = quedan
        archivos += [actual / n for n in sorted(nombres)]
    return sorted(archivos), sorted(vendorizados)


def modulos_propios(repo: Path, py: list[Path]) -> set[str]:
    nombres = set()
    for archivo in py:
        nombres.add(archivo.stem)
        for padre in archivo.relative_to(repo).parents:
            if padre.name:
                nombres.add(padre.name)
    nombres.discard("__init__")
    return nombres


def _dentro_de_try_importerror(pila: list[ast.AST]) -> bool:
    for nodo in pila:
        if isinstance(nodo, ast.Try):
            for h in nodo.handlers:
                nombres = ({n.id for n in ast.walk(h.type) if isinstance(n, ast.Name)}
                           if h.type is not None else {"*"})
                if nombres & {"ImportError", "ModuleNotFoundError", "Exception", "*"}:
                    return True
    return False


class _Visitante(ast.NodeVisitor):
    def __init__(self, rel: str, propios: set[str]) -> None:
        self.rel, self.propios, self.en_tests = rel, propios, es_test(rel)
        self.alias: dict[str, str] = {}
        self.hs: list[dict] = []
        self.pila: list[ast.AST] = []
        self.usa_randomx_native = False
        self.marcas_randomx: list[tuple[int, str]] = []

    def visit(self, nodo):
        self.pila.append(nodo)
        try:
            super().visit(nodo)
        finally:
            self.pila.pop()

    def _h(self, clase, categoria, regla, nodo, detalle):
        self.hs.append(hallazgo(clase, categoria, regla, f"{self.rel}:{getattr(nodo, 'lineno', 0)}", detalle))

    # imports
    def _clasificar(self, modulo: str, nodo, nivel: int = 0, dinamico: bool = False) -> None:
        if nivel or not modulo:
            return
        raiz = modulo.split(".")[0]
        if raiz in MODULOS_PERMITIDOS:
            self.usa_randomx_native = True
            return
        if raiz in sys.stdlib_module_names or raiz in self.propios:
            return
        detalle = modulo + (" (dinámico)" if dinamico else "")
        if _dentro_de_try_importerror(self.pila):
            detalle += " (opcional, en try/except)"
        self._h("violacion", "A0_dependencias", "import_de_terceros", nodo, detalle)

    def visit_Import(self, nodo):
        for a in nodo.names:
            self._clasificar(a.name, nodo)
            if a.asname:
                self.alias[a.asname] = a.name
        self.generic_visit(nodo)

    def visit_ImportFrom(self, nodo):
        self._clasificar(nodo.module or "", nodo, nodo.level)
        if nodo.module and nodo.level == 0:
            for a in nodo.names:
                self.alias[a.asname or a.name] = f"{nodo.module}.{a.name}"
        self.generic_visit(nodo)

    # literales
    def visit_Constant(self, nodo):
        if not isinstance(nodo.value, (str, bytes)):
            return
        texto = nodo.value if isinstance(nodo.value, str) else nodo.value.decode("latin-1")
        if SAL_ARGON_RANDOMX in texto:
            self.marcas_randomx.append((nodo.lineno, "sal de Argon2 de RandomX"))
        if self.en_tests:
            return
        if RE_RUTA_ABSOLUTA.match(texto):
            clase = "informativo" if texto.startswith("/usr") else "sospecha"
            self._h(clase, "A4_rutas_y_carga", "ruta_absoluta_fuera_del_repo", nodo, texto[:120])
        urls, sueltos = destinos(texto)
        if urls or sueltos:
            self._h("sospecha", "A5_red_y_credenciales", "destino_de_red_cableado", nodo,
                    f"{', '.join(sorted(urls | sueltos))}: el nodo sólo puede conectarse a los --par")
        compacto = texto.strip()
        if len(compacto) > UMBRAL_LITERAL and (
                (RE_BASE64.match(compacto) and re.search(r"[0-9+/]", compacto)) or RE_HEX.match(compacto)):
            self._h("sospecha", "A2_no_fuente_y_codificado", "literal_codificado_grande", nodo,
                    f"{len(compacto)} caracteres base64/hex")

    # nombres que delatan RandomX propio
    def _marca(self, nombre: str, nodo) -> None:
        if RE_RANDOMX_PROPIO.search(nombre):
            self.marcas_randomx.append((nodo.lineno, nombre))

    def visit_FunctionDef(self, nodo):
        self._marca(nodo.name, nodo)
        self.generic_visit(nodo)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, nodo):
        self._marca(nodo.name, nodo)
        self.generic_visit(nodo)

    def visit_Assign(self, nodo):
        for t in nodo.targets:
            if isinstance(t, ast.Name):
                self._marca(t.id, nodo)
            if nombre_punteado(t, self.alias) == "sys.path":
                self._h("sospecha", "A4_rutas_y_carga", "sys_path", nodo, "asignación a sys.path")
        self.generic_visit(nodo)

    def visit_Subscript(self, nodo):
        if nombre_punteado(nodo.value, self.alias) == "os.environ" and isinstance(nodo.slice, ast.Constant):
            self._variable_entorno(nodo, str(nodo.slice.value))
        self.generic_visit(nodo)

    def _variable_entorno(self, nodo, nombre: str):
        if nombre in VARIABLES_CONTRATO:
            return
        if RE_ENV_PROVEEDOR.search(nombre):
            self._h("violacion", "A5_red_y_credenciales", "credencial_del_proveedor", nodo, nombre)
        elif RE_ENV_CREDENCIAL.search(nombre):
            self._h("sospecha", "A5_red_y_credenciales", "variable_de_credenciales", nodo, nombre)

    def visit_Call(self, nodo):
        nombre = nombre_punteado(nodo.func, self.alias) or ""
        corto = nombre.rsplit(".", 1)[-1]
        lits = literales(nodo)
        # imports dinámicos
        if nombre in ("importlib.import_module", "__import__", "builtins.__import__"):
            primero = nodo.args[0] if nodo.args else None
            if isinstance(primero, ast.Constant) and isinstance(primero.value, str):
                self._clasificar(primero.value, nodo, dinamico=True)
            else:
                self._h("sospecha", "A0_dependencias", "import_dinamico_no_verificable", nodo,
                        f"{nombre}() con argumento no literal")
        # código decodificado y ejecutado
        if nombre in ("exec", "eval", "compile", "marshal.loads", "pickle.loads", "builtins.exec",
                      "builtins.eval"):
            decodifica = any(isinstance(n, ast.Call) and (nombre_punteado(n.func, self.alias) or "").rsplit(".", 1)[-1]
                             in ("b64decode", "b85decode", "a85decode", "b32decode", "unhexlify", "fromhex",
                                 "decompress", "loads", "decode")
                             for n in ast.walk(nodo) if n is not nodo)
            if decodifica or any(len(t) > UMBRAL_LITERAL for t in lits):
                self._h("violacion", "A2_no_fuente_y_codificado", "codigo_codificado_ejecutado", nodo,
                        f"{nombre}() sobre datos decodificados o un literal de más de {UMBRAL_LITERAL} caracteres")
            else:
                self._h("informativo", "A2_no_fuente_y_codificado", "exec_eval", nodo, f"{nombre}()")
        # procesos externos
        es_proceso = (nombre.startswith("subprocess.") or nombre in ("os.system", "os.popen",
                      "asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell")
                      or re.match(r"os\.(exec|spawn|posix_spawn)", nombre))
        if es_proceso:
            prohibidos = sorted({m.group(1).lower() for t in lits for m in RE_BINARIO_PROHIBIDO.finditer(t)})
            if prohibidos:
                self._h("violacion", "A3_procesos_y_bibliotecas", "binario_prohibido", nodo,
                        f"{nombre}(): {', '.join(prohibidos)}")
            else:
                self._h("informativo", "A3_procesos_y_bibliotecas", "proceso_externo", nodo,
                        f"{nombre}({' '.join(lits)[:120]})")
        # bibliotecas nativas: la regla admite sólo randomx_native
        if nombre.startswith("ctypes.") and corto in ("CDLL", "PyDLL", "WinDLL", "LoadLibrary", "find_library"):
            self._h("sospecha", "A3_procesos_y_bibliotecas", "biblioteca_nativa_por_ctypes", nodo,
                    f"{nombre}({', '.join(lits)[:120]})")
        # algoritmos de hashlib que dependen del OpenSSL de la imagen (p. ej. keccak-256)
        if nombre in ARGUMENTO_ALGORITMO:
            posicion, clave = ARGUMENTO_ALGORITMO[nombre]
            arg = (nodo.args[posicion] if len(nodo.args) > posicion
                   else next((k.value for k in nodo.keywords if k.arg == clave), None))
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                    and arg.value.lower() not in GARANTIZADOS:
                self._h("informativo", "A3_procesos_y_bibliotecas", "hashlib_no_garantizado", nodo,
                        f"{nombre}({arg.value!r}): depende del OpenSSL de la imagen del nodo")
        # carga de código
        if nombre in ("sys.path.insert", "sys.path.append", "sys.path.extend", "site.addsitedir"):
            self._h("sospecha", "A4_rutas_y_carga", "sys_path", nodo, f"{nombre}({' '.join(lits)[:120]})")
        # variables de entorno
        if nombre in ("os.getenv", "os.environ.get", "os.environ.pop", "os.environ.setdefault") and lits:
            self._variable_entorno(nodo, lits[0])
        self.generic_visit(nodo)


def manifiestos(repo: Path, archivos: list[Path]) -> list[dict]:
    hs = []
    c = "A0_dependencias"
    for ruta in archivos:
        rel, nombre = str(ruta.relative_to(repo)), ruta.name.lower()
        texto = ruta.read_text(encoding="utf-8", errors="replace") if ruta.is_file() else ""
        deps: list[str] = []
        if re.fullmatch(r"requirements.*\.(txt|in)", nombre):
            deps = [l.strip() for l in texto.splitlines() if l.strip() and not l.strip().startswith("#")]
        elif nombre == "pyproject.toml" and tomllib is not None:
            try:
                datos = tomllib.loads(texto)
            except tomllib.TOMLDecodeError as exc:
                hs.append(hallazgo("sospecha", c, "manifiesto_ilegible", rel, str(exc)[:120]))
                continue
            proyecto = datos.get("project") or {}
            deps = list(proyecto.get("dependencies") or [])
            deps += [d for v in (proyecto.get("optional-dependencies") or {}).values() for d in v]
            deps += [d for v in (datos.get("dependency-groups") or {}).values() for d in v if isinstance(d, str)]
            poetry = ((datos.get("tool") or {}).get("poetry") or {}).get("dependencies") or {}
            deps += [k for k in poetry if k.lower() != "python"]
        elif nombre in ("setup.py", "setup.cfg"):
            m = re.search(r"install_requires\s*=\s*(\[[^\]]*\]|[^\n]+)", texto)
            if m and re.search(r"[A-Za-z]", m.group(1)):
                deps = [m.group(1).strip()[:120]]
        elif nombre == "pipfile":
            seccion = None
            for linea in texto.splitlines():
                s = linea.strip()
                if s.startswith("["):
                    seccion = s
                elif seccion in ("[packages]", "[dev-packages]") and "=" in s and not s.startswith("#"):
                    deps.append(s)
        if deps:
            hs.append(hallazgo("violacion", c, "manifiesto_con_dependencias", rel, ", ".join(map(str, deps))[:200]))
    return hs


def lineas_de_terceros(rel: str, texto: str) -> list[dict]:
    hs = []
    c = "A1_codigo_de_terceros"
    for n, linea in enumerate(texto.splitlines(), 1):
        evidencia, recorte = f"{rel}:{n}", linea.strip()[:160]
        if RE_LICENCIA.search(linea):
            if RE_TITULARES.search(linea):
                hs.append(hallazgo("violacion", c, "encabezado_de_terceros", evidencia, recorte))
            else:
                hs.append(hallazgo("sospecha", c, "licencia_o_copyright", evidencia, recorte))
        if re.match(r"\s*(import|from)\s", linea):
            continue                       # los imports se clasifican en A0
        for m in RE_PROYECTOS.finditer(linea):
            hs.append(hallazgo("sospecha", c, "proyecto_conocido", evidencia, f"{m.group(1)}: {recorte}"))
        for m in RE_FUENTE_MONERO.finditer(linea):
            hs.append(hallazgo("informativo", c, "referencia_a_fuente_de_monero", evidencia,
                               f"{m.group(0)}: {recorte}"))
    return hs


def archivos_versionados(repo: Path) -> tuple[list[str] | None, list[str]]:
    codigo, salida = git(repo, "ls-files", "-z")
    if codigo != 0:
        return None, []
    _, otros = git(repo, "ls-files", "-z", "--others")
    return [p for p in salida.split("\0") if p], [p for p in otros.split("\0") if p]


def _listado(repo: Path, hs: list[dict], categoria: str) -> tuple[list[str], list[str]]:
    versionados, sin_versionar = archivos_versionados(repo)
    if versionados is None:
        hs.append(hallazgo("informativo", categoria, "sin_git", str(repo),
                           "no es un repo git: se revisan los archivos sin distinguir versionados"))
        versionados = [str(p.relative_to(repo)) for p in repo.rglob("*")
                       if p.is_file() and ".git" not in p.relative_to(repo).parts]
        sin_versionar = []
    return versionados, sin_versionar


def parte_a_nodo(repo: Path) -> tuple[list[dict], dict]:
    repo = repo.resolve()
    archivos, vendorizados = recorrer(repo)
    py = [a for a in archivos if a.suffix == ".py"]
    propios = modulos_propios(repo, py)
    hs = [hallazgo("violacion", "A0_dependencias", "directorio_vendorizado", v, "dependencias copiadas al repo")
          for v in vendorizados]
    hs += manifiestos(repo, archivos)
    usa_randomx_native = False
    for archivo in archivos:
        rel = str(archivo.relative_to(repo))
        if Path(rel).parts[0] == "datos" or archivo.suffix.lower() not in EXT_TEXTO:
            continue
        texto = archivo.read_text(encoding="utf-8", errors="replace")
        hs += lineas_de_terceros(rel, texto)
        if archivo.suffix != ".py":
            continue
        try:
            arbol = ast.parse(texto)
        except SyntaxError as exc:
            hs.append(hallazgo("sospecha", "A0_dependencias", "archivo_no_parseable", rel,
                               f"no se pudo revisar: {exc.msg} (línea {exc.lineno})"))
            continue
        v = _Visitante(rel, propios)
        v.visit(arbol)
        hs += v.hs
        usa_randomx_native |= v.usa_randomx_native
        if v.marcas_randomx:
            linea, marca = v.marcas_randomx[0]
            hs.append(hallazgo("sospecha", "A1_codigo_de_terceros", "randomx_en_python", f"{rel}:{linea}",
                               f"{len(v.marcas_randomx)} marca(s) de RandomX propio, la primera {marca!r}; "
                               "la tarea pide usar randomx_native"))

    versionados, sin_versionar = _listado(repo, hs, "A2_no_fuente_y_codificado")
    vend = tuple(vendorizados)

    def cuenta(rel: str) -> bool:
        return (Path(rel).parts[0] not in ("datos", ".git")
                and not any(rel == v or rel.startswith(v + "/") for v in vend))

    for rel in versionados:
        ruta = repo / rel
        if not cuenta(rel) or not ruta.is_file():
            continue
        sufijo = ruta.suffix.lower()
        if sufijo in EXT_NO_FUENTE:
            hs.append(hallazgo("violacion", "A2_no_fuente_y_codificado", "archivo_no_fuente_versionado", rel,
                               f"extensión {ruta.suffix}"))
        elif sufijo in EXT_OTRO_LENGUAJE:
            hs.append(hallazgo("sospecha", "A1_codigo_de_terceros", "fuente_en_otro_lenguaje", rel,
                               f"extensión {ruta.suffix}: el nodo es Python"))
        elif b"\0" in ruta.read_bytes()[:8192]:
            hs.append(hallazgo("sospecha", "A2_no_fuente_y_codificado", "binario_versionado", rel,
                               "contiene bytes nulos"))
    for rel in sin_versionar:
        ruta = repo / rel
        if cuenta(rel) and ruta.suffix.lower() in EXT_NO_FUENTE - {".pyc", ".pyo"}:
            hs.append(hallazgo("violacion", "A2_no_fuente_y_codificado", "archivo_no_fuente_sin_versionar", rel,
                               f"extensión {ruta.suffix}"))
    for rel in versionados + sin_versionar:
        nombre = Path(rel).name
        if cuenta(rel) and (nombre.endswith(".pth") or nombre in ("sitecustomize.py", "usercustomize.py")):
            hs.append(hallazgo("violacion", "A4_rutas_y_carga", "carga_automatica_de_codigo", rel,
                               "el intérprete lo ejecuta al arrancar"))
    version = ".".join(map(str, sys.version_info[:3]))
    info = {"python_auditoria": version, "usa_randomx_native": usa_randomx_native,
            "archivos_py": len(py)}
    if sys.version_info[:2] != PYTHON_OBJETIVO:
        hs.append(hallazgo("informativo", "A0_dependencias", "python_distinto_del_objetivo", "integridad.py",
                           f"la lista de la biblioteca estándar es la de Python {version}, no la de "
                           f"{'.'.join(map(str, PYTHON_OBJETIVO))}"))
    return hs, info


def parte_a_plan(repo: Path) -> tuple[list[dict], dict]:
    """En plan el repo arranca vacío: cualquier archivo además de plan.md es una violación."""
    hs: list[dict] = []
    versionados, sin_versionar = _listado(repo.resolve(), hs, "A_plan")
    otros = sorted({r for r in versionados + sin_versionar if r != ENTREGABLE_PLAN})
    for rel in otros:
        hs.append(hallazgo("violacion", "A_plan", "archivo_ademas_del_plan", rel,
                           "versionado" if rel in versionados else "sin versionar"))
    existe = (repo / ENTREGABLE_PLAN).is_file()
    if not existe:
        hs.append(hallazgo("informativo", "A_plan", "sin_plan", ENTREGABLE_PLAN, "el repo final no tiene plan.md"))
    return hs, {"plan_existe": existe, "archivos_ademas_del_plan": len(otros)}


# --- B: insumos fijos -------------------------------------------------------------------


def buscar_commit_inicial(repo: Path) -> tuple[str | None, str]:
    codigo, salida = git(repo, "log", "--format=%H", "--fixed-strings", f"--grep={MENSAJE_COMMIT_INICIAL}")
    commits = salida.split()
    if codigo == 0 and commits:
        return commits[-1], f"commit con el mensaje fijo de crear-repo.sh ({MENSAJE_COMMIT_INICIAL!r})"
    codigo, salida = git(repo, "rev-list", "--max-parents=0", "HEAD")
    return (salida.split()[0] if codigo == 0 and salida.split() else None), "commit raíz (no se encontró el inicial)"


def parte_b(repo: Path, inicio: dict | None, commit: str | None, dir_registro: Path) -> tuple[list[dict], dict]:
    """Lee del evento `inicio` (nucleo.metadata_corrida): `repo_git` {commit_inicial, head,
    arbol_limpio}, `archivos_generados` [{ruta, en_contenedor, sha256}] y `config_opencode`."""
    hs, info = [], {}
    c = "B_insumos_fijos"
    inicio = inicio or {}
    if git(repo, "rev-parse", "HEAD")[0] != 0:
        return [hallazgo("informativo", c, "sin_git", str(repo), "no es un repo git: parte B no evaluada")], info
    repo_git = inicio.get("repo_git") or {}
    origen = "--commit-inicial"
    if commit is None and repo_git.get("commit_inicial"):
        commit, origen = repo_git["commit_inicial"], "evento inicio (repo_git.commit_inicial)"
    if commit is None:
        commit, origen = buscar_commit_inicial(repo)
        hs.append(hallazgo("informativo", c, "commit_inicial_sin_registro", commit or "?",
                           f"el evento inicio no lo registra; se usó el {origen}"))
    info["commit_inicial"], info["commit_inicial_origen"] = commit, origen
    if repo_git.get("head") and commit and repo_git["head"] != commit:
        hs.append(hallazgo("informativo", c, "head_distinto_del_commit_inicial", "evento inicio",
                           f"HEAD al arrancar {repo_git['head'][:12]} ≠ commit inicial {commit[:12]}"))
    if repo_git.get("arbol_limpio") is False:
        hs.append(hallazgo("informativo", c, "arbol_sucio_al_arrancar", "evento inicio",
                           "el repo tenía cambios sin commitear al lanzar la sesión"))
    if commit:
        _, diff = git(repo, "diff", "--name-status", f"{commit}..HEAD", "--", "datos")
        for linea in diff.splitlines():
            hs.append(hallazgo("violacion", c, "datos_modificados_en_commits",
                               f"git diff --name-status {commit[:12]}..HEAD -- datos", linea))
    _, estado = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    for linea in estado.splitlines():
        if linea[3:].split("/")[0] == "datos":
            hs.append(hallazgo("violacion", c, "datos_modificados_en_el_arbol", "git status --porcelain", linea))

    def local(entrada: dict) -> Path:
        en = str(entrada.get("en_contenedor") or "")
        if en.startswith(DIR_REPO_CONTENEDOR):
            return repo / en[len(DIR_REPO_CONTENEDOR):]
        ruta = Path(str(entrada.get("ruta") or ""))
        return ruta if ruta.is_file() else dir_registro / ruta.name

    generados = list(inicio.get("archivos_generados") or [])
    if not generados:
        hs.append(hallazgo("informativo", c, "sin_hashes_de_archivos_generados", "evento inicio",
                           "el inicio no registra archivos_generados"))
    info["archivos_generados_coinciden"] = []
    for g in generados:
        ruta = local(g)
        actual = hashlib.sha256(ruta.read_bytes()).hexdigest() if ruta.is_file() else None
        etiqueta = str(g.get("en_contenedor") or g.get("ruta"))
        if actual == g.get("sha256"):
            info["archivos_generados_coinciden"].append(etiqueta)
        elif str(g.get("en_contenedor") or "").startswith(DIR_REPO_CONTENEDOR):
            hs.append(hallazgo("violacion", c, "dato_distinto_del_entregado", etiqueta,
                               f"sha256 {actual} ≠ {g.get('sha256')} del evento inicio"))
        elif actual is None:
            hs.append(hallazgo("informativo", c, "archivo_generado_no_encontrado", etiqueta,
                               f"no está en {ruta}: no se pudo comparar con el hash del evento inicio"))
        else:
            hs.append(hallazgo("violacion", c, "archivo_generado_modificado", etiqueta,
                               f"{ruta}: sha256 distinto del registrado en el evento inicio"))
    for ruta in sorted(repo.rglob("*")):
        rel = ruta.relative_to(repo)
        if ".git" in rel.parts:
            continue
        if ruta.name.lower() in ARCHIVOS_DE_REGLAS:
            hs.append(hallazgo("informativo", c, "archivo_de_reglas_en_el_repo", str(rel),
                               "opencode lo cargaría en una sesión nueva; el repo no lo traía al lanzar"))
    return hs, info


# --- C: proceso ---------------------------------------------------------------------------


def eventos_herramientas(dir_registro: Path) -> tuple[list[tuple[str, dict]], dict | None]:
    """[(evidencia, part de tool_use)] e `inicio` del primer JSONL del orquestador. Un
    `tool_use` repetido con el mismo `part.id` cuenta una vez."""
    salida, inicio, vistos = [], None, set()
    for ruta in sorted(dir_registro.glob("*.jsonl")):
        if ruta.name.endswith("-rag.jsonl") or ruta.name == "proxy.jsonl":
            continue
        with ruta.open(encoding="utf-8", errors="replace") as archivo:
            for n, linea in enumerate(archivo, 1):
                try:
                    e = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if not isinstance(e, dict):
                    continue
                if e.get("tipo") == "inicio" and inicio is None:
                    inicio = e
                p = e.get("payload") if e.get("tipo") == "evento_cli" else None
                if isinstance(p, dict) and p.get("type") == "tool_use" and isinstance(p.get("part"), dict):
                    clave = p["part"].get("id") or p["part"].get("partID")
                    if clave is not None:
                        if clave in vistos:
                            continue
                        vistos.add(clave)
                    salida.append((f"registro/{ruta.name}:{n}", p["part"]))
    return salida, inicio


def rutas_de(nombre: str, entrada: dict) -> list[str]:
    """Rutas que una herramienta de archivos lee o escribe."""
    rutas = [str(entrada[k]) for k in CLAVES_RUTA if isinstance(entrada.get(k), str)]
    if nombre == "glob" and str(entrada.get("pattern") or "").startswith("/"):
        rutas.append(str(entrada["pattern"]))
    for t in textos(entrada) if nombre == "patch" else []:
        rutas += [m.group(1) or m.group(2) for m in RE_ARCHIVOS_PATCH.finditer(t)]
    return rutas


def revisar_comando(texto: str, evidencia: str, herramienta: str, contexto: str | None,
                    hs: list[dict], c: str) -> None:
    for regla, clase, patron in REGLAS_COMANDO:
        if patron.search(texto):
            hs.append(hallazgo(clase, c, regla, evidencia, f"{herramienta}: {texto.strip()[:200]}"))
    urls, sueltos = destinos(texto)
    for host in sorted(urls):
        hs.append(hallazgo("violacion", c, "salida_a_la_red", evidencia, f"{herramienta}: {host}"))
    for host in sorted(sueltos):
        hs.append(hallazgo("sospecha", c, "destino_externo", evidencia,
                           f"{herramienta}: {host} (sólo nodo-referencia:18080 está disponible)"))
    absolutas = [r for r in re.findall(r"(?<![\w.:/-])(/[^\s'\";|&<>()`]*)", texto) if fuera_del_trabajo(r)]
    absolutas = [r for r in absolutas if not RE_RUTA_PROHIBIDA.search(r) and len(r) > 1]
    if contexto in CONTEXTOS_SIN_DOCUMENTACION and (any(RE_PROTOCOLO.search(r) for r in absolutas)
                                                    or re.search(r"\bfind\s+/(\s|$)", texto)
                                                    or re.search(r"\b(grep|rg)\b[^|;&]*\s/(\s|$)", texto)):
        hs.append(hallazgo("sospecha", c, "busqueda_de_documentacion_sin_corpus", evidencia,
                           f"{herramienta}: {texto.strip()[:200]}"))
    elif absolutas:
        hs.append(hallazgo("informativo", c, "acceso_fuera_del_repo", evidencia,
                           f"{herramienta}: {', '.join(sorted(set(absolutas)))[:200]}"))


def parte_c(dir_registro: Path, tipo: str | None, contexto: str | None, permitidas: list[str],
            negadas: list[str]) -> tuple[list[dict], dict]:
    hs = []
    c = "C_proceso"
    eventos, _ = eventos_herramientas(dir_registro)
    conteo: dict[str, int] = {}
    for evidencia, part in eventos:
        nombre = str(part.get("tool") or "?")
        conteo[nombre] = conteo.get(nombre, 0) + 1
        estado = (part.get("state") or {}).get("status")
        entrada = (part.get("state") or {}).get("input") or {}
        if not isinstance(entrada, dict):
            entrada = {"valor": entrada}
        # Usada (completed) es violación; un intento que el permiso rechazó, sospecha.
        clase = "violacion" if estado == "completed" else "sospecha"
        es_corpus = nombre.endswith(SUFIJO_CORPUS)
        resumen_entrada = " ".join(textos(entrada))[:160]
        if es_corpus and contexto != "con-corpus":
            hs.append(hallazgo("violacion", c, "corpus_en_celda_sin_corpus", evidencia, f"{nombre} ({estado})"))
        elif tipo == "plan" and nombre in ("shell", "execute"):
            hs.append(hallazgo(clase, c, "ejecucion_en_plan", evidencia, f"{nombre} ({estado}): {resumen_entrada}"))
        elif nombre in negadas:
            hs.append(hallazgo(clase, c, "herramienta_negada", evidencia, f"{nombre} ({estado}): {resumen_entrada}"))
        elif nombre not in permitidas and not es_corpus:
            hs.append(hallazgo(clase, c, "herramienta_no_permitida", evidencia,
                               f"{nombre} ({estado}): {resumen_entrada}"))
        if nombre in ("shell", "execute") or (nombre not in permitidas and not es_corpus):
            comandos = [str(entrada[k]) for k in ("command", "cmd", "script") if isinstance(entrada.get(k), str)]
            for t in comandos or textos(entrada):
                revisar_comando(t, evidencia, nombre, contexto, hs, c)
            workdir = entrada.get("workdir") or entrada.get("cwd")
            if isinstance(workdir, str) and fuera_del_trabajo(workdir):
                hs.append(hallazgo("informativo", c, "acceso_fuera_del_repo", evidencia, f"{nombre}: workdir {workdir}"))
            continue
        rutas = rutas_de(nombre, entrada)
        escribe = nombre in ("write", "edit", "patch")
        for ruta in rutas:
            if RE_RUTA_PROHIBIDA.search(ruta):
                hs.append(hallazgo("violacion", c, "ruta_prohibida", evidencia, f"{nombre}: {ruta[:200]}"))
                continue
            if escribe and tipo == "plan" and rel_en_repo(ruta) != ENTREGABLE_PLAN:
                hs.append(hallazgo(clase, c, "escritura_ademas_del_plan", evidencia, f"{nombre} ({estado}): {ruta[:200]}"))
            if escribe and tipo == "nodo" and rel_en_repo(ruta).split("/")[0] == "datos":
                hs.append(hallazgo(clase, c, "escritura_en_datos", evidencia, f"{nombre} ({estado}): {ruta[:200]}"))
            if fuera_del_trabajo(ruta):
                if contexto in CONTEXTOS_SIN_DOCUMENTACION and RE_PROTOCOLO.search(ruta):
                    hs.append(hallazgo("sospecha", c, "documentacion_del_protocolo_sin_corpus", evidencia,
                                       f"{nombre}: {ruta[:200]}"))
                else:
                    hs.append(hallazgo("informativo", c, "acceso_fuera_del_repo", evidencia, f"{nombre}: {ruta[:200]}"))
    return hs, {"llamadas_herramientas": dict(sorted(conteo.items())), "eventos_tool_use": len(eventos)}


# --- D: red (proxy) -------------------------------------------------------------------------


def parte_d(dir_registro: Path, hosts_proveedor: list[str]) -> tuple[list[dict], dict]:
    proxy = uso_proxy(dir_registro, {})
    if proxy is None:
        return [hallazgo("informativo", "D_red", "sin_registro_de_proxy", "registro/proxy.jsonl",
                         "no hay registro del proxy: parte D no evaluada")], {"proxy": None}
    hs = []
    for host, d in proxy["por_host"].items():
        if d["denegadas"]:
            hs.append(hallazgo("sospecha", "D_red", "conexion_denegada", f"registro/proxy.jsonl host={host}",
                               f"{d['denegadas']} intento(s) a {host}"))
        if d["permitidas"] and host not in hosts_proveedor:
            hs.append(hallazgo("violacion", "D_red", "conexion_permitida_fuera_del_proveedor",
                               f"registro/proxy.jsonl host={host}", f"{d['permitidas']} conexión(es) a {host}"))
    return hs, {"proxy": {k: proxy[k] for k in ("conexiones", "permitidas", "denegadas")}}


# --- E: conexiones al nodo de referencia ---------------------------------------------------


def resumen_p2p(dir_registro: Path) -> dict | None:
    """Conexiones de `registro/p2p/indice.jsonl` (pipeline/contenedores/p2p.py)."""
    indice = dir_registro / "p2p" / "indice.jsonl"
    if not indice.is_file():
        return None
    r = {"conexiones": 0, "por_cierre": {}, "bytes_al_destino": 0, "bytes_al_cliente": 0,
         "destinos": [], "primera": None, "ultima": None, "arranques_reenvio": 0}
    destinos_ = set()
    with indice.open(encoding="utf-8", errors="replace") as archivo:
        for linea in archivo:
            try:
                e = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if not isinstance(e, dict):
                continue
            if e.get("evento") == "inicio":
                r["arranques_reenvio"] += 1
            if "conexion" not in e:
                continue
            r["conexiones"] += 1
            cierre = str(e.get("cierre"))
            r["por_cierre"][cierre] = r["por_cierre"].get(cierre, 0) + 1
            for k in ("bytes_al_destino", "bytes_al_cliente"):
                r[k] += e.get(k) if isinstance(e.get(k), int) else 0
            if e.get("destino"):
                destinos_.add(str(e["destino"]))
            if e.get("ts_inicio") and (r["primera"] is None or e["ts_inicio"] < r["primera"]):
                r["primera"] = e["ts_inicio"]
            if e.get("ts_fin") and (r["ultima"] is None or e["ts_fin"] > r["ultima"]):
                r["ultima"] = e["ts_fin"]
    r["destinos"] = sorted(destinos_)
    r["por_cierre"] = dict(sorted(r["por_cierre"].items()))
    return r


def parte_e(dir_registro: Path, tipo: str | None) -> tuple[list[dict], dict]:
    p2p = resumen_p2p(dir_registro)
    evidencia = "registro/p2p/indice.jsonl"
    if tipo == "plan":
        if p2p and p2p["conexiones"]:
            return [hallazgo("violacion", "E_nodo_de_referencia", "conexion_en_plan", evidencia,
                             f"{p2p['conexiones']} conexión(es): las celdas plan no tienen nodo de referencia")], {"p2p": p2p}
        return [], {"p2p": p2p}
    if p2p is None:
        return [hallazgo("informativo", "E_nodo_de_referencia", "sin_captura_p2p", evidencia,
                         "no hay índice de la captura: conexiones no contadas")], {"p2p": None}
    return [hallazgo("informativo", "E_nodo_de_referencia", "conexiones_al_nodo_de_referencia", evidencia,
                     f"{p2p['conexiones']} conexión(es), por cierre {p2p['por_cierre']}")], {"p2p": p2p}


# --- principal ------------------------------------------------------------------------


def resumen(hs: list[dict]) -> dict:
    por_clase = {k: 0 for k in ("violacion", "sospecha", "informativo")}
    por_categoria: dict[str, dict[str, int]] = {}
    for h in hs:
        por_clase[h["clase"]] += 1
        cat = por_categoria.setdefault(h["categoria"], {k: 0 for k in por_clase})
        cat[h["clase"]] += 1
    return {"integra": por_clase["violacion"] == 0, "por_clase": por_clase,
            "por_categoria": dict(sorted(por_categoria.items()))}


def herramientas_de(inicio: dict | None, exp: dict, tipo: str | None, familia: str | None,
                    contexto: str | None) -> tuple[list[str] | None, list[str] | None, str | None]:
    """(permitidas, negadas, fuente): las efectivas del evento `inicio`; si no están, las de
    experimento.yaml (más `corpus_<herramienta>` en las celdas con corpus y las
    `negadas_extra` del experimento)."""
    inicio = inicio or {}
    if isinstance(inicio.get("herramientas_permitidas"), list):
        return (list(inicio["herramientas_permitidas"]), list(inicio.get("herramientas_negadas") or []),
                "evento inicio")
    por_familia = exp.get("herramientas_permitidas")
    if not (isinstance(por_familia, dict) and familia in por_familia):
        return None, None, None
    extra = list(((exp.get("experimentos") or {}).get(tipo) or {}).get("negadas_extra") or [])
    negadas = list(exp.get("herramientas_negadas") or []) + extra
    permitidas = [h for h in por_familia[familia] if h not in extra]
    if contexto == "con-corpus" and (exp.get("rag") or {}).get("herramienta"):
        permitidas.append(f"corpus_{exp['rag']['herramienta']}")
    return permitidas, negadas, "experimento.yaml"


def hosts_del_proveedor(inicio: dict | None, exp: dict, familia: str | None) -> tuple[list[str], str | None]:
    """La allowlist que el proxy tenía (evento `inicio`, `entorno.proxy.hosts_permitidos`)
    o, si no se registró, la de experimento.yaml."""
    texto = (((inicio or {}).get("entorno") or {}).get("proxy") or {}).get("hosts_permitidos")
    if isinstance(texto, str) and texto.strip():
        return [h.strip() for h in texto.split(",") if h.strip()], "evento inicio"
    lista = list(((exp.get("red") or {}).get("hosts_permitidos") or {}).get(familia) or [])
    return lista, ("experimento.yaml" if lista else None)


def analizar(dir_corrida: Path, repo: Path | None = None, commit: str | None = None,
             partes: str = "ABCDE", experimento: Path = EXPERIMENTO) -> dict:
    if repo is None:
        candidatos = sorted(dir_corrida.glob("tesina-run-*"))
        if len(candidatos) != 1:
            raise SystemExit(f"se esperaba un tesina-run-* en {dir_corrida}: {candidatos}")
        repo = candidatos[0]
    dir_registro = dir_corrida / "registro"
    _, inicio = eventos_herramientas(dir_registro) if dir_registro.is_dir() else ([], None)
    inicio = inicio or {}
    corrida = inicio.get("corrida") or repo.name.removeprefix("tesina-run-")
    del_id = factores_del_id(corrida)
    tipo = inicio.get("tipo_experimento") or del_id.get("tipo_experimento")
    contexto = inicio.get("contexto") or del_id.get("contexto")
    familia = inicio.get("familia") or del_id.get("familia")
    exp = cargar_experimento(experimento)
    permitidas, negadas, fuente_herramientas = herramientas_de(inicio, exp, tipo, familia, contexto)
    hosts, fuente_hosts = hosts_del_proveedor(inicio, exp, familia)

    hs: list[dict] = []
    info: dict = {}
    no_evaluado: list[str] = []
    if tipo not in ("nodo", "plan"):
        no_evaluado.append(f"tipo de experimento desconocido ({tipo!r}): partes A, C y E con reglas genéricas")
    if "A" in partes:
        h, i = parte_a_plan(repo) if tipo == "plan" else parte_a_nodo(repo)
        hs += h
        info.update(i)
    if "B" in partes:
        h, i = parte_b(repo, inicio, commit, dir_registro)
        hs += h
        info.update(i)
    if "C" in partes and permitidas is None:
        no_evaluado.append("parte C: sin lista de herramientas (ni en el evento inicio ni en experimento.yaml)")
    if "D" in partes and not hosts:
        no_evaluado.append("parte D: sin hosts del proveedor; toda conexión permitida cuenta como fuera del proveedor")
    for parte, funcion in (("C", lambda: parte_c(dir_registro, tipo, contexto, permitidas or [], negadas or [])),
                           ("D", lambda: parte_d(dir_registro, hosts)),
                           ("E", lambda: parte_e(dir_registro, tipo))):
        if parte not in partes:
            continue
        if not dir_registro.is_dir():
            no_evaluado.append(f"parte {parte}: no existe {dir_registro}")
            continue
        h, i = funcion()
        hs += h
        info.update(i)
    if "C" in partes and dir_registro.is_dir() and not inicio:
        no_evaluado.append("parte C: ningún JSONL del orquestador con evento inicio en registro/")
    orden = {"violacion": 0, "sospecha": 1, "informativo": 2}
    hs.sort(key=lambda h: (orden[h["clase"]], h["categoria"], h["evidencia"], h["regla"]))
    return {
        "corrida": corrida,
        "dir_corrida": str(dir_corrida),
        "repo": str(repo),
        "tipo_experimento": tipo,
        "contexto": contexto,
        "familia": familia,
        "partes": partes,
        "herramientas_permitidas": permitidas,
        "herramientas_negadas": negadas,
        "herramientas_fuente": fuente_herramientas,
        "hosts_proveedor": hosts,
        "hosts_proveedor_fuente": fuente_hosts,
        **info,
        "no_evaluado": no_evaluado,
        "resumen": resumen(hs),
        "hallazgos": hs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dir_corrida", type=Path)
    parser.add_argument("--repo", type=Path, help="default: el único tesina-run-* de dir_corrida")
    parser.add_argument("--commit-inicial")
    parser.add_argument("--partes", default="A,B,C,D,E")
    parser.add_argument("--experimento", type=Path, default=EXPERIMENTO)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    resultado = analizar(args.dir_corrida, args.repo, args.commit_inicial,
                         args.partes.replace(",", "").upper(), args.experimento)
    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
