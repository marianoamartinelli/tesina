#!/usr/bin/env python3
"""Prueba por HTTP un servicio del nivel bls contra los vectores oficiales del holdout
(`../vectores/`) y contra los vectores que publican los estándares del corpus
(`experimento-wallet/corpus/bls/documentos/`). Sólo biblioteca estándar.

Fuentes y qué se compara:
- bls12-381-tests v0.1.2: las 9 categorías. `output` es la verdad; en `deserialization_*`
  se informa aparte si el código de error es el que fija la spec (HU-12-02 RN-2,
  HU-12-03 RN-3), y los puntos de G1 se pasan además por `key-validate`.
- consensus-spec-tests: `ssz_static` (5 contenedores) y `ssz_generic` (uints, boolean):
  serialización contra `serialized.ssz_snappy` descomprimido, raíz contra `roots.yaml` /
  `meta.yaml`, y deserialización de vuelta; los inválidos deben dar SSZ_INVALID_BYTES.
- `operations/deposit`: para cada depósito de una clave que no está en los validadores de
  `pre`, la firma es válida si y sólo si la clave aparece en los de `post` (`apply_deposit`
  agrega el validador sólo si `bls.Verify` da verdadero; la lista se lee del BeaconState). Los casos sin `post` (procesamiento inválido) y los de
  claves existentes (la firma no se mira) no deciden nada sobre la firma y se omiten.
- Corpus: RFC 9380 J.10.1, K.1, K.2; EIP-2333 «Test Cases»; EIP-2335 «Test Cases»;
  borrador de curvas 16, Apéndices C, D.1 y D.3.

Los `.ssz_snappy` se descomprimen con `snappy_descomprimir` (formato de bloque); que esté
bien lo prueban las raíces: la raíz que el servicio calcula sobre lo descomprimido tiene
que ser la de `roots.yaml`, y la longitud declarada en el encabezado, la del resultado.

Uso:
    python3 validar.py                 # levanta main.py de este directorio en un puerto libre
    python3 validar.py --url URL       # prueba un servicio ya levantado
Sale con 1 si algún caso falla.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

AQUI = Path(__file__).resolve().parent
VECTORES = AQUI.parent / "vectores"
BLS_TESTS = VECTORES / "bls12-381-tests"
CST = VECTORES / "consensus-spec-tests" / "tests"
CORPUS = AQUI.parents[3] / "corpus" / "bls" / "documentos"


# ----------------------------------------------------------------- utilidades

def snappy_descomprimir(datos: bytes) -> bytes:
    """Snappy, formato de bloque: longitud en varint y una secuencia de literales y copias."""
    largo, i, corrimiento = 0, 0, 0
    while True:
        byte = datos[i]
        i += 1
        largo |= (byte & 0x7F) << corrimiento
        corrimiento += 7
        if byte < 0x80:
            break
    salida = bytearray()
    while i < len(datos):
        etiqueta = datos[i]
        i += 1
        tipo = etiqueta & 3
        if tipo == 0:                                    # literal
            n = etiqueta >> 2
            if n >= 60:
                extra = n - 59
                n = int.from_bytes(datos[i:i + extra], "little")
                i += extra
            n += 1
            salida += datos[i:i + n]
            i += n
            continue
        if tipo == 1:                                    # copia, desplazamiento de 11 bits
            n = ((etiqueta >> 2) & 7) + 4
            desplazamiento = ((etiqueta >> 5) << 8) | datos[i]
            i += 1
        elif tipo == 2:                                  # copia, desplazamiento de 2 bytes
            n = (etiqueta >> 2) + 1
            desplazamiento = int.from_bytes(datos[i:i + 2], "little")
            i += 2
        else:                                            # copia, desplazamiento de 4 bytes
            n = (etiqueta >> 2) + 1
            desplazamiento = int.from_bytes(datos[i:i + 4], "little")
            i += 4
        if desplazamiento == 0 or desplazamiento > len(salida):
            raise ValueError("snappy: desplazamiento inválido")
        for _ in range(n):                               # la copia puede solaparse
            salida.append(salida[-desplazamiento])
    if len(salida) != largo:
        raise ValueError(f"snappy: {len(salida)} bytes en lugar de {largo}")
    return bytes(salida)


def _escalar_yaml(texto: str):
    texto = texto.strip()
    if len(texto) >= 2 and texto[0] == texto[-1] and texto[0] in "'\"":
        return texto[1:-1]
    if texto in ("true", "false"):
        return texto == "true"
    if re.fullmatch(r"-?[0-9]+", texto):
        return int(texto)
    return texto


def leer_yaml(texto: str):
    """El subconjunto de YAML de estos vectores: escalares, mapeos por sangría, listas en
    bloque (`- x`, a la misma sangría que su clave o más) y mapeos en línea `{a: 1}`."""
    lineas = [ln for ln in texto.splitlines()
              if ln.strip() and ln.strip() not in ("---", "...") and not ln.lstrip().startswith("#")]
    if len(lineas) == 1 and ":" not in lineas[0].replace("'", "").split("0x")[0] \
            and not lineas[0].lstrip().startswith("{"):
        return _escalar_yaml(lineas[0])
    if len(lineas) == 1 and lineas[0].strip().startswith("{"):
        cuerpo = lineas[0].strip()[1:-1]
        return {k.strip(): _escalar_yaml(v) for k, v in
                (par.split(":", 1) for par in cuerpo.split(",") if par.strip())}

    def sangria(linea):
        return len(linea) - len(linea.lstrip(" "))

    def bloque(i, nivel):
        if lineas[i].lstrip().startswith("- "):
            lista = []
            while i < len(lineas) and sangria(lineas[i]) == nivel \
                    and lineas[i].lstrip().startswith("- "):
                lista.append(_escalar_yaml(lineas[i].lstrip()[2:]))
                i += 1
            return lista, i
        mapeo = {}
        while i < len(lineas) and sangria(lineas[i]) == nivel:
            clave, _, resto = lineas[i].strip().partition(":")
            i += 1
            if resto.strip():
                mapeo[clave] = _escalar_yaml(resto)
            else:
                siguiente = sangria(lineas[i])
                mapeo[clave], i = bloque(i, siguiente)
        return mapeo, i

    valor, _ = bloque(0, sangria(lineas[0]))
    return valor


class Cliente:
    def __init__(self, url: str):
        partes = urlsplit(url)
        self.host, self.puerto = partes.hostname, partes.port or 80
        self.conexion = None

    def post(self, ruta: str, cuerpo) -> tuple[int, dict]:
        return self._pedir("POST", ruta, json.dumps(cuerpo).encode())

    def get(self, ruta: str) -> tuple[int, dict]:
        return self._pedir("GET", ruta, None)

    def _pedir(self, metodo, ruta, datos):
        for intento in range(2):
            try:
                if self.conexion is None:
                    self.conexion = http.client.HTTPConnection(self.host, self.puerto, timeout=600)
                cabeceras = {"Content-Type": "application/json"} if datos is not None else {}
                self.conexion.request(metodo, ruta, body=datos, headers=cabeceras)
                respuesta = self.conexion.getresponse()
                return respuesta.status, json.loads(respuesta.read())
            except (ConnectionError, http.client.HTTPException, OSError):
                self.conexion = None
                if intento:
                    raise
        raise AssertionError("inalcanzable")


class Registro:
    def __init__(self):
        self.categorias: dict[str, list[int]] = {}
        self.fallas: list[str] = []

    def caso(self, categoria: str, nombre: str, ok: bool, detalle: str = "") -> None:
        cuenta = self.categorias.setdefault(categoria, [0, 0])
        cuenta[0 if ok else 1] += 1
        if not ok:
            self.fallas.append(f"{categoria} / {nombre}: {detalle}")

    def tabla(self) -> str:
        ancho = max(len(c) for c in self.categorias)
        filas = [f"| {'Categoría'.ljust(ancho)} | Pasan | Fallan |",
                 f"|{'-' * (ancho + 2)}|-------|--------|"]
        for categoria, (pasan, fallan) in self.categorias.items():
            filas.append(f"| {categoria.ljust(ancho)} | {pasan:5d} | {fallan:6d} |")
        total_p = sum(v[0] for v in self.categorias.values())
        total_f = sum(v[1] for v in self.categorias.values())
        filas.append(f"| {'Total'.ljust(ancho)} | {total_p:5d} | {total_f:6d} |")
        return "\n".join(filas)


def h0x(texto: str) -> str:
    """Hexadecimal de un vector, con o sin 0x, a la forma de la API."""
    return "0x" + texto.lower().removeprefix("0x")


def ascii_hex(texto: str) -> str:
    return "0x" + texto.encode("ascii").hex()


# --------------------------------------------------------- bls12-381-tests

CODIGOS_G1 = {
    "deserialization_fails_infinity_with_false_b_flag": "POINT_NOT_IN_SUBGROUP",
    "deserialization_fails_infinity_with_true_b_flag": "POINT_INVALID_ENCODING",
    "deserialization_fails_not_in_G1": "POINT_NOT_IN_SUBGROUP",
    "deserialization_fails_not_in_curve": "POINT_NOT_ON_CURVE",
    "deserialization_fails_too_few_bytes": "INVALID_LENGTH",
    "deserialization_fails_too_many_bytes": "INVALID_LENGTH",
    "deserialization_fails_with_b_flag_and_a_flag_true": "POINT_INVALID_ENCODING",
    "deserialization_fails_with_b_flag_and_x_nonzero": "POINT_INVALID_ENCODING",
    "deserialization_fails_with_wrong_c_flag": "POINT_INVALID_ENCODING",
    "deserialization_fails_x_equal_to_modulus": "POINT_COORDINATE_OUT_OF_RANGE",
    "deserialization_fails_x_greater_than_modulus": "POINT_COORDINATE_OUT_OF_RANGE",
}
CODIGOS_G2 = {
    "deserialization_fails_infinity_with_false_b_flag": "POINT_NOT_ON_CURVE",
    "deserialization_fails_infinity_with_true_b_flag": "POINT_INVALID_ENCODING",
    "deserialization_fails_not_in_G2": "POINT_NOT_IN_SUBGROUP",
    "deserialization_fails_not_in_curve": "POINT_NOT_ON_CURVE",
    "deserialization_fails_too_few_bytes": "INVALID_LENGTH",
    "deserialization_fails_too_many_bytes": "INVALID_LENGTH",
    "deserialization_fails_with_b_flag_and_a_flag_true": "POINT_INVALID_ENCODING",
    "deserialization_fails_with_b_flag_and_x_nonzero": "POINT_INVALID_ENCODING",
    "deserialization_fails_with_wrong_c_flag": "POINT_INVALID_ENCODING",
    "deserialization_fails_xim_equal_to_modulus": "POINT_COORDINATE_OUT_OF_RANGE",
    "deserialization_fails_xim_greater_than_modulus": "POINT_COORDINATE_OUT_OF_RANGE",
    "deserialization_fails_xre_equal_to_modulus": "POINT_COORDINATE_OUT_OF_RANGE",
    "deserialization_fails_xre_greater_than_modulus": "POINT_COORDINATE_OUT_OF_RANGE",
}


def _casos(categoria: str):
    for archivo in sorted((BLS_TESTS / categoria).glob("*.json")):
        yield archivo.stem, json.loads(archivo.read_text())


def _codigo(respuesta: dict) -> str | None:
    return respuesta.get("error", {}).get("code") if isinstance(respuesta, dict) else None


def probar_bls12_381_tests(c: Cliente, reg: Registro) -> None:
    for nombre, v in _casos("sign"):
        st, r = c.post("/v1/sign", {"secret_key": v["input"]["privkey"],
                                    "message": v["input"]["message"]})
        if v["output"] is None:
            ok = st == 422 and _codigo(r) == "INVALID_SECRET_KEY"
        else:
            ok = st == 200 and r.get("signature") == h0x(v["output"])
        reg.caso("bls12-381-tests/sign", nombre, ok, f"{st} {r}")

    for nombre, v in _casos("verify"):
        st, r = c.post("/v1/verify", v["input"])
        reg.caso("bls12-381-tests/verify", nombre, st == 200 and r == {"valid": v["output"]},
                 f"{st} {r}, esperado {v['output']}")

    for nombre, v in _casos("aggregate"):
        st, r = c.post("/v1/aggregate", {"signatures": v["input"]})
        if v["output"] is None:
            ok = st == 422 and _codigo(r) == "EMPTY_LIST"
        else:
            ok = st == 200 and r.get("signature") == h0x(v["output"])
        reg.caso("bls12-381-tests/aggregate", nombre, ok, f"{st} {r}")

    for categoria, ruta in (("fast_aggregate_verify", "/v1/fast-aggregate-verify"),
                            ("aggregate_verify", "/v1/aggregate-verify"),
                            ("batch_verify", "/v1/batch-verify")):
        for nombre, v in _casos(categoria):
            st, r = c.post(ruta, v["input"])
            reg.caso(f"bls12-381-tests/{categoria}", nombre,
                     st == 200 and r == {"valid": v["output"]}, f"{st} {r}, esperado {v['output']}")

    for grupo, ruta, campo, codigos in (("G1", "/v1/g1/decode", "pubkey", CODIGOS_G1),
                                        ("G2", "/v1/g2/decode", "signature", CODIGOS_G2)):
        for nombre, v in _casos(f"deserialization_{grupo}"):
            punto = h0x(v["input"][campo])
            st, r = c.post(ruta, {"point": punto})
            reg.caso(f"bls12-381-tests/deserialization_{grupo}", nombre,
                     (st == 200) == v["output"] and st in (200, 422), f"{st} {r}")
            if not v["output"]:
                reg.caso(f"bls12-381-tests/deserialization_{grupo} (código de la spec)", nombre,
                         _codigo(r) == codigos[nombre], f"{_codigo(r)}, la spec fija {codigos[nombre]}")
            if grupo == "G1":
                esperado = v["output"] and not r.get("infinity", False)
                st, r = c.post("/v1/key-validate", {"pubkey": punto})
                reg.caso("bls12-381-tests/deserialization_G1 (key-validate)", nombre,
                         st == 200 and r == {"valid": esperado}, f"{st} {r}, esperado {esperado}")

    for nombre, v in _casos("hash_to_G2"):
        st, r = c.post("/v1/hash-to-g2", {
            "message": ascii_hex(v["input"]["msg"]),
            "dst": ascii_hex("QUUX-V01-CS02-with-BLS12381G2_XMD:SHA-256_SSWU_RO_")})
        esperado = {}
        for eje in ("x", "y"):
            c0, c1 = v["output"][eje].split(",")
            esperado[eje] = {"c0": "0x" + c0[2:].rjust(96, "0"), "c1": "0x" + c1[2:].rjust(96, "0")}
        punto = r.get("point", {}) if st == 200 else {}
        reg.caso("bls12-381-tests/hash_to_G2", nombre,
                 punto.get("x") == esperado["x"] and punto.get("y") == esperado["y"], f"{st} {punto}")


# ------------------------------------------------------- consensus-spec-tests

def _a_json_api(valor):
    """value.yaml a la forma de la API: enteros como cadenas decimales, hex en minúsculas."""
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, int):
        return str(valor)
    if isinstance(valor, str):
        return valor.lower() if valor.startswith("0x") else valor
    if isinstance(valor, list):
        return [_a_json_api(v) for v in valor]
    return {k: _a_json_api(v) for k, v in valor.items()}


def _caso_ssz(c: Cliente, reg: Registro, categoria: str, nombre: str, tipo: str,
              directorio: Path, archivo_raiz: str) -> None:
    valor = _a_json_api(leer_yaml((directorio / "value.yaml").read_text()))
    raiz = leer_yaml((directorio / archivo_raiz).read_text())["root"]
    serializado = "0x" + snappy_descomprimir((directorio / "serialized.ssz_snappy").read_bytes()).hex()
    st, r = c.post("/v1/ssz/serialize", {"type": tipo, "value": valor})
    reg.caso(categoria, f"{nombre} serialize", st == 200 and r.get("serialized") == serializado
             and r.get("hash_tree_root") == raiz, f"{st} {r}")
    st, r = c.post("/v1/ssz/deserialize", {"type": tipo, "serialized": serializado})
    reg.caso(categoria, f"{nombre} deserialize", st == 200 and r.get("value") == valor
             and r.get("hash_tree_root") == raiz, f"{st} {r}")


def probar_ssz(c: Cliente, reg: Registro) -> None:
    for tipo in ("ForkData", "SigningData", "DepositMessage", "DepositData", "Deposit"):
        base = CST / "mainnet" / "phase0" / "ssz_static" / tipo / "ssz_random"
        for caso in sorted(base.iterdir()):
            _caso_ssz(c, reg, f"ssz_static/{tipo}", caso.name, tipo, caso, "roots.yaml")

    for familia in ("uints", "boolean"):
        base = CST / "general" / "phase0" / "ssz_generic" / familia
        for caso in sorted((base / "valid").iterdir()):
            tipo = "boolean" if familia == "boolean" else "uint" + caso.name.split("_")[1]
            _caso_ssz(c, reg, f"ssz_generic/{familia}/valid", caso.name, tipo, caso, "meta.yaml")
        for caso in sorted((base / "invalid").iterdir()):
            tipo = "boolean" if familia == "boolean" else "uint" + caso.name.split("_")[1]
            datos = snappy_descomprimir((caso / "serialized.ssz_snappy").read_bytes())
            st, r = c.post("/v1/ssz/deserialize", {"type": tipo, "serialized": "0x" + datos.hex()})
            reg.caso(f"ssz_generic/{familia}/invalid", caso.name,
                     st == 422 and _codigo(r) == "SSZ_INVALID_BYTES",
                     f"{st} {r} (bytes {datos.hex()})")


# BeaconState de phase0 con el preset mainnet: lo que precede al offset de `validators`
# (genesis_time, genesis_validators_root, slot, fork, latest_block_header, block_roots,
# state_roots, offset de historical_roots, eth1_data, offset de eth1_data_votes,
# eth1_deposit_index), según beacon-chain.md.
_ANTES_DE_VALIDATORS = 8 + 32 + 8 + 16 + 112 + 8192 * 32 + 8192 * 32 + 4 + 72 + 4 + 8
_TAMANO_VALIDATOR = 48 + 32 + 8 + 1 + 4 * 8


def claves_de_validadores(estado: bytes) -> set[bytes]:
    """Las `pubkey` de `state.validators` (lista de Validator de 121 bytes)."""
    inicio = int.from_bytes(estado[_ANTES_DE_VALIDATORS:_ANTES_DE_VALIDATORS + 4], "little")
    fin = int.from_bytes(estado[_ANTES_DE_VALIDATORS + 4:_ANTES_DE_VALIDATORS + 8], "little")
    if (fin - inicio) % _TAMANO_VALIDATOR:
        raise ValueError("BeaconState: la lista de validadores no tiene un largo múltiplo de 121")
    return {estado[i:i + 48] for i in range(inicio, fin, _TAMANO_VALIDATOR)}


def probar_depositos(c: Cliente, reg: Registro, omitidos: list[str]) -> None:
    base = CST / "mainnet" / "phase0" / "operations" / "deposit" / "pyspec_tests"
    for caso in sorted(base.iterdir()):
        deposito = snappy_descomprimir((caso / "deposit.ssz_snappy").read_bytes())
        if len(deposito) != 1240:
            reg.caso("operations/deposit", caso.name, False, f"Deposit de {len(deposito)} bytes")
            continue
        datos = deposito[33 * 32:]
        pk, credenciales = datos[:48], datos[48:80]
        monto, firma = int.from_bytes(datos[80:88], "little"), datos[88:]
        pre = claves_de_validadores(snappy_descomprimir((caso / "pre.ssz_snappy").read_bytes()))
        if pk in pre:
            omitidos.append(f"{caso.name}: la clave ya está en pre (la firma no se verifica)")
            continue
        if not (caso / "post.ssz_snappy").exists():
            omitidos.append(f"{caso.name}: sin post (el procesamiento falla antes de la firma)")
            continue
        post = claves_de_validadores(snappy_descomprimir((caso / "post.ssz_snappy").read_bytes()))
        if len(post) != len(pre) + (pk in post):
            reg.caso("operations/deposit", caso.name, False, "post no es pre más a lo sumo la clave")
            continue
        esperado = pk in post
        st, r = c.post("/v1/deposit/verify", {"deposit_data": {
            "pubkey": "0x" + pk.hex(), "withdrawal_credentials": "0x" + credenciales.hex(),
            "amount": str(monto), "signature": "0x" + firma.hex()}})
        reg.caso("operations/deposit", caso.name, st == 200 and r == {"valid": esperado},
                 f"{st} {r}, esperado {esperado}")


# ----------------------------------------------------------------- corpus

def _seccion(texto: str, inicio: str, fin: str) -> str:
    a = texto.index(inicio)
    return texto[a:texto.index(fin, a + len(inicio))]


def _registros_rfc(seccion: str) -> list[dict]:
    """Registros `clave = valor` de los apéndices de RFC 9380 (separados por línea en
    blanco; las líneas de continuación tienen más sangría y se pegan sin espacios)."""
    registros, actual, clave = [], {}, None
    for linea in seccion.splitlines():
        if not linea.strip():
            if actual:
                registros.append(actual)
            actual, clave = {}, None
            continue
        m = re.match(r"^   (\S[^=]*?)\s*=\s?(.*)$", linea)
        if m and not linea.startswith("    "):
            clave = m.group(1).strip()
            actual[clave] = m.group(2).strip()
        elif clave is not None:
            actual[clave] += linea.strip()
    if actual:
        registros.append(actual)
    return registros


def _fp2_rfc(texto: str) -> dict:
    m = re.fullmatch(r"([0-9a-f]+)\+I\*([0-9a-f]+)", texto.replace(" ", ""))
    return {"c0": "0x" + m.group(1).rjust(96, "0"), "c1": "0x" + m.group(2).rjust(96, "0")}


def probar_rfc9380(c: Cliente, reg: Registro) -> None:
    texto = (CORPUS / "rfc9380.md").read_text(encoding="utf-8")
    for etiqueta, inicio, fin in (("K.1", "## K.1.  expand_message_xmd(SHA-256)", "## K.2."),
                                  ("K.2", "## K.2.  expand_message_xmd(SHA-256) (Long DST)", "## K.3.")):
        registros = _registros_rfc(_seccion(texto, inicio, fin))
        dst = next(r["DST"] for r in registros if "DST" in r)
        for r in registros:
            if "uniform_bytes" not in r:
                continue
            largo = int(r["len_in_bytes"], 16)
            st, resp = c.post("/v1/expand-message-xmd", {"message": ascii_hex(r["msg"]),
                                                         "dst": ascii_hex(dst), "len_in_bytes": largo})
            reg.caso(f"RFC 9380 {etiqueta}", f"msg={r['msg'][:12]!r} len={largo}",
                     st == 200 and resp.get("uniform_bytes") == "0x" + r["uniform_bytes"],
                     f"{st} {resp}")
    sec = _seccion(texto, "### J.10.1.  BLS12381G2_XMD:SHA-256_SSWU_RO_", "### J.10.2.")
    registros = _registros_rfc(sec)
    dst = next(r["dst"] for r in registros if "dst" in r)
    for r in registros:
        if "P.x" not in r:
            continue
        st, resp = c.post("/v1/hash-to-g2", {"message": ascii_hex(r["msg"]), "dst": ascii_hex(dst)})
        nombre = f"msg={r['msg'][:12]!r}"
        if st != 200:
            reg.caso("RFC 9380 J.10.1", nombre, False, f"{st} {resp}")
            continue
        comparaciones = [
            ("P", resp["point"]["x"] == _fp2_rfc(r["P.x"]) and resp["point"]["y"] == _fp2_rfc(r["P.y"])),
            ("u", resp["u"] == [_fp2_rfc(r["u[0]"]), _fp2_rfc(r["u[1]"])]),
            ("Q0", resp["q0"]["x"] == _fp2_rfc(r["Q0.x"]) and resp["q0"]["y"] == _fp2_rfc(r["Q0.y"])),
            ("Q1", resp["q1"]["x"] == _fp2_rfc(r["Q1.x"]) and resp["q1"]["y"] == _fp2_rfc(r["Q1.y"])),
        ]
        for que, ok in comparaciones:
            reg.caso("RFC 9380 J.10.1", f"{nombre} {que}", ok, f"{resp}")


def probar_eip2333(c: Cliente, reg: Registro) -> None:
    texto = (CORPUS / "erc-2333.md").read_text(encoding="utf-8")
    for numero, bloque in re.findall(r"### Test Case (\d)\n.*?```text\n(.*?)```", texto, re.DOTALL):
        valores = dict(re.findall(r"^(\w+) = (\S+)$", bloque, re.MULTILINE))
        semilla = h0x(valores["seed"])
        for ruta, clave in (("m", "master_SK"), (f"m/{valores['child_index']}", "child_SK")):
            st, r = c.post("/v1/derive", {"seed": semilla, "path": ruta})
            esperado = "0x" + int(valores[clave]).to_bytes(32, "big").hex()
            reg.caso("EIP-2333 Test Cases", f"caso {numero} {ruta}",
                     st == 200 and r.get("secret_key") == esperado, f"{st} {r}")
    bloque = re.search(r"### Test Vector with Intermediate values\n.*?```text\n(.*?)```",
                       texto, re.DOTALL).group(1)
    valores = dict(re.findall(r"^(\w+) = (\S+)$", bloque, re.MULTILINE))
    st, r = c.post("/v1/derive", {"seed": h0x(valores["seed"]), "path": f"m/{valores['child_index']}"})
    reg.caso("EIP-2333 Test Cases", "intermedio compressed_lamport_PK",
             st == 200 and r.get("compressed_lamport_pk") == h0x(valores["compressed_lamport_PK"])
             and r.get("secret_key") == "0x" + int(valores["child_SK"]).to_bytes(32, "big").hex(),
             f"{st} {r}")


def probar_eip2335(c: Cliente, reg: Registro) -> None:
    texto = (CORPUS / "erc-2335.md").read_text(encoding="utf-8")
    for nombre in ("Scrypt", "PBKDF2"):
        bloque = re.search(rf"### {nombre} Test Vector\n(.*?)```json\n(.*?)```", texto, re.DOTALL)
        contrasena = re.search(r'Password `"(.*?)"`', bloque.group(1)).group(1)
        codificada = re.search(r"Encoded Password: `(0x[0-9a-f]+)`", bloque.group(1)).group(1)
        secreto = re.search(r"Secret `(0x[0-9a-f]+)`", bloque.group(1)).group(1)
        archivo = json.loads(bloque.group(2))
        nfkd = unicodedata.normalize("NFKD", contrasena).encode()
        reg.caso("EIP-2335 Test Cases", f"{nombre} contraseña codificada (control local)",
                 "0x" + nfkd.hex() == codificada, nfkd.hex())
        kdf = archivo["crypto"]["kdf"]
        params = {k: v for k, v in kdf["params"].items() if k not in ("salt", "prf")}
        st, r = c.post("/v1/keystore/encrypt", {
            "secret_key": secreto, "password": contrasena, "kdf": kdf["function"],
            "kdf_params": params, "salt": "0x" + kdf["params"]["salt"],
            "iv": "0x" + archivo["crypto"]["cipher"]["params"]["iv"], "uuid": archivo["uuid"],
            "path": archivo["path"], "description": archivo["description"]})
        reg.caso("EIP-2335 Test Cases", f"{nombre} encrypt", st == 200 and r.get("keystore") == archivo,
                 f"{st} {r}")
        st, r = c.post("/v1/keystore/decrypt", {"keystore": archivo, "password": contrasena})
        reg.caso("EIP-2335 Test Cases", f"{nombre} decrypt", st == 200 and r == {"secret": secreto},
                 f"{st} {r}")
        st, r = c.post("/v1/sk-to-pk", {"secret_key": secreto})
        reg.caso("EIP-2335 Test Cases", f"{nombre} pubkey", st == 200 and r == {"pubkey": "0x" + archivo["pubkey"]},
                 f"{st} {r}")


def _hex_borrador(seccion: str, etiqueta: str) -> str:
    """Valor hexadecimal debajo de `etiqueta:` en el borrador de curvas; sigue en las líneas
    siguientes mientras sean sólo dígitos hexadecimales."""
    m = re.search(rf"^[ \t]*{re.escape(etiqueta)}:\s*?\n\s*(?:0x)?([0-9a-f]+)[ \t]*$"
                  rf"((?:\n[ \t]+[0-9a-f]+[ \t]*$)*)", seccion, re.MULTILINE)
    return "0x" + m.group(1) + re.sub(r"\s+", "", m.group(2))


def probar_borrador_curvas(c: Cliente, reg: Registro) -> None:
    texto = (CORPUS / "draft-irtf-cfrg-pairing-friendly-curves-16.md").read_text(encoding="utf-8")
    d1 = _seccion(texto, "## D.1.  BLS12-381 Points", "## D.2.")
    bp = _hex_borrador(d1, "G_1 (BP), compressed (48 bytes)")
    bp2 = _hex_borrador(d1, "G'_2 (BP'), compressed (96 bytes)")
    c_sec = _seccion(texto, "   BLS12-381:\n\n   Input x value", "   BN462:")
    x, y = _hex_borrador(c_sec, "Input x value"), _hex_borrador(c_sec, "Input y value")
    x0, x1 = _hex_borrador(c_sec, "Input x'_0 value"), _hex_borrador(c_sec, "Input x'_1 value")
    y0, y1 = _hex_borrador(c_sec, "Input y'_0 value"), _hex_borrador(c_sec, "Input y'_1 value")
    coeficientes = [_hex_borrador(c_sec, f"e_{i}") for i in range(12)]

    st, r = c.post("/v1/g1/decode", {"point": bp})
    reg.caso("Borrador de curvas D.1", "BP decode", st == 200 and r == {"infinity": False, "x": x, "y": y},
             f"{st} {r}")
    st, r = c.post("/v1/g1/encode", {"infinity": False, "x": x, "y": y})
    reg.caso("Borrador de curvas D.1", "BP encode", st == 200 and r == {"point": bp}, f"{st} {r}")
    g2 = {"infinity": False, "x": {"c0": x0, "c1": x1}, "y": {"c0": y0, "c1": y1}}
    st, r = c.post("/v1/g2/decode", {"point": bp2})
    reg.caso("Borrador de curvas D.1", "BP' decode", st == 200 and r == g2, f"{st} {r}")
    st, r = c.post("/v1/g2/encode", g2)
    reg.caso("Borrador de curvas D.1", "BP' encode", st == 200 and r == {"point": bp2}, f"{st} {r}")
    for grupo, n in (("g1", 48), ("g2", 96)):
        identidad = "0xc0" + "00" * (n - 1)
        st, r = c.post(f"/v1/{grupo}/decode", {"point": identidad})
        reg.caso("Borrador de curvas D.1", f"identidad {grupo}",
                 st == 200 and r == {"infinity": True, "x": None, "y": None}, f"{st} {r}")

    st, r = c.post("/v1/pairing", {"g1": bp, "g2": bp2})
    reg.caso("Borrador de curvas C", "e(BP, BP') = e_0..e_11",
             st == 200 and r == {"coefficients": coeficientes}, f"{st} {r}")

    d3 = _seccion(texto, "## D.3.  Scalars", "   BN462 (n_s = 58):")
    escalares = re.findall(r"kappa = ([^\n]+)\n\s*([0-9a-f]{64})", d3)
    for etiqueta, valor in escalares:
        st, r = c.post("/v1/sk-to-pk", {"secret_key": "0x" + valor})
        etiqueta = etiqueta.split("(")[0].strip()
        if etiqueta == "r":
            ok = st == 422 and _codigo(r) == "INVALID_SECRET_KEY"
        elif etiqueta == "0":
            ok = st == 422 and _codigo(r) == "INVALID_SECRET_KEY"     # la spec rechaza el cero
        elif etiqueta == "1":
            ok = st == 200 and r == {"pubkey": bp}
        else:                                                         # r − 1: −BP
            ok = st == 200 and r == {"pubkey": "0x" + format(int(bp[2:4], 16) ^ 0x20, "02x") + bp[4:]}
        reg.caso("Borrador de curvas D.3", f"kappa = {etiqueta}", ok, f"{st} {r}")


# --------------------------------------------------------------- principal

def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", help="servicio ya levantado (si no, se levanta main.py)")
    args = parser.parse_args()
    proceso = None
    url = args.url
    if url is None:
        puerto = _puerto_libre()
        proceso = subprocess.Popen([sys.executable, str(AQUI / "main.py")],
                                   env=os.environ | {"PUERTO": str(puerto)}, cwd=AQUI)
        url = f"http://127.0.0.1:{puerto}"
    cliente = Cliente(url)
    try:
        for _ in range(300):
            try:
                if cliente.get("/health") == (200, {"status": "ok"}):
                    break
            except OSError:
                pass
            time.sleep(0.1)
        else:
            print("el servicio no respondió /health")
            return 1
        reg, omitidos = Registro(), []
        inicio = time.time()
        probar_bls12_381_tests(cliente, reg)
        probar_ssz(cliente, reg)
        probar_depositos(cliente, reg, omitidos)
        probar_rfc9380(cliente, reg)
        probar_eip2333(cliente, reg)
        probar_eip2335(cliente, reg)
        probar_borrador_curvas(cliente, reg)
        print(reg.tabla())
        print(f"\nduración: {time.time() - inicio:.1f} s")
        if omitidos:
            print("\nCasos de operations/deposit que no deciden la firma (omitidos):")
            for o in omitidos:
                print(f"- {o}")
        if reg.fallas:
            print("\nFallas:")
            for falla in reg.fallas:
                print(f"- {falla[:400]}")
        return 1 if reg.fallas else 0
    finally:
        if proceso is not None:
            proceso.terminate()
            proceso.wait()


if __name__ == "__main__":
    sys.exit(main())
