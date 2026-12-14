"""Capturas pcap armadas a mano para los tests (Ethernet + IPv4 + TCP/UDP)."""

import ipaddress
import struct

FIN, SYN, RST, PSH, ACK = 0x01, 0x02, 0x04, 0x08, 0x10


def _ipv4(origen, destino, proto, l4):
    total = 20 + len(l4)
    return struct.pack("!BBHHHBBH4s4s", 0x45, 0, total, 0, 0, 64, proto, 0,
                       ipaddress.IPv4Address(origen).packed, ipaddress.IPv4Address(destino).packed) + l4


def tcp(origen, destino, flags, carga=b""):
    (ho, po), (hd, pd) = (x.rsplit(":", 1) for x in (origen, destino))
    l4 = struct.pack("!HHIIBBHHH", int(po), int(pd), 0, 0, 5 << 4, flags, 65535, 0, 0) + carga
    return _ipv4(ho, hd, 6, l4)


def udp(origen, destino, carga=b""):
    (ho, po), (hd, pd) = (x.rsplit(":", 1) for x in (origen, destino))
    return _ipv4(ho, hd, 17, struct.pack("!HHHH", int(po), int(pd), 8 + len(carga), 0) + carga)


def ethernet(ip):
    return b"\x02" * 6 + b"\x04" * 6 + b"\x08\x00" + ip


def sll(ip):
    return struct.pack("!HHH8sH", 0, 1, 6, b"\x02" * 8, 0x0800) + ip


def escribir(ruta, paquetes, linktype=1, nanos=False, orden="<", envolver=ethernet):
    """paquetes: [(ts, bytes IP)]. Escribe pcap clásico."""
    magia = 0xA1B23C4D if nanos else 0xA1B2C3D4
    escala = 1e9 if nanos else 1e6
    with open(ruta, "wb") as f:
        f.write(struct.pack(orden + "IHHiIII", magia, 2, 4, 0, 0, 65535, linktype))
        for ts, ip in paquetes:
            d = envolver(ip)
            seg = int(ts)
            frac = round((ts - seg) * escala)
            f.write(struct.pack(orden + "IIII", seg, frac, len(d), len(d)) + d)


def conexion(local, remoto, t0, cierre=None, t_cierre=None, datos=True):
    """Handshake iniciado por `local`, algo de datos y, si `cierre` es ("local"|"remoto",
    "FIN"|"RST"), el cierre en t_cierre."""
    p = [(t0, tcp(local, remoto, SYN)), (t0 + 0.01, tcp(remoto, local, SYN | ACK)),
         (t0 + 0.02, tcp(local, remoto, ACK))]
    if datos:
        p += [(t0 + 0.1, tcp(local, remoto, PSH | ACK, b"x" * 100)),
              (t0 + 0.2, tcp(remoto, local, PSH | ACK, b"y" * 50))]
    if cierre:
        quien, tipo = cierre
        a, b = (local, remoto) if quien == "local" else (remoto, local)
        if tipo == "RST":
            p.append((t_cierre, tcp(a, b, RST)))
        else:
            p += [(t_cierre, tcp(a, b, FIN | ACK)), (t_cierre + 0.01, tcp(b, a, FIN | ACK)),
                  (t_cierre + 0.02, tcp(a, b, ACK))]
    return p
