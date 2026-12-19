# Roadmap de hitos

Desde el 2026-12-01 el experimento vigente es el del nodo Monero
([ADR-034](decisiones/ADR-034-experimento-nodo-monero-y-planificacion.md)); sus hitos se
definen con el protocolo. El de la wallet (ADR-033, al final) no se ejecuta. Los hitos H0–H9 son del experimento 2×2 sobre el
exchange completo.

Estado: `[ ]` pendiente · `[~]` en curso · `[x]` completado · `[-]` no se ejecuta. Cada hito cerrado se
registra en `journal/` y, si implicó decisiones estructurales, en `decisiones/`.

## Experimento nodo Monero (ADR-034)

Harness y diseño en [`experimento-monero/`](experimento-monero/README.md); borrador del
protocolo en [`experimento-monero/protocolo.md`](experimento-monero/protocolo.md).

- [x] **M1 — Harness.** Pipeline del agente, red de desarrollo con captura, nodo de
  referencia, corpus, evaluación de nodos y de planes, consumo e integridad. *(2026-12-01:
  probado de punta a punta en regtest con un nodo mínimo que cumple el contrato.)*
- [x] **M2 — Nodo de referencia sincronizado** en la PC, con P2P y RPC restringido
  alcanzables desde la Mac. *(2026-12-15: mainnet sincronizada desde el 2026-12-14
  19:56 UTC hasta ~09:49 UTC del 15 (~13 h 53 min); cifras y observaciones en
  [`journal/2026-12-15-cierre-m2-nodo-sincronizado.md`](journal/2026-12-15-cierre-m2-nodo-sincronizado.md).)*
- [x] **M3 — Verificación en red principal.** `arranque.json` real, dificultad del nodo
  mínimo contra la referencia, hechos pendientes de la clave de planes, una sesión mínima
  del agente en su contenedor por familia. *(2026-12-17: `nodo-con-corpus-low-r3` (familia
  `a`, código, mainnet, código 0) y `plan-b-con-corpus-r1` (familia `b`, planificación,
  código 0), ambas revisadas; cifras y salvedades en
  [`journal/2026-12-17-b-nodo-minimo-al-contrato.md`](journal/2026-12-17-b-nodo-minimo-al-contrato.md).)*
- [x] **M4 — Corrida de prueba y protocolo congelado.** Descartable; fija repeticiones y
  tope por sesión. *(2026-12-17: la corrida de prueba fue el piloto qwen4 (14-15/12) más
  las verificaciones M3 (17/12); decisiones del tesista y congelados en el ADR-037 y en
  [`journal/2026-12-17-c-cierre-m4-y-listo-m5.md`](journal/2026-12-17-c-cierre-m4-y-listo-m5.md).)*
- [x] **M5 — Corridas oficiales.** 4 celdas de codificación en paralelo y 4 de
  planificación, antes de cualquier actualización de red. *(2026-12-18: ocho corridas
  válidas; resultados en [`journal/2026-12-18-m5-corridas-oficiales.md`](journal/2026-12-18-m5-corridas-oficiales.md).)*
- [x] **M6 — Evaluación y análisis.** *(2026-12-19: clave v2 de 273 hechos, calificación
  final de 1.376 afirmaciones y dataset en [`experimento-monero/analisis/m5-oficial-20261218/`](experimento-monero/analisis/m5-oficial-20261218/README.md); cierre en [`journal/2026-12-19-m6-evaluacion-y-analisis.md`](journal/2026-12-19-m6-evaluacion-y-analisis.md).)*
- [~] **M7 — Redacción de la tesina.** Lista para comenzar con los resultados de M6;
  mantener las salvedades de la síntesis de M6 para lo que sigue `sin_clave`.

## Fase preparatoria (restante)

- [x] **H0 — Infraestructura del repo.** Estructura de versionado, ADRs, journal,
  plantillas de manifest, roadmap. *(2026-07-04)*
