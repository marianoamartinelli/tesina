# HELPERS.md — guía para escribir los tests por épica

Documentación de la API de helpers de la suite AT, dirigida a quienes escriban
`tests/test_epNN_*.py` (épicas 01–09). Leer primero el `README.md` de este
directorio (qué es la suite, cómo se corre) y tener a mano la spec
(`spec/00-fundaciones/` prevalece sobre todo lo demás).

## Principios no negociables

1. **Black-box estricto.** Un test sólo puede observar el SUT por el contrato de
   la épica 09 (REST + WebSocket) y el estado on-chain del anvil local. Nada de
   leer su base de datos, archivos o logs.
2. **El AT-id es la unidad de reporte.** Todo test declara qué ATs verifica con
   `@pytest.mark.at(...)`. Un test sin marker no aporta al reporte.
3. **Montos = strings de entero.** En requests se envían strings (`"2000500000"`);
   en responses se validan con `es_monto_valido`/`assert_monto` y se opera con
   `int` de Python (precisión arbitraria). **Prohibido `float`** para montos.
4. **Usuarios frescos por test.** Cada test crea sus usuarios (`usuario`,
   `usuario_b`, `crear_usuario`): aísla estado y evita el rate limit por cuenta
   (60 req/min por cuenta y endpoint, HU-09-02 RN-12).
5. **El "Dado" lo construye el test.** No asumir estado previo del SUT (la suite
   debe poder correr sobre una instancia limpia, en cualquier orden de tests). Si el
   Dado exige un orderbook vacío o sin niveles cruzables, se pide con los
   `requerir_*` de `comunes_ep03`/`comunes_ep04` (`helpers.libro`): cancelan el
   residuo de otros tests por el contrato y, si el SUT no permite dejar el libro así,
   el test **falla**.
6. **Nada se salta en una corrida H8.** Lo que no se pudo verificar es `falla`
   (ADR-030): ni `pytest.skip` ni `skipif` en `tests/`. Un insumo del evaluador
   ausente se declara con `helpers.modo.no_verificable(motivo)` (salta fuera de H8,
   falla dentro); un veredicto no concluyente es `pytest.fail(motivo)` con el motivo
   explícito. Desde `spec-v1.3` (ADR-030 D5) la spec no deja casos condicionales.

## Convenciones de naming y estructura

- Archivo: `tests/test_epNN_<tema>.py` (p. ej. `test_ep03_matching.py`,
  `test_ep09_contrato.py`). Un archivo por épica; si crece, dividir por tema:
  `test_ep04_alta_de_orden.py`, `test_ep04_cancelacion.py`.
- Función: `test_<resumen_del_escenario>` en español, sin el AT-id en el nombre
  (el AT-id va en el marker).
- Docstring: primera línea `HU-EE-SS Escenario N: <título>.` y el Gherkin de la
  spec mapeado como comentarios `# Dado / # Cuando / # Entonces / # Y` en el
  cuerpo (ver ejemplo completo abajo y `tests/test_ep09_contrato.py`).
- Preferir **un test por AT**. Un test puede declarar varios ATs sólo si un
  mismo flujo los verifica de punta a punta (todos fallan/pasan juntos).
- **Traslado de valores de escenario a bandas propias.** Cuando el aislamiento
  de estado global lo exige (p. ej. el orderbook compartido de la épica 03,
  `tests/comunes_ep03.py`), un test puede trasladar los valores literales del
  escenario a una banda de precios propia — **sólo si ninguna aserción del AT
  depende del valor literal** (bordes de floor/ceil, tick/lot/notional exactos).
  Si alguna aserción depende del literal, el test conserva los valores de la
  spec (así lo hace `test_ep03_market.py` con el presupuesto de floor exacto
  `2_499_924_950`). El docstring del test debe **declarar el mapeo**: "valores
  del escenario (X) trasladados a la banda Y por aislamiento del libro
  compartido; propiedad invariante al traslado".

## Configuración (env vars)

