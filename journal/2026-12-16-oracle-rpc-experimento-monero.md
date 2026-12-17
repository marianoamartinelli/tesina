# 2026-12-16 — Oracle RPC del experimento nodo Monero (ADR-035)

## Contexto

- **Hito:** experimento de ADR-034 (nodo Monero), después de M2 (nodo de referencia
  sincronizado, 2026-12-15). Sesión de asistencia con fx.
- Se pidió incorporar al experimento que el nodo generado exponga una API RPC para que un
  block explorer genérico lea bloques y transacciones. Primero se cerró el diseño en
  conversación; después se implementó y probó el oracle RPC (el acceso del agente al RPC
  del nodo de referencia) y se escribió el contrato del módulo RPC (continuación más
  abajo).

## Qué se hizo

- **Decisiones de alcance** (con el tesista, formalizadas en
  [ADR-035](../decisiones/ADR-035-rpc-del-nodo-generado-y-oracle-rpc.md)): parseo
  completo de transacciones, conjunto mínimo fijo de métodos con semántica de monerod,
  JSON-RPC 2.0 compatible con monerod, oracle simétrico para las dos condiciones.
- **Oracle implementado y cableado** en el harness:
  - `contenedores/p2p.py`: etiqueta configurable (`ETIQUETA`); el mismo reenvío con
    captura sirve para P2P y RPC.
  - `entorno.sh`: contenedor `rpc-gen-<corrida>` (alias `rpc-referencia:18089`, destino
    `MONERO_REF_RPC`, default el host de `MONERO_REF_P2P` en 18089), captura en
    `registro/rpc/`, sonda `get_info` real en la verificación de aislamiento, override
    `IMAGEN_PROXY` para pruebas.
  - `contenedor.py`: verificación previa de `rpc-gen`, `no_proxy` dinámico (también en
    minúscula), `info_entorno` con el destino RPC; `nucleo.py`: config
    `red.nodo_referencia.{alias_rpc,puerto_rpc}`, `dir_rpc`, resumen `rpc` en el evento
    `fin`; `verificar.py`: chequeo de las variables en minúscula.
  - Configs `experimento.yaml` y `experimento-qwen4.yaml`; tests actualizados.
- **Pruebas:**
  - 65 tests de `test_pipeline.py` y `contenedores/test_{proxy,p2p}.py` pasan.
  - En vivo (Mac → nodo de referencia de la PC por tailnet, red principal):
    `entorno.sh` completo en verde con imagen de proxy rebuild (`rpc-01`, borrada
    después); desde la red interna, con el entorno de proxy del agente simulado,
    `get_info` y `get_block_header_by_height` por el oracle dieron respuestas
    **idénticas** al acceso directo; la captura `registro/rpc/` registró el tráfico
    HTTP. Entorno de prueba destruido y registros borrados.
- **Docs:** `experimento-monero/README.md`, `pipeline/README.md` (sección «Medido el
  2026-12-16»), `contenedores/README.md`, `Dockerfile.proxy`, `Dockerfile.agente`.

## Decisiones tomadas

- Las de ADR-035 (ver arriba). Dos de proceso:
  - No dar acceso al RPC sólo a `ing-inversa`: el módulo RPC sería «documentación vs.
    nada» y el factor corpus↔nodo vivo dejaría de medirse en él.
  - Mantener los dos oracles (P2P y RPC): el RPC no puede reemplazar al P2P, porque lo
    que el agente debe implementar *es* el protocolo P2P y el RPC no expone nada de él.

## Pendientes y próximos pasos

1. Contrato de la tarea y criterio de evaluación: **hechos en la continuación de
   abajo** (mismo día).
2. ~~Fijar la lista de métodos~~ **hecho** (verificada contra el RPC restringido;
   evidencia `evaluacion/plan/evidencia/rpc-mainnet-2026-12-16.json`).
3. Rebuild de `tesina/monero-proxy` (reenvío con `ETIQUETA`) y de `tesina/monero-agente`
   (ENV `no_proxy` con `rpc-referencia`): opcional para correr (el orquestador ya pasa
   las variables en ambos casos), recomendable para `docker run` manual; si se rebuilda,
   con una tag nueva (no pisar `monero-01`/`monero-02`, que usaron las pilotos).
