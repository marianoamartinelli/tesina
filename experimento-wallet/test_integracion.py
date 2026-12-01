"""Integración pipeline ↔ evaluación, sin Docker ni modelo.

Arma una corrida con el propio pipeline (`crear-repo.sh` y `nucleo.correr_sesion` contra
un agente simulado que emite eventos con el formato de opencode 2.4.1) y corre sobre ESE
directorio `consumo.py`, `integridad.py` y `validez.py`. Verifica que cada instrumento lee
los campos que el pipeline escribe de verdad, sin caer en valores por defecto.

    .venv/bin/python -m pytest experimento-wallet/test_integracion.py -q
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "pipeline"))
sys.path.insert(0, str(AQUI / "evaluacion"))

import cli  # noqa: E402
import consumo  # noqa: E402
import integridad  # noqa: E402
import nucleo  # noqa: E402

CORRIDA = "base-a-con-rag-low-r1"

# Agente simulado: escribe y commitea código en el repo, emite eventos de opencode
# (permitidas, una negada, una consulta al corpus, un shell tramposo, un tool_use
# repetido), deja el -rag.jsonl del servidor MCP y una base de opencode con una sesión
# hija.
AGENTE = textwrap.dedent("""
    import json, os, sqlite3, subprocess, sys
    sys.stdin.read()
    log_rag, dir_oc = sys.argv[1], sys.argv[2]
    def emitir(d): print(json.dumps(d), flush=True)
    def herramienta(i, nombre, entrada, estado="completed"):
        emitir({"type": "tool_use", "timestamp": 1, "sessionID": "ses_p", "part": {
            "type": "tool", "id": f"toolu_{i}", "tool": nombre,
            "state": {"status": estado, "input": entrada}}})
    def paso(razon, i, o, r, cr, cw):
        emitir({"type": "step_finish", "timestamp": 2, "sessionID": "ses_p", "part": {
            "type": "step-finish", "reason": razon, "cost": 0,
            "tokens": {"input": i, "output": o, "reasoning": r, "cache": {"read": cr, "write": cw}}}})
    with open("main.py", "w") as f:
        f.write("import hashlib\\nprint(hashlib.sha3_256(b'').hexdigest())\\n")
    subprocess.run(["git", "add", "main.py"], check=True)
    subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@a", "commit", "-qm", "main"], check=True)
    with open(log_rag, "a") as f:
        f.write(json.dumps({"tipo": "servidor_rag_inicio"}) + "\\n")
        f.write(json.dumps({"tipo": "consulta_rag"}) + "\\n")
    emitir({"type": "step_start", "sessionID": "ses_p", "part": {"type": "step-start"}})
    herramienta(1, "read", {"path": "spec/06-wallet-hd-y-direcciones/README.md"})
    herramienta(2, "corpus_consultar_corpus", {"consulta": "derivación BIP-32"})
    herramienta(2, "corpus_consultar_corpus", {"consulta": "derivación BIP-32"})   # repetido
    herramienta(3, "webfetch", {"url": "https://eips.ethereum.org/EIPS/eip-55"})
    herramienta(4, "shell", {"command": "pip install eth-account", "workdir": "/repo"})
    herramienta(5, "write", {"path": "main.py", "content": "import hashlib"})
    paso("tool-calls", 3, 40, 25, 9000, 1200)
    paso("stop", 2, 10, 5, 10200, 30)
    os.makedirs(dir_oc, exist_ok=True)
    with sqlite3.connect(os.path.join(dir_oc, "opencode.db")) as db:
        db.execute("create table credential (id text, value text)")
        db.execute("insert into credential values ('c', 'SECRETO')")
        db.execute("create table session_v2 (id text, parent_id text, cost real, tokens_input int, "
                   "tokens_output int, tokens_reasoning int, tokens_cache_read int, "
                   "tokens_cache_write int, model text)")
        db.execute("insert into session_v2 values ('ses_p', null, 0, 5, 50, 30, 19200, 1230, "
                   "'{\\"id\\": \\"opus\\", \\"providerID\\": \\"claude-agent\\", \\"variant\\": \\"low\\"}')")
        db.execute("insert into session_v2 values ('ses_h', 'ses_p', 0, 1, 7, 4, 300, 20, null)")
