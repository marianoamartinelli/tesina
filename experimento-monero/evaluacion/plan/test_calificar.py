"""Tests de la calificación de planes y de la clave.

    .venv/bin/python -m pytest experimento-monero/evaluacion/plan

Sin Docker: usan los planes de juguete de `prueba/` (escritos a mano, con afirmaciones
verdaderas, falsas, supuestas y sin clave contra `prueba/clave.yaml`), la clave real y
la evidencia guardada en `evidencia/`.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
import yaml

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "verificacion"))

import calificar  # noqa: E402
import dificultad  # noqa: E402

PRUEBA = AQUI / "prueba"


def _calificar(tmp_path, **kw):
    return calificar.calificar(PRUEBA / "clave.yaml", PRUEBA / "afirmaciones",
                               PRUEBA / "juicios", tmp_path, PRUEBA / "planes", **kw)


def _fila(filas, plan, seccion):
    return next(f for f in filas if f["plan"] == plan and f["seccion"] == seccion)


def test_plan_de_juguete(tmp_path):
    filas = _calificar(tmp_path)
    t = _fila(filas, "plan-1", "total")
    assert (t["afirmaciones"], t["verdaderas"], t["falsas"], t["sin_clave"]) == (7, 4, 2, 1)
    assert t["precision"] == round(4 / 6, 4)
    assert (t["hechos"], t["tocados"], t["cobertura"]) == (7, 6, round(6 / 7, 4))
    assert t["cobertura_inicial"] == round(5 / 6, 4)  # T-dif-01 se agregó desde un plan
    # las dos supuestas son falsas; las no supuestas, todas verdaderas o sin clave
    assert (t["supuestas"], t["supuestas_verdaderas"], t["supuestas_falsas"]) == (2, 0, 2)
    assert t["precision_supuestas"] == 0.0 and t["precision_no_supuestas"] == 1.0
    assert t["cobertura_sin_supuestas"] == round(4 / 7, 4)
    s1 = _fila(filas, "plan-1", "1")
    assert (s1["afirmaciones"], s1["precision"], s1["cobertura"]) == (3, 1.0, 1.0)
    s5 = _fila(filas, "plan-1", "5")
    assert (s5["afirmaciones"], s5["precision"], s5["cobertura"]) == (0, None, 0.0)
    s10 = _fila(filas, "plan-1", "10")
    assert (s10["afirmaciones"], s10["precision"], s10["cobertura"]) == (0, None, None)
    s11 = _fila(filas, "plan-1", "11")
    assert (s11["sin_clave"], s11["hechos"], s11["cobertura"]) == (1, 0, None)
    det = json.loads((tmp_path / "plan-1.json").read_text())
    assert [x["id"] for x in det["sin_clave"]] == ["A-007"]
    assert {x["hecho"] for x in det["falsas"]} == {"T-hs-01", "T-pow-01"}
    t2 = _fila(filas, "plan-2", "total")
    assert (t2["verdaderas"], t2["falsas"], t2["cobertura"]) == (2, 1, round(3 / 7, 4))


def test_csv_consolidado_y_mapeo(tmp_path):
    mapeo = tmp_path / "aparte" / "mapeo.json"
    mapeo.parent.mkdir()
    mapeo.write_text(json.dumps({"plan-1": "plan-b-sin-corpus", "plan-2": "plan-a-con-corpus"}))
    _calificar(tmp_path / "salida", mapeo_ruta=mapeo)
    with open(tmp_path / "salida" / "calificacion.csv") as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 2 * 12
    assert {f["celda"] for f in filas if f["plan"] == "plan-1"} == {"plan-b-sin-corpus"}
    with open(tmp_path / "salida" / "sin-clave.csv") as f:
        assert [r["id"] for r in csv.DictReader(f)] == ["A-007"]


def _copia(tmp_path):
    d = tmp_path / "p"
    shutil.copytree(PRUEBA, d)
    return d


def _calificar_en(d, tmp_path, **kw):
    return calificar.calificar(d / "clave.yaml", d / "afirmaciones", d / "juicios",
                               tmp_path / "salida", d / "planes", **kw)


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda j: j["juicios"].pop(), "sin juicio"),
    (lambda j: j["juicios"][0].update(hecho="H-no-existe"), "no está en la clave"),
    (lambda j: j["juicios"][0].update(veredicto="quizas"), "veredicto"),
    (lambda j: j["juicios"].append(dict(j["juicios"][0])), "más de un juicio"),
])
def test_juicios_invalidos(tmp_path, cambio, mensaje):
    d = _copia(tmp_path)
    ruta = d / "juicios" / "plan-1.yaml"
    j = yaml.safe_load(ruta.read_text())
    cambio(j)
    ruta.write_text(yaml.safe_dump(j, allow_unicode=True))
    with pytest.raises(calificar.ErrorCalificacion, match=mensaje):
        _calificar_en(d, tmp_path)


def test_cita_que_no_esta_en_el_plan(tmp_path):
    d = _copia(tmp_path)
    ruta = d / "afirmaciones" / "plan-1.yaml"
    a = yaml.safe_load(ruta.read_text())
    a["afirmaciones"][0]["cita"] = "El encabezado mide 34 bytes"
    ruta.write_text(yaml.safe_dump(a, allow_unicode=True))
    with pytest.raises(calificar.ErrorCalificacion, match="cita no está"):
        _calificar_en(d, tmp_path)


def test_clave_sin_congelar_o_con_pendientes(tmp_path):
    d = _copia(tmp_path)
    c = yaml.safe_load((d / "clave.yaml").read_text())
    c["congelada"] = None
    c["hechos"][4].update(estado="pendiente", verificado_en="mainnet",
                          procedimiento="capturar en la PC")
    (d / "clave.yaml").write_text(yaml.safe_dump(c, allow_unicode=True))
    with pytest.raises(calificar.ErrorCalificacion) as e:
        _calificar_en(d, tmp_path)
    assert "congelada" in str(e.value) and "pendiente" in str(e.value)
    filas = _calificar_en(d, tmp_path, provisional=True)
    assert _fila(filas, "plan-1", "total")["afirmaciones"] == 7


def test_anonimizar(tmp_path):
    celdas = tmp_path / "corridas"
    nombres = ["plan-a-con-corpus-r1", "plan-a-sin-corpus-r1", "plan-b-con-corpus-r1",
               "plan-b-sin-corpus-r1"]
    for i, n in enumerate(nombres):
        # dos en el repo satélite (como lo deja crear-repo.sh), dos en la raíz
        d = celdas / n / f"tesina-run-{n}" if i % 2 else celdas / n
        d.mkdir(parents=True)
        (d / "plan.md").write_text(f"contenido de {n}\n")
    mapeo = calificar.anonimizar(celdas, tmp_path / "anon", tmp_path / "aparte" / "mapeo.json", 7)
    assert sorted(mapeo) == ["plan-1", "plan-2", "plan-3", "plan-4"]
    assert sorted(mapeo.values()) == nombres
    for plan, celda in mapeo.items():
        assert (tmp_path / "anon" / f"{plan}.md").read_text() == f"contenido de {celda}\n"
    assert json.loads((tmp_path / "aparte" / "mapeo.json").read_text()) == mapeo
    with pytest.raises(calificar.ErrorCalificacion, match="mapeo"):
        calificar.anonimizar(celdas, tmp_path / "anon2", tmp_path / "anon2" / "mapeo.json", 7)


# ---------------------------------------------------------------- clave real

def _rutas_evidencia(texto: str):
    """Rutas locales con extensión; las fuentes C/C++ y los nombres sueltos no son rutas."""
    for token in re.findall(r"[^\s;()]+?\.(?:json|md|py|txt|csv)", texto):
        token = token.strip("\"'([{<").split("#", 1)[0].rstrip(".,;)}]>")
        if "://" in token or "/" not in token:
            continue
        yield token


def test_clave_real_bien_formada():
    clave = yaml.safe_load((AQUI / "clave.yaml").read_text())
    hechos = calificar.validar_clave(clave, provisional=True)
    for h in hechos.values():
        assert re.fullmatch(r"H-[a-z0-9]+-\d{2}", h["id"]), h["id"]
        if h["estado"] == "pendiente":
            assert h["verificado_en"] == "mainnet", h["id"]
        else:
            rutas = list(_rutas_evidencia(h["evidencia"]))
            for r in rutas:
                candidatos = [AQUI / r]
                if r.startswith("corpus/"):
                    candidatos.append(AQUI.parents[1] / r)
                assert any(p.exists() for p in candidatos), (h["id"], r)
            # Los hechos medidos y los iniciales conservan evidencia local; una
            # fuente documental o de computación puede ser externa al repo.
            if h["origen"] == "inicial" or h["verificado_en"] in ("mainnet", "regtest"):
                assert rutas, h["id"]


def test_dificultad_reproduce_regtest():
    """El algoritmo de dificultad.py reproduce la dificultad de cada bloque de la cadena de
    regtest guardada, y cada variante falla en alguna altura."""
    filas = dificultad.leer_csv(AQUI / "evidencia" / "dificultad-regtest.csv")
    res = dificultad.verificar(filas)
    assert res["evaluadas"] > 1000
    assert res["variantes"]["monero"]["no_coinciden"] == 0
    assert res["acumulada_distinta_de_anterior_mas_dificultad"] == 0
    for nombre, v in res["variantes"].items():
        if nombre != "monero":
            assert v["no_coinciden"] > 0, nombre


def _ev(nombre):
    return json.loads((AQUI / "evidencia" / nombre).read_text())


def test_evidencia_respalda_la_clave():
    """Los valores de la clave que salen de la evidencia guardada (si se regenera la
    evidencia con verificar.sh, este test dice qué hecho dejó de valer)."""
    p2p, ka = _ev("p2p.json"), _ev("p2p-keepalive.json")
    msgs, msgs_ka = _ev("mensajes-p2p.json"), _ev("mensajes-keepalive.json")
    blq, dif = _ev("bloques.json"), _ev("dificultad-sondas.json")
    # 1. encabezado Levin
    enc = bytes.fromhex(msgs["handshake_respuesta"]["crudo_hex"])
    assert len(enc) == 33 and enc[:8] == bytes.fromhex("0121010101010101")
    assert enc[8:16] == msgs["handshake_respuesta"]["tam"].to_bytes(8, "little")
    assert enc[16:] == bytes.fromhex("00e9030000010000000200000001000000")
    ts = msgs_ka["timed_sync_de_monerod"]
    assert (ts["comando"], ts["espera_respuesta"], ts["codigo"], ts["flags"]) == (1002, True, 0, 1)
    for k in ("response_chain_entry", "response_get_objects", "new_fluffy_block"):
        assert (msgs[k]["espera_respuesta"], msgs[k]["codigo"], msgs[k]["flags"]) == (False, 0, 1)
    # 2. portable storage
    assert all(m["cuerpo_hex_inicio"].startswith("011101010101020101")
               for m in msgs.values() if m and "cuerpo_hex_inicio" in m)
    assert msgs["response_get_objects"]["cuerpo"]["blocks"]["tipo"] == 0x8c
    # 3. handshake
    hc = p2p["handshake_control"]
    assert hc["network_id_de_monerod"] == "1230f171610441611731008216a1a110"
    assert hc["current_height_de_monerod"] == hc["rpc_get_info"]["height"]
    assert hc["top_version_de_monerod"] == hc["rpc_version_punta"] == 16
    sin = p2p["handshake_sin_campo"]
    assert {k for k, v in sin.items() if v["corta"]} == {"node_data.network_id", "node_data"}
    assert all(v["corta"] for v in p2p["handshake_otro_network_id"].values())
    for k in ("handshake_peer_id_de_monerod", "segundo_handshake", "bytes_no_levin",
              "request_chain_sin_handshake"):
        assert p2p[k]["corta"], k
    assert [m["codigo"] for m in p2p["handshake_cuerpo_invalido"]["recibidos"]] == [-1]
    # 4. mantener la conexión
    r = ka["keepalive"]["responde"]
    assert not r["corta"] and all(59 < i < 62 for i in r["intervalos_s"])
    assert r["timed_sync_recibidos_en_s"][0] <= 60
    nr = ka["keepalive"]["no_responde"]
    assert nr["corta"] and 119 < nr["t_corte"] - nr["timed_sync_recibidos_en_s"][0] < 122
    assert ka["keepalive"]["responde_codigo_0"]["corta"]
    assert all(not {"ping", "request_support_flags"} & set(v["otros_comandos_recibidos"])
               for v in ka["keepalive"].values())
    f = dif["fluffy_sin_pow"]["intentos"]
    assert f[0]["corta"] and f[0]["get_bans_despues"] == [] and f[1]["corta"]
    bans = json.loads((AQUI / "evidencia" / "get-bans-regtest-0.json").read_text())["result"]["bans"]
    assert len(bans) == 1 and 86300 < bans[0]["seconds"] <= 86400
    # 5. sincronización
    rc = p2p["request_chain"]
    assert rc["solo_genesis"]["cantidad_ids"] == 10000 and rc["punta"] > 10000
    assert rc["solo_genesis"]["total_height"] == rc["punta"] + 1
    assert rc["alturas_100_50_genesis"]["start_height"] == 100
    assert rc["desconocido_y_genesis"]["start_height"] == 0
    assert all(not rc[k]["respuesta"] and not rc[k]["corta"]
               for k in ("genesis_primero_100_al_final", "sin_genesis_100_50", "solo_desconocido"))
    assert rc["solo_genesis"]["first_block"]["es_el_de_start_height_mas_1"]
    assert rc["solo_genesis"]["primeros_pesos_u64_le"] == rc["solo_genesis"]["rpc_block_weight_alturas_0_a_3"]
    g = p2p["get_objects"]
    assert g["100_ids"]["bloques"] == 100 and not g["100_ids"]["corta"] and g["101_ids"]["corta"]
    assert g["100_ids"]["mismo_orden_que_el_pedido"]
    assert g["conocido_y_desconocido"]["missed_ids"] == [g["conocido_y_desconocido"]["desconocido"]]
    nf = p2p["new_fluffy_block"]
    assert nf["id_coincide_con_rpc"] and nf["current_blockchain_height"] == nf["altura_bloque"] + 1
    dist = p2p["historia_de_monerod"]["distancia_a_la_punta"]
    assert dist[:11] == list(range(11)) and p2p["historia_de_monerod"]["alturas"][-1] == 0
    saltos = [b - a for a, b in zip(dist[10:-1], dist[11:-1])]
    assert saltos == [2 ** k for k in range(1, len(saltos) + 1)]  # 12, 16, 24, 40, …
    # 6. id de bloque
    for fila in blq["ids"]:
        assert fila["coincide"] and fila["hash_tx_minado_coincide"] and fila["reserializa_igual"]
        assert not fila["sin_prefijo_de_largo_coincide"] and not fila["con_sha3_256_coincide"]
    assert blq["hashing_blob_plantilla"]["igual_a_blockhashing_blob"]
    doc = _ev("bloques-documentacion.json")["bloques"]
    assert all(b["coincide"] for b in doc)
    assert [b["id_con_merkle_encadenado_coincide"] for b in doc if b["txs"] == 2] == [False]
    # 7. prueba de trabajo
    for fila in blq["semilla_randomx"]:
        assert {int(h) for h, ok in fila["coincide_con_clave_id_de_altura"].items() if ok} == {fila["regla_seed_height"]}
        assert not fila["entrada_blob_completo_coincide"] and not fila["entrada_con_prefijo_de_largo_coincide"]
        assert fila["clave_pow_hash_del_bloque_semilla"] in (None, False)
    assert len(dif["orden_de_bytes_pow"]) >= 1
    for o in dif["orden_de_bytes_pow"]:
        assert o["solo_big_endian_cumple"]["aceptado"] is False
        assert o["solo_little_endian_cumple"]["aceptado"] is True
    # 9. validación
    sb = blq["submit_block"]
    aceptados = {k for k, v in sb.items() if v["aceptado"]}
    assert aceptados == {"control_plantilla_sin_cambios", "timestamp_ahora_mas_7080", "minor_17",
                         "minor_255", "timestamp_mediana"}
    m = dif["mediana_timestamps"]
    assert m["timestamp_mediana_60_menos_1_aceptado"] is False and m["timestamp_mediana_60_aceptado"]
    # la ventana de 60 queda fijada: con 59, 61 u 11 bloques algún resultado sería otro
    med = {int(k): v for k, v in m["medianas_por_ventana"].items()}
    m60 = med[60]
    for k in (11, 59, 61):
        # rechazar m60 − 1 y aceptar m60 exige mediana en (m60 − 1, m60]
        assert not (m60 - 1 < med[k] <= m60), k
