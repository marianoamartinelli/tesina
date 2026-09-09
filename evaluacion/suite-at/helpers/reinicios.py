"""Registro de cada reinicio del SUT que pide la suite (INT-06 de piloto-02a/b).

En piloto-02 el SUT murió a mitad de la suite sin dejar rastro y no se podía
distinguir una muerte pedida (``SUITE_CMD_REINICIO_SUT``) de una espontánea. Este
módulo anota la hora de cada reinicio en un archivo, para cruzarla con el
``docker events`` del contenedor que graba ``correr-suite.sh``.

Archivo: ``SUITE_LOG_REINICIOS`` o, por defecto, ``reinicios-sut.log`` junto al
``resultados-at.csv`` de la corrida (``SUITE_RESULTADOS_AT``). Una línea por
momento, tabulada: ``<ISO 8601 UTC>\t<antes|despues>\t<comando>``. Nunca hace
fallar un test: si no puede escribir, no escribe.
"""

import os
from datetime import datetime, timezone
from pathlib import Path

from helpers import reporte

VAR_LOG_REINICIOS = "SUITE_LOG_REINICIOS"


def ruta_log() -> Path:
    valor = os.environ.get(VAR_LOG_REINICIOS, "").strip()
    if valor:
        return Path(valor)
    resultados = os.environ.get("SUITE_RESULTADOS_AT", "").strip()
    base = Path(resultados).parent if resultados else reporte.RUTA_RESULTADOS.parent
    return base / "reinicios-sut.log"


def registrar(momento: str, comando: str) -> None:
    """Anota ``momento`` (``antes`` de ejecutar el comando, ``despues`` de que el SUT volvió)."""
    linea = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}\t{momento}\t{comando}\n"
    try:
        ruta = ruta_log()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("a", encoding="utf-8") as f:
            f.write(linea)
    except OSError:
        pass
