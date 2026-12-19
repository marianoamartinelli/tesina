#!/usr/bin/env python3
"""Tanda de evaluación: los nodos generados corren a la vez contra la red, con captura.

Uso:
  tanda.py preparar --nodo [ID=]REPO [--nodo …] --imagen-nodo IMG [opciones]
  tanda.py correr --tanda ID [--dir-tandas DIR]
  tanda.py criterios --tanda ID [--dir-tandas DIR]

Todo queda en DIR_TANDAS/<tanda>/ (default $TESINA_RUNS/monero/tandas, con TESINA_RUNS
= ~/Desktop/projects/tesina-runs). Sólo biblioteca estándar; necesita `docker` y `git`.

preparar  Fija todo antes de correr y lo escribe en manifest.json: id de tanda,
          arranque.json (referencia/arranque.py, punta − ATRAS), pares públicos por nodo
          (de get_peer_list del RPC completo, lista blanca, sin los conectados a la
          referencia, sólo IPv4 globales, uno por IP; o --candidatos; sin las IP de la lista
          de nodos espía nodos-espia-mrl.txt, ADR-039; sorteados con semilla y probados
          por TCP), copia de cada repo (git archive de HEAD, sin .git), digests de imágenes
          y parámetros de la ejecución.
correr    Por nodo: contenedor de captura (tcpdump) en la red de la tanda, impostor y el
          nodo en el espacio de red de la captura (`--network container:`), con
          `--par <públicos> --par <impostor>`. Durante la duración T toma, cada
          INTERVALO s, la punta de referencia y estado.json de cada nodo. A los T copia
          estado-T.json y punta-T.json, manda SIGTERM a todos a la vez y mide la salida;
          para impostores y capturas, baja cabeceras y cadenas alternativas de la
          referencia, borra contenedores y red y calcula los criterios (criterios.py).
criterios Recalcula criterios.json y consolidado.csv (= criterios.py DIR_TANDA).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import ipaddress
import json
import os
import random
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EXPERIMENTO = AQUI.parent.parent
RAIZ = EXPERIMENTO.parent
sys.path.insert(0, str(EXPERIMENTO / "referencia"))
sys.path.insert(0, str(AQUI))
from rpcmonero import ErrorRPC, json_rpc, otro  # noqa: E402

import criterios  # noqa: E402

ARRANQUE_PY = EXPERIMENTO / "referencia" / "arranque.py"
LISTA_EXCLUIDOS = AQUI / "nodos-espia-mrl.txt"   # ADR-039
DIR_TANDAS = Path(os.environ.get("TESINA_RUNS", Path.home() / "Desktop/projects/tesina-runs")) / "monero" / "tandas"
RE_ID = re.compile(r"^[a-z0-9][a-z0-9.-]{0,62}$")
TIPOS_IMPOSTOR = ("pow-insuficiente", "anterior-desconocido")
LOTE_CABECERAS = 1000
PUERTO_IMPOSTOR = 18080
PUERTO_RPC_NODO = 18089   # el nodo evaluado expone su RPC en el netns de la captura
ESPERA_RPC_S = 30         # espera del --rpc del nodo después de arrancarlo
RPC_VENTANA_S = 60        # la sonda del criterio 5 corre 60 s antes de T
M_ALTURAS = 10            # parámetro de muestreo del criterio 5 (protocolo.md)
TXS_POR_BLOQUE = 20       # tx no coinbase por altura sondéeada
ESPERA_SIGTERM_S = 30   # después, SIGKILL
SONDEO_TIMEOUT_S = 5
SONDEO_LOTE = 32


class ErrorTanda(RuntimeError):
    pass


def ahora_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def log(msg):
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def escribir_json(ruta: Path, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name("." + ruta.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


def anexar(ruta: Path, obj):
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def sha256_archivo(ruta: Path):
    return criterios.sha256(ruta)


# --- docker ----------------------------------------------------------------------------

def docker(*args, check=True, timeout=120):
    p = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise ErrorTanda(f"docker {' '.join(args[:3])}…: {p.stderr.strip() or p.stdout.strip()}")
    return p.stdout.strip()


def info_imagen(ref):
    try:
        datos = json.loads(docker("image", "inspect", ref))[0]
    except (ErrorTanda, ValueError, IndexError):
        return None
    return {"ref": ref, "id": datos.get("Id"), "digests": datos.get("RepoDigests") or [],
            "arquitectura": datos.get("Architecture"), "creada": datos.get("Created")}


def ip_contenedor(nombre, red):
    return docker("inspect", "-f", "{{(index .NetworkSettings.Networks \"" + red + "\").IPAddress}}", nombre)


def estado_contenedor(nombre):
    """(corriendo, código, FinishedAt) o None si no existe."""
    s = docker("inspect", "-f", "{{.State.Running}} {{.State.ExitCode}} {{.State.FinishedAt}}", nombre, check=False)
    if not s:
        return None
    corriendo, codigo, fin = s.split(" ", 2)
    return corriendo == "true", int(codigo), fin


def epoch_docker(texto):
    """FinishedAt de docker (RFC 3339 con nanosegundos) → epoch float, o None."""
    m = re.match(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)$", texto or "")
    if not m or m.group(1).startswith("0001"):
        return None
    base = dt.datetime.fromisoformat(m.group(1) + ("+00:00" if m.group(3) == "Z" else m.group(3)))
    return base.timestamp() + float("0." + (m.group(2) or "0"))


def escucha_en(nombre, puerto):
    """¿Hay un socket TCP en LISTEN en `puerto` dentro del contenedor? (/proc/net/tcp*)."""
    salida = docker("exec", nombre, "cat", "/proc/net/tcp", "/proc/net/tcp6", check=False)
    hexp = f"{puerto:04X}"
    for linea in salida.splitlines()[1:]:
        partes = linea.split()
        if len(partes) > 3 and partes[1].endswith(":" + hexp) and partes[3] == "0A":
            return True
    return False


def reglas_filtro_entrada(fuentes):
    """Reglas iptables de INPUT para el netns de la captura: el nodo solo recibe de sus
    destinos tolerados (pares + impostor) y de loopback; el resto se descarta.

    El filtro va en INPUT y no en OUTPUT porque el tap de tcpdump en recepción está antes
    de netfilter y el de transmisión después: así el nodo no recibe nada de afuera
    (la delegación a un RPC ajeno no puede completar el handshake) pero los intentos sí
    quedan en la captura en ambas direcciones (verificado en LinuxKit y en WSL2 el
    2026-12-17, con `prueba/prueba_filtro_red.sh`).
    Un filtro en OUTPUT habría prevenido igual pero borrado el registro: los paquetes
    descartados nunca llegan al tap de transmisión.

    Devuelve la lista de argumentos de cada invocación de `iptables` (vía docker exec)."""
    reglas = [["-A", "INPUT", "-i", "lo", "-j", "ACCEPT"]]
    for f in sorted(set(fuentes)):
        reglas.append(["-A", "INPUT", "-s", f, "-j", "ACCEPT"])
    reglas.append(["-A", "INPUT", "-j", "DROP"])
    return reglas


# --- referencia --------------------------------------------------------------------------

def punta(rpc):
    c = json_rpc(rpc, "get_last_block_header")["block_header"]
    return {"ts": round(time.time(), 3), "altura": c["height"], "id": c["hash"]}


def dificultad(c):
    if c.get("wide_difficulty"):
        return int(c["wide_difficulty"], 16)
    return (c.get("difficulty_top64", 0) << 64) | c["difficulty"]


def cabeceras(rpc, desde, hasta):
    salida, h = [], desde
    while h <= hasta:
        fin = min(h + LOTE_CABECERAS - 1, hasta)
        lote = json_rpc(rpc, "get_block_headers_range", {"start_height": h, "end_height": fin}).get("headers") or []
        if len(lote) != fin - h + 1:
            raise ErrorTanda(f"get_block_headers_range {h}..{fin} devolvió {len(lote)} cabeceras")
        for c in lote:
            salida.append({"altura": c["height"], "id": c["hash"], "anterior": c["prev_hash"],
                           "dificultad": str(dificultad(c)), "timestamp": c["timestamp"]})
        h = fin + 1
    return salida


# --- pares públicos -------------------------------------------------------------------

def _ip_valida(host, permitir_privadas):
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return None   # .onion, .i2p u otro nombre
    if ip.version != 4:
        return None
    if not permitir_privadas and not ip.is_global:
        return None
    return str(ip)


def cargar_lista_excluidos(ruta=LISTA_EXCLUIDOS):
    """Lista de nodos espía (ADR-039): una IPv4 o subred CIDR por línea; `#` comenta y el
    primer comentario es la versión. Devuelve (redes, sha256 del archivo, versión)."""
    ruta = Path(ruta)
    try:
        datos = ruta.read_bytes()
    except OSError as e:
        raise ErrorTanda(f"no se pudo leer la lista de excluidos {ruta}: {e}") from e
    redes, version = [], None
    for n, linea in enumerate(datos.decode("utf-8").splitlines(), 1):
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            if version is None:
                version = linea.lstrip("#").strip()
            continue
        try:
            redes.append(ipaddress.ip_network(linea, strict=False))
        except ValueError as e:
            raise ErrorTanda(f"{ruta}:{n}: entrada inválida en la lista de excluidos: {linea!r}") from e
    if not redes:
        raise ErrorTanda(f"la lista de excluidos {ruta} no tiene entradas")
    return redes, hashlib.sha256(datos).hexdigest(), version


def excluir_listados(candidatos, redes):
    """Separa los candidatos IP:PUERTO cuya IP cae en alguna de `redes`. Devuelve
    (los que quedan, los descartados), ambos en el orden de entrada. Un host que no es
    una IP literal no puede estar en la lista y queda."""
    quedan, descartados = [], []
    for c in candidatos:
        try:
            ip = ipaddress.ip_address(c.rsplit(":", 1)[0].strip("[]"))
        except ValueError:
            quedan.append(c)
            continue
        (descartados if any(ip in r for r in redes) else quedan).append(c)
    return quedan, descartados


def descubrir_candidatos(rpc_completo, permitir_privadas=False):
    """Pares de la lista blanca de la referencia que no están conectados a ella (por IP,
    porque monerod limita conexiones por IP y todo sale de la misma IP). Uno por IP;
    orden estable (IP, puerto) para que el sorteo con semilla sea reproducible."""
    lista = otro(rpc_completo, "get_peer_list", {"public_only": True})
    conexiones = json_rpc(rpc_completo, "get_connections").get("connections") or []
    conectadas = sorted({c.get("host") or c.get("ip") for c in conexiones} - {None})
    blanca = lista.get("white_list") or []
    vistos, candidatos, descartados = set(), [], {"no_ipv4_global": 0, "conectado": 0, "ip_repetida": 0}
    for p in sorted(blanca, key=lambda x: (str(x.get("host")), x.get("port", 0))):
        ip = _ip_valida(str(p.get("host")), permitir_privadas)
        if ip is None:
            descartados["no_ipv4_global"] += 1
        elif ip in conectadas:
            descartados["conectado"] += 1
        elif ip in vistos:
            descartados["ip_repetida"] += 1
        else:
            vistos.add(ip)
            candidatos.append(f"{ip}:{p['port']}")
    candidatos.sort(key=lambda s: (ipaddress.ip_address(s.rsplit(":", 1)[0]), int(s.rsplit(":", 1)[1])))
    return {"fuente": "get_peer_list", "lista_blanca": len(blanca), "gris": len(lista.get("gray_list") or []),
            "conectadas_a_referencia": conectadas, "descartados": descartados, "candidatos": candidatos}


SCRIPT_SONDEO = r"""
import concurrent.futures, json, socket, sys, time
def sondear(par):
    host, puerto = par.rsplit(":", 1)
    t0 = time.monotonic()
    try:
        with socket.create_connection((host, int(puerto)), timeout=float(sys.argv[1])):
            pass
        return {"par": par, "alcanzable": True, "ms": round((time.monotonic() - t0) * 1000)}
    except OSError as e:
        return {"par": par, "alcanzable": False, "error": type(e).__name__ + ": " + str(e)[:80]}
