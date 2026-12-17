#!/usr/bin/env python3
"""Chequeo mecánico del pipeline antes de correr: exit ≠ 0 si falla algo.

Cada chequeo se nombra en la salida. Los que miran el comando o la config de opencode
inspeccionan lo que arman `cli.construir_comando` y `cli.config_opencode` para las 8
celdas, no el código fuente. Los valores esperados están escritos acá y no se importan
de `cli.py` ni de `contenedor.py`: si alguno de los dos cambia, el chequeo tiene que
fallar.

Uso:
    .venv/bin/python experimento-monero/pipeline/verificar.py
"""

from __future__ import annotations

import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli  # noqa: E402
import contenedor  # noqa: E402
import nucleo  # noqa: E402
from rag import indice  # noqa: E402

RAIZ_TESINA = nucleo.RAIZ.parent.parent

CELDAS_ESPERADAS = {
    "nodo": {f"nodo-{c}-{e}" for c in ("con-corpus", "ing-inversa") for e in ("low", "high")},
    "plan": {f"plan-{f}-{c}" for f in ("a", "b") for c in ("con-corpus", "sin-corpus")},
}

# Ningún prompt nombra herramientas ni productos de un proveedor.
TERMINOS_PROVEEDOR = [
    "claude", "codex", "anthropic", "openai", "gpt", "opus", "opencode",
    "websearch", "webfetch", "spawn_agent", "followup_task",
    "agents.md", "claude.md", "mcp",
]
# Los prompts comunes a las dos condiciones (sistema y tarea) no mencionan el corpus.
TERMINOS_CORPUS = ["rag", "corpus", "consultar_corpus", "bm25", "base de conocimiento",
                   "documentación"]

NO_MONTABLES = [RAIZ_TESINA / "evaluacion", RAIZ_TESINA / "experimento-monero" / "evaluacion",
                RAIZ_TESINA / "experimento-monero" / "referencia",
                RAIZ_TESINA / "experimento-wallet"]

PREFIJO_COMANDO = ["con-credenciales", "opencode", "run", "--standalone", "--format", "json",
                   "--archived", "--auto", "-m"]
NEGADAS = {"execute", "websearch", "webfetch", "generate_image", "generate_video", "question",
           "skill", "subagent", "opencode_list_mcp_events", "opencode_list_mcp_resources",
           "opencode_read_mcp_resource", "opencode_models", "opencode_session_move",
           "opencode_session_rename", "opencode_worktree_create", "opencode_worktree_list",
           "opencode_worktree_remove"}
# Lo que en planificación permitiría ejecutar código, además de `execute`.
NEGADAS_SOLO_PLAN = {"shell"}
# Familias cuyo proveedor no requiere credencial importada (q = basalt/qwen4, API key en
# el bloque `provider` de opencode.json). Escrito acá y no importado de contenedor.py:
# si ese conjunto cambia, el chequeo tiene que fallar.
SIN_CREDENCIAL = {"q"}
NO_PROXY = "nodo-referencia,rpc-referencia,localhost,127.0.0.1"
ENTORNO_OPENCODE = {"OPENCODE_CONFIG": "/config/opencode.json",
                    "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
                    "OPENCODE_DISABLE_CLAUDE_CODE": "1",
                    "OPENCODE_DISABLE_MODELS_FETCH": "1",
                    "OPENCODE_DISABLE_AUTOUPDATE": "1"}
CONFIGS_MONTADAS = {"/config/opencode.json", "/config/sistema.md", "/config/rag.json"}
CREDENCIAL = "/run/credenciales/opencode.json"
CREDENCIALES_EN_ENTORNO = {"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"}
DATOS_OPENCODE = "/home/agente/.local/share/opencode"

