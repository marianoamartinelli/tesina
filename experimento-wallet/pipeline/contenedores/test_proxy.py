"""Tests de `proxy.py` y `puente.py` sin Docker: cada uno corre como subproceso en un
puerto local y un servidor TCP local hace de destino (eco). El puerto de destino
permitido del proxy se apunta al del eco con `PUERTO_DESTINO_PERMITIDO`; en producción
queda en 443.

    .venv/bin/python -m pytest experimento-wallet/pipeline/contenedores/test_proxy.py
"""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

PROXY = Path(__file__).resolve().parent / "proxy.py"


def esperar(condicion, segundos=5.0):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        valor = condicion()
        if valor:
            return valor
        time.sleep(0.02)
    raise AssertionError("timeout esperando la condición")


def leer_log(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    return [json.loads(l) for l in ruta.read_text().splitlines() if l.strip()]


def pedidos(ruta: Path) -> list[dict]:
    return [e for e in leer_log(ruta) if "decision" in e]


@pytest.fixture
def eco():
    """Servidor TCP de destino que devuelve lo que recibe."""
    servidor = socket.create_server(("127.0.0.1", 0))
    puerto = servidor.getsockname()[1]
    corriendo = True

    def atender(conexion):
        with conexion:
            while datos := conexion.recv(4096):
                conexion.sendall(datos)

    def aceptar():
        while corriendo:
            try:
                conexion, _ = servidor.accept()
            except OSError:
                return
            threading.Thread(target=atender, args=(conexion,), daemon=True).start()

    threading.Thread(target=aceptar, daemon=True).start()
    yield puerto
    corriendo = False
    servidor.close()


@pytest.fixture
def proxy(tmp_path, eco):
    log = tmp_path / "proxy.jsonl"
    entorno = dict(os.environ,
                   HOSTS_PERMITIDOS="127.0.0.1, API.Ejemplo.test",
                   LOG_PROXY=str(log),
                   PUERTO_PROXY="0",
                   HOST_ESCUCHA="127.0.0.1",
                   PUERTO_DESTINO_PERMITIDO=str(eco))
    proceso = subprocess.Popen([sys.executable, str(PROXY)], env=entorno,
                               stderr=subprocess.PIPE, text=True)
    inicio = esperar(lambda: next((e for e in leer_log(log) if e.get("evento") == "inicio"), None))
    puerto = int(inicio["escucha"].rsplit(":", 1)[1])
    yield {"puerto": puerto, "log": log, "eco": eco, "proceso": proceso, "inicio": inicio}
    if proceso.poll() is None:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)


def enviar(puerto_proxy: int, pedido: bytes) -> tuple[socket.socket, bytes]:
    """Manda `pedido` al proxy y devuelve el socket y el encabezado de la respuesta."""
    s = socket.create_connection(("127.0.0.1", puerto_proxy), timeout=5)
    s.sendall(pedido)
    datos = b""
    while b"\r\n\r\n" not in datos:
        bloque = s.recv(4096)
        if not bloque:
            break
        datos += bloque
    return s, datos


def leer_hasta_cierre(s: socket.socket) -> bytes:
    datos = b""
    while bloque := s.recv(4096):
        datos += bloque
    return datos


def test_inicio_registra_la_allowlist(proxy):
    assert proxy["inicio"]["hosts_permitidos"] == ["127.0.0.1", "api.ejemplo.test"]
    assert proxy["inicio"]["puerto_destino_permitido"] == proxy["eco"]


