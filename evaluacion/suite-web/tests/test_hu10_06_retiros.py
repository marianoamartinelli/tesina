"""HU-10-06 — Depósitos y retiros: filas cuya provocación exige un backend sintético.

El backend real nunca produce a demanda un retiro FAILED con causa, un 422
CHAIN_ID_MISMATCH, un 409 CONFLICT o un depósito DESCARTADO: acá los sirve el test
(`tests/comunes.py`), y lo que se afirma es la reacción del cliente. Que el backend
produzca esos estados lo verifica la suite black-box (AT-08-03-04, AT-08-04-04/05/08b,
AT-07-04-*).
"""

import re

import pytest
from playwright.sync_api import expect

from soporte import sintetico as s
from soporte.ui import (RE_DESACTUALIZADO, aparecio, completar_retiro, cuerpo, esperar_texto,
                        ir_a_retiros, montos_visibles, observar_texto, primero, ruta_termina)
from tests.comunes import (actualizar_retiro, backend_depositos, backend_retiros, esperar_condicion,
                           esperar_request)

RE_FALLIDO = re.compile(r"FAILED|fallid|fall[oó]", re.I)
RE_PENDING = re.compile(r"PENDING|pendiente|solicitad|firmando", re.I)
RE_BROADCAST = re.compile(r"BROADCAST|broadcaste|enviad", re.I)
RE_NUEVO = re.compile(r"nuevo|new", re.I)
RE_REINTENTAR_MISMO = re.compile(r"reintentar|retry", re.I)
# La causa puede mostrarse como código o como etiqueta legible (RN-8/RN-9): se aceptan ambas.
RE_CAUSA = {
    "BROADCAST_FAILED": re.compile(r"BROADCAST_FAILED|broadcast|no se pudo enviar|env[ií]o", re.I),
    "TX_REVERTED": re.compile(r"TX_REVERTED|revert", re.I),
    "TX_DROPPED": re.compile(r"TX_DROPPED|descart|drop|inclusi[oó]n", re.I),
}


def _post_202(estado):
    """al_crear: registra el item PENDING en el estado y responde el 202 de RN-11."""

    def al_crear(cuerpo_request):
        item = s.retiro(withdrawal_id=s.nuevo_id(), asset=cuerpo_request["asset"],
                        amount=cuerpo_request["amountMinUnit"], address=cuerpo_request["address"])
        estado["items"].insert(0, item)
        estado["ultimo"] = item
        return 202, s.respuesta_202(item)

    return al_crear


def _solicitar(sesion, *, asset="USDC", monto="25"):
    """Completa y envía un retiro por la UI; devuelve la Response del POST."""
    page = sesion.page
    boton = completar_retiro(page, asset=asset, address=s.DIRECCION_DESTINO, monto=monto)
    with page.expect_response(
        lambda r: ruta_termina(r.url, "withdrawals") and r.request.method == "POST", timeout=15_000
    ) as resp:
        boton.click()
    return resp.value


def _client_ids(sesion) -> list[str | None]:
    return [(r["cuerpo"] or {}).get("clientWithdrawalId") for r in sesion.registro.los("POST", "withdrawals")]


def _afirmar_failed_terminal(sesion, estado, posts_esperados: int):
    """FAILED con causa visible, sin reintento automático y con la vía para un retiro nuevo
    (clientWithdrawalId distinto)."""
    page = sesion.page
    esperar_texto(page, RE_FALLIDO, timeout=30_000)
    causa = estado["ultimo"]["failureReason"]
    esperar_condicion(page, lambda: aparecio(page, RE_CAUSA[causa]), 10_000, f"la causa {causa} no se mostró")
    # sin reintento automático del mismo retiro
    page.wait_for_timeout(2_000)
    assert sesion.registro.cuantos("POST", "withdrawals") == posts_esperados, _client_ids(sesion)
    assert not aparecio(page, RE_REINTENTAR_MISMO) or page.get_by_role(
        "button", name=RE_REINTENTAR_MISMO).count() == 0, "ofrece reintentar el mismo retiro"
    # ofrece un retiro nuevo: acción explícita o formulario reutilizable
    nuevo = page.get_by_role("button", name=RE_NUEVO)
    if nuevo.count() > 0:
        nuevo.first.click()
    ids_antes = _client_ids(sesion)
    _solicitar(sesion, monto="26")
    ids = _client_ids(sesion)
    assert len(ids) == posts_esperados + 1
    assert ids[-1] and ids[-1] not in ids_antes, f"el retiro nuevo reusó clientWithdrawalId: {ids}"


