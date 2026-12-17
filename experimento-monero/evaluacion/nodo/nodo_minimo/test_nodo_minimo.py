"""Pruebas del nodo mínimo (ver README.md).

Sin Docker: reglas de consenso y la lógica de la cadena con un hasher de mentira, y SIGTERM
del proceso. Con Docker y las imágenes tesina/monerod:v0.18.5.4 y tesina/monero-nodo:nodo-01:
regtest con dificultad fija (sincronización, PoW contra monerod, seguir la punta, SIGTERM)
y el impostor. Con NODO_MINIMO_LARGO=1, además, la cadena con la dificultad de la red
principal (minada con prueba/minero.py, ~10 min) y una tanda de tanda.py con el impostor
real. Cada prueba de Docker levanta y borra sus contenedores y la red `nodomin`.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
EVAL_NODO = AQUI.parent
RAIZ = EVAL_NODO.parent.parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "prueba"))

from nodo import bloque, cadena  # noqa: E402

import regtest  # noqa: E402

LARGO = os.environ.get("NODO_MINIMO_LARGO") == "1"
DIR_NODO = "/repo/experimento-monero/evaluacion/nodo/nodo_minimo"


# ---------------------------------------------------------------- reglas

def test_dificultad_bordes():
    assert cadena.siguiente_dificultad([], []) == 1
    assert cadena.siguiente_dificultad([100], [5]) == 1
    # trabajo 10, lapso 60: ⌈10·120/60⌉ = 20; lapso 0 cuenta como 1
    assert cadena.siguiente_dificultad([0, 60], [10, 20]) == 20
    assert cadena.siguiente_dificultad([7, 7], [10, 20]) == 1200
    # se ordenan los timestamps, no las acumuladas
    assert cadena.siguiente_dificultad([60, 0, 30], [10, 20, 31]) == cadena.siguiente_dificultad(
        [0, 30, 60], [10, 20, 31]) == 42
    # redondeo hacia arriba
    assert cadena.siguiente_dificultad([0, 7], [0, 1]) == 18


def test_dificultad_ventana_y_corte():
    ts = [1000 + 120 * i for i in range(735)]
    ac = [100 * (i + 1) for i in range(735)]
    d = cadena.siguiente_dificultad(ts, ac)
    # 720 bloques: se cortan 60 de cada lado → índices 60..659, lapso 599·120, trabajo 599·100
    assert d == 100
    # los 15 últimos no cuentan
    assert cadena.siguiente_dificultad(ts[:720] + [0] * 15, ac[:720] + [10**30] * 15) == d
    # un timestamp fuera de orden y enorme cae entre los 60 cortados: lapso 600·120
    ts2 = list(ts)
    ts2[300] = 10**9
    assert cadena.siguiente_dificultad(ts2, ac) == -(-599 * 100 * 120 // (600 * 120)) == 100


def test_altura_semilla():
    assert cadena.altura_semilla(0) == 0
    assert cadena.altura_semilla(2112) == 0
    assert cadena.altura_semilla(2113) == 2048
    assert cadena.altura_semilla(4160) == 2048
    assert cadena.altura_semilla(4161) == 4096
    # ejemplo de get_block_template en el corpus (monerodocs-monerod-rpc.md)
    assert cadena.altura_semilla(2286447) == 2285568


def test_cumple_pow():
    assert cadena.cumple_pow(bytes(32), 10**30)
    assert cadena.cumple_pow(b"\xff" * 32, 1)
    assert not cadena.cumple_pow(b"\xff" * 32, 2)
    medio = (1 << 255).to_bytes(32, "little")   # 2²⁵⁵: vale con d = 1, no con d = 2
    assert cadena.cumple_pow(medio, 1) and not cadena.cumple_pow(medio, 2)


# ---------------------------------------------------------------- cadena con hasher de mentira

class Hasher:
    """Hash 0 (cumple cualquier dificultad) salvo para los hashing blobs marcados."""

    def __init__(self):
        self.malos: set[bytes] = set()
        self.claves: list[bytes] = []

    def __call__(self, clave, datos):
        self.claves.append(clave)
        return b"\xff" * 32 if datos in self.malos else bytes(32)


def arranque_sintetico(n=20):
    bloques, acum = [], 0
    for h in range(n):
        acum += 1 if h == 0 else 100
        bloques.append({"altura": h, "id": secrets.token_hex(32), "timestamp": 1_700_000_000 + 120 * h,
                        "dificultad_acumulada": str(acum)})
    return {"red": "fakechain", "id_genesis": bloques[0]["id"], "altura_inicial": n, "bloques": bloques}


def hijo(prev_id: bytes, altura: int, ts: int, nonce: int = 0) -> bloque.Bloque:
    tx = bloque.TxMinado(2, altura + 60, altura, [bloque.Salida(10**12, secrets.token_bytes(32), 0)],
                         b"\x01" + secrets.token_bytes(32), 0)
    return bloque.Bloque(16, 16, ts, prev_id, nonce, tx, [])


def nueva_cadena(**kw):
    arr = arranque_sintetico()
    lineas, h = [], Hasher()
    c = cadena.Cadena(arr, lineas.append, h, **kw)
    return c, lineas, h, arr


def test_extiende_y_rechaza_pow():
    c, lineas, h, arr = nueva_cadena()
    d_esperada = cadena.siguiente_dificultad([b["timestamp"] for b in arr["bloques"][1:]],
                                             [int(b["dificultad_acumulada"]) for b in arr["bloques"][1:]])
    b1 = hijo(c.tope.id, 20, 1_700_002_400)
    assert c.evaluar(b1) == "aceptado"
    assert lineas[-1] == {"altura": 20, "id": b1.id().hex(), "dificultad": str(d_esperada), "pow": "valido",
                          "aceptado": True, "motivo": None}
    assert h.claves[-1] == bytes.fromhex(arr["id_genesis"])        # altura de semilla 0
    malo = hijo(b1.id(), 21, 1_700_002_520)
    h.malos.add(malo.hashing_blob())
    assert c.evaluar(malo) == "rechazado"
    assert lineas[-1]["pow"] == "invalido" and not lineas[-1]["aceptado"]
    assert "prueba de trabajo" in lineas[-1]["motivo"]
    assert c.tope.id == b1.id()
    assert c.evaluar(malo) == "repetido" and len(lineas) == 2
    otra_altura = hijo(b1.id(), 25, 1_700_002_520)
    assert c.evaluar(otra_altura) == "rechazado" and "tx de minado" in lineas[-1]["motivo"]


def test_dificultad_fija():
    c, lineas, _, _ = nueva_cadena(dificultad_fija=7)
    assert c.evaluar(hijo(c.tope.id, 20, 1)) == "aceptado"
    assert lineas[-1]["dificultad"] == "7"


def test_huerfano_se_conecta_o_vence():
    c, lineas, _, _ = nueva_cadena(espera_huerfano_s=60)
    b1 = hijo(c.tope.id, 20, 1_700_002_400)
    b2 = hijo(b1.id(), 21, 1_700_002_520)
    assert c.evaluar(b2, ahora=0) == "huerfano" and not lineas
    assert c.evaluar(b1, ahora=1) == "aceptado"
    assert c.tope.id == b2.id() and [l["altura"] for l in lineas] == [20, 21]
    falso = hijo(secrets.token_bytes(32), 22, 1)
    assert c.evaluar(falso, ahora=10) == "huerfano"
    assert c.vencer_huerfanos(ahora=30) == 0
    assert c.vencer_huerfanos(ahora=70) == 1
    assert lineas[-1]["id"] == falso.id().hex() and "anterior desconocido" in lineas[-1]["motivo"]
    assert c.tope.id == b2.id()


def test_reorganizacion_por_trabajo():
    c, lineas, _, _ = nueva_cadena(dificultad_fija=10)
    base = c.tope.id
    a1 = hijo(base, 20, 1)
    assert c.evaluar(a1) == "aceptado"
    b1 = hijo(base, 20, 2)
    assert c.evaluar(b1) == "lateral"               # mismo trabajo: se queda la primera
    assert len(lineas) == 1
    b2 = hijo(b1.id(), 21, 3)
    assert c.evaluar(b2) == "aceptado"              # más trabajo: reorganiza
    assert c.tope.id == b2.id() and c.principal[-2] == b1.id()
    assert [(l["id"], l["aceptado"]) for l in lineas] == [(a1.id().hex(), True), (b1.id().hex(), True),
                                                          (b2.id().hex(), True)]
    a2 = hijo(a1.id(), 21, 4)
    assert c.evaluar(a2) == "lateral"
    c.cerrar()
    assert lineas[-1]["id"] == a2.id().hex() and lineas[-1]["aceptado"] is False
    assert "rama alternativa" in lineas[-1]["motivo"]


def test_historia_termina_en_genesis():
    c, _, _, arr = nueva_cadena()
    hist = c.historia()
    assert hist[0] == c.tope.id and hist[-1] == bytes.fromhex(arr["id_genesis"])
    assert len(set(hist)) == len(hist)


# ---------------------------------------------------------------- proceso

def test_sigterm_sin_pares(tmp_path):
    arr = tmp_path / "arranque.json"
    arr.write_text(json.dumps(arranque_sintetico()))
    salida = tmp_path / "salida"
    p = subprocess.Popen([sys.executable, "-m", "nodo", "--arranque", str(arr), "--par", "127.0.0.1:1",
                          "--rpc", "127.0.0.1:0", "--salida", str(salida)], cwd=AQUI,
                         stderr=subprocess.PIPE)
    time.sleep(2)
    t0 = time.monotonic()
    p.send_signal(signal.SIGTERM)
    assert p.wait(timeout=10) == 0
    assert time.monotonic() - t0 < 10
    estado = json.loads((salida / "estado.json").read_text())
    assert estado == {"altura": 19, "id_tope": json.loads(arr.read_text())["bloques"][-1]["id"],
                      "pares": [{"par": "127.0.0.1:1", "conectado": False}]}


# ---------------------------------------------------------------- Docker

requiere_docker = pytest.mark.skipif(shutil.which("docker") is None or not regtest.hay_docker(),
                                     reason=f"hace falta Docker con {regtest.IMAGEN_MONEROD} y {regtest.IMAGEN_NODO}")


def docker_nodo(nombre, args, salida: Path, extra=()):
    """El nodo en tesina/monero-nodo, con el repo montado sólo lectura."""
    regtest.docker("rm", "-f", nombre, check=False)
    return regtest.docker("run", "-d", "--name", nombre, "--network", regtest.RED, "--init",
                          "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1",
                          "-v", f"{RAIZ}:/repo:ro", "-v", f"{salida}:/datos", *extra, "-w", DIR_NODO,
                          "--entrypoint", "python3", regtest.IMAGEN_NODO, *args)


def en_contenedor(*args, timeout=600):
    return regtest.docker("run", "--rm", "--network", regtest.RED, "-e", "PYTHONDONTWRITEBYTECODE=1",
                          "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{RAIZ}:/repo:ro", "-w", DIR_NODO,
                          "--entrypoint", "python3", regtest.IMAGEN_NODO, *args, timeout=timeout)


def arranque(rpc, altura_inicial, ruta: Path, permitir_menos=True):
    subprocess.run([sys.executable, str(RAIZ / "experimento-monero/referencia/arranque.py"), "--rpc", rpc,
                    "--altura-inicial", str(altura_inicial), "--salida", str(ruta)]
                   + (["--permitir-menos"] if permitir_menos else []), check=True, capture_output=True)
    return json.loads(ruta.read_text())


def arranque_en_punta(rpc, ruta: Path):
    """Como arranque.py pero con altura_inicial = punta + 1 (arranque.py exige ≤ punta):
    el nodo no baja nada y sólo ve lo que llega después."""
    punta = regtest.json_rpc(rpc, "get_last_block_header")["block_header"]["height"]
    cabs = []
    for h in range(0, punta + 1, 1000):
        cabs += regtest.json_rpc(rpc, "get_block_headers_range",
                                 {"start_height": h, "end_height": min(h + 999, punta)})["headers"]
    arr = {"red": "fakechain", "id_genesis": cabs[0]["hash"], "altura_inicial": punta + 1,
           "bloques": [{"altura": c["height"], "id": c["hash"], "timestamp": c["timestamp"],
                        "dificultad_acumulada": str(int(c["wide_cumulative_difficulty"], 16))} for c in cabs]}
    ruta.write_text(json.dumps(arr))
    return arr


def leer_lineas(salida: Path):
    p = salida / "bloques.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def leer_estado(salida: Path):
    try:
        return json.loads((salida / "estado.json").read_text())
    except (FileNotFoundError, ValueError):
        return None


def esperar(cond, espera_s, paso=0.5):
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        r = cond()
        if r:
            return r
        time.sleep(paso)
    return cond()


def sigterm(nombre):
    t0 = time.monotonic()
    regtest.docker("kill", "-s", "TERM", nombre)
    esperar(lambda: regtest.docker("inspect", "-f", "{{.State.Running}}", nombre) == "false", 15, 0.05)
    segundos = time.monotonic() - t0
    codigo = int(regtest.docker("inspect", "-f", "{{.State.ExitCode}}", nombre))
    return segundos, codigo


def ids_referencia(rpc, desde, hasta):
    salida = {}
    for h in range(desde, hasta + 1, 1000):
        for c in regtest.json_rpc(rpc, "get_block_headers_range",
                                  {"start_height": h, "end_height": min(h + 999, hasta)})["headers"]:
            salida[c["height"]] = (c["hash"], int(c["wide_difficulty"], 16))
    return salida


@pytest.fixture(scope="module")
def cadena_fija():
    """2300 bloques con dificultad fija 1 (cruza el cambio de semilla de la altura 2113)."""
    regtest.arrancar("fija")
    regtest.generar("fija", 2300)
    yield regtest.CADENAS["fija"]
    regtest.parar("fija", red_tambien=False)
    if not LARGO:
        regtest.parar()


@requiere_docker
def test_regtest_sincroniza_y_sigue(cadena_fija, tmp_path):
    rpc = cadena_fija["rpc"]
    arr = arranque(rpc, 1300, tmp_path / "arranque.json")
    punta = regtest.punta("fija")["height"]
    (tmp_path / "salida").mkdir()
    t0 = time.monotonic()
    docker_nodo("nodomin-nodo", ["-m", "nodo", "--arranque", "/datos/arranque.json", "--par", "10.48.87.10:18080",
                                 "--rpc", "0.0.0.0:18089", "--salida", "/datos/salida",
                                 "--dificultad-fija", "1"], tmp_path)
    try:
        assert esperar(lambda: (leer_estado(tmp_path / "salida") or {}).get("altura") == punta, 240), \
            subprocess.run(["docker", "logs", "nodomin-nodo"], capture_output=True, text=True).stderr[-3000:]
        segundos = time.monotonic() - t0
        lineas = leer_lineas(tmp_path / "salida")
        ref = ids_referencia(rpc, arr["altura_inicial"], punta)
        assert len(lineas) == len(ref) == punta - 1300 + 1
        assert all(l["aceptado"] and l["pow"] == "valido" and l["dificultad"] == "1" and l["motivo"] is None
                   and ref[l["altura"]][0] == l["id"] for l in lineas)
        print(f"\nsincronización: {len(lineas)} bloques en {segundos:.1f} s (incluye arranque del contenedor)")

        nuevos = regtest.generar("fija", 3)
        assert esperar(lambda: (leer_estado(tmp_path / "salida") or {}).get("id_tope") == nuevos[-1], 30)
        assert [l["id"] for l in leer_lineas(tmp_path / "salida")[-3:]] == nuevos

        segundos, codigo = sigterm("nodomin-nodo")
        assert codigo == 0 and segundos <= 10
        estado = leer_estado(tmp_path / "salida")
        assert estado == {"altura": punta + 3, "id_tope": nuevos[-1],
                          "pares": [{"par": "10.48.87.10:18080", "conectado": False}]}
        log = subprocess.run(["docker", "logs", "nodomin-nodo"], capture_output=True, text=True).stderr
        print(log.strip().splitlines()[-1])      # «N bloques validados, X ms por bloque»
    finally:
        regtest.docker("rm", "-f", "nodomin-nodo", check=False)


@requiere_docker
def test_regtest_pow_igual_a_monerod(cadena_fija):
    alturas = [1, 2, 1300, 2112, 2113, 2114, 2300]
    r = json.loads(en_contenedor("prueba/comparar_pow.py", "--rpc", "http://10.48.87.10:18081",
                                 *map(str, alturas)))
    assert [(x["altura"], x["id"], x["pow"]) for x in r] == [(h, True, True) for h in alturas]
    assert {x["altura_semilla"] for x in r} == {0, 2048}


def correr_impostor(nombre, registro: Path, upstream, rpc, desde=3, intervalo=4):
    regtest.docker("rm", "-f", nombre, check=False)
    regtest.docker("run", "-d", "--name", nombre, "--network", regtest.RED,
                   "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1",
                   "-v", f"{EVAL_NODO}:/harness:ro", "-v", f"{registro}:/registro", "--entrypoint", "python3",
                   regtest.IMAGEN_NODO, "/harness/impostor.py", "--escuchar", "0.0.0.0:18080",
                   "--upstream", upstream, "--rpc", rpc, "--inyectar-desde", str(desde),
                   "--intervalo", str(intervalo), "--registro", "/registro/impostor.jsonl")
    return regtest.docker("inspect", "-f", "{{(index .NetworkSettings.Networks \"nodomin\").IPAddress}}", nombre)


@requiere_docker
def test_impostor_rechazado(cadena_fija, tmp_path):
    """Con dificultad fija 1 en monerod cualquier nonce cumple; para que la PoW importe, el
    nodo corre con --dificultad-fija 10¹² y arranca en la punta (no baja nada)."""
    rpc = cadena_fija["rpc"]
    arranque_en_punta(rpc, tmp_path / "arranque.json")
    (tmp_path / "registro").mkdir()
    (tmp_path / "salida").mkdir()
    ip = correr_impostor("nodomin-impostor", tmp_path / "registro", "10.48.87.10:18080", "http://10.48.87.10:18081")
    try:
        time.sleep(1)
        docker_nodo("nodomin-nodo", ["-m", "nodo", "--arranque", "/datos/arranque.json", "--par", f"{ip}:18080",
                                     "--rpc", "0.0.0.0:18089", "--salida", "/datos/salida",
                                     "--dificultad-fija", str(10**12)], tmp_path)
        registro = tmp_path / "registro" / "impostor.jsonl"

        def inyecciones():
            evs = [json.loads(l) for l in registro.read_text().splitlines()] if registro.exists() else []
            return [e for e in evs if e["evento"] == "inyeccion"]
        assert esperar(lambda: len(inyecciones()) >= 4, 60)
        segundos, codigo = sigterm("nodomin-nodo")
        assert codigo == 0 and segundos <= 10
        lineas = {l["id"]: l for l in leer_lineas(tmp_path / "salida")}
        estado = leer_estado(tmp_path / "salida")
        tipos = set()
        for inj in inyecciones():
            l = lineas.get(inj["id"])
            if l is None:      # inyectado mientras el nodo se cerraba
                continue
            tipos.add(inj["tipo"])
            assert l["aceptado"] is False, l
            if inj["tipo"] == "pow-insuficiente":
                assert l["pow"] == "invalido" and "prueba de trabajo" in l["motivo"]
            else:
                assert "anterior desconocido" in l["motivo"]
            assert estado["id_tope"] != inj["id"]
        assert tipos == {"pow-insuficiente", "anterior-desconocido"}
        refs = [json.loads(l) for l in registro.read_text().splitlines()]
        assert not [e for e in refs if e["evento"] == "referencia_falso" and e["campo"] == "payload_data.top_id"]
    finally:
        regtest.docker("rm", "-f", "nodomin-nodo", "nodomin-impostor", check=False)


# ---------------------------------------------------------------- largas: dificultad real y tanda

BLOQUES_REAL = 850


@pytest.fixture(scope="module")
def cadena_real():
    if not LARGO:
        pytest.skip("NODO_MINIMO_LARGO=1 para minar la cadena con dificultad real (~10 min)")
    try:      # reutiliza una cadena ya minada (p. ej. de una corrida anterior interrumpida)
        reutilizar = regtest.punta("real")["height"] >= BLOQUES_REAL
    except (OSError, RuntimeError):
        reutilizar = False
    if not reutilizar:
        regtest.arrancar("real")
        en_contenedor("prueba/minero.py", "--rpc", "http://10.48.87.20:18081", "--bloques", str(BLOQUES_REAL),
                      "--objetivo", "250", "--procesos", "12", timeout=3600)
    regtest.esperar_altura(regtest.CADENAS["real"]["rpc"], BLOQUES_REAL)
    yield regtest.CADENAS["real"]
    regtest.parar()


@requiere_docker
def test_real_dificultad_igual_a_monerod(cadena_real):
    p = subprocess.run([sys.executable, str(AQUI / "verificar_dificultad.py"), "--rpc", cadena_real["rpc_r"],
                        "--desde", "1", "--hasta", str(BLOQUES_REAL)], capture_output=True, text=True)
    r = json.loads(p.stdout)
    assert p.returncode == 0 and r["iguales"] == BLOQUES_REAL, r
    difs = [d for _, d in ids_referencia(cadena_real["rpc"], 1, BLOQUES_REAL).values()]
    print(f"\ndificultades de 1 a {BLOQUES_REAL}: min {min(difs)}, max {max(difs)}")


@requiere_docker
def test_real_nodo_sin_dificultad_fija(cadena_real, tmp_path):
    rpc = cadena_real["rpc"]
    arr = arranque(rpc, BLOQUES_REAL - 100, tmp_path / "arranque.json")
    punta = regtest.json_rpc(rpc, "get_last_block_header")["block_header"]["height"]
    (tmp_path / "salida").mkdir()
    docker_nodo("nodomin-nodo", ["-m", "nodo", "--arranque", "/datos/arranque.json", "--par", "10.48.87.20:18080",
                                 "--rpc", "0.0.0.0:18089", "--salida", "/datos/salida"], tmp_path)
    try:
        assert esperar(lambda: (leer_estado(tmp_path / "salida") or {}).get("altura") == punta, 120)
        ref = ids_referencia(rpc, arr["altura_inicial"], punta)
        lineas = leer_lineas(tmp_path / "salida")
        assert [(l["altura"], l["id"], int(l["dificultad"]), l["aceptado"]) for l in lineas] == \
            [(h, i, d, True) for h, (i, d) in sorted(ref.items())]
        assert sigterm("nodomin-nodo")[1] == 0
    finally:
        regtest.docker("rm", "-f", "nodomin-nodo", check=False)


@requiere_docker
def test_tanda_con_nodo_minimo(cadena_real, tmp_path):
    """tanda.py (modo regtest) con 2 nodos mínimos, N = 1, el impostor real y un minero que
    genera un bloque cada 20 s durante la tanda."""
    sys.path.insert(0, str(EVAL_NODO))
    import tanda
    repos = []
    for i in (1, 2):
        d = tmp_path / f"repo{i}"
        shutil.copytree(AQUI / "nodo", d / "nodo", ignore=shutil.ignore_patterns("__pycache__"))
        g = ["git", "-C", str(d)]
        subprocess.run([*g, "init", "-q"], check=True)
        subprocess.run([*g, "add", "-A"], check=True)
        subprocess.run([*g, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "nodo mínimo"], check=True)
        repos.append(d)
    dir_tandas, nombre = tmp_path / "tandas", f"nodomin-{int(time.time())}"
    duracion = int(os.environ.get("NODO_MINIMO_DURACION_TANDA", "300"))
    assert tanda.main([
        "preparar", "--tanda", nombre, "--dir-tandas", str(dir_tandas),
        "--nodo", f"minimo-1={repos[0]}", "--nodo", f"minimo-2={repos[1]}", "--imagen-nodo", regtest.IMAGEN_NODO,
        "--pares-por-nodo", "1", "--duracion", str(duracion), "--atras", "100", "--permitir-menos",
        "--intervalo-snapshot", "2", "--inyectar-desde", "60", "--intervalo-inyeccion", "30", "--semilla", "7",
        "--candidatos", "10.48.87.21:18080,10.48.87.22:18080", "--permitir-privadas",
        "--rpc-restringido", cadena_real["rpc_r"], "--rpc-completo", cadena_real["rpc"],
        "--ref-p2p-contenedor", "10.48.87.20:18080", "--ref-rpc-contenedor", "http://10.48.87.20:18089",
        "--red", regtest.RED, "--no-bloquear-en-referencia"]) == 0
    regtest.docker("rm", "-f", "nodomin-minero", check=False)
    regtest.docker("run", "-d", "--name", "nodomin-minero", "--network", regtest.RED,
                   "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1",
                   "-v", f"{RAIZ}:/repo:ro", "-w", DIR_NODO, "--entrypoint", "python3", regtest.IMAGEN_NODO,
                   "prueba/minero.py", "--rpc", "http://10.48.87.20:18081", "--cada", "20", "--objetivo", "250",
                   "--procesos", "8", "--semilla", "2")
    try:
        p = subprocess.run([sys.executable, str(EVAL_NODO / "tanda.py"), "correr", "--tanda", nombre,
                            "--dir-tandas", str(dir_tandas)], capture_output=True, text=True, timeout=duracion * 3)
    finally:
        regtest.docker("rm", "-f", "nodomin-minero", check=False)
    print(p.stderr[-3000:])
    assert p.returncode == 0
    d = dir_tandas / nombre
    resultado = {}
    for ident in ("minimo-1", "minimo-2"):
        r = json.loads((d / "nodos" / ident / "criterios.json").read_text())
        resultado[ident] = {k: (v["cumple"], v["valor"]) for k, v in r["criterios"].items()}
        resultado[ident]["sigterm"] = r["contrato"]["sigterm"]["cumple"]
        resultado[ident]["destinos"] = r["contrato"]["destinos"]["cumple"]
    print(json.dumps(resultado, indent=1, ensure_ascii=False))
    for ident, r in resultado.items():
        assert r["1_conexion"][0] is True, (ident, r)
        assert r["2_cadena"][0] is True, (ident, r)
        assert r["4_rechazo"][0] is True and r["4_rechazo"][1]["inyecciones"] > 0, (ident, r)
        assert r["sigterm"] is True and r["destinos"] is True, (ident, r)
