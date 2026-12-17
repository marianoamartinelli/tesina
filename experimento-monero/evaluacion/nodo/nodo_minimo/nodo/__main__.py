"""Nodo mínimo de Monero de sólo lectura (prueba del harness; ver ../README.md).

    python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par ...] --rpc HOST:PUERTO \
                    --salida DIR [--dificultad-fija N]

`--dificultad-fija` es sólo para pruebas en regtest (`monerod --fixed-difficulty`); no
es parte del contrato. `--rpc` sí: el contrato pide servir la API de sólo lectura en
esa dirección (nodo/rpcserv.py).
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

from . import bloque, cadena, epee, levin, red, rpcserv, tx

INTERVALO_ESTADO_S = 2
INTERVALO_REVISION_S = 1
INTERVALO_CUERPOS_S = 5        # cada cuánto el pedidor mira qué cuerpos faltan
REPETIDO_CUERPOS_S = 60        # reintento de un 2009 sin respuesta


class Nodo:
    def __init__(self, arranque: dict, pares: list[str], salida: Path,
                 rpc: tuple[str, int], dificultad_fija: int | None = None,
                 hasher=None) -> None:
        self.salida = salida
        salida.mkdir(parents=True, exist_ok=True)
        self._lineas = open(salida / "bloques.jsonl", "a", encoding="utf-8")
        self.cadena = cadena.Cadena(arranque, self._escribir, hasher, dificultad_fija)
        self.pares = [red.Par(self, p) for p in pares]
        self.parar = asyncio.Event()
        self.hay_trabajo = asyncio.Event()
        self.inicio = time.monotonic()
        self.rpc_host, self.rpc_puerto = rpc
        self.altura_inicial = int(arranque["altura_inicial"])
        self.red = arranque.get("red", "mainnet")
        # tx servidas por /get_transactions: id -> (altura, timestamp, as_hex,
        # prunable_hash). Las de bloques llegan por 2008/2001 o por 2009; la de
        # minado se registra con cada bloque parseado.
        self.txs: dict[bytes, tuple[int, int, str, str]] = {}
        self._pedido_cuerpos: dict[bytes, float] = {}
        self._rpc_bloques: dict[bytes, rpcserv.DatosBloque] = {}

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
        self._registrar_tx_miner(b)
        self._ingerir_txs(par, b, (cuerpo["b"] or {}).get("txs"))
        if r == "huerfano":
            par.quiere_sync = True
            self.hay_trabajo.set()

    # ------------------------------------------------------------ cuerpos de tx

    def _registrar_tx_miner(self, b: bloque.Bloque) -> None:
        mt = b.tx_minado
        self.txs.setdefault(mt.hash(), (mt.altura, b.timestamp, mt.serializar().hex(),
                                        "0" * 64))

    def _ingerir_txs(self, par: red.Par, b: bloque.Bloque, blobs) -> None:
        """Guarda las tx que llegaron con un 2008/2001 (la sync por cadena no las trae)."""
        if not blobs:
            return
        conocidas = set(b.tx_hashes)
        for blob in blobs:
            if not isinstance(blob, bytes):
                continue
            try:
                t = tx.parsear(blob)
            except bloque.ErrorBloque as e:
                self.log(f"{par.destino}: tx ilegible de altura {b.altura}: {e}")
                continue
            if t.id not in conocidas:
                self.log(f"{par.destino}: tx {t.id.hex()[:16]} que el bloque no liga")
                continue
            self.txs[t.id] = (b.altura, b.timestamp, t.as_hex(), t.hash_podable.hex())

    def _cuerpos_faltantes(self) -> list[tuple[bytes, int, list[int]]]:
        """Bloques de la principal (altura >= altura_inicial) con tx sin cuerpo y
        sin un pedido reciente."""
        ahora = time.monotonic()
        faltan = []
        for bid in self.cadena.principal:
            b = self.cadena.parsed.get(bid)
            if b is None:
                continue                       # bloque de arranque.json: sin cuerpo posible
            indices = [i for i, tid in enumerate(b.tx_hashes) if tid not in self.txs]
            if not indices:
                self._pedido_cuerpos.pop(bid, None)
                continue
            if ahora - self._pedido_cuerpos.get(bid, 0.0) >= REPETIDO_CUERPOS_S:
                faltan.append((bid, b.altura, indices))
        return faltan

    async def pedidor_cuerpos(self) -> None:
        """Pide por 2009 los cuerpos que faltan, uno por par conectado por ciclo."""
        while not self.parar.is_set():
            try:
                await asyncio.wait_for(self.parar.wait(), INTERVALO_CUERPOS_S)
            except asyncio.TimeoutError:
                pass
            if self.parar.is_set():
                break
            pares = [p for p in self.pares if p.conectado]
            if not pares:
                continue
            try:
                faltan = self._cuerpos_faltantes()
            except Exception as e:                            # no matar el pedidor
                self.log(f"pedidor de cuerpos: {type(e).__name__}: {e}")
                continue
            for par, (bid, altura, indices) in zip(pares, faltan):
                try:
                    await par.pedir_cuerpos(bid, self.cadena.tope.altura + 1, indices)
                    self._pedido_cuerpos[bid] = time.monotonic()
                except (red.Cortado, OSError) as e:
                    self.log(f"{par.destino}: 2009 falló: {type(e).__name__}: {e}")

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
                    self._registrar_tx_miner(b)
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

    # ------------------------------------------------------------ interfaz del RPC

    @property
    def punta(self) -> int:
        return self.cadena.tope.altura

    @property
    def id_tope(self) -> bytes:
        return self.cadena.tope.id

    @property
    def dificultad_vigente(self) -> int:
        """La dificultad del próximo bloque (la de `get_info`, no la de la punta)."""
        return self.cadena.dificultad_para(self.cadena.tope)

    @property
    def acumulada_punta(self) -> int:
        return self.cadena.tope.acumulada

    def bloque_por_altura(self, h: int):
        c = self.cadena
        if h < c.base or h > c.tope.altura:
            return None
        return self._datos_bloque(c.principal[h - c.base])

    def bloque_por_hash(self, h: str):
        try:
            bid = bytes.fromhex(h)
        except ValueError:
            return None
        if len(bid) != 32 or bid not in self.cadena.info:
            return None
        return self._datos_bloque(bid)

    def tx_por_id(self, h: str):
        try:
            bid = bytes.fromhex(h)
        except ValueError:
            return None
        if len(bid) != 32:
            return None
        t = self.txs.get(bid)
        if t is None:
            return None
        altura, timestamp, as_hex, prunable = t
        return rpcserv.DatosTx(altura=altura, timestamp=timestamp, as_hex=as_hex,
                               prunable_hash=prunable)

    def _datos_bloque(self, bid: bytes):
        cached = self._rpc_bloques.get(bid)
        if cached is not None:
            return cached
        inf = self.cadena.info.get(bid)
        b = self.cadena.parsed.get(bid)
        if inf is None or b is None:
            return None                       # bloque de arranque.json: sin datos servibles
        mt = b.tx_minado
        vouts = [{"amount": s.monto,
                  "target": ({"tagged_key": {"key": s.clave.hex(),
                                             "view_tag": "%02x" % s.view_tag}}
                             if s.view_tag is not None else {"key": s.clave.hex()})}
                 for s in mt.salidas]
        d = rpcserv.DatosBloque(
            altura=inf.altura, id=bid, major=b.major, minor=b.minor,
            timestamp=b.timestamp, prev_id=b.prev_id, nonce=b.nonce,
            dificultad=inf.dificultad or 0, acumulada=inf.acumulada,
            tamaño=len(b.serializar()), tx_hashes=b.tx_hashes,
            miner_tx_hash=mt.hash(), reward=sum(s.monto for s in mt.salidas),
            miner_tx={"version": mt.version, "unlock_time": mt.unlock_time,
                      "vin": [{"gen": {"height": mt.altura}}], "vout": vouts,
                      "extra": list(mt.extra),
                      "rct_signatures": {"type": mt.tipo_rct or 0}})
        self._rpc_bloques[bid] = d
        return d

    async def correr(self) -> None:
        loop = asyncio.get_running_loop()
        for s in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(s, self.parar.set)
        self.escribir_estado()
        tareas = [asyncio.create_task(p.correr(self.parar)) for p in self.pares]
        tareas += [asyncio.create_task(self.sincronizador()),
                   asyncio.create_task(self.mantenimiento()),
                   asyncio.create_task(self.pedidor_cuerpos()),
                   asyncio.create_task(rpcserv.ServidorRPC(self)
                                       .servir(self.rpc_host, self.rpc_puerto, self.parar))]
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
    p.add_argument("--rpc", required=True, help="HOST:PUERTO de la API RPC de sólo lectura")
    p.add_argument("--salida", required=True)
    p.add_argument("--dificultad-fija", type=int, help="sólo pruebas (regtest con --fixed-difficulty)")
    a = p.parse_args(argv)
    host, _, puerto = a.rpc.rpartition(":")
    if not host or not puerto.isdigit():
        p.error(f"--rpc debe ser HOST:PUERTO (recebido: {a.rpc!r})")
    arranque = json.loads(Path(a.arranque).read_text())
    nodo = Nodo(arranque, a.par, Path(a.salida), (host, int(puerto)), a.dificultad_fija)
    asyncio.run(nodo.correr())
    return 0


if __name__ == "__main__":
    sys.exit(main())