@pytest.mark.at("AT-10-06-09")
def test_broadcast_definitivamente_fallido_observado_como_failed(sesion):
    """HU-10-06 Escenario 9 (error): broadcast definitivamente fallido observado como FAILED.

    - Dado un retiro aceptado (202) cuyo broadcast falla de forma definitiva en el backend
      (acá: backend sintético; la producción real del FAILED la cubre AT-08-04-04)
    - Cuando el cliente observa status = "FAILED" con failureReason (canal `withdrawals` o GET)
    - Entonces informa que el envío falló mostrando la causa
    - Y no reintenta el mismo retiro y ofrece crear uno nuevo con clientWithdrawalId distinto

    "El disponible se restaura" no se afirma acá: el backend sintético no toca balances; la
    liberación la verifica AT-08-04-04 y que el cliente siga al servidor, HU-10-05.
    """
    page, estado = sesion.page, {}
    backend_retiros(page, estado, _post_202(estado))
    ir_a_retiros(page)

    # Cuando: 202 y estado PENDING visible
    assert _solicitar(sesion).status == 202
    esperar_texto(page, RE_PENDING)

    # el backend agota los reintentos: PENDING → FAILED / BROADCAST_FAILED
    estado["ultimo"] = actualizar_retiro(sesion, estado, estado["ultimo"]["withdrawalId"],
                                         status="FAILED", failureReason="BROADCAST_FAILED")

    # Entonces / Y
    _afirmar_failed_terminal(sesion, estado, posts_esperados=1)


@pytest.mark.at("AT-10-06-13")
def test_retiro_en_broadcast_que_falla_y_creacion_de_uno_nuevo(sesion):
    """HU-10-06 Escenario 13 (error): retiro FAILED y creación de un retiro nuevo.

    - Dado un retiro en BROADCAST ("broadcasteado (n/12)")
    - Cuando el backend lo reconcilia como FAILED (tx revertida) con la causa en failureReason
    - Entonces el cliente muestra FAILED con la causa
    - Y ofrece crear un retiro nuevo con clientWithdrawalId distinto, sin quedar en BROADCAST
    """
    page, estado = sesion.page, {}
    backend_retiros(page, estado, _post_202(estado))
    ir_a_retiros(page)
    assert _solicitar(sesion, asset="ETH", monto="0.1").status == 202
    wid = estado["ultimo"]["withdrawalId"]

    # Dado: BROADCAST con txHash y 3/12
    estado["ultimo"] = actualizar_retiro(sesion, estado, wid, status="BROADCAST", txHash=s.TX_HASH_1,
                                         confirmations=3)
    esperar_texto(page, RE_BROADCAST, timeout=30_000)
    esperar_condicion(page, lambda: "3/12" in cuerpo(page), 10_000, "no muestra el progreso 3/12")

    # Cuando: FAILED / TX_REVERTED
    estado["ultimo"] = actualizar_retiro(sesion, estado, wid, status="FAILED", failureReason="TX_REVERTED")

    # Entonces / Y
    _afirmar_failed_terminal(sesion, estado, posts_esperados=1)
    assert "3/12" not in cuerpo(page), "la UI quedó mostrando el progreso de BROADCAST del retiro fallido"


