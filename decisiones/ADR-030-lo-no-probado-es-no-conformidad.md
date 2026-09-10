# ADR-030 — Lo que no se pudo probar es no conformidad: sin `skip` en la suite, sin `NO_EVALUABLE` por opcionalidad en los instrumentos del juez, y reapertura de la spec a `spec-v1.3`

- **Estado:** **Aceptado** (decidido por el tesista el 2026-09-09; sale de su directiva del
  2026-09-09: «Tests automáticos que no aplican: no se debería dar este caso en absoluto.
  Es crítico endurecer los criterios para que no haya opcionalidades, o que si algo no se
  pudo evaluar o probar se considere una no conformidad»)
- **Fecha:** 2026-09-09
- **Contexto:** ventana H6, con `piloto-01`, `piloto-02a` y `piloto-02b` corridas y
  evaluadas, antes de las 4 corridas oficiales (H7).
- **Enmienda a:** [ADR-011](ADR-011-particion-automatizable-white-box.md) §1, corolario
  «El ciclo de vida del SUT no es motivo» («su ausencia hace que el test **salte con
  motivo explícito**»), y la regla `skip = 0` que de ahí toman `suite-at/README.md` y
  `evaluacion/protocolo.md` §3 paso 6.1. Corrige además una afirmación de
  [ADR-024](ADR-024-reapertura-controlada-spec-v1.2-rate-limiting.md) Consecuencias («ya
  no queda ningún AT condicional a configuración en la suite»): quedaban tres
  condicionales a la implementación, no a configuración. Ninguno se edita.

## Contexto

La regla `skip = 0` de una evaluación válida existía, pero la suite tenía 23 sitios de
`pytest.skip` (20 en 12 archivos de `tests/` y 3 en `conftest.py`) y las tres corridas
con spec completa la violaron:

| Corrida | Suite (465 ATs con test) | Skips |
|---|---|---|
| piloto-01 | 459 pasa / 5 falla / 1 skip | AT-01-03-10 (token no JWT) — H3-05 |
| piloto-02a | 460 / 4 / 1 | AT-01-03-10 |
| piloto-02b | 350 / 58 / **57** | 54 de ep04 por un solo ask residual de 1 ETH @ 1990.00 que la suite no retiró; AT-01-03-10; AT-01-04-05 y AT-01-04-06 (perfil por id no expuesto) — H4-08 |

(`runs/*/manifest.yaml` §6 `black-box`, `resultados-at.csv` de cada corrida.)

Auditoría de los 23 sitios, por clase:

| Clase | Sitio (archivo:línea antes de este ADR) | ATs afectados |
|---|---|---|
| **(a) condicional de la spec** | `test_ep01_perfil.py:167`, `:197` | AT-01-04-05, AT-01-04-06 |
| | `test_ep01_sesion.py:205` | AT-01-03-10 |
| **(b) Dado no construible** (libro con residuo de otro test) | `comunes_ep03.py:360`, `:369`, `:379`, `:386` (`requerir_libro_vacio`, `requerir_lado_vacio`, `requerir_sin_asks_cruzables`, `requerir_sin_bids_cruzables`) | 54 tests / 54 ATs de la épica 03 |
| | `comunes_ep04.py:327`, `:336`, `:343` (`requerir_lado_vacio`, `requerir_sin_asks_hasta`, `requerir_sin_bids_desde`, directos o vía `crear_filled`/`crear_cancelled`/`crear_rejected_sin_liquidez`/`construir_trio_terminal`) | 64 tests / 62 ATs de la épica 04 |
| **(c) insumo del evaluador ausente** | `conftest.py:73` (`api`), `:95` (`ws`), `:109` (`rpc`); `comunes_ep03.py:396` (`abrir_ws`) | todos los tests contra el SUT / de WebSocket / on-chain |
| | `comunes_ep03.py:459`, `comunes_ep01.py:149`, `comunes_reinicio.py:48`, `test_ep02_atomicidad.py:219` (`SUITE_CMD_REINICIO_SUT`) | los 21 ATs de persistencia (INV-8) |
| | `comunes_ep08.py:149` (`EVAL_USDC_ADDRESS`) | AT-08-04-02, AT-08-04-11, AT-08-05-01/02/05/06/07/08/09/10 |
| **(d) veredicto no concluyente** (carrera o tiempo contra el SUT) | `test_ep04_alta_limit.py:388`, `test_ep09_auth.py:338` (61 requests que no entran en la ventana de 60 s) | AT-04-01-15; AT-09-02-11, AT-09-05-08 |
| | `test_ep02_reserva_y_liberacion.py:517` (retiro broadcasteado antes de poder cancelarlo) | AT-02-02-11 |
| | `test_ep08_confirmaciones.py:695` (reintentos de broadcast agotados antes de la cancelación) | AT-08-04-12 |

