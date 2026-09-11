# Evaluación — harness y protocolo

Artefactos del hito H5 (construidos **antes** de las corridas para eliminar sesgo del
evaluador) y del hito H2 (protocolo experimental pre-registrado).

## Contenido

- **`protocolo.md`** — protocolo experimental pre-registrado (v1.11): criterios de
  intervención humana y su clasificación (8 causas raíz), orden de construcción,
  procedimiento de corrida y de evaluación paso a paso. Congelado por
  [ADR-004](../decisiones/ADR-004-protocolo-experimental-preregistrado.md); única
  ventana de ajuste: la ventana piloto (H6), cerrada con ADR-029/030/031.
- **`rubricas/`** — rúbricas pre-registradas para los clientes (una fila por AT-id,
  veredicto `PASA`/`FALLA`; sin `NO_EVALUABLE` desde ADR-030 D3): `epica-10-web.md` v1.3
  (78 AT + `AT-10-E2E-01`, de los que 63 son del juez agéntico y 16 los verifica
  `suite-web`) y `epica-11-mobile.md` v1.3 (94 AT: 76 del juez, 15 de `suite-mobile` y
  3 del white-box, `filas-white-box-mobile.yaml`; ADR-031). Las completa el agente
  tercero una sola vez
  por corrida en H8, en el mismo orden. El procedimiento de archivado y export por
  corrida (copia completada + CSV en `runs/<id>/rubricas/`) está en
  [`rubricas/README.md`](rubricas/README.md).
- **`alucinaciones.md`** — procedimiento pre-registrado de detección y conteo de
  alucinaciones de dominio (categorías C1–C6, regla de doble conteo con fallos de AT,
  barrido mecánico por grep + verificación contra el corpus congelado, unidad de
  conteo; la ejecuta el agente tercero en una sola pasada, ADR-026 y ADR-028).
- **`metricas-estaticas/`** — criterios pre-registrados de métricas estáticas
  comparables entre lenguajes (cloc 2.10, lizard 1.23.0, jscpd 5.0.11, dependencias
  directas, cobertura de tests propios) y `medir.sh` que vuelca
  `runs/<id>/metricas-estaticas.csv`. El linting específico de framework y las métricas
  estéticas quedan explícitamente fuera (ver su README §3).
- **`agente-evaluador/`** — framework del **agente evaluador white-box**
  ([ADR-007](../decisiones/ADR-007-agente-evaluador-white-box.md)) para los 57 ATs
  de las épicas 01–09 declarados no automatizables
  ([ADR-011](../decisiones/ADR-011-particion-automatizable-white-box.md) fija la
  partición, 469/57 sobre `spec-v1.3`) y las 3 filas de QR de la rúbrica mobile
  (ADR-031; las otras 15 reclasificadas las decide `suite-mobile`): `briefing.md` v1.3
  (instrucciones congeladas, pasadas verbatim en cada celda), `rubrica-white-box.md`
  v1.4 (checklist operativo de las 60 entradas: familias de procedimiento, pasos,
  evidencia mínima y criterio cerrado) y `plantilla-resultados.yaml` v1.5 (formato de
  salida obligatorio, 60 items).
  Incluye `validar-resultados.py`, que valida mecánicamente la salida del agente
  (`--final`) antes de archivarla. Una pasada por celda, ejecutada por el agente tercero
  (ADR-026, ADR-028); resultado en `runs/<id>/no-automatizables/veredicto-final.yaml`,
  nunca mezclado con la suite; ningún humano firma veredictos.
- **`pre-piloto/`** — selección de la evaluación reducida de la corrida pre-piloto
  ([ADR-018](../decisiones/ADR-018-corrida-pre-piloto.md)): `alcance.yaml` (qué HU entran)
  y `seleccionar.py`, que lo expande a AT-ids y a nodeids de pytest (78 ATs = 56
  black-box + 22 white-box). No modifica ningún instrumento: los invoca acotados.
- **`suite-web/`** — tests scriptados del **cliente web** con Playwright y backend
  sintético ([ADR-031](../decisiones/ADR-031-filas-no-evaluables-a-pruebas-deterministas.md);
  instrumento del protocolo v1.10, §3 paso 6.4): las 16 filas de la rúbrica web cuyo
  Gherkin exige inyectar o retener respuestas del backend o mensajes del WebSocket
  (`filas.yaml`) se deciden `pasa`/`falla` de forma determinista y salen de la rúbrica
  agéntica. Reporta `runs/<id>/suite-web/resultados-at-web.csv` con el esquema de
  `suite-at`; `analisis/tablas.py` la combina con la rúbrica en la tasa de la épica 10.
  Sólo se corre en H8.
- **`suite-mobile/`** — el equivalente para el **cliente mobile** (ADR-031 D2 vía SM;
  protocolo v1.11, §3 paso 6.4): un proxy HTTP+WebSocket local en Python que reenvía al
  backend de la celda y responde sintético sólo en el recurso que cada fila necesita, la
  app Expo servida contra el proxy y flujos Maestro sobre el emulador `tesina-eval`.
  Decide 15 de las 18 filas mobile reclasificadas (`filas.yaml`); las 3 de QR siguen en
  el white-box. Reporta `runs/<id>/suite-mobile/resultados-at-mobile.csv`; la tasa de la
  épica 11 combina las tres fuentes. Sólo se corre en H8, una celda por vez.
- **`suite-at/`** — suite de tests de aceptación **black-box** contra el contrato
  HTTP/WebSocket de la épica 09. Se escribe una sola vez y corre idéntica contra las
  4 implementaciones; reporta por **AT-id** (`resultados-at.csv`). Cubre backend
  (épicas 01–09, 526 ATs). Incluye el catálogo completo de 698 ATs
  (`catalogo-at.csv`), los helpers documentados (`HELPERS.md`), el entorno on-chain
  local (anvil chainId 11155111 + USDC-mock) con el contrato de arranque del SUT, y
  la declaración de ATs no automatizables. **Sólo se corre en H8** (regla de
  no-exposición, ver su README).

## Contenido pendiente de construcción (H6)
- **`rubricas/`** — la "rúbrica del rol revisor del agente" (análisis cualitativo),
  complementaria a las de épicas 10–11, quedó anunciada en H5 pero no construida.
  **Deja de ser una decisión abierta:** ADR-009 Decisión 4 incorpora un rol `revisor`
  al set de roles del pipeline (implementador → revisor → pase correctivo), así que la
  rúbrica **se construye y se pre-registra** antes de H7. Si el set de roles cambia al
  validarse en la piloto, la rúbrica lo sigue
  (ver [`runs/piloto-01/checklist-h6.md`](../runs/piloto-01/checklist-h6.md),
  ítem 12).
