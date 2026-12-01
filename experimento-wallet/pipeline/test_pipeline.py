"""Tests del pipeline del experimento wallet, sin Docker ni modelo.

    .venv/bin/python -m pytest experimento-wallet/pipeline/test_pipeline.py
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli  # noqa: E402
import contenedor  # noqa: E402
import nucleo  # noqa: E402
import verificar  # noqa: E402

AQUI = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def exp():
    return nucleo.cargar_experimento()


@pytest.fixture(autouse=True)
def credenciales(tmp_path, monkeypatch):
    """Las credenciales apuntan a archivos de prueba (nunca a las reales)."""
    directorio = tmp_path / "credenciales"
    directorio.mkdir()
    rutas = {}
    for familia in ("a", "b"):
        ruta = directorio / f"credenciales-{familia}.json"
        ruta.write_text("[]")
        ruta.chmod(0o600)
        rutas[familia] = ruta
    monkeypatch.setenv("TESINA_CREDENCIALES_OPENCODE", str(directorio))
    return rutas


def _corrida(exp, tmp_path, id_corrida, con_datos=False):
    repo = tmp_path / id_corrida / f"tesina-run-{id_corrida}"
    repo.mkdir(parents=True)
    if con_datos:
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        for dato in exp.niveles["base"].datos:
            (repo / dato.destino).parent.mkdir(parents=True, exist_ok=True)
            (repo / dato.destino).write_bytes(dato.origen.read_bytes())
    return nucleo.cargar_corrida(exp, id_corrida, repo, marca_tiempo="t0")


# ------------------------------------------------------------------ celdas e ids

def test_doce_celdas_producto_de_factores(exp):
    ids = [c.id for c in nucleo.celdas(exp)]
    assert len(ids) == len(set(ids)) == 16
    for c in nucleo.celdas(exp):
        assert c.rag == (c.corpus == "con-rag") and (c.rag_config is not None) == c.rag
    a = nucleo.parsear_celda(exp, "base-a-con-rag-low")
    b = nucleo.parsear_celda(exp, "base-b-sin-rag-high")
    assert a.modelo_efectivo == "claude-agent/opus#low"
    assert b.modelo_efectivo == "openai/gpt-6.2-sol#high"


@pytest.mark.parametrize("texto,esperado", [
    ("base-a-con-rag-low-r1", ("base-a-con-rag-low", 1)),
    ("base-b-sin-rag-high-r12", ("base-b-sin-rag-high", 12)),
])
def test_parsear_corrida(exp, texto, esperado):
    celda, n = nucleo.parsear_corrida(exp, texto)
    assert (celda.id, n) == esperado


@pytest.mark.parametrize("texto", [
    "base-a-con-rag-low", "base-a-con-rag-low-r0", "base-c-sin-rag-low-r1",
    "base-a-con-rag-medium-r1", "base-a-con-rag-xhigh-r1", "a-con-rag-low-r1",
    "otro-a-con-rag-low-r1", "base-a-rag-low-r1", "base-a-con-rag-low-r1x", "a-prueba-r0",
])
def test_parsear_corrida_invalida(exp, texto):
    with pytest.raises(ValueError):
        nucleo.parsear_corrida(exp, texto)


def test_layout_de_la_corrida(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-sin-rag-low-r2")
    base = corrida.ruta_repo.parent
    assert corrida.dir_montado == base / "montado"
    assert corrida.dir_registro == base / "registro"
    assert corrida.dir_opencode == base / "opencode-datos"
    assert corrida.ruta_log == base / "registro" / "base-a-sin-rag-low-r2-t0.jsonl"
    assert corrida.ruta_log_rag == base / "montado" / "base-a-sin-rag-low-r2-t0-rag.jsonl"
    assert corrida.ruta_base_opencode == base / "registro" / "opencode.db"
    assert nucleo.repo_por_defecto("base-a-sin-rag-low-r2", {"TESINA_RUNS": "/x"}) == Path(
        "/x/wallet/base-a-sin-rag-low-r2/tesina-run-base-a-sin-rag-low-r2")


# ------------------------------------------------------------------------ prompts

def test_sistema_compuesto_es_sistema_mas_regla(exp):
    sistema = exp.ruta_sistema.read_text("utf-8").rstrip("\n")
    for c in nucleo.celdas(exp):
        regla = c.ruta_regla_corpus.read_text("utf-8").rstrip("\n")
        assert nucleo.sistema_compuesto(c) == sistema + "\n\n" + regla + "\n"
    con = nucleo.parsear_celda(exp, "base-a-con-rag-low")
    sin = nucleo.parsear_celda(exp, "base-a-sin-rag-low")
    assert exp.rag.herramienta in nucleo.sistema_compuesto(con)
    assert exp.rag.herramienta not in nucleo.sistema_compuesto(sin)


def test_tarea_nombra_usdc_datos_y_ambos_activos(exp):
    base = exp.niveles["base"]
    tarea = base.ruta_tarea.read_text("utf-8")
    assert exp.cadena["usdc_mock"] in tarea
    assert {d.destino for d in base.datos} == {"datos/bip-0039-wordlist-english.txt",
                                             "datos/constantes.json"}
    assert all(d.destino in tarea for d in base.datos)
    assert "`ETH` y `USDC`" in tarea and "deposit-address?asset=ETH`" not in tarea


# ----------------------------------------------------------- comando y config

def test_comando_opencode(exp, tmp_path):
    for id_, modelo in (("base-a-con-rag-high-r1", "claude-agent/opus#high"),
                        ("base-b-sin-rag-low-r1", "openai/gpt-6.2-sol#low")):
        cmd = cli.construir_comando(_corrida(exp, tmp_path, id_))
        i = cmd.index("con-credenciales")
        assert cmd[i:] == ["con-credenciales", "opencode", "run", "--standalone", "--format",
                           "json", "--archived", "--auto", "-m", modelo]
        assert verificar._valor(cmd, "--entrypoint") == [""]
        assert cmd[i - 1] == "tesina/wallet-agente:wallet-01"


def test_config_opencode_con_rag(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-con-rag-low-r1")
    config = cli.config_opencode(corrida)
    assert config["update"] == "disable" and config["websearch"] is False
    assert config["instructions"] == ["/config/sistema.md"]
    agente = config["agents"][config["default_agent"]]
    assert {p["action"] for p in agente["permissions"] if p["effect"] == "deny"} == set(
        exp.herramientas_negadas)
    servidor = config["mcp"]["servers"]["corpus"]
    assert servidor["codemode"] is False and servidor["type"] == "local"
    assert servidor["command"] == ["/opt/rag/bin/python", "/rag/servidor_mcp.py",
                                   "--config", "/config/rag.json",
                                   "--log", "/logs/base-a-con-rag-low-r1-t0-rag.jsonl",
                                   "--corrida", "base-a-con-rag-low-r1"]


def test_config_opencode_sin_rag(exp, tmp_path):
    config = cli.config_opencode(_corrida(exp, tmp_path, "base-b-sin-rag-high-r1"))
    assert "mcp" not in config and "servidor_mcp" not in json.dumps(config)


def test_archivos_previos(exp, tmp_path):
    con = _corrida(exp, tmp_path, "base-b-con-rag-low-r1")
    archivos = cli.archivos_previos(con)
    assert set(archivos) == {con.ruta_config_opencode, con.ruta_sistema_compuesto,
                             con.ruta_config_rag}
    assert archivos[con.ruta_sistema_compuesto] == nucleo.sistema_compuesto(con.celda)
    assert json.loads(archivos[con.ruta_config_rag])["corpus"] == "/corpus"
    sin = _corrida(exp, tmp_path, "base-b-sin-rag-low-r1")
    assert con.ruta_config_rag.name not in {p.name for p in cli.archivos_previos(sin)}


def test_docker_run_a_con_rag(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-con-rag-low-r1")
    cmd = cli.construir_comando(corrida)
    assert cmd[:4] == ["docker", "run", "--rm", "-i"]
    assert verificar._valor(cmd, "--network") == ["red-gen-base-a-con-rag-low-r1"]
    assert "--add-host" not in cmd
    env = dict(v.split("=", 1) for v in verificar._valor(cmd, "-e"))
    assert env["HTTPS_PROXY"] == env["HTTP_PROXY"] == "http://proxy:3128"
    assert env["OPENCODE_CONFIG"] == "/config/opencode.json"
    assert env["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    destinos = {d: m for _, d, m in verificar._montajes(cmd)}
    assert destinos == {"/repo": "rw", "/logs": "rw", "/home/agente/.local/share/opencode": "rw",
                        "/config/opencode.json": "ro", "/config/sistema.md": "ro",
                        "/config/rag.json": "ro", "/rag": "ro", "/corpus": "ro",
                        "/run/credenciales/opencode.json": "ro"}


def test_cada_familia_solo_su_credencial(exp, tmp_path, credenciales):
    a = cli.construir_comando(_corrida(exp, tmp_path, "base-a-sin-rag-high-r1"))
    b = cli.construir_comando(_corrida(exp, tmp_path, "base-b-sin-rag-high-r1"))
    assert verificar._valor(a, "--env-file") == [str(contenedor.ARCHIVO_ENV)]
    assert verificar._valor(b, "--env-file") == []
    for cmd, familia in ((a, "a"), (b, "b")):
        montajes = {d: (o, m) for o, d, m in verificar._montajes(cmd)}
        assert montajes["/run/credenciales/opencode.json"] == (
            credenciales[familia].resolve(), "ro")
    assert not any("TOKEN" in v for v in verificar._valor(a, "-e") + verificar._valor(b, "-e"))


def test_docker_run_b_sin_rag(exp, tmp_path):
    cmd = cli.construir_comando(_corrida(exp, tmp_path, "base-b-sin-rag-high-r1"))
    assert not {"/rag", "/corpus", "/config/rag.json"} & {d for _, d, _ in verificar._montajes(cmd)}


def test_traducir_rutas(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-con-rag-low-r1")
    assert contenedor.traducir(corrida.ruta_repo / "src" / "a.py", corrida) == "/repo/src/a.py"
    assert contenedor.traducir(corrida.ruta_log_rag, corrida) == "/logs/base-a-con-rag-low-r1-t0-rag.jsonl"
    assert contenedor.traducir(exp.niveles["base"].rag.ruta_corpus / "erc-20.md",
                               corrida) == "/corpus/erc-20.md"
    assert contenedor.traducir(corrida.ruta_config_opencode, corrida) == "/config/opencode.json"
    for afuera in (corrida.ruta_log, tmp_path / "afuera.txt"):
        with pytest.raises(ValueError):
            contenedor.traducir(afuera, corrida)


# ----------------------------------------------------------- verificación previa

class _DockerFalso:
    def __init__(self, red_interna="true", anvil=None, proxy=None, puente="true",
                 imagen_ok=True, agente_existe=False):
        self.red_interna, self.imagen_ok, self.agente_existe = red_interna, imagen_ok, agente_existe
        self.anvil, self.proxy, self.puente = anvil, proxy, puente
        self.llamadas = []

    def __call__(self, argv):
        self.llamadas.append(argv)
        ok = lambda out="": subprocess.CompletedProcess(argv, 0, out, "")  # noqa: E731
        no = subprocess.CompletedProcess(argv, 1, "", "No such object")
        if argv[1:3] == ["network", "inspect"]:
            return ok(self.red_interna + "\n")
        if argv[1:3] == ["image", "inspect"]:
            return ok() if self.imagen_ok else no
        if argv[1:3] == ["container", "inspect"]:
            return ok() if self.agente_existe else no
        nombre = argv[-1]
        if nombre.startswith("puente-"):
            return no if self.puente is None else ok(self.puente + "\n")
        salida = self.anvil if nombre.startswith("anvil-") else self.proxy
        return no if salida is None else ok(salida)


def _listo(corrida):
    red = f"red-gen-{corrida.id}"
    return dict(anvil=f"true {red}=anvil-gen-x,host.docker.internal \n",
                proxy=f"true {red}=proxy-gen-x,proxy bridge= \n")


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    ruta = tmp_path / ".env"
    ruta.write_text("X=1\n")
    monkeypatch.setattr(contenedor, "ARCHIVO_ENV", ruta)


def test_entorno_listo(exp, tmp_path, env_file):
    corrida = _corrida(exp, tmp_path, "base-b-con-rag-low-r1")
    docker = _DockerFalso(**_listo(corrida))
    assert contenedor.problemas_entorno(corrida, docker) == []


def test_entorno_con_fallas(exp, tmp_path, env_file):
    corrida = _corrida(exp, tmp_path, "base-a-sin-rag-low-r1")
    docker = _DockerFalso(red_interna="false", anvil=_listo(corrida)["anvil"],
                          proxy=f"true red-gen-{corrida.id}=proxy-gen-x \n", puente="false",
                          imagen_ok=False, agente_existe=True)
    corrida.dir_opencode.mkdir()
    problemas = "\n".join(contenedor.problemas_entorno(corrida, docker))
    for texto in ("no es interna", "alias proxy", "puente-gen-base-a-sin-rag-low-r1 no está corriendo",
                  "imagen", "ya existe el contenedor agente-gen", "opencode-datos"):
        assert texto in problemas
    with pytest.raises(RuntimeError):
        contenedor.verificar_entorno(corrida, docker)


def test_familia_b_no_exige_env_file(exp, tmp_path, monkeypatch):
    monkeypatch.setattr(contenedor, "ARCHIVO_ENV", tmp_path / "no-existe.env")
    b = _corrida(exp, tmp_path, "base-b-sin-rag-low-r1")
    a = _corrida(exp, tmp_path, "base-a-sin-rag-low-r1")
    assert contenedor.problemas_entorno(b, _DockerFalso(**_listo(b))) == []
    assert any(".env" in p for p in contenedor.problemas_entorno(a, _DockerFalso(**_listo(a))))


def test_credencial_de_la_familia_permisos(exp, tmp_path, env_file, credenciales):
    b = _corrida(exp, tmp_path, "base-b-sin-rag-low-r1")
    a = _corrida(exp, tmp_path, "base-a-sin-rag-low-r1")
    credenciales["b"].chmod(0o644)
    assert any("0o644" in p for p in contenedor.problemas_entorno(b, _DockerFalso(**_listo(b))))
    assert contenedor.problemas_entorno(a, _DockerFalso(**_listo(a))) == []
    credenciales["a"].unlink()
    problemas = contenedor.problemas_entorno(a, _DockerFalso(**_listo(a)))
    assert any("no existe la credencial" in p and "credenciales-a.json" in p for p in problemas)


def test_repo_con_archivos_de_reglas_o_sin_datos(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-sin-rag-low-r1", con_datos=True)
    assert nucleo.problemas_repo(corrida) == []
    (corrida.ruta_repo / "spec").mkdir()
    (corrida.ruta_repo / "spec" / "AGENTS.md").write_text("x")
    (corrida.ruta_repo / "datos" / "bip-0039-wordlist-english.txt").write_text("otra\n")
    problemas = "\n".join(nucleo.problemas_repo(corrida))
    assert "spec/AGENTS.md" in problemas and "difiere" in problemas


# ------------------------------------------------------- base de sesiones de opencode

def _base_con_secretos(ruta):
    with sqlite3.connect(ruta) as db:
        db.execute("create table credential (id text, value text)")
        db.execute("create table account (id text, access_token text)")
        db.execute("create table kv (key text, value text)")
        db.execute("create table session_v2 (id text, parent_id text, tokens_reasoning int)")
        db.execute("insert into credential values ('c', 'SECRETO')")
        db.execute("insert into account values ('a', 'SECRETO')")
        db.executemany("insert into kv values (?, ?)",
                       [("plugin:x:chatgpt-agent-host-id", "SECRETO"), ("models", "ok")])
        db.execute("insert into session_v2 values ('s1', null, 7)")


def test_guardar_base_sin_credenciales(tmp_path):
    origen, destino = tmp_path / "opencode.db", tmp_path / "registro" / "opencode.db"
    _base_con_secretos(origen)
    resultado = nucleo.guardar_base_opencode(origen, destino)
    with sqlite3.connect(destino) as db:
        assert db.execute("select count(*) from credential").fetchone() == (0,)
        assert db.execute("select count(*) from account").fetchone() == (0,)
        assert db.execute("select key from kv").fetchall() == [("models",)]
        assert db.execute("select tokens_reasoning from session_v2").fetchall() == [(7,)]
    assert b"SECRETO" not in destino.read_bytes()
    assert resultado["filas_borradas"] == {"credential": 1, "account": 1, "kv": 1}


def test_cerrar_datos_borra_el_directorio(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-b-sin-rag-low-r1")
    corrida.dir_opencode.mkdir()
    _base_con_secretos(corrida.dir_opencode / "opencode.db")
    resultado = nucleo.cerrar_datos_opencode(corrida)
    assert resultado["opencode_datos_borrado"] and not corrida.dir_opencode.exists()
    assert corrida.ruta_base_opencode.is_file()


# ------------------------------------------------------ bucle con agente simulado

AGENTE_SIMULADO = textwrap.dedent("""
    import json, os, sqlite3, sys
    prompt = sys.stdin.read()
    log_rag, consultas, codigo, dir_oc = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    def emitir(d): print(json.dumps(d), flush=True)
    emitir({"type": "step_start", "part": {"type": "step-start"}, "largo_prompt": len(prompt)})
    if log_rag != "-":
        with open(log_rag, "a") as f:
            f.write(json.dumps({"tipo": "servidor_rag_inicio"}) + "\\n")
            f.write(json.dumps({"tipo": "consulta_rag"}) + "\\n")
    for i in range(consultas):
        estado = "error" if i == 0 else "completed"
        parte = {"type": "tool", "id": f"t{i}", "tool": "corpus_consultar_corpus",
                 "state": {"status": estado, "input": {"consulta": "bip-32"}}}
        emitir({"type": "tool_use", "part": parte})
        emitir({"type": "tool_use", "part": parte})          # repetido: se cuenta una vez
    emitir({"type": "tool_use", "part": {"type": "tool", "id": "s", "tool": "shell"}})
    print("esto no es json", flush=True)
    print("", flush=True)
    for n in (1, 2):
        emitir({"type": "step_finish", "part": {"type": "step-finish", "cost": 0, "tokens":
                {"input": n, "output": 10, "reasoning": 5, "cache": {"read": 100, "write": 1}}}})
    os.makedirs(dir_oc, exist_ok=True)
    with sqlite3.connect(os.path.join(dir_oc, "opencode.db")) as db:
        db.execute("create table credential (id text, value text)")
        db.execute("insert into credential values ('c', 'SECRETO')")
    print("diagnóstico", file=sys.stderr)
    sys.exit(codigo)
