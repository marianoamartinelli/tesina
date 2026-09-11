# 2026-09-11 — Presentación de avances para la primera reunión con directores

**Contexto:** cierre de H6. Se revisó el Site de avances a partir de cinco comentarios
del tesista: explicar RAG por separado, desarrollar los casos internos de evaluación,
reformular el estado de los hitos para un lector sin contexto, mostrar las arquitecturas
elegidas antes de los resultados y clasificar las fallas de la Piloto 2. También se pidió
incorporar evidencia visual de lo producido.

## Qué se hizo

- El deck pasó de 10 a 16 pantallas, manteniendo la misma URL privada de Sites.
- Se agregaron pantallas específicas para el funcionamiento y contenido del RAG, cuatro
  ejemplos de pruebas internas, avance explicado como secuencia de objetivos, decisiones
  de arquitectura de A y B y tres clases de falla observadas en la Piloto 2.
- Se agregaron dos capturas de `piloto-01`: el mercado web y la vista mobile en Android.
  Se identifican como evidencia de una generación anterior; no se presentan como salida
  de `piloto-02` ni como prueba de conformidad funcional.
- La diapositiva de resultados brutos quedó separada de la explicación causal de las
  fallas. La de conclusiones conserva la advertencia de que aún no hay resultados
  experimentales oficiales.
- Se publicó la versión 2 en
  <https://avance-tesina-martinelli.marianomartinelli.chatgpt.site>.

## Decisiones

- La presentación sigue siendo breve: cada concepto nuevo ocupa una pantalla en lugar de
  acumular aclaraciones sobre las ya existentes.
- Las arquitecturas se describen como decisiones observadas, no como ventajas ni como
  criterio de puntaje.
- Los conteos se conservaron sólo cuando ayudan a interpretar el método o la piloto. No
  se agregó ningún dato que no estuviera registrado en la spec, el corpus o los journals.
- No corresponde un ADR: cambió una pieza de comunicación, no el protocolo experimental.

## Verificación

- Revisión visual en una ventana de 713 × 942 px, el tamaño de los comentarios recibidos.
- Las 16 pantallas ocupan exactamente una altura de viewport; no hay desborde vertical.
- La numeración se deriva del total de pantallas y la navegación avanzó de `01 / 16` a
  `02 / 16` en la prueba del navegador.
- El despliegue privado de Sites terminó en estado `succeeded` y conservó la URL.

## Pendientes

- Recorrer el deck con los directores y anotar dudas que indiquen qué conceptos todavía
  requieren contexto antes de las corridas oficiales.
- Mantener las conclusiones de la presentación separadas de los resultados oficiales de
  H7 cuando esas corridas existan.

## Observaciones para el meta-análisis

- Los comentarios mostraron que siglas del repositorio (`H0–H7`) y categorías resumidas
  (`casos internos`) no son autoexplicativas fuera del trabajo cotidiano del tesista.
- Separar datos brutos, causa de la falla y cambio metodológico evita que una piloto
  descartable se lea como comparación entre modelos.