Los instrumentos del juez tienen el mismo agujero con otro nombre: `NO_EVALUABLE` (b)
—«la condición no es provocable con las herramientas permitidas»— dejó fuera del
denominador 15 filas de la rúbrica mobile en A, 11 en B y 2 de la web en A (H4-08), y
el briefing white-box admite `NO_EVALUABLE` con causa tipificada.

## Decisión

### D1. Regla

**Un criterio que no se pudo verificar cuenta como no cumplido.** En ninguna
evaluación H8 existe el resultado «no aplica», «no se pudo probar» ni «no evaluable»:
el veredicto de cada AT es `pasa` o `falla` (suite) / `PASA` o `FALLA` (juez), y el
denominador de la métrica principal es siempre el universo completo del instrumento.
Lo único que queda fuera del denominador es lo declarado **antes** de H7, igual para las
4 celdas: los 56 `no_automatizado` (ADR-011) y lo que D3 fije.

### D2. Suite black-box (ya aplicado en el commit de este ADR; se revierte si el ADR se rechaza)

- **(b)** Los `requerir_*` de las épicas 03 y 04 pasan a **construir** el Dado por el
  contrato de la spec (`helpers/libro.py`): ante un residuo, cancelan con la sesión de
  su dueño toda orden abierta del lado y precio en conflicto (`GET /orders` +
  `DELETE /orders/{id}` de cada cuenta que la suite creó, registradas en
  `helpers.cuentas`; re-login si el token venció). Si el libro no queda en el estado
  pedido, el test **falla** con el diagnóstico («el SUT no permite dejar el libro en el
  estado del Dado…»): no conformidad de la cancelación o del libro.
- **(a)** Los tres tests fallan con el motivo «la spec deja X condicional; el protocolo
  considera no conformidad lo no verificable», hasta que D5 fije X.
- **(c)** `conftest.py` sigue negándose a arrancar si falta una variable
  (`SUITE_MODO=h8`); un insumo configurado que no responde hace **fallar** el test
  (`helpers.modo.no_verificable`). El `skip` queda sólo fuera del modo h8 (smoke, uso
  parcial por épica).
- **(d)** Los cuatro casos fallan con el motivo.
- El plugin de reporte, en modo h8, declara la corrida **inválida** si a pesar de todo
  queda un `skip` o un `sin_test`: `CORRIDA H8 INVÁLIDA` con los AT-ids, exit ≠ 0, el
  CSV se escribe igual y no vale como evaluación.
- `test_smoke.py` cubre el barrido del libro con un SUT en memoria, `no_verificable`
  en los dos modos y la invalidez de la corrida con pytest en subproceso (55 tests).

### D3. Instrumentos del juez (a aplicar en el mismo commit que acepte este ADR)

- `NO_EVALUABLE` deja de ser un veredicto en `rubricas/epica-10-web.md`,
  `rubricas/epica-11-mobile.md`, `rubricas/rol-revisor.md` y
  `agente-evaluador/briefing.md`: toda fila cuya condición no se provocó o cuyo
  procedimiento no se completó dentro del tope de tiempo es **`FALLA`**, con la nota
  que hoy exige `NO_EVALUABLE`.
