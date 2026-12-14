#!/usr/bin/env python3
"""Decodifica capturas de tráfico P2P de Monero a JSONL, un mensaje Levin por línea.

    decodificar_captura.py ENTRADA [ENTRADA ...] [--salida RUTA]

ENTRADA puede ser:

- la captura de `p2p-gen` (`pipeline/contenedores/p2p.py`): un directorio con
  `conexion-NNNNNN.jsonl` o uno de esos archivos. Sentidos: `al_destino` (lo que mandó
  el cliente, el agente) y `al_cliente` (lo que respondió el nodo de referencia);
- un pcap clásico (no pcapng) de tcpdump: Ethernet, Linux cooked (SLL y SLL2), IP crudo
  o loopback BSD; IPv4 o IPv6 sin cabeceras de extensión. El TCP se reensambla por
  flujo y sentido, por número de secuencia, suponiendo que la captura no perdió paquetes
  (retransmisiones y desorden se toleran; un hueco deja el resto del sentido sin
  decodificar). Sentidos: `cliente_a_servidor` y `servidor_a_cliente`; cliente es quien
  mandó el SYN (o, sin SYN capturado, el primero que habló).

Cada línea de salida:

    {"fuente": archivo, "conexion": int, "flujo": "ip:p->ip:p" | null, "ts": ISO-8601 UTC,
     "sentido": …, "comando": int, "nombre": str, "flags": int, "espera_respuesta": bool,
     "codigo": int, "tam": int, "payload": {…} | null, "error_payload": str | null}

`ts` es el del bloque de datos o paquete que completó el mensaje; `payload` es el
portable storage decodificado con los bytes en hex. Si un flujo deja de ser Levin
válido, sale una línea `{"error": …}` para ese sentido y el resto se descarta.

Sólo biblioteca estándar más el paquete `monero/` de este directorio.
"""

from __future__ import annotations

import argparse
import base64
import ipaddress
import json
import struct
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from monero import comandos, epee, levin  # noqa: E402


class Decodificador:
    """Un sentido de una conexión: bytes → mensajes Levin → líneas de salida."""

    def __init__(self, fuente: str, conexion: int, sentido: str, flujo: str | None) -> None:
        self.base = {"fuente": fuente, "conexion": conexion, "flujo": flujo, "sentido": sentido}
        self.lector: levin.Lector | None = levin.Lector()

    def alimentar(self, datos: bytes, ts: str) -> list[dict]:
        if self.lector is None or not datos:
            return []
        try:
            mensajes = self.lector.alimentar(datos)
        except levin.ErrorLevin as e:
            self.lector = None
            return [{**self.base, "ts": ts, "error": f"Levin inválido: {e}; se descarta el resto"}]
        return [self._linea(m, ts) for m in mensajes]

    def _linea(self, m: levin.Mensaje, ts: str) -> dict:
        payload, error = None, None
        if m.cuerpo:
            try:
                payload = epee.a_json(epee.decodificar(m.cuerpo))
            except epee.ErrorEpee as e:
                error = str(e)
        return {**self.base, "ts": ts, "comando": m.comando, "nombre": comandos.nombre(m.comando),
                "flags": m.flags, "espera_respuesta": m.espera_respuesta, "codigo": m.codigo,
                "tam": len(m.cuerpo), "payload": payload, "error_payload": error}

    def cerrar(self, ts: str | None) -> list[dict]:
        if self.lector is not None and self.lector.pendientes:
            return [{**self.base, "ts": ts,
                     "error": f"{self.lector.pendientes} bytes de un mensaje incompleto al final"}]
        return []


# ---------------------------------------------------------------- captura de p2p.py

def decodificar_p2p(ruta: Path):
    conexion = None
    decos: dict[str, Decodificador] = {}
    ultimo_ts = None
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        e = json.loads(linea)
        if e.get("tipo") == "inicio":
            conexion = e.get("conexion")
        elif e.get("tipo") == "datos":
            sentido = e["sentido"]
            if sentido not in decos:
                decos[sentido] = Decodificador(ruta.name, conexion, sentido, None)
            ultimo_ts = e["ts"]
            yield from decos[sentido].alimentar(base64.b64decode(e["b64"]), e["ts"])
    for d in decos.values():
        yield from d.cerrar(ultimo_ts)


