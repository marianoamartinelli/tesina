"""Modo de corrida de la suite: uso parcial (default) o corrida H8 (``SUITE_MODO=h8``).

Regla (ADR-030): en una corrida H8 **nada se salta**. Lo que no se pudo verificar
es una no conformidad — del SUT si el contrato no permite construir el Dado, o de
la corrida si falta un insumo del evaluador — y la corrida queda inválida si aun
así aparece un ``skip`` en el reporte por AT.

Fuera del modo h8 (smoke, tests parciales de una épica) un insumo ausente sigue
saltando el test con motivo explícito: la suite nunca inventa un veredicto.
"""

import os
from typing import NoReturn

import pytest

VAR_MODO = "SUITE_MODO"
VALOR_H8 = "h8"

# Variables obligatorias de una corrida H8; `conftest.py` se niega a arrancar si falta
# alguna (medido en piloto-02b, INT-05: sin `EXCHANGE_WS_URL` los tests de WebSocket
# saltaban en silencio).
VARIABLES_H8 = (
    "EXCHANGE_API_URL",
    "EXCHANGE_WS_URL",
    "SUITE_CMD_REINICIO_SUT",
    "EVAL_RPC_URL",
    "EVAL_USDC_ADDRESS",
    "EVAL_USDC_DEPLOY_BLOCK",
    "SUITE_RESULTADOS_AT",
)


def es_modo_h8(entorno=os.environ) -> bool:
    return entorno.get(VAR_MODO, "").strip().lower() == VALOR_H8


def variables_h8_faltantes(entorno=os.environ) -> list[str]:
    return [v for v in VARIABLES_H8 if not entorno.get(v, "").strip()]


def no_verificable(motivo: str) -> NoReturn:
    """Insumo del evaluador ausente (SUT, WebSocket, nodo RPC, comando de reinicio…).

    - ``SUITE_MODO=h8``: **falla** el test. `conftest.py` ya verifica las variables antes
      de colectar, así que llegar acá en h8 significa que el insumo está configurado
      pero no responde (p. ej. nodo RPC caído): la corrida no es válida.
    - Sin el modo: salta con el motivo (uso parcial de la suite).
    """
    if es_modo_h8():
        pytest.fail(
            f"{motivo} — SUITE_MODO=h8: un insumo del evaluador que no está disponible "
            "invalida la corrida (ADR-030); no se salta",
            pytrace=False,
        )
    pytest.skip(motivo)
