"""Núcleo del pipeline de generación del experimento wallet (ADR-033).

Lo que no depende de opencode ni de Docker vive acá: carga y validación de
`experimento.yaml`, enumeración de las 16 celdas, ids de celda y de corrida, layout de
disco, composición de prompts con sus SHA-256, registro JSONL, conteo de consultas al
corpus y el bucle que ejecuta la sesión. La línea de comandos y la config de opencode
las arma `cli.py`; la envoltura `docker run`, `contenedor.py`.

Layout de una corrida (`$TESINA_RUNS/wallet/<corrida>/`):

    tesina-run-<corrida>/   repo satélite → /repo (rw)
    montado/                → /logs (rw): sólo el `-rag.jsonl` del servidor MCP
    registro/               no se monta: JSONL del orquestador, stderr, configs,
                            opencode.db sin credenciales, proxy.jsonl
    opencode-datos/         → $XDG_DATA_HOME/opencode (rw) durante la sesión; se borra
                            al terminar, después de copiar la base a registro/

Las configs que el agente necesita leer (opencode.json, sistema compuesto, config del
RAG) se escriben en `registro/` y se montan una por una, read-only, en `/config`.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import time
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Callable

import yaml

import contenedor

RAIZ = Path(__file__).resolve().parent
# `TESINA_EXPERIMENTO` apunta a otra config (los tests la usan para probar un nivel
# incompleto sin tocar la real); la ruta y el SHA-256 de la usada quedan en `inicio`.
RUTA_EXPERIMENTO = Path(os.environ.get("TESINA_EXPERIMENTO") or RAIZ / "experimento.yaml")
RUTA_RAG = RAIZ / "rag"

ESFUERZOS_VALIDOS = ("low", "medium", "high", "xhigh", "max")
FAMILIAS_VALIDAS = ("a", "b")
CORPUS_VALIDOS = ("sin-rag", "con-rag")
CORPUS_CON_RAG = "con-rag"

# Nombre del servidor MCP del corpus. opencode expone sus herramientas como
# `<servidor>_<herramienta>` (`corpus_consultar_corpus`, medido el 2026-11-23).
SERVIDOR_MCP = "corpus"

# Archivos de reglas que opencode carga del proyecto o de sus padres. El repo satélite
# no puede traer ninguno (los compara `archivos_de_reglas`).
ARCHIVOS_DE_REGLAS = ("opencode.json", "opencode.jsonc", "agents.md", "claude.md",
                      "claude.local.md", ".opencode", ".claude", ".agents")

# Mensaje fijo del commit de `datos/` con el que crear-repo.sh deja listo el repo
# satélite: ese commit es el punto de partida del agente.
MENSAJE_COMMIT_DATOS = "datos: archivos provistos por el experimento"

_CLAVES_EXPERIMENTO = {"agente", "familias", "esfuerzos", "corpus", "prompts",
                       "herramientas_permitidas", "herramientas_negadas", "rag", "niveles",
                       "cadena", "red", "imagen"}
_CLAVES_NIVEL = {"spec", "tarea", "alcance", "datos", "arranque", "corpus",
                 "descripcion_herramienta", "temas_requeridos"}
RAIZ_TESINA = RAIZ.parent.parent
# Lo que nunca se copia de un directorio de spec al repo satélite.
EXCLUIDOS_SIEMPRE_SPEC = ("__pycache__", ".DS_Store")
_CLAVES_ARRANQUE = {"comando", "puerto", "salud", "variables", "tests"}


# --------------------------------------------------------------------------- config

@dataclass(frozen=True)
class ParametrosRAG:
    """Lo que el RAG tiene igual en los dos niveles: nombre de la herramienta, k y BM25."""
    herramienta: str
    k: int
    k1: float
    b: float

    @property
    def nombre_en_agente(self) -> str:
        return f"{SERVIDOR_MCP}_{self.herramienta}"


@dataclass(frozen=True)
class ConfigRAG(ParametrosRAG):
    """El RAG de un nivel: los parámetros comunes más su corpus y la descripción de la
    herramienta, que nombra lo que ese corpus contiene."""
    descripcion: str
    ruta_corpus: Path                       # en el host


@dataclass(frozen=True)
class Dato:
    origen: Path            # en el host
    destino: str            # relativo a la raíz del repo satélite


@dataclass(frozen=True)
class Spec:
    """De dónde sale el `spec/` del repo satélite: un tag del repo de la tesina (se
    extrae `spec/` con `git archive`) o un directorio, copiado sin `excluir`."""
    tag: str | None
    directorio: Path | None
    excluir: tuple[str, ...]

    def describir(self) -> str:
        if self.tag is not None:
            return f"tag {self.tag}"
        return f"directorio {self.directorio.relative_to(RAIZ_TESINA)}"


@dataclass(frozen=True)
class Nivel:
    """Nivel de la tarea (`base`, `bls`): lo que cambia es el prompt de tarea, los datos
    provistos, el contrato de arranque y los temas de corpus requeridos. Un nivel puede
    estar declarado sin estar listo: `faltantes()` dice qué le falta para correr."""

    id: str
    alcance: str
    spec: Spec
    ruta_tarea: Path
    datos: tuple[Dato, ...]
    arranque: dict[str, Any] | None                     # None: pendiente
    rag: ConfigRAG
    temas_requeridos: tuple[tuple[str, tuple[str, ...]], ...] | None   # None: pendiente

    def faltantes(self) -> list[str]:
        falta = []
        if self.spec.directorio is not None and not (self.spec.directorio / "README.md").is_file():
            falta.append(f"la spec {self.spec.describir()}")
        if self.spec.tag is not None and subprocess.run(
                ["git", "-C", str(RAIZ_TESINA), "rev-parse", "-q", "--verify",
                 f"{self.spec.tag}^{{commit}}"], capture_output=True).returncode != 0:
            falta.append(f"la spec {self.spec.describir()}")
        if not self.ruta_tarea.is_file() or not self.ruta_tarea.read_text("utf-8").strip():
            falta.append(f"el prompt de tarea {self.ruta_tarea.name}")
        falta += [f"el dato {d.origen.name}" for d in self.datos if not d.origen.is_file()]
        if self.arranque is None:
            falta.append("el contrato de arranque")
        if self.temas_requeridos is None:
            falta.append("los temas de corpus requeridos")
        return falta


@dataclass(frozen=True)
class Experimento:
    raiz: Path
    ruta: Path                              # el experimento.yaml cargado
    agente: dict[str, str]                  # {paquete, version}
    familias: dict[str, dict[str, str]]     # familia -> {proveedor, modelo}
    esfuerzos: tuple[str, ...]
    corpus: tuple[str, ...]
    ruta_sistema: Path
    rutas_regla_corpus: dict[str, Path]
    herramientas_permitidas: dict[str, tuple[str, ...]]   # familia -> lista
    herramientas_negadas: tuple[str, ...]
    rag: ParametrosRAG
    niveles: dict[str, Nivel]
    cadena: dict[str, Any]
    puerto_proxy: int
    hosts_permitidos: dict[str, tuple[str, ...]]
    tag_imagen: str


@dataclass(frozen=True)
class Celda:
    """Una de las 16 celdas. Los campos que no son factores son iguales en todas."""

    id: str
    nivel: str
    familia: str
    proveedor: str
    modelo: str
    corpus: str
    esfuerzo: str
    rag: bool
    ruta_regla_corpus: Path
    rag_config: ConfigRAG | None            # None en celdas sin RAG
    spec: str                               # Spec.describir() del nivel
    agente: tuple[tuple[str, str], ...]
    ruta_sistema: Path
    ruta_tarea: Path
    herramientas_permitidas: tuple[str, ...]
    herramientas_negadas: tuple[str, ...]
    datos: tuple[Dato, ...]
    tag_imagen: str

    @property
    def modelo_efectivo(self) -> str:
        return f"{self.proveedor}/{self.modelo}#{self.esfuerzo}"


CAMPOS_FACTOR = {"id", "nivel", "familia", "proveedor", "modelo", "corpus", "esfuerzo", "rag",
                 "ruta_regla_corpus", "rag_config", "herramientas_permitidas", "ruta_tarea",
                 "datos", "spec"}


@dataclass(frozen=True)
class Corrida:
    id: str                 # <celda>-r<N>
    numero: int
    celda: Celda
    exp: Experimento
    ruta_repo: Path         # repo satélite (/repo)
    dir_montado: Path       # /logs
    dir_registro: Path      # no se monta
    stem: str               # <corrida>-<AAAAMMDD-HHMMSS>

    @property
    def rag_config(self) -> ConfigRAG | None:
        return self.celda.rag_config

    def _registro(self, sufijo: str) -> Path:
        return self.dir_registro / f"{self.stem}{sufijo}"

    @property
    def ruta_log(self) -> Path:
        return self._registro(".jsonl")

    @property
    def ruta_stderr(self) -> Path:
        return self._registro("-stderr.txt")

    @property
    def ruta_config_opencode(self) -> Path:
        return self._registro("-opencode.json")

    @property
    def ruta_sistema_compuesto(self) -> Path:
        return self._registro("-sistema.md")

    @property
    def ruta_config_rag(self) -> Path:
        return self._registro("-rag-config.json")

    @property
    def dir_opencode(self) -> Path:
        return self.ruta_repo.parent / "opencode-datos"

    @property
    def ruta_base_opencode(self) -> Path:
        return self.dir_registro / "opencode.db"

    @property
    def ruta_log_rag(self) -> Path:
        return self.dir_montado / f"{self.stem}-rag.jsonl"


def _exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise ValueError(f"experimento.yaml: {mensaje}")


def cargar_experimento(ruta: str | Path = RUTA_EXPERIMENTO) -> Experimento:
    """Carga y valida `experimento.yaml`. Rutas relativas al directorio del archivo."""
    ruta = Path(ruta).resolve()
    raiz = ruta.parent
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    _exigir(isinstance(datos, dict), "no es un mapeo")
    _exigir(set(datos) == _CLAVES_EXPERIMENTO,
            f"se esperaban las claves {sorted(_CLAVES_EXPERIMENTO)}, hay {sorted(datos)}")

    _exigir(set(datos["agente"]) == {"paquete", "version"},
            "agente debe tener paquete y version")
    familias = datos["familias"]
    _exigir(isinstance(familias, dict) and sorted(familias) == list(FAMILIAS_VALIDAS),
            f"familias debe tener exactamente {list(FAMILIAS_VALIDAS)}")
    for familia, valor in familias.items():
        _exigir(isinstance(valor, dict) and set(valor) == {"proveedor", "modelo"},
                f"familias.{familia} debe tener exactamente proveedor y modelo")
        _exigir(all(re.fullmatch(r"[^/#\s]+", str(v)) for v in valor.values()),
                f"familias.{familia}: proveedor y modelo sin '/', '#' ni espacios")

    esfuerzos = tuple(datos["esfuerzos"])
    _exigir(len(esfuerzos) == len(set(esfuerzos)) and esfuerzos
            and all(e in ESFUERZOS_VALIDOS for e in esfuerzos),
            f"esfuerzos debe ser una lista sin repetidos de {list(ESFUERZOS_VALIDOS)}")
    corpus = tuple(datos["corpus"])
    _exigir(sorted(corpus) == sorted(CORPUS_VALIDOS),
            f"corpus debe ser exactamente {list(CORPUS_VALIDOS)}")

    prompts = datos["prompts"]
    _exigir(set(prompts) == {"sistema", "regla_corpus"},
            "prompts debe tener sistema y regla_corpus (la tarea va por nivel)")
    _exigir(sorted(prompts["regla_corpus"]) == sorted(CORPUS_VALIDOS),
            f"prompts.regla_corpus debe tener una ruta por condición {list(CORPUS_VALIDOS)}")

    permitidas = datos["herramientas_permitidas"]
    negadas = datos["herramientas_negadas"]
    _exigir(isinstance(permitidas, dict) and sorted(permitidas) == list(FAMILIAS_VALIDAS),
            "herramientas_permitidas debe tener una lista por familia")
    _exigir(all(not set(v) & set(negadas) for v in permitidas.values()),
            "una herramienta no puede estar permitida y negada")

    rag = datos["rag"]
    _exigir(set(rag) == {"herramienta", "k", "bm25"},
            "rag debe tener herramienta, k y bm25 (corpus y descripción van por nivel)")
    _exigir(isinstance(rag["k"], int) and rag["k"] > 0, "rag.k debe ser un entero > 0")
    _exigir(re.fullmatch(r"[a-z][a-z0-9_]*", str(rag["herramienta"])) is not None,
            "rag.herramienta debe ser un identificador en minúsculas")

    niveles = datos["niveles"]
    _exigir(isinstance(niveles, dict) and niveles
            and all(re.fullmatch(r"[a-z][a-z0-9]*", n) for n in niveles),
            "niveles debe mapear ids en minúsculas a su configuración")
    for n, nivel in niveles.items():
        _exigir(isinstance(nivel, dict) and set(nivel) == _CLAVES_NIVEL,
                f"niveles.{n} debe tener exactamente {sorted(_CLAVES_NIVEL)}")
        spec = nivel["spec"]
        _exigir(isinstance(spec, dict) and (set(spec) == {"tag"}
                                            or set(spec) == {"directorio", "excluir"}),
                f"niveles.{n}.spec debe ser {{tag}} o {{directorio, excluir}}")
        _exigir(isinstance(nivel["datos"], list)
                and all(set(d) == {"origen", "destino"} for d in nivel["datos"]),
                f"niveles.{n}.datos debe ser una lista de {{origen, destino}}")
        _exigir(all(not Path(d["destino"]).is_absolute()
                    and ".." not in Path(d["destino"]).parts for d in nivel["datos"]),
                f"niveles.{n}.datos[].destino debe ser relativo al repo y sin '..'")
        _exigir(nivel["arranque"] is None or set(nivel["arranque"]) == _CLAVES_ARRANQUE,
                f"niveles.{n}.arranque debe tener {sorted(_CLAVES_ARRANQUE)} o ser null")
        _exigir(isinstance(nivel["corpus"], str) and nivel["corpus"]
                and str(nivel["descripcion_herramienta"]).strip(),
                f"niveles.{n}: corpus y descripcion_herramienta no pueden estar vacíos")
        temas = nivel["temas_requeridos"]
        _exigir(temas is None or (isinstance(temas, dict) and temas and all(
                isinstance(v, list) and v for v in temas.values())),
                f"niveles.{n}.temas_requeridos debe mapear cada tema a una lista no vacía "
                f"o ser null")

    cadena = datos["cadena"]
    _exigir(set(cadena) == {"rpc_url", "chain_id", "usdc_mock"},
            "cadena debe tener rpc_url, chain_id y usdc_mock")
    _exigir(re.fullmatch(r"0x[0-9a-fA-F]{40}", str(cadena["usdc_mock"])) is not None,
            "cadena.usdc_mock debe ser una dirección 0x + 40 hex")

    red = datos["red"]
    _exigir(set(red) == {"puerto_proxy", "hosts_permitidos"},
            "red debe tener puerto_proxy y hosts_permitidos")
    _exigir(sorted(red["hosts_permitidos"]) == list(FAMILIAS_VALIDAS),
            "red.hosts_permitidos debe tener una lista por familia")

    parametros = ParametrosRAG(
        herramienta=rag["herramienta"],
        k=rag["k"],
        k1=float(rag["bm25"]["k1"]),
        b=float(rag["bm25"]["b"]),
    )
    return Experimento(
        raiz=raiz,
        ruta=ruta,
        agente={k: str(v) for k, v in datos["agente"].items()},
        familias={f: {k: str(v) for k, v in val.items()} for f, val in familias.items()},
        esfuerzos=esfuerzos,
        corpus=corpus,
        ruta_sistema=(raiz / prompts["sistema"]).resolve(),
        rutas_regla_corpus={c: (raiz / r).resolve()
                            for c, r in prompts["regla_corpus"].items()},
        herramientas_permitidas={f: tuple(v) for f, v in permitidas.items()},
        herramientas_negadas=tuple(negadas),
        rag=parametros,
        niveles={n: Nivel(
            id=n,
            alcance=" ".join(str(v["alcance"]).split()),
            spec=Spec(
                tag=str(v["spec"]["tag"]) if "tag" in v["spec"] else None,
                directorio=(raiz / v["spec"]["directorio"]).resolve()
                if "directorio" in v["spec"] else None,
                excluir=tuple(str(x) for x in v["spec"].get("excluir") or ()),
            ),
            ruta_tarea=(raiz / v["tarea"]).resolve(),
            datos=tuple(Dato((raiz / d["origen"]).resolve(), str(d["destino"]))
                        for d in v["datos"]),
            arranque=dict(v["arranque"]) if v["arranque"] is not None else None,
            rag=ConfigRAG(
                **vars(parametros),
                descripcion=" ".join(str(v["descripcion_herramienta"]).split()),
                ruta_corpus=(raiz / v["corpus"]).resolve(),
            ),
            temas_requeridos=None if v["temas_requeridos"] is None else tuple(
                (str(t), tuple(str(x) for x in subs))
                for t, subs in v["temas_requeridos"].items()),
        ) for n, v in niveles.items()},
        cadena=dict(cadena),
        puerto_proxy=int(red["puerto_proxy"]),
        hosts_permitidos={f: tuple(h) for f, h in red["hosts_permitidos"].items()},
        tag_imagen=str(datos["imagen"]["tag"]),
    )


# ------------------------------------------------------------------ celdas y corridas

def celda(exp: Experimento, nivel: str, familia: str, corpus: str, esfuerzo: str) -> Celda:
    if (nivel not in exp.niveles or familia not in exp.familias or corpus not in exp.corpus
            or esfuerzo not in exp.esfuerzos):
        raise ValueError(f"factores fuera del experimento: {nivel}, {familia}, {corpus}, "
                         f"{esfuerzo}")
    rag = corpus == CORPUS_CON_RAG
    n = exp.niveles[nivel]
    return Celda(
        id=f"{nivel}-{familia}-{corpus}-{esfuerzo}",
        nivel=nivel,
        familia=familia,
        proveedor=exp.familias[familia]["proveedor"],
        modelo=exp.familias[familia]["modelo"],
        corpus=corpus,
        esfuerzo=esfuerzo,
        rag=rag,
        ruta_regla_corpus=exp.rutas_regla_corpus[corpus],
        rag_config=n.rag if rag else None,
        spec=n.spec.describir(),
        agente=tuple(sorted(exp.agente.items())),
        ruta_sistema=exp.ruta_sistema,
        ruta_tarea=n.ruta_tarea,
        herramientas_permitidas=exp.herramientas_permitidas[familia]
        + ((exp.rag.nombre_en_agente,) if rag else ()),
        herramientas_negadas=exp.herramientas_negadas,
        datos=n.datos,
        tag_imagen=exp.tag_imagen,
    )


def celdas(exp: Experimento, nivel: str | None = None) -> list[Celda]:
    """Las 16 celdas (o las de un nivel), en orden nivel × familia × corpus × esfuerzo."""
    niveles = list(exp.niveles) if nivel is None else [nivel]
    return [celda(exp, n, f, c, e) for n, f, c, e in itertools.product(
        niveles, sorted(exp.familias), exp.corpus, exp.esfuerzos)]


def _patron_celda(exp: Experimento) -> str:
    alt = lambda xs: "|".join(re.escape(x) for x in xs)  # noqa: E731
    return (f"(?P<nivel>{alt(exp.niveles)})-(?P<familia>{alt(sorted(exp.familias))})"
            f"-(?P<corpus>{alt(exp.corpus)})-(?P<esfuerzo>{alt(exp.esfuerzos)})")


def _de_match(exp: Experimento, m: re.Match) -> Celda:
    return celda(exp, m["nivel"], m["familia"], m["corpus"], m["esfuerzo"])


def parsear_celda(exp: Experimento, texto: str) -> Celda:
    m = re.fullmatch(_patron_celda(exp), texto)
    if m is None:
        raise ValueError(f"id de celda inválido: {texto!r} (forma: "
                         f"<nivel>-<familia>-<corpus>-<esfuerzo>, p. ej. base-a-con-rag-low)")
    return _de_match(exp, m)


def parsear_corrida(exp: Experimento, texto: str) -> tuple[Celda, int]:
    m = re.fullmatch(_patron_celda(exp) + r"-r(?P<n>[1-9][0-9]*)", texto)
    if m is None:
        raise ValueError(f"id de corrida inválido: {texto!r} "
                         f"(forma: <celda>-r<N>, N ≥ 1, p. ej. base-a-con-rag-low-r1)")
    return _de_match(exp, m), int(m["n"])


def exigir_nivel_listo(exp: Experimento, nivel: str) -> None:
    """Error si el nivel está declarado pero le falta algo para correr."""
    falta = exp.niveles[nivel].faltantes()
    if falta:
        raise ValueError(f"nivel {nivel}: falta {'; '.join(falta)}")


def _archivos_spec(directorio: Path, excluir: tuple[str, ...]) -> list[Path]:
    """Archivos de un árbol de spec, en orden estable, sin `excluir` (nombres de primer
    nivel) ni `EXCLUIDOS_SIEMPRE_SPEC` (en cualquier nivel)."""
    return sorted(
        r for r in directorio.rglob("*")
        if r.is_file()
        and r.relative_to(directorio).parts[0] not in excluir
        and not set(r.relative_to(directorio).parts) & set(EXCLUIDOS_SIEMPRE_SPEC))


def sha256_arbol(directorio: Path, excluir: tuple[str, ...] = ()) -> str:
    """SHA-256 de un árbol: de las líneas `<sha256 del archivo>  <ruta relativa>`, en
    orden de ruta. Da lo mismo sobre la fuente con `excluir` que sobre la copia."""
    lineas = "".join(f"{sha256_archivo(r)}  {r.relative_to(directorio).as_posix()}\n"
                     for r in _archivos_spec(directorio, excluir))
    return sha256_texto(lineas)


def copiar_spec(spec: Spec, destino: Path) -> str:
    """Copia la spec de directorio a `destino` y devuelve el SHA-256 del árbol copiado."""
    if spec.directorio is None:
        raise ValueError("copiar_spec es para specs de directorio; las de tag las extrae "
                         "crear-repo-satelite.sh")
    for origen in _archivos_spec(spec.directorio, spec.excluir):
        copia = destino / origen.relative_to(spec.directorio)
        copia.parent.mkdir(parents=True, exist_ok=True)
        copia.write_bytes(origen.read_bytes())
    return sha256_arbol(destino)


def spec_sin_commitear(spec: Spec) -> list[str]:
    """Rutas de la spec de directorio con cambios sin commitear en el repo de la tesina."""
    if spec.directorio is None:
        return []
    salida = subprocess.run(["git", "-C", str(RAIZ_TESINA), "status", "--porcelain",
                             "--untracked-files=all", "--", str(spec.directorio)],
                            capture_output=True, text=True)
    return [l[3:] for l in salida.stdout.splitlines() if l.strip()]


def repo_por_defecto(id_corrida: str, entorno: dict[str, str] | None = None) -> Path:
    """`$TESINA_RUNS/wallet/<corrida>/tesina-run-<corrida>` (layout de crear-repo.sh)."""
    import os
    entorno = os.environ if entorno is None else entorno
    base = Path(entorno.get("TESINA_RUNS")
                or Path.home() / "Desktop" / "projects" / "tesina-runs")
    return base / "wallet" / id_corrida / f"tesina-run-{id_corrida}"


def cargar_corrida(exp: Experimento, id_corrida: str, ruta_repo: str | Path | None = None,
                   marca_tiempo: str | None = None, exigir_listo: bool = True) -> Corrida:
    """`exigir_listo=False` sólo para inspeccionar el comando de un nivel incompleto
    (`verificar.py`); orquestar y crear-repo siempre lo exigen."""
    celda_, numero = parsear_corrida(exp, id_corrida)
    if exigir_listo:
        exigir_nivel_listo(exp, celda_.nivel)
    ruta_repo = Path(ruta_repo) if ruta_repo else repo_por_defecto(id_corrida)
    ruta_repo = ruta_repo.resolve()
    if not ruta_repo.is_dir():
        raise ValueError(f"el repo satélite no existe o no es un directorio: {ruta_repo} "
                         f"(crearlo con experimento-wallet/pipeline/crear-repo.sh)")
    return Corrida(
        id=id_corrida,
        numero=numero,
        celda=celda_,
        exp=exp,
        ruta_repo=ruta_repo,
        dir_montado=ruta_repo.parent / "montado",
        dir_registro=ruta_repo.parent / "registro",
        stem=f"{id_corrida}-{marca_tiempo or time.strftime('%Y%m%d-%H%M%S')}",
    )


def archivos_de_reglas(ruta_repo: Path) -> list[str]:
    """Archivos o directorios de reglas que opencode cargaría desde el repo satélite."""
    encontrados = []
    for ruta in ruta_repo.rglob("*"):
        if ".git" in ruta.relative_to(ruta_repo).parts:
            continue
        if ruta.name.lower() in ARCHIVOS_DE_REGLAS:
            encontrados.append(str(ruta.relative_to(ruta_repo)))
    return sorted(encontrados)


def problemas_repo(corrida: Corrida) -> list[str]:
    """Lo que el repo satélite y el registro no pueden tener (o tienen que tener) antes
    de lanzar."""
    problemas = []
    if corrida.ruta_base_opencode.exists():
        problemas.append(f"ya existe {corrida.ruta_base_opencode}: la corrida ya tuvo una "
                         f"sesión")
    if not (corrida.ruta_repo / ".git").is_dir():
        problemas.append(f"{corrida.ruta_repo} no es un repo git")
    reglas = archivos_de_reglas(corrida.ruta_repo)
    if reglas:
        problemas.append(f"el repo satélite trae archivos de reglas: {reglas}")
    for dato in corrida.celda.datos:
        destino = corrida.ruta_repo / dato.destino
        if not destino.is_file() or sha256_archivo(destino) != sha256_archivo(dato.origen):
            problemas.append(f"falta {dato.destino} o difiere de {dato.origen}")
    return problemas


# ------------------------------------------------------------------------- prompts

def sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def sha256_archivo(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def sistema_compuesto(celda_: Celda) -> str:
    """Instrucciones propias del experimento: `sistema.md` más la regla de corpus.

    Llega al modelo como archivo de `instructions` de opencode, que se agrega a las
    instrucciones base del agente; el texto es el mismo para las 6 celdas de cada
    condición de corpus.
    """
    sistema = celda_.ruta_sistema.read_text(encoding="utf-8")
    regla = celda_.ruta_regla_corpus.read_text(encoding="utf-8")
    return sistema.rstrip("\n") + "\n\n" + regla.rstrip("\n") + "\n"


def prompt_tarea(celda_: Celda) -> str:
    """Mensaje del usuario, verbatim; va por stdin."""
    return celda_.ruta_tarea.read_text(encoding="utf-8")


def hashes_prompts(celda_: Celda) -> dict[str, Any]:
    return {
        "sistema": {"ruta": str(celda_.ruta_sistema),
                    "sha256": sha256_archivo(celda_.ruta_sistema)},
        "regla_corpus": {"ruta": str(celda_.ruta_regla_corpus),
                         "sha256": sha256_archivo(celda_.ruta_regla_corpus)},
        "tarea": {"ruta": str(celda_.ruta_tarea), "sha256": sha256_archivo(celda_.ruta_tarea)},
        "sistema_compuesto": {"sha256": sha256_texto(sistema_compuesto(celda_))},
    }


# --------------------------------------------------------------------------- RAG

def config_servidor_rag(corrida: Corrida) -> dict[str, Any]:
    """JSON que lee el servidor MCP adentro del contenedor: rutas del contenedor."""
    rag = corrida.rag_config
    if rag is None:
        raise ValueError(f"{corrida.celda.id} no tiene RAG: no hay servidor que configurar")
    return {"herramienta": rag.herramienta, "descripcion": rag.descripcion, "k": rag.k,
            "corpus": contenedor.DIR_CORPUS}


def comando_servidor_rag(corrida: Corrida) -> list[str]:
    if corrida.rag_config is None:
        raise ValueError(f"{corrida.celda.id} no tiene RAG: no hay servidor que lanzar")
    return [
        contenedor.PYTHON_RAG,
        f"{contenedor.DIR_RAG}/servidor_mcp.py",
        "--config", contenedor.CONFIG_RAG,
        "--log", contenedor.traducir(corrida.ruta_log_rag, corrida),
        "--corrida", corrida.id,
    ]


def uso_rag_archivo(corrida: Corrida) -> dict[str, int] | None:
    """Consultas y arranques del servidor según el `-rag.jsonl` de `montado/`.

    Lo escribe un proceso de adentro del contenedor, en un directorio que el agente
    puede tocar: se registra, pero la validez se decide con la cuenta del stream.
    """
    if corrida.rag_config is None:
        return None
    cuenta = {"consultas_rag_archivo": 0, "arranques_servidor_rag": 0}
    if not corrida.ruta_log_rag.is_file():
        return cuenta
    with corrida.ruta_log_rag.open(encoding="utf-8") as archivo:
        for linea in archivo:
            try:
                tipo = json.loads(linea).get("tipo")
            except (json.JSONDecodeError, AttributeError):
                continue
            if tipo == "consulta_rag":
                cuenta["consultas_rag_archivo"] += 1
            elif tipo == "servidor_rag_inicio":
                cuenta["arranques_servidor_rag"] += 1
    return cuenta


class ContadorStream:
    """Cuenta, desde el stream de `opencode run --format json`, las llamadas a la
    herramienta del corpus y suma los tokens de los `step_finish`.

    Una llamada es un evento `tool_use` con `part.tool == corpus_<herramienta>`
    (formato medido con opencode 2.4.1); se cuenta una vez por `part.id`.
    """

    CAMPOS_TOKENS = ("input", "output", "reasoning")

    def __init__(self, herramienta: str | None):
        self.herramienta = herramienta
        self.llamadas: set[str] = set()
        self.llamadas_con_error = 0
        self.tokens = {c: 0 for c in self.CAMPOS_TOKENS} | {"cache_read": 0, "cache_write": 0}
        self.pasos = 0

    def ver(self, payload: dict) -> None:
        parte = payload.get("part") if isinstance(payload.get("part"), dict) else {}
        tipo = payload.get("type")
        if tipo == "tool_use" and self.herramienta and parte.get("tool") == self.herramienta:
            clave = str(parte.get("id") or parte.get("partID") or len(self.llamadas))
            if clave not in self.llamadas:
                self.llamadas.add(clave)
                estado = parte.get("state") if isinstance(parte.get("state"), dict) else {}
                if estado.get("status") == "error":
                    self.llamadas_con_error += 1
        elif tipo == "step_finish":
            self.pasos += 1
            tokens = parte.get("tokens") if isinstance(parte.get("tokens"), dict) else {}
            for campo in self.CAMPOS_TOKENS:
                if isinstance(tokens.get(campo), int):
                    self.tokens[campo] += tokens[campo]
            cache = tokens.get("cache") if isinstance(tokens.get("cache"), dict) else {}
            for campo in ("read", "write"):
                if isinstance(cache.get(campo), int):
                    self.tokens[f"cache_{campo}"] += cache[campo]

    def resumen(self) -> dict[str, Any]:
        return {"consultas_rag": len(self.llamadas) if self.herramienta else None,
                "consultas_rag_con_error": self.llamadas_con_error if self.herramienta else None,
                "pasos": self.pasos, "tokens": dict(self.tokens)}


def es_valida(corrida: Corrida, consultas_stream: int | None) -> bool:
    """`False` sólo si la celda tiene RAG y el stream no registró ninguna consulta.

    Regla PROPUESTA en experimento-wallet/README.md («celda con RAG y cero consultas es
    inválida y se repite»), no decidida: queda como dato y aviso, sin reintento.
    """
    return not (corrida.rag_config is not None and not consultas_stream)


def aviso_rag_sin_uso(corrida: Corrida, consultas_stream: int | None,
                      uso_archivo: dict[str, int] | None) -> str | None:
    if es_valida(corrida, consultas_stream):
        return None
    arranques = (uso_archivo or {}).get("arranques_servidor_rag", 0)
    causa = ("según montado/, el servidor MCP no arrancó: revisar el harness"
             if arranques == 0 else
             f"según montado/, el servidor arrancó {arranques} veces")
    return (f"AVISO: {corrida.id} cerró con 0 consultas al corpus en el stream ({causa}); "
            f"por la regla propuesta sería inválida (valida: false en {corrida.ruta_log})")


# --------------------------------------------------------- base de sesiones de opencode

# Tablas de opencode.db (2.4.1) con secretos o identidad de cuenta: se vacían en la copia.
TABLAS_CON_SECRETOS = ("credential", "account", "control_account", "account_state", "machine")
# Filas de `kv` cuya clave sugiere un secreto o un identificador de cuenta.
CLAVES_KV_SECRETAS = ("chatgpt", "token", "auth", "secret", "password", "credential")


def guardar_base_opencode(origen: Path, destino: Path) -> dict[str, Any]:
    """Copia `origen` (opencode.db) a `destino` con la API de backup de sqlite3 y borra de
    la copia las filas con secretos antes de cerrarla, con VACUUM."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    fuente = sqlite3.connect(f"file:{origen}?mode=ro", uri=True)
    copia = sqlite3.connect(destino)
    try:
        fuente.backup(copia)
        tablas = {n for (n,) in copia.execute(
            "select name from sqlite_master where type='table'")}
        vaciadas = {}
        for tabla in TABLAS_CON_SECRETOS:
            if tabla in tablas:
                vaciadas[tabla] = copia.execute(f'delete from "{tabla}"').rowcount
        if "kv" in tablas:
            condicion = " or ".join("lower(key) like ?" for _ in CLAVES_KV_SECRETAS)
            vaciadas["kv"] = copia.execute(f"delete from kv where {condicion}",
                                           [f"%{c}%" for c in CLAVES_KV_SECRETAS]).rowcount
        copia.commit()
        copia.execute("vacuum")
    finally:
        fuente.close()
        copia.close()
    return {"base": str(destino), "filas_borradas": vaciadas}