| Env var                        | Default | Uso                                          |
|--------------------------------|---------|----------------------------------------------|
| `SUITE_MODO`                   | —       | `h8` en una corrida oficial (`correr-suite.sh` lo fija): las variables de abajo son obligatorias, un insumo que no responde hace fallar el test y un `skip` en el reporte invalida la corrida (`helpers/modo.py`) |
| `EXCHANGE_API_URL`             | —       | URL raíz del SUT sin `/api/v1` (obligatoria para correr contra un SUT; sin ella los tests saltan fuera de H8) |
| `EXCHANGE_WS_URL`              | —       | URL del WebSocket (`ws://host/api/v1/ws`, RG-API-11) |
| `EVAL_RPC_URL`                 | `http://127.0.0.1:8545` | nodo anvil del entorno       |
| `EVAL_USDC_ADDRESS`            | —       | dirección del USDC-mock (la imprime `entorno/desplegar-usdc.py`) |
| `SUITE_HTTP_TIMEOUT_SEGUNDOS`  | `10`    | timeout por request HTTP                     |
| `SUITE_WS_TIMEOUT_SEGUNDOS`    | `10`    | timeout por recepción WS                     |
| `SUITE_POLL_TIMEOUT_SEGUNDOS`  | `30`    | timeout default de `esperar_hasta`           |
| `SUITE_POLL_INTERVALO_SEGUNDOS`| `0.5`   | intervalo default de `esperar_hasta`         |
| `SUITE_RESULTADOS_AT`          | `./resultados-at.csv` | destino del reporte por AT     |
| `SUITE_CMD_REINICIO_SUT`       | —       | comando de shell que **termina abruptamente** el proceso del SUT (equivalente `kill -9`, HU-03-07 RN-1), preserva su persistencia y lo vuelve a levantar; la suite espera la readiness por polling de `/market/ticker` (timeouts 90–120 s ya codificados en los helpers). Sin ella, los 21 ATs de persistencia saltan fuera de H8 y fallan dentro (ver §"Reinicio del SUT") |

## Fixtures (conftest.py)

| Fixture     | Scope    | Qué da                                                            |
|-------------|----------|-------------------------------------------------------------------|
| `api`       | session  | `ClienteApi` **sin token** (endpoints públicos, registro/login). Sin `EXCHANGE_API_URL`: salta (falla en H8). |
| `usuario`   | function | `Usuario` fresco: registrado + logueado. `usuario.api` es un `ClienteApi` autenticado; además `usuario.email`, `usuario.password`, `usuario.account_id`, `usuario.token`. |
| `usuario_b` | function | segundo `Usuario` fresco (aislamiento entre cuentas, contrapartes de fills). |
| `ws`        | function | `ConexionWs` nueva (se cierra sola al terminar el test). Sin `EXCHANGE_WS_URL`: salta (falla en H8). |
| `rpc`       | session  | `ClienteRpc` contra el anvil (chainId 11155111). Si el nodo no responde: salta (falla en H8). |

## `helpers.api` — cliente REST

```python
class ClienteApi:
    def __init__(self, base_url: str | None = None, token: str | None = None)
    def con_token(self, token: str) -> ClienteApi     # variante autenticada
    def sin_token(self) -> ClienteApi                 # variante sin Authorization
    def get(self, ruta, params=None, headers=None) -> httpx.Response
    def post(self, ruta, json=None, content=None, headers=None) -> httpx.Response
    def delete(self, ruta, headers=None) -> httpx.Response
    def request(self, metodo, ruta, **kwargs) -> httpx.Response  # PUT/PATCH/etc.
```

- Las rutas son **relativas a `/api/v1`**: `api.get("/balances")`, nunca
  `api.get("/api/v1/balances")`.
- El mapa de endpoints de HU-09-01 (spec-v1.1, ADR-006 D1/D5/D6) incluye también
  `POST /auth/logout`, `GET /movements` (RN-22) y
  `POST /withdrawals/{withdrawalId}/cancel` (RN-21): se invocan directo con
  `api.post(...)`/`api.get(...)` (para la cancelación de retiros hay helper
  `cancelar_retiro` en `tests/comunes_ep08.py`).
