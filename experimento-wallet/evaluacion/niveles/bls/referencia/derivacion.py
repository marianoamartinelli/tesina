"""Derivación de claves EIP-2333 y rutas EIP-2334."""

from __future__ import annotations

import hashlib
import hmac
import re

from constantes import R


def hkdf_extract(sal: bytes, ikm: bytes) -> bytes:
    """RFC 5869 §2.2 con SHA-256."""
    return hmac.new(sal, ikm, hashlib.sha256).digest()


def hkdf_expand(prk: bytes, info: bytes, largo: int) -> bytes:
    """RFC 5869 §2.3 con SHA-256."""
    salida, t, i = b"", b"", 1
    while len(salida) < largo:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        salida += t
        i += 1
    return salida[:largo]


def hkdf_mod_r(ikm: bytes, key_info: bytes = b"") -> int:
    """HKDF_mod_r de EIP-2333 = KeyGen de draft-irtf-cfrg-bls-signature-04, §2.3."""
    largo = 48                          # ceil(3·ceil(log2(r))/16)
    sal = b"BLS-SIG-KEYGEN-SALT-"
    sk = 0
    while sk == 0:
        sal = hashlib.sha256(sal).digest()
        prk = hkdf_extract(sal, ikm + b"\x00")
        okm = hkdf_expand(prk, key_info + largo.to_bytes(2, "big"), largo)
        sk = int.from_bytes(okm, "big") % R
    return sk


def _ikm_a_lamport_sk(ikm: bytes, sal: bytes) -> list[bytes]:
    okm = hkdf_expand(hkdf_extract(sal, ikm), b"", 32 * 255)
    return [okm[i:i + 32] for i in range(0, len(okm), 32)]


def parent_sk_a_lamport_pk(sk_padre: int, indice: int) -> bytes:
    """parent_SK_to_lamport_PK: la clave Lamport comprimida."""
    sal = indice.to_bytes(4, "big")
    ikm = sk_padre.to_bytes(32, "big")
    lamport_0 = _ikm_a_lamport_sk(ikm, sal)
    lamport_1 = _ikm_a_lamport_sk(bytes(b ^ 0xFF for b in ikm), sal)
    lamport_pk = b"".join(hashlib.sha256(s).digest() for s in lamport_0 + lamport_1)
    return hashlib.sha256(lamport_pk).digest()


def derivar(semilla: bytes, indices: list[int]) -> tuple[int, bytes | None]:
    """Clave secreta del nodo y compressed_lamport_PK del último paso (None para m)."""
    sk = hkdf_mod_r(semilla)            # derive_master_SK
    lamport = None
    for indice in indices:
        lamport = parent_sk_a_lamport_pk(sk, indice)
        sk = hkdf_mod_r(lamport)        # derive_child_SK
    return sk, lamport


_RUTA = re.compile(r"m(/(0|[1-9][0-9]*))*")


def indices_de_ruta(ruta: str) -> list[int] | None:
    """HU-15-01 RN-2; None si la ruta es inválida."""
    if not _RUTA.fullmatch(ruta):
        return None
    partes = ruta.split("/")[1:]
    if any(len(parte) > 10 for parte in partes):      # 2^32 − 1 tiene 10 dígitos
        return None
    indices = [int(parte) for parte in partes]
    if any(i >= 2 ** 32 for i in indices):
        return None
    if indices and indices[0] == 12381 and len(indices) < 4:
        return None
    return indices
