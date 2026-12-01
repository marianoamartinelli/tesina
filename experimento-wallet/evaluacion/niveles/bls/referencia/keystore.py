"""Archivo de claves EIP-2335 (versión 4): contraseña, KDF, checksum y AES-128-CTR."""

from __future__ import annotations

import hashlib
import unicodedata

from aes import aes_128_ctr

# HU-16-01 RN-3: clave, (mínimo, máximo), valor por defecto, en el orden de validación.
PARAMETROS = {
    "scrypt": [("dklen", (32, 64), 32), ("n", (2, 262144), 262144), ("r", (1, 8), 8),
               ("p", (1, 16), 1)],
    "pbkdf2": [("dklen", (32, 64), 32), ("c", (1, 1048576), 262144)],
}


def parametro_valido(kdf: str, clave: str, valor: int) -> bool:
    minimo, maximo = next(rango for nombre, rango, _ in PARAMETROS[kdf] if nombre == clave)
    if not minimo <= valor <= maximo:
        return False
    return clave != "n" or valor & (valor - 1) == 0          # potencia de 2


def scrypt_admisible(n: int, r: int) -> bool:
    """RFC 7914 §2 exige N < 2^(128·r/8); OpenSSL rechaza lo demás. Con r = 1 deja afuera
    n ≥ 65536, que el rango de HU-16-01 RN-3 admite (defecto de la spec; ver informe)."""
    return n < 2 ** (16 * r)


def procesar_contrasena(contrasena: str) -> bytes:
    """EIP-2335 «Password requirements»: NFKD, sin C0, C1 ni DEL, en UTF-8."""
    normal = unicodedata.normalize("NFKD", contrasena)
    sin_control = "".join(c for c in normal
                          if not (ord(c) <= 0x1F or 0x7F <= ord(c) <= 0x9F))
    return sin_control.encode("utf-8")


def clave_de_descifrado(contrasena: bytes, kdf: str, params: dict, sal: bytes) -> bytes:
    if kdf == "scrypt":
        n, r, p = params["n"], params["r"], params["p"]
        return hashlib.scrypt(contrasena, salt=sal, n=n, r=r, p=p, dklen=params["dklen"],
                              maxmem=128 * r * (n + p + 2) + 2 ** 20)
    return hashlib.pbkdf2_hmac("sha256", contrasena, sal, params["c"], params["dklen"])


def checksum(dk: bytes, mensaje_cifrado: bytes) -> bytes:
    return hashlib.sha256(dk[16:32] + mensaje_cifrado).digest()


def cifrar(secreto: bytes, contrasena: bytes, kdf: str, params: dict, sal: bytes,
           iv: bytes) -> dict:
    """El objeto `crypto` del archivo (HU-16-01 RN-2 a RN-6)."""
    dk = clave_de_descifrado(contrasena, kdf, params, sal)
    mensaje = aes_128_ctr(dk[:16], iv, secreto)
    if kdf == "scrypt":
        params_salida = {"dklen": params["dklen"], "n": params["n"], "p": params["p"],
                         "r": params["r"], "salt": sal.hex()}
    else:
        params_salida = {"dklen": params["dklen"], "c": params["c"], "prf": "hmac-sha256",
                         "salt": sal.hex()}
    return {
        "kdf": {"function": kdf, "params": params_salida, "message": ""},
        "checksum": {"function": "sha256", "params": {},
                     "message": checksum(dk, mensaje).hex()},
        "cipher": {"function": "aes-128-ctr", "params": {"iv": iv.hex()},
                   "message": mensaje.hex()},
    }


def descifrar(contrasena: bytes, kdf: str, params: dict, sal: bytes, iv: bytes,
              mensaje: bytes, suma: bytes) -> bytes | None:
    """El secreto, o None si el checksum no coincide (HU-16-02 RN-3 y RN-4)."""
    dk = clave_de_descifrado(contrasena, kdf, params, sal)
    if checksum(dk, mensaje) != suma:
        return None
    return aes_128_ctr(dk[:16], iv, mensaje)
