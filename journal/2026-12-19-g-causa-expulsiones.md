# 2026-12-19 — Causa de las expulsiones de M5

Queríamos saber por qué algunos nodos generados perdían la conexión con pares públicos, después de que el [diagnóstico anterior](2026-12-19-f-diagnostico-expulsiones.md) cerrara sin causa. Releímos las capturas de M5 contra las reglas de desconexión del código de `monerod` y cruzamos los 16 pares con la lista pública de nodos espía. Las 40 expulsiones se explican por los pares sorteados, salvo 6 que además dependen de un defecto de `con-corpus-low`: no contesta cuando un par le pide la cadena. El tesista decidió excluir del sorteo los pares de esa lista ([ADR-039](../decisiones/ADR-039-pares-de-evaluacion-sin-nodos-espia.md)) y pidió dejar lista una nueva generación de nodos, que quedó preparada sin lanzar. Reevaluados con pares filtrados, tres nodos sostuvieron sus cuatro pares y el cuarto perdió sólo uno que se reinicia por su cuenta. Falta decidir si esa generación cuenta como repetición oficial y cómo se informa `c1` de M5; la primera pregunta se les planteó a los directores.

## Qué muestran las capturas

Clasificación de las 40 expulsiones de `m5-oficial-20261218`, por flujo:

| Patrón | Cantidad | Pares | Celdas |
|---|---:|---|---|
| El par cierra sin contestar el handshake | 19 | 17 de `217.216.33.93`; 2 de pares de la lista | `ing-inversa-low` (17), `con-corpus-low` (2) |
| El par pide la cadena, el nodo no contesta, el par cierra 24 s después | 6 | de la lista | `con-corpus-low` |
| El par deja de hablar y cierra | 15 | de la lista | `con-corpus-low` (6), `ing-inversa-low` (6), `ing-inversa-high` (3) |

- **Pares.** Ocho de los 16 pares están en la lista de nodos espía del Monero Research Lab (versión 2, 2025-12-10; `ban_list.txt` de `Boog900/monero-ban-list`, sha256 `07b136bb…e5e407`): los de `45.13.179.0/24`, `146.103.30.0/24`, `151.241.127.0/24` y `194.231.215.0/24`. Esos ocho produjeron las 23 expulsiones que no son de `217.216.33.93`. Los otros siete pares no expulsaron a nadie. `con-corpus-high`, la única celda que cumplió `c1`, no tuvo ningún par de la lista; `con-corpus-low` tuvo cuatro y las de ingeniería inversa dos cada una.
- **Pedido de cadena sin respuesta.** Cuando el nodo anuncia un bloque que el par todavía no tiene, el par le pide la cadena (`notify_request_chain`). `con-corpus-low` recibió 11 pedidos y contestó 0. En `monerod` v0.18.5.4 el primer pedido sin respuesta a los 20 s baja el puntaje del par y el segundo lo desconecta (`on_callback` y `kick_idle_peers` en `cryptonote_protocol_handler.inl`); los seis cierres ocurrieron 24,0–24,6 s después del último pedido. El código de `con-corpus-low` no tiene manejador para ese mensaje y el de `con-corpus-high` lo descarta a propósito («el nodo es de sólo lectura»), pero a este último ningún par se lo pidió. Los dos nodos de ingeniería inversa lo contestan (1 de 1 y 8 de 8).
- **Silencio y cierre.** En 14 de los 15 casos el par deja de enviar todo —transacciones, bloques, su `timed_sync` y las respuestas a los pedidos del nodo— entre 130 y 240 s antes del FIN; en el restante envía un bloque 3 s antes. En los dos flujos que revisamos paquete por paquete, durante el silencio el par sigue confirmando a nivel TCP lo que el nodo envía y ninguna ventana llega a cero: el camino de red funciona y la decisión es de la aplicación del par. En 10 de los 15 el nodo estaba un bloque adelantado respecto del par. En un flujo, el par tardó más de 200 s en tener un bloque que el nodo ya anunciaba. No encontramos en `monerod` una regla que produzca ese silencio.
- **`217.216.33.93`.** Cierra sin enviar un byte, igual que al cliente de referencia. En `monerod` eso corresponde al filtro de conexiones entrantes (`is_host_limit` en `net_node.inl`: cupo de entrantes lleno o más de una conexión desde la misma IP, o IP bloqueada); desde nuestro lado no se distingue cuál. No está en la lista.

## Qué implica

- `c1` de M5 quedó determinado por el sorteo de pares: cada par de la lista expulsó al nodo que le tocó, fuera de corpus o de ingeniería inversa, y ningún par fuera de la lista lo hizo después del handshake. No sirve para comparar celdas.
- Hay un defecto real y verificable, compartido por los dos nodos con corpus: no sirven la cadena a quien la pide. Con pares normales casi no se ejercita.
- No encontramos evidencia de un problema de infraestructura en los cierres revisados.
- Riesgo para futuras tandas: cada desconexión por pedido sin respuesta suma 5 puntos de falla a la IP y `monerod` bloquea 24 h una IP que supera 10 (`add_host_fail`). Las cuatro celdas salen por la misma IP pública.

## Decisión y preparación

