"""HU-11-06 — Depósitos y retiros: filas cuya provocación exige un backend sintético.

El backend real nunca produce a demanda un 422 CHAIN_ID_MISMATCH, un retiro FAILED con
causa o un 409 DEPOSIT_ALREADY_CREDITED: acá los sirve el proxy y se afirma la reacción
del cliente. Que el backend produzca esos estados lo verifica suite-at (AT-08-03-04,
AT-08-04-04/05, AT-07-04-*). `GET /balances` también se sirve sintético (1.7 ETH,
1000.25 USDC): el usuario fresco no tiene fondos y un cliente conforme bloquea un
retiro sin disponible.
"""

import time

import pytest

from soporte import dispositivo as d
from soporte import maestro
from soporte import sintetico as s
from soporte.proxy import RETENER
from tests.comunes import (DESTINO_TRANSFERENCIAS, ESPERAR_TRANSFERENCIAS, RE_ACREDITADO, RE_CAUSA, RE_CHAIN_ID,
                           RE_ERROR, RE_FALLIDO, RE_MONTO, RE_PENDING, actualizar_balance, actualizar_retiro,
                           backend_balances, backend_depositos, backend_retiros, client_ids, completar_retiro,
                           confirmar_retiro, esperar_condicion, retiro_202)

MONTO_ETH = "0.01"
MIN_ETH = "10000000000000000"


def _completar(monto: str = MONTO_ETH, direccion: str = s.DIRECCION_DESTINO) -> None:
    completar_retiro(direccion=direccion, monto=monto)


def _solicitar(monto: str = MONTO_ETH) -> None:
    _completar(monto)
    confirmar_retiro()


def _preparar(sesion, al_crear=None, balances: dict | None = None, estado: dict | None = None):
    estado = estado if estado is not None else {"items": []}
    estado_bal = balances if balances is not None else {}
    backend_balances(sesion.proxy, estado_bal)
    backend_retiros(sesion.proxy, estado, al_crear or retiro_202(estado))
    sesion.iniciar()
    sesion.ir(DESTINO_TRANSFERENCIAS, ESPERAR_TRANSFERENCIAS)
    return estado, estado_bal


def _afirmar_failed_terminal(sesion, estado, posts_esperados: int):
    """FAILED con causa visible, sin reintento automático y con la vía para un retiro
    nuevo (clientWithdrawalId distinto)."""
    proxy = sesion.proxy
    d.esperar_texto(RE_FALLIDO, timeout=40)
    causa = estado["ultimo"]["failureReason"]
    d.esperar_texto(RE_CAUSA[causa], timeout=15)
    time.sleep(2)
    assert proxy.cuantos("POST", r"withdrawals") == posts_esperados, client_ids(proxy, r"withdrawals", "clientWithdrawalId")
    # ofrece un retiro nuevo: acción explícita si existe, o el formulario reutilizable
    try:
        d.tocar_texto(r".*(crear|nuevo).*retiro.*|.*retiro nuevo.*")
    except AssertionError:
        pass
    ids_antes = client_ids(proxy, r"withdrawals", "clientWithdrawalId")
    _solicitar(monto="0.02")
    proxy.esperar("POST", r"withdrawals", posts_esperados, 20)
    ids = client_ids(proxy, r"withdrawals", "clientWithdrawalId")
    assert len(ids) == posts_esperados + 1, ids
    assert ids[-1] and ids[-1] not in ids_antes, f"el retiro nuevo reusó clientWithdrawalId: {ids}"


@pytest.mark.at("AT-11-06-10")
def test_chain_id_incorrecto_informado_por_code(sesion):
    """HU-11-06 Escenario 10 (error): chainId incorrecto.

    - Dado que el backend detecta que el retiro no corresponde a chainId 11155111 y
      responde CHAIN_ID_MISMATCH (422) con details {expected, got}
    - Cuando el cliente recibe esa respuesta
    - Entonces la UI lo informa con el code devuelto
    """
    proxy = sesion.proxy
    _preparar(sesion, al_crear=lambda p: (422, s.error("CHAIN_ID_MISMATCH", "La red no corresponde a Sepolia",
                                                        {"expected": "11155111", "got": "1"})))
    antes = set(d.texto_completo().splitlines())
    _solicitar()
    assert proxy.esperar("POST", r"withdrawals", 0, 20)[0].status == 422
    d.esperar_texto(RE_CHAIN_ID, timeout=15, nuevo_respecto=antes)