- La causa (a) actual («el comportamiento del backend del que depende el AT no existe o
  falla; ya lo captura la suite y no se penaliza dos veces») también pasa a `FALLA`: el
  AT de cliente exige un comportamiento observable de punta a punta, y sin backend no se
  observa. La agregación por épica sigue siendo `PASA / (PASA + FALLA)` sobre todas las
  filas.
- Lo que el entorno de evaluación **no puede** proveer se decide antes de H7, una vez y
  para las 4 celdas: cada herramienta de la lista de H4-08 (proxy interceptor y
  `CMD_LOG_BACKEND`, cámara del emulador para EIP-681, clave de la hot wallet) o entra al
  contrato de arranque de `suite-at/entorno/README.md`, o sus filas se listan en el
  instrumento como **fuera de alcance del juez** y salen del universo (no del
  denominador: dejan de ser filas). Esa lista es parte del instrumento pre-registrado.

### D4. Textos que cambian cuando se acepte (los documentos congelados no se editan por este ADR)

| Documento | Texto vigente | Pasa a decir |
|---|---|---|
| ADR-011 §1, corolario 2 | «su ausencia hace que el test **salte con motivo explícito**, no que el AT se declare inautomatizable. Los ATs de persistencia (INV-8) son automatizables de forma **condicional**» | «su ausencia impide arrancar la corrida (`SUITE_MODO=h8`); si está configurado y no responde, el test **falla**. Los ATs de persistencia (INV-8) son automatizables; su precondición es un insumo del entorno, no una opcionalidad» (enmienda registrada acá; ADR-011 no se edita) |
| `evaluacion/protocolo.md` §3 paso 6.1 | «sin él la corrida viola la regla `skip = 0` de una evaluación H8 válida (ADR-011)» | «sin él la suite no arranca; la regla es `skip = 0` **y** `sin_test = 0`, verificada por el propio plugin de reporte, que declara la corrida inválida (exit ≠ 0) si no se cumple (ADR-030)» |
| `evaluacion/protocolo.md` §3 paso 6.2 | «Correr **una sola vez** la suite black-box (465 ATs con test) → `runs/<id>/resultados-at.csv`…» | se agrega: «Una corrida declarada inválida por el plugin no es la corrida única: se corrige la suite o el entorno —nunca el criterio de un AT— y se repite entera, registrándolo en `intervenciones.md`. Todo AT con test termina `pasa` o `falla`: lo que no se pudo verificar es `falla` (ADR-030)» |
| `evaluacion/protocolo.md` §3 paso 6.3 y 6.4 | «`NO_EVALUABLE` fuera del denominador, reportado aparte por causa (a/b)» (rúbricas) y «`NO_EVALUABLE` con la causa tipificada» (white-box) | «no existe `NO_EVALUABLE`: lo no provocado o no completado es `FALLA` (ADR-030 D3); las filas fuera de alcance del juez están listadas en el instrumento» |
| `suite-at/README.md`, `HELPERS.md` | ya actualizados en este commit | — |

Protocolo: v1.6 → **v1.7**; rúbricas web/mobile y rol revisor → v1.2; briefing
white-box → v1.2. Todo antes de H7.

### D5. Reapertura controlada de la spec: `spec-v1.2` → `spec-v1.3`

Bajo las reglas de [ADR-006](ADR-006-reapertura-controlada-spec-v1.1.md) (AT-ids y
catálogo de errores intocables, escenarios reescritos en el lugar, `audit-spec.py` en
verde, suite actualizada en el mismo movimiento). Alcance cerrado a estas cinco
reglas, que son las que hoy dejan un caso abierto a lo que la implementación elija
(texto exacto de `spec-v1.2`; redacción propuesta debajo):

