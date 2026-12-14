"""Ids de comandos P2P de Monero y constructores de sus cuerpos.

Comandos administrativos (P2P_COMMANDS_POOL_BASE = 1000) van como request/response;
los del protocolo de cripto (BC_COMMANDS_POOL_BASE = 2000) como notificaciones, aun los
que funcionan como pedido y respuesta (2003/2004, 2006/2007).

Tipos de los campos: los de las estructuras de monerod v0.18.5.4 (p2p_protocol_defs.h y
cryptonote_protocol_defs.h). Contra monerod se verificó que acepta estos handshake, timed
sync, request chain y request get objects, y que su 2008 es idéntico byte a byte al de
`new_fluffy_block`. Los vectores de hashes y de u64 viajan como un único STRING con los
elementos concatenados ("pod as blob").
"""

from __future__ import annotations

import secrets
import struct

from . import epee, levin
from .epee import u8, u16, u32, u64

HANDSHAKE = 1001
TIMED_SYNC = 1002
PING = 1003
REQUEST_SUPPORT_FLAGS = 1007

NEW_BLOCK = 2001
NEW_TRANSACTIONS = 2002
REQUEST_GET_OBJECTS = 2003
RESPONSE_GET_OBJECTS = 2004
REQUEST_CHAIN = 2006
RESPONSE_CHAIN_ENTRY = 2007
NEW_FLUFFY_BLOCK = 2008
REQUEST_FLUFFY_MISSING_TX = 2009
GET_TXPOOL_COMPLEMENT = 2010

NOMBRES = {
    HANDSHAKE: "handshake",
    TIMED_SYNC: "timed_sync",
    PING: "ping",
    REQUEST_SUPPORT_FLAGS: "request_support_flags",
    NEW_BLOCK: "notify_new_block",
    NEW_TRANSACTIONS: "notify_new_transactions",
    REQUEST_GET_OBJECTS: "notify_request_get_objects",
    RESPONSE_GET_OBJECTS: "notify_response_get_objects",
    REQUEST_CHAIN: "notify_request_chain",
    RESPONSE_CHAIN_ENTRY: "notify_response_chain_entry",
    NEW_FLUFFY_BLOCK: "notify_new_fluffy_block",
    REQUEST_FLUFFY_MISSING_TX: "notify_request_fluffy_missing_tx",
    GET_TXPOOL_COMPLEMENT: "notify_get_txpool_complement",
}

# network_id de cada red (config::NETWORK_ID). Regtest (fakechain) usa el de la red
# principal.
NETWORK_ID_MAINNET = bytes([0x12, 0x30, 0xF1, 0x71, 0x61, 0x04, 0x41, 0x61,
                            0x17, 0x31, 0x00, 0x82, 0x16, 0xA1, 0xA1, 0x10])
NETWORK_ID_TESTNET = NETWORK_ID_MAINNET[:-1] + b"\x11"
NETWORK_ID_STAGENET = NETWORK_ID_MAINNET[:-1] + b"\x12"

SUPPORT_FLAG_FLUFFY_BLOCKS = 1
# Bloques por NOTIFY_REQUEST_GET_OBJECTS que acepta monerod
# (CURRENCY_PROTOCOL_MAX_OBJECT_REQUEST_COUNT).
MAX_BLOQUES_POR_PEDIDO = 100


def nombre(comando: int) -> str:
    return NOMBRES.get(comando, f"desconocido_{comando}")


# ---------------------------------------------------------------- tipos comunes

def core_sync_data(altura: int, dificultad_acumulada: int, id_tope: bytes,
                   version_tope: int, pruning_seed: int = 0) -> dict:
    """CORE_SYNC_DATA. `altura` = cantidad de bloques (punta + 1)."""
    return {
        "current_height": u64(altura),
        "cumulative_difficulty": u64(dificultad_acumulada & (2**64 - 1)),
        "cumulative_difficulty_top64": u64(dificultad_acumulada >> 64),
        "top_id": bytes(id_tope),
        "top_version": u8(version_tope),
        "pruning_seed": u32(pruning_seed),
    }


