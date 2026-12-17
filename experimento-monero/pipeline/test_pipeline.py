"""Tests del pipeline del experimento de nodo Monero, sin Docker ni modelo.

    .venv/bin/python -m pytest experimento-monero/pipeline/test_pipeline.py

Donde hace falta algo que todavía no existe, se usa un sustituto de prueba: un corpus de
dos documentos en `tmp_path` y un generador de `arranque.json` que escribe datos
inventados con la forma del contrato (`GENERADOR_FALSO`).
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
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli  # noqa: E402
import contenedor  # noqa: E402
import nucleo  # noqa: E402
import verificar  # noqa: E402

AQUI = Path(__file__).resolve().parent
PYTHON_VENV = AQUI.parent.parent / ".venv" / "bin" / "python"

# Fallas de verificar.py que se esperan mientras falten el módulo de RandomX en
# tarea-nodo.md y los temas del corpus.
PENDIENTES = {"nodo.celdas-listas", "plan.celdas-listas", "prompts.sin-marcadores",
              "corpus.temas-requeridos"}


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


# ------------------------------------------------------------- sustitutos de prueba

GENERADOR_FALSO = textwrap.dedent("""
    import argparse, json
    p = argparse.ArgumentParser()
    p.add_argument("--rpc", required=True)
    p.add_argument("--atras", type=int, required=True)
    p.add_argument("--salida", required=True)
    a = p.parse_args()
    inicial = 3500000 - a.atras
    bloques = [{"altura": h, "id": f"{h:064x}", "timestamp": 1764000000 + 120 * h,
                "dificultad_acumulada": str(1000 * h)} for h in range(inicial - 4096, inicial)]
    with open(a.salida, "w") as f:
        json.dump({"red": "mainnet", "network_id": "cd" * 16, "id_genesis": "ab" * 32,
                   "altura_inicial": inicial, "bloques": bloques}, f)