@pytest.mark.at("AT-10-06-14")
def test_conflicto_de_nonce_no_llega_al_cliente_y_failed_no_se_reintenta(sesion):
    """HU-10-06 Escenario 14 (error): conflicto de nonce durante el retiro.

    - Dado un retiro aceptado (202)
    - Cuando el backend detecta un conflicto de nonce (paso interno con reintentos; nunca
      llega como respuesta HTTP: AT-08-03-04 lo verifica del lado del backend)
    - Entonces el cliente sólo observa el estado: sigue en PENDING/BROADCAST si el backend lo
      resuelve, o pasa a FAILED con failureReason si el broadcast resulta imposible
    - Y ante FAILED muestra la causa sin reintentar automáticamente y ofrece retiro nuevo
    """
    page, estado = sesion.page, {}
    backend_retiros(page, estado, _post_202(estado))
    ir_a_retiros(page)

    # rama resuelta: 202 sin error HTTP, PENDING → BROADCAST
    assert _solicitar(sesion).status == 202
    esperar_texto(page, RE_PENDING)
    assert not aparecio(page, re.compile(r"NONCE_CONFLICT|nonce", re.I)), "el conflicto de nonce se mostró como error"
    resuelto = actualizar_retiro(sesion, estado, estado["ultimo"]["withdrawalId"], status="BROADCAST",
                                 txHash=s.TX_HASH_1, confirmations=1)
    esperar_texto(page, RE_BROADCAST, timeout=30_000)
    assert sesion.registro.cuantos("POST", "withdrawals") == 1

    # rama imposible: otro retiro que termina FAILED
    nuevo = page.get_by_role("button", name=RE_NUEVO)
    if nuevo.count() > 0:
        nuevo.first.click()
    assert _solicitar(sesion, monto="27").status == 202
    assert estado["ultimo"]["withdrawalId"] != resuelto["withdrawalId"]
    estado["ultimo"] = actualizar_retiro(sesion, estado, estado["ultimo"]["withdrawalId"],
                                         status="FAILED", failureReason="BROADCAST_FAILED")
    _afirmar_failed_terminal(sesion, estado, posts_esperados=2)


@pytest.mark.at("AT-10-06-10")
def test_chain_id_mismatch_informa_solo_sepolia(sesion):
    """HU-10-06 Escenario 10 (error/borde): chainId distinto de Sepolia.

    - Dado un contexto donde la operación reporta una red distinta de 11155111
    - Cuando la API responde CHAIN_ID_MISMATCH (422) con details {expected, got}
    - Entonces el cliente informa que sólo se opera en Sepolia (chainId 11155111)
    - Y no ofrece cambiar de red
    """
    page, estado = sesion.page, {}
    backend_retiros(page, estado, lambda _c: (422, s.error(
        "CHAIN_ID_MISMATCH", "La red de la operación no es Sepolia", {"expected": s.CHAIN_ID, "got": "1"})))
    ir_a_retiros(page)
    observar_texto(page)

    assert _solicitar(sesion).status == 422

    esperar_condicion(page, lambda: aparecio(page, re.compile(r"CHAIN_ID_MISMATCH|sepolia|11155111", re.I)),
                      10_000, "no informa que sólo se opera en Sepolia")
    assert not re.search(r"cambiar (de )?red|switch network|change network|seleccion\w+ (la )?red", cuerpo(page), re.I)
    opciones = page.locator("select option").all_inner_texts()
    assert not [o for o in opciones if re.search(r"mainnet|goerli|holesky|polygon|arbitrum|optimism", o, re.I)], opciones
    assert page.locator("input[type=password]").count() == 0  # sigue en la app, no salió a login


