#!/usr/bin/env python3
"""Servidor MCP stdio que expone el índice BM25 del corpus como una herramienta.

Lo lanza el CLI de la familia adentro del contenedor, sólo en las celdas con RAG, con
el comando de `nucleo.comando_servidor_rag`:

    /opt/rag/bin/python /rag/servidor_mcp.py --config <json> --log <jsonl> --corrida <id>

El nombre de la herramienta, su descripción, `k` y la ruta del corpus salen del JSON de
`--config`, que escribe el orquestador desde `experimento.yaml`. No depende de PyYAML
ni de `nucleo`: en la imagen sólo hay `mcp` y este directorio. El algoritmo es el de
`indice.py` sin cambios.

`stdout` es del protocolo JSON-RPC; los diagnósticos van a `stderr` y el registro al
JSONL de `--log`: `servidor_rag_inicio`, una `consulta_rag` por llamada y
`servidor_rag_fin`. Cada proceso del servidor (el de la sesión y el de cada subagente)
appendea al mismo archivo.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import anyio  # noqa: E402
import mcp.types as tipos  # noqa: E402
from mcp.server.lowlevel import Server  # noqa: E402
from mcp.server.stdio import stdio_server  # noqa: E402

from indice import IndiceCorpus  # noqa: E402

NOMBRE_SERVIDOR = "corpus"
VERSION = "1.0.0"

# Un único parámetro de texto, sin descripción propia: todo lo que el modelo lee sobre
# la herramienta es `descripcion` del JSON de config.
ESQUEMA_CONSULTA = {
    "type": "object",
    "properties": {"consulta": {"type": "string"}},
    "required": ["consulta"],
    "additionalProperties": False,
}


class Registro:
    """JSONL con flush por línea."""

    def __init__(self, ruta: Path):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self._archivo = ruta.open("a", encoding="utf-8")

    def evento(self, tipo: str, **datos) -> None:
        linea = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tipo": tipo, **datos}
        self._archivo.write(json.dumps(linea, ensure_ascii=False) + "\n")
        self._archivo.flush()

    def cerrar(self) -> None:
        self._archivo.close()


def cargar_config(ruta: Path) -> dict:
    config = json.loads(ruta.read_text(encoding="utf-8"))
    faltan = {"herramienta", "descripcion", "k", "corpus"} - set(config)
    if faltan:
        raise ValueError(f"{ruta}: faltan las claves {sorted(faltan)}")
    return config


def construir_servidor(config: dict, indice: IndiceCorpus, registro: Registro | None,
                       corrida: str | None) -> Server:
    servidor: Server = Server(name=NOMBRE_SERVIDOR, version=VERSION)

    @servidor.list_tools()
    async def listar_herramientas() -> list[tipos.Tool]:
        return [tipos.Tool(name=config["herramienta"], description=config["descripcion"],
                           inputSchema=ESQUEMA_CONSULTA)]

    @servidor.call_tool()
    async def llamar_herramienta(nombre: str, argumentos: dict) -> list[tipos.ContentBlock]:
        if nombre != config["herramienta"]:
            raise ValueError(f"herramienta desconocida: {nombre!r}")
        consulta = argumentos["consulta"]
        pasajes = indice.consultar(consulta, k=config["k"])
        resultado = indice.formatear(consulta, k=config["k"])
        if registro is not None:
            registro.evento("consulta_rag", corrida=corrida, consulta=consulta,
                            k=config["k"],
                            pasajes=[{"documento": p.documento, "seccion": p.seccion,
                                      "puntaje": p.puntaje} for p in pasajes],
                            longitud_resultado=len(resultado))
        return [tipos.TextContent(type="text", text=resultado)]

    return servidor


async def _servir(servidor: Server) -> None:
    async with stdio_server() as (lectura, escritura):
        await servidor.run(lectura, escritura, servidor.create_initialization_options())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", required=True, type=Path,
                        help="JSON con herramienta, descripcion, k y corpus")
    parser.add_argument("--log", type=Path, help="JSONL donde registrar las consultas")
    parser.add_argument("--corrida", help="id de la corrida, para atribuir las consultas")
    args = parser.parse_args()

    config = cargar_config(args.config)
    indice = IndiceCorpus.desde_directorio(config["corpus"])
    registro = Registro(args.log) if args.log else None
    if registro is not None:
        registro.evento("servidor_rag_inicio", corrida=args.corrida,
                        herramienta=config["herramienta"], k=config["k"],
                        corpus=str(config["corpus"]), pasajes_indexados=indice._n)
    try:
        anyio.run(_servir, construir_servidor(config, indice, registro, args.corrida))
    finally:
        if registro is not None:
            registro.evento("servidor_rag_fin", corrida=args.corrida)
            registro.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