- [x] **H1 — Spec freeze.** Auditoría final de la spec (consistencia de AT-ids,
  referencias cruzadas, precedencia de errores, invariantes) y tag `spec-v1.0`.
  A partir del tag, la spec es **inmutable** para el experimento: las 4 corridas
  reciben exactamente ese commit. *(2026-07-05 — tag `spec-v1.0`; 57 HUs,
  693 AT-ids; ~50 correcciones de consistencia, ver journal. Re-freeze como
  **`spec-v1.1`** el mismo día, antes de toda corrida: ADR-006 cierra 17 decisiones
  (defectos hallados al construir la suite de H5 más 2 menores ya conocidos de H1)
  con AT-ids intactos. **Segundo re-freeze como `spec-v1.2` el 2026-09-06** (ADR-024,
  tras la pre-piloto): el rate limiting de `/auth/*` pasa de opcional a obligatorio y
  determinista, 60 por origen en 60 s; AT-ids y catálogo intactos. **Tercer re-freeze
  como `spec-v1.3` el 2026-09-09** (ADR-029 y ADR-030, tras piloto-02): hot wallet
  única y observable (HU-06-05 nueva, AT-06-05-01..05: 58 HUs, 698 AT-ids) y cinco
  reglas condicionales fijadas; los 693 AT-ids previos intactos. Las corridas pinnean
  v1.3.)*
- [x] **H2 — Protocolo experimental pre-registrado.** Documento que fija, antes de
  cualquier corrida: criterios de intervención humana (cuándo intervenir, cómo se
  clasifica según las 8 causas raíz de la propuesta), orden de construcción
  (backend → web → mobile), presupuestos por corrida (tokens/costo/tiempo), qué se
  registra y cómo. Se congela como ADR + documento en `evaluacion/`.
  *(2026-07-05 — `evaluacion/protocolo.md` v1.0 + ADR-004; presupuestos
  provisionales hasta la piloto.)*
- [x] **H3 — Corpus RAG.** Curaduría de BIPs 32/39/44, EIP-155 y estándares de soporte
  (ERC-20/EIP-20, EIP-55, gas/JSON-RPC según se decida). Manifest con fuente, versión
  y hash de cada documento. Congelado antes de las corridas. *(2026-07-05 — 9
  documentos con manifest y SHA-256; EIP-681 incluido, EIP-1559 excluido
  deliberadamente; ver journal.)*
- [x] **H4 — Pipeline/harness de agentes.** Instalación y configuración de los dos
  harness (Claude Agent SDK y OpenAI Agents SDK), pinneo de model IDs exactos,
  integración RAG conmutable, paridad de prompts/etapas entre condiciones.
  *(2026-07-05 — ADR-005: paridad por equivalencia funcional, RAG BM25 determinista,
  `claude-opus-4-8` vs `gpt-5.5`; verificador de paridad con 39 chequeos; ejecución
  end-to-end con API keys pendiente para la piloto. **Revisado el 2026-08-16 por
  ADR-009**, que reemplaza a ADR-005 dentro de la ventana H6: los harness pasan a ser
  los CLI de cada proveedor, el RAG se entrega como un único servidor MCP stdio y los
  model IDs se re-pinnean a `claude-opus-5` / `gpt-5.6-sol` con effort `xhigh` (que
  ADR-027 baja a `medium` el 2026-09-08). El
  algoritmo BM25 y la paridad de etapas/prompts no cambian; la reescritura del código
  —ítem 17 de la checklist H6— se hizo el 2026-08-16: `harness_a/orquestar.py` y
  `harness_b/orquestar.py` sobre `comun/`, RAG como servidor MCP stdio único y
  `verificar_paridad.py` reescrito a 77 chequeos. Falta ejecutarlo contra los CLI
  reales, que es la piloto misma.)*
- [x] **H5 — Harness de evaluación.** Suite de tests de aceptación **black-box**
  contra el contrato HTTP/WS de la épica 09, escrita una sola vez y reutilizable
  contra las 4 implementaciones; rúbricas para clientes web/mobile; procedimiento de
  detección de alucinaciones de dominio; tooling de métricas estáticas. Construida
  **antes** de las corridas para eliminar sesgo del evaluador. *(2026-07-05 — 449
  funciones de test / 521 ATs backend cubiertos (455 con test + 66 no-automatizables
  justificados, que evalúa el agente white-box de ADR-007 en H8); rúbricas 78+94 ATs;
  entorno on-chain local determinista; los hallazgos de spec detectados al construir
  la suite se corrigieron vía ADR-006 (re-freeze `spec-v1.1`, ver H1); quedan 2
  TODO-REVISAR (status HTTP del reenvío idempotente de retiros,
  `test_ep08_solicitud.py`) a resolver en la piloto. **Revisado el 2026-08-16 dentro de
  la ventana H6:** la partición pasa a **465 automatizados + 56 white-box** (ADR-011,
  **Aceptado el 2026-08-17**) al migrar a tests condicionales los 10 ATs de persistencia
  que alegaban falta de control del ciclo de vida del SUT; la suite pasa a 456 funciones
  de test; los 2 TODO-REVISAR quedan resueltos con el criterio `{200, 202}`, ratificado
  el mismo día.)*

