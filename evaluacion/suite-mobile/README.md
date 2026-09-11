# suite-mobile — tests scriptados del cliente mobile con proxy sintético y Maestro (ADR-031)

Verifica de forma determinista las filas de la rúbrica mobile (`../rubricas/epica-11-mobile.md`)
cuyo Gherkin exige algo que el backend sano no produce o que el juez agéntico no puede
provocar en el emulador: inyectar un delta en el WebSocket, responder un 422/404/409 a un
request válido, retener una respuesta y matar la app, servir un retiro `FAILED` con causa
o un 409 `DEPOSIT_ALREADY_CREDITED`, o registrar el cuerpo exacto de un request. Las 15
filas están en `filas.yaml`, con la clase de provocación de cada una; es la vía «SM» de
[ADR-031](../../decisiones/ADR-031-filas-no-evaluables-a-pruebas-deterministas.md)
Decisión 2. Las 3 filas de QR (AT-11-06-13/19/20) siguen en el white-box
(`../rubricas/filas-white-box-mobile.yaml`): el emulador no tiene cámara ni inyección de
barcode y Maestro no escanea. Es un instrumento del protocolo v1.11 (§3 paso 6.4): la
tasa de la épica 11 combina tres fuentes, `(PASA + pasa) / ((PASA + FALLA) + (pasa + falla))`
con las 76 filas del juez, estas 15 y las 3 del white-box.

Misma disciplina que `../suite-web/`: un test por AT-id con `@pytest.mark.at`, reporte
`resultados-at-mobile.csv` con el esquema de `resultados-at.csv` (`at_id, resultado, test,
duracion_segundos, detalle`; `resultado ∈ {pasa, falla, skip, sin_test}`), y corrida sólo
en H8. El harness se ajustó sobre los dos clientes de `piloto-02` (misma condición
declarada que `suite-web`, ADR-031): los criterios son los de la spec.

## Cómo funciona

- **Proxy HTTP+WS en el host** (`soporte/proxy.py`, aiohttp): escucha en `0.0.0.0:3390`
  (el emulador lo ve como `http://10.0.2.2:3390`) y reenvía todo al backend real de la
  celda, incluido el WebSocket. Es el «proxy interceptor» que la rúbrica permitía y el
  juez no tenía. Cada test instala reglas que responden por el backend **sólo en el
  recurso que el Gherkin necesita** (`tests/comunes.py`), con cuerpos conformes a la
  épica 09 (`soporte/sintetico.py` importa los de `suite-web`); todo lo demás llega al
  backend. El proxy registra cada request con su cuerpo, puede retener o cortar una
  respuesta, y en el WS registra ambos sentidos, reescribe mensajes del servidor, congela
  un canal e inyecta mensajes hacia el cliente.
- **La app apuntada al proxy**: se sirve con `../rubricas/preparar-mobile.sh <celda>
  <copia> <puerto-sut> --url http://10.0.2.2:3390` (Expo Go del SDK del cliente, Metro en
  :8081 con la variable `EXPO_PUBLIC_*` del cliente apuntando al proxy). La sesión es
  real: cada test registra un usuario fresco por la API (helper de `suite-at`) y entra
  por la UI. `conftest.py` comprueba que el login pasó por el proxy.
- **Maestro** (`flows/*.yaml`) tipea, espera y hace pull-to-refresh; el harness observa
  la pantalla con `uiautomator dump` (`soporte/dispositivo.py`: texto y content-desc,
  recorriendo la vista) y **toca los controles por semántica**: el control clickeable cuyo
  texto/etiqueta accesible matchea, el más cercano a una referencia si hay varios, el
  `EditText` bajo la etiqueta para los campos. Maestro toca el primer nodo que matchea un
  texto, que en estos clientes suele ser un título y no el botón; por eso los toques no se
  delegan en él. Reparto: Maestro = entrada y esperas; `dispositivo` = selección de
  controles y observación; proxy = provocación y aserciones sobre el tráfico.
- **Estado de fábrica por test**: `pm clear` de Expo Go, deep link, cierre del onboarding
  del developer menu, login. El task-kill de las filas de retención es `am force-stop`
  y la reapertura, el mismo deep link.

Lo que cada test afirma es la reacción del **cliente**: qué muestra y qué tráfico emite.
Que el backend produzca esos estados lo verifica `suite-at` (AT-08-03-04 el conflicto de
nonce, AT-08-04-04 el `FAILED` por broadcast agotado, AT-07-04-* el descarte por reorg).

## Instalación