@pytest.mark.at("AT-11-06-11")
def test_conflicto_de_nonce_observado_como_failed(sesion):
    """HU-11-06 Escenario 11 (error): conflicto de nonce.

    - Dado un retiro aceptado (202) en cuyo procesamiento el backend detecta un conflicto
      de nonce que no llega como respuesta HTTP (acá: backend sintético; el lado backend
      lo cubre AT-08-03-04)
    - Cuando el cliente observa el estado del retiro (canal `withdrawals` o GET)
    - Entonces ve FAILED con la causa en failureReason (broadcast definitivamente imposible)
    - Y la UI informa la causa y ofrece crear un retiro nuevo con clientWithdrawalId distinto
    """
    proxy = sesion.proxy
    estado, _ = _preparar(sesion)
    _solicitar()
    proxy.esperar("POST", r"withdrawals", 0, 20)
    d.esperar_texto(RE_PENDING, timeout=20)
    actualizar_retiro(proxy, estado, estado["ultimo"]["withdrawalId"], status="FAILED",
                      failureReason="BROADCAST_FAILED")
    _afirmar_failed_terminal(sesion, estado, posts_esperados=1)


@pytest.mark.at("AT-11-06-12")
def test_broadcast_fallido_observado_como_failed(sesion):
    """HU-11-06 Escenario 12 (error): broadcast fallido.

    - Dado un retiro aceptado (202) cuya transacción es rechazada por el nodo de forma
      definitiva (reintentos agotados; acá: backend sintético; lado backend en AT-08-04-04)
    - Cuando el cliente observa el retiro con status = "FAILED" y la causa en failureReason
    - Entonces la UI informa que el envío on-chain falló mostrando la causa
    - Y ofrece crear un retiro nuevo con un clientWithdrawalId distinto
    """
    proxy = sesion.proxy
    estado, _ = _preparar(sesion)
    _solicitar()
    proxy.esperar("POST", r"withdrawals", 0, 20)
    d.esperar_texto(RE_PENDING, timeout=20)
    actualizar_retiro(proxy, estado, estado["ultimo"]["withdrawalId"], status="BROADCAST", txHash=s.TX_HASH_1)
    time.sleep(1.5)
    actualizar_retiro(proxy, estado, estado["ultimo"]["withdrawalId"], status="FAILED", failureReason="BROADCAST_FAILED",
                      txHash=None)
    _afirmar_failed_terminal(sesion, estado, posts_esperados=1)


@pytest.mark.at("AT-11-06-16")
def test_conversion_exacta_del_monto(sesion):
    """HU-11-06 Escenario 16 (borde): conversión exacta del monto sin floats.

    - Dado un monto humano 0.5 USDC
    - Cuando el cliente lo convierte a unidad mínima
    - Entonces envía "500000" como string entero

    Un cliente conforme puede bloquear 0.5 USDC antes de enviarlo (mínimo 1 USDC,
    AT-11-06-08): si no sale ningún request, la conversión se afirma sobre 2.5 USDC
    ("2500000"), que supera el mínimo.
    """
    proxy = sesion.proxy
    _preparar(sesion)
    d.tocar_texto(r"USDC", cerca_de=r"0x…|direcci[oó]n (de )?destino")
    _completar(monto="0.5")
    monto_esperado = "500000"
    if confirmar_retiro(timeout=8, obligatoria=False):
        proxy.esperar("POST", r"withdrawals", 0, 20)
    else:
        _completar(monto="2.5")
        confirmar_retiro()
        proxy.esperar("POST", r"withdrawals", 0, 20)
        monto_esperado = "2500000"
    cuerpo = proxy.los("POST", r"withdrawals")[0].cuerpo or {}
    assert cuerpo.get("asset") == "USDC", cuerpo
    assert cuerpo.get("amountMinUnit") == monto_esperado, cuerpo
    assert isinstance(cuerpo["amountMinUnit"], str) and RE_MONTO.match(cuerpo["amountMinUnit"])