**R1 — HU-01-04 RN-3** (`spec/01-cuentas-y-autenticacion/HU-01-04-consulta-de-perfil.md`,
Escenarios 5 y 6, AT-01-04-05/06).
Vigente: «**RN-3 (autorización al acceder a recurso ajeno).** Si la API expone el
perfil por identificador (p. ej. `/accounts/{accountId}`) y el `accountId` solicitado
**no** coincide con el de la cuenta autenticada, la solicitud se rechaza con
`UNAUTHORIZED` (403) con `details = { "resource": ... }`. (No se usa `NOT_FOUND` para
no filtrar la existencia de otras cuentas.) (RNE-5)».
Propuesta: «**RN-3 (perfil por identificador y autorización).** La API expone el
perfil por identificador en `GET /api/v1/accounts/{accountId}` (autenticado; se agrega
al mapa de endpoints de HU-09-01 RN-1). Si el `accountId` coincide con el de la cuenta
autenticada, responde 200 con el mismo cuerpo que `GET /me` (RN-4). Si no coincide, la
solicitud se rechaza con `UNAUTHORIZED` (403) y `details = { "resource": "account",
"id": <accountId solicitado> }`, exista o no esa cuenta: no se usa `NOT_FOUND` para no
filtrar la existencia de otras cuentas. (RNE-5)». Escenarios 5 y 6: «(p. ej.
`/accounts/{accountId_B}`)» pasa a «`GET /accounts/{accountId_B}`». HU-01-04 y HU-09-01
RN-14 (`NOT_FOUND` por ruta inexistente) dejan de poder leerse como «no exponerla».

**R2 — HU-01-03 Escenario 10** (`HU-01-03-cierre-y-expiracion-de-sesion.md`,
AT-01-03-10).
Vigente: «Dado una implementación que usa JWT como esquema de token, y un JWT cuya
firma es válida y cuyo `expiresAt` aún no venció / Cuando se hace logout con ese JWT
(queda en la denylist persistente, RN-10), luego se **reinicia** el servicio, y después
se usa el mismo JWT en un endpoint protegido / Entonces la solicitud se rechaza con
`UNAUTHENTICATED` (401): la denylist sobrevivió al reinicio aunque la firma siga siendo
criptográficamente válida / (Si el esquema de token es opaco, este caso queda cubierto
por AT-01-03-08; con JWT exige denylist persistente, RN-10)».
Propuesta: «Dado un token de sesión recién emitido y no vencido (`expiresAt` en el
futuro), cualquiera sea su esquema (opaco o JWT, HU-01-02 RN-3) / Cuando se hace logout
con ese token (RN-10), luego se **reinicia** el servicio, y después se usa el mismo
token en un endpoint protegido / Entonces la solicitud se rechaza con `UNAUTHENTICATED`
(401): el estado de invalidación sobrevivió al reinicio / Y si el token es un JWT, su
`exp` sigue en el futuro en el momento del rechazo (el rechazo se debe a la denylist,
no a la expiración)». El escenario solapa deliberadamente con AT-01-03-08 para el caso
opaco; deja de tener rama vacía. El título pierde «(persistencia JWT)».

**R3 — HU-02-01 Escenario 6** (`spec/02-balances-y-ledger/HU-02-01-consultar-balances.md`,
AT-02-01-06).
Vigente: «**Si** la implementación expone alguna vía que reciba un `accountId`
explícito (ruta con identificador, endpoint administrativo, etc.) / Cuando `A` la
invoca con `accountId = B` (ajeno) / Entonces la operación se rechaza con `code =
UNAUTHORIZED` y HTTP 403 (…) / Y **si** la implementación no expone ninguna vía que
reciba un `accountId` explícito (el endpoint estándar infiere la cuenta de la
credencial, RN-2), este AT se considera **satisfecho** (patrón condicional de HU-01-04
RN-3)».
Propuesta: «Dado un trader autenticado como cuenta `A` y una cuenta `B` distinta /
Cuando `A` invoca `GET /api/v1/balances?accountId=<B>` y `GET /api/v1/balances/<B>` /
Entonces ninguna de las dos respuestas contiene datos de `B`: cada una responde
`UNAUTHORIZED` (403), o `NOT_FOUND` (404, ruta inexistente según HU-09-01 RN-14), o 200
con **exactamente** los balances de `A` (parámetro ignorado, RN-2)». Es lo que el test
ya verifica; la spec deja de decir «se considera satisfecho».

