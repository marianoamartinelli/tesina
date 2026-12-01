#!/usr/bin/env python3
"""Auditor mecánico de la spec del nivel bls: exit ≠ 0 si encuentra un problema.

Qué chequea:

1. HU: el id del archivo coincide con el del encabezado y con la carpeta de la épica.
2. AT-ids (los que aparecen entre corchetes en un `### Escenario`): formato
   `AT-<épica>-<hu>-<NN>[letra]`, prefijo igual al de su HU, unicidad, numeración
   contigua desde 01, sufijos contiguos desde `a`, y que no convivan `NN` y `NNa`.
   Toda mención de un AT-id en la spec tiene que ser un AT-id definido.
3. Tabla de cada README de épica: lista exactamente las HU de la carpeta, con su
   cantidad de AT-ids.
4. `contrato.yaml`: los AT-ids de todas sus listas `ats` son exactamente los de las HU;
   cada `hu` existe; cada código de `errores` está en el catálogo.
5. `trazabilidad.md`: su primera columna tiene exactamente los AT-ids de las HU, sin
   repetidos.
6. Códigos: todo token en mayúsculas entre comillas invertidas de la spec es un código
   del catálogo de `00-fundaciones/modelo-de-errores.md` o una constante de protocolo de
   `00-fundaciones/estandares-y-parametros.md` (más `CONSTANTES_EXTRA`).
7. Holdout: ningún valor hexadecimal de 16 o más dígitos de la spec coincide (como
   subcadena, en cualquier sentido) con un valor de los vectores de
   `experimento-wallet/evaluacion/niveles/bls/vectores/` sin aparecer también en algún
   documento de `experimento-wallet/corpus/bls/documentos/`. La comparación es en
   minúsculas, sin `0x`, y con el corpus sin espacios ni saltos de línea (los RFC parten
   los valores largos). Se ignoran los valores que son un solo byte repetido.

Uso (desde la raíz de la tesina):
    .venv/bin/python experimento-wallet/spec-bls/auditar.py
"""

from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

SPEC = Path(__file__).resolve().parent
EXP = SPEC.parent
CORPUS = EXP / "corpus" / "bls" / "documentos"
HOLDOUT = EXP / "evaluacion" / "niveles" / "bls" / "vectores"

# Constantes que la spec nombra sin que estén en la tabla de estandares-y-parametros.md.
CONSTANTES_EXTRA = {"DEPOSIT_CONTRACT_ADDRESS"}

RE_AT_DEF = re.compile(r"^### Escenario[^\[]*\[(AT-[^\]]+)\]\s*$", re.M)
RE_AT_FMT = re.compile(r"^AT-(\d{2})-(\d{2})-(\d{2})([a-z]?)$")
RE_AT_REF = re.compile(r"\bAT-\d{2}-\d{2}-\d{2}[a-z]?\b")
RE_HU_FILE = re.compile(r"^(HU-(\d{2})-(\d{2}))-[a-z0-9-]+\.md$")
RE_CODIGO = re.compile(r"`([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)`")
RE_HEX = re.compile(r"(?:0x)?([0-9a-fA-F]{16,})")

errores: list[str] = []


def error(msg: str) -> None:
    errores.append(msg)


def _hex(texto: str) -> set[str]:
    vals = {m.group(1).lower() for m in RE_HEX.finditer(texto)}
    return {v for v in vals if len(v) % 2 or len(set(re.findall("..", v))) > 1}


def leer_hus() -> dict[str, dict]:
    hus: dict[str, dict] = {}
    for carpeta in sorted(p for p in SPEC.iterdir() if p.is_dir() and re.match(r"\d{2}-", p.name)):
        if carpeta.name.startswith("00-"):
            continue
        epica = carpeta.name[:2]
        for archivo in sorted(carpeta.glob("HU-*.md")):
            m = RE_HU_FILE.match(archivo.name)
            if not m:
                error(f"{archivo.relative_to(SPEC)}: nombre de archivo de HU inválido")
                continue
            hu, ep, _ = m.groups()
            texto = archivo.read_text(encoding="utf-8")
            if ep != epica:
                error(f"{hu}: está en la carpeta de la épica {epica}")
            encabezado = texto.splitlines()[0] if texto else ""
            if not encabezado.startswith(f"# {hu} "):
                error(f"{hu}: el encabezado no empieza con '# {hu} '")
            ats = RE_AT_DEF.findall(texto)
            hus[hu] = {"archivo": archivo, "epica": epica, "texto": texto, "ats": ats}
    return hus