- **No lanza** en 4xx/5xx: el test asserta status y envelope explícitamente.
- `post(..., content=b"crudo")` manda un cuerpo no-JSON con
  `Content-Type: application/json` (para `VALIDATION_ERROR` de esquema).

## `helpers.cuentas` — usuarios de prueba

```python
PASSWORD_DEFECTO: str                                  # cumple HU-01-01 RN-3 (8..128)
def email_unico(prefijo="at") -> str                   # xxx@example.com único
def registrar(api, email=None, password=PASSWORD_DEFECTO) -> dict   # cuerpo del 201
def login(api, email, password=PASSWORD_DEFECTO) -> str             # token
def crear_usuario(api, prefijo="at", password=PASSWORD_DEFECTO) -> Usuario
```

`registrar`/`login` **asumen el camino feliz** (assertan 201/200): son para
construir el "Dado". Los tests de error de registro/login llaman a la API
directamente (`api.post("/auth/register", json=...)`).

Todo `login` exitoso queda en un registro de sesiones (`sesiones_iniciadas()`:
email, password, token, en orden de creación; `Sesion.relogin()` renueva el token).
Lo consume `helpers.libro` para cancelar, con la sesión de su dueño, una orden que
otro test dejó en el orderbook.

## `helpers.libro` — el orderbook en el estado del "Dado"

```python
def libro(api, depth=200) -> dict                 # GET /market/orderbook, reintenta 429
def asegurar_lado_vacio(api, lado) -> None        # lado ∈ {"bids", "asks"}
def asegurar_libro_vacio(api) -> dict
def asegurar_sin_asks_hasta(api, price_min) -> None   # ningún ask ≤ price_min
def asegurar_sin_bids_desde(api, price_min) -> None   # ningún bid ≥ price_min
def asegurar(api, lado, conflicto, descripcion) -> None  # condición arbitraria
```

Los `requerir_*` de `comunes_ep03` y `comunes_ep04` son alias de estas funciones.
Ante un residuo, recorren las sesiones de la suite de la más reciente a la más
antigua, listan sus órdenes abiertas (`GET /orders?status=OPEN|PARTIALLY_FILLED`) y
cancelan las del lado y precio en conflicto (`DELETE /orders/{id}`), re-logueando si
el token venció; cortan apenas el libro queda como se pidió. Si el residuo persiste,
`pytest.fail` con el diagnóstico (cuántas sesiones se barrieron, qué respondió cada
`DELETE` que no dio 200): es una no conformidad del SUT. El mismo residuo no se vuelve
a barrer en la corrida: los tests siguientes fallan de inmediato con el mismo motivo.

## `helpers.modo` — uso parcial vs corrida H8

```python
VAR_MODO = "SUITE_MODO"; VARIABLES_H8: tuple[str, ...]
def es_modo_h8() -> bool
def variables_h8_faltantes(entorno=os.environ) -> list[str]
def no_verificable(motivo) -> NoReturn   # skip fuera de H8; pytest.fail dentro
```

`no_verificable` es la única vía admitida para «no hay con qué verificar» (SUT,
WebSocket, nodo RPC, comando de reinicio, USDC-mock). En H8 `conftest.py` ya exige las
variables antes de colectar, así que llegar ahí significa un insumo configurado que no
responde: falla, y la corrida se declara inválida si queda algún `skip`.

## `helpers.montos` — dinero en unidad mínima

