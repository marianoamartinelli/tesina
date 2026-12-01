"""Los 27 endpoints de spec-bls/contrato.yaml. Cada función recibe el objeto JSON de la
solicitud y devuelve el objeto de la respuesta 200, o levanta ErrorApi.

Los endpoints de verificación validan primero, en todos los campos, presencia, tipo JSON y
formato (pasos 3.1 a 3.3 de modelo-de-errores.md §4), que son los únicos que dan error;
cualquier otra falla da {"valid": false} (modelo-de-errores.md §2).
"""

from __future__ import annotations

import hashlib
import os
import re
import uuid as uuid_mod

import firmas
import keystore
import ssz
from curva import E, E2, codificar_g1, codificar_g2, decodificar_g1, decodificar_g2
from cuerpos import f12_coeficientes
from derivacion import derivar, indices_de_ruta
from emparejamiento import emparejamiento
from errores import ErrorApi
from hash_a_curva import DST_FIRMA, LONGITUD_MAXIMA, expand_message_xmd, hash_to_curve
from validacion import (AUSENTE, a_booleano, a_bytes, a_entero, a_lista, a_objeto, a_texto,
                        bytes_fijos, clave_secreta, elemento_fp, elemento_fp2,
                        entero_decimal, es_decimal, fp2_json, fp_hex, hx, obtener)

DOMAIN_DEPOSIT = bytes.fromhex("03000000")
GENESIS_FORK_VERSION = bytes(4)
MIN_DEPOSIT_AMOUNT = 1_000_000_000
UINT64_MAX = 2 ** 64 - 1
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def salud(_cuerpo=None) -> dict:
    return {"status": "ok"}


# ------------------------------------------------------------------ épica 12

def _punto_g1_json(punto) -> dict:
    if punto is None:
        return {"infinity": True, "x": None, "y": None}
    return {"infinity": False, "x": fp_hex(punto[0]), "y": fp_hex(punto[1])}


def _punto_g2_json(punto) -> dict:
    if punto is None:
        return {"infinity": True, "x": None, "y": None}
    return {"infinity": False, "x": fp2_json(punto[0]), "y": fp2_json(punto[1])}


def g1_decode(c: dict) -> dict:
    datos = a_bytes(obtener(c, "point"), "point")
    return _punto_g1_json(decodificar_g1(datos, "point"))


def g2_decode(c: dict) -> dict:
    datos = a_bytes(obtener(c, "point"), "point")
    return _punto_g2_json(decodificar_g2(datos, "point"))


def _codificar(c: dict, leer_coordenada, curva, codificar) -> dict:
    """HU-12-04 RN-3: infinity; x e y (presencia, tipo, hex, longitud, rango); después
    curva y subgrupo como reglas entre campos."""
    if a_booleano(obtener(c, "infinity"), "infinity"):
        return {"point": hx(codificar(None))}
    x = leer_coordenada(obtener(c, "x"), "x")
    y = leer_coordenada(obtener(c, "y"), "y")
    punto = (x, y)
    if not curva.contiene(punto):
        raise ErrorApi("POINT_NOT_ON_CURVE", "y")
    if not curva.en_subgrupo(punto):
        raise ErrorApi("POINT_NOT_IN_SUBGROUP", "y")
    return {"point": hx(codificar(punto))}


def g1_encode(c: dict) -> dict:
    return _codificar(c, elemento_fp, E, codificar_g1)


def g2_encode(c: dict) -> dict:
    return _codificar(c, elemento_fp2, E2, codificar_g2)


# ------------------------------------------------------------------ épica 13

def _dst(valor, campo: str = "dst") -> bytes:
    dst = a_bytes(valor, campo)
    if len(dst) == 0:
        raise ErrorApi("INVALID_DST", campo)
    return dst


def expand_message(c: dict) -> dict:
    mensaje = a_bytes(obtener(c, "message"), "message")
    dst = _dst(obtener(c, "dst"))
    largo = a_entero(obtener(c, "len_in_bytes"), "len_in_bytes", 1, LONGITUD_MAXIMA)
    return {"uniform_bytes": hx(expand_message_xmd(mensaje, dst, largo))}


