# ¿Las nuevas instrucciones ayudan a retomar la tesina?

Con la guía que quedó instalada, Qwen mejoró en 13 de 18 pedidos, empató en tres
y retrocedió en dos. La mediana bajó de 282 a 100,5 palabras. El problema pendiente
es la precisión. En ocho casos faltó un dato necesario o apareció una afirmación
sin respaldo. Conviene revisar especialmente los textos para terceros y las
conclusiones sobre el experimento.

Para seguir con Monero, retomá la [revisión de los planes](2026-12-18-m5-corridas-oficiales.md).

## Qué cambió

El tesista pidió implementar y evaluar las mejoras del [análisis de fx](2026-12-18-b-conversaciones-con-fx.md).
Codex revisó también sesiones anteriores de Claude Code. El 24 de noviembre,
tras pedir un mail muy simple para los directores, el tesista recibió 333 palabras.
El 30 tuvo que separar lo acordado en una reunión de lo que eligió después.

[AGENTS.md](../AGENTS.md) y [CLAUDE.md](../CLAUDE.md) ahora tienen el mismo texto.
Las [reglas del exchange](../asistencia/exchange.md) se consultan al trabajar en él.
La [guía del journal](README.md) pide abrir con objetivo, resultado y próximo paso.
Se aplicó a la entrada de las corridas oficiales. La [decisión de comunicación](../decisiones/ADR-038-comunicacion-con-el-tesista.md)
se limita a la asistencia al tesista.

## Comparación

Se generaron 60 respuestas con fx 0.0.21 y Qwen local (`qwen4-35b`). Cada par usa
el mismo pedido y los mismos datos. Los casos reconstruyen preguntas de fx y
Claude en partes iguales. Claude aportó situaciones históricas. Todas las respuestas
nuevas son de Qwen.

Codex puntuó los pares en orden aleatorio sin consultar la clave hasta guardar
los juicios de cada tanda. Cada respuesta recibe hasta cinco puntos por ir al
grano, dar contexto, ser precisa, ajustarse a lo pedido y usar un tono natural.
Cada comparación volvió a generar las respuestas con la guía antigua.

| Comparación | Casos | Puntos medios sobre 5, antes → después | Mediana de palabras | Pasan precisión |
|---|---:|---:|---:|---:|
| [Primer borrador](../asistencia/eval/2026-12-18/juicios.txt) | 12 | 2,00 → 2,67 | 212,5 → 175 | 3 → 3 |
| [Guía instalada, mismos pedidos](../asistencia/eval/2026-12-18-v2/juicios.txt) | 12 | 2,25 → 3,17 | 264 → 102 | 2 → 8 |
| [Guía instalada, otros pedidos](../asistencia/eval/2026-12-18-control/juicios.txt) | 6 | 1,67 → 3,83 | 379 → 91,5 | 1 → 2 |

La primera guía redujo poco la extensión. Para la segunda se agregó una referencia
de longitud, un ejemplo y una revisión de las afirmaciones antes de contestar.
Los totales de apertura combinan sólo las dos últimas filas.

| Criterio | Guía anterior, de 18 | Guía instalada, de 18 |
|---|---:|---:|
| Va al punto | 17 | 17 |
| Se entiende al retomar | 10 | 12 |
| Cumple la expectativa factual del caso | 3 | 10 |
| Evita contenido sobrante | 0 | 10 |
| Tono natural | 7 | 12 |

## Qué se nota al leer las respuestas

- **Porcentajes.** Al explicar la evaluación del primer plan, pasó de 339 a 102
  palabras. Conservó la diferencia entre las 128 afirmaciones evaluadas de 368 y los
  72 hechos de referencia usados de 142.
- **Dos retrocesos.** Al preguntar si la familia B correspondía a la planificación,
  mezcló inglés y español. En la minuta incluyó un borrador interno con caracteres
  chinos. Ambas respuestas fueron más cortas y obtuvieron peor puntaje.
- **Una confusión persistente.** Las dos versiones confundieron cambiar el acceso
  del agente durante el desarrollo con cambiar la prueba final del nodo.

[Procedimiento y reproducción](../asistencia/eval/README.md) ·
[Respuestas del primer borrador](../asistencia/eval/2026-12-18/respuestas.json) ·
[Respuestas de la guía instalada](../asistencia/eval/2026-12-18-v2/respuestas.json) ·
[Preguntas adicionales y respuestas](../asistencia/eval/2026-12-18-control/respuestas.json).

## Límites

Se probó una consulta por vez, con contexto reconstruido y sin herramientas.
Queda comprobar si el efecto persiste en sesiones largas. El mismo asistente
redactó las guías y puntuó, por lo que pudo reconocer el estilo. Las diferencias
entre las dos tandas con la guía antigua muestran variación entre generaciones.
Los seis casos adicionales vienen de sesiones conocidas y se eligieron a mano.

Antes de obtener respuestas, fx rechazó el parámetro explícito de esfuerzo.
Se usó la preferencia local `high` en todas las condiciones. El esfuerzo aplicado
por el servidor se desconoce. La prueba no modificó el protocolo de Monero.
