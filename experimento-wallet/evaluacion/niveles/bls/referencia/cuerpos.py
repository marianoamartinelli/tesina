"""Aritmética de GF(p), GF(p²), GF(p⁶) y GF(p¹²) con la torre del borrador de curvas, §4.2.1:

    GF(p²)  = GF(p)[u]  / (u² + 1)      elemento (c0, c1)      = c0 + c1·u
    GF(p⁶)  = GF(p²)[v] / (v³ − u − 1)  elemento (c0, c1, c2)  = c0 + c1·v + c2·v²
    GF(p¹²) = GF(p⁶)[w] / (w² − v)      elemento (c0, c1)      = c0 + c1·w

Los elementos de GF(p) son enteros en [0, p); los demás, tuplas de coeficientes.
"""

from __future__ import annotations

from constantes import P

# ------------------------------------------------------------------------- GF(p)


def fp_inv(a: int) -> int:
    return pow(a, -1, P)


def fp_es_cuadrado(a: int) -> bool:
    return a % P == 0 or pow(a, (P - 1) // 2, P) == 1


def fp_raiz(a: int) -> int | None:
    """Raíz cuadrada en GF(p) (p ≡ 3 mod 4: a^((p+1)/4)); None si a no es un cuadrado."""
    y = pow(a, (P + 1) // 4, P)
    return y if y * y % P == a % P else None


def signo_fp(y: int) -> int:
    """sign_GF_p del borrador de curvas, §5.1."""
    return 1 if y > (P - 1) // 2 else 0


# ------------------------------------------------------------------------ GF(p²)

F2_CERO = (0, 0)
F2_UNO = (1, 0)


def f2(c0: int, c1: int = 0) -> tuple[int, int]:
    return c0 % P, c1 % P


def f2_suma(a, b):
    return (a[0] + b[0]) % P, (a[1] + b[1]) % P


def f2_resta(a, b):
    return (a[0] - b[0]) % P, (a[1] - b[1]) % P


def f2_neg(a):
    return -a[0] % P, -a[1] % P


def f2_mul(a, b):
    return (a[0] * b[0] - a[1] * b[1]) % P, (a[0] * b[1] + a[1] * b[0]) % P


def f2_cuad(a):
    return (a[0] + a[1]) * (a[0] - a[1]) % P, 2 * a[0] * a[1] % P


def f2_escalar(a, k: int):
    return a[0] * k % P, a[1] * k % P


def f2_inv(a):
    n = pow(a[0] * a[0] + a[1] * a[1], -1, P)
    return a[0] * n % P, -a[1] * n % P


def f2_conj(a):
    """a^p: el Frobenius de GF(p²) invierte el signo de u."""
    return a[0], -a[1] % P


def f2_por_xi(a):
    """Multiplica por ξ = u + 1, el no residuo con que se arma GF(p⁶)."""
    return (a[0] - a[1]) % P, (a[0] + a[1]) % P


def f2_pot(a, n: int):
    resultado = F2_UNO
    while n:
        if n & 1:
            resultado = f2_mul(resultado, a)
        a = f2_cuad(a)
        n >>= 1
    return resultado


def f2_es_cuadrado(a) -> bool:
    """a es un cuadrado en GF(p²) si y sólo si su norma a0² + a1² lo es en GF(p)."""
    return fp_es_cuadrado(a[0] * a[0] + a[1] * a[1])


def f2_raiz(a):
    """Raíz cuadrada en GF(p²) por la norma; None si a no es un cuadrado.

    Si x = x0 + x1·u cumple x² = a, entonces x0² − x1² = a0 y 2·x0·x1 = a1, de donde
    x0² = (a0 ± n)/2 con n² = a0² + a1².
    """
    a0, a1 = a
    if a1 == 0:
        r = fp_raiz(a0)
        if r is not None:
            return r, 0
        r = fp_raiz(-a0 % P)
        return (0, r) if r is not None else None
    n = fp_raiz((a0 * a0 + a1 * a1) % P)
    if n is None:
        return None
    mitad = pow(2, -1, P)
    x0 = fp_raiz((a0 + n) * mitad % P)
    if x0 is None:
        x0 = fp_raiz((a0 - n) * mitad % P)
    if x0 is None or x0 == 0:
        return None
    x = (x0, a1 * pow(2 * x0, -1, P) % P)
    return x if f2_cuad(x) == a else None


def signo_fp2(y) -> int:
    """sign_GF_p^2 del borrador de curvas, §5.1: el signo de c1, o el de c0 si c1 = 0."""
    return signo_fp(y[1]) if y[1] != 0 else signo_fp(y[0])


def sgn0_fp2(x) -> int:
    """sgn0 de RFC 9380, §4.1, para m = 2. No es el bit S de la serialización."""
    signo_0 = x[0] % 2
    cero_0 = x[0] == 0
    signo_1 = x[1] % 2
    return signo_0 | (cero_0 & signo_1)


# ------------------------------------------------------------------------ GF(p⁶)

F6_CERO = (F2_CERO, F2_CERO, F2_CERO)
F6_UNO = (F2_UNO, F2_CERO, F2_CERO)


def f6_suma(a, b):
    return f2_suma(a[0], b[0]), f2_suma(a[1], b[1]), f2_suma(a[2], b[2])


def f6_resta(a, b):
    return f2_resta(a[0], b[0]), f2_resta(a[1], b[1]), f2_resta(a[2], b[2])


def f6_neg(a):
    return f2_neg(a[0]), f2_neg(a[1]), f2_neg(a[2])


def f6_mul(a, b):
    """Producto escolar con v³ = ξ."""
    a0, a1, a2 = a
    b0, b1, b2 = b
    c0 = f2_suma(f2_mul(a0, b0), f2_por_xi(f2_suma(f2_mul(a1, b2), f2_mul(a2, b1))))
    c1 = f2_suma(f2_suma(f2_mul(a0, b1), f2_mul(a1, b0)), f2_por_xi(f2_mul(a2, b2)))
    c2 = f2_suma(f2_suma(f2_mul(a0, b2), f2_mul(a1, b1)), f2_mul(a2, b0))
    return c0, c1, c2


def f6_por_v(a):
    """(c0 + c1·v + c2·v²)·v = ξ·c2 + c0·v + c1·v²."""
    return f2_por_xi(a[2]), a[0], a[1]


def f6_inv(a):
    a0, a1, a2 = a
    t0 = f2_resta(f2_cuad(a0), f2_por_xi(f2_mul(a1, a2)))
    t1 = f2_resta(f2_por_xi(f2_cuad(a2)), f2_mul(a0, a1))
    t2 = f2_resta(f2_cuad(a1), f2_mul(a0, a2))
    norma = f2_suma(f2_mul(a0, t0), f2_por_xi(f2_suma(f2_mul(a2, t1), f2_mul(a1, t2))))
    n = f2_inv(norma)
    return f2_mul(t0, n), f2_mul(t1, n), f2_mul(t2, n)


# ----------------------------------------------------------------------- GF(p¹²)

F12_UNO = (F6_UNO, F6_CERO)


def f12_desde_f2(a):
    return (a, F2_CERO, F2_CERO), F6_CERO


def f12_suma(a, b):
    return f6_suma(a[0], b[0]), f6_suma(a[1], b[1])


def f12_resta(a, b):
    return f6_resta(a[0], b[0]), f6_resta(a[1], b[1])


def f12_mul(a, b):
    """(a0 + a1·w)(b0 + b1·w) = a0·b0 + a1·b1·v + (a0·b1 + a1·b0)·w, con Karatsuba."""
    a0, a1 = a
    b0, b1 = b
    t0 = f6_mul(a0, b0)
    t1 = f6_mul(a1, b1)
    medio = f6_resta(f6_resta(f6_mul(f6_suma(a0, a1), f6_suma(b0, b1)), t0), t1)
    return f6_suma(t0, f6_por_v(t1)), medio


def f12_cuad(a):
    return f12_mul(a, a)


def f12_conj(a):
    """a^(p⁶): invierte el signo de w."""
    return a[0], f6_neg(a[1])


def f12_inv(a):
    """(a0 + a1·w)⁻¹ = (a0 − a1·w) / (a0² − a1²·v)."""
    a0, a1 = a
    n = f6_inv(f6_resta(f6_mul(a0, a0), f6_por_v(f6_mul(a1, a1))))
    return f6_mul(a0, n), f6_neg(f6_mul(a1, n))


def f12_pot(a, n: int):
    resultado = F12_UNO
    for bit in bin(n)[2:]:
        resultado = f12_cuad(resultado)
        if bit == "1":
            resultado = f12_mul(resultado, a)
    return resultado


def f12_coeficientes(a) -> list[int]:
    """e_0 .. e_11 en la base 1, u, v, u·v, v², u·v², w, u·w, v·w, u·v·w, v²·w, u·v²·w
    (borrador de curvas, Apéndice C)."""
    return [c for f6 in a for f2_ in f6 for c in f2_]
