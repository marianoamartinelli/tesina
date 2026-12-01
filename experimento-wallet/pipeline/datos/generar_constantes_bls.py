#!/usr/bin/env python3
"""Genera `constantes-bls.json`: constantes de BLS12-381 y de la suite de hash to curve a
G2 que el nivel `bls` entrega como dato (formato: spec-bls/00-fundaciones/constantes-provistas.md).

Ningún valor está escrito a mano. Cada constante se extrae del texto de un documento del
corpus del nivel (`experimento-wallet/corpus/bls/documentos/`), citado junto a la
función que la lee, y se verifica antes de escribir; si una verificación falla, no se
escribe nada.

- `bls12_381`: draft-irtf-cfrg-pairing-friendly-curves-16, §4.2.1 (chi, p, r, x, y, h,
  b, x'_0, x'_1, y'_0, y'_1, h', b').
- `hash_to_curve_g2`: RFC 9380, §8.8.2 (p, E, Z, A', B', h_eff) y Apéndice E.3
  (k_(1,0) .. k_(4,2)).

Verificaciones (aritmética propia, sólo biblioteca estándar):
- p y r primos (Miller-Rabin con 64 bases); p y r coinciden con las fórmulas de la familia
  BLS12 de §2.4 evaluadas en chi; chi ≡ 1 (mod 3); p de 381 bits; la p de RFC 9380 es la
  del borrador; la E de RFC 9380 es la E' del borrador.
- BP en E y BP' en E'; r·BP y r·BP' son el infinito.
- Cofactores: h·r cae en el intervalo de Hasse de p + 1 y es uno de los seis órdenes
  posibles de un twist séxtico de E (traza t, 4p − t² = 3f²); h·r anula puntos al azar de
  E y ninguno de los otros cinco candidatos los anula. Lo mismo para h'·r sobre E'(GF(p²)),
  cuya traza además es uno de los seis candidatos derivados de la de E sobre GF(p²)
  (t² − 2p). gcd(h, r) = gcd(h', r) = 1.
- Isogenia: lleva puntos al azar de E_iso (y² = x³ + A'·x + B') a puntos de E'.
- Z de SSWU: no es un cuadrado en GF(p²), es distinto de −1 y g(B'/(Z·A')) es un cuadrado
  (RFC 9380 §6.6.2; la condición de irreducibilidad de g(x) − Z no se verifica).
- h_eff·P está en G2 (r·h_eff·P = infinito, h_eff·P ≠ infinito) y es igual al resultado
  de `clear_cofactor_bls12381_g2` de RFC 9380 Apéndice G.3 (método con psi, cuyo
  parámetro c1 se lee del texto y se compara con chi) para puntos al azar de E'.

Uso:
    python3 experimento-wallet/pipeline/datos/generar_constantes_bls.py           # escribe
    python3 experimento-wallet/pipeline/datos/generar_constantes_bls.py --check   # compara
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "constantes-bls.json"
CORPUS = AQUI.parent.parent / "corpus" / "bls" / "documentos"
BORRADOR_CURVAS = CORPUS / "draft-irtf-cfrg-pairing-friendly-curves-16.md"
RFC9380 = CORPUS / "rfc9380.md"


def falla(mensaje: str) -> None:
    raise SystemExit(f"FALLA: {mensaje}")


# --------------------------------------------------------------- extracción del texto

def seccion(texto: str, inicio: str, fin: str) -> str:
    """Texto entre el encabezado markdown `inicio` y el siguiente `fin`."""
    a = texto.find(inicio)
    if a < 0:
        falla(f"no se encontró el encabezado {inicio!r}")
    b = texto.find(fin, a + len(inicio))
    if b < 0:
        falla(f"no se encontró el encabezado {fin!r}")
    return texto[a:b]


def pegar_lineas(fragmento: str) -> str:
    """Une un valor partido en varias líneas (los hexadecimales largos de los RFC se
    cortan en cualquier dígito) quitando el salto y la sangría."""
    return re.sub(r"\s*\n\s*", "", fragmento.strip())


def valor_etiquetado(sec: str, etiqueta: str) -> str:
    """Valor de una línea `etiqueta: valor` del borrador, con sus líneas de continuación
    (hasta la línea en blanco)."""
    m = re.search(rf"^[ \t]*{re.escape(etiqueta)}:[ \t]*(.*?)(?:\n[ \t]*\n)", sec,
                  re.MULTILINE | re.DOTALL)
    if not m:
        falla(f"no se encontró {etiqueta!r}")
    return pegar_lineas(m.group(1))


def hexa(cadena: str, nombre: str) -> int:
    if not re.fullmatch(r"0x[0-9a-fA-F]+", cadena):
        falla(f"{nombre}: {cadena!r} no es un entero hexadecimal")
    return int(cadena, 16)


def leer_borrador() -> dict:
    """draft-irtf-cfrg-pairing-friendly-curves-16, §4.2.1."""
    sec = seccion(BORRADOR_CURVAS.read_text(encoding="utf-8"),
                  "### 4.2.1.  BLS Curves", "### 4.2.2.")
    m = re.search(r"chi = (-?\s*2\^\d+(?:\s*[-+]\s*2\^\d+)*)", sec)
    if not m:
        falla("§4.2.1: no se encontró chi")
    chi = 0
    for signo, exponente in re.findall(r"([-+]?)\s*2\^(\d+)", m.group(1)):
        chi += (-1 if signo == "-" else 1) * 2 ** int(exponente)
    if not re.search(r"E: y\^2 = x\^3 \+ 4 and E': y\^2 = x\^3 \+ 4 \* \(u \+ 1\)", sec):
        falla("§4.2.1: no se encontraron las ecuaciones de E y E'")
    if valor_etiquetado(sec, "b") != "4":
        falla("§4.2.1: b no es 4")
    mb2 = re.fullmatch(r"(\d+) \* \(u \+ 1\)", valor_etiquetado(sec, "b'"))
    if not mb2:
        falla("§4.2.1: b' no tiene la forma k * (u + 1)")
    if not re.search(r"GF\(p\^2\) = GF\(p\)\[u\] / \(u\^2 \+ 1\)", sec):
        falla("§4.2.1: no se encontró la torre GF(p^2) = GF(p)[u] / (u^2 + 1)")
    return {
        "chi": chi,
        "p": hexa(valor_etiquetado(sec, "p"), "p"),
        "r": hexa(valor_etiquetado(sec, "r"), "r"),
        "x": hexa(valor_etiquetado(sec, "x"), "x"),
        "y": hexa(valor_etiquetado(sec, "y"), "y"),
        "h": hexa(valor_etiquetado(sec, "h"), "h"),
        "b": 4,
        "b_prima": int(mb2.group(1)),
        "x_0": hexa(valor_etiquetado(sec, "x'_0"), "x'_0"),
        "x_1": hexa(valor_etiquetado(sec, "x'_1"), "x'_1"),
        "y_0": hexa(valor_etiquetado(sec, "y'_0"), "y'_0"),
        "y_1": hexa(valor_etiquetado(sec, "y'_1"), "y'_1"),
        "h_prima": hexa(valor_etiquetado(sec, "h'"), "h'"),
    }


def elemento_fp2(expresion: str, p: int, nombre: str) -> tuple[int, int]:
    """`0xA + 0xB * I`, `0xB * I` o `0xA` (RFC 9380 escribe GF(p²) en la base (1, I))."""
    c0 = c1 = 0
    for termino in expresion.split("+"):
        termino = termino.strip()
        m = re.fullmatch(r"(0x[0-9a-fA-F]+)(\s*\*\s*I)?", termino)
        if not m:
            falla(f"{nombre}: término no reconocido {termino!r}")
        if m.group(2):
            c1 += int(m.group(1), 16)
        else:
            c0 += int(m.group(1), 16)
    if c0 >= p or c1 >= p:
        falla(f"{nombre}: coeficiente fuera de rango")
    return c0, c1


def leer_rfc9380(p: int) -> dict:
    """RFC 9380, §8.8.2 y Apéndice E.3."""
    texto = RFC9380.read_text(encoding="utf-8")
    sec = seccion(texto, "### 8.8.2.  BLS12-381 G2", "## 8.9.")
    mp = re.search(r"-  p: (0x[0-9a-f\s]+?)\n\s*\n", sec)
    if not mp:
        falla("RFC 9380 §8.8.2: no se encontró p")
    p_rfc = hexa(pegar_lineas(mp.group(1)), "p de RFC 9380")
    if not re.search(r"\*  E: y\^2 = x\^3 \+ 4 \* \(1 \+ I\)", sec):
        falla("RFC 9380 §8.8.2: no se encontró E")
    if not re.search(r"\*  Z: -\(2 \+ I\)", sec):
        falla("RFC 9380 §8.8.2: Z no tiene la forma -(2 + I)")
    ma = re.search(r"A' = (\d+) \* I", sec)
    mb = re.search(r"B' = (\d+) \* \(1 \+ I\)", sec)
    mh = re.search(r"\*  h_eff: (0x[0-9a-f\s]+?)\n\s*\n", sec)
    if not (ma and mb and mh):
        falla("RFC 9380 §8.8.2: falta A', B' o h_eff")
    g3 = seccion(texto, "## G.3.  Cofactor Clearing for BLS12-381 G2", "# Appendix H.")
    mc = re.search(r"c1 = (-?\d+)\s+# the BLS parameter for BLS12-381", g3)
    if not mc:
        falla("RFC 9380 G.3: no se encontró el parámetro c1 de clear_cofactor_bls12381_g2")
    e3 = seccion(texto, "## E.3.  3-Isogeny Map for BLS12-381 G2", "# Appendix F.")
    k = {}
    for i, j, cuerpo in re.findall(r"\*  k_\((\d),(\d)\) = (.*?)(?=\n\s*\n)", e3, re.DOTALL):
        k[(int(i), int(j))] = elemento_fp2(pegar_lineas(cuerpo), p, f"k_({i},{j})")
    esperadas = {(1, j) for j in range(4)} | {(2, j) for j in range(2)} \
        | {(3, j) for j in range(4)} | {(4, j) for j in range(3)}
    if set(k) != esperadas:
        falla(f"RFC 9380 E.3: constantes encontradas {sorted(k)}")
    # Grados de los polinomios: x_den y y_den son mónicos (coeficiente líder 1).
    if not re.search(r"x_den = x'\^2 \+ k_\(2,1\) \* x' \+ k_\(2,0\)", e3):
        falla("RFC 9380 E.3: x_den no es x'^2 + k_(2,1) * x' + k_(2,0)")
    if not re.search(r"y_den = x'\^3 \+ k_\(4,2\) \* x'\^2 \+ k_\(4,1\) \* x' \+ k_\(4,0\)", e3):
        falla("RFC 9380 E.3: y_den no es x'^3 + k_(4,2) * x'^2 + k_(4,1) * x' + k_(4,0)")
    return {
        "p": p_rfc,
        "z": ((-2) % p, (-1) % p),
        "a_prima": (0, int(ma.group(1))),
        "b_prima": (int(mb.group(1)), int(mb.group(1))),
        "h_eff": hexa(pegar_lineas(mh.group(1)), "h_eff"),
        "k": k,
        "chi_g3": int(mc.group(1)),
    }


# ----------------------------------------------------- aritmética para las verificaciones

def es_primo(n: int, rondas: int = 64) -> bool:
    if n < 2:
        return False
    pequenos = [q for q in range(2, 400) if all(q % d for d in range(2, int(q ** 0.5) + 1))]
    for q in pequenos:
        if n % q == 0:
            return n == q
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    azar = random.Random(n & 0xFFFFFFFF)
    for _ in range(rondas):
        a = azar.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


class Cuerpo:
    """GF(p) o GF(p²) = GF(p)[u]/(u² + 1); un elemento de GF(p²) es (c0, c1)."""

    def __init__(self, p: int, grado: int):
        self.p, self.grado = p, grado

    def cero(self):
        return 0 if self.grado == 1 else (0, 0)

    def uno(self):
        return 1 if self.grado == 1 else (1, 0)

    def de_entero(self, n: int):
        return n % self.p if self.grado == 1 else (n % self.p, 0)

    def suma(self, a, b):
        p = self.p
        return (a + b) % p if self.grado == 1 else ((a[0] + b[0]) % p, (a[1] + b[1]) % p)

    def resta(self, a, b):
        p = self.p
        return (a - b) % p if self.grado == 1 else ((a[0] - b[0]) % p, (a[1] - b[1]) % p)

    def mul(self, a, b):
        p = self.p
        if self.grado == 1:
            return a * b % p
        return ((a[0] * b[0] - a[1] * b[1]) % p, (a[0] * b[1] + a[1] * b[0]) % p)

    def inv(self, a):
        p = self.p
        if self.grado == 1:
            return pow(a, -1, p)
        n = pow(a[0] * a[0] + a[1] * a[1], -1, p)
        return (a[0] * n % p, -a[1] * n % p)

    def potencia(self, a, n: int):
        resultado = self.uno()
        while n:
            if n & 1:
                resultado = self.mul(resultado, a)
            a = self.mul(a, a)
            n >>= 1
        return resultado

    def es_cuadrado(self, a) -> bool:
        p = self.p
        norma = a if self.grado == 1 else (a[0] * a[0] + a[1] * a[1]) % p
        return norma == 0 or pow(norma, (p - 1) // 2, p) == 1

    def raiz(self, a):
        """Raíz cuadrada (p ≡ 3 mod 4); en GF(p²) por la norma. Supone a cuadrado."""
        p = self.p

        def raiz_p(v):
            return pow(v, (p + 1) // 4, p)

        if self.grado == 1:
            y = raiz_p(a)
        else:
            a0, a1 = a
            if a1 == 0:
                y = (raiz_p(a0), 0) if pow(a0, (p - 1) // 2, p) in (0, 1) else (0, raiz_p(-a0 % p))
            else:
                n = raiz_p((a0 * a0 + a1 * a1) % p)
                x0c = (a0 + n) * pow(2, -1, p) % p
                if pow(x0c, (p - 1) // 2, p) != 1:
                    x0c = (a0 - n) * pow(2, -1, p) % p
                x0 = raiz_p(x0c)
                y = (x0, a1 * pow(2 * x0, -1, p) % p)
        if self.mul(y, y) != a:
            falla("raíz cuadrada incorrecta")
        return y

    def azar(self, gen: random.Random):
        if self.grado == 1:
            return gen.randrange(self.p)
        return (gen.randrange(self.p), gen.randrange(self.p))


class Curva:
    """y² = x³ + a·x + b sobre un Cuerpo, en coordenadas afines; None es el infinito."""

    def __init__(self, cuerpo: Cuerpo, a, b):
        self.k, self.a, self.b = cuerpo, a, b

    def lado_derecho(self, x):
        k = self.k
        return k.suma(k.suma(k.mul(k.mul(x, x), x), k.mul(self.a, x)), self.b)

    def contiene(self, punto) -> bool:
        if punto is None:
            return True
        x, y = punto
        return self.k.mul(y, y) == self.lado_derecho(x)

    def sumar(self, p1, p2):
        k = self.k
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        (x1, y1), (x2, y2) = p1, p2
        if x1 == x2:
            if k.suma(y1, y2) == k.cero():
                return None
            num = k.suma(k.mul(k.de_entero(3), k.mul(x1, x1)), self.a)
            m = k.mul(num, k.inv(k.mul(k.de_entero(2), y1)))
        else:
            m = k.mul(k.resta(y2, y1), k.inv(k.resta(x2, x1)))
        x3 = k.resta(k.resta(k.mul(m, m), x1), x2)
        return x3, k.resta(k.mul(m, k.resta(x1, x3)), y1)

    def multiplicar(self, n: int, punto):
        resultado = None
        while n:
            if n & 1:
                resultado = self.sumar(resultado, punto)
            punto = self.sumar(punto, punto)
            n >>= 1
        return resultado

    def punto_al_azar(self, gen: random.Random):
        while True:
            x = self.k.azar(gen)
            y2 = self.lado_derecho(x)
            if self.k.es_cuadrado(y2):
                return x, self.k.raiz(y2)


def candidatos_sexticos(q: int, t: int) -> set[int]:
    """Órdenes de los seis twists séxticos de una curva y² = x³ + b sobre GF(q) con traza t
    (discriminante −3): q + 1 − t' con t' en {±t, ±(t ± 3f)/2}, 4q − t² = 3f²."""
    resto = 4 * q - t * t
    if resto <= 0 or resto % 3:
        falla("4q − t² no es 3 por un entero positivo")
    f = math.isqrt(resto // 3)
    if 3 * f * f != resto:
        falla("4q − t² no es 3 por un cuadrado")
    trazas = {t, -t, (t + 3 * f) // 2, -(t + 3 * f) // 2, (t - 3 * f) // 2, -(t - 3 * f) // 2}
    return {q + 1 - tr for tr in trazas}


def verificar_cofactor(curva: Curva, q: int, cofactor: int, r: int, nombre: str,
                       gen: random.Random) -> int:
    orden = cofactor * r
    t = q + 1 - orden
    if t * t > 4 * q:
        falla(f"{nombre}·r fuera del intervalo de Hasse")
    if math.gcd(cofactor, r) != 1:
        falla(f"gcd({nombre}, r) ≠ 1")
    candidatos = candidatos_sexticos(q, t)
    if orden not in candidatos:
        falla(f"{nombre}·r no es uno de los órdenes posibles")
    for _ in range(3):
        punto = curva.punto_al_azar(gen)
        if curva.multiplicar(orden, punto) is not None:
            falla(f"{nombre}·r no anula un punto al azar")
        for otro in candidatos - {orden}:
            if curva.multiplicar(otro, punto) is None:
                falla(f"otro orden candidato ({otro}) anula un punto al azar")
    return t


def verificar(b: dict, h: dict) -> list[str]:
    p, r, chi = b["p"], b["r"], b["chi"]
    informes = []
    if not (es_primo(p) and es_primo(r)):
        falla("p o r no son primos")
    if chi % 3 != 1:
        falla("chi no es 1 mod 3")
    if (chi - 1) ** 2 * (chi ** 4 - chi ** 2 + 1) % 3:
        falla("la fórmula de p no da un entero")
    if p != (chi - 1) ** 2 * (chi ** 4 - chi ** 2 + 1) // 3 + chi or r != chi ** 4 - chi ** 2 + 1:
        falla("p o r no coinciden con las fórmulas de BLS12 evaluadas en chi")
    if p.bit_length() != 381 or r.bit_length() != 255:
        falla("p no tiene 381 bits o r no tiene 255")
    if h["p"] != p:
        falla("la p de RFC 9380 difiere de la del borrador")
    informes.append("p y r primos (Miller-Rabin, 64 bases); p y r = fórmulas de BLS12 en chi; "
                    "chi ≡ 1 mod 3; p de 381 bits; p de RFC 9380 = p del borrador")

    fp, fp2 = Cuerpo(p, 1), Cuerpo(p, 2)
    e = Curva(fp, 0, b["b"])
    e_prima = Curva(fp2, (0, 0), (b["b_prima"], b["b_prima"]))
    g1 = (b["x"], b["y"])
    g2 = ((b["x_0"], b["x_1"]), (b["y_0"], b["y_1"]))
    if not (e.contiene(g1) and e_prima.contiene(g2)):
        falla("BP no está en E o BP' no está en E'")
    if e.multiplicar(r, g1) is not None or e_prima.multiplicar(r, g2) is not None:
        falla("r·BP o r·BP' no es el infinito")
    informes.append("BP en E, BP' en E'; r·BP = r·BP' = infinito")

    gen = random.Random(12381)
    t = verificar_cofactor(e, p, b["h"], r, "h", gen)
    t2 = verificar_cofactor(e_prima, p * p, b["h_prima"], r, "h'", gen)
    if p * p + 1 - t2 not in candidatos_sexticos(p * p, t * t - 2 * p):
        falla("el orden de E'(GF(p²)) no es un twist séxtico de E(GF(p²))")
    informes.append("h·r y h'·r: dentro del intervalo de Hasse, uno de los 6 órdenes de twist "
                    "séxtico, anulan puntos al azar que los otros 5 candidatos no anulan; "
                    "traza de E' compatible con la de E sobre GF(p²); gcd(h, r) = gcd(h', r) = 1")

    if (b["b_prima"], b["b_prima"]) != (4, 4):
        falla("la E de RFC 9380 (4·(1 + I)) no es la E' del borrador")
    e_iso = Curva(fp2, h["a_prima"], h["b_prima"])
    k = h["k"]

    def polinomio(coefs, x):
        acumulado = (0, 0)
        for c in reversed(coefs):
            acumulado = fp2.suma(fp2.mul(acumulado, x), c)
        return acumulado

    x_num = [k[(1, j)] for j in range(4)]
    x_den = [k[(2, j)] for j in range(2)] + [(1, 0)]
    y_num = [k[(3, j)] for j in range(4)]
    y_den = [k[(4, j)] for j in range(3)] + [(1, 0)]
    for _ in range(8):
        x, y = e_iso.punto_al_azar(gen)
        imagen = (fp2.mul(polinomio(x_num, x), fp2.inv(polinomio(x_den, x))),
                  fp2.mul(y, fp2.mul(polinomio(y_num, x), fp2.inv(polinomio(y_den, x)))))
        if not e_prima.contiene(imagen):
            falla("la isogenia no lleva un punto de E_iso a E'")
    informes.append("la isogenia de E.3 lleva 8 puntos al azar de E_iso a E'")

    z, a, bb = h["z"], h["a_prima"], h["b_prima"]
    if fp2.es_cuadrado(z) or z == ((-1) % p, 0):
        falla("Z es un cuadrado o es −1")
    if not fp2.es_cuadrado(e_iso.lado_derecho(fp2.mul(bb, fp2.inv(fp2.mul(z, a))))):
        falla("g(B'/(Z·A')) no es un cuadrado")
    informes.append("Z no es cuadrado en GF(p²), Z ≠ −1, g(B'/(Z·A')) es cuadrado")

    for _ in range(3):
        punto = e_prima.punto_al_azar(gen)
        q = e_prima.multiplicar(h["h_eff"], punto)
        if q is None or e_prima.multiplicar(r, q) is not None:
            falla("h_eff·P no es un elemento no nulo de G2")
        if q != limpiar_cofactor_g3(e_prima, punto, h["chi_g3"]):
            falla("h_eff·P difiere de clear_cofactor_bls12381_g2(P) de RFC 9380 G.3")
    if h["chi_g3"] != chi:
        falla("el parámetro c1 de RFC 9380 G.3 difiere del chi del borrador")
    informes.append("h_eff·P ∈ G2 \\ {infinito} y = clear_cofactor_bls12381_g2(P) de RFC 9380 "
                    "G.3 (con psi) para 3 puntos al azar de E'; c1 de G.3 = chi")
    return informes


def limpiar_cofactor_g3(curva: Curva, punto, c1: int):
    """clear_cofactor_bls12381_g2 de RFC 9380, Apéndice G.3, en coordenadas afines."""
    k, p = curva.k, curva.k.p
    uno_mas_i = (1, 1)
    psi_c1 = k.inv(k.potencia(uno_mas_i, (p - 1) // 3))
    psi_c2 = k.inv(k.potencia(uno_mas_i, (p - 1) // 2))
    psi2_c1 = k.inv(k.potencia((2, 0), (p - 1) // 3))

    def frobenius(x):
        return (x[0], -x[1] % p)

    def psi(q):
        return None if q is None else (k.mul(psi_c1, frobenius(q[0])), k.mul(psi_c2, frobenius(q[1])))

    def psi2(q):
        return None if q is None else (k.mul(psi2_c1, q[0]), k.resta((0, 0), q[1]))

    def neg(q):
        return None if q is None else (q[0], k.resta((0, 0), q[1]))

    def por(n, q):
        return neg(curva.multiplicar(-n, q)) if n < 0 else curva.multiplicar(n, q)

    t1 = por(c1, punto)
    t2 = psi(punto)
    t3 = psi2(curva.sumar(punto, punto))
    t3 = curva.sumar(t3, neg(t2))
    t2 = curva.sumar(t1, t2)
    t2 = por(c1, t2)
    t3 = curva.sumar(t3, t2)
    t3 = curva.sumar(t3, neg(t1))
    return curva.sumar(t3, neg(punto))


# ------------------------------------------------------------------------ salida

def fp(v: int) -> str:
    return f"0x{v:096x}"


def fp2(v: tuple[int, int]) -> dict:
    return {"c0": fp(v[0]), "c1": fp(v[1])}


def entero(v: int) -> str:
    return f"-0x{-v:x}" if v < 0 else f"0x{v:x}"


def generar() -> tuple[str, list[str]]:
    b = leer_borrador()
    h = leer_rfc9380(b["p"])
    informes = verificar(b, h)
    k = h["k"]
    datos = {
        "descripcion": "Constantes de BLS12-381 y de la suite BLS12381G2_XMD:SHA-256_SSWU_RO_ "
                       "(spec-bls/00-fundaciones/constantes-provistas.md).",
        "bls12_381": {
            "descripcion": "draft-irtf-cfrg-pairing-friendly-curves-16 §4.2.1; GF(p^2) = "
                           "GF(p)[u]/(u^2 + 1), elemento {c0, c1} = c0 + c1·u.",
            "p": fp(b["p"]),
            "r": f"0x{b['r']:064x}",
            "chi": entero(b["chi"]),
            "h1": entero(b["h"]),
            "h2": entero(b["h_prima"]),
            "b1": fp(b["b"]),
            "b2": fp2((b["b_prima"], b["b_prima"])),
            "g1": {"x": fp(b["x"]), "y": fp(b["y"])},
            "g2": {"x": fp2((b["x_0"], b["x_1"])), "y": fp2((b["y_0"], b["y_1"]))},
        },
        "hash_to_curve_g2": {
            "descripcion": "RFC 9380 §8.8.2 y Apéndice E.3; listas en orden de grado creciente; "
                           "los coeficientes líderes de iso_x_den (grado 2) y iso_y_den (grado 3) "
                           "valen 1 y no se incluyen.",
            "z": fp2(h["z"]),
            "a_prima": fp2(h["a_prima"]),
            "b_prima": fp2(h["b_prima"]),
            "h_eff": entero(h["h_eff"]),
            "iso_x_num": [fp2(k[(1, j)]) for j in range(4)],
            "iso_x_den": [fp2(k[(2, j)]) for j in range(2)],
            "iso_y_num": [fp2(k[(3, j)]) for j in range(4)],
            "iso_y_den": [fp2(k[(4, j)]) for j in range(3)],
        },
    }
    return json.dumps(datos, ensure_ascii=False, indent=2) + "\n", informes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="no escribe: falla si el archivo versionado difiere")
    args = parser.parse_args()
    texto, informes = generar()
    for informe in informes:
        print(f"ok: {informe}")
    if args.check:
        if not DESTINO.is_file() or DESTINO.read_text(encoding="utf-8") != texto:
            print(f"FALLA: {DESTINO} difiere de lo que se genera")
            return 1
        print(f"ok: {DESTINO} coincide con lo que se genera")
        return 0
    DESTINO.write_text(texto, encoding="utf-8")
    print(f"escrito {DESTINO} (sha256 {hashlib.sha256(texto.encode()).hexdigest()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