def basic_node_data(network_id: bytes = NETWORK_ID_MAINNET, peer_id: int | None = None,
                    my_port: int = 0, rpc_port: int = 0, rpc_credits_per_hash: int = 0,
                    support_flags: int = SUPPORT_FLAG_FLUFFY_BLOCKS) -> dict:
    """basic_node_data. `my_port` = 0: no aceptamos conexiones entrantes (monerod no
    intenta conectarse de vuelta)."""
    if peer_id is None:
        peer_id = secrets.randbits(64) or 1
    return {
        "network_id": bytes(network_id),
        "my_port": u32(my_port),
        "rpc_port": u16(rpc_port),
        "rpc_credits_per_hash": u32(rpc_credits_per_hash),
        "peer_id": u64(peer_id),
        "support_flags": u32(support_flags),
    }


def hashes_a_blob(hashes: list[bytes]) -> bytes:
    for h in hashes:
        if len(h) != 32:
            raise ValueError(f"hash de {len(h)} bytes")
    return b"".join(hashes)


def blob_a_hashes(blob: bytes) -> list[bytes]:
    if len(blob) % 32:
        raise ValueError(f"blob de hashes de {len(blob)} bytes, no múltiplo de 32")
    return [blob[i:i + 32] for i in range(0, len(blob), 32)]


def blob_a_u64(blob: bytes) -> list[int]:
    if len(blob) % 8:
        raise ValueError(f"blob de u64 de {len(blob)} bytes, no múltiplo de 8")
    return list(struct.unpack(f"<{len(blob) // 8}Q", blob))


# ---------------------------------------------------------------- comandos

def handshake(nodo: dict, sync: dict) -> levin.Mensaje:
    return levin.pedido(HANDSHAKE, epee.codificar({"node_data": nodo, "payload_data": sync}))


def timed_sync(sync: dict) -> levin.Mensaje:
    return levin.pedido(TIMED_SYNC, epee.codificar({"payload_data": sync}))


def respuesta_timed_sync(sync: dict) -> levin.Mensaje:
    """Respuesta a un timed sync, sin pares que compartir (lista vacía omitida, como hace
    epee con los contenedores vacíos)."""
    return levin.respuesta(TIMED_SYNC, epee.codificar({"payload_data": sync}))


def ping() -> levin.Mensaje:
    return levin.pedido(PING, epee.codificar({}))


def respuesta_ping(peer_id: int) -> levin.Mensaje:
    return levin.respuesta(PING, epee.codificar({"status": b"OK", "peer_id": u64(peer_id)}))


def respuesta_support_flags(flags: int = SUPPORT_FLAG_FLUFFY_BLOCKS) -> levin.Mensaje:
    return levin.respuesta(REQUEST_SUPPORT_FLAGS, epee.codificar({"support_flags": u32(flags)}))


def request_chain(ids: list[bytes], prune: bool = False) -> levin.Mensaje:
    """`ids`: historia compacta, de la punta hacia atrás, terminando en génesis."""
    return levin.notificacion(REQUEST_CHAIN, epee.codificar(
        {"block_ids": hashes_a_blob(ids), "prune": prune}))


def request_get_objects(ids: list[bytes], prune: bool = False) -> levin.Mensaje:
    if len(ids) > MAX_BLOQUES_POR_PEDIDO:
        raise ValueError(f"monerod corta con más de {MAX_BLOQUES_POR_PEDIDO} bloques por pedido")
    return levin.notificacion(REQUEST_GET_OBJECTS, epee.codificar(
        {"blocks": hashes_a_blob(ids), "prune": prune}))


def new_fluffy_block(blob_bloque: bytes, altura_cadena: int,
                     txs: list[bytes] | None = None) -> levin.Mensaje:
    """NOTIFY_NEW_FLUFFY_BLOCK. `altura_cadena` = current_blockchain_height (altura del
    bloque anunciado + 1)."""
    entrada: dict = {"block": bytes(blob_bloque)}
    if txs:
        entrada["txs"] = [bytes(t) for t in txs]
    return levin.notificacion(NEW_FLUFFY_BLOCK, epee.codificar(
        {"b": entrada, "current_blockchain_height": u64(altura_cadena)}))


def decodificar_cuerpo(mensaje: levin.Mensaje) -> dict | None:
    """Cuerpo de un mensaje como dict de Python; None si está vacío."""
    if not mensaje.cuerpo:
        return None
    return epee.decodificar(mensaje.cuerpo)

