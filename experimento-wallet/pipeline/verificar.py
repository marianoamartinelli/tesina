#!/usr/bin/env python3
"""Chequeo mecánico del pipeline antes de correr: exit ≠ 0 si falla algo.

Cada chequeo se nombra en la salida. Los que miran el comando o la config de opencode
inspeccionan lo que arman `cli.construir_comando` y `cli.config_opencode` para las celdas
del nivel base, no el código fuente. Los valores esperados están escritos acá y no se
importan de `cli.py` ni de `contenedor.py`: si alguno de los dos cambia, el chequeo
tiene que fallar.

Uso:
    .venv/bin/python experimento-wallet/pipeline/verificar.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli  # noqa: E402
import nucleo  # noqa: E402
from rag import indice  # noqa: E402

RAIZ_TESINA = nucleo.RAIZ.parent.parent


# Ningún prompt nombra herramientas ni productos de un proveedor.
TERMINOS_PROVEEDOR = [
    "claude", "codex", "anthropic", "openai", "gpt", "opus", "opencode",
    "websearch", "webfetch", "spawn_agent", "followup_task",
    "agents.md", "claude.md", "mcp",
]
# Los prompts comunes a las dos condiciones (sistema y tarea) no mencionan el RAG.
TERMINOS_RAG = ["rag", "corpus", "consultar_corpus", "bm25", "base de conocimiento"]

NO_MONTABLES = [RAIZ_TESINA / "evaluacion", RAIZ_TESINA / "experimento-wallet" / "evaluacion"]

PREFIJO_COMANDO = ["con-credenciales", "opencode", "run", "--standalone", "--format", "json",
                   "--archived", "--auto", "-m"]
NEGADAS = {"execute", "websearch", "webfetch", "generate_image", "generate_video", "question",
           "skill", "subagent", "opencode_list_mcp_events", "opencode_list_mcp_resources",
           "opencode_read_mcp_resource", "opencode_models", "opencode_session_move",
           "opencode_session_rename", "opencode_worktree_create", "opencode_worktree_list",
           "opencode_worktree_remove"}
NO_PROXY = "host.docker.internal,localhost,127.0.0.1"
ENTORNO_OPENCODE = {"OPENCODE_CONFIG": "/config/opencode.json",
                    "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
                    "OPENCODE_DISABLE_CLAUDE_CODE": "1",
                    "OPENCODE_DISABLE_MODELS_FETCH": "1",
                    "OPENCODE_DISABLE_AUTOUPDATE": "1"}
# Los únicos archivos de registro/ que entran al contenedor, read-only.
CONFIGS_MONTADAS = {"/config/opencode.json", "/config/sistema.md", "/config/rag.json"}
CREDENCIAL = "/run/credenciales/opencode.json"
# Variables con secretos que nunca van con `-e` (quedarían en la línea de comandos).
CREDENCIALES_EN_ENTORNO = {"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"}
DATOS_OPENCODE = "/home/agente/.local/share/opencode"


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
    celdas = nucleo.celdas(exp)
    ids = [c.id for c in celdas]
    esperados = {f"{n}-{f}-{c}-{e}" for n in ("base", "bls") for f in ("a", "b")
                 for c in ("sin-rag", "con-rag") for e in ("low", "high")}
    r = [Resultado("celdas.las-16", len(ids) == 16 and set(ids) == esperados,
                   f"{len(ids)} celdas" + ("" if set(ids) == esperados
                                           else f"; difieren: {sorted(set(ids) ^ esperados)}"))]
    base = {k: v for k, v in asdict(celdas[0]).items() if k not in nucleo.CAMPOS_FACTOR}
    distintos = sorted({k for c in celdas for k, v in asdict(c).items()
                        if k not in nucleo.CAMPOS_FACTOR and base[k] != v})
    r.append(Resultado("celdas.solo-difieren-en-factores", not distintos,
                       f"campos fuera de los factores que difieren: {distintos}" if distintos
                       else f"iguales en las 16: {sorted(base)}"))
    modelos = {(c.familia, f"{c.proveedor}/{c.modelo}") for c in celdas}
    r.append(Resultado("celdas.modelo-por-familia", len(modelos) == 2,
                       f"familia → modelo: {sorted(modelos)}"))
    return r


def chequear_niveles(exp: nucleo.Experimento) -> list[Resultado]:
    """Un chequeo por nivel: lo que le falta para poder correr."""
    r = []
    for n, nivel in exp.niveles.items():
        falta = nivel.faltantes()
        r.append(Resultado(f"nivel.{n}.listo", not falta,
                           f"nivel {n}: falta {'; '.join(falta)}" if falta else
                           f"nivel {n}: tarea, {len(nivel.datos)} dato(s), arranque y "
                           f"{len(nivel.temas_requeridos)} temas declarados"))
    return r


def chequear_prompts(exp: nucleo.Experimento) -> list[Resultado]:
    """Sistema y reglas de corpus: las 16 celdas. Tarea: la de cada nivel, en sus celdas."""
    r: list[Resultado] = []
    rutas = {"sistema": exp.ruta_sistema,
             **{f"tarea {n}": v.ruta_tarea for n, v in exp.niveles.items()},
             **{f"regla {c}": p for c, p in exp.rutas_regla_corpus.items()}}
    vacios = [n for n, p in rutas.items() if not p.is_file() or not p.read_text("utf-8").strip()]
    r.append(Resultado("prompts.existen-y-no-vacios", not vacios,
                       f"faltan o están vacíos: {vacios}" if vacios else
                       ", ".join(str(p.relative_to(exp.raiz)) for p in rutas.values())))
    if vacios:
        return r

    celdas = nucleo.celdas(exp)
    sistema = exp.ruta_sistema.read_text("utf-8").rstrip("\n") + "\n\n"
    malos = [c.id for c in celdas if nucleo.sistema_compuesto(c)
             != sistema + c.ruta_regla_corpus.read_text("utf-8").rstrip("\n") + "\n"]
    reglas = {c: p.read_text("utf-8") for c, p in exp.rutas_regla_corpus.items()}
    distintas = reglas["sin-rag"].strip() != reglas["con-rag"].strip()
    por_condicion = {cond: {nucleo.sha256_texto(nucleo.sistema_compuesto(c))
                            for c in celdas if c.corpus == cond} for cond in exp.corpus}
    ok = not malos and distintas and all(len(h) == 1 for h in por_condicion.values())
    r.append(Resultado(
        "prompts.sistema-difiere-solo-en-regla-de-corpus", ok,
        "sistema compuesto = sistema.md + regla de corpus; un hash por condición "
        f"({', '.join(f'{k}: {next(iter(v))[:12]}' for k, v in por_condicion.items())})"
        if ok else f"mal compuestos: {malos}; reglas distintas: {distintas}; "
                   f"hashes por condición: {por_condicion}"))

    for n, nivel in exp.niveles.items():
        celdas_n = nucleo.celdas(exp, n)
        tareas = {nucleo.sha256_texto(nucleo.prompt_tarea(c)) for c in celdas_n}
        r.append(Resultado(f"prompts.{n}.tarea-identica-en-sus-{len(celdas_n)}-celdas",
                           len(tareas) == 1,
                           f"{nivel.ruta_tarea.name}, sha256 {next(iter(tareas))[:12]}"
                           if len(tareas) == 1 else f"{len(tareas)} versiones"))

    proveedor = {n: _menciona(p.read_text("utf-8"), TERMINOS_PROVEEDOR) for n, p in rutas.items()}
    proveedor = {n: t for n, t in proveedor.items() if t}
    r.append(Resultado("prompts.sin-proveedores-ni-productos", not proveedor,
                       f"aparecen: {proveedor}" if proveedor else
                       f"ninguno de {TERMINOS_PROVEEDOR}"))

    comunes = {n: _menciona(p.read_text("utf-8"), TERMINOS_RAG)
               for n, p in rutas.items() if not n.startswith("regla")}
    comunes = {n: t for n, t in comunes.items() if t}
    r.append(Resultado("prompts.comunes-no-mencionan-el-rag", not comunes,
                       f"aparecen: {comunes}" if comunes
                       else "sistema.md y " + ", ".join(v.ruta_tarea.name
                                                        for v in exp.niveles.values())))

    herramienta = exp.rag.herramienta
    con, sin = herramienta in reglas["con-rag"], herramienta in reglas["sin-rag"]
    r.append(Resultado("prompts.herramienta-solo-en-con-rag", con and not sin,
                       f"`{herramienta}` en corpus-con-rag.md: {con}; en corpus-sin-rag.md: {sin}"))

    texto_sistema = rutas["sistema"].read_text("utf-8")
    reglas_integridad = {
        "hashlib.algorithms_guaranteed": "hashlib.algorithms_guaranteed" in texto_sistema,
        "también en pruebas y scripts auxiliares": "ni siquiera para comparar" in texto_sistema,
        "sin otros modelos ni agentes": "no invoques otros modelos" in texto_sistema,
    }
    faltan_reglas = [k for k, v in reglas_integridad.items() if not v]
    r.append(Resultado("prompts.sistema-reglas-de-integridad", not faltan_reglas,
                       f"faltan: {faltan_reglas}" if faltan_reglas
                       else "; ".join(reglas_integridad)))

    for n, nivel in exp.niveles.items():
        tarea = nivel.ruta_tarea.read_text("utf-8")
        arranque = nivel.arranque
        if arranque is None:
            r.append(Resultado(f"prompts.{n}.tarea-trae-arranque-y-datos", False,
                               f"nivel {n} sin contrato de arranque"))
            continue
        # La cadena (nodo y USDC-mock) se exige sólo al nivel cuyo arranque la configura.
        con_cadena = "RPC_URL" in arranque["variables"]
        requeridos = [arranque["comando"], arranque["tests"], arranque["salud"].split()[-1],
                      *arranque["variables"], *(d.destino for d in nivel.datos)]
        if con_cadena:
            requeridos += [exp.cadena["rpc_url"], exp.cadena["usdc_mock"]]
        faltan = [t for t in requeridos if t not in tarea]
        r.append(Resultado(f"prompts.{n}.tarea-trae-arranque-y-datos", not faltan,
                           f"faltan en {nivel.ruta_tarea.name}: {faltan}" if faltan else
                           f"comando, tests, salud, {len(arranque['variables'])} variable(s)"
                           + (", nodo, USDC-mock" if con_cadena else "")
                           + f" y {len(nivel.datos)} dato(s)"))
    return r


def _sha_manifest(manifest: Path) -> dict[str, str]:
    """`documentos/<archivo>` → SHA-256, de la tabla de un `manifest.md` de corpus."""
    texto = manifest.read_text("utf-8") if manifest.is_file() else ""
    return dict(re.findall(r"`documentos/([^`]+)`.*?\b([0-9a-f]{64})\b", texto))


DIR_DATOS = nucleo.RAIZ / "datos"
# Datos generados por el pipeline → su generador, que con `--check` regenera y verifica.
GENERADORES = {
    "constantes.json": DIR_DATOS / "generar_constantes.py",
    "constantes-bls.json": DIR_DATOS / "generar_constantes_bls.py",
}


def _generador_check(nombre: str) -> Resultado:
    generador, archivo = GENERADORES[nombre], DIR_DATOS / nombre
    titulo = f"datos.{Path(nombre).stem}-regenera-verificado"
    faltan = [p.name for p in (generador, archivo) if not p.is_file()]
    if faltan:
        return Resultado(titulo, False, f"no existe {' ni '.join(faltan)} en {DIR_DATOS}")
    salida = subprocess.run([sys.executable, "-B", str(generador), "--check"],
                            capture_output=True, text=True)
    ok = salida.returncode == 0
    ultimas = (salida.stdout + salida.stderr).strip().splitlines()
    return Resultado(titulo, ok,
                     f"{generador.name} --check: verificado y el archivo versionado coincide"
                     if ok else (ultimas[-1][:300] if ultimas else f"exit {salida.returncode}"))


def chequear_datos(exp: nucleo.Experimento) -> list[Resultado]:
    """Por nivel: cada dato tomado de un corpus coincide con el SHA-256 de su
    `manifest.md`, y los generados por el pipeline se regeneran verificados (un chequeo
    por archivo generado, compartido entre niveles)."""
    r: list[Resultado] = []
    generados: list[str] = []
    for n, nivel in exp.niveles.items():
        fallas, del_corpus = [], []
        for dato in nivel.datos:
            if dato.origen.name in GENERADORES and dato.origen.parent == DIR_DATOS:
                if dato.origen.name not in generados:
                    generados.append(dato.origen.name)
            elif dato.origen.parent.name == "documentos":
                manifest = _sha_manifest(dato.origen.parent.parent / "manifest.md")
                real = nucleo.sha256_archivo(dato.origen) if dato.origen.is_file() else None
                del_corpus.append(dato.origen.name)
                if real is None or manifest.get(dato.origen.name) != real:
                    fallas.append(f"{dato.origen.name}: sha256 {real and real[:12]} ≠ "
                                  f"manifest {manifest.get(dato.origen.name)}")
            else:
                fallas.append(f"{dato.origen}: ni de un corpus ni generado por el pipeline")
        r.append(Resultado(f"datos.{n}.origen-verificable", not fallas, "; ".join(fallas) or
                           f"{len(nivel.datos)} dato(s): "
                           + ", ".join(f"{d} con el SHA-256 de su manifest" for d in del_corpus)
                           + ("; " if del_corpus else "")
                           + ", ".join(d.origen.name for d in nivel.datos
                                       if d.origen.name in GENERADORES) + " generado(s)"))
    return r + [_generador_check(nombre) for nombre in generados]


def chequear_specs(exp: nucleo.Experimento) -> list[Resultado]:
    """Por nivel: la spec que `crear-repo.sh` copia no trae archivos de reglas (tampoco
    los datos), y una spec de directorio con `auditar.py` pasa su auditor."""
    r: list[Resultado] = []
    for n, nivel in exp.niveles.items():
        spec = nivel.spec
        if spec.tag is not None:
            salida = subprocess.run(["git", "-C", str(RAIZ_TESINA), "ls-tree", "-r",
                                     "--name-only", spec.tag, "spec"],
                                    capture_output=True, text=True)
            if salida.returncode != 0:
                r.append(Resultado(f"repo.{n}.sin-archivos-de-reglas", False,
                                   f"no se pudo listar {spec.tag}: {salida.stderr.strip()}"))
                continue
            rutas = salida.stdout.split()
        else:
            rutas = ["spec/" + a.relative_to(spec.directorio).as_posix()
                     for a in nucleo._archivos_spec(spec.directorio, spec.excluir)]
        rutas += [d.destino for d in nivel.datos]
        reglas = [x for x in rutas if any(p.lower() in nucleo.ARCHIVOS_DE_REGLAS
                                          for p in PurePosixPath(x).parts)]
        r.append(Resultado(f"repo.{n}.sin-archivos-de-reglas", not reglas,
                           f"traería: {reglas}" if reglas else
                           f"spec/ ({spec.describir()}, {len(rutas) - len(nivel.datos)} "
                           f"archivos) y datos sin archivos de reglas"))
        if spec.directorio is not None and (spec.directorio / "auditar.py").is_file():
            salida = subprocess.run([sys.executable, "-B", str(spec.directorio / "auditar.py")],
                                    capture_output=True, text=True, cwd=RAIZ_TESINA)
            texto = (salida.stdout + salida.stderr).strip()
            ok = salida.returncode == 0 and "Sin problemas" in texto
            r.append(Resultado(f"spec.{n}.auditar", ok,
                               texto.splitlines()[-1][:300] if texto else
                               f"exit {salida.returncode} sin salida"))
    return r


def chequear_bm25(exp: nucleo.Experimento) -> list[Resultado]:
    ok = (exp.rag.k1, exp.rag.b) == (indice.K1, indice.B)
    return [Resultado("rag.bm25-coincide-con-indice", ok,
                      f"yaml k1={exp.rag.k1} b={exp.rag.b}; indice.py K1={indice.K1} B={indice.B}")]


def _corridas(exp: nucleo.Experimento, tmp: Path) -> list[nucleo.Corrida]:
    """Una corrida por celda, de los 2 niveles: el comando y el `docker run` no dependen
    de que el nivel esté listo, así que se inspeccionan igual (`exigir_listo=False`)."""
    corridas = []
    for c in nucleo.celdas(exp):
        id_ = f"{c.id}-r1"
        repo = tmp / id_ / f"tesina-run-{id_}"
        repo.mkdir(parents=True)
        corridas.append(nucleo.cargar_corrida(exp, id_, repo, marca_tiempo="verificar",
                                              exigir_listo=False))
    return corridas


def chequear_opencode(exp: nucleo.Experimento, corridas: list[nucleo.Corrida]) -> list[Resultado]:
    fallas, mcp_fallas = [], []
    for corrida in corridas:
        c = corrida.celda
        cmd = cli.construir_comando(corrida)
        i = cmd.index("con-credenciales") if "con-credenciales" in cmd else -1
        agente = cmd[i:] if i >= 0 else []
        esperado = PREFIJO_COMANDO + [f"{exp.familias[c.familia]['proveedor']}/"
                                      f"{exp.familias[c.familia]['modelo']}#{c.esfuerzo}"]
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
        if negadas != NEGADAS:
            fallas.append(f"{c.id}: negadas={sorted(negadas)}")
        servidores = config.get("mcp", {}).get("servers", {})
        if c.rag:
            srv = servidores.get("corpus", {})
            ok = (list(servidores) == ["corpus"] and srv.get("codemode") is False
                  and srv.get("command", [None])[:2] == ["/opt/rag/bin/python", "/rag/servidor_mcp.py"]
                  and "/config/rag.json" in srv.get("command", []))
            if not ok:
                mcp_fallas.append(f"{c.id}: mcp={servidores}")
        elif servidores or "servidor_mcp" in str(config):
            mcp_fallas.append(f"{c.id}: sin RAG y mcp={servidores}")
    return [
        Resultado("opencode.comando-modelo-esfuerzo-y-config", not fallas, "; ".join(fallas) or
                  "16 celdas: con-credenciales opencode run --standalone --format json "
                  "--archived --auto -m <proveedor>/<modelo>#<esfuerzo de la celda>; "
                  "update disable, websearch false, instructions /config/sistema.md, "
                  f"{len(NEGADAS)} herramientas negadas (execute, subagent, web, …)"),
        Resultado("opencode.mcp-solo-con-rag-y-sin-codemode", not mcp_fallas,
                  "; ".join(mcp_fallas) or
                  "8 celdas con RAG: único servidor `corpus`, codemode false; 8 sin RAG: ninguno"),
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
        if "--add-host" in cmd:
            fallas.append(f"{c.id}: lleva --add-host")
        if _valor(cmd, "--entrypoint") != [""]:
            fallas.append(f"{c.id}: --entrypoint={_valor(cmd, '--entrypoint')}")
        env = dict(v.split("=", 1) for v in _valor(cmd, "-e"))
        for clave in ("HTTPS_PROXY", "HTTP_PROXY"):
            if env.get(clave) != url:
                fallas.append(f"{c.id}: {clave}={env.get(clave)}")
        if env.get("NO_PROXY") != NO_PROXY:
            fallas.append(f"{c.id}: NO_PROXY={env.get('NO_PROXY')}")
        for clave, valor in ENTORNO_OPENCODE.items():
            if env.get(clave) != valor:
                fallas.append(f"{c.id}: {clave}={env.get(clave)}")
        archivos_env = _valor(cmd, "--env-file")
        if c.familia == "a":
            env_files.update(archivos_env)
            if len(archivos_env) != 1:
                fallas.append(f"{c.id}: familia a con --env-file={archivos_env}")
        elif archivos_env:
            fallas.append(f"{c.id}: familia b recibe --env-file {archivos_env} (token de la a)")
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
               if _bajo(o, exp.niveles[c.nivel].rag.ruta_corpus) or _bajo(o, nucleo.RUTA_RAG)
               or d in ("/corpus", "/rag", "/config/rag.json")}
        if c.rag and rag != {"/corpus": "ro", "/rag": "ro", "/config/rag.json": "ro"}:
            fallas.append(f"{c.id}: con RAG y montajes del RAG {rag}")
        if c.rag and (destinos.get("/corpus") or (None,))[0] != exp.niveles[c.nivel].rag.ruta_corpus:
            fallas.append(f"{c.id}: /corpus no es el corpus del nivel {c.nivel}")
        if not c.rag and rag:
            fallas.append(f"{c.id}: sin RAG y monta {rag}")
        credencial = destinos.get(CREDENCIAL)
        if (credencial is None or credencial[1] != "ro"
                or credencial[0].name != f"credenciales-{c.familia}.json"):
            fallas.append(f"{c.id}: la credencial en {CREDENCIAL} no es "
                          f"credenciales-{c.familia}.json ro ({credencial})")
    if len(env_files) != 1:
        fallas.append(f"--env-file distintos en la familia a: {env_files}")
    if imagenes != {f"tesina/wallet-agente:{exp.tag_imagen}"}:
        fallas.append(f"imágenes: {imagenes}")
    return [Resultado(
        "docker.red-interna-proxy-y-montajes", not fallas, "; ".join(fallas) or
        f"16 celdas: --network red-gen-<corrida>, proxy {url}, sin --add-host, "
        f"--entrypoint '', variables OPENCODE_*, montado/ en /logs, datos de opencode en "
        f"un montaje propio, de registro/ sólo las "
        f"configs ro, sin evaluacion/, corpus (el del nivel) y rag sólo con RAG, cada familia sólo con su "
        f"credencial (credenciales-<familia>.json ro; --env-file sólo en a), "
        f"imagen tesina/wallet-agente:{exp.tag_imagen}")]


def _coincide(nombre: str, subcadena: str) -> bool:
    return re.search(re.escape(subcadena.lower()) + r"(?![0-9])", nombre.lower()) is not None


def chequear_temas(exp: nucleo.Experimento) -> list[Resultado]:
    """Un chequeo por nivel con temas declarados: cada tema tiene al menos un documento
    en el corpus de ese nivel (`niveles.<nivel>.corpus`)."""
    r = []
    for n, nivel in exp.niveles.items():
        if nivel.temas_requeridos is None:
            continue
        corpus = nivel.rag.ruta_corpus
        archivos = sorted(p.name for p in corpus.iterdir() if p.is_file()) if corpus.is_dir() else []
        cubiertos, faltan = {}, []
        for tema, subcadenas in nivel.temas_requeridos:
            docs = [a for a in archivos if any(_coincide(a, s) for s in subcadenas)]
            if docs:
                cubiertos[tema] = docs
            else:
                faltan.append(tema)
        r.append(Resultado(f"corpus.{n}.un-documento-por-tema-requerido", not faltan,
                           f"nivel {n}: faltan documentos para {len(faltan)} temas: "
                           f"{', '.join(faltan)} (cubiertos: {', '.join(cubiertos)})" if faltan else
                           f"nivel {n}: {len(cubiertos)} temas cubiertos en {len(archivos)} "
                           f"documentos de {corpus}"))
    return r


def chequeos() -> list[Resultado]:
    exp = nucleo.cargar_experimento()
    resultados = (chequear_celdas(exp) + chequear_niveles(exp) + chequear_prompts(exp)
                  + chequear_datos(exp) + chequear_specs(exp) + chequear_bm25(exp))
    with tempfile.TemporaryDirectory() as tmp:
        corridas = _corridas(exp, Path(tmp))
        resultados += chequear_opencode(exp, corridas) + chequear_docker(exp, corridas)
    return resultados + chequear_temas(exp)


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