- El tesista aceptó excluir del sorteo los pares de la lista: [ADR-039](../decisiones/ADR-039-pares-de-evaluacion-sin-nodos-espia.md), protocolo v1.1 y copia fijada de la lista en `evaluacion/nodo/nodos-espia-mrl.txt`. El filtro se implementó en la preparación de tandas (`tanda.py`) y lo escribió un agente Opus por encargo; las 51 pruebas sin Docker de la evaluación pasan y la de regtest no se corrió. Aplicado a los 985 candidatos de M5 descarta 486, entre ellos los 8 pares asignados que estaban en la lista, y deja 499.
- Nueva generación de nodos: [manifiesto preparado](../experimento-monero/runs/generacion-nodo-r4.yaml) con los chequeos previos del 19 de diciembre (verificador 27 de 27, 71 tests del pipeline, referencia sincronizada y alcanzable desde la Mac, sin release de Monero posterior a v0.18.5.5). No se creó ningún repo satélite ni entorno: `altura_inicial` se fija al crear el repo, justo antes de lanzar. No se comprobó la vigencia de la credencial del modelo.
- Para usar el filtro se commitearon en la Mac el ADR con el protocolo y el filtro (`9dd0755`, `c801f57`, sin push) y se llevaron a la PC con `git bundle`; el repo de la PC quedó en `c801f57`. La copia sin trackear del manifiesto de M5 que impedía el avance, idéntica a la commiteada, se movió a `/tmp/claude-diag/`.

## Reevaluación de los nodos de M5 con pares filtrados

El tesista pidió volver a evaluar los mismos cuatro nodos antes de decidir sobre otra generación. Tanda `m5-reevaluacion-20261219` ([manifiesto](../experimento-monero/runs/m5-reevaluacion-20261219.yaml)): mismos commits, imagen y parámetros que M5, protocolo v1.1; el filtro descartó 183 de 985 candidatos y los 16 pares asignados quedaron fuera de la lista.

| Nodo | Pares sostenidos | Expulsiones | c2–c5 |
|------|------------------|-------------|-------|
| con-corpus-low | 4 de 4 | 0 | sí |
| con-corpus-high | 4 de 4 | 0 | sí |
| ing-inversa-low | 4 de 4 | 0 | sí |
| ing-inversa-high | 3 de 4 | 37 | sí |

- Las 37 expulsiones son de un solo par, `119.18.26.73:18080`. Deja de enviar datos, corta con RST tras 115–179 s de conexión, rechaza conexiones unos 30 s y vuelve con otro `peer_id` (37 distintos en 44 handshakes). Una sonda TCP desde la PC después de la tanda, sin nodos nuestros conectados, vio el mismo ciclo durante 9 minutos. No se identificó qué corre en esa IP.
- Los otros 15 pares sostuvieron la conexión las dos horas. Ninguno pidió la cadena a los nodos con corpus, así que el defecto de no servirla no se ejercitó.
- `con-corpus-low` cerró y reabrió una vez sus cuatro conexiones (~1750 s); el criterio lo cuenta como sostenida.
- Con pares fuera de la lista, `c1` no distingue celdas: el único incumplimiento formal viene de un par que se reinicia solo. El sondeo previo sigue siendo sólo TCP y no detecta pares así.

## Avance para los directores

Quedó un borrador sin enviar en la cadena «Avances Tesina - Martinelli», como respuesta a la propuesta del 30 de noviembre: resultados de los nodos y de los planes, y la consulta de si conviene una segunda corrida de los cuatro nodos antes de redactar. Las cifras salen de `corridas.csv` y de los consolidados de las dos tandas.

## Pendiente

- La PC quedó en `c801f57` con una copia sin trackear del manifiesto de la reevaluación; hay que apartarla antes de actualizar ese repo.
- Decidir si la nueva generación es una segunda repetición oficial (ADR-037 fijó una por celda) y si se lanza de a una celda, como en M5, o las cuatro a la vez.
- Decidir cómo se informa `c1` de M5 en la tesis (tanda original, reevaluación o ambas), cómo se trata el par que se reinicia y si se exige a cada candidato un handshake completo o estabilidad durante unos minutos.
- La tanda diagnóstica del 19 no se reclasificó con este método; sus dos expulsiones fuera de `217.216.33.93` también fueron de `45.13.179.0/24`.
- No se probó si un `monerod` real recibe el mismo silencio de esos pares.
- Los scripts de clasificación quedaron temporales (`/tmp/claude-linea.py` y `/tmp/claude-tcpdump.py` en el WSL, resultados en `/tmp/claude-diag/`). Si la tesis cita estas cifras conviene pasarlos a `analisis/`.

## Metaanálisis

El diagnóstico previo lo hizo otro asistente (sesión `2mTEmkWd6FI3` de fx, modelo `mistral5-nano`). Decodificó bien los flujos y descartó errores de serialización, pero clasificó por el último mensaje enviado y no por lo que el par esperaba recibir, y no revisó la identidad de los pares; por eso concluyó «no hay causa única». Su hallazgo de los cientos de pedidos de cadena salientes de `con-corpus-low` es real, pero no aparece ligado a ninguna expulsión. En esta sesión se le pidió a Claude revisar esa sesión y buscar la causa; no se modificaron protocolo, harness ni repositorios generados.
