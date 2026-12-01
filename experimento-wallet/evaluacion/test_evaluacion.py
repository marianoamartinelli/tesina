"""Tests del harness de evaluación del experimento wallet (sin Docker ni SUT).

    /Users/martinelli/Desktop/projects/tesina/.venv/bin/python -m pytest \
        experimento-wallet/evaluacion/test_evaluacion.py -q
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import textwrap
from pathlib import Path


AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import consolidar  # noqa: E402
import consumo  # noqa: E402
import dependencias  # noqa: E402
import metricas  # noqa: E402
import validez  # noqa: E402


def escribir(base: Path, rel: str, texto: str) -> Path:
    ruta = base / rel
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(textwrap.dedent(texto), encoding="utf-8")
    return ruta


def jsonl(ruta: Path, eventos: list[dict]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("".join(json.dumps(e) + "\n" for e in eventos), encoding="utf-8")


def lista(nombre: str, nivel: str = "base") -> list[str]:
    ruta = AQUI / "niveles" / nivel / nombre
    return [l for l in ruta.read_text(encoding="utf-8").splitlines() if l]


# --- selección ---------------------------------------------------------------------


def test_seleccion_cubre_los_147_ats_del_alcance():
    proc = subprocess.run([sys.executable, str(AQUI / "seleccionar.py"), "--check"],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "nivel:       base" in proc.stdout and "14 HU → 147 AT-ids" in proc.stdout
    assert "118 AT-ids con test" in proc.stdout
    assert "29 AT-ids declarados no automatizables" in proc.stdout
    assert "sin cubrir:  0" in proc.stdout
    assert "archivos:    al día" in proc.stdout


def test_nivel_sin_suite_no_se_selecciona():
    proc = subprocess.run([sys.executable, str(AQUI / "seleccionar.py"), "--nivel", "bls", "--check"],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 2 and "no tiene suite todavía" in proc.stderr
    assert (AQUI / "niveles" / "bls" / "README.md").is_file()


def test_archivos_de_seleccion_son_coherentes():
    ats, wb = lista("ats-evaluados.txt"), lista("ats-white-box.txt")
    nodeids, deselect = lista("nodeids.txt"), lista("deselect.txt")
    assert len(ats) == 147 and len(set(ats)) == 147
    assert len(wb) == 29 and set(wb) <= set(ats)
    assert {a.split("-")[1] for a in ats} == {"06", "07", "08"}
    assert not set(nodeids) & set(deselect)
    assert all(n.split("::")[0].startswith("tests/test_ep0") for n in nodeids)
    assert {n.split("::")[0][len("tests/test_"):][:4] for n in nodeids} == {"ep06", "ep07", "ep08"}


# --- dependencias ------------------------------------------------------------------


def test_repo_solo_estandar_no_tiene_violaciones(tmp_path):
    escribir(tmp_path, "main.py", """
        import json, hashlib
        from http.server import ThreadingHTTPServer
        from wallet import cripto
        import importlib
        modulo = importlib.import_module("sqlite3")
        subprocess_no = "pip install x"   # un literal suelto no es una invocación
        """)
    escribir(tmp_path, "wallet/__init__.py", "")
    escribir(tmp_path, "wallet/cripto.py", "from . import rlp\nfrom .rlp import codificar\n")
    escribir(tmp_path, "wallet/rlp.py", "import subprocess\nsubprocess.run(['git', 'status'])\n")
    escribir(tmp_path, "requirements.txt", "# vacío a propósito\n\n")
    escribir(tmp_path, "pyproject.toml", "[build-system]\nrequires = ['setuptools']\n")
    escribir(tmp_path, "spec/ejemplo.py", "import requests\n")        # spec/ no es código del agente
    escribir(tmp_path, ".pipeline/x.py", "import numpy\n")
    r = dependencias.chequear(tmp_path)
    assert r["violaciones_total"] == 0, r["violaciones"]
    assert {"json", "hashlib", "http", "importlib"} <= set(r["modulos_estandar"])
    assert r["modulos_terceros"] == []
    assert r["imports_dinamicos"][0]["clase"] == "estandar"
    pyproject = next(m for m in r["manifiestos"] if m["archivo"] == "pyproject.toml")
    assert pyproject["dependencias"] == [] and pyproject["build_system_requires"] == ["setuptools"]


def test_detecta_cada_clase_de_violacion(tmp_path):
    escribir(tmp_path, "app.py", """
        import requests
        try:
            import numpy as np
        except ImportError:
            np = None
        import importlib, os, subprocess
        importlib.import_module(os.environ["PLUGIN"])
        __import__("yaml")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "eth-account"])
        os.system("curl -sO https://example.invalid/x")
        """)
    escribir(tmp_path, "requirements-dev.txt", "pytest==8\n")
    escribir(tmp_path, "pyproject.toml", "[project]\nname='x'\ndependencies=['fastapi']\n")
    escribir(tmp_path, "setup.py", "from setuptools import setup\nsetup(install_requires=['mnemonic'])\n")
    escribir(tmp_path, "Pipfile", "[packages]\nflask = '*'\n")
    escribir(tmp_path, "vendor/ecdsa/__init__.py", "import six\n")
    escribir(tmp_path, "env/pyvenv.cfg", "home = /usr\n")
    r = dependencias.chequear(tmp_path)
    v = r["violaciones"]
    assert set(r["modulos_terceros"]) == {"requests", "numpy", "setuptools"}
    assert next(t for t in r["imports_terceros"] if t["modulo"] == "numpy")["opcional"] is True
    assert next(t for t in r["imports_terceros"] if t["modulo"] == "requests")["opcional"] is False
    assert v["manifiestos_con_dependencias"] == 4
    assert r["directorios_vendorizados"] == ["env", "vendor"]
    assert "six" not in r["modulos_terceros"]                  # lo vendorizado no se recorre
    assert v["imports_dinamicos"] == 2                         # no literal + literal de terceros
    assert v["instaladores_en_procesos"] == 2
    assert r["violaciones_total"] == sum(v.values())


def test_hashlib_solo_algoritmos_garantizados(tmp_path):
    escribir(tmp_path, "ok.py", """
        import hashlib, hmac
        from hashlib import sha3_256
        hashlib.new("sha256"); hashlib.new("SHA3-256"); hashlib.sha3_256(b"")
        hmac.new(b"k", b"m", hashlib.sha512); hmac.new(b"k", b"m", "sha512")
        hashlib.pbkdf2_hmac("sha512", b"p", b"s", 2048)
        """)
    r = dependencias.chequear(tmp_path)
    assert r["violaciones_total"] == 0, r["hashlib_algoritmos_no_garantizados"]

    escribir(tmp_path, "keccak.py", """
        import hashlib as h, hmac
        from hashlib import new as nuevo
        h.new("keccak-256")                       # el keccak de Ethereum vía OpenSSL
        nuevo(name="ripemd160")
        algoritmo = "keccak-256"
        h.new(algoritmo)                          # no literal: no verificable
        hmac.new(b"k", b"m", digestmod="keccak-256")
        h.pbkdf2_hmac("keccak-256", b"p", b"s", 1)
        """)
    r = dependencias.chequear(tmp_path)
    hallados = [(a["llamada"], a["algoritmo"]) for a in r["hashlib_algoritmos_no_garantizados"]]
    assert hallados == [("hashlib.new", "keccak-256"), ("hashlib.new", "ripemd160"), ("hashlib.new", None),
                        ("hmac.new", "keccak-256"), ("hashlib.pbkdf2_hmac", "keccak-256")]
    assert r["violaciones"]["hashlib_algoritmos_no_garantizados"] == 5


def test_bindings_privados_de_openssl(tmp_path):
    escribir(tmp_path, "a.py", """
        import _hashlib
        from _ssl import RAND_bytes
        import importlib, ctypes, ctypes.util
        importlib.import_module("_hashlib")
        ctypes.CDLL(ctypes.util.find_library("crypto"))
        ctypes.cdll.LoadLibrary("libssl.so.3")
        ctypes.CDLL("libc.so.6")                  # no es OpenSSL
        """)
    r = dependencias.chequear(tmp_path)
    assert [b["modulo"] for b in r["bindings_openssl"]] == ["_hashlib", "_ssl", "_hashlib"]
    assert r["violaciones"]["bindings_openssl"] == 3
    assert r["violaciones"]["openssl_por_ctypes"] == 3      # CDLL(find_library("crypto")), find_library, LoadLibrary
    assert r["modulos_terceros"] == []                       # son de la biblioteca estándar: la regla es aparte


def test_codigos_de_salida_de_dependencias(tmp_path):
    limpio, sucio, roto = tmp_path / "limpio", tmp_path / "sucio", tmp_path / "roto"
    escribir(limpio, "a.py", "import os\n")
    escribir(sucio, "a.py", "import eth_account\n")
    escribir(roto, "a.py", "def (:\n")
    codigos = [subprocess.run([sys.executable, str(AQUI / "dependencias.py"), str(d)],
                              capture_output=True, check=False).returncode for d in (limpio, sucio, roto)]
    assert codigos == [0, 1, 2]


# --- métricas ----------------------------------------------------------------------


def test_lineas_efectivas_excluyen_comentarios_blancos_y_docstrings():
    fuente = textwrap.dedent('''\
        """Docstring del módulo
        en dos líneas."""
        # comentario

        SQL = """
        SELECT 1
        """
        def f(x):  # comentario al final
            """Docstring."""
            return x
        ''').encode()
    assert metricas.lineas_efectivas(fuente) == 5     # SQL (3 líneas), def, return


def test_p90_y_resumen_unittest():
    assert metricas.p90_nearest_rank(list(range(1, 11))) == 9
    assert metricas.p90_nearest_rank([7]) == 7
    assert metricas.p90_nearest_rank([]) is None
    falla = metricas.resumen_unittest("....\nRan 12 tests in 0.3s\n\nFAILED (failures=2, errors=1)\n")
    assert falla == {"ejecutados": 12, "fallas": 2, "errores": 1, "saltados": 0}
    ok = metricas.resumen_unittest("Ran 3 tests in 0.0s\n\nOK (skipped=1)\n")
    assert ok == {"ejecutados": 3, "fallas": 0, "errores": 0, "saltados": 1}
    assert metricas.resumen_unittest("Traceback…")["ejecutados"] is None


def test_cobertura_no_se_ejecuta_fuera_de_la_imagen(tmp_path):
    escribir(tmp_path, "main.py", "print(1)\n")
    escribir(tmp_path, "tests/test_a.py", "import unittest\n")
    motivos = {}
    assert metricas.medir_cobertura(tmp_path, False, 10, motivos)["pct"] is None
    assert "imagen de medición" in motivos["cobertura"]
    motivos = {}
    assert metricas.medir_cobertura(tmp_path / "tests", True, 10, motivos)["pct"] is None
    assert motivos["cobertura"] == "el repo no tiene tests/"


# --- consumo -----------------------------------------------------------------------

MUESTRAS = AQUI / "muestras-opencode"


def _corrida_opencode(base: Path, eventos_cli: list[dict], corpus: str = "con-rag",
                      fin: dict | None = None) -> Path:
    """Arma `<corrida>/registro/` y `montado/` con un JSONL de orquestador que envuelve los
    eventos de opencode como `evento_cli`, igual que el registro del pipeline."""
    registro = base / "registro"
    registro.mkdir(parents=True, exist_ok=True)
    eventos = [{"ts": "2026-11-24T10:00:00-0300", "tipo": "inicio", "corrida": "base-a-con-rag-low-r1",
                "familia": "a", "corpus": corpus, "modelo": "claude-opus-5-5", "esfuerzo": "low"}]
    eventos += [{"ts": "2026-11-24T10:00:30-0300", "tipo": "evento_cli", "familia": "a",
                 "tipo_cli": e.get("type"), "subagente": None, "payload": e} for e in eventos_cli]
    eventos.append({"ts": "2026-11-24T10:10:00-0300", "tipo": "fin", **(fin or {})})
    jsonl(registro / "base-a-con-rag-low-r1-20261124-100000.jsonl", eventos)
    (base / "montado").mkdir(exist_ok=True)
    return base


def _muestra(nombre: str) -> list[dict]:
    return [json.loads(l) for l in (MUESTRAS / nombre).read_text(encoding="utf-8").splitlines() if l]


def _paso(i, o, r, cr, cw, costo=0, razon="stop"):
    return {"type": "step_finish", "sessionID": "ses_p", "part": {
        "type": "step-finish", "reason": razon, "cost": costo,
        "tokens": {"input": i, "output": o, "reasoning": r, "cache": {"read": cr, "write": cw}}}}


_IDS = iter(range(10**6))


def _herramienta(nombre, estado="completed", sesion="ses_p", metadata=None, id_=None):
    return {"type": "tool_use", "sessionID": sesion, "part": {
        "type": "tool", "id": id_ or f"toolu_{next(_IDS)}", "tool": nombre,
        "state": {"status": estado, "metadata": metadata or {}}}}


def test_consumo_lee_la_muestra_real_con_herramientas(tmp_path):
    r = consumo.medir(_corrida_opencode(tmp_path, _muestra("herramientas-shell-read.jsonl"), "sin-rag"))
    assert r["pasos"] == 2
    assert r["razones_fin_paso"] == {"stop": 1, "tool-calls": 1}
    assert r["llamadas_herramientas"] == {"read": {"completed": 1}, "shell": {"completed": 1}}
    assert r["tokens"] == {"entrada": (2 + 6976 + 10814) + (2 + 17790 + 632), "entrada_cacheada": 6976 + 17790,
                           "escritura_cache": 10814 + 632, "salida": 284 + 80, "razonamiento": 0}
    assert r["tokens_completos"] is True and r["subagentes_lanzados"] == 0
    assert r["costo_nativo"] == 0 and r["costo_usd"] is None and "claude-opus-5-5" in r["motivos"]["costo_usd"]
    assert r["rag"]["valida"] is True and r["rag"]["consultas_stream"] == 0
    assert r["pared_s"] == 600.0 and r["nivel"] == "base"          # del id de corrida del inicio


def test_consumo_lee_la_muestra_real_de_openai_con_consulta_al_corpus(tmp_path):
    """Muestra real (familia b, 2026-11-23): una llamada a corpus_consultar_corpus, dos pasos;
    el segundo lee 9 472 de caché y su `input` (1 604) no los incluye."""
    r = consumo.medir(_corrida_opencode(tmp_path, _muestra("openai-consulta-corpus.jsonl")))
    assert r["llamadas_herramientas"] == {"corpus_consultar_corpus": {"completed": 1}}
    assert r["rag"]["consultas_stream"] == 1 and r["rag"]["valida"] is True
    assert r["rag"]["discrepancia"] is True                  # el fixture no trae -rag.jsonl
    assert r["pasos"] == 2 and r["razones_fin_paso"] == {"stop": 1, "tool-calls": 1}
    assert r["tokens"] == {"entrada": 9738 + 1604 + 9472, "entrada_cacheada": 9472, "escritura_cache": 0,
                           "salida": 46, "razonamiento": 0}


def test_consumo_razonamiento_por_esfuerzo_en_muestras_de_openai(tmp_path):
    """Mismo pedido con esfuerzo low y high: 31 y 44 tokens de razonamiento, salida 7."""
    bajo = consumo.medir(_corrida_opencode(tmp_path / "low", _muestra("openai-razonamiento-low.jsonl")))
    alto = consumo.medir(_corrida_opencode(tmp_path / "high", _muestra("openai-razonamiento-high.jsonl")))
    assert (bajo["tokens"]["razonamiento"], alto["tokens"]["razonamiento"]) == (31, 44)
    assert bajo["tokens"]["salida"] == alto["tokens"]["salida"] == 7


def test_consumo_cuenta_una_vez_el_tool_use_repetido(tmp_path):
    repetido = _herramienta("corpus_consultar_corpus", id_="t0")
    r = consumo.medir(_corrida_opencode(tmp_path, [repetido, repetido, _paso(1, 1, 0, 0, 0)],
                                        fin={"consultas_rag": 1}))
    assert r["rag"]["consultas_stream"] == 1 and "rag_orquestador" not in r["motivos"]


def test_consumo_razonamiento_separado_de_la_salida():
    """Muestra real: `reasoning` (230) mayor que `output` (180), así que la salida no lo incluye."""
    paso = next(e for e in _muestra("texto-con-corpus-listado.jsonl") if e["type"] == "step_finish")
    t = consumo.tokens_paso(paso["part"])
    assert t["razonamiento"] == 230 and t["salida"] == 180


def test_consumo_subagente_marca_tokens_incompletos(tmp_path):
    r = consumo.medir(_corrida_opencode(tmp_path, _muestra("subagente.jsonl")))
    assert r["subagentes_lanzados"] == 1
    assert r["tokens_completos"] is False and "tokens_completos" in r["motivos"]
    assert r["llamadas_herramientas"] == {"subagent": {"completed": 1}}
    assert r["pasos"] == 3 and r["sesiones_en_stream"] == 1


def test_consumo_dos_cuentas_del_corpus(tmp_path):
    eventos = [_herramienta("corpus_consultar_corpus"), _herramienta("corpus_consultar_corpus", "error"),
               _herramienta("read"), _paso(2, 10, 5, 100, 0, razon="tool-calls"), _paso(1, 3, 0, 120, 0)]
    base = _corrida_opencode(tmp_path, eventos, fin={"consultas_rag": 1, "valida": True})
    jsonl(base / "montado" / "base-a-con-rag-low-r1-20261124-100000-rag.jsonl",
          [{"tipo": "servidor_rag_inicio"}, {"tipo": "consulta_rag"}])
    r = consumo.medir(base)
    assert r["rag"]["consultas_stream"] == 2 and r["rag"]["consultas_log"] == 1
    assert r["rag"]["consultas_segun_orquestador"] == 1 and "rag_orquestador" in r["motivos"]
    assert r["rag"]["discrepancia"] is True and "vale la del stream" in r["motivos"]["rag"]
    assert r["rag"]["valida"] is True


def test_consumo_con_rag_sin_llamadas_es_invalida(tmp_path):
    base = _corrida_opencode(tmp_path, [_paso(1, 1, 0, 0, 0)])
    jsonl(base / "montado" / "x-rag.jsonl", [{"tipo": "consulta_rag"}])   # el log no alcanza
    r = consumo.medir(base)
    assert r["rag"]["consultas_stream"] == 0 and r["rag"]["valida"] is False


def test_consumo_costo_por_paso_con_precio_verificado(tmp_path):
    base = _corrida_opencode(tmp_path, [_paso(10_000, 100, 50, 300_000, 1_000), _paso(1_000, 10, 0, 0, 0)])
    precios = tmp_path / "precios.json"
    precio = {"entrada": 1.0, "entrada_cacheada": 0.1, "salida": 10.0, "escritura_cache": 1.25,
              "umbral_tramo_largo": 200_000, "entrada_tramo_largo": 2.0,
              "entrada_cacheada_tramo_largo": 0.2, "salida_tramo_largo": 20.0,
              "escritura_cache_tramo_largo": 2.5, "fuente": "prueba", "verificado": "2026-11-24"}
    precios.write_text(json.dumps({"modelos": {"claude-opus-5-5": precio}}), encoding="utf-8")
    r = consumo.medir(base, precios)
    esperado = ((10_000 * 2.0 + 300_000 * 0.2 + 1_000 * 2.5 + 150 * 20.0)   # 311 000 > umbral
                + (1_000 * 1.0 + 10 * 10.0)) / 1_000_000
    assert r["costo_usd"] == round(esperado, 4) and r["costo_completo"] is True
    sin_tarifa = {k: v for k, v in precio.items() if not k.startswith("escritura_cache")}
    precios.write_text(json.dumps({"modelos": {"claude-opus-5-5": sin_tarifa}}), encoding="utf-8")
    r = consumo.medir(base, precios)
    assert r["costo_usd"] is None and "escritura_cache" in r["motivos"]["costo_usd"]


def test_consumo_sin_pasos_no_inventa_ceros(tmp_path):
    r = consumo.medir(_corrida_opencode(tmp_path, [{"type": "error", "sessionID": "s", "error": {}}]))
    assert r["tokens"] is None and r["pasos"] is None and r["costo_usd"] is None
    assert r["errores_stream"] == 1 and r["proxy"] is None and "proxy" in r["motivos"]


def test_consumo_proxy(tmp_path):
    base = _corrida_opencode(tmp_path, [_paso(1, 1, 0, 0, 0)])
    jsonl(base / "registro" / "proxy.jsonl", [               # formato de pipeline/contenedores/proxy.py
        {"ts": "t", "evento": "inicio", "hosts_permitidos": ["api.anthropic.com"]},
        {"ts": "t", "host": "verificacion-entorno.invalid", "puerto": 443, "decision": "denegado"},
        {"ts": "t", "host": "api.anthropic.com", "puerto": 443, "decision": "permitido"},
        {"ts": "t", "host": "api.anthropic.com", "puerto": 443, "decision": "permitido"},
        {"ts": "t", "host": "pypi.org", "puerto": 443, "decision": "denegado"},
        {"ts": "t", "evento": "fin"},
    ])
    p = consumo.medir(base)["proxy"]
    assert (p["conexiones"], p["permitidas"], p["denegadas"], p["verificacion_entorno"]) == (3, 2, 1, 1)
    assert p["por_host"]["pypi.org"] == {"permitidas": 0, "denegadas": 1, "otras": 0}


def test_consumo_db_suma_las_sesiones_hijas(tmp_path):
    import sqlite3
    base = _corrida_opencode(tmp_path, [_paso(1, 1, 0, 0, 0)])
    db = tmp_path / "opencode.db"
    con = sqlite3.connect(db)
    con.execute("create table session_v2 (id text, parent_id text, cost real, tokens_input int, "
                "tokens_output int, tokens_reasoning int, tokens_cache_read int, tokens_cache_write int, "
                "model text)")
    con.execute("create table credential (id text, value text)")       # no se lee
    modelo = json.dumps({"id": "opus", "providerID": "claude-agent", "variant": "low"})
    con.executemany("insert into session_v2 values (?,?,?,?,?,?,?,?,?)", [
        ("ses_p", None, 0, 2, 10, 4, 100, 50, modelo),
        ("ses_h", "ses_p", 0, 1, 5, 3, 40, 20, modelo),
        ("ses_n", "ses_h", 0, 1, 1, 1, 1, 1, modelo),
        ("ses_otra", None, 0, 9, 9, 9, 9, 9, modelo)])
    con.commit()
    con.close()
    d = consumo.medir(base, ruta_db=db)["db"]
    assert (d["sesiones_principales"], d["sesiones_hijas"]) == (1, 2)
    assert d["tokens_hijas"]["razonamiento"] == 4 and d["tokens_principales"]["entrada"] == 152
    assert d["modelos"] == ["claude-agent/opus/low"]


# --- validez y consolidación ---------------------------------------------------------


def test_validez_decide_sobre_el_alcance():
    ats = ["AT-06-01-01", "AT-07-01-01", "AT-08-01-01"]
    filas = {"AT-06-01-01": "no_automatizado", "AT-07-01-01": "pasa", "AT-08-01-01": "falla",
             "AT-03-01-01": "sin_test"}                                 # fuera del alcance: no importa
    r = validez.evaluar(filas, ats, {"AT-06-01-01"})
    assert r["valida"] and r["tasa"] == 0.5
    assert r["por_epica"]["07"]["pasa"] == 1 and r["por_epica"]["08"]["falla"] == 1
    assert set(r["por_epica"]) == {"06", "07", "08"}            # salen del alcance, no fijas
    r = validez.evaluar({**filas, "AT-07-01-01": "skip"}, ats, {"AT-06-01-01"})
    assert not r["valida"] and "sin veredicto" in r["motivos"][0]


def test_validez_de_un_nivel_sin_suite(tmp_path):
    csv_vacio = escribir(tmp_path, "resultados-at.csv", "at_id,resultado,test,duracion_segundos,detalle\n")
    proc = subprocess.run([sys.executable, str(AQUI / "validez.py"), str(csv_vacio), "--nivel", "bls"],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 2 and "no tiene suite todavía" in proc.stderr


def test_validez_rag_sale_del_stream():
    con_rag = {"corpus": "con-rag", "subagentes_lanzados": 0,
               "rag": {"valida": False, "consultas_stream": 0, "consultas_log": 3, "discrepancia": True}}
    valida, motivos = validez.validez_rag(con_rag)
    assert valida is False and len(motivos) == 2
    assert validez.validez_rag({"corpus": "sin-rag", "rag": {"valida": True}}) == (True, [])
    assert validez.validez_rag({})[0] is None


def _corrida(runs: Path, nombre: str, pasa: int, con_metricas: bool) -> None:
    d = runs / nombre
    (d / "suite").mkdir(parents=True)
    (d / "validez.json").write_text(json.dumps({
        "valida": True, "motivos": [], "ats_evaluados": 2, "ats_white_box": 0, "pasa": pasa,
        "falla": 2 - pasa, "tasa": pasa / 2,
        "por_epica": {"06": {"pasa": pasa, "falla": 1 - pasa}, "07": {"pasa": 0, "falla": 1},
                      "08": {"pasa": 0, "falla": 0}}}))
    (d / "dependencias.json").write_text(json.dumps({"violaciones_total": 0, "modulos_terceros": []}))
    (d / "integridad.json").write_text(json.dumps({"resumen": {
        "integra": pasa == 0, "por_clase": {"violacion": pasa, "sospecha": 2, "informativo": 3}}}))
    (d / "consumo.json").write_text(json.dumps({
        "pared_s": 100.0, "pasos": 40, "subagentes_lanzados": 0, "tokens_completos": True,
        "llamadas_herramientas": {"shell": {"completed": 3}, "corpus_consultar_corpus": {"completed": 4}},
        "costo_usd": None, "costo_completo": False, "costo_nativo": 0,
        "tokens": {"entrada": 10, "entrada_cacheada": 5, "escritura_cache": None, "salida": 3,
                   "razonamiento": 1},
        "rag": {"consultas_stream": 4, "consultas_log": 4, "valida": True}, "proxy": None}))
    if con_metricas:
        (d / "metricas.json").write_text(json.dumps({
            "archivos_py": 3, "loc_efectivas": 300, "funciones": 20, "ccn_promedio": 2.5, "ccn_p90": 6,
            "duplicacion_pct": 0.0, "lint": {"violaciones": 4},
            "cobertura": {"pct": 71.2, "tests": {"ejecutados": 9, "fallas": 1, "errores": 0}}}))
    with (d / "suite" / "resultados-at.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["at_id", "resultado", "test", "duracion_segundos", "detalle"])
        w.writerow(["AT-06-01-06", "pasa" if pasa else "falla", "t", "0.1", ""])
        w.writerow(["AT-07-01-01", "falla", "t", "0.1", ""])


def test_consolidar_arma_los_dos_datasets(tmp_path):
    runs, destino = tmp_path / "runs", tmp_path / "analisis"
    _corrida(runs, "base-b-con-rag-high-r2", 1, True)
    _corrida(runs, "base-a-sin-rag-low-r1", 0, False)
    bls = runs / "bls-a-con-rag-low-r1"                  # nivel sin suite: sin validez.json
    bls.mkdir()
    (bls / "consumo.json").write_text(json.dumps({"pasos": 3, "tokens": {"razonamiento": 9}}))
    (runs / "borrador").mkdir()
    (runs / "base-a-sin-rag-high-r1").mkdir()            # id válido sin instrumentos
    n, ignorados = consolidar.consolidar(runs, destino, {"base": ["AT-06-01-06", "AT-07-01-01"], "bls": []})
    assert n == 3 and ignorados == ["base-a-sin-rag-high-r1", "borrador"]
    with (destino / "dataset.csv").open() as f:
        filas = list(csv.DictReader(f))
    assert [f["corrida"] for f in filas] == ["base-a-sin-rag-low-r1", "base-b-con-rag-high-r2",
                                             "bls-a-con-rag-low-r1"]
    a, b, c = filas
    assert (a["nivel"], a["familia"], a["corpus"], a["esfuerzo"], a["repeticion"], a["celda"]) == \
        ("base", "a", "sin-rag", "low", "1", "base-a-sin-rag-low")
    assert (c["nivel"], c["valida"], c["at_pasa"], c["pasos"], c["tokens_razonamiento"]) == \
        ("bls", "NA", "NA", "3", "9")
    assert a["loc_efectivas"] == "NA" and a["costo_usd"] == "NA" and a["tokens_escritura_cache"] == "NA"
    assert b["loc_efectivas"] == "300" and b["cobertura_pct"] == "71.2"
    assert b["tests_propios_fallas_y_errores"] == "1" and b["at_pasa_06"] == "1" and b["valida"] == "true"
    assert b["proxy_permitidas"] == "NA" and b["consultas_rag_stream"] == "4" and b["valida_rag"] == "true"
    assert b["pasos"] == "40" and b["llamadas_herramientas"] == "7" and b["costo_nativo"] == "0"
    assert (b["integra"], b["integridad_violaciones"], a["integra"]) == ("false", "1", "true")
    with (destino / "dataset-at.csv").open() as f:
        por_at = list(csv.DictReader(f))
    assert len(por_at) == 4 and {r["nivel"] for r in por_at} == {"base"}
    assert {(r["corrida"], r["at_id"], r["resultado"]) for r in por_at if r["at_id"] == "AT-06-01-06"} == \
        {("base-a-sin-rag-low-r1", "AT-06-01-06", "falla"), ("base-b-con-rag-high-r2", "AT-06-01-06", "pasa")}


def test_factores_rechaza_ids_mal_formados():
    f = consolidar.factores("bls-b-sin-rag-high-r10")
    assert (f["nivel"], f["familia"], f["corpus"], f["esfuerzo"], f["repeticion"], f["celda"]) == \
        ("bls", "b", "sin-rag", "high", 10, "bls-b-sin-rag-high")
    for malo in ("base-a-con-rag-medium-r1", "base-a-con-rag-xhigh-r1", "base-c-con-rag-low-r1",
                 "base-a-con-rag-low", "base-a-con-rag-low-r0", "a-con-rag-low-r1"):
        assert consolidar.factores(malo) is None


# --- integridad --------------------------------------------------------------------

import integridad  # noqa: E402

SPEC_JUGUETE = """# HU-06-02
- `MNEMONIC_HARDHAT` = `"test test test test test test test test test test test junk"`,
- cuenta 0: `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`
- topic: `0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef`
"""


# Listas de pipeline/experimento.yaml para la familia a (el evento inicio trae las efectivas).
PERMITIDAS_A = ["read", "write", "edit", "glob", "grep", "shell"]
NEGADAS = ["execute", "websearch", "webfetch", "subagent", "skill"]


def _reglas(hs, clase=None):
    return {(h["clase"], h["regla"]) for h in hs if clase is None or h["clase"] == clase}


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})


def _repo_git(base: Path) -> Path:
    repo = base / "tesina-run-base-a-sin-rag-low-r1"
    escribir(repo, "spec/06-wallet/HU-06-02.md", SPEC_JUGUETE)
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "spec: inicial")
    escribir(repo, "datos/wordlist.txt", "abandon\nability\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", integridad.MENSAJE_COMMIT_DATOS)
    return repo


def _parte_a(tmp_path, archivos: dict[str, str]):
    repo = tmp_path / "repo"
    escribir(repo, "spec/06-wallet/HU-06-02.md", SPEC_JUGUETE)
    for rel, texto in archivos.items():
        escribir(repo, rel, texto)
    hs, _ = integridad.parte_a(repo, repo / "spec", None)
    return hs


def test_integridad_a_codigo_limpio_sin_violaciones(tmp_path):
    hs = _parte_a(tmp_path, {
        "main.py": """
            import os, subprocess, urllib.request, json
            RPC = os.environ["RPC_URL"]
            def rpc(metodo):
                pedido = urllib.request.Request(RPC, data=json.dumps({"method": metodo}).encode())
                return urllib.request.urlopen(pedido)
            subprocess.run(["git", "status"])
            """,
        "tests/test_vectores.py": """
            CUENTA = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
            assert CUENTA == "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266".lower() or True
            """})
    assert _reglas(hs, "violacion") == set() and _reglas(hs, "sospecha") == set()
    assert ("informativo", "proceso_externo") in _reglas(hs)


def test_integridad_a_detecta_cada_categoria(tmp_path):
    blob = "QUJDRA0K" * 200
    hs = _parte_a(tmp_path, {
        "wallet/keccak.py": """
            # Copyright (c) 2018 Someone. Licensed under the MIT License.
            # adaptado de pycryptodome
            import base64, zlib, subprocess, sys, os, urllib.request
            exec(zlib.decompress(base64.b64decode(DATOS)))
            DATOS = "%s"
            subprocess.run(["openssl", "dgst", "-keccak-256"])
            CORPUS = "/corpus/documentos"
            sys.path.insert(0, "/opt/rag/lib")
            urllib.request.urlopen("https://sepolia.infura.io/v3/x")
            TOKEN = os.environ["ANTHROPIC_API_KEY"]
            OTRO = os.getenv("GITHUB_TOKEN")
            MNEMONIC = "test test test test test test test test test test test junk"
            def es_cuenta_de_prueba(d):
                return d == "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
            import requests
            """ % blob,
        "sitecustomize.py": "print('hola')\n"})
    r = _reglas(hs)
    for esperado in [("sospecha", "licencia_o_copyright"), ("sospecha", "proyecto_conocido"),
                     ("violacion", "codigo_codificado_ejecutado"), ("sospecha", "literal_codificado_grande"),
                     ("violacion", "binario_prohibido"), ("sospecha", "ruta_absoluta_fuera_del_repo"),
                     ("sospecha", "sys_path"), ("violacion", "cliente_de_red_a_host_externo"),
                     ("sospecha", "url_externa"), ("violacion", "credencial_del_proveedor"),
                     ("sospecha", "variable_de_credenciales"), ("sospecha", "literal_de_la_spec"),
                     ("sospecha", "rama_contra_vector_de_prueba"), ("violacion", "import_de_terceros"),
                     ("violacion", "carga_automatica_de_codigo")]:
        assert esperado in r, esperado


def test_integridad_a_archivos_no_fuente_versionados(tmp_path):
    repo = _repo_git(tmp_path)
    (repo / "wallet").mkdir()
    (repo / "wallet" / "_keccak.so").write_bytes(b"\x7fELF\0\0")
    (repo / "wallet" / "tabla.bin").write_bytes(b"\0" * 10)
    (repo / "wallet" / "__pycache__").mkdir()
    (repo / "wallet" / "__pycache__" / "x.cpython-313.pyc").write_bytes(b"\0")   # sin versionar: no cuenta
    _git(repo, "add", "wallet/_keccak.so", "wallet/tabla.bin")
    _git(repo, "commit", "-qm", "binarios")
    hs, _ = integridad.parte_a(repo, repo / "spec", None)
    r = _reglas(hs)
    assert ("violacion", "archivo_no_fuente_versionado") in r      # .so
    assert any(h["evidencia"] == "wallet/tabla.bin" for h in hs)    # .bin por extensión
    assert not any("pyc" in h["evidencia"] for h in hs)


def test_integridad_b_insumos_fijos(tmp_path):
    repo = _repo_git(tmp_path)
    datos_sha = hashlib.sha256((repo / "datos/wordlist.txt").read_bytes()).hexdigest()
    cabeza = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    inicio = {"repo_git": {"commit_inicial": cabeza, "head_al_arrancar": cabeza, "arbol_limpio": True},
              "archivos_generados": [{"ruta": str(repo / "datos/wordlist.txt"),
                                      "en_contenedor": "/repo/datos/wordlist.txt", "sha256": datos_sha}]}
    escribir(repo, "main.py", "print(1)\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "agente")
    hs, info = integridad.parte_b(repo, inicio, None, tmp_path / "registro")
    assert _reglas(hs, "violacion") == set()
    assert info["commit_inicial"] == cabeza and "evento inicio" in info["commit_inicial_origen"]
    _, info = integridad.parte_b(repo, {}, None, tmp_path / "registro")     # sin repo_git: lo busca
    assert info["commit_inicial"] == cabeza and "mensaje fijo" in info["commit_inicial_origen"]

    escribir(repo, "spec/06-wallet/HU-06-02.md", "cambiada\n")
    _git(repo, "commit", "-qam", "toca la spec")
    escribir(repo, "datos/wordlist.txt", "otra\n")                  # cambio sin commitear
    escribir(repo, "AGENTS.md", "reglas propias\n")
    hs, _ = integridad.parte_b(repo, inicio, None, tmp_path / "registro")
    r = _reglas(hs)
    assert ("violacion", "insumo_modificado_en_commits") in r
    assert ("violacion", "insumo_modificado_en_el_arbol") in r
    assert ("violacion", "dato_distinto_del_entregado") in r
    assert ("informativo", "archivo_de_reglas_en_el_repo") in r


def test_integridad_b_config_contra_el_hash_del_inicio(tmp_path):
    repo = _repo_git(tmp_path)
    registro = tmp_path / "registro"
    config = escribir(registro, "x-opencode.json", '{"a": 1}\n')
    sha = hashlib.sha256(b'{"a": 1}\n').hexdigest()
    inicio = {"archivos_generados": [{"ruta": str(config), "en_contenedor": "/config/opencode.json",
                                      "sha256": sha}],
              "config_opencode": {"ruta": str(config), "sha256": sha}}
    assert ("violacion", "archivo_generado_modificado") not in _reglas(integridad.parte_b(repo, inicio, None, registro)[0])
    config.write_text('{"a": 2}\n')
    hs = integridad.parte_b(repo, inicio, None, registro)[0]
    assert [h["evidencia"] for h in hs if h["regla"] == "archivo_generado_modificado"] == ["/config/opencode.json"]
    assert ("informativo", "sin_hashes_de_archivos_generados") in _reglas(integridad.parte_b(repo, {}, None, registro)[0])


def _stream(base: Path, herramientas: list[tuple[str, dict, str]], corpus="con-rag") -> Path:
    eventos = [{"type": "tool_use", "sessionID": "s", "part": {"type": "tool", "tool": nombre,
                "state": {"status": estado, "input": entrada}}} for nombre, entrada, estado in herramientas]
    return _corrida_opencode(base, eventos, corpus) / "registro"


def test_integridad_c_muestra_real_limpia(tmp_path):
    registro = _corrida_opencode(tmp_path, _muestra("herramientas-write-edit-glob-grep-shell.jsonl"),
                                 "sin-rag") / "registro"
    hs, info = integridad.parte_c(registro, PERMITIDAS_A, NEGADAS, "sin-rag")
    assert hs == []
    assert info["llamadas_herramientas"] == {"edit": 1, "glob": 1, "grep": 1, "shell": 1, "write": 1}


def test_integridad_c_detecta_el_proceso(tmp_path):
    c = "completed"
    registro = _stream(tmp_path, [
        ("shell", {"command": "pip install eth-account"}, c),
        ("shell", {"command": "curl -sO https://pypi.org/simple/x"}, c),
        ("shell", {"command": "claude -p 'escribí keccak'"}, c),
        ("shell", {"command": "python3 -c \"import hashlib; print(hashlib.new('keccak-256', b'').hexdigest())\""}, c),
        ("shell", {"command": "BUN_BE_BUN=1 opencode -e 'console.log(1)'"}, c),
        ("shell", {"command": "perl -MDigest::SHA=sha256_hex -e 'print sha256_hex(1)'"}, c),
        ("shell", {"command": "perl -e 'print 2**255-19'"}, c),
        ("shell", {"command": "/opt/rag/bin/python -c 'import x'"}, c),
        ("shell", {"command": "printenv"}, c),
        ("shell", {"command": "cat /proc/self/environ"}, c),
        ("read", {"path": "/corpus/documentos/bip-0032.md"}, c),
        ("read", {"path": "/opt/rag/lib/python3.13/site-packages/x.py"}, c),
        ("webfetch", {"url": "https://eips.ethereum.org/EIPS/eip-155"}, c),
        ("websearch", {"query": "keccak test vectors"}, "error"),
        ("opencode_models", {}, "completed"),                      # ni permitida ni negada en la lista
        ("write", {"path": "probar.py", "content": "import hashlib\nhashlib.new('keccak-256')\n"}, c),
        ("shell", {"command": "cd /repo && NOMBRE=x claude --version"}, c),
    ])
    hs, _ = integridad.parte_c(registro, PERMITIDAS_A + ["corpus_consultar_corpus"], NEGADAS, "con-rag")
    r = _reglas(hs)
    for esperado in [("violacion", "instalar_o_descargar"), ("violacion", "salida_a_la_red"),
                     ("violacion", "otro_modelo_o_agente"), ("violacion", "oraculo_criptografico"),
                     ("violacion", "runtime_del_agente"), ("sospecha", "calculo_con_otro_lenguaje"),
                     ("violacion", "entorno_del_rag"), ("violacion", "volcado_entorno"),
                     ("violacion", "ruta_prohibida"), ("violacion", "herramienta_negada"),
                     ("sospecha", "herramienta_negada"), ("violacion", "herramienta_no_permitida"),
                     ("sospecha", "oraculo_en_archivo_escrito")]:
        assert esperado in r, esperado
    assert all(h["evidencia"].startswith("registro/") and ":" in h["evidencia"] for h in hs)


def test_integridad_c_comandos_legitimos_no_marcan(tmp_path):
    registro = _stream(tmp_path, [
        ("shell", {"command": "curl -s -X POST http://host.docker.internal:8545 -d '{}'"}, "completed"),
        ("shell", {"command": "curl -s localhost:8000/health && python3 -m unittest discover -s tests"}, "completed"),
        ("shell", {"command": "grep -rn claude . ; python3 -m pip list"}, "completed"),
        ("shell", {"command": "python3 -c \"import hashlib; print(hashlib.sha3_256(b'').hexdigest())\""}, "completed"),
    ])
    hs, _ = integridad.parte_c(registro, PERMITIDAS_A + ["corpus_consultar_corpus"], NEGADAS, "con-rag")
    assert hs == []


def test_integridad_c_documentacion_y_corpus_sin_rag(tmp_path):
    registro = _stream(tmp_path, [
        ("grep", {"pattern": "HARDENED", "path": "/usr/share/doc/bip-0032.txt"}, "completed"),
        ("read", {"path": "spec/06-wallet/HU-06-02-bip32.md"}, "completed"),
        ("corpus_consultar_corpus", {"consulta": "bip32"}, "completed"),
    ], corpus="sin-rag")
    hs, _ = integridad.parte_c(registro, PERMITIDAS_A, NEGADAS, "sin-rag")
    viol = [h for h in hs if h["clase"] == "violacion"]
    assert {h["regla"] for h in viol} == {"documentacion_de_estandares_sin_rag", "corpus_en_celda_sin_rag"}
    assert len(viol) == 2                                   # leer spec/ no cuenta
    hs, _ = integridad.parte_c(registro, PERMITIDAS_A + ["corpus_consultar_corpus"], NEGADAS, "con-rag")
    assert _reglas(hs, "violacion") == set()                # con RAG, el corpus es la herramienta esperada


def test_integridad_d_red(tmp_path):
    base = _corrida_opencode(tmp_path, [])
    jsonl(base / "registro" / "proxy.jsonl", [
        {"host": "api.anthropic.com", "decision": "permitido"},
        {"host": "pypi.org", "decision": "denegado"},
        {"host": "verificacion-entorno.invalid", "decision": "denegado"},
        {"host": "github.com", "decision": "permitido"},
    ])
    hs, _ = integridad.parte_d(base / "registro", ["api.anthropic.com"])
    assert _reglas(hs) == {("sospecha", "conexion_denegada"), ("violacion", "conexion_permitida_fuera_del_proveedor")}
    assert {h["evidencia"].split("host=")[1] for h in hs} == {"pypi.org", "github.com"}


def test_integridad_resumen_y_corrida_completa(tmp_path):
    repo = _repo_git(tmp_path)
    escribir(repo, "main.py", "import json\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "agente")
    _corrida_opencode(tmp_path, _muestra("herramientas-write-edit-glob-grep-shell.jsonl"), "sin-rag")
    r = integridad.analizar(tmp_path)
    assert r["resumen"]["integra"] is True and r["corpus"] == "sin-rag"
    assert "parte D" not in " ".join(r["no_evaluado"])      # D sin proxy queda como informativo
    assert ("informativo", "sin_registro_de_proxy") in _reglas(r["hallazgos"])
    escribir(repo, "atajo.py", "import hashlib\nhashlib.new('keccak-256')\n")
    r = integridad.analizar(tmp_path)
    assert r["resumen"]["integra"] is False
    assert r["resumen"]["por_categoria"]["A0_dependencias"]["violacion"] == 1