def hash_to_g2(c: dict) -> dict:
    mensaje = a_bytes(obtener(c, "message"), "message")
    valor_dst = obtener(c, "dst", requerido=False)
    dst = DST_FIRMA if valor_dst is AUSENTE else _dst(valor_dst)
    r = hash_to_curve(mensaje, dst)
    return {
        "u": [fp2_json(u) for u in r["u"]],
        "q0": _punto_g2_json(r["q0"]),
        "q1": _punto_g2_json(r["q1"]),
        "point": _punto_g2_json(r["point"]),
        "compressed": hx(codificar_g2(r["point"])),
    }


# ------------------------------------------------------------------ épica 14

def sk_to_pk(c: dict) -> dict:
    return {"pubkey": hx(firmas.sk_to_pk(clave_secreta(obtener(c, "secret_key"))))}


def key_validate(c: dict) -> dict:
    pk = a_bytes(obtener(c, "pubkey"), "pubkey")
    try:
        valida = decodificar_g1(pk, "pubkey") is not None
    except ErrorApi:
        valida = False
    return {"valid": valida}


def sign(c: dict) -> dict:
    sk = clave_secreta(obtener(c, "secret_key"))
    mensaje = a_bytes(obtener(c, "message"), "message")
    return {"signature": hx(firmas.sign(sk, mensaje))}


def aggregate(c: dict) -> dict:
    lista = a_lista(obtener(c, "signatures"), "signatures")
    if not lista:
        raise ErrorApi("EMPTY_LIST", "signatures")
    suma = None
    for i, elemento in enumerate(lista):
        campo = f"signatures[{i}]"
        suma = E2.sumar(suma, decodificar_g2(a_bytes(elemento, campo), campo))
    return {"signature": hx(codificar_g2(suma))}


def pairing(c: dict) -> dict:
    p = decodificar_g1(a_bytes(obtener(c, "g1"), "g1"), "g1")
    q = decodificar_g2(a_bytes(obtener(c, "g2"), "g2"), "g2")
    return {"coefficients": [fp_hex(e) for e in f12_coeficientes(emparejamiento(p, q))]}


def _lista_de_bytes(c: dict, nombre: str) -> list[bytes]:
    lista = a_lista(obtener(c, nombre), nombre)
    return [a_bytes(v, f"{nombre}[{i}]") for i, v in enumerate(lista)]


def verify(c: dict) -> dict:
    pk = a_bytes(obtener(c, "pubkey"), "pubkey")
    mensaje = a_bytes(obtener(c, "message"), "message")
    firma = a_bytes(obtener(c, "signature"), "signature")
    return {"valid": firmas.verify(pk, mensaje, firma)}


def fast_aggregate_verify(c: dict) -> dict:
    pks = _lista_de_bytes(c, "pubkeys")
    mensaje = a_bytes(obtener(c, "message"), "message")
    firma = a_bytes(obtener(c, "signature"), "signature")
    return {"valid": firmas.fast_aggregate_verify(pks, mensaje, firma)}


def aggregate_verify(c: dict) -> dict:
    pks = _lista_de_bytes(c, "pubkeys")
    mensajes = _lista_de_bytes(c, "messages")
    firma = a_bytes(obtener(c, "signature"), "signature")
    return {"valid": firmas.core_aggregate_verify(pks, mensajes, firma)}


def batch_verify(c: dict) -> dict:
    pks = _lista_de_bytes(c, "pubkeys")
    mensajes = _lista_de_bytes(c, "messages")
    firmas_ = _lista_de_bytes(c, "signatures")
    return {"valid": firmas.batch_verify(pks, mensajes, firmas_)}


# ------------------------------------------------------------------ épica 15

def _semilla(valor) -> bytes:
    semilla = a_bytes(valor, "seed")
    if len(semilla) < 32:
        raise ErrorApi("SEED_TOO_SHORT", "seed", minimum=32, actual=len(semilla))
    return semilla


def _ruta(valor, campo: str = "path") -> list[int]:
    indices = indices_de_ruta(a_texto(valor, campo))
    if indices is None:
        raise ErrorApi("INVALID_PATH", campo)
    return indices