""")


def arranque_valido(ruta: Path, inicial: int = 3499000) -> Path:
    bloques = [{"altura": h, "id": f"{h:064x}", "timestamp": 1764000000 + h,
                "dificultad_acumulada": str(h)} for h in range(inicial - 4096, inicial)]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"red": "mainnet", "network_id": "cd" * 16,
                                "id_genesis": "ab" * 32,
                                "altura_inicial": inicial, "bloques": bloques}))
    return ruta


def corpus_de_prueba(directorio: Path) -> Path:
    directorio.mkdir(parents=True, exist_ok=True)
    (directorio / "levin.md").write_text(
        "# Levin\n\n## Encabezado\n\nEl encabezado de un mensaje Levin tiene una firma de "
        "8 bytes y el tamaño del cuerpo.\n")
    (directorio / "dificultad.md").write_text(
        "# Dificultad\n\n## Ventana\n\nLa dificultad se calcula sobre una ventana de "
        "bloques anteriores.\n")
    return directorio


def yaml_variante(tmp_path: Path, cambiar) -> Path:
    """Copia de experimento.yaml con las rutas absolutas y `cambiar(datos)` aplicado.
    No toca la config real."""
    datos = yaml.safe_load((AQUI / "experimento.yaml").read_text())
    absoluta = lambda r: str((AQUI / r).resolve())  # noqa: E731
    for t in datos["experimentos"].values():
        p = t["prompts"]
        p["sistema"], p["tarea"] = absoluta(p["sistema"]), absoluta(p["tarea"])
        p["regla_contexto"] = {c: absoluta(r) for c, r in p["regla_contexto"].items()}
        if t["arranque"]:
            t["arranque"]["script"] = absoluta(t["arranque"]["script"])
    datos["rag"]["corpus"] = absoluta(datos["rag"]["corpus"])
    cambiar(datos)
    ruta = tmp_path / "experimento.yaml"
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True))
    return ruta


def _corrida(exp, tmp_path, id_corrida, repo_listo=False):
    repo = tmp_path / id_corrida / f"tesina-run-{id_corrida}"
    repo.mkdir(parents=True)
    corrida = nucleo.cargar_corrida(exp, id_corrida, repo, marca_tiempo="t0", exigir_lista=False)
    if repo_listo:
        git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True,  # noqa: E731
                                        capture_output=True)
        git("init", "-q", "-b", "main")
        if corrida.celda.arranque is not None:
            arranque_valido(repo / corrida.celda.arranque.destino)
            git("add", "-A")
        git("-c", "user.name=p", "-c", "user.email=p@x", "commit", "-q", "--allow-empty",
            "-m", nucleo.MENSAJE_COMMIT_INICIAL)
    return corrida


# ------------------------------------------------------------------ celdas e ids

def test_ocho_celdas(exp):
    ids = [c.id for c in nucleo.celdas(exp)]
    assert ids == ["nodo-con-corpus-low", "nodo-con-corpus-high", "nodo-ing-inversa-low",
                   "nodo-ing-inversa-high", "plan-a-con-corpus", "plan-a-sin-corpus",
                   "plan-b-con-corpus", "plan-b-sin-corpus"]
    for c in nucleo.celdas(exp):
        assert c.rag == (c.contexto == "con-corpus") == (c.rag_config is not None)
    assert nucleo.parsear_celda(exp, "nodo-ing-inversa-low").modelo_efectivo == "claude-agent/opus#low"
    assert nucleo.parsear_celda(exp, "plan-a-sin-corpus").modelo_efectivo == "claude-agent/opus#high"
    assert nucleo.parsear_celda(exp, "plan-b-con-corpus").modelo_efectivo == "openai/gpt-6.2-sol#high"


@pytest.mark.parametrize("texto,esperado", [
    ("nodo-con-corpus-low-r1", ("nodo-con-corpus-low", 1)),
    ("plan-b-sin-corpus-r12", ("plan-b-sin-corpus", 12)),
])
def test_parsear_corrida(exp, texto, esperado):
    celda, n = nucleo.parsear_corrida(exp, texto)
    assert (celda.id, n) == esperado


@pytest.mark.parametrize("texto", [
    "nodo-con-corpus-low", "nodo-con-corpus-low-r0", "nodo-a-con-corpus-low-r1",
    "nodo-con-corpus-medium-r1", "nodo-sin-corpus-low-r1", "plan-a-ing-inversa-r1",
    "plan-a-con-corpus-high-r1", "plan-c-sin-corpus-r1", "nodo-con-corpus-low-r1x",
])
def test_parsear_corrida_invalida(exp, texto):
    with pytest.raises(ValueError):
        nucleo.parsear_corrida(exp, texto)


def test_layout_de_la_corrida(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-ing-inversa-low-r2")
    base = corrida.ruta_repo.parent
    assert corrida.dir_montado == base / "montado"
    assert corrida.dir_registro == base / "registro"
    assert corrida.dir_p2p == base / "registro" / "p2p"
    assert corrida.dir_rpc == base / "registro" / "rpc"
    assert corrida.dir_opencode == base / "opencode-datos"
    assert corrida.ruta_log == base / "registro" / "nodo-ing-inversa-low-r2-t0.jsonl"
    assert nucleo.repo_por_defecto("plan-a-sin-corpus-r1", {"TESINA_RUNS": "/x"}) == Path(
        "/x/monero/plan-a-sin-corpus-r1/tesina-run-plan-a-sin-corpus-r1")


def test_resumen_captura_solo_en_celdas_nodo(exp, tmp_path):
    nodo = _corrida(exp, tmp_path, "nodo-ing-inversa-low-r1")
    plan = _corrida(exp, tmp_path, "plan-a-sin-corpus-r1")
    assert isinstance(nucleo.resumen_p2p(nodo), dict) and isinstance(nucleo.resumen_rpc(nodo), dict)
    assert nucleo.resumen_p2p(plan) is None and nucleo.resumen_rpc(plan) is None


def test_formato_id_tiene_que_distinguir_las_celdas(tmp_path):
    def sin_esfuerzo(d):
        d["experimentos"]["nodo"]["formato_id"] = "nodo-{contexto}"
    with pytest.raises(ValueError, match="formato_id tiene que incluir"):
        nucleo.cargar_experimento(yaml_variante(tmp_path, sin_esfuerzo))


def test_red_exige_el_alias_rpc(tmp_path):
    def sin_alias_rpc(d):
        del d["red"]["nodo_referencia"]["alias_rpc"]
    with pytest.raises(ValueError, match="alias_rpc"):
        nucleo.cargar_experimento(yaml_variante(tmp_path, sin_alias_rpc))


# ------------------------------------------------------------------------ prompts

def test_sistema_compuesto_es_sistema_mas_regla(exp):
    for c in nucleo.celdas(exp):
        sistema = c.ruta_sistema.read_text("utf-8").rstrip("\n")
        regla = c.ruta_regla_contexto.read_text("utf-8").rstrip("\n")
        assert nucleo.sistema_compuesto(c) == sistema + "\n\n" + regla + "\n"
        assert (exp.rag.herramienta in nucleo.sistema_compuesto(c)) == c.rag


def test_tareas_del_contrato(exp):
    nodo = exp.tipos["nodo"].ruta_tarea.read_text()
    plan = exp.tipos["plan"].ruta_tarea.read_text()
    comando = ("python3 -m nodo --arranque RUTA --par HOST:PUERTO "
               "[--par HOST:PUERTO ...] --rpc HOST:PUERTO --salida DIR")
    assert comando in nodo and comando in plan
    assert "nodo-referencia:18080" in nodo and "nodo-referencia" not in plan
    assert "rpc-referencia:18089" in nodo and "rpc-referencia" not in plan
    assert "import randomx_native" in nodo
    assert "## 10. API RPC" in plan and "## 11. Pruebas" in plan
    assert not nucleo.PATRON_MARCADOR.search(nodo) and not nucleo.PATRON_MARCADOR.search(plan)


def _tarea_con_marcador(tmp_path):
    tarea = tmp_path / "tarea-nodo.md"
    tarea.write_text((AQUI / "prompts" / "tarea-nodo.md").read_text()
                     .replace("`randomx_native`", "`{{MODULO_RANDOMX}}`", 1))
    return tarea


def test_marcador_sin_completar_bloquea_la_celda(tmp_path):
    tarea = _tarea_con_marcador(tmp_path)
    exp = nucleo.cargar_experimento(yaml_variante(
        tmp_path, lambda d: d["experimentos"]["nodo"]["prompts"].__setitem__("tarea", str(tarea))))
    celda = nucleo.parsear_celda(exp, "nodo-ing-inversa-low")
    assert any("{{MODULO_RANDOMX}}" in f for f in nucleo.faltantes(celda))
    with pytest.raises(ValueError, match="MODULO_RANDOMX"):
        nucleo.exigir_celda_lista(celda)


# ----------------------------------------------------------- comando y config

def test_comando_opencode(exp, tmp_path):
    for id_, modelo, familia in (("nodo-con-corpus-high-r1", "claude-agent/opus#high", "a"),
                                 ("plan-b-sin-corpus-r1", "openai/gpt-6.2-sol#high", "b")):
        corrida = _corrida(exp, tmp_path, id_)
        cmd = cli.construir_comando(corrida)
        i = cmd.index("con-credenciales")
        # la familia a pasa por el calentamiento de claude-agent antes del agente
        prefijo = (["con-credenciales", "sh", "-c", contenedor.CALENTAMIENTO_CLAUDE_AGENT,
                   "calentamiento"] if familia == "a" else ["con-credenciales"])
        assert cmd[i:i + len(prefijo)] == prefijo
        assert cmd[i + len(prefijo):] == ["opencode", "run", "--standalone", "--format",
                                          "json", "--archived", "--auto", "-m", modelo]
        assert verificar._valor(cmd, "--entrypoint") == [""]
        assert cmd[i - 1] == f"tesina/monero-agente:{corrida.celda.tag_imagen}"


def test_config_opencode_con_corpus(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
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
                                   "--log", "/logs/nodo-con-corpus-low-r1-t0-rag.jsonl",
                                   "--corrida", "nodo-con-corpus-low-r1"]


def test_plan_niega_shell_en_la_config_generada(exp, tmp_path):
    for id_ in ("plan-a-con-corpus-r1", "plan-b-sin-corpus-r1"):
        corrida = _corrida(exp, tmp_path, id_)
        config = json.loads(cli.archivos_previos(corrida)[corrida.ruta_config_opencode])
        negadas = {p["action"] for p in config["agents"]["agente"]["permissions"]
                   if p["effect"] == "deny" and p["resource"] == "*"}
        assert {"shell", "execute"} <= negadas
        assert "shell" not in corrida.celda.herramientas_permitidas
    nodo = _corrida(exp, tmp_path, "nodo-ing-inversa-high-r1")
    assert "shell" not in json.dumps(cli.config_opencode(nodo))
    assert "shell" in nodo.celda.herramientas_permitidas


def test_config_opencode_sin_corpus(exp, tmp_path):
    for id_ in ("nodo-ing-inversa-high-r1", "plan-a-sin-corpus-r1"):
        config = cli.config_opencode(_corrida(exp, tmp_path, id_))
        assert "mcp" not in config and "servidor_mcp" not in json.dumps(config)


def test_archivos_previos(exp, tmp_path):
    con = _corrida(exp, tmp_path, "plan-b-con-corpus-r1")
    archivos = cli.archivos_previos(con)
    assert set(archivos) == {con.ruta_config_opencode, con.ruta_sistema_compuesto,
                             con.ruta_config_rag}
    assert archivos[con.ruta_sistema_compuesto] == nucleo.sistema_compuesto(con.celda)
    assert json.loads(archivos[con.ruta_config_rag])["corpus"] == "/corpus"
    sin = _corrida(exp, tmp_path, "plan-b-sin-corpus-r1")
    assert con.ruta_config_rag.name not in {p.name for p in cli.archivos_previos(sin)}


def test_docker_run_nodo_con_corpus(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    cmd = cli.construir_comando(corrida)
    assert cmd[:4] == ["docker", "run", "--rm", "-i"]
    assert verificar._valor(cmd, "--network") == ["red-gen-nodo-con-corpus-low-r1"]
    assert "--add-host" not in cmd and "-p" not in cmd
    env = dict(v.split("=", 1) for v in verificar._valor(cmd, "-e"))
    assert env["HTTPS_PROXY"] == env["HTTP_PROXY"] == "http://proxy:3128"
    assert env["https_proxy"] == env["http_proxy"] == "http://proxy:3128"
    assert env["NO_PROXY"] == env["no_proxy"] == "nodo-referencia,rpc-referencia,localhost,127.0.0.1"
    assert env["OPENCODE_CONFIG"] == "/config/opencode.json"
    destinos = {d: m for _, d, m in verificar._montajes(cmd)}
    assert destinos == {"/repo": "rw", "/logs": "rw", "/home/agente/.local/share/opencode": "rw",
                        "/config/opencode.json": "ro", "/config/sistema.md": "ro",
                        "/config/rag.json": "ro", "/rag": "ro", "/corpus": "ro",
                        "/run/credenciales/opencode.json": "ro"}


def test_cada_familia_solo_su_credencial(exp, tmp_path, credenciales):
    a = cli.construir_comando(_corrida(exp, tmp_path, "plan-a-sin-corpus-r1"))
    b = cli.construir_comando(_corrida(exp, tmp_path, "plan-b-sin-corpus-r1"))
    assert verificar._valor(a, "--env-file") == [str(contenedor.ARCHIVO_ENV)]
    assert verificar._valor(b, "--env-file") == []
    for cmd, familia in ((a, "a"), (b, "b")):
        montajes = {d: (o, m) for o, d, m in verificar._montajes(cmd)}
        assert montajes["/run/credenciales/opencode.json"] == (
            credenciales[familia].resolve(), "ro")
    assert not any("TOKEN" in v for v in verificar._valor(a, "-e") + verificar._valor(b, "-e"))


def test_traducir_rutas(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    assert contenedor.traducir(corrida.ruta_repo / "nodo" / "a.py", corrida) == "/repo/nodo/a.py"
    assert contenedor.traducir(exp.rag.ruta_corpus / "x.md", corrida) == "/corpus/x.md"
    assert contenedor.traducir(corrida.ruta_config_opencode, corrida) == "/config/opencode.json"
    for afuera in (corrida.ruta_log, corrida.dir_p2p / "indice.jsonl", tmp_path / "afuera.txt"):
        with pytest.raises(ValueError):
            contenedor.traducir(afuera, corrida)


# ----------------------------------------------------------- verificación previa

class _DockerFalso:
    def __init__(self, red_interna="true", proxy=None, p2p=None, rpc=None, imagen_ok=True,
                 agente_existe=False,
                 env_p2p="DESTINO_HOST=192.168.1.50\nDESTINO_PUERTO=18080\n",
                 env_rpc="DESTINO_HOST=192.168.1.50\nDESTINO_PUERTO=18089\n"):
        self.red_interna, self.imagen_ok, self.agente_existe = red_interna, imagen_ok, agente_existe
        self.proxy, self.p2p, self.rpc, self.env_p2p, self.env_rpc = (
            proxy, p2p, rpc, env_p2p, env_rpc)

    def __call__(self, argv):
        ok = lambda out="": subprocess.CompletedProcess(argv, 0, out, "")  # noqa: E731
        no = subprocess.CompletedProcess(argv, 1, "", "No such object")
        nombre = argv[-1]
        if argv[1:3] == ["network", "inspect"]:
            return ok(self.red_interna + "\n")
        if argv[1:3] == ["image", "inspect"]:
            return ok() if self.imagen_ok else no
        if argv[1:3] == ["container", "inspect"]:
            if nombre.startswith("agente-"):
                return ok() if self.agente_existe else no
            if nombre.startswith("rpc-"):
                return no if self.rpc is None else ok()
            return no if self.p2p is None else ok()
        if "{{range .Config.Env}}{{println .}}{{end}}" in argv:
            if nombre.startswith("p2p-"):
                return no if self.p2p is None else ok(self.env_p2p)
            if nombre.startswith("rpc-"):
                return no if self.rpc is None else ok(self.env_rpc)
            return ok("HOSTS_PERMITIDOS=api.anthropic.com\n")
        salida = (self.rpc if nombre.startswith("rpc-")
                  else self.p2p if nombre.startswith("p2p-") else self.proxy)
        return no if salida is None else ok(salida)


def _listo(corrida, con_p2p=True):
    red = f"red-gen-{corrida.id}"
    return dict(proxy=f"true {red}=proxy-gen-x,proxy bridge= \n",
                p2p=f"true {red}=p2p-gen-x,nodo-referencia bridge= \n" if con_p2p else None,
                rpc=f"true {red}=rpc-gen-x,rpc-referencia bridge= \n" if con_p2p else None)


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    ruta = tmp_path / ".env"
    ruta.write_text("X=1\n")
    monkeypatch.setattr(contenedor, "ARCHIVO_ENV", ruta)


def test_entorno_listo(exp, tmp_path, env_file):
    nodo = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    plan = _corrida(exp, tmp_path, "plan-b-con-corpus-r1")
    assert contenedor.problemas_entorno(nodo, _DockerFalso(**_listo(nodo))) == []
    assert contenedor.problemas_entorno(plan, _DockerFalso(**_listo(plan, con_p2p=False))) == []


def test_nodo_exige_p2p_y_rpc_y_plan_lo_prohibe(exp, tmp_path, env_file):
    nodo = _corrida(exp, tmp_path, "nodo-ing-inversa-low-r1")
    plan = _corrida(exp, tmp_path, "plan-a-sin-corpus-r1")
    sin = contenedor.problemas_entorno(nodo, _DockerFalso(**_listo(nodo, con_p2p=False)))
    assert any("no existe el contenedor p2p-gen-nodo-ing-inversa-low-r1" in p for p in sin)
    assert any("no existe el contenedor rpc-gen-nodo-ing-inversa-low-r1" in p for p in sin)
    sin_alias = contenedor.problemas_entorno(nodo, _DockerFalso(
        proxy=_listo(nodo)["proxy"], p2p=f"true red-gen-{nodo.id}=p2p-gen-x \n"))
    assert any("alias nodo-referencia" in p for p in sin_alias)
    sin_alias_rpc = contenedor.problemas_entorno(nodo, _DockerFalso(
        proxy=_listo(nodo)["proxy"], p2p=_listo(nodo)["p2p"],
        rpc=f"true red-gen-{nodo.id}=rpc-gen-x \n"))
    assert any("alias rpc-referencia" in p for p in sin_alias_rpc)
    con = contenedor.problemas_entorno(plan, _DockerFalso(**_listo(plan)))
    assert any("existe p2p-gen-plan-a-sin-corpus-r1" in p for p in con)
    assert any("existe rpc-gen-plan-a-sin-corpus-r1" in p for p in con)


def test_entorno_con_fallas(exp, tmp_path, env_file):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    docker = _DockerFalso(red_interna="false", proxy=f"true red-gen-{corrida.id}=proxy-gen-x \n",
                          p2p=_listo(corrida)["p2p"], imagen_ok=False, agente_existe=True)
    corrida.dir_opencode.mkdir()
    problemas = "\n".join(contenedor.problemas_entorno(corrida, docker))
    for texto in ("no es interna", "alias proxy", "imagen", "ya existe el contenedor agente-gen",
                  "opencode-datos"):
        assert texto in problemas
    with pytest.raises(RuntimeError):
        contenedor.verificar_entorno(corrida, docker)


def test_credencial_de_la_familia_y_env_file(exp, tmp_path, monkeypatch, credenciales):
    monkeypatch.setattr(contenedor, "ARCHIVO_ENV", tmp_path / "no-existe.env")
    b = _corrida(exp, tmp_path, "plan-b-sin-corpus-r1")
    a = _corrida(exp, tmp_path, "plan-a-sin-corpus-r1")
    listo = lambda c: _DockerFalso(**_listo(c, con_p2p=False))  # noqa: E731
    assert contenedor.problemas_entorno(b, listo(b)) == []
    assert any(".env" in p for p in contenedor.problemas_entorno(a, listo(a)))
    credenciales["b"].chmod(0o644)
    assert any("0o644" in p for p in contenedor.problemas_entorno(b, listo(b)))


def test_info_entorno(exp, tmp_path):
    nodo = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    info = contenedor.info_entorno(nodo, _DockerFalso(**_listo(nodo)))
    assert info["nodo_referencia"] == {"contenedor": "p2p-gen-nodo-con-corpus-low-r1",
                                       "alias": "nodo-referencia:18080",
                                       "destino": "192.168.1.50:18080"}
    assert info["rpc"] == {"contenedor": "rpc-gen-nodo-con-corpus-low-r1",
                           "alias": "rpc-referencia:18089",
                           "destino": "192.168.1.50:18089"}
    assert info["proxy"]["hosts_permitidos"] == "api.anthropic.com"
    plan = _corrida(exp, tmp_path, "plan-a-sin-corpus-r1")
    info_plan = contenedor.info_entorno(plan, _DockerFalso(**_listo(plan, False)))
    assert info_plan["nodo_referencia"] is None and info_plan["rpc"] is None


# ------------------------------------------------------------------ repo y arranque

def test_validar_arranque(exp, tmp_path):
    a = exp.tipos["nodo"].arranque
    ruta = arranque_valido(tmp_path / "arranque.json")
    assert nucleo.validar_arranque(ruta, a) == []
    datos = json.loads(ruta.read_text())
    for cambio, texto in ((lambda d: d.update(red="stagenet"), "red"),
                          (lambda d: d["bloques"].pop(), "4095 entradas"),
                          (lambda d: d["bloques"][7].update(altura=0), "bloques[7]"),
                          (lambda d: d["bloques"][0].update(id="AB" * 32), "bloques[0]"),
                          (lambda d: d.update(id_genesis="x"), "id_genesis"),
                          (lambda d: d.update(network_id="Monero"), "network_id"),
                          (lambda d: d.pop("red"), "exactamente")):
        copia = json.loads(json.dumps(datos))
        cambio(copia)
        ruta.write_text(json.dumps(copia))
        assert any(texto in p for p in nucleo.validar_arranque(ruta, a)), texto


def test_repo_nodo_listo_y_adulterado(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-ing-inversa-low-r1", repo_listo=True)
    assert nucleo.problemas_repo(corrida) == []
    destino = corrida.ruta_repo / "datos" / "arranque.json"
    datos = json.loads(destino.read_text())
    datos["bloques"][0]["timestamp"] += 1
    destino.write_text(json.dumps(datos))
    (corrida.ruta_repo / "AGENTS.md").write_text("x")
    problemas = "\n".join(nucleo.problemas_repo(corrida))
    assert "AGENTS.md" in problemas and "difiere del commit inicial" in problemas
    destino.unlink()
    assert any("falta datos/arranque.json" in p for p in nucleo.problemas_repo(corrida))


def test_repo_plan(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "plan-a-con-corpus-r1", repo_listo=True)
    assert nucleo.problemas_repo(corrida) == []
    (corrida.ruta_repo / "plan.md").write_text("x")
    assert any("ya existe plan.md" in p for p in nucleo.problemas_repo(corrida))
    sin_git = _corrida(exp, tmp_path, "plan-b-con-corpus-r1")
    assert any("no es un repo git" in p for p in nucleo.problemas_repo(sin_git))


# ------------------------------------------------------- base de sesiones de opencode

def _sembrar_secretos(db):
    db.execute("create table credential (id text, value text)")
    db.execute("create table account (id text, access_token text)")
    db.execute("create table kv (key text, value text)")
    db.execute("create table session_v2 (id text, parent_id text, tokens_reasoning int)")
    db.execute("insert into credential values ('c', 'SECRETO')")
    db.execute("insert into account values ('a', 'SECRETO')")
    db.executemany("insert into kv values (?, ?)",
                   [("plugin:x:chatgpt-agent-host-id", "SECRETO"), ("models", "ok")])
    db.execute("insert into session_v2 values ('s1', null, 7)")


def _base_con_secretos(ruta):
    with sqlite3.connect(ruta) as db:
        _sembrar_secretos(db)


def test_guardar_base_sin_credenciales(tmp_path):
    origen, destino = tmp_path / "opencode.db", tmp_path / "registro" / "opencode.db"
    _base_con_secretos(origen)
    resultado = nucleo.guardar_base_opencode(origen, destino)
    with sqlite3.connect(destino) as db:
        assert db.execute("select count(*) from credential").fetchone() == (0,)
        assert db.execute("select key from kv").fetchall() == [("models",)]
        assert db.execute("select tokens_reasoning from session_v2").fetchall() == [(7,)]
    assert b"SECRETO" not in destino.read_bytes()
    assert resultado["filas_borradas"] == {"credential": 1, "account": 1, "kv": 1}


def test_guardar_base_wal_con_conexion_viva(tmp_path):
    """La fuente en modo WAL con -wal/-shm dejados por una conexión viva: la copia se
    produce igual (se copian los archivos fuente y se sana la copia en un temporal)."""
    origen, destino = tmp_path / "opencode.db", tmp_path / "registro" / "opencode.db"
    db = sqlite3.connect(origen)
    assert db.execute("pragma journal_mode=wal").fetchone() == ("wal",)
    _sembrar_secretos(db)
    db.commit()
    assert (tmp_path / "opencode.db-wal").exists()
    resultado = nucleo.guardar_base_opencode(origen, destino)
    db.close()
    assert resultado["filas_borradas"] == {"credential": 1, "account": 1, "kv": 1}
    with sqlite3.connect(destino) as copia:
        assert copia.execute("select count(*) from credential").fetchone() == (0,)
        assert copia.execute("select key from kv").fetchall() == [("models",)]
    assert b"SECRETO" not in destino.read_bytes()


def test_cerrar_datos_opencode_caso_normal(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    corrida.dir_opencode.mkdir(parents=True)
    _base_con_secretos(corrida.dir_opencode / "opencode.db")
    resultado = nucleo.cerrar_datos_opencode(corrida)
    assert resultado["base"] == str(corrida.ruta_base_opencode)
    assert resultado["filas_borradas"] == {"credential": 1, "account": 1, "kv": 1}
    assert resultado["opencode_datos_borrado"] is True
    assert not corrida.dir_opencode.exists()
    assert b"SECRETO" not in corrida.ruta_base_opencode.read_bytes()


def test_cerrar_datos_opencode_sin_base(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    resultado = nucleo.cerrar_datos_opencode(corrida)
    assert resultado["base"] == f"no existe {corrida.dir_opencode / 'opencode.db'}"
    assert "filas_borradas" not in resultado
    assert resultado["opencode_datos_borrado"] is True


def test_cerrar_datos_opencode_fallo_registra_diagnostico(exp, tmp_path):
    """Una fuente ilegible/corrupta no rompe al llamador: el evento registra el error con
    el estado del directorio fuente (listado + stat/accesos)."""
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1")
    corrida.dir_opencode.mkdir(parents=True)
    (corrida.dir_opencode / "opencode.db").write_bytes(b"esto no es una base sqlite")
    resultado = nucleo.cerrar_datos_opencode(corrida)
    assert resultado["base"].startswith("error (")
    assert "no se guardó copia" in resultado["base"]
    assert "diagnóstico" in resultado["base"]
    assert "opencode.db" in resultado["base"]  # el listado del directorio fuente
    assert resultado["opencode_datos_borrado"] is True
    assert not corrida.dir_opencode.exists()
    assert not corrida.ruta_base_opencode.exists()


# ------------------------------------------------------ bucle con agente simulado

AGENTE_SIMULADO = textwrap.dedent("""
    import json, os, sqlite3, sys
    prompt = sys.stdin.read()
    log_rag, consultas, codigo, dir_oc, entregable = sys.argv[1:6]
    consultas, codigo = int(consultas), int(codigo)
    def emitir(d): print(json.dumps(d), flush=True)
    emitir({"type": "step_start", "part": {"type": "step-start"}, "largo_prompt": len(prompt)})
    if log_rag != "-":
        with open(log_rag, "a") as f:
            f.write(json.dumps({"tipo": "servidor_rag_inicio"}) + "\\n")
            f.write(json.dumps({"tipo": "consulta_rag"}) + "\\n")
    for i in range(consultas):
        estado = "error" if i == 0 else "completed"
        parte = {"type": "tool", "id": f"t{i}", "tool": "corpus_consultar_corpus",
                 "state": {"status": estado, "input": {"consulta": "levin"}}}
        emitir({"type": "tool_use", "part": parte})
        emitir({"type": "tool_use", "part": parte})          # repetido: se cuenta una vez
    print("esto no es json", flush=True)
    for n in (1, 2):
        emitir({"type": "step_finish", "part": {"type": "step-finish", "cost": 0, "tokens":
                {"input": n, "output": 10, "reasoning": 5, "cache": {"read": 100, "write": 1}}}})
    if entregable != "-":
        open(entregable, "w").write("# plan\\n")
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
    entregable = (str(corrida.ruta_repo / corrida.celda.entregable)
                  if corrida.celda.entregable else "-")
    verificados = []
    resultado = nucleo.correr_sesion(
        corrida, [sys.executable, str(script), log_rag, str(consultas), str(codigo),
                  str(corrida.dir_opencode), entregable],
        cli.config_opencode(corrida), lambda: "simulado 0.0",
        verificar=verificados.append, preparar=cli.preparar,
        info_entorno=lambda c: {"nodo_referencia": "simulado"})
    eventos = [json.loads(l) for l in corrida.ruta_log.read_text().splitlines()]
    return resultado, eventos, verificados


