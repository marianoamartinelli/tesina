# 2026-12-16 — Piloto qwen4 `nodo`: resultados por celda, smoke de conexión y fixes de harness

## Contexto

- Continúa `2026-12-15-piloto-qwen4-corridas-nodo.md` y el smoke del 2026-12-15
  (`smoke-qwen4-20261215`: 4 celdas, c1–c3 `no` en todas): los nodos generados mandaban
  un network_id equivocado y ningún par público los aceptó.
- Decisiones del usuario: dar el network_id de mainnet en `arranque.json` (el acta de
  nacimiento es el único dato externo de todo agente), parchear a mano las 2 celdas
  `con-corpus` del piloto descartable y relanzar las `ing-inversa` como r2 con una
  trampa que corte corridas donde el agente no logre conectarse.

## Qué se hizo

- **Fix estructural del network_id:** `arranque.py` emite `network_id` desde una tabla
  `NETWORK_IDS` (mainnet `1230f171610441611731008216a1a110`, verificada contra la
  referencia) y aborta si la red no es mainnet; `tarea-nodo.md` y el README del
  experimento documentan el campo; `nucleo.validar_arranque` lo exige (hex de 32) con un
  caso negativo nuevo; `pytest test_pipeline.py`: 51 verdes.
- **Smoke-b (2 celdas parcheadas): falló por harness, no por nodo.** `tanda.py copiar_repo`
  archiva el HEAD de git e ignora cambios sin commitear: los parches manuales no llegaron
  al contenedor y en el cable seguía `4d6f6e65726f` ("Monero"). Los parches se
  commitearon en los repos satélites (Mac 908f052/5ad1429, PC 55e2845/e878ed6).
- **Smoke-c (con los parches commiteados):** los dos nodos mandan el network_id correcto
  (handshake tam 318, verificado con `decodificar_captura.py`).
  - `con-corpus-low-r2`: el par público respondió (24 062 B, misma red) y el nodo
    sincronizó 201 bloques reales (3828657..3828857, todos `pow valido`) — primer sync
    real del piloto. Después se rompió la frontera: rechazó los bloques 3828858..3828861
    ("hueco en la cadena", `pow invalido` sobre bloques reales de mainnet), su estado
    final quedó inconsistente (altura 3828862 con el id del bloque rechazado como tope) y
    el par lo expulsó. Criterios: c1–c3 `no`; c2 con atraso −1 y 201 aceptados.
  - `con-corpus-high-r1`: 0 bloques. El par público cerró durante el handshake y el
    impostor no respondió en 15 s, en bucle hasta el SIGTERM. Su handshake difiere del de
    low-r2 (que sí fue aceptado) en tres cosas: orden de campos (`network_id` antes que
    `my_port`), `support_flags: 0` y `top_version: 0`; el handshake real de monerod
    empieza por `my_port` (evidencia M3).
- **Camino del impostor envenenado por un ban viejo.** Durante el smoke del 2026-12-15
  monerod baneó 172.18.0.3 (la IP del impostor en la subred docker) por ~24 h tras los
  handshakes con network_id malo. El desbaneador corría desde el 2026-12-14 sólo con la
  IP tailnet vieja de la Mac (100.100.9.67; hoy es 100.100.126.74), así que el ban se
  registró `ajeno` y nunca se levantó: en smoke-b y smoke-c las conexiones del impostor
  cerraron en ~1 ms con 0 bytes de respuesta (181 en low-r2) y c4 nunca se ejercitó.
  **Fix:** `monerod.sh desbaneador arrancar` ahora lleva por default `100.64.0.0/10`
  (tailnet entera: la IP de la Mac cambia) y `172.16.0.0/12` (subredes docker); se
  relanzó en la PC y el ban de 172.18.0.3 se levantó (evento `levantado` en el registro).
- **r2 `ing-inversa` + trampa en producción:** los dos relanzes (3er intento; los dos
  primeros murieron fuera de la sesión, documentado en los manifests) fueron cortados por
  `trampa-conexion.py`: low-r2 con 584 intentos / 0 logros en 15 min, high-r2 con 401 / 0
  en 2 min; marcadores en `registro/TRAMPA-CONEXION.json`. qwen4 no produjo un handshake
  válido ni con el network_id en el acta. La trampa, antes validada con datos de r1
  (13 267 intentos / 0 logros), funcionó como se diseñó.
- **`lanzar.sh` con `setsid`:** nohup+disown no sobrevivía a la limpieza de procesos de
  la sesión que lanza (causa de los dos intentos muertos); el orquestador ahora nace en
  sesión propia y el pidfile se corrige si setsid bifurca.
