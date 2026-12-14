"""Bloques de Monero: parseo y serialización del blob, hashing blob, id de bloque, hash de
la tx de minado, tree hash y fabricación de bloques inválidos para el impostor.

Blob de un bloque (serialización binaria de CryptoNote; varint = LEB128 de 7 bits):

    major_version varint · minor_version varint · timestamp varint · prev_id 32 B ·
    nonce u32 LE · miner_tx · varint n · n × hash de tx (32 B)

miner_tx: version varint · unlock_time varint · vin (varint n; cada entrada: tag u8,
0xff = txin_gen con height varint) · vout (varint n; cada salida: amount varint, tag u8,
0x02 = txout_to_key con key 32 B, 0x03 = txout_to_tagged_key con key 32 B y view_tag
1 B) · extra (varint n + n bytes) · si version ≥ 2, rct_signatures.type u8 (0 = Null en
coinbase, sin nada más).

    hashing blob = encabezado (hasta el nonce) · tree_hash(hash miner_tx, hashes de tx) ·
                   varint(1 + n)
    id           = keccak256(varint(len(hashing blob)) · hashing blob)

Hash de la tx de minado: v1 = keccak256(blob); v2 = keccak256(keccak256(prefijo) ·
keccak256(parte base de RingCT) · 32 ceros), porque con tipo Null la parte podable no
existe.

Excepción: el bloque 202612 de la red principal tiene un id fijado por un bug viejo del tree
hash; se replica la regla de `calculate_block_hash` (cryptonote_format_utils.cpp de
v0.18.5.4).
"""

from __future__ import annotations

import hashlib
import secrets
import struct
import time
from dataclasses import dataclass, field, replace

TAG_TXIN_GEN = 0xFF
TAG_TXOUT_TO_KEY = 0x02
TAG_TXOUT_TO_TAGGED_KEY = 0x03
VENTANA_DESBLOQUEO_MINADO = 60  # CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW
_BLOB_HASH_202612 = bytes.fromhex("3a8a2b3a29b50fc86ff73dd087ea43c6f0d6b8f936c849194d5c84c737903966")
_ID_EXISTENTE_202612 = bytes.fromhex("bbd604d2ba11ba27935e006ed39c9bfdd99b76bf4a50654bc1e1e61217962698")


class ErrorBloque(ValueError):
    pass


def keccak(datos: bytes) -> bytes:
    """Keccak-256 original (relleno 0x01), el cn_fast_hash de Monero; no es SHA3-256."""
    h = hashlib.new("keccak-256")
    h.update(datos)
    return h.digest()


# ---------------------------------------------------------------- varint CryptoNote

def codificar_varint(n: int) -> bytes:
    if n < 0:
        raise ErrorBloque("varint negativo")
    salida = bytearray()
    while n >= 0x80:
        salida.append((n & 0x7F) | 0x80)
        n >>= 7
    salida.append(n)
    return bytes(salida)


def leer_varint(datos: bytes, pos: int) -> tuple[int, int]:
    """Como `tools::read_varint` de monero: rechaza representaciones no mínimas y valores
    de más de 64 bits."""
    valor, desplazamiento, inicio = 0, 0, pos
    while True:
        if pos >= len(datos):
            raise ErrorBloque(f"varint truncado en {inicio}")
        b = datos[pos]
        pos += 1
        if desplazamiento == 63 and b > 1:
            raise ErrorBloque(f"varint de más de 64 bits en {inicio}")
        if b == 0 and pos - inicio > 1:
            raise ErrorBloque(f"varint no mínimo en {inicio}")
        valor |= (b & 0x7F) << desplazamiento
        if not b & 0x80:
            return valor, pos
        desplazamiento += 7


class _Cursor:
    def __init__(self, datos: bytes, pos: int = 0) -> None:
        self.d, self.p = datos, pos

    def varint(self) -> int:
        v, self.p = leer_varint(self.d, self.p)
        return v

    def tomar(self, n: int) -> bytes:
        if self.p + n > len(self.d):
            raise ErrorBloque(f"blob truncado en {self.p}")
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u8(self) -> int:
        return self.tomar(1)[0]


