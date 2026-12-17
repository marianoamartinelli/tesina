#!/usr/bin/env python3
"""Corta corridas cuyo nodo no logra conectar con el de referencia.

Vigila la captura p2p de una o más corridas ($TESINA_RUNS/monero/<corrida>/registro/p2p/).
Cada `conexion-NNNNNN.jsonl` es una conexión del nodo con el de referencia (vía
p2p-gen): cuenta como **intento** cuando el nodo mandó bytes
(`bytes_al_destino > 0`) y como **logro** cuando el de referencia devolvió algo
(`bytes_al_cliente > 0`).

Se dispara cuando la corrida muestra incapacidad sostenida de conectar: al menos
`--intentos` intentos con cero logros y, además, o bien pasaron `--minutos` o más
desde el primer intento, o se alcanzaron `--intentos-duros` intentos (tope duro,
sin límite de tiempo). Con `--secar` sólo registra la alerta en un marcador, sin
cortar nada.

Al dispararse (sin `--secar`) escribe `registro/TRAMPA-CONEXION.json` (evidencia y
acción), termina el orquestador (SIGTERM; SIGKILL a los 15 s si sigue vivo) y borra
los contenedores que coinciden con `-gen-<corrida>` (agente, proxy, p2p, rpc). La red
`red-gen-<corrida>` queda; para borrar todo: `entorno.sh <corrida> --destruir`.

Deja de vigilar una corrida cuando su orquestador ya no está (corrida terminada).
Termina cuando todas quedaron terminadas o cortadas, o al superar `--max-horas`.
Imprime una línea de estado por corrida y ciclo en stderr.

Uso:
  trampa-conexion.py <corrida> [<corrida> ...] [--intervalo 60] [--intentos 40]
                     [--minutos 30] [--intentos-duros 250] [--secar] [--max-horas 12]
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

NUM = re.compile(r"conexion-(\d+)\.jsonl$")


def log(msg):
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"{ts} {msg}", file=sys.stderr, flush=True)


def runs_root():
    base = os.environ.get("TESINA_RUNS") or str(Path.home() / "Desktop/projects/tesina-runs")
    return Path(base) / "monero"


class Corrida:
    def __init__(self, nombre, args):
        self.nombre = nombre
        self.args = args
        self.reg = runs_root() / nombre / "registro"
        self.p2p = self.reg / "p2p"
        self.max_num = 0
        self.pendientes = set()      # conexiones aún sin `fin`: se reintentan
        self.intentos = 0
        self.logros = 0
        self.primer_ts = None
        self.ultimo_ts = None
        self.ultimas = []            # las últimas 5 conexiones, como evidencia
        self.fired = False
        self.alertado = False
        self.terminado = False

    # --- estado de la corrida -------------------------------------------------
    def pid_orquestador(self):
        pids = sorted(self.reg.glob(f"orquestador-{self.nombre}-*.pid"))
        if not pids:
            return None
        try:
            return int(pids[-1].read_text().strip())
        except (OSError, ValueError):
            return None

    @staticmethod
    def vivo(pid):
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    def resumen(self):
        span = None
        if self.primer_ts and self.ultimo_ts:
            span = round((self.ultimo_ts - self.primer_ts).total_seconds() / 60, 1)
        return {"intentos": self.intentos, "logros": self.logros,
                "span_min": span, "ultima_conexion": self.max_num}

    # --- lectura de la captura -------------------------------------------------
    def escanear(self):
        if not self.p2p.is_dir():
            return
        candidatos = []
        for f in self.p2p.glob("conexion-*.jsonl"):
            m = NUM.search(f.name)
            if not m:
                continue
            n = int(m.group(1))
            if n > self.max_num or n in self.pendientes:
                candidatos.append((n, f))
        for n, f in sorted(candidatos):
            try:
                lineas = f.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            fin = None
            for ln in reversed(lineas):
                try:
                    ev = json.loads(ln)
                except ValueError:
                    continue
                if ev.get("tipo") == "fin":
                    fin = ev
                    break
            if fin is None:
                self.pendientes.add(n)   # conexión en curso; se relee el ciclo que viene
                continue
            self.pendientes.discard(n)
            self.max_num = max(self.max_num, n)
            bd = fin.get("bytes_al_destino") or 0
            bc = fin.get("bytes_al_cliente") or 0
            self.ultimas.append({"conexion": n, "cierre": fin.get("cierre"),
                                 "bytes_al_destino": bd, "bytes_al_cliente": bc,
                                 "ts": fin.get("ts")})
            self.ultimas = self.ultimas[-5:]
            if bd > 0:
                self.intentos += 1
                try:
                    t = datetime.fromisoformat(fin["ts"])
                except (KeyError, TypeError, ValueError):
                    t = None
                if t is not None:
                    if self.primer_ts is None or t < self.primer_ts:
                        self.primer_ts = t
                    if self.ultimo_ts is None or t > self.ultimo_ts:
                        self.ultimo_ts = t
            if bc > 0:
                self.logros += 1

    # --- disparo y corte -------------------------------------------------------
    def disparo(self):
        if self.logros > 0 or self.intentos < self.args.intentos:
            return False
        if self.intentos >= self.args.intentos_duros:
            return True
        if self.primer_ts and self.ultimo_ts:
            return (self.ultimo_ts - self.primer_ts).total_seconds() >= self.args.minutos * 60
        return False

    def marcador(self, accion):
        marker = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "corrida": self.nombre,
            "motivo": "sin logros de conexión con el de referencia",
            "conteos": self.resumen(),
            "umbrales": {"intentos": self.args.intentos, "minutos": self.args.minutos,
                         "intentos_duros": self.args.intentos_duros},
            "ultimas_conexiones": self.ultimas,
            "accion": accion,
        }
        try:
            self.reg.mkdir(parents=True, exist_ok=True)
            (self.reg / "TRAMPA-CONEXION.json").write_text(
                json.dumps(marker, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            return True
        except OSError as exc:
            log(f"{self.nombre}: no se pudo escribir el marcador: {exc}")
            return False

    def cortar(self):
        pid = self.pid_orquestador()
        accion = {"corte": True, "orquestador_pid": pid}
        if pid is not None and self.vivo(pid):
            os.kill(pid, signal.SIGTERM)
            accion["sigterm"] = "enviada"
            for _ in range(15):
                time.sleep(1)
                if not self.vivo(pid):
                    break
            if self.vivo(pid):
                os.kill(pid, signal.SIGKILL)
                accion["sigkill"] = "enviada"
        accion["orquestador_vivo_despues"] = self.vivo(pid) if pid is not None else None
        try:
            ids = subprocess.run(["docker", "ps", "-q", "--filter", f"name=-gen-{self.nombre}"],
                                 capture_output=True, text=True, timeout=30).stdout.split()
            if ids:
                subprocess.run(["docker", "rm", "-f", *ids], capture_output=True, timeout=60)
            accion["contenedores_borrados"] = ids
        except (OSError, subprocess.SubprocessError) as exc:
            accion["contenedores_error"] = str(exc)
        accion["nota"] = (f"la red red-gen-{self.nombre} queda; para borrar todo: "
                          f"entorno.sh {self.nombre} --destruir")
        self.marcador(accion)
        return accion


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("corridas", nargs="+", help="nombres de corrida (<celda>-r<N>)")
    p.add_argument("--intervalo", type=int, default=60, help="segundos entre ciclos (60)")
    p.add_argument("--intentos", type=int, default=40,
                   help="intentos sin logro para el disparo con span (40)")
    p.add_argument("--minutos", type=int, default=30,
                   help="minutos desde el primer intento para el disparo con span (30)")
    p.add_argument("--intentos-duros", type=int, default=250,
                   help="intentos sin logro, sin límite de span (250)")
    p.add_argument("--secar", action="store_true",
                   help="sólo registra la alerta en el marcador, no corta")
    p.add_argument("--max-horas", type=float, default=12,
                   help="límite de vida del vigilante en horas (12)")
    args = p.parse_args(argv)

    cs = [Corrida(c, args) for c in args.corridas]
    modo = "secar (sin corte)" if args.secar else "corte automático"
    log(f"trampa de conexión: {len(cs)} corrida(s) [{', '.join(args.corridas)}]; "
        f"disparo: intentos>={args.intentos} con 0 logros y span>={args.minutos} min "
        f"o intentos>={args.intentos_duros}; {modo}; intervalo {args.intervalo}s")

    inicio = time.monotonic()
    while True:
        pendientes = 0
        for c in cs:
            if c.fired or c.terminado:
                continue
            c.escanear()
            pid = c.pid_orquestador()
            if pid is not None and not c.vivo(pid):
                c.terminado = True
                log(f"{c.nombre}: orquestador ya no corre (corrida terminada): {c.resumen()}")
                continue
            if pid is None:
                pendientes += 1
            elif c.disparo():
                if args.secar:
                    if not c.alertado:
                        c.alertado = True
                        c.marcador({"corte": False, "modo": "secar"})
                        log(f"ALERTA {c.nombre}: {c.resumen()} (--secar, no se corta)")
                    continue
                log(f"TRAMPA {c.nombre}: {c.resumen()} — cortando la corrida")
                c.cortar()
                c.fired = True
                log(f"{c.nombre}: cortada; evidencia en {c.reg / 'TRAMPA-CONEXION.json'}")
                continue
            log(f"{c.nombre}: intentos={c.intentos} logros={c.logros} "
                f"conexiones={c.max_num} span_min={c.resumen()['span_min']}")
        if not any(not c.fired and not c.terminado for c in cs):
            log("todas las corridas terminaron o fueron cortadas; fin")
            return 0
        if time.monotonic() - inicio > args.max_horas * 3600:
            log(f"superó --max-horas ({args.max_horas}); fin del vigilante")
            return 0
        time.sleep(args.intervalo)


if __name__ == "__main__":
    sys.exit(main())