def test_bucle_nodo_con_corpus(exp, tmp_path, capsys):
    corrida = _corrida(exp, tmp_path, "nodo-con-corpus-low-r1", repo_listo=True)
    corrida.dir_p2p.mkdir(parents=True)
    (corrida.dir_p2p / "indice.jsonl").write_text(
        '{"evento": "inicio"}\n{"conexion": 1, "cierre": "destino"}\n'
        '{"conexion": 2, "cierre": "cliente"}\n{"conexion": 3, "cierre": "cliente"}\n')
    corrida.dir_rpc.mkdir(parents=True)
    (corrida.dir_rpc / "indice.jsonl").write_text(
        '{"evento": "inicio"}\n{"conexion": 1, "cierre": "cliente"}\n')
    codigo, eventos, verificados = _correr(corrida, tmp_path, consultas=3, codigo=0)
    assert codigo == 0 and verificados == [corrida]
    tipos = [e["tipo"] for e in eventos]
    assert tipos[0] == "inicio" and tipos[-2:] == ["datos_opencode", "fin"]
    assert "linea_cli_no_json" in tipos
    inicio = eventos[0]
    assert (inicio["tipo_experimento"], inicio["modelo"], inicio["contexto"]) == ("nodo",
                                                                      "claude-agent/opus#low",
                                                                      "con-corpus")
    assert inicio["arranque"]["altura_inicial"] == 3499000 and inicio["arranque"]["bloques"] == 4096
    assert inicio["entorno"] == {"nodo_referencia": "simulado"}
    assert inicio["repo_git"]["commit_inicial"] == inicio["repo_git"]["head"]
    generados = {a["en_contenedor"]: a["sha256"] for a in inicio["archivos_generados"]}
    assert set(generados) == {"/config/opencode.json", "/config/sistema.md", "/config/rag.json",
                              "/repo/datos/arranque.json"}
    assert generados["/repo/datos/arranque.json"] == inicio["arranque"]["sha256"]
    assert eventos[1]["payload"]["largo_prompt"] == len(nucleo.prompt_tarea(corrida.celda))
    fin = eventos[-1]
    assert (fin["consultas_rag"], fin["consultas_rag_con_error"], fin["consultas_rag_archivo"],
            fin["arranques_servidor_rag"], fin["valida"]) == (3, 1, 1, 1, True)
    assert fin["tokens"] == {"input": 3, "output": 20, "reasoning": 10,
                             "cache_read": 200, "cache_write": 2}
    assert fin["p2p"]["conexiones"] == 3
    assert fin["p2p"]["por_cierre"] == {"destino": 1, "cliente": 2}
    assert fin["rpc"]["conexiones"] == 1 and fin["rpc"]["por_cierre"] == {"cliente": 1}
    assert "entregable" not in fin
    assert not corrida.dir_opencode.exists()
    assert b"SECRETO" not in corrida.ruta_base_opencode.read_bytes()
    assert "AVISO" not in capsys.readouterr().out


