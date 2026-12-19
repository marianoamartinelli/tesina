# 2026-12-19 — Diagnóstico de expulsiones con métricas P2P

Queríamos saber si las caídas de M5 venían de los nodos generados, de la infraestructura o de pares públicos que no mantenían la conexión. Ejecutamos una tanda no oficial de 900 s con los cuatro repositorios, los 16 pares de M5 y el harness completo; después decodificamos los pcap y comparamos con un cliente P2P de referencia. Hay dos patrones y todavía no hay una causa única: `217.216.33.93` rechaza también al cliente de referencia, mientras que otros cierres ocurren después de mensajes de sincronización o de pedidos de cadena. Queda contrastar esos pedidos con una referencia que también sincronice y obtener evidencia del lado de los pares.

## Tanda de diciembre de 2026

- Manifest y cierre: [diagnostico-expulsiones-20261219.yaml](../experimento-monero/runs/diagnostico-expulsiones-20261219.yaml). No es una repetición oficial ni cambia el protocolo congelado.
- `con-corpus-low`: `c1=no`, 2 expulsiones; `con-corpus-high`: `c1=si`, 0; `ing-inversa-low`: `c1=no`, 17, todas con `217.216.33.93:18080`; `ing-inversa-high`: `c1=si`, 0. Las cuatro pasaron `c2`–`c5` y terminaron con SIGTERM código 0.
- En `ing-inversa-low`, las 17 expulsiones duraron 0,766–1,394 s, fueron 10 FIN y 7 RST y no recibieron payload del par. En `con-corpus-low`, un flujo a `45.13.179.31:18480` duró 36,957 s sin payload del par; otro a `45.13.179.105:18080` duró 23,362 s y recibió 5.355 bytes del par.
- El preflight desde el contenedor falló por `ConnectionRefused` en `146.103.30.228:18082` y `151.241.127.32:18082`. Se usaron candidatos de respaldo sólo para completar la preparación y se restauró la asignación M5. El `adjusted_time` del RPC difirió +69 s del host en ese chequeo.

## Relectura de los pcap de M5

La tanda `m5-oficial-20261218` tuvo 40 expulsiones. El decodificador nuevo distinguó 19 flujos sin payload del par después del handshake enviado (17 a `217.216.33.93` y 2 de `con-corpus-low`) y 21 cierres posteriores con payload. Entre estos últimos:

- 9 terminaron después de un `timed_sync` propio con espera de respuesta, 6 de `ing-inversa-low` y 3 de `ing-inversa-high`.
- 4 de `con-corpus-low` terminaron después de responder un `timed_sync` entrante.
- 8 de `con-corpus-low` terminaron después de notificaciones entrantes.

No son tiempos de timeout uniformes: los cierres posteriores varían desde unos segundos hasta miles de segundos. Esto no respalda una explicación simple por keepalive.

## Controles con el cliente de referencia

El cliente `monero.cliente` de `evaluacion/nodo`, con la punta actual de mainnet, sirvió como control independiente de las cuatro implementaciones generadas:

- Contra el `monerod` local respondió el handshake y quedó abierto; la sonda funciona.
- Contra `217.216.33.93:18080` recibió RST sin respuesta del par desde el WSL y desde la IP tailnet de la Mac, en diciembre de 2026. Por eso ese rechazo no demuestra un defecto de los nodos generados; tampoco distingue entre política del par, NAT, firewall o middlebox.
- Contra `146.103.30.234:18380` y `151.241.127.32:18082`, la referencia permaneció 300 s abierta. Lo hizo respondiendo los `timed_sync` entrantes y, en una segunda pasada, enviando el suyo cada 60 s; recibió respuestas a los pedidos propios.
- `45.13.179.31:18480` tuvo una primera sonda sin respuesta en 8 s y otra posterior con handshake y conexión abierta; su comportamiento es variable y no se debe calificar de estable o lazy con una sola medición.

## Hallazgo adicional sobre sincronización

En un flujo de M5 de `con-corpus-low` a `146.103.30.234:18380`, el nodo envió 279 pedidos `notify_request_chain` y recibió 279 respuestas en un flujo de 522,5 s. Otro flujo a `45.13.179.31:18480` tuvo 297 y 297. Los pedidos no eran idénticos, pero el nodo vuelve a pedir cadena casi de inmediato tras cada respuesta. El impostor reenvía los bytes sin modificarlos; su comportamiento con inyecciones no es comparable directo con los pares públicos. Este bucle es una señal de comportamiento del nodo que conviene reproducir con la referencia sincronizando, no una prueba de que el par sea la causa.

## Pendiente

Faltan logs y configuración del lado de los pares y una pasada de referencia que ejecute `request_chain` y `request_get_objects`, con repeticiones y pausas. Esa pasada separará mejor un bucle del nodo de una política de rate limit o de un middlebox. No se modificaron protocolo, harness ni repositorios generados; los scripts de análisis y sondas quedaron temporales en `/tmp` del WSL.
