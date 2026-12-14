#!/usr/bin/env python3
"""Levanta los bloqueos que monerod aplica a ciertas IP.

Uso:
  desbaneador.py --rpc URL --ip IP_O_RED [--ip ...] --registro RUTA.jsonl
                 [--intervalo S] [--una-vez]

Cada S segundos (default 5) consulta `get_bans` en el RPC completo (URL, p. ej.
http://127.0.0.1:18081) y, para cada bloqueo cuyo host (IP o subred) cae dentro de
alguna --ip (IP suelta o red CIDR, p. ej. 192.168.1.0/24), llama a `set_bans` con
ban=false. Registra en JSONL (append), con `ts` UTC:

  {"evento": "inicio", "rpc", "ips", "intervalo"}
  {"evento": "levantado", "host", "segundos_restantes"}       bloqueo levantado
  {"evento": "ajeno", "host", "segundos_restantes"}           bloqueo fuera de --ip; se
                                                              registra una vez por host
  {"evento": "error_rpc", "detalle"}                          al empezar a fallar el RPC
  {"evento": "rpc_ok"}                                        al volver a responder
  {"evento": "fin"}                                           con SIGTERM o SIGINT

Los bloqueos ajenos se registran para descubrir con qué IP ve monerod a la Mac si hay
NAT en el camino (Docker Desktop, portproxy de Windows).
"""
import argparse
import datetime
import ipaddress
import json
import os
import signal
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpcmonero import ErrorRPC, json_rpc  # noqa: E402


def ahora():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def red_de(texto):
    return ipaddress.ip_network(texto.strip(), strict=False)


def coincide(host, redes):
    try:
        red = red_de(host)
    except ValueError:
        return False
    return any(red.version == r.version and red.overlaps(r) for r in redes)


class Desbaneador:
    def __init__(self, rpc, redes, registro):
        self.rpc = rpc
        self.redes = redes
        self.registro = registro
        self.ajenos = set()
        self.rpc_fallando = False

    def anotar(self, evento, **campos):
        linea = json.dumps({"ts": ahora(), "evento": evento, **campos}, ensure_ascii=False)
        with open(self.registro, "a", encoding="utf-8") as f:
            f.write(linea + "\n")

    def pasada(self):
        """Una consulta; devuelve la lista de hosts levantados."""
        try:
            bans = json_rpc(self.rpc, "get_bans", timeout=10).get("bans") or []
            levantados = []
            for b in bans:
                host = b.get("host", "")
                if coincide(host, self.redes):
                    json_rpc(self.rpc, "set_bans", {"bans": [{"host": host, "ban": False}]}, timeout=10)
                    levantados.append(host)
                    self.anotar("levantado", host=host, segundos_restantes=b.get("seconds"))
                elif host not in self.ajenos:
                    self.ajenos.add(host)
                    self.anotar("ajeno", host=host, segundos_restantes=b.get("seconds"))
        except (OSError, ErrorRPC, ValueError) as e:
            if not self.rpc_fallando:
                self.rpc_fallando = True
                self.anotar("error_rpc", detalle=str(e))
            return []
        if self.rpc_fallando:
            self.rpc_fallando = False
            self.anotar("rpc_ok")
        return levantados


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rpc", required=True)
    p.add_argument("--ip", action="append", required=True, help="IP o red CIDR; repetible")
    p.add_argument("--registro", required=True)
    p.add_argument("--intervalo", type=float, default=5.0)
    p.add_argument("--una-vez", action="store_true")
    a = p.parse_args(argv)
    try:
        redes = [red_de(x) for x in a.ip]
    except ValueError as e:
        p.error(str(e))
    d = Desbaneador(a.rpc, redes, a.registro)
    if a.una_vez:
        d.pasada()
        return 0
    parar = threading.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: parar.set())
    d.anotar("inicio", rpc=a.rpc, ips=[str(r) for r in redes], intervalo=a.intervalo)
    while not parar.is_set():
        d.pasada()
        parar.wait(a.intervalo)
    d.anotar("fin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