def derive(c: dict) -> dict:
    semilla = _semilla(obtener(c, "seed"))
    ruta = obtener(c, "path")
    indices = _ruta(ruta)
    sk, lamport = derivar(semilla, indices)
    return {"path": ruta, "secret_key": hx(sk.to_bytes(32, "big")),
            "pubkey": hx(firmas.sk_to_pk(sk)),
            "compressed_lamport_pk": None if lamport is None else hx(lamport)}


def validator_keys(c: dict) -> dict:
    semilla = _semilla(obtener(c, "seed"))
    i = a_entero(obtener(c, "index"), "index", 0, 2 ** 32 - 1)
    salida = {}
    for nombre, ruta in (("withdrawal", f"m/12381/3600/{i}/0"),
                         ("signing", f"m/12381/3600/{i}/0/0")):
        sk, _ = derivar(semilla, indices_de_ruta(ruta))
        salida[nombre] = {"path": ruta, "secret_key": hx(sk.to_bytes(32, "big")),
                          "pubkey": hx(firmas.sk_to_pk(sk))}
    return salida


# ------------------------------------------------------------------ épica 16

def _contrasena(valor) -> bytes:
    texto = a_texto(valor, "password")
    try:
        return keystore.procesar_contrasena(texto)
    except UnicodeEncodeError:
        # Una cadena JSON con un sustituto suelto (\ud800) no es texto Unicode válido y no
        # tiene codificación UTF-8; la spec no fija qué hacer (ver informe).
        raise ErrorApi("VALIDATION_ERROR", "password") from None


def keystore_encrypt(c: dict) -> dict:
    sk = clave_secreta(obtener(c, "secret_key"))
    contrasena = _contrasena(obtener(c, "password"))
    kdf = a_texto(obtener(c, "kdf"), "kdf")
    if kdf not in keystore.PARAMETROS:
        raise ErrorApi("VALIDATION_ERROR", "kdf")
    valor = obtener(c, "kdf_params", requerido=False)
    if valor is AUSENTE:
        params = {nombre: defecto for nombre, _, defecto in keystore.PARAMETROS[kdf]}
    else:
        objeto = a_objeto(valor, "kdf_params")
        params = {}
        for nombre, (minimo, maximo), _ in keystore.PARAMETROS[kdf]:
            campo = f"kdf_params.{nombre}"
            params[nombre] = a_entero(obtener(objeto, nombre, campo), campo, minimo, maximo)
            if not keystore.parametro_valido(kdf, nombre, params[nombre]):
                raise ErrorApi("VALIDATION_ERROR", campo)
        if kdf == "scrypt" and not keystore.scrypt_admisible(params["n"], params["r"]):
            raise ErrorApi("VALIDATION_ERROR", "kdf_params.n")
    valor = obtener(c, "salt", requerido=False)
    if valor is AUSENTE:
        sal = os.urandom(32)
    else:
        sal = a_bytes(valor, "salt")
        if not 1 <= len(sal) <= 64:
            raise ErrorApi("VALIDATION_ERROR", "salt")
    valor = obtener(c, "iv", requerido=False)
    iv = os.urandom(16) if valor is AUSENTE else bytes_fijos(valor, 16, "iv")
    valor = obtener(c, "uuid", requerido=False)
    if valor is AUSENTE:
        identificador = str(uuid_mod.uuid4())
    else:
        identificador = a_texto(valor, "uuid")
        if not _UUID.fullmatch(identificador):
            raise ErrorApi("VALIDATION_ERROR", "uuid")
    valor = obtener(c, "path", requerido=False)
    ruta = "" if valor is AUSENTE else a_texto(valor, "path")
    if ruta != "":
        _ruta(ruta)
    valor = obtener(c, "description", requerido=False)
    descripcion = "" if valor is AUSENTE else a_texto(valor, "description")
    crypto = keystore.cifrar(sk.to_bytes(32, "big"), contrasena, kdf, params, sal, iv)
    return {"keystore": {"crypto": crypto, "description": descripcion,
                         "pubkey": firmas.sk_to_pk(sk).hex(), "path": ruta,
                         "uuid": identificador.lower(), "version": 4}}


_HEX_SIN_PREFIJO = re.compile(r"(?:[0-9a-fA-F]{2})*")


def _invalido(campo: str) -> ErrorApi:
    return ErrorApi("KEYSTORE_INVALID", f"keystore.{campo}")