@pytest.mark.at("AT-10-06-15")
def test_reintento_reutiliza_client_withdrawal_id_y_conflict_no_duplica(sesion):
    """HU-10-06 Escenario 15 (idempotencia/concurrencia): reintento reutiliza clientWithdrawalId.

    - Dado una solicitud de retiro cuyo resultado no llegó (la respuesta se corta)
    - Cuando el cliente reintenta el mismo retiro con el mismo clientWithdrawalId
    - Y la API responde CONFLICT (409) por clientWithdrawalId ya registrado
    - Entonces el cliente no crea un segundo retiro
    - Y muestra el estado del retiro ya registrado (por clientWithdrawalId o del listado)

    Nota: HU-09-01 RN-11 hace que un reenvío con los mismos parámetros devuelva el retiro
    existente (no 409); el 409 sintético sigue el Gherkin literal de esta HU.
    """
    page, estado = sesion.page, {"items": []}
    intentos = {"n": 0}

    def al_crear(cuerpo_request):
        """1er POST: registra el retiro y corta la respuesta. 2º POST con la misma clave: 409
        CONFLICT (Gherkin). Después, mismo clientWithdrawalId ⇒ replay idempotente del
        registrado (HU-09-01 RN-11); otra clave ⇒ se crearía un segundo retiro (lo que el
        test prohíbe)."""
        intentos["n"] += 1
        clave = cuerpo_request.get("clientWithdrawalId")
        if intentos["n"] == 1:
            item = s.retiro(withdrawal_id=s.nuevo_id(), asset=cuerpo_request["asset"],
                            amount=cuerpo_request["amountMinUnit"], address=cuerpo_request["address"])
            estado["items"].insert(0, item)
            estado["registrado"] = item
            estado["clave"] = clave
            return None, None
        if clave == estado["clave"]:
            if intentos["n"] == 2:
                return 409, s.error("CONFLICT", "clientWithdrawalId ya registrado",
                                    {"reason": "clientWithdrawalId ya registrado para la cuenta"})
            return 202, s.respuesta_202(estado["registrado"])
        item = s.retiro(withdrawal_id=s.nuevo_id(), asset=cuerpo_request["asset"],
                        amount=cuerpo_request["amountMinUnit"], address=cuerpo_request["address"])
        estado["items"].insert(0, item)
        return 202, s.respuesta_202(item)

    def manejar(route):
        import json
        if route.request.method == "POST":
            st, cu = al_crear(route.request.post_data_json)
            if st is None:
                return route.abort("timedout")  # la respuesta se corta
            return route.fulfill(status=st, content_type="application/json", body=json.dumps(cu))
        if route.request.method != "GET":
            return route.fallback()
        query = route.request.url.split("?", 1)[1] if "?" in route.request.url else ""
        items = list(estado["items"])
        m = re.search(r"(?:^|&)clientWithdrawalId=([^&]+)", query)
        if m:
            items = [i for i in items if m.group(1) == estado.get("clave")]
        route.fulfill(status=200, content_type="application/json", body=json.dumps(s.pagina(items)))

    page.route(re.compile(r".*/api/v1/withdrawals(\?.*)?$"), manejar)
    ir_a_retiros(page)

    # Dado: primer envío sin respuesta
    boton = completar_retiro(page, asset="USDC", address=s.DIRECCION_DESTINO, monto="25")
    with page.expect_request(lambda r: ruta_termina(r.url, "withdrawals") and r.method == "POST"):
        boton.click()
    esperar_condicion(page, lambda: sesion.registro.cuantos("POST", "withdrawals") == 1, 5_000)
    page.wait_for_timeout(1_000)  # que el cliente procese el fallo de red

    # Cuando: reintento del mismo flujo (mismo formulario)
    reintento = primero(page.get_by_role("button", name=re.compile(r"reintentar|retry", re.I)),
                        page.get_by_role("button", name=re.compile(r"retirar|withdraw", re.I)))
    with page.expect_response(lambda r: ruta_termina(r.url, "withdrawals") and r.request.method == "POST") as resp:
        reintento.click()
    assert resp.value.status == 409

    # Entonces: mismo clientWithdrawalId en ambos envíos y ningún retiro nuevo (todo POST
    # posterior, si lo hay, es el replay de recuperación con la misma clave)
    ids = _client_ids(sesion)
    assert len(ids) >= 2 and ids[0] and ids[0] == ids[1], ids
    page.wait_for_timeout(2_000)
    assert len(set(_client_ids(sesion))) == 1, _client_ids(sesion)
    assert len(estado["items"]) == 1, "se creó un segundo retiro"

    # Y: muestra el estado del retiro ya registrado (una sola vez)
    esperar_texto(page, RE_PENDING, timeout=20_000)
    assert len(re.findall(r"25\.000000|25 USDC|USDC 25", cuerpo(page))) >= 1
    assert cuerpo(page).count(estado["registrado"]["withdrawalId"]) <= 1