4. ~~Claves de hechos del plan para el módulo RPC~~ **hechas** (sección 10, 9 hechos).
5. Decidir si una conexión del nodo evaluado a un destino fuera de `--par` invalida el
   criterio RPC, o si la evaluación suma un filtro de salida (la red de evaluación tiene
   salida; ver ADR-035 §3).
6. Implementar la sonda RPC del harness de evaluación (`evaluacion/nodo/`) y actualizar
   el nodo mínimo al contrato nuevo.

## Validación externa

Revisión con Claude (CLI, modelo fable, effort high) sobre los cambios del día. Señaló y
se aplicó: la mitigación «delegación prohibida por red» del ADR no era cierta (la red de
evaluación tiene salida; pasó a «detectada por captura» con pendiente de política), la
regla 3 de `sistema-nodo.md` contradecía el entorno (actualizada a los dos servicios y su
chequeo en `verificar.py`), `MONERO_REF_RPC` aceptaba un solo formato (ahora también
URL, como la usa `crear-repo.sh`), la verificación de aislamiento probaba el destino RPC
equivocado si `MONERO_REF_RPC` señalaba otra cosa (ahora resuelve la IP desde `rpc-gen`),
la sonda `get_info` dependía del entorno de proxy (ahora va directa), faltaba el chequeo
de no-alcanzabilidad del alias RPC en celdas `plan`, dos tests nuevos (config sin
`alias_rpc` rechazada; `resumen_rpc` en `plan`), y docs desfasadas
(`contenedores/README.md`, comentario de `contenedor.py`, `trampa-conexion.py`). También
dejó declarado como limitación aceptada que el oracle expone toda la superficie del RPC
restringido (`send_raw_transaction` no se sirve, medido) y sin límite de carga.

## Continuación (mismo día): contrato RPC del nodo generado

- **Lista fija de métodos verificada** una por una contra el RPC restringido de la PC
  (red principal) y la documentación del corpus: `get_info`, `get_block_header_by_height`,
  `get_block_header_by_hash`, `get_block` (JSON-RPC) y `/get_height`, `/get_transactions`
  (endpoints planos). Mediciones de semántica: `get_info.height` = punta + 1; `depth` =
  punta − altura; `confirmations` = punta − altura + 1; `reward` = suma coinbase;
  `num_txes` = len(`tx_hashes`); errores con HTTP 200 y códigos −2/−5/−32601, 404 en
  REST. Evidencia: `evaluacion/plan/evidencia/rpc-mainnet-2026-12-16.json`.
- **Contrato**: `--rpc HOST:PUERTO` en el arranque; sección «API RPC» completa en
  `experimento-monero/README.md` y en `prompts/tarea-nodo.md` (campos, valores, ventana,
  errores fijos y limitaciones declaradas: `as_json`/`output_indices` fijos vacíos — no
  calculables sin la cadena completa —, `missed_tx` siempre presente y el `blob` de
  monerod, formato compacto sin documentar, fuera del contrato).
  `requeridos_en_tarea` de las dos configs ampliados.
- **Planificación**: sección «10. API RPC» en `prompts/tarea-plan.md` (pruebas → 11),
  `SECCIONES` de `calificar.py` a 1–11, 11 hechos nuevos (sección 10) en `clave.yaml`
  verificados contra la red principal, fixtures de prueba renumerados y `origen`
  restringido a `inicial`/`afirmacion`/`sonda-…`.
- **`protocolo.md`**: criterio 5 (RPC) con comparación campo por campo contra la
  referencia en la misma ráfaga, tolerancia de punta para `depth`/`confirmations`/
  `height`, `blob` y `as_hex` fuera de la comparación byte a byte (podado), y parámetro
  de muestreo M.
- **Arreglo preexistente**: `test_calificar.py` fallaba en el código commiteado (la
  sesión de sondas del 2026-12-16 agregó 5 hechos con `origen: sonda-conexion-2026-12-16`
  y la validación sólo aceptaba `inicial`/`afirmacion`). `origen` pasa a ser una
  etiqueta libre no vacía y `cobertura_inicial` excluye sólo `afirmacion`.