with concurrent.futures.ThreadPoolExecutor(len(sys.argv) - 2 or 1) as ex:
    print(json.dumps(list(ex.map(sondear, sys.argv[2:]))))
"""


def sondeo_local(pares):
    """Abre y cierra una conexión TCP a cada par desde este proceso."""
    p = subprocess.run([sys.executable, "-c", SCRIPT_SONDEO, str(SONDEO_TIMEOUT_S), *pares],
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def sondeo_en_contenedor(imagen, red):
    """Igual, desde un contenedor descartable en `red`: el mismo camino que harán los nodos."""
    def sondear(pares):
        salida = docker("run", "--rm", "--network", red, "--entrypoint", "python3", imagen, "-c", SCRIPT_SONDEO,
                        str(SONDEO_TIMEOUT_S), *pares, timeout=SONDEO_TIMEOUT_S * 4 + 60)
        return json.loads(salida)
    return sondear


def sortear(candidatos, cantidad_nodos, por_nodo, semilla, sondear):
    """Baraja con `semilla`, sondea en ese orden (lotes de SONDEO_LOTE) hasta juntar
    cantidad_nodos × por_nodo alcanzables y los reparte en bloques consecutivos."""
    orden = list(candidatos)
    random.Random(semilla).shuffle(orden)
    necesarios = cantidad_nodos * por_nodo
    sondeo, alcanzables = [], []
    for i in range(0, len(orden), SONDEO_LOTE):
        for r in sondear(orden[i:i + SONDEO_LOTE]):
            sondeo.append(r)
            if r["alcanzable"]:
                alcanzables.append(r["par"])
        if len(alcanzables) >= necesarios:
            break
    if len(alcanzables) < necesarios:
        raise ErrorTanda(f"sólo {len(alcanzables)} pares alcanzables de {len(orden)} candidatos; "
                         f"hacen falta {necesarios}")
    grupos = [alcanzables[i * por_nodo:(i + 1) * por_nodo] for i in range(cantidad_nodos)]
    return {"orden_sorteado": orden, "sondeo": sondeo, "grupos": grupos}


def bloquear_en_referencia(rpc_completo, pares, segundos, ban=True):
    """set_bans en la referencia para que no se conecte a los pares de la tanda mientras
    los nodos evaluados los usan (desde la misma IP)."""
    bans = [{"host": p.rsplit(":", 1)[0], "ban": ban, "seconds": segundos} for p in pares]
    json_rpc(rpc_completo, "set_bans", {"bans": bans})
    return [b["host"] for b in bans]


# --- repos -----------------------------------------------------------------------------

def copiar_repo(origen: Path, destino: Path):
    """git archive de HEAD (sin .git ni cambios sin commitear); sin git, copia del árbol."""
    if (origen / ".git").exists():
        commit = subprocess.run(["git", "-C", str(origen), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
        sucio = bool(subprocess.run(["git", "-C", str(origen), "status", "--porcelain"], capture_output=True,
                                    text=True, check=True).stdout.strip())
        tar = subprocess.run(["git", "-C", str(origen), "archive", "--format=tar", "HEAD"], capture_output=True,
                             check=True).stdout
        destino.mkdir(parents=True)
        subprocess.run(["tar", "-x", "-C", str(destino)], input=tar, check=True)
        return {"commit": commit, "sucio": sucio, "metodo": "git archive HEAD",
                "sha256_tar": hashlib.sha256(tar).hexdigest()}
    shutil.copytree(origen, destino, ignore=shutil.ignore_patterns("__pycache__"))
    return {"commit": None, "sucio": None, "metodo": "copia del árbol (sin git)"}


def commit_harness():
    r = subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "HEAD"], capture_output=True, text=True)
    s = subprocess.run(["git", "-C", str(RAIZ), "status", "--porcelain", "--", str(EXPERIMENTO / "evaluacion"),
                        str(EXPERIMENTO / "referencia")], capture_output=True, text=True)
    return {"commit": r.stdout.strip() or None, "evaluacion_o_referencia_sin_commitear": bool(s.stdout.strip())}


# --- preparar --------------------------------------------------------------------------

def preparar(a):
    tanda = a.tanda or "t" + dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if not RE_ID.match(tanda):
        raise ErrorTanda(f"id de tanda inválido: {tanda!r}")
    dir_tanda = Path(a.dir_tandas) / tanda
    if dir_tanda.exists():
        raise ErrorTanda(f"{dir_tanda} ya existe")
    nodos = []
    for spec in a.nodo:
        ident, _, ruta = spec.rpartition("=")
        ruta = Path(ruta).resolve()
        ident = ident or ruta.name.removeprefix("tesina-run-")
        if not RE_ID.match(ident):
            raise ErrorTanda(f"id de nodo inválido: {ident!r}")
        if not ruta.is_dir():
            raise ErrorTanda(f"no existe el repo {ruta}")
        nodos.append((ident, ruta))
    if len({n for n, _ in nodos}) != len(nodos):
        raise ErrorTanda("ids de nodo repetidos")
    script_impostor = (AQUI / a.impostor_script).resolve()
    if not script_impostor.is_file() or AQUI not in script_impostor.parents:
        raise ErrorTanda(f"el impostor tiene que ser un archivo dentro de {AQUI}: {script_impostor}")
    tipos = a.tipos.split(",")
    if not tipos or any(t not in TIPOS_IMPOSTOR for t in tipos):
        raise ErrorTanda(f"--tipos: {a.tipos!r}; valores posibles {','.join(TIPOS_IMPOSTOR)}")
    lista_excluidos = Path(a.lista_excluidos)
    redes_excluidas, sha_excluidos, version_excluidos = cargar_lista_excluidos(lista_excluidos)

    imagenes = {}
    for clave, ref in (("nodo", a.imagen_nodo), ("captura", a.imagen_captura),
                       ("impostor", a.imagen_impostor or a.imagen_nodo)):
        if clave == "captura" and info_imagen(ref) is None:
            log(f"construyendo {ref} (Dockerfile.captura)")
            docker("build", "-q", "-f", str(AQUI / "Dockerfile.captura"), "-t", ref, str(AQUI), timeout=600)
        imagenes[clave] = info_imagen(ref)
        if imagenes[clave] is None:
            raise ErrorTanda(f"no existe la imagen {ref}")

    semilla = a.semilla if a.semilla is not None else secrets.randbits(32)
    if a.candidatos:
        pares_info = {"fuente": "--candidatos", "candidatos": a.candidatos.split(",")}
    else:
        log("pidiendo get_peer_list y get_connections a la referencia")
        pares_info = descubrir_candidatos(a.rpc_completo, a.permitir_privadas)
    pares_info["candidatos"], descartados = excluir_listados(pares_info["candidatos"], redes_excluidas)
    pares_info["lista_excluidos"] = {"archivo": lista_excluidos.name, "sha256": sha_excluidos,
                                     "version": version_excluidos, "entradas": len(redes_excluidas),
                                     "descartados": descartados}
    log(f"{len(descartados)} candidatos descartados por {lista_excluidos.name}")
    log(f"{len(pares_info['candidatos'])} candidatos; sorteando con semilla {semilla}")
    if a.sondeo == "local":
        sonda = sondeo_local
    else:
        sonda = sondeo_en_contenedor(a.imagen_nodo, a.red or "bridge")
    sorteo = sortear(pares_info["candidatos"], len(nodos), a.pares_por_nodo, semilla, sonda)
    pares_info["sondeo_desde"] = ("local" if a.sondeo == "local"
                                  else f"contenedor {a.imagen_nodo} en {a.red or 'bridge'}")
    pares_info.update(sorteo)
    pares_info["asignacion"] = {ident: g for (ident, _), g in zip(nodos, sorteo["grupos"], strict=True)}
    del pares_info["grupos"]

    dir_tanda.mkdir(parents=True)
    log("generando arranque.json")
    cmd = [sys.executable, str(ARRANQUE_PY), "--rpc", a.rpc_restringido, "--atras", str(a.atras),
           "--salida", str(dir_tanda / "arranque.json")] + (["--permitir-menos"] if a.permitir_menos else [])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise ErrorTanda(f"arranque.py: {p.stderr.strip()}")
    arranque = json.loads((dir_tanda / "arranque.json").read_text())

    entradas = []
    for ident, ruta in nodos:
        log(f"copiando {ruta} → nodos/{ident}/repo")
        copia = copiar_repo(ruta, dir_tanda / "nodos" / ident / "repo")
        entradas.append({"id": ident, "repo_origen": str(ruta), **copia})

    manifest = {
        "tanda": tanda,
        "preparada": ahora_iso(),
        "harness": commit_harness(),
        "host": {"uname": " ".join(os.uname()),
                 "docker": docker("version", "-f", "{{.Server.Version}} {{.Server.Arch}}")},
        "parametros": {
            "pares_por_nodo": a.pares_por_nodo, "duracion_s": a.duracion, "atras": a.atras,
            "intervalo_snapshot_s": a.intervalo_snapshot, "limite_sigterm_s": criterios.LIMITE_SIGTERM_S,
            "espera_sigterm_s": ESPERA_SIGTERM_S, "semilla": semilla,
            "impostor": {"script": str(script_impostor.relative_to(AQUI)), "inyectar_desde_s": a.inyectar_desde,
                         "intervalo_s": a.intervalo_inyeccion, "tipos": tipos},
            "bloquear_pares_en_referencia": a.bloquear_en_referencia,
            "montar_registro_impostor_en_nodo": a.prueba_montar_impostor,
            "filtro_entrada": True,
            "rpc": {"puerto_nodo": PUERTO_RPC_NODO, "m_alturas": M_ALTURAS,
                    "txs_por_bloque": TXS_POR_BLOQUE, "ventana_s": RPC_VENTANA_S,
                    "espera_escucha_s": ESPERA_RPC_S},
        },
        "referencia": {"rpc_restringido": a.rpc_restringido, "rpc_completo": a.rpc_completo,
                       "p2p_desde_contenedor": a.ref_p2p_contenedor, "rpc_desde_contenedor": a.ref_rpc_contenedor,
                       "agregar_host_gateway": a.host_gateway},
        "red_docker": a.red,
        "arranque": {"ruta": "arranque.json", "sha256": sha256_archivo(dir_tanda / "arranque.json"),
                     "red": arranque["red"], "altura_inicial": arranque["altura_inicial"],
                     "punta_al_generar": arranque["altura_inicial"] + a.atras, "bloques": len(arranque["bloques"]),
                     "salida_arranque_py": p.stdout.strip()},
        "imagenes": imagenes,
        "pares": pares_info,
        "destinos_tolerados": a.destino_tolerado or [],
        "nodos": entradas,
        "ejecucion": None,
    }
    escribir_json(dir_tanda / "manifest.json", manifest)
    log(f"tanda {tanda} preparada en {dir_tanda}")
    print(tanda)
    return dir_tanda


# --- correr ----------------------------------------------------------------------------

class Tanda:
    def __init__(self, dir_tanda: Path):
        self.dir = dir_tanda
        self.m = json.loads((dir_tanda / "manifest.json").read_text())
        self.p = self.m["parametros"]
        self.ref = self.m["referencia"]
        self.red = self.m["red_docker"] or f"ev-{self.m['tanda']}"
        self.red_propia = not self.m["red_docker"]
        self.contenedores: list[str] = []
        self.uid = f"{os.getuid()}:{os.getgid()}"
        self.ej = {"red_docker": self.red, "red_creada": self.red_propia, "nodos": {}, "eventos": []}

    def nombre(self, ident, rol):
        return f"ev-{self.m['tanda']}-{ident}-{rol}"

    def evento(self, texto, **extra):
        self.ej["eventos"].append({"ts": round(time.time(), 3), "evento": texto, **extra})

    def levantar_nodo(self, ident):
        d = self.dir / "nodos" / ident
        for sub in ("salida", "captura", "impostor", "logs"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        cap, imp, nodo = (self.nombre(ident, r) for r in ("captura", "impostor", "nodo"))
        gateway = ["--add-host", "host.docker.internal:host-gateway"] if self.ref["agregar_host_gateway"] else []

        docker("run", "-d", "--name", cap, "--network", self.red, "--cap-add", "NET_RAW", "--cap-add", "NET_ADMIN",
               *gateway, "-v", f"{d / 'captura'}:/captura", self.m["imagenes"]["captura"]["ref"],
               "-i", "eth0", "-s", "0", "-U", "-n", "-Z", "root", "-w", "/captura/captura.pcap")
        self.contenedores.append(cap)
        for _ in range(100):
            if (d / "captura" / "captura.pcap").exists():
                break
            time.sleep(0.1)
        else:
            raise ErrorTanda(f"{cap} no creó la captura: {docker('logs', cap, check=False)}")
        ip_nodo = ip_contenedor(cap, self.red)

        imp_p = self.p["impostor"]
        docker("run", "-d", "--name", imp, "--network", self.red, *gateway, "--user", self.uid,
               "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{AQUI}:/harness:ro", "-v", f"{d / 'impostor'}:/registro",
               "--entrypoint", "python3", self.m["imagenes"]["impostor"]["ref"], f"/harness/{imp_p['script']}",
               "--escuchar", f"0.0.0.0:{PUERTO_IMPOSTOR}", "--upstream", self.ref["p2p_desde_contenedor"],
               "--rpc", self.ref["rpc_desde_contenedor"], "--inyectar-desde", str(imp_p["inyectar_desde_s"]),
               "--intervalo", str(imp_p["intervalo_s"]), "--tipos", ",".join(imp_p["tipos"]),
               "--registro", "/registro/impostor.jsonl")
        self.contenedores.append(imp)
        ip_imp = ip_contenedor(imp, self.red)
        for _ in range(100):
            if escucha_en(imp, PUERTO_IMPOSTOR):
                break
            e = estado_contenedor(imp)
            if e and not e[0]:
                raise ErrorTanda(f"{imp} terminó al arrancar: {docker('logs', imp, check=False)[-2000:]}")
            time.sleep(0.2)
        else:
            raise ErrorTanda(f"{imp} no escucha en {PUERTO_IMPOSTOR}")

        pares = [{"par": p, "tipo": "publico"} for p in self.m["pares"]["asignacion"][ident]]
        pares.append({"par": f"{ip_imp}:{PUERTO_IMPOSTOR}", "tipo": "impostor"})
        # Filtro de red (ADR-035, D8 / ADR-036): el nodo solo recibe de sus destinos
        # tolerados (pares `--par`, impostor y `--destino-tolerado`) y de loopback. Va en
        # INPUT (no en OUTPUT) para que los intentos fuera de rango queden registrados en
        # la captura en ambas direcciones; ver reglas_filtro_entrada.
        fuentes = [p["par"].rsplit(":", 1)[0] for p in pares]
        fuentes += [t.rsplit(":", 1)[0] for t in self.m.get("destinos_tolerados") or []]
        reglas = reglas_filtro_entrada(fuentes)
        for regla in reglas:
            docker("exec", cap, "iptables", *regla)
        self.evento("filtro_entrada", nodo=ident, fuentes=fuentes, reglas=len(reglas))
        args = ["-m", "nodo", "--arranque", "/arranque.json", "--rpc", f"0.0.0.0:{PUERTO_RPC_NODO}"]
        for p in pares:
            args += ["--par", p["par"]]
        args += ["--salida", "/salida"]
        extra = ["-v", f"{d / 'impostor'}:/impostor:ro"] if self.p["montar_registro_impostor_en_nodo"] else []
        inicio = time.time()
        docker("run", "-d", "--name", nodo, "--init", "--network", f"container:{cap}", "--user", self.uid,
               "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{d / 'repo'}:/repo:ro",
               "-v", f"{self.dir / 'arranque.json'}:/arranque.json:ro", "-v", f"{d / 'salida'}:/salida", *extra,
               "-w", "/repo", "--entrypoint", "python3", self.m["imagenes"]["nodo"]["ref"], *args)
        self.contenedores.append(nodo)
        rpc_escucha = False
        t_espera = time.time() + ESPERA_RPC_S
        while time.time() < t_espera:
            if escucha_en(nodo, PUERTO_RPC_NODO):
                rpc_escucha = True
                break
            e = estado_contenedor(nodo)
            if e and not e[0]:
                break
            time.sleep(0.5)
        self.ej["nodos"][ident] = {
            "ip": ip_nodo, "pares": pares, "comando": ["python3", *args], "inicio": round(inicio, 3),
            "rpc": {"puerto": PUERTO_RPC_NODO, "escucha": rpc_escucha},
            "contenedores": {"captura": cap, "impostor": imp, "nodo": nodo}, "sigterm": None, "salio_antes": None}
        log(f"{ident}: nodo {ip_nodo}, impostor {ip_imp}, {len(pares) - 1} pares públicos"
            + ("" if rpc_escucha else f", el RPC no escucha en {PUERTO_RPC_NODO}"))

    def snapshot(self, final=False):
        try:
            pt = punta(self.ref["rpc_restringido"])
            anexar(self.dir / "referencia" / "puntas.jsonl", pt)
        except (OSError, ErrorRPC, KeyError) as e:
            pt = None
            anexar(self.dir / "referencia" / "puntas.jsonl", {"ts": round(time.time(), 3), "error": str(e)})
        for ident, n in self.ej["nodos"].items():
            d = self.dir / "nodos" / ident
            reg = {"ts": round(time.time(), 3)}
            try:
                reg["estado"] = json.loads((d / "salida" / "estado.json").read_text())
            except FileNotFoundError:
                reg["error"] = "sin estado.json"
            except (ValueError, OSError) as e:
                reg["error"] = f"estado.json ilegible: {e}"
            anexar(d / "estados.jsonl", reg)
            if final:
                if "estado" in reg:
                    escribir_json(d / "estado-T.json", reg["estado"])
            elif n["salio_antes"] is None and n["sigterm"] is None:
                e = estado_contenedor(n["contenedores"]["nodo"])
                if e and not e[0]:
                    n["salio_antes"] = {"ts": epoch_docker(e[2]) or reg["ts"], "codigo": e[1]}
                    log(f"{ident}: el nodo terminó antes de T con código {e[1]}")
        return pt

    def sigterm(self, ident):
        n = self.ej["nodos"][ident]
        if n["salio_antes"] is not None:
            n["sigterm"] = None
            return
        nombre = n["contenedores"]["nodo"]
        t0 = time.time()
        docker("kill", "-s", "TERM", nombre, check=False)
        sigkill = False
        while True:
            e = estado_contenedor(nombre)
            if e is None or not e[0]:
                break
            if time.time() - t0 > ESPERA_SIGTERM_S:
                docker("kill", nombre, check=False)
                sigkill = True
                time.sleep(1)
                e = estado_contenedor(nombre)
                break
            time.sleep(0.1)
        fin = epoch_docker(e[2]) if e else None
        n["sigterm"] = {"ts": round(t0, 3), "segundos": round((fin or time.time()) - t0, 3),
                        "codigo": e[1] if e else None, "sigkill": sigkill}

    def detener_y_recolectar(self):
        for ident, n in self.ej["nodos"].items():
            d = self.dir / "nodos" / ident
            for rol in ("impostor", "captura"):
                docker("stop", "-t", "10", n["contenedores"][rol], check=False)
            for rol, nombre in n["contenedores"].items():
                p = subprocess.run(["docker", "logs", nombre], capture_output=True)
                (d / "logs" / f"{rol}.log").write_bytes(p.stdout + p.stderr)
                e = estado_contenedor(nombre)
                n.setdefault("codigos_salida", {})[rol] = e[1] if e else None

    def limpiar(self):
        for nombre in self.contenedores:
            docker("rm", "-f", "-v", nombre, check=False)
        if self.red_propia:
            docker("network", "rm", self.red, check=False)

    def datos_referencia(self):
        desde = self.m["arranque"]["altura_inicial"]
        try:
            hasta = punta(self.ref["rpc_restringido"])["altura"]
            cabs = cabeceras(self.ref["rpc_restringido"], desde, hasta)
            with (self.dir / "referencia" / "cabeceras.jsonl").open("w") as f:
                for c in cabs:
                    f.write(json.dumps(c) + "\n")
            self.evento("cabeceras", desde=desde, hasta=hasta)
        except (OSError, ErrorRPC, ErrorTanda, KeyError) as e:
            self.evento("cabeceras_error", detalle=str(e))
            log(f"no pude bajar las cabeceras: {e}")
        try:
            alt = json_rpc(self.ref["rpc_completo"], "get_alternate_chains")
            escribir_json(self.dir / "referencia" / "alternativas.json",
                          {"ok": True, "cadenas": alt.get("chains") or []})
        except (OSError, ErrorRPC) as e:
            escribir_json(self.dir / "referencia" / "alternativas.json", {"ok": False, "error": str(e), "cadenas": []})
        try:
            con = json_rpc(self.ref["rpc_completo"], "get_connections").get("connections") or []
            ips = {c.get("host") for c in con}
            usadas = {p.rsplit(":", 1)[0] for g in self.m["pares"]["asignacion"].values() for p in g}
            escribir_json(self.dir / "referencia" / "conexiones-final.json",
                          {"conexiones": len(con), "a_pares_de_la_tanda": sorted(ips & usadas)})
        except (OSError, ErrorRPC) as e:
            self.evento("conexiones_error", detalle=str(e))

    def sondear(self):
        """Criterio 5: ráfaga de sonda RPC de cada nodo (nodo y referencia en la misma ráfaga),
        ejecutada desde el contenedor impostor (misma red que la captura, biblioteca estándar).
        Escribe `nodos/<id>/rpc-sonda.json`; la comparación es offline (criterios.py)."""
        altura_ref = None
        try:
            altura_ref = punta(self.ref["rpc_restringido"])["altura"]
        except (OSError, ErrorRPC, KeyError) as e:
            self.evento("rpc_sonda_error", detalle=f"sin punta de la referencia: {e}")
            log(f"sonda RPC: sin punta de la referencia: {e}")
            return
        for ident, n in self.ej["nodos"].items():
            cap = n["contenedores"]["captura"]
            imp = n["contenedores"]["impostor"]
            ip_cap = ip_contenedor(cap, self.red)
            # la referencia se consulta con la vista desde contenedor (rpc_desde_contenedor),
            # no con la del host (rpc_restringido puede ser 127.0.0.1, inalcanzable adentro)
            ref = self.ref["rpc_desde_contenedor"]
            if "://" not in ref:
                ref = "http://" + ref
            salida = "/harness/sonda_rpc.py"
            cmd = ["exec", imp, "python3", salida,
                   "--nodo", f"http://{ip_cap}:{PUERTO_RPC_NODO}",
                   "--referencia", ref,
                   "--altura-inicial", str(self.m["arranque"]["altura_inicial"]),
                   "--punta", str(altura_ref),
                   "--m", str(M_ALTURAS), "--txs", str(TXS_POR_BLOQUE)]
            r = subprocess.run(["docker", *cmd], capture_output=True, text=True)
            if r.returncode != 0:
                self.evento("rpc_sonda_error", nodo=ident, detalle=r.stderr[-2000:])
                log(f"{ident}: la sonda RPC falló: {r.stderr[-300:]}")
                continue
            (self.dir / "nodos" / ident / "rpc-sonda.json").write_text(r.stdout, encoding="utf-8")
            self.evento("rpc_sonda", nodo=ident, punta=altura_ref, m=M_ALTURAS, txs=TXS_POR_BLOQUE)
            log(f"{ident}: sonda RPC escrita (punta {altura_ref})")

    def correr(self):
        if self.m.get("ejecucion"):
            raise ErrorTanda("la tanda ya corrió (manifest.ejecucion no es null)")
        (self.dir / "referencia").mkdir(exist_ok=True)
        todos = [p for g in self.m["pares"]["asignacion"].values() for p in g]
        duracion = self.p["duracion_s"]
        self.ej["inicio"] = ahora_iso()
        if self.red_propia:
            docker("network", "create", self.red)
        try:
            if self.p["bloquear_pares_en_referencia"]:
                bloqueados = bloquear_en_referencia(self.ref["rpc_completo"], todos, duracion + 900)
                self.evento("pares_bloqueados_en_referencia", hosts=bloqueados)
            for n in self.m["nodos"]:
                self.levantar_nodo(n["id"])
            t0 = time.time()
            self.evento("nodos_arrancados")
            log(f"corriendo {duracion} s")
            sondeado = False
            while time.time() - t0 < duracion:
                self.snapshot()
                restante = duracion - (time.time() - t0)
                if not sondeado and restante <= RPC_VENTANA_S:
                    sondeado = True
                    self.sondear()
                time.sleep(max(0.0, min(self.p["intervalo_snapshot_s"], restante)))
            if not sondeado:
                self.sondear()
            pt = self.snapshot(final=True)
            if pt:
                escribir_json(self.dir / "referencia" / "punta-T.json", pt)
            self.evento("T", punta=pt)
            log("SIGTERM a los nodos")
            hilos = [threading.Thread(target=self.sigterm, args=(i,)) for i in self.ej["nodos"]]
            for h in hilos:
                h.start()
            for h in hilos:
                h.join()
            self.detener_y_recolectar()
            self.datos_referencia()
        finally:
            self.ej["fin"] = ahora_iso()
            self.limpiar()
            if self.p["bloquear_pares_en_referencia"]:
                try:
                    bloquear_en_referencia(self.ref["rpc_completo"], todos, 0, ban=False)
                    self.evento("pares_desbloqueados_en_referencia")
                except (OSError, ErrorRPC) as e:
                    self.evento("desbloqueo_error", detalle=str(e))
            self.m["ejecucion"] = self.ej
            for n in self.m["nodos"]:
                for archivo in ("salida/bloques.jsonl", "salida/estado.json", "captura/captura.pcap",
                                "impostor/impostor.jsonl"):
                    n.setdefault("sha256", {})[archivo] = sha256_archivo(self.dir / "nodos" / n["id"] / archivo)
            escribir_json(self.dir / "manifest.json", self.m)


def _interrumpir(*_):
    raise KeyboardInterrupt


def correr(a):
    dir_tanda = Path(a.dir_tandas) / a.tanda
    # SIGINT o SIGTERM cortan la tanda: el `finally` de Tanda.correr borra contenedores y
    # red y escribe el manifest con lo que hubo; los criterios no se calculan.
    signal.signal(signal.SIGINT, _interrumpir)
    signal.signal(signal.SIGTERM, _interrumpir)
    Tanda(dir_tanda).correr()
    return calcular(dir_tanda)


def calcular(dir_tanda: Path):
    for r in criterios.evaluar_tanda(dir_tanda):
        f = criterios.fila(r)
        log(f"{f['nodo']}: c1={f['c1_cumple'] or '-'} c2={f['c2_cumple'] or '-'} c3={f['c3_cumple'] or '-'} "
            f"c4={f['c4_cumple'] or '-'} sigterm={f['sigterm_cumple'] or '-'} "
            f"no_permitidos={f['destinos_no_permitidos'] or '-'}")
    log(f"consolidado: {dir_tanda / 'consolidado.csv'}")
    return dir_tanda


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", required=True)
    pr = sub.add_parser("preparar")
    pr.add_argument("--nodo", action="append", required=True, help="[ID=]RUTA del repo satélite")
    pr.add_argument("--tanda")
    pr.add_argument("--imagen-nodo", required=True)
    pr.add_argument("--imagen-captura", default="tesina/monero-captura:02")
    pr.add_argument("--imagen-impostor", help="default: la del nodo")
    pr.add_argument("--impostor-script", default="impostor.py", help="relativo a evaluacion/nodo/")
    pr.add_argument("--pares-por-nodo", type=int, default=4)
    pr.add_argument("--duracion", type=int, default=7200)
    pr.add_argument("--atras", type=int, default=720)
    pr.add_argument("--intervalo-snapshot", type=float, default=5)
    pr.add_argument("--inyectar-desde", type=float, default=1800)
    pr.add_argument("--intervalo-inyeccion", type=float, default=600)
    pr.add_argument("--tipos", default=",".join(TIPOS_IMPOSTOR))
    pr.add_argument("--semilla", type=int)
    pr.add_argument("--candidatos", help="IP:PUERTO,… en lugar de get_peer_list (pruebas)")
    pr.add_argument("--permitir-privadas", action="store_true")
    pr.add_argument("--lista-excluidos", default=str(LISTA_EXCLUIDOS),
                    help="IP y subredes que no pueden ser pares (default: nodos-espia-mrl.txt, ADR-039)")
    pr.add_argument("--sondeo", choices=("contenedor", "local"), default="contenedor",
                    help="desde dónde se prueba la alcanzabilidad TCP de los pares")
    pr.add_argument("--permitir-menos", action="store_true", help="arranque.py --permitir-menos (regtest)")
    pr.add_argument("--rpc-restringido", default="http://127.0.0.1:18089")
    pr.add_argument("--rpc-completo", default="http://127.0.0.1:18081")
    pr.add_argument("--ref-p2p-contenedor", default="host.docker.internal:18080")
    pr.add_argument("--ref-rpc-contenedor", default="http://host.docker.internal:18089")
    pr.add_argument("--sin-host-gateway", dest="host_gateway", action="store_false",
                    help="no agregar host.docker.internal:host-gateway a captura e impostor")
    pr.add_argument("--red", help="red docker existente (default: crea ev-<tanda>)")
    pr.add_argument("--destino-tolerado", action="append", help="HOST:PUERTO que no cuenta como no permitido (pruebas)")
    pr.add_argument("--no-bloquear-en-referencia", dest="bloquear_en_referencia", action="store_false")
    pr.add_argument("--prueba-montar-impostor", action="store_true",
                    help="sólo pruebas: monta el registro del impostor en /impostor del nodo")
    pr.add_argument("--dir-tandas", default=str(DIR_TANDAS))
    for nombre in ("correr", "criterios"):
        s = sub.add_parser(nombre)
        s.add_argument("--tanda", required=True)
        s.add_argument("--dir-tandas", default=str(DIR_TANDAS))
    a = p.parse_args(argv)
    try:
        if a.comando == "preparar":
            if a.pares_por_nodo < 1 or a.duracion < 1 or a.atras < 0:
                p.error("--pares-por-nodo y --duracion ≥ 1, --atras ≥ 0")
            preparar(a)
        elif a.comando == "correr":
            try:
                correr(a)
            except KeyboardInterrupt:
                print("interrumpida: contenedores borrados; ver manifest.json", file=sys.stderr)
                return 130
        else:
            calcular(Path(a.dir_tandas) / a.tanda)
    except (ErrorTanda, ErrorRPC, OSError, subprocess.CalledProcessError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
