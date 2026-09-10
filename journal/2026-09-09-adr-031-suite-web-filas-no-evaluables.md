# 2026-09-09 — ADR-031: las filas `NO_EVALUABLE` de las rúbricas pasan a pruebas deterministas; `suite-web` construida

**Contexto:** ventana H6, después de evaluar `piloto-02a` y `piloto-02b`. Sesión con
Claude Code en un worktree, a pedido del tesista: «cubrir con pruebas automatizadas y
sintéticas lo que el juez no puede replicar por limitación del entorno, y eliminarlo como
rúbrica agéntica».

## Qué se hizo

- **Inventario** de las 44 filas `NO_EVALUABLE` de las tres corridas evaluadas (web 4,
  mobile 40; 24 AT-ids), agrupadas en cuatro clases por lo que el Gherkin exige:
  inyectar/retener respuestas, inspeccionar el payload, cámara/QR, nonce/RPC/indexador.
  Está en el ADR.
- **`evaluacion/suite-web/`**, instrumento nuevo: Playwright (Python) sirve el cliente web
  de la celda tal cual, entra con un usuario fresco y responde por el backend sólo en el
  recurso que cada fila necesita (`page.route`) o inyecta en el WebSocket (`page.route_web_socket`
  como proxy transparente). 16 filas de la rúbrica web, una por test, con reporte
  `resultados-at-web.csv` del mismo esquema que `suite-at`. Verificado contra los dos
  clientes de `piloto-02` que siguen servidos: A 16/16 `pasa` (161 s), B 15/16 (97 s).
- **ADR-031 (Propuesto)** con la reclasificación fila por fila (16 web a `suite-web`; 18
  mobile propuestas a white-box en el interín y a una `suite-mobile` con proxy sintético +
  Maestro si se construye antes de H7), el efecto en los denominadores (79 → 63 filas
  agénticas web; 94 → 76 mobile) y en `analisis/tablas.py`, y la amenaza que se cierra: el
  denominador de las épicas 10/11 dejaba de ser el mismo entre celdas (77 vs 79 en web, 79
  vs 83 en mobile en `piloto-02`).
- `playwright==1.62.0` y `pytest-playwright==0.9.0` instalados en el `.venv` y pinneados en
  `suite-web/requirements.txt`; Chromium headless instalado.

## Decisiones tomadas (de diseño del harness; las estructurales están en el ADR)

- Backend **sintético por recurso**, no un backend falso completo: la sesión, `GET /me`,
  `GET /balances` y el WS van al backend real; sólo el recurso del Gherkin se responde
  desde el test, con cuerpos conformes a la épica 09. Así el test no depende de fondos ni
  del estado del mercado de la celda (el libro de HU-10-02 también se sirve sintético,
  por REST y por WS, con una `sequence` que controla el test).
- **UI sin selectores por celda:** etiquetas, roles y textos en español/inglés, navegación
  por los enlaces de la app hasta encontrar la vista. Se ajustó sobre los clientes de
  `piloto-02` (misma condición declarada en ADR-024/026/027).
- Se acepta la **causa del `FAILED` como código o etiqueta legible** (la rúbrica ya lo
  admitía); el reintento de una orden es presionar de nuevo el botón, sin editar campos.
- **Nada nuevo en `suite-at`:** el lado backend de nonce/RPC/reorg ya está cubierto por
  AT-08-03-04, AT-08-03-06, AT-08-04-04/05/08b y AT-07-04-*. El caso «RPC inalcanzable» (A
  quedó `PENDING` con el nodo pausado) se deja como decisión abierta en el ADR: agregarlo
  sería un criterio nuevo sobre un AT congelado.

## Pendientes

- Aceptar o ajustar ADR-031; emitir rúbrica web v1.3 y mobile v1.2 sin las filas
  reclasificadas; que `agente-instrumentos/correr.py` las excluya y `tablas.py` sume el
  CSV de `suite-web`.
- Resolver la tensión HU-10-06 Escenario 15 (409 `CONFLICT` → mostrar el retiro
  registrado) vs HU-09-01 RN-11 (misma clave y parámetros → replay, sin 409): B `falla` en
  `suite-web` y había sido `PASA` con el juez por el camino del replay.
- Mobile: pre-registrar la sección white-box para las 18 filas o construir `suite-mobile`;
  hasta entonces siguen `NO_EVALUABLE` (b) sistemático.
- El protocolo pasa de versión cuando el ADR se acepte.
- No existen ADR-029 ni ADR-030 en el árbol al momento de esta sesión: el número 031 lo
  fijó el tesista; el índice queda con el hueco hasta que se escriban.

## Observaciones para el meta-análisis

- Las filas de inyección **web** el juez las provocó bien con Playwright MCP en
  `piloto-02`: 14 de las 16 dieron `PASA` en las dos celdas y las otras dos (AT-10-06-09,
  AT-10-06-14) fueron `NO_EVALUABLE` sólo en A. Lo que no tuvo fue proxy en **mobile**. El
  instrumento determinista sirve más para fijar el denominador y ahorrar sesiones de juez
  que para destapar fallas nuevas: de los 32 veredictos contra A y B, 29 coinciden con el
  juez, 2 deciden lo que el juez no pudo y 1 difiere.
- El único veredicto distinto (`AT-10-06-15` en B) no es del cliente: es una ambigüedad
  entre dos HU de la spec que el juez no vio porque el backend real nunca emite el 409 en
  ese flujo. Un test literal la hace visible; un juez que «hace lo que puede» la tapa.
- Los dos clientes generados exponen formularios accesibles (labels asociados,
  `aria-label`, botones con texto): la localización genérica no necesitó ningún selector
  propio de una celda. Es un dato a favor de que el instrumento corra igual en H7, no una
  garantía.
- Playwright 1.62.0 (Python) falla con `KeyError: 'code'` si el proxy WS registra
  `on_close` y el cierre llega sin código; sin handlers el reenvío del cierre lo hace la
  librería. Costó una hora de la sesión.
