# Comparación de esfuerzo con repeticiones

Antes de generar se fijan cuatro tandas nuevas de 18 pares de Mistral 5 Nano.
Cada nivel va primero dos veces por pedido. Se alterna dentro de cada tanda.
Se conserva la [rúbrica](README.md), con un único juez, letras sorteadas y notas
cerradas antes de abrir las claves y los tiempos. El resultado principal usa
sólo las cuatro tandas nuevas. La tanda anterior se agrega como contraste.

Se compara el promedio de puntos sobre cinco y el tiempo hasta el texto completo.
Para cada pedido se promedian primero las cuatro diferencias entre niveles.
Los 18 pedidos tienen el mismo peso. Se informan intervalos del 95 % por
remuestreo de pedidos y pruebas bilaterales por cambio de signo de las 18
diferencias, con corrección de Holm para las dos medidas al 5 %. Los resultados
por procedencia y por criterio son descriptivos. El conjunto es intencional
y hay pedidos relacionados, por lo que la inferencia es exploratoria.
