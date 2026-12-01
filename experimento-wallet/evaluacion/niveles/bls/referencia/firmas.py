"""Firmas BLS del esquema con prueba de posesión, variante de clave pública mínima
(draft-irtf-cfrg-bls-signature-04, §2 y §3.3; ciphersuite §4.2.3).

Las funciones de verificación reciben bytes y devuelven bool: cualquier falla de
decodificación o de KeyValidate da False (spec-bls/00-fundaciones/modelo-de-errores.md §2).
"""

from __future__ import annotations

from constantes import G1
from curva import E, E2, codificar_g1, codificar_g2, decodificar_g1, decodificar_g2
from emparejamiento import producto_es_uno
from errores import ErrorApi
from hash_a_curva import hash_to_g2


def sk_to_pk(sk: int) -> bytes:
    """SkToPk (§2.4)."""
    return codificar_g1(E.multiplicar(sk, G1))


def sign(sk: int, mensaje: bytes) -> bytes:
    """CoreSign (§2.6), que en el esquema con prueba de posesión es Sign."""
    return codificar_g2(E2.multiplicar(sk, hash_to_g2(mensaje)))


def _clave_valida(pk: bytes):
    """KeyValidate (§2.5): el punto, o None si la clave es inválida."""
    try:
        punto = decodificar_g1(pk, "pubkey")
    except ErrorApi:
        return None
    return punto        # None también si es la identidad


def _firma(sig: bytes):
    """signature_to_point con chequeo de subgrupo; devuelve (válida, punto)."""
    try:
        return True, decodificar_g2(sig, "signature")
    except ErrorApi:
        return False, None


def core_aggregate_verify(pks: list[bytes], mensajes: list[bytes], sig: bytes) -> bool:
    """CoreAggregateVerify (§2.9, revisión 04): ∏ e(PK_i, H(m_i)) = e(BP, firma)."""
    if len(pks) == 0 or len(pks) != len(mensajes):
        return False
    valida, r = _firma(sig)
    if not valida:
        return False
    pares = []
    for pk, mensaje in zip(pks, mensajes):
        punto = _clave_valida(pk)
        if punto is None:
            return False
        pares.append((punto, hash_to_g2(mensaje)))
    pares.append((E.neg(G1), r))
    return producto_es_uno(pares)


def verify(pk: bytes, mensaje: bytes, sig: bytes) -> bool:
    """CoreVerify (§2.7) = Verify en el esquema con prueba de posesión."""
    return core_aggregate_verify([pk], [mensaje], sig)


def fast_aggregate_verify(pks: list[bytes], mensaje: bytes, sig: bytes) -> bool:
    """FastAggregateVerify (§3.3.4), con KeyValidate sobre cada clave (HU-14-06 RN-2)."""
    if len(pks) == 0:
        return False
    suma = None
    for pk in pks:
        punto = _clave_valida(pk)
        if punto is None:
            return False
        suma = E.sumar(suma, punto)
    return verify(codificar_g1(suma), mensaje, sig)


def batch_verify(pks: list[bytes], mensajes: list[bytes], firmas: list[bytes]) -> bool:
    """HU-14-08 RN-1: todas las tripletas verifican por separado."""
    if len(pks) == 0 or not (len(pks) == len(mensajes) == len(firmas)):
        return False
    return all(verify(pk, m, s) for pk, m, s in zip(pks, mensajes, firmas))


def aggregate(firmas: list[bytes]) -> bytes:
    """Aggregate (§2.8); los errores de decodificación llevan field signatures[i]."""
    suma = None
    for i, firma in enumerate(firmas):
        suma = E2.sumar(suma, decodificar_g2(firma, f"signatures[{i}]"))
    return codificar_g2(suma)
