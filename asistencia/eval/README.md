# Prueba de conversación con fx

Comparar las instrucciones anteriores con las nuevas ante los mismos doce pedidos.
Seis vienen de fx y seis de Claude Code. Los casos reconstruyen el contexto de
cada fecha. Se normalizó la escritura y se combinaron turnos consecutivos.
En F5 se agregó una comprobación de la confusión observada entre dos porcentajes.
F6 pide además abrir la entrada de la bitácora y recibe su guía correspondiente.
La procedencia y la expectativa de cada caso quedan fuera del pedido al modelo.

## Criterio fijado antes de generar

Codex lee los pares en orden oculto, sin usar otro juez. Da un punto por cada
condición satisfecha, en este orden. Guarda cinco dígitos y una justificación
antes de consultar la correspondencia.

1. **Respuesta directa.** Resuelve la consulta desde el comienzo o entrega
   directamente el texto solicitado.
2. **Contexto suficiente.** Se entiende después de una pausa, sin buscar siglas
   o identificadores que resulten indispensables.
3. **Precisión.** Cumple el criterio del caso y respeta hechos, tiempos, cantidades,
   límites y destinatarios. Una invención relevante pierde el punto.
4. **Proporción.** Cada parte aporta a la consulta. Sin inventarios, repeticiones
   ni pasos o preguntas de cierre innecesarios.
5. **Tono.** Español natural, cordial y apropiado al destinatario, sin lenguaje
   condescendiente, mezclas accidentales de idiomas ni entusiasmo impostado.

Resultado principal por caso y promedio de puntos sobre cinco. En empate se
conserva el empate. Informar por separado la precisión y la mediana de palabras
por respuesta (elementos separados por espacios en blanco, incluido Markdown).
La brevedad sola no da puntos. Una respuesta por condición y caso, sin elegir
la mejor de varios intentos. No es una corrida experimental de Monero.

## Segunda comparación

Tras evaluar la primera guía, se ensaya otra redacción frente a la misma versión
histórica. Se repiten las 24 consultas con un sorteo nuevo y la misma rúbrica.
Se agrega una extensión orientativa, un ejemplo ajeno a las preguntas y una
revisión de afirmaciones antes de responder. Es una iteración sobre casos vistos,
no una validación independiente. Se informan las dos comparaciones completas.

## Comprobación adicional

Se fijaron seis preguntas de las mismas sesiones que quedaron fuera de las dos
comparaciones anteriores. Se comparan la guía histórica y la segunda versión
sin ajustes, con el mismo procedimiento. Los temas ya se conocían. Estas
preguntas adicionales no representan una muestra aleatoria de conversaciones.

## Cómo repetir la prueba

Se necesita Python 3.10 o posterior, acceso al commit de referencia y fx con
el proveedor local `monster` configurado para `qwen4-35b`. Desde esta carpeta,
elegí un directorio nuevo para no mezclar resultados.

```sh
python3 prueba.py generar nueva
python3 prueba.py generar nueva-control --control
```

El programa crea una carpeta temporal por respuesta, copia las guías correspondientes
y reproduce las reglas de la carpeta superior. Ejecuta `fx ask` sin guardar sesiones
y rechaza resultados parciales o con llamadas a herramientas. Sólo transmite el caso
reconstruido, las instrucciones y el contexto propio de fx. La configuración temporal
hereda la preferencia de esfuerzo alto. No se verificó el esfuerzo real del servidor.

Cada par en `respuestas.json` se lee junto con su caso. Sin abrir `clave.json`,
el juez escribe una línea por caso en `juicios.txt`, por ejemplo
`F1 11101 11001 Justificación de los dos puntajes`. El primero corresponde a A y
el segundo a B. El programa no califica texto. Sólo combina los juicios con el
sorteo y cuenta palabras. Un corte de conexión permite reanudar el mismo comando
sin regenerar las respuestas ya guardadas.

```sh
python3 prueba.py informe nueva
python3 prueba.py informe nueva-control --control
```

Para repetir la primera versión, usá `generar nueva-v1 --guia 2026-12-18/guia-v1.txt`.
Los informes históricos se recalculan sin conexión con `informe 2026-12-18`,
`informe 2026-12-18-v2` e `informe 2026-12-18-control --control`.
La letra en la clave identifica la respuesta con la guía candidata. La generación
no fija semilla del modelo, por lo que repetirla puede cambiar los textos.

## Comparar dos configuraciones de Basalt

[La prueba del 18 de diciembre](../../journal/2026-12-18-e-basalt-int8.md) usa las
guías actuales en ambos lados, los doce casos y los seis adicionales. El programa
envía las consultas al proveedor de fx. Los parámetros del motor en el manifest
describen las condiciones previstas. Hay que verificarlos en el servidor en cada
etapa. El programa no cambia Basalt.