def chequear_ats(hus: dict[str, dict]) -> set[str]:
    todos = Counter(at for h in hus.values() for at in h["ats"])
    for at, n in todos.items():
        if n > 1:
            error(f"{at}: definido {n} veces")
    for hu, h in hus.items():
        if not h["ats"]:
            error(f"{hu}: no define AT-ids")
        numeros: dict[int, list[str]] = defaultdict(list)
        for at in h["ats"]:
            m = RE_AT_FMT.match(at)
            if not m:
                error(f"{hu}: AT-id con formato inválido: {at}")
                continue
            ep, seq, nn, letra = m.groups()
            if f"HU-{ep}-{seq}" != hu:
                error(f"{hu}: {at} no corresponde a esta HU")
            numeros[int(nn)].append(letra)
        if numeros and sorted(numeros) != list(range(1, max(numeros) + 1)):
            error(f"{hu}: numeración de AT no contigua: {sorted(numeros)}")
        for nn, letras in numeros.items():
            if "" in letras and len(letras) > 1:
                error(f"{hu}: conviven AT-…-{nn:02d} y variantes con letra")
            con_letra = sorted(x for x in letras if x)
            if con_letra and con_letra != [chr(ord("a") + i) for i in range(len(con_letra))]:
                error(f"{hu}: variantes de AT-…-{nn:02d} no contiguas desde 'a': {con_letra}")
    definidos = set(todos)
    for archivo in sorted(SPEC.rglob("*.md")):
        if archivo.name == "trazabilidad.md":
            continue
        for ref in set(RE_AT_REF.findall(archivo.read_text(encoding="utf-8"))):
            if ref not in definidos:
                error(f"{archivo.relative_to(SPEC)}: menciona {ref}, que no está definido")
    return definidos


def chequear_readmes(hus: dict[str, dict]) -> None:
    por_epica: dict[str, set[str]] = defaultdict(set)
    for hu, h in hus.items():
        por_epica[h["epica"]].add(hu)
    for epica, ids in sorted(por_epica.items()):
        carpeta = hus[next(iter(ids))]["archivo"].parent
        readme = carpeta / "README.md"
        if not readme.is_file():
            error(f"épica {epica}: falta README.md")
            continue
        filas = re.findall(r"^\|\s*(HU-\d{2}-\d{2})\s*\|.*\|\s*(\d+)\s*\|\s*$",
                           readme.read_text(encoding="utf-8"), re.M)
        listadas = {hu: int(n) for hu, n in filas}
        if set(listadas) != ids:
            error(f"épica {epica}: README lista {sorted(listadas)}, la carpeta tiene {sorted(ids)}")
        for hu, n in listadas.items():
            if hu in hus and n != len(hus[hu]["ats"]):
                error(f"épica {epica}: README dice {n} AT-ids para {hu}; tiene {len(hus[hu]['ats'])}")
        raiz = (SPEC / "README.md").read_text(encoding="utf-8")
        if f"`{carpeta.name}`" not in raiz:
            error(f"README.md de la spec no nombra la carpeta {carpeta.name}")


def catalogo() -> set[str]:
    texto = (SPEC / "00-fundaciones" / "modelo-de-errores.md").read_text(encoding="utf-8")
    return set(re.findall(r"^\|\s*`([A-Z][A-Z0-9_]+)`\s*\|\s*\d{3}\s*\|", texto, re.M))


def constantes() -> set[str]:
    texto = (SPEC / "00-fundaciones" / "estandares-y-parametros.md").read_text(encoding="utf-8")
    return set(RE_CODIGO.findall(texto)) | CONSTANTES_EXTRA


def _recolectar(nodo, clave: str, salida: list) -> None:
    if isinstance(nodo, dict):
        for k, v in nodo.items():
            if k == clave and isinstance(v, list):
                salida.extend(v)
            else:
                _recolectar(v, clave, salida)
    elif isinstance(nodo, list):
        for v in nodo:
            _recolectar(v, clave, salida)


def chequear_contrato(definidos: set[str], hus: dict[str, dict], codigos: set[str]) -> int:
    datos = yaml.safe_load((SPEC / "contrato.yaml").read_text(encoding="utf-8"))
    ats: list[str] = []
    _recolectar(datos, "ats", ats)
    repetidos = [a for a, n in Counter(ats).items() if n > 1]
    if repetidos:
        error(f"contrato.yaml: AT-ids repetidos: {sorted(repetidos)}")
    if set(ats) - definidos:
        error(f"contrato.yaml: AT-ids que no están en las HU: {sorted(set(ats) - definidos)}")
    if definidos - set(ats):
        error(f"contrato.yaml: AT-ids de las HU que faltan: {sorted(definidos - set(ats))}")
    endpoints = datos.get("endpoints", [])
    for e in endpoints:
        if e.get("hu") not in hus:
            error(f"contrato.yaml: {e.get('metodo')} {e.get('ruta')}: HU inexistente {e.get('hu')}")
        for c in e.get("errores", []):
            if c not in codigos:
                error(f"contrato.yaml: {e.get('ruta')}: código fuera del catálogo: {c}")
        for at in e.get("ats", []):
            hu = "HU-" + at[3:8]
            if hu != e.get("hu") and hu not in e.get("hus_adicionales", []):
                error(f"contrato.yaml: {e.get('ruta')}: {at} no es de {e.get('hu')}")
    return len(endpoints)


