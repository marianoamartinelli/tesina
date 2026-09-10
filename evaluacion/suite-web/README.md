# suite-web — tests scriptados del cliente web con backend sintético (ADR-031)

Verifica, con Playwright y de forma determinista, las filas de la rúbrica web
(`../rubricas/epica-10-web.md`) cuyo Gherkin exige algo que el backend sano no produce o
que el juez agéntico no puede reproducir con sus herramientas: inyectar un mensaje en el
WebSocket, responder un 422/404/409 a un request válido, cortar una respuesta y observar el
reintento, servir un retiro `FAILED` o un depósito `DESCARTADO`. Las 16 filas están en
`filas.yaml`, con la clase de provocación de cada una; [ADR-031](../../decisiones/ADR-031-filas-no-evaluables-a-pruebas-deterministas.md)
(aceptado) explica por qué salen de la rúbrica agéntica. Es un instrumento del protocolo
v1.10 (§3 paso 6.4): su tasa se combina con la de las 63 filas del juez en la de la
épica 10, `(PASA + pasa) / ((PASA + FALLA) + (pasa + falla))`.

Misma disciplina que `../suite-at/`: se escribe una vez, corre idéntica contra las 4
celdas, un test por AT-id declarado con `@pytest.mark.at`, y reporta `resultados-at-web.csv`
con el esquema de `resultados-at.csv` (`at_id, resultado, test, duracion_segundos, detalle`;
`resultado ∈ {pasa, falla, skip, sin_test}`). Sólo se corre en H8, junto con la suite
black-box: la regla de no-exposición del holdout es la misma.

## Qué es "backend sintético"

El cliente se sirve tal cual (el `dist/` de la celda, `../suite-at/entorno/servir-web.sh`) y
la sesión es real (registro y login contra el backend de la celda). Para cada test,
`page.route` responde por el backend **sólo en el recurso que el Gherkin necesita**
(`tests/comunes.py`), con cuerpos conformes al contrato de la épica 09
(`soporte/sintetico.py`); todo lo demás llega al backend real. `page.route_web_socket`
(`soporte/inyeccion.py`, `ProxyWs`) se sienta entre el cliente y el servidor WS: reenvía
todo, registra ambos sentidos, reescribe mensajes del servidor cuando el test lo pide (el
snapshot sintético del libro) e inyecta mensajes hacia el cliente.

Lo que cada test afirma es la reacción del **cliente**: qué muestra y qué tráfico emite. Que
el backend produzca esos estados lo verifica `suite-at` (p. ej. AT-08-03-04 el conflicto de
nonce, AT-08-04-04 el `FAILED` por broadcast agotado, AT-07-04-* el descarte por reorg).

## Localización de la UI sin selectores por celda

La spec no fija markup. `soporte/ui.py` localiza los controles por semántica accesible
(etiqueta, rol, tipo de input, texto de botón) con patrones en español e inglés, y navega
por los enlaces de la app hasta encontrar la vista que necesita. Si un cliente no expone un
control de forma localizable, el test falla diciendo qué no encontró: nunca da `pasa` por
omisión. Se ajustó sobre los dos clientes de `piloto-02` (misma condición que ADR-024,
ADR-026 y ADR-027: harness tocado después de ver implementaciones descartables; los
criterios son los de la spec).

## Instalación

```bash
# desde la raíz del repo (usa el venv existente; suite-at ya instalada)
.venv/bin/pip install -r evaluacion/suite-web/requirements.txt
.venv/bin/playwright install chromium
cd evaluacion/suite-web && ../../.venv/bin/python -m pytest test_smoke.py -q   # sin SUT
```

## Cómo se corre (H8)

Con el backend de la celda servido (`servir-sut.sh`) y su cliente web servido
(`servir-web.sh`):

```bash
cd evaluacion/suite-web
export WEB_URL="http://127.0.0.1:4303"              # cliente web de la celda
export EXCHANGE_API_URL="http://127.0.0.1:3303"     # backend de la celda (registra los usuarios de prueba)
export SUITE_WEB_RESULTADOS="runs/<id>/suite-web/resultados-at-web.csv"
../../.venv/bin/python -m pytest tests/ -q
```

Sin `WEB_URL`/`EXCHANGE_API_URL` los tests saltan (`skip`) en uso parcial y **fallan** con
`SUITE_MODO=h8` (ADR-030: en H8 nada se salta). Cada test registra un usuario
fresco por la API pública y entra por la UI; no necesita fondos (las cuentas quedan en 0 y
los retiros/órdenes que el Gherkin necesita los sirve el backend sintético). Corrida
completa medida el 2026-09-09: 161 s contra el cliente de `piloto-02a`, 16/16 `pasa`.

## Contenido

| Ruta | Qué es |
|---|---|
| `filas.yaml` | universo de la suite: las 16 filas reclasificadas, con su clase y provocación |
| `conftest.py` | fixtures (`usuario`, `sesion` = página logueada + registro de requests + `ProxyWs`) y plugin de reporte |
| `soporte/ui.py` | localización genérica de login, formulario de orden, formulario de retiro, navegación, observación de texto |
| `soporte/inyeccion.py` | `Registro` de requests, `responder`/`adulterar`/`abortar` y `ProxyWs` |
| `soporte/sintetico.py` | cuerpos conformes a la épica 09: órdenes, retiros, depósitos, libro, eventos WS, errores |
| `soporte/reporte.py` | agregación por AT-id y CSV |
| `tests/comunes.py` | backends sintéticos por recurso (retiros, depósitos, órdenes) y esperas |
| `tests/test_hu10_*.py` | un archivo por HU; un test por fila |
| `test_smoke.py` | tests del harness sin SUT (reporte, cuerpos sintéticos, navegador) |

## Notas de diseño que afectan veredictos

- **Causa del `FAILED` (AT-10-06-09/13/14):** se acepta el código (`BROADCAST_FAILED`,
  `TX_REVERTED`) o una etiqueta legible equivalente, como admite la rúbrica.
- **AT-10-06-15:** el segundo envío recibe `CONFLICT` (409), como dice el Gherkin de
  HU-10-06. Un reenvío posterior con la **misma** clave se responde como replay idempotente
  (HU-09-01 RN-11); un envío con otra clave crea un segundo retiro, y el test falla. El
  cliente de `piloto-02b` muestra el 409 como error y no recupera el retiro registrado:
  `falla` bajo este criterio (el juez lo había dado `PASA` por el camino del replay, sin 409).
- **AT-10-03-12:** el reintento es presionar de nuevo el botón, sin editar campos: editar el
  formulario es otro intento lógico (HU-10-03 RN-8).
- **HU-10-02:** el libro sintético usa la banda 3743.00 / 3744.00 (bid/ask) en vez de
  2001.00 / 2002.00 para no coincidir con los trades reales que la vista muestra al lado;
  la propiedad verificada es invariante al traslado.
- **"El disponible se restaura" / "no cambia" (AT-10-06-09/13/14/16):** el backend sintético
  no toca balances; se afirma que ningún monto visible cambia, no la liberación real (que
  verifica AT-08-04-04).
