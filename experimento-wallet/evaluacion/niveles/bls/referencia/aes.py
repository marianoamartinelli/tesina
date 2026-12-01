"""AES-128 (FIPS 197), sólo cifrado de bloque, y modo CTR (NIST SP 800-38A §6.5 con el
incremento del Apéndice B.1 sobre los 128 bits del bloque). La S-box y Rcon vienen de
`datos/constantes.json`."""

from __future__ import annotations

from constantes import AES_RCON, AES_SBOX


def _xtime(b: int) -> int:
    """Multiplicación por x en GF(2^8) con m(x) = x^8 + x^4 + x^3 + x + 1."""
    b <<= 1
    return b ^ 0x11B if b & 0x100 else b


def _expandir_clave(clave: bytes) -> list[list[int]]:
    """KeyExpansion para Nk = 4: 11 claves de ronda de 16 bytes."""
    w = [list(clave[4 * i:4 * i + 4]) for i in range(4)]
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [AES_SBOX[b] for b in t[1:] + t[:1]]          # SubWord(RotWord)
            t[0] ^= AES_RCON[i // 4 - 1]
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(11)]


def _mix_columns(s: list[int]) -> list[int]:
    salida = []
    for c in range(4):
        a = s[4 * c:4 * c + 4]
        doble = [_xtime(x) for x in a]
        salida += [
            doble[0] ^ doble[1] ^ a[1] ^ a[2] ^ a[3],
            a[0] ^ doble[1] ^ doble[2] ^ a[2] ^ a[3],
            a[0] ^ a[1] ^ doble[2] ^ doble[3] ^ a[3],
            doble[0] ^ a[0] ^ a[1] ^ a[2] ^ doble[3],
        ]
    return salida


def _shift_rows(s: list[int]) -> list[int]:
    """El estado va por columnas: s[4c + f] es la fila f de la columna c."""
    return [s[4 * ((c + f) % 4) + f] for c in range(4) for f in range(4)]


def cifrar_bloque(claves: list[list[int]], bloque: bytes) -> bytes:
    s = [b ^ k for b, k in zip(bloque, claves[0])]
    for ronda in range(1, 11):
        s = _shift_rows([AES_SBOX[b] for b in s])
        if ronda != 10:
            s = _mix_columns(s)
        s = [b ^ k for b, k in zip(s, claves[ronda])]
    return bytes(s)


def aes_128_ctr(clave: bytes, iv: bytes, datos: bytes) -> bytes:
    """Cifra o descifra (es la misma operación)."""
    claves = _expandir_clave(clave)
    contador = int.from_bytes(iv, "big")
    salida = bytearray()
    for inicio in range(0, len(datos), 16):
        flujo = cifrar_bloque(claves, contador.to_bytes(16, "big"))
        salida += bytes(a ^ b for a, b in zip(datos[inicio:inicio + 16], flujo))
        contador = (contador + 1) % 2 ** 128
    return bytes(salida)
