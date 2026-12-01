#!/usr/bin/env python3
"""Reenvío TCP fijo: todo lo que entra por `PUERTO_ESCUCHA` va a `DESTINO_HOST:DESTINO_PUERTO`.

Publica al host el anvil de una corrida sin darle al anvil salida a internet. El anvil
está sólo en la red interna; este proceso está en la interna y en `bridge` (que es la
que publica puertos), y no puede reenviar a ningún otro destino.

Variables de entorno: DESTINO_HOST (obligatoria), DESTINO_PUERTO (default 8545),
PUERTO_ESCUCHA (default 8545), HOST_ESCUCHA (default 0.0.0.0). Sólo biblioteca estándar.
"""

from __future__ import annotations

import asyncio
import os
import signal
import sys


async def bombear(origen: asyncio.StreamReader, destino: asyncio.StreamWriter) -> None:
    try:
        while datos := await origen.read(65536):
            destino.write(datos)
            await destino.drain()
        if destino.can_write_eof():
            destino.write_eof()
    except (ConnectionError, OSError):
        destino.close()


async def principal() -> None:
    destino_host = os.environ.get("DESTINO_HOST") or sys.exit("DESTINO_HOST es obligatoria")
    destino_puerto = int(os.environ.get("DESTINO_PUERTO", "8545"))

    async def atender(lector: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
        try:
            d_lector, d_escritor = await asyncio.wait_for(
                asyncio.open_connection(destino_host, destino_puerto), 10)
        except (OSError, asyncio.TimeoutError) as error:
            print(f"puente: sin conexión a {destino_host}:{destino_puerto}: {error!r}", file=sys.stderr)
            escritor.close()
            return
        try:
            await asyncio.gather(bombear(lector, d_escritor), bombear(d_lector, escritor))
        finally:
            d_escritor.close()
            escritor.close()

    servidor = await asyncio.start_server(atender, os.environ.get("HOST_ESCUCHA", "0.0.0.0"),
                                          int(os.environ.get("PUERTO_ESCUCHA", "8545")))
    print(f"puente: {servidor.sockets[0].getsockname()} -> {destino_host}:{destino_puerto}",
          file=sys.stderr, flush=True)
    parar = asyncio.Event()
    for senal in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(senal, parar.set)
    await parar.wait()
    servidor.close()


if __name__ == "__main__":
    asyncio.run(principal())
