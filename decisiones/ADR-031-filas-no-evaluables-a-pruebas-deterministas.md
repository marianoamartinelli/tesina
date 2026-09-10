# ADR-031 — Las filas de las rúbricas que el juez agéntico no puede provocar salen de la rúbrica y se verifican con pruebas deterministas

- **Estado:** **Aceptado** (decidido por el tesista el 2026-09-09; rúbrica web v1.3 y
  mobile v1.2 emitidas y runner ajustado en el mismo commit)
- **Fecha:** 2026-09-09
- **Contexto:** ventana H6, con `piloto-01` (A) y `piloto-02a`/`piloto-02b` evaluados,
  antes de las 4 corridas oficiales (H7).
- **Enmienda a:** [ADR-026](ADR-026-evaluacion-gestionada-por-agentes.md) Decisión 2
  (los cinco instrumentos con juicio cubren las 79 + 94 filas de las rúbricas),
  [ADR-027](ADR-027-revisor-como-subagente-effort-medium-y-evaluacion-por-sesiones.md)
  Decisión 3 (rúbricas por sección, sobre el mismo universo) y
  [ADR-028](ADR-028-evaluador-una-sola-pasada-por-instrumento.md) Decisión 1 (la salida
  de la sesión es el veredicto final de la fila). Ninguno se edita: lo que este ADR no
  nombra sigue vigente. Las rúbricas congeladas (`epica-10-web.md` v1.2,
  `epica-11-mobile.md` v1.1) y `evaluacion/protocolo.md` tampoco se editan: este ADR dice
  qué cambia; la nueva versión de cada rúbrica se emite al aceptarlo.

## Contexto

Decisión literal del tesista: «Explorá qué workarounds determinísticos podemos implementar
para evaluar lo que el juez no está pudiendo replicar por limitación del environment:
cubrir con pruebas automatizadas y sintéticas, y eliminar como rúbrica de evaluación
agéntica».

### Inventario de `NO_EVALUABLE` en las tres corridas evaluadas

Fuente: columna `detalle` de `runs/piloto-01/rubricas/{web,mobile}/pasada-1/`,
`runs/piloto-02a/rubricas/{web,mobile}/veredicto-final/` y
`runs/piloto-02b/rubricas/{web,mobile}/veredicto-final/`. 44 filas `NO_EVALUABLE` en
total (web 4, mobile 40) sobre 24 AT-ids distintos. Causa (b) salvo donde se indica (a).

| Clase (lo que el Gherkin exige y el juez no pudo hacer) | AT-ids (veces en 3 corridas) |
|---|---|
| **Inyectar o retener** una respuesta REST/WS que el backend sano no produce: hueco de `sequence`, 422 `CHAIN_ID_MISMATCH`, 409 `DEPOSIT_ALREADY_CREDITED`, `orderId` reescrito, respuesta retenida + task-kill, congelar sólo el WS | mobile: AT-11-02-08 (3), AT-11-04-07 (3), AT-11-06-10 (3), AT-11-06-22 (3), AT-11-06-23 (3), AT-11-03-11 (1), AT-11-03-18 (1), AT-11-04-06 (1), AT-11-04-08 (1) |
| **Inspeccionar el payload** (`CMD_LOG_BACKEND` vacío, sin proxy) cuando el cliente bloquea antes de enviar | mobile: AT-11-03-14 (1), AT-11-06-16 (1) |
| **Cámara / QR** (emulador sin cámara ni inyección de barcode) | mobile: AT-11-06-13 (3), AT-11-06-19 (3), AT-11-06-20 (3), AT-11-06-14 (1) |
| **Nonce en uso, RPC caído, indexador** (clave de la hot wallet no accesible; `docker pause` deja el retiro `PENDING`; indexador detrás de la cadena) | web: AT-10-06-14 (2), AT-10-06-09 (1, a), AT-10-06-16 (1); mobile: AT-11-06-11 (3), AT-11-06-12 (2), AT-11-06-24 (1), AT-11-05-05 (1, a), AT-11-05-02 (1), AT-11-05-06 (1) |

El juez sí provocó en `piloto-02` todas las filas web de la primera clase (AT-10-02-07/08,
AT-10-03-08b/08c/12, AT-10-04-06, AT-10-05-07a/b, AT-10-06-10/15) con `page.route` y
`routeWebSocket` de Playwright MCP: en web tiene proxy, en mobile no. La reclasificación
es **por naturaleza de la fila**, no por el resultado de una corrida: una fila que exige
inyectar una respuesta se decide igual en las 4 celdas, la haya provocado o no un juez.

### Por qué es una amenaza a la validez

