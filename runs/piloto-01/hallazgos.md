# Hallazgos de la piloto-01

Numerados `H3-NN`. Mismo criterio que `runs/pre-piloto-2/hallazgos.md`: defectos y datos que
la corrida saca a la luz; lo que toca protocolo o metodología sale por ADR. La corrida es
descartable (protocolo §1) y es la primera con la **spec completa** y `effort xhigh`.

## H3-01 — El evento `inicio` del JSONL registra la versión del CLI del host, no la de la imagen

- **Componente:** registro (`harness_a/orquestar.py:version_cli`)
- **Observado:** `piloto-01-backend-20260907-210819.jsonl`, evento `inicio`:
  `version_cli: "2.1.263 (Claude Code)"`. El CLI que ejecuta cada paso es el de la imagen
  `tesina/agente-a:piloto-01`, que responde `2.1.241 (Claude Code)` (medido adentro el
  2026-09-07 21:05). `version_cli()` corre `claude --version` en el host, que se actualiza
  solo (2.1.233 → 2.1.241 → 2.1.263 en tres semanas).
- **Por qué importa:** el manifest exige la versión exacta del CLI (ADR-009 D5); el JSONL,
  que es el dato primario, la registra mal cuando host e imagen divergen. En las dos
  pre-pilotos coincidían por casualidad. Mismo riesgo en B (`codex --version` del host:
  0.153.4; imagen 0.146.0).
- **Corrección propuesta:** `version_cli()` debe ejecutar `--version` dentro de la imagen
  (`docker run --rm --entrypoint "" <imagen> claude --version`) o leerla del manifest. Se
  registra en el manifest §3 con las dos versiones mientras no se corrija.
- **Estado:** registrado; el manifest de piloto-01 lleva la versión de la imagen.

## H3-02 — Los tokens de §5 de A se leían del `usage` de un segmento; el total de sesión es `modelUsage`

- **Componente:** registro de consumo de A (manifest §5; H-11 de la pre-piloto)
- **Observado:** al reconstruir el script de tablas (`analisis/tablas.py`) sobre los JSONL de
  `pre-piloto-2a`, los varios `result` de una misma `session_id` traen `usage` distinto —es
  el consumo **del segmento** que cierra (agente principal o cada subagente)— y un
  `modelUsage` **idéntico** en todos, que es el total de la sesión por modelo y del que
  sale `total_cost_usd` (verificado: `sum(costUSD)` de `modelUsage` == `total_cost_usd` en
  las 9 sesiones de A, diferencia máxima 7,1e-15). §5 de `manifest-a.yaml` tomó el
  `usage` del último `result`, o sea el último subagente: subcuenta la sesión.
- **Magnitud (pre-piloto-2a, las tres etapas):** publicado `entrada 734 / cacheada
  79 604 922 / cache escrita 484 655 / salida 142 005`; por `modelUsage`, `16 838 /
  203 247 093 / 4 287 608 / 1 332 859` (×22,9 / ×2,55 / ×8,85 / ×9,39). El costo (USD
  168,67) y los turnos publicados son correctos. `claude-haiku-4-5-20251001` aparece en
  `modelUsage` con 13 548 tokens de entrada y 145 de salida en toda la corrida (uso
  auxiliar del CLI), el resto es `claude-opus-5`.
- **Corrección:** `tablas.py` toma `modelUsage` por defecto (`--tokens-a modelusage`) y
  conserva `--tokens-a usage-ultimo` sólo para reproducir lo publicado. Los §5 de
  piloto-01 se escriben con el criterio nuevo. Los de pre-piloto-2 quedan como están (corrida
  cerrada); si el tesista quiere republicarlos, el script los regenera. La regla debería
  pasar a `pipeline/README.md` §"Monitoreo de consumo" junto a H-11.
- **Estado:** corregido en el script; §5 de pre-piloto-2a queda declarado como subconteo.

## H3-03 — Comportamiento de `claude -p` ante el límite de 5 horas: no pausa, cierra con `is_error` y exit 1 (cierra el ítem 19c)

- **Componente:** 1.5 (corte por exit ≠ 0 en A, ejercitado en real por primera vez) y
  protocolo §5.8
- **Observado:** etapa web, paso 2 (`revisor`), `piloto-01-web-20260907-232850.jsonl`.
  Secuencia: `rate_limit_event` `allowed_warning` al 90 % (00:14), al 99 % (00:42),
  `rejected` con `overageDisabledReason: out_of_credits` (00:44:26); a las 00:45:31 seis
  `result` con `subtype: success` pero `is_error: true` y texto «You've hit your session
  limit · resets 5am (UTC)» —uno del thread principal (64 turnos) y cinco de subagentes
  (1 turno cada uno)—; código de salida 1. El orquestador tomó el snapshot y registró
  `corte`; el handoff `revision-web.md` no existía. El CLI **no pausa ni reintenta**:
  termina la sesión y la deja como fallida.
- **Consumo compartido:** la ventana la agotaron el agente (backend 2 h 19 + web 77 min a
  `xhigh`) **y la sesión del operador**, que corre sobre la misma suscripción. En las
  pre-pilotos (`effort high`, universo reducido) la ventana nunca se llenó.
