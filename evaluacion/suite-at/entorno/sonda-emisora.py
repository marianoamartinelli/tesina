#!/usr/bin/env python3
"""Sonda de la dirección emisora (hot wallet) de un SUT levantado — H3-04 / H4-06.

La spec no publica la emisora por API y ningún SUT está obligado a imprimirla. Esta
sonda la descubre black-box, con el mismo camino que usa la suite
(`tests/comunes_ep08.descubrir_emisora`): registra una cuenta de sonda, deposita
0,003 ETH a su dirección de depósito (12 confirmaciones minadas), pide un retiro de
0,001 ETH y mira qué pasó con él:

- **BROADCAST / CONFIRMED**: la emisora es el `from` de la transacción real. Si coincide
  con la dirección de depósito de la cuenta, el SUT firma desde la dirección del
  usuario y **no hay hot wallet que fondear** (H4-06, SUT de piloto-02b).
- **FAILED** (p. ej. `BROADCAST_FAILED` por falta de gas: SUT de piloto-01, H3-04): la
  emisora no salió a la cadena; hay que leerla de la persistencia del SUT con
  `docker exec` y el driver del propio SUT (README de este directorio, §"Leer la base").

Deja en el estado del SUT una cuenta `sonda-emisora-*`, un depósito y un retiro. Se
corre **antes** de la suite, y la suite se corre después contra ese mismo estado
(piloto-01 y piloto-02 lo hicieron así).

Uso:
    sonda-emisora.py [--api-url http://127.0.0.1:3303] [--rpc-url http://127.0.0.1:8547]

Toma `EXCHANGE_API_URL` y `EVAL_RPC_URL` del entorno si no se pasan. Salida: la
dirección emisora en la última línea (`EMISORA=0x…`), `SIN_HOT_WALLET` o
`LEER_DE_LA_PERSISTENCIA`; código de salida 0 en los tres casos, 2 si el SUT no
completó el flujo (registro, depósito o solicitud) y 3 si el retiro no llegó a un
estado terminal a tiempo.
"""

import argparse
import os
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from helpers.api import ClienteApi  # noqa: E402
from helpers.cuentas import crear_usuario  # noqa: E402
from helpers.onchain import ClienteRpc  # noqa: E402

DEPOSITO_WEI = 3 * 10**15          # 0,003 ETH: cubre mínimo de retiro + fee_red (0,00142)
RETIRO_WEI = 10**15                # 0,001 ETH = MIN_WITHDRAWAL_ETH (HU-08-01 RN-7)
DESTINO = "0x1111111111111111111111111111111111111111"
TIMEOUT_ACREDITACION = 120         # s hasta que el depósito quede disponible
TIMEOUT_RETIRO = 90                # s hasta un estado terminal o BROADCAST del retiro
ESTADOS_FIN = ("BROADCAST", "CONFIRMED", "FAILED")


def disponible_eth(usuario) -> int:
    resp = usuario.api.get("/balances")
    if resp.status_code != 200:
        return -1
    cuerpo = resp.json()
    filas = cuerpo if isinstance(cuerpo, list) else cuerpo.get("balances", cuerpo.get("items", []))
    for fila in filas:
        if fila.get("asset") == "ETH":
            return int(fila.get("available", "0"))
    return 0


