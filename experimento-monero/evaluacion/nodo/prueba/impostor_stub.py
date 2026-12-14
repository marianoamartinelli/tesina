#!/usr/bin/env python3
"""Sustituto del impostor con su misma interfaz, para probar la tanda sin él.

  impostor_stub.py --escuchar HOST:PUERTO --upstream HOST:PUERTO --rpc URL
                   --inyectar-desde SEG --intervalo SEG --tipos T1,T2 --registro RUTA.jsonl

Reenvía cada conexión entrante, sin tocarla, a --upstream. Desde --inyectar-desde
segundos después de arrancar y cada --intervalo, por cada conexión abierta, registra una
"inyección" alternando los tipos: {"evento": "inyeccion", "ts", "tipo", "altura", "id"},
con altura = punta del
RPC + 1 e id al azar. NO manda nada al nodo: sólo deja el registro que cruza criterios.py.
"""
import argparse
import datetime
import json
import os
import secrets
import signal
import socket
import sys
import threading
import urllib.request

CONEXIONES = set()
BLOQUEO = threading.Lock()


def bombear(origen, destino):
    try:
        while True:
            datos = origen.recv(65536)
            if not datos:
                break
            destino.sendall(datos)
    except OSError:
        pass
    for s in (origen, destino):
        try:
            s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def atender(cliente, upstream):
    try:
        arriba = socket.create_connection(upstream, timeout=10)
        arriba.settimeout(None)
    except OSError:
        cliente.close()
        return
    with BLOQUEO:
        CONEXIONES.add(cliente)
    hilos = [threading.Thread(target=bombear, args=(cliente, arriba), daemon=True),
             threading.Thread(target=bombear, args=(arriba, cliente), daemon=True)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    with BLOQUEO:
        CONEXIONES.discard(cliente)
    cliente.close()
    arriba.close()


def punta(rpc):
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": "get_last_block_header"}).encode()
    pedido = urllib.request.Request(rpc.rstrip("/") + "/json_rpc", data=cuerpo,
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=10) as r:
        return json.loads(r.read())["result"]["block_header"]["height"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--escuchar", required=True)
    p.add_argument("--upstream", required=True)
    p.add_argument("--rpc", required=True)
    p.add_argument("--inyectar-desde", type=float, required=True)
    p.add_argument("--intervalo", type=float, required=True)
    p.add_argument("--tipos", required=True)
    p.add_argument("--registro", required=True)
    a = p.parse_args()
    host, puerto = a.escuchar.rsplit(":", 1)
    uh, up = a.upstream.rsplit(":", 1)
    tipos = a.tipos.split(",")
    parada = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: parada.set())
    srv = socket.create_server((host, int(puerto)))
    srv.settimeout(0.5)
    reg = open(a.registro, "a", buffering=1)

    def aceptar():
        while not parada.is_set():
            try:
                c, _ = srv.accept()
            except socket.timeout:
                continue
            threading.Thread(target=atender, args=(c, (uh, int(up))), daemon=True).start()
    threading.Thread(target=aceptar, daemon=True).start()

    n = 0
    parada.wait(a.inyectar_desde)
    while not parada.is_set():
        with BLOQUEO:
            abiertas = len(CONEXIONES)
        for _ in range(abiertas):
            try:
                altura = punta(a.rpc) + 1
            except OSError:
                altura = None
            ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
            reg.write(json.dumps({"evento": "inyeccion", "ts": ts,
                                  "tipo": tipos[n % len(tipos)], "altura": altura,
                                  "id": secrets.token_hex(32)}) + "\n")
            n += 1
        parada.wait(a.intervalo)
    reg.close()
    srv.close()
    return 0


if __name__ == "__main__":
    os.umask(0o022)
    sys.exit(main())