```python
# constantes del dominio (00-fundaciones)
WEI_POR_ETH = 10**18; USDCMIN_POR_USDC = 10**6
TICK_SIZE = 10_000; LOT_SIZE = 10**14; MIN_NOTIONAL = 10_000_000
FEE_BPS_MAKER = 10; FEE_BPS_TAKER = 20; FEE_DENOMINADOR = 10_000
CHAIN_ID = 11155111; CONFIRMACIONES_REQUERIDAS = 12; SIMBOLO = "ETH-USDC"

def es_monto_valido(valor) -> bool          # string y matchea ^(0|[1-9][0-9]*)$
def assert_monto(valor, campo="monto") -> int  # valida y devuelve int
def a_int(valor) -> int                     # alias de assert_monto
def a_str(valor: int) -> str                # int → string para requests
def eth_a_wei(n) / usdc_a_usdcmin(n) / precio_usdc_a_pricemin(n) -> int
def quote_min(q_wei, price_min) -> int      # floor(q_wei × price_min / 10^18)
def fee(monto_recibido, fee_bps) -> int     # ceil(monto × bps / 10000)
def fee_maker(monto) / fee_taker(monto) -> int
def es_multiplo_de_tick(price_min) / es_multiplo_de_lot(q_wei) -> bool
```

`quote_min` y `fee` son las **fórmulas de referencia de la spec**: usarlas para
computar el valor esperado exacto de un fill/fee y comparar con igualdad estricta
(nunca con tolerancia).

## `helpers.errores` — envelope y catálogo

```python
CATALOGO_CODES: dict[str, int]   # code → status HTTP (33 códigos de la spec)
def validar_envelope(cuerpo: dict) -> dict            # devuelve cuerpo["error"]
def assert_error(respuesta, code, status=None) -> dict     # HTTP
def assert_error_ws(mensaje: dict, code) -> dict           # WebSocket
def assert_montos_en_details(details, *campos) -> None
```

`assert_error` valida (1) envelope `{error:{code,message,details?}}`, (2) status
HTTP (el del catálogo salvo override), (3) `code` exacto — y devuelve el objeto
`error` para asserts sobre `details`. También rechaza typos: un `code` que no
está en el catálogo hace fallar **el test**, no el SUT.

## `helpers.eip55` — direcciones Ethereum

```python
def a_checksum(direccion) -> str            # aplica EIP-55 (referencia)
def es_direccion_valida(direccion) -> bool  # 0x + 40 hex + checksum correcto
def assert_direccion(direccion, campo="address") -> str
def romper_checksum(direccion) -> str       # variante con checksum inválido
RE_TXHASH                                    # ^0x[0-9a-fA-F]{64}$
```

## `helpers.espera` — polling con timeout

```python
def esperar_hasta(condicion, timeout=None, intervalo=None,
                  mensaje="la condición no se cumplió")
```

Re-evalúa `condicion()` hasta valor truthy (lo devuelve) o `TimeoutError`. Los
`AssertionError` dentro de la condición se tratan como "todavía no" (permite
condiciones que reusan helpers con asserts). Usarlo para todo lo asíncrono:
acreditación de depósitos, transiciones de retiros, convergencia REST/WS.

## `helpers.ws` — cliente WebSocket

```python
class ConexionWs:
    def enviar(self, mensaje: dict) -> None
    def recibir(self, timeout=None) -> dict
    def recibir_hasta(self, predicado, timeout=None, descartar_ping=True) -> dict
    def no_debe_llegar(self, predicado, ventana=2.0) -> None
    def autenticar(self, token) -> dict          # {"type":"auth",...} (HU-09-04 RN-1)
    def suscribir(self, canal, symbol="ETH-USDC", depth=None) -> dict
    def desuscribir(self, canal, symbol="ETH-USDC") -> dict
    def cerrar(self) -> None                     # o usar `with ConexionWs() as ws:`
```

- Para canales **privados** (`orders`/`balances`/`withdrawals`): primero
  `ws.autenticar(usuario.token)`, después `ws.suscribir("orders", symbol=None)`.
- `recibir_hasta` responde `pong` a los `ping` del heartbeat automáticamente
  (desactivable con `descartar_ping=False` para testear el heartbeat mismo).
- Verificación de secuencia: acumular mensajes y assertar `sequence` contigua
  **dentro del mismo canal** (RG-API-7; nunca comparar entre canales).

## `helpers.onchain` — control del mundo on-chain (anvil)