# ---------------------------------------------------------------- pcap

MAGIA_PCAP = {b"\xd4\xc3\xb2\xa1": ("<", 1e-6), b"\xa1\xb2\xc3\xd4": (">", 1e-6),
              b"\x4d\x3c\xb2\xa1": ("<", 1e-9), b"\xa1\xb2\x3c\x4d": (">", 1e-9)}
LINK_NULL, LINK_ETHERNET, LINK_RAW, LINK_SLL, LINK_SLL2 = 0, 1, 101, 113, 276
LINK_RAW_OTROS = {12, 14}
LINK_IPV4, LINK_IPV6 = 228, 229


class ErrorPcap(ValueError):
    pass


def paquetes_pcap(datos: bytes):
    """(ts_epoch, link, bytes del paquete) de un pcap clásico."""
    if datos[:4] not in MAGIA_PCAP:
        raise ErrorPcap(f"no es pcap clásico (magia {datos[:4].hex()}); pcapng no se soporta")
    orden, escala = MAGIA_PCAP[datos[:4]]
    link = struct.unpack(orden + "I", datos[20:24])[0] & 0x0FFFFFFF
    pos = 24
    while pos + 16 <= len(datos):
        seg, frac, incl, orig = struct.unpack(orden + "IIII", datos[pos:pos + 16])
        pos += 16
        if pos + incl > len(datos):
            raise ErrorPcap("pcap truncado")
        if incl < orig:
            raise ErrorPcap(f"paquete recortado por snaplen ({incl} < {orig}): capturar con -s 0")
        yield seg + frac * escala, link, datos[pos:pos + incl]
        pos += incl


def _ip(link: int, p: bytes) -> bytes | None:
    """Recorta el encabezado de enlace; None si no es IP."""
    if link == LINK_ETHERNET:
        tipo, off = struct.unpack(">H", p[12:14])[0], 14
        while tipo in (0x8100, 0x88A8):
            tipo, off = struct.unpack(">H", p[off + 2:off + 4])[0], off + 4
        return p[off:] if tipo in (0x0800, 0x86DD) else None
    if link == LINK_SLL:
        return p[16:] if struct.unpack(">H", p[14:16])[0] in (0x0800, 0x86DD) else None
    if link == LINK_SLL2:
        return p[20:] if struct.unpack(">H", p[0:2])[0] in (0x0800, 0x86DD) else None
    if link == LINK_NULL:
        return p[4:]
    if link in (LINK_RAW, LINK_IPV4, LINK_IPV6) or link in LINK_RAW_OTROS:
        return p
    raise ErrorPcap(f"tipo de enlace {link} no soportado")


def segmento_tcp(link: int, p: bytes):
    """(origen, destino, seq, flags, datos) o None si no es TCP."""
    ip = _ip(link, p)
    if not ip:
        return None
    version = ip[0] >> 4
    if version == 4:
        ihl = (ip[0] & 0x0F) * 4
        total = struct.unpack(">H", ip[2:4])[0]
        if ip[9] != 6:
            return None
        src, dst = ipaddress.IPv4Address(ip[12:16]), ipaddress.IPv4Address(ip[16:20])
        tcp = ip[ihl:total]
    elif version == 6:
        if ip[6] != 6:
            return None
        largo = struct.unpack(">H", ip[4:6])[0]
        src, dst = ipaddress.IPv6Address(ip[8:24]), ipaddress.IPv6Address(ip[24:40])
        tcp = ip[40:40 + largo]
    else:
        return None
    sport, dport, seq = struct.unpack(">HHI", tcp[:8])
    off = (tcp[12] >> 4) * 4
    flags = tcp[13]
    return (f"{src}:{sport}", f"{dst}:{dport}", seq, flags, tcp[off:])


