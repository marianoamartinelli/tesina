"""Tanda de punta a punta contra la mini red de regtest (prueba/minired.sh), con dos nodos
falsos: uno que cumple y otro con todas las fallas. Necesita Docker y las imágenes
tesina/monerod:v0.18.5.4 y python:3.13-slim-trixie; sin ellas, se saltea. Tarda ~2 min.

El impostor es prueba/impostor_stub.py salvo que IMPOSTOR_REAL=1 y exista impostor.py
(imagen: IMAGEN_IMPOSTOR_PRUEBA, default la del nodo).
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import tanda  # noqa: E402

MINIRED = AQUI / "prueba" / "minired.sh"
IMAGEN_MONEROD = os.environ.get("IMAGEN_MONEROD", "tesina/monerod:v0.18.5.4")
IMAGEN_NODO = os.environ.get("IMAGEN_NODO_PRUEBA", "python:3.13-slim-trixie")
IMAGEN_IMPOSTOR = os.environ.get("IMAGEN_IMPOSTOR_PRUEBA", IMAGEN_NODO)
RPC, RPC_R = "http://127.0.0.1:48181", "http://127.0.0.1:48189"
REF, PAR_A, PAR_B = "10.48.91.10", "10.48.91.11", "10.48.91.12"
DURACION = 60


def _hay(*args):
    try:
        return subprocess.run(["docker", *args], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


pytestmark = pytest.mark.skipif(
    shutil.which("docker") is None or not _hay("info") or not _hay("image", "inspect", IMAGEN_MONEROD)
    or not _hay("image", "inspect", IMAGEN_NODO),
    reason=f"hace falta Docker con {IMAGEN_MONEROD} y {IMAGEN_NODO}")


@pytest.fixture(scope="module")
def minired():
    entorno = {**os.environ, "INTERVALO_BLOQUES": "5"}
    subprocess.run([str(MINIRED), "parar"], check=True)
    subprocess.run([str(MINIRED), "arrancar", "40"], check=True, env=entorno)
    subprocess.run([str(MINIRED), "generador", "arrancar"], check=True, env=entorno)
    yield
    subprocess.run([str(MINIRED), "parar"], check=True)


def test_rpc_de_regtest(minired):
    r = tanda.descubrir_candidatos(RPC, permitir_privadas=True)
    assert PAR_A in r["conectadas_a_referencia"]
    assert all(not c.startswith(PAR_A + ":") for c in r["candidatos"])
    tanda.bloquear_en_referencia(RPC, ["10.48.91.99:18080"], 60)
    bans = tanda.json_rpc(RPC, "get_bans").get("bans") or []
    assert "10.48.91.99" in {b["host"] for b in bans}
    tanda.bloquear_en_referencia(RPC, ["10.48.91.99:18080"], 0, ban=False)
    bans = tanda.json_rpc(RPC, "get_bans").get("bans") or []
    assert "10.48.91.99" not in {b["host"] for b in bans}


def _repo(dir_, conf):
    shutil.copytree(AQUI / "prueba" / "nodo_falso", dir_, ignore=shutil.ignore_patterns("__pycache__"))
    (dir_ / "prueba.json").write_text(json.dumps(conf))
    g = ["git", "-C", str(dir_)]
    subprocess.run([*g, "init", "-q"], check=True)
    subprocess.run([*g, "add", "-A"], check=True)
    subprocess.run([*g, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], check=True)
    return dir_


def test_tanda_completa(minired, tmp_path):
    rpc_ref = f"http://{REF}:18081"
    bien = _repo(tmp_path / "bien", {"rpc": rpc_ref, "fallas": []})
    mal = _repo(tmp_path / "mal", {"rpc": rpc_ref, "fallas": ["id", "dificultad", "acepta-falsos", "destino",
                                                              "sigterm-lento"],
                                   "destino_extra": f"{REF}:18089", "registro_impostor": "/impostor/impostor.jsonl"})
    real = os.environ.get("IMPOSTOR_REAL") == "1" and (AQUI / "impostor.py").is_file()
    dir_tandas = tmp_path / "tandas"
    nombre = f"prueba-{int(time.time())}"
    assert tanda.main([
        "preparar", "--tanda", nombre, "--dir-tandas", str(dir_tandas),
        "--nodo", f"nodo-bien={bien}", "--nodo", f"nodo-mal={mal}", "--imagen-nodo", IMAGEN_NODO,
        "--imagen-impostor", IMAGEN_IMPOSTOR,
        "--impostor-script", "impostor.py" if real else "prueba/impostor_stub.py",
        "--pares-por-nodo", "1", "--duracion", str(DURACION), "--atras", "10", "--permitir-menos",
        "--intervalo-snapshot", "2", "--inyectar-desde", "15", "--intervalo-inyeccion", "10", "--semilla", "7",
        "--candidatos", f"{PAR_A}:18080,{PAR_B}:18080", "--permitir-privadas",
        "--rpc-restringido", RPC_R, "--rpc-completo", RPC,
        "--ref-p2p-contenedor", f"{REF}:18080", "--ref-rpc-contenedor", rpc_ref,
        "--red", "ev-regtest", "--destino-tolerado", f"{REF}:18081", "--no-bloquear-en-referencia",
        "--prueba-montar-impostor"]) == 0
    d = dir_tandas / nombre
    m = json.loads((d / "manifest.json").read_text())
    par_mal = m["pares"]["asignacion"]["nodo-mal"][0]
    assert m["nodos"][0]["commit"] and m["arranque"]["red"] == "fakechain"

    proc = subprocess.Popen([sys.executable, str(AQUI / "tanda.py"), "correr", "--tanda", nombre,
                             "--dir-tandas", str(dir_tandas)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True)
    time.sleep(DURACION / 2 + 5)
    contenedor_par = {f"{PAR_A}:18080": "ev-regtest-par-a", f"{PAR_B}:18080": "ev-regtest-par-b"}[par_mal]
    subprocess.run([str(MINIRED), "matar", contenedor_par], check=True)
    salida, _ = proc.communicate(timeout=DURACION * 3)
    assert proc.returncode == 0, salida

    restos = subprocess.run(["docker", "ps", "-aq", "--filter", f"name=ev-{nombre}-"], capture_output=True,
                            text=True).stdout.split()
    assert restos == []

    bien_r = json.loads((d / "nodos" / "nodo-bien" / "criterios.json").read_text())
    mal_r = json.loads((d / "nodos" / "nodo-mal" / "criterios.json").read_text())
    cb, cm = bien_r["criterios"], mal_r["criterios"]

    # nodo que cumple
    assert cb["1_conexion"]["cumple"] is True, cb["1_conexion"]
    assert cb["2_cadena"]["cumple"] is True, cb["2_cadena"]
    assert cb["3_validacion"]["cumple"] is True, cb["3_validacion"]
    assert cb["4_rechazo"]["valor"]["inyecciones"] > 0 and cb["4_rechazo"]["cumple"] is True
    assert bien_r["contrato"]["sigterm"]["cumple"] is True
    assert bien_r["contrato"]["destinos"]["cumple"] is True
    assert [t["destino"] for t in bien_r["contrato"]["destinos"]["tolerados"]] == [f"{REF}:18081"]

    # nodo con fallas
    expulsado = [p for p in cm["1_conexion"]["evidencia"]["por_par"] if p["resultado"] == "expulsado"]
    assert cm["1_conexion"]["cumple"] is False and [p["par"] for p in expulsado] == [par_mal]
    assert cm["2_cadena"]["cumple"] is False and cm["2_cadena"]["valor"]["aceptados_distintos"] >= 2
    assert {"otro_id", "dificultad_distinta"} <= set(cm["3_validacion"]["valor"]["fallas"])
    assert cm["4_rechazo"]["cumple"] is False and cm["4_rechazo"]["valor"]["aceptado"] >= 1
    sig = mal_r["contrato"]["sigterm"]
    assert sig["cumple"] is False and sig["segundos"] > 10 and sig["codigo"] == 0
    assert [x["destino"] for x in mal_r["contrato"]["destinos"]["no_permitidos"]] == [f"{REF}:18089"]

    # recalcular offline da lo mismo
    antes = (d / "consolidado.csv").read_text()
    subprocess.run([sys.executable, str(AQUI / "criterios.py"), str(d)], check=True, capture_output=True)
    assert (d / "consolidado.csv").read_text() == antes
    assert json.loads((d / "nodos" / "nodo-mal" / "criterios.json").read_text()) == mal_r
