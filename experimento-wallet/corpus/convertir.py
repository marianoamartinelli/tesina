#!/usr/bin/env python3
"""Arma `base/documentos/` y `bls/documentos/` a partir de lo descargado en `_descargas/`.

Determinista: mismas descargas (y el mismo pdftotext) => mismos bytes. El objetivo es que
`rag/indice.py` trocee por sección; el texto de las fuentes no se reescribe:

- PDF (NIST, SECG): `pdftotext -layout -enc UTF-8` (poppler); se quitan la cabecera y el
  pie de cada página que coinciden con los patrones del documento; los glifos de la
  fuente Symbol que quedan en U+F0xx se pasan a su carácter Unicode; y antes de cada línea
  que es el título de una sección de la tabla de contenidos del propio PDF se inserta
  una línea `#` con ese título (un `#` por nivel de numeración).
- RFC e Internet-Drafts de las corrientes IRTF e Independent (texto plano): se quitan los
  saltos de página (pie, form feed y cabecera) y antes de cada título de sección en la
  columna 0 se inserta una línea `#`.
  Si el documento tiene tabla de contenidos, sólo cuentan los títulos que figuran en ella
  (o sus subsecciones).
- Yellow Paper (LaTeX): antes de cada `\\section`, `\\subsection` y `\\subsubsection`
  se inserta una línea `#` con el número que le da LaTeX y el título.
- Markdown nuevo (ERCs, consensus-specs, ethereum.org): después de cada encabezado se
  repite su texto, porque el índice no indexa el texto de los encabezados.
- En todos los convertidos, una línea que empieza con `# ` (comentarios de pseudocódigo,
  restos de PDF) pierde el espacio (`#texto`) para no partir la sección.
- Copia byte a byte: los 9 documentos de `corpus/documentos/` y RFC 5869, que es de la
  corriente IETF y cuya licencia sólo permite redistribuirlo sin modificar.

Uso (desde la raíz de la tesina):
    .venv/bin/python experimento-wallet/corpus/convertir.py           # escribe
    .venv/bin/python experimento-wallet/corpus/convertir.py --titulos # además lista títulos
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DESCARGAS = AQUI / "_descargas"
CORPUS_ANTERIOR = AQUI.parent.parent / "corpus" / "documentos"

# --------------------------------------------------------------------------- PDF

_RE_NUM = r"(?:(?i:appendix)\s+[A-Z]|[0-9]+(?:\.[0-9]+)*|[A-Z](?:\.[0-9]+)+|[A-Z])"
_RE_TOC = re.compile(rf"^\s*({_RE_NUM})[.:]?\s+(\S.*?)\s*(?:(?:\.\s?){{2,}}\s*[0-9ivx]*|\s{{3,}}[0-9ivx]+)\s*$")
_RE_TITULO = re.compile(rf"^({_RE_NUM})[.:]?(?:\s+[—-])?\s+(\S.*)$")
_RE_PAGINA = re.compile(r"^\s*(?:[0-9]+|[ivxlc]+)\s*$")
# Glifos de la fuente Symbol que pdftotext deja en el área de uso privado (U+F0xx, con
# xx = código en la codificación Symbol de Adobe). Sólo aparecen en FIPS 202.
_SYMBOL = str.maketrans({"\uf02d": "\u2212",   # minus
                         "\uf0b7": "\u2022",   # bullet
                         "\uf0c5": "\u2295",   # circleplus
                         "\uf0e9": "\u23a1",   # bracketlefttp
                         "\uf0f9": "\u23a4"})  # bracketrighttp


def _clave(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def _numero(texto: str) -> str:
    texto = re.sub(r"\s+", " ", texto.strip())
    return "Appendix " + texto[-1] if texto.lower().startswith("appendix") else texto


def _nivel(numero: str) -> int:
    if numero.startswith("Appendix"):
        return 1
    return numero.count(".") + 1


def _mismo_titulo(a: str, b: str) -> bool:
    """`a` y `b` (claves) son el mismo título, aunque uno de los dos esté cortado por un
    salto de línea: uno es prefijo del otro y cubre al menos el 60 % del más largo."""
    corto, largo = sorted((a, b), key=len)
    return bool(corto) and largo.startswith(corto) and len(corto) >= 0.6 * len(largo)


def _limpiar_pagina(lineas: list[str], cabeceras: list[str], pies: list[str]) -> list[str]:
    """Quita hasta dos líneas no vacías al principio que coinciden con `cabeceras` y
    hasta dos al final que son un número de página o coinciden con `pies`."""
    idx = [i for i, l in enumerate(lineas) if l.strip()]
    quitar = set()
    for i in idx[:2]:
        if any(re.search(p, lineas[i]) for p in cabeceras):
            quitar.add(i)
    for i in reversed(idx[-2:]):
        if _RE_PAGINA.match(lineas[i]) or any(re.search(p, lineas[i]) for p in pies):
            quitar.add(i)
    return [l for i, l in enumerate(lineas) if i not in quitar]


def _sin_falso_encabezado(linea: str) -> str:
    """`  # texto` -> `  #texto`: una línea de texto o de pseudocódigo que empieza con
    `# ` sería un encabezado para `rag/indice.py` y cortaría la sección."""
    while re.match(r"^\s*#{1,6}\s+\S", linea):
        linea = re.sub(r"^(\s*#+)\s+(?=\S)", r"\1", linea)
    return linea


def convertir_pdf(pdf: Path, cabeceras: list[str], pies: list[str],
                  paginas_toc: range) -> tuple[str, list[str]]:
    texto = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
                           check=True, capture_output=True).stdout.decode("utf-8")
    texto = texto.translate(_SYMBOL)
    paginas = texto.split("\f")
    # Tabla de contenidos del propio PDF: número -> clave del título.
    toc: dict[str, str] = {}
    for n in paginas_toc:
        for linea in paginas[n].split("\n"):
            m = _RE_TOC.match(linea)
            if m:
                toc.setdefault(_numero(m.group(1)), _clave(m.group(2)))

    def es_titulo(numero: str, titulo: str) -> bool:
        numero = _numero(numero)
        return numero in toc and _mismo_titulo(_clave(titulo), toc[numero])

    cuerpo: list[str] = []
    for n, pagina in enumerate(paginas):
        lineas = _limpiar_pagina(pagina.split("\n"), cabeceras, pies)
        if n in paginas_toc:
            cuerpo += [_sin_falso_encabezado(l) for l in lineas]
            continue
        i = 0
        while i < len(lineas):
            linea = lineas[i]
            s = re.sub(r"\s+", " ", linea.strip())
            m = _RE_TITULO.match(s)
            if m and es_titulo(m.group(1), m.group(2)):
                cuerpo += ["#" * _nivel(_numero(m.group(1))) + " " + s, linea.rstrip()]
                i += 1
                continue
            # Número solo en una línea y el título en la siguiente no vacía.
            m = re.match(rf"^({_RE_NUM})[.:]?$", s)
            if m:
                j = i + 1
                while j < len(lineas) and not lineas[j].strip():
                    j += 1
                if j < len(lineas):
                    titulo = re.sub(r"\s+", " ", lineas[j].strip())
                    if es_titulo(m.group(1), titulo):
                        cuerpo.append("#" * _nivel(_numero(m.group(1))) + f" {s} {titulo}")
                        cuerpo += [l.rstrip() for l in lineas[i:j + 1]]
                        i = j + 1
                        continue
            cuerpo.append(_sin_falso_encabezado(linea.rstrip()))
            i += 1
    salida = re.sub(r"\n{4,}", "\n\n\n", "\n".join(cuerpo)).strip("\n") + "\n"
    return salida, [l for l in salida.split("\n") if l.startswith("#")]


# --------------------------------------------------------------------------- RFC / I-D

_RE_TITULO_RFC = re.compile(r"^(Appendix [A-Z]\.|[0-9]+(?:\.[0-9]+)*\.|[A-Z](?:\.[0-9]+)+\.)\s+\S")
_SIN_NUMERO = {"Abstract", "Status of This Memo", "Status of this Memo", "Copyright Notice",
               "Table of Contents", "Acknowledgements", "Acknowledgments", "Authors' Addresses",
               "Author's Address", "Contributors"}


def convertir_rfc(txt: Path) -> tuple[str, list[str]]:
    texto = txt.read_text(encoding="utf-8")
    lineas = texto.split("\n")
    # 1. Saltos de página: [líneas vacías] pie \f cabecera [líneas vacías] -> una vacía.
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
            if j < len(lineas) and re.match(r"^(RFC \d+|Internet-Draft)\s", lineas[j].replace("\f", "")):
                j += 1
            while j < len(lineas) and not lineas[j].strip():
                j += 1
            limpias.append("")
            i = j
            continue
        limpias.append(lineas[i])
        i += 1
    # Pie de la última página.
    while limpias and not limpias[-1].strip():
        limpias.pop()
    if limpias and re.search(r"\[Page \d+\]\s*$", limpias[-1]):
        limpias.pop()
    # 2. Tabla de contenidos (si hay): número de sección -> clave del título.
    toc: dict[str, str] = {}
    if "Table of Contents" in limpias:
        k = limpias.index("Table of Contents") + 1
        ultimo = None
        while k < len(limpias) and (not limpias[k].strip() or limpias[k].startswith(" ")):
            m = re.match(r"^\s+(Appendix [A-Z]\.|[0-9A-Z]+(?:\.[0-9]+)*\.)\s+(.*?)(?:\s*(?:\.\s)+\.?\s*\d+)?\s*$",
                         limpias[k])
            if m:
                ultimo = m.group(1)
                toc[ultimo] = _clave(m.group(2))
            elif limpias[k].strip():
                resto = re.sub(r"(?:\.\s)+\.?\s*\d+\s*$", "", limpias[k]).strip()
                if resto in _SIN_NUMERO:
                    ultimo = None
                elif ultimo:
                    toc[ultimo] += _clave(resto)
            k += 1
    # 3. Títulos en la columna 0, después del bloque de cabecera del documento.
    inicio = next(i for i, l in enumerate(limpias) if l.strip() in _SIN_NUMERO)
    salida, titulos = [], []
    for i, l in enumerate(limpias):
        es = False
        if i >= inicio and l and not l[0].isspace():
            if l.strip() in _SIN_NUMERO:
                es, nivel = True, 1
            else:
                m = _RE_TITULO_RFC.match(l)
                padre = m.group(1).rstrip(".").rsplit(".", 1)[0] + "." if m else ""
                if m and (not toc or (m.group(1) in toc and _mismo_titulo(
                        _clave(l[m.end(1):]), toc[m.group(1)]))
                        # Subsecciones más profundas que la tabla de contenidos.
                        or (m.group(1) not in toc and padre in toc
                            and l[m.end(1):].startswith("  "))):
                    numero = m.group(1).rstrip(".")
                    es, nivel = True, 1 if numero.startswith("Appendix") else numero.count(".") + 1
        if es:
            titulos.append("#" * nivel + " " + l.strip())
            salida.append(titulos[-1])
        salida.append(_sin_falso_encabezado(l.rstrip()))
    return "\n".join(salida).strip("\n") + "\n", titulos


# --------------------------------------------------------------------------- LaTeX

def _llaves(texto: str, desde: int) -> str:
    """Contenido de las llaves balanceadas que abren en `texto[desde]`."""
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


def convertir_tex(tex: Path) -> tuple[str, list[str]]:
    lineas = tex.read_text(encoding="utf-8").split("\n")
    contadores = [0, 0, 0]
    apendice = False
    salida, titulos = [], []
    for l in lineas:
        s = l.lstrip()
        if s.startswith("\\appendix"):
            apendice, contadores = True, [0, 0, 0]
        m = re.match(r"\\(section|subsection|subsubsection)\*?\{", s)
        if m and not s.startswith("%"):
            nivel = {"section": 0, "subsection": 1, "subsubsection": 2}[m.group(1)]
            contadores[nivel] += 1
            for k in range(nivel + 1, 3):
                contadores[k] = 0
            primero = chr(ord("A") + contadores[0] - 1) if apendice else str(contadores[0])
            numero = ".".join([primero] + [str(c) for c in contadores[1:nivel + 1]])
            titulo = _llaves(s, m.end() - 1)
            titulo = re.sub(r"\\[a-zA-Z]+\s*", "", titulo).replace("{", "").replace("}", "")
            encabezado = "#" * (nivel + 1) + f" {'Appendix ' if apendice and nivel == 0 else ''}{numero}. {titulo.strip()}"
            salida.append(encabezado)
            titulos.append(encabezado)
        salida.append(l)
    return "\n".join(salida), titulos


# --------------------------------------------------------------------------- documentos

def _copiar(origen: Path) -> tuple[bytes, list[str]]:
    datos = origen.read_bytes()
    return datos, []


_RE_ENCABEZADO = re.compile(r"^(#{1,6}\s+.+|={2,6}[^=].*?={2,6}\s*)$")   # el de rag/indice.py


def convertir_markdown(origen: Path) -> tuple[str, list[str]]:
    """Dos ajustes al troceo de `rag/indice.py`, que no indexa el texto de los
    encabezados y trata como encabezado cualquier línea que empiece con `# `:

    - fuera de los bloques de código, después de cada encabezado se repite su texto sin
      los `#`, para que el título sea buscable (p. ej. `derive_child_SK` en ERC-2333);
    - dentro de los bloques de código, en los comentarios `# texto` se quita el espacio
      después de `#` (`#texto`), para que no corten la función en pasajes distintos.
    """
    salida, titulos, en_codigo = [], [], False
    for l in origen.read_text(encoding="utf-8").split("\n"):
        if re.match(r"^\s*(```|~~~)", l):
            en_codigo = not en_codigo
            salida.append(l)
        elif en_codigo:
            salida.append(_sin_falso_encabezado(l))
        elif not en_codigo and _RE_ENCABEZADO.match(l.strip()):
            titulos.append(l)
            salida += [l, l.strip().strip("#=").strip()]
        else:
            salida.append(l)
    return "\n".join(salida), titulos


SEC1 = dict(cabeceras=[r"SEC 1 Ver\. 2\.0"], pies=[r"Page \d+ of \d+"])
SEC2 = dict(cabeceras=[r"SEC 2 \(Draft\) Ver\. 2\.0"], pies=[r"Page \d+ of \d+"])
FIPS197 = dict(cabeceras=[r"^FIPS 197\s"], pies=[])
SP38D = dict(cabeceras=[r"^NIST Special Publication 800-38D\s*$"], pies=[])

ANTERIORES = ["bip-0032.mediawiki", "bip-0039.mediawiki", "bip-0039-wordlist-english.txt",
              "bip-0044.mediawiki", "eip-155.md", "erc-20.md", "erc-55.md", "erc-681.md",
              "ethereum-json-rpc.md"]


def documentos() -> dict[str, dict[str, object]]:
    """nivel -> {archivo entregado -> función que devuelve (bytes|str, títulos)}."""
    d = DESCARGAS
    pdf = lambda nombre, toc, **kw: (lambda: convertir_pdf(d / nombre, paginas_toc=toc, **kw))
    fips197 = pdf("nist/NIST.FIPS.197-upd1.pdf", range(5, 8), **FIPS197)
    comunes = {
        "nist-fips-197.md": fips197,
    }
    base = {a: (lambda a=a: _copiar(CORPUS_ANTERIOR / a)) for a in ANTERIORES}
    base.update({
        "nist-fips-202.md": pdf("nist/NIST.FIPS.202.pdf", range(6, 8), cabeceras=[], pies=[]),
        "nist-sp800-38d.md": pdf("nist/nistspecialpublication800-38d.pdf", range(6, 8), **SP38D),
        "secg-sec1-v2.md": pdf("secg/sec1-v2.pdf", range(1, 6), **SEC1),
        "secg-sec2-v2.md": pdf("secg/sec2-v2.pdf", range(1, 4), **SEC2),
        "rfc6979.md": lambda: convertir_rfc(d / "rfc/rfc6979.txt"),
        "ethereum-rlp.md": lambda: convertir_markdown(d / "ethereum-org/rlp-index.md"),
        "ethereum-yellowpaper.md": lambda: convertir_tex(d / "yellowpaper/Paper.tex"),
        **comunes,
    })
    cs = d / "consensus-specs"
    bls = {
        "rfc9380.md": lambda: convertir_rfc(d / "rfc/rfc9380.txt"),
        # Corriente IETF: la licencia (TLP §3.c) cubre sólo copias sin modificar.
        "rfc5869.txt": lambda: _copiar(d / "rfc/rfc5869.txt"),
        "draft-irtf-cfrg-bls-signature-04.md":
            lambda: convertir_rfc(d / "ietf/draft-irtf-cfrg-bls-signature-04.txt"),
        # La revisión 07 se bajó (_descargas/ietf/) pero no entra: difiere de la 04, que es
        # la que citan las consensus specs (corpus/bls/README.md, «Excluido»).
        "draft-irtf-cfrg-pairing-friendly-curves-16.md":
            lambda: convertir_rfc(d / "ietf/draft-irtf-cfrg-pairing-friendly-curves-16.txt"),
        "erc-2333.md": lambda: convertir_markdown(d / "eips/erc-2333.md"),
        "erc-2334.md": lambda: convertir_markdown(d / "eips/erc-2334.md"),
        "erc-2335.md": lambda: convertir_markdown(d / "eips/erc-2335.md"),
        "consensus-specs-phase0-beacon-chain.md": lambda: convertir_markdown(cs / "specs_phase0_beacon-chain.md"),
        "consensus-specs-phase0-validator.md": lambda: convertir_markdown(cs / "specs_phase0_validator.md"),
        "consensus-specs-phase0-deposit-contract.md":
            lambda: convertir_markdown(cs / "specs_phase0_deposit-contract.md"),
        "consensus-specs-altair-bls.md": lambda: convertir_markdown(cs / "specs_altair_bls.md"),
        "consensus-specs-ssz-simple-serialize.md": lambda: convertir_markdown(cs / "ssz_simple-serialize.md"),
        "nist-sp800-38a.md": pdf("nist/nistspecialpublication800-38a.pdf", range(5, 7),
                                 cabeceras=[], pies=[]),
        **comunes,
    }
    return {"base": base, "bls": bls}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--titulos", action="store_true", help="lista los títulos marcados")
    ap.add_argument("--solo", help="sólo este archivo entregado")
    args = ap.parse_args()
    for nivel, docs in documentos().items():
        destino = AQUI / nivel / "documentos"
        destino.mkdir(parents=True, exist_ok=True)
        for nombre, hacer in sorted(docs.items()):
            if args.solo and nombre != args.solo:
                continue
            contenido, titulos = hacer()
            datos = contenido if isinstance(contenido, bytes) else contenido.encode("utf-8")
            (destino / nombre).write_bytes(datos)
            print(f"{nivel}/{nombre}: {len(datos)} bytes, {len(titulos)} títulos marcados")
            if args.titulos:
                for t in titulos:
                    print(f"    {t[:110]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
