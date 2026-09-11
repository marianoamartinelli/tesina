"""Backend sintético compartido por los tests: reglas del proxy que responden por el SUT
en un recurso, y expresiones de lo que la UI debe mostrar.

Cada helper instala reglas que sirven, para un recurso, un estado que el test controla
(`estado` es un dict mutable). Todo lo que no se intercepta llega al backend real de la
celda (registro/login, `GET /me`, dirección de depósito, el WebSocket).
"""

import re
import time

from soporte import dispositivo as d
from soporte import maestro
from soporte import sintetico as s

# Destinos de navegación por el texto del tab/botón (A: tabs; B: barra inferior).
DESTINO_TRADING = "Trading|Mercado|Market"
DESTINO_OPERAR = "Operar|Nueva orden|Orden"
DESTINO_ORDENES = "Órdenes|Ordenes|Cartera|Portfolio"
DESTINO_TRANSFERENCIAS = "Transferencias|Cartera|Portfolio|Retiros|Depósitos"

# Lo que la UI debe mostrar (código o mensaje mapeado por code; RG-3 de la épica 11).
RE_YA_ENVIADA = re.compile(r"ya (había sido |fue |)enviad|no se cre[oó] (una segunda|un duplicado)|DUPLICATE_CLIENT_ORDER_ID", re.I)
RE_PRICE_NOT_ALLOWED = re.compile(r".*\bPRICE_NOT_ALLOWED\b.*|.*(no admite|no lleva|no permite|no acepta|no puede llevar) precio\.?", re.I)
RE_NO_CANCELABLE = re.compile(r"ORDER_NOT_CANCELLABLE|ya no (es|se puede) cancel|no (es )?cancelable", re.I)
RE_NOT_FOUND = re.compile(r"ORDER_NOT_FOUND|no existe|inexistente|no pertenece|no es tuya|not found", re.I)
RE_CANCELLED = re.compile(r"CANCELLED|cancelada", re.I)
RE_FILLED = re.compile(r"FILLED|ejecutada", re.I)
RE_CHAIN_ID = re.compile(r"CHAIN_ID_MISMATCH", re.I)
RE_FALLIDO = re.compile(r"FAILED|fallid", re.I)
RE_PENDING = re.compile(r"PENDING|pendiente|solicitad|firmando", re.I)
RE_ACREDITADO = re.compile(r"ACREDITADO|acreditad", re.I)
RE_ERROR = re.compile(r"\berror\b|DEPOSIT_ALREADY_CREDITED|\b409\b", re.I)
RE_LOGOUT = re.compile(r"^(Salir|Cerrar sesión)$")
RE_MONTO = re.compile(r"^(0|[1-9][0-9]*)$")
# La causa del FAILED puede mostrarse como código o como etiqueta legible (RN-8).
RE_CAUSA = {
    "BROADCAST_FAILED": re.compile(r"BROADCAST_FAILED|broadcast|no se pudo enviar|env[ií]o", re.I),
    "TX_REVERTED": re.compile(r"TX_REVERTED|revert", re.I),
    "TX_DROPPED": re.compile(r"TX_DROPPED|descart|drop|inclusi[oó]n", re.I),
}

ESPERAR_OPERAR = "Cantidad.*"
ESPERAR_ORDENES = "Cancelar|Mis órdenes|Órdenes abiertas|No hay órdenes|Historial"
ESPERAR_TRANSFERENCIAS = "0x…|Retir.*|Dep[oó]sit.*"
ESPERAR_TRADING = "Spread|Mejor.*|Bid.*|Ask.*"


def _pagina_filtrada(items: list[dict], peticion) -> list[dict]:
    """Filtro por `clientOrderId` y por `status` (repetible) como hace el backend real."""
    ids = peticion.parametro("clientOrderId")
    if ids:
        items = [o for o in items if o["clientOrderId"] in ids]
    estados = peticion.parametro("status")
    if estados:
        items = [o for o in items if o["status"] in estados]
    return items