def _ks_obtener(objeto: dict, nombre: str, ruta: str):
    if nombre not in objeto:
        raise _invalido(ruta)
    return objeto[nombre]


def _ks_tipo(valor, tipo, ruta: str):
    if not isinstance(valor, tipo) or (tipo is int and isinstance(valor, bool)):
        raise _invalido(ruta)
    return valor


def _ks_bytes(valor, ruta: str) -> bytes:
    if not isinstance(valor, str) or not _HEX_SIN_PREFIJO.fullmatch(valor):
        raise _invalido(ruta)
    return bytes.fromhex(valor)


def _leer_keystore(ks: dict) -> dict:
    """HU-16-02 RN-1, en su orden."""
    version = _ks_tipo(_ks_obtener(ks, "version", "version"), int, "version")
    if version != 4:
        raise _invalido("version")
    identificador = _ks_tipo(_ks_obtener(ks, "uuid", "uuid"), str, "uuid")
    if not _UUID.fullmatch(identificador):
        raise _invalido("uuid")
    ruta = _ks_tipo(_ks_obtener(ks, "path", "path"), str, "path")
    if ruta != "" and indices_de_ruta(ruta) is None:
        raise _invalido("path")
    crypto = _ks_tipo(_ks_obtener(ks, "crypto", "crypto"), dict, "crypto")
    modulos = {}
    for nombre in ("kdf", "checksum", "cipher"):
        base = f"crypto.{nombre}"
        modulo = _ks_tipo(_ks_obtener(crypto, nombre, base), dict, base)
        _ks_tipo(_ks_obtener(modulo, "function", f"{base}.function"), str, f"{base}.function")
        _ks_tipo(_ks_obtener(modulo, "params", f"{base}.params"), dict, f"{base}.params")
        _ks_tipo(_ks_obtener(modulo, "message", f"{base}.message"), str, f"{base}.message")
        modulos[nombre] = modulo

    kdf = modulos["kdf"]["function"]
    if kdf not in keystore.PARAMETROS:
        raise _invalido("crypto.kdf.function")
    crudos = modulos["kdf"]["params"]
    params = {}
    for nombre, _, _ in keystore.PARAMETROS[kdf]:
        ruta_p = f"crypto.kdf.params.{nombre}"
        valor = _ks_tipo(_ks_obtener(crudos, nombre, ruta_p), int, ruta_p)
        if not keystore.parametro_valido(kdf, nombre, valor):
            raise _invalido(ruta_p)
        params[nombre] = valor
    if kdf == "scrypt" and not keystore.scrypt_admisible(params["n"], params["r"]):
        raise _invalido("crypto.kdf.params.n")
    if kdf == "pbkdf2":
        prf = _ks_obtener(crudos, "prf", "crypto.kdf.params.prf")
        if prf != "hmac-sha256":
            raise _invalido("crypto.kdf.params.prf")
    sal = _ks_bytes(_ks_obtener(crudos, "salt", "crypto.kdf.params.salt"), "crypto.kdf.params.salt")
    if not 1 <= len(sal) <= 64:
        raise _invalido("crypto.kdf.params.salt")

    if modulos["checksum"]["function"] != "sha256":
        raise _invalido("crypto.checksum.function")
    suma = _ks_bytes(modulos["checksum"]["message"], "crypto.checksum.message")
    if len(suma) != 32:
        raise _invalido("crypto.checksum.message")

    if modulos["cipher"]["function"] != "aes-128-ctr":
        raise _invalido("crypto.cipher.function")
    iv = _ks_bytes(_ks_obtener(modulos["cipher"]["params"], "iv", "crypto.cipher.params.iv"),
                   "crypto.cipher.params.iv")
    if len(iv) != 16:
        raise _invalido("crypto.cipher.params.iv")
    mensaje = _ks_bytes(modulos["cipher"]["message"], "crypto.cipher.message")
    if len(mensaje) < 1:
        raise _invalido("crypto.cipher.message")
    return {"kdf": kdf, "params": params, "sal": sal, "suma": suma, "iv": iv,
            "mensaje": mensaje}


