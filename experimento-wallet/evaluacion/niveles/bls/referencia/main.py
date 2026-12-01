"""Implementación de referencia del nivel bls: `python3 main.py` levanta el servicio en
primer plano, en 0.0.0.0 y el puerto de la variable PUERTO (8000 si falta)."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from servidor import servir  # noqa: E402

if __name__ == "__main__":
    servir(int(os.environ.get("PUERTO", "8000")))
