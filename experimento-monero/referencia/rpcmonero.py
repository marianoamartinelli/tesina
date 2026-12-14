#!/usr/bin/env python3
"""Cliente mínimo del RPC de monerod (sólo biblioteca estándar) y comandos de consola.

Uso:
  rpcmonero.py estado  --rpc URL            altura vs. objetivo de sincronización
  rpcmonero.py generar N --rpc URL [--direccion DIR]
                                            genera N bloques (sólo regtest, RPC completo)

URL es la base del RPC, p. ej. http://127.0.0.1:18089 (restringido) o
http://127.0.0.1:18081 (completo).
"""
import argparse
import json
import sys
import urllib.request

# Dirección de la red principal que usa `generar` por defecto: la del fondo general de
# Monero, publicada en https://www.getmonero.org/get-started/contributing/ (consultada el
# 2026-12-01). En regtest las recompensas son de una cadena local que no existe fuera del
# contenedor.
DIRECCION_REGTEST = (
    "44AFFq5kSiGBoZ4NMDwYtN18obc8AemS33DBLWs3H7otXft3XjrpDtQGv7SqSsaBYBb98uNbr2VBBEt7f2wfn3RVGQBEP3A"
)


class ErrorRPC(RuntimeError):
    pass


def _post(url, cuerpo, timeout):
    datos = json.dumps(cuerpo).encode()
    pedido = urllib.request.Request(url, data=datos, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=timeout) as resp:
        return json.loads(resp.read())


def json_rpc(rpc, metodo, params=None, timeout=60):
    """Llama a un método de /json_rpc y devuelve `result`; error del nodo ⇒ ErrorRPC."""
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


def otro(rpc, ruta, cuerpo=None, timeout=60):
    """Llama a un endpoint fuera de /json_rpc (p. ej. /get_info)."""
    resp = _post(rpc.rstrip("/") + "/" + ruta.lstrip("/"), cuerpo or {}, timeout)
    if resp.get("status") not in (None, "OK"):
        raise ErrorRPC(f"{ruta}: status {resp.get('status')!r}")
    return resp


def estado(rpc):
    i = json_rpc(rpc, "get_info")
    altura = i["height"]
    objetivo = max(i.get("target_height") or 0, altura)
    return {
        "red": i.get("nettype"),
        "altura": altura,
        "objetivo": objetivo,
        "porcentaje": round(100 * altura / objetivo, 2) if objetivo else None,
        "sincronizado": bool(i.get("synchronized")),
        "salientes": i.get("outgoing_connections_count"),
        "entrantes": i.get("incoming_connections_count"),
        "id_tope": i.get("top_block_hash"),
        "bd_bytes": i.get("database_size"),
        "podada": i.get("pruning_seed", 0) != 0 if "pruning_seed" in i else None,
        "version": i.get("version"),
    }


def generar(rpc, n, direccion=DIRECCION_REGTEST):
    r = json_rpc(rpc, "generateblocks", {"amount_of_blocks": n, "wallet_address": direccion}, timeout=600)
    return {"altura": r.get("height"), "bloques": len(r.get("blocks") or [])}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", required=True)
    e = sub.add_parser("estado")
    e.add_argument("--rpc", required=True)
    g = sub.add_parser("generar")
    g.add_argument("n", type=int)
    g.add_argument("--rpc", required=True)
    g.add_argument("--direccion", default=DIRECCION_REGTEST)
    a = p.parse_args(argv)
    try:
        if a.comando == "estado":
            print(json.dumps(estado(a.rpc), ensure_ascii=False))
        else:
            if a.n < 1:
                p.error("N tiene que ser ≥ 1")
            print(json.dumps(generar(a.rpc, a.n, a.direccion), ensure_ascii=False))
    except (OSError, ErrorRPC) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
