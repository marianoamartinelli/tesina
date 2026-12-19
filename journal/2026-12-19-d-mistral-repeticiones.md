# Cuánto cambia el resultado al repetir las conversaciones

El tesista pidió comprobar si valía la pena esperar más por `xhigh` con Mistral
5 Nano. La ventaja de calidad de `high` en la primera tanda no se sostuvo. Sí se
repitió el ahorro de tiempo, unos tres segundos por pedido. Usaría `high` para la
conversación diaria. Si importa sobre todo el acabado del texto, `xhigh` tuvo
menos tropiezos de tono en esta muestra. La configuración habitual sigue en
`xhigh`. Para afinar la comparación conviene sumar pedidos nuevos de otras sesiones.

El ensayo es auxiliar al [plan de la tesina](../ROADMAP.md). Para retomar la
redacción, ver el [cierre de la evaluación de planes](2026-12-19-m6-evaluacion-y-analisis.md).

## Resultado principal de las cuatro tandas nuevas

Cada nivel respondió cuatro veces a cada uno de los 18 pedidos. De sus 72
respuestas, 36 corresponden a preguntas reconstruidas de fx y 36 a preguntas
reconstruidas de Claude. Mistral produjo todas las respuestas.

| Medida | high | xhigh |
|---|---:|---:|
| Promedio sobre 5 | 4,06 | 4,18 |
| Respuestas directas sobre 72 | 72 | 72 |
| Contexto suficiente sobre 72 | 60 | 60 |
| Precisión sobre 72 | 39 | 40 |
| Sin detalles sobrantes sobre 72 | 56 | 58 |
| Tono natural sobre 72 | 65 | 71 |
| Mediana de palabras | 58,5 | 62 |
| Tiempo medio en segundos | 6,52 | 9,49 |
| Tiempo mediano en segundos | 5,96 | 8,21 |

**Calidad.** La diferencia media a favor de `xhigh` fue de 0,125 puntos sobre 5.
El intervalo del 95 % va de −0,014 a 0,264 puntos y el valor p ajustado es 0,218.
Hay incertidumbre tanto sobre el tamaño de la ventaja como sobre su existencia.
Esto tampoco demuestra equivalencia. De los 72 pares, `high` ganó 13 y `xhigh`
ganó 20. Empataron en 39.

**Tiempo.** Con `high` se ahorraron 2,97 segundos por respuesta en promedio
(intervalo del 95 % de 2,01 a 4,00 segundos, p ajustado de 0,0000153). Fue más
rápido en 64 de 72 pares y en el promedio de cada uno de los 18 pedidos. El
ahorro fue de 3,08 segundos cuando iba primero y de 2,86 cuando iba segundo.
Se midió la espera hasta el texto completo, incluida la red.

## Qué cambia según el pedido

| Origen de los pedidos | Puntos high / xhigh | Segundos medios high / xhigh |
|---|---:|---:|
| fx, 9 pedidos | 3,83 / 4,14 | 7,05 / 10,71 |
| Claude, 9 pedidos | 4,28 / 4,22 | 5,99 / 8,27 |

Seis de los nueve puntos de diferencia acumulada se deben al tono. En la
primera repetición, `high` escribió «esfuerzo(required)» al redactar el correo
y «addresses» en la explicación de las firmas. La rúbrica también penaliza
errores de redacción. Estos conteos son descriptivos.

En el ejemplo de cobertura ambos niveles obtuvieron 4,5 sobre 5. El tiempo medio
fue de 8,02 segundos con `high` y 17,05 con `xhigh`. En cambio, ninguno cumplió
el criterio de precisión en las ocho respuestas sobre la puesta al día de los
nodos. Omitieron que con una única corrida por variante y pares distintos no se
puede atribuir la diferencia a la documentación o al esfuerzo.

## Por qué cambia la lectura de la primera tanda

Al incluir la [primera tanda](2026-12-19-c-mistral-esfuerzo.md), quedan 90
respuestas por nivel, cinco por pedido. La media de `high` es 4,11 y la de
`xhigh` es 4,14. El contraste ajustado da p = 0,777. El tiempo medio es 6,50 y
9,34 segundos, respectivamente. Antes, `high` había ganado en precisión por 11
a 6 sobre 18. Las cuatro tandas siguientes dieron 39 a 40 sobre 72.

Codex ejecutó los pedidos en serie con fx 0.0.21 y Basalt 0.9.0. Alternó el orden
y lo invirtió en cada segunda tanda. En cada pedido, cada nivel salió primero
dos veces. Codex fue el único juez. Puntuó las respuestas A y B sorteadas antes
de abrir las claves y los tiempos. Los casos ya eran conocidos y el juicio
puede variar entre lecturas.

El [plan previo](../asistencia/eval/plan-repeticiones.md) da el mismo peso a cada
pedido tras promediar sus cuatro pares nuevos. Los intervalos remuestrean
pedidos por procedencia y los dos contrastes bilaterales usan cambios de signo
por pedido y ajuste de Holm. Los 18 pedidos fueron elegidos por dificultades
reales y algunos comparten sesión. Esa dependencia limita la inferencia. No
hay 180 preguntas independientes ni evidencia sobre tareas con herramientas.

[Resultados por pedido](../asistencia/eval/2026-12-19-repeticiones/pedidos.md) ·
[Resumen y contrastes](../asistencia/eval/2026-12-19-repeticiones/resultado.json) ·
[Respuestas, juicios y tiempos](../asistencia/eval/2026-12-19-repeticiones/) ·
[Cómo recalcular](../asistencia/eval/README.md#repeticiones-por-pedido-y-esfuerzo)
