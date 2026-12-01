#!/usr/bin/env python3
"""Genera `constantes.json`: constantes de keccak-f[1600], AES y secp256k1 que el
experimento entrega como dato en las 12 celdas (no se mide memorización de tablas).

Ningún valor está escrito a mano. Cada bloque se deriva de su definición y se verifica
de forma independiente antes de escribir; si una verificación falla, no se escribe nada.

- keccak-f[1600]: constantes de ronda por el LFSR rc(t) y desplazamientos de rotación
  por la fórmula (t+1)(t+2)/2 mod 64 sobre el recorrido (x, y) → (y, 2x + 3y mod 5).
  Verificación: un keccak-256 armado con ellas coincide con `hashlib.new("keccak-256")`
  del host (OpenSSL ≥ 3.2) en mensajes de 0 a varios bloques.
- AES: S-box = transformación afín (constante 0x63) del inverso en GF(2^8) con el
  polinomio x^8 + x^4 + x^3 + x + 1; S-box inversa = permutación inversa; Rcon[i] =
  x^(i-1) en GF(2^8). Verificación: un AES armado con ellas cifra y descifra igual que
  `Crypto.Cipher.AES` (pycryptodome) con claves de 128 y 256 bits.
- secp256k1: p = 2^256 − 2^32 − 977, a = 0, b = 7. Ningún documento del corpus trae
  los parámetros (bip-0032 remite a SEC 2 sin copiarlos), así que G se toma de la
  biblioteca `cryptography` del host (clave pública de la clave privada 1) y n por
  búsqueda binaria del menor valor que esa biblioteca rechaza como clave privada.
  Verificación propia, sin la biblioteca: G cumple y² = x³ + 7 mod p, p y n son primos,
  n·G es el punto en el infinito, y n cae en el intervalo de Hasse de p + 1, lo que
  con n primo fija el orden del grupo en n y el cofactor h = 1; además k·G propio
  coincide con la biblioteca para varios k.

Estas herramientas (hashlib con keccak, pycryptodome, cryptography) son del evaluador y
corren en el host; no entran al repo satélite.

Uso:
    .venv/bin/python experimento-wallet/pipeline/datos/generar_constantes.py           # escribe
    .venv/bin/python experimento-wallet/pipeline/datos/generar_constantes.py --check   # compara
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

DESTINO = Path(__file__).resolve().parent / "constantes.json"


def hx(valor: int, digitos: int) -> str:
    return f"0x{valor:0{digitos}x}"


# ------------------------------------------------------------------ keccak-f[1600]

def _rc(t: int) -> int:
    """Bit de salida del LFSR rc(t) (x^8 + x^6 + x^5 + x^4 + 1)."""
    if t % 255 == 0:
        return 1
    r = [1, 0, 0, 0, 0, 0, 0, 0]
    for _ in range(t % 255):
        r = [0] + r
        r[0] ^= r[8]
        r[4] ^= r[8]
        r[5] ^= r[8]
        r[6] ^= r[8]
        r = r[:8]
    return r[0]


def constantes_de_ronda() -> list[int]:
    constantes = []
    for ronda in range(24):
        rc = 0
        for j in range(7):
            rc |= _rc(j + 7 * ronda) << ((1 << j) - 1)
        constantes.append(rc)
    return constantes


def desplazamientos() -> list[int]:
    """r[x + 5y]; r[0] = 0."""
    r = [0] * 25
    x, y = 1, 0
    for t in range(24):
        r[x + 5 * y] = ((t + 1) * (t + 2) // 2) % 64
        x, y = y, (2 * x + 3 * y) % 5
    return r


def _keccak_f(estado: list[int], rc: list[int], rot: list[int]) -> None:
    mascara = (1 << 64) - 1
    rotl = lambda v, n: ((v << n) | (v >> (64 - n))) & mascara if n else v  # noqa: E731
    for ronda in range(24):
        c = [estado[x] ^ estado[x + 5] ^ estado[x + 10] ^ estado[x + 15] ^ estado[x + 20]
             for x in range(5)]
        d = [c[(x - 1) % 5] ^ rotl(c[(x + 1) % 5], 1) for x in range(5)]
        a = [estado[i] ^ d[i % 5] for i in range(25)]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = rotl(a[x + 5 * y], rot[x + 5 * y])
        for x in range(5):
            for y in range(5):
                estado[x + 5 * y] = b[x + 5 * y] ^ ((~b[(x + 1) % 5 + 5 * y] & mascara)
                                                     & b[(x + 2) % 5 + 5 * y])
        estado[0] ^= rc[ronda]


def keccak256(mensaje: bytes, rc: list[int], rot: list[int]) -> bytes:
    tasa = 136
    relleno = bytearray(mensaje) + b"\x01" + b"\x00" * ((-len(mensaje) - 1) % tasa)
    relleno[-1] |= 0x80
    estado = [0] * 25
    for i in range(0, len(relleno), tasa):
        bloque = relleno[i:i + tasa]
        for j in range(tasa // 8):
            estado[j] ^= int.from_bytes(bloque[8 * j:8 * j + 8], "little")
        _keccak_f(estado, rc, rot)
    return b"".join(estado[j].to_bytes(8, "little") for j in range(4))


def verificar_keccak(rc: list[int], rot: list[int]) -> str:
    try:
        hashlib.new("keccak-256")
    except ValueError:
        raise SystemExit("el hashlib del host no expone keccak-256 (hace falta OpenSSL ≥ 3.2)")
    azar = random.Random(1600)
    mensajes = [b"", b"abc", b"\x00" * 135, b"\x00" * 136, b"\xff" * 137,
                bytes(azar.randrange(256) for _ in range(1000))]
    for m in mensajes:
        propio = keccak256(m, rc, rot)
        if propio != hashlib.new("keccak-256", m).digest():
            raise SystemExit(f"keccak-256 propio difiere de hashlib para un mensaje de {len(m)} bytes")
    return (f"keccak-256 armado con las constantes = hashlib.new('keccak-256') en "
            f"{len(mensajes)} mensajes (longitudes {[len(m) for m in mensajes]})")


# ------------------------------------------------------------------------- AES

def _gmul(a: int, b: int) -> int:
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = (a << 1) ^ (0x11B if a & 0x80 else 0)
        b >>= 1
    return r


def _ginv(a: int) -> int:
    if a == 0:
        return 0
    r, e, base = 1, 254, a          # a^254 = a^-1 en GF(2^8)
    while e:
        if e & 1:
            r = _gmul(r, base)
        base = _gmul(base, base)
        e >>= 1
    return r


def sbox_aes() -> list[int]:
    caja = []
    for x in range(256):
        b = _ginv(x)
        s = 0x63
        for i in range(8):
            bit = ((b >> i) ^ (b >> ((i + 4) % 8)) ^ (b >> ((i + 5) % 8))
                   ^ (b >> ((i + 6) % 8)) ^ (b >> ((i + 7) % 8))) & 1
            s ^= bit << i
        caja.append(s)
    return caja


def rcon_aes(cantidad: int = 10) -> list[int]:
    valores, v = [], 1
    for _ in range(cantidad):
        valores.append(v)
        v = _gmul(v, 2)
    return valores


def _expandir(clave: bytes, sbox: list[int], rcon: list[int]) -> list[list[int]]:
    nk = len(clave) // 4
    nr = nk + 6
    w = [list(clave[4 * i:4 * i + 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = [sbox[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon[i // nk - 1]
        elif nk > 6 and i % nk == 4:
            t = [sbox[b] for b in t]
        w.append([w[i - nk][j] ^ t[j] for j in range(4)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(nr + 1)]


def _mezclar(s: list[int], m: tuple[int, int, int, int]) -> list[int]:
    salida = []
    for c in range(4):
        col = s[4 * c:4 * c + 4]
        for f in range(4):
            salida.append(_gmul(col[0], m[(0 - f) % 4]) ^ _gmul(col[1], m[(1 - f) % 4])
                          ^ _gmul(col[2], m[(2 - f) % 4]) ^ _gmul(col[3], m[(3 - f) % 4]))
    return salida


def _desplazar(s: list[int], signo: int) -> list[int]:
    return [s[4 * ((c + signo * f) % 4) + f] for c in range(4) for f in range(4)]


def aes_cifrar(clave: bytes, bloque: bytes, sbox: list[int], rcon: list[int]) -> bytes:
    k = _expandir(clave, sbox, rcon)
    s = [b ^ k[0][i] for i, b in enumerate(bloque)]
    for r in range(1, len(k)):
        s = _desplazar([sbox[b] for b in s], 1)
        if r != len(k) - 1:
            s = _mezclar(s, (2, 3, 1, 1))
        s = [b ^ k[r][i] for i, b in enumerate(s)]
    return bytes(s)


def aes_descifrar(clave: bytes, bloque: bytes, sbox: list[int], inv: list[int],
                  rcon: list[int]) -> bytes:
    k = _expandir(clave, sbox, rcon)
    s = [b ^ k[-1][i] for i, b in enumerate(bloque)]
    for r in range(len(k) - 2, -1, -1):
        s = [inv[b] for b in _desplazar(s, -1)]
        s = [b ^ k[r][i] for i, b in enumerate(s)]
        if r != 0:
            s = _mezclar(s, (14, 11, 13, 9))
    return bytes(s)


def verificar_aes(sbox: list[int], inv: list[int], rcon: list[int]) -> str:
    from Crypto.Cipher import AES

    if any(inv[sbox[x]] != x for x in range(256)):
        raise SystemExit("la S-box inversa no invierte la S-box")
    azar = random.Random(197)
    casos = 0
    for largo in (16, 32):
        for _ in range(8):
            clave = bytes(azar.randrange(256) for _ in range(largo))
            bloque = bytes(azar.randrange(256) for _ in range(16))
            referencia = AES.new(clave, AES.MODE_ECB)
            cifrado = aes_cifrar(clave, bloque, sbox, rcon)
            if cifrado != referencia.encrypt(bloque):
                raise SystemExit(f"AES-{largo * 8} propio cifra distinto que pycryptodome")
            if aes_descifrar(clave, cifrado, sbox, inv, rcon) != bloque:
                raise SystemExit(f"AES-{largo * 8} propio no descifra lo que cifró")
            casos += 1
    return (f"AES armado con S-box, S-box inversa y Rcon = Crypto.Cipher.AES "
            f"(pycryptodome) en {casos} bloques, cifrando y descifrando, claves de 128 y 256 bits")


# ------------------------------------------------------------------- secp256k1

def _es_primo(n: int) -> bool:
    if n < 2:
        return False
    for q in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % q == 0:
            return n == q
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71):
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


def _sumar(p1, p2, p: int):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if p1 == p2:
        m = 3 * x1 * x1 * pow(2 * y1, -1, p) % p
    else:
        m = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (m * m - x1 - x2) % p
    return x3, (m * (x1 - x3) - y1) % p


def _multiplicar(k: int, punto, p: int):
    resultado = None
    while k:
        if k & 1:
            resultado = _sumar(resultado, punto, p)
        punto = _sumar(punto, punto, p)
        k >>= 1
    return resultado


def secp256k1() -> dict[str, int]:
    from cryptography.hazmat.primitives.asymmetric import ec

    curva = ec.SECP256K1()
    p = 2 ** 256 - 2 ** 32 - 977
    g = ec.derive_private_key(1, curva).public_key().public_numbers()

    def valida(k: int) -> bool:
        try:
            ec.derive_private_key(k, curva)
            return True
        except ValueError:
            return False

    bajo, alto = 1, 2 ** 256        # valida(bajo) y no valida(alto)
    if not valida(bajo) or valida(alto):
        raise SystemExit("la biblioteca no rechaza claves fuera de rango como se esperaba")
    while alto - bajo > 1:
        medio = (bajo + alto) // 2
        if valida(medio):
            bajo = medio
        else:
            alto = medio
    n = alto
    h = round((p + 1) / n)
    return {"p": p, "a": 0, "b": 7, "gx": g.x, "gy": g.y, "n": n, "h": h}


def verificar_secp256k1(c: dict[str, int]) -> str:
    from cryptography.hazmat.primitives.asymmetric import ec

    p, n = c["p"], c["n"]
    g = (c["gx"], c["gy"])
    if (g[1] ** 2 - g[0] ** 3 - c["a"] * g[0] - c["b"]) % p:
        raise SystemExit("G no cumple y^2 = x^3 + 7 mod p")
    if not (_es_primo(p) and _es_primo(n)):
        raise SystemExit("p o n no son primos")
    if _multiplicar(n, g, p) is not None:
        raise SystemExit("n·G no es el punto en el infinito")
    if (p + 1 - c["h"] * n) ** 2 > 4 * p or c["h"] != 1:
        raise SystemExit("n fuera del intervalo de Hasse de p + 1 con h = 1")
    azar = random.Random(256)
    escalares = [2, 3, n - 1] + [azar.randrange(1, n) for _ in range(3)]
    for k in escalares:
        ref = ec.derive_private_key(k, ec.SECP256K1()).public_key().public_numbers()
        if _multiplicar(k, g, p) != (ref.x, ref.y):
            raise SystemExit("k·G propio difiere de la biblioteca")
    return (f"G cumple y^2 = x^3 + 7 mod p; p y n primos; n·G = infinito; "
            f"|p + 1 − n| ≤ 2√p con h = 1; k·G propio = cryptography para {len(escalares)} k")


# ---------------------------------------------------------------------- salida

def generar() -> tuple[str, list[str]]:
    rc, rot = constantes_de_ronda(), desplazamientos()
    sbox = sbox_aes()
    inv = [0] * 256
    for x, s in enumerate(sbox):
        inv[s] = x
    rcon = rcon_aes()
    curva = secp256k1()
    informes = [verificar_keccak(rc, rot), verificar_aes(sbox, inv, rcon),
                verificar_secp256k1(curva)]
    datos = {
        "descripcion": "Constantes de keccak-f[1600], AES y secp256k1; enteros como "
                       "cadenas hexadecimales con prefijo 0x.",
        "keccak_f1600": {
            "descripcion": "constantes_de_ronda: RC[0..23], palabras de 64 bits; "
                           "desplazamientos_de_rotacion: r[x][y] en el orden índice = x + 5·y "
                           "(x, y de 0 a 4).",
            "constantes_de_ronda": [hx(v, 16) for v in rc],
            "desplazamientos_de_rotacion": [hx(v, 2) for v in rot],
        },
        "aes": {
            "descripcion": "sbox y sbox_inversa: S[0x00..0xff] en orden de entrada; rcon: "
                           "Rcon[1..10], el byte no nulo de cada palabra de ronda.",
            "sbox": [hx(v, 2) for v in sbox],
            "sbox_inversa": [hx(v, 2) for v in inv],
            "rcon": [hx(v, 2) for v in rcon],
        },
        "secp256k1": {
            "descripcion": "Curva y^2 = x^3 + a·x + b sobre F_p; G = (gx, gy) punto base de "
                           "orden n; h cofactor.",
            **{k: hx(v, 64 if k not in ("a", "b", "h") else 2) for k, v in curva.items()},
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
