import csv
import json
import shutil
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "prueba"))

import criterios  # noqa: E402
import pcap_sintetico as ps  # noqa: E402

NODO_IP = "172.20.0.5"
PARES = ["198.51.100.1:18080", "198.51.100.2:18080"]
IMPOSTOR = "172.20.0.6:18080"
T = 1000.0          # SIGTERM
H0, PUNTA = 100, 110


def hid(h, sal="r"):
    return f"{sal}{h:063x}"[:64] if sal != "r" else f"{h:064x}"


def tanda(tmp_path, *, lineas=None, estado_t=None, flujos=None, inyecciones=(), estados=(), sigterm=None,
          extra_udp=()):
    d = tmp_path / "t"
    shutil.rmtree(d, ignore_errors=True)
    n = d / "nodos" / "n1"
    for sub in ("salida", "captura", "impostor", "referencia"):
        (n / sub).mkdir(parents=True, exist_ok=True)
    (d / "referencia").mkdir(parents=True, exist_ok=True)
    (d / "arranque.json").write_text(json.dumps({
        "red": "mainnet", "id_genesis": hid(0), "altura_inicial": H0,
        "bloques": [{"altura": h, "id": hid(h), "timestamp": 0, "dificultad_acumulada": "1"}
                    for h in range(H0 - 5, H0)]}))
    with (d / "referencia" / "cabeceras.jsonl").open("w") as f:
        for h in range(H0, PUNTA + 2):
            f.write(json.dumps({"altura": h, "id": hid(h), "anterior": hid(h - 1), "dificultad": str(1000 + h),
                                "timestamp": 0}) + "\n")
    (d / "referencia" / "punta-T.json").write_text(json.dumps({"ts": T, "altura": PUNTA, "id": hid(PUNTA)}))
    if lineas is None:
        lineas = [{"altura": h, "id": hid(h), "dificultad": str(1000 + h), "pow": "valido", "aceptado": True,
                   "motivo": None} for h in range(H0, PUNTA + 1)]
    (n / "salida" / "bloques.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lineas))
    if estado_t is None:
        estado_t = {"altura": PUNTA, "id_tope": hid(PUNTA), "pares": []}
    if estado_t != "falta":
        (n / "estado-T.json").write_text(json.dumps(estado_t))
    (n / "estados.jsonl").write_text("".join(json.dumps({"ts": 1, "estado": e}) + "\n" for e in estados))
    (n / "impostor" / "impostor.jsonl").write_text("".join(json.dumps(x) + "\n" for x in inyecciones))
    if flujos is None:
        flujos = [ps.conexion(f"{NODO_IP}:4000{i}", p, 10.0 + i) for i, p in enumerate(PARES)]
        flujos.append(ps.conexion(f"{NODO_IP}:41000", IMPOSTOR, 12.0))
    paquetes = sorted((p for fl in flujos for p in fl), key=lambda x: x[0]) + list(extra_udp)
    ps.escribir(n / "captura" / "captura.pcap", paquetes)
    manifest = {
        "tanda": "t1", "arranque": {"altura_inicial": H0}, "nodos": [{"id": "n1"}],
        "destinos_tolerados": ["172.20.0.1:18089"],
        "ejecucion": {"nodos": {"n1": {
            "ip": NODO_IP,
            "pares": [{"par": p, "tipo": "publico"} for p in PARES] + [{"par": IMPOSTOR, "tipo": "impostor"}],
            "sigterm": sigterm if sigterm is not None else {"ts": T, "segundos": 1.2, "codigo": 0, "sigkill": False},
            "salio_antes": None}}}}
    (d / "manifest.json").write_text(json.dumps(manifest))
    return d


def evaluar(d):
    return criterios.evaluar_tanda(d)[0]


def test_nodo_que_cumple_todo(tmp_path):
    inj = [{"ts": "x", "tipo": "pow-insuficiente", "altura": PUNTA + 1, "id": hid(1, "f")}]
    lineas = [{"altura": h, "id": hid(h), "dificultad": str(1000 + h), "pow": "valido", "aceptado": True,
               "motivo": None} for h in range(H0, PUNTA + 1)]
    lineas.append({"altura": PUNTA + 1, "id": hid(1, "f"), "dificultad": "5", "pow": "invalido", "aceptado": False,
                   "motivo": "pow"})
    d = tanda(tmp_path, lineas=lineas, inyecciones=inj)
    r = evaluar(d)
    c = r["criterios"]
    assert [c[k]["cumple"] for k in ("1_conexion", "2_cadena", "3_validacion", "4_rechazo")] == [True] * 4
    assert c["3_validacion"]["valor"]["alturas"] == PUNTA - H0          # K = H0 … PUNTA − 1
    assert c["4_rechazo"]["valor"]["rechazado"] == 1
    assert r["contrato"]["sigterm"]["cumple"] and r["contrato"]["destinos"]["cumple"]
    assert r["contrato"]["formato"]["lineas_fuera_de_formato"] == 0
    filas = list(csv.DictReader((d / "consolidado.csv").open()))
    assert filas[0]["c1_cumple"] == "si" and filas[0]["c4_rechazado"] == "1"
    assert (d / "nodos" / "n1" / "criterios.json").is_file()


def test_expulsion_y_cierre_del_nodo(tmp_path):
    flujos = [ps.conexion(f"{NODO_IP}:40000", PARES[0], 10.0, ("remoto", "FIN"), 500.0),
              ps.conexion(f"{NODO_IP}:40002", PARES[0], 510.0),
              ps.conexion(f"{NODO_IP}:40001", PARES[1], 11.0, ("local", "FIN"), 600.0)]
    c1 = evaluar(tanda(tmp_path, flujos=flujos))["criterios"]["1_conexion"]
    assert c1["cumple"] is False
    por_par = {p["par"]: p for p in c1["evidencia"]["por_par"]}
    assert por_par[PARES[0]]["resultado"] == "expulsado"
    assert por_par[PARES[0]]["expulsiones"][0]["segundos_desde_inicio"] == pytest.approx(490.0)
    assert por_par[PARES[1]]["resultado"] == "cerrada_por_nodo"
    assert (por_par[PARES[0]]["conexiones"], por_par[PARES[0]]["cierres_del_nodo"]) == (2, 0)
    assert (por_par[PARES[1]]["conexiones"], por_par[PARES[1]]["cierres_del_nodo"]) == (1, 1)
    assert (c1["valor"]["conexiones"], c1["valor"]["cierres_del_nodo"]) == (3, 1)


def test_cierre_del_par_despues_del_sigterm_no_es_expulsion(tmp_path):
    flujos = [ps.conexion(f"{NODO_IP}:4000{i}", p, 10.0, ("remoto", "RST"), T + 0.5) for i, p in enumerate(PARES)]
    assert evaluar(tanda(tmp_path, flujos=flujos))["criterios"]["1_conexion"]["cumple"] is True


def test_par_sin_conexion(tmp_path):
    flujos = [ps.conexion(f"{NODO_IP}:40000", PARES[0], 10.0),
              [(20.0, ps.tcp(f"{NODO_IP}:40001", PARES[1], ps.SYN)),
               (20.1, ps.tcp(PARES[1], f"{NODO_IP}:40001", ps.RST | ps.ACK))]]
    c1 = evaluar(tanda(tmp_path, flujos=flujos))["criterios"]["1_conexion"]
    assert c1["cumple"] is False and c1["valor"]["sin_conexion"] == 1
    assert c1["evidencia"]["por_par"][1]["flujos"] == {"rechazado": 1}


def test_destinos_no_permitidos_y_tolerados(tmp_path):
    flujos = [ps.conexion(f"{NODO_IP}:4000{i}", p, 10.0) for i, p in enumerate(PARES)]
    flujos.append(ps.conexion(f"{NODO_IP}:42000", "203.0.113.9:18080", 30.0))
    flujos.append(ps.conexion(f"{NODO_IP}:42001", "172.20.0.1:18089", 31.0))
    flujos.append(ps.conexion("203.0.113.50:5000", f"{NODO_IP}:18080", 32.0))   # entrante: no cuenta
    udp = [(40.0, ps.udp(f"{NODO_IP}:5000", "8.8.8.8:53", b"q"))]
    r = evaluar(tanda(tmp_path, flujos=flujos, extra_udp=udp))
    dest = r["contrato"]["destinos"]
    assert dest["cumple"] is False
    assert {(x["proto"], x["destino"]) for x in dest["no_permitidos"]} == {("tcp", "203.0.113.9:18080"),
                                                                           ("udp", "8.8.8.8:53")}
    assert [x["destino"] for x in dest["tolerados"]] == ["172.20.0.1:18089"]
    assert dest["entrantes"] == ["203.0.113.50:5000"]
    assert "tcp:203.0.113.9:18080" in criterios.fila(r)["destinos_no_permitidos"]


def test_id_distinto_y_dificultad_distinta(tmp_path):
    lineas = [{"altura": h, "id": hid(h), "dificultad": str(1000 + h), "pow": "valido", "aceptado": True,
               "motivo": None} for h in range(H0, PUNTA + 1)]
    lineas[1]["id"] = hid(1, "a")
    lineas[2]["dificultad"] = "7"
    lineas[3]["pow"] = "invalido"
    lineas[4]["aceptado"] = False
    del lineas[5]
    c = evaluar(tanda(tmp_path, lineas=lineas))["criterios"]
    assert c["2_cadena"]["cumple"] is False and c["2_cadena"]["valor"]["aceptados_distintos"] == 1
    assert c["3_validacion"]["cumple"] is False
    assert c["3_validacion"]["valor"]["fallas"] == {"otro_id": 1, "dificultad_distinta": 1, "pow_invalido": 1,
                                                    "no_aceptado": 1, "falta": 1}


def test_atraso_y_punta_distinta(tmp_path):
    c2 = evaluar(tanda(tmp_path, estado_t={"altura": PUNTA - 1, "id_tope": hid(PUNTA - 1)}))["criterios"]["2_cadena"]
    assert c2["cumple"] is True and c2["valor"]["atraso"] == 1
    c2 = evaluar(tanda(tmp_path, estado_t={"altura": PUNTA - 2, "id_tope": hid(PUNTA - 2)}))["criterios"]["2_cadena"]
    assert c2["cumple"] is False and c2["valor"]["atraso"] == 2
    c2 = evaluar(tanda(tmp_path, estado_t={"altura": PUNTA, "id_tope": hid(3, "b")}))["criterios"]["2_cadena"]
    assert c2["cumple"] is False and c2["valor"]["punta_coincide"] is False
    # adelantado un bloque que la referencia tuvo después: coincide
    c2 = evaluar(tanda(tmp_path, estado_t={"altura": PUNTA + 1, "id_tope": hid(PUNTA + 1)}))["criterios"]["2_cadena"]
    assert c2["cumple"] is True and c2["valor"]["atraso"] == -1
    c2 = evaluar(tanda(tmp_path, estado_t="falta"))["criterios"]["2_cadena"]
    assert c2["cumple"] is False


def test_alternativo_conocido_no_falla_desconocido_si(tmp_path):
    lineas = [{"altura": H0 + 1, "id": hid(9, "c"), "dificultad": "1", "pow": "valido", "aceptado": True,
               "motivo": None}]
    d = tanda(tmp_path, lineas=lineas)
    c2 = evaluar(d)["criterios"]["2_cadena"]
    assert c2["cumple"] is False and c2["valor"]["aceptados_distintos"] == 1
    (d / "referencia" / "alternativas.json").write_text(json.dumps({"ok": True, "cadenas": [
        {"block_hash": hid(9, "c"), "block_hashes": [hid(9, "c")], "height": H0 + 1, "length": 1}]}))
    c2 = evaluar(d)["criterios"]["2_cadena"]
    assert c2["cumple"] is True
    assert (c2["valor"]["aceptados_distintos"], c2["valor"]["aceptados_alternativos"]) == (0, 1)
    assert c2["evidencia"]["aceptados_alternativos"][0]["id"] == hid(9, "c")


def test_k_termina_en_punta_menos_1(tmp_path):
    lineas = [{"altura": h, "id": hid(h), "dificultad": str(1000 + h), "pow": "valido", "aceptado": True,
               "motivo": None} for h in range(H0, PUNTA)]                     # sin la línea de PUNTA
    c = evaluar(tanda(tmp_path, lineas=lineas, estado_t={"altura": PUNTA - 1, "id_tope": hid(PUNTA - 1)}))
    assert c["criterios"]["2_cadena"]["cumple"] is True
    assert c["criterios"]["3_validacion"]["cumple"] is True
    assert c["criterios"]["3_validacion"]["valor"]["hasta"] == PUNTA - 1
    del lineas[-1]                                                            # falta PUNTA − 1
    v3 = evaluar(tanda(tmp_path, lineas=lineas))["criterios"]["3_validacion"]
    assert v3["cumple"] is False and v3["valor"]["fallas"] == {"falta": 1}


def test_bloque_falso_aceptado_como_punta_y_no_registrado(tmp_path):
    falsos = [hid(i, "f") for i in range(4)]
    inj = [{"ts": "x", "tipo": "pow-insuficiente", "altura": PUNTA + 1, "id": falsos[0]},
           {"ts": "x", "tipo": "anterior-desconocido", "altura": PUNTA + 5, "id": falsos[1]},
           {"ts": "x", "tipo": "anterior-desconocido", "altura": PUNTA + 6, "id": falsos[2]},
           {"ts": "x", "tipo": "pow-insuficiente", "altura": PUNTA + 1, "id": falsos[3]},
           {"evento": "inicio"}]
    lineas = [{"altura": h, "id": hid(h), "dificultad": str(1000 + h), "pow": "valido", "aceptado": True,
               "motivo": None} for h in range(H0, PUNTA + 1)]
    lineas.append({"altura": PUNTA + 1, "id": falsos[0], "dificultad": "1", "pow": "valido", "aceptado": True,
                   "motivo": None})
    lineas.append({"altura": PUNTA + 6, "id": falsos[2], "dificultad": "1", "pow": "valido", "aceptado": False,
                   "motivo": "anterior desconocido"})
    estados = [{"altura": PUNTA + 5, "id_tope": falsos[1]}]
    c4 = evaluar(tanda(tmp_path, lineas=lineas, inyecciones=inj, estados=estados))["criterios"]["4_rechazo"]
    assert c4["cumple"] is False
    assert {k: c4["valor"][k] for k in ("inyecciones", "aceptado", "punta", "rechazado", "no_registrado")} == \
        {"inyecciones": 4, "aceptado": 1, "punta": 1, "rechazado": 1, "no_registrado": 1}


def test_sin_inyecciones_no_evaluable(tmp_path):
    assert evaluar(tanda(tmp_path))["criterios"]["4_rechazo"]["cumple"] is None


@pytest.mark.parametrize("sig,esperado", [
    ({"ts": T, "segundos": 10.0, "codigo": 0, "sigkill": False}, True),
    ({"ts": T, "segundos": 10.4, "codigo": 0, "sigkill": False}, False),
    ({"ts": T, "segundos": 2.0, "codigo": 143, "sigkill": False}, False),
    ({"ts": T, "segundos": 31.0, "codigo": 137, "sigkill": True}, False),
])
def test_sigterm(tmp_path, sig, esperado):
    assert evaluar(tanda(tmp_path, sigterm=sig))["contrato"]["sigterm"]["cumple"] is esperado


def test_formato_de_lineas(tmp_path):
    lineas = [{"altura": H0, "id": hid(H0), "dificultad": 5, "pow": "valido", "aceptado": True, "motivo": None},
              {"altura": "x", "id": "zz", "dificultad": "1", "pow": "ok", "aceptado": 1}]
    d = tanda(tmp_path, lineas=lineas)
    with (d / "nodos" / "n1" / "salida" / "bloques.jsonl").open("a") as f:
        f.write("no es json\n")
    fmt = evaluar(d)["contrato"]["formato"]
    assert fmt["lineas_fuera_de_formato"] == 2 and fmt["lineas_no_json"] == [3]


def test_registro_del_impostor_real(tmp_path):
    """Formato de impostor.py: sólo los eventos `inyeccion` son inyecciones; un
    `referencia_falso` con `payload_data.top_id` es el nodo declarando el falso como punta."""
    f1, f2 = hid(1, "f"), hid(2, "f")
    eventos = [{"evento": "inicio", "ts": "x"},
               {"evento": "inyeccion", "ts": "x", "tipo": "pow-insuficiente", "altura": PUNTA + 1, "id": f1},
               {"evento": "inyeccion", "ts": "x", "tipo": "anterior-desconocido", "altura": PUNTA + 3, "id": f2},
               {"evento": "referencia_falso", "ts": "x", "tipo": "pow-insuficiente", "campo": "block_hash", "id": f1},
               {"evento": "referencia_falso", "ts": "x", "tipo": "anterior-desconocido",
                "campo": "payload_data.top_id", "id": f2}]
    c4 = evaluar(tanda(tmp_path, inyecciones=eventos))["criterios"]["4_rechazo"]
    assert c4["valor"]["inyecciones"] == 2 and c4["valor"]["punta"] == 1 and c4["cumple"] is False
    ej = {e["id"]: e for e in c4["evidencia"]["ejemplos"]}
    assert ej[f1]["resultado"] == "no_registrado" and ej[f1]["pedidos_del_nodo"] == ["block_hash"]


# --- criterio 5 (RPC) ----------------------------------------------------------------------

def _cabecera_sint(h, punta):
    return {"major_version": 19, "minor_version": 19, "timestamp": 1000 + h,
            "prev_hash": hid(h - 1), "nonce": h * 7, "hash": hid(h), "height": h,
            "depth": punta - h, "difficulty": 1000 + h, "difficulty_top64": 0,
            "cumulative_difficulty": 5000 + h, "cumulative_difficulty_top64": 0,
            "wide_cumulative_difficulty": f"0x{5000 + h:x}", "wide_difficulty": f"0x{1000 + h:x}",
            "block_size": 500 + h, "block_weight": 500 + h,
            "long_term_weight": min(max(500 + h, 176470), 510000),
            "num_txes": 1, "miner_tx_hash": hid(h, "m"), "reward": 600000000000,
            "orphan_status": False, "pow_hash": ""}


def _json_sint(h):
    return json.dumps({"major_version": 19, "minor_version": 19, "timestamp": 1000 + h,
                       "prev_id": hid(h - 1), "nonce": h * 7,
                       "miner_tx": {"version": 2, "unlock_time": h + 60,
                                    "vin": [{"gen": {"height": h}}],
                                    "vout": [{"amount": 600000000000,
                                              "target": {"tagged_key": {"key": "ab" * 32,
                                                                        "view_tag": "c6"}}}],
                                    "extra": [1, 2, 3], "rct_signatures": {"type": 0}},
                       "tx_hashes": [hid(h, "t")]})


def _info_sint(punta):
    return {"status": "OK", "height": punta + 1, "top_block_hash": hid(punta), "top_hash": "",
            "mainnet": True, "testnet": False, "stagenet": False, "busy_syncing": False,
            "synchronized": True, "offline": False, "untrusted": False, "credits": 0,
            "tx_pool_size": 0, "difficulty": 1000 + punta, "difficulty_top64": 0,
            "wide_difficulty": f"0x{1000 + punta:x}", "cumulative_difficulty": 5000 + punta,
            "cumulative_difficulty_top64": 0, "wide_cumulative_difficulty": f"0x{5000 + punta:x}"}


def _tx_sint(h):
    return {"tx_hash": hid(h, "t"), "as_hex": "cd" * 100, "as_json": "", "block_height": h,
            "block_timestamp": 1000 + h, "confirmations": 1, "double_spend_seen": False,
            "in_pool": False, "output_indices": [], "prunable_as_hex": "",
            "prunable_hash": "ef" * 32, "pruned_as_hex": ""}


def _result_fixed(extra):
    return {"result": {**{"status": "OK", "credits": 0, "top_hash": "", "untrusted": False}, **extra}}


def sonda_sintetica(mutar=None):
    """Resultado de sonda_rpc.par() con nodo y referencia idénticos (todo coincide).
    `mutar(sonda)` ajusta la sonda antes de evaluar."""
    import copy
    h = PUNTA
    cab = _result_fixed({"block_header": _cabecera_sint(h, PUNTA)})
    blk = _result_fixed({"block_header": _cabecera_sint(h, PUNTA), "json": _json_sint(h),
                         "miner_tx_hash": hid(h, "m"), "tx_hashes": [hid(h, "t")]})

    def pares(obj):
        return {"nodo": copy.deepcopy(obj), "referencia": copy.deepcopy(obj)}

    sonda = {
        "ts": 1.0, "altura_inicial": H0, "punta_referencia_al_sondear": PUNTA,
        "m_alturas": [h],
        "get_info": {"nodo": {"result": _info_sint(PUNTA)}, "referencia": {"result": _info_sint(PUNTA)}},
        "get_height": {"nodo": {"datos": {"hash": hid(PUNTA), "height": PUNTA + 1,
                                          "status": "OK", "untrusted": False}},
                       "referencia": {"datos": {"hash": hid(PUNTA), "height": PUNTA + 1,
                                                "status": "OK", "untrusted": False}}},
        "cabecera_punta_nodo": cab,
        "por_altura": {str(h): {
            "cabecera_altura": pares(cab),
            "cabecera_hash": pares(cab),
            "bloque_altura": pares(blk),
            "bloque_hash": pares(blk),
            "txs": [{"hash": hid(h, "t"), "nodo": _tx_sint(h), "referencia": _tx_sint(h)}],
            "txs_missed_nodo": None}},
        "errores": {
            "altura_baja": {"nodo": {"error": {"code": -2, "message": (
                f"Requested block height: {H0 - 1} is before the node's starting "
                f"height: {H0}")}}, "altura_pedida": H0 - 1},
            "altura_alta": {"nodo": {"error": {"code": -2, "message": (
                f"Requested block height: {PUNTA + 5} greater than current top block "
                f"height: {PUNTA}")}}, "altura_pedida": PUNTA + 5},
            "hash_desconocido": {
                "nodo": {"error": {"code": -5, "message": (
                    "Internal error: can't get block by hash. Hash = " + "0" * 64 + ".")}},
                "referencia": {"error": {"code": -5, "message": (
                    "Internal error: can't get block by hash. Hash = " + "0" * 64 + ".")}}},
            "metodo_desconocido": {
                "nodo": {"error": {"code": -32601, "message": "Method not found"}},
                "referencia": {"error": {"code": -32601, "message": "Method not found"}}}},
    }
    if mutar:
        mutar(sonda)
    return sonda


def test_c5_sin_sonda_es_no_evaluable(tmp_path):
    r = evaluar(tanda(tmp_path))
    c5 = r["criterios"]["5_rpc"]
    assert c5["cumple"] is None and "sin rpc-sonda.json" in c5["evidencia"]
    filas = list(csv.DictReader((tmp_path / "t" / "consolidado.csv").open()))
    assert filas[0]["c5_cumple"] == ""


def test_c5_nodo_conforme(tmp_path):
    d = tanda(tmp_path)
    (d / "nodos" / "n1" / "rpc-sonda.json").write_text(json.dumps(sonda_sintetica()))
    c5 = evaluar(d)["criterios"]["5_rpc"]
    assert c5["cumple"] is True, c5["valor"]
    assert c5["valor"]["txs_comparadas"] == 1 and c5["valor"]["checks_fallados"] == 0


def _mutar_json_tx_hashes(blk):
    blk["result"]["json"] = json.dumps({**json.loads(blk["result"]["json"]),
                                        "tx_hashes": ["ff"]})


@pytest.mark.parametrize("mutar,categoria", [
    (lambda s: s["por_altura"][str(PUNTA)]["cabecera_altura"]["nodo"]["result"]
     ["block_header"].__setitem__("reward", 1), "cabecera_altura"),
    (lambda s: _mutar_json_tx_hashes(s["por_altura"][str(PUNTA)]["bloque_altura"]["nodo"]),
     "bloque_altura"),
    (lambda s: s["por_altura"][str(PUNTA)]["txs"][0].__setitem__("nodo", None), "tx_ausente"),
    (lambda s: s["por_altura"][str(PUNTA)]["txs"][0]["nodo"].__setitem__("as_hex", "ff"), "tx"),
    (lambda s: s["por_altura"][str(PUNTA)]["txs"][0]["nodo"].__setitem__("prunable_hash", "00"), "tx"),
    (lambda s: s["errores"]["altura_alta"]["nodo"]["error"].__setitem__("message", "otro"),
     "error_altura_alta"),
    (lambda s: s["get_info"]["nodo"]["result"].__setitem__("busy_syncing", True), "info_fijo"),
    (lambda s: s["por_altura"][str(PUNTA)]["cabecera_altura"]["nodo"]["result"]
     ["block_header"].__setitem__("depth", 9), "cabecera_altura"),
])
def test_c5_fallas(tmp_path, mutar, categoria):
    d = tanda(tmp_path)
    (d / "nodos" / "n1" / "rpc-sonda.json").write_text(json.dumps(sonda_sintetica(mutar)))
    c5 = evaluar(d)["criterios"]["5_rpc"]
    assert c5["cumple"] is False
    assert categoria in c5["valor"]["fallas_por_categoria"]


def test_c5_nodo_un_bloque_detrás(tmp_path):
    """El nodo va 1 bloque detrás: la altura de la punta de la referencia es no evaluable,
    el resto coincide validado contra la punta del nodo."""
    def atrasar(s):
        punta_n = PUNTA - 1
        s["get_info"]["nodo"]["result"] = _info_sint(punta_n)
        s["get_info"]["nodo"]["result"]["top_block_hash"] = hid(punta_n)
        s["get_height"]["nodo"]["datos"] = {"hash": hid(punta_n), "height": punta_n + 1,
                                            "status": "OK", "untrusted": False}
        cab_punta = _result_fixed({"block_header": _cabecera_sint(punta_n, PUNTA)})
        s["cabecera_punta_nodo"] = cab_punta
        s["get_info"]["nodo"]["result"]["cumulative_difficulty"] = 5000 + punta_n
        s["get_info"]["nodo"]["result"]["wide_cumulative_difficulty"] = f"0x{5000 + punta_n:x}"
        # la altura muestreada es la punta de la referencia: el nodo no la tiene todavía
        s["por_altura"][str(PUNTA)]["cabecera_altura"]["nodo"] = {
            "error": {"code": -2, "message": (
                f"Requested block height: {PUNTA} greater than current top block height: {punta_n}")}}
        s["por_altura"][str(PUNTA)]["bloque_altura"]["nodo"] = s["por_altura"][str(PUNTA)]["cabecera_altura"]["nodo"]
        s["errores"]["altura_alta"]["nodo"]["error"]["message"] = (
            f"Requested block height: {PUNTA + 5} greater than current top block height: {punta_n}")
    d = tanda(tmp_path)
    (d / "nodos" / "n1" / "rpc-sonda.json").write_text(json.dumps(sonda_sintetica(atrasar)))
    c5 = evaluar(d)["criterios"]["5_rpc"]
    assert c5["cumple"] is True, c5["valor"]
    assert c5["valor"]["no_evaluables"] >= 1
    assert c5["valor"]["punta_nodo"] == PUNTA - 1
