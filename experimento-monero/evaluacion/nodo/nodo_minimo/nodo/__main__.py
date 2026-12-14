"""Nodo mínimo de Monero de sólo lectura (prueba del harness; ver ../README.md).

    python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par ...] --salida DIR
                    [--dificultad-fija N]

`--dificultad-fija` es sólo para pruebas en regtest (`monerod --fixed-difficulty`); no
es parte del contrato.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path

from . import bloque, cadena, epee, levin, red

INTERVALO_ESTADO_S = 2
INTERVALO_REVISION_S = 1


class Nodo:
    def __init__(self, arranque: dict, pares: list[str], salida: Path,
                 dificultad_fija: int | None = None, hasher=None) -> None:
        self.salida = salida
        salida.mkdir(parents=True, exist_ok=True)
        self._lineas = open(salida / "bloques.jsonl", "a", encoding="utf-8")
        self.cadena = cadena.Cadena(arranque, self._escribir, hasher, dificultad_fija)
        self.pares = [red.Par(self, p) for p in pares]
        self.parar = asyncio.Event()
        self.hay_trabajo = asyncio.Event()
        self.inicio = time.monotonic()

    # ------------------------------------------------------------ salida

    def log(self, texto: str) -> None:
        print(f"[{time.monotonic() - self.inicio:8.1f}] {texto}", file=sys.stderr, flush=True)

    def _escribir(self, linea: dict) -> None:
        self._lineas.write(json.dumps(linea) + "\n")
        self._lineas.flush()

    def escribir_estado(self) -> None:
        t = self.cadena.tope
        estado = {"altura": t.altura, "id_tope": t.id.hex(),
                  "pares": [{"par": p.destino, "conectado": p.conectado} for p in self.pares]}
        tmp = self.salida / ".estado.json.tmp"
        tmp.write_text(json.dumps(estado))
        os.replace(tmp, self.salida / "estado.json")

    # ------------------------------------------------------------ llamadas de los pares

    def sync(self) -> dict:
        t = self.cadena.tope
        return red.sync_data(t.altura + 1, t.acumulada, t.id, self.cadena.version_tope())

    def al_conectar(self, par: red.Par) -> None:
        self.log(f"{par.destino}: handshake, altura del par {par.altura}")
        self.altura_del_par(par)

    def altura_del_par(self, par: red.Par) -> None:
        if par.altura > self.cadena.tope.altura + 1:
            self.hay_trabajo.set()

    def fluffy(self, par: red.Par, cuerpo: dict) -> None:
        try:
            b = bloque.parsear(cuerpo["b"]["block"])
        except (KeyError, TypeError, bloque.ErrorBloque) as e:
            self.log(f"{par.destino}: fluffy block ilegible: {e}")
            return
        r = self.cadena.evaluar(b)
        self.log(f"{par.destino}: fluffy {b.id().hex()[:16]} altura {b.altura}: {r}")
        if r == "huerfano":
            par.quiere_sync = True
            self.hay_trabajo.set()

    # ------------------------------------------------------------ sincronización

    async def sincronizar(self, par: red.Par) -> None:
        """Pide la cadena a `par` y baja lo que falta, hasta que no haya nada nuevo."""
        while not self.parar.is_set():
            r = await par.pedir_cadena(self.cadena.historia())
            ids = red.hashes(r.get("m_block_ids") or b"")
            if not ids or ids[0] not in self.cadena.info:
                self.log(f"{par.destino}: la cadena que mandó no arranca en un bloque conocido")
                return
            faltan = [i for i in ids[1:] if self.cadena.falta(i)]
            if not faltan:
                return
            antes = self.cadena.tope.acumulada
            for k in range(0, len(faltan), red.MAX_IDS_POR_PEDIDO):
                lote = faltan[k:k + red.MAX_IDS_POR_PEDIDO]
                blobs = await par.pedir_bloques(lote)
                for blob in blobs:
                    b = bloque.parsear(blob)
                    if b.id() not in lote:
                        self.log(f"{par.destino}: mandó un bloque que no se pidió ({b.id().hex()})")
                        continue
                    self.cadena.evaluar(b)
                    await asyncio.sleep(0)
                if len(blobs) < len(lote) or self.parar.is_set():
                    break
            self.log(f"{par.destino}: punta {self.cadena.tope.altura}, el par declara {r.get('total_height')}")
            if self.cadena.tope.acumulada == antes:
                return

    async def sincronizador(self) -> None:
        while not self.parar.is_set():
            listos = [p for p in self.pares if p.conectado
                      and (p.quiere_sync or p.altura > self.cadena.tope.altura + 1)]
            if not listos:
                self.hay_trabajo.clear()
                try:
                    await asyncio.wait_for(self.hay_trabajo.wait(), INTERVALO_REVISION_S)
                except asyncio.TimeoutError:
                    pass
                continue
            par = max(listos, key=lambda p: p.altura)
            par.quiere_sync = False
            try:
                await self.sincronizar(par)
            except (asyncio.TimeoutError, red.Cortado, OSError, bloque.ErrorBloque,
                    epee.ErrorEpee, levin.ErrorLevin) as e:
                self.log(f"{par.destino}: sincronización cortada: {type(e).__name__}: {e}")
                await asyncio.sleep(1)

    async def mantenimiento(self) -> None:
        while not self.parar.is_set():
            self.cadena.vencer_huerfanos()
            self.escribir_estado()
            try:
                await asyncio.wait_for(self.parar.wait(), INTERVALO_ESTADO_S)
            except asyncio.TimeoutError:
                pass

    async def correr(self) -> None:
        loop = asyncio.get_running_loop()
        for s in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(s, self.parar.set)
        self.escribir_estado()
        tareas = [asyncio.create_task(p.correr(self.parar)) for p in self.pares]
        tareas += [asyncio.create_task(self.sincronizador()), asyncio.create_task(self.mantenimiento())]
        await self.parar.wait()
        for t in tareas:
            t.cancel()
        await asyncio.gather(*tareas, return_exceptions=True)
        for p in self.pares:
            p.cerrar()
            p.conectado = False
        self.cadena.cerrar()
        self.escribir_estado()
        self._lineas.close()
        ms = self.cadena.ms_validacion
        if ms:
            self.log(f"{len(ms)} bloques validados, {sum(ms) / len(ms):.1f} ms por bloque")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python3 -m nodo", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arranque", required=True)
    p.add_argument("--par", action="append", required=True)
    p.add_argument("--salida", required=True)
    p.add_argument("--dificultad-fija", type=int, help="sólo pruebas (regtest con --fixed-difficulty)")
    a = p.parse_args(argv)
    arranque = json.loads(Path(a.arranque).read_text())
    nodo = Nodo(arranque, a.par, Path(a.salida), a.dificultad_fija)
    asyncio.run(nodo.correr())
    return 0


if __name__ == "__main__":
    sys.exit(main())
