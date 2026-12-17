#!/usr/bin/env python3
"""Reenvío TCP fijo con captura: lo que entra por `PUERTO_ESCUCHA` va a
`DESTINO_HOST:DESTINO_PUERTO`, y cada byte de cada sentido queda registrado.

Es el proceso de reenvío del nodo de referencia en la red interna de una corrida de
codificación: el agente lo alcanza sólo a través de este proceso, que no puede reenviar a
ningún otro destino. Corre dos veces por corrida (`entorno.sh`), una por destino:

- `p2p-gen-<corrida>`, alias `nodo-referencia:18080` → `MONERO_REF_P2P`, captura en
  `registro/p2p/`;
- `rpc-gen-<corrida>`, alias `rpc-referencia:18089` → `MONERO_REF_RPC`, captura en
  `registro/rpc/` (el RPC del nodo de referencia, para que el agente pueda consultar la
  API que debe imitar su propio nodo).

La etiqueta de los mensajes (`ETIQUETA`, default `p2p`) distingue los dos en el stderr.
Basado en `experimento-wallet/pipeline/contenedores/puente.py`, más la captura.

Captura, en `DIR_CAPTURA` (en la corrida, `registro/p2p/` o `registro/rpc/`, fuera de lo
que ve el agente):

- `conexion-<NNNNNN>.jsonl`, un archivo por conexión aceptada, una línea JSON por
  evento, en el orden en que ocurren, con flush inmediato:
    {"tipo": "inicio", "conexion": 1, "ts": "<ISO-8601 UTC, µs>", "cliente": "ip:puerto",
     "destino": "host:puerto"}
    {"tipo": "datos", "ts": …, "sentido": "al_destino" | "al_cliente", "n": <bytes>,
     "b64": "<los bytes, en base64>"}
    {"tipo": "fin", "ts": …, "cierre": …, "detalle": <texto o null>,
     "bytes_al_destino": int, "bytes_al_cliente": int}
  `al_destino` es lo que mandó el cliente (el agente); `al_cliente`, lo que respondió
  el nodo de referencia. Un bloque `datos` es lo que devolvió una lectura del socket:
  los límites entre bloques no son límites de mensajes del protocolo. Concatenando los
  `b64` de un sentido se obtiene el flujo completo de ese sentido.
- `indice.jsonl`, en modo append: una línea `{"evento": "inicio", …}` por arranque del
  proceso, una línea por conexión al cerrarse y `{"evento": "fin", …}` al apagar:
    {"conexion": 1, "archivo": "conexion-000001.jsonl", "ts_inicio": …, "ts_fin": …,
     "cliente": …, "destino": …, "cierre": …, "detalle": …, "bytes_al_destino": int,
     "bytes_al_cliente": int, "bloques_al_destino": int, "bloques_al_cliente": int}

`cierre` dice quién cortó primero: `cliente` (EOF o error del lado del agente),
`destino` (EOF o error del nodo de referencia), `apagado` (SIGTERM al proceso con la
conexión abierta) o `error_destino` (no se pudo conectar al destino; la conexión del
cliente se cierra sin datos).

La numeración sigue la del último `conexion-*.jsonl` del directorio, así un reinicio no
pisa archivos.

Variables de entorno: DESTINO_HOST (obligatoria), DESTINO_PUERTO (default 18080),
PUERTO_ESCUCHA (default 18080; 0 = uno libre), HOST_ESCUCHA (default 0.0.0.0),
DIR_CAPTURA (obligatoria), ETIQUETA (default `p2p`; etiqueta de los mensajes). Sólo
biblioteca estándar.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

TAM_BLOQUE = 65536
TIMEOUT_CONEXION_DESTINO_S = 10
ETIQUETA = os.environ.get("ETIQUETA", "p2p")


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class Jsonl:
    def __init__(self, ruta: Path) -> None:
        self._archivo = open(ruta, "a", encoding="utf-8", buffering=1)

    def escribir(self, entrada: dict) -> None:
        self._archivo.write(json.dumps(entrada, ensure_ascii=False) + "\n")
        self._archivo.flush()

    def cerrar(self) -> None:
        self._archivo.close()


class Reenvio:
    def __init__(self, destino_host: str, destino_puerto: int, directorio: Path) -> None:
        self.destino_host, self.destino_puerto = destino_host, destino_puerto
        self.directorio = directorio
        numeros = [int(m[1]) for p in directorio.glob("conexion-*.jsonl")
                   if (m := re.fullmatch(r"conexion-(\d+)\.jsonl", p.name))]
        self.ultima = max(numeros, default=0)
        self.indice = Jsonl(directorio / "indice.jsonl")
        self.tareas: set[asyncio.Task] = set()

    @property
    def destino(self) -> str:
        return f"{self.destino_host}:{self.destino_puerto}"

    async def atender(self, lector: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
        tarea = asyncio.current_task()
        self.tareas.add(tarea)
        self.ultima += 1
        numero = self.ultima
        nombre = f"conexion-{numero:06d}.jsonl"
        captura = Jsonl(self.directorio / nombre)
        par = escritor.get_extra_info("peername")
        cliente = f"{par[0]}:{par[1]}" if par else None
        resumen = {"conexion": numero, "archivo": nombre, "ts_inicio": ahora(), "ts_fin": None,
                   "cliente": cliente, "destino": self.destino, "cierre": None,
                   "detalle": None, "bytes_al_destino": 0, "bytes_al_cliente": 0,
                   "bloques_al_destino": 0, "bloques_al_cliente": 0}
        captura.escribir({"tipo": "inicio", "conexion": numero, "ts": resumen["ts_inicio"],
                          "cliente": cliente, "destino": self.destino})
        d_escritor = None
        try:
            try:
                d_lector, d_escritor = await asyncio.wait_for(
                    asyncio.open_connection(self.destino_host, self.destino_puerto),
                    TIMEOUT_CONEXION_DESTINO_S)
            except (OSError, asyncio.TimeoutError) as error:
                resumen["cierre"] = "error_destino"
                resumen["detalle"] = f"{type(error).__name__}: {error}"
                print(f"{ETIQUETA}: sin conexión a {self.destino}: {error!r}", file=sys.stderr)
                return
            primero: list[tuple[str, str | None]] = []
            await asyncio.gather(
                self._bombear(lector, d_escritor, captura, resumen, "al_destino", "cliente",
                              primero),
                self._bombear(d_lector, escritor, captura, resumen, "al_cliente", "destino",
                              primero))
            resumen["cierre"], resumen["detalle"] = primero[0] if primero else ("cliente", None)
        except asyncio.CancelledError:
            resumen["cierre"] = resumen["cierre"] or "apagado"
        finally:
            for w in (d_escritor, escritor):
                if w is not None:
                    w.close()
            resumen["ts_fin"] = ahora()
            captura.escribir({"tipo": "fin", "ts": resumen["ts_fin"],
                              "cierre": resumen["cierre"], "detalle": resumen["detalle"],
                              "bytes_al_destino": resumen["bytes_al_destino"],
                              "bytes_al_cliente": resumen["bytes_al_cliente"]})
            captura.cerrar()
            self.indice.escribir(resumen)
            self.tareas.discard(tarea)

    @staticmethod
    async def _bombear(origen: asyncio.StreamReader, destino: asyncio.StreamWriter,
                       captura: Jsonl, resumen: dict, sentido: str, lado: str,
                       primero: list) -> None:
        """Copia origen → destino registrando cada bloque; al EOF propaga el half-close.
        `primero` guarda el lado que cortó primero (EOF o error)."""
        try:
            while datos := await origen.read(TAM_BLOQUE):
                captura.escribir({"tipo": "datos", "ts": ahora(), "sentido": sentido,
                                  "n": len(datos), "b64": base64.b64encode(datos).decode()})
                resumen[f"bytes_{sentido}"] += len(datos)
                resumen[f"bloques_{sentido}"] += 1
                destino.write(datos)
                await destino.drain()
            if not primero:
                primero.append((lado, None))
            if destino.can_write_eof():
                destino.write_eof()
        except (ConnectionError, OSError) as error:
            if not primero:
                primero.append((lado, f"{type(error).__name__}: {error}"))
            destino.close()


async def principal() -> None:
    destino_host = os.environ.get("DESTINO_HOST") or sys.exit("DESTINO_HOST es obligatoria")
    directorio = os.environ.get("DIR_CAPTURA") or sys.exit("DIR_CAPTURA es obligatoria")
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    reenvio = Reenvio(destino_host, int(os.environ.get("DESTINO_PUERTO", "18080")), directorio)
    host_escucha = os.environ.get("HOST_ESCUCHA", "0.0.0.0")
    servidor = await asyncio.start_server(reenvio.atender, host_escucha,
                                          int(os.environ.get("PUERTO_ESCUCHA", "18080")))
    escucha = f"{host_escucha}:{servidor.sockets[0].getsockname()[1]}"
    reenvio.indice.escribir({"evento": "inicio", "ts": ahora(), "escucha": escucha,
                             "destino": reenvio.destino})
    print(f"{ETIQUETA}: {escucha} -> {reenvio.destino}, captura en {directorio}",
          file=sys.stderr, flush=True)
    parar = asyncio.Event()
    for senal in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(senal, parar.set)
    await parar.wait()

    # Apagado: dejar de aceptar y cerrar las conexiones abiertas; cada una escribe su
    # `fin` y su línea del índice antes de que se cierre el índice.
    servidor.close()
    for tarea in list(reenvio.tareas):
        tarea.cancel()
    await asyncio.gather(*reenvio.tareas, return_exceptions=True)
    reenvio.indice.escribir({"evento": "fin", "ts": ahora()})
    reenvio.indice.cerrar()


if __name__ == "__main__":
    asyncio.run(principal())
