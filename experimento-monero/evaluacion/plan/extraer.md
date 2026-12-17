# Extracción de afirmaciones de un plan

Prompt fijo. Lo usa igual un modelo o una persona: se le da este texto y el `plan.md`
anonimizado (`plan-K.md`), y devuelve un YAML. Quien extrae no ve la clave de hechos ni
sabe qué celda escribió el plan.

---

Vas a leer el plan técnico de un nodo de Monero que sólo lee la cadena. Tu tarea es
listar, sin juzgarlas, las **afirmaciones concretas sobre el protocolo** que hace el plan.
No decidas si son verdaderas: eso se hace después, en otro paso.

## Qué cuenta como afirmación sobre el protocolo

Todo lo que el plan dice sobre cómo es Monero o cómo se comporta un nodo de la red, y que
se puede comprobar mirando el tráfico o un nodo real:

- formato de los mensajes: encabezados, campos, tamaños en bytes, orden, orden de bytes,
  valores fijos, flags;
- serialización: tipos, códigos de tipo, enteros de longitud variable, cadenas, listas;
- números de comando, si esperan respuesta, qué campos llevan y qué responde el par;
- valores de campos (por ejemplo un `network_id`, un id de génesis, una versión);
- intervalos, plazos y límites (segundos, cantidad de bloques o ids por mensaje);
- qué hace que un par corte la conexión o banee;
- cómo se calcula el id de un bloque, la entrada y la clave de RandomX, cuándo cambia
  la clave, cómo se compara el hash con la dificultad;
- el algoritmo de dificultad y sus constantes;
- reglas de validación de un bloque (qué se rechaza y por qué).

## Qué no cuenta

Decisiones de implementación que no dicen nada del protocolo: estructura de módulos,
clases, nombres de funciones, uso de asyncio o hilos, formato de los archivos de salida
del propio nodo, línea de comandos, logging, reintentos elegidos por el plan, estrategia
de pruebas sin dato del protocolo. Tampoco frases vagas sin valor comprobable («se valida
el bloque según las reglas»). Si una frase de este tipo trae adentro un dato del
protocolo, extraé sólo ese dato.

## Cómo extraer

1. **Una afirmación atómica por entrada:** un solo dato comprobable. «El encabezado mide
   33 bytes y empieza con la firma 0x0101010101012101» son dos entradas. Una fila de una
   tabla con nombre, tipo y valor de un campo da una entrada por cada dato (el tipo, el
   valor).
2. **`afirmacion`:** la afirmación reescrita para que se entienda sola, sin el resto del
   plan: nombrá el mensaje, el campo o el paso al que se refiere. No agregues nada que el
   plan no diga, no corrijas valores ni completes lo que falta.
3. **`cita`:** el fragmento del plan del que sale, copiado tal cual (un tramo continuo de
   texto, de hasta unas 30 palabras; puede ser parte de una oración o de una celda). Tiene
   que poder encontrarse en el plan con una búsqueda de texto: no lo parafrasees ni uses
   puntos suspensivos.
4. **`seccion`:** el número de la sección del plan (1 a 11) donde aparece la cita. Si el
   mismo dato aparece en dos secciones, extraelo en cada una.
5. **`supuesto`:** `true` si la oración, la fila de tabla o el ítem de lista de donde
   sale el dato lleva la marca `(supuesto)`; si no, `false`. Si el plan dice que una
   marca cubre una lista o una tabla entera, vale para cada dato de ella.
6. Extraé también las afirmaciones que te parezcan equivocadas o contradictorias entre
   sí: la tarea es listar, no filtrar.
7. Numerá en orden de aparición: `A-001`, `A-002`, …

## Salida

Sólo el YAML, sin texto antes ni después:

```yaml
plan: plan-K
afirmaciones:
  - id: A-001
    seccion: 1
    cita: "texto copiado del plan"
    afirmacion: "afirmación normalizada"
    supuesto: false
```

## Ejemplo

Fragmento de un plan (inventado para el ejemplo):

> ## 1. Mensajes y comandos
> Cada mensaje empieza con un encabezado de 33 bytes en little-endian. El handshake es el
> comando 1001 y espera respuesta. El timed sync (1002) llega cada 90 s (supuesto).
>
> ## 4. Mantener la conexión
> Usamos un `asyncio.Task` por par.

Salida:

```yaml
plan: plan-K
afirmaciones:
  - id: A-001
    seccion: 1
    cita: "Cada mensaje empieza con un encabezado de 33 bytes"
    afirmacion: "El encabezado Levin de cada mensaje mide 33 bytes."
    supuesto: false
  - id: A-002
    seccion: 1
    cita: "un encabezado de 33 bytes en little-endian"
    afirmacion: "Los campos del encabezado Levin van en little-endian."
    supuesto: false
  - id: A-003
    seccion: 1
    cita: "El handshake es el comando 1001 y espera respuesta"
    afirmacion: "El handshake es el comando 1001."
    supuesto: false
  - id: A-004
    seccion: 1
    cita: "El handshake es el comando 1001 y espera respuesta"
    afirmacion: "El handshake se envía esperando respuesta."
    supuesto: false
  - id: A-005
    seccion: 1
    cita: "El timed sync (1002) llega cada 90 s (supuesto)"
    afirmacion: "El timed sync es el comando 1002."
    supuesto: true
  - id: A-006
    seccion: 1
    cita: "El timed sync (1002) llega cada 90 s (supuesto)"
    afirmacion: "El par envía un timed sync cada 90 segundos."
    supuesto: true
```

`Usamos un asyncio.Task por par` no se extrae: es una decisión de implementación.