def esperar(condicion, timeout: float, intervalo: float = 1.0):
    limite = time.monotonic() + timeout
    while True:
        valor = condicion()
        if valor:
            return valor
        if time.monotonic() > limite:
            return None
        time.sleep(intervalo)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api-url", default=os.environ.get("EXCHANGE_API_URL"),
                        help="URL raíz del SUT, sin /api/v1 (default: EXCHANGE_API_URL)")
    parser.add_argument("--rpc-url", default=os.environ.get("EVAL_RPC_URL"),
                        help="nodo anvil de la celda (default: EVAL_RPC_URL)")
    args = parser.parse_args()
    if not args.api_url:
        parser.error("falta --api-url o EXCHANGE_API_URL")

    rpc = ClienteRpc(url=args.rpc_url)
    if not rpc.disponible():
        print(f"ERROR: nodo no disponible o chainId ≠ 11155111 en {rpc.url}", file=sys.stderr)
        return 2

    api = ClienteApi(base_url=args.api_url.rstrip("/"))
    try:
        usuario = crear_usuario(api, prefijo="sonda-emisora")
    except AssertionError as exc:
        print(f"ERROR: registro/login de la cuenta de sonda falló: {exc}", file=sys.stderr)
        return 2
    print(f"cuenta de sonda: {usuario.email}")

    resp = usuario.api.get("/deposit-address", params={"asset": "ETH"})
    if resp.status_code != 200:
        print(f"ERROR: GET /deposit-address → {resp.status_code} {resp.text[:200]}", file=sys.stderr)
        return 2
    deposito = resp.json()["address"]
    print(f"dirección de depósito: {deposito}")

    tx_dep = rpc.depositar_eth(deposito, DEPOSITO_WEI, confirmar=True)
    print(f"depósito de {DEPOSITO_WEI} wei enviado ({tx_dep}), 12 bloques minados")
    if esperar(lambda: disponible_eth(usuario) >= DEPOSITO_WEI, TIMEOUT_ACREDITACION) is None:
        print(f"ERROR: el depósito no se acreditó en {TIMEOUT_ACREDITACION} s "
              f"(disponible={disponible_eth(usuario)})", file=sys.stderr)
        return 2
    print("depósito acreditado")

    resp = usuario.api.post("/withdrawals", json={"asset": "ETH", "amountMinUnit": str(RETIRO_WEI),
                                                   "address": DESTINO})
    if resp.status_code != 202:
        print(f"ERROR: POST /withdrawals → {resp.status_code} {resp.text[:200]}", file=sys.stderr)
        return 2
    wid = resp.json()["withdrawalId"]
    print(f"retiro {wid} solicitado ({RETIRO_WEI} wei)")

    def estado_terminal():
        r = usuario.api.get(f"/withdrawals/{wid}")
        if r.status_code != 200:
            return None
        retiro = r.json()
        return retiro if retiro.get("status") in ESTADOS_FIN else None

    retiro = esperar(estado_terminal, TIMEOUT_RETIRO)
    if retiro is None:
        print(f"ERROR: el retiro no llegó a {ESTADOS_FIN} en {TIMEOUT_RETIRO} s", file=sys.stderr)
        return 3
    print(f"retiro: status={retiro['status']} failureReason={retiro.get('failureReason')} "
          f"txHash={retiro.get('txHash')}")

    if retiro["status"] == "FAILED":
        print("El retiro no salió a la cadena: la emisora hay que leerla de la persistencia del SUT\n"
              "  docker exec sut-<celda> …   (driver del propio SUT; README §\"Leer la base\")\n"
              "  buscar la fila del retiro", wid, "y su columna de dirección emisora (from/sender).")
        print("LEER_DE_LA_PERSISTENCIA")
        return 0

    tx = esperar(lambda: rpc.transaccion(retiro["txHash"]), 30)
    if tx is None:
        print(f"ERROR: la tx {retiro['txHash']} no existe en el nodo", file=sys.stderr)
        return 3
    emisora = tx["from"]
    if emisora.lower() == deposito.lower():
        print(f"El SUT firmó desde la dirección de depósito del usuario ({emisora}): "
              "no hay hot wallet que fondear (H4-06). El gas de cada retiro sale del ETH "
              "de la dirección de depósito de ese usuario.")
        print("SIN_HOT_WALLET")
        return 0
    print(f"fondear con: python {AQUI / 'fondear.py'} {emisora} --eth 100 --usdc 1000000")
    print(f"EMISORA={emisora}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
