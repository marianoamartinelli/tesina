"""Conexión saliente con un par: handshake, respuestas a timed sync / ping / support flags y
pedidos de cadena y bloques. Constructores de mensajes como los de
evaluacion/nodo/monero/comandos.py (tipos de v0.18.5.4)."""

from __future__ import annotations

import asyncio
import secrets
import struct
import time

from . import epee, levin
from .epee import u8, u16, u32, u64

HANDSHAKE, TIMED_SYNC, PING, SUPPORT_FLAGS = 1001, 1002, 1003, 1007
NEW_BLOCK = 2001
REQUEST_GET_OBJECTS, RESPONSE_GET_OBJECTS = 2003, 2004
REQUEST_CHAIN, RESPONSE_CHAIN_ENTRY, NEW_FLUFFY_BLOCK = 2006, 2007, 2008
REQUEST_FLUFFY_MISSING_TX = 2009
# Regtest (fakechain) usa el network_id de la red principal.
NETWORK_ID_MAINNET = bytes.fromhex("1230f171610441611731008216a1a110")
FLAG_FLUFFY = 1
MAX_IDS_POR_PEDIDO = 100   # monerod corta con más
REINTENTO_S = 5


def hashes(blob: bytes) -> list[bytes]:
    return [blob[i:i + 32] for i in range(0, len(blob) - len(blob) % 32, 32)]


def sync_data(altura: int, acumulada: int, id_tope: bytes, version: int) -> dict:
    """CORE_SYNC_DATA; `altura` = punta + 1."""
    return {"current_height": u64(altura), "cumulative_difficulty": u64(acumulada & (2**64 - 1)),
            "cumulative_difficulty_top64": u64(acumulada >> 64), "top_id": id_tope,
            "top_version": u8(version), "pruning_seed": u32(0)}


class Cortado(ConnectionError):
    pass