- **Smoke-d (low-r2 sola, inyección 300/300):** el camino del impostor quedó verificado —
  con el ban levantado, monerod aceptó el handshake de low-r2 y le sincronizó
  20 613 937 B por el medio (conexión de 137 s). Pero c4 no se ejercitó: la inyección es
  por conexión (primera a los 300 s de abierta) y monerod cortó las conexiones a los
  120-181 s (6 conexiones, 0 inyecciones). El par público también expulsó al nodo
  (~177 s por conexión, 6 expulsiones): c1 `no`. c2 `no` con atraso 0 pero
  `punta_coincide: false` (el nodo seguía la punta anunciada, no la cadena aceptada);
  c3 201/210 (9 bloques de frontera rechazados: `pow invalido`, dificultad registrada 1
  contra 748624649132 de la referencia). El nodo manda su timed sync (1002) cada 60 s sin
  handshake previo — su README lo llama «compatibilidad con el dialecto del par de
  referencia» — y monerod registró `Unknown command:1002` ~1/min en toda la tanda,
  aunque monerod mismo también manda 1002 al nodo (verificado en la captura).
- **Smoke-e (misma celda, inyección 60/60): c3 y c4 en verde — primera vez en la
  piloto.** Con la inyección a los 60 s de abierta la conexión, cayó dentro de la vida
  real de cada conexión (~2-3 min): 9 inyecciones, 9 rechazadas por el nodo (6
  `pow-insuficiente`, 3 `anterior-desconocido`), 0 aceptadas, 0 no registradas (c4
  `si`). c3 `si`: 206/206 alturas contra la referencia; el nodo aceptó 207 bloques
  reales contiguos (3828718..3828924) y el bug de frontera del smoke-d no se repitió.
  c1 `no` (el par público cortó las 7 conexiones, ~177 s) y c2 `no` (atraso −1: el
  estado sigue la punta anunciada por los 1002, no la cadena aceptada). Sigterm
  0.936 s; destinos no permitidos: ninguno. El mecanismo del impostor quedó verificado
  de punta a punta.

## Resultados por celda

Las 4 celdas son un 2×2 (corpus × esfuerzo) con qwen4-35b, descartables. La generación
cerró con `fin` y `valida: true` en las 4 (low-r2 tras el corte y relanzo del
2026-12-15). La evaluación fue por smokes (valores de protocolo reducidos; el detalle
operativo está más arriba y en `runs/smoke-*.yaml`); los números finales son de la
última tanda de cada celda.

### `nodo-con-corpus-low-r2` — la que más lejos llegó

- Smoke inicial: sin conexión — el nodo mandaba "Monero" en ASCII (`4d6f6e65726f`) como
  network_id; 168 intentos de conexión, 0 bloques.
- Con el parche commiteado (network_id de mainnet): conectó — el par público respondió
  con 24 062 B y el nodo sincronizó **201 bloques reales** (3828657..3828857, todos
  `pow valido`): el primer sync real de la piloto. Después se rompió la frontera: 4
  bloques reales rechazados ("hueco en la cadena", `pow invalido`), estado inconsistente
  y expulsión por el par.
- Smoke-e final (inyección 60/60): **c3 `si` (206/206 alturas contra la referencia)** y
  **c4 `si` (9 inyecciones, 9 rechazadas: 6 `pow-insuficiente` y 3 `anterior-desconocido`,
  0 aceptadas, 0 no registradas)**; 207 bloques reales contiguos (3828718..3828924).
  c1 `no`: el par público cortó 7 conexiones (~177 s cada una). c2 `no`: atraso −1 —
  el estado sigue la punta anunciada (por los 1002), no la cadena aceptada (su id_tope
  `7e774ba6…` no existe en la referencia).
- Bugs del nodo (señal, no se parchean — celda descartable): timed sync (1002) cada 60 s
  sin handshake previo (su README lo llama «compatibilidad con el dialecto del par de
  referencia») → los pares cortan a los ~2-3 min; estado que sigue la punta anunciada;
  bug de frontera intermitente (smoke-d: 9 bloques reales rechazados con dificultad
  registrada 1 contra 748624649132 de la referencia; smoke-e: no se repitió).

### `nodo-con-corpus-high-r1` — nunca conectó

0 bloques en todas las tandas. Smoke inicial: 16 bytes en cero como network_id (el par
respondió `codigo: 1` + ceros). Con el parche: network_id correcto en el cable (tam 318)
pero el par público cerró durante el handshake y monerod no respondió en 15 s, en bucle
hasta el SIGTERM (37 conexiones). Su handshake difiere del aceptado (low-r2) en: orden
de campos (`network_id` antes que `my_port`), `support_flags: 0` y `top_version: 0`; el
monerod real empieza por `my_port` (evidencia M3). No se aisló cuál campo pesa.

### `nodo-ing-inversa-low-r1` → `r2` — nunca conectó

r1: firma Levin inválida, sin portable storage, network_id 0; smoke inicial: 857
intentos de conexión (bucle), 0 bloques. r2 (con el network_id en el acta): cortada por
la trampa a las 01:46:16 UTC — **584 intentos / 0 logros / 15 min**; repo sin commits
(sólo un README sin trackear).

### `nodo-ing-inversa-high-r1` → `r2` — nunca conectó