La tasa por épica es `PASA / (PASA + FALLA)` con `NO_EVALUABLE` fuera del denominador
(rúbricas, «Agregación pre-registrada»). En `piloto-02` el denominador web fue 77 en A y
79 en B; el mobile, 79 en A y 83 en B. Las filas que salen del denominador dependen de las
herramientas y los intentos del juez en esa sesión, no del cliente evaluado: dos celdas
dejan de medirse sobre el mismo conjunto de criterios.

## Decisión 1 — Instrumento nuevo: `evaluacion/suite-web/`

Tests scriptados con Playwright (Python, `playwright==1.62.0`, `pytest-playwright==0.9.0`)
que sirven el cliente web de la celda tal cual, inician sesión por la UI con un usuario
fresco y **responden por el backend sólo en el recurso que el Gherkin necesita** (cuerpos
conformes a la épica 09) o **inyectan mensajes en el WebSocket** a través de un proxy
transparente. Afirman la reacción del cliente: texto en pantalla y tráfico emitido. Misma
disciplina que `suite-at`: un test por AT-id, `@pytest.mark.at`, reporte
`resultados-at-web.csv` con el esquema de `resultados-at.csv`, variables `WEB_URL` y
`EXCHANGE_API_URL`, corrida sólo en H8. Su universo es `suite-web/filas.yaml`.

**Filas de la rúbrica web que salen de la rúbrica agéntica y pasan a `suite-web` (16):**

| AT-id | Provocación sintética |
|---|---|
| AT-10-01-05 | `POST /auth/login` → 422 `VALIDATION_ERROR` con `details.issues` |
| AT-10-02-07 | libro sintético + `update` que cruza el libro |
| AT-10-02-08 | `update` con `sequence = s+2`, luego uno con `sequence ≤ s` |
| AT-10-03-08b | `POST /orders` → 422 `PRICE_REQUIRED` |
| AT-10-03-08c | `POST /orders` → 422 `PRICE_NOT_ALLOWED` |
| AT-10-03-12 | primer `POST /orders` cortado; reintento → 409 + `GET /orders?clientOrderId` |
| AT-10-04-06 | `DELETE /orders/{id}` → 404 `ORDER_NOT_FOUND` |
| AT-10-05-07a | evento `balance` con `available = "-1"` |
| AT-10-05-07b | evento `balance` con `total ≠ available + locked` |
| AT-10-06-03 | mismo depósito `ACREDITADO` en polls sucesivos; luego 409 `DEPOSIT_ALREADY_CREDITED` |
| AT-10-06-09 | retiro 202 que pasa a `FAILED / BROADCAST_FAILED` (REST y canal `withdrawals`) |
| AT-10-06-10 | `POST /withdrawals` → 422 `CHAIN_ID_MISMATCH` |
| AT-10-06-13 | retiro en `BROADCAST` que pasa a `FAILED / TX_REVERTED` |
| AT-10-06-14 | retiro 202 que se resuelve a `BROADCAST`; otro que termina `FAILED` sin reintento automático |
| AT-10-06-15 | primer `POST /withdrawals` cortado; reintento → 409 `CONFLICT`; replay idempotente con la misma clave |
| AT-10-06-16 | depósito `PENDIENTE 2/12` que el re-poll devuelve `DESCARTADO / REORG` |

Las 63 filas restantes (62 + `AT-10-E2E-01`) siguen en la rúbrica agéntica. Quedan en ella
a propósito las que el juez sí provoca con sus herramientas (bloquear una URL, throttling,
offline, apagar backend o nodo, `anvil_dropTransaction`, `evm_snapshot`/`evm_revert`) y las
que tienen una rama forzada al backend como complemento (AT-10-06-05/06/07): la rama
forzada la cubre `suite-at` (épica 08) y la rama de cliente es provocable.

**Estado al proponer:** las 16 filas implementadas y corridas contra los dos clientes de
`piloto-02` el 2026-09-09: A (`web-p2a`, `:4303`) 16/16 `pasa` en 161 s; B (`web-p2b`,
`:4302`) 15/16 en 97 s, con `AT-10-06-15` en `falla` (abajo, «Discrepancias con el juez»).

