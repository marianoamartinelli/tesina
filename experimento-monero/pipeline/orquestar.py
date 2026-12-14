#!/usr/bin/env python3
"""Orquestador del experimento de nodo Monero: una corrida = una sesión de opencode.

Uso:
    orquestar.py <corrida> [--repo RUTA] [--dry-run]

    <corrida>  <celda>-r<N>, p. ej. nodo-con-corpus-low-r1 o plan-b-sin-corpus-r1
    --repo     repo satélite; por defecto
               $TESINA_RUNS/monero/<corrida>/tesina-run-<corrida>
               (TESINA_RUNS: ~/Desktop/projects/tesina-runs)
    --dry-run  imprime celda, modelo, hashes de prompts, corpus, nodo de referencia, los
               archivos de config y el comando completo, sin invocar Docker ni opencode y
               sin escribir nada. Si a la celda le falta algo para correr, lo avisa y
               muestra igual el resto.

Para una corrida real, usar `lanzar.sh`, que lo desacopla de la terminal. Una corrida
real se niega si a la celda le falta algo (prompts con marcadores sin completar,
generador de arranque, corpus o temas requeridos).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli  # noqa: E402
import nucleo  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("corrida", help="id de corrida, p. ej. nodo-con-corpus-low-r1")
    parser.add_argument("--repo", help="repo satélite (default: layout de TESINA_RUNS)")
    parser.add_argument("--dry-run", action="store_true",
                        help="mostrar qué se ejecutaría, sin Docker ni opencode")
    args = parser.parse_args(argv)

    exp = nucleo.cargar_experimento()
    try:
        corrida = nucleo.cargar_corrida(exp, args.corrida, args.repo,
                                        exigir_lista=not args.dry_run)
    except ValueError as exc:
        parser.error(str(exc))

    comando = cli.construir_comando(corrida)
    if args.dry_run:
        falta = nucleo.faltantes(corrida.celda)
        if falta:
            print(f"AVISO: la celda {corrida.celda.id} todavía no corre; falta "
                  f"{'; '.join(falta)}")
        problemas = nucleo.problemas_repo(corrida)
        if problemas:
            print("AVISO: el repo satélite no está listo: " + "; ".join(problemas))
        print(nucleo.resumen_dry_run(corrida, cli.version_agente(corrida, en_contenedor=False),
                                     comando, cli.archivos_previos(corrida)))
        return 0

    try:
        return nucleo.correr_sesion(corrida, comando, cli.config_opencode(corrida),
                                    lambda: cli.version_agente(corrida), preparar=cli.preparar)
    except RuntimeError as exc:
        # Repo o entorno no listos, o versión ilegible: no se lanzó nada ni hay JSONL. Si
        # la sesión ya había empezado, el JSONL tiene el `error_orquestador`.
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
