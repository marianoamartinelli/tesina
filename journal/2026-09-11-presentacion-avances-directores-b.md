# 2026-09-11 — Cifras de la taxonomía de fallas en la presentación

## Contexto

- **Hito:** H7, preparación de la presentación de avances previa a las corridas
  oficiales.
- La diapositiva sobre fallas de la Piloto 2 explicaba las tres causas, pero no mostraba
  cuántos resultados correspondían a cada una.

## Qué se hizo

- Se tomó como base la pareja de corridas black-box válida: 465 pruebas por celda,
  930 en total.
- Se clasificaron los 120 resultados que no terminaron en `pasa`:
  - 28 no conformidades del código: 1 en A y 27 en B;
  - 34 fallas atribuibles al entorno: 3 en A y 31 en B;
  - 58 casos omitidos por el instrumento: 54 por una orden residual y 4 resultados
    asociados a criterios condicionales.
- Se actualizó el Site de la presentación para mostrar esas cifras y la igualdad
  `28 + 34 + 58 = 120`.
- La re-corrida diagnóstica quedó separada del total: reveló 14 fallas de B causadas en
  cascada por un único hueco de nonce y dos falsos fallos del harness, luego corregidos.

## Decisiones tomadas

- La unidad de conteo de la diapositiva es el resultado por AT-id en la corrida válida,
  no la cantidad de defectos raíz.
- Las re-corridas no se suman a los 120 resultados originales porque corresponden a
  otra ejecución y producirían doble conteo.
- No se formalizó una decisión estructural nueva; la clasificación aplica ADR-029 y la
  regla de veredicto de ADR-030.

## Pendientes y próximos pasos

- Ejecutar las cuatro corridas oficiales de H7 con el entorno y el harness corregidos.
- Aplicar en H8 la regla de que cada caso produce conformidad o no conformidad y deja
  registrada su causa.

## Observaciones para el meta-análisis

- El resultado bruto `falla` no equivale por sí solo a una no conformidad del SUT: 34
  de los 62 fallos black-box de la piloto provinieron del entorno.
- El resultado `skip` tampoco es neutro: los 58 skips evidenciaron huecos del
  instrumento que la metodología oficial ya no admite como veredicto final.
