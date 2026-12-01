# 2026-11-30 — Reunión con directores: experimento de nodo blockchain

## Contexto

- **Hito:** experimento wallet en preparación (ADR-033), sin corridas lanzadas.
- Reunión del tesista con los directores. Esta entrada registra lo acordado; todavía no
  se modificó ADR, protocolo ni harness a partir de esto.

## Qué se acordó

- **Experimento principal:** implementar un nodo de una blockchain poco estándar (por
  ejemplo Zcash o Monero), acotado a un componente en particular. Antes se habló de
  Bitcoin y de Ethereum (sólo la capa de ejecución o de validación); se descartaron por
  ser implementaciones muy difundidas que el modelo puede conocer de memoria. Dos
  condiciones:
  - con acceso a un corpus con la especificación del protocolo (RFC o equivalente);
  - sin corpus, sólo con la posibilidad de hacer ingeniería inversa conectándose a un
    nodo existente.
- **Los tests de aceptación pasan a ser implícitos:** el criterio es si el nodo
  implementado se acopla a la red sin problemas o si aparecen diferencias.
- **Un solo modelo**, con corpus contra sin corpus.
- **Segundo experimento, sólo de planificación** (sin codificación), en 2×2: dos
  modelos, cada uno con y sin corpus.
- **Empezar la redacción de la tesina** con todo lo que hay hasta ahora.

Agregado por el tesista después de la reunión:

- **Dos niveles de esfuerzo por cada variante de contexto** en el experimento del nodo:
  un modelo × {corpus, ingeniería inversa} × {esfuerzo bajo, alto}, 4 celdas.
- **La variante sin corpus hace ingeniería inversa del protocolo sin acceder a código de
  repositorios**: puede observar y hablar con un nodo existente, no leer su fuente.

## Preguntas clave de la tesina

El tesista las marcó como centrales:

1. ¿El corpus reemplaza esfuerzo?
2. ¿Depende de cuán raro es el conocimiento?
3. ¿Cambia entre modelos?

Cómo las cubre el diseño: la 1, el experimento del nodo (corpus × esfuerzo); la 3, el
experimento de planificación (dos modelos), no el del nodo (un modelo). La 2 no la cubre
ningún experimento: con una sola blockchain no hay variación de rareza. Se consideró
sumar Zcash (red derivada de la de Bitcoin, más conocida) como nivel menos raro y el
tesista lo descartó: sólo Monero. La pregunta 2 queda sin un experimento que la responda
con una comparación.

## Diseño del experimento del nodo (sesión con Claude, mismo día)

### Propuesta

Capa P2P de un nodo de Monero: protocolo Levin con serialización *portable storage*,
handshake, mantenerse conectado, sincronizar la cadena desde un punto reciente y validar
los últimos K bloques, incluida la prueba de trabajo (RandomX) y la dificultad. La
implementación sólo lee: no retransmite transacciones ni bloques.

### Verificado con búsquedas web

- La documentación de Levin y de *portable storage* está en `docs/` del repositorio de
  Monero. La de Levin dice que no lista todos los datos que manda el protocolo.
- Hay bindings de RandomX para Python: `RandomX` y `cyrx` en PyPI, `pyrx` sólo en GitHub.
  No se probó que compilen.
- Existe `py-levin`, un cliente Levin en Python: habilitar librerías en general abriría un
  atajo.
- `monerod --regtest` genera bloques con dificultad 1, con la que cualquier hash pasa;
  `--fixed-difficulty` la sube, pero deja fuera el algoritmo de ajuste.
- zcashd dejó de funcionar el 2026-07-18; Zebra es el nodo de referencia y en su red
  local no verifica la prueba de trabajo.
- En el host, `hashlib.blake2b` acepta la personalización que usa Equihash.

### Decisiones del tesista

- **Monero, red principal.** Ni red local ni *stagenet*. Con la dificultad real, el
  algoritmo de ajuste de dificultad entra en el alcance.
