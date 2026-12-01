# 2026-09-11 — Primera reunión con directores: devolución

## Contexto

- **Hito:** cierre de H6, preparación de H7 (corridas oficiales del 2×2).
- Reunión con los directores a partir del deck de avances preparado en las sesiones
  previas del mismo día (`journal/2026-09-11-presentacion-avances-directores*.md`).
- Esta entrada registra la devolución recibida. No se tomó ninguna decisión ni se
  modificó protocolo, spec o pipeline a partir de estos puntos — quedan para evaluar
  antes de definir el diseño final de H7.

## Qué se dijo

- Los directores consideran que lo desarrollado hasta ahora ya muestra que las LLMs
  actuales son capaces de producir desarrollos multiplataforma y de construir pruebas
  E2E con loops autoverificables (referencia al harness de evaluación de H5 y a la
  suite mobile de `journal/2026-09-10-suite-mobile.md`).
- A partir de esa lectura, propusieron considerar una corrida oficial acotada a partes
  *core* del exchange, mucho más finitas que la spec completa, elegidas de manera que
  requieran consultar sí o sí el corpus de RAG (a diferencia de piloto-02, donde la
  familia B no hizo ninguna consulta). Sobre ese universo reducido, sugirieron además
  comparar distintos tipos de embeddings y distintos niveles de esfuerzo del modelo,
  no sólo modelo A/B con/sin RAG.
- Como consecuencia de acotar la superficie de desarrollo, propusieron enfocar la
  medición en:
  - Métricas estáticas de calidad de código: complejidad ciclomática promedio,
    violaciones de linting, cobertura efectiva de tests.
  - Adherencia a los estándares de dominio aplicables en cada artefacto, cuando
    corresponda.
  - Tasa de tests de aceptación superados (aprobados sobre el total definido
    previamente), desagregada por componente.

## Decisiones tomadas

- Ninguna. Los puntos anteriores quedan registrados como devolución a evaluar, no como
  cambios de alcance, protocolo o diseño experimental.

## Pendientes y próximos pasos

- Evaluar si acotar el experimento a partes *core* con RAG obligatorio es compatible
  con el diseño factorial 2×2 ya congelado (ADR-009, ADR-018 y siguientes) o si implica
  rediseñarlo.
- Evaluar el costo/beneficio de sumar una tercera dimensión (embeddings, esfuerzo del
  modelo) al factorial existente, dado el presupuesto de H7.
- Definir si las tres métricas propuestas (estáticas de código, adherencia a
  estándares, tasa de ATs superados por componente) reemplazan, completan o se suman a
  lo que ya mide H5/H8.
- Preparar un punteo de accionables y una minuta de devolución para los directores a
  partir de estos puntos (ver sesión separada).

## Observaciones para el meta-análisis

- La devolución de los directores lee la pregunta de investigación como ya
  parcialmente respondida ("las LLMs pueden") y propone mover el foco hacia una
  pregunta más específica (bajo qué condiciones de RAG/embeddings/esfuerzo rinden
  mejor en partes core), lo cual es un cambio de énfasis respecto del diseño 2×2
  original centrado en modelo × RAG binario.