## Fase de ejecución comparativa

- [ ] **H6 — Corrida piloto.** Una corrida completa con configuración descartable
  (no cuenta para el 2×2) para debuggear protocolo, harness, registro y evaluación.
  Los defectos encontrados ajustan H2–H5 antes de congelar el protocolo definitivo.
  Entrada y salida de la ventana:
  [`runs/piloto-01/checklist-h6.md`](runs/piloto-01/checklist-h6.md). La ventana
  comprende `piloto-01` (corrida completa con el harness A) y `piloto-02` (smoke
  end-to-end del harness B). Desde ADR-009 incluye además la reescritura del pipeline
  para orquestar los CLI (ítem 17) y la validación del set de roles
  implementador/revisor. Desde **ADR-018** la precede una **corrida pre-piloto**
  (`pre-piloto-a` / `pre-piloto-b`, descartables) sobre un universo reducido de la spec.
  **Corrida completa el 2026-08-24:** las 6 etapas con sus 6 smokes, sin intervenciones de
  las categorías 1–8, más la evaluación (black-box, white-box con dos pasadas por celda y
  métricas estáticas). Dejó **27 hallazgos** (22 el 2026-08-24, 5 más en el cierre del
  2026-09-06: los subagentes de B no estaban en el registro, ADR-023) y **ocho ADRs
  (018–025)**, `protocolo.md` en **v1.6**, `spec-v1.2` y la paridad en **146 chequeos**.
  **ADR-026 (2026-09-06)** pasa la evaluación a agentes (juez tercero Grok Build, dos
  pasadas + arbitraje; protocolo **v1.7**). **Pre-piloto-2 completa el 2026-09-07**
  (`runs/pre-piloto-2/`): las dos celdas generadas y evaluadas de punta a punta por
  agentes, 11 hallazgos más, checklist H6 en **20 de 24** (abiertos 1, 2, 19 y 22).
  **`piloto-01` corrida el 2026-09-07/08** (`runs/piloto-01/`): spec completa a `xhigh`,
  harness A con RAG, 3 etapas completas sin intervenciones 1–8 y un corte por rate limit
  continuado; USD 704,07, 44 698 loc; black-box 459/5/1, rol revisor y alucinaciones
  evaluados; white-box y rúbricas pendientes por el pool de Grok (H3-06). Checklist en
  **22 de 24**: quedan el 2 y el 22, que sólo mide una corrida de B.
  El 2026-09-06 el tesista tomó las decisiones que quedaban (H-12, consumo, H-19,
  `skip = 0`, ADR-023, H-25, arbitraje) y se aprovisionó el emulador Android para la
  rúbrica mobile. Estado por componente y defectos en
  [`runs/pre-piloto/`](runs/pre-piloto/). *(En curso — **16 de los 24 ítems** de la checklist cerrados al
  2026-08-23: pipeline reescrito, protocolo **v1.2**, partición 465/56, rúbrica del rol
  revisor, manifest de `piloto-01`, agentes contenedorizados y orden de las 4 celdas
  sorteado, imágenes de contenedor construidas y entorno on-chain verificado.
  ADR-011/012/013 Aceptados el 2026-08-17; ADR-014/015/016 el 2026-08-23. **Los 8 ítems
  abiertos necesitan todos la corrida misma**; el bloqueante de arranque es la
  autenticación del CLI de A dentro del contenedor. Ningún CLI de agente ejecutó una
  etapa todavía.)*
  **piloto-02 (2026-09-08/09):** `piloto-02a` (A) y `piloto-02b` (B), con RAG y el pipeline
  de ADR-027, generadas en paralelo (7 h 47 y 4 h 27; USD 452 A) y evaluadas enteras: black-box
  460/4/1 y 350/58/57, white-box 56/56 y 54/1/1, rúbricas y rol revisor con dos pasadas (sin
  arbitraje en tres rúbricas por consumo). Siete hallazgos H4 en `runs/piloto-02a/hallazgos.md`.
  **Correcciones post piloto-02 (2026-09-09/10):** ADR-028 a ADR-031 aceptados y aplicados
  (re-freeze **`spec-v1.3`**, protocolo **v1.11**, `suite-mobile` construida y corrida
  contra los dos clientes, cadena local como precondición dura de `suite-at`). Re-corrida
  de la épica 08 con la hot wallet fondeada sobre los dos SUT: confirma que las fallas de
  `resultados-at.csv` (3 de A, 31 de B) eran de entorno, no de la implementación
  (`runs/piloto-02{a,b}/re-corrida-ep08/`). Dos correcciones de harness que no eran del
  SUT (cadencia de polling contra un rate limit legítimo; una carrera esperando un estado
  intermedio que un SUT rápido puede saltear) y un flake de Metro/Expo Go mitigado con
  reintentos, documentado en `journal/2026-09-10-suite-mobile.md`.