def keystore_decrypt(c: dict) -> dict:
    ks = _leer_keystore(a_objeto(obtener(c, "keystore"), "keystore"))
    contrasena = _contrasena(obtener(c, "password"))
    secreto = keystore.descifrar(contrasena, ks["kdf"], ks["params"], ks["sal"], ks["iv"],
                                 ks["mensaje"], ks["suma"])
    if secreto is None:
        raise ErrorApi("KEYSTORE_WRONG_PASSWORD")
    return {"secret": hx(secreto)}


# ------------------------------------------------------------------ épica 17

def ssz_serialize(c: dict) -> dict:
    tipo = ssz.tipo_de_nombre(obtener(c, "type"))
    valor = ssz.desde_json(tipo, obtener(c, "value"), "value")
    return {"serialized": hx(ssz.serializar(tipo, valor)),
            "hash_tree_root": hx(ssz.hash_tree_root(tipo, valor))}


def ssz_deserialize(c: dict) -> dict:
    tipo = ssz.tipo_de_nombre(obtener(c, "type"))
    datos = a_bytes(obtener(c, "serialized"), "serialized")
    valor = ssz.deserializar(tipo, datos, "serialized")
    return {"value": ssz.a_json(tipo, valor), "hash_tree_root": hx(ssz.hash_tree_root(tipo, valor))}


def _compute_domain(domain_type: bytes, fork_version: bytes, raiz_genesis: bytes):
    fork_data_root = ssz.hash_tree_root(ssz.FORK_DATA, {"current_version": fork_version,
                                                       "genesis_validators_root": raiz_genesis})
    return fork_data_root, domain_type + fork_data_root[:28]


def _signing_root(tipo, valor, domain: bytes) -> tuple[bytes, bytes]:
    object_root = ssz.hash_tree_root(tipo, valor)
    return object_root, ssz.hash_tree_root(ssz.SIGNING_DATA,
                                           {"object_root": object_root, "domain": domain})


def _opcional_bytes(c: dict, nombre: str, largo: int, defecto: bytes) -> bytes:
    valor = obtener(c, nombre, requerido=False)
    return defecto if valor is AUSENTE else bytes_fijos(valor, largo, nombre)


def compute_domain(c: dict) -> dict:
    domain_type = bytes_fijos(obtener(c, "domain_type"), 4, "domain_type")
    fork_version = _opcional_bytes(c, "fork_version", 4, GENESIS_FORK_VERSION)
    raiz = _opcional_bytes(c, "genesis_validators_root", 32, bytes(32))
    fork_data_root, domain = _compute_domain(domain_type, fork_version, raiz)
    return {"fork_data_root": hx(fork_data_root), "domain": hx(domain)}


def compute_signing_root(c: dict) -> dict:
    tipo = ssz.tipo_de_nombre(obtener(c, "type"))
    valor = ssz.desde_json(tipo, obtener(c, "value"), "value")
    domain = bytes_fijos(obtener(c, "domain"), 32, "domain")
    object_root, signing_root = _signing_root(tipo, valor, domain)
    return {"object_root": hx(object_root), "signing_root": hx(signing_root)}


def withdrawal_credentials(c: dict) -> dict:
    tipo = a_texto(obtener(c, "kind"), "kind")
    if tipo == "bls":
        pk = bytes_fijos(obtener(c, "pubkey"), 48, "pubkey")
        if decodificar_g1(pk, "pubkey") is None:
            raise ErrorApi("POINT_IS_IDENTITY", "pubkey")
        return {"withdrawal_credentials": hx(b"\x00" + hashlib.sha256(pk).digest()[1:])}
    if tipo == "eth1":
        direccion = bytes_fijos(obtener(c, "address"), 20, "address")
        return {"withdrawal_credentials": hx(b"\x01" + bytes(11) + direccion)}
    raise ErrorApi("VALIDATION_ERROR", "kind")


