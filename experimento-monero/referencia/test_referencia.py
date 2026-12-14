"""Tests de referencia/: arranque.py y desbaneador.py contra un RPC falso (sin Docker) y
el modo regtest de punta a punta (con Docker).

  .venv/bin/python -m pytest experimento-monero/referencia

Los tests con Docker se saltean si no hay daemon o faltan las imágenes
tesina/monerod:v0.18.5.4 y tesina/monero-nodo:$TAG_NODO (default nodo-01). Usan el
regtest de monerod.sh: si ya está corriendo lo reutilizan; si no, lo arrancan y al final
lo borran.
"""
import hashlib
import http.server
import ipaddress
import json
import os
import shutil
import subprocess
import sys
import threading
import time

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import arranque  # noqa: E402
import desbaneador  # noqa: E402
from rpcmonero import json_rpc  # noqa: E402

IMAGEN_MONEROD = "tesina/monerod:v0.18.5.4"
IMAGEN_NODO = "tesina/monero-nodo:" + os.environ.get("TAG_NODO", "nodo-01")


# --- RPC falso -------------------------------------------------------------------------

class CadenaFalsa:
    """Cadena de n bloques con ids deterministas y dificultad acumulada > 2^64."""

    def __init__(self, n):
        self.n = n
        self.bans = []
        self.falla = False
        self.ids = [hashlib.sha256(b"bloque %d" % h).hexdigest() for h in range(n)]
        self.llamadas = []
        self.prev_roto = set()  # alturas cuyo prev_hash no apunta al bloque anterior

    def cabecera(self, h):
        acumulada = (1 << 64) + 1000 * (h + 1)
        return {"height": h, "hash": self.ids[h], "prev_hash": "ee" * 32 if h in self.prev_roto else self.ids[h - 1] if h else "00" * 32,
                "timestamp": 1764000000 + 120 * h,
                "cumulative_difficulty": acumulada & ((1 << 64) - 1),
                "cumulative_difficulty_top64": acumulada >> 64,
                "wide_cumulative_difficulty": hex(acumulada)}

    def responder(self, metodo, p):
        self.llamadas.append(metodo)
        if self.falla:
            raise ConnectionError
        if metodo == "get_info":
            return {"height": self.n, "nettype": "mainnet", "status": "OK"}
        if metodo == "get_block_header_by_height":
            return {"block_header": self.cabecera(p["height"]), "status": "OK"}
        if metodo == "get_block_headers_range":
            a, b = p["start_height"], p["end_height"]
            assert b - a + 1 <= 1000, "el modo restringido limita a 1000"
            return {"headers": [self.cabecera(h) for h in range(a, b + 1)], "status": "OK"}
        if metodo == "get_bans":
            return {"bans": list(self.bans), "status": "OK"}
        if metodo == "set_bans":
            for b in p["bans"]:
                assert b["ban"] is False
                self.bans = [x for x in self.bans if x["host"] != b["host"]]
            return {"status": "OK"}
        raise AssertionError(metodo)