- [-] **H7 — Corridas oficiales.** *(No se ejecuta, ADR-033.)* Las 4 celdas del factorial, en ventana temporal
  corta (los modelos comerciales cambian), en el orden sorteado el 2026-08-23:
  **B-sin-RAG → A-sin-RAG → B-con-RAG → A-con-RAG**.
  Cada corrida: repo propio + manifest + log de intervenciones + métricas.
- [-] **H8 — Evaluación.** *(No se ejecuta, ADR-033.)* Ejecución del harness de evaluación sobre las 4
  implementaciones; consolidación del dataset comparativo en `analisis/`.

## Fase de análisis y cierre

- [-] **H9 — Análisis comparativo.** *(No se ejecuta sobre el 2×2, ADR-033; el análisis
  pasa a W7.)* Efectos principales (modelo, RAG), interacción,
  patrones cualitativos por categoría de intervención, meta-análisis del journal.
- [ ] **H10 — Redacción y defensa.** Documento final en `tesis/`.

## En paralelo (sin dependencia de corridas)

- [ ] **Estado del arte** (capítulo 2): puede empezar ya — MetaGPT, ChatDev, SWE-Agent,
  AgentMesh, RAG, arquitectura de exchanges, BIPs/EIPs.
- [ ] **Capítulos 3 y 4** (caso de estudio y diseño experimental): redactables apenas
  cierren H1 y H2, sin esperar resultados.

## Experimento wallet (ADR-033)

*No se ejecuta: reemplazado por ADR-034 el 2026-12-01.*

Diseño, reglas fijadas y puntos abiertos en
[`experimento-wallet/README.md`](experimento-wallet/README.md). Plan de hitos propuesto
el 2026-11-23.

- [ ] **W1 — Protocolo pre-registrado.** Cierra los puntos abiertos del diseño (alcance
  exacto, repeticiones, IDs de modelo, regla de la celda con RAG que no consulta,
  evaluador, medición de linting y cobertura) antes de cualquier corrida.
- [ ] **W2 — Corpus ampliado.** Especificaciones de keccak-256, secp256k1, firma
  determinista, AES-256-GCM y RLP, con manifest y hash; congelado antes de las corridas.
- [~] **W3 — Pipeline.** Imagen del agente con Python y sin dependencias, salida de red
  limitada a la API del proveedor y la cadena local, prompts por condición de corpus,
  esfuerzo como parámetro, y verificación de que el modelo B ve la herramienta del RAG.
  *(2026-11-23: escrito sobre opencode 2 para los dos modelos, imágenes construidas y
  aislamiento verificado; falta la primera sesión dentro del contenedor.)*
- [~] **W4 — Harness de evaluación.** Criterios de aceptación del alcance, chequeo de
  dependencias vacías, métricas estáticas con linting y cobertura, y reporte por causa.
  *(2026-11-23: escrito, con auditoría de integridad; probado sin un sistema que
  implemente la wallet. Falta el instrumento para los 29 criterios que requieren
  juicio.)*
- [ ] **W4b — Nivel exigente.** Spec, datos, corpus y suite de aceptación de claves y
  firmas de validador sobre BLS12-381, a partir de los vectores de prueba oficiales.
- [ ] **W5 — Corrida de prueba.** Descartable; mide el costo por celda y fija las
  repeticiones.
- [ ] **W6 — Corridas oficiales.** 16 celdas por la cantidad de repeticiones fijada.
- [ ] **W7 — Evaluación y análisis.** Efectos de modelo, corpus y esfuerzo, y la
  interacción corpus × esfuerzo de la hipótesis.

