# Mezcla de idiomas en Qwen con Basalt

Buscamos por qué aparecían palabras en inglés o chino en respuestas en español.
El problema aparece en las sesiones guardadas. En 110 respuestas nuevas no volvió
a aparecer escritura china. La evidencia externa apunta a una limitación de Qwen4.
Queda sin aislar cuánto influyen el contexto y la precisión de la caché. No se
cambió el servicio. Para volver al experimento, ver [la evaluación de los planes](2026-12-18-m5-corridas-oficiales.md).

## Evidencia local

En [las cinco conversaciones originales](2026-12-18-b-conversaciones-con-fx.md),
5 de 855 mensajes de asistente con texto contenían caracteres chinos. Ninguno de
los 87 mensajes de entrada los tenía. Se contaron eventos `assistant`, incluidos
avances, sin sumar las copias parciales ni el razonamiento. No se descartó que
las herramientas hubieran aportado texto en otros idiomas.

En las [60 respuestas de la evaluación](2026-12-18-c-prueba-de-conversacion.md)
aparecieron dos casos con esos caracteres. En el primer borrador fue la respuesta
B del filtro de red. En la segunda comparación fue la B de la minuta. También
hubo frases en inglés, por ejemplo en la respuesta A sobre la familia de modelos.

Codex comprobó por Tailscale el proceso activo, los parámetros de Docker, la
respuesta de `/props` y el código instalado. En la RTX 5090 corre Basalt 0.7.3 con
el codificador propio de Qwen4, cuatro solicitudes concurrentes como máximo y un
límite de 400.000 tokens. El SHA-256 del modelo coincide con el [archivo publicado](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt/blob/main/Qwen4-35B-A3B-NVFP4.basalt).
Los pesos y la caché de atención usan NVFP4. Basalt [recomienda int8 para la caché](https://github.com/jesdga95/basalt/blob/v0.7.3/docs/models/qwen4-35b-a3b.md)
y [mide una pérdida pequeña con NVFP4](https://github.com/jesdga95/basalt/blob/v0.7.3/docs/precision/qwen4-35b-a3b.md).

Una captura local de una petición de prueba de `fx ask` 0.0.21 mostró siete
mensajes de sistema y nueve herramientas. No fijó muestreo ni esfuerzo. Basalt
usa por defecto esfuerzo alto, temperatura 1, top_p 0,95 y top_k 20, en línea
con la [configuración de Qwen](https://huggingface.co/Qwen/Qwen4-35B-A3B#best-practices).
No se encontró una penalización de presencia elevada.

## Prueba de diagnóstico

Se enviaron a Basalt seis [casos reconstruidos](../asistencia/eval/casos.json)
(F1, F3, F4, C3, C5 y C6) con el mismo texto de usuario en tres condiciones.
Se reutilizó la estructura de la petición capturada en un directorio temporal con
las guías vigentes. Las herramientas se describieron sin ejecutarlas.

| Condición en el [registro](../asistencia/eval/2026-12-18-idiomas.jsonl) | Respuestas | Mediana de palabras |
|---|---:|---:|
| `fx` con el contexto de fx | 30 | 106 |
| `fria` con ese contexto y temperatura 0,5 | 30 | 91,5 |
| `simple` con el mensaje de usuario solo | 30 | 288,5 |
| `solo` con temas cotidianos en español, una petición por tema | 20 | 260,5 |

Por cada caso y condición se hicieron tres peticiones con semillas 131 a 133 y
un límite de 2.048 tokens, y dos sin fijar semilla ni límite. Tres respuestas de
`simple` terminaron por el límite. En `solo` se pidieron unas 250 palabras.
Se buscaron caracteres U+3400–U+9FFF en el texto visible. El conteo no detecta
inglés ni errores ortográficos. La ausencia de casos en los tres grupos impide
atribuir una mejora a la temperatura o al contexto.

En seis controles separados se pidió escribir «agua» en chino o inglés, con
temperatura cero y razonamiento desactivado. Sin filtro produjo 水 para chino.
Con `script_filter` en `auto` y en `ban-cjk` produjo «water». En inglés dio
«Water» las tres veces. El [filtro de Basalt](https://github.com/jesdga95/basalt/blob/v0.7.3/docs/configuration/index.md)
actúa sobre sistemas de escritura. Conviene limitarlo a usos donde sea aceptable
perder caracteres legítimos.

Otros usuarios documentaron mezclas [con varios motores y pesos BF16 y FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)
y [en Basalt con el mismo archivo](https://github.com/jesdga95/basalt/issues/1638).
Son observaciones en otros idiomas. No permiten deducir una tasa para el español.