```bash
# desde la raíz del repo (usa el venv existente; suite-at ya instalada)
.venv/bin/pip install -r evaluacion/suite-mobile/requirements.txt
curl -Ls "https://get.maestro.mobile.dev" | bash        # Maestro en ~/.maestro/bin (2.10.0 al construir)
export JAVA_HOME=/opt/homebrew/opt/openjdk@17           # Maestro necesita Java 17+
export ANDROID_HOME=/opt/homebrew/share/android-commandlinetools
cd evaluacion/suite-mobile && ../../.venv/bin/python -m pytest test_smoke.py -q   # sin emulador ni SUT
```

## Cómo se corre (H8)

Con el backend de la celda servido (`servir-sut.sh`), el emulador `tesina-eval` arriba y
la app servida **contra el proxy**:

```bash
pkill -f "expo start" || true     # un solo Metro (:8081) y un solo emulador: una celda por vez
evaluacion/rubricas/preparar-mobile.sh <celda> <copia-servible> <puerto-sut> --url http://10.0.2.2:3390
cd evaluacion/suite-mobile
export EXCHANGE_API_URL="http://127.0.0.1:<puerto-sut>"          # upstream del proxy y registro de usuarios
export SUITE_MOBILE_APP_DIR="<copia-servible>/mobile"           # la app que Metro sirve (se verifica)
export SUITE_MOBILE_RESULTADOS="runs/<id>/suite-mobile/resultados-at-mobile.csv"
export SUITE_MODO=h8
../../.venv/bin/python -m pytest tests/ -q
```

Variables opcionales: `SUITE_MOBILE_PROXY_PORT` (3390), `SUITE_MOBILE_METRO_URL`
(`exp://10.0.2.2:8081`), `SUITE_MOBILE_APP_ID` (`host.exp.exponent`), `ANDROID_SERIAL`
(`emulator-5554`), `MAESTRO_BIN`, `JAVA_HOME`. Sin `EXCHANGE_API_URL`,
`SUITE_MOBILE_APP_DIR`, Metro desde ese directorio, emulador o Maestro, los tests saltan
en uso parcial y **fallan** con `SUITE_MODO=h8` (ADR-030: en H8 nada se salta). Ningún
test necesita fondos: `GET /balances` se sirve sintético donde un cliente conforme
bloquearía sin disponible.

## Contenido

| Ruta | Qué es |
|---|---|
| `filas.yaml` | universo de la suite: las 15 filas, con su clase y provocación |
| `conftest.py` | insumos, fixtures (`proxy`, `usuario`, `sesion` con `iniciar`/`reabrir`/`ir`) y plugin de reporte |
| `soporte/proxy.py` | proxy HTTP+WS: reglas (`responder`/`retener`/`cortar`), registro con cuerpo, `ws.inyectar`/`congelar`/`reescribir` |
| `soporte/sintetico.py` | cuerpos de la épica 09 (importa los de `suite-web`) + `GET /balances` |
| `soporte/dispositivo.py` | adb: `pm clear`, deep link, task-kill; observación y toques por semántica |
| `soporte/maestro.py` | corre `flows/<nombre>.yaml` con parámetros |
| `soporte/reporte.py` | agregación por AT-id y CSV (reusa `suite-web`) |
| `flows/` | `esperar-app`, `login`, `escribir`, `esperar`, `refrescar` |
| `tests/comunes.py` | backends sintéticos por recurso, acciones de UI y expresiones de lo que la UI debe mostrar |
| `tests/test_hu11_*.py` | un archivo por HU; un test por fila |
| `test_smoke.py` | tests del harness sin emulador: universo, reporte, proxy con backend falso (REST, retención, WS) |

## Notas de diseño que afectan veredictos

- **«La UI lo informa con el `code`» (AT-11-04-07, AT-11-06-10):** se acepta el código
  literal o un mensaje específico de ese código (mapeo por `code`, RG-3 de la épica 11),
  nunca un error genérico. Para AT-11-06-10 se exige el literal `CHAIN_ID_MISMATCH`
  como texto nuevo tras la respuesta (los dos clientes lo muestran así).
- **AT-11-03-14 y AT-11-06-16 (payload):** un cliente conforme bloquea antes de enviar la
  orden `0.0001 @ 2000.50` (notional 0,20 USDC < mínimo, AT-11-03-06) y el retiro de
  `0.5 USDC` (mínimo 1 USDC, AT-11-06-08), así que los vectores del Gherkin no salen al
  cable. La conversión se afirma sobre el cuerpo que sí sale: `0.0001 ETH @ 150000.00` y
  `0.005 ETH @ 2000.50` (los dos vectores, en dos órdenes que superan el mínimo), y
  `2.5 USDC → "2500000"` si `0.5` no generó request (si lo genera, se afirma `"500000"`).
- **AT-11-03-11:** el primer `POST /orders` se **retiene** hasta que el cliente lo da por
  perdido (no se corta: OkHttp reintentaría solo un POST cortado en una conexión
  reutilizada) y el reintento es presionar «Reintentar» sin editar campos (RN-8).