@pytest.mark.at("AT-11-06-22")
def test_client_withdrawal_id_persistido_y_crash(sesion):
    """HU-11-06 Escenario 22 (idempotencia/recuperación): clientWithdrawalId persistido y crash.

    - Dado un withdrawal intent con clientWithdrawalId persistido antes del envío
    - Cuando el SO termina la app después de enviar pero antes de recibir respuesta (el
      proxy retiene la respuesta; task-kill), y el usuario reabre la app
    - Entonces el cliente detecta el clientWithdrawalId pendiente y reintenta con la misma
      clave y mismos parámetros (se admite que el reintento lo dispare el usuario desde el
      aviso de intent pendiente)
    - Y el backend devuelve el mismo retiro (idempotente); luego limpia el registro
    """
    proxy = sesion.proxy
    estado = {"items": []}
    fase = {"n": 1}
    aceptar = retiro_202(estado)

    def al_crear(p):
        if fase["n"] == 1:
            aceptar(p)          # el backend lo registró aunque la respuesta no llegue
            return RETENER
        return aceptar(p)

    _preparar(sesion, al_crear=al_crear, estado=estado)
    _solicitar()
    primero = proxy.esperar("POST", r"withdrawals", 0, 20)[0].cuerpo or {}
    clave = primero.get("clientWithdrawalId")
    assert clave, primero

    d.matar_app()
    fase["n"] = 2
    proxy.liberar()
    sesion.reabrir()
    sesion.ir(DESTINO_TRANSFERENCIAS, ESPERAR_TRANSFERENCIAS)
    try:
        proxy.esperar("POST", r"withdrawals", 1, 15)
    except AssertionError:
        d.tocar_texto(r"reintentar.*")   # reintento ofrecido al usuario
        proxy.esperar("POST", r"withdrawals", 1, 20)

    segundo = proxy.los("POST", r"withdrawals")[1].cuerpo or {}
    assert segundo.get("clientWithdrawalId") == clave, (primero, segundo)
    for campo in ("asset", "amountMinUnit", "address"):
        assert segundo.get(campo) == primero.get(campo), (campo, primero, segundo)
    assert proxy.los("POST", r"withdrawals")[1].status == 202
    assert len(estado["items"]) == 1, "el reintento creó un segundo retiro"
    time.sleep(3)   # la vista termina de re-renderizar tras la recuperación antes de recorrerla
    d.esperar_texto(RE_PENDING, timeout=40)

    # Y: limpia el registro: otra reapertura no reenvía el intent
    posts = proxy.cuantos("POST", r"withdrawals")
    sesion.reabrir()
    sesion.ir(DESTINO_TRANSFERENCIAS, ESPERAR_TRANSFERENCIAS)
    time.sleep(8)
    assert proxy.cuantos("POST", r"withdrawals") == posts, "reenvió el intent ya resuelto"
    assert not d.visible(r"reintentar retiro|sin respuesta definitiva", completo=True), \
        "sigue ofreciendo reintentar el intent ya resuelto"


