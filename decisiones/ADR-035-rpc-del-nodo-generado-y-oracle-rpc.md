# ADR-035 — Módulo RPC del nodo generado y oracle RPC en el desarrollo

- **Estado:** **Aceptado** (decidido con el tesista el 2026-12-16)
- **Fecha:** 2026-12-16
- **Amplía a:** ADR-034 (alcance y entorno del experimento de nodo Monero). No lo
  reemplaza: sus factores, celdas y criterios de red siguen igual.

## Contexto

El nodo generado debe poder alimentar a un block explorer genérico: además de sincronizar
y validar, tiene que exponer una API RPC para leer información de bloques y
transacciones. Esto cambia el contrato de la tarea (módulo nuevo) y trae dos preguntas de
diseño: qué tan lejos llega el alcance de transacciones y de qué fuente dispone cada
condición de contexto para aprender la API.

Hechos medidos que condicionan el diseño:

- El corpus (`con-corpus`) ya incluye la documentación completa del daemon RPC de monerod
  (`corpus/documentos/monerodocs-monerod-rpc.md`, JSON-RPC 2.0).
- El RPC restringido del nodo de referencia (puerto 18089) sirve `get_info` y
  `get_block_header_by_height`, pero **no** `get_height` (devuelve `Method not found`,
  medido el 2026-12-16 contra la red principal).
- Un oracle RPC es consultivo (respuesta exacta a cada consulta, sin necesidad de
  implementar nada para sondearlo); el oracle P2P es conductual (solo se observa lo que
  el par responde a mensajes que el agente ya sabe armar). La ingeniería inversa sobre
  RPC es más accesible que sobre P2P.

## Decisión

### 1. Alcance del módulo RPC del nodo generado

- **Parseo completo de transacciones**: el nodo parsea las transacciones de los bloques
  que valida y responde con contenido real (no sólo datos derivables de la cabecera).
- **Conjunto mínimo fijo de métodos** con la semántica y el formato de monerod: la lista
  exacta queda fijada en el contrato del nodo (`experimento-monero/README.md`) y tiene
  que ser servible por el RPC restringido del nodo de referencia (el oracle y la
  evaluación comparan contra él).
- **JSON-RPC 2.0 compatible con monerod**: mismo formato que documenta el corpus, el que
  usan los explorers reales.

### 2. Oracle RPC simétrico en el desarrollo

Ambas condiciones (`con-corpus` e `ing-inversa`) alcanzan el RPC del nodo de referencia
en su red de desarrollo: `rpc-gen-<corrida>` reenvía sólo a `MONERO_REF_RPC` (default: el
host de `MONERO_REF_P2P` en 18089), con alias `rpc-referencia:18089` y captura en
`registro/rpc/` (mismo formato que la captura P2P). Sin esto, el módulo RPC sería
«documentación vs. nada» y el factor corpus↔nodo vivo dejaría de medirse en él.

### 3. Mitigaciones de la asimetría del oracle

- **La delegación en runtime se detecta por captura, no se bloquea por red:** la red de
  evaluación tiene salida y el nodo generado comparte el espacio de red del contenedor
  de captura, así que alcanza el RPC de la referencia; lo que existe es detección
  posterior (los criterios de evaluación miran conexiones a destinos fuera de `--par`).
  La red de desarrollo sí tiene el oracle a propósito, y `registro/rpc/` registra todo
  lo que el agente consultó. Pendiente: decidir si una conexión a un destino fuera de la
  lista invalida el criterio RPC, o si la evaluación suma un filtro de salida.
- **El oracle expone toda la superficie del RPC restringido:** `rpc-gen` reenvía TCP
  crudo, así que el agente ve lo que el RPC restringido de la referencia sirve (incluidos
  endpoints binarios; medido el 2026-12-16: `send_raw_transaction` no se sirve) y no hay
  límite de carga hacia la referencia, que es compartida. Limitación aceptada: la lista
  fija acota lo que el nodo generado debe implementar y la captura registra lo que se
  consultó.
- **Asimetría declarada:** en la tesis se declara que el módulo RPC es más accesible
  para `ing-inversa` que el módulo P2P (oracle consultivo vs. conductual); el contraste
  corpus↔nodo vivo no pesa igual en los dos módulos.
- **Lista servible por la referencia:** ningún método entra a la lista fija si el RPC
  restringido de la referencia no lo sirve (ver el hecho medido de `get_height`).

## Implementación (estado al 2026-12-16)

Hecho y probado:

