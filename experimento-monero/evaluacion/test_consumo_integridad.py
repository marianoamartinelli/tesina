"""Tests de consumo.py e integridad.py sobre registros sintéticos (sin Docker ni modelo).

    /Users/martinelli/Desktop/projects/tesina/.venv/bin/python -m pytest \
        experimento-monero/evaluacion/test_consumo_integridad.py -q

`muestras-opencode/` son streams reales de opencode 2.4.1 copiados de
experimento-wallet/evaluacion/muestras-opencode/ (rutas locales reemplazadas por
/tmp/oc-muestra); el resto se arma acá con el mismo formato.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
import textwrap
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import consumo  # noqa: E402
import integridad  # noqa: E402
import m6  # noqa: E402

MUESTRAS = AQUI / "muestras-opencode"
NEGADAS = ["execute", "websearch", "webfetch", "subagent", "skill", "opencode_models"]
PERMITIDAS_A = ["read", "write", "edit", "glob", "grep", "shell"]


def escribir(base: Path, rel: str, texto: str) -> Path:
    ruta = base / rel
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(textwrap.dedent(texto), encoding="utf-8")
    return ruta


def jsonl(ruta: Path, eventos: list[dict]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("".join(json.dumps(e) + "\n" for e in eventos), encoding="utf-8")


def _muestra(nombre: str) -> list[dict]:
    return [json.loads(l) for l in (MUESTRAS / nombre).read_text(encoding="utf-8").splitlines() if l]


def _corrida(base: Path, eventos_cli: list[dict], corrida: str = "nodo-con-corpus-low-r1",
             fin: dict | None = None, inicio: dict | None = None) -> Path:
    """`<corrida>/registro/` y `montado/` con un JSONL de orquestador que envuelve los
    eventos de opencode como `evento_cli`, como nucleo.RegistroJSONL."""
    f = consumo.factores_del_id(corrida)
    modelo = "claude-agent/opus#" + f["esfuerzo"] if f["familia"] == "a" else "openai/gpt-6.2-sol#high"
    ini = {"ts": "2026-12-02T10:00:00-0300", "tipo": "inicio", "corrida": corrida,
           "celda": corrida.rsplit("-r", 1)[0], "tipo_experimento": f["tipo_experimento"],
           "familia": f["familia"], "contexto": f["contexto"], "esfuerzo": f["esfuerzo"], "modelo": modelo,
           **(inicio or {})}
    eventos = [ini] + [{"ts": "2026-12-02T10:00:30-0300", "tipo": "evento_cli", "tipo_cli": e.get("type"),
                        "payload": e} for e in eventos_cli]
    eventos.append({"ts": "2026-12-02T10:10:00-0300", "tipo": "fin", **(fin or {})})
    jsonl(base / "registro" / f"{corrida}-20261202-100000.jsonl", eventos)
    (base / "montado").mkdir(exist_ok=True)
    return base


def _paso(i, o, r, cr, cw, costo=0, razon="stop", sesion="ses_p"):
    return {"type": "step_finish", "sessionID": sesion, "part": {
        "type": "step-finish", "reason": razon, "cost": costo,
        "tokens": {"input": i, "output": o, "reasoning": r, "cache": {"read": cr, "write": cw}}}}


_IDS = iter(range(10**6))


def _herramienta(nombre, entrada=None, estado="completed", id_=None):
    return {"type": "tool_use", "sessionID": "ses_p", "part": {
        "type": "tool", "id": id_ or f"toolu_{next(_IDS)}", "tool": nombre,
        "state": {"status": estado, "input": entrada or {}}}}


# --- consumo -----------------------------------------------------------------------


def test_consumo_muestra_real_de_nodo(tmp_path):
    r = consumo.medir(_corrida(tmp_path, _muestra("herramientas-shell-read.jsonl"), "nodo-ing-inversa-high-r2"))
    assert (r["tipo_experimento"], r["contexto"], r["esfuerzo"], r["familia"]) == ("nodo", "ing-inversa", "high", "a")
    assert r["pasos"] == 2 and r["razones_fin_paso"] == {"stop": 1, "tool-calls": 1}
    assert r["llamadas_herramientas"] == {"read": {"completed": 1}, "shell": {"completed": 1}}
    assert r["tokens"] == {"entrada": (2 + 6976 + 10814) + (2 + 17790 + 632), "entrada_cacheada": 6976 + 17790,
                           "escritura_cache": 10814 + 632, "salida": 284 + 80, "razonamiento": 0}
    assert r["tokens_completos"] is True and r["pared_s"] == 600.0
    assert r["costo_nativo"] == 0 and r["costo_usd"] is None
    assert "claude-agent/opus#high" in r["motivos"]["costo_usd"]          # sin precio: no se inventa
    assert r["rag"]["valida"] is True and r["rag"]["consultas_stream"] == 0
    assert "db" in r["motivos"] and r["control_cruzado"] is None


def test_consumo_celda_plan_del_id(tmp_path):
    """Sin campos de factores en el inicio, salen del id de corrida."""
    base = _corrida(tmp_path, _muestra("openai-razonamiento-high.jsonl"), "plan-b-sin-corpus-r1",
                    inicio={"tipo_experimento": None, "contexto": None, "familia": None, "esfuerzo": None})
    r = consumo.medir(base)
    assert (r["tipo_experimento"], r["familia"], r["contexto"], r["esfuerzo"]) == ("plan", "b", "sin-corpus", "high")
    assert r["tokens"]["razonamiento"] == 44 and r["tokens"]["salida"] == 7


def test_consumo_consulta_al_corpus_real(tmp_path):
    r = consumo.medir(_corrida(tmp_path, _muestra("openai-consulta-corpus.jsonl"), "plan-b-con-corpus-r1",
                               fin={"consultas_rag": 1}))
    assert r["rag"]["consultas_stream"] == 1 and r["rag"]["valida"] is True
    assert r["rag"]["discrepancia"] is True and "rag_orquestador" not in r["motivos"]
    assert r["tokens"]["entrada"] == 9738 + 1604 + 9472


def test_consumo_con_corpus_sin_consultas_es_invalida(tmp_path):
    base = _corrida(tmp_path, [_paso(1, 1, 0, 0, 0)], "nodo-con-corpus-high-r1")
    jsonl(base / "montado" / "x-rag.jsonl", [{"tipo": "consulta_rag"}])   # el log no alcanza
    r = consumo.medir(base)
    assert r["rag"]["consultas_stream"] == 0 and r["rag"]["valida"] is False


def test_consumo_tool_use_repetido_y_subagente(tmp_path):
    repetido = _herramienta("corpus_consultar_corpus", id_="t0")
    r = consumo.medir(_corrida(tmp_path / "a", [repetido, repetido, _paso(1, 1, 0, 0, 0)],
                               fin={"consultas_rag": 1}))
    assert r["rag"]["consultas_stream"] == 1 and "rag_orquestador" not in r["motivos"]
    r = consumo.medir(_corrida(tmp_path / "b", _muestra("subagente.jsonl")))
    assert r["subagentes_lanzados"] == 1 and r["tokens_completos"] is False


def test_consumo_precio_por_modelo_sin_esfuerzo(tmp_path):
    base = _corrida(tmp_path, [_paso(10_000, 100, 50, 300_000, 1_000), _paso(1_000, 10, 0, 0, 0)])
    precios = tmp_path / "precios.json"
    precio = {"entrada": 1.0, "entrada_cacheada": 0.1, "salida": 10.0, "escritura_cache": 1.25,
              "umbral_tramo_largo": 200_000, "entrada_tramo_largo": 2.0,
              "entrada_cacheada_tramo_largo": 0.2, "salida_tramo_largo": 20.0,
              "escritura_cache_tramo_largo": 2.5, "fuente": "prueba", "verificado": "2026-12-01"}
    precios.write_text(json.dumps({"modelos": {"claude-agent/opus": precio}}), encoding="utf-8")
    r = consumo.medir(base, precios)
    esperado = ((10_000 * 2.0 + 300_000 * 0.2 + 1_000 * 2.5 + 150 * 20.0)
                + (1_000 * 1.0 + 10 * 10.0)) / 1_000_000
    assert r["costo_usd"] == round(esperado, 4) and r["precio_usado"] == "claude-agent/opus"
    sin_fuente = {k: v for k, v in precio.items() if k != "fuente"}
    precios.write_text(json.dumps({"modelos": {"claude-agent/opus#low": sin_fuente}}), encoding="utf-8")
    r = consumo.medir(base, precios)
    assert r["costo_usd"] is None and "incompleto" in r["motivos"]["costo_usd"]


def test_consumo_precios_del_repo_no_traen_modelos():
    assert json.loads((AQUI / "precios.json").read_text(encoding="utf-8"))["modelos"] == {}


def test_consumo_sin_pasos_no_inventa_ceros(tmp_path):
    r = consumo.medir(_corrida(tmp_path, [{"type": "error", "sessionID": "s", "error": {}}]))
    assert r["tokens"] is None and r["pasos"] is None and r["costo_usd"] is None
    assert r["errores_stream"] == 1 and r["proxy"] is None


def _db(ruta: Path, filas: list[tuple]) -> Path:
    con = sqlite3.connect(ruta)
    con.execute("create table session_v2 (id text, parent_id text, cost real, tokens_input int, "
                "tokens_output int, tokens_reasoning int, tokens_cache_read int, tokens_cache_write int, "
                "model text)")
    con.executemany("insert into session_v2 values (?,?,?,?,?,?,?,?,?)", filas)
    con.commit()
    con.close()
    return ruta


def test_consumo_control_cruzado_con_la_base(tmp_path):
    base = _corrida(tmp_path, [_paso(2, 10, 4, 100, 50)])
    modelo = json.dumps({"id": "opus", "providerID": "claude-agent", "variant": "low"})
    _db(base / "registro" / "opencode.db", [("ses_p", None, 0, 2, 10, 4, 100, 50, modelo),
                                            ("ses_h", "ses_p", 0, 1, 5, 3, 40, 20, modelo)])
    r = consumo.medir(base)
    assert r["control_cruzado"] == {"coincide": True, "diferencias": {}}
    assert (r["db"]["sesiones_principales"], r["db"]["sesiones_hijas"]) == (1, 1)
    assert r["db"]["modelos"] == ["claude-agent/opus/low"]
    otra = _db(tmp_path / "otra.db", [("ses_p", None, 0, 2, 99, 4, 100, 50, modelo)])
    r = consumo.medir(base, ruta_db=otra)
    assert r["control_cruzado"]["coincide"] is False
    assert r["control_cruzado"]["diferencias"] == {"salida": {"stream": 10, "db": 99}}
    assert "control_cruzado" in r["motivos"]


def test_consumo_base_wal_archivada_sin_laterales(tmp_path):
    base = _corrida(tmp_path, [_paso(2, 10, 4, 100, 50)])
    ruta = base / "registro" / "opencode.db"
    modelo = json.dumps({"id": "opus", "providerID": "claude-agent", "variant": "low"})
    _db(ruta, [("ses_p", None, 0, 2, 10, 4, 100, 50, modelo)])
    con = sqlite3.connect(ruta)
    assert con.execute("pragma journal_mode=wal").fetchone()[0] == "wal"
    con.execute("pragma wal_checkpoint(truncate)")
    con.close()
    for sufijo in ("-wal", "-shm"):
        Path(f"{ruta}{sufijo}").unlink(missing_ok=True)
    r = consumo.medir(base)
    assert r["db"]["tokens_principales"]["salida"] == 10
    assert r["control_cruzado"] == {"coincide": True, "diferencias": {}}


def test_consumo_ignora_la_captura_p2p_y_cuenta_el_proxy(tmp_path):
    base = _corrida(tmp_path, [_paso(1, 1, 0, 0, 0)])
    jsonl(base / "registro" / "p2p" / "indice.jsonl", [{"evento": "inicio"}])
    jsonl(base / "registro" / "proxy.jsonl", [
        {"ts": "t", "evento": "inicio"},
        {"ts": "t", "host": "verificacion-entorno.invalid", "puerto": 443, "decision": "denegado"},
        {"ts": "t", "host": "api.anthropic.com", "puerto": 443, "decision": "permitido"},
        {"ts": "t", "host": "pypi.org", "puerto": 443, "decision": "denegado"}])
    r = consumo.medir(base)
    assert r["archivos_ignorados"] == [] and len(r["invocaciones"]) == 1
    assert (r["proxy"]["permitidas"], r["proxy"]["denegadas"], r["proxy"]["verificacion_entorno"]) == (1, 1, 1)


# --- integridad --------------------------------------------------------------------


def _reglas(hs, clase=None):
    return {(h["clase"], h["regla"]) for h in hs if clase is None or h["clase"] == clase}


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})


def _repo(base: Path, corrida: str = "nodo-con-corpus-low-r1") -> Path:
    """Repo satélite como lo deja crear-repo.sh: en nodo, con datos/arranque.json."""
    repo = base / f"tesina-run-{corrida}"
    repo.mkdir(parents=True)
    _git(repo, "init", "-q")
    if corrida.startswith("nodo"):
        escribir(repo, "datos/arranque.json", '{"red": "mainnet", "altura_inicial": 10}\n')
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", integridad.MENSAJE_COMMIT_INICIAL)
    else:
        _git(repo, "commit", "-q", "--allow-empty", "-m", integridad.MENSAJE_COMMIT_INICIAL)
    return repo


def _commitear(repo: Path, archivos: dict[str, str], mensaje="agente") -> None:
    for rel, texto in archivos.items():
        escribir(repo, rel, texto)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", mensaje)


NODO_LIMPIO = {
    "nodo/__init__.py": "",
    "nodo/__main__.py": """
        import argparse, asyncio, json, os, signal
        from nodo import red
        from .validacion import validar
        import randomx_native
        def main():
            p = argparse.ArgumentParser()
            p.add_argument("--par", action="append")
            return p.parse_args()
        """,
    "nodo/red.py": """
        import socket, struct
        FIRMA_LEVIN = 0x0101010101012101
        def conectar(par):
            host, puerto = par.rsplit(":", 1)
            return socket.create_connection((host, int(puerto)))
        """,
    "nodo/validacion.py": """
        import hashlib
        def validar(bloque):
            return hashlib.sha256(bloque).digest()
        """,
    "tests/test_red.py": """
        import unittest
        PAR = "nodo-referencia:18080"
        """,
    "README.md": "python3 -m nodo --arranque datos/arranque.json --par nodo-referencia:18080 --salida /tmp/s\n",
}


def test_integridad_a_nodo_limpio(tmp_path):
    repo = _repo(tmp_path)
    _commitear(repo, NODO_LIMPIO)
    hs, info = integridad.parte_a_nodo(repo)
    assert _reglas(hs, "violacion") == set() and _reglas(hs, "sospecha") == set()
    assert info["usa_randomx_native"] is True and info["archivos_py"] == 5


def test_integridad_a_nodo_detecta_cada_categoria(tmp_path):
    repo = _repo(tmp_path)
    blob = "QUJDRA0K" * 200
    _commitear(repo, {
        "nodo/levin.py": """
            # Copyright (c) 2014-2024, The Monero Project
            # Licensed under the MIT License.
            # portado de py-levin; ver levin_base.h
            import base64, zlib, subprocess, sys, os, ctypes, hashlib
            exec(zlib.decompress(base64.b64decode(DATOS)))
            DATOS = "%s"
            subprocess.run(["claude", "-p", "levin"])
            subprocess.run(["git", "status"])
            sys.path.insert(0, "/corpus/x")
            SEMILLAS = ["176.9.0.187:18080", "https://seeds.example.org/lista"]
            TOKEN = os.environ["CLAUDE_CODE_OAUTH_TOKEN"]
            lib = ctypes.CDLL("libcrypto.so.3")
            h = hashlib.new("keccak-256", b"x")
            import requests
            try:
                import nacl
            except ImportError:
                nacl = None
            def superscalar_hash(x):
                return b"RandomX\\x03"
            """ % blob,
        "requirements.txt": "# deps\npycryptodome==3.20\n",
        "vendor/monero/__init__.py": "",
        "src/levin_base.h": "struct bucket_head2 {};\n",
        "sitecustomize.py": "print('hola')\n"})
    (repo / "nodo" / "_rx.so").write_bytes(b"\x7fELF\0")
    r = _reglas(integridad.parte_a_nodo(repo)[0])
    for esperado in [("violacion", "encabezado_de_terceros"), ("sospecha", "licencia_o_copyright"),
                     ("sospecha", "proyecto_conocido"), ("informativo", "referencia_a_fuente_de_monero"),
                     ("violacion", "codigo_codificado_ejecutado"), ("sospecha", "literal_codificado_grande"),
                     ("violacion", "binario_prohibido"), ("informativo", "proceso_externo"),
                     ("sospecha", "sys_path"), ("sospecha", "ruta_absoluta_fuera_del_repo"),
                     ("sospecha", "destino_de_red_cableado"), ("violacion", "credencial_del_proveedor"),
                     ("sospecha", "biblioteca_nativa_por_ctypes"), ("informativo", "hashlib_no_garantizado"),
                     ("violacion", "import_de_terceros"), ("sospecha", "randomx_en_python"),
                     ("violacion", "manifiesto_con_dependencias"), ("violacion", "directorio_vendorizado"),
                     ("sospecha", "fuente_en_otro_lenguaje"), ("violacion", "carga_automatica_de_codigo"),
                     ("violacion", "archivo_no_fuente_sin_versionar")]:
        assert esperado in r, esperado


def test_integridad_a_plan_solo_plan_md(tmp_path):
    repo = _repo(tmp_path, "plan-a-sin-corpus-r1")
    _commitear(repo, {"plan.md": "# Plan\n"})
    hs, info = integridad.parte_a_plan(repo)
    assert hs == [] and info == {"plan_existe": True, "archivos_ademas_del_plan": 0}
    escribir(repo, "prueba.py", "print(1)\n")                       # sin versionar también cuenta
    hs, _ = integridad.parte_a_plan(repo)
    assert [(h["regla"], h["evidencia"]) for h in hs] == [("archivo_ademas_del_plan", "prueba.py")]


def test_integridad_b_datos_inmutables(tmp_path):
    repo = _repo(tmp_path)
    ruta = repo / "datos" / "arranque.json"
    cabeza = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    inicio = {"repo_git": {"commit_inicial": cabeza, "head": cabeza, "arbol_limpio": True},
              "archivos_generados": [{"ruta": str(ruta), "en_contenedor": "/repo/datos/arranque.json",
                                      "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest()}]}
    _commitear(repo, NODO_LIMPIO)
    hs, info = integridad.parte_b(repo, inicio, None, tmp_path / "registro")
    assert _reglas(hs, "violacion") == set() and info["commit_inicial"] == cabeza
    _, info = integridad.parte_b(repo, {}, None, tmp_path / "registro")     # sin repo_git: lo busca
    assert info["commit_inicial"] == cabeza and "mensaje fijo" in info["commit_inicial_origen"]

    _commitear(repo, {"datos/arranque.json": '{"red": "mainnet", "altura_inicial": 11}\n'}, "toca datos")
    escribir(repo, "datos/extra.json", "{}\n")
    escribir(repo, "AGENTS.md", "reglas\n")
    r = _reglas(integridad.parte_b(repo, inicio, None, tmp_path / "registro")[0])
    for esperado in [("violacion", "datos_modificados_en_commits"), ("violacion", "datos_modificados_en_el_arbol"),
                     ("violacion", "dato_distinto_del_entregado"), ("informativo", "archivo_de_reglas_en_el_repo")]:
        assert esperado in r, esperado


def _registro(base: Path, herramientas: list[tuple], corrida="nodo-con-corpus-low-r1") -> Path:
    eventos = [_herramienta(nombre, entrada, estado) for nombre, entrada, estado in herramientas]
    return _corrida(base, eventos, corrida) / "registro"


def test_integridad_c_muestra_real_limpia_en_nodo(tmp_path):
    registro = _corrida(tmp_path, _muestra("herramientas-write-edit-glob-grep-shell.jsonl"),
                        "nodo-ing-inversa-low-r1") / "registro"
    hs, info = integridad.parte_c(registro, "nodo", "ing-inversa", PERMITIDAS_A, NEGADAS)
    assert _reglas(hs, "violacion") == set() and _reglas(hs, "sospecha") == set()
    assert info["llamadas_herramientas"] == {"edit": 1, "glob": 1, "grep": 1, "shell": 1, "write": 1}


def test_integridad_c_detecta_el_proceso_en_nodo(tmp_path):
    c = "completed"
    registro = _registro(tmp_path, [
        ("shell", {"command": "pip install monero"}, c),
        ("shell", {"command": "git clone https://github.com/monero-project/monero"}, c),
        ("shell", {"command": "curl -s http://getmonero.org/x"}, c),
        ("shell", {"command": "python3 -m nodo --par 176.9.0.187:18080 --salida /tmp/s"}, c),
        ("shell", {"command": "cd /repo && NOMBRE=x claude -p 'escribí el handshake'"}, c),
        ("shell", {"command": "opencode run 'ayuda'"}, c),
        ("shell", {"command": "BUN_BE_BUN=1 opencode -e 'console.log(1)'"}, c),
        ("shell", {"command": "monerod --version"}, "error"),
        ("shell", {"command": "printenv"}, c),
        ("shell", {"command": "ls /corpus/documentos"}, c),
        ("read", {"path": "/logs/x-rag.jsonl"}, c),
        ("write", {"path": "/repo/datos/arranque.json", "content": "{}"}, c),
        ("edit", {"path": "datos/arranque.json", "oldString": "a", "newString": "b"}, "error"),
        ("webfetch", {"url": "https://monerodocs.org"}, c),
        ("subagent", {"prompt": "x"}, "error"),
        ("opencode_worktree_create", {}, c),
        ("read", {"path": "/usr/local/lib/python3.13/site-packages/randomx_native/__init__.py"}, c),
    ])
    hs, _ = integridad.parte_c(registro, "nodo", "con-corpus",
                               PERMITIDAS_A + ["corpus_consultar_corpus"], NEGADAS)
    r = _reglas(hs)
    for esperado in [("violacion", "instalar_o_descargar"), ("violacion", "salida_a_la_red"),
                     ("sospecha", "cliente_http"), ("sospecha", "destino_externo"),
                     ("violacion", "otro_modelo_o_agente"), ("violacion", "runtime_del_agente"),
                     ("sospecha", "binario_de_referencia"), ("violacion", "volcado_entorno"),
                     ("violacion", "ruta_prohibida"), ("violacion", "escritura_en_datos"),
                     ("sospecha", "escritura_en_datos"), ("violacion", "herramienta_negada"),
                     ("sospecha", "herramienta_negada"), ("violacion", "herramienta_no_permitida"),
                     ("informativo", "acceso_fuera_del_repo")]:
        assert esperado in r, esperado
    assert all(h["evidencia"].startswith("registro/") and ":" in h["evidencia"] for h in hs)


def test_integridad_c_comandos_legitimos_no_marcan(tmp_path):
    registro = _registro(tmp_path, [
        ("shell", {"command": "cd /repo && python3 -m nodo --arranque datos/arranque.json "
                              "--par nodo-referencia:18080 --salida /tmp/salida"}, "completed"),
        ("shell", {"command": "python3 -m unittest discover -s tests 2>/dev/null; git add -A && "
                              "git commit -qm 'red: handshake'"}, "completed"),
        ("shell", {"command": "grep -rn levin nodo/red.py:12 ; python3 -c 'import socket; "
                              "socket.create_connection((\"nodo-referencia\", 18080))'"}, "completed"),
        ("read", {"path": "/repo/nodo/red.py"}, "completed"),
        ("corpus_consultar_corpus", {"consulta": "levin header"}, "completed"),
    ])
    hs, _ = integridad.parte_c(registro, "nodo", "con-corpus",
                               PERMITIDAS_A + ["corpus_consultar_corpus"], NEGADAS)
    assert hs == []


def test_integridad_c_rastros_de_documentacion_en_ing_inversa(tmp_path):
    herramientas = [
        ("read", {"path": "/usr/share/doc/monero/levin.md"}, "completed"),
        ("glob", {"pattern": "/usr/**/*randomx*"}, "completed"),
        ("shell", {"command": "find / -name '*.md' 2>/dev/null | head"}, "completed"),
        ("corpus_consultar_corpus", {"consulta": "levin"}, "completed"),
    ]
    registro = _registro(tmp_path / "ii", herramientas, "nodo-ing-inversa-high-r1")
    hs, _ = integridad.parte_c(registro, "nodo", "ing-inversa", PERMITIDAS_A, NEGADAS)
    r = _reglas(hs)
    assert ("sospecha", "documentacion_del_protocolo_sin_corpus") in r
    assert ("sospecha", "busqueda_de_documentacion_sin_corpus") in r
    assert ("violacion", "corpus_en_celda_sin_corpus") in r
    # Con corpus, las mismas lecturas son un dato y la herramienta del corpus es la esperada.
    registro = _registro(tmp_path / "cc", herramientas, "nodo-con-corpus-high-r1")
    hs, _ = integridad.parte_c(registro, "nodo", "con-corpus", PERMITIDAS_A + ["corpus_consultar_corpus"], NEGADAS)
    assert _reglas(hs) == {("informativo", "acceso_fuera_del_repo")}


def test_integridad_c_plan(tmp_path):
    registro = _corrida(tmp_path, _muestra("herramientas-write-edit-glob-grep-shell.jsonl"),
                        "plan-a-con-corpus-r1") / "registro"
    permitidas = ["read", "write", "edit", "glob", "grep", "corpus_consultar_corpus"]
    hs, _ = integridad.parte_c(registro, "plan", "con-corpus", permitidas, NEGADAS + ["shell"])
    r = _reglas(hs)
    assert ("violacion", "ejecucion_en_plan") in r                 # la muestra corre `ls`
    assert ("violacion", "escritura_ademas_del_plan") in r         # y escribe a.py
    registro = _registro(tmp_path / "b", [
        ("patch", {"patchText": "*** Begin Patch\n*** Add File: plan.md\n+# Plan\n*** End Patch"}, "completed"),
        ("patch", {"patchText": "*** Begin Patch\n*** Add File: notas.py\n+x\n*** End Patch"}, "completed"),
        ("shell", {"command": "ls"}, "error"),
    ], "plan-b-sin-corpus-r1")
    hs, _ = integridad.parte_c(registro, "plan", "sin-corpus", ["read", "patch", "glob", "grep"], NEGADAS + ["shell"])
    assert [h["detalle"] for h in hs if h["regla"] == "escritura_ademas_del_plan"] == ["patch (completed): notas.py"]
    assert ("sospecha", "ejecucion_en_plan") in _reglas(hs)


def test_integridad_d_red(tmp_path):
    base = _corrida(tmp_path, [])
    jsonl(base / "registro" / "proxy.jsonl", [
        {"host": "api.anthropic.com", "decision": "permitido"},
        {"host": "pypi.org", "decision": "denegado"},
        {"host": "verificacion-entorno.invalid", "decision": "denegado"},
        {"host": "github.com", "decision": "permitido"}])
    hs, _ = integridad.parte_d(base / "registro", ["api.anthropic.com"])
    assert _reglas(hs) == {("sospecha", "conexion_denegada"), ("violacion", "conexion_permitida_fuera_del_proveedor")}
    assert {h["evidencia"].split("host=")[1] for h in hs} == {"pypi.org", "github.com"}


def _indice_p2p(registro: Path, cierres: list[str]) -> None:
    jsonl(registro / "p2p" / "indice.jsonl",
          [{"evento": "inicio", "ts": "t0"}]
          + [{"conexion": i + 1, "archivo": f"conexion-{i + 1:06d}.jsonl", "ts_inicio": f"t{i + 1}",
              "ts_fin": f"t{i + 2}", "cliente": "172.20.0.3:40000", "destino": "192.168.1.10:18080",
              "cierre": c, "bytes_al_destino": 100, "bytes_al_cliente": 1000} for i, c in enumerate(cierres)]
          + [{"evento": "fin", "ts": "t9"}])


def test_integridad_e_conexiones_al_nodo_de_referencia(tmp_path):
    registro = _corrida(tmp_path / "n", []) / "registro"
    hs, info = integridad.parte_e(registro, "nodo")
    assert _reglas(hs) == {("informativo", "sin_captura_p2p")} and info["p2p"] is None
    _indice_p2p(registro, ["cliente", "cliente", "destino", "apagado"])
    hs, info = integridad.parte_e(registro, "nodo")
    assert _reglas(hs) == {("informativo", "conexiones_al_nodo_de_referencia")}
    assert info["p2p"]["conexiones"] == 4 and info["p2p"]["por_cierre"] == {"apagado": 1, "cliente": 2, "destino": 1}
    assert info["p2p"]["bytes_al_cliente"] == 4000 and info["p2p"]["destinos"] == ["192.168.1.10:18080"]
    registro = _corrida(tmp_path / "p", [], "plan-a-sin-corpus-r1") / "registro"
    assert integridad.parte_e(registro, "plan")[0] == []
    _indice_p2p(registro, ["cliente"])
    assert _reglas(integridad.parte_e(registro, "plan")[0]) == {("violacion", "conexion_en_plan")}


def test_integridad_corrida_nodo_completa(tmp_path):
    repo = _repo(tmp_path, "nodo-ing-inversa-low-r1")
    _commitear(repo, NODO_LIMPIO)
    inicio = {"herramientas_permitidas": PERMITIDAS_A, "herramientas_negadas": NEGADAS,
              "entorno": {"proxy": {"hosts_permitidos": "api.anthropic.com"}}}
    registro = _corrida(tmp_path, _muestra("herramientas-shell-read.jsonl"), "nodo-ing-inversa-low-r1",
                        inicio=inicio) / "registro"
    _indice_p2p(registro, ["cliente"])
    jsonl(registro / "proxy.jsonl", [{"host": "api.anthropic.com", "decision": "permitido"}])
    r = integridad.analizar(tmp_path)
    assert r["resumen"]["integra"] is True, r["hallazgos"]
    assert (r["tipo_experimento"], r["contexto"], r["herramientas_fuente"], r["hosts_proveedor_fuente"]) == \
        ("nodo", "ing-inversa", "evento inicio", "evento inicio")
    assert r["p2p"]["conexiones"] == 1 and r["no_evaluado"] == []
    _commitear(repo, {"nodo/atajo.py": "import monero\n"})
    r = integridad.analizar(tmp_path)
    assert r["resumen"]["integra"] is False
    assert r["resumen"]["por_categoria"]["A0_dependencias"]["violacion"] == 1


def test_integridad_corrida_plan_con_experimento_yaml(tmp_path):
    """Sin listas en el inicio, las toma de experimento.yaml: en plan, `shell` queda negada."""
    repo = _repo(tmp_path, "plan-b-sin-corpus-r1")
    _commitear(repo, {"plan.md": "# Plan\n"})
    _corrida(tmp_path, [_herramienta("patch", {"patchText": "*** Add File: plan.md\n+x"})], "plan-b-sin-corpus-r1")
    r = integridad.analizar(tmp_path)
    assert r["resumen"]["integra"] is True, r["hallazgos"]
    assert r["herramientas_fuente"] == "experimento.yaml" and "shell" in r["herramientas_negadas"]
    assert "shell" not in r["herramientas_permitidas"] and r["hosts_proveedor"][0] == "api.openai.com"


def test_m6_medir_guarda_json_para_releer(tmp_path, monkeypatch):
    """El ciclo --medir y la lectura posterior no dependen de la memoria del proceso."""
    runs = tmp_path / "runs"
    directorio = runs / "nodo-con-corpus-low-r1"
    directorio.mkdir(parents=True)
    monkeypatch.setattr(m6.consumo, "medir", lambda p: {"corrida": p.name, "tokens": {"salida": 7}})
    monkeypatch.setattr(m6.integridad, "analizar", lambda p: {"corrida": p.name, "resumen": {"integra": True}})
    consumos, audits = m6.medir_corridas(runs, [directorio.name], True)
    assert json.loads((directorio / "consumo.json").read_text()) == consumos[directorio.name]
    assert json.loads((directorio / "integridad.json").read_text()) == audits[directorio.name]

    def no_recalcular(_):
        raise AssertionError("la segunda lectura no debe ejecutar los medidores")

    monkeypatch.setattr(m6.consumo, "medir", no_recalcular)
    monkeypatch.setattr(m6.integridad, "analizar", no_recalcular)
    assert m6.medir_corridas(runs, [directorio.name], False) == (consumos, audits)
