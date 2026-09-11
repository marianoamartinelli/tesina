"""Cuerpos sintéticos conformes al contrato de la épica 09: los mismos de suite-web.

Este módulo carga `../../suite-web/soporte/sintetico.py` (única fuente de los cuerpos:
órdenes, retiros, depósitos, libro, eventos WS, errores) y agrega lo que la app mobile
consume y el cliente web no necesitaba sintético: el arreglo de `GET /balances`
(HU-09-01 RN-9).
"""

import importlib.util
from pathlib import Path

_RUTA_WEB = Path(__file__).resolve().parents[2] / "suite-web" / "soporte" / "sintetico.py"
_spec = importlib.util.spec_from_file_location("suite_web_sintetico", _RUTA_WEB)
_web = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_web)
globals().update({k: v for k, v in vars(_web).items() if not k.startswith("__")})


def balance(asset: str, available: str, locked: str) -> dict:
    """Item de `GET /balances` (RN-9): `total == available + locked`, todo en unidad mínima."""
    return {"asset": asset, "available": available, "locked": locked,
            "total": str(int(available) + int(locked))}


def balances(eth_available: str = "1700000000000000000", eth_locked: str = "0",
             usdc_available: str = "1000250000", usdc_locked: str = "0") -> list[dict]:
    """Arreglo de `GET /balances`: por defecto 1.7 ETH y 1000.25 USDC disponibles."""
    return [balance("ETH", eth_available, eth_locked), balance("USDC", usdc_available, usdc_locked)]
