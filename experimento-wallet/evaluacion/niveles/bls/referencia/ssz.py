"""SSZ de los tipos de tamaño fijo de HU-17-01 (consensus specs, ssz/simple-serialize.md):
serialización, deserialización estricta, merkleización y mapeo JSON."""

from __future__ import annotations

import hashlib

from errores import ErrorApi
from validacion import a_bytes, entero_decimal


class Uint:
    def __init__(self, bits: int):
        self.largo = bits // 8


class Booleano:
    largo = 1


class BytesN:
    def __init__(self, n: int):
        self.largo = n


class Vector:
    def __init__(self, elemento, cantidad: int):
        self.elemento, self.cantidad = elemento, cantidad
        self.largo = elemento.largo * cantidad


class Contenedor:
    def __init__(self, campos: list[tuple[str, object]]):
        self.campos = campos
        self.largo = sum(tipo.largo for _, tipo in campos)


BYTES4, BYTES32, BYTES48, BYTES96 = BytesN(4), BytesN(32), BytesN(48), BytesN(96)
UINT64 = Uint(64)
FORK_DATA = Contenedor([("current_version", BYTES4), ("genesis_validators_root", BYTES32)])
SIGNING_DATA = Contenedor([("object_root", BYTES32), ("domain", BYTES32)])
DEPOSIT_MESSAGE = Contenedor([("pubkey", BYTES48), ("withdrawal_credentials", BYTES32),
                              ("amount", UINT64)])
DEPOSIT_DATA = Contenedor(DEPOSIT_MESSAGE.campos + [("signature", BYTES96)])
DEPOSIT = Contenedor([("proof", Vector(BYTES32, 33)), ("data", DEPOSIT_DATA)])

TIPOS = {
    "boolean": Booleano(),
    **{f"uint{n}": Uint(n) for n in (8, 16, 32, 64, 128, 256)},
    "Bytes4": BYTES4, "Bytes32": BYTES32, "Bytes48": BYTES48, "Bytes96": BYTES96,
    "ForkData": FORK_DATA, "SigningData": SIGNING_DATA, "DepositMessage": DEPOSIT_MESSAGE,
    "DepositData": DEPOSIT_DATA, "Deposit": DEPOSIT,
}


# ------------------------------------------------------------------ desde JSON

def desde_json(tipo, valor, campo: str):
    """Valor de Python desde el mapeo JSON (HU-17-01 RN-2), con sus errores."""
    if isinstance(tipo, Uint):
        return entero_decimal(valor, campo, 2 ** (8 * tipo.largo) - 1)
    if isinstance(tipo, Booleano):
        if not isinstance(valor, bool):
            raise ErrorApi("VALIDATION_ERROR", campo)
        return valor
    if isinstance(tipo, BytesN):
        datos = a_bytes(valor, campo)
        if len(datos) != tipo.largo:
            raise ErrorApi("INVALID_LENGTH", campo, expected=tipo.largo, actual=len(datos))
        return datos
    if isinstance(tipo, Vector):
        if not isinstance(valor, list):
            raise ErrorApi("VALIDATION_ERROR", campo)
        if len(valor) != tipo.cantidad:
            raise ErrorApi("VALIDATION_ERROR", campo)
        return [desde_json(tipo.elemento, v, f"{campo}[{i}]") for i, v in enumerate(valor)]
    if not isinstance(valor, dict):
        raise ErrorApi("VALIDATION_ERROR", campo)
    resultado = {}
    for nombre, subtipo in tipo.campos:
        if nombre not in valor:
            raise ErrorApi("VALIDATION_ERROR", f"{campo}.{nombre}")
        resultado[nombre] = desde_json(subtipo, valor[nombre], f"{campo}.{nombre}")
    return resultado


def a_json(tipo, valor):
    if isinstance(tipo, Uint):
        return str(valor)
    if isinstance(tipo, Booleano):
        return valor
    if isinstance(tipo, BytesN):
        return "0x" + valor.hex()
    if isinstance(tipo, Vector):
        return [a_json(tipo.elemento, v) for v in valor]
    return {nombre: a_json(subtipo, valor[nombre]) for nombre, subtipo in tipo.campos}


# --------------------------------------------------------------- serialización

def serializar(tipo, valor) -> bytes:
    if isinstance(tipo, Uint):
        return valor.to_bytes(tipo.largo, "little")
    if isinstance(tipo, Booleano):
        return b"\x01" if valor else b"\x00"
    if isinstance(tipo, BytesN):
        return valor
    if isinstance(tipo, Vector):
        return b"".join(serializar(tipo.elemento, v) for v in valor)
    return b"".join(serializar(subtipo, valor[nombre]) for nombre, subtipo in tipo.campos)


def deserializar(tipo, datos: bytes, campo: str):
    """Deserialización estricta: longitud exacta y booleanos canónicos (RN-4)."""
    if len(datos) != tipo.largo:
        raise ErrorApi("SSZ_INVALID_BYTES", campo, reason="length")
    return _leer(tipo, datos, campo)


def _leer(tipo, datos: bytes, campo: str):
    if isinstance(tipo, Uint):
        return int.from_bytes(datos, "little")
    if isinstance(tipo, Booleano):
        if datos not in (b"\x00", b"\x01"):
            raise ErrorApi("SSZ_INVALID_BYTES", campo, reason="boolean")
        return datos == b"\x01"
    if isinstance(tipo, BytesN):
        return datos
    if isinstance(tipo, Vector):
        n = tipo.elemento.largo
        return [_leer(tipo.elemento, datos[i * n:(i + 1) * n], campo) for i in range(tipo.cantidad)]
    resultado, inicio = {}, 0
    for nombre, subtipo in tipo.campos:
        resultado[nombre] = _leer(subtipo, datos[inicio:inicio + subtipo.largo], campo)
        inicio += subtipo.largo
    return resultado


# --------------------------------------------------------------- merkleización

def _merkleizar(trozos: list[bytes]) -> bytes:
    """merkleize sin límite: completa con trozos en cero hasta la potencia de 2 siguiente."""
    ancho = 1
    while ancho < len(trozos):
        ancho *= 2
    capa = trozos + [bytes(32)] * (ancho - len(trozos))
    while len(capa) > 1:
        capa = [hashlib.sha256(capa[i] + capa[i + 1]).digest() for i in range(0, len(capa), 2)]
    return capa[0]


def _empaquetar(datos: bytes) -> list[bytes]:
    """pack: bytes en trozos de 32, el último completado con ceros."""
    datos = datos + bytes(-len(datos) % 32)
    return [datos[i:i + 32] for i in range(0, len(datos), 32)]


def hash_tree_root(tipo, valor) -> bytes:
    if isinstance(tipo, (Uint, Booleano, BytesN)):
        return _merkleizar(_empaquetar(serializar(tipo, valor)))
    if isinstance(tipo, Vector):
        return _merkleizar([hash_tree_root(tipo.elemento, v) for v in valor])
    return _merkleizar([hash_tree_root(subtipo, valor[nombre]) for nombre, subtipo in tipo.campos])


def tipo_de_nombre(valor, campo: str = "type"):
    if not isinstance(valor, str):
        raise ErrorApi("VALIDATION_ERROR", campo)
    if valor not in TIPOS:
        raise ErrorApi("VALIDATION_ERROR", campo)
    return TIPOS[valor]