def test_bucle_plan_registra_el_entregable(exp, tmp_path, capsys):
    corrida = _corrida(exp, tmp_path, "plan-b-con-corpus-r1", repo_listo=True)
    codigo, eventos, _ = _correr(corrida, tmp_path, consultas=0, codigo=0)
    fin = eventos[-1]
    assert codigo == 0 and fin["tipo"] == "fin"
    assert fin["entregable"]["existe"] and fin["entregable"]["sha256"] == nucleo.sha256_archivo(
        corrida.ruta_repo / "plan.md")
    assert fin["p2p"] is None and eventos[0]["arranque"] is None
    assert fin["valida"] is False                    # con corpus y 0 consultas en el stream
    assert "AVISO: plan-b-con-corpus-r1" in capsys.readouterr().out


def test_bucle_corte_por_codigo_no_cero(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "plan-a-sin-corpus-r1", repo_listo=True)
    codigo, eventos, _ = _correr(corrida, tmp_path, consultas=0, codigo=3)
    final = eventos[-1]
    assert codigo == 3 and final["tipo"] == "corte" and final["codigo_salida"] == 3
    assert final["consultas_rag"] is None and final["valida"] is True


def test_repo_no_listo_no_lanza_ni_crea_log(exp, tmp_path):
    corrida = _corrida(exp, tmp_path, "nodo-ing-inversa-high-r1")   # sin git ni datos
    with pytest.raises(RuntimeError):
        nucleo.correr_sesion(corrida, ["false"], {}, lambda: "x", verificar=lambda c: None,
                             info_entorno=lambda c: {})
    assert not corrida.ruta_log.exists()


