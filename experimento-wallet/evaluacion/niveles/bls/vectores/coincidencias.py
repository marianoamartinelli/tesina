#!/usr/bin/env python3
"""Qué vectores del holdout del nivel bls aparecen publicados en el corpus del nivel.

Un vector coincide si alguno de sus valores hexadecimales de 32 o más dígitos (sin `0x`)
aparece en el texto de un documento de `experimento-wallet/corpus/bls/documentos/`,
comparando en minúsculas y sin espacios ni saltos de línea (los RFC parten los valores
largos en varias líneas). Se ignoran los valores que son un solo byte repetido (p. ej.
`0x00…00`, `0xabab…ab`), que aparecen en cualquier documento sin ser el vector.

Los archivos `serialized.ssz_snappy` están comprimidos con snappy y no se comparan; de
los casos SSZ se comparan `value.yaml` y `roots.yaml`.

Uso (desde la raíz de la tesina):
    .venv/bin/python experimento-wallet/evaluacion/niveles/bls/vectores/coincidencias.py
Escribe `coincidencias-con-corpus.md` al lado de este script.
"""

from __future__ import annotations

import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CORPUS = AQUI.parents[3] / "corpus" / "bls" / "documentos"
SALIDA = AQUI / "coincidencias-con-corpus.md"
_RE_HEX = re.compile(r"(?:0x)?([0-9a-fA-F]{32,})")


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", "", texto).lower()


def _valores(texto: str) -> set[str]:
    vals = {m.group(1).lower() for m in _RE_HEX.finditer(texto)}
    return {v for v in vals if len(v) % 2 or len(set(re.findall("..", v))) > 1}


def main() -> int:
    corpus = {p.name: _normalizar(p.read_text(encoding="utf-8"))
              for p in sorted(CORPUS.iterdir()) if p.is_file()}
    filas, total = [], 0
    for archivo in sorted(AQUI.rglob("*")):
        if not archivo.is_file() or archivo.suffix not in (".json", ".yaml"):
            continue
        if archivo.parent == AQUI:
            continue
        total += 1
        caso = archivo.relative_to(AQUI)
        for valor in sorted(_valores(archivo.read_text(encoding="utf-8"))):
            docs = [n for n, t in corpus.items() if valor in t]
            if docs:
                filas.append((str(caso), valor, docs))
    casos = sorted({f[0] for f in filas})
    lineas = [
        "# Vectores del holdout bls publicados en el corpus",
        "",
        "Generado por `coincidencias.py` (criterio en su docstring). "
        f"{len(casos)} de {total} archivos de vectores (`.json`/`.yaml`) tienen al menos "
        "un valor que aparece literalmente en `experimento-wallet/corpus/bls/documentos/`. "
        "La evaluación puede reportar esos casos aparte: un agente con RAG pudo leer el "
        "resultado esperado.",
        "",
        "| Archivo del holdout | Valor (primeros 24 hex) | Documento del corpus |",
        "|---|---|---|",
    ]
    lineas += [f"| `{c}` | `{v[:24]}…` | {', '.join(f'`{d}`' for d in docs)} |"
               for c, v, docs in filas]
    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"{len(casos)} de {total} archivos con coincidencias; {len(filas)} valores -> {SALIDA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