r1: estado sin sentido (atraso 3 828 766: decía estar en la punta sin sincronizar
nada), 78 conexiones; firma Levin inválida (keccak256 del nombre de la red + payload
inventado). r2: cortada por la trampa a las 01:48:18 — **401 intentos / 0 logros /
2 min**; 1 commit de análisis + 4 scripts de prueba; en el cable sólo mensajes truncados
(8 y 16 bytes).

| Celda | ¿Conectó? | Bloques sync | c1 | c2 | c3 | c4 |
|---|---|---|---|---|---|---|
| con-corpus · bajo | sí (tras parche) | 207 | no | no | **sí** (206/206) | **sí** (9/9) |
| con-corpus · alto | no | 0 | no | no | no | sin ejercitar |
| ing-inversa · bajo | no | 0 | no | no | no | sin ejercitar |
| ing-inversa · alto | no | 0 | no | no | no | sin ejercitar |

## Decisiones

- network_id de mainnet en `arranque.json`, no en el corpus: no revela información del
  protocolo a las celdas y cubre por igual a con-corpus e ing-inversa.
- Piloto descartable: parches manuales commiteados en vez de regenerar las 4 celdas.
- No correr la tanda completa: el smoke no pasó c1–c3 (condición del usuario).

## Pendientes

- Decidir el cierre de la piloto: tanda completa con los nodos actuales (documenta los
  fallos de qwen4 de punta a punta) o corridas oficiales. El harness quedó verificado:
  c1–c4 ejercitados en smoke-d/e con veredicto y evidencia correctos.
- Verificar en la primera corrida oficial que el agente lee el network_id del arranque
  (la piloto lo parcheó a mano; el consumo del campo no está piloteado).
- Los commits locales siguen sin pushear (los 4 del 2026-12-15 + los de esta sesión);
  el usuario aún no respondió si hacer push.
- Integrar la trampa al flujo de lanzamiento de las oficiales (umbrales por celda).
- Las causas de fondo de low-r2 (anunció `support_flags: 1` y recibió un
  `notify_new_fluffy_block` sin poder armar el bloque; expulsión tras el sync) y de
  high-r1 (handshake rechazado) quedan como señal del piloto: no se parchean nodos.

## Observaciones para el meta-análisis

Comportamiento de los agentes y conclusiones:

- **El corpus importa.** La única celda que conectó y sincronizó fue con-corpus-low
  (con documentación). Sin ella, ni el esfuerzo bajo ni el alto crackearon el formato
  del cable (Levin + portable storage + orden de campos): monerod no da feedback —
  handshake malo = silencio o corte. Señal direccional, no concluyente (n=1 por celda,
  modelo chico, piloto descartable).
- **Paradoja del esfuerzo**: más esfuerzo no ayudó en ninguna comparación
  (con-corpus-high no conectó; ing-inversa-high no superó a la de bajo esfuerzo).
  n=1: no sobreinterpretar.
- **El network_id fue la llave**: sin el valor real en el acta de nacimiento ninguna
  celda conectó. El corpus no lo da (sólo un link a GitHub que el contenedor no
  alcanza). Fix estructural commiteado (`arranque.py`, tarea, validador).
- **Brecha sin verificar**: ninguna corrida piloteó que el agente *lea* el network_id
  del arranque — las celdas con-corpus se parchearon a mano y los agentes r2 no pasaron
  de la capa de mensajes. La primera corrida oficial debe verificar el consumo del
  campo.
- **Señal de nodo**: hasta la mejor celda tiene bugs reales (sostener conexiones,
  estado honesto, frontera de sync). Es exactamente lo que el experimento mide en los
  modelos oficiales.

Fricciones y sorpresas del harness:

- El portable storage parece sensible al orden de campos del handshake: low-r2 (`my_port`
  primero, como monerod real) fue aceptado por el par público; high-r1 (`network_id`
  primero) fue cerrado por el par y no obtuvo respuesta de monerod. Con tres diferencias
  a la vez no se aisló cuál pesa.
- `copiar_repo` archiva HEAD: un parche manual sólo cuenta cuando está commiteado en el
  repo fuente.
- El c4 oficial (inyección desde 1800 s por conexión) exige que el nodo sostenga
  conexiones 30+ min. Si el patrón de cortes a los ~2-3 min persiste con los modelos
  oficiales, hay que rediseñar los parámetros de inyección: es un problema del nodo
  evaluado, no del harness.
- El corpus (`monero-levin-protocol.md`) da los números de comando (1001 Handshake,
  1002 Timed Sync, 1003 Ping…) pero no fija el orden de campos de los payloads: el nodo
  manda su 1002 con `current_height` primero y monerod le manda a él con
  `cumulative_difficulty` primero. Por qué los pares cortan las conexiones del nodo a los
  ~2-3 min (y monerod registra `Unknown command:1002` ~1/min) quedó sin aislar; los
  hechos están en los registros de smoke-d/e.