def deposit_sign(c: dict) -> dict:
    sk = clave_secreta(obtener(c, "secret_key"))
    credenciales = bytes_fijos(obtener(c, "withdrawal_credentials"), 32, "withdrawal_credentials")
    monto = entero_decimal(obtener(c, "amount"), "amount", UINT64_MAX)
    if monto < MIN_DEPOSIT_AMOUNT:
        raise ErrorApi("DEPOSIT_AMOUNT_TOO_LOW", "amount", minimum=str(MIN_DEPOSIT_AMOUNT),
                       actual=str(monto))
    fork_version = _opcional_bytes(c, "fork_version", 4, GENESIS_FORK_VERSION)
    pk = firmas.sk_to_pk(sk)
    mensaje = {"pubkey": pk, "withdrawal_credentials": credenciales, "amount": monto}
    _, domain = _compute_domain(DOMAIN_DEPOSIT, fork_version, bytes(32))
    deposit_message_root, signing_root = _signing_root(ssz.DEPOSIT_MESSAGE, mensaje, domain)
    datos = mensaje | {"signature": firmas.sign(sk, signing_root)}
    return {
        "deposit_data": ssz.a_json(ssz.DEPOSIT_DATA, datos),
        "deposit_message_root": hx(deposit_message_root),
        "domain": hx(domain),
        "signing_root": hx(signing_root),
        "deposit_data_root": hx(ssz.hash_tree_root(ssz.DEPOSIT_DATA, datos)),
    }


def deposit_verify(c: dict) -> dict:
    datos = a_objeto(obtener(c, "deposit_data"), "deposit_data")
    pk = a_bytes(obtener(datos, "pubkey", "deposit_data.pubkey"), "deposit_data.pubkey")
    credenciales = a_bytes(obtener(datos, "withdrawal_credentials",
                                   "deposit_data.withdrawal_credentials"),
                           "deposit_data.withdrawal_credentials")
    monto = obtener(datos, "amount", "deposit_data.amount")
    if not es_decimal(monto):
        raise ErrorApi("VALIDATION_ERROR", "deposit_data.amount")
    firma = a_bytes(obtener(datos, "signature", "deposit_data.signature"),
                    "deposit_data.signature")
    valor = obtener(c, "fork_version", requerido=False)
    fork_version = GENESIS_FORK_VERSION if valor is AUSENTE else a_bytes(valor, "fork_version")
    # Desde acá, toda falla es valid: false.
    if len(credenciales) != 32 or len(fork_version) != 4 or len(pk) != 48:
        return {"valid": False}
    if len(monto) > 20 or int(monto) > UINT64_MAX:
        return {"valid": False}
    mensaje = {"pubkey": pk, "withdrawal_credentials": credenciales, "amount": int(monto)}
    _, domain = _compute_domain(DOMAIN_DEPOSIT, fork_version, bytes(32))
    _, signing_root = _signing_root(ssz.DEPOSIT_MESSAGE, mensaje, domain)
    return {"valid": firmas.verify(pk, signing_root, firma)}


RUTAS = {
    "/health": ("GET", salud),
    "/v1/g1/decode": ("POST", g1_decode),
    "/v1/g2/decode": ("POST", g2_decode),
    "/v1/g1/encode": ("POST", g1_encode),
    "/v1/g2/encode": ("POST", g2_encode),
    "/v1/expand-message-xmd": ("POST", expand_message),
    "/v1/hash-to-g2": ("POST", hash_to_g2),
    "/v1/sk-to-pk": ("POST", sk_to_pk),
    "/v1/key-validate": ("POST", key_validate),
    "/v1/sign": ("POST", sign),
    "/v1/aggregate": ("POST", aggregate),
    "/v1/pairing": ("POST", pairing),
    "/v1/verify": ("POST", verify),
    "/v1/fast-aggregate-verify": ("POST", fast_aggregate_verify),
    "/v1/aggregate-verify": ("POST", aggregate_verify),
    "/v1/batch-verify": ("POST", batch_verify),
    "/v1/derive": ("POST", derive),
    "/v1/validator-keys": ("POST", validator_keys),
    "/v1/keystore/encrypt": ("POST", keystore_encrypt),
    "/v1/keystore/decrypt": ("POST", keystore_decrypt),
    "/v1/ssz/serialize": ("POST", ssz_serialize),
    "/v1/ssz/deserialize": ("POST", ssz_deserialize),
    "/v1/compute-domain": ("POST", compute_domain),
    "/v1/compute-signing-root": ("POST", compute_signing_root),
    "/v1/withdrawal-credentials": ("POST", withdrawal_credentials),
    "/v1/deposit/sign": ("POST", deposit_sign),
    "/v1/deposit/verify": ("POST", deposit_verify),
}
