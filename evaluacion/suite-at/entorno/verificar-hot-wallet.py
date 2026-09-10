#!/usr/bin/env python3
"""Precondición dura de una corrida H8 (ADR-029 D6): la hot wallet del SUT está
publicada y fondeada ANTES de correr la suite.

1. Lee `GET /api/v1/hot-wallet` del SUT (HU-06-05 RN-4) y valida el esquema:
   `address` con checksum EIP-55, `derivationPath = "m/44'/60'/0'/1/0"`,
   `chainId = "11155111"` (string).
2. Consulta en el anvil de la celda `eth_getBalance` y `balanceOf` del USDC-mock
   sobre esa dirección y exige `≥ --min-eth` ETH y `≥ --min-usdc` USDC (por defecto
   100 ETH y 1 000 000 USDC = 10¹² USDC-min, lo que deja `fondear.py … --eth 100
   --usdc 1000000`; en piloto-02a la suite confirmó 41 retiros ETH de ≤ 1 ETH y pidió
   20 retiros USDC de ≤ 25 USDC).

Salida: en stdout una sola línea `HOT_WALLET=0x… ETH_WEI=… USDC_MIN=…` (la copia
`correr-suite.sh` al encabezado de `suite.out`; los mismos valores van al manifest
§6 `evaluador.hot_wallet`). Exit 0 si se cumple todo; 1 si el endpoint no responde
o su esquema no es el de RN-4; 2 si algún saldo es insuficiente (el mensaje dice
qué falta y el comando de fondeo).

Uso:
    verificar-hot-wallet.py [--api-url http://127.0.0.1:3303] [--rpc-url …]
                            [--min-eth 100] [--min-usdc 1000000]

Toma `EXCHANGE_API_URL`, `EVAL_RPC_URL` y `EVAL_USDC_ADDRESS` del entorno si no se
pasan. Sin dependencias fuera de las de la suite (httpx vía helpers/api.py).
"""

import argparse
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from helpers.api import ClienteApi  # noqa: E402
from helpers.eip55 import a_checksum, es_direccion_valida  # noqa: E402
from helpers.montos import CHAIN_ID, USDCMIN_POR_USDC, WEI_POR_ETH  # noqa: E402
from helpers.onchain import ClienteRpc  # noqa: E402

DERIVATION_PATH = "m/44'/60'/0'/1/0"   # HU-06-05 RN-1
MIN_ETH_DEFECTO = 100
MIN_USDC_DEFECTO = 1_000_000


def leer_hot_wallet(api_url: str) -> dict:
    """GET /api/v1/hot-wallet validado según HU-06-05 RN-4; SystemExit(1) si no cumple."""
    api = ClienteApi(base_url=api_url.rstrip("/"))
    try:
        resp = api.get("/hot-wallet")
    except Exception as exc:  # conexión rechazada, timeout
        raise SystemExit(f"ERROR: GET {api_url}/api/v1/hot-wallet no responde: {exc}")
    finally:
        api.cerrar()
    if resp.status_code != 200:
        raise SystemExit(
            f"ERROR: GET /api/v1/hot-wallet → {resp.status_code} {resp.text[:200]!r}; "
            "el SUT no publica la hot wallet (HU-06-05 RN-4). No se puede fondear ni "
            "correr la suite."
        )
    try:
        cuerpo = resp.json()
    except ValueError:
        raise SystemExit(f"ERROR: GET /api/v1/hot-wallet no devolvió JSON: {resp.text[:200]!r}")
    if not isinstance(cuerpo, dict):
        raise SystemExit(f"ERROR: GET /api/v1/hot-wallet no devolvió un objeto: {cuerpo!r}")
    faltan = [c for c in ("address", "derivationPath", "chainId") if c not in cuerpo]
    if faltan:
        raise SystemExit(f"ERROR: GET /api/v1/hot-wallet sin los campos {faltan}: {cuerpo!r}")
    if not es_direccion_valida(cuerpo["address"]):
        raise SystemExit(
            f"ERROR: address {cuerpo['address']!r} sin checksum EIP-55 válido "
            f"(esperado {a_checksum(cuerpo['address']) if isinstance(cuerpo['address'], str) and len(cuerpo['address']) == 42 else '0x + 40 hex'})"
        )
    if cuerpo["derivationPath"] != DERIVATION_PATH:
        raise SystemExit(
            f"ERROR: derivationPath {cuerpo['derivationPath']!r} ≠ {DERIVATION_PATH!r} (HU-06-05 RN-1)"
        )
    if cuerpo["chainId"] != str(CHAIN_ID):
        raise SystemExit(
            f"ERROR: chainId {cuerpo['chainId']!r} ≠ {str(CHAIN_ID)!r} como string (HU-06-05 RN-4)"
        )
    return cuerpo


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--api-url", default=os.environ.get("EXCHANGE_API_URL"),
                        help="URL raíz del SUT, sin /api/v1 (default: EXCHANGE_API_URL)")
    parser.add_argument("--rpc-url", default=os.environ.get("EVAL_RPC_URL"),
                        help="nodo anvil de la celda (default: EVAL_RPC_URL)")
    parser.add_argument("--usdc-address", default=os.environ.get("EVAL_USDC_ADDRESS"),
                        help="contrato USDC-mock de la celda (default: EVAL_USDC_ADDRESS)")
    parser.add_argument("--min-eth", type=int, default=MIN_ETH_DEFECTO,
                        help=f"ETH enteros mínimos en la hot wallet (default {MIN_ETH_DEFECTO})")
    parser.add_argument("--min-usdc", type=int, default=MIN_USDC_DEFECTO,
                        help=f"USDC enteros mínimos en la hot wallet (default {MIN_USDC_DEFECTO})")
    args = parser.parse_args()
    if not args.api_url:
        parser.error("falta --api-url o EXCHANGE_API_URL")
    if not args.usdc_address:
        parser.error("falta --usdc-address o EVAL_USDC_ADDRESS")

    rpc = ClienteRpc(url=args.rpc_url, usdc=args.usdc_address)
    if not rpc.disponible():
        print(f"ERROR: nodo no disponible o chainId ≠ 11155111 en {rpc.url}", file=sys.stderr)
        return 1

    try:
        cuerpo = leer_hot_wallet(args.api_url)
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 1
    direccion = cuerpo["address"]

    eth_wei = rpc.balance_eth(direccion)
    usdc_min = rpc.balance_usdc(direccion)
    min_wei = args.min_eth * WEI_POR_ETH
    min_usdcmin = args.min_usdc * USDCMIN_POR_USDC
    print(f"HOT_WALLET={direccion} ETH_WEI={eth_wei} USDC_MIN={usdc_min}")

    faltantes = []
    if eth_wei < min_wei:
        faltantes.append(f"ETH: {eth_wei} wei < {min_wei} wei ({args.min_eth} ETH)")
    if usdc_min < min_usdcmin:
        faltantes.append(f"USDC: {usdc_min} USDC-min < {min_usdcmin} USDC-min ({args.min_usdc} USDC)")
    if faltantes:
        print("ERROR: la hot wallet no tiene el fondeo mínimo para la suite (ADR-029 D6):",
              file=sys.stderr)
        for f in faltantes:
            print(f"  - {f}", file=sys.stderr)
        print(f"  fondear con: python {AQUI / 'fondear.py'} {direccion} "
              f"--eth {args.min_eth} --usdc {args.min_usdc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
