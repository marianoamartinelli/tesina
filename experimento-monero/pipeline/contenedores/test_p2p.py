"""Tests de `p2p.py` sin Docker: corre como subproceso en un puerto local y un servidor
TCP local hace de nodo de referencia (eco, o uno que corta).

    .venv/bin/python -m pytest experimento-monero/pipeline/contenedores/test_p2p.py
"""

from __future__ import annotations

import base64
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

P2P = Path(__file__).resolve().parent / "p2p.py"


def esperar(condicion, segundos=5.0):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        valor = condicion()
        if valor:
            return valor
        time.sleep(0.02)
    raise AssertionError("timeout esperando la condición")


def leer(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    return [json.loads(l) for l in ruta.read_text().splitlines() if l.strip()]


def conexiones(directorio: Path) -> list[dict]:
    return [e for e in leer(directorio / "indice.jsonl") if "conexion" in e]


def flujo(captura: list[dict], sentido: str) -> bytes:
    return b"".join(base64.b64decode(e["b64"]) for e in captura
                    if e["tipo"] == "datos" and e["sentido"] == sentido)


def servidor_local(atender):
    servidor = socket.create_server(("127.0.0.1", 0))

    def aceptar():
        while True:
            try:
                conexion, _ = servidor.accept()
            except OSError:
                return
            threading.Thread(target=atender, args=(conexion,), daemon=True).start()

    threading.Thread(target=aceptar, daemon=True).start()
    return servidor


@pytest.fixture
def eco():
    def atender(conexion):
        with conexion:
            while datos := conexion.recv(4096):
                conexion.sendall(datos.upper())
    servidor = servidor_local(atender)
    yield servidor.getsockname()[1]
    servidor.close()


def lanzar(directorio: Path, destino_puerto: int):
    entorno = dict(os.environ, DESTINO_HOST="127.0.0.1", DESTINO_PUERTO=str(destino_puerto),
                   PUERTO_ESCUCHA="0", HOST_ESCUCHA="127.0.0.1", DIR_CAPTURA=str(directorio))
    inicios = lambda: [e for e in leer(directorio / "indice.jsonl")  # noqa: E731
                       if e.get("evento") == "inicio"]
    previos = len(inicios())
    proceso = subprocess.Popen([sys.executable, str(P2P)], env=entorno,
                               stderr=subprocess.DEVNULL)
    inicio = esperar(lambda: len(inicios()) > previos and inicios()[-1])
    return proceso, int(inicio["escucha"].rsplit(":", 1)[1]), inicio


@pytest.fixture
def p2p(tmp_path, eco):
    directorio = tmp_path / "p2p"
    proceso, puerto, inicio = lanzar(directorio, eco)
    yield {"proceso": proceso, "puerto": puerto, "dir": directorio, "eco": eco,
           "inicio": inicio}
    if proceso.poll() is None:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)


def recibir(s: socket.socket, n: int) -> bytes:
    datos = b""
    while len(datos) < n:
        bloque = s.recv(4096)
        if not bloque:
            break
        datos += bloque
    return datos


def test_inicio_registra_destino(p2p):
    assert p2p["inicio"]["destino"] == f"127.0.0.1:{p2p['eco']}"


