"""Lectura de los campos de una solicitud con los errores y la precedencia de
spec-bls/00-fundaciones/modelo-de-errores.md §4 (pasos 3.1 a 3.5) y codificacion.md."""

from __future__ import annotations

import re

from constantes import P, R
from errores import ErrorApi

AUSENTE = object()

_HEX = re.compile(r"0x(?:[0-9a-fA-F]{2})*")
_DECIMAL = re.compile(r"0|[1-9][0-9]*")


def obtener(objeto: dict, nombre: str, campo: str | None = None, requerido: bool = True):
    """Paso 3.1: presencia. Devuelve AUSENTE si es opcional y falta."""
    if nombre not in objeto:
        if requerido:
            raise ErrorApi("VALIDATION_ERROR", campo or nombre)
        return AUSENTE
    return objeto[nombre]


def a_texto(valor, campo: str) -> str:
    if not isinstance(valor, str):
        raise ErrorApi("VALIDATION_ERROR", campo)
    return valor


def a_objeto(valor, campo: str) -> dict:
    if not isinstance(valor, dict):
        raise ErrorApi("VALIDATION_ERROR", campo)
    return valor


def a_lista(valor, campo: str) -> list:
    if not isinstance(valor, list):
        raise ErrorApi("VALIDATION_ERROR", campo)
    return valor


def a_booleano(valor, campo: str) -> bool:
    if not isinstance(valor, bool):
        raise ErrorApi("VALIDATION_ERROR", campo)
    return valor


def a_bytes(valor, campo: str) -> bytes:
    """Pasos 3.2 y 3.3 para bytes (codificacion.md §2)."""
    texto = a_texto(valor, campo)
    if not _HEX.fullmatch(texto):
        raise ErrorApi("INVALID_HEX", campo)
    return bytes.fromhex(texto[2:])


def con_largo(datos: bytes, largo: int, campo: str) -> bytes:
    """Paso 3.4."""
    if len(datos) != largo:
        raise ErrorApi("INVALID_LENGTH", campo, expected=largo, actual=len(datos))
    return datos


def bytes_fijos(valor, largo: int, campo: str) -> bytes:
    return con_largo(a_bytes(valor, campo), largo, campo)


def a_entero(valor, campo: str, minimo: int, maximo: int) -> int:
    """Entero JSON (no booleano, no cadena, sin parte fraccionaria) dentro de un rango."""
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise ErrorApi("VALIDATION_ERROR", campo)
    if not minimo <= valor <= maximo:
        raise ErrorApi("VALIDATION_ERROR", campo)
    return valor


def entero_decimal(valor, campo: str, maximo: int) -> int:
    """Cadena decimal de codificacion.md §5, con tope."""
    texto = a_texto(valor, campo)
    if not _DECIMAL.fullmatch(texto):
        raise ErrorApi("VALIDATION_ERROR", campo)
    if len(texto) > len(str(maximo)) or int(texto) > maximo:
        raise ErrorApi("VALIDATION_ERROR", campo)
    return int(texto)


def es_decimal(valor) -> bool:
    return isinstance(valor, str) and _DECIMAL.fullmatch(valor) is not None


def clave_secreta(valor, campo: str = "secret_key") -> int:
    """Bytes32 con 1 ≤ SK < r (HU-14-01 RN-1)."""
    sk = int.from_bytes(bytes_fijos(valor, 32, campo), "big")
    if not 1 <= sk < R:
        raise ErrorApi("INVALID_SECRET_KEY", campo)
    return sk


def elemento_fp(valor, campo: str) -> int:
    """Fp de codificacion.md §3: 48 bytes big-endian, menor que p."""
    x = int.from_bytes(bytes_fijos(valor, 48, campo), "big")
    if x >= P:
        raise ErrorApi("POINT_COORDINATE_OUT_OF_RANGE", campo)
    return x


def elemento_fp2(valor, campo: str) -> tuple[int, int]:
    objeto = a_objeto(valor, campo)
    c0 = elemento_fp(obtener(objeto, "c0", f"{campo}.c0"), f"{campo}.c0")
    c1 = elemento_fp(obtener(objeto, "c1", f"{campo}.c1"), f"{campo}.c1")
    return c0, c1


def fp_hex(v: int) -> str:
    return f"0x{v:096x}"


def fp2_json(v) -> dict:
    return {"c0": fp_hex(v[0]), "c1": fp_hex(v[1])}


def hx(datos: bytes) -> str:
    return "0x" + datos.hex()
