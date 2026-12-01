# ADR-034 — Experimento de nodo Monero y experimento de planificación

- **Estado:** **Aceptado** (acordado con los directores el 2026-11-30 y precisado por el
  tesista el mismo día)
- **Fecha:** 2026-12-01
- **Reemplaza a:** el diseño experimental de ADR-033 (wallet, 16 celdas). Del harness de
  `experimento-wallet/` se reutiliza lo que aplique: contenedores, proxy con lista de
  hosts, auditoría de integridad.

## Contexto

En la reunión del 2026-11-30 (`journal/2026-11-30-reunion-directores-nodo-blockchain.md`)
se discutió implementar un componente de un nodo de blockchain. Bitcoin y Ethereum (sólo
la capa de ejecución o de validación) se descartaron por ser implementaciones muy
difundidas que el modelo puede conocer de memoria. Monero tiene protocolo de red propio y
documentación escasa: la oficial de su protocolo P2P declara que no lista todos los datos
que se envían.

Preguntas que guían la tesina: ¿el corpus reemplaza esfuerzo? ¿Depende de cuán raro es el
conocimiento? ¿Cambia entre modelos?

## Decisión

### 1. Experimento de codificación: módulos de un nodo de Monero

- **Red:** conexión con otros nodos por el protocolo Levin y su serialización.
- **Sincronización:** pedir la cadena y descargar los bloques recientes.
- **Validación:** id de bloque, prueba de trabajo (RandomX) y dificultad.

El nodo sólo lee: no retransmite transacciones ni bloques. Sólo Monero.

### 2. Factores: 4 celdas

Un modelo × {con corpus, ingeniería inversa} × {esfuerzo bajo, alto}.

- **Con corpus:** documentación del protocolo.
- **Ingeniería inversa:** sin corpus; el agente deduce el protocolo hablando con un nodo
  existente, sin acceso a código de repositorios.

Las dos variantes tienen acceso al mismo nodo de referencia.

### 3. Red principal de Monero

Ni red local ni *stagenet*. Durante el desarrollo, el agente sólo llega al puerto P2P de
un `monerod` propio, sincronizado con la red principal y en otro contenedor (no puede
leer su binario). Fuera de eso, sin internet.

### 4. Aceptación implícita

El nodo cumple si se acopla a la red sin problemas; las diferencias se registran.
Criterios:

1. sostiene la conexión con nodos públicos sin ser expulsado;
2. llega a la misma altura y al mismo bloque que el nodo de referencia;
3. valida prueba de trabajo y dificultad de los bloques recientes;
4. rechaza bloques inválidos que le manda el harness haciéndose pasar por un nodo.

Los valores concretos (cantidad de nodos, duración, bloques) se fijan en el protocolo.

### 5. Evaluación en paralelo con captura de tráfico

Los 4 nodos generados se corren al mismo tiempo contra la red principal, con captura del
tráfico. Así enfrentan la misma red y la corrida se puede reproducir a partir de las
capturas.

### 6. Python, biblioteca estándar más una librería de RandomX

Implementar RandomX no es parte de la tarea. Se preinstala una sola librería que lo
calcula; ninguna otra.

### 7. Experimento de planificación

Sin codificación: 2 modelos × con/sin corpus. El agente planifica el mismo trabajo.

### 8. Redacción

Se empieza la tesina con todo lo hecho hasta ahora.

## Consecuencias

- El diseño de 16 celdas de ADR-033 no se ejecuta.
- La red principal cambia entre días; la comparación se sostiene evaluando las 4 celdas
  juntas.
- Pendientes: elegir y probar la librería de RandomX en la imagen; sincronizar el nodo de
  referencia; revisar el calendario de actualizaciones de Monero; elegir el modelo; armar
  el corpus; definir cómo se evalúa el experimento de planificación.