@pytest.fixture
def rpc_falso():
    estado = {}

    class Manejador(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            cadena = estado["cadena"]
            try:
                cuerpo = {"jsonrpc": "2.0", "id": "0",
                          "result": cadena.responder(pedido["method"], pedido.get("params"))}
            except ConnectionError:
                self.send_response(500)
                self.end_headers()
                return
            datos = json.dumps(cuerpo).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    estado["url"] = f"http://127.0.0.1:{srv.server_address[1]}"

    def con(cadena):
        estado["cadena"] = cadena
        return estado["url"]

    yield con
    srv.shutdown()


# --- arranque.py -----------------------------------------------------------------------

def test_arranque_4096_alturas_anteriores(rpc_falso, tmp_path, capsys):
    cadena = CadenaFalsa(6000)
    url = rpc_falso(cadena)
    salida = tmp_path / "arranque.json"
    assert arranque.main(["--rpc", url, "--atras", "1000", "--salida", str(salida)]) == 0
    texto = salida.read_text()
    a = json.loads(texto)
    assert list(a) == ["red", "id_genesis", "altura_inicial", "bloques"]
    assert a["red"] == "mainnet" and a["id_genesis"] == cadena.ids[0]
    assert a["altura_inicial"] == 5999 - 1000  # punta = height − 1
    assert [b["altura"] for b in a["bloques"]] == list(range(4999 - 4096, 4999))
    b0 = a["bloques"][0]
    assert list(b0) == ["altura", "id", "timestamp", "dificultad_acumulada"]
    assert b0["id"] == cadena.ids[903] and b0["timestamp"] == 1764000000 + 120 * 903
    assert b0["dificultad_acumulada"] == str((1 << 64) + 1000 * 904)
    assert f"sha256={hashlib.sha256(texto.encode()).hexdigest()}" in capsys.readouterr().out
    assert cadena.llamadas.count("get_block_headers_range") == 5  # 4096 de a 1000


def test_arranque_altura_inicial_fija(rpc_falso, tmp_path):
    url = rpc_falso(CadenaFalsa(5000))
    salida = tmp_path / "a.json"
    assert arranque.main(["--rpc", url, "--altura-inicial", "4096", "--salida", str(salida)]) == 0
    a = json.loads(salida.read_text())
    assert a["altura_inicial"] == 4096 and a["bloques"][0]["altura"] == 0 and len(a["bloques"]) == 4096


def test_arranque_menos_de_4096_falla_salvo_permitir_menos(rpc_falso, tmp_path, capsys):
    url = rpc_falso(CadenaFalsa(300))
    salida = tmp_path / "a.json"
    assert arranque.main(["--rpc", url, "--atras", "10", "--salida", str(salida)]) == 1
    assert "no hay 4096 alturas anteriores" in capsys.readouterr().err
    assert not salida.exists()
    assert arranque.main(["--rpc", url, "--atras", "10", "--salida", str(salida), "--permitir-menos"]) == 0
    assert "aviso" in capsys.readouterr().err
    a = json.loads(salida.read_text())
    assert a["altura_inicial"] == 289 and [b["altura"] for b in a["bloques"]] == list(range(289))


def test_arranque_altura_fuera_de_rango(rpc_falso, tmp_path, capsys):
    url = rpc_falso(CadenaFalsa(5000))
    assert arranque.main(["--rpc", url, "--altura-inicial", "5000", "--salida", str(tmp_path / "a")]) == 1
    assert "mayor que la punta" in capsys.readouterr().err


def test_arranque_detecta_cadena_que_no_enlaza(rpc_falso, tmp_path, capsys):
    cadena = CadenaFalsa(5000)
    cadena.prev_roto.add(4500)
    url = rpc_falso(cadena)
    assert arranque.main(["--rpc", url, "--atras", "10", "--salida", str(tmp_path / "a")]) == 1
    assert "no enlaza" in capsys.readouterr().err


# --- desbaneador.py --------------------------------------------------------------------

def test_coincide_ip_red_y_subred():
    redes = [ipaddress.ip_network("192.168.1.0/24"), ipaddress.ip_network("10.0.0.5")]
    assert desbaneador.coincide("192.168.1.77", redes)
    assert desbaneador.coincide("10.0.0.5", redes)
    assert desbaneador.coincide("192.168.0.0/16", redes)  # bloqueo de subred que la abarca
    assert not desbaneador.coincide("10.0.0.6", redes)
    assert not desbaneador.coincide("2001:db8::1", redes)
    assert not desbaneador.coincide("no-es-ip", redes)


def test_desbaneador_levanta_solo_las_configuradas(rpc_falso, tmp_path):
    cadena = CadenaFalsa(1)
    cadena.bans = [{"host": "192.168.1.20", "ip": 0, "seconds": 86000},
                   {"host": "203.0.113.9", "ip": 0, "seconds": 500}]
    url = rpc_falso(cadena)
    reg = tmp_path / "r.jsonl"
    d = desbaneador.Desbaneador(url, [ipaddress.ip_network("192.168.1.0/24")], str(reg))
    assert d.pasada() == ["192.168.1.20"]
    assert [b["host"] for b in cadena.bans] == ["203.0.113.9"]
    assert d.pasada() == []  # el ajeno se registra una sola vez
    cadena.falla = True
    d.pasada(); d.pasada()
    cadena.falla = False
    d.pasada()
    eventos = [json.loads(x) for x in reg.read_text().splitlines()]
    assert [(e["evento"], e.get("host")) for e in eventos] == [
        ("levantado", "192.168.1.20"), ("ajeno", "203.0.113.9"),
        ("error_rpc", None), ("rpc_ok", None)]
    assert eventos[0]["segundos_restantes"] == 86000 and eventos[0]["ts"].endswith("+00:00")


# --- regtest con Docker ----------------------------------------------------------------

def _docker_ok():
    if not shutil.which("docker"):
        return False
    try:
        for imagen in (IMAGEN_MONEROD, IMAGEN_NODO):
            subprocess.run(["docker", "image", "inspect", imagen], check=True, capture_output=True, timeout=20)
    except (subprocess.SubprocessError, OSError):
        return False
    return True


requiere_docker = pytest.mark.skipif(not _docker_ok(), reason=f"sin Docker o sin {IMAGEN_MONEROD} / {IMAGEN_NODO}")
MONEROD_SH = os.path.join(AQUI, "monerod.sh")
RPC_COMPLETO = "http://127.0.0.1:48081"
RPC_RESTRINGIDO = "http://127.0.0.1:48089"


def _sh(*args, timeout=600):
    return subprocess.run([MONEROD_SH, "--regtest", *args], check=True, capture_output=True, text=True, timeout=timeout)


@pytest.fixture(scope="module")
def regtest():
    corriendo = subprocess.run(["docker", "container", "inspect", "-f", "{{.State.Running}}", "monerod-regtest"],
                               capture_output=True, text=True).stdout.strip() == "true"
    if not corriendo:
        _sh("arrancar")
    if json_rpc(RPC_RESTRINGIDO, "get_info")["height"] < 30:
        _sh("generar", "30")
    yield
    if not corriendo:
        _sh("borrar")


def _en_nodo(*cmd, timeout=600):
    return subprocess.run(["docker", "run", "--rm", "--network", "monero-regtest", "-v", f"{AQUI}:/ref:ro",
                           IMAGEN_NODO, *cmd], capture_output=True, text=True, timeout=timeout)


@requiere_docker
def test_regtest_arranque(regtest, tmp_path):
    punta = json_rpc(RPC_RESTRINGIDO, "get_info")["height"] - 1
    salida = tmp_path / "arranque.json"
    args = [sys.executable, os.path.join(AQUI, "arranque.py"), "--rpc", RPC_RESTRINGIDO, "--salida", str(salida)]
    if punta >= 4096 + 10:
        args += ["--atras", "10"]
    else:
        args += ["--altura-inicial", str(punta), "--permitir-menos"]
    r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    a = json.loads(salida.read_text())
    assert a["red"] == "fakechain"
    assert len(a["bloques"]) == min(4096, a["altura_inicial"])
    ultimo = a["bloques"][-1]
    cab = json_rpc(RPC_RESTRINGIDO, "get_block_header_by_height", {"height": ultimo["altura"]})["block_header"]
    assert ultimo["id"] == cab["hash"] and ultimo["dificultad_acumulada"] == str(cab["cumulative_difficulty"])


@requiere_docker
def test_regtest_desbaneador_con_set_bans(regtest, tmp_path):
    reg = tmp_path / "r.jsonl"
    json_rpc(RPC_COMPLETO, "set_bans", {"bans": [{"host": "192.0.2.7", "ban": True, "seconds": 3600},
                                                  {"host": "198.51.100.9", "ban": True, "seconds": 3600}]})
    try:
        r = subprocess.run([sys.executable, os.path.join(AQUI, "desbaneador.py"), "--rpc", RPC_COMPLETO,
                            "--ip", "192.0.2.0/24", "--registro", str(reg), "--una-vez"],
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        hosts = {b["host"] for b in json_rpc(RPC_COMPLETO, "get_bans").get("bans") or []}
        assert "192.0.2.7" not in hosts and "198.51.100.9" in hosts
        eventos = {(e["evento"], e["host"]) for e in map(json.loads, reg.read_text().splitlines())}
        assert ("levantado", "192.0.2.7") in eventos and ("ajeno", "198.51.100.9") in eventos
    finally:
        json_rpc(RPC_COMPLETO, "set_bans", {"bans": [{"host": "198.51.100.9", "ban": False}]})


def _bans():
    return {b["host"]: b["seconds"] for b in json_rpc(RPC_COMPLETO, "get_bans").get("bans") or []}


# Handshake Levin (comando 1001) con un payload de almacenamiento portable vacío: el
# network_id queda en ceros, monerod responde "WRONG NETWORK AGENT CONNECTED", suma una
# falla a la IP y con más de 10 (P2P_IP_FAILS_BEFORE_BLOCK) la bloquea 24 h
# (src/p2p/net_node.inl, v0.18.5.4). Es código del harness; el agente no lo ve.
HANDSHAKE_OTRA_RED = """
import socket, struct, time
payload = struct.pack('<IIB', 0x01011101, 0x01020101, 1) + b'\\x00'
cabecera = struct.pack('<QQ?IiII', 0x0101010101012101, len(payload), True, 1001, 0, 1, 1)
for i in range(15):
    s = None
    try:
        s = socket.create_connection(('monerod-regtest', 18080), timeout=3)
        s.sendall(cabecera + payload)
        s.recv(64)
    except OSError as e:
        print(i, type(e).__name__)
    finally:
        s and s.close()
    time.sleep(0.2)
"""


@requiere_docker
def test_regtest_ban_real_y_desbaneo(regtest, tmp_path):
    """Un contenedor de la red monero-regtest hace handshakes con otro network_id hasta
    que monerod lo banea; el desbaneador de monerod.sh (contenedor en el espacio de red
    de monerod) lo levanta."""
    entorno = dict(os.environ, REGISTRO_MONEROD=str(tmp_path), IPS_DESBANEAR="10.48.80.128/25")
    subprocess.run([MONEROD_SH, "--regtest", "desbaneador", "arrancar"], env=entorno, check=True,
                   capture_output=True, timeout=60)
    reg = tmp_path / "monerod-regtest-desbaneador.jsonl"
    try:
        r = _en_nodo("python3", "-c", HANDSHAKE_OTRA_RED, timeout=180)
        assert r.returncode == 0, r.stderr
        deadline = time.time() + 20
        levantados = []
        while time.time() < deadline and not levantados:
            if reg.exists():
                levantados = [e for e in map(json.loads, reg.read_text().splitlines()) if e["evento"] == "levantado"]
            time.sleep(1)
        assert levantados, f"monerod no baneó o no se levantó; bans: {_bans()}"
        assert ipaddress.ip_address(levantados[0]["host"]) in ipaddress.ip_network("10.48.80.128/25")
        assert levantados[0]["host"] not in _bans()
    finally:
        subprocess.run([MONEROD_SH, "--regtest", "desbaneador", "parar"], env=entorno, capture_output=True, timeout=60)
    assert json.loads(reg.read_text().splitlines()[-1])["evento"] == "fin"


@requiere_docker
def test_regtest_randomx_vectores_y_pow():
    r = _en_nodo("python3", "/ref/randomx_prueba.py", "vectores")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.count(": ok") == 5


@requiere_docker
def test_regtest_pow_coincide_con_monerod(regtest):
    r = _en_nodo("python3", "/ref/randomx_prueba.py", "regtest", "--rpc", "http://monerod-regtest:18081")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "NO" not in r.stdout and r.stdout.count("pow coincide") >= 2
