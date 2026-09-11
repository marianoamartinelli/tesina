# Presentación de avances para la dirección

## Contexto

H6 está en cierre: la preparación H0–H5 está completa, la checklist de la piloto tiene
23 de 24 puntos cerrados y H7 —las cuatro corridas oficiales— es el próximo hito. La
sesión preparó material para la primera reunión de avance con los directores.

## Qué se hizo

- Se leyó el Formulario 1 de la propuesta y se trazaron sus seis objetivos contra el
  estado actual del repositorio.
- Se resumieron la estructura del dominio, el pipeline por celda y los instrumentos de
  evaluación en un deck web de 10 pantallas, con navegación por teclado y adaptación a
  mobile.
- Se incorporaron los resultados brutos y los hallazgos metodológicos de
  `piloto-02a`/`piloto-02b`. La presentación aclara que la hot wallet sin fondos y el
  estado residual contaminaron parte de la evaluación, por lo que las cifras no son un
  ranking de modelos.
- Se publicó el Site privado
  `https://avance-tesina-martinelli.marianomartinelli.chatgpt.site` y se agregó a la
  tabla de documentación en vivo del `README.md` y a la memoria
  `artifacts-publicados`.

## Decisiones

- La narrativa separa tres niveles: pregunta de investigación, método construido y
  evidencia disponible. Los detalles operativos quedan fuera salvo cuando explican un
  riesgo de validez.
- La piloto se presenta como validación del método, no como resultado del factorial.
- No se creó un ADR: la publicación no modifica metodología, protocolo ni alcance.

## Pendientes y próximos pasos

- Usar el deck en la reunión y registrar la devolución de los directores.
- Resolver ADR-032 y el último punto de H6 antes del freeze previo a H7.
- Actualizar la presentación si cambian el tratamiento del RAG o el protocolo oficial.

## Observaciones para el meta-análisis

La síntesis volvió visible una distinción que en la documentación técnica queda dispersa:
la disponibilidad del corpus no implica su uso. `piloto-02b` tuvo el servidor RAG
conectado y cero consultas. Para interpretar el factor RAG, el análisis tendrá que
reportar tanto la condición asignada como el uso observado.

También mostró que una cifra agregada de tests puede mezclar calidad del SUT con defectos
del entorno. La presentación conserva los valores brutos, pero los acompaña con las dos
causas medidas que impiden compararlos directamente.