def test_tunel_permitido(proxy):
    s, encabezado = enviar(proxy["puerto"],
                           f"CONNECT 127.0.0.1:{proxy['eco']} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
    assert encabezado.startswith(b"HTTP/1.1 200 ")
    s.sendall(b"hola")
    recibido = b""
    while len(recibido) < 4:
        recibido += s.recv(4096)
    assert recibido == b"hola"
    s.shutdown(socket.SHUT_WR)
    assert leer_hasta_cierre(s) == b""
    s.close()
    [e] = esperar(lambda: pedidos(proxy["log"]))
    assert e["decision"] == "permitido"
    assert (e["metodo"], e["host"], e["puerto"]) == ("CONNECT", "127.0.0.1", proxy["eco"])
    assert (e["bytes_subida"], e["bytes_bajada"]) == (4, 4)
    assert e["motivo"] is None


def test_host_denegado(proxy):
    s, encabezado = enviar(proxy["puerto"],
                           f"CONNECT otro.ejemplo.test:{proxy['eco']} HTTP/1.1\r\n\r\n".encode())
    assert encabezado.startswith(b"HTTP/1.1 403 ")
    leer_hasta_cierre(s)  # el proxy cierra la conexión
    s.close()
    [e] = esperar(lambda: pedidos(proxy["log"]))
    assert (e["decision"], e["motivo"]) == ("denegado", "host_no_permitido")
    assert (e["host"], e["puerto"]) == ("otro.ejemplo.test", proxy["eco"])
    assert (e["bytes_subida"], e["bytes_bajada"]) == (0, 0)


def test_subdominio_no_matchea(proxy):
    s, encabezado = enviar(proxy["puerto"],
                           f"CONNECT x.api.ejemplo.test:{proxy['eco']} HTTP/1.1\r\n\r\n".encode())
    assert encabezado.startswith(b"HTTP/1.1 403 ")
    s.close()
    [e] = esperar(lambda: pedidos(proxy["log"]))
    assert e["motivo"] == "host_no_permitido"


def test_puerto_denegado(proxy):
    s, encabezado = enviar(proxy["puerto"], b"CONNECT 127.0.0.1:443 HTTP/1.1\r\n\r\n")
    assert encabezado.startswith(b"HTTP/1.1 403 ")
    s.close()
    [e] = esperar(lambda: pedidos(proxy["log"]))
    assert (e["decision"], e["motivo"]) == ("denegado", "puerto_no_permitido")
    assert (e["host"], e["puerto"]) == ("127.0.0.1", 443)


def test_http_plano_denegado(proxy):
    s, encabezado = enviar(
        proxy["puerto"],
        f"GET http://127.0.0.1:{proxy['eco']}/ HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n".encode())
    assert encabezado.startswith(b"HTTP/1.1 403 ")
    s.close()
    [e] = esperar(lambda: pedidos(proxy["log"]))
    assert (e["metodo"], e["decision"], e["motivo"]) == ("GET", "denegado", "metodo_no_permitido")
    assert (e["host"], e["puerto"]) == ("127.0.0.1", proxy["eco"])


def test_pedido_malformado_denegado(proxy):
    s, encabezado = enviar(proxy["puerto"], b"basura\r\n\r\n")
    assert encabezado.startswith(b"HTTP/1.1 403 ")
    s.close()
    [e] = esperar(lambda: pedidos(proxy["log"]))
    assert (e["decision"], e["motivo"]) == ("denegado", "pedido_malformado")


def test_destino_caido_da_502_y_se_registra(tmp_path):
    # Host y puerto permitidos, pero en ese puerto no escucha nadie.
    puerto_libre = socket.create_server(("127.0.0.1", 0))
    libre = puerto_libre.getsockname()[1]
    puerto_libre.close()
    log = tmp_path / "caido.jsonl"
    entorno = dict(os.environ, HOSTS_PERMITIDOS="127.0.0.1", LOG_PROXY=str(log),
                   PUERTO_PROXY="0", HOST_ESCUCHA="127.0.0.1",
                   PUERTO_DESTINO_PERMITIDO=str(libre))
    proceso = subprocess.Popen([sys.executable, str(PROXY)], env=entorno)
    try:
        inicio = esperar(lambda: next((e for e in leer_log(log) if e.get("evento") == "inicio"), None))
        puerto = int(inicio["escucha"].rsplit(":", 1)[1])
        s, encabezado = enviar(puerto, f"CONNECT 127.0.0.1:{libre} HTTP/1.1\r\n\r\n".encode())
        assert encabezado.startswith(b"HTTP/1.1 502 ")
        s.close()
        [e] = esperar(lambda: pedidos(log))
        assert e["decision"] == "permitido"
        assert e["motivo"].startswith("error_destino")
    finally:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)


def test_log_una_linea_json_por_pedido_y_cierre_de_tuneles(proxy):
    # Un túnel queda abierto al apagar el proxy: su línea tiene que escribirse igual.
    abierto, encabezado = enviar(
        proxy["puerto"], f"CONNECT 127.0.0.1:{proxy['eco']} HTTP/1.1\r\n\r\n".encode())
    assert encabezado.startswith(b"HTTP/1.1 200 ")
    abierto.sendall(b"abc")
    assert abierto.recv(4096) == b"abc"
    for pedido in (b"CONNECT denegado.test:443 HTTP/1.1\r\n\r\n",
                   b"POST /x HTTP/1.1\r\nHost: plano.test:8080\r\n\r\n"):
        s, _ = enviar(proxy["puerto"], pedido)
        s.close()
    esperar(lambda: len(pedidos(proxy["log"])) == 2)

    proxy["proceso"].send_signal(signal.SIGTERM)
    proxy["proceso"].wait(timeout=5)
    abierto.close()

    crudas = proxy["log"].read_text().splitlines()
    entradas = [json.loads(l) for l in crudas]  # cada línea es un JSON completo
    assert entradas[0]["evento"] == "inicio" and entradas[-1]["evento"] == "fin"
    registrados = pedidos(proxy["log"])
    assert len(registrados) == 3
    for e in registrados:
        assert {"ts", "ts_fin", "cliente", "metodo", "host", "puerto", "decision",
                "motivo", "bytes_subida", "bytes_bajada"} <= e.keys()
        assert e["ts"].endswith("+00:00") and e["ts_fin"] >= e["ts"]
        assert e["cliente"] == "127.0.0.1"
    por_host = {e["host"]: e for e in registrados}
    assert por_host["127.0.0.1"]["decision"] == "permitido"
    assert (por_host["127.0.0.1"]["bytes_subida"], por_host["127.0.0.1"]["bytes_bajada"]) == (3, 3)
    assert (por_host["denegado.test"]["puerto"], por_host["denegado.test"]["motivo"]) == (443, "host_no_permitido")
    assert (por_host["plano.test"]["puerto"], por_host["plano.test"]["motivo"]) == (8080, "metodo_no_permitido")


def test_puente_reenvia_al_destino_fijo(eco):
    """`puente.py`: lo que entra por su puerto llega al destino fijo y vuelve."""
    libre = socket.create_server(("127.0.0.1", 0))
    puerto = libre.getsockname()[1]
    libre.close()
    entorno = dict(os.environ, DESTINO_HOST="127.0.0.1", DESTINO_PUERTO=str(eco),
                   PUERTO_ESCUCHA=str(puerto), HOST_ESCUCHA="127.0.0.1")
    proceso = subprocess.Popen([sys.executable, str(PROXY.with_name("puente.py"))], env=entorno)
    try:
        s = esperar(lambda: _conectar(puerto))
        s.sendall(b"eth_chainId")
        recibido = b""
        while len(recibido) < 11:
            recibido += s.recv(4096)
        assert recibido == b"eth_chainId"
        s.close()
    finally:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)


def _conectar(puerto: int):
    try:
        return socket.create_connection(("127.0.0.1", puerto), timeout=5)
    except OSError:
        return None