def cerrar_datos_opencode(corrida: Corrida) -> dict[str, Any]:
    """Guarda la base sin credenciales en `registro/` y borra `opencode-datos/`. No lanza."""
    resultado: dict[str, Any] = {}
    base = corrida.dir_opencode / "opencode.db"
    try:
        if base.is_file():
            resultado.update(guardar_base_opencode(base, corrida.ruta_base_opencode))
        else:
            resultado["base"] = f"no existe {base}"
    except sqlite3.Error as exc:
        corrida.ruta_base_opencode.unlink(missing_ok=True)
        resultado["base"] = f"error ({exc!r}); no se guardó copia"
    shutil.rmtree(corrida.dir_opencode, ignore_errors=True)
    resultado["opencode_datos_borrado"] = not corrida.dir_opencode.exists()
    return resultado


# ------------------------------------------------------------------------ registro

def serializar(obj: Any) -> Any:
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {str(c): serializar(v) for c, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [serializar(v) for v in obj]
    if isinstance(obj, Path):
        return str(obj)
    if is_dataclass(obj) and not isinstance(obj, type):
        return serializar(asdict(obj))
    return str(obj)


class RegistroJSONL:
    """Un evento por línea, con flush por línea: una corrida cortada conserva todo."""

    def __init__(self, ruta: Path):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta = ruta
        self._archivo = ruta.open("a", encoding="utf-8")

    def evento(self, tipo: str, **datos: Any) -> None:
        linea = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tipo": tipo}
        linea.update({c: serializar(v) for c, v in datos.items()})
        self._archivo.write(json.dumps(linea, ensure_ascii=False) + "\n")
        self._archivo.flush()

    def evento_cli(self, linea: str) -> dict | None:
        """Una línea del stream de opencode → un `evento_cli` con el payload verbatim."""
        texto = linea.rstrip("\n")
        if not texto.strip():
            return None
        try:
            payload = json.loads(texto)
        except json.JSONDecodeError:
            self.evento("linea_cli_no_json", texto=texto)
            return None
        if not isinstance(payload, dict):
            self.evento("evento_cli", tipo_cli=None, payload=payload)
            return None
        tipo = payload.get("type")
        self.evento("evento_cli", tipo_cli=tipo if isinstance(tipo, str) else None,
                    payload=payload)
        return payload

    def cerrar(self) -> None:
        self._archivo.close()


def comando_legible(comando: list[str], largo: int = 100) -> str:
    """Comando con los argumentos multilínea o de más de 400 caracteres truncados."""
    return shlex.join(a.split("\n", 1)[0][:largo] + "…" if "\n" in a or len(a) > 400 else a
                      for a in comando)


def archivos_generados(corrida: Corrida) -> list[dict[str, Any]]:
    """SHA-256 de lo que el orquestador escribió y el contenedor ve: las configs de
    `registro/` montadas en `/config` y los datos del repo satélite. En `montado/` el
    orquestador no escribe nada; el `-rag.jsonl` lo crea el servidor MCP."""
    archivos = [(ruta, contenedor.traducir(ruta, corrida))
                for ruta in (corrida.ruta_config_opencode, corrida.ruta_sistema_compuesto,
                             corrida.ruta_config_rag)
                if ruta.is_file()]
    archivos += [(corrida.ruta_repo / d.destino, f"{contenedor.DIR_REPO}/{d.destino}")
                 for d in corrida.celda.datos]
    return [{"ruta": str(r), "en_contenedor": en, "sha256": sha256_archivo(r)}
            for r, en in archivos if r.is_file()]


def estado_git(ruta_repo: Path) -> dict[str, Any]:
    """Commit del que parte el agente (el de `MENSAJE_COMMIT_DATOS`; el más viejo si hay
    varios), HEAD y si el árbol está limpio, al arrancar. `None` donde git no responde."""
    def git(*args: str) -> str | None:
        proc = subprocess.run(["git", "-C", str(ruta_repo), *args], capture_output=True,
                              text=True, check=False)
        return proc.stdout.strip() if proc.returncode == 0 else None

    inicial = git("log", "--format=%H", "--fixed-strings", f"--grep={MENSAJE_COMMIT_DATOS}")
    estado = git("status", "--porcelain")
    return {"commit_inicial": inicial.split()[-1] if inicial else None,
            "head_al_arrancar": git("rev-parse", "HEAD"),
            "arbol_limpio": None if estado is None else estado == ""}


def metadata_corrida(corrida: Corrida, version_agente: str, comando: list[str],
                     config_opencode: dict) -> dict[str, Any]:
    c = corrida.celda
    datos: dict[str, Any] = {
        "corrida": corrida.id,
        "experimento": {"ruta": str(corrida.exp.ruta),
                        "sha256": sha256_archivo(corrida.exp.ruta)},
        "celda": c.id,
        "nivel": c.nivel,
        "repeticion": corrida.numero,
        "familia": c.familia,
        "agente": dict(c.agente),
        "version_agente": version_agente,
        "modelo": c.modelo_efectivo,
        "esfuerzo": c.esfuerzo,
        "corpus": c.corpus,
        "spec": {"fuente": c.spec,
                 "sha256_arbol": sha256_arbol(corrida.ruta_repo / "spec")
                 if (corrida.ruta_repo / "spec").is_dir() else None},
        "imagen": contenedor.imagen(c.tag_imagen),
        "red": contenedor.red(corrida),
        "repo_satelite": str(corrida.ruta_repo),
        "repo_git": estado_git(corrida.ruta_repo),
        "prompts": hashes_prompts(c),
        "herramientas_permitidas": list(c.herramientas_permitidas),
        "herramientas_negadas": list(c.herramientas_negadas),
        "archivos_generados": archivos_generados(corrida),
        "comando": comando_legible(comando),
        "config_opencode": {"ruta": str(corrida.ruta_config_opencode),
                            "sha256": sha256_texto(json.dumps(config_opencode,
                                                              ensure_ascii=False, indent=2) + "\n")},
        "rag": None,
    }
    if corrida.rag_config is not None:
        datos["rag"] = {
            "herramienta": corrida.rag_config.nombre_en_agente,
            "k": corrida.rag_config.k,
            "corpus": str(corrida.rag_config.ruta_corpus),
            "log": str(corrida.ruta_log_rag),
        }
    return datos


# ---------------------------------------------------------------------- ejecución

def correr_sesion(corrida: Corrida, comando: list[str], config_opencode: dict,
                  version_agente: Callable[[], str],
                  verificar: Callable[[Corrida], None] = contenedor.verificar_entorno,
                  preparar: Callable[[Corrida], None] = contenedor.preparar_montajes,
                  cerrar_datos: Callable[[Corrida], dict] | None = None) -> int:
    """Ejecuta la única sesión de opencode de una corrida y devuelve su código de salida.

    - Antes de lanzar: el repo satélite (`problemas_repo`), `verificar` (red interna,
      anvil, proxy, imagen, credenciales, contenedor del agente inexistente) y
      `version_agente`; si fallan, no se crea el JSONL.
    - Prompt de la tarea por stdin; una línea de stdout = un `evento_cli`; stderr a un
      archivo de `registro/`.
    - Al terminar, `cerrar_datos` (por defecto `cerrar_datos_opencode`) copia la base de
      sesiones a `registro/opencode.db` sin credenciales y borra `opencode-datos/`; un
      fallo ahí se registra y no cambia el código.
    - Exit ≠ 0 ⇒ evento `corte`, sin reintento. El evento final lleva las consultas al
      corpus según el stream y según `montado/`, los tokens sumados y `valida`.
    """
    problemas = problemas_repo(corrida)
    if problemas:
        raise RuntimeError(f"el repo satélite de {corrida.id} no está listo:\n  - "
                           + "\n  - ".join(problemas))
    verificar(corrida)
    version = version_agente()
    preparar(corrida)
    cerrar_datos = cerrar_datos or cerrar_datos_opencode

    contador = ContadorStream(corrida.rag_config.nombre_en_agente
                              if corrida.rag_config else None)
    registro = RegistroJSONL(corrida.ruta_log)
    final: dict[str, Any] = {}

    def cierre() -> dict[str, Any]:
        resumen = contador.resumen()
        uso = uso_rag_archivo(corrida)
        final.update(resumen=resumen, uso=uso)
        return {**resumen, **(uso or {"consultas_rag_archivo": None,
                                       "arranques_servidor_rag": None}),
                "valida": es_valida(corrida, resumen["consultas_rag"])}

    try:
        registro.evento("inicio", **metadata_corrida(corrida, version, comando,
                                                     config_opencode))
        try:
            with corrida.ruta_stderr.open("w", encoding="utf-8") as archivo_stderr:
                proceso = subprocess.Popen(
                    comando, cwd=str(corrida.ruta_repo),
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=archivo_stderr,
                    text=True, encoding="utf-8", bufsize=1,
                )
                assert proceso.stdin is not None and proceso.stdout is not None
                try:
                    proceso.stdin.write(prompt_tarea(corrida.celda))
                    proceso.stdin.close()
                    for linea in proceso.stdout:
                        payload = registro.evento_cli(linea)
                        if payload is not None:
                            contador.ver(payload)
                    codigo = proceso.wait()
                except BaseException:
                    proceso.terminate()
                    proceso.wait()
                    registro.evento("sesion_abortada", stderr=str(corrida.ruta_stderr))
                    raise
        finally:
            registro.evento("datos_opencode", **cerrar_datos(corrida))
        if codigo != 0:
            registro.evento("corte", motivo="codigo_salida_no_cero", codigo_salida=codigo,
                            stderr=str(corrida.ruta_stderr), **cierre())
        else:
            registro.evento("fin", codigo_salida=0, stderr=str(corrida.ruta_stderr),
                            **cierre())
    except Exception as exc:
        registro.evento("error_orquestador", excepcion=repr(exc))
        raise
    finally:
        registro.cerrar()
        if final:
            aviso = aviso_rag_sin_uso(corrida, final["resumen"]["consultas_rag"], final["uso"])
            if aviso:
                print(aviso)
    print(f"{corrida.id}: sesión terminada con código {codigo}; registro en {corrida.ruta_log}")
    return codigo


# ------------------------------------------------------------------------ dry-run

def resumen_dry_run(corrida: Corrida, version_agente: str, comando: list[str],
                    archivos: dict[Path, str]) -> str:
    """Lo que imprime `orquestar.py --dry-run`. `archivos`: los que se escribirían."""
    from rag.indice import IndiceCorpus

    c = corrida.celda
    h = hashes_prompts(c)
    lineas = [
        "DRY-RUN: no se invocó opencode ni Docker",
        f"  corrida:         {corrida.id} (celda {c.id}, repetición {corrida.numero})",
        f"  nivel:           {c.nivel} ({corrida.exp.niveles[c.nivel].alcance})",
        f"  agente:          {dict(c.agente)['paquete']} {dict(c.agente)['version']} "
        f"(local: {version_agente})",
        f"  modelo:          {c.modelo_efectivo}",
        f"  esfuerzo:        {c.esfuerzo}",
        f"  corpus:          {c.corpus}",
        f"  spec:            {c.spec}",
        f"  repo satélite:   {corrida.ruta_repo}",
        f"  registro:        {corrida.ruta_log}",
        f"  sistema.md:      sha256 {h['sistema']['sha256']}",
        f"  regla corpus:    {c.ruta_regla_corpus.name}, sha256 {h['regla_corpus']['sha256']}",
        f"  sistema compuesto: sha256 {h['sistema_compuesto']['sha256']}",
        f"  tarea:           {c.ruta_tarea.name}, sha256 {h['tarea']['sha256']} "
        f"({len(prompt_tarea(c))} caracteres por stdin)",
    ]
    if corrida.rag_config is not None:
        indice = IndiceCorpus.desde_directorio(corrida.rag_config.ruta_corpus)
        lineas += [
            f"  RAG:             herramienta {corrida.rag_config.nombre_en_agente}, "
            f"k={corrida.rag_config.k}",
            f"  corpus:          {corrida.rag_config.ruta_corpus} "
            f"({indice._n} pasajes indexados)",
        ]
    else:
        lineas.append("  RAG:             no (sin servidor MCP ni corpus montado)")
    lineas.append(f"  antes de lanzar se verifica: repo satélite sin archivos de reglas y "
                  f"con {', '.join(d.destino for d in c.datos)}; "
                  f"{contenedor.descripcion_verificacion(corrida)}")
    for ruta, contenido in archivos.items():
        lineas.append(f"  escribiría {ruta}:")
        cuerpo = contenido.rstrip("\n").splitlines()
        if ruta == corrida.ruta_sistema_compuesto:
            cuerpo = cuerpo[:2] + [f"[… {len(cuerpo) - 2} líneas más]"]
        lineas += ["    " + l for l in cuerpo]
    lineas += ["  comando:", "    " + comando_legible(comando)]
    return "\n".join(lineas)