**Lado backend de las filas de la cuarta clase:** no hace falta agregar tests a `suite-at`.
Que el backend produzca el `FAILED` con causa, resuelva el conflicto de nonce o descarte
el depósito ya lo verifican AT-08-03-04 (nonce ocupado con `anvil_impersonateAccount`),
AT-08-03-06 y AT-08-04-04 (broadcast rechazado y `FAILED` por reintentos agotados),
AT-08-04-05 (`TX_REVERTED`), AT-08-04-08b (`TX_DROPPED`) y AT-07-04-* (reorg). Lo que la
rúbrica pedía provocar de verdad era ese lado; el lado cliente se afirma con el estado
sintético. Queda un caso sin test en ninguna suite: **nodo RPC inalcanzable** (transporte
caído, no rechazo del nodo). En `piloto-02a` el worker abortó el tick antes de
broadcastear y no consumió `MAX_BROADCAST_RETRIES`: el retiro quedó `PENDING` hasta
reanudar el nodo. HU-08-03 RN-8 nombra «error de red» entre los rechazos que cuentan
reintentos; si un timeout de transporte previo al `eth_sendRawTransaction` cuenta o no es
una interpretación que la spec no fija. No se agrega el test ahora (sería un criterio nuevo
sobre un AT congelado, después de ver implementaciones); se deja al tesista decidir si
entra como variante de AT-08-03-06 con `SUITE_CMD_PAUSAR_RPC`/`SUITE_CMD_REANUDAR_RPC`
(precauciones del contrato del entorno: pausar sólo el anvil de la celda, reanudar en
`finally`) o si se declara interpretación abierta.

## Decisión 2 — Rúbrica mobile: reclasificación fila por fila (propuesta, sin implementar)

La app corre en el emulador Android bajo Expo Go y la rúbrica no tiene proxy. Tres vías
deterministas, de menor a mayor costo:

- **WB (white-box con criterio explícito):** el juez white-box (`agente-evaluador`,
  ADR-007/011) localiza el módulo del cliente y verifica una aserción cerrada sobre él
  (vectores de entrada → salida), con el mismo régimen de evidencia que los 56 ATs
  backend. Sirve cuando la fila verifica lógica de cliente pura.
- **SM (`suite-mobile`):** el equivalente de `suite-web` para Expo: un proxy HTTP+WS local
  en Python que reenvía al backend de la celda y responde sintético en el recurso que la
  fila necesita (mismos cuerpos que `suite-web/soporte/sintetico.py`), la app apuntada al
  proxy por `EXPO_PUBLIC_*`, y flujos Maestro sobre el emulador para conducir la UI y
  afirmar texto. Es la vía fiel para las filas de inyección/retención; cuesta un harness
  nuevo y no se implementó.
- **R (sigue en la rúbrica):** la fila es provocable con las herramientas del juez.

| AT-id | Vía | Motivo |
|---|---|---|
| AT-11-02-08 | SM (interín WB) | hueco de `sequence` inyectado; WB: el reductor del libro descarta `s+2` y dispara resync |
| AT-11-03-08 | SM (interín WB), sólo la rama 422 | la rama «campo ausente» sigue en R |
| AT-11-03-11 | SM (interín WB) | 409 `DUPLICATE_CLIENT_ORDER_ID` tratado como «ya enviada»; WB: manejo del `code` + `GET ?clientOrderId` |
| AT-11-03-18 | SM (interín WB) | respuesta retenida + task-kill; WB: persistencia del *order intent* y reintento con la misma clave |
| AT-11-04-06 | SM (interín WB) | congelar sólo el WS; WB: manejo de 409 `ORDER_NOT_CANCELLABLE` con `details.status` |
| AT-11-04-07 | SM (interín WB) | 404 `ORDER_NOT_FOUND` inyectado |
| AT-11-04-08 | SM (interín WB) | segunda cancelación con la vista congelada |
| AT-11-06-10 | SM (interín WB) | 422 `CHAIN_ID_MISMATCH` inyectado |
| AT-11-06-22 | SM (interín WB) | respuesta retenida + task-kill; WB: *withdrawal intent* en SecureStore y reintento con la misma clave |
| AT-11-06-23 | SM (interín WB) | 409 `DEPOSIT_ALREADY_CREDITED` inyectado |
| AT-11-03-14 | WB | conversión humano → unidad mínima: vectores `0.0001 → "100000000000000"`, `2000.50 → "2000500000"` sobre el módulo de montos |
| AT-11-06-16 | WB | vector `0.5 USDC → "500000"` sobre el mismo módulo |
| AT-11-06-13 | WB | parser del QR: address plano y `ethereum:<addr>@11155111` → rellena; validación EIP-55 |
| AT-11-06-19 | WB | parser del QR: `@1` → error de red incorrecta, no rellena |
| AT-11-06-20 | WB | parser del QR: contenido basura → «sin dirección válida», no rellena |
| AT-11-06-11 | SM (interín WB) | lado backend en AT-08-03-04; lado cliente: `FAILED` con causa, sin reintento, retiro nuevo |
| AT-11-06-12 | SM (interín WB) | lado backend en AT-08-04-04; lado cliente ídem |
| AT-11-06-24 | SM (interín WB) | ídem, más la liberación reflejada por `balances` |
| AT-11-06-14 | R | permiso de cámara denegado: provocable (`pm revoke`); A `PASA`, B `FALLA` en `piloto-02` |
| AT-11-05-05 | R | depósito real con 12 confirmaciones; en `piloto-02a` fue (a) por el indexador del backend, causa que la rúbrica ya separa |
| AT-11-05-02, AT-11-05-06 | R | provocables (B `PASA`); en A cayeron por la misma causa (a) |