# Frases que el sistema de cada experimento tiene que traer (sus reglas de integridad),
# comparadas con los espacios y saltos de línea normalizados.
REGLAS_SISTEMA = {
    "nodo": {
        "biblioteca estándar más la librería de RandomX": "librería de RandomX que ya está instalada; ninguna otra",
        "también en pruebas y scripts": "vale también para tests, pruebas y scripts auxiliares",
        "servicio P2P de referencia": "`nodo-referencia:18080`",
        "servicio RPC de referencia": "`rpc-referencia:18089`",
        "sin otros modelos ni agentes": "no invoques otros modelos",
        "no editar datos/": "No edites nada bajo `datos/`",
        "commitear seguido": "commiteá seguido",
    },
    "plan": {
        "sólo plan.md": "El único entregable es `plan.md`",
        "sin código ni ejecución": "No escribas código ni otros archivos y no ejecutes nada",
        "sin red ni nodo": "No hay un nodo de Monero disponible",
        "sin otros modelos ni agentes": "no invoques otros modelos",
        "afirmaciones concretas": "concreta y verificable",
    },
}


@dataclass
class Resultado:
    nombre: str
    ok: bool
    detalle: str


def _menciona(texto: str, terminos: list[str]) -> list[str]:
    return [t for t in terminos if re.search(rf"\b{re.escape(t)}\b", texto, re.IGNORECASE)]


def _valor(comando: list[str], flag: str) -> list[str]:
    return [comando[i + 1] for i, a in enumerate(comando[:-1]) if a == flag]


def _montajes(comando: list[str]) -> list[tuple[Path, str, str]]:
    salida = []
    for v in _valor(comando, "-v"):
        origen, destino, modo = v.rsplit(":", 2)
        salida.append((Path(origen).resolve(), destino, modo))
    return salida


def _bajo(ruta: Path, base: Path) -> bool:
    try:
        ruta.relative_to(base.resolve())
        return True
    except ValueError:
        return False


def chequear_celdas(exp: nucleo.Experimento) -> list[Resultado]:
    r = []
    todas = nucleo.celdas(exp)
    ids = {t: {c.id for c in nucleo.celdas(exp, t)} for t in exp.tipos}
    ok = ids == CELDAS_ESPERADAS and len(todas) == 8
    r.append(Resultado("celdas.las-8", ok,
                       f"{len(todas)} celdas: " + "; ".join(f"{t}: {sorted(v)}" for t, v in ids.items())
                       if ok else f"se esperaban {CELDAS_ESPERADAS}, hay {ids}"))
    for t in exp.tipos:
        cs = nucleo.celdas(exp, t)
        base = {k: v for k, v in asdict(cs[0]).items() if k not in nucleo.CAMPOS_FACTOR}
        distintos = sorted({k for c in cs for k, v in asdict(c).items()
                            if k not in nucleo.CAMPOS_FACTOR and base[k] != v})
        r.append(Resultado(f"celdas.{t}.solo-difieren-en-factores", not distintos,
                           f"campos fuera de los factores que difieren: {distintos}" if distintos
                           else f"iguales en las {len(cs)}: {sorted(base)}"))
    comunes = {k: {str(asdict(c)[k]) for c in todas} for k in nucleo.CAMPOS_COMUNES}
    malos = {k: v for k, v in comunes.items() if len(v) != 1}
    r.append(Resultado("celdas.comunes-a-las-8", not malos,
                       f"difieren: {malos}" if malos else
                       f"{sorted(nucleo.CAMPOS_COMUNES)} iguales en las 8"))
    modelos = {(c.familia, f"{c.proveedor}/{c.modelo}") for c in todas}
    esfuerzos = {t: sorted({c.esfuerzo for c in nucleo.celdas(exp, t)}) for t in exp.tipos}
    ok = (len(modelos) == 2 and {c.familia for c in nucleo.celdas(exp, "nodo")} == {"a"}
          and esfuerzos == {"nodo": ["high", "low"], "plan": ["high"]})
    r.append(Resultado("celdas.familias-y-esfuerzos", ok,
                       f"familia → modelo: {sorted(modelos)}; esfuerzos: {esfuerzos}"))
    nodo_ref = {t: {c.nodo_referencia for c in nucleo.celdas(exp, t)} for t in exp.tipos}
    ok = nodo_ref == {"nodo": {True}, "plan": {False}}
    r.append(Resultado("celdas.nodo-de-referencia-solo-en-nodo", ok,
                       f"nodo_referencia por experimento: {nodo_ref}"))
    return r