- **Se codifican las 4 celdas.**
- **Sólo Monero:** no se suma un segundo nivel de rareza.
- **Los nodos generados por las 4 celdas se evalúan en paralelo, con captura del tráfico**
  para reproducibilidad: la red cambia entre días (punta de la cadena, nodos,
  dificultad), y evaluar juntos deja a las 4 frente a la misma red.

### Propuesto, sin confirmación explícita del tesista

- Se levanta la restricción de no usar librerías sólo para una de RandomX, preinstalada.
  El resto, biblioteca estándar.
- **Desarrollo:** el agente llega sólo al puerto P2P de un `monerod` propio, sincronizado
  con la red principal y en otro contenedor. No sale a nodos públicos directo (sus IP no
  forman una lista cerrada) ni puede leer el binario del nodo de referencia.
- **Evaluación:** el harness conecta la implementación a nodos públicos. Criterios:
  1. sostiene la conexión con N nodos durante T sin que la expulsen;
  2. llega a la misma altura y al mismo id de bloque que el nodo de referencia;
  3. verifica la prueba de trabajo y la dificultad de los últimos K bloques reales;
  4. rechaza bloques inválidos que le manda el harness haciéndose pasar por un nodo.
- Las dos variantes de contexto tienen acceso al nodo de referencia; sólo cambia el
  corpus.

## Decisiones tomadas

- Las de la reunión y las del tesista de arriba, formalizadas en ADR-034 (2026-12-01).

## Pendientes y próximos pasos

- Confirmar o corregir lo propuesto sin confirmación.
- Definir cómo se trata en la tesina la pregunta 2, que ningún experimento compara.
- Probar que alguna librería de RandomX compile en la imagen y medir el tiempo por hash.
- Medir cuánto ocupa y tarda sincronizar el `monerod` de referencia (completo o podado).
- Revisar el calendario de actualizaciones de protocolo de Monero: un cambio en medio del
  experimento rompe la comparación.
- Fijar N, T y K.
- Hacer cumplir que la variante sin corpus no lea código: que la red permita llegar al
  nodo existente y a nada más (en particular, no a GitHub ni a otros hosts de código), y
  que el código del nodo no esté en el contenedor. La auditoría de integridad de ADR-033
  es un punto de partida.
- Fijar qué cuenta como «se acopla sin problemas» y qué como «diferencia», en términos
  medibles, antes de correr.
- Definir cómo se evalúa el experimento de planificación, que no produce código.
- Arrancar la redacción en `tesis/`.

## Observaciones para el meta-análisis

- **La condición sin corpus deja de ser «lo mismo de memoria».** El 2026-11-24 se
  observó que, con estándares públicos, el modelo con y sin corpus tiene la misma
  información. Con un protocolo poco documentado y la ingeniería inversa como
  alternativa, las dos condiciones acceden a fuentes distintas.
- **El criterio de evaluación deja de depender de una spec escrita.** En el exchange la
  spec era a la vez input y holdout; acá la vara es la red existente.
- **Una afirmación mía cayó al verificar.** Propuse Zcash como nivel menos raro con
  verificación de Equihash comprobable por interoperabilidad; la búsqueda mostró que
  Zebra no verifica la prueba de trabajo en su red local.
- **La documentación oficial de Monero se declara incompleta.** La condición con corpus
  también va a tener que deducir parte del protocolo; la diferencia entre condiciones es
  de grado, no de todo o nada.
- **Pasar a la red principal cambia la reproducibilidad.** Las corridas dejan de ser
  repetibles en el tiempo; la comparación se sostiene evaluando en simultáneo y
  guardando el tráfico.

## Continuación — 2026-12-01

- Minuta para los directores y propuesta breve de módulos de nodo Monero, redactadas con
  Claude y enviadas por el tesista fuera del repo.
- ADR-034 escrito; README, ROADMAP, CLAUDE.md y AGENTS.md apuntan al experimento nuevo.
- Commiteado lo pendiente de sesiones anteriores (ADR-033, `experimento-wallet/`,
  journals del 2026-09-11 y del 2026-11-23).
