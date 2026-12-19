# Cómo explicar el trabajo de la tesina al retomar una sesión

En las conversaciones de fx que revisó Codex, la cadena más larga de aclaraciones
giró en torno a **qué se estaba probando y para qué**. El 16 de diciembre, el tesista
preguntó qué proponía Claude. Hicieron falta otras cuatro preguntas para distinguir
los programas involucrados y entender el vocabulario. Las cinco respuestas de fx
sumaron 3.367 palabras.

Esta entrada propone cambios en la conversación. Para retomar el experimento, ver
[las corridas oficiales y la revisión pendiente de los planes](2026-12-18-m5-corridas-oficiales.md).

## Pauta propuesta para cualquier asistente

> Hablale al tesista de vos, en español claro y cordial. Suponé que conoce el tema y acaba de volver de otra tarea.
>
> - Empezá por la respuesta y por qué importa. Si retoma el trabajo, ubicá primero qué queríamos averiguar y qué sabemos ahora.
> - Nombrá las cosas por su función. Usá siglas o códigos sólo si ayudan a encontrar algo. Dejá los detalles de registro en la bitácora.
> - Ante una duda, respondela antes de seguir. Usá dos o tres frases y un ejemplo si ayuda. Si sigue la duda, cambiá la explicación. Una pregunta no equivale a una aprobación.
> - Si necesitás una decisión, recomendá una opción y explicá qué cambia. Preguntá una cosa por vez.
> - Separá lo observado de lo que inferís. Con cifras, decí qué se contó y sobre qué total. Conservá cualquier límite que cambie la conclusión.
> - Si pide detalle, desarrollalo. Si la consulta quedó resuelta, cerrá ahí.

### Cómo sonaría

**¿Qué proponía Claude?** Queremos saber por qué se corta la conexión. Primero vamos a
probar cómo responde el programa de referencia de Monero en una red privada. Después
vamos a corregir una copia del nodo que generó Qwen y ver si sigue conectado los 30
minutos necesarios para probar el rechazo de bloques inválidos. Esa copia queda fuera
de los resultados oficiales.

**¿Qué dieron las corridas?** Los cuatro nodos siguieron la cadena y rechazaron los
bloques inválidos. Sólo uno se conectó con sus cuatro pares sin que ninguno lo
expulsara. A cada nodo le tocaron pares distintos, así que todavía no sabemos
cuánto influyó el sorteo.
Para cerrar la evaluación de los planes queda revisar la evidencia nueva.

**¿Para qué ampliar la clave?** La clave es la lista de hechos verificados que usamos
para corregir los planes. Con la lista inicial pudimos evaluar 562 de 1.376 afirmaciones.
Quedan 814 sin clasificar. Verificar más hechos nos permite evaluar parte de esas
afirmaciones sin dar por cierto lo que escribió el modelo.

