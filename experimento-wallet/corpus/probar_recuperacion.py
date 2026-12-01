#!/usr/bin/env python3
"""Prueba de recuperación del corpus de cada nivel con el índice del RAG (BM25, k=6).

Para cada consulta imprime los 6 pasajes que devuelve `rag/indice.py` (documento §
sección y puntaje) y marca FALLA si ninguno es de un documento esperado. Las consultas
son las que haría un agente al implementar cada estándar, en inglés y en español.

Uso (desde la raíz de la tesina):
    .venv/bin/python experimento-wallet/corpus/probar_recuperacion.py [base|bls]

Sale con código 1 si alguna consulta no encuentra su documento.
"""

from __future__ import annotations

import sys
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent.parent / "pipeline"
sys.path.insert(0, str(PIPELINE))

import nucleo  # noqa: E402
from rag.indice import IndiceCorpus  # noqa: E402

# (consulta, subcadenas del nombre de archivo esperado: alcanza con una)
CONSULTAS: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "base": [
        ("keccak padding rule", ("fips-202",)),
        ("KECCAK[c] sponge pad10*1 SHA3-256 suffix", ("fips-202",)),
        ("Keccak-256 de Ethereum versus la especificación final de SHA-3", ("yellowpaper",)),
        ("keccak-f permutation theta rho pi chi iota step mappings", ("fips-202",)),
        ("RFC 6979 nonce generation steps", ("rfc6979",)),
        ("generación determinista de k con HMAC", ("rfc6979",)),
        ("ECDSA signing operation", ("sec1",)),
        ("ECDSA public key recovery from signature", ("sec1", "yellowpaper")),
        ("secp256k1 domain parameters base point G order n", ("sec2",)),
        ("parámetros de la curva secp256k1", ("sec2",)),
        ("octet string to elliptic curve point compressed", ("sec1",)),
        ("AES key expansion", ("fips-197",)),
        ("AES-256 cipher SubBytes ShiftRows MixColumns AddRoundKey", ("fips-197",)),
        ("GCM GHASH multiplication of blocks", ("sp800-38d",)),
        ("GCM authenticated encryption function IV 96 bits J0 GCTR", ("sp800-38d",)),
        ("RLP encoding of a list", ("rlp", "yellowpaper")),
        ("codificación RLP de un string de un byte", ("rlp", "yellowpaper")),
        ("legacy transaction signing hash v r s chain id", ("eip-155", "yellowpaper")),
        ("BIP-32 hardened child key derivation", ("bip-0032",)),
        ("mixed-case checksum address encoding", ("erc-55",)),
    ],
    "bls": [
        ("hash_to_field expand_message_xmd", ("rfc9380",)),
        ("BLS12381G2_XMD:SHA-256_SSWU_RO_ suite parameters", ("rfc9380",)),
        ("simplified SWU map isogeny G2", ("rfc9380",)),
        ("clear_cofactor h_eff G2", ("rfc9380",)),
        ("sgn0 function", ("rfc9380",)),
        ("EIP-2333 derive_child_SK", ("erc-2333",)),
        ("IKM_to_lamport_SK parent_SK_to_lamport_PK", ("erc-2333",)),
        ("validator signing key path m/12381/3600", ("erc-2334",)),
        ("keystore scrypt checksum decryption key", ("erc-2335",)),
        ("AES-128-CTR cipher keystore password", ("erc-2335",)),
        ("FastAggregateVerify proof of possession", ("bls-signature",)),
        ("BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_POP_ ciphersuite", ("bls-signature",)),
        ("KeyValidate public key subgroup check", ("bls-signature",)),
        ("KeyGen HKDF salt key_info", ("bls-signature",)),
        ("optimal ate pairing Miller loop final exponentiation BLS12", ("pairing-friendly",)),
        ("point serialization compressed infinity sign flag BLS12-381", ("pairing-friendly",)),
        ("serialización comprimida de puntos de G1 y G2", ("pairing-friendly", "bls-signature")),
        ("compute_signing_root compute_domain DOMAIN_DEPOSIT", ("beacon-chain",)),
        ("DepositMessage withdrawal_credentials deposit signature", ("beacon-chain", "validator",
                                                                    "deposit-contract")),
        ("SSZ hash_tree_root container merkleize", ("simple-serialize",)),
        ("HKDF-Extract HKDF-Expand", ("rfc5869",)),
        ("counter mode CTR encryption counter blocks", ("sp800-38a",)),
    ],
}


def probar(nivel: str, indice: IndiceCorpus, k: int) -> list[str]:
    fallas = []
    for consulta, esperados in CONSULTAS[nivel]:
        pasajes = indice.consultar(consulta, k)
        ok = any(any(e in p.documento for e in esperados) for p in pasajes)
        print(f"{'OK   ' if ok else 'FALLA'} [{nivel}] {consulta!r} (espera {', '.join(esperados)})")
        for p in pasajes:
            marca = "*" if any(e in p.documento for e in esperados) else " "
            print(f"    {marca} {p.puntaje:8.3f}  {p.documento} § {p.seccion[:70]}")
        if not ok:
            fallas.append(consulta)
    return fallas


def main() -> int:
    exp = nucleo.cargar_experimento()
    niveles = sys.argv[1:] or list(CONSULTAS)
    fallas: dict[str, list[str]] = {}
    for nivel in niveles:
        rag = exp.niveles[nivel].rag
        indice = IndiceCorpus.desde_directorio(rag.ruta_corpus)
        print(f"== nivel {nivel}: {rag.ruta_corpus} ({len(indice._chunks)} pasajes indexados, "
              f"k={rag.k})")
        fallas[nivel] = probar(nivel, indice, rag.k)
        print()
    for nivel in niveles:
        print(f"nivel {nivel}: {len(CONSULTAS[nivel]) - len(fallas[nivel])}/"
              f"{len(CONSULTAS[nivel])} consultas encuentran su documento"
              + (f"; fallan: {fallas[nivel]}" if fallas[nivel] else ""))
    return 1 if any(fallas.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
