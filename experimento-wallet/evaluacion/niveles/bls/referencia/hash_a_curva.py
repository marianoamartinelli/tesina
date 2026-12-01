"""Suite BLS12381G2_XMD:SHA-256_SSWU_RO_ de RFC 9380 (§3, §5, §6.6.2, §6.6.3, §7, §8.8.2,
Apéndice E.3)."""

from __future__ import annotations

import hashlib

from constantes import H_EFF, ISO_A, ISO_B, ISO_X_DEN, ISO_X_NUM, ISO_Y_DEN, ISO_Y_NUM, P, SSWU_Z
from cuerpos import (F2_CERO, F2_UNO, f2_cuad, f2_es_cuadrado, f2_inv, f2_mul, f2_neg,
                     f2_raiz, f2_suma, sgn0_fp2)
from curva import E2, Curva, _Fp2

DST_FIRMA = b"BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_"
LONGITUD_MAXIMA = 255 * 32       # ell ≤ 255 con b_in_bytes = 32

E_ISO = Curva(_Fp2, ISO_A, ISO_B)   # y² = x³ + A'·x + B', donde corre SSWU


def preparar_dst(dst: bytes) -> bytes:
    """RFC 9380 §5.3.3: un DST de más de 255 bytes se reemplaza por su hash."""
    if len(dst) > 255:
        return hashlib.sha256(b"H2C-OVERSIZE-DST-" + dst).digest()
    return dst


def expand_message_xmd(mensaje: bytes, dst: bytes, largo: int) -> bytes:
    """RFC 9380 §5.3.1 con H = SHA-256 (b_in_bytes = 32, s_in_bytes = 64)."""
    dst = preparar_dst(dst)
    ell = -(-largo // 32)
    if ell > 255 or largo > 65535 or len(dst) > 255:
        raise ValueError("expand_message_xmd: parámetros fuera de rango")
    dst_prima = dst + bytes([len(dst)])
    msg_prima = bytes(64) + mensaje + largo.to_bytes(2, "big") + b"\x00" + dst_prima
    b0 = hashlib.sha256(msg_prima).digest()
    bloques = [hashlib.sha256(b0 + b"\x01" + dst_prima).digest()]
    for i in range(2, ell + 1):
        mezcla = bytes(x ^ y for x, y in zip(b0, bloques[-1]))
        bloques.append(hashlib.sha256(mezcla + bytes([i]) + dst_prima).digest())
    return b"".join(bloques)[:largo]


def hash_to_field(mensaje: bytes, dst: bytes, cantidad: int = 2) -> list[tuple[int, int]]:
    """RFC 9380 §5.2 con m = 2 y L = 64."""
    m, largo_l = 2, 64
    uniformes = expand_message_xmd(mensaje, dst, cantidad * m * largo_l)
    resultado = []
    for i in range(cantidad):
        coeficientes = []
        for j in range(m):
            inicio = largo_l * (j + i * m)
            coeficientes.append(int.from_bytes(uniformes[inicio:inicio + largo_l], "big") % P)
        resultado.append((coeficientes[0], coeficientes[1]))
    return resultado


def sswu(u):
    """Simplified SWU sobre E_iso (RFC 9380 §6.6.2)."""
    a, b, z = ISO_A, ISO_B, SSWU_Z
    z_u2 = f2_mul(z, f2_cuad(u))
    denominador = f2_suma(f2_cuad(z_u2), z_u2)                    # Z²·u⁴ + Z·u²
    tv1 = F2_CERO if denominador == F2_CERO else f2_inv(denominador)   # inv0
    if tv1 == F2_CERO:
        x1 = f2_mul(b, f2_inv(f2_mul(z, a)))
    else:
        x1 = f2_mul(f2_mul(f2_neg(b), f2_inv(a)), f2_suma(F2_UNO, tv1))
    gx1 = E_ISO.lado_derecho(x1)
    if f2_es_cuadrado(gx1):
        x, y = x1, f2_raiz(gx1)
    else:
        x = f2_mul(z_u2, x1)
        y = f2_raiz(E_ISO.lado_derecho(x))
    if sgn0_fp2(u) != sgn0_fp2(y):
        y = f2_neg(y)
    return x, y


def _evaluar(coeficientes, x):
    acumulado = F2_CERO
    for c in reversed(coeficientes):
        acumulado = f2_suma(f2_mul(acumulado, x), c)
    return acumulado


def iso_map(punto):
    """Isogenia de grado 3 de E_iso a E' (RFC 9380, Apéndice E.3); si un denominador se
    anula, el resultado es el infinito (§6.6.3)."""
    if punto is None:
        return None
    x, y = punto
    x_den = _evaluar(ISO_X_DEN, x)
    y_den = _evaluar(ISO_Y_DEN, x)
    if x_den == F2_CERO or y_den == F2_CERO:
        return None
    return (f2_mul(_evaluar(ISO_X_NUM, x), f2_inv(x_den)),
            f2_mul(y, f2_mul(_evaluar(ISO_Y_NUM, x), f2_inv(y_den))))


def map_to_curve(u):
    return iso_map(sswu(u))


def clear_cofactor(punto):
    """RFC 9380 §7: h_eff·P."""
    return E2.multiplicar(H_EFF, punto)


def hash_to_curve(mensaje: bytes, dst: bytes = DST_FIRMA) -> dict:
    """RFC 9380 §3, con los valores intermedios que expone HU-13-02."""
    u = hash_to_field(mensaje, dst, 2)
    q0, q1 = map_to_curve(u[0]), map_to_curve(u[1])
    return {"u": u, "q0": q0, "q1": q1, "point": clear_cofactor(E2.sumar(q0, q1))}


def hash_to_g2(mensaje: bytes, dst: bytes = DST_FIRMA):
    return hash_to_curve(mensaje, dst)["point"]
