"""Cliente mínimo del RPC JSON de monerod (biblioteca estándar)."""

from __future__ import annotations

import json
import urllib.request

from . import bloque


class ErrorRPC(RuntimeError):
    pass


def _post(url: str, cuerpo: dict, timeout: float) -> dict:
    pedido = urllib.request.Request(url, data=json.dumps(cuerpo).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        return json.loads(r.read())


def json_rpc(rpc: str, metodo: str, params: dict | None = None, timeout: float = 60) -> dict:
    cuerpo = {"jsonrpc": "2.0", "id": "0", "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    resp = _post(rpc.rstrip("/") + "/json_rpc", cuerpo, timeout)
    if "error" in resp:
        raise ErrorRPC(f"{metodo}: {resp['error']}")
    resultado = resp.get("result", {})
    if resultado.get("status") not in (None, "OK"):
        raise ErrorRPC(f"{metodo}: status {resultado.get('status')!r}")
    return resultado


def otro(rpc: str, ruta: str, cuerpo: dict | None = None, timeout: float = 60) -> dict:
    resp = _post(rpc.rstrip("/") + "/" + ruta.lstrip("/"), cuerpo or {}, timeout)
    if resp.get("status") not in (None, "OK"):
        raise ErrorRPC(f"{ruta}: status {resp.get('status')!r}")
    return resp


def punta(rpc: str) -> tuple[dict, bytes]:
    """(encabezado de la punta, blob de la punta) vía get_last_block_header + get_block."""
    encabezado = json_rpc(rpc, "get_last_block_header")["block_header"]
    bloque = json_rpc(rpc, "get_block", {"hash": encabezado["hash"]})
    if bloque["block_header"]["hash"] != encabezado["hash"]:
        raise ErrorRPC("la punta cambió entre get_last_block_header y get_block")
    return encabezado, bytes.fromhex(bloque["blob"])


# Dirección de la red principal para get_block_template: la del fondo general de Monero
# (la misma que usa referencia/rpcmonero.py). regtest también la acepta. El monto de la
# recompensa no depende de la dirección.
DIRECCION = ("44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7"
             "f2wfn3RVGQBEP3A")

_MONEY_SUPPLY = 2**64 - 1
_SUBSIDIO_FINAL_POR_MINUTO = 300_000_000_000


def recompensa_base(ya_generadas: int, version: int) -> int:
    """`get_block_reward` de monero para un bloque que no supera la mediana de peso (un
    bloque sin txs nunca la supera): (MONEY_SUPPLY − generadas) >> (20 − (minutos − 1)),
    con piso en la emisión de cola (0,3 XMR por minuto de objetivo)."""
    minutos = 1 if version < 2 else 2
    base = (_MONEY_SUPPLY - ya_generadas) >> (20 - (minutos - 1))
    return max(base, _SUBSIDIO_FINAL_POR_MINUTO * minutos)


def monto_sin_txs(rpc: str, id_punta: str) -> tuple[int, str]:
    """Recompensa exacta de un bloque sin txs sobre `id_punta`: (monto, origen).

    - `plantilla`: el monto de la tx de minado de `get_block_template`, si la plantilla
      no trae txs (si las trae, ese monto incluye sus fees);
    - `miner_data`: si no, `recompensa_base` con `already_generated_coins` de
      `get_miner_data`.

    Las dos tienen que ser sobre la misma punta; si no, ErrorRPC. Las dos están en el
    RPC restringido de v0.18.5.4."""
    t = json_rpc(rpc, "get_block_template", {"wallet_address": DIRECCION, "reserve_size": 8})
    if t.get("prev_hash") != id_punta:
        raise ErrorRPC("la plantilla no es sobre la punta pedida")
    b = bloque.parsear(bytes.fromhex(t["blocktemplate_blob"]))
    if not b.tx_hashes:
        return sum(s.monto for s in b.tx_minado.salidas), "plantilla"
    m = json_rpc(rpc, "get_miner_data")
    if m.get("prev_id") != id_punta:
        raise ErrorRPC("get_miner_data no es sobre la punta pedida")
    return recompensa_base(int(m["already_generated_coins"]), int(m["major_version"])), "miner_data"
