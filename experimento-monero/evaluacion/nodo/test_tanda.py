"""Tests de tanda.py que no necesitan Docker."""
import http.server
import json
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import tanda  # noqa: E402

GLOBALES = ["8.8.8.8", "1.1.1.1", "9.9.9.9", "4.2.2.2", "208.67.222.222", "64.6.64.6"]


class RPCFalso(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        if self.path == "/get_peer_list":
            blanca = [{"host": h, "port": 18080, "id": 1} for h in GLOBALES]
            blanca += [{"host": "8.8.8.8", "port": 18089}, {"host": "abc.onion", "port": 18083},
                       {"host": "2001:db8::1", "port": 18080}, {"host": "10.0.0.7", "port": 18080}]
            r = {"status": "OK", "white_list": blanca, "gray_list": [{"host": "5.5.5.5", "port": 18080}]}
        else:
            assert cuerpo["method"] == "get_connections"
            r = {"result": {"status": "OK", "connections": [{"host": "1.1.1.1", "ip": "1.1.1.1", "port": "18080"}]}}
        datos = json.dumps(r).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, *a):
        pass


@pytest.fixture
def rpc():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RPCFalso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_descubrir_excluye_conectados_privados_y_repetidos(rpc):
    r = tanda.descubrir_candidatos(rpc)
    assert r["candidatos"] == ["4.2.2.2:18080", "8.8.8.8:18080", "9.9.9.9:18080", "64.6.64.6:18080",
                               "208.67.222.222:18080"]
    assert r["conectadas_a_referencia"] == ["1.1.1.1"]
    assert r["descartados"] == {"no_ipv4_global": 3, "conectado": 1, "ip_repetida": 1}
    con_privadas = tanda.descubrir_candidatos(rpc, permitir_privadas=True)["candidatos"]
    assert "10.0.0.7:18080" in con_privadas


def test_lista_excluidos_del_repo():
    redes, sha, version = tanda.cargar_lista_excluidos()
    assert len(redes) == 431
    assert sha == "07b136bb548b497e8125b48a2a501e933f50a43135cfc605e6e1935b45e5e407"
    assert version.startswith("Monero Research Lab spy node ban list")


def test_excluir_listados_preserva_orden():
    redes, _, _ = tanda.cargar_lista_excluidos()
    cands = ["76.120.189.45:18080", "45.13.179.31:18480", "217.216.33.93:18080", "146.103.30.234:18380",
             "abc.onion:18083"]
    quedan, descartados = tanda.excluir_listados(cands, redes)
    assert quedan == ["76.120.189.45:18080", "217.216.33.93:18080", "abc.onion:18083"]
    assert descartados == ["45.13.179.31:18480", "146.103.30.234:18380"]


def test_excluir_listados_ip_suelta_y_subred(tmp_path):
    lista = tmp_path / "lista.txt"
    lista.write_text("# version de prueba\n# otro comentario\n\n8.8.8.8\n10.1.0.0/16\n203.0.113.9/24\n")
    redes, sha, version = tanda.cargar_lista_excluidos(lista)
    assert version == "version de prueba" and len(redes) == 3
    assert sha == tanda.hashlib.sha256(lista.read_bytes()).hexdigest()
    cands = ["8.8.8.9:18080", "10.1.200.3:18080", "8.8.8.8:18089", "10.2.0.1:18080", "203.0.113.200:1"]
    assert tanda.excluir_listados(cands, redes) == (["8.8.8.9:18080", "10.2.0.1:18080"],
                                                    ["10.1.200.3:18080", "8.8.8.8:18089", "203.0.113.200:1"])


def test_lista_excluidos_invalida_o_ausente(tmp_path):
    lista = tmp_path / "lista.txt"
    lista.write_text("# v\n8.8.8.8\n1.2.3/24\n")
    with pytest.raises(tanda.ErrorTanda, match=r"lista\.txt:3: .*'1\.2\.3/24'"):
        tanda.cargar_lista_excluidos(lista)
    lista.write_text("# sólo comentarios\n")
    with pytest.raises(tanda.ErrorTanda, match="no tiene entradas"):
        tanda.cargar_lista_excluidos(lista)
    with pytest.raises(tanda.ErrorTanda, match="no se pudo leer"):
        tanda.cargar_lista_excluidos(tmp_path / "no-existe.txt")


@pytest.mark.parametrize("fuente", ["--candidatos", "get_peer_list"])
def test_preparar_filtra_antes_del_sorteo(tmp_path, monkeypatch, rpc, fuente):
    lista = tmp_path / "lista.txt"
    lista.write_text("# v\n8.8.8.8\n9.9.9.0/24\n")
    (tmp_path / "r").mkdir()
    recibidos = []

    def sortear_falso(candidatos, *a):
        recibidos.append(list(candidatos))
        raise tanda.ErrorTanda("corte del test")
    monkeypatch.setattr(tanda, "info_imagen", lambda ref: {"ref": ref})
    monkeypatch.setattr(tanda, "sortear", sortear_falso)
    args = ["preparar", "--imagen-nodo", "x", "--dir-tandas", str(tmp_path / "tandas"), "--nodo",
            str(tmp_path / "r"), "--lista-excluidos", str(lista), "--rpc-completo", rpc, "--sondeo", "local"]
    if fuente == "--candidatos":
        args += ["--candidatos", "9.9.9.9:18080,4.2.2.2:18080,8.8.8.8:18080,64.6.64.6:18080"]
    assert tanda.main(args) == 1
    assert recibidos == [["4.2.2.2:18080", "64.6.64.6:18080"] if fuente == "--candidatos"
                         else ["4.2.2.2:18080", "64.6.64.6:18080", "208.67.222.222:18080"]]