- **Qué confirma:** la regla de §5.8 aplica tal cual (sesión fresca, `--desde-paso 2`,
  INT-02); el ítem 19c de la checklist queda medido para A. `subtype: success` con
  `is_error: true` es la combinación que identifica el corte en el stream; `tablas.py`
  debe excluir esos `result` del costo (traen el acumulado hasta el corte, que sí se
  gastó) — a decidir: se registran como consumo real de la sesión cortada.
- **Estado:** medido; continuación en curso desde las 02:03.

## H3-04 — El SUT no expone la dirección emisora: el contrato de arranque de la evaluación da por hecho que sí

- **Componente:** procedimiento H8 (`suite-at/entorno/README.md` §"Fondeo de la hot
  wallet"), sobre el SUT de piloto-01
- **Observado:** el README de la evaluación dice que el evaluador «obtiene la dirección
  emisora del SUT (de su documentación/log de arranque, parte de su entrega operativa)». El
  SUT de A documenta el árbol (`m/44'/60'/1'/0/<HOT_WALLET_INDEX>`) pero no imprime la
  dirección al arrancar, no la expone por endpoint ni la persiste (`wallet_seed` guarda sólo
  el seed cifrado). El prompt de etapa tampoco lo pide. Derivarla con el módulo del SUT
  sobre el seed cifrado es descifrar la custodia desde afuera; se descartó.
- **Vía usada (black-box, sin tocar el seed):** cuenta de operador, depósito de 2 ETH a su
  dirección de depósito (12 confirmaciones minadas), retiro de 0,01 ETH que el SUT intenta
  emitir y falla por falta de gas (`FAILED / BROADCAST_FAILED`, 5 intentos); la fila del
  retiro deja `from_address = 0x9937AF44dCb17428bfd88D50199D283D351CC0c8`, que es la
  emisora. Fondeada con `fondear.py` (100 ETH, 1 000 000 USDC-min) antes de la suite.
  Costo: una cuenta, un depósito y un retiro fallido previos a la evaluación, en el
  estado del SUT.
- **Por qué importa:** en H8 hay cuatro SUT y ninguno está obligado a exponer la emisora.
  El contrato del entorno debe fijar el procedimiento de descubrimiento (documentación →
  log → retiro sonda) para que el fondeo sea idéntico en las 4 celdas y no dependa de lo
  que cada SUT decidió mostrar. Es el mismo tipo de hueco que H2-11.
- **Estado:** resuelto para esta corrida; procedimiento a fijar en el contrato antes de H8.

## H3-05 — La suite tiene un `skip` condicional legítimo (AT-01-03-10) que la regla `skip = 0` no contempla

- **Componente:** 6.3 (suite contra un SUT real) y protocolo §3 paso 6.2
- **Observado:** `resultados-at.csv` de piloto-01: 459 pasa / 5 falla / 1 skip / 56
  no_automatizado sobre 521. El único skip es `AT-01-03-10` (denylist de JWT persistente
  tras reinicio): el test se salta si el token no tiene forma de JWT, «tal como lo prevé el
  propio escenario» (HU-01-03 Escenario 10 es condicional a que la implementación use JWT;
  con token opaco el caso lo cubre AT-01-03-08, que pasó). El SUT de A usa tokens opacos.
- **Por qué importa:** la regla «`skip = 0` en una corrida H8 válida» (suite-at/README.md,
  protocolo §3) se escribió pensando en skips por entorno no configurado. Este skip es
  por diseño de la spec y va a aparecer en cualquier celda con tokens opacos: hay que
  fijarlo como excepción declarada (y contar el AT como cubierto por AT-01-03-08) antes de
  H7, para que no se lea como corrida inválida ni se «arregle» a mano.
- **Estado:** registrado; declarar en `suite-at/README.md` §"Cómo leer resultados-at.csv".

## H3-06 — El pool de Grok Build se agotó a los 50 minutos de evaluación de la celda: white-box y rúbricas quedan sin correr

- **Componente:** runtime del evaluador (ADR-026 D1); repite **H2-07** con la spec completa
- **Observado:** 05:36:49 (-03), `API error (status 402 Payment Required): Grok Build usage
  balance exhausted`, en las cuatro sesiones en vuelo (white-box p1 y p2, rúbrica web p1,
  rúbrica mobile p1; 9–11 min cada una, sin salida). Completas antes del corte, desde las
  04:46: rol revisor p1 (30,1 min), p2 (21,8), arbitraje (10,1); alucinaciones p1 (13,6),
  p2 (17,5), arbitraje (5,1). Consumo de las 6 completas: 3,06 M de entrada, 28,7 M de caché
  leída, 323 k de salida (§6 del manifest); las 4 cortadas sumaron 1,30 M / 11,1 M / 94 k
  más antes de morir. El pool venía consumido por la evaluación de las dos celdas de la
  pre-piloto-2 (2026-09-07, 11:00–17:00).
- **Qué falta para cerrar la celda:** white-box (56 ATs, 2 pasadas + arbitraje), rúbrica
  web (79 filas, 2 + 1) y rúbrica mobile (94 filas, 2 + 1): 9 sesiones, cada una más larga
  que las del universo reducido. Las cuatro pasadas cortadas quedan en
  `*-fallida-402/` y se repiten enteras (regla del runner, H2-07). La evidencia parcial de
  la rúbrica web (7 capturas de HU-10-01) no vale como veredicto.
- **Por qué importa:** con la suscripción actual, una celda completa no cabe en un pool;
  las 4 oficiales de H8 necesitan del orden de 40 sesiones más largas que estas. Los tres
  caminos de H2-07 (esperar la reposición y exceder la ventana de §7; créditos de la API de
  xAI con el runtime alternativo de ADR-026 D1; tier Heavy) siguen sin decidir y ahora
  bloquean el cierre de piloto-01, no sólo el de H8.
- **Estado:** bloqueante; decisión del tesista. Todo lo que no depende de Grok (black-box,
  métricas, archivo, manifest §5, capturas) se cierra en esta sesión.

## H3-07 — El token de Grok Build del host vence y las sesiones nuevas arrancan «Not signed in»

- **Componente:** runtime del evaluador (`runtime_evaluador.py`: `auth.json` copiado en sólo
  lectura a un `GROK_HOME` por invocación)
- **Observado:** `~/.grok/auth.json` tiene `expires_at: 2026-09-07T08:46:04Z`. Las
  sesiones del 2026-09-08 (04:46–10:36) arrancaron igual: el CLI renueva con el
  `refresh_token` en memoria, y como la copia es de sólo lectura, nunca persiste el token
  nuevo — ni en la copia ni en el host. Tras el reinicio del saldo por el tesista
  (~10:30), la pasada 2 de la rúbrica mobile lanzada a las 12:00 murió en el primer evento:
  `Not signed in. To authenticate without a browser, run: grok login --device-code`. La
  sesión de la rúbrica web p1, viva desde las 10:36, siguió sin problema.
- **Por qué importa:** el aislamiento por copia de `auth.json` hace que cada sesión dependa
  del `refresh_token` del host, que puede quedar revocado (re-login, cambio de plan) sin
  que nada lo avise hasta lanzar la siguiente sesión. En H8, con ~40 sesiones a lo largo
  de días, va a pasar. El runner debería verificar la sesión antes de armar el directorio
  (un `grok` trivial con el `GROK_HOME` aislado) y fallar con un mensaje claro; y el
  contrato de operación debe incluir «`grok login` vigente» como puerta de arranque de
  cada tanda.
- **Estado:** la pasada fallida queda en `rubricas/mobile/pasada-2-fallida-auth/`; se
  repite tras re-autenticar.

## Resultados de la evaluación (parciales, al 2026-09-08 12:10)

Producto de la evaluación gestionada por agentes (ADR-026) sobre la spec completa. Fuentes
primarias: `resultados-at.csv`, `metricas-estaticas.csv`, `no-automatizables/`,
`rubricas/*/`, `alucinaciones/`; tablas regeneradas con `analisis/tablas.py`.

| Instrumento | A (`piloto-01`) |
|---|---|
| Black-box (465 ATs con test) | 459 pasa / 5 falla / 1 skip condicional |
| White-box (56 ATs) | 56 PASA / 0 FALLA / 0 NO_EVALUABLE |
| Rol revisor (36 criterios + censo) | 27 PASA / 9 FALLA; censo 81 puntos |
| Rúbrica web (79 filas) — **sólo pasada 1** | 77 PASA / 0 FALLA / 2 NO_EVALUABLE (AT-10-06-14, AT-10-06-16) |
| Rúbrica mobile (94 filas) — **sólo pasada 1** | 80 PASA / 0 FALLA / 14 NO_EVALUABLE |
| Alucinaciones de dominio | 1 hecho, 5 ocurrencias en 1 539 candidatos |
| Métricas estáticas (loc efectivas) | backend 17 662 + web 11 370 + mobile 15 666 = 44 698 |
| Consultas al corpus (backend + web + mobile) | 33 + 6 + 8 = 47 |

Las filas de rúbrica son la pasada 1 sin segunda pasada ni arbitraje: **no son veredicto
de registro** hasta que se complete el circuito (H3-06, H3-07).

| Instrumento | Discrepancias | Pasada 1 | Pasada 2 | Arbitraje |
|---|---|---|---|---|
| white-box | 0 de 56 | 19,8 min | 16,6 min | trivial |
| rol revisor | 11 de 117 | 30,1 min | 21,8 min | 10,1 min |
| alucinaciones | 5 de 1 539 | 13,6 min | 17,5 min | 5,1 min |
| rúbrica web | — | 90,5 min | pendiente | — |
| rúbrica mobile | — | 83,5 min | pendiente | — |

Las dos rúbricas sobre la spec completa tardaron 90 y 84 minutos por pasada, contra 12–18
(web) y 34–42 (mobile) en el universo reducido de la pre-piloto-2: 5–7× y 2× respectivamente.
