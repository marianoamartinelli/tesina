"""Transacciones de Monero: parseo del blob y sus hashes.

El blob de una transacción v2 es `prefijo || firma_rct_base || cola_podable`:

- prefijo (transaction_prefix de monerod): version varint · unlock_time varint ·
  vin (varint n y por entrada: tag u8 + cuerpo) · vout (varint n y por salida:
  amount varint + tag u8 + cuerpo) · extra (varint largo + bytes).
  Tags de entrada: 0xff txin_gen (altura varint), 0x02 txin_to_key (amount varint,
  key_offsets = varint n + n varints — los elementos uint64 de un contenedor van
  como varint, `use_container_varint` de container.h; k_image 32 B); 0x00/0x01
  (script) no se soportan. Tags de salida: 0x02 txout_to_key (key 32 B),
  0x03 txout_to_tagged_key (key 32 B + view_tag 1 B); 0x00/0x01 no se soportan.
- firma_rct_base (serialize_rctsig_base de rctTypes.h): type u8; si type == 0
  (Null, la del bloque) termina; si no, fee varint · [pseudoOuts si type == 2:
  entradas × 32 B] · ecdhInfo (salidas × 8 B si type ∈ {4, 5, 6}, si no 64 B) ·
  outPk (salidas × 32 B). Los tres arreglos van SIN prefijo de tamaño: su
  cantidad la fija el prefijo (entradas/salidas).
- cola_podable: el resto del blob (opaque: el nodo sólo la hashea y la sirve).

Hashes (cryptonote_format_utils.cpp de v0.18.5.4):

- tx v2: id = keccak256(prefix_hash || base_hash || podable_hash), con
  prefix_hash = keccak256(prefijo), base_hash = keccak256(base rct) y
  podable_hash = keccak256(cola) (null_hash si type == Null).
- tx v1: id = keccak256(blob completo) (no hay parte rct).

`prunable_hash` del RPC de monerod = podable_hash (keccak256 de la cola podable).
Verificado contra la referencia con los vectores de `prueba/vectores-tx.json`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .bloque import (TAG_TXIN_GEN, TAG_TXOUT_TO_KEY, TAG_TXOUT_TO_TAGGED_KEY, ErrorBloque,
                     _Cursor, keccak)

TAG_TXIN_TO_SCRIPT, TAG_TXIN_TO_SCRIPTHASH, TAG_TXIN_TO_KEY = 0x00, 0x01, 0x02
TAG_TXOUT_TO_SCRIPT, TAG_TXOUT_TO_SCRIPTHASH = 0x00, 0x01

# Tipos RCT (rctTypes.h); los que tienen ecdhInfo comprimido (8 bytes).
RCT_NULL, RCT_FULL, RCT_SIMPLE = 0, 1, 2
RCT_BULLETPROOF, RCT_BULLETPROOF2, RCT_CLSAG, RCT_BULLETPROOF_PLUS = 3, 4, 5, 6
_ECDH_COMPRIMIDO = {RCT_BULLETPROOF2, RCT_CLSAG, RCT_BULLETPROOF_PLUS}
_ECDH_COMPLETO = 64          # mask + amount
HASH_CERO = bytes(32)


class ErrorTx(ErrorBloque):
    pass


@dataclass
class Tx:
    blob: bytes
    version: int
    unlock_time: int
    entradas: int
    salidas: int
    tipo_rct: int
    prefijo_size: int
    no_podable_size: int     # = prefijo + firma rct base
    id: bytes
    hash_podable: bytes

    @property
    def podable(self) -> bytes:
        return self.blob[self.no_podable_size:]

    def as_hex(self) -> str:
        return self.blob.hex()


def _leer_prefijo(c: _Cursor) -> tuple[int, int, int, int]:
    """(version, unlock_time, entradas, salidas); deja el cursor al fin del prefijo."""
    version = c.varint()
    if version not in (1, 2):
        raise ErrorTx(f"versión de tx {version}")
    unlock_time = c.varint()
    entradas = c.varint()
    for _ in range(entradas):
        tag = c.u8()
        if tag == TAG_TXIN_GEN:
            c.varint()                                   # altura
        elif tag == TAG_TXIN_TO_KEY:
            c.varint()                                   # amount
            for _ in range(c.varint()):                  # key_offsets (varints)
                c.varint()
            c.tomar(32)                                  # k_image
        elif tag in (TAG_TXIN_TO_SCRIPT, TAG_TXIN_TO_SCRIPTHASH):
            raise ErrorTx(f"entrada de tipo {tag:#x} no soportada")
        else:
            raise ErrorTx(f"tag de entrada desconocido {tag:#x}")
    salidas = c.varint()
    for _ in range(salidas):
        c.varint()                                       # amount
        tag = c.u8()
        if tag == TAG_TXOUT_TO_KEY:
            c.tomar(32)
        elif tag == TAG_TXOUT_TO_TAGGED_KEY:
            c.tomar(33)                                  # key + view_tag
        elif tag in (TAG_TXOUT_TO_SCRIPT, TAG_TXOUT_TO_SCRIPTHASH):
            raise ErrorTx(f"salida de tipo {tag:#x} no soportada")
        else:
            raise ErrorTx(f"tag de salida desconocido {tag:#x}")
    c.tomar(c.varint())                                  # extra
    return version, unlock_time, entradas, salidas


def _leer_base_rct(c: _Cursor, tipo: int, entradas: int, salidas: int) -> None:
    """Consume la firma rct base (lo que no es podable). Los arreglos van sin
    prefijo de tamaño: sus cuentas las fija el prefijo."""
    if tipo == RCT_NULL:
        return
    c.varint()                                           # fee
    if tipo == RCT_SIMPLE:
        c.tomar(32 * entradas)                          # pseudoOuts
    c.tomar((8 if tipo in _ECDH_COMPRIMIDO else _ECDH_COMPLETO) * salidas)   # ecdhInfo
    c.tomar(32 * salidas)                               # outPk


def parsear(blob: bytes) -> Tx:
    c = _Cursor(blob)
    version, unlock_time, entradas, salidas = _leer_prefijo(c)
    prefijo_size = c.p
    if version == 1:
        # v1: el id es el keccak del blob completo; la cola no se separa.
        return Tx(blob, version, unlock_time, entradas, salidas, RCT_NULL,
                  prefijo_size, len(blob), keccak(blob), HASH_CERO)
    tipo = c.u8()
    _leer_base_rct(c, tipo, entradas, salidas)
    no_podable_size = c.p
    if tipo == RCT_NULL:
        hash_podable = HASH_CERO
    else:
        hash_podable = keccak(blob[no_podable_size:])
    id_ = keccak(keccak(blob[:prefijo_size]) + keccak(blob[prefijo_size:no_podable_size])
                 + hash_podable)
    return Tx(blob, version, unlock_time, entradas, salidas, tipo, prefijo_size,
              no_podable_size, id_, hash_podable)