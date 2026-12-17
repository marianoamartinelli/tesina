"""Núcleo del pipeline de generación del experimento de nodo Monero (ADR-034).

Lo que no depende de opencode ni de Docker vive acá: carga y validación de
`experimento.yaml`, enumeración de las 8 celdas (4 de `nodo`, 4 de `plan`), ids de
celda y de corrida, layout de disco, composición de prompts con sus SHA-256, validación
de `datos/arranque.json`, registro JSONL, conteo de consultas al corpus y el bucle que
ejecuta la sesión. La línea de comandos y la config de opencode las arma `cli.py`; la
envoltura `docker run`, `contenedor.py`.

Layout de una corrida (`$TESINA_RUNS/monero/<corrida>/`):

    tesina-run-<corrida>/   repo satélite → /repo (rw)
    montado/                → /logs (rw): sólo el `-rag.jsonl` del servidor MCP
    registro/               no se monta: JSONL del orquestador, stderr, configs,
                            opencode.db sin credenciales, proxy.jsonl, p2p/, rpc/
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
import string
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Callable

import yaml

import contenedor

RAIZ = Path(__file__).resolve().parent
# `TESINA_EXPERIMENTO` apunta a otra config (los tests la usan para probar variantes sin
# tocar la real); la ruta y el SHA-256 de la usada quedan en `inicio`.
RUTA_EXPERIMENTO = Path(os.environ.get("TESINA_EXPERIMENTO") or RAIZ / "experimento.yaml")
RUTA_RAG = RAIZ / "rag"
RAIZ_TESINA = RAIZ.parent.parent

ESFUERZOS_VALIDOS = ("low", "medium", "high", "xhigh", "max")
# `q` es qwen4 (basalt, proveedor OpenAI-compatible) para la variante off-the-grid del
# experimento (`experimento-qwen4.yaml`, corrida descartable del 2026-12-15). La config
# real sólo usa celdas de `a` y `b`.
FAMILIAS_VALIDAS = ("a", "b", "q")
TIPOS = ("nodo", "plan")
CONTEXTO_CON_CORPUS = "con-corpus"

# Nombre del servidor MCP del corpus. opencode expone sus herramientas como
# `<servidor>_<herramienta>` (`corpus_consultar_corpus`, medido el 2026-11-23).
SERVIDOR_MCP = "corpus"

# Archivos de reglas que opencode carga del proyecto o de sus padres. El repo satélite
# no puede traer ninguno.
ARCHIVOS_DE_REGLAS = ("opencode.json", "opencode.jsonc", "agents.md", "claude.md",
                      "claude.local.md", ".opencode", ".claude", ".agents")

# Mensaje fijo del commit con el que crear-repo.sh deja listo el repo satélite (con
# `datos/arranque.json` en `nodo`, vacío en `plan`): es el punto de partida del agente.
MENSAJE_COMMIT_INICIAL = "inicio: estado provisto por el experimento"

# Marcadores `{{NOMBRE}}` que un prompt trae mientras le falta un dato (p. ej. el módulo
# de RandomX en tarea-nodo.md). Una celda con un marcador sin completar no corre.
PATRON_MARCADOR = re.compile(r"\{\{[A-Z0-9_]+\}\}")

_CLAVES_EXPERIMENTO = {"agente", "familias", "herramientas_permitidas",
                       "herramientas_negadas", "experimentos", "rag", "red", "imagen"}
_CLAVES_TIPO = {"descripcion", "formato_id", "familias", "contextos", "esfuerzos",
                "prompts", "negadas_extra", "nodo_referencia", "arranque", "entregable",
                "requeridos_en_tarea"}
_CLAVES_ARRANQUE = {"script", "atras", "destino", "red", "bloques"}
_CLAVES_RAG = {"herramienta", "k", "bm25", "corpus", "descripcion_herramienta",
               "temas_requeridos"}
_RE_HEX64 = re.compile(r"[0-9a-f]{64}")
_RE_HEX32 = re.compile(r"[0-9a-f]{32}")


# --------------------------------------------------------------------------- config

@dataclass(frozen=True)
class ConfigRAG:
    herramienta: str
    k: int
    k1: float
    b: float
    descripcion: str
    ruta_corpus: Path                       # en el host
    temas_requeridos: tuple[tuple[str, tuple[str, ...]], ...] | None   # None: pendiente

    @property
    def nombre_en_agente(self) -> str:
        return f"{SERVIDOR_MCP}_{self.herramienta}"


@dataclass(frozen=True)
class Arranque:
    """`datos/arranque.json`: lo genera `script` al crear el repo satélite."""
    script: Path            # en el host
    atras: int
    destino: str            # relativo a la raíz del repo satélite
    red: str
    bloques: int


@dataclass(frozen=True)
class TipoExperimento:
    id: str                                 # nodo | plan
    descripcion: str
    formato_id: str
    familias: tuple[str, ...]
    contextos: tuple[str, ...]
    esfuerzos: tuple[str, ...]
    ruta_sistema: Path
    rutas_regla_contexto: dict[str, Path]
    ruta_tarea: Path
    negadas_extra: tuple[str, ...]
    nodo_referencia: bool
    arranque: Arranque | None
    entregable: str | None
    requeridos_en_tarea: tuple[str, ...]


@dataclass(frozen=True)
class Experimento:
    raiz: Path
    ruta: Path                              # el experimento.yaml cargado
    agente: dict[str, str]                  # {paquete, version}
    familias: dict[str, dict[str, str]]     # familia -> {proveedor, modelo}
    config_providers: dict[str, dict | None]  # familia -> bloque `provider` extra de
                                              # opencode.json (None si la familia no trae)
    herramientas_permitidas: dict[str, tuple[str, ...]]
    herramientas_negadas: tuple[str, ...]
    tipos: dict[str, TipoExperimento]
    rag: ConfigRAG
    puerto_proxy: int
    hosts_permitidos: dict[str, tuple[str, ...]]
    alias_nodo_referencia: str
    puerto_nodo_referencia: int
    alias_rpc: str
    puerto_rpc: int
    tag_imagen: str


@dataclass(frozen=True)
class Celda:
    """Una de las 8 celdas. Dentro de un experimento, los campos que no son factores
    (`CAMPOS_FACTOR`) son iguales en todas sus celdas."""

    id: str
    tipo: str
    familia: str
    proveedor: str
    modelo: str
    contexto: str
    esfuerzo: str
    rag: bool
    ruta_regla_contexto: Path
    rag_config: ConfigRAG | None            # None en celdas sin corpus
    herramientas_permitidas: tuple[str, ...]
    herramientas_negadas: tuple[str, ...]
    ruta_sistema: Path
    ruta_tarea: Path
    arranque: Arranque | None
    nodo_referencia: bool
    entregable: str | None
    agente: tuple[tuple[str, str], ...]
    tag_imagen: str
    config_provider: dict | None = None     # bloque `provider` de opencode.json de la
                                            # familia (None si no trae)

    @property
    def modelo_efectivo(self) -> str:
        return f"{self.proveedor}/{self.modelo}#{self.esfuerzo}"


CAMPOS_FACTOR = {"id", "familia", "proveedor", "modelo", "contexto", "esfuerzo", "rag",
                 "ruta_regla_contexto", "rag_config", "herramientas_permitidas"}
# Iguales en las 8 celdas, sin importar el experimento.
CAMPOS_COMUNES = {"agente", "tag_imagen"}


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

    @property
    def dir_p2p(self) -> Path:
        """Captura de p2p-gen-<corrida> (la escribe ese contenedor)."""
        return self.dir_registro / "p2p"

    @property
    def dir_rpc(self) -> Path:
        """Captura de rpc-gen-<corrida> (la escribe ese contenedor)."""
        return self.dir_registro / "rpc"


def _exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise ValueError(f"experimento.yaml: {mensaje}")


def _campos_formato(formato: str) -> set[str]:
    return {c for _, c, _, _ in string.Formatter().parse(formato) if c}


def _cargar_tipo(t: str, v: dict, raiz: Path, familias: dict) -> TipoExperimento:
    _exigir(isinstance(v, dict) and set(v) == _CLAVES_TIPO,
            f"experimentos.{t} debe tener exactamente {sorted(_CLAVES_TIPO)}")
    _exigir(all(f in familias for f in v["familias"]) and v["familias"],
            f"experimentos.{t}.familias debe ser una lista no vacía de {list(familias)}")
    _exigir(v["esfuerzos"] and all(e in ESFUERZOS_VALIDOS for e in v["esfuerzos"]),
            f"experimentos.{t}.esfuerzos debe ser una lista de {list(ESFUERZOS_VALIDOS)}")
    contextos = tuple(v["contextos"])
    _exigir(len(contextos) == 2 and CONTEXTO_CON_CORPUS in contextos,
            f"experimentos.{t}.contextos: dos condiciones, una de ellas {CONTEXTO_CON_CORPUS}")
    for nombre, valores in (("familias", v["familias"]), ("contextos", contextos),
                            ("esfuerzos", v["esfuerzos"])):
        _exigir(len(valores) == len(set(valores)), f"experimentos.{t}.{nombre} con repetidos")
    # Cada factor con más de un nivel tiene que aparecer en el id: si no, dos celdas
    # tendrían el mismo id.
    campos = _campos_formato(str(v["formato_id"]))
    _exigir(campos <= {"familia", "contexto", "esfuerzo"},
            f"experimentos.{t}.formato_id sólo puede usar {{familia}}, {{contexto}} y "
            f"{{esfuerzo}}")
    for nombre, valores in (("familia", v["familias"]), ("contexto", contextos),
                            ("esfuerzo", v["esfuerzos"])):
        _exigir(len(valores) == 1 or nombre in campos,
                f"experimentos.{t}.formato_id tiene que incluir {{{nombre}}}")
    prompts = v["prompts"]
    _exigir(set(prompts) == {"sistema", "regla_contexto", "tarea"},
            f"experimentos.{t}.prompts debe tener sistema, regla_contexto y tarea")
    _exigir(sorted(prompts["regla_contexto"]) == sorted(contextos),
            f"experimentos.{t}.prompts.regla_contexto: una ruta por contexto")
    arranque = v["arranque"]
    _exigir(arranque is None or set(arranque) == _CLAVES_ARRANQUE,
            f"experimentos.{t}.arranque debe tener {sorted(_CLAVES_ARRANQUE)} o ser null")
    if arranque is not None:
        _exigir(not Path(arranque["destino"]).is_absolute()
                and ".." not in Path(arranque["destino"]).parts,
                f"experimentos.{t}.arranque.destino relativo al repo y sin '..'")
    _exigir(isinstance(v["nodo_referencia"], bool),
            f"experimentos.{t}.nodo_referencia debe ser true o false")
    return TipoExperimento(
        id=t,
        descripcion=" ".join(str(v["descripcion"]).split()),
        formato_id=str(v["formato_id"]),
        familias=tuple(v["familias"]),
        contextos=contextos,
        esfuerzos=tuple(v["esfuerzos"]),
        ruta_sistema=(raiz / prompts["sistema"]).resolve(),
        rutas_regla_contexto={c: (raiz / r).resolve()
                              for c, r in prompts["regla_contexto"].items()},
        ruta_tarea=(raiz / prompts["tarea"]).resolve(),
        negadas_extra=tuple(v["negadas_extra"] or ()),
        nodo_referencia=v["nodo_referencia"],
        arranque=None if arranque is None else Arranque(
            script=(raiz / arranque["script"]).resolve(), atras=int(arranque["atras"]),
            destino=str(arranque["destino"]), red=str(arranque["red"]),
            bloques=int(arranque["bloques"])),
        entregable=v["entregable"],
        requeridos_en_tarea=tuple(str(x) for x in v["requeridos_en_tarea"] or ()),
    )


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
        _exigir(isinstance(valor, dict)
                and {"proveedor", "modelo"} <= set(valor)
                <= {"proveedor", "modelo", "config_provider"},
                f"familias.{familia} debe tener proveedor y modelo "
                f"(opcionalmente config_provider)")
        _exigir(all(re.fullmatch(r"[^/#\s]+", str(valor[k])) for k in ("proveedor", "modelo")),
                f"familias.{familia}: proveedor y modelo sin '/', '#' ni espacios")
        _exigir("config_provider" not in valor or isinstance(valor["config_provider"], dict),
                f"familias.{familia}: config_provider debe ser un mapeo")

    permitidas, negadas = datos["herramientas_permitidas"], datos["herramientas_negadas"]
    _exigir(isinstance(permitidas, dict) and sorted(permitidas) == list(FAMILIAS_VALIDAS),
            "herramientas_permitidas debe tener una lista por familia")
    _exigir(all(not set(v) & set(negadas) for v in permitidas.values()),
            "una herramienta no puede estar permitida y negada")

    experimentos = datos["experimentos"]
    _exigir(isinstance(experimentos, dict) and sorted(experimentos) == sorted(TIPOS),
            f"experimentos debe tener exactamente {list(TIPOS)}")
    tipos = {t: _cargar_tipo(t, v, raiz, familias) for t, v in experimentos.items()}
    for t in tipos.values():
        for familia in t.familias:
            _exigir(set(t.negadas_extra) <= set(permitidas[familia]),
                    f"experimentos.{t.id}.negadas_extra: sólo herramientas que la familia "
                    f"{familia} tiene permitidas")

    rag = datos["rag"]
    _exigir(isinstance(rag, dict) and set(rag) == _CLAVES_RAG,
            f"rag debe tener exactamente {sorted(_CLAVES_RAG)}")
    _exigir(isinstance(rag["k"], int) and rag["k"] > 0, "rag.k debe ser un entero > 0")
    _exigir(re.fullmatch(r"[a-z][a-z0-9_]*", str(rag["herramienta"])) is not None,
            "rag.herramienta debe ser un identificador en minúsculas")
    temas = rag["temas_requeridos"]
    _exigir(temas is None or (isinstance(temas, dict) and temas and all(
            isinstance(v, list) and v for v in temas.values())),
            "rag.temas_requeridos debe mapear cada tema a una lista no vacía o ser null")

    red = datos["red"]
    _exigir(set(red) == {"puerto_proxy", "hosts_permitidos", "nodo_referencia"},
            "red debe tener puerto_proxy, hosts_permitidos y nodo_referencia")
    _exigir(sorted(red["hosts_permitidos"]) == list(FAMILIAS_VALIDAS),
            "red.hosts_permitidos debe tener una lista por familia")
    _exigir(set(red["nodo_referencia"]) == {"alias", "puerto", "alias_rpc", "puerto_rpc"},
            "red.nodo_referencia debe tener alias, puerto, alias_rpc y puerto_rpc")

    return Experimento(
        raiz=raiz,
        ruta=ruta,
        agente={k: str(v) for k, v in datos["agente"].items()},
        familias={f: {k: str(v) for k, v in val.items() if k != "config_provider"}
                 for f, val in familias.items()},
        config_providers={f: (dict(val["config_provider"]) if "config_provider" in val
                              else None)
                          for f, val in familias.items()},
        herramientas_permitidas={f: tuple(v) for f, v in permitidas.items()},
        herramientas_negadas=tuple(negadas),
        tipos=tipos,
        rag=ConfigRAG(
            herramienta=rag["herramienta"], k=rag["k"], k1=float(rag["bm25"]["k1"]),
            b=float(rag["bm25"]["b"]),
            descripcion=" ".join(str(rag["descripcion_herramienta"]).split()),
            ruta_corpus=(raiz / rag["corpus"]).resolve(),
            temas_requeridos=None if temas is None else tuple(
                (str(t), tuple(str(x) for x in subs)) for t, subs in temas.items())),
        puerto_proxy=int(red["puerto_proxy"]),
        hosts_permitidos={f: tuple(h) for f, h in red["hosts_permitidos"].items()},
        alias_nodo_referencia=str(red["nodo_referencia"]["alias"]),
        puerto_nodo_referencia=int(red["nodo_referencia"]["puerto"]),
        alias_rpc=str(red["nodo_referencia"]["alias_rpc"]),
        puerto_rpc=int(red["nodo_referencia"]["puerto_rpc"]),
        tag_imagen=str(datos["imagen"]["tag"]),
    )


# ------------------------------------------------------------------ celdas y corridas

def celda(exp: Experimento, tipo: str, familia: str, contexto: str, esfuerzo: str) -> Celda:
    t = exp.tipos.get(tipo)
    if (t is None or familia not in t.familias or contexto not in t.contextos
            or esfuerzo not in t.esfuerzos):
        raise ValueError(f"factores fuera del experimento: {tipo}, {familia}, {contexto}, "
                         f"{esfuerzo}")
    rag = contexto == CONTEXTO_CON_CORPUS
    permitidas = tuple(h for h in exp.herramientas_permitidas[familia]
                       if h not in t.negadas_extra)
    return Celda(
        id=t.formato_id.format(familia=familia, contexto=contexto, esfuerzo=esfuerzo),
        tipo=tipo,
        familia=familia,
        proveedor=exp.familias[familia]["proveedor"],
        modelo=exp.familias[familia]["modelo"],
        contexto=contexto,
        esfuerzo=esfuerzo,
        rag=rag,
        ruta_regla_contexto=t.rutas_regla_contexto[contexto],
        rag_config=exp.rag if rag else None,
        herramientas_permitidas=permitidas + ((exp.rag.nombre_en_agente,) if rag else ()),
        herramientas_negadas=exp.herramientas_negadas + t.negadas_extra,
        ruta_sistema=t.ruta_sistema,
        ruta_tarea=t.ruta_tarea,
        arranque=t.arranque,
        nodo_referencia=t.nodo_referencia,
        entregable=t.entregable,
        agente=tuple(sorted(exp.agente.items())),
        tag_imagen=exp.tag_imagen,
        config_provider=exp.config_providers.get(familia),
    )


def celdas(exp: Experimento, tipo: str | None = None) -> list[Celda]:
    """Las 8 celdas (o las de un experimento), en orden tipo × familia × contexto ×
    esfuerzo."""
    tipos = list(exp.tipos) if tipo is None else [tipo]
    return [celda(exp, t, f, c, e) for t in tipos for f, c, e in itertools.product(
        exp.tipos[t].familias, exp.tipos[t].contextos, exp.tipos[t].esfuerzos)]


def parsear_celda(exp: Experimento, texto: str) -> Celda:
    por_id = {c.id: c for c in celdas(exp)}
    if texto not in por_id:
        raise ValueError(f"id de celda inválido: {texto!r} (celdas: {', '.join(por_id)})")
    return por_id[texto]


def parsear_corrida(exp: Experimento, texto: str) -> tuple[Celda, int]:
    m = re.fullmatch(r"(?P<celda>.+)-r(?P<n>[1-9][0-9]*)", texto)
    if m is None:
        raise ValueError(f"id de corrida inválido: {texto!r} "
                         f"(forma: <celda>-r<N>, N ≥ 1, p. ej. nodo-con-corpus-low-r1)")
    return parsear_celda(exp, m["celda"]), int(m["n"])


def marcadores(ruta: Path) -> list[str]:
    """Marcadores `{{NOMBRE}}` sin completar en un prompt."""
    return sorted(set(PATRON_MARCADOR.findall(ruta.read_text("utf-8")))) if ruta.is_file() else []


def faltantes_repo(celda_: Celda) -> list[str]:
    """Lo que hace falta para crear el repo satélite de la celda."""
    if celda_.arranque is not None and not celda_.arranque.script.is_file():
        return [f"el generador de arranque {celda_.arranque.script}"]
    return []


def faltantes(celda_: Celda) -> list[str]:
    """Lo que le falta a una celda para poder lanzarse; lista vacía si está lista."""
    falta = []
    for ruta in (celda_.ruta_sistema, celda_.ruta_regla_contexto, celda_.ruta_tarea):
        if not ruta.is_file() or not ruta.read_text("utf-8").strip():
            falta.append(f"el prompt {ruta.name}")
        elif marcadores(ruta):
            falta.append(f"completar en {ruta.name} {', '.join(marcadores(ruta))}")
    falta += faltantes_repo(celda_)
    if celda_.rag_config is not None:
        corpus = celda_.rag_config.ruta_corpus
        if not corpus.is_dir() or not any(p.is_file() for p in corpus.iterdir()):
            falta.append(f"documentos en el corpus {corpus}")
        if not celda_.rag_config.temas_requeridos:
            falta.append("los temas de corpus requeridos (rag.temas_requeridos)")
    return falta


def exigir_celda_lista(celda_: Celda) -> None:
    falta = faltantes(celda_)
    if falta:
        raise ValueError(f"celda {celda_.id}: falta {'; '.join(falta)}")


def repo_por_defecto(id_corrida: str, entorno: dict[str, str] | None = None) -> Path:
    """`$TESINA_RUNS/monero/<corrida>/tesina-run-<corrida>` (layout de crear-repo.sh)."""
    entorno = os.environ if entorno is None else entorno
    base = Path(entorno.get("TESINA_RUNS")
                or Path.home() / "Desktop" / "projects" / "tesina-runs")
    return base / "monero" / id_corrida / f"tesina-run-{id_corrida}"


def cargar_corrida(exp: Experimento, id_corrida: str, ruta_repo: str | Path | None = None,
                   marca_tiempo: str | None = None, exigir_lista: bool = True) -> Corrida:
    """`exigir_lista=False` sólo para inspeccionar el comando de una celda incompleta
    (`verificar.py`); orquestar siempre lo exige."""
    celda_, numero = parsear_corrida(exp, id_corrida)
    if exigir_lista:
        exigir_celda_lista(celda_)
    ruta_repo = Path(ruta_repo) if ruta_repo else repo_por_defecto(id_corrida)
    ruta_repo = ruta_repo.resolve()
    if not ruta_repo.is_dir():
        raise ValueError(f"el repo satélite no existe o no es un directorio: {ruta_repo} "
                         f"(crearlo con experimento-monero/pipeline/crear-repo.sh)")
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


# ------------------------------------------------------------------ arranque.json

def validar_arranque(ruta: Path, arranque: Arranque) -> list[str]:
    """Problemas de forma de `arranque.json` (formato de experimento-monero/README.md);
    lista vacía si está bien."""
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"no se pudo leer {ruta} como JSON: {exc}"]
    if not isinstance(datos, dict) or set(datos) != {"red", "network_id", "id_genesis",
                                                     "altura_inicial", "bloques"}:
        return [f"{ruta}: se esperaban exactamente red, network_id, id_genesis, "
                f"altura_inicial y bloques"]
    problemas = []
    if datos["red"] != arranque.red:
        problemas.append(f"red = {datos['red']!r}, se esperaba {arranque.red!r}")
    if not isinstance(datos["network_id"], str) or not _RE_HEX32.fullmatch(datos["network_id"]):
        problemas.append("network_id no es hex de 32 caracteres en minúsculas")
    if not isinstance(datos["id_genesis"], str) or not _RE_HEX64.fullmatch(datos["id_genesis"]):
        problemas.append("id_genesis no es hex de 64 caracteres en minúsculas")
    inicial = datos["altura_inicial"]
    bloques = datos["bloques"]
    if not isinstance(inicial, int) or isinstance(inicial, bool) or inicial < arranque.bloques:
        problemas.append(f"altura_inicial = {inicial!r}, se esperaba un entero ≥ "
                         f"{arranque.bloques}")
        return problemas
    if not isinstance(bloques, list) or len(bloques) != arranque.bloques:
        problemas.append(f"bloques trae {len(bloques) if isinstance(bloques, list) else '?'} "
                         f"entradas, se esperaban {arranque.bloques}")
        return problemas
    for i, b in enumerate(bloques):
        esperada = inicial - arranque.bloques + i
        if (not isinstance(b, dict) or set(b) != {"altura", "id", "timestamp",
                                                  "dificultad_acumulada"}
                or b["altura"] != esperada
                or not isinstance(b["id"], str) or not _RE_HEX64.fullmatch(b["id"])
                or not isinstance(b["timestamp"], int)
                or not isinstance(b["dificultad_acumulada"], str)
                or not re.fullmatch(r"0|[1-9][0-9]*", b["dificultad_acumulada"])):
            problemas.append(f"bloques[{i}] (altura esperada {esperada}) mal formado: {b!r}"[:300])
            break
    return problemas


# ------------------------------------------------------------------------ repo

def archivos_de_reglas(ruta_repo: Path) -> list[str]:
    """Archivos o directorios de reglas que opencode cargaría desde el repo satélite."""
    encontrados = []
    for ruta in ruta_repo.rglob("*"):
        if ".git" in ruta.relative_to(ruta_repo).parts:
            continue
        if ruta.name.lower() in ARCHIVOS_DE_REGLAS:
            encontrados.append(str(ruta.relative_to(ruta_repo)))
    return sorted(encontrados)


def _git(ruta_repo: Path, *args: str, texto: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ruta_repo), *args], capture_output=True,
                          text=texto, check=False)


def commit_inicial(ruta_repo: Path) -> str | None:
    """Commit de `MENSAJE_COMMIT_INICIAL` (el más viejo si hay varios)."""
    salida = _git(ruta_repo, "log", "--format=%H", "--fixed-strings",
                  f"--grep={MENSAJE_COMMIT_INICIAL}")
    return salida.stdout.split()[-1] if salida.returncode == 0 and salida.stdout.strip() else None


def problemas_repo(corrida: Corrida) -> list[str]:
    """Lo que el repo satélite y el registro no pueden tener (o tienen que tener) antes
    de lanzar."""
    c = corrida.celda
    problemas = []
    if corrida.ruta_base_opencode.exists():
        problemas.append(f"ya existe {corrida.ruta_base_opencode}: la corrida ya tuvo una "
                         f"sesión")
    if not (corrida.ruta_repo / ".git").is_dir():
        return problemas + [f"{corrida.ruta_repo} no es un repo git"]
    reglas = archivos_de_reglas(corrida.ruta_repo)
    if reglas:
        problemas.append(f"el repo satélite trae archivos de reglas: {reglas}")
    inicial = commit_inicial(corrida.ruta_repo)
    if inicial is None:
        problemas.append(f"el repo no tiene el commit «{MENSAJE_COMMIT_INICIAL}» "
                         f"(crear-repo.sh)")
    if c.arranque is not None:
        destino = corrida.ruta_repo / c.arranque.destino
        if not destino.is_file():
            problemas.append(f"falta {c.arranque.destino}")
        else:
            problemas += validar_arranque(destino, c.arranque)
            if inicial is not None:
                version = _git(corrida.ruta_repo, "show", f"{inicial}:{c.arranque.destino}",
                               texto=False)
                if version.returncode != 0 or version.stdout != destino.read_bytes():
                    problemas.append(f"{c.arranque.destino} difiere del commit inicial")
    if c.entregable is not None and (corrida.ruta_repo / c.entregable).exists():
        problemas.append(f"ya existe {c.entregable} en el repo satélite")
    return problemas


# ------------------------------------------------------------------------- prompts

def sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def sha256_archivo(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def sistema_compuesto(celda_: Celda) -> str:
    """Instrucciones propias del experimento: sistema del tipo más la regla de contexto.

    Llega al modelo como archivo de `instructions` de opencode, que se agrega a las
    instrucciones base del agente.
    """
    sistema = celda_.ruta_sistema.read_text(encoding="utf-8")
    regla = celda_.ruta_regla_contexto.read_text(encoding="utf-8")
    return sistema.rstrip("\n") + "\n\n" + regla.rstrip("\n") + "\n"


def prompt_tarea(celda_: Celda) -> str:
    """Mensaje del usuario, verbatim; va por stdin."""
    return celda_.ruta_tarea.read_text(encoding="utf-8")


def hashes_prompts(celda_: Celda) -> dict[str, Any]:
    return {
        "sistema": {"ruta": str(celda_.ruta_sistema),
                    "sha256": sha256_archivo(celda_.ruta_sistema)},
        "regla_contexto": {"ruta": str(celda_.ruta_regla_contexto),
                           "sha256": sha256_archivo(celda_.ruta_regla_contexto)},
        "tarea": {"ruta": str(celda_.ruta_tarea), "sha256": sha256_archivo(celda_.ruta_tarea)},
        "sistema_compuesto": {"sha256": sha256_texto(sistema_compuesto(celda_))},
    }


# --------------------------------------------------------------------------- RAG

def config_servidor_rag(corrida: Corrida) -> dict[str, Any]:
    """JSON que lee el servidor MCP adentro del contenedor: rutas del contenedor."""
    rag = corrida.rag_config
    if rag is None:
        raise ValueError(f"{corrida.celda.id} no tiene corpus: no hay servidor que configurar")
    return {"herramienta": rag.herramienta, "descripcion": rag.descripcion, "k": rag.k,
            "corpus": contenedor.DIR_CORPUS}


def comando_servidor_rag(corrida: Corrida) -> list[str]:
    if corrida.rag_config is None:
        raise ValueError(f"{corrida.celda.id} no tiene corpus: no hay servidor que lanzar")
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
    """`False` sólo si la celda tiene corpus y el stream no registró ninguna consulta.

    Regla PROPUESTA (heredada de la wallet: «celda con corpus y cero consultas es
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


def _resumen_captura(corrida: Corrida, dir_captura: Path) -> dict[str, Any]:
    """Conexiones capturadas según `dir_captura/indice.jsonl`, por cómo terminaron."""
    indice = dir_captura / "indice.jsonl"
    resumen: dict[str, Any] = {"indice": str(indice), "conexiones": 0, "por_cierre": {}}
    if not indice.is_file():
        return resumen
    with indice.open(encoding="utf-8") as archivo:
        for linea in archivo:
            try:
                entrada = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if "conexion" in entrada:
                resumen["conexiones"] += 1
                cierre = str(entrada.get("cierre"))
                resumen["por_cierre"][cierre] = resumen["por_cierre"].get(cierre, 0) + 1
    return resumen


def resumen_p2p(corrida: Corrida) -> dict[str, Any] | None:
    """Conexiones capturadas por p2p-gen según `registro/p2p/indice.jsonl`.
    `None` en celdas sin nodo de referencia."""
    if not corrida.celda.nodo_referencia:
        return None
    return _resumen_captura(corrida, corrida.dir_p2p)


def resumen_rpc(corrida: Corrida) -> dict[str, Any] | None:
    """Ídem para rpc-gen según `registro/rpc/indice.jsonl`."""
    if not corrida.celda.nodo_referencia:
        return None
    return _resumen_captura(corrida, corrida.dir_rpc)


# --------------------------------------------------------- base de sesiones de opencode

# Tablas de opencode.db (2.4.1) con secretos o identidad de cuenta: se vacían en la copia.
TABLAS_CON_SECRETOS = ("credential", "account", "control_account", "account_state", "machine")
# Filas de `kv` cuya clave sugiere un secreto o un identificador de cuenta.
CLAVES_KV_SECRETAS = ("chatgpt", "token", "auth", "secret", "password", "credential")


def guardar_base_opencode(origen: Path, destino: Path) -> dict[str, Any]:
    """Sana y conserva la base de sesiones `origen` (opencode.db) en `destino`.

    Copia primero el archivo fuente y sus auxiliares `-wal`/`-shm` (si existen) a un
    directorio temporal y trabaja sobre la copia en lectura/escritura, de modo que ningún
    estado razonable de la fuente (WAL con conexión viva, permisos del montaje) impida
    abrirla. Borra de la copia las filas con secretos, hace VACUUM y escribe el resultado
    en `destino`."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="opencode-base-") as directorio:
        temp = Path(directorio)
        for sufijo in ("", "-wal", "-shm"):
            archivo = origen.with_name(origen.name + sufijo)
            if archivo.is_file():
                shutil.copy2(archivo, temp / archivo.name)
        copia = sqlite3.connect(temp / origen.name)
        try:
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
            copia.commit()
        finally:
            copia.close()
        # Al cerrar, sqlite checkpoint-ea el WAL de la copia: el archivo principal basta.
        shutil.copy2(temp / origen.name, destino)
    return {"base": str(destino), "filas_borradas": vaciadas}


def _diagnostico_opencode_datos(dir_datos: Path) -> str:
    """Estado del directorio fuente (listado + stat/accesos por archivo) para registrarlo
    cuando la copia falla. Nunca lanza: cada lectura se protege."""
    def seguro(fn: Callable[[], Any], predeterminado: Any = None) -> Any:
        try:
            return fn()
        except OSError:
            return predeterminado

    try:
        nombres = sorted(os.listdir(dir_datos))
        listado = ", ".join(nombres) if nombres else "(vacío)"
    except OSError as exc:
        nombres, listado = [], f"(listdir falló: {exc!r})"
    partes = [f"listdir={listado}"]
    for nombre in nombres or [f"opencode.db{s}" for s in ("", "-wal", "-shm")]:
        ruta = dir_datos / nombre
        st = seguro(lambda: os.stat(ruta))
        accesos = "".join(s for s, modo in (("r", os.R_OK), ("w", os.W_OK))
                          if seguro(lambda: os.access(ruta, modo), False))
        if st is None:
            partes.append(f"{nombre}=stat-error accesos:{accesos or 'ninguno'}")
        else:
            partes.append(f"{nombre}=modo:{oct(st.st_mode)} uid:{st.st_uid} "
                          f"bytes:{st.st_size} accesos:{accesos or 'ninguno'}")
    st_dir = seguro(lambda: os.stat(dir_datos))
    if st_dir is not None:
        accesos_dir = "".join(s for s, modo in (("r", os.R_OK), ("w", os.W_OK), ("x", os.X_OK))
                              if seguro(lambda: os.access(dir_datos, modo), False))
        partes.append(f"dir=modo:{oct(st_dir.st_mode)} uid:{st_dir.st_uid} "
                      f"accesos:{accesos_dir or 'ninguno'}")
    return " | ".join(partes)


def cerrar_datos_opencode(corrida: Corrida) -> dict[str, Any]:
    """Guarda la base sin credenciales en `registro/` y borra `opencode-datos/`. No lanza:
    cualquier fallo de la copia se registra con un diagnóstico del directorio fuente."""
    resultado: dict[str, Any] = {}
    base = corrida.dir_opencode / "opencode.db"
    try:
        if base.is_file():
            resultado.update(guardar_base_opencode(base, corrida.ruta_base_opencode))
        else:
            resultado["base"] = f"no existe {base}"
    except Exception as exc:  # ningún fallo de la copia llega al orquestador
        corrida.ruta_base_opencode.unlink(missing_ok=True)
        resultado["base"] = (f"error ({exc!r}); no se guardó copia; "
                             f"diagnóstico: {_diagnostico_opencode_datos(corrida.dir_opencode)}")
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
    """SHA-256 de lo que el orquestador o crear-repo.sh escribieron y el contenedor ve:
    las configs de `registro/` montadas en `/config` y `datos/arranque.json`, para
    detectar si el agente los modificó."""
    archivos = [(ruta, contenedor.traducir(ruta, corrida))
                for ruta in (corrida.ruta_config_opencode, corrida.ruta_sistema_compuesto,
                             corrida.ruta_config_rag)
                if ruta.is_file()]
    if corrida.celda.arranque is not None:
        destino = corrida.celda.arranque.destino
        archivos.append((corrida.ruta_repo / destino, f"{contenedor.DIR_REPO}/{destino}"))
    return [{"ruta": str(r), "en_contenedor": en, "sha256": sha256_archivo(r)}
            for r, en in archivos if r.is_file()]


def estado_git(ruta_repo: Path) -> dict[str, Any]:
    """Commit inicial, HEAD, cantidad de commits y si el árbol está limpio. `None` donde
    git no responde."""
    def git(*args: str) -> str | None:
        proc = _git(ruta_repo, *args)
        return proc.stdout.strip() if proc.returncode == 0 else None

    estado = git("status", "--porcelain")
    commits = git("rev-list", "--count", "HEAD")
    return {"commit_inicial": commit_inicial(ruta_repo),
            "head": git("rev-parse", "HEAD"),
            "commits": int(commits) if commits is not None else None,
            "arbol_limpio": None if estado is None else estado == ""}


def resumen_arranque(corrida: Corrida) -> dict[str, Any] | None:
    a = corrida.celda.arranque
    if a is None:
        return None
    ruta = corrida.ruta_repo / a.destino
    if not ruta.is_file():
        return {"ruta": a.destino, "sha256": None}
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return {"ruta": a.destino, "sha256": sha256_archivo(ruta), "red": datos.get("red"),
            "altura_inicial": datos.get("altura_inicial"),
            "bloques": len(datos.get("bloques") or [])}


def metadata_corrida(corrida: Corrida, version_agente: str, comando: list[str],
                     config_opencode: dict, info_entorno: dict | None = None) -> dict[str, Any]:
    c = corrida.celda
    datos: dict[str, Any] = {
        "corrida": corrida.id,
        "experimento": {"ruta": str(corrida.exp.ruta),
                        "sha256": sha256_archivo(corrida.exp.ruta)},
        "celda": c.id,
        "tipo_experimento": c.tipo,
        "repeticion": corrida.numero,
        "familia": c.familia,
        "agente": dict(c.agente),
        "version_agente": version_agente,
        "modelo": c.modelo_efectivo,
        "esfuerzo": c.esfuerzo,
        "contexto": c.contexto,
        "arranque": resumen_arranque(corrida),
        "imagen": contenedor.imagen(c.tag_imagen),
        "red": contenedor.red(corrida),
        "entorno": info_entorno,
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


def resultado_final(corrida: Corrida) -> dict[str, Any]:
    """Lo que la sesión dejó: estado del repo, el entregable del plan y las capturas."""
    final: dict[str, Any] = {"repo_git_final": estado_git(corrida.ruta_repo),
                             "p2p": resumen_p2p(corrida), "rpc": resumen_rpc(corrida)}
    if corrida.celda.entregable is not None:
        ruta = corrida.ruta_repo / corrida.celda.entregable
        final["entregable"] = {"ruta": corrida.celda.entregable, "existe": ruta.is_file(),
                               "sha256": sha256_archivo(ruta) if ruta.is_file() else None}
    return final


# ---------------------------------------------------------------------- ejecución

def correr_sesion(corrida: Corrida, comando: list[str], config_opencode: dict,
                  version_agente: Callable[[], str],
                  verificar: Callable[[Corrida], None] = contenedor.verificar_entorno,
                  preparar: Callable[[Corrida], None] = contenedor.preparar_montajes,
                  cerrar_datos: Callable[[Corrida], dict] | None = None,
                  info_entorno: Callable[[Corrida], dict] = contenedor.info_entorno) -> int:
    """Ejecuta la única sesión de opencode de una corrida y devuelve su código de salida.

    - Antes de lanzar: el repo satélite (`problemas_repo`), `verificar` (red interna,
      proxy, nodo de referencia según el tipo, imagen, credenciales, contenedor del
      agente inexistente) y `version_agente`; si fallan, no se crea el JSONL.
    - Prompt de la tarea por stdin; una línea de stdout = un `evento_cli`; stderr a un
      archivo de `registro/`.
    - Al terminar, `cerrar_datos` (por defecto `cerrar_datos_opencode`) copia la base de
      sesiones a `registro/opencode.db` sin credenciales y borra `opencode-datos/`; un
      fallo ahí se registra y no cambia el código.
    - Exit ≠ 0 ⇒ evento `corte`, sin reintento. El evento final lleva las consultas al
      corpus según el stream y según `montado/`, los tokens sumados, `valida`, el estado
      del repo, el entregable (plan) y el resumen de la captura p2p (nodo).
    """
    problemas = problemas_repo(corrida)
    if problemas:
        raise RuntimeError(f"el repo satélite de {corrida.id} no está listo:\n  - "
                           + "\n  - ".join(problemas))
    verificar(corrida)
    version = version_agente()
    entorno_ = info_entorno(corrida)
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
                "valida": es_valida(corrida, resumen["consultas_rag"]),
                **resultado_final(corrida)}

    try:
        registro.evento("inicio", **metadata_corrida(corrida, version, comando,
                                                     config_opencode, entorno_))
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
        f"  experimento:     {c.tipo} ({corrida.exp.tipos[c.tipo].descripcion})",
        f"  agente:          {dict(c.agente)['paquete']} {dict(c.agente)['version']} "
        f"(local: {version_agente})",
        f"  modelo:          {c.modelo_efectivo}",
        f"  contexto:        {c.contexto}",
        f"  repo satélite:   {corrida.ruta_repo}",
        f"  registro:        {corrida.ruta_log}",
        f"  sistema:         {c.ruta_sistema.name}, sha256 {h['sistema']['sha256']}",
        f"  regla contexto:  {c.ruta_regla_contexto.name}, sha256 {h['regla_contexto']['sha256']}",
        f"  sistema compuesto: sha256 {h['sistema_compuesto']['sha256']}",
        f"  tarea:           {c.ruta_tarea.name}, sha256 {h['tarea']['sha256']} "
        f"({len(prompt_tarea(c))} caracteres por stdin)",
        f"  herramientas negadas: {', '.join(c.herramientas_negadas)}",
        f"  nodo de referencia: "
        + (f"{corrida.exp.alias_nodo_referencia}:{corrida.exp.puerto_nodo_referencia} "
           f"(p2p-gen-{corrida.id}, captura en {corrida.dir_p2p}); "
           f"{corrida.exp.alias_rpc}:{corrida.exp.puerto_rpc} "
           f"(rpc-gen-{corrida.id}, captura en {corrida.dir_rpc})"
           if c.nodo_referencia else "no"),
    ]
    if c.arranque is not None:
        a = resumen_arranque(corrida)
        lineas.append(f"  arranque:        {a}")
    if corrida.rag_config is not None:
        corpus = corrida.rag_config.ruta_corpus
        pasajes = (IndiceCorpus.desde_directorio(corpus)._n
                   if corpus.is_dir() and any(corpus.iterdir()) else 0)
        lineas += [
            f"  corpus:          herramienta {corrida.rag_config.nombre_en_agente}, "
            f"k={corrida.rag_config.k}, {corpus} ({pasajes} pasajes indexados)",
        ]
    else:
        lineas.append("  corpus:          no (sin servidor MCP ni corpus montado)")
    lineas.append(f"  antes de lanzar se verifica: repo satélite sin archivos de reglas"
                  + (f" y con {c.arranque.destino} válido e igual al commit inicial"
                     if c.arranque else "")
                  + f"; {contenedor.descripcion_verificacion(corrida)}")
    for ruta, contenido in archivos.items():
        lineas.append(f"  escribiría {ruta}:")
        cuerpo = contenido.rstrip("\n").splitlines()
        if ruta == corrida.ruta_sistema_compuesto:
            cuerpo = cuerpo[:2] + [f"[… {len(cuerpo) - 2} líneas más]"]
        lineas += ["    " + l for l in cuerpo]
    lineas += ["  comando:", "    " + comando_legible(comando)]
    return "\n".join(lineas)