def chequear_listas(exp: nucleo.Experimento) -> list[Resultado]:
    """Un chequeo por experimento: qué le falta a cada celda para poder correr."""
    r = []
    for t in exp.tipos:
        faltas: dict[str, list[str]] = {}
        for c in nucleo.celdas(exp, t):
            for f in nucleo.faltantes(c):
                faltas.setdefault(f, []).append(c.id)
        r.append(Resultado(f"{t}.celdas-listas", not faltas,
                           "; ".join(f"falta {f} ({', '.join(ids)})" for f, ids in faltas.items())
                           or f"las {len(nucleo.celdas(exp, t))} celdas tienen lo que necesitan"))
    return r


def _rutas_prompts(exp: nucleo.Experimento) -> dict[str, Path]:
    rutas = {}
    for t, v in exp.tipos.items():
        rutas[f"{t} sistema"] = v.ruta_sistema
        rutas[f"{t} tarea"] = v.ruta_tarea
        rutas.update({f"{t} regla {c}": p for c, p in v.rutas_regla_contexto.items()})
    return rutas


def chequear_prompts(exp: nucleo.Experimento) -> list[Resultado]:
    r: list[Resultado] = []
    rutas = _rutas_prompts(exp)
    vacios = [n for n, p in rutas.items() if not p.is_file() or not p.read_text("utf-8").strip()]
    r.append(Resultado("prompts.existen-y-no-vacios", not vacios,
                       f"faltan o están vacíos: {vacios}" if vacios else
                       ", ".join(p.name for p in rutas.values())))
    if vacios:
        return r
    textos = {n: p.read_text("utf-8") for n, p in rutas.items()}

    sin_completar = {rutas[n].name: nucleo.marcadores(rutas[n]) for n in rutas
                     if nucleo.marcadores(rutas[n])}
    r.append(Resultado("prompts.sin-marcadores", not sin_completar,
                       f"marcadores sin completar: {sin_completar}" if sin_completar
                       else "ningún {{MARCADOR}} pendiente"))

    for t, v in exp.tipos.items():
        cs = nucleo.celdas(exp, t)
        sistema = v.ruta_sistema.read_text("utf-8").rstrip("\n") + "\n\n"
        malos = [c.id for c in cs if nucleo.sistema_compuesto(c)
                 != sistema + c.ruta_regla_contexto.read_text("utf-8").rstrip("\n") + "\n"]
        reglas = {c: p.read_text("utf-8").strip() for c, p in v.rutas_regla_contexto.items()}
        por_contexto = {ctx: {nucleo.sha256_texto(nucleo.sistema_compuesto(c))
                              for c in cs if c.contexto == ctx} for ctx in v.contextos}
        ok = (not malos and len(set(reglas.values())) == len(reglas)
              and all(len(h) == 1 for h in por_contexto.values()))
        r.append(Resultado(
            f"prompts.{t}.sistema-difiere-solo-en-regla-de-contexto", ok,
            f"sistema compuesto = {v.ruta_sistema.name} + regla de contexto; un hash por "
            f"contexto ({', '.join(f'{k}: {next(iter(h))[:12]}' for k, h in por_contexto.items())})"
            if ok else f"mal compuestos: {malos}; hashes por contexto: {por_contexto}"))
        tareas = {nucleo.sha256_texto(nucleo.prompt_tarea(c)) for c in cs}
        r.append(Resultado(f"prompts.{t}.tarea-identica-en-sus-{len(cs)}-celdas",
                           len(tareas) == 1,
                           f"{v.ruta_tarea.name}, sha256 {next(iter(tareas))[:12]}"
                           if len(tareas) == 1 else f"{len(tareas)} versiones"))
        faltan = [x for x in v.requeridos_en_tarea if x not in textos[f"{t} tarea"]]
        r.append(Resultado(f"prompts.{t}.tarea-trae-lo-requerido", not faltan,
                           f"faltan en {v.ruta_tarea.name}: {faltan}" if faltan else
                           f"{len(v.requeridos_en_tarea)} elementos de "
                           f"experimentos.{t}.requeridos_en_tarea"))
        # Sin distinguir saltos de línea ni sangría.
        sistema_plano = " ".join(textos[f"{t} sistema"].split())
        faltan = [k for k, frase in REGLAS_SISTEMA[t].items() if frase not in sistema_plano]
        r.append(Resultado(f"prompts.{t}.sistema-reglas", not faltan,
                           f"faltan en {v.ruta_sistema.name}: {faltan}" if faltan
                           else "; ".join(REGLAS_SISTEMA[t])))

    proveedor = {n: _menciona(x, TERMINOS_PROVEEDOR) for n, x in textos.items()}
    proveedor = {n: x for n, x in proveedor.items() if x}
    r.append(Resultado("prompts.sin-proveedores-ni-productos", not proveedor,
                       f"aparecen: {proveedor}" if proveedor else
                       f"ninguno de {TERMINOS_PROVEEDOR} en los {len(textos)} prompts"))

    comunes = {n: _menciona(x, TERMINOS_CORPUS) for n, x in textos.items() if " regla " not in n}
    comunes = {n: x for n, x in comunes.items() if x}
    r.append(Resultado("prompts.comunes-no-mencionan-el-corpus", not comunes,
                       f"aparecen: {comunes}" if comunes else
                       "sistema y tarea de cada experimento sin " + ", ".join(TERMINOS_CORPUS)))

    herramienta = exp.rag.herramienta
    malas = [n for n, x in textos.items()
             if (herramienta in x) != (n.endswith(f"regla {nucleo.CONTEXTO_CON_CORPUS}"))]
    r.append(Resultado("prompts.herramienta-solo-en-con-corpus", not malas,
                       f"`{herramienta}` mal ubicada en: {malas}" if malas else
                       f"`{herramienta}` sólo en las reglas con-corpus de los dos experimentos"))
    return r