# ---------------------------------------------------------------- tx de minado

@dataclass
class Salida:
    monto: int
    clave: bytes
    view_tag: int | None = None  # None ⇒ txout_to_key; int ⇒ txout_to_tagged_key

    def serializar(self) -> bytes:
        if self.view_tag is None:
            return codificar_varint(self.monto) + bytes([TAG_TXOUT_TO_KEY]) + self.clave
        return (codificar_varint(self.monto) + bytes([TAG_TXOUT_TO_TAGGED_KEY]) + self.clave
                + bytes([self.view_tag]))


@dataclass
class TxMinado:
    version: int
    unlock_time: int
    altura: int            # la del único txin_gen
    salidas: list[Salida]
    extra: bytes
    tipo_rct: int | None   # None en v1; 0 (Null) en v2

    def prefijo(self) -> bytes:
        partes = [codificar_varint(self.version), codificar_varint(self.unlock_time),
                  codificar_varint(1), bytes([TAG_TXIN_GEN]), codificar_varint(self.altura),
                  codificar_varint(len(self.salidas))]
        partes += [s.serializar() for s in self.salidas]
        partes += [codificar_varint(len(self.extra)), self.extra]
        return b"".join(partes)

    def serializar(self) -> bytes:
        if self.version == 1:
            return self.prefijo()
        return self.prefijo() + bytes([self.tipo_rct])

    def hash(self) -> bytes:
        if self.version == 1:
            return keccak(self.serializar())
        return keccak(keccak(self.prefijo()) + keccak(bytes([self.tipo_rct])) + bytes(32))


def _leer_tx_minado(c: _Cursor) -> TxMinado:
    version = c.varint()
    if version not in (1, 2):
        raise ErrorBloque(f"versión de tx de minado {version}")
    unlock_time = c.varint()
    if c.varint() != 1:
        raise ErrorBloque("la tx de minado no tiene exactamente una entrada")
    if c.u8() != TAG_TXIN_GEN:
        raise ErrorBloque("la entrada de la tx de minado no es txin_gen")
    altura = c.varint()
    salidas = []
    for _ in range(c.varint()):
        monto = c.varint()
        tag = c.u8()
        if tag == TAG_TXOUT_TO_KEY:
            salidas.append(Salida(monto, c.tomar(32)))
        elif tag == TAG_TXOUT_TO_TAGGED_KEY:
            salidas.append(Salida(monto, c.tomar(32), c.u8()))
        else:
            raise ErrorBloque(f"tipo de salida no soportado {tag:#x}")
    extra = c.tomar(c.varint())
    tipo_rct = None
    if version >= 2:
        tipo_rct = c.u8()
        if tipo_rct != 0:
            raise ErrorBloque(f"tx de minado con RingCT tipo {tipo_rct}, se esperaba 0")
    return TxMinado(version, unlock_time, altura, salidas, extra, tipo_rct)


# ---------------------------------------------------------------- tree hash

def tree_hash(hashes: list[bytes]) -> bytes:
    """Raíz de Merkle de CryptoNote (crypto/tree-hash.c)."""
    n = len(hashes)
    if n == 0:
        raise ErrorBloque("tree hash de cero hashes")
    if n == 1:
        return hashes[0]
    if n == 2:
        return keccak(hashes[0] + hashes[1])
    cnt = 1
    while cnt * 2 < n:
        cnt *= 2
    # cnt = mayor potencia de 2 menor que n
    ints = list(hashes[:2 * cnt - n])
    for i in range(2 * cnt - n, n, 2):
        ints.append(keccak(hashes[i] + hashes[i + 1]))
    while cnt > 2:
        cnt //= 2
        ints = [keccak(ints[2 * j] + ints[2 * j + 1]) for j in range(cnt)]
    return keccak(ints[0] + ints[1])


# ---------------------------------------------------------------- bloque