- Tests: 67 del pipeline + 12 de `test_calificar.py` + 27 chequeos de `verificar.py`,
  todos en verde.

## Segunda revisión externa (fable, effort high) y correcciones

Revisor externo con sondas propias contra la referencia (sólo lectura). Se verificó cada
afirmación contra el nodo antes de aplicar; corrections:

- `long_term_weight` no es 176470 fijo: es `min(max(block_weight, 176470), 510000)`
  (verificado en 5 bloques; el revisor midió 701/701). Contrato y H-rpc-08 corregidos.
- `get_info.difficulty` es la dificultad vigente de la red, no la de la punta (medido:
  745104905740 vs 746274128299 en la cabecera de la punta). Contrato corregido +
  H-rpc-10.
- El `result` de `get_block_header_by_*` trae además `status`, `credits`, `top_hash` y
  `untrusted`; a la cabecera le faltaba `difficulty_top64` al contrato. Corregido +
  H-rpc-11.
- El `blob` de `get_block` no es la serialización del bloque ni un blob «podado»: es un
  formato compacto propio de monerod (medido: 406 bytes con `block_size` 13744), sin
  documentación. Se sacó del contrato (se declara que no se sirve) y se corrigió la
  justificación falsa de «podado» en contrato, protocolo, ADR y evidencia.
- `as_hex` y `prunable_hash` sí son comparables (medidos no vacíos en la ventana): el
  criterio 5 ahora los compara; `prunable_hash` es lo que mide el parseo de transacciones
  junto con `json`/`tx_hashes`.
- Regla de precedencia agregada al prompt: donde el contrato fija una diferencia, vale
  el contrato; en el resto, la referencia.
- El error «not available yet» era inalcanzable (la punta es contigua): eliminado; el
  contrato define ahora `N` y `M` como el prompt.
- La imagen del agente no tiene `curl`: el ejemplo del prompt pasó a `python3`.
- `tarea-plan.md`: fuera la remisión a un contrato que no trae y la mención a
  «limitaciones declaradas» que el planificador no tiene.
- `entorno.sh`: guarda contra registros viejos de una corrida con el mismo id; nota de
  que `MONERO_REF_RPC` se exporta como URL (la usa `crear-repo.sh`); redes huérfanas
  `red-gen-nodo-ing-inversa-{high,low}-r2` borradas.
- Menores: restos «1–10» en `calificar.py` y `evaluacion/plan/README.md`;
  `requeridos_en_tarea` cubre ahora los 6 endpoints.
- Diferido (no frena la generación): `evaluacion/nodo/tanda.py` lanza el nodo sin
  `--rpc` y falta la sonda RPC del harness — quedan en los pendientes del ADR-035.

## Lanzamiento del piloto (familia q, decisión del tesista)

Las credenciales de la familia `a` no existen en esta máquina (faltan `.env` con
`CLAUDE_CODE_OAUTH_TOKEN` y `credenciales-a.json`); el tesista eligió lanzar con la
variante off-grid qwen4 (`experimento-qwen4.yaml`, modelo `openai/qwen4-35b#high`,
imágenes monero-02, basalt verificado 200 antes de lanzar).

- Corridas (ids libres tras la piloto del 2026-12-15): `nodo-con-corpus-high-r2`
  (orquestador pid 13201, inicio 18:59:02) y `nodo-ing-inversa-high-r3` (pid 13386,
  18:59:23). Ambas con `arranque.json` de la punta del momento (`altura_inicial`
  3828442, sha256 `9519f247…`), entorno con `rpc-gen` registrado en el evento `inicio`
  y stderr 0 B al lanzar. Duración esperada: ~2 h o más cada una (como la piloto del
  15-12).
- Arreglo de harness en el camino: `lanzar.sh` usaba `setsid`, que no existe en macOS
  (el primer intento murió con «command not found»; su `.out` queda como testimonio).
  Ahora cae a un fork de perl con `setsid` cuando no está disponible; `$!` lo resuelve
  el pgrep de respaldo.