def backend_ordenes(proxy, estado: dict, al_cancelar=None, al_crear=None):
    """GET /orders* sirve `estado["items"]` (filtrado por query); GET /orders/{id} el item;
    DELETE /orders/{id} → `al_cancelar(id) -> (status, cuerpo)`; POST /orders →
    `al_crear(peticion) -> (status, cuerpo)` (si se pasa)."""
    estado.setdefault("items", [])

    def lista(p):
        if p.metodo == "GET":
            return 200, s.pagina(_pagina_filtrada(list(estado["items"]), p))
        if p.metodo == "POST" and al_crear is not None:
            return al_crear(p)
        return None

    def detalle(p):
        oid = p.ruta.split("/", 1)[1]
        if p.metodo == "DELETE" and al_cancelar is not None:
            return al_cancelar(oid)
        if p.metodo == "GET":
            for item in estado["items"]:
                if item["orderId"] == oid:
                    return 200, item
        return None

    proxy.regla(None, r"orders", lista)
    proxy.regla(None, r"orders/[^/]+", detalle)


def orden_sintetica_echo(estado: dict):
    """`al_crear` que acepta (201) la orden tal cual llegó, OPEN, y la guarda."""

    def al_crear(p):
        c = p.cuerpo or {}
        item = s.orden(client_order_id=c.get("clientOrderId", "c-x"), side=c.get("side", "BUY"),
                       tipo=c.get("type", "LIMIT"), price_min=c.get("priceMin"),
                       quantity_wei=c.get("quantityWei", "0"))
        estado["items"].insert(0, item)
        return 201, item

    return al_crear


def backend_balances(proxy, estado: dict):
    """GET /balances sirve `estado["items"]` (arreglo de RN-9)."""
    estado.setdefault("items", s.balances())
    proxy.regla("GET", r"balances", lambda p: (200, list(estado["items"])))


def actualizar_balance(proxy, estado: dict, asset: str, available: str, locked: str, reason: str) -> dict:
    """Actualiza el balance servido por REST y lo empuja por el canal `balances`
    (HU-09-04 RN-6) si el cliente está suscrito."""
    nuevo = s.balance(asset, available, locked)
    estado["items"] = [nuevo if b["asset"] == asset else b for b in estado["items"]]
    if proxy.ws.conexion_de("balances") is not None:
        proxy.ws.inyectar(s.evento_balance(asset, available, locked, nuevo["total"],
                                           proxy.ws.siguiente_secuencia("balances"), reason), "balances")
    return nuevo


def backend_retiros(proxy, estado: dict, al_crear):
    """POST /withdrawals → `al_crear(peticion) -> (status, cuerpo) | RETENER`; GET del
    listado y del detalle sirven `estado["items"]` (más reciente primero)."""
    estado.setdefault("items", [])

    def lista(p):
        if p.metodo == "POST":
            return al_crear(p)
        if p.metodo == "GET":
            return 200, s.pagina(list(estado["items"]))
        return None

    def detalle(p):
        if p.metodo != "GET":
            return None
        wid = p.ruta.split("/", 1)[1]
        for item in estado["items"]:
            if item["withdrawalId"] == wid:
                return 200, item
        return None

    proxy.regla(None, r"withdrawals", lista)
    proxy.regla(None, r"withdrawals/[^/]+", detalle)


def retiro_202(estado: dict):
    """`al_crear`: registra el item PENDING (idempotente por clientWithdrawalId) y responde
    el 202 de RN-11."""

    def al_crear(p):
        c = p.cuerpo or {}
        clave = c.get("clientWithdrawalId")
        for item in estado["items"]:
            if clave and item.get("_clave") == clave:
                return 202, s.respuesta_202(item)
        item = s.retiro(withdrawal_id=s.nuevo_id(), asset=c.get("asset", "ETH"),
                        amount=c.get("amountMinUnit", "0"), address=c.get("address", s.DIRECCION_DESTINO))
        item["_clave"] = clave
        estado["items"].insert(0, item)
        estado["ultimo"] = item
        return 202, s.respuesta_202(item)

    return al_crear