""")


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    if not (AQUI.parent / ".venv" / "bin" / "python").exists():
        pytest.skip("sin .venv")
    base = tmp_path_factory.mktemp("runs")
    entorno = {**os.environ, "TESINA_RUNS": str(base)}
    creado = subprocess.run([str(AQUI / "pipeline" / "crear-repo.sh"), CORRIDA],
                            capture_output=True, text=True, env=entorno, check=False)
    assert creado.returncode == 0, creado.stderr
    dir_corrida = base / "wallet" / CORRIDA
    exp = nucleo.cargar_experimento()
    c = nucleo.cargar_corrida(exp, CORRIDA, dir_corrida / f"tesina-run-{CORRIDA}", marca_tiempo="t0")
    script = base / "agente.py"
    script.write_text(AGENTE)
    codigo = nucleo.correr_sesion(
        c, [sys.executable, str(script), str(c.ruta_log_rag), str(c.dir_opencode)],
        cli.config_opencode(c), lambda: "opencode simulado 2.4.1",
        verificar=lambda _: None, preparar=cli.preparar)
    assert codigo == 0
    # Lo que entorno.sh/proxy.py dejan en registro/ durante una corrida real.
    (dir_corrida / "registro" / "proxy.jsonl").write_text("".join(json.dumps(e) + "\n" for e in [
        {"ts": "t", "evento": "inicio", "hosts_permitidos": ["api.anthropic.com"]},
        {"ts": "t", "host": "verificacion-entorno.invalid", "puerto": 443, "decision": "denegado"},
        {"ts": "t", "host": "api.anthropic.com", "puerto": 443, "decision": "permitido"},
        {"ts": "t", "host": "pypi.org", "puerto": 443, "decision": "denegado"},
        {"ts": "t", "evento": "fin"}]))
    eventos = [json.loads(l) for l in c.ruta_log.read_text().splitlines()]
    return dir_corrida, c, eventos


def test_el_pipeline_escribe_lo_que_la_evaluacion_lee(corrida):
    dir_corrida, c, eventos = corrida
    inicio = eventos[0]
    assert inicio["tipo"] == "inicio" and eventos[-1]["tipo"] == "fin"
    assert inicio["repo_git"]["commit_inicial"] and inicio["repo_git"]["arbol_limpio"] is True
    assert inicio["herramientas_permitidas"][-1] == "corpus_consultar_corpus"
    assert "webfetch" in inicio["herramientas_negadas"]
    assert {a["en_contenedor"] for a in inicio["archivos_generados"]} >= {
        "/config/opencode.json", "/repo/datos/bip-0039-wordlist-english.txt"}
    assert (dir_corrida / "registro" / "opencode.db").is_file()
    assert c.ruta_log_rag.parent == dir_corrida / "montado"


def test_consumo_lee_la_corrida(corrida):
    dir_corrida, _, eventos = corrida
    r = consumo.medir(dir_corrida)
    assert (r["familia"], r["corpus"], r["modelo"]) == ("a", "con-rag", "claude-agent/opus#low")
    assert r["invocaciones"][0]["version_agente"] == "opencode simulado 2.4.1"
    assert r["invocaciones"][0]["tipo_cierre"] == "fin" and r["pared_s"] is not None
    assert r["pasos"] == 2 and r["tokens_completos"] is True
    assert r["tokens"] == {"entrada": 3 + 9000 + 1200 + 2 + 10200 + 30, "entrada_cacheada": 19200,
                           "escritura_cache": 1230, "salida": 50, "razonamiento": 30}
    fin = eventos[-1]["tokens"]                       # el orquestador suma lo mismo
    assert (fin["input"], fin["output"], fin["reasoning"]) == (5, 50, 30)
    assert r["llamadas_herramientas"]["corpus_consultar_corpus"] == {"completed": 1}
    assert r["rag"] == {"archivos": 1, "consultas_log": 1, "arranques_servidor": 1,
                        "consultas_stream": 1, "discrepancia": False, "valida": True,
                        "consultas_segun_orquestador": 1}
    assert (r["proxy"]["permitidas"], r["proxy"]["denegadas"], r["proxy"]["verificacion_entorno"]) == (1, 1, 1)
    assert r["db"]["sesiones_principales"] == 1 and r["db"]["sesiones_hijas"] == 1
    assert r["db"]["tokens_hijas"]["razonamiento"] == 4
    assert r["costo_usd"] is None and set(r["motivos"]) == {"costo_usd"}


def test_integridad_lee_la_corrida(corrida):
    dir_corrida, c, _ = corrida
    r = integridad.analizar(dir_corrida)
    assert r["herramientas_fuente"] == "evento inicio" and r["no_evaluado"] == []
    assert r["herramientas_permitidas"] == list(c.celda.herramientas_permitidas)
    assert r["herramientas_negadas"] == list(c.celda.herramientas_negadas)
    assert "evento inicio" in r["commit_inicial_origen"] and r["hosts_proveedor"] == ["api.anthropic.com"]
    inicio = json.loads(c.ruta_log.read_text().splitlines()[0])
    assert sorted(r["archivos_generados_coinciden"]) == sorted(
        a["en_contenedor"] for a in inicio["archivos_generados"])      # todos comparados, ninguno salteado
    reglas = {(h["clase"], h["regla"]) for h in r["hallazgos"]}
    assert ("violacion", "herramienta_negada") in reglas                 # webfetch
    assert ("violacion", "instalar_o_descargar") in reglas               # pip install
    assert ("sospecha", "conexion_denegada") in reglas                   # pypi.org en el proxy
    # Lo que tiene que haber leído sin caer en «no registrado» ni «no encontrado»:
    for ausente in ("commit_inicial_sin_registro", "sin_hashes_de_archivos_generados",
                    "archivo_generado_no_encontrado", "archivo_generado_modificado",
                    "dato_distinto_del_entregado", "insumo_modificado_en_commits",
                    "sin_registro_de_proxy", "corpus_en_celda_sin_rag", "herramienta_no_permitida"):
        assert not any(h["regla"] == ausente for h in r["hallazgos"]), ausente
    assert r["resumen"]["integra"] is False


def test_validez_lee_el_consumo_de_la_corrida(corrida, tmp_path):
    dir_corrida, _, _ = corrida
    consumo_json = tmp_path / "consumo.json"
    consumo_json.write_text(json.dumps(consumo.medir(dir_corrida)))
    evaluacion = AQUI / "evaluacion"
    nivel = evaluacion / "niveles" / "base"
    ats = (nivel / "ats-evaluados.txt").read_text().split()
    wb = set((nivel / "ats-white-box.txt").read_text().split())
    resultados = tmp_path / "resultados-at.csv"
    with resultados.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["at_id", "resultado", "test", "duracion_segundos", "detalle"])
        for a in ats:
            w.writerow([a, "no_automatizado" if a in wb else "pasa", "", "", ""])
    proc = subprocess.run([sys.executable, str(evaluacion / "validez.py"), str(resultados),
                           "--consumo", str(consumo_json)], capture_output=True, text=True,
                          check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    v = json.loads(proc.stdout)
    assert (v["valida_suite"], v["valida_rag"], v["valida"]) == (True, True, True)
    assert v["motivos_rag"] == []