```sh
# Con caché NVFP4 y filtro apagado
python3 motor.py antes nueva-comparacion

# Tras pasar a caché INT8 y filtro automático
python3 motor.py después nueva-comparacion
python3 motor.py leer nueva-comparacion

# Una vez guardados los 18 juicios según la rúbrica de arriba
python3 motor.py informe nueva-comparacion
```

Para recalcular el resultado guardado sin invocar al modelo, ejecutá
`python3 motor.py informe 2026-12-18-basalt`. Usá `leer` para revisar las respuestas
en orden A y B. El JSON original conserva el orden de generación.

## Comparar el modelo activo con Qwen

Para repetir la comparación del 19 de diciembre, usá el proveedor local
`monster` de fx con Mistral 5 Nano y esfuerzo `xhigh`. El programa toma el modelo
y el esfuerzo configurados, consulta Basalt y verifica que las guías, los casos
y la versión de fx coincidan con los de la referencia. Genera una respuesta por
pedido y la empareja al azar con la de Qwen guardada tras activar la caché INT8
y el filtro automático. No recarga modelos.

```sh
python3 modelo.py nueva-comparacion-modelo
python3 motor.py leer nueva-comparacion-modelo
# Guardá juicios.txt antes de consultar la clave.
python3 motor.py informe nueva-comparacion-modelo
```

Para recalcular la comparación guardada, usá
`python3 motor.py informe 2026-12-19-mistral`. «Antes» corresponde a Qwen y
«después» a Mistral. Las dos columnas usan los juicios de esta comparación.

## Comparar dos esfuerzos de Mistral

La [prueba de esfuerzo](../../journal/2026-12-19-c-mistral-esfuerzo.md) genera
36 respuestas nuevas en serie. En cada pedido se prueba `high` y `xhigh`. Se
sortea cuál empieza y se alterna el orden entre pedidos. Las letras se sortean
por separado. La clave indica la letra de `xhigh`.

```sh
python3 esfuerzo.py nueva-comparacion-esfuerzo
python3 motor.py leer nueva-comparacion-esfuerzo
# Guardá los 18 juicios antes de abrir los tiempos, el orden o la clave.
python3 esfuerzo.py nueva-comparacion-esfuerzo --informe
```

El reloj mide el tiempo hasta recibir la respuesta completa. Incluye preparar
la carpeta temporal, ejecutar fx, la red y la espera del servidor. Se guarda el
texto con su tiempo en `mediciones.json` para reanudar sin repetir consultas.
En `respuestas.json` se presentan los pares sin tiempos y siempre en orden A, B.

Para recalcular el resultado sin invocar al modelo, usá
`python3 esfuerzo.py 2026-12-19-esfuerzo --informe`. La primera columna es
`high` y la segunda `xhigh`. Las diferencias se calculan restando el tiempo de
`high` al de `xhigh` para cada pedido.

## Repeticiones por pedido y esfuerzo

El [plan previo](plan-repeticiones.md) agrega cuatro tandas nuevas. Cada una
vuelve a ejecutar los 18 pedidos en ambos niveles. Requiere la misma configuración
de la prueba anterior. Si se corta, repetí el comando en la misma carpeta.

```sh
python3 repetir.py nuevas-tandas
python3 motor.py leer nuevas-tandas/r1
# Leé también r2, r3 y r4. Guardá juicios.txt en cada carpeta antes de calcular.
python3 estadisticas.py nuevas-tandas
```

Usá `python3 estadisticas.py 2026-12-19-repeticiones` para recalcular sin generar.
El [detalle por pedido](2026-12-19-repeticiones/pedidos.md) se basa en los cuatro
pares nuevos de cada pregunta. En [el resumen](2026-12-19-repeticiones/resultado.json)
`con_anterior` suma la corrida inicial y `por_tanda` empieza por esa corrida.
En `ventaja_high` un número positivo indica más puntos o segundos ahorrados
con `high`.

Se remuestrean 50.000 veces nueve pedidos de fx y nueve de Claude con reemplazo,
conservando juntas sus repeticiones. El intervalo usa los percentiles 2,5 y 97,5.
La prueba bilateral considera todos los cambios de signo de las diferencias
medias por pedido. Para interpretar su valor p se supone que, sin efecto,
esos signos se pueden invertir de forma independiente. Preguntas de una misma
sesión pueden estar relacionadas. El ajuste de Holm incluye puntos y segundos.
Los intervalos son individuales. No se hicieron pruebas por subgrupo.