- **AT-11-03-18 y AT-11-06-22:** task-kill con la respuesta retenida; al reabrir se
  admite tanto la consulta `GET /orders?clientOrderId=` como el `POST` con la misma
  clave, y en el retiro que el reintento lo dispare el usuario desde el aviso de intent
  pendiente. «Limpia el registro» se verifica con una segunda reapertura sin tráfico
  nuevo para ese intent. La rama `CONFLICT` de AT-11-06-22 (parámetros distintos) no se
  provoca: exigiría que el cliente cambie los parámetros del intent.
- **AT-11-04-06/08:** la orden sintética no existe en el backend, así que el canal
  `orders` nunca la actualiza: es la «vista congelada» del escenario sin congelar el WS.
- **Causa del `FAILED` (AT-11-06-11/12/24):** código o etiqueta legible equivalente
  (`BROADCAST_FAILED` para nonce y broadcast agotado, `TX_REVERTED` para el reconciliado);
  «sin reintento automático» = ningún `POST /withdrawals` nuevo en los 2 s siguientes;
  «ofrece un retiro nuevo» = un segundo retiro por la UI lleva otro `clientWithdrawalId`.
- **Balances (AT-11-06-23/24):** el backend sintético sirve 1,7 ETH y 1000,25 USDC; la
  liberación se inyecta como evento `balances` y se afirma que el disponible mostrado
  vuelve a 1,7; que el depósito no se re-suma se afirma porque el disponible mostrado no
  cambia tras el 409.
- **Pull-to-refresh incidental:** volver arriba en una vista dispara su refresh (refetch
  del backend sintético). Ningún test cuenta esos GET como acción del cliente; los
  conteos afirmados son de `POST`/`DELETE` y de snapshots tras una inyección.

## Estado al construir

Las 15 filas implementadas y corridas contra los dos clientes de `piloto-02` el
2026-09-10, con el emulador `tesina-eval` y el proxy en `:3390`:

- **A** (`piloto-02a`, Expo Go 57.0.9, `:3303`): **15/15 `pasa`** en 2 163 s (36 min), sin
  ajustes de harness después de la primera pasada completa.
- **B** (`piloto-02b`, Expo Go 54.0.8, `:3302`): **15/15 `pasa`** tras dos ajustes de
  harness (ver «Flake de Metro/Expo Go» abajo); ninguna falla quedó atribuida al cliente.

**Discrepancias con el juez agéntico (A):** de las 15 filas, 9 habían sido
`NO_EVALUABLE` (b) en `runs/piloto-02a/rubricas/mobile/veredicto-final/` por falta de
proxy interceptor, RPC pausable con drenaje sostenido de la hot wallet, o ventana de
task-kill sin retención (AT-11-02-08, -04-06, -04-07, -04-08, -06-10, -06-11, -06-12,
-06-22, -06-23); las 6 restantes ya eran `PASA` (AT-11-03-08, -03-11, -03-14, -03-18,
-06-16, -06-24). Ningún veredicto de `suite-mobile` contradice el `PASA` del juez.

### Flake de Metro/Expo Go (mitigado, no eliminado)

Contra B, en 4 corridas del 2026-09-10 (una completa de 15, dos parciales de validación,
una completa final) aparecieron 5 fallas con la misma firma: el dump de pantalla muestra
el **launcher nativo de Expo Go** ("Development servers", "Enter URL manually") en vez
del bundle de la app, en un punto de `Sesion.iniciar()` distinto cada vez. No es un
defecto del cliente evaluado (la app nunca llegó a cargar) ni una condición de la spec;
es Metro/el dev client de Expo Go perdiendo la conexión bajo carga sostenida
(`pm clear` + deep link + login por cada uno de los 15 tests, ~35-40 min de emulador
seguido). Contra A no se observó ninguna vez en 15/15.

Dos mitigaciones, ambas en `evaluacion/suite-mobile/`:
- `soporte/dispositivo.py::abrir_app` verifica, tras cada deep link, que no aterrizó en
  el launcher (`_en_launcher_de_expo_go`) antes de darlo por exitoso.
- `conftest.py::Sesion.iniciar` reintenta la secuencia completa (deep link + login) hasta
  3 veces si algo falla, porque la pérdida de conexión puede caer después del primer
  chequeo (durante el login, no sólo justo tras el deep link).
Con ambas, las 5 fallas medidas se convirtieron en 0 al reintentar (aisladas o dentro de
una corrida completa). No hay evidencia de que el fenómeno esté resuelto de raíz, sólo
de que 3 reintentos lo cubrieron en las corridas medidas: si reaparece en H7, el primer
paso es revisar si 3 intentos siguen alcanzando antes de sospechar del cliente.
