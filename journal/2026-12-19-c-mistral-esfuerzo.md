# Qué esfuerzo conviene para conversar con Mistral

Probamos si valía la pena esperar más por una respuesta de Mistral 5 Nano.
Para las consultas cotidianas recomendaría `high`. Respondió antes en 15 de
18 pedidos y obtuvo mejor puntuación en siete. Hubo diez empates y una victoria
de `xhigh`. La configuración de fx quedó en `xhigh`, como estaba. La prueba
no cubre sesiones largas, programación ni uso de herramientas.

Para retomar la tesina, ver el [estado de la evaluación de los planes](2026-12-19-m6-evaluacion-y-analisis.md)
y el [plan de trabajo](../ROADMAP.md).

## Calidad y tiempo hasta recibir la respuesta completa

| Medida | high | xhigh |
|---|---:|---:|
| Promedio sobre 5 | 4,33 | 4,00 |
| Puntaje total sobre 90 | 78 | 72 |
| Respuesta directa sobre 18 | 18 | 17 |
| Contexto suficiente sobre 18 | 16 | 15 |
| Precisión según el caso sobre 18 | 11 | 6 |
| Sin detalles sobrantes sobre 18 | 15 | 16 |
| Tono natural sobre 18 | 18 | 18 |
| Mediana de palabras | 60 | 62 |
| Tiempo mediano en segundos | 5,14 | 8,02 |
| Tiempo medio en segundos | 6,41 | 8,76 |
| Tiempo total en segundos | 115,43 | 157,62 |

Los dos esfuerzos tuvieron un tono natural en todos los pedidos. La diferencia
principal estuvo en la precisión. Al explicar la cobertura, `high` distinguió
los 72 de 142 hechos usados de las 128 de 368 afirmaciones evaluadas y calculó
el 34,8 %. Tardó 7,83 segundos. Con `xhigh` faltaron el total de afirmaciones
y el porcentaje del plan, y la respuesta tardó 15,27 segundos.

En la puesta al día sobre las ocho corridas, `xhigh` evitó un resumen repetido
y tardó cuatro segundos menos. Ambos omitieron explicar que con una corrida
por variante y pares distintos no se podía atribuir la diferencia a la
documentación o al esfuerzo. Los empates tampoco implican errores idénticos.
En el correo a los directores, `high` mezcló la billetera con el nodo de
Monero y `xhigh` convirtió el corpus en un conjunto de casos de prueba.

## Cómo se midió

A pedido del tesista, Codex generó 36 respuestas nuevas con fx 0.0.21, Mistral
5 Nano y Basalt 0.9.0. Verificó en un receptor local que fx enviaba el esfuerzo
pedido. El adaptador de Basalt traduce `xhigh` a `max`. Se usaron las mismas
guías y los mismos nueve pedidos de fx y nueve de Claude de la
[prueba anterior](2026-12-19-b-mistral-conversacion.md). Codex fue el único
juez. Guardó las notas de los pares sorteados antes de consultar la clave,
el orden y los tiempos.

Se hicieron las dos consultas de cada par en serie, alternando cuál iba
primero. El reloj incluyó el entorno temporal de fx, la red y la espera hasta
el texto completo. No se midió el tiempo hasta la primera palabra. Al restar
los tiempos dentro de cada par, la demora adicional mediana de `xhigh` fue
2,39 segundos. Fue de 2,57 cuando `high` salió primero y de 1,94 en el orden
inverso. En total, `xhigh` requirió 42,2 segundos más.

Una generación por caso sin semilla fija permite comparar estas respuestas,
pero la ventaja de calidad puede variar. En la prueba anterior `xhigh` obtuvo
76 de 90 y acertó en precisión en 10 de 18. En esta obtuvo 72 y 6 de 18.
Pueden variar tanto las respuestas como el juicio. La señal más consistente
en esta tanda fue el tiempo.

[Cómo repetir la prueba](../asistencia/eval/README.md#comparar-dos-esfuerzos-de-mistral) ·
[Condiciones](../asistencia/eval/2026-12-19-esfuerzo/manifest.json) ·
[Respuestas](../asistencia/eval/2026-12-19-esfuerzo/respuestas.json) ·
[Juicios](../asistencia/eval/2026-12-19-esfuerzo/juicios.txt) ·
[Clave](../asistencia/eval/2026-12-19-esfuerzo/clave.json) ·
[Mediciones](../asistencia/eval/2026-12-19-esfuerzo/mediciones.json)
