# 2026-12-19 — Análisis de expulsiones de pares en M5

Queríamos entender por qué tres de las cuatro celdas oficiales perdieron conexiones con pares públicos y si la selección de esos pares era adecuada. Revisamos logs, criterios, manifiesto, código de selección y repos generados; después hicimos sondas P2P acotadas desde la Mac. Todavía no podemos atribuir todos los cierres a un solo mecanismo: faltan los pcap y los logs del lado de los pares que quedan en la PC/WSL.

## Evidencia de M5

- La tanda `m5-oficial-20261218` tuvo 16 pares, 9 expulsados y 40 expulsiones de flujos. Sólo `nodo-con-corpus-high-r1` cumplió `c1`; los cuatro cumplieron `c2`–`c5`. Hay una repetición por celda y grupos de pares disjuntos, así que el resultado no identifica un efecto causal de la celda o del esfuerzo ([pares.csv](../experimento-monero/analisis/m5-oficial-20261218/pares.csv), [nodos.csv](../experimento-monero/analisis/m5-oficial-20261218/nodos.csv)).
- `217.216.33.93:18080` fue el caso más extremo: 18 conexiones y 17 expulsiones (12 RST y 5 FIN), todas de 0,8–2,0 segundos, entre 05:46:30 y 05:58:50 UTC; después quedó un flujo abierto. Los otros ocho pares expulsados tuvieron cierres FIN con duraciones mucho más variables (aproximadamente 15,7–5642 segundos) ([criterios de ing-inversa-low](/Users/martinelli/Desktop/projects/tesina-runs/monero/tandas/m5-oficial-20261218/nodos/nodo-ing-inversa-low-r1/criterios.json)).
- Los logs locales muestran que los cierres no son un único evento de red: hay reconexiones y, en algunos pares, cierres antes de completar el handshake; en otros, conexiones que duraron cientos o miles de segundos. Los artefactos `captura/`, `salida/` y `repo/` de la tanda no están en la copia de la Mac; el manifiesto indica que los captures grandes quedaron en la PC.

## Selección y protocolo

- `tanda.py` toma la lista blanca de la referencia, descarta IP no globales, IP ya conectadas a la referencia y duplicadas, baraja con semilla y sólo comprueba que TCP sea alcanzable. No verifica handshake Monero, versión, uptime, política de conexiones ni estabilidad histórica. Los grupos son disjuntos por IP, pero no por `/24`, ASN u operador; además, se excluyó exactamente el conjunto de pares que la referencia tenía conectados, que era una señal de raggiungibilidad ([tanda.py](../experimento-monero/evaluacion/nodo/tanda.py)).
- La evidencia de regtest guardada muestra que no responder `timed_sync` entrante puede cortar la conexión después de unos 120 s y que responderlo con el dialecto correcto la mantiene ([p2p-keepalive.json](../experimento-monero/evaluacion/plan/evidencia/p2p-keepalive.json), [sondas de conexión](../journal/2026-12-16-sondas-conexion-1002.md)). También quedó medido que `top_version=0` a altura real corta inmediatamente, mientras que flags Levin 0 se ignoran en silencio.
- En los repos oficiales revisados, los handshakes usan flags `1` y la versión de punta inicial es `16`; los constructores básicos de handshake, pedido de cadena y pedido de objetos coinciden byte a byte con la librería de referencia local. `con-corpus-low` no inicia su propio `timed_sync`, pero sí responde el entrante cuando `espera_respuesta` está activo; esa diferencia no basta para explicar todos los cierres. `ing-inversa-high` ignora `timed_sync` antes de completar su handshake, pero el temporizador de `monerod` se aplica a pares con handshake completo, así que tampoco hay una atribución directa.

## Sondas actuales desde la Mac

Hicimos una conexión P2P por par, sin pedir bloques, el 19 de diciembre de 2026. En la primera pasada, `45.13.179.105:18080` y `146.103.30.228:18082` no respondieron el handshake y `217.216.33.93:18080` reset la conexión; los otros 13 respondieron. Al repetir sólo los tres fallidos después de 10 s, los dos primeros respondieron y `217.216.33.93:18080` reset nuevamente.

Estas sondas salen de una IP distinta de la de la tanda WSL y son de diciembre de 2026, no de la fecha de M5. Sirven para mostrar que el sondeo TCP no era suficiente y para priorizar `217.216.33.93:18080` como par con señal persistente de problema actual, no para probar qué causó las expulsiones de M5.

## Pendiente

Para cerrar la causa hacen falta los pcap de la PC (último mensaje antes de cada FIN/RST), las salidas y, si están disponibles, logs y configuración de los pares. Para una futura tanda, sin cambiar el protocolo congelado de M5, conviene calificar los pares con handshake y una observación sostenida, diversificar por red/operador y cruzar grupos entre repeticiones; cualquier cambio estructural debe decidirse y registrarse aparte.
