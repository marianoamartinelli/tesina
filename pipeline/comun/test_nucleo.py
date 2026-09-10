"""Tests del cierre de etapa: conteo de consultas al RAG y aviso al operador (ADR-032).

Correr: `.venv/bin/python -m pytest pipeline`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comun.nucleo import (  # noqa: E402
    RegistroJSONL,
    aviso_rag_sin_uso,
    cargar_corrida,
    correr_etapa,
    uso_rag,
)

RAIZ_PIPELINE = Path(__file__).resolve().parents[1]


def _corrida(tmp_path: Path, celda: str):
    repo = tmp_path / "repo"
    repo.mkdir()
    return cargar_corrida(RAIZ_PIPELINE / "config" / f"{celda}.yaml", repo, "backend",
                          harness_esperado=celda[0])


def _escribir_rag(corrida, eventos: list[str]) -> None:
    registro = RegistroJSONL(corrida.ruta_log_rag)
    for tipo in eventos:
        registro.evento(tipo, celda=corrida.celda)
    registro.cerrar()


def test_sin_rag_no_se_cuenta(tmp_path):
    corrida = _corrida(tmp_path, "b-sin-rag")
    assert uso_rag(corrida) is None
    assert aviso_rag_sin_uso(corrida, None) is None


def test_con_rag_sin_archivo_es_cero_y_avisa(tmp_path):
    corrida = _corrida(tmp_path, "b-con-rag")
    uso = uso_rag(corrida)
    assert uso == {"consultas_rag": 0, "arranques_servidor_rag": 0}
    aviso = aviso_rag_sin_uso(corrida, uso)
    assert aviso and "0 consultas" in aviso and "no arrancó" in aviso


def test_con_rag_cuenta_consultas_y_arranques(tmp_path):
    corrida = _corrida(tmp_path, "a-con-rag")
    _escribir_rag(corrida, ["servidor_rag_inicio", "consulta_rag", "servidor_rag_inicio",
                            "consulta_rag", "consulta_rag"])
    uso = uso_rag(corrida)
    assert uso == {"consultas_rag": 3, "arranques_servidor_rag": 2}
    assert aviso_rag_sin_uso(corrida, uso) is None


def test_con_rag_arranques_sin_consultas_avisa_sin_cortar(tmp_path):
    corrida = _corrida(tmp_path, "b-con-rag")
    _escribir_rag(corrida, ["servidor_rag_inicio"] * 4)
    uso = uso_rag(corrida)
    assert uso == {"consultas_rag": 0, "arranques_servidor_rag": 4}
    aviso = aviso_rag_sin_uso(corrida, uso)
    assert aviso and "arrancó 4 veces" in aviso


import pytest


@pytest.fixture(autouse=True)
def _sin_cadena(monkeypatch):
    """Los tests usan un CLI trivial sin docker: no hay red ni anvil de la celda."""
    import comun.contenedor as contenedor  # el mismo módulo que importa comun.nucleo
    monkeypatch.setattr(contenedor, "verificar_cadena", lambda corrida: None)


def test_evento_fin_lleva_el_conteo_y_no_corta(tmp_path, capsys):
    """`correr_etapa` con un CLI trivial (`true`): cierra con `fin`, cuenta y avisa."""
    corrida = _corrida(tmp_path, "b-con-rag")
    _escribir_rag(corrida, ["servidor_rag_inicio"])
    codigo = correr_etapa(corrida, "true", "0", "b", lambda c, p: ["true"])
    assert codigo == 0
    eventos = [json.loads(l) for l in corrida.ruta_log.read_text(encoding="utf-8").splitlines()]
    fin = [e for e in eventos if e["tipo"] == "fin"]
    assert len(fin) == 1
    assert fin[0]["consultas_rag"] == 0 and fin[0]["arranques_servidor_rag"] == 1
    assert "AVISO" in capsys.readouterr().out


def test_evento_fin_sin_rag_lleva_none(tmp_path, capsys):
    corrida = _corrida(tmp_path, "a-sin-rag")
    assert correr_etapa(corrida, "true", "0", "a", lambda c, p: ["true"]) == 0
    eventos = [json.loads(l) for l in corrida.ruta_log.read_text(encoding="utf-8").splitlines()]
    fin = next(e for e in eventos if e["tipo"] == "fin")
    assert fin["consultas_rag"] is None and fin["arranques_servidor_rag"] is None
    assert "AVISO" not in capsys.readouterr().out


def test_corte_tambien_lleva_el_conteo(tmp_path, capsys):
    corrida = _corrida(tmp_path, "b-con-rag")
    codigo = correr_etapa(corrida, "false", "0", "b", lambda c, p: ["false"])
    assert codigo != 0
    eventos = [json.loads(l) for l in corrida.ruta_log.read_text(encoding="utf-8").splitlines()]
    corte = next(e for e in eventos if e["tipo"] == "corte")
    assert corte["consultas_rag"] == 0
    assert "AVISO" in capsys.readouterr().out


@pytest.mark.parametrize("celda", ["a-con-rag", "b-con-rag"])
def test_la_ruta_del_log_rag_es_la_que_lee_el_servidor(tmp_path, celda):
    """El conteo lee el mismo archivo que el servidor MCP escribe (`--log`)."""
    from comun.nucleo import comando_servidor_rag
    from comun import contenedor
    corrida = _corrida(tmp_path, celda)
    comando = comando_servidor_rag(corrida, corrida.pasos[0])
    assert comando[comando.index("--log") + 1] == contenedor.traducir(corrida.ruta_log_rag, corrida)