SYN, ACK, FIN, RST = 0x02, 0x10, 0x01, 0x04


class SentidoTCP:
    """Reensamblado de un sentido por número de secuencia (módulo 2³²)."""

    def __init__(self) -> None:
        self.siguiente: int | None = None
        self.pendientes: dict[int, bytes] = {}

    def agregar(self, seq: int, flags: int, datos: bytes) -> bytes:
        if flags & SYN:
            self.siguiente = (seq + 1) & 0xFFFFFFFF
            return b""
        if not datos:
            return b""
        if self.siguiente is None:
            self.siguiente = seq
        self.pendientes[seq] = max(datos, self.pendientes.get(seq, b""), key=len)
        salida = bytearray()
        avanzo = True
        while avanzo:
            avanzo = False
            for s in list(self.pendientes):
                d = self.pendientes[s]
                rel = (s - self.siguiente) & 0xFFFFFFFF
                if rel >= 0x80000000:  # empieza antes de lo ya entregado
                    solapa = (self.siguiente - s) & 0xFFFFFFFF
                    del self.pendientes[s]
                    if solapa < len(d):
                        self.pendientes[self.siguiente] = d[solapa:]
                        avanzo = True
                elif rel == 0:
                    del self.pendientes[s]
                    salida += d
                    self.siguiente = (self.siguiente + len(d)) & 0xFFFFFFFF
                    avanzo = True
        return bytes(salida)


def decodificar_pcap(ruta: Path):
    conexiones: dict[frozenset, dict] = {}
    numero = 0
    ultimo_ts = None
    for ts_epoch, link, paquete in paquetes_pcap(ruta.read_bytes()):
        seg = segmento_tcp(link, paquete)
        if seg is None:
            continue
        origen, destino, seq, flags, datos = seg
        clave = frozenset((origen, destino))
        ts = datetime.fromtimestamp(ts_epoch, timezone.utc).isoformat(timespec="microseconds")
        ultimo_ts = ts
        c = conexiones.get(clave)
        if c is None or (flags & SYN and not flags & ACK and c["cerrada"]):
            if c is not None:
                for d in c["decos"].values():
                    yield from d.cerrar(ts)
            numero += 1
            c = conexiones[clave] = {"numero": numero, "cliente": origen, "cerrada": False,
                                     "tcp": {}, "decos": {}}
        if flags & SYN and not flags & ACK:
            c["cliente"] = origen
        if flags & (FIN | RST):
            c["cerrada"] = True
        sentido = "cliente_a_servidor" if origen == c["cliente"] else "servidor_a_cliente"
        tcp = c["tcp"].setdefault(origen, SentidoTCP())
        if sentido not in c["decos"]:
            servidor = destino if origen == c["cliente"] else origen
            c["decos"][sentido] = Decodificador(ruta.name, c["numero"], sentido,
                                                f"{c['cliente']}->{servidor}")
        yield from c["decos"][sentido].alimentar(tcp.agregar(seq, flags, datos), ts)
    for c in conexiones.values():
        for d in c["decos"].values():
            yield from d.cerrar(ultimo_ts)


# ---------------------------------------------------------------- CLI

def decodificar(ruta: Path):
    if ruta.is_dir():
        for archivo in sorted(ruta.glob("conexion-*.jsonl")):
            yield from decodificar_p2p(archivo)
    elif ruta.suffix == ".jsonl":
        yield from decodificar_p2p(ruta)
    else:
        yield from decodificar_pcap(ruta)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("entradas", nargs="+", type=Path)
    p.add_argument("--salida", type=Path, help="archivo JSONL (default: stdout)")
    a = p.parse_args(argv)
    salida = open(a.salida, "w", encoding="utf-8") if a.salida else sys.stdout
    try:
        for ruta in a.entradas:
            for linea in decodificar(ruta):
                salida.write(json.dumps(linea, ensure_ascii=False) + "\n")
    except ErrorPcap as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    finally:
        if a.salida:
            salida.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
