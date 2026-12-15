# 2026-12-15 — M3: sondas de la clave de planes y dificultad en la red principal

## Contexto

- **Hito:** M3 (verificación en red principal), experimento de ADR-034. Continúa la
  entrada de cierre de M2 del mismo día.
- Sesión de asistencia con fx (Mac); las sondas corrieron en la PC contra el `monerod` de
  referencia sincronizado (`127.0.0.1`, nunca nodos públicos, como pide el procedimiento).
- Antes de las sondas se preparó la piloto qwen4 (decisión del tesista: corrida
  descartable sólo con qwen4; los modelos de frontera después).

## Qué se hizo

- **Sondas de la clave en la red principal** (imagen `tesina/monero-nodo:nodo-01`
  construida en la PC el mismo día, amd64; sondas dentro con `--network host`):
  - Handshake: el `network_id` de mainnet coincide con la clave (H-hs-03). Los campos de
    `local_peerlist_new` y el orden de bytes de `m_ip` (H-hs-20) se partieron según su
    procedimiento en H-hs-21..24: `adr` (tipo 12, con `addr` de `m_ip` tipo 6 y `m_port`
    tipo 7, y `type` tipo 8), `id` (tipo 5), `rpc_port` (tipo 7), y `m_ip` se lee
    little-endian (la lectura `le` coincide con `/get_peer_list`, la `be` no).
  - Bloques (`mainnet.py bloques`, 42 alturas): el bloque 202612 tiene el id del valor de
    la clave y la regla general no lo reproduce (H-id-11); la punta 3828512 es versión
    [16, 16] (H-val-11); las 40 alturas recientes 3828472–3828511 dan
    `id_calculado = id_rpc`, entre bloques con 4, 5, 10, 114 y 164 txs (H-id-09).
  - Dificultad (`dificultad.py`, 3827512–3828512): 1001 evaluadas, variante `monero` con
    0 diferencias (H-dif-10); las demás variantes fallan, los datos fijan cada paso.
  - Dificultad acumulada (handshake y `dificultad-acumulada` enseguida, misma punta):
    `top64 = 0` y `0 × 2^64 + 742607876446744692` igual al
    `wide_cumulative_difficulty` del RPC (H-dif-11).
  - Dificultad del nodo mínimo (`verificar_dificultad.py`, misma ventana): 1001 iguales,
    0 distintas (ítem «dificultad del nodo mínimo contra la referencia» de M3).
- **`clave.yaml`:** los 7 hechos `pendiente` cerraron; H-hs-20 partido en cuatro (126
  hechos en total). Todos `verificado` con evidencia de mainnet;
  `calificar.py validar_clave` (provisional) sin errores. No congelada: la congelación es
  el paso 6 del procedimiento de evaluación, después de extraer y juzgar.
- **Evidencia:** 6 archivos en `plan/evidencia/` (handshake con y sin `--rpc-completo`,
  dificultad-acumulada, bloques, dificultad en csv y json), traídos de la PC.
- **Pipeline para la piloto qwen4:** `verificar.py` con la variante
  `experimento-qwen4.yaml`: 25/27, sólo las 2 fallas documentadas como esperadas
  (`celdas.las-8`, `celdas.familias-y-esfuerzos`). Docker de la Mac y las imágenes
  `monero-agente`/`monero-proxy` `monero-02` listos.
- **Documentación:** `nodo_minimo/README.md` al día (la dificultad en mainnet pasó a
  Resultados; la línea salió de Sin verificar).

## Decisiones tomadas

- Partir H-hs-20 según su procedimiento (la clave pasa de 123 a 126 hechos). Queda
  registrado acá; la clave no está congelada.
- `dificultad.py` dentro del contenedor necesita `--user` para escribir en `evidencia/`
  (la imagen corre como uid 1001 y el directorio es de 1000).

## Pendientes

- M3 con las familias oficiales: sesión mínima del agente por familia (a: Opus 5.5,
  b: GPT 6.2) en su contenedor. El `arranque.json` real lo genera `crear-repo.sh` contra
  la referencia en cada corrida.
- Piloto qwen4: celdas `nodo-*` (M2 cerrado; `plan-q-*` ya corrieron el 2026-12-14).
- Congelar la clave tras los pasos 2–5 del procedimiento de evaluación.

## Observaciones para el meta-análisis

- La dificultad por bloque en la ventana de 1000 bloques va de 725 703 272 775 a
  790 379 114 261; la acumulada (7.4×10^17) no supera 2^64, así que `top64` midió 0. El
  hecho H-dif-11 queda verificado en ese régimen; si la acumulada crece hasta superar
  2^64, el valor medido cambiaría y, una vez congelada la clave, eso exigiría una versión
  nueva.
- Algunas entradas de `local_peerlist_new` traen campos extra además de los tres
  canónicos (`pruning_seed`); no se hizo hecho de ello (es variabilidad del dato, no del
  protocolo) y se anota acá.
- La variante `con_genesis` de `dificultad.py` también dio 0 diferencias: el génesis no
  entra en la ventana de 1000 bloques, ese paso del algoritmo no lo fijan estos datos
  (quedó fijado en regtest con la cadena minada).