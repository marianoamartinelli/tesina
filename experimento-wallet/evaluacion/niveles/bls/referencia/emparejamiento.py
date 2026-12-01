"""Emparejamiento óptimo de Ate del borrador de curvas, Apéndice A.2, evaluado literalmente.

El pseudocódigo opera sobre puntos de G2 en la curva sin twist E(GF(p¹²)). El punto T del
lazo se guarda en E'(GF(p²)) y se lleva a E(GF(p¹²)) con psi(x', y') = (x'/w², y'/w³)
(§4.2.1) sólo para evaluar Line_function: como psi es un homomorfismo, psi(T + T) =
psi(T) + psi(T), y el valor de cada línea es exactamente el del pseudocódigo. La pendiente
en E es la de E' por w⁻¹: (3·x_A²)/(2·y_A) = (3·x'²/(2·y'))·w⁻¹, e igual para la cuerda.
"""

from __future__ import annotations

from constantes import CHI, P, R
from cuerpos import (F2_CERO, F6_CERO, F12_UNO, f2_cuad, f2_escalar, f2_inv, f2_mul,
                     f2_resta, f12_conj, f12_cuad, f12_desde_f2, f12_inv, f12_mul, f12_pot,
                     f12_resta, f12_suma)
from curva import E2

_W = (F6_CERO, ((1, 0), F2_CERO, F2_CERO))       # w
_W_INV = f12_inv(_W)                              # w⁻¹
_W_INV2 = f12_mul(_W_INV, _W_INV)                 # w⁻²
_W_INV3 = f12_mul(_W_INV2, _W_INV)                # w⁻³

# Dígitos c_0 .. c_N de c = chi en {−1, 0, 1}: chi < 0, así que son los bits de |chi| con
# signo negativo; c_N = −1.
_DIGITOS = [-((-CHI) >> i & 1) for i in range((-CHI).bit_length())]

# (p¹² − 1)/r = (p⁶ − 1)·(p⁶ + 1)/r; r divide a p⁴ − p² + 1, que divide a p⁶ + 1.
_EXPONENTE_DIFICIL = (P ** 6 + 1) // R


def _escalar_f12(a_f2, constante):
    """Elemento a de GF(p²) por una constante de GF(p¹²)."""
    return f12_mul(f12_desde_f2(a_f2), constante)


def _linea(a, b, punto_p):
    """Line_function(psi(A), psi(B), P) del Apéndice A con A, B en E'(GF(p²))."""
    x_p, y_p = punto_p
    xa, ya = a
    xb, yb = b
    x_p12 = f12_desde_f2((x_p, 0))
    y_p12 = f12_desde_f2((y_p, 0))
    xa_sin_twist = _escalar_f12(xa, _W_INV2)              # x_A = x'_A / w²
    if a == b:
        pendiente = f2_mul(f2_escalar(f2_cuad(xa), 3), f2_inv(f2_escalar(ya, 2)))
    elif xa == xb:                                        # A = −B: recta vertical
        return f12_resta(x_p12, xa_sin_twist)
    else:
        pendiente = f2_mul(f2_resta(yb, ya), f2_inv(f2_resta(xb, xa)))
    l = _escalar_f12(pendiente, _W_INV)                   # l = l'·w⁻¹
    ya_sin_twist = _escalar_f12(ya, _W_INV3)              # y_A = y'_A / w³
    # l·(x − x_A) + y_A − y
    return f12_resta(f12_suma(f12_mul(l, f12_resta(x_p12, xa_sin_twist)), ya_sin_twist), y_p12)


def lazo_de_miller(p, q):
    """El lazo de A.2 sin el exponente final; p en G1 y q en G2, ninguno el infinito."""
    f = F12_UNO
    t = E2.neg(q) if _DIGITOS[-1] == -1 else q
    menos_q = E2.neg(q)
    for c_i in reversed(_DIGITOS[:-1]):
        f = f12_mul(f12_cuad(f), _linea(t, t, p))
        t = E2.sumar(t, t)
        if c_i == 1:
            f = f12_mul(f, _linea(t, q, p))
            t = E2.sumar(t, q)
        elif c_i == -1:
            f = f12_mul(f, _linea(t, menos_q, p))
            t = E2.sumar(t, menos_q)
    return f


def exponente_final(f):
    """f^((p¹² − 1)/r): f^(p⁶ − 1) = conj(f)/f, y después la potencia (p⁶ + 1)/r."""
    f = f12_mul(f12_conj(f), f12_inv(f))
    return f12_pot(f, _EXPONENTE_DIFICIL)


def emparejamiento(p, q):
    """e(P, Q) del Apéndice A.2; 1 si P o Q es el infinito."""
    if p is None or q is None:
        return F12_UNO
    return exponente_final(lazo_de_miller(p, q))


def producto_es_uno(pares) -> bool:
    """¿∏ e(P_i, Q_i) = 1? Un solo exponente final para todos los pares."""
    f = F12_UNO
    for p, q in pares:
        if p is not None and q is not None:
            f = f12_mul(f, lazo_de_miller(p, q))
    return exponente_final(f) == F12_UNO

