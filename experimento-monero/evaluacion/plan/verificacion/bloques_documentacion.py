#!/usr/bin/env python3
"""Id de los dos bloques de la red principal que trae como ejemplo la documentación del
RPC (corpus/documentos/monerodocs-monerod-rpc.md, `get_block`): uno sin transacciones
(2751506) y uno con 2 (2751210, árbol de Merkle de 3 hojas). Compara el id y el hash de
la tx de minado calculados por bloque.py con los que publica la documentación, y prueba
un árbol de Merkle alternativo (hojas encadenadas de izquierda a derecha).

    bloques_documentacion.py SALIDA.json
"""

from __future__ import annotations

import json
import re
import sys

from comun import AQUI, bloque

DOC = AQUI.parents[2] / "corpus" / "documentos" / "monerodocs-monerod-rpc.md"


def ejemplos(texto: str) -> list[dict]:
    salida = []
    for m in re.finditer(r'"blob": "([0-9a-f]+)"', texto):
        resto = texto[m.end():m.end() + 3000]
        salida.append({
            "blob": m.group(1),
            "hash": re.search(r'"hash": "([0-9a-f]{64})"', resto).group(1),
            "height": int(re.search(r'"height": (\d+)', resto).group(1)),
            "miner_tx_hash": re.search(r'"miner_tx_hash": "([0-9a-f]{64})"', resto).group(1),
        })
    return salida


def main() -> int:
    filas = []
    for e in ejemplos(DOC.read_text(encoding="utf-8")):
        b = bloque.parsear(bytes.fromhex(e["blob"]))
        hojas = [b.tx_minado.hash()] + b.tx_hashes
        encadenado = hojas[0]
        for h in hojas[1:]:
            encadenado = bloque.keccak(encadenado + h)
        hb_alt = b.encabezado() + encadenado + bloque.codificar_varint(len(hojas))
        filas.append({
            "altura_doc": e["height"], "altura_txin_gen": b.altura, "txs": len(b.tx_hashes),
            "major_minor": [b.major, b.minor],
            "hash_tx_minado_coincide": b.tx_minado.hash().hex() == e["miner_tx_hash"],
            "id_doc": e["hash"], "id_calculado": b.id().hex(), "coincide": b.id().hex() == e["hash"],
            "id_con_merkle_encadenado_coincide": bloque.keccak(
                bloque.codificar_varint(len(hb_alt)) + hb_alt).hex() == e["hash"],
        })
    with open(sys.argv[1], "w") as f:
        json.dump({"fuente": str(DOC.relative_to(AQUI.parents[2])), "bloques": filas}, f, indent=1)
        f.write("\n")
    return 0 if filas and all(x["coincide"] for x in filas) else 1


if __name__ == "__main__":
    sys.exit(main())
