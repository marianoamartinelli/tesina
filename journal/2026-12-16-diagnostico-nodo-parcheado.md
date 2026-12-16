# 2026-12-16 — Tanda de diagnóstico: el nodo parcheado pasa c1-c4 y el c4 oficial es viable

## Contexto

Las sondas del día (`2026-12-16-sondas-conexion-1002.md`) cerraron el mecanismo: el nodo de la
piloto perdía las conexiones porque no respondía los timed syncs entrantes. Quedaba una pregunta
de diagnóstico antes de las oficiales: **si un nodo hiciera todo bien, ¿la conexión aguanta 30+
min y el esquema oficial de c4 (inyección desde los 1800 s de conexión, cada 600 s) resulta
viable?** El usuario autorizó correr la tanda de diagnóstico con el repo de `low-r2` (la celda
que más progressede la piloto) parcheado a mano. Regla de oro: este nodo nunca cuenta como
resultado del experimento — mide nuestro parche, no el del modelo (`oficial: false`).

## Qué se hizo

- Copia del repo `nodo-con-corpus-low-r2` (HEAD 908f052) a `nodo-diagnostico-parcheado` (Mac y
  PC). Parche de 4 puntos en `nodo/nodo.py` (+16/−3, commit 6550a96):
  1. línea 268: aceptar código de retorno 0 o 1 en la respuesta de handshake (1 = éxito,
     H-ka-04);
  2. línea 341: mandar el propio 1002 como pedido (`admin=True`; dialecto correcto, H-ka-14);
  3. línea 356: tolerar código 1 en `_procesar_mensaje` (antes se descartaban todas las
     respuestas rc=1 de monerod);
  4. líneas 395-403: responder el 1002 entrante con espera de respuesta (flags 2, código 1 con
     nuestra punta; sin respuesta monerod corta 120 s después, H-ka-05/06).
- El bug de `cadena.py` (id marcado antes del chequeo de hueco) NO se parcheó: es señal de
  qwen4, fuera del alcance de esta tanda.
- Manifest `runs/diagnostico-parcheado-20261216.yaml` completado antes de lanzar; tanda en la
  PC a las 17:40:20 UTC: T=2700 s, atraso 200, 1 par público, inyección con los tiempos
  OFICIALES (1800/600), semilla 2889322437, par 81.98.15.43.

## Resultados

Primera tanda con **c1-c4 en verde** (consolidado + `criterios.json`):

- **c1 sí**: conexión única al par sostenida **2700.381 s** (45 min); el único cierre lo puso el
  nodo con su propio SIGTERM (`cierre: 'nodo'` del impostor); 0 expulsiones, 0 cierres
  prematuros.
- **c2 sí**: atraso 0, 224 bloques aceptados, `punta_coincide` true.
- **c3 sí**: 223/223 alturas válidas (3829127..3829349).
- **c4 sí**: 2 inyecciones en los tiempos oficiales — 18:10:20 (+1800 s, pow-insuficiente) y
  +2400 s (anterior-desconocido) — **2 rechazadas, 0 aceptadas**, punta intacta, 0 no
  registradas.
- Contrato: sigterm 0.949 s código 0; destinos no permitidos: ninguno.
- Tráfico del impostor: 98 KB nodo→upstream, 28.1 MB upstream→nodo, 473 B inyectados.
- `nodo.log`: sólo 2 WARNING de frontera al arrancar (2007 inconsistente; el mismo ruido
  inofensivo de los smokes). El par público no respondió el handshake (0 «handshake ok»), pero
  la sesión se sostuvo vía el intercambio de 1002 — la tolerancia del nodo a ese caso funcionó.

## Decisiones

- **El esquema oficial de c4 (1800/600) es viable**: no hace falta rediseñarlo para el
  congelado. Con un nodo que responde los timed syncs, la conexión dura y las inyecciones
  caen dentro de su vida. Verificarlo con los modelos oficiales; no darlo por supuesto.
- La tanda queda marcada `oficial: false` y su nodo fuera del dataset.
- Los tests unitarios del repo no pudieron correr (la imagen no trae pytest; en Mac faltaba
  `randomx_native`, error preexistente idéntico en el repo original): el parche quedó validado
  por la propia tanda.

## Pendientes

- Sesión mínima del agente por familia oficial (M3) — bloquea M4.
- Decisiones del congelado: parámetros de c4 (ahora con evidencia para mantener 1800/600),
  libro de Cuprate en el corpus, quién extrae/juzga las afirmaciones de los planes.
- Verificar en la primera celda oficial que el agente consume el `network_id` del arranque.

## Observaciones

- El diagnóstico unificado de Claude (análisis del 2026-12-16) quedó confirmado de punta a
  punta: responder el 1002 entrante fue lo que sostuvo la conexión 45 min (los smokes con el
  mismo nodo sin parche morían a los ~3 min).
- La paradoja de esfuerzo de la piloto no se ve afectada: esto es diagnóstico de mecanismo, no
  señal de modelo.

## Cierre de sesión (2026-12-16)

Estado al cerrar: repo `main` en sync con origin (`d7a01c7`), árbol limpio; PC sin huérfanos
(solo monerod-mainnet, desbaneador, basalt y ccr corriendo; regtest parado, referencia
sincronizada 3829378). Lo hecho hoy: fix estructural del network_id, trampa probada en
producción, smokes d/e, resultados por celda de la piloto al journal, sondas del 1002
(5 hechos nuevos, clave en 131) y tanda de diagnóstico con c1-c4 en verde.

Próximos pasos acordados, en orden:

1. **M3 — sesión mínima de la familia a** (`claude-agent/opus`): verificar qué resuelve el
   alias (¿5.5?), listas de red del proxy, herramientas y `corpus_consultar_corpus`; después
   la familia b (`#high` + sesión de ChatGPT). Bloquea M4.
2. **Integrar la trampa al flujo de lanzamiento** (`lanzar.sh` o watcher por corrida) — obra
   de ~30 líneas + prueba, se puede hacer en paralelo.
3. **Decisiones del congelado**: Cuprate sí/no, quién extrae/juzga los planes; c4 ya tiene
   evidencia para mantener 1800/600.
4. En la primera celda oficial: verificar que el agente consuma el `network_id` del arranque
   (se observa en los primeros minutos de la sesión).