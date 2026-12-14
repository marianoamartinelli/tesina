#!/usr/bin/env python3
"""Flujos TCP y UDP de una captura pcap clásica (la que escribe `tcpdump -w`), sólo con
la biblioteca estándar.

Uso:
  pcap.py CAPTURA.pcap --ip IP_DEL_NODO [--json]

Formato: pcap clásico (no pcapng), microsegundos o nanosegundos, en cualquier orden de
bytes. Enlaces: Ethernet (1, con VLAN 802.1Q), Linux cooked v1 (113) y v2 (276), IP
crudo (101, 228, 229). IPv4 e IPv6 (sin cabeceras de extensión). Fragmentos IP que no son
el primero: se cuentan en `ignorados` y no se interpretan.

Un flujo TCP es una 4-tupla vista desde el nodo (`local` = IP_DEL_NODO:puerto). Un SYN
sin ACK sobre una 4-tupla cuyo flujo anterior ya cerró abre un flujo nuevo. Por flujo:

  iniciado_por   "local" | "remoto" | null (primer paquete no fue un SYN)
  establecido    hubo SYN de un lado y SYN-ACK del otro
  primer_cierre  {"por", "tipo": "FIN"|"RST", "ts"} del primer FIN o RST, o null
  inicio, ultimo ts (segundos epoch, float) del primer y último paquete
  bytes_local, bytes_remoto   bytes de carga TCP enviados por cada lado
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import struct
import sys
from dataclasses import asdict, dataclass, field

MAGIAS = {
    b"\xd4\xc3\xb2\xa1": ("<", 1e-6), b"\xa1\xb2\xc3\xd4": (">", 1e-6),
    b"\x4d\x3c\xb2\xa1": ("<", 1e-9), b"\xa1\xb2\x3c\x4d": (">", 1e-9),
}
FIN, SYN, RST, ACK = 0x01, 0x02, 0x04, 0x10


class ErrorPcap(ValueError):
    pass


@dataclass
class Paquete:
    ts: float
    proto: str            # "tcp" | "udp"
    origen: str
    puerto_origen: int
    destino: str
    puerto_destino: int
    flags: int = 0        # TCP
    carga: int = 0        # bytes de carga TCP/UDP


def registros(ruta):
    """(ts, linktype, bytes) de cada registro. Un archivo cortado a mitad de registro
    (tcpdump parado de golpe) termina sin error en el último completo."""
    with open(ruta, "rb") as f:
        cab = f.read(24)
        if len(cab) < 24:
            raise ErrorPcap(f"{ruta}: cabecera pcap incompleta ({len(cab)} bytes)")
        if cab[:4] not in MAGIAS:
            raise ErrorPcap(f"{ruta}: no es pcap clásico (magia {cab[:4].hex()}); ¿pcapng?")
        orden, escala = MAGIAS[cab[:4]]
        linktype = struct.unpack(orden + "I", cab[20:24])[0] & 0x0FFFFFFF
        rec = struct.Struct(orden + "IIII")
        while True:
            r = f.read(16)
            if len(r) < 16:
                return
            seg, frac, incl, _ = rec.unpack(r)
            datos = f.read(incl)
            if len(datos) < incl:
                return
            yield seg + frac * escala, linktype, datos


def _carga_ip(linktype, d):
    """(versión, bytes desde la cabecera IP) o None si no es IP."""
    if linktype == 1:
        if len(d) < 14:
            return None
        tipo, off = struct.unpack("!H", d[12:14])[0], 14
        while tipo in (0x8100, 0x88A8) and len(d) >= off + 4:
            tipo, off = struct.unpack("!H", d[off + 2:off + 4])[0], off + 4
    elif linktype == 113:
        if len(d) < 16:
            return None
        tipo, off = struct.unpack("!H", d[14:16])[0], 16
    elif linktype == 276:
        if len(d) < 20:
            return None
        tipo, off = struct.unpack("!H", d[0:2])[0], 20
    elif linktype in (101, 12, 14, 228, 229):
        if not d:
            return None
        v = d[0] >> 4
        return (v, d) if v in (4, 6) else None
    else:
        raise ErrorPcap(f"linktype {linktype} no soportado")
    if tipo == 0x0800:
        return 4, d[off:]
    if tipo == 0x86DD:
        return 6, d[off:]
    return None


def paquetes(ruta, ignorados=None):
    """Paquetes TCP y UDP de la captura. `ignorados` (dict) cuenta lo que no se interpreta."""
    ign = ignorados if ignorados is not None else {}
    for ts, lt, d in registros(ruta):
        ip = _carga_ip(lt, d)
        if ip is None:
            ign["no_ip"] = ign.get("no_ip", 0) + 1
            continue
        v, d = ip  # noqa: PLW2901 (d pasa a ser el paquete IP)
        if v == 4:
            if len(d) < 20:
                ign["truncado"] = ign.get("truncado", 0) + 1
                continue
            ihl = (d[0] & 0x0F) * 4
            total = struct.unpack("!H", d[2:4])[0]
            frag = struct.unpack("!H", d[6:8])[0] & 0x1FFF
            proto = d[9]
            origen, destino = str(ipaddress.IPv4Address(d[12:16])), str(ipaddress.IPv4Address(d[16:20]))
            if frag:
                ign["fragmento"] = ign.get("fragmento", 0) + 1
                continue
            l4 = d[ihl:total] if total >= ihl else d[ihl:]
        else:
            if len(d) < 40:
                ign["truncado"] = ign.get("truncado", 0) + 1
                continue
            largo = struct.unpack("!H", d[4:6])[0]
            proto = d[6]
            origen, destino = str(ipaddress.IPv6Address(d[8:24])), str(ipaddress.IPv6Address(d[24:40]))
            l4 = d[40:40 + largo]
        if proto == 6 and len(l4) >= 20:
            po, pd = struct.unpack("!HH", l4[0:4])
            off = (l4[12] >> 4) * 4
            # Con snaplen corto la carga real sale del largo IP, no de lo capturado.
            largo_ip = (total - ihl) if v == 4 else struct.unpack("!H", d[4:6])[0]
            yield Paquete(ts, "tcp", origen, po, destino, pd, l4[13], max(0, largo_ip - off))
        elif proto == 17 and len(l4) >= 8:
            po, pd, largo = struct.unpack("!HHH", l4[0:6])
            yield Paquete(ts, "udp", origen, po, destino, pd, 0, max(0, largo - 8))
        else:
            ign[f"proto_{proto}"] = ign.get(f"proto_{proto}", 0) + 1


@dataclass
class Flujo:
    local: str
    remoto: str
    inicio: float
    ultimo: float
    iniciado_por: str | None = None
    establecido: bool = False
    primer_cierre: dict | None = None
    cerrado_local: bool = False
    cerrado_remoto: bool = False
    rst: bool = False
    bytes_local: int = 0
    bytes_remoto: int = 0
    paquetes: int = 0
    _syn_de: str | None = field(default=None, repr=False)

    def terminado(self):
        return self.rst or (self.cerrado_local and self.cerrado_remoto)


def _ext(ip, puerto):
    return f"[{ip}]:{puerto}" if ":" in ip else f"{ip}:{puerto}"


def analizar(ruta, ip_local):
    """{"tcp": [Flujo…], "udp": [{"local", "remoto", "iniciado_por", "paquetes", "inicio"}],
    "ajenos": n, "ignorados": {...}}. `ajenos` = paquetes en los que ninguna punta es
    ip_local."""
    ign = {}
    activos: dict[tuple, Flujo] = {}
    tcp: list[Flujo] = []
    udp: dict[tuple, dict] = {}
    ajenos = 0
    for p in paquetes(ruta, ign):
        if p.origen == ip_local:
            lado, loc, rem = "local", _ext(p.origen, p.puerto_origen), _ext(p.destino, p.puerto_destino)
        elif p.destino == ip_local:
            lado, loc, rem = "remoto", _ext(p.destino, p.puerto_destino), _ext(p.origen, p.puerto_origen)
        else:
            ajenos += 1
            continue
        if p.proto == "udp":
            u = udp.setdefault((loc, rem), {"local": loc, "remoto": rem, "iniciado_por": lado,
                                            "paquetes": 0, "inicio": p.ts})
            u["paquetes"] += 1
            continue
        clave = (loc, rem)
        f = activos.get(clave)
        syn_solo = p.flags & SYN and not p.flags & ACK
        if f is None or (syn_solo and f.terminado()):
            f = Flujo(loc, rem, p.ts, p.ts)
            activos[clave] = f
            tcp.append(f)
            if syn_solo:
                f.iniciado_por = lado
                f._syn_de = lado
        f.ultimo = p.ts
        f.paquetes += 1
        if lado == "local":
            f.bytes_local += p.carga
        else:
            f.bytes_remoto += p.carga
        if p.flags & SYN and p.flags & ACK and f._syn_de and f._syn_de != lado:
            f.establecido = True
        if f.iniciado_por is None and p.carga and not f.establecido:
            # Flujo empezado antes de la captura: hay datos, se lo da por establecido.
            f.establecido = True
        if p.flags & (FIN | RST):
            tipo = "RST" if p.flags & RST else "FIN"
            if f.primer_cierre is None:
                f.primer_cierre = {"por": lado, "tipo": tipo, "ts": p.ts}
            if p.flags & RST:
                f.rst = True
            elif lado == "local":
                f.cerrado_local = True
            else:
                f.cerrado_remoto = True
    return {"tcp": tcp, "udp": list(udp.values()), "ajenos": ajenos, "ignorados": ign}


def flujo_dict(f):
    d = asdict(f)
    d.pop("_syn_de", None)
    return d


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("captura")
    p.add_argument("--ip", required=True)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        r = analizar(a.captura, a.ip)
    except (OSError, ErrorPcap) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps({**r, "tcp": [flujo_dict(f) for f in r["tcp"]]}, indent=1))
        return 0
    for f in r["tcp"]:
        c = f.primer_cierre
        cierre = f"{c['tipo']} de {c['por']}" if c else "abierto"
        print(f"tcp {f.local} -> {f.remoto} inicio={f.inicio:.3f} por={f.iniciado_por} "
              f"est={f.establecido} cierre={cierre} bytes={f.bytes_local}/{f.bytes_remoto}")
    for u in r["udp"]:
        print(f"udp {u['local']} -> {u['remoto']} paquetes={u['paquetes']} por={u['iniciado_por']}")
    print(f"ajenos={r['ajenos']} ignorados={r['ignorados']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