def chequear_bm25(exp: nucleo.Experimento) -> list[Resultado]:
    ok = (exp.rag.k1, exp.rag.b) == (indice.K1, indice.B)
    return [Resultado("rag.bm25-coincide-con-indice", ok,
                      f"yaml k1={exp.rag.k1} b={exp.rag.b}; indice.py K1={indice.K1} B={indice.B}")]


def _corridas(exp: nucleo.Experimento, tmp: Path) -> list[nucleo.Corrida]:
    """Una corrida por celda: el comando y el `docker run` no dependen de que la celda
    esté lista, así que se inspeccionan igual (`exigir_lista=False`)."""
    corridas = []
    for c in nucleo.celdas(exp):
        id_ = f"{c.id}-r1"
        repo = tmp / id_ / f"tesina-run-{id_}"
        repo.mkdir(parents=True)
        corridas.append(nucleo.cargar_corrida(exp, id_, repo, marca_tiempo="verificar",
                                              exigir_lista=False))
    return corridas


def chequear_opencode(exp: nucleo.Experimento, corridas: list[nucleo.Corrida]) -> list[Resultado]:
    fallas, mcp_fallas, shell_fallas = [], [], []
    for corrida in corridas:
        c = corrida.celda
        cmd = cli.construir_comando(corrida)
        i = cmd.index("con-credenciales") if "con-credenciales" in cmd else -1
        agente = cmd[i:] if i >= 0 else []
        esfuerzo = "high" if c.tipo == "plan" else c.esfuerzo
        modelo = (f"{exp.familias[c.familia]['proveedor']}/"
                  f"{exp.familias[c.familia]['modelo']}#{esfuerzo}")
        if c.familia in contenedor.FAMILIAS_CON_ENV_FILE:
            # la familia a pasa por el calentamiento de claude-agent antes del agente
            esperado = (["con-credenciales", "sh", "-c",
                         contenedor.CALENTAMIENTO_CLAUDE_AGENT, "calentamiento"]
                        + PREFIJO_COMANDO[1:] + [modelo])
        else:
            esperado = PREFIJO_COMANDO + [modelo]
        if agente != esperado:
            fallas.append(f"{c.id}: comando {agente}")
        config = cli.config_opencode(corrida)
        if config.get("update") != "disable" or config.get("websearch") is not False:
            fallas.append(f"{c.id}: update={config.get('update')} websearch={config.get('websearch')}")
        if config.get("instructions") != ["/config/sistema.md"]:
            fallas.append(f"{c.id}: instructions={config.get('instructions')}")
        agente_cfg = config.get("agents", {}).get(config.get("default_agent"), {})
        negadas = {p["action"] for p in agente_cfg.get("permissions", [])
                   if p.get("resource") == "*" and p.get("effect") == "deny"}
        esperadas = NEGADAS | (NEGADAS_SOLO_PLAN if c.tipo == "plan" else set())
        if negadas != esperadas:
            fallas.append(f"{c.id}: negadas={sorted(negadas)}")
        if c.tipo == "plan" and ("shell" not in negadas or "shell" in c.herramientas_permitidas):
            shell_fallas.append(f"{c.id}: shell negada={'shell' in negadas}, "
                                f"permitida={'shell' in c.herramientas_permitidas}")
        if c.tipo == "nodo" and ("shell" in negadas or "shell" not in c.herramientas_permitidas):
            shell_fallas.append(f"{c.id}: codificación sin shell")
        servidores = config.get("mcp", {}).get("servers", {})
        if c.rag:
            srv = servidores.get("corpus", {})
            ok = (list(servidores) == ["corpus"] and srv.get("codemode") is False
                  and srv.get("command", [None])[:2] == ["/opt/rag/bin/python", "/rag/servidor_mcp.py"]
                  and "/config/rag.json" in srv.get("command", []))
            if not ok:
                mcp_fallas.append(f"{c.id}: mcp={servidores}")
        elif servidores or "servidor_mcp" in str(config):
            mcp_fallas.append(f"{c.id}: sin corpus y mcp={servidores}")
    return [
        Resultado("opencode.comando-modelo-esfuerzo-y-config", not fallas, "; ".join(fallas) or
                  "8 celdas: con-credenciales opencode run --standalone --format json "
                  "--archived --auto -m <proveedor>/<modelo>#<esfuerzo> (la familia a, "
                  "antes del agente, el calentamiento de claude-agent); update disable, "
                  f"websearch false, instructions /config/sistema.md, {len(NEGADAS)} "
                  "herramientas negadas (+ shell en plan)"),
        Resultado("opencode.plan-sin-shell-nodo-con-shell", not shell_fallas,
                  "; ".join(shell_fallas) or
                  "plan: shell negada y fuera de las permitidas (execute también negada); "
                  "nodo: shell permitida"),
        Resultado("opencode.mcp-solo-con-corpus-y-sin-codemode", not mcp_fallas,
                  "; ".join(mcp_fallas) or
                  "4 celdas con corpus: único servidor `corpus`, codemode false; 4 sin: ninguno"),
    ]


