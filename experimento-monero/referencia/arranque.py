#!/usr/bin/env python3
"""Genera `arranque.json` (contrato de experimento-monero/README.md) desde el RPC
restringido de un monerod.

Uso:
  arranque.py --rpc URL (--atras N | --altura-inicial H) --salida RUTA [--permitir-menos]

- URL: base del RPC restringido, p. ej. http://<IP de la PC>:18089.
- --atras N: altura_inicial = punta − N, con punta = altura del bloque tope
  (`height` de get_info − 1).
- --altura-inicial H: altura_inicial fija; tiene que ser ≤ punta.
- `bloques` son las 4096 alturas anteriores a altura_inicial (H−4096 … H−1), en orden.
  Si H < 4096 no hay 4096 alturas anteriores: sale con error, salvo --permitir-menos, que
  escribe las H alturas 0 … H−1 y avisa por stderr (para pruebas en regtest).

Sólo usa métodos del RPC restringido: get_info, get_block_header_by_height,
get_block_headers_range (de a 1000, el tope del modo restringido). Comprueba que las
alturas sean consecutivas y que cada bloque enlace con el anterior (prev_hash). Escribe
de forma atómica e imprime el SHA-256 del archivo.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpcmonero import ErrorRPC, json_rpc  # noqa: E402

VENTANA = 4096
LOTE = 1000  # RESTRICTED_BLOCK_HEADER_RANGE de monerod

# network_id de cada red, tal cual viaja en el handshake P2P (hex minúsculas). El valor
# de mainnet está verificado leyendo el handshake de un nodo real (hecho H-hs-03 de
# evaluacion/plan/clave.yaml). El RPC restringido no expone el network_id, así que se
# toma de esta tabla; para una red sin valor verificado se aborta en vez de adivinar.
# fakechain (regtest) usa el de mainnet: es el NETWORK_ID compilado en monerod
# (cryptonote_config.h), igual que documenta evaluacion/nodo/monero/comandos.py.
NETWORK_IDS = {"mainnet": "1230f171610441611731008216a1a110",
               "fakechain": "1230f171610441611731008216a1a110"}


class ErrorArranque(RuntimeError):
    pass


def dificultad_acumulada(cab):
    """Entero de la dificultad acumulada; prefiere el campo ancho (128 bits)."""
    ancho = cab.get("wide_cumulative_difficulty")
    if ancho:
        return int(ancho, 16)
    return (cab.get("cumulative_difficulty_top64", 0) << 64) | cab["cumulative_difficulty"]


def cabeceras(rpc, desde, hasta):
    """Cabeceras de las alturas desde..hasta (inclusive), de a LOTE."""
    salida = []
    h = desde
    while h <= hasta:
        fin = min(h + LOTE - 1, hasta)
        r = json_rpc(rpc, "get_block_headers_range", {"start_height": h, "end_height": fin})
        lote = r.get("headers") or []
        if len(lote) != fin - h + 1:
            raise ErrorArranque(f"get_block_headers_range {h}..{fin} devolvió {len(lote)} cabeceras")
        salida.extend(lote)
        h = fin + 1
    return salida


def construir(rpc, atras=None, altura_inicial=None, permitir_menos=False, avisar=print):
    info = json_rpc(rpc, "get_info")
    punta = info["height"] - 1
    if altura_inicial is None:
        altura_inicial = punta - atras
    if altura_inicial < 1:
        raise ErrorArranque(f"altura_inicial = {altura_inicial}: tiene que ser ≥ 1 (punta = {punta})")
    if altura_inicial > punta:
        raise ErrorArranque(f"altura_inicial = {altura_inicial} es mayor que la punta ({punta})")
    desde = altura_inicial - VENTANA
    if desde < 0:
        if not permitir_menos:
            raise ErrorArranque(
                f"altura_inicial = {altura_inicial}: no hay {VENTANA} alturas anteriores "
                f"(faltan {-desde}); generar más bloques o usar --permitir-menos")
        avisar(f"aviso: sólo hay {altura_inicial} alturas anteriores a {altura_inicial}; "
               f"'bloques' tiene {altura_inicial} entradas en vez de {VENTANA}")
        desde = 0
    genesis = json_rpc(rpc, "get_block_header_by_height", {"height": 0})["block_header"]["hash"]
    cabs = cabeceras(rpc, desde, altura_inicial - 1)
    bloques = []
    anterior = None
    for esperado, c in enumerate(cabs, start=desde):
        if c["height"] != esperado:
            raise ErrorArranque(f"altura {c['height']} donde se esperaba {esperado}")
        if anterior is not None and c["prev_hash"] != anterior:
            raise ErrorArranque(f"el bloque {esperado} no enlaza con el anterior (¿reorganización?)")
        anterior = c["hash"]
        bloques.append({
            "altura": c["height"],
            "id": c["hash"],
            "timestamp": c["timestamp"],
            "dificultad_acumulada": str(dificultad_acumulada(c)),
        })
    if bloques and bloques[0]["altura"] == 0 and bloques[0]["id"] != genesis:
        raise ErrorArranque("el bloque 0 del rango no es el génesis")
    # El bloque en altura_inicial tiene que seguir enlazando con el último entregado.
    sig = json_rpc(rpc, "get_block_header_by_height", {"height": altura_inicial})["block_header"]
    if bloques and sig["prev_hash"] != bloques[-1]["id"]:
        raise ErrorArranque("la cadena cambió mientras se leía (reorganización); reintentar")
    red = info.get("nettype")
    network_id = NETWORK_IDS.get(red)
    if network_id is None:
        raise ErrorArranque(
            f"no hay network_id verificado para la red {red!r}; "
            f"la tabla NETWORK_IDS de arranque.py sólo tiene {sorted(NETWORK_IDS)}")
    return {
        "red": red,
        "network_id": network_id,
        "id_genesis": genesis,
        "altura_inicial": altura_inicial,
        "bloques": bloques,
    }


def serializar(arranque):
    """JSON con un bloque por línea; mismo texto para la misma entrada."""
    cab = json.dumps({k: arranque[k] for k in ("red", "network_id", "id_genesis", "altura_inicial")})
    lineas = ",\n".join(json.dumps(b) for b in arranque["bloques"])
    return cab[:-1] + ', "bloques": [\n' + lineas + "\n]}\n"


def escribir(ruta, texto):
    d = os.path.dirname(os.path.abspath(ruta))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".arranque-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        os.replace(tmp, ruta)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return hashlib.sha256(texto.encode()).hexdigest()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rpc", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--atras", type=int)
    g.add_argument("--altura-inicial", type=int)
    p.add_argument("--salida", required=True)
    p.add_argument("--permitir-menos", action="store_true")
    a = p.parse_args(argv)
    if a.atras is not None and a.atras < 0:
        p.error("--atras tiene que ser ≥ 0")
    try:
        arranque = construir(a.rpc, a.atras, a.altura_inicial, a.permitir_menos,
                             avisar=lambda m: print(m, file=sys.stderr))
    except (OSError, ErrorRPC, ErrorArranque) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    sha = escribir(a.salida, serializar(arranque))
    b = arranque["bloques"]
    print(f"red={arranque['red']} altura_inicial={arranque['altura_inicial']} "
          f"bloques={len(b)} ({b[0]['altura'] if b else '-'}..{b[-1]['altura'] if b else '-'})")
    print(f"sha256={sha}  {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
