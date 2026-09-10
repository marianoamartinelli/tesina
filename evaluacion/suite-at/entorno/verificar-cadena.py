#!/usr/bin/env python3
"""Precondición dura de una corrida H8: la cadena local de la celda está ARRIBA.

Verifica, con reintentos durante hasta `--timeout` segundos:

1. el contenedor del anvil está `running` (`docker inspect`; se omite sin
   `--celda`/`--contenedor`) — si no lo está, falla sin esperar: no va a levantarse solo;
2. `eth_chainId` responde y es `--chain-id` (11155111: `levantar-cadena.sh` y
   `docker-compose.yml` arrancan anvil con `--chain-id 11155111`); otro chainId falla
   sin reintentar: es otra cadena, no una que todavía no arrancó;
3. `eth_blockNumber` responde (con automine el bloque sólo avanza con transacciones,
   así que se exige respuesta, no avance) y, con `--usdc-address`, el USDC-mock tiene
   código en esa dirección: un anvil reiniciado vuelve al bloque 0 y pierde el mock
   (H4-08 de piloto-02a), aunque responda como si nada.

Salida: en stdout una sola línea `CADENA=<url> CHAIN_ID=… BLOQUE=… CONTENEDOR=…`
(`correr-suite.sh` la copia al encabezado de `suite.out` antes de pytest y la vuelve a
pedir al terminar). Exit 0 si se cumple todo; 1 si no, con el motivo y el comando para
levantar la cadena en stderr.

Uso:
    verificar-cadena.py [--rpc-url …] [--celda <celda> | --contenedor <nombre>]
                        [--chain-id 11155111] [--usdc-address 0x…] [--timeout 60]

Toma `EVAL_RPC_URL` y `EVAL_USDC_ADDRESS` del entorno si no se pasan.
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from helpers.onchain import CHAIN_ID_SEPOLIA, CadenaCaida, ClienteRpc  # noqa: E402

TIMEOUT_DEFECTO = 60
INTERVALO = 1.0


def estado_contenedor(nombre: str) -> str:
    """`running`, `exited`, …, `inexistente` o `sin-docker`."""
    try:
        proc = subprocess.run(
            ["docker", "inspect", "-f", "{{.State.Status}}", nombre],
            capture_output=True, text=True, timeout=15,
        )
    except FileNotFoundError:
        return "sin-docker"
    except subprocess.TimeoutExpired:
        return "docker-no-responde"
    if proc.returncode != 0:
        return "inexistente"
    return proc.stdout.strip() or "desconocido"


def consultar(rpc: ClienteRpc, chain_id_esperado: int, usdc: str | None) -> tuple[int, int]:
    """(chainId, bloque). Lanza CadenaCaida por transporte; ValueError si algo no cuadra."""
    chain_id = rpc.chain_id()
    if chain_id != chain_id_esperado:
        raise ValueError(
            f"chainId {chain_id} ≠ {chain_id_esperado} en {rpc.url}: no es la cadena "
            "del entorno"
        )
    bloque = rpc.numero_de_bloque()
    if usdc:
        codigo = rpc.llamar("eth_getCode", [usdc, "latest"])
        if codigo in ("0x", "", None):
            raise ValueError(
                f"sin código en {usdc} (USDC-mock) con bloque {bloque}: la cadena fue "
                "reiniciada o no es la de la celda; hay que destruirla y levantarla de nuevo"
            )
    return chain_id, bloque


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--rpc-url", default=os.environ.get("EVAL_RPC_URL"),
                        help="nodo anvil de la celda (default: EVAL_RPC_URL)")
    parser.add_argument("--celda", help="celda: exige el contenedor anvil-<celda> corriendo")
    parser.add_argument("--contenedor", help="nombre del contenedor del anvil (en vez de --celda)")
    parser.add_argument("--chain-id", type=int, default=CHAIN_ID_SEPOLIA,
                        help=f"chainId esperado (default {CHAIN_ID_SEPOLIA})")
    parser.add_argument("--usdc-address", default=os.environ.get("EVAL_USDC_ADDRESS"),
                        help="exige código del USDC-mock en esa dirección (default: EVAL_USDC_ADDRESS)")
    parser.add_argument("--sin-usdc", action="store_true",
                        help="no verificar el código del USDC-mock")
    parser.add_argument("--timeout", type=float, default=TIMEOUT_DEFECTO,
                        help=f"segundos de reintentos (default {TIMEOUT_DEFECTO})")
    args = parser.parse_args()
    if not args.rpc_url:
        parser.error("falta --rpc-url o EVAL_RPC_URL")

    contenedor = args.contenedor or (f"anvil-{args.celda}" if args.celda else None)
    celda = args.celda or "<celda>"
    como_levantar = (
        f"levantar la cadena con: {AQUI / 'levantar-cadena.sh'} {celda} <puerto> "
        "(si el contenedor existe pero está parado o la cadena se reinició: primero "
        f"--destruir; lo ya evaluado sobre ella no vale) y relanzar la suite"
    )

    if contenedor:
        estado = estado_contenedor(contenedor)
        if estado != "running":
            print(f"ERROR: el contenedor {contenedor} no está corriendo (estado: {estado})",
                  file=sys.stderr)
            print(f"  {como_levantar}", file=sys.stderr)
            return 1

    rpc = ClienteRpc(url=args.rpc_url)
    usdc = None if args.sin_usdc else args.usdc_address
    fin = time.monotonic() + args.timeout
    ultimo = ""
    while True:
        try:
            chain_id, bloque = consultar(rpc, args.chain_id, usdc)
            break
        except CadenaCaida as exc:
            ultimo = str(exc)
        except ValueError as exc:  # chainId ajeno o mock ausente: esperar no lo arregla
            print(f"ERROR: {exc}", file=sys.stderr)
            print(f"  {como_levantar}", file=sys.stderr)
            return 1
        except Exception as exc:  # respuesta que no es JSON-RPC: sigue intentando
            ultimo = f"{type(exc).__name__}: {exc}"
        if time.monotonic() >= fin:
            print(f"ERROR: la cadena local no responde en {rpc.url} tras {args.timeout:g} s "
                  f"({ultimo})", file=sys.stderr)
            print(f"  {como_levantar}", file=sys.stderr)
            return 1
        time.sleep(INTERVALO)

    print(f"CADENA={rpc.url} CHAIN_ID={chain_id} BLOQUE={bloque} "
          f"CONTENEDOR={contenedor + ':running' if contenedor else '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