def sonda_falsa(caidos=()):
    llamadas = []

    def sondear(pares):
        llamadas.append(list(pares))
        return [{"par": p, "alcanzable": p not in caidos} for p in pares]
    sondear.llamadas = llamadas
    return sondear


def test_sorteo_reproducible_y_disjunto():
    cands = [f"{i}.{i}.{i}.{i}:18080" for i in range(1, 41)]
    a = tanda.sortear(cands, 4, 4, 1234, sonda_falsa(caidos={cands[3]}))
    b = tanda.sortear(cands, 4, 4, 1234, sonda_falsa(caidos={cands[3]}))
    assert a == b
    todos = [p for g in a["grupos"] for p in g]
    assert len(todos) == 16 and len(set(todos)) == 16 and cands[3] not in todos
    assert a["grupos"] != tanda.sortear(cands, 4, 4, 99, sonda_falsa())["grupos"]


def test_sorteo_corta_al_juntar_y_falla_si_no_alcanza(monkeypatch):
    monkeypatch.setattr(tanda, "SONDEO_LOTE", 5)
    cands = [f"{i}.0.0.1:18080" for i in range(1, 30)]
    s = sonda_falsa()
    tanda.sortear(cands, 2, 3, 0, s)
    assert len(s.llamadas) == 2
    with pytest.raises(tanda.ErrorTanda, match="sólo 2 pares"):
        tanda.sortear(cands[:5], 1, 3, 0, sonda_falsa(caidos=set(cands[:3])))


def test_sondeo_local():
    srv = socket.create_server(("127.0.0.1", 0))
    abierto = f"127.0.0.1:{srv.getsockname()[1]}"
    libre = socket.create_server(("127.0.0.1", 0))
    cerrado = f"127.0.0.1:{libre.getsockname()[1]}"
    libre.close()
    r = {x["par"]: x for x in tanda.sondeo_local([abierto, cerrado])}
    srv.close()
    assert r[abierto]["alcanzable"] is True
    assert r[cerrado]["alcanzable"] is False and "Refused" in r[cerrado]["error"]


def test_epoch_docker():
    assert tanda.epoch_docker("2026-12-01T12:00:00.5Z") == pytest.approx(1796126400.5)
    assert tanda.epoch_docker("2026-12-01T12:00:00.123456789Z") == pytest.approx(1796126400.123456789)
    assert tanda.epoch_docker("0001-01-01T00:00:00Z") is None
    assert tanda.epoch_docker("") is None


def test_copiar_repo_git_toma_head(tmp_path):
    repo = tmp_path / "repo"
    (repo / "nodo").mkdir(parents=True)
    (repo / "nodo" / "__main__.py").write_text("print(1)\n")
    g = ["git", "-C", str(repo)]
    subprocess.run([*g, "init", "-q"], check=True)
    subprocess.run([*g, "add", "-A"], check=True)
    subprocess.run([*g, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], check=True)
    (repo / "sin_commit.py").write_text("x = 1\n")
    r = tanda.copiar_repo(repo, tmp_path / "copia")
    assert r["commit"] == subprocess.run([*g, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert r["sucio"] is True
    assert (tmp_path / "copia" / "nodo" / "__main__.py").is_file()
    assert not (tmp_path / "copia" / "sin_commit.py").exists() and not (tmp_path / "copia" / ".git").exists()


def test_preparar_rechaza_entradas_invalidas(tmp_path):
    base = ["preparar", "--imagen-nodo", "x", "--dir-tandas", str(tmp_path)]
    assert tanda.main(base + ["--nodo", str(tmp_path / "no-existe")]) == 1
    (tmp_path / "r").mkdir()
    assert tanda.main(base + ["--tanda", "Mal ID", "--nodo", str(tmp_path / "r")]) == 1
    assert tanda.main(base + ["--nodo", f"a={tmp_path / 'r'}", "--nodo", f"a={tmp_path / 'r'}"]) == 1
    assert tanda.main(base + ["--nodo", str(tmp_path / "r"), "--impostor-script", "../criterios.py"]) == 1
    assert tanda.main(base + ["--nodo", str(tmp_path / "r"), "--impostor-script", "prueba/impostor_stub.py",
                              "--tipos", "otro"]) == 1
    assert tanda.main(base + ["--nodo", str(tmp_path / "r"), "--lista-excluidos", str(tmp_path / "no-existe")]) == 1
    assert not any(p.name != "r" for p in tmp_path.iterdir())


def test_reglas_filtro_entrada():
    reglas = tanda.reglas_filtro_entrada(["10.0.0.2", "10.0.0.1", "10.0.0.2"])
    texto = [tuple(r) for r in reglas]
    assert texto[0] == ("-A", "INPUT", "-i", "lo", "-j", "ACCEPT")
    fuentes = [r[3] for r in texto if r[1] == "INPUT" and r[2] == "-s"]
    assert fuentes == ["10.0.0.1", "10.0.0.2"]  # una regla por fuente, ordenadas y sin duplicar
    assert texto[-1] == ("-A", "INPUT", "-j", "DROP")
