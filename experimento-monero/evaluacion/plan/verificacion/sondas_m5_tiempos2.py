#!/usr/bin/env python3
"""Segunda ronda de tiempos M5: corte de una conexión muda (S4-03/S4-05).

La primera ronda observó que una conexión que no habla NO se cortó en 25 s
(S4-03 afirmaba 10 s). Esta sonda espera hasta 320 s para medir el corte real
y confirmar (o no) el DEFAULT_TIMEOUT_MS_REMOTE = 300 000 ms.

    docker run --rm --name evalplan-m5-sonda-t2 --network evalplan-m5-net \
      -v <EVAL>:/ev:ro -v <plan>/resultados/evidencia-regtest:/salida \
      -e EVAL_NODO=/ev/nodo -w /ev/plan/verificacion --entrypoint python3 \
      tesina/monero-nodo:nodo-01 sondas_m5_tiempos2.py --salida /salida
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from sondas_m5_levin import FIRMA, Sonda, resumen_marco  # noqa: E402


async def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    res: dict = {"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    s = await Sonda.abrir()
    t0 = time.monotonic()
    while time.monotonic() - t0 < 320 and s.cerrada_en is None:
        await asyncio.sleep(2)
    # cerrada_en ya es relativo a t0 (lo fija _leer con self.t()): no restar t0
    res["muda_320s"] = {
        "corte_en_s": s.cerrada_en,
        "recibidos": [resumen_marco(b) for _, b in s.recibidos],
        "esperado_s": 300.0,
    }
    await s.cerrar()

    # encabezado parcial (20 bytes de un handshake) y nada más
    s = await Sonda.abrir()
    await s.enviar(FIRMA[:20])
    t0 = time.monotonic()
    while time.monotonic() - t0 < 70 and s.cerrada_en is None:
        await asyncio.sleep(2)
    res["header_parcial_70s"] = {"corte_en_s": s.cerrada_en}
    await s.cerrar()

    ruta = a.salida / "m5-tiempos2.json"
    ruta.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print("escrito", ruta)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))