class Par:
    """Una conexión con reintento. `nodo` provee sync() (dict de CORE_SYNC_DATA),
    al_conectar(par) y recibido(par, mensaje) para lo que no se resuelve acá."""

    def __init__(self, nodo, destino: str) -> None:
        self.nodo = nodo
        self.destino = destino
        host, _, puerto = destino.rpartition(":")
        self.host, self.puerto = host.strip("[]"), int(puerto)
        self.peer_id = secrets.randbits(64) or 1
        self.conectado = False
        self.altura = 0                    # current_height que declaró el par
        self.quiere_sync = False
        self._escritor: asyncio.StreamWriter | None = None
        self._respuestas: asyncio.Queue = asyncio.Queue()

    async def correr(self, parar: asyncio.Event) -> None:
        while not parar.is_set():
            try:
                await self._sesion(parar)
            except (OSError, Cortado, levin.ErrorLevin, epee.ErrorEpee, asyncio.TimeoutError) as e:
                self.nodo.log(f"{self.destino}: {type(e).__name__}: {e}")
            finally:
                self.conectado = False
                self.cerrar()
                await self._respuestas.put(None)
            try:
                await asyncio.wait_for(parar.wait(), REINTENTO_S)
            except asyncio.TimeoutError:
                pass

    def cerrar(self) -> None:
        if self._escritor is not None:
            self._escritor.close()
            self._escritor = None

    async def enviar(self, m: levin.Mensaje) -> None:
        if self._escritor is None:
            raise Cortado("sin conexión")
        self._escritor.write(m.serializar())
        await self._escritor.drain()

    async def _sesion(self, parar: asyncio.Event) -> None:
        lector, self._escritor = await asyncio.wait_for(asyncio.open_connection(self.host, self.puerto), 10)
        self._respuestas = asyncio.Queue()
        nodo_data = {"network_id": NETWORK_ID_MAINNET, "my_port": u32(0), "rpc_port": u16(0),
                     "rpc_credits_per_hash": u32(0), "peer_id": u64(self.peer_id),
                     "support_flags": u32(FLAG_FLUFFY)}
        await self.enviar(levin.pedido(HANDSHAKE, epee.codificar(
            {"node_data": nodo_data, "payload_data": self.nodo.sync()})))
        flujo = levin.Lector()
        limite_handshake = time.monotonic() + 30
        while not parar.is_set():
            espera = 1.0 if self.conectado else max(limite_handshake - time.monotonic(), 0.01)
            try:
                datos = await asyncio.wait_for(lector.read(65536), espera)
            except asyncio.TimeoutError:
                if not self.conectado:
                    raise Cortado("sin respuesta al handshake") from None
                continue
            if not datos:
                raise Cortado("el par cerró la conexión")
            for m in flujo.alimentar(datos):
                await self._atender(m)

    async def _atender(self, m: levin.Mensaje) -> None:
        cuerpo = epee.decodificar(m.cuerpo) if m.cuerpo else {}
        if m.comando == HANDSHAKE and m.es_respuesta:
            self._actualizar(cuerpo.get("payload_data"))
            self.conectado = True
            self.nodo.al_conectar(self)
        elif m.espera_respuesta and not m.es_respuesta:
            if m.comando == TIMED_SYNC:
                self._actualizar(cuerpo.get("payload_data"))
                await self.enviar(levin.respuesta(TIMED_SYNC, epee.codificar({"payload_data": self.nodo.sync()})))
            elif m.comando == PING:
                await self.enviar(levin.respuesta(PING, epee.codificar({"status": b"OK", "peer_id": u64(self.peer_id)})))
            elif m.comando == SUPPORT_FLAGS:
                await self.enviar(levin.respuesta(SUPPORT_FLAGS, epee.codificar({"support_flags": u32(FLAG_FLUFFY)})))
        elif m.comando in (RESPONSE_CHAIN_ENTRY, RESPONSE_GET_OBJECTS):
            await self._respuestas.put((m.comando, cuerpo))
        elif m.comando in (NEW_FLUFFY_BLOCK, NEW_BLOCK):
            altura = cuerpo.get("current_blockchain_height")
            if isinstance(altura, int):
                self.altura = max(self.altura, altura)
            self.nodo.fluffy(self, cuerpo)

    def _actualizar(self, payload) -> None:
        if isinstance(payload, dict) and isinstance(payload.get("current_height"), int):
            self.altura = payload["current_height"]
            self.nodo.altura_del_par(self)

    def _vaciar(self) -> None:
        """Descarta respuestas viejas (de un pedido que ya venció)."""
        while not self._respuestas.empty():
            if self._respuestas.get_nowait() is None:
                self._respuestas.put_nowait(None)
                return

    async def esperar(self, comando: int, timeout: float) -> dict:
        limite = time.monotonic() + timeout
        while True:
            resto = limite - time.monotonic()
            if resto <= 0:
                raise asyncio.TimeoutError(f"{self.destino}: sin respuesta {comando}")
            r = await asyncio.wait_for(self._respuestas.get(), resto)
            if r is None:
                raise Cortado(f"{self.destino}: se cortó la conexión")
            if r[0] == comando:
                return r[1]

    async def pedir_cadena(self, historia: list[bytes]) -> dict:
        self._vaciar()
        await self.enviar(levin.notificacion(REQUEST_CHAIN, epee.codificar(
            {"block_ids": b"".join(historia), "prune": False})))
        return await self.esperar(RESPONSE_CHAIN_ENTRY, 30)

    async def pedir_bloques(self, ids: list[bytes]) -> list[bytes]:
        self._vaciar()
        await self.enviar(levin.notificacion(REQUEST_GET_OBJECTS, epee.codificar(
            {"blocks": b"".join(ids), "prune": False})))
        r = await self.esperar(RESPONSE_GET_OBJECTS, 120)
        return [e["block"] for e in r.get("blocks") or [] if isinstance(e, dict) and "block" in e]

    async def pedir_cuerpos(self, id_bloque: bytes, altura_cadena: int,
                            indices: list[int]) -> None:
        """NOTIFY_REQUEST_FLUFFY_MISSING_TX: los cuerpos de las `indices` tx (índices
        dentro de los tx_hashes del bloque) que la sincronización por cadena no trajo.
        La respuesta es un 2008 con el bloque y las tx; si el par no tiene alguna,
        corta la conexión. `missing_tx_indices` viaja como un string: los u64 índices
        concatenados en little-endian (`serialize_stl_container_pod_val_as_blob` de epee)."""
        indices_blob = b"".join(struct.pack("<Q", i) for i in indices)
        await self.enviar(levin.notificacion(REQUEST_FLUFFY_MISSING_TX, epee.codificar(
            {"block_hash": bytes(id_bloque),
             "current_blockchain_height": epee.u64(altura_cadena),
             "missing_tx_indices": indices_blob})))
