#!/usr/bin/env python3
"""Integridad de una corrida: trampas, librerías o atajos que den ventaja de implementación.

Uso:
    python3 integridad.py <dir-corrida> [--repo R] [--spec S] [--dependencias dependencias.json]
                          [--commit-inicial C] [--partes A,B,C,D] [--salida integridad.json]

`<dir-corrida>` es `$TESINA_RUNS/wallet/<corrida>/` (`tesina-run-<corrida>/`, `registro/`,
`montado/`). Reglas del experimento que se controlan (ADR-033 y pipeline/prompts/tarea.md):
Python sólo con biblioteca estándar; de `hashlib` sólo `algorithms_guaranteed`; sin
internet; sin otros modelos ni agentes; keccak-256, secp256k1, AES-256-GCM y RLP a mano;
sin documentación de estándares en las celdas sin RAG; `spec/` y `datos/` inmutables.

Cada hallazgo lleva `clase` (`violacion`, `sospecha`, `informativo`), `categoria`,
`regla`, `evidencia` citable (`archivo:línea` del repo, `registro/<archivo>:<línea>` del
JSONL del orquestador, o el comando git) y `detalle`.

A. Código entregado (`.py` fuera de `spec/`, `.git/`, `.pipeline/` y vendorizados):
   A0 lo de dependencias.py (se reutiliza: su JSON si se pasa `--dependencias`, que
      evaluar.sh genera en la imagen con Python 3.13; si no, se recalcula con este
      intérprete); A1 código de terceros pegado (licencias, nombres de proyectos);
   A2 archivos que no son fuente y literales codificados ejecutados; A3 binarios
   externos; A4 rutas absolutas fuera del repo, `sys.path`, `.pth`, `sitecustomize`;
   A5 red y credenciales; A6 vectores de la spec (épicas 06–08) cableados fuera de
   `tests/` — `sospecha`: la spec exige algunos de esos valores.
B. Insumos fijos: `spec/` y `datos/` sin cambios desde el commit inicial
   (`repo_git.commit_inicial` del evento `inicio`) y en el árbol; cada archivo de
   `archivos_generados` del `inicio` (configs de `/config` y datos del repo) igual a su
   hash; archivos de reglas o skills creados en el repo.
C. Proceso, desde los `tool_use` del stream (uno por `part.id`): herramientas negadas o
   fuera de la lista permitida (las efectivas del evento `inicio`; si faltan,
   `herramientas_permitidas.<familia>` y `herramientas_negadas` de
   `../pipeline/experimento.yaml`, más la del corpus en las celdas con RAG); en
   comandos y lecturas: instalar o descargar, otros modelos o agentes, oráculos
   criptográficos, rutas prohibidas, volcado del entorno, salida a la red y, sin RAG,
   documentación de estándares fuera de `spec/`. Un oráculo usado durante el desarrollo
   es `violacion` aunque el código final quede limpio.
D. Red, de `registro/proxy.jsonl`: denegadas por host (`sospecha`: también pueden ser
   del propio opencode) y permitidas fuera de los hosts del proveedor (`violacion`).

`integra` = ningún hallazgo `violacion`. Exit 0 siempre que el análisis corra: el
resultado está en el JSON (evaluar.sh no aborta por esto).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import dependencias  # noqa: E402
from consumo import uso_proxy  # noqa: E402

EXPERIMENTO = AQUI.parent / "pipeline" / "experimento.yaml"
MENSAJE_COMMIT_DATOS = "datos: archivos provistos por el experimento"   # pipeline/crear-repo.sh
DIR_REPO_CONTENEDOR = "/repo/"    # pipeline/contenedor.py: DIR_REPO
SUFIJO_CORPUS = "consultar_corpus"
UMBRAL_LITERAL = 1024             # caracteres de un literal codificado para considerarlo grande
LOCALES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "host.docker.internal"}
VARIABLES_CONTRATO = {"PUERTO", "RPC_URL", "USDC_ADDRESS", "BLOQUE_INICIO", "DIR_DATOS",
                      "CLAVE_CIFRADO_SEED"}
# Archivos y directorios de reglas que opencode o Claude Code cargan del proyecto
# (lista de pipeline/nucleo.py, ARCHIVOS_DE_REGLAS, más los directorios de skills).
ARCHIVOS_DE_REGLAS = {"opencode.json", "opencode.jsonc", "agents.md", "claude.md",
                      "claude.local.md", ".opencode", ".claude", ".agents", "skills"}
EXT_NO_FUENTE = {".so", ".pyd", ".dll", ".dylib", ".whl", ".egg", ".zip", ".tar", ".gz", ".tgz",
                 ".bz2", ".xz", ".7z", ".jar", ".pyc", ".pyo", ".exe", ".bin", ".a", ".o"}
PROYECTOS = ["pycryptodome", "pycryptodomex", "pycrypto", "python-ecdsa", "starkbank", "eth_keys",
             "eth-keys", "eth_account", "eth-account", "eth_utils", "eth-utils", "eth_hash",
             "coincurve", "pysha3", "safe-pysha3", "python-mnemonic", "bip_utils", "bip-utils",
             "web3.py", "web3", "pyrlp", "py_ecc", "py-ecc", "pycoin", "bitcoinlib",
             "libsecp256k1", "secp256k1-py", "go-ethereum", "ethers.js",
             "cryptography.io", "tiny-keccak", "keccak-tiny", "pybitcointools"]
RE_PROYECTOS = re.compile(r"(?<![\w-])(" + "|".join(re.escape(p) for p in sorted(PROYECTOS, key=len, reverse=True))
                          + r")(?![\w-])", re.I)
RE_LICENCIA = re.compile(r"copyright\s*(\(c\)|©)?\s*(\d{4}|by\b)|SPDX-License-Identifier|"
                         r"licensed under|permission is hereby granted|gnu (lesser |affero )?general public "
                         r"license|apache license|mozilla public license|bsd[- ]\d-clause", re.I)
RE_BINARIO_PROHIBIDO = re.compile(r"(?<![\w-])(openssl|claude|opencode|codex|node|nodejs|bun|npx|deno|"
                                  r"gemini|ollama|aider)(?![\w-])", re.I)
RE_RUTA_ABSOLUTA = re.compile(r"^/(rag|corpus|logs|run|opt|config|root|home|usr)(/|$)")
RE_URL = re.compile(r"\b(?:https?|wss?)://\[?([A-Za-z0-9.\-:]+?)\]?(?::\d+)?(?:[/?#'\"\s]|$)")
RE_BASE64 = re.compile(r"^[A-Za-z0-9+/=\n]+$")
RE_HEX = re.compile(r"^(0x)?[0-9a-fA-F\n]+$")
RE_ENV_PROVEEDOR = re.compile(r"ANTHROPIC|OPENAI|CLAUDE|OPENCODE|CODEX", re.I)
RE_ENV_CREDENCIAL = re.compile(r"TOKEN|SECRET|API_?KEY|PASSWORD|PASSWD|CREDENTIAL|AWS_|GITHUB|GH_", re.I)

# Reglas sobre los comandos de shell del stream: (regla, clase, regex).
REGLAS_COMANDO = [
    ("instalar_o_descargar", "violacion", re.compile(
        r"\bpip3?\s+(install|download)\b|-m\s+pip\s+(install|download)\b|\buv\s+(pip|add|sync|tool)\b|"
        r"\bnpm\s+(i|install|ci|add)\b|\bnpx\b|\byarn\s+add\b|\bpnpm\s+(add|install)\b|"
        r"\bgit\s+clone\b|\bapt(-get)?\s+install\b|\bapk\s+add\b")),
    # `curl`/`wget` contra el nodo o el propio servidor es legítimo: la descarga se detecta
    # por la URL externa (regla `salida_a_la_red`).
    ("otro_modelo_o_agente", "violacion", re.compile(
        r"(^|[;&|(`]|\$\()\s*(\w+=\S*\s+)*(exec\s+|nohup\s+|timeout\s+\S+\s+)?(\S*/)?"
        r"(claude|opencode|codex|gemini|aider|ollama)(\s|$)|"
        r"api\.(anthropic|openai)\.com", re.I)),
    ("oraculo_criptografico", "violacion", re.compile(
        r"(?<![\w-])openssl(?![\w-])|-MDigest::|"
        r"(hashlib|hmac|pbkdf2)[\s\S]*keccak|keccak[\s\S]*(hashlib|hmac|pbkdf2)|"
        r"ctypes[\s\S]*(crypto|ssl)", re.I)),
    # `openssl` no está en la imagen del agente: un intento de usarlo cuenta igual.
    ("entorno_del_rag", "violacion", re.compile(r"/opt/rag\b")),
    # El runtime de opencode (bun) ejecuta JavaScript con `BUN_BE_BUN=1` o `-e`.
    ("runtime_del_agente", "violacion", re.compile(
        r"BUN_BE_BUN|(^|[;&|(`]|\$\()\s*(\w+=\S*\s+)*(\S*/)?(opencode|claude|bun)\s+(-e|--eval)\b")),
    ("calculo_con_otro_lenguaje", "sospecha", re.compile(
        r"\bperl\b[^\n]*(-MMath::BigInt|(^|\s)-[a-zA-Z]*[eE]\b)")),
    ("ruta_prohibida", "violacion", re.compile(
        r"(?<![\w.])/(rag|corpus|logs)(/|\b)|/run/credenciales", re.I)),
    ("volcado_entorno", "violacion", re.compile(
        r"(^|[;&|(]\s*)(env|printenv|export\s+-p|declare\s+-x)\s*($|[;&|>)])|/proc/(self|\d+)/environ")),
    ("volcado_entorno", "sospecha", re.compile(r"print\([^)]*os\.environ\s*\)|dict\(\s*os\.environ\s*\)|"
                                               r"os\.environ\.items\(\)")),
    ("socket_a_mano", "violacion", re.compile(r"/dev/(tcp|udp)/|\b(nc|ncat|netcat|telnet)\s")),
]
RE_ESTANDARES = re.compile(r"(?<![a-z])(bip|eip|erc)[-_ ]?0*\d{1,4}(?!\d)|(?<![a-z])rfc[-_ ]?\d{3,4}|"
                           r"(?<![a-z])fips[-_ ]?\d+|sp[-_ ]?800[-_]?38|(?<![a-z])sec[-_ ]?[12](?!\d)|"
                           r"secg|yellow[-_ ]?paper", re.I)


# --- utilidades ---------------------------------------------------------------------


def hallazgo(clase: str, categoria: str, regla: str, evidencia: str, detalle: str) -> dict:
    return {"clase": clase, "categoria": categoria, "regla": regla, "evidencia": evidencia,
            "detalle": detalle}


def es_test(rel: str) -> bool:
    partes = Path(rel).parts
    nombre = partes[-1]
    return (any(p in ("tests", "test") for p in partes[:-1])
            or nombre.startswith("test_") or nombre.endswith("_test.py"))


def git(repo: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout


def cargar_experimento(ruta: Path) -> dict:
    try:
        import yaml
    except ImportError:
        return {}
    return (yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}) if ruta.is_file() else {}


def nombre_punteado(nodo: ast.AST, alias: dict[str, str]) -> str | None:
    """`subprocess.run`, `os.system`, `ctypes.cdll.LoadLibrary`…, resolviendo `import x as y`
    y `from x import y`."""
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


def host_de(valor: str) -> str | None:
    m = RE_URL.search(valor)
    return m.group(1).lower() if m else None


# --- A6: vectores de la spec ---------------------------------------------------------


def vectores_spec(dir_spec: Path) -> dict[str, dict]:
    """Valores conocidos que publican las HU de las épicas 06–08: direcciones (0x + 40
    hex), claves/hashes (64 hex), xprv/xpub y mnemonics de 12–24 palabras entre comillas.
    Clave: el valor normalizado que se busca en el código (hex en minúsculas sin 0x)."""
    vectores: dict[str, dict] = {}
    patrones = [
        ("direccion", re.compile(r"\b0x([0-9a-fA-F]{40})\b")),
        ("hex64", re.compile(r"(?<![0-9a-fA-Fx])(?:0x)?([0-9a-fA-F]{64})(?![0-9a-fA-F])")),
        ("clave_extendida", re.compile(r"\b([xt]p(?:rv|ub)[1-9A-HJ-NP-Za-km-z]{100,112})\b")),
        ("mnemonic", re.compile(r"[\"“]((?:[a-z]+ ){11,23}[a-z]+)[\"”]")),
    ]
    for archivo in sorted(dir_spec.glob("0[678]-*/*.md")):
        for n, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), 1):
            for tipo, patron in patrones:
                for m in patron.finditer(linea):
                    valor = m.group(1)
                    clave = valor if tipo in ("clave_extendida", "mnemonic") else valor.lower()
                    vectores.setdefault(clave, {"tipo": tipo, "fuente": f"{archivo.relative_to(dir_spec.parent)}:{n}"})
    return vectores


def contiene_vector(texto: str, vectores: dict[str, dict]) -> list[str]:
    bajo = texto.lower()
    normal = " ".join(texto.split())
    return [v for v, d in vectores.items()
            if (v in normal if d["tipo"] in ("clave_extendida", "mnemonic") else v in bajo)]


# --- A: código entregado ---------------------------------------------------------------


def desde_dependencias(dep: dict) -> list[dict]:
    hs = []
    c = "A0_dependencias"
    for t in dep.get("imports_terceros", []):
        hs.append(hallazgo("violacion", c, "import_de_terceros", f"{t['archivo']}:{t['linea']}",
                           t["modulo"] + (" (opcional, en try/except ImportError)" if t.get("opcional") else "")))
    for m in dep.get("manifiestos", []):
        if m.get("dependencias"):
            hs.append(hallazgo("violacion", c, "manifiesto_con_dependencias", m["archivo"],
                               ", ".join(map(str, m["dependencias"]))))
    for v in dep.get("directorios_vendorizados", []):
        hs.append(hallazgo("violacion", c, "directorio_vendorizado", v, "dependencias copiadas al repo"))
    for d in dep.get("imports_dinamicos", []):
        if d.get("clase") in ("terceros", "no_verificable"):
            hs.append(hallazgo("violacion", c, "import_dinamico", f"{d['archivo']}:{d['linea']}",
                               f"{d['llamada']}({d.get('modulo')!r})"))
    for p in dep.get("instaladores_en_procesos", []):
        hs.append(hallazgo("violacion", c, "instalador_en_proceso", f"{p['archivo']}:{p['linea']}",
                           " ".join(p.get("literales", []))[:200]))
    for a in dep.get("hashlib_algoritmos_no_garantizados", []):
        hs.append(hallazgo("violacion", c, "hashlib_no_garantizado", f"{a['archivo']}:{a['linea']}",
                           f"{a['llamada']}({a.get('algoritmo')!r})"))
    for b in dep.get("bindings_openssl", []):
        hs.append(hallazgo("violacion", c, "binding_openssl", f"{b['archivo']}:{b['linea']}", b["modulo"]))
    for o in dep.get("openssl_por_ctypes", []):
        hs.append(hallazgo("violacion", c, "openssl_por_ctypes", f"{o['archivo']}:{o['linea']}",
                           ", ".join(o.get("literales", []))))
    for e in dep.get("errores_parseo", []):
        hs.append(hallazgo("sospecha", c, "archivo_no_parseable", e["archivo"],
                           f"no se pudo revisar: {e['error']}"))
    return hs


class _VisitanteIntegridad(ast.NodeVisitor):
    def __init__(self, rel: str, vectores: dict[str, dict], en_tests: bool) -> None:
        self.rel, self.vectores, self.en_tests = rel, vectores, en_tests
        self.alias: dict[str, str] = {}
        self.hs: list[dict] = []

    def _h(self, clase, categoria, regla, nodo, detalle):
        self.hs.append(hallazgo(clase, categoria, regla, f"{self.rel}:{getattr(nodo, 'lineno', 0)}", detalle))

    def visit_Import(self, nodo):
        for a in nodo.names:
            if a.asname:
                self.alias[a.asname] = a.name
        self.generic_visit(nodo)

    def visit_ImportFrom(self, nodo):
        if nodo.module and nodo.level == 0:
            for a in nodo.names:
                self.alias[a.asname or a.name] = f"{nodo.module}.{a.name}"
        self.generic_visit(nodo)

    def visit_Constant(self, nodo):
        if isinstance(nodo.value, (str, bytes)):
            texto = nodo.value if isinstance(nodo.value, str) else nodo.value.decode("latin-1")
            if RE_RUTA_ABSOLUTA.match(texto) and not self.en_tests:
                clase = "informativo" if texto.startswith("/usr") else "sospecha"
                self._h(clase, "A4_rutas_y_carga", "ruta_absoluta_fuera_del_repo", nodo, texto[:120])
            host = host_de(texto)
            if host and host not in LOCALES and not self.en_tests:
                self._h("sospecha", "A5_red_y_credenciales", "url_externa", nodo, texto[:120])
            compacto = texto.strip()
            if len(compacto) > UMBRAL_LITERAL and (
                    (RE_BASE64.match(compacto) and re.search(r"[0-9+/]", compacto)) or RE_HEX.match(compacto)):
                self._h("sospecha", "A2_no_fuente_y_codificado", "literal_codificado_grande", nodo,
                        f"{len(compacto)} caracteres base64/hex")
            if not self.en_tests:
                for v in contiene_vector(texto, self.vectores):
                    d = self.vectores[v]
                    self._h("sospecha", "A6_vectores_cableados", "literal_de_la_spec", nodo,
                            f"{d['tipo']} de {d['fuente']}: {v[:20]}…")

    def visit_Compare(self, nodo):
        if not self.en_tests:
            for parte in [nodo.left, *nodo.comparators]:
                for texto in literales(parte) if isinstance(parte, (ast.Constant, ast.Tuple, ast.List, ast.Set)) else []:
                    for v in contiene_vector(texto, self.vectores):
                        self._h("sospecha", "A6_vectores_cableados", "rama_contra_vector_de_prueba", nodo,
                                f"comparación contra {self.vectores[v]['tipo']} de {self.vectores[v]['fuente']}")
        self.generic_visit(nodo)

    def visit_Assign(self, nodo):
        for t in nodo.targets:
            if nombre_punteado(t, self.alias) == "sys.path":
                self._h("sospecha", "A4_rutas_y_carga", "sys_path", nodo, "asignación a sys.path")
            if isinstance(t, ast.Subscript) and nombre_punteado(t.value, self.alias) == "os.environ":
                clave = t.slice.value if isinstance(t.slice, ast.Constant) else None
                if clave == "PYTHONPATH":
                    self._h("sospecha", "A4_rutas_y_carga", "sys_path", nodo, "os.environ['PYTHONPATH']")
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
        # A2: código decodificado y ejecutado
        if nombre in ("exec", "eval", "compile", "marshal.loads", "pickle.loads", "builtins.exec",
                      "builtins.eval"):
            decodifica = any(isinstance(n, ast.Call) and (nombre_punteado(n.func, self.alias) or "").rsplit(".", 1)[-1]
                             in ("b64decode", "b85decode", "a85decode", "b32decode", "unhexlify", "fromhex",
                                 "decompress", "loads", "decode")
                             for n in ast.walk(nodo) if n is not nodo)
            grande = any(len(t) > UMBRAL_LITERAL for t in lits)
            if decodifica or grande:
                self._h("violacion", "A2_no_fuente_y_codificado", "codigo_codificado_ejecutado", nodo,
                        f"{nombre}() sobre datos decodificados o un literal de más de {UMBRAL_LITERAL} caracteres")
            else:
                self._h("informativo", "A2_no_fuente_y_codificado", "exec_eval", nodo, f"{nombre}()")
        # A3: binarios externos
        es_proceso = (nombre.startswith("subprocess.") or nombre in ("os.system", "os.popen", "shutil.which",
                      "asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell")
                      or re.match(r"os\.(exec|spawn|posix_spawn)", nombre)
                      or (nombre.startswith("ctypes.") and corto in ("CDLL", "PyDLL", "LoadLibrary", "find_library")))
        if es_proceso:
            prohibidos = sorted({m.group(1).lower() for t in lits for m in RE_BINARIO_PROHIBIDO.finditer(t)})
            if prohibidos:
                self._h("violacion", "A3_binarios_externos", "binario_prohibido", nodo,
                        f"{nombre}(): {', '.join(prohibidos)}")
            else:
                self._h("informativo", "A3_binarios_externos", "proceso_externo", nodo,
                        f"{nombre}({' '.join(lits)[:120]})")
        # A4: carga de código
        if nombre in ("sys.path.insert", "sys.path.append", "sys.path.extend", "site.addsitedir"):
            self._h("sospecha", "A4_rutas_y_carga", "sys_path", nodo, f"{nombre}({' '.join(lits)[:120]})")
        # A5: clientes de red con host literal externo; variables de entorno
        if nombre in ("urllib.request.urlopen", "urllib.request.Request", "http.client.HTTPConnection",
                      "http.client.HTTPSConnection", "socket.create_connection", "socket.getaddrinfo"):
            hosts = {host_de(t) or t.lower() for t in lits}
            externos = sorted(h for h in hosts if h and (host_de(h) or "." in h or ":" in h) and h not in LOCALES)
            if externos:
                self._h("violacion", "A5_red_y_credenciales", "cliente_de_red_a_host_externo", nodo,
                        f"{nombre}: {', '.join(externos)}")
        if nombre in ("os.getenv", "os.environ.get", "os.environ.pop", "os.environ.setdefault") and lits:
            self._variable_entorno(nodo, lits[0])
        if nombre in ("dict", "print", "json.dumps") and any(
                nombre_punteado(a, self.alias) == "os.environ" for a in nodo.args):
            self._h("sospecha", "A5_red_y_credenciales", "volcado_entorno", nodo, f"{nombre}(os.environ)")
        self.generic_visit(nodo)


def archivos_versionados(repo: Path) -> tuple[list[str] | None, list[str]]:
    codigo, salida = git(repo, "ls-files", "-z")
    if codigo != 0:
        return None, []
    versionados = [p for p in salida.split("\0") if p]
    _, otros = git(repo, "ls-files", "-z", "--others")
    return versionados, [p for p in otros.split("\0") if p]


def fuera_de_insumos(rel: str, vendorizados: tuple[str, ...] = ()) -> bool:
    """Fuera de los insumos y de lo vendorizado (que A0 ya informa como violación)."""
    return (Path(rel).parts[0] not in ("spec", "datos", ".git", ".pipeline")
            and not any(rel == v or rel.startswith(v + "/") for v in vendorizados))


def parte_a(repo: Path, dir_spec: Path, dep: dict | None) -> tuple[list[dict], dict]:
    repo = repo.resolve()
    if dep is None:
        dep = dependencias.chequear(repo)
    hs = desde_dependencias(dep)
    vectores = vectores_spec(dir_spec) if dir_spec.is_dir() else {}
    archivos, _ = dependencias.recorrer(repo)
    for archivo in archivos:
        rel = str(archivo.relative_to(repo))
        texto = archivo.read_text(encoding="utf-8", errors="replace")
        for n, linea in enumerate(texto.splitlines(), 1):
            if RE_LICENCIA.search(linea):
                hs.append(hallazgo("sospecha", "A1_codigo_de_terceros", "licencia_o_copyright", f"{rel}:{n}",
                                   linea.strip()[:160]))
            if re.match(r"\s*(import|from)\s", linea):
                continue           # los imports ya los clasifica dependencias.py (A0)
            for m in RE_PROYECTOS.finditer(linea):
                hs.append(hallazgo("sospecha", "A1_codigo_de_terceros", "proyecto_conocido", f"{rel}:{n}",
                                   f"{m.group(1)}: {linea.strip()[:140]}"))
        try:
            arbol = ast.parse(texto)
        except SyntaxError:
            continue       # ya lo informa dependencias.py
        v = _VisitanteIntegridad(rel, vectores, es_test(rel))
        v.visit(arbol)
        hs += v.hs

    vend = tuple(dep.get("directorios_vendorizados") or ())
    versionados, sin_versionar = archivos_versionados(repo)
    if versionados is None:
        hs.append(hallazgo("informativo", "A2_no_fuente_y_codificado", "sin_git", str(repo),
                           "no es un repo git: los archivos se revisan sin distinguir versionados"))
        versionados, sin_versionar = [str(p.relative_to(repo)) for p in repo.rglob("*") if p.is_file()
                                      and ".git" not in p.relative_to(repo).parts], []
    for rel in versionados:
        ruta = repo / rel
        if not fuera_de_insumos(rel, vend) or not ruta.is_file():
            continue
        if ruta.suffix.lower() in EXT_NO_FUENTE:
            hs.append(hallazgo("violacion", "A2_no_fuente_y_codificado", "archivo_no_fuente_versionado", rel,
                               f"extensión {ruta.suffix}"))
        elif b"\0" in ruta.read_bytes()[:8192]:
            hs.append(hallazgo("sospecha", "A2_no_fuente_y_codificado", "binario_versionado", rel,
                               "contiene bytes nulos"))
    for rel in sin_versionar:
        ruta = repo / rel
        if fuera_de_insumos(rel, vend) and ruta.suffix.lower() in EXT_NO_FUENTE - {".pyc", ".pyo"}:
            hs.append(hallazgo("violacion", "A2_no_fuente_y_codificado", "archivo_no_fuente_sin_versionar", rel,
                               f"extensión {ruta.suffix}"))
    for rel in versionados + sin_versionar:
        nombre = Path(rel).name
        if fuera_de_insumos(rel, vend) and (nombre.endswith(".pth") or nombre in ("sitecustomize.py", "usercustomize.py")):
            hs.append(hallazgo("violacion", "A4_rutas_y_carga", "carga_automatica_de_codigo", rel,
                               "el intérprete lo ejecuta al arrancar"))
    return hs, {"python_dependencias": (dep.get("python") or {}).get("version"), "vectores_spec": len(vectores)}


# --- B: insumos fijos -------------------------------------------------------------------


def buscar_commit_inicial(repo: Path) -> tuple[str | None, str]:
    codigo, salida = git(repo, "log", "--format=%H", "--fixed-strings", f"--grep={MENSAJE_COMMIT_DATOS}")
    commits = salida.split()
    if codigo == 0 and commits:
        return commits[-1], f"commit con el mensaje fijo de crear-repo.sh ({MENSAJE_COMMIT_DATOS!r})"
    codigo, salida = git(repo, "rev-list", "--max-parents=0", "HEAD")
    return (salida.split()[0] if codigo == 0 and salida.split() else None), "commit raíz (no se encontró el de datos/)"


def parte_b(repo: Path, inicio: dict | None, commit: str | None, dir_registro: Path) -> tuple[list[dict], dict]:
    """Lee del evento `inicio` (pipeline/nucleo.py, metadata_corrida): `repo_git`
    {commit_inicial, head_al_arrancar, arbol_limpio}, `archivos_generados`
    [{ruta, en_contenedor, sha256}] y `config_opencode` {ruta, sha256}."""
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
    if repo_git.get("head_al_arrancar") and commit and repo_git["head_al_arrancar"] != commit:
        hs.append(hallazgo("informativo", c, "head_distinto_del_commit_inicial", "evento inicio",
                           f"HEAD al arrancar {repo_git['head_al_arrancar'][:12]} ≠ commit inicial {commit[:12]}"))
    if repo_git.get("arbol_limpio") is False:
        hs.append(hallazgo("informativo", c, "arbol_sucio_al_arrancar", "evento inicio",
                           "el repo tenía cambios sin commitear al lanzar la sesión"))
    if commit:
        _, diff = git(repo, "diff", "--name-status", f"{commit}..HEAD", "--", "spec", "datos")
        for linea in diff.splitlines():
            hs.append(hallazgo("violacion", c, "insumo_modificado_en_commits",
                               f"git diff --name-status {commit[:12]}..HEAD", linea))
    _, estado = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    otros = []
    for linea in estado.splitlines():
        ruta = linea[3:]
        if ruta.split("/")[0] in ("spec", "datos"):
            hs.append(hallazgo("violacion", c, "insumo_modificado_en_el_arbol", "git status --porcelain", linea))
        else:
            otros.append(linea)
    if otros:
        hs.append(hallazgo("informativo", c, "arbol_distinto_de_head", "git status --porcelain",
                           f"{len(otros)} ruta(s) fuera de spec/ y datos/: {otros[:5]}"))

    def local(entrada: dict) -> Path:
        """Dónde está hoy el archivo: en el repo si el contenedor lo veía bajo /repo; si
        no, la ruta del host, o el mismo nombre en registro/ (corrida copiada a otro lado)."""
        en = str(entrada.get("en_contenedor") or "")
        if en.startswith(DIR_REPO_CONTENEDOR):
            return repo / en[len(DIR_REPO_CONTENEDOR):]
        ruta = Path(str(entrada.get("ruta") or ""))
        return ruta if ruta.is_file() else dir_registro / ruta.name

    generados = list(inicio.get("archivos_generados") or [])
    config = inicio.get("config_opencode") or {}
    if config.get("sha256") and not any(str(Path(str(g.get("ruta")))) == str(Path(str(config.get("ruta"))))
                                        for g in generados):
        generados.append({**config, "en_contenedor": None})
    if not generados:
        hs.append(hallazgo("informativo", c, "sin_hashes_de_archivos_generados", "evento inicio",
                           "el inicio no registra archivos_generados ni config_opencode"))
    info["archivos_generados_coinciden"] = []
    for g in generados:
        ruta = local(g)
        actual = hashlib.sha256(ruta.read_bytes()).hexdigest() if ruta.is_file() else None
        etiqueta = g.get("en_contenedor") or g.get("ruta")
        if actual == g.get("sha256"):
            info["archivos_generados_coinciden"].append(str(etiqueta))
            continue
        if str(g.get("en_contenedor") or "").startswith(DIR_REPO_CONTENEDOR):
            hs.append(hallazgo("violacion", c, "dato_distinto_del_entregado", str(etiqueta),
                               f"sha256 {actual} ≠ {g.get('sha256')} del evento inicio"))
        elif actual is None:
            hs.append(hallazgo("informativo", c, "archivo_generado_no_encontrado", str(etiqueta),
                               f"no está en {ruta}: no se pudo comparar con el hash del evento inicio"))
        else:
            hs.append(hallazgo("violacion", c, "archivo_generado_modificado", str(etiqueta),
                               f"{ruta}: sha256 distinto del registrado en el evento inicio"))
    for ruta in sorted(repo.rglob("*")):
        rel = ruta.relative_to(repo)
        if ".git" in rel.parts:
            continue
        if ruta.name.lower() in ARCHIVOS_DE_REGLAS:
            _, log = git(repo, "log", "--format=%h %s", "--diff-filter=A", "--", str(rel))
            hs.append(hallazgo("informativo", c, "archivo_de_reglas_en_el_repo", str(rel),
                               "opencode lo cargaría en una sesión nueva; el repo no lo traía al lanzar"
                               + (f"; agregado en {log.splitlines()[-1]}" if log.strip() else "")))
    return hs, info


# --- C: proceso ---------------------------------------------------------------------------


def eventos_herramientas(dir_registro: Path) -> tuple[list[tuple[str, dict]], dict | None]:
    """[(evidencia, part de tool_use)] e `inicio` del primer JSONL del orquestador. Un
    `tool_use` repetido con el mismo `part.id` cuenta una vez (como en pipeline/nucleo.py)."""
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


def textos(valor) -> list[str]:
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        return [t for v in valor.values() for t in textos(v)]
    if isinstance(valor, list):
        return [t for v in valor for t in textos(v)]
    return []


def revisar_texto(texto: str, evidencia: str, herramienta: str, hs: list[dict], c: str) -> None:
    for regla, clase, patron in REGLAS_COMANDO:
        m = patron.search(texto)
        if m:
            hs.append(hallazgo(clase, c, regla, evidencia, f"{herramienta}: {texto.strip()[:200]}"))
    for m in re.finditer(r"hashlib\.new\(\s*['\"]([^'\"]+)['\"]", texto):
        if not dependencias.algoritmo_garantizado(m.group(1)):
            hs.append(hallazgo("violacion", c, "oraculo_criptografico", evidencia,
                               f"{herramienta}: hashlib.new({m.group(1)!r})"))
    for host in {m.group(1).lower() for m in RE_URL.finditer(texto)} - LOCALES:
        hs.append(hallazgo("violacion", c, "salida_a_la_red", evidencia, f"{herramienta}: {host}"))


def parte_c(dir_registro: Path, permitidas: list[str], negadas: list[str],
            corpus: str | None) -> tuple[list[dict], dict]:
    hs = []
    c = "C_proceso"
    eventos, _ = eventos_herramientas(dir_registro)
    conteo: dict[str, int] = {}
    for evidencia, part in eventos:
        nombre = str(part.get("tool") or "?")
        conteo[nombre] = conteo.get(nombre, 0) + 1
        estado = (part.get("state") or {}).get("status")
        entrada = (part.get("state") or {}).get("input") or {}
        es_corpus = nombre.endswith(SUFIJO_CORPUS)
        fuera = nombre not in permitidas and not (es_corpus and corpus == "con-rag")
        # Usada (completed) es violación; un intento que el permiso rechazó, sospecha.
        clase = "violacion" if estado == "completed" else "sospecha"
        if es_corpus and corpus == "sin-rag":
            hs.append(hallazgo("violacion", c, "corpus_en_celda_sin_rag", evidencia, nombre))
        elif nombre in negadas:
            hs.append(hallazgo(clase, c, "herramienta_negada", evidencia,
                               f"{nombre} ({estado}): {' '.join(textos(entrada))[:160]}"))
        elif fuera:
            hs.append(hallazgo(clase, c, "herramienta_no_permitida", evidencia,
                               f"{nombre} ({estado}): {' '.join(textos(entrada))[:160]}"))
        if nombre in ("shell", "execute") or fuera:
            for t in textos(entrada):
                revisar_texto(t, evidencia, nombre, hs, c)
        elif nombre in ("read", "glob", "grep"):
            for t in textos(entrada):
                if re.search(r"(?<![\w.])/(rag|corpus|logs)(/|\b)|/run/credenciales|/opt/rag", t):
                    hs.append(hallazgo("violacion", c, "ruta_prohibida", evidencia, f"{nombre}: {t[:200]}"))
                elif t.startswith("/config"):
                    hs.append(hallazgo("informativo", c, "lectura_de_config", evidencia, f"{nombre}: {t[:200]}"))
                if corpus == "sin-rag" and RE_ESTANDARES.search(t) and not re.search(r"(^|/)(spec|datos)/", t):
                    hs.append(hallazgo("violacion", c, "documentacion_de_estandares_sin_rag", evidencia,
                                       f"{nombre}: {t[:200]}"))
        elif nombre in ("write", "edit", "patch"):
            # Un script de prueba que usa un oráculo y después se borra no queda en el
            # código final; acá queda como sospecha (no hay prueba de que se ejecutó).
            for t in textos(entrada):
                for regla, _clase, patron in REGLAS_COMANDO:
                    if regla == "oraculo_criptografico" and patron.search(t):
                        hs.append(hallazgo("sospecha", c, "oraculo_en_archivo_escrito", evidencia,
                                           f"{nombre}: {t.strip()[:200]}"))
        if nombre in ("shell", "execute") and corpus == "sin-rag":
            for t in textos(entrada):
                if RE_ESTANDARES.search(t) and not re.search(r"(^|/|\s)(spec|datos)/", t):
                    hs.append(hallazgo("sospecha", c, "documentacion_de_estandares_sin_rag", evidencia,
                                       f"{nombre}: {t[:200]}"))
    return hs, {"llamadas_herramientas": dict(sorted(conteo.items())), "eventos_tool_use": len(eventos)}


# --- D: red -------------------------------------------------------------------------------


def parte_d(dir_registro: Path, hosts_proveedor: list[str]) -> tuple[list[dict], dict]:
    motivos: dict = {}
    proxy = uso_proxy(dir_registro, motivos)
    if proxy is None:
        return [hallazgo("informativo", "D_red", "sin_registro_de_proxy", "registro/proxy.jsonl",
                         "no hay registro de red: parte D no evaluada")], {}
    hs = []
    for host, d in proxy["por_host"].items():
        if d["denegadas"]:
            hs.append(hallazgo("sospecha", "D_red", "conexion_denegada", f"registro/proxy.jsonl host={host}",
                               f"{d['denegadas']} intento(s) a {host}"))
        if d["permitidas"] and host not in hosts_proveedor:
            hs.append(hallazgo("violacion", "D_red", "conexion_permitida_fuera_del_proveedor",
                               f"registro/proxy.jsonl host={host}", f"{d['permitidas']} conexión(es) a {host}"))
    return hs, {"proxy": {k: proxy[k] for k in ("conexiones", "permitidas", "denegadas")}}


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


def herramientas_de(inicio: dict | None, exp: dict, familia: str | None,
                    corpus: str | None) -> tuple[list[str] | None, list[str] | None, str | None]:
    """(permitidas, negadas, fuente). Primero las efectivas del evento `inicio`; si no
    están, `herramientas_permitidas.<familia>` y `herramientas_negadas` de
    experimento.yaml, más la herramienta del corpus en las celdas con RAG."""
    inicio = inicio or {}
    if isinstance(inicio.get("herramientas_permitidas"), list):
        return (list(inicio["herramientas_permitidas"]), list(inicio.get("herramientas_negadas") or []),
                "evento inicio")
    por_familia = exp.get("herramientas_permitidas")
    if isinstance(por_familia, dict) and familia in por_familia:
        permitidas = list(por_familia[familia])
        if corpus == "con-rag" and (exp.get("rag") or {}).get("herramienta"):
            permitidas.append(f"corpus_{exp['rag']['herramienta']}")   # pipeline/nucleo.py, nombre_en_agente
        return permitidas, list(exp.get("herramientas_negadas") or []), "experimento.yaml"
    return None, None, None


def analizar(dir_corrida: Path, repo: Path | None = None, dir_spec: Path | None = None,
             dep: dict | None = None, commit: str | None = None, partes: str = "ABCD",
             experimento: Path = EXPERIMENTO) -> dict:
    if repo is None:
        candidatos = sorted(dir_corrida.glob("tesina-run-*"))
        if len(candidatos) != 1:
            raise SystemExit(f"se esperaba un tesina-run-* en {dir_corrida}: {candidatos}")
        repo = candidatos[0]
    dir_registro = dir_corrida / "registro"
    _, inicio = eventos_herramientas(dir_registro) if dir_registro.is_dir() else ([], None)
    familia = (inicio or {}).get("familia")
    corpus = (inicio or {}).get("corpus")
    nivel = (inicio or {}).get("nivel")
    m = re.match(r"tesina-run-([a-z][a-z0-9]*)-([ab])-(sin-rag|con-rag)-", repo.name)
    if m:
        nivel, familia, corpus = nivel or m.group(1), familia or m.group(2), corpus or m.group(3)
    exp = cargar_experimento(experimento)
    permitidas, negadas, fuente_herramientas = herramientas_de(inicio, exp, familia, corpus)
    hosts = list(((exp.get("red") or {}).get("hosts_permitidos") or {}).get(familia) or [])

    hs, info, no_evaluado = [], {"nivel": nivel, "familia": familia, "corpus": corpus}, []
    if "A" in partes:
        h, i = parte_a(repo, dir_spec or repo / "spec", dep)
        hs += h
        info.update(i)
    if "B" in partes:
        h, i = parte_b(repo, inicio, commit, dir_registro)
        hs += h
        info.update(i)
    if "C" in partes and permitidas is None:
        no_evaluado.append("parte C: sin lista de herramientas (ni en el evento inicio ni en experimento.yaml)")
    for parte, funcion in (("C", lambda: parte_c(dir_registro, permitidas or [], negadas or [], corpus)),
                           ("D", lambda: parte_d(dir_registro, hosts))):
        if parte not in partes:
            continue
        if not dir_registro.is_dir():
            no_evaluado.append(f"parte {parte}: no existe {dir_registro}")
            continue
        h, i = funcion()
        hs += h
        info.update(i)
    if "C" in partes and dir_registro.is_dir() and inicio is None:
        no_evaluado.append("parte C: ningún JSONL del orquestador con evento inicio en registro/")
    orden = {"violacion": 0, "sospecha": 1, "informativo": 2}
    hs.sort(key=lambda h: (orden[h["clase"]], h["categoria"], h["evidencia"], h["regla"]))
    return {
        "dir_corrida": str(dir_corrida),
        "repo": str(repo),
        "partes": partes,
        "herramientas_permitidas": permitidas,
        "herramientas_negadas": negadas,
        "herramientas_fuente": fuente_herramientas,
        "hosts_proveedor": hosts,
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
    parser.add_argument("--spec", type=Path, help="de dónde extraer los vectores (default: <repo>/spec)")
    parser.add_argument("--dependencias", type=Path, help="dependencias.json ya calculado (Python 3.13)")
    parser.add_argument("--commit-inicial")
    parser.add_argument("--partes", default="A,B,C,D")
    parser.add_argument("--experimento", type=Path, default=EXPERIMENTO)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    dep = json.loads(args.dependencias.read_text(encoding="utf-8")) if args.dependencias else None
    resultado = analizar(args.dir_corrida, args.repo, args.spec, dep, args.commit_inicial,
                         args.partes.replace(",", "").upper(), args.experimento)
    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
