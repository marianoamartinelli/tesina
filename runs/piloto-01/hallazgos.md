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
