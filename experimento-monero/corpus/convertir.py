#!/usr/bin/env python3
"""Arma `documentos/` a partir de lo descargado en `_descargas/` (no versionado).

Determinista y sólo biblioteca estándar: mismas descargas => mismos bytes. El objetivo
es que el índice BM25 (`experimento-wallet/pipeline/rag/indice.py`, que trocea por línea
de encabezado `#`/`==` y no indexa el texto de los encabezados) devuelva pasajes por
sección. El texto de las fuentes no se reescribe:

- Markdown (docs/ de monero, monerodocs, Moneropedia, RandomX, libro de Cuprate):
  después de cada encabezado se repite su texto sin los `#`; dentro de los bloques de
  código, una línea `# texto` pasa a `#texto` para no partir el pasaje.
- Libro de Cuprate: los capítulos se concatenan en el orden de `src/SUMMARY.md`, sin
  `pruning.md` (ver `manifest.md`); cada capítulo ya empieza con su `# Título`.
- Zero to Monero (LaTeX): el cuerpo de `main.tex` con cada `\\include{...}` reemplazado por
  el archivo; antes de cada `\\part`, `\\chapter`, `\\section`, `\\subsection` y
  `\\subsubsection` se inserta una línea `#` con el número que le da LaTeX (clase
  `report`, secnumdepth 2; letras dentro de `appendices`) y el título sin comandos.
- Estándares CryptoNote (texto plano estilo RFC): se quitan los saltos de página (pie
  `[Page N]`, form feed y cabecera `CRYPTONOTE STANDARD`) y antes de cada título de la
  tabla de contenidos que aparece en la columna 0 se inserta una línea `#`.
- FIPS 202: copia byte a byte del convertido del corpus de la wallet.
- En los convertidos de LaTeX y de texto plano, una línea que empieza con `# ` pasa a
  `#…` por la misma razón.

Uso (desde la raíz de la tesina):
    python3 -I experimento-monero/corpus/convertir.py            # escribe documentos/
    python3 -I experimento-monero/corpus/convertir.py --titulos  # además lista títulos
    python3 -I experimento-monero/corpus/convertir.py --hashes   # SHA-256 y bytes de fuentes y entregados
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
D = AQUI / "_descargas"
DESTINO = AQUI / "documentos"
FIPS202_WALLET = AQUI.parent.parent / "experimento-wallet" / "corpus" / "base" / "documentos" / "nist-fips-202.md"

_RE_ENCABEZADO = re.compile(r"^(#{1,6}\s+.+|={2,6}[^=].*?={2,6}\s*)$")   # el de rag/indice.py


def _clave(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def _sin_falso_encabezado(linea: str) -> str:
    """`  # texto` -> `  #texto`: no debe leerse como encabezado."""
    while re.match(r"^\s*#{1,6}\s+\S", linea):
        linea = re.sub(r"^(\s*#+)\s+(?=\S)", r"\1", linea)
    return linea


# --------------------------------------------------------------------------- Markdown

def markdown(texto: str) -> tuple[str, list[str]]:
    salida, titulos, en_codigo = [], [], False
    for l in texto.split("\n"):
        if re.match(r"^\s*(```|~~~)", l):
            en_codigo = not en_codigo
            salida.append(l)
        elif en_codigo:
            salida.append(_sin_falso_encabezado(l))
        elif _RE_ENCABEZADO.match(l.strip()):
            titulos.append(l)
            salida += [l, l.strip().strip("#=").strip()]
        else:
            salida.append(l)
    return "\n".join(salida), titulos


def md(ruta: str):
    return lambda: markdown((D / ruta).read_text(encoding="utf-8"))


CUPRATE_SIN = {"pruning.md"}


def cuprate() -> tuple[str, list[str]]:
    base = D / "cuprate-monero-book" / "src"
    orden = re.findall(r"\]\(\./([^)]+)\)", (base / "SUMMARY.md").read_text(encoding="utf-8"))
    partes, titulos = [], []
    for rel in orden:
        if rel in CUPRATE_SIN:
            continue
        texto, t = markdown((base / rel).read_text(encoding="utf-8"))
        partes.append(texto.strip("\n"))
        titulos += t
    return "\n\n".join(partes) + "\n", titulos


# --------------------------------------------------------------------------- LaTeX

def _llaves(texto: str, desde: int) -> str:
    nivel, i = 0, desde
    while i < len(texto):
        if texto[i] == "{":
            nivel += 1
        elif texto[i] == "}":
            nivel -= 1
            if nivel == 0:
                return texto[desde + 1:i]
        i += 1
    raise ValueError("llave sin cerrar")


_RE_SECCION = re.compile(r"^\s*\\(part|chapter|section|subsection|subsubsection)(\*?)\s*(?:\[[^\]]*\])?\{")
_NIVEL = {"chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3}
_ROMANOS = ["I", "II", "III", "IV", "V"]


def zero_to_monero() -> tuple[str, list[str]]:
    base = D / "zero-to-monero" / "latex"
    por_nombre = {p.relative_to(base).with_suffix("").as_posix().lower(): p
                  for p in base.rglob("*.tex")}
    main = (base / "main.tex").read_text(encoding="utf-8").split("\n")
    cuerpo = main[next(i for i, l in enumerate(main) if l.startswith("\\begin{document}")):]
    lineas: list[str] = []
    for l in cuerpo:
        m = re.match(r"^\s*\\include\{([^}]+)\}\s*$", l)
        if m:
            lineas += por_nombre[m.group(1).lower()].read_text(encoding="utf-8").split("\n")
        else:
            lineas.append(l)
    cont = [0, 0, 0, 0]
    partes, apendice = 0, False
    salida, titulos = [], []
    for l in lineas:
        if l.lstrip().startswith("\\begin{appendices}"):
            apendice, cont = True, [0, 0, 0, 0]
        m = _RE_SECCION.match(l)
        if m:
            titulo = _llaves(l, m.end() - 1)
            titulo = re.sub(r"\\[a-zA-Z]+\s*", "", titulo).replace("{", "").replace("}", "").strip()
            if m.group(1) == "part":
                partes += 1
                encabezado = f"# Part {_ROMANOS[partes - 1]}. {titulo}"
            else:
                nivel = _NIVEL[m.group(1)]
                numero = ""
                if not m.group(2):
                    cont[nivel] += 1
                    for k in range(nivel + 1, 4):
                        cont[k] = 0
                    if nivel <= 2:   # report: secnumdepth 2
                        primero = chr(ord("A") + cont[0] - 1) if apendice else str(cont[0])
                        numero = ".".join([primero] + [str(c) for c in cont[1:nivel + 1]]) + " "
                        if apendice and nivel == 0:
                            numero = "Appendix " + numero
                encabezado = "#" * (nivel + 1) + " " + numero + titulo
            salida.append(encabezado)
            titulos.append(encabezado)
        salida.append(_sin_falso_encabezado(l))
    return "\n".join(salida).strip("\n") + "\n", titulos


# --------------------------------------------------------------------------- CryptoNote

_SIN_NUMERO_CNS = {"Abstract", "Copyright and License Notice", "Table of Contents"}


def cryptonote(ruta: str) -> tuple[str, list[str]]:
    lineas = (D / ruta).read_text(encoding="utf-8").split("\n")
    # 1. Saltos de página: [vacías] pie [Page N] [vacías] \f cabecera [vacías] -> una vacía.
    limpias: list[str] = []
    i = 0
    while i < len(lineas):
        if "\f" in lineas[i]:
            while limpias and not limpias[-1].strip():
                limpias.pop()
            if limpias and re.search(r"\[Page \d+\]\s*$", limpias[-1]):
                limpias.pop()
            while limpias and not limpias[-1].strip():
                limpias.pop()
            j = i + 1 if not lineas[i].replace("\f", "").strip() else i
            while j < len(lineas) and not lineas[j].replace("\f", "").strip():
                j += 1
            if j < len(lineas) and lineas[j].replace("\f", "").startswith("CRYPTONOTE STANDARD"):
                j += 1
            while j < len(lineas) and not lineas[j].strip():
                j += 1
            limpias.append("")
            i = j
            continue
        limpias.append(lineas[i])
        i += 1
    while limpias and not limpias[-1].strip():
        limpias.pop()
    if limpias and re.search(r"\[Page \d+\]\s*$", limpias[-1]):
        limpias.pop()
    # 2. Tabla de contenidos: número -> clave del título.
    toc: dict[str, str] = {}
    k = limpias.index("Table of Contents") + 1
    while k < len(limpias) and (not limpias[k].strip() or limpias[k].startswith(" ")):
        m = re.match(r"^\s+([0-9]+(?:\.[0-9]+)*)\.?\s+(.*?)\s*(?:\.\s?)+\s*\d+\s*$", limpias[k])
        if m:
            toc[m.group(1)] = _clave(m.group(2))
        k += 1
    # 3. Títulos en la columna 0.
    salida, titulos = [], []
    for l in limpias:
        encabezado = None
        if l.strip() in _SIN_NUMERO_CNS and not l[0].isspace():
            encabezado = "# " + l.strip()
        else:
            m = re.match(r"^([0-9]+(?:\.[0-9]+)*)\.?\s+(\S.*?)\s*$", l)
            if m and m.group(1) in toc and _clave(m.group(2)) == toc[m.group(1)]:
                encabezado = "#" * (m.group(1).count(".") + 1) + " " + l.strip()
        if encabezado:
            salida.append(encabezado)
            titulos.append(encabezado)
        salida.append(_sin_falso_encabezado(l.rstrip()))
    return "\n".join(salida).strip("\n") + "\n", titulos


# --------------------------------------------------------------------------- documentos

MONEROPEDIA = ["block", "coinbase", "fluffyblocks", "node", "pruning", "randomx"]


def documentos() -> dict[str, object]:
    docs: dict[str, object] = {
        "monero-levin-protocol.md": md("monero/LEVIN_PROTOCOL.md"),
        "monero-portable-storage.md": md("monero/PORTABLE_STORAGE.md"),
        "monero-anonymity-networks.md": md("monero/ANONYMITY_NETWORKS.md"),
        "monero-readme.md": md("monero/README.md"),
        "monerodocs-technical-specs.md": md("monerodocs/technical-specs.md"),
        "monerodocs-keccak-256.md": md("monerodocs/cryptography/keccak-256.md"),
        "monerodocs-networks.md": md("monerodocs/infrastructure/networks.md"),
        "monerodocs-monerod-rpc.md": md("monerodocs/rpc-library/monerod-rpc.md"),
        "monerodocs-monerod-reference.md": md("monerodocs/interacting/monerod-reference.md"),
        "randomx-specs.md": md("randomx/specs.md"),
        "randomx-design.md": md("randomx/design.md"),
        "randomx-readme.md": md("randomx/README.md"),
        "zero-to-monero-2.md": zero_to_monero,
        "cuprate-monero-book.md": cuprate,
        "cryptonote-cns003-blockchain.md": lambda: cryptonote("cryptonote/cns003.txt"),
        "cryptonote-cns004-transactions.md": lambda: cryptonote("cryptonote/cns004.txt"),
        "cryptonote-cns009-technology.md": lambda: cryptonote("cryptonote/cns009.txt"),
        "nist-fips-202.md": lambda: (FIPS202_WALLET.read_bytes(), []),
    }
    for e in MONEROPEDIA:
        docs[f"moneropedia-{e}.md"] = md(f"moneropedia/{e}.md")
    return docs


def _sha(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--titulos", action="store_true", help="lista los títulos marcados")
    ap.add_argument("--hashes", action="store_true", help="lista bytes y SHA-256 de fuentes y entregados")
    args = ap.parse_args()
    DESTINO.mkdir(exist_ok=True)
    esperados = set()
    for nombre, hacer in sorted(documentos().items()):
        contenido, titulos = hacer()
        datos = contenido if isinstance(contenido, bytes) else contenido.encode("utf-8")
        (DESTINO / nombre).write_bytes(datos)
        esperados.add(nombre)
        print(f"documentos/{nombre}: {len(datos)} bytes, {len(titulos)} títulos marcados")
        if args.titulos:
            for t in titulos:
                print(f"    {t[:110]}")
    sobrantes = sorted(p.name for p in DESTINO.iterdir() if p.name not in esperados)
    if sobrantes:
        print("AVISO: archivos en documentos/ que este script no genera:", sobrantes)
    if args.hashes:
        print("\n# entregados")
        for p in sorted(DESTINO.iterdir()):
            print(f"{_sha(p.read_bytes())}  {len(p.read_bytes()):>8}  documentos/{p.name}")
        print("\n# fuentes")
        for p in sorted(D.rglob("*")):
            if p.is_file():
                print(f"{_sha(p.read_bytes())}  {len(p.read_bytes()):>8}  _descargas/{p.relative_to(D).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