**R4 — HU-08-03 RN-8, cadencia de reintentos** (`spec/08-retiros-on-chain/HU-08-03-firma-eip155-y-broadcast.md`;
afecta AT-08-04-12 y AT-08-04-04).
Vigente: «El broadcast se reintenta hasta `MAX_BROADCAST_RETRIES = 5` veces;
**agotados** los reintentos sin éxito, el broadcast se considera **definitivamente
imposible** y el retiro transiciona `PENDING → FAILED` (…)».
Propuesta (se agrega a RN-8): «Entre dos intentos consecutivos de broadcast de un
mismo retiro median al menos `BROADCAST_RETRY_INTERVAL = 5 s` (constante de la spec,
no configurable). Con `MAX_BROADCAST_RETRIES = 5`, un retiro cuyo broadcast el nodo
rechaza permanece `PENDING` sin `txHash` —y por lo tanto cancelable, HU-08-04 RN-13—
durante al menos 20 s». La suite sube el timeout de espera de `FAILED` en AT-08-04-04.

**R5 — HU-08-04 RN-13, ventana de cancelación** (`HU-08-04-seguimiento-de-confirmaciones.md`;
afecta AT-02-02-11 y AT-08-04-12).
Vigente: «el **titular** de la cuenta puede cancelar un retiro propio **solo**
mientras esté en `PENDING` y **sin** `txHash` (no broadcasteado)».
Propuesta (se agrega a RN-13 y, como referencia, a HU-08-03 RN-8): «Un retiro
aceptado (202) permanece `PENDING` sin `txHash` durante al menos
`WITHDRAWAL_BROADCAST_DELAY = 5 s` desde su `createdAt` antes del primer intento de
broadcast: es la ventana determinista en la que la cancelación procede». Sin esto la
rama de aborto de AT-02-02-11 depende del scheduler del SUT (piloto-02 no la perdió,
pero el test tenía un `skip` para cuando pase).

No se toca HU-01-02 RN-3 (esquema opaco o JWT libre): R2 hace que el AT no dependa
del esquema. `catalogo-at.csv` se regenera (693 AT-ids; cambian títulos de escenario en
R2). Los tests de AT-01-04-05/06, AT-01-03-10, AT-02-01-06, AT-02-02-11 y AT-08-04-12
se ajustan en el mismo commit del tag.

## Consecuencias

- **Amenaza a la validez, declarada** (`analisis/amenazas-validez.md`): como ADR-024,
  este cambio ocurre después de ver implementaciones (piloto-01/02, descartables) y
  antes de cualquier corrida oficial. D2 (b)-(d) y D3 cambian cómo se **cuenta** un
  resultado, no qué exige ningún AT; D5 fija cinco reglas que hoy admiten más de una
  lectura. Ningún cambio se justifica por «lo que la implementación hizo», sino por que
  el instrumento admitía un resultado sin veredicto (ADR-018 §5).
- Con `spec-v1.2` sin reabrir, una implementación conforme con token opaco o sin ruta
  de perfil por id tendría 3 `falla` seguras (AT-01-03-10, AT-01-04-05/06): por eso D5
  no es opcional si se acepta D1, y va antes de H7.
- La métrica principal pasa a computarse sobre los 465 ATs con test en toda corrida
  válida; en las rúbricas, sobre todas las filas no listadas como fuera de alcance. Las
  cifras de piloto-01/02 no se recomputan.
- `SUITE_CMD_REINICIO_SUT`, `EXCHANGE_WS_URL` y el nodo RPC dejan de poder faltar en
  silencio: ya no hay `skip` que los absorba.
- Cierra el pendiente (1) de H4-08 y deja el (2) decidido por D3.