En este último caso, fx explicó la cobertura como la proporción de afirmaciones
evaluables. En el primer plan se pudieron juzgar 128 de 368 afirmaciones. Para medir
la cobertura contamos cuántos hechos de referencia se usaron al juzgarlas. Fueron
72 de 142. Se puede comprobar en la [tabla provisional del 18 de diciembre](../experimento-monero/evaluacion/plan/resultados/calificacion.csv)
y [en el cálculo](../experimento-monero/evaluacion/plan/calificar.py#L174-L205).

## Dónde hizo falta aclarar

Revisé las cinco conversaciones sobre la tesina del 14 al 18 de diciembre, todas con
`qwen4-35b`. Cuatro empezaron en el repositorio y una en la carpeta superior. Excluí
la sesión sobre un libro abierta aquí por error. Leí los 87 mensajes enviados al chat
y las 27 respuestas individuales a cuestionarios, junto con las intervenciones de fx.
Excluí avisos automáticos y mensajes de subagentes.

Conté 19 pedidos de explicación, confirmación o justificación. Incluí las preguntas
que comprueban una interpretación, aunque por sí solas no demuestran confusión.
Cada fila corresponde a una intervención o a una respuesta de cuestionario.
Los pedidos están abreviados. Horas de Argentina.

| Diciembre | Qué pidió aclarar el tesista | Qué faltaba en la respuesta o pregunta de fx |
|---|---|---|
| 14, 17:01 | ¿Qué hace M3? | Decir qué se verifica con la red real antes de correr. |
| 15, 10:32 | Explicame M3 en lenguaje simple. | Al retomar al día siguiente, recuperar el objetivo junto con el nombre de la etapa. |
| 16, 13:17 | Explicame el error 1002 y c4. | El 1002 identifica un mensaje. Si la conexión se corta antes de los 30 minutos, la prueba de rechazo de bloques inválidos no llega a empezar. |
| 16, 13:32 | ¿Qué propone Claude? | Separar las dos pruebas y decir qué duda resuelve cada una. |
| 16, 13:36 | ¿Qué son regtest y el nodo parcheado? | Distinguir la red privada de prueba de la copia corregida del programa. |
| 16, 13:44 | ¿Entendí bien que las pruebas evalúan cada nodo y después los corregimos? | Aclarar qué se prueba sobre la referencia y qué sobre la copia. |
| 16, 13:46 | ¿Qué es monerod? | Identificar el programa que usamos como referencia. |
| 16, 13:50 | ¿Qué es la clave de hechos? | Explicar qué usamos para corregir los planes. |
| 16, 14:37 | ¿Para qué era la tanda de diagnóstico? | Recordar qué decisión dependía de sostener la conexión media hora. |
| 16, 17:10 | ¿Los que tienen documentación también acceden al nodo por P2P? | Nombrar lo común a ambos grupos antes de comparar. |
| 16, 17:10 | ¿Qué diferencia hay entre los dos oráculos? | Por P2P el agente debe hablar como otro nodo. Por RPC puede consultar una API. |
| 16, 22:58 | ¿En qué trabajás, qué falló y cómo afecta a la piloto? | El filtro bloqueaba el intento y ocultaba su registro. Separar el cambio futuro de la prueba ya hecha. |
| 16, 23:00 | ¿Qué significa sincronizar por RPC en vez de P2P? | Pedir bloques a una API deja sin demostrar que el nodo sepa obtenerlos de sus pares. |
| 17, 16:48 | ¿Por qué no podemos medir costo y duración? | Distinguir una medición aún pendiente de una imposibilidad de medir. |
| 17, 16:48 | ¿Es necesario incluir el libro de Cuprate? | Ya estaba incluido. Explicar qué se gana o pierde al conservarlo. |
| 17, 17:30 | ¿Familia B es planificación? | B identifica a GPT. Tanto GPT como Opus hicieron planes. |
| 18, 09:43 | No entendí nada. Poneme en tema con los resultados. | Antes de pedir aprobaciones, explicar qué salió, qué sigue abierto y por qué importa. |
| 18, 09:49 | ¿Por qué extender la clave? | Mostrar cuántas afirmaciones quedan sin evaluar y qué evidencia permitiría juzgarlas. |
| 18, 10:01 | ¿Qué significa nodo espía? | Que una dirección figure en una lista de sospechosos no prueba que haya espiado durante la prueba. |

### Otras señales que conviene distinguir

- El 16 a las 12:52 y 13:04 pidió conclusiones y después resultados por variante en
  lenguaje amigable. El 17 a las 16:37 pidió un resumen fácil de entender. Son pedidos
  de presentación. El 16 a las 13:11 pidió detalle explícitamente.
- El 15 preguntó cómo comprobar el funcionamiento de los nodos. El 16 preguntó por
  la validez de dar acceso a la API sin documentación y luego por reemplazar el
  intercambio entre pares. Son preguntas de diseño.
- El 14 pidió repetir un cuestionario y después pidió evitar otra decisión formal
  para una prueba descartable. El 17 y el 18 preguntó si el trabajo estaba registrado.
  Conviene confirmar el registro en una línea al cierre. Los pedidos de avance y de
  próximos pasos tampoco se contaron como confusión.

## Qué probar en el proyecto

1. **Acortar las instrucciones de inicio.** [AGENTS.md](../AGENTS.md) y
   [CLAUDE.md](../CLAUDE.md) todavía dicen que Monero carece de directorio propio.
   Abrir con la pauta de conversación, el [experimento vigente](../experimento-monero/README.md)
   y las reglas comunes. Conservar las reglas del exchange en una guía que se consulte
   al trabajar en esa especificación. Usar el bloque de conversación de `AGENTS.md`
   como fuente. Copiarlo en `CLAUDE.md` y comprobar que coincidan al cambiarlos.
   Si otro asistente no lee esos archivos, pasarle el mismo bloque al iniciar la sesión.
2. **Dar contexto donde se retoma.** Abrir cada entrada operativa de la bitácora
   con el objetivo, el último resultado comprobado y la decisión pendiente. Actualizar
   ese párrafo al cerrar. Usarlo al volver de una pausa o al recibir informes de
   subagentes. Evitar otro archivo de estado que pueda quedar desactualizado.
3. **Aplicar la pauta también a los cuestionarios.** El 17 a las 16:48 fx reunió seis
   decisiones. El tesista respondió dos con preguntas y fx siguió con «Decisiones
   recibidas». Dejar esas dos abiertas, contestarlas y seguir con lo independiente.
4. **Probar antes de adoptar.** Al cambiar de modelo, repetir en conversaciones nuevas
   las tres preguntas anteriores con los mismos datos de partida y sin mostrar las
   respuestas de ejemplo. Comprobar si se identifica el objeto de cada prueba, se
   conserva la incertidumbre sobre las conexiones y se distinguen los dos
   denominadores. Si un ejemplo falla, ajustar
   la pauta compartida. Mantener intactas las instrucciones de generación y evaluación.

En una copia temporal con un receptor local simulado comprobé qué enviaba
`fx ask` 0.0.21. Desde la carpeta superior sólo recibió las instrucciones de esa
carpeta, que piden omitir resúmenes. Desde la raíz de la tesina recibió también
`AGENTS.md` del proyecto, incluida la pauta al probarla allí. Conviene iniciar fx
desde la tesina. Las sesiones usaban 0.0.20. Esta prueba sólo verifica
la carga de las reglas en la versión instalada. Queda por medir cómo responde cada
modelo con la pauta nueva.

No se adoptó una regla ni se modificó el experimento. Para reproducir el recuento
local, en `~/.fx/sessions/v2/<sesión>/log.jsonl` se contaron los eventos
`input_accepted` y las respuestas de `ask_user_question` en `tool_result`.
Las 3.367 palabras son los elementos separados por espacios en blanco del texto
Markdown de las cinco respuestas de fx entre las 13:32 y las 13:55 del 16.

| Sesión de fx | Tema | Chat | Cuestionarios |
|---|---|---:|---:|
| `jmBwGuSqO92H` | Preparación y diagnóstico desde la carpeta superior | 52 | 5 |
| `g6K6LjCiG3bH` | Prueba con Qwen | 5 | 2 |
| `b_JBfViggZ4R` | API y filtro de red | 14 | 10 |
| `gsht0rOX8_MV` | Preparación de las corridas oficiales | 9 | 10 |
| `GARRIR0mrS77` | Corridas oficiales y resultados | 7 | 0 |