@pytest.mark.at("AT-10-06-16")
def test_deposito_pendiente_descartado_por_reorg(sesion):
    """HU-10-06 Escenario 16 (borde): depósito PENDIENTE descartado por reorg.

    - Dado un depósito mostrado como PENDIENTE n/12 con identidad (txHash, logIndex)
    - Cuando un re-poll de GET /deposits lo devuelve DESCARTADO con discardReason = REORG
    - Entonces el cliente lo muestra como descartado con su (txHash, logIndex) y la causa
    - Y el disponible no cambia y no lo trata como inconsistencia
    """
    page = sesion.page
    estado = {"respuesta": [s.deposito(status="PENDIENTE", confirmations=2)]}
    backend_depositos(page, estado)
    ir_a_retiros(page)  # depósitos y retiros comparten vista en la épica 10
    observar_texto(page)

    # Dado
    esperar_condicion(page, lambda: "2/12" in cuerpo(page), 15_000, "no muestra PENDIENTE 2/12")
    montos_antes = montos_visibles(page)
    polls = sesion.registro.cuantos("GET", "deposits")

    # Cuando
    estado["respuesta"] = [s.deposito(status="DESCARTADO", confirmations=2, discard_reason="REORG")]
    page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    esperar_request(sesion, "GET", "deposits", polls, timeout_ms=40_000)

    # Entonces
    esperar_condicion(page, lambda: aparecio(page, re.compile(r"DESCARTADO|descartad", re.I)), 10_000,
                      "no muestra el depósito como descartado")
    texto = cuerpo(page)
    assert "REORG" in texto or re.search(r"reorg", texto, re.I)
    assert s.TX_HASH_1[:10] in texto, "no muestra el txHash del depósito descartado"
    assert "2/12" not in texto, "sigue mostrando el progreso de un depósito descartado"

    # Y
    assert montos_visibles(page) == montos_antes, "cambió un monto visible tras el descarte"
    assert not aparecio(page, re.compile(r"inconsisten", re.I))


@pytest.mark.at("AT-10-06-03")
def test_el_mismo_deposito_no_se_duplica_ni_altera_balances(sesion):
    """HU-10-06 Escenario 3 (idempotencia): el mismo depósito no se duplica.

    - Dado un depósito listado como ACREDITADO con identidad (txHash, logIndex)
    - Cuando el polling de GET /deposits lo devuelve otra vez con la misma identidad
    - Entonces lo muestra una sola vez (ni fila duplicada ni monto re-sumado)
    - Y si el backend reporta DEPOSIT_ALREADY_CREDITED (409), no altera balances en la UI
    """
    page = sesion.page
    item = s.deposito(status="ACREDITADO", confirmations=12)
    estado = {"respuesta": [item]}
    backend_depositos(page, estado)
    ir_a_retiros(page)

    # Dado
    esperar_condicion(page, lambda: aparecio(page, re.compile(r"ACREDITADO|acreditad", re.I)), 15_000)
    montos_antes = montos_visibles(page)
    polls = sesion.registro.cuantos("GET", "deposits")

    # Cuando: dos re-polls con la misma identidad
    page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    esperar_request(sesion, "GET", "deposits", polls, timeout_ms=40_000)
    page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    esperar_request(sesion, "GET", "deposits", polls + 1, timeout_ms=40_000)
    page.wait_for_timeout(1_000)

    # Entonces
    assert cuerpo(page).count(s.TX_HASH_1[:10]) == 1, "el depósito aparece más de una vez"
    assert montos_visibles(page) == montos_antes

    # Y: 409 DEPOSIT_ALREADY_CREDITED en el siguiente poll
    estado["respuesta"] = s.error("DEPOSIT_ALREADY_CREDITED", "depósito ya acreditado",
                                  {"txHash": s.TX_HASH_1, "logIndex": 0})
    estado["status"] = 409
    polls = sesion.registro.cuantos("GET", "deposits")
    page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    esperar_request(sesion, "GET", "deposits", polls, timeout_ms=40_000)
    page.wait_for_timeout(1_000)
    assert montos_visibles(page) == montos_antes, "el 409 alteró un monto visible"
    assert cuerpo(page).count(s.TX_HASH_1[:10]) == 1
