# 2026-09-11 — Presentación de avances: resultados depurados y detalle de evaluación

## Contexto

- **Hito:** cierre de H6 y preparación de H7.
- Se pidió actualizar el deck para la primera reunión con directores después de las
  re-corridas de las suites web, mobile y de retiros. La versión anterior todavía daba
  protagonismo a conteos brutos contaminados por el entorno y por los instrumentos.

## Qué se hizo

- Se relevaron los resultados de `journal/2026-09-09-adr-031-suite-web-filas-no-evaluables.md`,
  `journal/2026-09-09-spec-v1-3-y-adr-029-031-aplicados.md` y
  `journal/2026-09-10-suite-mobile.md`, junto con los resultados por corrida.
- El Site pasó de 18 a 21 diapositivas y se publicó como versión 5 en la misma URL. El
  código fuente de esa versión quedó en el commit `f824017` del repositorio administrado
  por Sites.
- La explicación del RAG ahora separa disponibilidad, recuperación y decisión de diseño:
  montaje de corpus y servidor en modo lectura, herramienta MCP, 175 pasajes, ranking
  BM25, devolución de los seis pasajes mejor puntuados y registro de cada consulta.
- La sección «La vara común» distingue los tests scriptados de la evaluación que requiere
  juicio: 469 tests black-box de backend, 16 de web y 15 de mobile; frente a 57 casos
  internos de backend, 3 casos de QR mobile y 139 filas de interfaz ejecutadas por un
  agente QA con rúbrica pre-registrada.
- Las dos capturas aisladas se reemplazaron por galerías de cuatro pantallas web y cuatro
  mobile: mercado, órdenes, balances o confirmación y movimiento de fondos.
- Los resultados de la piloto se reescribieron sin usar los totales brutos anteriores
  como comparación entre modelos:
  - A pasa los 57 criterios comparables de retiros, 16/16 de web y 15/15 de mobile. Su
    única no conformidad black-box atribuible al código fuera del ruido original es el
    rechazo del token inválido en el WebSocket privado (`AT-09-04-02`).
  - B pasa 16/16 de web y 15/15 de mobile. Fuera de la re-corrida de retiros tiene 27 no
    conformidades atribuibles al código: 14 en depósitos y reorgs, 8 en trading y
    contabilidad, 4 en wallet y direcciones, y 1 en WebSocket público.
  - En la re-corrida de retiros de B, una causa de nonce produjo 14 criterios afectados;
    se informa como una causa con una cascada, no como 14 defectos independientes.
  - Se excluyen del desempeño 34 fallas por hot wallets sin fondos, 58 resultados sin
    veredicto útil del instrumento original, 5 fallos intermitentes del arranque Expo/Metro,
    2 falsos fallos del harness de retiros y una regla agregada después de generar los SUT.

## Decisiones tomadas

- Los resultados de la corrida válida y los diagnósticos de las re-corridas se muestran
  por separado para no sumar dos veces el mismo universo de criterios.
- Las fallas se informan por área y por causa raíz. El número de criterios afectados se
  conserva porque mide alcance, pero no se usa como sustituto del número de defectos.
- La coincidencia entre las 18 fallas on-chain de B y áreas cubiertas por el corpus se
  presenta como señal, no como efecto del RAG: B no hizo consultas y la piloto no permite
  atribuir causalidad.
- No se abrió un ADR: el cambio comunica resultados y decisiones metodológicas ya
  registradas; no modifica el protocolo.

## Verificación

- Se verificaron las 21 diapositivas con Playwright en 1280 × 720 y 713 × 942.
- En el viewport vertical no hay desbordes horizontales ni diapositivas más altas que la
  pantalla en las diez secciones modificadas.
- Se comprobó que no faltan imágenes, que no hay identificadores HTML duplicados y que la
  página carga sin errores de consola.

## Pendientes y próximos pasos

- Resolver antes de H7 la visibilidad de la herramienta RAG en la familia B, según el
  problema registrado en ADR-032.
- Mantener separados, en el dataset oficial, criterios afectados, causas raíz y fallas del
  entorno o del instrumento.
- Recoger en la reunión si la separación entre prueba automática y QA agéntico resulta
  clara sin explicar el harness en detalle.

## Observaciones para el meta-análisis

- La re-evaluación cambió la lectura de la piloto sin cambiar ninguna implementación:
  controlar precondiciones y reemplazar juicio por suites deterministas eliminó una parte
  material de la diferencia bruta.
- En B, un solo avance incorrecto del nonce afectó 14 criterios. Reportar sólo la tasa de
  conformidad exageraría la diversidad de sus problemas.
- La ausencia de consultas de B no demuestra que el corpus sea inútil: primero debe
  verificarse que las dos familias de CLI exponen la herramienta de forma comparable.
