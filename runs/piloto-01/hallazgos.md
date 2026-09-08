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