```python
class ClienteRpc:
    def __init__(self, url=None, usdc=None)      # defaults: EVAL_RPC_URL / EVAL_USDC_ADDRESS
    def disponible(self) -> bool                 # nodo responde y chainId == 11155111
    def chain_id(self) / numero_de_bloque(self) -> int
    def balance_eth(self, direccion) -> int      # wei
    def balance_usdc(self, direccion, contrato=None) -> int  # USDC-min
    def transaccion(self, tx_hash) / receipt(self, tx_hash) -> dict | None
    def nonce(self, direccion) -> int
    def minar_bloques(self, cantidad=1) -> None  # confirmaciones a demanda
    def enviar_eth(self, hacia, valor_wei, desde=CUENTA_TESORERIA) -> str
    def mint_usdc(self, hacia, monto_usdcmin, contrato=None) -> str
    def transferir_usdc(self, hacia, monto_usdcmin, desde=..., contrato=None) -> str
    def esperar_receipt(self, tx_hash) -> dict
    # helpers de escenario:
    def depositar_eth(self, direccion_deposito, valor_wei, confirmar=True) -> str
    def depositar_usdc(self, direccion_deposito, monto_usdcmin, confirmar=True) -> str
```

- `depositar_*(direccion, monto)` transfiere hacia la dirección de depósito del
  usuario y mina 12 bloques (`confirmar=True`): al volver, el depósito es
  acreditable; la acreditación del SUT puede demorar su ciclo de polling ⇒
  combinar con `esperar_hasta`.
- Con `confirmar=False` queda `PENDIENTE` (< 12 confirmaciones): para tests de
  `DEPOSIT_NOT_CONFIRMED`, estados intermedios y `confirmations` crecientes.
- Para retiros: inspeccionar la transacción que el SUT broadcastea
  (`transaccion(txHash)`) y assertar `chainId`, `nonce`, `gasPrice == 20 gwei`,
  `gas` (INV-6, épica 08). El `txHash` sale de `GET /withdrawals/{id}` o del
  evento WS `withdrawal`.

## El patrón completo: fondear una cuenta interna

Casi toda la épica 03/04/05 necesita usuarios **con balance interno**. El único
camino black-box es el flujo real de depósito (épicas 06+07):

```python
from helpers.espera import esperar_hasta
from helpers.montos import a_int, usdc_a_usdcmin

def fondear_usdc(usuario, rpc, monto_usdcmin: int) -> None:
    """Deposita USDC hasta verlo acreditado en el balance interno."""
    direccion = usuario.api.get("/deposit-address", params={"asset": "USDC"}).json()["address"]
    rpc.depositar_usdc(direccion, monto_usdcmin)          # transfer + 12 bloques
    esperar_hasta(
        lambda: a_int(_balance(usuario, "USDC")["available"]) >= monto_usdcmin,
        mensaje="el depósito USDC no se acreditó",
    )

def _balance(usuario, asset: str) -> dict:
    balances = usuario.api.get("/balances").json()
    return next(b for b in balances if b["asset"] == asset)
```

(Si varios tests de una épica lo repiten, subirlo a un módulo compartido
`tests/comunes_epNN.py` — no duplicarlo por archivo.)

## Reporte por AT-id

- Marker: `@pytest.mark.at("AT-03-02-01")` o
  `@pytest.mark.at("AT-04-01-02", "AT-04-01-03")` (varios ATs si el flujo los
  verifica juntos).
- En la **colección** se valida cada AT-id contra `catalogo-at.csv`: formato,
  existencia, tipo `backend`, y que no esté declarado en
  `no-automatizables.yaml`. Un marker inválido aborta la corrida con el detalle.
- Al final de la corrida se escribe `resultados-at.csv` (una fila por AT backend)
  y el resumen sale por terminal. Agregación por AT: algún test falló ⇒ `falla`;
  si no, alguno pasó ⇒ `pasa`; si no ⇒ `skip`. Con `SUITE_MODO=h8`, un `skip` o un
  `sin_test` en el reporte declara la corrida inválida (mensaje final, exit ≠ 0).

## Declarar un AT no automatizable

