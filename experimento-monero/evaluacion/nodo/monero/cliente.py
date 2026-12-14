"""Cliente P2P mínimo (asyncio): handshake como par saliente, respuestas automáticas a
timed sync, ping y support flags, pedido de la cadena y descarga de bloques.

Es la prueba de que los constructores de `comandos.py` están bien: monerod corta la
conexión si un mensaje no le sirve. No valida bloques ni sigue la punta.

    python -m monero.cliente HOST:PUERTO [--bloques N]

descarga hasta N bloques desde génesis e imprime altura e id de cada uno (JSONL).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import secrets
import sys
import time

from . import bloque, comandos, epee, levin

ID_GENESIS_MAINNET = bytes.fromhex("418015bb9ae982a1975da7d79277c2705727a56894ba0fb246adaabb1f4632e3")


class Cortado(ConnectionError):
    pass


class Cliente:
    def __init__(self, network_id: bytes = comandos.NETWORK_ID_MAINNET,
                 id_genesis: bytes = ID_GENESIS_MAINNET, peer_id: int | None = None) -> None:
        self.network_id = network_id
        self.peer_id = peer_id or (secrets.randbits(64) or 1)
        # Lo que declaramos tener: sólo génesis (altura 1, dificultad acumulada 1, v1).
        self.sync = comandos.core_sync_data(1, 1, id_genesis, 1)
        self.id_genesis = id_genesis
        self.lector = levin.Lector()
        self.recibidos: list[tuple[float, levin.Mensaje]] = []
        self.enviados: list[tuple[float, levin.Mensaje]] = []
        self._cola: asyncio.Queue[levin.Mensaje | None] = asyncio.Queue()
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._tarea: asyncio.Task | None = None
        self.datos_par: dict | None = None  # respuesta del handshake
        self.motivo_cierre: str | None = None

    # ------------------------------------------------------------ conexión

    async def conectar(self, host: str, puerto: int, timeout: float = 10) -> dict:
        self._reader, self._writer = await asyncio.wait_for(
            asyncio.open_connection(host, puerto), timeout)
        self._tarea = asyncio.create_task(self._leer())
        await self.enviar(comandos.handshake(
            comandos.basic_node_data(self.network_id, self.peer_id), self.sync))
        r = await self.esperar(comandos.HANDSHAKE, respuesta=True, timeout=timeout)
        self.datos_par = epee.decodificar(r.cuerpo)
        return self.datos_par

    async def cerrar(self) -> None:
        if self._writer is not None:
            self._writer.close()
            try:
                await self._writer.wait_closed()
            except OSError:
                pass
        if self._tarea is not None:
            self._tarea.cancel()
            await asyncio.gather(self._tarea, return_exceptions=True)

    @property
    def abierta(self) -> bool:
        return self._tarea is not None and not self._tarea.done()

    async def enviar(self, mensaje: levin.Mensaje) -> None:
        assert self._writer is not None
        self.enviados.append((time.time(), mensaje))
        self._writer.write(mensaje.serializar())
        await self._writer.drain()

    async def _leer(self) -> None:
        assert self._reader is not None
        try:
            while datos := await self._reader.read(65536):
                for m in self.lector.alimentar(datos):
                    self.recibidos.append((time.time(), m))
                    await self._atender(m)
            self.motivo_cierre = "el par cerró (EOF)"
        except (ConnectionError, OSError) as e:
            self.motivo_cierre = f"{type(e).__name__}: {e}"
        except levin.ErrorLevin as e:
            self.motivo_cierre = f"Levin inválido: {e}"
        finally:
            await self._cola.put(None)

    async def _atender(self, m: levin.Mensaje) -> None:
        """Responde los requests administrativos del par; el resto va a la cola."""
        if m.espera_respuesta and not m.es_respuesta:
            if m.comando == comandos.TIMED_SYNC:
                await self.enviar(comandos.respuesta_timed_sync(self.sync))
                return
            if m.comando == comandos.PING:
                await self.enviar(comandos.respuesta_ping(self.peer_id))
                return
            if m.comando == comandos.REQUEST_SUPPORT_FLAGS:
                await self.enviar(comandos.respuesta_support_flags())
                return
        await self._cola.put(m)

    async def esperar(self, comando: int, respuesta: bool = False,
                      timeout: float = 30) -> levin.Mensaje:
        """Próximo mensaje con ese comando (descarta los demás de la cola)."""
        limite = time.monotonic() + timeout
        while True:
            resto = limite - time.monotonic()
            if resto <= 0:
                raise TimeoutError(f"sin {comandos.nombre(comando)} en {timeout} s")
            try:
                m = await asyncio.wait_for(self._cola.get(), resto)
            except asyncio.TimeoutError:
                raise TimeoutError(f"sin {comandos.nombre(comando)} en {timeout} s") from None
            if m is None:
                await self._cola.put(None)
                raise Cortado(self.motivo_cierre or "conexión cerrada")
            if m.comando == comando and (not respuesta or m.es_respuesta):
                return m

    # ------------------------------------------------------------ sincronización

    async def pedir_cadena(self, historia: list[bytes] | None = None,
                           timeout: float = 30) -> dict:
        await self.enviar(comandos.request_chain(historia or [self.id_genesis]))
        m = await self.esperar(comandos.RESPONSE_CHAIN_ENTRY, timeout=timeout)
        return epee.decodificar(m.cuerpo)

    async def pedir_bloques(self, ids: list[bytes], timeout: float = 60) -> list[dict]:
        """Bloques como `block_complete_entry` decodificados (`block` = blob)."""
        await self.enviar(comandos.request_get_objects(ids))
        m = await self.esperar(comandos.RESPONSE_GET_OBJECTS, timeout=timeout)
        return epee.decodificar(m.cuerpo).get("blocks", [])

    async def descargar(self, maximo: int | None = None) -> list[bloque.Bloque]:
        """Pide la cadena desde génesis y baja los bloques en tandas de 100."""
        entrada = await self.pedir_cadena()
        ids = comandos.blob_a_hashes(entrada["m_block_ids"])
        if ids[0] != self.id_genesis:
            raise ValueError("la cadena no arranca en el génesis esperado")
        ids = ids[1:]  # el primero es el ancestro común: génesis
        if maximo is not None:
            ids = ids[:maximo]
        bloques = []
        for i in range(0, len(ids), comandos.MAX_BLOQUES_POR_PEDIDO):
            tanda = ids[i:i + comandos.MAX_BLOQUES_POR_PEDIDO]
            for entrada_bloque, esperado in zip(await self.pedir_bloques(tanda), tanda):
                b = bloque.parsear(entrada_bloque["block"])
                if b.id() != esperado:
                    raise ValueError(f"id {b.id().hex()} ≠ pedido {esperado.hex()}")
                bloques.append(b)
        return bloques


async def _principal(destino: str, maximo: int | None) -> int:
    host, _, puerto = destino.rpartition(":")
    c = Cliente()
    try:
        datos = await c.conectar(host, int(puerto))
        print(json.dumps({"handshake": epee.a_json(datos["payload_data"])}), flush=True)
        for b in await c.descargar(maximo):
            print(json.dumps({"altura": b.altura, "id": b.id().hex()}), flush=True)
    finally:
        await c.cerrar()
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("destino", help="HOST:PUERTO del par")
    p.add_argument("--bloques", type=int, default=None)
    a = p.parse_args(argv)
    return asyncio.run(_principal(a.destino, a.bloques))


if __name__ == "__main__":
    sys.exit(main())
