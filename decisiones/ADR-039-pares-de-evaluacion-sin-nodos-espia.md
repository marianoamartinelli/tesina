# ADR-039 — Los pares de la evaluación excluyen la lista de nodos espía

Aceptado el 19 de diciembre de 2026.

## Contexto

En la tanda oficial de M5, ocho de los 16 pares sorteados figuran en la lista de nodos
espía del Monero Research Lab. Esos ocho produjeron 23 de las 40 expulsiones, a la celda
que les tocó. De los ocho restantes, siete no expulsaron a nadie y uno produjo las otras
17 al cerrar sin contestar el saludo inicial. La única celda que cumplió el
criterio de conexión sostenida no tuvo pares de la lista. El detalle está en la
[bitácora](../journal/2026-12-19-g-causa-expulsiones.md).

El [protocolo congelado](../experimento-monero/protocolo.md) sortea los pares entre los de
la lista blanca de la referencia y sólo comprueba que acepten TCP.

## Decisión

Antes del sorteo, la preparación de una tanda descarta los candidatos cuya IP está en la
lista de nodos espía. La lista queda fijada en
[`nodos-espia-mrl.txt`](../experimento-monero/evaluacion/nodo/nodos-espia-mrl.txt): copia
sin cambios de `ban_list.txt` de `Boog900/monero-ban-list`, commit `d8315aac`, 431
entradas, sha256 `07b136bb548b497e8125b48a2a501e933f50a43135cfc605e6e1935b45e5e407`. El
manifiesto de cada tanda registra el sha256 de la lista y los candidatos descartados.

El protocolo pasa a v1.1 con ese único cambio, en la fila de pares públicos. Enmienda el
congelado de [ADR-037](ADR-037-cierre-m4-repeticiones-tope-y-congelado-del-protocolo.md)
sin editarlo.

## Consecuencias

- Rige para las tandas posteriores a esta fecha. Los resultados de M5 no se recalculan: su
  criterio de conexión sostenida se informa con la salvedad de que lo determinó el sorteo.
- Cambiar la copia de la lista es un cambio de protocolo y lleva su registro.
- Queda sin decidir: exigir además un handshake completo para aceptar un candidato, volver
  a evaluar los nodos de M5 con pares filtrados y hacer una segunda repetición de
  generación (ADR-037 fijó una por celda).
- La exclusión no corrige el defecto de los nodos con corpus, que no responden cuando un
  par les pide la cadena. Con pares fuera de la lista ese pedido no apareció en M5.