def test_reenvia_y_captura_cada_sentido(p2p):
    s = socket.create_connection(("127.0.0.1", p2p["puerto"]), timeout=5)
    mensajes = [b"\x01\x21\x01\x01\x01\x01\x01\x01", b"hola", bytes(range(256)) * 3]
    for m in mensajes:
        s.sendall(m)
        assert recibir(s, len(m)) == m.upper()
    s.shutdown(socket.SHUT_WR)
    assert s.recv(4096) == b""
    s.close()
    [c] = esperar(lambda: conexiones(p2p["dir"]))
    enviado = b"".join(mensajes)
    assert c["archivo"] == "conexion-000001.jsonl" and c["cierre"] == "cliente"
    assert (c["bytes_al_destino"], c["bytes_al_cliente"]) == (len(enviado), len(enviado))
    assert c["ts_inicio"].endswith("+00:00") and c["ts_fin"] >= c["ts_inicio"]
    captura = leer(p2p["dir"] / c["archivo"])
    assert captura[0]["tipo"] == "inicio" and captura[-1]["tipo"] == "fin"
    assert flujo(captura, "al_destino") == enviado
    assert flujo(captura, "al_cliente") == enviado.upper()
    assert all(e["n"] == len(base64.b64decode(e["b64"])) for e in captura if e["tipo"] == "datos")
    tiempos = [e["ts"] for e in captura]
    assert tiempos == sorted(tiempos)
    assert c["bloques_al_destino"] == sum(1 for e in captura if e.get("sentido") == "al_destino")


def test_cierre_del_destino(tmp_path):
    """El nodo de referencia corta después de responder: cierre = destino."""
    def atender(conexion):
        with conexion:
            conexion.recv(4096)
            conexion.sendall(b"chau")
    servidor = servidor_local(atender)
    directorio = tmp_path / "p2p"
    proceso, puerto, _ = lanzar(directorio, servidor.getsockname()[1])
    try:
        s = socket.create_connection(("127.0.0.1", puerto), timeout=5)
        s.sendall(b"hola")
        assert recibir(s, 10) == b"chau"
        s.close()
        [c] = esperar(lambda: conexiones(directorio))
        assert c["cierre"] == "destino"
    finally:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)
        servidor.close()


def test_destino_caido(tmp_path):
    libre = socket.create_server(("127.0.0.1", 0))
    puerto_libre = libre.getsockname()[1]
    libre.close()
    directorio = tmp_path / "p2p"
    proceso, puerto, _ = lanzar(directorio, puerto_libre)
    try:
        s = socket.create_connection(("127.0.0.1", puerto), timeout=5)
        assert s.recv(4096) == b""          # se cierra sin datos
        s.close()
        [c] = esperar(lambda: conexiones(directorio))
        assert c["cierre"] == "error_destino" and "Error" in c["detalle"]
        assert (c["bytes_al_destino"], c["bytes_al_cliente"]) == (0, 0)
    finally:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)


def test_apagado_cierra_conexiones_abiertas_y_numera_sin_pisar(p2p):
    abierta = socket.create_connection(("127.0.0.1", p2p["puerto"]), timeout=5)
    abierta.sendall(b"abc")
    assert recibir(abierta, 3) == b"ABC"
    otra = socket.create_connection(("127.0.0.1", p2p["puerto"]), timeout=5)
    otra.close()
    esperar(lambda: len(conexiones(p2p["dir"])) == 1)
    p2p["proceso"].send_signal(signal.SIGTERM)
    p2p["proceso"].wait(timeout=5)
    abierta.close()
    indice = leer(p2p["dir"] / "indice.jsonl")
    assert indice[0]["evento"] == "inicio" and indice[-1]["evento"] == "fin"
    por_cierre = {c["cierre"]: c for c in conexiones(p2p["dir"])}
    assert set(por_cierre) == {"cliente", "apagado"}
    assert por_cierre["apagado"]["bytes_al_destino"] == 3
    assert leer(p2p["dir"] / por_cierre["apagado"]["archivo"])[-1]["cierre"] == "apagado"

    # Un reinicio sigue la numeración y appendea al índice.
    proceso, puerto, _ = lanzar(p2p["dir"], p2p["eco"])
    try:
        socket.create_connection(("127.0.0.1", puerto), timeout=5).close()
        esperar(lambda: len(conexiones(p2p["dir"])) == 3)
        assert sorted(c["archivo"] for c in conexiones(p2p["dir"])) == [
            "conexion-000001.jsonl", "conexion-000002.jsonl", "conexion-000003.jsonl"]
    finally:
        proceso.send_signal(signal.SIGTERM)
        proceso.wait(timeout=5)
