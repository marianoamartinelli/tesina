"""Puntos de E (G1) y de E' (G2), en coordenadas afines, y su codificación comprimida.

Un punto es una tupla (x, y) o None, que representa el punto en el infinito. Las
funciones de grupo son las mismas para las dos curvas; lo que cambia es el cuerpo de las
coordenadas, que se pasa como un objeto con las operaciones.
"""

from __future__ import annotations

from constantes import B1, B2, G1, G2, P, R
from cuerpos import (F2_CERO, f2_escalar, f2_inv, f2_mul, f2_neg, f2_raiz, f2_resta,
                     f2_suma, fp_inv, fp_raiz, signo_fp, signo_fp2)
from errores import ErrorApi


class _Fp:
    cero = 0

    @staticmethod
    def suma(a, b): return (a + b) % P

    @staticmethod
    def resta(a, b): return (a - b) % P

    @staticmethod
    def neg(a): return -a % P

    @staticmethod
    def mul(a, b): return a * b % P

    @staticmethod
    def escalar(a, k): return a * k % P

    @staticmethod
    def inv(a): return fp_inv(a)


class _Fp2:
    cero = F2_CERO
    suma = staticmethod(f2_suma)
    resta = staticmethod(f2_resta)
    neg = staticmethod(f2_neg)
    mul = staticmethod(f2_mul)
    escalar = staticmethod(f2_escalar)
    inv = staticmethod(f2_inv)


class Curva:
    """y² = x³ + a·x + b."""

    def __init__(self, cuerpo, a, b):
        self.k, self.a, self.b = cuerpo, a, b

    def lado_derecho(self, x):
        k = self.k
        return k.suma(k.suma(k.mul(k.mul(x, x), x), k.mul(self.a, x)), self.b)

    def contiene(self, punto) -> bool:
        if punto is None:
            return True
        x, y = punto
        return self.k.mul(y, y) == self.lado_derecho(x)

    def neg(self, punto):
        return None if punto is None else (punto[0], self.k.neg(punto[1]))

    def sumar(self, p1, p2):
        k = self.k
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        (x1, y1), (x2, y2) = p1, p2
        if x1 == x2:
            if y1 != y2 or y1 == k.cero:
                return None                                   # p2 = −p1
            pendiente = k.mul(k.suma(k.escalar(k.mul(x1, x1), 3), self.a),
                              k.inv(k.escalar(y1, 2)))
        else:
            pendiente = k.mul(k.resta(y2, y1), k.inv(k.resta(x2, x1)))
        x3 = k.resta(k.resta(k.mul(pendiente, pendiente), x1), x2)
        return x3, k.resta(k.mul(pendiente, k.resta(x1, x3)), y1)

    def multiplicar(self, n: int, punto):
        if n < 0:
            return self.multiplicar(-n, self.neg(punto))
        resultado = None
        for bit in bin(n)[2:]:
            resultado = self.sumar(resultado, resultado)
            if bit == "1":
                resultado = self.sumar(resultado, punto)
        return resultado

    def en_subgrupo(self, punto) -> bool:
        """Pertenencia al subgrupo de orden r (borrador de curvas, §5.4.1)."""
        return self.multiplicar(R, punto) is None


E = Curva(_Fp, 0, B1)          # y² = x³ + 4 sobre GF(p)
E2 = Curva(_Fp2, F2_CERO, B2)  # y² = x³ + 4·(u + 1) sobre GF(p²)

IDENTIDAD_G1 = bytes([0xC0]) + bytes(47)
IDENTIDAD_G2 = bytes([0xC0]) + bytes(95)


# --------------------------------------------------------------- decodificación

def _bits_de_metadatos(datos: bytes, campo: str) -> tuple[int, int, bytes]:
    """Pasos 2 a 4 de HU-12-02 RN-2: devuelve (I_bit, S_bit, bytes sin metadatos)."""
    m_byte = datos[0] & 0xE0
    if m_byte in (0x20, 0x60, 0xE0):
        raise ErrorApi("POINT_INVALID_ENCODING", campo)
    if not m_byte & 0x80:
        raise ErrorApi("POINT_INVALID_ENCODING", campo)       # C_bit = 0
    resto = bytes([datos[0] & 0x1F]) + datos[1:]
    i_bit, s_bit = (m_byte >> 6) & 1, (m_byte >> 5) & 1
    if i_bit and any(resto):
        raise ErrorApi("POINT_INVALID_ENCODING", campo)
    return i_bit, s_bit, resto


def decodificar_g1(datos: bytes, campo: str):
    """octets_to_point_G1 restringida a la forma comprimida (HU-12-02 RN-2)."""
    if len(datos) != 48:
        raise ErrorApi("INVALID_LENGTH", campo, expected=48, actual=len(datos))
    i_bit, s_bit, resto = _bits_de_metadatos(datos, campo)
    if i_bit:
        return None
    x = int.from_bytes(resto, "big")
    if x >= P:
        raise ErrorApi("POINT_COORDINATE_OUT_OF_RANGE", campo)
    y = fp_raiz(E.lado_derecho(x))
    if y is None:
        raise ErrorApi("POINT_NOT_ON_CURVE", campo)
    if signo_fp(y) != s_bit:
        y = -y % P
    punto = (x, y)
    if not E.en_subgrupo(punto):
        raise ErrorApi("POINT_NOT_IN_SUBGROUP", campo)
    return punto


def decodificar_g2(datos: bytes, campo: str):
    """octets_to_point_G2 restringida a la forma comprimida (HU-12-03 RN-3)."""
    if len(datos) != 96:
        raise ErrorApi("INVALID_LENGTH", campo, expected=96, actual=len(datos))
    i_bit, s_bit, resto = _bits_de_metadatos(datos, campo)
    if i_bit:
        return None
    x1 = int.from_bytes(resto[:48], "big")                    # OS2FE: c1 primero
    x0 = int.from_bytes(resto[48:], "big")
    if x1 >= P or x0 >= P:
        raise ErrorApi("POINT_COORDINATE_OUT_OF_RANGE", campo)
    x = (x0, x1)
    y = f2_raiz(E2.lado_derecho(x))
    if y is None:
        raise ErrorApi("POINT_NOT_ON_CURVE", campo)
    if signo_fp2(y) != s_bit:
        y = f2_neg(y)
    punto = (x, y)
    if not E2.en_subgrupo(punto):
        raise ErrorApi("POINT_NOT_IN_SUBGROUP", campo)
    return punto


# ----------------------------------------------------------------- codificación

def codificar_g1(punto) -> bytes:
    """point_to_octets_G1 con C_bit = 1 (borrador de curvas, §5.3)."""
    if punto is None:
        return IDENTIDAD_G1
    x, y = punto
    datos = bytearray(x.to_bytes(48, "big"))
    datos[0] |= 0x80 | (signo_fp(y) << 5)
    return bytes(datos)


def codificar_g2(punto) -> bytes:
    """point_to_octets_G2 con C_bit = 1: x.c1 y después x.c0."""
    if punto is None:
        return IDENTIDAD_G2
    (x0, x1), y = punto
    datos = bytearray(x1.to_bytes(48, "big") + x0.to_bytes(48, "big"))
    datos[0] |= 0x80 | (signo_fp2(y) << 5)
    return bytes(datos)


def generador_g1():
    return G1


def generador_g2():
    return G2