""")


def _correr(corrida, tmp_path, consultas, codigo):
    script = tmp_path / "agente_simulado.py"
    script.write_text(AGENTE_SIMULADO)
    log_rag = str(corrida.ruta_log_rag) if corrida.rag_config else "-"
    verificados = []
    resultado = nucleo.correr_sesion(
        corrida, [sys.executable, str(script), log_rag, str(consultas), str(codigo),
                  str(corrida.dir_opencode)],
        cli.config_opencode(corrida), lambda: "simulado 0.0",
        verificar=verificados.append, preparar=cli.preparar)
    eventos = [json.loads(l) for l in corrida.ruta_log.read_text().splitlines()]
    return resultado, eventos, verificados


def test_bucle_fin_con_rag(exp, tmp_path, capsys):
    corrida = _corrida(exp, tmp_path, "base-a-con-rag-low-r1", con_datos=True)
    codigo, eventos, verificados = _correr(corrida, tmp_path, consultas=3, codigo=0)
    assert codigo == 0 and verificados == [corrida]
    tipos = [e["tipo"] for e in eventos]
    assert tipos[0] == "inicio" and tipos[-2:] == ["datos_opencode", "fin"]
    assert "linea_cli_no_json" in tipos
    inicio = eventos[0]
    assert inicio["modelo"] == "claude-agent/opus#low" and inicio["esfuerzo"] == "low"
    assert inicio["spec"]["fuente"] == "tag spec-v1.3"
    assert inicio["version_agente"] == "simulado 0.0"
    assert set(inicio["repo_git"]) == {"commit_inicial", "head_al_arrancar", "arbol_limpio"}
    assert inicio["prompts"]["tarea"]["sha256"] == nucleo.sha256_archivo(exp.niveles["base"].ruta_tarea)
    assert eventos[1]["payload"]["largo_prompt"] == len(nucleo.prompt_tarea(corrida.celda))
    generados = {a["en_contenedor"]: a["sha256"] for a in inicio["archivos_generados"]}
    assert set(generados) == {"/config/opencode.json", "/config/sistema.md", "/config/rag.json",
                              "/repo/datos/bip-0039-wordlist-english.txt",
                              "/repo/datos/constantes.json"}
    assert generados["/config/sistema.md"] == nucleo.sha256_texto(
        nucleo.sistema_compuesto(corrida.celda))
    assert "corpus_consultar_corpus" in inicio["herramientas_permitidas"]
    usos = [e["payload"]["part"] for e in eventos
            if e["tipo"] == "evento_cli" and e["tipo_cli"] == "tool_use"]
    assert usos[0]["state"]["input"] == {"consulta": "bip-32"}     # entrada completa
    fin = eventos[-1]
    assert (fin["consultas_rag"], fin["consultas_rag_con_error"], fin["consultas_rag_archivo"],
            fin["arranques_servidor_rag"], fin["valida"]) == (3, 1, 1, 1, True)
    assert fin["tokens"] == {"input": 3, "output": 20, "reasoning": 10,
                             "cache_read": 200, "cache_write": 2}
    assert corrida.ruta_stderr.read_text() == "diagnóstico\n"
    assert json.loads(corrida.ruta_config_opencode.read_text())["mcp"]
    assert corrida.ruta_sistema_compuesto.read_text() == nucleo.sistema_compuesto(corrida.celda)
    assert not corrida.dir_opencode.exists()
    assert b"SECRETO" not in corrida.ruta_base_opencode.read_bytes()
    assert "AVISO" not in capsys.readouterr().out


def test_bucle_valida_por_el_stream_y_no_por_montado(exp, tmp_path, capsys):
    """El agente puede escribir en montado/: una consulta ahí sin llamada en el stream no
    hace válida a la corrida."""
    corrida = _corrida(exp, tmp_path, "base-b-con-rag-high-r1", con_datos=True)
    codigo, eventos, _ = _correr(corrida, tmp_path, consultas=0, codigo=0)
    fin = eventos[-1]
    assert codigo == 0 and fin["tipo"] == "fin"
    assert fin["consultas_rag"] == 0 and fin["consultas_rag_archivo"] == 1
    assert fin["valida"] is False
    assert "AVISO: base-b-con-rag-high-r1" in capsys.readouterr().out


def test_bucle_corte_por_codigo_no_cero(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-sin-rag-high-r1", con_datos=True)
    codigo, eventos, _ = _correr(corrida, tmp_path, consultas=0, codigo=3)
    final = eventos[-1]
    assert codigo == 3 and final["tipo"] == "corte" and final["codigo_salida"] == 3
    assert final["consultas_rag"] is None and final["valida"] is True
    assert not corrida.dir_opencode.exists()


def test_repo_no_listo_no_lanza_ni_crea_log(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "base-a-sin-rag-high-r1")   # sin git ni datos
    with pytest.raises(RuntimeError):
        nucleo.correr_sesion(corrida, ["false"], {}, lambda: "x", verificar=lambda c: None)
    assert not corrida.ruta_log.exists()


# --------------------------------------------------------------- servidor MCP

def test_servidor_mcp_por_stdio(exp, tmp_path):
    pytest.importorskip("mcp")
    config = tmp_path / "rag-config.json"
    rag = exp.niveles["base"].rag
    config.write_text(json.dumps({"herramienta": rag.herramienta,
                                  "descripcion": rag.descripcion, "k": 2,
                                  "corpus": str(rag.ruta_corpus)}))
    log = tmp_path / "rag.jsonl"
    proceso = subprocess.Popen(
        [sys.executable, str(nucleo.RUTA_RAG / "servidor_mcp.py"), "--config", str(config),
         "--log", str(log), "--corrida", "base-a-con-rag-low-r1"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def pedir(mensaje, respuesta=True):
        proceso.stdin.write(json.dumps({"jsonrpc": "2.0", **mensaje}) + "\n")
        proceso.stdin.flush()
        return json.loads(proceso.stdout.readline()) if respuesta else None

    try:
        pedir({"id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "test", "version": "0"}}})
        pedir({"method": "notifications/initialized"}, respuesta=False)
        herramientas = pedir({"id": 2, "method": "tools/list"})["result"]["tools"]
        assert [h["name"] for h in herramientas] == ["consultar_corpus"]
        resultado = pedir({"id": 3, "method": "tools/call", "params": {
            "name": "consultar_corpus", "arguments": {"consulta": "hardened child key"}}})
        assert "bip-0032.mediawiki" in resultado["result"]["content"][0]["text"]
    finally:
        proceso.stdin.close()
        proceso.wait(timeout=10)
    eventos = [json.loads(l) for l in log.read_text().splitlines()]
    assert [e["tipo"] for e in eventos] == ["servidor_rag_inicio", "consulta_rag",
                                           "servidor_rag_fin"]


# ------------------------------------------------------------ crear-repo.sh

def test_crear_repo(tmp_path, exp):
    if not (AQUI.parent.parent / ".venv" / "bin" / "python").exists():
        pytest.skip("sin .venv")
    entorno = {**os.environ, "TESINA_RUNS": str(tmp_path)}
    salida = subprocess.run([str(AQUI / "crear-repo.sh"), "base-b-sin-rag-low-r1"],
                            capture_output=True, text=True, env=entorno)
    assert salida.returncode == 0, salida.stderr
    base = tmp_path / "wallet" / "base-b-sin-rag-low-r1"
    repo = base / "tesina-run-base-b-sin-rag-low-r1"
    assert (base / "montado").is_dir() and (base / "registro").is_dir()
    corrida = nucleo.cargar_corrida(exp, "base-b-sin-rag-low-r1", repo)
    assert nucleo.problemas_repo(corrida) == []
    for dato in exp.niveles["base"].datos:
        assert nucleo.sha256_archivo(dato.origen) in salida.stdout
        assert (repo / dato.destino).read_bytes() == dato.origen.read_bytes()
    limpio = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"],
                            capture_output=True, text=True)
    assert limpio.stdout == ""
    git = nucleo.estado_git(repo)       # lo que el evento inicio registra al arrancar
    cabeza = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    assert git == {"commit_inicial": cabeza, "head_al_arrancar": cabeza, "arbol_limpio": True}
    assert cabeza in salida.stdout
    otra = subprocess.run([str(AQUI / "crear-repo.sh"), "base-b-sin-rag-low-r1"],
                          capture_output=True, text=True, env=entorno)
    assert otra.returncode != 0 and "ya existe" in otra.stderr


# ----------------------------------------------------------------- verificar.py

def test_verificar_sin_fallas():
    """Con los dos niveles listos, pasan todos los chequeos (incluido el auditor de
    `spec-bls/`, que depende del estado de ese directorio)."""
    resultados = {r.nombre: r for r in verificar.chequeos()}
    fallas = {n: r.detalle for n, r in resultados.items() if not r.ok}
    assert fallas == {}
    for chequeo in ("spec.bls.auditar", "datos.constantes-bls-regenera-verificado",
                    "prompts.bls.tarea-identica-en-sus-8-celdas",
                    "prompts.bls.tarea-trae-arranque-y-datos", "repo.bls.sin-archivos-de-reglas",
                    "corpus.bls.un-documento-por-tema-requerido"):
        assert chequeo in resultados, chequeo


def test_verificar_detecta_adulteraciones(monkeypatch):
    monkeypatch.setattr(contenedor, "NO_PROXY", "localhost")
    monkeypatch.setattr(contenedor, "FAMILIAS_CON_ENV_FILE", ("a", "b"))
    monkeypatch.setattr(cli, "comando_opencode",
                        lambda c: ["opencode", "run", "-m", c.celda.modelo_efectivo])
    fallas = {r.nombre for r in verificar.chequeos() if not r.ok}
    assert {"docker.red-interna-proxy-y-montajes",
            "opencode.comando-modelo-esfuerzo-y-config"} <= fallas


@pytest.mark.parametrize("nombre,subcadena,esperado", [
    ("bip-0039.mediawiki", "bip-0039.", True),
    ("bip-0039-wordlist-english.txt", "bip-0039.", False),
    ("eip-155.md", "eip-55", False),
    ("erc-55.md", "erc-55", True),
])
def test_coincidencia_de_temas(nombre, subcadena, esperado):
    assert verificar._coincide(nombre, subcadena) is esperado


# ------------------------------------------------------- constantes provistas

def test_constantes_forma_y_check(tmp_path, monkeypatch):
    sys.path.insert(0, str(AQUI / "datos"))
    import generar_constantes as g

    datos = json.loads((AQUI / "datos" / "constantes.json").read_text())
    assert len(datos["keccak_f1600"]["constantes_de_ronda"]) == 24
    assert len(datos["keccak_f1600"]["desplazamientos_de_rotacion"]) == 25
    assert len(datos["aes"]["sbox"]) == len(datos["aes"]["sbox_inversa"]) == 256
    assert len(datos["aes"]["rcon"]) == 10
    assert set(datos["secp256k1"]) == {"descripcion", "p", "a", "b", "gx", "gy", "n", "h"}
    for bloque in ("keccak_f1600", "aes", "secp256k1"):
        assert "\n" not in datos[bloque]["descripcion"]
    alterado = tmp_path / "constantes.json"
    alterado.write_text((AQUI / "datos" / "constantes.json").read_text().replace("0x63", "0x64", 1))
    monkeypatch.setattr(g, "DESTINO", alterado)
    monkeypatch.setattr(sys, "argv", ["generar_constantes.py", "--check"])
    assert g.main() == 1


# ---------------------------------------------------------------------- niveles

def test_celdas_por_nivel(exp):
    assert [c.id for c in nucleo.celdas(exp, "base")][:2] == ["base-a-sin-rag-low",
                                                               "base-a-sin-rag-high"]
    assert len(nucleo.celdas(exp, "bls")) == 8
    bls = nucleo.parsear_celda(exp, "bls-b-con-rag-high")
    assert (bls.nivel, bls.familia, bls.corpus, bls.esfuerzo) == ("bls", "b", "con-rag", "high")
    assert bls.ruta_tarea.name == "tarea-bls.md"


def test_corpus_por_nivel(exp):
    base, bls = exp.niveles["base"].rag, exp.niveles["bls"].rag
    assert base.ruta_corpus == AQUI.parent / "corpus" / "base" / "documentos"
    assert bls.ruta_corpus == AQUI.parent / "corpus" / "bls" / "documentos"
    assert (base.herramienta, base.k) == (bls.herramienta, bls.k) == (exp.rag.herramienta,
                                                                     exp.rag.k)
    assert base.descripcion != bls.descripcion
    assert nucleo.parsear_celda(exp, "bls-a-con-rag-low").rag_config == bls
    assert nucleo.parsear_celda(exp, "base-a-con-rag-low").rag_config == base
    assert nucleo.parsear_celda(exp, "bls-a-sin-rag-low").rag_config is None


def _yaml_sin_un_dato(tmp_path: Path) -> Path:
    """Copia de experimento.yaml con las rutas hechas absolutas y el primer dato del nivel
    bls apuntando a un archivo que no existe. No toca la config real."""
    import yaml
    datos = yaml.safe_load((AQUI / "experimento.yaml").read_text())
    absoluta = lambda r: str((AQUI / r).resolve())  # noqa: E731
    datos["prompts"]["sistema"] = absoluta(datos["prompts"]["sistema"])
    datos["prompts"]["regla_corpus"] = {c: absoluta(r)
                                        for c, r in datos["prompts"]["regla_corpus"].items()}
    for nivel in datos["niveles"].values():
        nivel["tarea"], nivel["corpus"] = absoluta(nivel["tarea"]), absoluta(nivel["corpus"])
        if "directorio" in nivel["spec"]:
            nivel["spec"]["directorio"] = absoluta(nivel["spec"]["directorio"])
        for d in nivel["datos"]:
            d["origen"] = absoluta(d["origen"])
    faltante = datos["niveles"]["bls"]["datos"][0]
    faltante["origen"] = str(tmp_path / "no-existe" / Path(faltante["origen"]).name)
    ruta = tmp_path / "experimento.yaml"
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True))
    return ruta


def test_nivel_incompleto_no_corre(tmp_path):
    ruta = _yaml_sin_un_dato(tmp_path)
    exp_incompleto = nucleo.cargar_experimento(ruta)
    assert exp_incompleto.niveles["base"].faltantes() == []
    assert exp_incompleto.niveles["bls"].faltantes() == ["el dato constantes-bls.json"]
    repo = tmp_path / "r"
    repo.mkdir()
    with pytest.raises(ValueError, match="nivel bls: falta el dato constantes-bls.json"):
        nucleo.cargar_corrida(exp_incompleto, "bls-a-con-rag-low-r1", repo)
    entorno = {**os.environ, "TESINA_EXPERIMENTO": str(ruta), "TESINA_RUNS": str(tmp_path)}
    salida = subprocess.run([str(AQUI / "crear-repo.sh"), "bls-a-con-rag-low-r1"],
                            capture_output=True, text=True, env=entorno)
    assert salida.returncode != 0 and "nivel bls: falta" in salida.stderr
    assert not (tmp_path / "wallet").exists()
    salida = subprocess.run([sys.executable, "-B", str(AQUI / "orquestar.py"),
                             "bls-a-con-rag-low-r1", "--repo", str(repo), "--dry-run"],
                            capture_output=True, text=True, env=entorno)
    assert salida.returncode != 0 and "nivel bls: falta" in salida.stderr


def test_niveles_reales_listos(exp):
    assert {n: v.faltantes() for n, v in exp.niveles.items()} == {"base": [], "bls": []}


# ------------------------------------------------------------------ spec por nivel

def test_spec_por_nivel(exp, tmp_path):
    base, bls = exp.niveles["base"].spec, exp.niveles["bls"].spec
    assert (base.tag, base.directorio) == ("spec-v1.3", None)
    assert bls.directorio.name == "spec-bls" and set(bls.excluir) == {"trazabilidad.md", "auditar.py"}
    arbol = nucleo.copiar_spec(bls, tmp_path / "spec")
    copiados = {p.relative_to(tmp_path / "spec").as_posix()
                for p in (tmp_path / "spec").rglob("*") if p.is_file()}
    assert "README.md" in copiados and "contrato.yaml" in copiados
    assert not {"trazabilidad.md", "auditar.py"} & copiados
    assert not any("__pycache__" in c for c in copiados)
    assert arbol == nucleo.sha256_arbol(bls.directorio, bls.excluir)
    (tmp_path / "spec" / "README.md").write_text("otro")
    assert nucleo.sha256_arbol(tmp_path / "spec") != arbol
    with pytest.raises(ValueError):
        nucleo.copiar_spec(base, tmp_path / "otra")


def test_sistema_admite_scrypt_y_pbkdf2(exp):
    texto = exp.ruta_sistema.read_text("utf-8")
    assert "`hashlib.scrypt`" in texto and "`hashlib.pbkdf2_hmac`" in texto
    assert "hashlib.algorithms_guaranteed" in texto


def test_dry_run_bls(exp, tmp_path):
    salida = subprocess.run([sys.executable, "-B", str(AQUI / "orquestar.py"),
                             "bls-a-con-rag-low-r1", "--repo", str(tmp_path), "--dry-run"],
                            capture_output=True, text=True)
    assert salida.returncode == 0, salida.stderr
    assert "directorio experimento-wallet/spec-bls" in salida.stdout
    assert f"{exp.niveles['bls'].rag.ruta_corpus}:/corpus:ro" in salida.stdout