# --------------------------------------------------------------- servidor MCP

def test_servidor_mcp_por_stdio(exp, tmp_path):
    pytest.importorskip("mcp")
    corpus = corpus_de_prueba(tmp_path / "corpus")
    config = tmp_path / "rag-config.json"
    config.write_text(json.dumps({"herramienta": exp.rag.herramienta,
                                  "descripcion": exp.rag.descripcion, "k": 2,
                                  "corpus": str(corpus)}))
    log = tmp_path / "rag.jsonl"
    proceso = subprocess.Popen(
        [sys.executable, str(nucleo.RUTA_RAG / "servidor_mcp.py"), "--config", str(config),
         "--log", str(log), "--corrida", "plan-a-con-corpus-r1"],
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
        assert herramientas[0]["description"] == exp.rag.descripcion
        resultado = pedir({"id": 3, "method": "tools/call", "params": {
            "name": "consultar_corpus", "arguments": {"consulta": "encabezado levin firma"}}})
        assert "levin.md" in resultado["result"]["content"][0]["text"]
    finally:
        proceso.stdin.close()
        proceso.wait(timeout=10)
    eventos = [json.loads(l) for l in log.read_text().splitlines()]
    assert [e["tipo"] for e in eventos] == ["servidor_rag_inicio", "consulta_rag",
                                           "servidor_rag_fin"]


# ------------------------------------------------------------ crear-repo.sh

def _crear(corrida, entorno):
    return subprocess.run([str(AQUI / "crear-repo.sh"), corrida], capture_output=True,
                          text=True, env=entorno)


@pytest.mark.skipif(not PYTHON_VENV.exists(), reason="sin .venv")
def test_crear_repo_plan(tmp_path, exp):
    entorno = {**os.environ, "TESINA_RUNS": str(tmp_path)}
    salida = _crear("plan-b-sin-corpus-r1", entorno)
    assert salida.returncode == 0, salida.stderr
    base = tmp_path / "monero" / "plan-b-sin-corpus-r1"
    repo = base / "tesina-run-plan-b-sin-corpus-r1"
    assert (base / "montado").is_dir() and (base / "registro").is_dir()
    assert [p.name for p in repo.iterdir()] == [".git"]
    corrida = nucleo.cargar_corrida(exp, "plan-b-sin-corpus-r1", repo, exigir_lista=False)
    assert nucleo.problemas_repo(corrida) == []
    git = nucleo.estado_git(repo)
    assert git["commit_inicial"] == git["head"] and git["commit_inicial"] in salida.stdout
    assert git["commits"] == 1 and git["arbol_limpio"]
    otra = _crear("plan-b-sin-corpus-r1", entorno)
    assert otra.returncode != 0 and "ya existe" in otra.stderr


@pytest.mark.skipif(not PYTHON_VENV.exists(), reason="sin .venv")
def test_crear_repo_nodo_con_generador_falso(tmp_path):
    generador = tmp_path / "arranque_falso.py"
    generador.write_text(GENERADOR_FALSO)

    def con_generador(d):
        d["experimentos"]["nodo"]["arranque"]["script"] = str(generador)
    ruta_yaml = yaml_variante(tmp_path, con_generador)
    entorno = {**os.environ, "TESINA_RUNS": str(tmp_path), "TESINA_EXPERIMENTO": str(ruta_yaml)}
    entorno.pop("MONERO_REF_RPC", None)
    sin_rpc = _crear("nodo-con-corpus-low-r1", entorno)
    assert sin_rpc.returncode != 0 and "MONERO_REF_RPC" in sin_rpc.stderr
    assert not (tmp_path / "monero" / "nodo-con-corpus-low-r1").exists()

    salida = _crear("nodo-con-corpus-low-r1", {**entorno, "MONERO_REF_RPC": "http://x:18089"})
    assert salida.returncode == 0, salida.stderr
    repo = tmp_path / "monero" / "nodo-con-corpus-low-r1" / "tesina-run-nodo-con-corpus-low-r1"
    arranque = repo / "datos" / "arranque.json"
    assert nucleo.sha256_archivo(arranque) in salida.stdout
    assert "arranque.altura_inicial: 3499000" in salida.stdout
    exp_variante = nucleo.cargar_experimento(ruta_yaml)
    corrida = nucleo.cargar_corrida(exp_variante, "nodo-con-corpus-low-r1", repo,
                                    exigir_lista=False)
    assert nucleo.problemas_repo(corrida) == []
    assert nucleo.estado_git(repo)["arbol_limpio"]


@pytest.mark.skipif(not PYTHON_VENV.exists(), reason="sin .venv")
def test_crear_repo_nodo_sin_generador(tmp_path):
    def sin_generador(d):
        d["experimentos"]["nodo"]["arranque"]["script"] = str(tmp_path / "no-existe.py")
    entorno = {**os.environ, "TESINA_RUNS": str(tmp_path), "MONERO_REF_RPC": "http://x:18089",
               "TESINA_EXPERIMENTO": str(yaml_variante(tmp_path, sin_generador))}
    salida = _crear("nodo-ing-inversa-high-r1", entorno)
    assert salida.returncode != 0 and "generador de arranque" in salida.stderr
    assert not (tmp_path / "monero").exists()


# ----------------------------------------------------------------- orquestar

def test_dry_run_avisa_lo_que_falta_y_la_corrida_real_se_niega(tmp_path):
    tarea = _tarea_con_marcador(tmp_path)
    variante = yaml_variante(
        tmp_path, lambda d: d["experimentos"]["nodo"]["prompts"].__setitem__("tarea", str(tarea)))
    entorno = {**os.environ, "TESINA_EXPERIMENTO": str(variante)}
    salida = subprocess.run([sys.executable, "-B", str(AQUI / "orquestar.py"),
                             "nodo-ing-inversa-low-r1", "--repo", str(tmp_path), "--dry-run"],
                            capture_output=True, text=True, env=entorno)
    assert salida.returncode == 0, salida.stderr
    assert "AVISO: la celda nodo-ing-inversa-low todavía no corre" in salida.stdout
    assert "{{MODULO_RANDOMX}}" in salida.stdout
    assert "nodo-referencia:18080 (p2p-gen-nodo-ing-inversa-low-r1" in salida.stdout
    real = subprocess.run([sys.executable, "-B", str(AQUI / "orquestar.py"),
                           "nodo-ing-inversa-low-r1", "--repo", str(tmp_path)],
                          capture_output=True, text=True, env=entorno)
    assert real.returncode != 0 and "MODULO_RANDOMX" in real.stderr


def test_dry_run_plan(exp, tmp_path):
    salida = subprocess.run([sys.executable, "-B", str(AQUI / "orquestar.py"),
                             "plan-b-sin-corpus-r1", "--repo", str(tmp_path), "--dry-run"],
                            capture_output=True, text=True)
    assert salida.returncode == 0, salida.stderr
    assert "todavía no corre" not in salida.stdout
    assert "nodo de referencia: no" in salida.stdout and "openai/gpt-6.2-sol#high" in salida.stdout
    assert '"action": "shell"' in salida.stdout


def test_celda_lista_con_marcadores_completos_y_temas(tmp_path):
    """Con el módulo de RandomX completado, temas declarados y un corpus, las celdas
    quedan listas (con un generador que exista)."""
    tarea = tmp_path / "tarea-nodo.md"
    tarea.write_text((AQUI / "prompts" / "tarea-nodo.md").read_text()
                     .replace("{{MODULO_RANDOMX}}", "randomx_x")
                     .replace("{{API_RANDOMX}}", "`randomx_x.hash(clave, entrada) -> bytes`"))
    generador = tmp_path / "gen.py"
    generador.write_text(GENERADOR_FALSO)
    corpus = corpus_de_prueba(tmp_path / "corpus")

    def completar(d):
        d["experimentos"]["nodo"]["prompts"]["tarea"] = str(tarea)
        d["experimentos"]["nodo"]["arranque"]["script"] = str(generador)
        d["rag"]["corpus"] = str(corpus)
        d["rag"]["temas_requeridos"] = {"levin": ["levin"], "dificultad": ["dificultad"]}
    exp_variante = nucleo.cargar_experimento(yaml_variante(tmp_path, completar))
    assert {c.id: nucleo.faltantes(c) for c in nucleo.celdas(exp_variante)} == {
        c.id: [] for c in nucleo.celdas(exp_variante)}


# ----------------------------------------------------------------- verificar.py

def test_verificar_solo_falla_lo_pendiente():
    """Mientras falten el módulo de RandomX y los temas del corpus, fallan sólo esos
    chequeos; cuando se completen, este test pasa igual (subconjunto)."""
    fallas = {r.nombre: r.detalle for r in verificar.chequeos() if not r.ok}
    assert set(fallas) <= PENDIENTES, fallas


def test_verificar_detecta_adulteraciones(monkeypatch):
    monkeypatch.setattr(contenedor, "NO_PROXY_BASE", "localhost")
    monkeypatch.setattr(contenedor, "FAMILIAS_CON_ENV_FILE", ("a", "b"))
    monkeypatch.setattr(cli, "comando_opencode",
                        lambda c: ["opencode", "run", "-m", c.celda.modelo_efectivo])
    fallas = {r.nombre for r in verificar.chequeos() if not r.ok}
    assert {"docker.red-interna-proxy-y-montajes",
            "opencode.comando-modelo-esfuerzo-y-config"} <= fallas


def test_verificar_detecta_plan_con_shell(monkeypatch):
    original = nucleo.celda

    def sin_negar_shell(exp, tipo, *args):
        c = original(exp, tipo, *args)
        if tipo != "plan":
            return c
        from dataclasses import replace
        return replace(c, herramientas_negadas=tuple(h for h in c.herramientas_negadas
                                                     if h != "shell"))
    monkeypatch.setattr(nucleo, "celda", sin_negar_shell)
    fallas = {r.nombre for r in verificar.chequeos() if not r.ok}
    assert "opencode.plan-sin-shell-nodo-con-shell" in fallas


@pytest.mark.parametrize("nombre,subcadena,esperado", [
    ("levin-protocol.md", "levin", True),
    ("bip-0039.mediawiki", "bip-0039.", True),
    ("eip-155.md", "eip-15", False),
])
def test_coincidencia_de_temas(nombre, subcadena, esperado):
    assert verificar._coincide(nombre, subcadena) is esperado
