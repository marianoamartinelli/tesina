"""Errores de la API (spec-bls/00-fundaciones/modelo-de-errores.md)."""

from __future__ import annotations

STATUS = {
    "MALFORMED_JSON": 400,
    "NOT_FOUND": 404,
    "METHOD_NOT_ALLOWED": 405,
    "VALIDATION_ERROR": 422,
    "INVALID_HEX": 422,
    "INVALID_LENGTH": 422,
    "INTERNAL_ERROR": 500,
    "POINT_INVALID_ENCODING": 422,
    "POINT_COORDINATE_OUT_OF_RANGE": 422,
    "POINT_NOT_ON_CURVE": 422,
    "POINT_NOT_IN_SUBGROUP": 422,
    "POINT_IS_IDENTITY": 422,
    "INVALID_SECRET_KEY": 422,
    "EMPTY_LIST": 422,
    "INVALID_DST": 422,
    "SEED_TOO_SHORT": 422,
    "INVALID_PATH": 422,
    "KEYSTORE_INVALID": 422,
    "KEYSTORE_WRONG_PASSWORD": 422,
    "SSZ_INVALID_BYTES": 422,
    "DEPOSIT_AMOUNT_TOO_LOW": 422,
}

MENSAJES = {
    "MALFORMED_JSON": "El cuerpo no es un objeto JSON en UTF-8.",
    "NOT_FOUND": "La ruta no existe.",
    "METHOD_NOT_ALLOWED": "La ruta no admite ese método.",
    "VALIDATION_ERROR": "Campo faltante, de tipo equivocado o fuera de rango.",
    "INVALID_HEX": "Bytes mal formados: se espera 0x y una cantidad par de dígitos hexadecimales.",
    "INVALID_LENGTH": "Cantidad de bytes incorrecta.",
    "INTERNAL_ERROR": "Falla interna.",
    "POINT_INVALID_ENCODING": "Codificación de punto inválida.",
    "POINT_COORDINATE_OUT_OF_RANGE": "Coordenada mayor o igual que p.",
    "POINT_NOT_ON_CURVE": "El punto no está en la curva.",
    "POINT_NOT_IN_SUBGROUP": "El punto no está en el subgrupo de orden r.",
    "POINT_IS_IDENTITY": "El punto es la identidad.",
    "INVALID_SECRET_KEY": "La clave secreta no cumple 1 ≤ SK < r.",
    "EMPTY_LIST": "La lista no puede estar vacía.",
    "INVALID_DST": "El DST no puede estar vacío.",
    "SEED_TOO_SHORT": "La semilla tiene menos de 32 bytes.",
    "INVALID_PATH": "Ruta de derivación inválida.",
    "KEYSTORE_INVALID": "Archivo de claves inválido.",
    "KEYSTORE_WRONG_PASSWORD": "Contraseña incorrecta.",
    "SSZ_INVALID_BYTES": "Los bytes no corresponden al tipo SSZ.",
    "DEPOSIT_AMOUNT_TOO_LOW": "Monto menor que MIN_DEPOSIT_AMOUNT.",
}


class ErrorApi(Exception):
    """Un error del catálogo. `campo` va a `details.field`; `detalles`, al resto de `details`."""

    def __init__(self, codigo: str, campo: str | None = None, **detalles):
        super().__init__(codigo)
        self.codigo = codigo
        self.detalles = ({"field": campo} if campo is not None else {}) | detalles

    @property
    def status(self) -> int:
        return STATUS[self.codigo]

    def cuerpo(self) -> dict:
        return {"error": {"code": self.codigo, "message": MENSAJES[self.codigo],
                          "details": self.detalles}}
