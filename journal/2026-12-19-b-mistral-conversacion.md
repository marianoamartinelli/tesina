# Mistral para la conversación con el tesista

Probamos si el cambio a Mistral 5 Nano facilita retomar el trabajo. Con la misma
guía, Mistral ganó 16 de 18 comparaciones contra Qwen. Lo usaría para el trabajo
cotidiano. Mantendría la revisión de cifras y conclusiones antes de pasarlas a
la tesis. El próximo punto a comprobar en sesiones reales es si ahora hacen falta
menos pedidos de aclaración.

Esta prueba es auxiliar. Para seguir con la redacción, ver el
[cierre de la evaluación de los planes](2026-12-19-m6-evaluacion-y-analisis.md)
y el [plan de la tesina](../ROADMAP.md).

## Qué cambió al leer las respuestas

| Medida | Qwen | Mistral |
|---|---:|---:|
| Puntaje total sobre 90 | 45 | 76 |
| Promedio sobre 5 | 2,50 | 4,22 |
| Respuesta directa sobre 18 | 16 | 18 |
| Contexto suficiente sobre 18 | 13 | 15 |
| Precisión sobre 18 | 4 | 10 |
| Sin detalles sobrantes sobre 18 | 3 | 15 |
| Tono natural sobre 18 | 9 | 18 |
| Mediana de palabras | 98,5 | 60 |
| Respuestas de más de 100 palabras | 9 | 0 |

Mistral fue más breve en 17 de 18 pedidos. No observé mezclas accidentales
de idiomas en sus respuestas. Conservó algunas siglas y términos técnicos sin
explicar. En los nueve casos de fx pasó de 21 a 36 puntos sobre 45 respecto de
Qwen. En los nueve de Claude pasó de 24 a 40. En la minuta para los directores
conservó el acuerdo de comparar ambos modelos con y sin documentación. Qwen
había asignado la documentación a uno solo.

La precisión de Mistral fue menor en los casos de fx (4 de 9) que en los de
Claude (6 de 9). En el ejemplo de cobertura, distinguió el 51 % de la lista
de hechos del porcentaje del plan evaluado. Dio 128 afirmaciones con veredicto
y 240 pendientes, pero dejó la cuenta al lector. La respuesta completa era
«Usamos 72 de los 142 hechos disponibles (51 %). Con ellos pudimos evaluar
128 de las 368 afirmaciones del plan (35 %)». Este par empató porque Qwen
sí dio las dos proporciones, con más rodeos. El único retroceso fue al explicar
el alcance de la billetera, donde Mistral agregó identificadores internos.

## Cómo se hizo la comparación

A pedido del tesista, Codex ejecutó los [18 pedidos reconstruidos](../asistencia/eval/README.md)
con fx 0.0.21 y el modelo ya cargado. Una captura local de prueba verificó que
fx envía `reasoning_effort=xhigh`. El adaptador instalado en Basalt 0.9.0
(`serve/models/mistral5.py`, función `effort_level`) lo traduce a `max`.
Se verificaron el archivo Mistral-5-Nano-Preview-MXFP4, la caché INT8 y la
coincidencia de las guías, los casos y la versión de fx. No se cambió el servidor.

Para cada pedido se sorteó el orden de una respuesta nueva y la respuesta
guardada de [Qwen con caché INT8 y filtro automático](2026-12-18-e-basalt-int8.md).
Codex fue el único juez. Calificó ambas letras antes de consultar la clave.
Algunas respuestas anteriores eran reconocibles. En esta segunda lectura Qwen
recibió 45 puntos frente a los 51 originales. Con las notas originales también
resultan 16 victorias de Mistral, un empate y una derrota.

Se compara el uso concreto de dos configuraciones. Cambiaron también la versión
del motor (antes 0.7.3) y la preferencia de esfuerzo (antes `high`). Una respuesta
por caso, sin semilla fija ni conversación posterior, no permite aislar el efecto
del modelo o de `xhigh`, ni medir cuántas aclaraciones se ahorra el tesista.

[Condiciones](../asistencia/eval/2026-12-19-mistral/manifest.json) ·
[Respuestas](../asistencia/eval/2026-12-19-mistral/respuestas.json) ·
[Juicios](../asistencia/eval/2026-12-19-mistral/juicios.txt) ·
[Letra de Mistral](../asistencia/eval/2026-12-19-mistral/clave.json)