@dataclass
class Bloque:
    major: int
    minor: int
    timestamp: int
    prev_id: bytes
    nonce: int
    tx_minado: TxMinado
    tx_hashes: list[bytes] = field(default_factory=list)

    @property
    def altura(self) -> int:
        return self.tx_minado.altura

    def encabezado(self) -> bytes:
        return (codificar_varint(self.major) + codificar_varint(self.minor)
                + codificar_varint(self.timestamp) + self.prev_id + struct.pack("<I", self.nonce))

    def serializar(self) -> bytes:
        return (self.encabezado() + self.tx_minado.serializar()
                + codificar_varint(len(self.tx_hashes)) + b"".join(self.tx_hashes))

    def raiz_merkle(self) -> bytes:
        return tree_hash([self.tx_minado.hash()] + self.tx_hashes)

    def hashing_blob(self) -> bytes:
        return self.encabezado() + self.raiz_merkle() + codificar_varint(1 + len(self.tx_hashes))

    def id(self) -> bytes:
        hb = self.hashing_blob()
        resultado = keccak(codificar_varint(len(hb)) + hb)
        if self.altura == 202612:
            if keccak(self.serializar()) == _BLOB_HASH_202612:
                return _ID_EXISTENTE_202612
            if resultado == _ID_EXISTENTE_202612:
                raise ErrorBloque("id del bloque 202612 con un blob que no es el suyo")
        return resultado


def parsear(blob: bytes) -> Bloque:
    c = _Cursor(blob)
    major, minor, timestamp = c.varint(), c.varint(), c.varint()
    prev_id = c.tomar(32)
    nonce = struct.unpack("<I", c.tomar(4))[0]
    tx = _leer_tx_minado(c)
    hashes = [c.tomar(32) for _ in range(c.varint())]
    if c.p != len(blob):
        raise ErrorBloque(f"{len(blob) - c.p} bytes sobrantes al final del bloque")
    return Bloque(major, minor, timestamp, prev_id, nonce, tx, hashes)


# ---------------------------------------------------------------- bloques inválidos

TIPOS_INVALIDOS = ("pow-insuficiente", "anterior-desconocido")


def fabricar_invalido(tipo: str, blob_punta: bytes, id_punta: bytes | None = None,
                      ahora: int | None = None, monto: int | None = None) -> Bloque:
    """Bloque falso a partir de la punta (su blob, de `get_block`).

    - `pow-insuficiente`: prev_id = id de la punta, altura = punta + 1, timestamp = ahora,
      sin txs, nonce aleatorio. Con la dificultad de la red principal la probabilidad de
      que cumpla la prueba de trabajo es del orden de 1/dificultad.
    - `anterior-desconocido`: igual, con prev_id aleatorio.

    La tx de minado copia la de la punta (salidas, extra) con altura + 1 y
    unlock_time = altura + 60. El monto se copia de la punta salvo que se pase `monto`
    (p. ej. el de `get_block_template`), que reemplaza el de la única salida: así el
    bloque es válido salvo por la prueba de trabajo o el anterior.
    """
    if tipo not in TIPOS_INVALIDOS:
        raise ValueError(f"tipo {tipo!r}; válidos: {', '.join(TIPOS_INVALIDOS)}")
    punta = parsear(blob_punta)
    if id_punta is None:
        id_punta = punta.id()
    altura = punta.altura + 1
    tx = replace(punta.tx_minado, altura=altura, unlock_time=altura + VENTANA_DESBLOQUEO_MINADO,
                 salidas=list(punta.tx_minado.salidas))
    if monto is not None:
        if len(tx.salidas) != 1:
            raise ValueError("`monto` sólo con una tx de minado de una salida")
        tx.salidas = [replace(tx.salidas[0], monto=monto)]
    prev = id_punta if tipo == "pow-insuficiente" else secrets.token_bytes(32)
    return Bloque(punta.major, punta.minor, int(time.time()) if ahora is None else ahora,
                  prev, secrets.randbits(32), tx, [])
