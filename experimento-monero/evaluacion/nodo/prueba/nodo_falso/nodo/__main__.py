"""Nodo falso: cumple el contrato de experimento-monero/README.md sólo en la superficie,
para ejercitar la tanda de evaluación de punta a punta en regtest. NO es un nodo de Monero.

    python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par ...] --salida DIR

- Con cada par abre TCP y hace el handshake de Levin (1001), responde timed sync (1002)
  y support flags (1007) e ignora el resto; si el par corta, reintenta a los 3 s.
- `bloques.jsonl` y `estado.json` salen del RPC de un monerod (no de los pares): la URL
  está en `prueba.json`, en la raíz del repo. Esa conexión al RPC es un destino fuera de
  `--par`; la tanda de prueba la declara tolerada.
- `prueba.json` también trae `fallas`, para probar que los criterios las detectan:
    id              la línea de altura_inicial+1 lleva un id que no es el de referencia
    dificultad      la línea de altura_inicial+2 lleva la dificultad de referencia + 1
    acepta-falsos   marca aceptado cada bloque del registro del impostor (montado en
                    `registro_impostor`)
    destino         abre una conexión TCP a `destino_extra`
    sigterm-lento   tarda 15 s en salir después de SIGTERM
"""

import argparse
import json
import os
import random
import signal
import socket
import struct
import sys
import threading
import time
import urllib.request
from pathlib import Path

FIRMA = 0x0101010101012101
ENC = struct.Struct("<QQ?IiII")
# NETWORK_ID de la red principal (cryptonote_config.h); regtest (fakechain) usa el mismo.
NETWORK_ID = bytes([0x12, 0x30, 0xF1, 0x71, 0x61, 0x04, 0x41, 0x61,
                    0x17, 0x31, 0x00, 0x82, 0x16, 0xA1, 0xA1, 0x10])
PARADA = threading.Event()
BLOQUEO = threading.Lock()
PARES = {}


# --- portable storage, sólo escritura --------------------------------------------------

def _varint(n):
    if n < 1 << 6:
        return bytes([n << 2])
    if n < 1 << 14:
        return struct.pack("<H", (n << 2) | 1)
    if n < 1 << 30:
        return struct.pack("<I", (n << 2) | 2)
    return struct.pack("<Q", (n << 2) | 3)


def _valor(v):
    tipo, x = v
    if tipo == "u64":
        return b"\x05" + struct.pack("<Q", x)
    if tipo == "u32":
        return b"\x06" + struct.pack("<I", x)
    if tipo == "u16":
        return b"\x07" + struct.pack("<H", x)
    if tipo == "u8":
        return b"\x08" + struct.pack("<B", x)
    if tipo == "str":
        return b"\x0a" + _varint(len(x)) + x
    if tipo == "obj":
        return b"\x0c" + _seccion(x)
    raise ValueError(tipo)


def _seccion(d):
    out = _varint(len(d))
    for k, v in d.items():
        out += bytes([len(k)]) + k.encode() + _valor(v)
    return out


def storage(d):
    return struct.pack("<IIB", 0x01011101, 0x01020101, 1) + _seccion(d)


def mensaje(comando, cuerpo, request, espera):
    return ENC.pack(FIRMA, len(cuerpo), espera, comando, 0 if request else 1,
                    1 if request else 2, 1) + cuerpo


# --- conexión con un par ---------------------------------------------------------------