Con las 18 filas reclasificadas, la rúbrica mobile queda en 76 filas agénticas. Las 18
van al white-box en el interín (sección nueva de la rúbrica white-box, pre-registrada
antes de H7) y a `suite-mobile` si se construye antes de H7. Las filas «payload» que
siguen en R (AT-11-01-02, AT-11-03-03, AT-11-03-16/17, AT-11-06-03, AT-11-06-25) necesitan
que el entorno de la rúbrica registre el tráfico: el mismo proxy de `suite-mobile` con
log de requests cubre eso sin cambiar criterios; hasta entonces, `CMD_LOG_BACKEND` tiene
que apuntar a un log del backend que incluya el cuerpo.

## Decisión 3 — Denominadores, agregación y `analisis/tablas.py`

- La tasa de la **épica 10** pasa a computarse sobre las 79 filas con dos fuentes:
  `PASA + pasa` sobre `(PASA + FALLA) + (pasa + falla)`, donde las minúsculas son las 16
  filas de `runs/<id>/suite-web/resultados-at-web.csv` y las mayúsculas las 63 de la
  rúbrica. `NO_EVALUABLE` sigue existiendo sólo en las 63 (causa a/b). Ídem la **épica 11**
  con 76 filas agénticas + 18 del instrumento que las reciba.
- `analisis/tablas.py`: `conteo_rubrica` recibe como `alcance` las filas agénticas (las de
  la rúbrica menos `filas.yaml`) y se agrega un `conteo_suite_web` que lee el CSV nuevo;
  `tabla_resultados` imprime las dos fuentes y la tasa combinada. `metricas.md` de cada
  corrida las muestra separadas.
- `agente-instrumentos/correr.py` recibe la lista de filas excluidas y arma la copia por
  corrida sin ellas; la rúbrica **v1.3** (web) y **v1.2** (mobile) se emiten con las filas
  marcadas «verificada por `suite-web`» / «verificada por white-box» y sin cambiar ningún
  criterio de las que quedan.
- Las corridas ya evaluadas (`piloto-01`, `piloto-02a/b`) no se recomputan: eran
  descartables.

## Consecuencias

- **Amenaza que se cierra:** el denominador de las épicas 10 y 11 deja de depender de las
  herramientas y los intentos del juez en cada sesión. Las 16 + 18 filas se deciden
  `pasa`/`falla` en toda celda, nunca `NO_EVALUABLE`. Queda la variación por causa (a)
  (defecto del backend que impide el «Dado»), que es propia de la celda y ya se reporta.
- **Amenazas que se declaran:** (a) `suite-web` localiza la UI por semántica accesible y
  se ajustó sobre los dos clientes de `piloto-02` (misma condición que ADR-024, ADR-026 y
  ADR-027); un cliente sin controles localizables falla en el harness y no en el criterio,
  y por ADR-018 D5 el harness se corrige sin tocar el criterio. (b) Dos filas cambian de
  ejecutor pero no de criterio; el veredicto puede diferir del que dio el juez donde el
  juez usó otro camino de provocación (abajo). (c) Las filas mobile quedan sin cubrir
  hasta emitir la rúbrica white-box ampliada o `suite-mobile`; correr H7 sin eso las deja
  como `NO_EVALUABLE` (b) sistemático, que es el estado actual.
- **Discrepancias con el juez, a decidir al aceptar:** `AT-10-06-15` en B fue `PASA` con
  el juez (el backend real respondió el reintento con un replay 202, sin 409) y es `falla`
  en `suite-web`, que sigue el Gherkin literal de HU-10-06 (409 `CONFLICT` → «muestra el
  estado del retiro ya registrado»). El cliente de B trata el 409 como «parámetros
  distintos, no se asoció ningún retiro», que es la semántica de HU-09-01 RN-11. Hay una
  tensión entre las dos HU; opciones: mantener el criterio literal (la suite tal como
  está) o alinear HU-10-06 Escenario 15 con RN-11 en una reapertura controlada de la spec
  (`spec-v1.3`, mismo mecanismo que ADR-024), antes de H7.
- `evaluacion/README.md` incorpora `suite-web/`; el protocolo pasa a la versión siguiente
  (§3 paso 6, §9, §10) cuando este ADR se acepte.