Si un AT de 01–09 no es verificable black-box (efecto interno sin superficie
REST/WS/on-chain), se agrega a `no-automatizables.yaml`:

```yaml
- at_id: AT-06-01-02
  motivo: >-
    Known-answer test de la derivación BIP-39: requiere invocar la función
    interna con inputs elegidos; el contrato HTTP/WS no expone esa operación.
    Se evalúa white-box en H8.
  referencia: spec/06-wallet-hd-y-direcciones/HU-06-01-generacion-y-custodia-del-seed.md
```

Reglas: motivo concreto (qué lo hace inobservable **y** por qué vía se evalúa),
nunca "es difícil"; un AT declarado no puede tener tests (el plugin lo rechaza).

**Criterio de la partición (ADR-011).** Un AT se declara no automatizable si y
sólo si (a) su **"Cuando"** no tiene disparador black-box, o (b) alguna
afirmación de su **"Entonces"** carece de superficie REST/WS/on-chain. Como un
AT se reporta entero, alcanza con que una de sus afirmaciones sea inobservable
para que todo el AT quede white-box: no se automatiza "la mitad verificable".

**No** cuenta como motivo que el harness no controle el ciclo de vida del SUT:
el reinicio abrupto lo provee el evaluador (`SUITE_CMD_REINICIO_SUT`), así que
los ATs de persistencia (INV-8) son automatizables de forma **condicional**.

## Reinicio del SUT (`tests/comunes_reinicio.py`)

```python
def comando_reinicio() -> str    # el comando, o no_verificable (skip fuera de H8, falla dentro)
def reiniciar_sut(api) -> None   # lo ejecuta y espera readiness (GET /market/ticker)
def relogin(usuario) -> None     # renueva el token tras el reinicio
def sut_responde(api) -> bool
```

Patrón de un test de persistencia:

```python
@pytest.mark.at("AT-04-04-12")
def test_algo_sobrevive_al_reinicio(api, usuario, rpc):
    comando_reinicio()      # precondición ANTES del "Dado" caro (depósitos, retiros)
    ...                     # construir el "Dado" y fotografiar el estado
    reiniciar_sut(api)
    relogin(usuario)
    ...                     # verificar el "Entonces" contra la foto
```

- Llamar `comando_reinicio()` como **primera** línea evita gastar depósitos
  on-chain y minutos de polling para terminar en `skip` (uso parcial) o `falla` (H8).
- La spec no exige que los tokens sobrevivan al reinicio: todo usuario que siga
  operando autenticado necesita `relogin`. Los balances, las órdenes y sus
  prioridades **sí** deben sobrevivir (INV-8, INV-7).
- Las épicas 01 y 03 tienen copias propias del helper (`comunes_ep01`,
  `comunes_ep03`), previas a este módulo; los tests nuevos usan
  `comunes_reinicio`.

## Ejemplo real completo (AT-09-01-11 — creación de retiro, 202)