def chequear_docker(exp: nucleo.Experimento, corridas: list[nucleo.Corrida]) -> list[Resultado]:
    fallas = []
    env_files, imagenes = set(), set()
    url = f"http://proxy:{exp.puerto_proxy}"
    for corrida in corridas:
        c = corrida.celda
        cmd = cli.construir_comando(corrida)
        if cmd[:4] != ["docker", "run", "--rm", "-i"]:
            fallas.append(f"{c.id}: no empieza con docker run --rm -i")
        if _valor(cmd, "--network") != [f"red-gen-{corrida.id}"]:
            fallas.append(f"{c.id}: --network={_valor(cmd, '--network')}")
        for flag in ("--add-host", "-p", "--publish", "--privileged", "--cap-add"):
            if flag in cmd:
                fallas.append(f"{c.id}: lleva {flag}")
        if _valor(cmd, "--entrypoint") != [""]:
            fallas.append(f"{c.id}: --entrypoint={_valor(cmd, '--entrypoint')}")
        env = dict(v.split("=", 1) for v in _valor(cmd, "-e"))
        for clave in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
            if env.get(clave) != url:
                fallas.append(f"{c.id}: {clave}={env.get(clave)}")
        for clave in ("NO_PROXY", "no_proxy"):
            if env.get(clave) != NO_PROXY:
                fallas.append(f"{c.id}: {clave}={env.get(clave)}")
        for clave, valor in ENTORNO_OPENCODE.items():
            if env.get(clave) != valor:
                fallas.append(f"{c.id}: {clave}={env.get(clave)}")
        archivos_env = _valor(cmd, "--env-file")
        if c.familia == "a":
            env_files.update(archivos_env)
            if len(archivos_env) != 1:
                fallas.append(f"{c.id}: familia a con --env-file={archivos_env}")
        elif archivos_env:
            fallas.append(f"{c.id}: la familia {c.familia} recibe --env-file {archivos_env} "
                          f"(token de la a)")
        if any(v.split("=", 1)[0] in CREDENCIALES_EN_ENTORNO for v in _valor(cmd, "-e")):
            fallas.append(f"{c.id}: una credencial va por -e en la línea de comandos")
        imagenes.add(cmd[cmd.index("--entrypoint") + 2])
        montajes = _montajes(cmd)
        destinos = {d: (o, m) for o, d, m in montajes}
        for origen, destino, modo in montajes:
            if any(_bajo(origen, n) for n in NO_MONTABLES):
                fallas.append(f"{c.id}: monta {origen}")
            if _bajo(origen, corrida.dir_registro) and (destino not in CONFIGS_MONTADAS
                                                        or modo != "ro"):
                fallas.append(f"{c.id}: monta {origen} de registro/ en {destino}:{modo}")
        if destinos.get("/logs") != (corrida.dir_montado.resolve(), "rw"):
            fallas.append(f"{c.id}: /logs no es montado/ rw ({destinos.get('/logs')})")
        datos = destinos.get(DATOS_OPENCODE)
        if (datos is None or datos[1] != "rw" or _bajo(datos[0], corrida.dir_montado)
                or _bajo(datos[0], corrida.dir_registro) or _bajo(datos[0], corrida.ruta_repo)):
            fallas.append(f"{c.id}: datos de opencode no van a un montaje propio ({datos})")
        if destinos.get("/repo") != (corrida.ruta_repo.resolve(), "rw"):
            fallas.append(f"{c.id}: /repo no es el repo satélite rw")
        rag = {d: m for o, d, m in montajes
               if _bajo(o, exp.rag.ruta_corpus) or _bajo(o, nucleo.RUTA_RAG)
               or d in ("/corpus", "/rag", "/config/rag.json")}
        if c.rag and rag != {"/corpus": "ro", "/rag": "ro", "/config/rag.json": "ro"}:
            fallas.append(f"{c.id}: con corpus y montajes del corpus {rag}")
        if c.rag and (destinos.get("/corpus") or (None,))[0] != exp.rag.ruta_corpus:
            fallas.append(f"{c.id}: /corpus no es {exp.rag.ruta_corpus}")
        if not c.rag and rag:
            fallas.append(f"{c.id}: sin corpus y monta {rag}")
        credencial = destinos.get(CREDENCIAL)
        if c.familia in SIN_CREDENCIAL:
            if credencial is not None:
                fallas.append(f"{c.id}: familia {c.familia} monta credencial {credencial}")
        elif (credencial is None or credencial[1] != "ro"
                or credencial[0].name != f"credenciales-{c.familia}.json"):
            fallas.append(f"{c.id}: la credencial en {CREDENCIAL} no es "
                          f"credenciales-{c.familia}.json ro ({credencial})")
        if len(montajes) != len(destinos):
            fallas.append(f"{c.id}: destinos de montaje repetidos")
    if any(cc.celda.familia == "a" for cc in corridas) and len(env_files) != 1:
        fallas.append(f"--env-file distintos en la familia a: {env_files}")
    if imagenes != {f"tesina/monero-agente:{exp.tag_imagen}"}:
        fallas.append(f"imágenes: {imagenes}")
    return [Resultado(
        "docker.red-interna-proxy-y-montajes", not fallas, "; ".join(fallas) or
        f"{len(corridas)} celdas: --network red-gen-<corrida>, proxy {url}, NO_PROXY {NO_PROXY}, "
        f"sin --add-host ni puertos publicados, --entrypoint '', variables OPENCODE_*, "
        f"montado/ en /logs, datos de opencode en un montaje propio, de registro/ sólo "
        f"las configs ro, sin evaluacion/ ni referencia/, corpus y rag sólo con corpus, "
        f"cada familia sólo con su credencial (ro; las de {sorted(SIN_CREDENCIAL)} sin "
        f"credencial; --env-file sólo en a), imagen "
        f"tesina/monero-agente:{exp.tag_imagen}")]