class Par(threading.Thread):
    def __init__(self, par, genesis):
        super().__init__(daemon=True)
        self.par = par
        host, puerto = par.rsplit(":", 1)
        self.destino = (host, int(puerto))
        self.genesis = bytes.fromhex(genesis)
        self.sock = None
        self.peer_id = random.getrandbits(64)

    def payload(self):
        return {"cumulative_difficulty": ("u64", 1), "cumulative_difficulty_top64": ("u64", 0),
                "current_height": ("u64", 1), "top_id": ("str", self.genesis),
                "top_version": ("u8", 1), "pruning_seed": ("u32", 0)}

    def recibir(self, n):
        datos = b""
        while len(datos) < n:
            try:
                parte = self.sock.recv(n - len(datos))
            except socket.timeout:
                if PARADA.is_set():
                    raise ConnectionError("parada")
                continue
            if not parte:
                raise ConnectionError("el par cerró")
            datos += parte
        return datos

    def run(self):
        while not PARADA.is_set():
            try:
                self.sock = socket.create_connection(self.destino, timeout=5)
                self.sock.settimeout(1)
                cuerpo = storage({
                    "node_data": ("obj", {"network_id": ("str", NETWORK_ID), "my_port": ("u32", 0),
                                          "rpc_port": ("u16", 0), "rpc_credits_per_hash": ("u32", 0),
                                          "peer_id": ("u64", self.peer_id), "support_flags": ("u32", 1)}),
                    "payload_data": ("obj", self.payload())})
                self.sock.sendall(mensaje(1001, cuerpo, True, True))
                while not PARADA.is_set():
                    _, tam, espera, comando, _, flags, _ = ENC.unpack(self.recibir(ENC.size))
                    self.recibir(tam)
                    if comando == 1001 and flags & 2:
                        with BLOQUEO:
                            PARES[self.par] = True
                    if not (flags & 1 and espera):
                        continue
                    if comando == 1002:
                        resp = storage({"payload_data": ("obj", self.payload())})
                    elif comando == 1007:
                        resp = storage({"support_flags": ("u32", 1)})
                    else:
                        resp = storage({})
                    self.sock.sendall(mensaje(comando, resp, False, False))
            except (OSError, ConnectionError, struct.error):
                pass
            finally:
                with BLOQUEO:
                    PARES[self.par] = False
                if self.sock:
                    self.cerrar()
            PARADA.wait(3)

    def cerrar(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


# --- datos del RPC ---------------------------------------------------------------------

def rpc(url, metodo, params=None):
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": "0", "method": metodo, "params": params or {}}).encode()
    pedido = urllib.request.Request(url.rstrip("/") + "/json_rpc", data=cuerpo,
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=10) as r:
        return json.loads(r.read())["result"]


def dificultad(c):
    if c.get("wide_difficulty"):
        return int(c["wide_difficulty"], 16)
    return (c.get("difficulty_top64", 0) << 64) | c["difficulty"]


def escribir_atomico(ruta, texto):
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(texto)
    os.replace(tmp, ruta)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--arranque", required=True)
    p.add_argument("--par", action="append", required=True)
    p.add_argument("--salida", required=True)
    # la tanda siempre lo pasa (contrato del nodo generado); este nodo falso no sirve RPC
    p.add_argument("--rpc")
    a = p.parse_args()
    conf = json.loads((Path(__file__).resolve().parent.parent / "prueba.json").read_text())
    fallas = set(conf.get("fallas", []))
    arranque = json.loads(Path(a.arranque).read_text())
    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)

    def al_terminar(*_):
        if "sigterm-lento" in fallas:
            time.sleep(15)
        PARADA.set()
    signal.signal(signal.SIGTERM, al_terminar)

    hilos = [Par(par, arranque["id_genesis"]) for par in a.par]
    for h in hilos:
        PARES[h.par] = False
        h.start()
    extra = None
    if "destino" in fallas:
        host, puerto = conf["destino_extra"].rsplit(":", 1)
        try:
            extra = socket.create_connection((host, int(puerto)), timeout=3)
        except OSError:
            pass

    siguiente = arranque["altura_inicial"]
    vistos = set()
    tope = None
    with (salida / "bloques.jsonl").open("a") as bloques:
        while not PARADA.is_set():
            try:
                punta = rpc(conf["rpc"], "get_last_block_header")["block_header"]["height"]
                if punta >= siguiente:
                    cabs = rpc(conf["rpc"], "get_block_headers_range",
                               {"start_height": siguiente, "end_height": punta})["headers"]
                    for c in cabs:
                        linea = {"altura": c["height"], "id": c["hash"], "dificultad": str(dificultad(c)),
                                 "pow": "valido", "aceptado": True, "motivo": None}
                        if "id" in fallas and c["height"] == arranque["altura_inicial"] + 1:
                            linea["id"] = "ab" * 32
                        if "dificultad" in fallas and c["height"] == arranque["altura_inicial"] + 2:
                            linea["dificultad"] = str(int(linea["dificultad"]) + 1)
                        bloques.write(json.dumps(linea) + "\n")
                        tope = (c["height"], c["hash"])
                    siguiente = punta + 1
                if "acepta-falsos" in fallas and os.path.exists(conf["registro_impostor"]):
                    for texto in Path(conf["registro_impostor"]).read_text().splitlines():
                        try:
                            ev = json.loads(texto)
                        except ValueError:
                            continue
                        if ev.get("id") and ev["id"] not in vistos and ev.get("altura") is not None:
                            vistos.add(ev["id"])
                            bloques.write(json.dumps({"altura": ev["altura"], "id": ev["id"], "dificultad": "1",
                                                      "pow": "valido", "aceptado": True, "motivo": None}) + "\n")
                bloques.flush()
            except OSError as e:
                print(f"rpc: {e}", file=sys.stderr)
            if tope:
                with BLOQUEO:
                    pares = [{"par": k, "conectado": v} for k, v in PARES.items()]
                escribir_atomico(salida / "estado.json",
                                 json.dumps({"altura": tope[0], "id_tope": tope[1], "pares": pares}))
            PARADA.wait(2)
    for h in hilos:
        h.join(timeout=3)
    if extra:
        extra.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
