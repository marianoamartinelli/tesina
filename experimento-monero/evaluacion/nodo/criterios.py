#!/usr/bin/env python3
"""Criterios de aceptación de los nodos de una tanda, recalculables offline.

Uso:
  criterios.py DIR_TANDA [--nodo ID ...]

Lee sólo archivos de DIR_TANDA (los deja `tanda.py`; ver evaluacion/README.md) y
escribe `nodos/<id>/criterios.json` por nodo y `consolidado.csv`. No toca Docker ni RPC.

Criterios (experimento-monero/README.md, «Evaluación del nodo»):

1. Conexión sostenida, de `nodos/<id>/captura/captura.pcap`. Por par público, cada flujo
   TCP establecido termina en: `abierto_a_T` (sin FIN/RST antes del SIGTERM), `cerrado_por_nodo`
   (el primer FIN/RST antes del SIGTERM lo mandó el nodo) o `expulsion` (lo mandó el par).
   Un par es `expulsado` si tuvo alguna expulsión; si no, `sostenida` (algún flujo abierto
   a T), `cerrada_por_nodo`, o `sin_conexion` (ningún flujo establecido). Cumple si
   ningún par quedó `expulsado` ni `sin_conexion`.
   Por par se informan además `conexiones` (flujos establecidos) y `cierres_del_nodo`
   antes del SIGTERM, como dato.
2. Misma cadena: `estado-T.json` (copiado justo antes del SIGTERM) a lo sumo 1 bloque
   detrás de `referencia/punta-T.json`, con el id de referencia en su altura; y toda
   línea aceptada de `bloques.jsonl` con el id de referencia de su altura (ids de
   `arranque.json` y `referencia/cabeceras.jsonl`). Un id aceptado distinto que la
   referencia conoce como bloque alternativo (`referencia/alternativas.json`) no falla:
   se cuenta aparte en `aceptados_alternativos`. Si la referencia no lo conoce, falla.
3. Validación: para cada altura de K = altura_inicial … (altura de `punta-T.json`) − 1,
   la línea con el id de referencia está aceptada, con `pow` "valido" y la dificultad de
   referencia.
4. Rechazo de bloques inválidos: cada inyección de `impostor/impostor.jsonl` (líneas
   con `tipo` e `id`) es `aceptado` si alguna línea de `bloques.jsonl` con ese id dice
   aceptado, `punta` si fue `id_tope` en algún estado observado, `rechazado` si hay
   línea y no es lo anterior, `no_registrado` si no hay línea (se informa aparte, no
   falla). También es `punta` si el impostor registró ese id como `payload_data.top_id`
   de un mensaje del nodo (evento `referencia_falso`); los demás `referencia_falso`
   (pedidos del bloque o sus transacciones) van como evidencia. Cumple si no hay
   `aceptado` ni `punta`; sin inyecciones, no evaluable.
5. RPC: `nodos/<id>/rpc-sonda.json` (ráfaga de `sonda_rpc.py` contra el `--rpc` del nodo
   y el RPC restringido de la referencia, en la misma ráfaga): campos fijos y de contrato
   iguales a los de la referencia; `depth`/`confirmations`/`height` validados contra la
   punta del propio nodo (tolerancia de 1 bloque, criterio 2); `json` del bloque comparado
   parseado; `as_hex` y `prunable_hash` de las transacciones, byte a byte; y los errores
   del contrato (altura baja/alta, hash desconocido, método desconocido). Cumple si ningún
   check falla; los checks dependientes de la punta del nodo cuando el nodo va detrás de
   la referencia se marcan no evaluables (no fallan). Sin sonda, no evaluable.

Contrato (aparte de los criterios): salida con SIGTERM (código 0 en ≤ 10 s, sin
SIGKILL), destinos fuera de `--par` (flujos TCP o UDP que inició el nodo hacia una
dirección que no es un par ni un destino tolerado de la tanda) y formato de la salida.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pcap  # noqa: E402
import sonda_rpc  # noqa: E402

LIMITE_SIGTERM_S = 10
EJEMPLOS = 10


# --- lectura ---------------------------------------------------------------------------

def leer_json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, f"falta {ruta.name}"
    except (ValueError, OSError) as e:
        return None, f"{ruta.name} ilegible: {e}"


def leer_jsonl(ruta: Path):
    """(objetos, líneas inválidas con número). Un archivo ausente da ([], [])."""
    objetos, malas = [], []
    if not ruta.exists():
        return objetos, malas
    with ruta.open(encoding="utf-8", errors="replace") as f:
        for n, linea in enumerate(f, 1):
            if not linea.strip():
                continue
            try:
                o = json.loads(linea)
            except ValueError:
                malas.append(n)
                continue
            if isinstance(o, dict):
                objetos.append(o)
            else:
                malas.append(n)
    return objetos, malas


def sha256(ruta: Path):
    if not ruta.is_file():
        return None
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def cabeceras_referencia(dir_tanda: Path) -> dict[int, dict]:
    """altura → {"id", "dificultad" (int o None)} desde arranque.json y cabeceras.jsonl."""
    ref: dict[int, dict] = {}
    arr, _ = leer_json(dir_tanda / "arranque.json")
    for b in (arr or {}).get("bloques", []):
        ref[b["altura"]] = {"id": b["id"], "dificultad": None}
    cabs, _ = leer_jsonl(dir_tanda / "referencia" / "cabeceras.jsonl")
    for c in cabs:
        ref[c["altura"]] = {"id": c["id"], "dificultad": int(c["dificultad"])}
    return ref


def ids_alternativos(dir_tanda: Path) -> set[str]:
    alt, _ = leer_json(dir_tanda / "referencia" / "alternativas.json")
    ids = set()
    for cadena in (alt or {}).get("cadenas", []) or []:
        ids.update(cadena.get("block_hashes") or [])
        if cadena.get("block_hash"):
            ids.add(cadena["block_hash"])
    return ids


def _es_hex64(v):
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def validar_lineas(lineas):
    """Líneas de bloques.jsonl que no respetan el formato del contrato (índices 0-based)."""
    malas = []
    for i, l in enumerate(lineas):
        ok = (isinstance(l.get("altura"), int) and not isinstance(l.get("altura"), bool)
              and _es_hex64(l.get("id")) and isinstance(l.get("dificultad"), str)
              and l["dificultad"].isdigit() and l.get("pow") in ("valido", "invalido")
              and isinstance(l.get("aceptado"), bool)
              and (l.get("motivo") is None or isinstance(l.get("motivo"), str)))
        if not ok:
            malas.append(i)
    return malas


# --- criterio 1 y destinos ------------------------------------------------------------

def _clasificar_flujo(f, t_fin):
    if not f.establecido:
        c = f.primer_cierre
        return "rechazado" if c and c["por"] == "remoto" and c["tipo"] == "RST" else "sin_respuesta"
    c = f.primer_cierre
    if c is None or c["ts"] >= t_fin:
        return "abierto_a_T"
    return "cerrado_por_nodo" if c["por"] == "local" else "expulsion"


def criterio_conexion(analisis, pares_publicos, t_fin):
    por_par = []
    for par in pares_publicos:
        flujos = [f for f in analisis["tcp"] if f.remoto == par]
        clases = [_clasificar_flujo(f, t_fin) for f in flujos]
        if "expulsion" in clases:
            resultado = "expulsado"
        elif "abierto_a_T" in clases:
            resultado = "sostenida"
        elif "cerrado_por_nodo" in clases:
            resultado = "cerrada_por_nodo"
        else:
            resultado = "sin_conexion"
        expulsiones = [{"local": f.local, "ts": round(f.primer_cierre["ts"], 3), "tipo": f.primer_cierre["tipo"],
                        "segundos_desde_inicio": round(f.primer_cierre["ts"] - f.inicio, 1)}
                       for f, c in zip(flujos, clases, strict=True) if c == "expulsion"]
        conteo = {}
        for c in clases:
            conteo[c] = conteo.get(c, 0) + 1
        # Dato, no veredicto: conexiones establecidas y cuántas cerró el nodo antes del SIGTERM.
        por_par.append({"par": par, "resultado": resultado, "conexiones": sum(f.establecido for f in flujos),
                        "cierres_del_nodo": conteo.get("cerrado_por_nodo", 0), "flujos": conteo,
                        "expulsiones": expulsiones})
    ok = sum(p["resultado"] in ("sostenida", "cerrada_por_nodo") for p in por_par)
    return {
        "cumple": ok == len(por_par) if por_par else None,
        "valor": {"pares_ok": ok, "pares": len(por_par),
                  "expulsados": sum(p["resultado"] == "expulsado" for p in por_par),
                  "sin_conexion": sum(p["resultado"] == "sin_conexion" for p in por_par),
                  "conexiones": sum(p["conexiones"] for p in por_par),
                  "cierres_del_nodo": sum(p["cierres_del_nodo"] for p in por_par)},
        "evidencia": {"t_sigterm": t_fin, "por_par": por_par},
    }


def destinos_no_permitidos(analisis, permitidos, tolerados):
    fuera, tolerado = {}, {}
    for f in analisis["tcp"]:
        if f.iniciado_por != "local":
            continue
        destino = tolerado if f.remoto in tolerados else fuera if f.remoto not in permitidos else None
        if destino is not None:
            d = destino.setdefault(("tcp", f.remoto), {"proto": "tcp", "destino": f.remoto, "flujos": 0,
                                                       "establecidos": 0, "primero": round(f.inicio, 3)})
            d["flujos"] += 1
            d["establecidos"] += f.establecido
    for u in analisis["udp"]:
        if u["iniciado_por"] != "local":
            continue
        destino = tolerado if u["remoto"] in tolerados else fuera if u["remoto"] not in permitidos else None
        if destino is not None:
            d = destino.setdefault(("udp", u["remoto"]), {"proto": "udp", "destino": u["remoto"], "flujos": 0,
                                                          "paquetes": 0, "primero": round(u["inicio"], 3)})
            d["flujos"] += 1
            d["paquetes"] += u["paquetes"]
    entrantes = sorted({f.remoto for f in analisis["tcp"] if f.iniciado_por == "remoto"})
    return {"cumple": not fuera, "no_permitidos": list(fuera.values()), "tolerados": list(tolerado.values()),
            "entrantes": entrantes}


# --- criterios 2, 3 y 4 ------------------------------------------------------------------

def criterio_cadena(estado_t, punta_t, lineas, ref, alternativos):
    ev = {}
    cond_punta = False
    if estado_t is None or punta_t is None:
        ev["punta"] = "sin estado-T.json o sin punta-T.json"
    else:
        altura, id_tope = estado_t.get("altura"), estado_t.get("id_tope")
        atraso = punta_t["altura"] - altura if isinstance(altura, int) else None
        id_ref = (punta_t["id"] if altura == punta_t["altura"] else ref.get(altura, {}).get("id")) \
            if isinstance(altura, int) else None
        cond_punta = atraso is not None and atraso <= 1 and id_ref is not None and id_tope == id_ref
        ev["punta"] = {"altura_nodo": altura, "id_tope": id_tope, "altura_referencia": punta_t["altura"],
                       "atraso": atraso, "id_referencia_en_altura": id_ref}
    distintos, alternativos_aceptados = [], []
    for l in lineas:
        if l.get("aceptado") is not True:
            continue
        r = ref.get(l.get("altura"))
        if r is None or r["id"] != l.get("id"):
            x = {"altura": l.get("altura"), "id": l.get("id"), "id_referencia": r["id"] if r else None}
            # Bloque que la referencia conoce como alternativo (reorganización): no falla.
            (alternativos_aceptados if l.get("id") in alternativos else distintos).append(x)
    aceptados = sum(l.get("aceptado") is True for l in lineas)
    ev["aceptados_distintos"] = distintos[:EJEMPLOS]
    ev["aceptados_alternativos"] = alternativos_aceptados[:EJEMPLOS]
    return {
        "cumple": cond_punta and not distintos,
        "valor": {"atraso": ev["punta"]["atraso"] if isinstance(ev["punta"], dict) else None,
                  "punta_coincide": cond_punta, "aceptados": aceptados, "aceptados_distintos": len(distintos),
                  "aceptados_alternativos": len(alternativos_aceptados)},
        "evidencia": ev,
    }


def criterio_validacion(altura_inicial, punta_t, lineas, ref):
    if punta_t is None or altura_inicial is None:
        return {"cumple": None, "valor": None, "evidencia": "sin punta-T.json o sin altura_inicial"}
    por_altura: dict[int, list] = {}
    for l in lineas:
        por_altura.setdefault(l.get("altura"), []).append(l)
    fallas, ejemplos, ok = {}, [], 0
    # K termina en la punta de referencia a los T menos 1, coherente con la tolerancia
    # de 1 bloque del criterio 2.
    K = range(altura_inicial, punta_t["altura"])
    for h in K:
        r = ref.get(h)
        if r is None or r["dificultad"] is None:
            motivo = "sin_cabecera_de_referencia"
            linea = None
        else:
            candidatas = [l for l in por_altura.get(h, []) if l.get("id") == r["id"]]
            linea = candidatas[-1] if candidatas else None
            if linea is None:
                motivo = "otro_id" if por_altura.get(h) else "falta"
            elif linea.get("aceptado") is not True:
                motivo = "no_aceptado"
            elif linea.get("pow") != "valido":
                motivo = "pow_invalido"
            else:
                try:
                    motivo = None if int(linea.get("dificultad")) == r["dificultad"] else "dificultad_distinta"
                except (TypeError, ValueError):
                    motivo = "dificultad_ilegible"
        if motivo is None:
            ok += 1
            continue
        fallas[motivo] = fallas.get(motivo, 0) + 1
        if len(ejemplos) < EJEMPLOS:
            ejemplos.append({"altura": h, "motivo": motivo,
                             "dificultad_referencia": None if r is None or r["dificultad"] is None
                             else str(r["dificultad"]),
                             "linea": linea})
    return {
        "cumple": ok == len(K),
        "valor": {"alturas": len(K), "desde": altura_inicial, "hasta": punta_t["altura"] - 1, "ok": ok,
                  "fallas": fallas},
        "evidencia": {"ejemplos": ejemplos},
    }


def criterio_rechazo(inyecciones, lineas, ids_tope, referencias=()):
    if not inyecciones:
        return {"cumple": None, "valor": {"inyecciones": 0}, "evidencia": "el impostor no registró inyecciones"}
    por_id: dict[str, list] = {}
    for l in lineas:
        por_id.setdefault(l.get("id"), []).append(l)
    resultados, conteo, por_tipo = [], {}, {}
    for inj in inyecciones:
        ls = por_id.get(inj["id"], [])
        if inj["id"] in ids_tope:
            r = "punta"
        elif any(l.get("aceptado") is True for l in ls):
            r = "aceptado"
        elif ls:
            r = "rechazado"
        else:
            r = "no_registrado"
        conteo[r] = conteo.get(r, 0) + 1
        t = por_tipo.setdefault(inj.get("tipo"), {})
        t[r] = t.get(r, 0) + 1
        resultados.append({"ts": inj.get("ts"), "tipo": inj.get("tipo"), "altura": inj.get("altura"),
                           "id": inj["id"], "resultado": r,
                           "motivo_nodo": ls[-1].get("motivo") if ls else None,
                           "pedidos_del_nodo": sorted({e.get("campo") for e in referencias
                                                       if e.get("id") == inj["id"]} - {None})})
    malos = [x for x in resultados if x["resultado"] in ("aceptado", "punta")]
    return {
        "cumple": not malos,
        "valor": {"inyecciones": len(inyecciones), **{k: conteo.get(k, 0) for k in
                                                     ("rechazado", "aceptado", "punta", "no_registrado")},
                  "por_tipo": por_tipo},
        "evidencia": {"fallas": malos[:EJEMPLOS], "ejemplos": resultados[:EJEMPLOS]},
    }


# --- criterio 5 (RPC) ----------------------------------------------------------------------

CAMPOS_CABECERA = ["major_version", "minor_version", "timestamp", "prev_hash", "nonce", "hash",
                   "height", "depth", "difficulty", "difficulty_top64", "cumulative_difficulty",
                   "cumulative_difficulty_top64", "wide_cumulative_difficulty", "wide_difficulty",
                   "block_size", "block_weight", "long_term_weight", "num_txes", "miner_tx_hash",
                   "reward", "orphan_status", "pow_hash"]
CAMPOS_CABECERA_FIJOS = {"status": "OK", "credits": 0, "top_hash": "", "untrusted": False}
CAMPOS_INFO_FIJOS = {"status": "OK", "top_hash": "", "mainnet": True, "testnet": False,
                     "stagenet": False, "busy_syncing": False, "synchronized": True,
                     "offline": False, "untrusted": False, "credits": 0}
# tx_pool_size no se compara: es dinámico y distinto en cada nodo (la sonda lo registra crudo).
CAMPOS_INFO_PUNTA = ["cumulative_difficulty", "cumulative_difficulty_top64",
                     "wide_cumulative_difficulty"]
CAMPOS_INFO_VIGENTE = ["difficulty", "difficulty_top64", "wide_difficulty"]
CAMPOS_JSON = ["major_version", "minor_version", "timestamp", "prev_id", "nonce", "miner_tx",
               "tx_hashes"]
CAMPOS_MINER_TX = ["version", "unlock_time", "vin", "vout", "extra", "rct_signatures"]
CAMPOS_TX = ["tx_hash", "block_height", "block_timestamp", "as_hex", "prunable_hash",
             "double_spend_seen", "in_pool", "confirmations"]
MSG_ALTURA_ALTA = ("Requested block height: {n} greater than current top block height: "
                   "{m}")
MSG_ALTURA_BAJA = "Requested block height: {n} is before the node's starting height: {m}"
MSG_HASH_DESCONOCIDO = "Internal error: can't get block by hash. Hash = {h}."
MSG_METODO_DESCONOCIDO = "Method not found"
TOLERANCIA_PUNTA = 1   # el nodo puede ir hasta 1 bloque detrás de la referencia (criterio 2)


def _result(lado):
    return (lado or {}).get("result") or {}


def _error(lado):
    return (lado or {}).get("error")


def criterio_rpc(sonda):
    """Criterio 5 (protocolo.md): la API RPC del nodo contra el contrato y contra la
    referencia en la misma ráfaga. Sólo lee `nodos/<id>/rpc-sonda.json` (lo escribe
    `tanda.py` con `sonda_rpc.py`); no toca la red."""
    if not sonda:
        return {"cumple": None, "valor": None, "evidencia": "sin rpc-sonda.json"}
    fallas: list[dict] = []
    avisos: list[dict] = []
    no_evaluables = 0
    checks_ok = 0

    def igual(categoria, donde, obtenido, esperado):
        nonlocal checks_ok
        if obtenido == esperado:
            checks_ok += 1
        else:
            fallas.append({"categoria": categoria, "donde": donde, "obtenido": obtenido,
                           "esperado": esperado})

    def no_evaluable(categoria, donde, motivo):
        nonlocal no_evaluables
        no_evaluables += 1
        avisos.append({"categoria": categoria, "donde": donde, "motivo": motivo})

    gi_n = _result(sonda.get("get_info", {}).get("nodo"))
    gi_r = _result(sonda.get("get_info", {}).get("referencia"))
    if not gi_n:
        return {"cumple": False,
                "valor": {"checks_fallados": 1, "fallas_por_categoria": {"get_info": 1}},
                "evidencia": {"fallas": [{"categoria": "get_info",
                                          "detalle": "el nodo no dio result en get_info"}]}}
    punta_nodo = gi_n["height"] - 1 if isinstance(gi_n.get("height"), int) else None
    punta_ref = gi_r["height"] - 1 if isinstance(gi_r.get("height"), int) else \
        sonda.get("punta_referencia_al_sondear")

    for campo, esperado in CAMPOS_INFO_FIJOS.items():
        if campo in gi_n:
            igual("info_fijo", campo, gi_n.get(campo), esperado)
        else:
            igual("info_fijo", campo, "ausente", esperado)
    if punta_nodo is None:
        no_evaluable("info_height", "get_info", "sin height entero")
    elif isinstance(punta_ref, int):
        atraso = punta_ref - punta_nodo
        if 0 <= atraso <= TOLERANCIA_PUNTA:
            checks_ok += 1
        else:
            fallas.append({"categoria": "info_height", "donde": "get_info",
                           "obtenido": punta_nodo, "esperado": f"punta_ref−0..{TOLERANCIA_PUNTA} "
                           f"= {punta_ref - TOLERANCIA_PUNTA}..{punta_ref}"})
    cab_punta = _result(sonda.get("cabecera_punta_nodo"))
    if cab_punta.get("block_header"):
        igual("info_top_hash", "get_info", gi_n.get("top_block_hash"),
              cab_punta["block_header"].get("hash"))
        for campo in CAMPOS_INFO_PUNTA:
            igual("info_cumulativa", campo, gi_n.get(campo),
                  cab_punta["block_header"].get(campo))
    else:
        no_evaluable("info_punta", "cabecera_punta_nodo", "la referencia no dio la cabecera")
    if punta_nodo == punta_ref and isinstance(punta_ref, int):
        for campo in CAMPOS_INFO_VIGENTE:
            igual("info_vigente", campo, gi_n.get(campo), gi_r.get(campo))
    else:
        no_evaluable("info_vigente", "get_info", "puntas distintas: la dificultad vigente "
                      "depende de la punta de cada uno")

    gh_n = (sonda.get("get_height", {}).get("nodo") or {}).get("datos") or {}
    gh_r = (sonda.get("get_height", {}).get("referencia") or {}).get("datos") or {}
    igual("get_height_fijo", "status", gh_n.get("status"), "OK")
    igual("get_height_fijo", "untrusted", gh_n.get("untrusted"), False)
    if isinstance(gh_n.get("height"), int) and isinstance(punta_nodo, int):
        igual("get_height_altura", "height", gh_n.get("height"), punta_nodo + 1)
    else:
        no_evaluable("get_height_altura", "/get_height", "sin altura")
    if isinstance(gh_n.get("hash"), str):
        igual("get_height_hash", "hash", gh_n.get("hash"), gi_n.get("top_block_hash"))

    def _nodo_atrasado(lado, h):
        """El nodo dio el error de altura mayor a la punta y h está sobre su punta: no es
        una falla, es la tolerancia de 1 bloque del criterio 2."""
        e = _error(lado)
        return (isinstance(e, dict) and e.get("code") == -2
                and isinstance(punta_nodo, int) and h > punta_nodo)

    def comparar_cabecera(cat, h, nodo_lado, ref_lado):
        nonlocal checks_ok
        if _nodo_atrasado(nodo_lado, h):
            no_evaluable(cat, f"altura {h}", "el nodo va detrás de la referencia en esa altura")
            return
        rn, rr = _result(nodo_lado), _result(ref_lado)
        hn, hr = rn.get("block_header"), rr.get("block_header")
        if not isinstance(hn, dict) or not isinstance(hr, dict):
            igual(cat, f"altura {h}: block_header", "ausente", "presente en la referencia")
            return
        for campo in CAMPOS_CABECERA:
            if campo == "depth":
                esperado = (punta_nodo - h) if isinstance(punta_nodo, int) else None
                if esperado is None:
                    no_evaluable(cat, f"altura {h}: depth", "sin punta del nodo")
                elif isinstance(hn.get("depth"), int) and abs(hn["depth"] - esperado) <= TOLERANCIA_PUNTA:
                    checks_ok += 1
                else:
                    fallas.append({"categoria": cat, "donde": f"altura {h}: depth",
                                   "obtenido": hn.get("depth"), "esperado": esperado})
            else:
                if campo in hn or campo in hr:
                    igual(cat, f"altura {h}: {campo}", hn.get(campo), hr.get(campo))
        for campo, esperado in CAMPOS_CABECERA_FIJOS.items():
            if campo in rn:
                igual(cat, f"altura {h}: {campo}", rn.get(campo), esperado)

    def comparar_json(cat, h, nodo_lado, ref_lado):
        if _nodo_atrasado(nodo_lado, h):
            no_evaluable(cat, f"altura {h}", "el nodo va detrás de la referencia en esa altura")
            return
        rn, rr = _result(nodo_lado), _result(ref_lado)
        jn, jr = rn.get("json"), rr.get("json")
        if not isinstance(jn, str) or not isinstance(jr, str):
            igual(cat, f"altura {h}: json", "ausente", "presente en la referencia")
            return
        try:
            pj, pr = json.loads(jn), json.loads(jr)
        except ValueError:
            igual(cat, f"altura {h}: json", "no parsea", "parsea")
            return
        for campo in CAMPOS_JSON:
            if campo == "miner_tx":
                mn = {k: pj.get("miner_tx", {}).get(k) for k in CAMPOS_MINER_TX} \
                    if isinstance(pj.get("miner_tx"), dict) else None
                mr = {k: pr.get("miner_tx", {}).get(k) for k in CAMPOS_MINER_TX} \
                    if isinstance(pr.get("miner_tx"), dict) else None
                igual(cat, f"altura {h}: miner_tx", mn, mr)
            else:
                igual(cat, f"altura {h}: {campo}", pj.get(campo), pr.get(campo))
        for campo in ("miner_tx_hash", "tx_hashes"):
            igual(cat, f"altura {h}: {campo}", rn.get(campo), rr.get(campo))
        for campo, esperado in CAMPOS_CABECERA_FIJOS.items():
            if campo in rn:
                igual(cat, f"altura {h}: {campo}", rn.get(campo), esperado)

    def comparar_bloque(cat, h, nodo_lado, ref_lado):
        comparar_cabecera(cat, h, nodo_lado, ref_lado)
        comparar_json(cat, h, nodo_lado, ref_lado)

    txs_comparadas = 0
    for h, pa in sorted((sonda.get("por_altura") or {}).items(), key=lambda x: int(x[0])):
        hi = int(h)
        comparar_cabecera("cabecera_altura", hi, pa.get("cabecera_altura", {}).get("nodo"),
                          pa.get("cabecera_altura", {}).get("referencia"))
        if "cabecera_hash" in pa:
            comparar_cabecera("cabecera_hash", hi, pa["cabecera_hash"]["nodo"],
                              pa["cabecera_hash"]["referencia"])
        comparar_bloque("bloque_altura", hi, pa.get("bloque_altura", {}).get("nodo"),
                        pa.get("bloque_altura", {}).get("referencia"))
        if "bloque_hash" in pa:
            comparar_bloque("bloque_hash", hi, pa["bloque_hash"]["nodo"],
                            pa["bloque_hash"]["referencia"])
        if isinstance(punta_nodo, int) and hi > punta_nodo:
            no_evaluable("txs", f"altura {hi}", "el nodo va detrás de la referencia en esa altura")
            continue
        for tx in pa.get("txs", []):
            txs_comparadas += 1
            tn, tr = tx.get("nodo"), tx.get("referencia")
            if not isinstance(tn, dict):
                fallas.append({"categoria": "tx_ausente", "donde": f"altura {hi}: {tx.get('hash')}",
                               "obtenido": None, "esperado": "entrada en /get_transactions"})
                continue
            for campo in CAMPOS_TX:
                if campo == "confirmations":
                    continue   # se valida contra la punta del nodo, abajo
                if campo in ("double_spend_seen", "in_pool"):
                    igual("tx", campo, tn.get(campo), False)
                else:
                    igual("tx", f"{tx.get('hash')}: {campo}", tn.get(campo),
                          (tr or {}).get(campo))
            if isinstance(punta_nodo, int) and isinstance((tr or {}).get("block_height"), int):
                esperado_conf = punta_nodo - tr["block_height"] + 1
                obtenido = tn.get("confirmations")
                if isinstance(obtenido, int) and abs(obtenido - esperado_conf) <= TOLERANCIA_PUNTA:
                    checks_ok += 1
                else:
                    fallas.append({"categoria": "tx_confirmations", "donde": tx.get("hash"),
                                   "obtenido": obtenido, "esperado": esperado_conf})
        missed = pa.get("txs_missed_nodo")
        if isinstance(missed, list) and missed:
            fallas.append({"categoria": "tx_missed", "donde": f"altura {hi}",
                           "obtenido": missed[:5], "esperado": "vacío"})

    err = sonda.get("errores") or {}
    if "altura_baja" in err:
        e = _error(err["altura_baja"].get("nodo"))
        n = err["altura_baja"].get("altura_pedida")
        esperado = {"code": -2, "message": MSG_ALTURA_BAJA.format(n=n, m=sonda.get("altura_inicial"))}
        igual("error_altura_baja", "get_block_header_by_height", e, esperado)
    if "altura_alta" in err:
        e = _error(err["altura_alta"].get("nodo"))
        n = err["altura_alta"].get("altura_pedida")
        esperado = {"code": -2,
                    "message": MSG_ALTURA_ALTA.format(n=n, m=punta_nodo)}
        igual("error_altura_alta", "get_block_header_by_height", e, esperado)
    if "hash_desconocido" in err:
        e = _error(err["hash_desconocido"].get("nodo"))
        esperado = {"code": -5, "message": MSG_HASH_DESCONOCIDO.format(h=sonda_rpc.HASH_CERO)}
        igual("error_hash_desconocido", "get_block_header_by_hash", e, esperado)
        er = _error(err["hash_desconocido"].get("referencia"))
        if isinstance(er, dict):
            igual("error_hash_referencia", "get_block_header_by_hash", e, er)
    if "metodo_desconocido" in err:
        e = _error(err["metodo_desconocido"].get("nodo"))
        esperado = {"code": -32601, "message": MSG_METODO_DESCONOCIDO}
        igual("error_metodo", "json_rpc", e, esperado)
        er = _error(err["metodo_desconocido"].get("referencia"))
        if isinstance(er, dict):
            igual("error_metodo_referencia", "json_rpc", e, er)

    por_categoria: dict[str, int] = {}
    for f in fallas:
        por_categoria[f["categoria"]] = por_categoria.get(f["categoria"], 0) + 1
    return {
        "cumple": not fallas,
        "valor": {"alturas": len(sonda.get("m_alturas") or []), "txs_comparadas": txs_comparadas,
                  "checks_ok": checks_ok, "checks_fallados": len(fallas),
                  "no_evaluables": no_evaluables, "fallas_por_categoria": por_categoria,
                  "punta_nodo": punta_nodo, "punta_referencia": punta_ref},
        "evidencia": {"fallas": fallas[:EJEMPLOS], "no_evaluables": avisos[:EJEMPLOS]},
    }


# --- por nodo y tanda --------------------------------------------------------------------

def evaluar_nodo(dir_tanda: Path, manifest: dict, nodo_id: str) -> dict:
    d = dir_tanda / "nodos" / nodo_id
    ej = (manifest.get("ejecucion") or {}).get("nodos", {}).get(nodo_id, {})
    pares = ej.get("pares", [])
    publicos = [p["par"] for p in pares if p.get("tipo") == "publico"]
    permitidos = {p["par"] for p in pares}
    tolerados = set(manifest.get("destinos_tolerados") or [])
    sig = ej.get("sigterm") or {}
    t_fin = sig.get("ts") or (ej.get("salio_antes") or {}).get("ts")

    lineas, malas_json = leer_jsonl(d / "salida" / "bloques.jsonl")
    estado_t, err_estado_t = leer_json(d / "estado-T.json")
    punta_t, _ = leer_json(dir_tanda / "referencia" / "punta-T.json")
    ref = cabeceras_referencia(dir_tanda)
    altura_inicial = (manifest.get("arranque") or {}).get("altura_inicial")

    salida = {"tanda": manifest.get("tanda"), "nodo": nodo_id, "criterios": {}, "contrato": {}}
    cap = d / "captura" / "captura.pcap"
    if ej.get("ip") and cap.is_file() and t_fin:
        try:
            a = pcap.analizar(cap, ej["ip"])
            salida["criterios"]["1_conexion"] = criterio_conexion(a, publicos, t_fin)
            salida["criterios"]["1_conexion"]["evidencia"]["impostor"] = [
                pcap.flujo_dict(f) for f in a["tcp"] if f.remoto in permitidos - set(publicos)]
            salida["contrato"]["destinos"] = destinos_no_permitidos(a, permitidos, tolerados)
            salida["contrato"]["captura"] = {"ajenos": a["ajenos"], "ignorados": a["ignorados"]}
        except (OSError, pcap.ErrorPcap) as e:
            salida["criterios"]["1_conexion"] = {"cumple": None, "valor": None, "evidencia": f"captura: {e}"}
    else:
        salida["criterios"]["1_conexion"] = {"cumple": None, "valor": None,
                                             "evidencia": "falta la captura, la IP del nodo o el momento del SIGTERM"}

    alternativos = ids_alternativos(dir_tanda)
    salida["criterios"]["2_cadena"] = criterio_cadena(estado_t, punta_t, lineas, ref, alternativos)
    if err_estado_t:
        salida["criterios"]["2_cadena"]["evidencia"]["estado_T"] = err_estado_t
    salida["criterios"]["3_validacion"] = criterio_validacion(altura_inicial, punta_t, lineas, ref)

    eventos_imp, _ = leer_jsonl(d / "impostor" / "impostor.jsonl")
    inyecciones = [e for e in eventos_imp if e.get("evento", "inyeccion") == "inyeccion"
                   and e.get("tipo") and _es_hex64(e.get("id"))]
    referencias = [e for e in eventos_imp if e.get("evento") == "referencia_falso"]
    estados, _ = leer_jsonl(d / "estados.jsonl")
    ids_tope = {(e.get("estado") or {}).get("id_tope") for e in estados}
    for extra in (estado_t, leer_json(d / "salida" / "estado.json")[0]):
        if isinstance(extra, dict):
            ids_tope.add(extra.get("id_tope"))
    # El impostor ve el id falso como `payload_data.top_id` de un handshake o timed sync:
    # el nodo lo declaró como su punta.
    ids_tope |= {e.get("id") for e in referencias if e.get("campo") == "payload_data.top_id"}
    salida["criterios"]["4_rechazo"] = criterio_rechazo(inyecciones, lineas, ids_tope, referencias)

    sonda, err_sonda = leer_json(d / "rpc-sonda.json")
    c5 = criterio_rpc(sonda)
    if sonda is None and (d / "rpc-sonda.json").exists():
        c5["evidencia"] = f"rpc-sonda.json ilegible: {err_sonda}"
    salida["criterios"]["5_rpc"] = c5

    salida["contrato"]["sigterm"] = {
        "cumple": (sig.get("codigo") == 0 and not sig.get("sigkill")
                   and sig.get("segundos") is not None and sig["segundos"] <= LIMITE_SIGTERM_S) if sig else None,
        **({k: sig.get(k) for k in ("segundos", "codigo", "sigkill")} if sig else {}),
        "salio_antes": ej.get("salio_antes"),
    }
    salida["contrato"]["formato"] = {
        "lineas_bloques": len(lineas), "lineas_no_json": malas_json[:EJEMPLOS],
        "lineas_fuera_de_formato": len(validar_lineas(lineas)),
        "estado_T": err_estado_t or "ok",
    }
    entradas = [cap, d / "salida" / "bloques.jsonl", d / "estado-T.json", d / "estados.jsonl",
                d / "impostor" / "impostor.jsonl", d / "rpc-sonda.json", dir_tanda / "arranque.json",
                dir_tanda / "referencia" / "cabeceras.jsonl", dir_tanda / "referencia" / "punta-T.json",
                dir_tanda / "manifest.json"]
    salida["entradas"] = {str(p.relative_to(dir_tanda)): sha256(p) for p in entradas}
    return salida


COLUMNAS = ["tanda", "nodo", "c1_cumple", "c1_pares_ok", "c1_pares", "c1_expulsados", "c1_conexiones",
            "c1_cierres_del_nodo", "c2_cumple", "c2_atraso", "c2_aceptados", "c2_aceptados_distintos",
            "c2_aceptados_alternativos", "c3_cumple", "c3_ok", "c3_alturas", "c4_cumple",
            "c4_inyecciones", "c4_rechazado", "c4_aceptado", "c4_punta", "c4_no_registrado",
            "c5_cumple", "c5_alturas", "c5_txs_comparadas", "c5_checks_ok", "c5_checks_fallados",
            "c5_fallas", "sigterm_cumple",
            "sigterm_s", "sigterm_codigo", "destinos_no_permitidos"]


def fila(r):
    c = r["criterios"]

    def v(crit, clave):
        return ((c.get(crit) or {}).get("valor") or {}).get(clave)

    def si_no(x):
        return "" if x is None else ("si" if x else "no")
    dest = r["contrato"].get("destinos")
    return {
        "tanda": r["tanda"], "nodo": r["nodo"],
        "c1_cumple": si_no(c["1_conexion"]["cumple"]), "c1_pares_ok": v("1_conexion", "pares_ok"),
        "c1_pares": v("1_conexion", "pares"), "c1_expulsados": v("1_conexion", "expulsados"),
        "c1_conexiones": v("1_conexion", "conexiones"), "c1_cierres_del_nodo": v("1_conexion", "cierres_del_nodo"),
        "c2_cumple": si_no(c["2_cadena"]["cumple"]), "c2_atraso": v("2_cadena", "atraso"),
        "c2_aceptados": v("2_cadena", "aceptados"), "c2_aceptados_distintos": v("2_cadena", "aceptados_distintos"),
        "c2_aceptados_alternativos": v("2_cadena", "aceptados_alternativos"),
        "c3_cumple": si_no(c["3_validacion"]["cumple"]), "c3_ok": v("3_validacion", "ok"),
        "c3_alturas": v("3_validacion", "alturas"),
        "c4_cumple": si_no(c["4_rechazo"]["cumple"]), "c4_inyecciones": v("4_rechazo", "inyecciones"),
        "c4_rechazado": v("4_rechazo", "rechazado"), "c4_aceptado": v("4_rechazo", "aceptado"),
        "c4_punta": v("4_rechazo", "punta"), "c4_no_registrado": v("4_rechazo", "no_registrado"),
        "c5_cumple": si_no(c["5_rpc"]["cumple"]), "c5_alturas": v("5_rpc", "alturas"),
        "c5_txs_comparadas": v("5_rpc", "txs_comparadas"), "c5_checks_ok": v("5_rpc", "checks_ok"),
        "c5_checks_fallados": v("5_rpc", "checks_fallados"),
        "c5_fallas": ";".join(sorted((v("5_rpc", "fallas_por_categoria") or {}).keys())),
        "sigterm_cumple": si_no(r["contrato"]["sigterm"]["cumple"]),
        "sigterm_s": r["contrato"]["sigterm"].get("segundos"), "sigterm_codigo": r["contrato"]["sigterm"].get("codigo"),
        "destinos_no_permitidos": ";".join(x["proto"] + ":" + x["destino"] for x in dest["no_permitidos"])
        if dest else "",
    }


def evaluar_tanda(dir_tanda: Path, nodos=None) -> list[dict]:
    manifest, err = leer_json(dir_tanda / "manifest.json")
    if manifest is None:
        raise SystemExit(f"error: {err} en {dir_tanda}")
    ids = nodos or [n["id"] for n in manifest.get("nodos", [])]
    resultados = []
    for nodo_id in ids:
        r = evaluar_nodo(dir_tanda, manifest, nodo_id)
        (dir_tanda / "nodos" / nodo_id / "criterios.json").write_text(
            json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        resultados.append(r)
    with (dir_tanda / "consolidado.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        for r in resultados:
            w.writerow(fila(r))
    return resultados


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dir_tanda", type=Path)
    p.add_argument("--nodo", action="append")
    a = p.parse_args(argv)
    for r in evaluar_tanda(a.dir_tanda, a.nodo):
        f = fila(r)
        print(f"{f['nodo']}: c1={f['c1_cumple'] or '-'} c2={f['c2_cumple'] or '-'} c3={f['c3_cumple'] or '-'} "
              f"c4={f['c4_cumple'] or '-'} c5={f['c5_cumple'] or '-'} sigterm={f['sigterm_cumple'] or '-'} "
              f"destinos_no_permitidos={f['destinos_no_permitidos'] or '-'}")
    print(f"consolidado: {a.dir_tanda / 'consolidado.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
