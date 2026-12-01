"""Carga de las constantes que el experimento entrega como dato.

Busca `datos/` junto a este archivo (la disposición del repositorio de una corrida) y, si
no está, en `experimento-wallet/pipeline/datos/` (la disposición de la tesina). Lee
`constantes-bls.json` (spec-bls/00-fundaciones/constantes-provistas.md) y el bloque `aes`
de `constantes.json`. Nada de lo que esos archivos traen se repite acá.
"""

from __future__ import annotations

import json
from pathlib import Path

_AQUI = Path(__file__).resolve().parent


def _directorio_datos() -> Path:
    for candidato in (_AQUI / "datos", _AQUI.parents[3] / "pipeline" / "datos"):
        if (candidato / "constantes-bls.json").is_file():
            return candidato
    raise FileNotFoundError("no se encontró datos/constantes-bls.json")


_DATOS = _directorio_datos()
_BLS = json.loads((_DATOS / "constantes-bls.json").read_text(encoding="utf-8"))
_AES = json.loads((_DATOS / "constantes.json").read_text(encoding="utf-8"))["aes"]


def _entero(texto: str) -> int:
    return -int(texto[3:], 16) if texto.startswith("-0x") else int(texto, 16)


def _fp2(objeto: dict) -> tuple[int, int]:
    return _entero(objeto["c0"]), _entero(objeto["c1"])


_C = _BLS["bls12_381"]
P = _entero(_C["p"])
R = _entero(_C["r"])
CHI = _entero(_C["chi"])
H1 = _entero(_C["h1"])
H2 = _entero(_C["h2"])
B1 = _entero(_C["b1"])
B2 = _fp2(_C["b2"])
G1 = (_entero(_C["g1"]["x"]), _entero(_C["g1"]["y"]))
G2 = (_fp2(_C["g2"]["x"]), _fp2(_C["g2"]["y"]))

_H = _BLS["hash_to_curve_g2"]
SSWU_Z = _fp2(_H["z"])
ISO_A = _fp2(_H["a_prima"])
ISO_B = _fp2(_H["b_prima"])
H_EFF = _entero(_H["h_eff"])
ISO_X_NUM = [_fp2(c) for c in _H["iso_x_num"]]
ISO_X_DEN = [_fp2(c) for c in _H["iso_x_den"]] + [(1, 0)]   # mónico, grado 2
ISO_Y_NUM = [_fp2(c) for c in _H["iso_y_num"]]
ISO_Y_DEN = [_fp2(c) for c in _H["iso_y_den"]] + [(1, 0)]   # mónico, grado 3

AES_SBOX = [int(v, 16) for v in _AES["sbox"]]
AES_RCON = [int(v, 16) for v in _AES["rcon"]]
