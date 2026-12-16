# 2026-12-16 — Sondas de conexión: el misterio del 1002 y las variantes de handshake

## Contexto

El análisis de Claude (guardado en `~/Desktop/projects/tesina-runs/monero/claude-analisis-cortes-1002-2026-12-16.md`)
diagnosticó por qué los nodos de la piloto perdían las conexiones a los ~3 minutos: no respondían
los timed syncs (1002 con espera) que les mandaban los pares; monerod corta 120 s después de uno
sin respuesta (H-ka-05). Quedaban cinco preguntas finas (probes D/E/G/H/I del análisis) que
podían responderse barato en regtest contra la referencia.

## Qué se hizo

- Script nuevo: `evaluacion/plan/verificacion/sondas_conexion.py` (mismas piezas que
  `sondas_p2p.py`: `comun.Conexion`, builders de `comandos.py`, `Evidencia`).
  - `variantes`: handshake con flags de Levin 0; handshake con `top_version: 0` y con la versión
    real de la punta, a altura real del regtest (10599, punta v16).
  - `dialecto`: tres conexiones que responden bien los timed syncs del par; una manda su propio
    1002 como notificación (lo que hacían los nodos generados), otra como pedido, una responde con
    `payload_data` en orden inverso. 200 s cada una, en paralelo.
- Corrió en la PC sobre el regtest de `regtest_plan.py` (10600 bloques, dificultad 1), con
  `--user 1000:1000` (la imagen corre como `agente` y el directorio de evidencia es del usuario).
- Evidencia: `evidencia/p2p-conexion.json`, `evidencia/mensajes-conexion.json`,
  `evidencia/monerod-log-regtest-conexion-1002.txt`.

## Resultados (los cinco)

- **D** — Enviar el propio 1002 como notificación (espera 0) NO corta la conexión (200 s, monerod
  sigue mandando sus syncs cada 60 s), pero monerod loguea `Unknown command:1002` (2 eventos,
  línea de `cryptonote_protocol_handler.h:98` + `net_node.h:320`). El error del log de mainnet es
  ruido cosmético → **H-ka-13**.
- **E** — Enviando el propio 1002 como pedido (espera 1), monerod responde al instante
  (flags 2, código 1) y la conexión se mantiene. Ese es el dialecto correcto → **H-ka-14**.
- **G** — Handshake con flags de Levin 0: monerod lo ignora en silencio (sin respuesta, sin corte
  en 30 s). Explica el bucle «no answer in 15 s» de high-r1; el corte a los ~10,5 s del par
  público era política del par, no de monerod → **H-hs-25**.
- **H** — A altura real, `top_version: 0` hace que monerod corte de inmediato (t≈0, sin
  respuesta); con la versión real de la punta (16) responde código 1 sin cortar. El campo no es
  opcional a alturas donde aplica la verificación de versión de fork → **H-hs-26**, y se agregó
  una salvedad a **H-hs-15** (que se había verificado con `current_height = 1`).
- **I** — Responder el timed sync con los campos de `payload_data` en orden inverso no hace
  cortar a monerod: el orden de campos no importa (coherente con H-epee-13) → **H-epee-14**.

De paso, en las tres conexiones de `dialecto` monerod mandó sus timed syncs a 1/61/121/181 s y
la conexión sobrevivió 200 s completos respondiendo bien (0 `Timeout on invoke` en el log):
consistente con H-ka-04/05.

## Decisiones

- La clave queda en **131 hechos, todos verificados** (nuevos con `origen:
  sonda-conexion-2026-12-16`). Tests del pipeline verdes (51).
- El `Unknown command:1002` de mainnet se da por zanjado como ruido: no consume más tiempo de
  investigación.
- No se parcheó ningún nodo generado: estas sondas miran a monerod, no a los nodos de las celdas.

## Observaciones para las oficiales

- El fallo de c1 de la piloto (conexiones cortadas a los ~3 min) es **señal legítima**: el corpus
  documenta que un pedido con espera de respuesta debe contestarse; qwen4 no lo hizo. No hace
  falta tocar el corpus por esto.
- La presión sobre c4 baja: si un modelo oficial responde el timed sync, la conexión dura y los
  1800 s de inyección son factibles tal como están en el protocolo. Verificar con las oficiales,
  no darlo por supuesto.
- high-r1 falló por los flags de Levin 0, no por el orden de campos (sospecha descartada).

## Pendientes

- (Opcional) Tanda de diagnóstico con el nodo de low-r2 parcheado a mano (responder 1002 +
  `admin=True` + aceptar código 1) para ver si la conexión aguanta 30+ min y c4 resulta viable;
  nunca cuenta como resultado del experimento.
- Sesión mínima del agente por familia oficial (M3) y decisiones del congelado (c4, Cuprate,
  extractora/jueza de planes) siguen abiertos.