# Prueba de la caché INT8 y el filtro de escritura

Probamos si los dos ajustes de Basalt mejoraban las respuestas en español de Qwen4.
El puntaje bajó de 60 a 51 sobre 90. En la segunda tanda desaparecieron los
caracteres chinos, pero hubo un solo caso en la primera. La configuración nueva
quedó activa a prueba. Para separar los efectos habría que cambiar un parámetro
por vez y repetir la comparación.

Para retomar el experimento, ver [la revisión pendiente de los planes](2026-12-18-m5-corridas-oficiales.md).

## Resultado de los 18 pedidos

Codex ejecutó la [prueba discursiva](../asistencia/eval/README.md) con fx 0.0.21.
Generó una referencia nueva con las guías vigentes antes de reiniciar Basalt.
Después repitió los 18 pedidos con esas mismas guías. Los pesos del modelo, la
temperatura, el contexto de 400.000 tokens y las cuatro sesiones se conservaron.

| Medida | NVFP4, filtro apagado | INT8, filtro automático |
|---|---:|---:|
| Puntaje medio sobre 5 | 3,33 | 2,83 |
| Respuestas directas | 17 | 17 |
| Contexto suficiente | 14 | 12 |
| Precisión según el caso | 9 | 6 |
| Sin detalles sobrantes | 8 | 5 |
| Tono natural | 12 | 11 |
| Mediana de palabras | 82,5 | 98,5 |
| Respuestas con caracteres U+3400–U+9FFF | 1 | 0 |

Mejoraron cinco casos, empataron cinco y empeoraron ocho. El mayor retroceso
fue al reformular la pregunta de investigación. La nueva respuesta omitió el
esfuerzo y sumó una comparación por dosis sin fundamento. En la explicación de
«nodo espía» apareció «employo». El filtro distingue sistemas de escritura,
así que sigue siendo posible mezclar español e inglés.

Se sortearon las letras de cada par. Codex fue el único juez. Al validar la
planilla faltaba transcribir una nota de la minuta, aunque la justificación ya
estaba escrita. Se completó después de ver la clave. Al excluir ese par, la
comparación sigue favoreciendo la configuración anterior. La prueba usó una
generación por condición sin semilla fija. La variación entre generaciones y el
orden fijo de las tandas impiden atribuir la diferencia a la caché o al filtro.

[Condiciones](../asistencia/eval/2026-12-18-basalt/manifest.json) ·
[Respuestas](../asistencia/eval/2026-12-18-basalt/respuestas.json) ·
[Juicios](../asistencia/eval/2026-12-18-basalt/juicios.txt) ·
[Letra de la configuración nueva](../asistencia/eval/2026-12-18-basalt/clave.json).

## Estado de la PC

En WSL, `~/serve-basalt.sh` inicia Basalt 0.7.3 con `--kv int8 --script-filter auto`.
El archivo sigue siendo `Qwen4-35B-A3B-NVFP4.basalt`. Antes del cambio se verificó
dos veces que no había consultas activas ni en cola. Se comprobó la caché con
`/metrics` y el filtro con una consulta de control. Al pedir «agua» en chino con
temperatura cero, la respuesta predeterminada pasó de 水 a «water». Con el filtro
desactivado para esa consulta volvió a salir 水. El filtro puede afectar
traducciones legítimas.

El contenedor previo quedó detenido como `basalt-qwen4-pre-int8-20261218`.
Para restaurar los valores predeterminados cuando no haya consultas en curso,
copiar `~/serve-basalt.sh.pre-int8-20261218` sobre `~/serve-basalt.sh` y ejecutar
`~/serve-basalt.sh -d`. Esto recrea el contenedor activo. No se modificaron las
corridas ni el protocolo de Monero.