def actualizar_retiro(proxy, estado: dict, withdrawal_id: str, **cambios) -> dict:
    """Aplica `cambios` al item y lo empuja por el canal `withdrawals` (HU-09-04 RN-14)."""
    for i, item in enumerate(estado["items"]):
        if item["withdrawalId"] == withdrawal_id:
            nuevo = {**item, **cambios, "updatedAt": s.ahora()}
            estado["items"][i] = nuevo
            if estado.get("ultimo", {}).get("withdrawalId") == withdrawal_id:
                estado["ultimo"] = nuevo
            if proxy.ws.conexion_de("withdrawals") is not None:
                publico = {k: v for k, v in nuevo.items() if not k.startswith("_")}
                proxy.ws.inyectar(s.evento_withdrawal(publico, proxy.ws.siguiente_secuencia("withdrawals")),
                                  "withdrawals")
            return nuevo
    raise AssertionError(f"retiro {withdrawal_id} no está en el estado sintético")


def backend_depositos(proxy, estado: dict):
    """GET /deposits sirve `estado["respuesta"]`: lista de items (200) o dict de error con
    `estado["status"]`."""

    def lista(p):
        if p.metodo != "GET":
            return None
        respuesta = estado["respuesta"]
        if isinstance(respuesta, list):
            return 200, s.pagina(list(respuesta))
        return estado.get("status", 409), respuesta

    proxy.regla("GET", r"deposits", lista)


def esperar_condicion(condicion, timeout: float = 15.0, mensaje: str = "condición no alcanzada"):
    limite = time.monotonic() + timeout
    while not condicion():
        if time.monotonic() > limite:
            raise AssertionError(f"{mensaje} ({timeout:.0f} s)")
        time.sleep(0.25)


def client_ids(proxy, ruta: str, campo: str) -> list:
    return [(p.cuerpo or {}).get(campo) for p in proxy.los("POST", ruta)]


# --- acciones de UI (Maestro tipea; los controles los elige el harness por semántica) ---


def escribir(campo_regex: str, texto: str) -> None:
    """Enfoca el campo (`dispositivo.tocar_input`) y lo escribe con Maestro."""
    d.tocar_input(campo_regex)
    d.cursor_al_final()
    maestro.correr("escribir", TEXTO=texto)
    d.ocultar_teclado()


def enviar_orden(*, tipo: str, precio: str, cantidad: str, lado: str = "Comprar") -> None:
    """Lado, tipo, precio (sólo si la vista lo muestra: en MARKET el campo está ausente),
    cantidad, revisar/continuar y confirmar."""
    d.tocar_texto(lado)
    d.tocar_texto(f"{tipo}")
    if precio and d.visible(r"^Precio.*", completo=False):
        escribir(r"Precio.*|.*price.*", precio)
    escribir(r"Cantidad.*|.*quantity.*", cantidad)
    d.tocar_texto(r"Revisar.*|Continuar|Enviar.*|Colocar.*")
    d.esperar_texto(r"Confirmar.*", timeout=15)
    d.tocar_texto(r"Confirmar.*")


def reintentar_orden() -> None:
    """Reintenta el mismo envío desde el formulario, sin editar campos."""
    d.tocar_texto(r"Reintentar.*")


def cancelar_orden() -> None:
    """Botón "Cancelar" de la orden listada y su confirmación."""
    d.tocar_texto(r"Cancelar")
    d.esperar_texto(r"sí, cancelar|cancelar orden|confirmar", timeout=10)
    d.tocar_texto(r"(sí, cancelar|cancelar orden|confirmar.*)")


def completar_retiro(*, direccion: str, monto: str) -> None:
    """Destino, monto y botón "Retirar" (abre la confirmación)."""
    escribir(r"0x…|direcci[oó]n.*|.*address.*", direccion)
    escribir(r"0\.0|Monto.*|.*amount.*", monto)
    d.tocar_texto(r"Retirar")


def confirmar_retiro(timeout: float = 15, obligatoria: bool = True) -> bool:
    """Confirma el retiro cuando aparece la confirmación. Con `obligatoria`, que no
    aparezca es una falla (con la pantalla en el mensaje); si no, devuelve False (el
    cliente bloqueó antes de enviar)."""
    try:
        d.esperar_texto(r"Confirmar.*", timeout=timeout)
    except AssertionError:
        if obligatoria:
            raise
        return False
    d.tocar_texto(r"Confirmar.*")
    return True