```python
import pytest

from helpers.eip55 import romper_checksum
from helpers.errores import assert_error
from helpers.espera import esperar_hasta
from helpers.montos import a_int, es_monto_valido

DESTINO_RETIRO = "0x9965507D1a55bcC2695C58ba16FB37d819B0A4dc"  # EIP-55 válido


@pytest.mark.at("AT-09-01-11")
def test_crear_retiro_responde_202_asincrono(usuario, rpc):
    """HU-09-01 Escenario 11: Creación de retiro (asíncrono, 202).

    - Dado un token válido y balance disponible suficiente
    - Cuando POST /api/v1/withdrawals {asset: USDC, amountMinUnit: "25000000", address}
    - Entonces 202 con {withdrawalId, asset, amountMinUnit, address, status: PENDING,
      createdAt, updatedAt}
    - Y una address con checksum EIP-55 inválido produce INVALID_ADDRESS (422)
    - Y un amountMinUnit mayor al disponible produce INSUFFICIENT_FUNDS (422)
    """
    # Dado: balance disponible suficiente (30 USDC vía depósito on-chain real)
    # + ETH disponible para la previsión de fee de red del retiro USDC
    # (HU-08-01 RN-9: un retiro USDC sin ETH disponible para el gas se rechaza
    # con INSUFFICIENT_FUNDS y details.asset = "ETH")
    direccion_usdc = usuario.api.get(
        "/deposit-address", params={"asset": "USDC"}
    ).json()["address"]
    direccion_eth = usuario.api.get(
        "/deposit-address", params={"asset": "ETH"}
    ).json()["address"]
    rpc.depositar_usdc(direccion_usdc, 30_000_000)            # 30 USDC + 12 confirmaciones
    rpc.depositar_eth(direccion_eth, 10_000_000_000_000_000)  # 0.01 ETH (gas del retiro)
    esperar_hasta(
        lambda: any(
            b["asset"] == "USDC" and a_int(b["available"]) >= 30_000_000
            for b in usuario.api.get("/balances").json()
        ),
        mensaje="el depósito USDC no se acreditó al balance interno",
    )
    esperar_hasta(
        lambda: any(
            b["asset"] == "ETH" and a_int(b["available"]) >= 10_000_000_000_000_000
            for b in usuario.api.get("/balances").json()
        ),
        mensaje="el depósito ETH no se acreditó al balance interno",
    )

    # Cuando: retiro de 25 USDC (unidad mínima) a una dirección externa válida
    resp = usuario.api.post(
        "/withdrawals",
        json={"asset": "USDC", "amountMinUnit": "25000000", "address": DESTINO_RETIRO},
    )

    # Entonces: 202 Accepted con el objeto retiro en PENDING
    assert resp.status_code == 202, resp.text
    retiro = resp.json()
    assert retiro["status"] == "PENDING"
    assert retiro["asset"] == "USDC"
    assert retiro["amountMinUnit"] == "25000000"
    assert es_monto_valido(retiro["amountMinUnit"])
    assert retiro["withdrawalId"]
    assert isinstance(retiro["createdAt"], str) and isinstance(retiro["updatedAt"], str)

    # Y: checksum EIP-55 inválido ⇒ INVALID_ADDRESS (422)
    resp = usuario.api.post(
        "/withdrawals",
        json={"asset": "USDC", "amountMinUnit": "1000000",
              "address": romper_checksum(DESTINO_RETIRO)},
    )
    assert_error(resp, "INVALID_ADDRESS")

    # Y: monto mayor al disponible ⇒ INSUFFICIENT_FUNDS (422) con montos string
    resp = usuario.api.post(
        "/withdrawals",
        json={"asset": "USDC", "amountMinUnit": "99000000000", "address": DESTINO_RETIRO},
    )
    err = assert_error(resp, "INSUFFICIENT_FUNDS")
    assert es_monto_valido(err["details"]["available"])
```

## Gotchas frecuentes

- **`sequence`, `confirmations`, `blockNumber`, `logIndex`, `limit`, `depth` son
  enteros JSON**, no strings (convenciones-monetarias §5): assertar
  `isinstance(x, int)`. Sólo los montos van como string.
- **Comparaciones exactas.** Nunca `abs(a - b) < eps`: los enteros de unidad
  mínima se comparan con `==` (y las fórmulas de referencia dan el valor exacto).
- **Precedencia de errores.** Al testear un error específico, dejar válido todo
  lo que lo precede (modelo-de-errores §4): p. ej. para `INSUFFICIENT_FUNDS`
  mandar esquema/enums/tick/lot/notional correctos.
- **Un depósito on-chain tarda**: `depositar_*` deja la cadena lista, pero el
  indexador del SUT corre por polling ⇒ siempre `esperar_hasta` la acreditación
  antes del "Cuando".
- **No compartir `clientOrderId` entre tests**: son únicos por cuenta; con
  usuarios frescos por test no hay colisión.
- **WS privado**: `auth` debe ser el **primer** mensaje (HU-09-04 RN-1); para
  probar aislamiento usar `ws.no_debe_llegar(...)` con ventana corta.