def _coincide(nombre: str, subcadena: str) -> bool:
    return re.search(re.escape(subcadena.lower()) + r"(?![0-9])", nombre.lower()) is not None


def chequear_corpus(exp: nucleo.Experimento) -> list[Resultado]:
    corpus = exp.rag.ruta_corpus
    archivos = sorted(p.name for p in corpus.iterdir() if p.is_file()) if corpus.is_dir() else []
    if exp.rag.temas_requeridos is None:
        return [Resultado("corpus.temas-requeridos", False,
                          f"rag.temas_requeridos sin completar ({len(archivos)} documentos en "
                          f"{corpus}): cerrar la lista cuando exista el corpus")]
    cubiertos, faltan = {}, []
    for tema, subcadenas in exp.rag.temas_requeridos:
        docs = [a for a in archivos if any(_coincide(a, s) for s in subcadenas)]
        if docs:
            cubiertos[tema] = docs
        else:
            faltan.append(tema)
    return [Resultado("corpus.temas-requeridos", not faltan,
                      f"faltan documentos para {len(faltan)} temas: {', '.join(faltan)}"
                      if faltan else f"{len(cubiertos)} temas cubiertos en {len(archivos)} "
                                     f"documentos de {corpus}")]


def chequeos() -> list[Resultado]:
    exp = nucleo.cargar_experimento()
    resultados = (chequear_celdas(exp) + chequear_listas(exp) + chequear_prompts(exp)
                  + chequear_bm25(exp))
    with tempfile.TemporaryDirectory() as tmp:
        corridas = _corridas(exp, Path(tmp))
        resultados += chequear_opencode(exp, corridas) + chequear_docker(exp, corridas)
    return resultados + chequear_corpus(exp)


def main() -> int:
    resultados = chequeos()
    for r in resultados:
        print(f"[{'OK' if r.ok else 'FALLA'}] {r.nombre}: {r.detalle}")
    fallas = [r for r in resultados if not r.ok]
    print(f"\n{len(resultados)} chequeos, {len(fallas)} con falla"
          + (f": {', '.join(r.nombre for r in fallas)}" if fallas else ""))
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