- El oracle en el harness: `rpc-gen-<corrida>` en `entorno.sh` (reutiliza
  `contenedores/p2p.py` con `ETIQUETA=rpc`), verificación de aislamiento con sonda
  `get_info` real, capturas en `registro/rpc/`, verificación previa y registro de sesión
  (`contenedor.py`, `nucleo.py`), configs y tests. Probado el 2026-12-16 en la Mac
  contra el nodo de referencia de la PC (red principal): verificaciones en verde,
  respuestas idénticas por el oracle y en acceso directo, tráfico HTTP capturado.
- Corrección de un fallo de proxy heredado de la imagen del agente (`no_proxy` en
  minúscula sin el alias RPC): el orquestador pasa ahora también las variables en
  minúscula; `Dockerfile.agente` actualizado (requiere rebuild, opcional para correr).

Hecho (contrato y protocolo):

- Lista fija de métodos, verificada una por una contra el RPC restringido de la
  referencia el 2026-12-16 (evidencia en `evaluacion/plan/evidencia/rpc-mainnet-2026-12-16.json`):
  `get_info`, `get_block_header_by_height`, `get_block_header_by_hash` y `get_block`
  (JSON-RPC en `/json_rpc`), `/get_height` y `/get_transactions` (endpoints planos).
  `get_height` no es un método JSON-RPC (es un endpoint fuera de `/json_rpc`);
  `send_raw_transaction` no se sirve.
- Contrato de la tarea: módulo RPC en `prompts/tarea-nodo.md` y en el contrato de
  `experimento-monero/README.md` — flag `--rpc HOST:PUERTO`, lista fija con campos y
  valores, ventana (de `altura_inicial` a la punta), errores fijos (códigos −2, −5,
  −32601, 404 REST) y limitaciones declaradas (`as_json` y `output_indices` fijos
  vacíos: no son calculables sin la cadena completa; `missed_tx` siempre presente; el
  `blob` de monerod — formato compacto sin documentar — no se sirve). El contrato se
  corrigió tras una segunda revisión externa con sondas contra la referencia: la regla
  `long_term_weight = min(max(block_weight, 176470), 510000)` (no un 176470 fijo),
  `get_info.difficulty` es la dificultad vigente (no la de la punta), el `result` de
  las cabeceras trae además `status`/`credits`/`top_hash`/`untrusted`, y `as_hex` y
  `prunable_hash` sí son comparables.
- Criterio 5 (RPC) y parámetro de muestreo M en `protocolo.md`: comparación campo por
  campo contra la referencia en la misma ráfaga; `depth` y `confirmations` validados
  contra la punta del propio nodo; `json` comparado parseado; `as_hex` y
  `prunable_hash` comparados (éste último es lo que mide el parseo de transacciones,
  junto con `json` y `tx_hashes`).
- Experimento de planificación: sección «10. API RPC» en `prompts/tarea-plan.md` (las
  pruebas pasan a la 11), `SECCIONES` de `calificar.py` ampliada, y 11 hechos de la
  sección 10 en `evaluacion/plan/clave.yaml` verificados contra la red principal.

Pendiente:

- Implementación del harness de evaluación: sonda RPC en `evaluacion/nodo/`, arranque
  del nodo con `--rpc` en `tanda.py` (hoy lo lanza sin el flag y un nodo que lo exija
  muere al arrancar) y nodo mínimo actualizado al contrato nuevo (el de 627 líneas no
  sirve RPC).
- Decidir si una conexión del nodo evaluado a un destino fuera de `--par` invalida el
  criterio RPC, o si la evaluación suma un filtro de salida (§3, primer punto).
- Rebuild de `tesina/monero-proxy` (reenvío con `ETIQUETA`) y de `tesina/monero-agente`
  (ENV `no_proxy` con `rpc-referencia`): opcional para correr (el orquestador sobreescribe
  las variables de proxy en mayúscula y minúscula), recomendable para `docker run`
  manual y para que la etiqueta del reenvío coincida; si se rebuilda, con una tag nueva
  (no pisar `monero-01`/`monero-02`, que usaron las pilotos).

## Consecuencias

- La tarea crece: parsear transacciones es un módulo nuevo y sube la dificultad de las
  celdas `low`; eso es dato del experimento, no un defecto.
- El nodo generado sólo tiene bloques desde `altura_inicial`: las consultas RPC fuera de
  esa ventana deben devolver un error fijo (lo fija el contrato), y la evaluación sólo
  consulta dentro de la ventana.
- Sin mempool: el nodo no retransmite transacciones, así que los métodos de pool quedan
  fuera de la lista.