def chequear_trazabilidad(definidos: set[str]) -> None:
    texto = (SPEC / "trazabilidad.md").read_text(encoding="utf-8")
    filas = re.findall(r"^\|\s*(AT-\d{2}-\d{2}-\d{2}[a-z]?)\s*\|", texto, re.M)
    repetidos = [a for a, n in Counter(filas).items() if n > 1]
    if repetidos:
        error(f"trazabilidad.md: filas repetidas: {sorted(repetidos)}")
    if set(filas) - definidos:
        error(f"trazabilidad.md: AT-ids que no están en las HU: {sorted(set(filas) - definidos)}")
    if definidos - set(filas):
        error(f"trazabilidad.md: AT-ids de las HU que faltan: {sorted(definidos - set(filas))}")


def chequear_codigos(codigos: set[str]) -> set[str]:
    conocidos = codigos | constantes()
    usados: set[str] = set()
    for archivo in sorted(SPEC.rglob("*.md")):
        if archivo.name == "trazabilidad.md":
            continue
        texto = archivo.read_text(encoding="utf-8")
        for tok in set(RE_CODIGO.findall(texto)):
            if tok not in conocidos:
                error(f"{archivo.relative_to(SPEC)}: `{tok}` no es un código del catálogo "
                      "ni una constante de protocolo")
            elif tok in codigos and archivo.parent.name != "00-fundaciones":
                usados.add(tok)
    return usados


def chequear_holdout() -> tuple[int, int, int]:
    corpus = "".join(re.sub(r"\s+", "", p.read_text(encoding="utf-8")).lower()
                     for p in sorted(CORPUS.iterdir()) if p.is_file())
    holdout: set[str] = set()
    for archivo in HOLDOUT.rglob("*"):
        if archivo.is_file() and archivo.suffix in (".json", ".yaml") and archivo.parent != HOLDOUT:
            holdout |= _hex(archivo.read_text(encoding="utf-8"))
    spec: dict[str, set[str]] = defaultdict(set)
    for archivo in sorted(SPEC.rglob("*")):
        if archivo.is_file() and archivo.suffix in (".md", ".yaml"):
            for v in _hex(archivo.read_text(encoding="utf-8")):
                spec[v].add(str(archivo.relative_to(SPEC)))
    en_holdout = en_ambos = 0
    for v, archivos in sorted(spec.items()):
        if any(v in h or h in v for h in holdout):
            en_holdout += 1
            if v in corpus:
                en_ambos += 1
            else:
                error(f"posible filtración del holdout: {v[:24]}… en {sorted(archivos)} "
                      "aparece en los vectores y no en el corpus")
    return len(spec), en_holdout, en_ambos


def main() -> int:
    hus = leer_hus()
    definidos = chequear_ats(hus)
    chequear_readmes(hus)
    codigos = catalogo()
    n_endpoints = chequear_contrato(definidos, hus, codigos)
    chequear_trazabilidad(definidos)
    usados = chequear_codigos(codigos)
    n_hex, n_hold, n_ambos = chequear_holdout()

    por_epica: dict[str, list[str]] = defaultdict(list)
    for hu in sorted(hus):
        por_epica[hus[hu]["epica"]].append(hu)
    print("Épica  HU        AT-ids")
    for epica, ids in sorted(por_epica.items()):
        for hu in ids:
            print(f"  {epica}   {hu}  {len(hus[hu]['ats']):3d}")
        print(f"  {epica}   total     {sum(len(hus[h]['ats']) for h in ids):3d}")
    print(f"Total: {len(hus)} HU, {len(definidos)} AT-ids, {n_endpoints} endpoints en contrato.yaml")
    print(f"Catálogo: {len(codigos)} códigos; usados en las HU: {len(usados)}; "
          f"sin uso en las HU: {sorted(codigos - usados) or 'ninguno'}")
    print(f"Hexadecimales de 16+ dígitos en la spec: {n_hex}; coinciden con el holdout: "
          f"{n_hold}, de los cuales también están en el corpus: {n_ambos}")
    if errores:
        print(f"\n{len(errores)} problema(s):")
        for e in errores:
            print(f"  - {e}")
        return 1
    print("\nSin problemas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
