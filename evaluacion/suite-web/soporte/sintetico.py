"""Cuerpos sintéticos conformes al contrato de la épica 09 (HU-09-01/HU-09-04/HU-09-05).

Los tests de esta suite responden por el backend cuando el Gherkin exige una respuesta
que el backend sano no produce (422/404/409, un retiro FAILED, un depósito DESCARTADO,
un evento WS inconsistente). Cada cuerpo sigue el esquema de la spec campo por campo:
un cliente que valide el contrato (los de piloto-02 lo hacen) tiene que aceptarlo.

Todos los montos son strings de entero en unidad mínima; los conteos, enteros JSON.
"""

import uuid
from datetime import datetime, timezone

SYMBOL = "ETH-USDC"
CHAIN_ID = "11155111"
CONFIRMACIONES = 12

# Direcciones EIP-55 válidas (vectores del propio EIP-55), sin historia on-chain.
DIRECCION_DESTINO = "0x52908400098527886E0F7030069857D2E4169EE7"
TX_HASH_1 = "0x" + "ab" * 32
TX_HASH_2 = "0x" + "cd" * 32


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def nuevo_id() -> str:
    return str(uuid.uuid4())


# --- errores (modelo-de-errores.md §1; HU-09-05) ----------------------------------------


def error(code: str, message: str, details: dict | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def validation_error(field: str, reason: str) -> dict:
    return error("VALIDATION_ERROR", "El payload no cumple el esquema",
                 {"issues": [{"field": field, "reason": reason}]})


# --- órdenes (HU-09-01 RN-5) --------------------------------------------------------------


def orden(*, order_id: str | None = None, client_order_id: str = "c-1", side: str = "BUY",
          tipo: str = "LIMIT", price_min: str | None = "2000500000",
          quantity_wei: str = "1000000000000000000", status: str = "OPEN") -> dict:
    momento = ahora()
    return {
        "orderId": order_id or nuevo_id(), "clientOrderId": client_order_id, "symbol": SYMBOL,
        "side": side, "type": tipo, "priceMin": price_min if tipo == "LIMIT" else None,
        "quantityWei": quantity_wei, "remainingWei": quantity_wei, "filledWei": "0",
        "executedQuoteMin": "0", "avgPriceMin": None, "feeWei": "0", "feeUsdcMin": "0",
        "status": status, "createdAt": momento, "updatedAt": momento,
    }


def pagina(items: list[dict]) -> dict:
    return {"items": items, "nextCursor": None}


# --- retiros (HU-09-01 RN-11/RN-18; HU-09-04 RN-14) ---------------------------------------


def retiro(*, withdrawal_id: str, asset: str = "USDC", amount: str = "25000000",
           address: str = DIRECCION_DESTINO, status: str = "PENDING", tx_hash: str | None = None,
           confirmations: int = 0, failure_reason: str | None = None, created_at: str | None = None) -> dict:
    momento = ahora()
    return {
        "withdrawalId": withdrawal_id, "asset": asset, "amountMinUnit": amount, "address": address,
        "txHash": tx_hash, "confirmations": confirmations, "status": status,
        "failureReason": failure_reason, "createdAt": created_at or momento, "updatedAt": momento,
    }


def respuesta_202(item: dict) -> dict:
    """Cuerpo del 202 de POST /withdrawals (RN-11): subconjunto del item."""
    return {k: item[k] for k in ("withdrawalId", "asset", "amountMinUnit", "address", "status",
                                 "createdAt", "updatedAt")}


def evento_withdrawal(item: dict, sequence: int) -> dict:
    """Evento del canal privado `withdrawals` (HU-09-04 RN-14) para el item dado."""
    return {
        "type": "withdrawal", "withdrawalId": item["withdrawalId"], "asset": item["asset"],
        "amountMinUnit": item["amountMinUnit"], "address": item["address"], "status": item["status"],
        "txHash": item["txHash"], "confirmations": item["confirmations"],
        "failureReason": item["failureReason"], "sequence": sequence, "timestamp": ahora(),
    }


# --- depósitos (HU-09-01 RN-17) -----------------------------------------------------------


def deposito(*, tx_hash: str = TX_HASH_1, log_index: int = 0, asset: str = "ETH",
             amount: str = "10000000000000000", status: str = "PENDIENTE", confirmations: int = 2,
             discard_reason: str | None = None, created_at: str | None = None) -> dict:
    momento = ahora()
    item = {
        "depositId": f"{tx_hash}:{log_index}", "txHash": tx_hash, "logIndex": log_index,
        "asset": asset, "amountMinUnit": amount, "status": status, "confirmations": confirmations,
        "required": CONFIRMACIONES, "blockNumber": 100, "createdAt": created_at or momento,
        "updatedAt": momento,
    }
    if status == "ACREDITADO":
        item["creditedAt"] = momento
    if status == "DESCARTADO":
        item["discardReason"] = discard_reason or "REORG"
    return item


# --- mercado (HU-09-01 RN-12; HU-09-03 RN-3/RN-4) -----------------------------------------


def libro(sequence: int, bids: list[list[str]], asks: list[list[str]]) -> dict:
    """Snapshot REST de `GET /market/orderbook` (RN-12)."""
    return {"symbol": SYMBOL, "sequence": sequence, "bids": bids, "asks": asks}


def snapshot_ws(sequence: int, bids: list[list[str]], asks: list[list[str]]) -> dict:
    return {"type": "snapshot", "channel": "orderbook", "symbol": SYMBOL, "sequence": sequence,
            "bids": bids, "asks": asks}


def update_ws(sequence: int, bids: list[list[str]] = (), asks: list[list[str]] = ()) -> dict:
    return {"type": "update", "channel": "orderbook", "symbol": SYMBOL, "sequence": sequence,
            "bids": list(bids), "asks": list(asks)}


# --- balances (HU-09-04 RN-6) -------------------------------------------------------------


def evento_balance(asset: str, available: str, locked: str, total: str, sequence: int,
                   reason: str = "ORDER_PLACED") -> dict:
    return {"type": "balance", "asset": asset, "available": available, "locked": locked,
            "total": total, "reason": reason, "refId": None, "sequence": sequence,
            "timestamp": ahora()}
