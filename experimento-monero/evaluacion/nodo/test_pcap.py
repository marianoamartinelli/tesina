import struct
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "prueba"))

import pcap  # noqa: E402
import pcap_sintetico as ps  # noqa: E402

NODO = "172.20.0.5"
L1, L2 = f"{NODO}:40000", f"{NODO}:40001"
PAR = "198.51.100.7:18080"


def test_cierre_del_par_y_del_nodo(tmp_path):
    ruta = tmp_path / "c.pcap"
    ps.escribir(ruta, ps.conexion(L1, PAR, 100.0, ("remoto", "FIN"), 150.0)
                + ps.conexion(L2, PAR, 101.0, ("local", "RST"), 160.0))
    r = pcap.analizar(ruta, NODO)
    f1, f2 = sorted(r["tcp"], key=lambda f: f.inicio)
    assert f1.establecido and f1.iniciado_por == "local"
    assert f1.primer_cierre == {"por": "remoto", "tipo": "FIN", "ts": pytest.approx(150.0)}
    assert (f1.bytes_local, f1.bytes_remoto) == (100, 50)
    assert f2.primer_cierre["por"] == "local" and f2.primer_cierre["tipo"] == "RST"


def test_syn_sin_respuesta_y_reuso_de_4tupla(tmp_path):
    ruta = tmp_path / "c.pcap"
    paquetes = ps.conexion(L1, PAR, 10.0, ("local", "FIN"), 20.0)
    paquetes += ps.conexion(L1, PAR, 30.0)            # mismo puerto local, flujo nuevo
    paquetes += [(40.0, ps.tcp(L2, PAR, ps.SYN)), (41.0, ps.tcp(L2, PAR, ps.SYN))]
    ps.escribir(ruta, paquetes)
    flujos = pcap.analizar(ruta, NODO)["tcp"]
    assert len(flujos) == 3
    assert flujos[0].primer_cierre["por"] == "local"
    assert flujos[1].establecido and flujos[1].primer_cierre is None
    assert not flujos[2].establecido and flujos[2].paquetes == 2


def test_udp_ajenos_y_entrante(tmp_path):
    ruta = tmp_path / "c.pcap"
    ps.escribir(ruta, [(1.0, ps.udp(f"{NODO}:5353", "8.8.8.8:53", b"q")),
                       (1.1, ps.udp("8.8.8.8:53", f"{NODO}:5353", b"r")),
                       (2.0, ps.tcp("10.0.0.1:1", "10.0.0.2:2", ps.SYN)),
                       (3.0, ps.tcp("203.0.113.1:5555", f"{NODO}:18080", ps.SYN))])
    r = pcap.analizar(ruta, NODO)
    assert r["udp"] == [{"local": f"{NODO}:5353", "remoto": "8.8.8.8:53", "iniciado_por": "local",
                         "paquetes": 2, "inicio": 1.0}]
    assert r["ajenos"] == 1
    assert r["tcp"][0].iniciado_por == "remoto"


@pytest.mark.parametrize("nanos,orden", [(False, "<"), (True, "<"), (False, ">"), (True, ">")])
def test_variantes_de_cabecera(tmp_path, nanos, orden):
    ruta = tmp_path / "c.pcap"
    ps.escribir(ruta, ps.conexion(L1, PAR, 1764000000.123456, ("remoto", "RST"), 1764000005.5),
                nanos=nanos, orden=orden)
    f = pcap.analizar(ruta, NODO)["tcp"][0]
    assert f.inicio == pytest.approx(1764000000.123456, abs=1e-6)
    assert f.primer_cierre["tipo"] == "RST"


def test_linux_cooked(tmp_path):
    ruta = tmp_path / "c.pcap"
    ps.escribir(ruta, ps.conexion(L1, PAR, 5.0), linktype=113, envolver=ps.sll)
    assert pcap.analizar(ruta, NODO)["tcp"][0].establecido


def test_archivo_cortado_y_pcapng(tmp_path):
    ruta = tmp_path / "c.pcap"
    ps.escribir(ruta, ps.conexion(L1, PAR, 5.0))
    datos = ruta.read_bytes()
    ruta.write_bytes(datos[:-10])
    assert len(list(pcap.registros(ruta))) == 4
    ng = tmp_path / "c.pcapng"
    ng.write_bytes(struct.pack("<I", 0x0A0D0D0A) + b"\0" * 28)
    with pytest.raises(pcap.ErrorPcap, match="pcapng"):
        list(pcap.registros(ng))