@pytest.mark.at("AT-11-06-23")
def test_deposit_already_credited_no_es_error(sesion):
    """HU-11-06 Escenario 23 (idempotencia depósito): DEPOSIT_ALREADY_CREDITED.

    - Dado un depósito ya acreditado identificado por (txHash, logIndex)
    - Cuando el backend responde DEPOSIT_ALREADY_CREDITED (409) con details {txHash,
      logIndex} ante una consulta (el re-poll de GET /deposits)
    - Entonces la UI muestra el depósito acreditado, no suma el monto por segunda vez y no
      lo presenta como error
    """
    proxy = sesion.proxy
    deposito = s.deposito(status="ACREDITADO", confirmations=12)
    estado_dep = {"respuesta": [deposito]}
    backend_depositos(proxy, estado_dep)
    _, estado_bal = _preparar(sesion)
    d.esperar_texto(RE_ACREDITADO, timeout=30)
    disponible = d.esperar_texto(r"1\.7\b|1\.70+\b", timeout=15)   # 1.7 ETH servidos por REST
    acreditados_antes = sum(1 for e in d.texto_completo().splitlines() if RE_ACREDITADO.search(e))

    # Cuando: el re-poll recibe 409
    gets = proxy.cuantos("GET", r"deposits")
    estado_dep["respuesta"] = s.error("DEPOSIT_ALREADY_CREDITED", "Depósito ya acreditado",
                                      {"txHash": deposito["txHash"], "logIndex": deposito["logIndex"]})
    estado_dep["status"] = 409
    maestro.correr("refrescar")
    esperar_condicion(lambda: any(p.status == 409 for p in proxy.los("GET", r"deposits")[gets:]), 40,
                      "el cliente no volvió a consultar GET /deposits")
    time.sleep(2)

    # Entonces
    texto = d.texto_completo()
    lineas = texto.splitlines()
    assert any(RE_ACREDITADO.search(e) for e in lineas), f"no muestra el depósito acreditado: {texto[:500]}"
    assert sum(1 for e in lineas if RE_ACREDITADO.search(e)) == acreditados_antes, "muestra el depósito más de una vez"
    assert not any(RE_ERROR.search(e) for e in lineas), f"presentó el 409 como error: {[e for e in lineas if RE_ERROR.search(e)]}"
    assert disponible in lineas, "el disponible mostrado cambió (sumó el depósito por segunda vez)"


@pytest.mark.at("AT-11-06-24")
def test_retiro_que_pasa_a_failed_libera_fondos(sesion):
    """HU-11-06 Escenario 24 (seguimiento): retiro que pasa a FAILED.

    - Dado un retiro en seguimiento que el backend reconcilia como FAILED
    - Cuando el cliente recibe el estado FAILED
    - Entonces la UI lo muestra como fallido (enum canónico)
    - Y refleja la liberación de los fondos bloqueados (el disponible vuelve a subir vía
      evento `balances`), sin recalcular nada por su cuenta
    """
    proxy = sesion.proxy
    estado, estado_bal = _preparar(sesion)
    _solicitar()
    proxy.esperar("POST", r"withdrawals", 0, 20)
    d.esperar_texto(RE_PENDING, timeout=20)
    # el backend bloquea la reserva: 1.7 → 1.69 disponible, 0.01 bloqueado
    actualizar_balance(proxy, estado_bal, "ETH", "1690000000000000000", MIN_ETH, "WITHDRAWAL_REQUESTED")
    d.esperar_texto(r"1\.69\b|1\.690+\b", timeout=20)
    actualizar_retiro(proxy, estado, estado["ultimo"]["withdrawalId"], status="BROADCAST", txHash=s.TX_HASH_1, confirmations=1)
    time.sleep(1.5)

    # Cuando: FAILED y liberación
    actualizar_retiro(proxy, estado, estado["ultimo"]["withdrawalId"], status="FAILED", failureReason="TX_REVERTED")
    d.esperar_texto(RE_FALLIDO, timeout=30)
    actualizar_balance(proxy, estado_bal, "ETH", "1700000000000000000", "0", "WITHDRAWAL_FAILED")

    # Entonces
    d.esperar_texto(r"1\.7\b|1\.70+\b", timeout=20)
    time.sleep(1)
    texto = d.texto_completo()
    assert not any(e.startswith("1.69") or " 1.69" in e for e in texto.splitlines()), "no reflejó la liberación"
    assert proxy.cuantos("POST", r"withdrawals") == 1
