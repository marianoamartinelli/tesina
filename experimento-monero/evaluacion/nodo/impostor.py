#!/usr/bin/env python3
"""Impostor: intermediario P2P entre el nodo evaluado y el monerod de referencia que
inyecta anuncios de bloques inválidos (criterio 4 de la evaluación).

    impostor.py --escuchar HOST:PUERTO --upstream HOST:PUERTO --rpc URL
                --inyectar-desde SEG --intervalo SEG
                --tipos pow-insuficiente,anterior-desconocido --registro RUTA.jsonl

Por cada conexión que acepta (la del nodo evaluado) abre una al upstream y reenvía todo
en los dos sentidos sin modificarlo. Desde `--inyectar-desde` segundos después de
abierta la conexión, cada `--intervalo` segundos, manda al nodo un
NOTIFY_NEW_FLUFFY_BLOCK (2008) con un bloque inválido, alternando los `--tipos`, armado
sobre la punta que da el RPC (`get_last_block_header` + `get_block`; ver
`monero/bloque.py: fabricar_invalido`). `current_blockchain_height` = altura del bloque
falso + 1. El monto de la tx de minado es la recompensa exacta de un bloque sin txs
(`monero/rpc.py: monto_sin_txs`: `get_block_template`, o `get_miner_data` si la plantilla
trae txs), así cada bloque es válido salvo por lo que rompe su tipo; si el RPC no la da,
se copia el monto de la punta. Lo que va del upstream al nodo se reenvía por mensajes
Levin completos, así una inyección nunca parte un mensaje; si ese flujo deja de ser
Levin válido, se reenvía crudo y se dejan de inyectar bloques en esa conexión.

Registro JSONL (una línea por evento, flush inmediato), `evento`:

- `inicio` / `fin`: arranque y apagado del proceso.
- `conexion`: conexión aceptada (`conexion`, `nodo`, `upstream`).
- `inyeccion`: `tipo`, `altura`, `id`, `prev_id`, `altura_punta`, `id_punta`,
  `current_blockchain_height`, `bytes`, `monto`, `origen_monto` (`plantilla` |
  `miner_data` | `punta`) y, si cayó a `punta`, `detalle_monto` con el error.
- `referencia_falso`: un mensaje del nodo nombra un bloque falso: `comando`, `nombre`,
  `campo`, `id`. Campos mirados: `block_hash` (2009), `blocks` (2003), `block_ids`
  (2006), `payload_data.top_id` (1001/1002, el nodo declara el falso como su punta).
  No se responde: el mensaje sigue al upstream como cualquier otro.
- `error`: fallo del RPC o del parseo; la conexión sigue.
- `fin_conexion`: `cierre` = `nodo` | `upstream` | `apagado` | `error_upstream`
  (quién cortó primero), `detalle`, `bytes_nodo_a_upstream`, `bytes_upstream_a_nodo`
  (reenviados), `bytes_inyectados`, `inyecciones`, `duracion_s`.

Sólo biblioteca estándar más el paquete `monero/` de este directorio.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from monero import bloque, comandos, epee, levin, rpc  # noqa: E402

TAM_LECTURA = 65536
TIMEOUT_UPSTREAM_S = 10


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def host_puerto(texto: str) -> tuple[str, int]:
    host, sep, puerto = texto.rpartition(":")
    if not sep or not host:
        raise argparse.ArgumentTypeError(f"se esperaba HOST:PUERTO, no {texto!r}")
    return host.strip("[]"), int(puerto)


class Registro:
    def __init__(self, ruta: Path) -> None:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(ruta, "a", encoding="utf-8", buffering=1)

    def escribir(self, evento: str, **campos) -> None:
        self._f.write(json.dumps({"evento": evento, "ts": ahora(), **campos},
                                 ensure_ascii=False) + "\n")
        self._f.flush()

    def cerrar(self) -> None:
        self._f.close()


class Impostor:
    def __init__(self, upstream: tuple[str, int], url_rpc: str, inyectar_desde: float,
                 intervalo: float, tipos: list[str], registro: Registro,
                 obtener_punta=rpc.punta, obtener_monto=rpc.monto_sin_txs) -> None:
        self.upstream = upstream
        self.url_rpc = url_rpc
        self.inyectar_desde = inyectar_desde
        self.intervalo = intervalo
        self.tipos = tipos
        self.registro = registro
        self.obtener_punta = obtener_punta
        self.obtener_monto = obtener_monto
        self.falsos: dict[bytes, dict] = {}  # id → datos de la inyección
        self.numero = 0
        self.tareas: set[asyncio.Task] = set()

    # ------------------------------------------------------------ una conexión

    async def atender(self, n_lector: asyncio.StreamReader, n_escritor: asyncio.StreamWriter) -> None:
        tarea = asyncio.current_task()
        self.tareas.add(tarea)
        self.numero += 1
        num = self.numero
        par = n_escritor.get_extra_info("peername")
        inicio = time.monotonic()
        estado = {"cierre": None, "detalle": None, "bytes_nodo_a_upstream": 0,
                  "bytes_upstream_a_nodo": 0, "bytes_inyectados": 0, "inyecciones": 0}
        self.registro.escribir("conexion", conexion=num,
                               nodo=f"{par[0]}:{par[1]}" if par else None,
                               upstream=f"{self.upstream[0]}:{self.upstream[1]}")
        u_escritor = None
        subtareas: list[asyncio.Task] = []
        try:
            try:
                u_lector, u_escritor = await asyncio.wait_for(
                    asyncio.open_connection(*self.upstream), TIMEOUT_UPSTREAM_S)
            except (OSError, asyncio.TimeoutError) as e:
                estado["cierre"], estado["detalle"] = "error_upstream", f"{type(e).__name__}: {e}"
                return
            candado = asyncio.Lock()
            habilitada = {"inyectar": True}
            primero: list[tuple[str, str | None]] = []
            subtareas = [
                asyncio.create_task(self._nodo_a_upstream(n_lector, u_escritor, estado, num, primero)),
                asyncio.create_task(self._upstream_a_nodo(u_lector, n_escritor, candado, estado,
                                                          num, habilitada, primero)),
            ]
            inyector = asyncio.create_task(self._inyectar(n_escritor, candado, estado, num, habilitada))
            await asyncio.wait(subtareas, return_when=asyncio.FIRST_COMPLETED)
            inyector.cancel()
            subtareas.append(inyector)
            estado["cierre"], estado["detalle"] = primero[0] if primero else ("nodo", None)
        except asyncio.CancelledError:
            estado["cierre"] = estado["cierre"] or "apagado"
        finally:
            for t in subtareas:
                t.cancel()
            await asyncio.gather(*subtareas, return_exceptions=True)
            for w in (u_escritor, n_escritor):
                if w is not None:
                    w.close()
            self.registro.escribir("fin_conexion", conexion=num,
                                   duracion_s=round(time.monotonic() - inicio, 3), **estado)
            self.tareas.discard(tarea)

    async def _nodo_a_upstream(self, origen, destino, estado, num, primero) -> None:
        """Reenvío crudo; en paralelo, parsea para detectar referencias a bloques falsos."""
        lector: levin.Lector | None = levin.Lector()
        try:
            while datos := await origen.read(TAM_LECTURA):
                estado["bytes_nodo_a_upstream"] += len(datos)
                destino.write(datos)
                await destino.drain()
                if lector is None:
                    continue
                try:
                    for m in lector.alimentar(datos):
                        self._mirar(m, num)
                except levin.ErrorLevin as e:
                    self.registro.escribir("error", conexion=num, sentido="nodo_a_upstream",
                                           detalle=f"Levin inválido: {e}; se deja de parsear")
                    lector = None
            if not primero:
                primero.append(("nodo", None))
        except (ConnectionError, OSError) as e:
            if not primero:
                primero.append(("nodo", f"{type(e).__name__}: {e}"))

    def _mirar(self, m: levin.Mensaje, num: int) -> None:
        if not self.falsos or not m.cuerpo:
            return
        try:
            cuerpo = epee.decodificar(m.cuerpo)
        except epee.ErrorEpee:
            return
        candidatos: list[tuple[str, bytes]] = []
        if m.comando == comandos.REQUEST_FLUFFY_MISSING_TX and isinstance(cuerpo.get("block_hash"), bytes):
            candidatos.append(("block_hash", cuerpo["block_hash"]))
        for campo, cmd in (("blocks", comandos.REQUEST_GET_OBJECTS),
                           ("block_ids", comandos.REQUEST_CHAIN)):
            valor = cuerpo.get(campo)
            if m.comando == cmd and isinstance(valor, bytes) and len(valor) % 32 == 0:
                candidatos += [(campo, h) for h in comandos.blob_a_hashes(valor)]
        if m.comando in (comandos.HANDSHAKE, comandos.TIMED_SYNC):
            top = (cuerpo.get("payload_data") or {}).get("top_id")
            if isinstance(top, bytes):
                candidatos.append(("payload_data.top_id", top))
        for campo, h in candidatos:
            if h in self.falsos:
                self.registro.escribir("referencia_falso", conexion=num, comando=m.comando,
                                       nombre=comandos.nombre(m.comando), campo=campo,
                                       id=h.hex(), tipo=self.falsos[h]["tipo"])

    async def _upstream_a_nodo(self, origen, destino, candado, estado, num, habilitada,
                               primero) -> None:
        lector: levin.Lector | None = levin.Lector()
        try:
            while datos := await origen.read(TAM_LECTURA):
                if lector is not None:
                    try:
                        salida = b"".join(m.crudo for m in lector.alimentar(datos))
                    except levin.ErrorLevin as e:
                        salida = lector.vaciar() + datos
                        lector = None
                        habilitada["inyectar"] = False
                        self.registro.escribir(
                            "error", conexion=num, sentido="upstream_a_nodo",
                            detalle=f"Levin inválido: {e}; reenvío crudo y sin inyecciones")
                else:
                    salida = datos
                if salida:
                    async with candado:
                        destino.write(salida)
                        await destino.drain()
                    estado["bytes_upstream_a_nodo"] += len(salida)
            if not primero:
                primero.append(("upstream", None))
        except (ConnectionError, OSError) as e:
            if not primero:
                primero.append(("upstream", f"{type(e).__name__}: {e}"))

    async def _inyectar(self, destino, candado, estado, num, habilitada) -> None:
        await asyncio.sleep(self.inyectar_desde)
        i = 0
        while True:
            if habilitada["inyectar"]:
                tipo = self.tipos[i % len(self.tipos)]
                i += 1
                try:
                    encabezado, blob = await asyncio.to_thread(self.obtener_punta, self.url_rpc)
                    monto, origen, detalle_monto = None, "punta", None
                    try:
                        monto, origen = await asyncio.to_thread(self.obtener_monto, self.url_rpc,
                                                                encabezado["hash"])
                    except Exception as e:  # sin plantilla: monto de la punta
                        detalle_monto = f"{type(e).__name__}: {e}"
                    falso = bloque.fabricar_invalido(tipo, blob, bytes.fromhex(encabezado["hash"]),
                                                     monto=monto)
                except Exception as e:  # RPC caído o punta rara: se registra y se sigue
                    self.registro.escribir("error", conexion=num, sentido="rpc",
                                           detalle=f"{type(e).__name__}: {e}")
                else:
                    mensaje = comandos.new_fluffy_block(falso.serializar(), falso.altura + 1).serializar()
                    id_falso = falso.id()
                    datos = {"tipo": tipo, "altura": falso.altura, "id": id_falso.hex(),
                             "prev_id": falso.prev_id.hex(), "altura_punta": encabezado["height"],
                             "id_punta": encabezado["hash"],
                             "current_blockchain_height": falso.altura + 1, "bytes": len(mensaje),
                             "monto": sum(s.monto for s in falso.tx_minado.salidas),
                             "origen_monto": origen}
                    if detalle_monto:
                        datos["detalle_monto"] = detalle_monto
                    self.falsos[id_falso] = datos
                    try:
                        async with candado:
                            destino.write(mensaje)
                            await destino.drain()
                    except (ConnectionError, OSError) as e:
                        self.registro.escribir("error", conexion=num, sentido="inyeccion",
                                               detalle=f"{type(e).__name__}: {e}")
                        return
                    estado["bytes_inyectados"] += len(mensaje)
                    estado["inyecciones"] += 1
                    self.registro.escribir("inyeccion", conexion=num, **datos)
            await asyncio.sleep(self.intervalo)


async def principal(a: argparse.Namespace) -> None:
    registro = Registro(Path(a.registro))
    impostor = Impostor(a.upstream, a.rpc, a.inyectar_desde, a.intervalo, a.tipos, registro)
    servidor = await asyncio.start_server(impostor.atender, a.escuchar[0], a.escuchar[1])
    escucha = servidor.sockets[0].getsockname()
    registro.escribir("inicio", escuchar=f"{escucha[0]}:{escucha[1]}",
                      upstream=f"{a.upstream[0]}:{a.upstream[1]}", rpc=a.rpc,
                      inyectar_desde=a.inyectar_desde, intervalo=a.intervalo, tipos=a.tipos)
    print(f"impostor: {escucha[0]}:{escucha[1]} -> {a.upstream[0]}:{a.upstream[1]}",
          file=sys.stderr, flush=True)
    parar = asyncio.Event()
    for senal in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(senal, parar.set)
    await parar.wait()
    servidor.close()
    for t in list(impostor.tareas):
        t.cancel()
    await asyncio.gather(*impostor.tareas, return_exceptions=True)
    registro.escribir("fin")
    registro.cerrar()


def argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--escuchar", type=host_puerto, required=True)
    p.add_argument("--upstream", type=host_puerto, required=True)
    p.add_argument("--rpc", required=True, help="URL base del RPC del upstream")
    p.add_argument("--inyectar-desde", type=float, required=True)
    p.add_argument("--intervalo", type=float, required=True)
    p.add_argument("--tipos", default=",".join(bloque.TIPOS_INVALIDOS))
    p.add_argument("--registro", required=True)
    a = p.parse_args(argv)
    a.tipos = [t for t in a.tipos.split(",") if t]
    malos = [t for t in a.tipos if t not in bloque.TIPOS_INVALIDOS]
    if malos or not a.tipos:
        p.error(f"tipos inválidos {malos}; válidos: {', '.join(bloque.TIPOS_INVALIDOS)}")
    if a.intervalo <= 0 or a.inyectar_desde < 0:
        p.error("--intervalo > 0 y --inyectar-desde ≥ 0")
    return a


if __name__ == "__main__":
    asyncio.run(principal(argumentos()))