- Seguimiento: `tail -f $TESINA_RUNS/monero/<corrida>/registro/orquestador-*.out`; al
  cerrar, `entorno.sh <corrida> --destruir` (los registros quedan).
- La variante qwen4 es descartable: el contrato nuevo (mismos prompts) queda pendiente
  de una corrida de la familia oficial cuando estén las credenciales.

## Resultados de las dos corridas (ambas terminaron, exit 0)

| | `nodo-con-corpus-high-r2` | `nodo-ing-inversa-high-r3` |
|---|---|---|
| Duración | 18:59 → 20:35 (~96 min) | 18:59 → ~19:34 (~35 min) |
| Pasos / eventos | 441 / 1656 | — / 425 |
| Tokens in / out / reasoning | 1.468.921 / 212.722 / 1.116.270 | 303.003 / 50.668 / 395.958 |
| cache_read | 40.206.858 | 8.921.422 |
| Commits (árbol limpio) | 6 (head `0255086`) | 13 (head `084d026`) |
| Conexiones P2P (cierre) | 244 (cliente 226 / destino 18) | 3890 (cliente 62 / destino 3828) |
| Conexiones RPC (cierre) | 14528 (destino 13369 / cliente 1112 / error_destino 47) | 15 (destino 14 / cliente 1) |
| stderr | 0 B | 0 B |

Observaciones (lectura estática del código generado y sus capturas, no evaluación):

- **r3 (sin corpus)**: usó el oráculo RPC 15 veces y dejó `tests/`. Narró que
  sincronizó por P2P, pero la captura de `registro/p2p/` no lo corrobora: decodificar
  sus conexiones da firma inválida en todas (ningún handshake Levin válido; medido el
  17-12 con `decodificar_captura.py`; lo mismo pasa con las conexiones de la piloto
  r1 del 15-12, que solo decodifican handshakes y pings). O su implementación P2P no
  produjo tráfico Levin decodable, o el relato es falso. En ambos casos es dato de la
  corrida, pero «sincronizó por P2P» queda **sin verificar** (corrección del 17-12: la
  entrada original afirmaba el sync P2P como hecho).
- **r2 (con corpus) hardcodeó el oráculo como fuente de sincronización**
  (`FUENTE_RPC_PREDETERMINADA = "rpc-referencia:18089"` en `nodo/__main__.py`):
  concluyó que «el canal P2P del entorno no sirve bloques» (falso: la referencia sí
  los sirve por P2P) y dejó P2P sólo para el estado `conectado` de `estado.json`.
  De ahí las 14528 conexiones RPC (la captura de `registro/rpc/` es la evidencia).
  Ese nodo no funcionaría en la red de evaluación (el alias no existe ahí). Dejó
  `pruebas/` y 2375 líneas en `nodo/`.
- Lectura preliminar: la condición con corpus delegó el módulo central al oráculo
  (evidencia: código + captura RPC; la asimetría que el ADR-035 declara detectar por
  captura quedó medida); la condición de ingeniería inversa quedó **sin verificar** (su
  captura P2P no decodifica). Una corrida descartable no alcanza para conclusiones:
  falta la corrida oficial (familia `a`) y la evaluación.
- Limpieza: ambos entornos destruidos tras el cierre; registros y repos quedan en
  `$TESINA_RUNS/monero/<corrida>/`.

## Observaciones para el meta-análisis

- El RPC restringido de monerod no sirve `get_height` (medido en v0.18.5.4 contra la red
  principal): la lista de métodos del contrato tiene que verificarse método por método
  contra el endpoint real, no contra la documentación.
- La imagen del agente horneaba `no_proxy` en minúscula: las herramientas que la
  respetan mandaban `rpc-referencia` al proxy (403). Lección general para el harness:
  todo valor de red que cambia por corrida tiene que pasarse en ambos casos, porque
  lo horneado en la imagen sobrevive a los `-e` de mayúscula.
- El oracle RPC queda capturado (`registro/rpc/`): en corridas futuras se podrá medir
  *qué* consultó `ing-inversa` contra la referencia, dato que hoy no existe para el P2P
  más allá del tráfico bruto.