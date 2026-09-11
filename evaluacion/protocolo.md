# Protocolo experimental pre-registrado — v1.11

- **v1.11 (2026-09-10, [ADR-031](../decisiones/ADR-031-filas-no-evaluables-a-pruebas-deterministas.md)
  D2 vía SM):** existe `suite-mobile`, el instrumento determinista del cliente mobile.
  Cambios: §3 paso 6.1 la **cadena local de la celda es precondición dura** de la suite
  black-box (`correr-suite.sh` la verifica antes y después de pytest; si deja de
  responder durante la corrida, la corrida es inválida y se repite entera); paso 6.3 el
  white-box queda en 60 entradas (rúbrica white-box v1.4: 57 backend + las 3 filas de QR);
  paso 6.4 `suite-mobile` decide 15 de las 18 filas mobile reclasificadas
  (`suite-mobile/filas.yaml`; rúbrica mobile v1.3) y la tasa de la épica 11 combina tres
  fuentes; §9 y §10 lo registran. Todo lo demás se conserva verbatim de la v1.10.
- **v1.10 (2026-09-09, [ADR-029](../decisiones/ADR-029-custodia-hot-wallet-gas-y-fees-en-la-spec.md),
  [ADR-030](../decisiones/ADR-030-lo-no-probado-es-no-conformidad.md) y
  [ADR-031](../decisiones/ADR-031-filas-no-evaluables-a-pruebas-deterministas.md)):**
  lo que no se pudo probar es no conformidad, y las filas que el juez agéntico no puede
  provocar salen de sus rúbricas. Cambios: §2.1, §3 paso 1 y §8 pinnean `spec-v1.3` (hot
  wallet única y observable, HU-06-05; cinco reglas condicionales fijadas; 698 AT-ids,
  partición backend 469/57); §3 paso 6.1 la emisora se lee de `GET /api/v1/hot-wallet`
  —sin sonda— y el fondeo verificado es precondición dura de la suite; paso 6.2 sin
  `skip` ni `sin_test` (corrida inválida si quedan); pasos 6.3 y 6.4 sin `NO_EVALUABLE`
  en ningún instrumento del juez, `suite-web` como instrumento de la épica 10 (16 filas)
  y el white-box con las 18 filas mobile reclasificadas; §9 y §10 registran las versiones
  nuevas de rúbricas y briefings, `suite-web` y los denominadores. Todo lo demás se
  conserva verbatim de la v1.9.
- **v1.9 (2026-09-09, [ADR-028](../decisiones/ADR-028-evaluador-una-sola-pasada-por-instrumento.md)):**
  el evaluador corre **una sola pasada** por instrumento y por celda; su salida es el
  veredicto final. Sin pasada 2 ni arbitraje: la concordancia intra-evaluador deja de
  medirse por celda y queda declarada como amenaza, con la medida de `piloto-02` como
  única estimación. Cambian §3 pasos 6.3 y 6.4, §9 y §10. Los briefings no se editan.
  Todo lo demás se conserva verbatim de la v1.8.
- **v1.8 (2026-09-08, [ADR-027](../decisiones/ADR-027-revisor-como-subagente-effort-medium-y-evaluacion-por-sesiones.md)):**
  menos consumo por celda, con lo que midió `piloto-01`. Cambios: §2.3 la secuencia por
  etapa pasa a un solo rol de sesión, `orquestador`, que lanza implementador → revisor →
  pase correctivo como subagentes por alcance, con no más de 3 en simultáneo; §2.4 y §2.5
  `effort medium` en las 4 celdas y en el evaluador; §3 paso 6.4 las rúbricas web y mobile
  corren en sesiones serializadas por sección; §6 el gasto del evaluador se contabiliza
  como USD equivalente; §9 y §10 lo reflejan. La rúbrica del rol revisor queda pendiente
  de re-pre-registro contra los artefactos nuevos. Todo lo demás se conserva verbatim de
  la v1.7.
- **v1.7 (2026-09-06, [ADR-026](../decisiones/ADR-026-evaluacion-gestionada-por-agentes.md)):**
  la evaluación es gestionada íntegramente por agentes. Todo paso con juicio —white-box,
  rúbricas web/mobile/rol revisor, alucinaciones— lo ejecuta un **agente tercero** (Grok
  Build, `grok-4.6`) en dos pasadas independientes más un arbitraje por agente; el tesista
  opera y no emite veredictos. Cambian §2.5, §3 paso 4, §9 y §10; el espejo de ADR-007 §3.5
  se retira. Todo lo demás se conserva verbatim de la v1.6.
- **v1.6 (2026-09-06, [ADR-025](../decisiones/ADR-025-protocolo-v1-6-cierre-de-la-ventana-h6.md)):**
  cierra la ventana H6 con lo que la corrida pre-piloto midió. Cambios: §1 el factor RAG
  pasa a ser «disponible e instruido»; §2.1 y §3 pinnean `spec-v1.2`
  ([ADR-024](../decisiones/ADR-024-reapertura-controlada-spec-v1.2-rate-limiting.md));
  §5.8 la continuación por rate limit es el camino estándar; §6 las 4 oficiales corren
  bajo suscripción; §8 la reapertura de `spec-v1.2`; §9 rúbrica web v1.1 y emulador
  Android como precondición de la rúbrica mobile; §10 `duracion_min` declarada
  no-métrica. Todo lo demás se conserva verbatim de la v1.5.
- **Estado (v1.2):** esta versión reemplaza a la **v1.1**, congelada por
  [ADR-012](../decisiones/ADR-012-protocolo-experimental-v1-1.md) (2026-08-17), que a su
  vez había reemplazado a la v1.0 de
  [ADR-004](../decisiones/ADR-004-protocolo-experimental-preregistrado.md) (2026-07-05).
  La congela [ADR-016](../decisiones/ADR-016-sin-topes-de-presupuesto.md), **Aceptado**
  el 2026-08-23: rige desde esa fecha y antes de la primera corrida oficial. Ni ADR-004
  ni ADR-012 se editan. **Único cambio de v1.1 → v1.2:** §6 pierde los topes de
  presupuesto y §5.7 pierde la rama de abandono por agotamiento; todo lo demás se
  conserva verbatim.
- **Ventana de ajuste:** la única prevista por ADR-004 punto 2 — los defectos que revele
  la **corrida piloto** (H6). Si la piloto revela defectos adicionales, se produce una
  v1.3 más un ADR que reemplace a ADR-016, **antes** de la primera corrida oficial.
  Durante las corridas oficiales (H7) el protocolo es **inmutable**.
- **Propósito:** fijar, antes de cualquier corrida, las reglas que hacen comparables a
  las 4 celdas del factorial 2×2: cuándo interviene el humano y cómo se clasifica cada
  intervención, en qué orden se construye, qué se mide y qué se registra.
  Todo criterio definido "sobre la marcha" invalidaría la comparación entre celdas.

---

## 1. Diseño experimental (referencia)

Factorial 2×2 — factor **modelo** (A: **Claude Code CLI**, `claude -p`; B: **Codex CLI**,
`codex exec`) × factor **RAG** (sin / con corpus de BIPs y EIPs). Desde v1.6 el factor RAG
es **RAG disponible e instruido**: el prompt de sistema, byte-idéntico en las 4 celdas,
instruye consultar la herramienta de estándares *si está disponible* (ADR-025 Decisión 1),
porque en la pre-piloto ninguna familia la usó por iniciativa propia con la épica 06 en el
alcance (`runs/pre-piloto/hallazgos.md`, H-12). En las celdas sin RAG la instrucción no
tiene a qué referirse y es inerte. El factor "modelo" es
la comparación producto-contra-producto entre los dos agentes de coding que cada
proveedor publica como su oferta principal
([ADR-009](../decisiones/ADR-009-harnesses-como-cli-y-orquestador-de-roles.md)
Decisión 1); en v1.0 este factor estaba definido sobre los SDK de agentes de cada
proveedor.

Cuatro corridas oficiales (`a-sin-rag`, `a-con-rag`, `b-sin-rag`, `b-con-rag`) más la
**ventana piloto (H6)**, descartable, que comprende dos corridas: **`piloto-01`**
(corrida completa con el harness A) y **`piloto-02`** (smoke end-to-end del harness B
sobre una etapa acotada). Ninguna de las dos entra en el dataset; sus manifests e
intervenciones se marcan como descartables.

Variables dependientes (según la propuesta): tasa de ATs superados por AT-id,
intervenciones humanas por causa raíz, alucinaciones de dominio, métricas estáticas,
adherencia a estándares on-chain.

## 2. Variables controladas (constantes entre celdas)

Idénticos en las 4 corridas oficiales, pinneados en el manifest de cada corrida
**antes** de iniciarla:

1. **La spec:** el commit del tag `spec-v1.3`
   ([ADR-029](../decisiones/ADR-029-custodia-hot-wallet-gas-y-fees-en-la-spec.md) y
   [ADR-030](../decisiones/ADR-030-lo-no-probado-es-no-conformidad.md) D5, que re-congelan
   la `spec-v1.2` de ADR-024 con la hot wallet única y observable —HU-06-05, AT-06-05-01..05—
   y las cinco reglas que admitían más de una lectura fijadas; 698 AT-ids). Es el único
   contenido del repo satélite al arrancar.
2. **El corpus RAG** (sólo celdas con RAG): mismo commit de `corpus/` para ambas, servido
   por un único servidor MCP stdio compartido por las dos familias (ADR-009 Decisión 2).
3. **El pipeline:** mismas etapas y mismo orden; mismos prompts de sistema, de etapa y de
   **rol**; un solo rol de sesión por etapa, `orquestador`, que reparte la etapa en
   alcances y por cada uno lanza implementador → revisor → pase correctivo como
   subagentes, con no más de 3 en simultáneo (ADR-027, que reemplaza la secuencia de tres
   sesiones de ADR-009 Decisión 4 y la instrucción de delegación de
   [ADR-010](../decisiones/ADR-010-delegacion-contexto-y-evaluador.md) Decisión 1);
   todo definido una sola vez en `pipeline/comun/etapas.yaml` y `pipeline/comun/prompts/`;
   mismas herramientas habilitadas. Sólo cambian la familia de harness y el conmutador RAG. La
   paridad se verifica mecánicamente con `pipeline/verificar_paridad.py` antes de cada
   corrida.
4. **Los model IDs y el `effort`:** exactos, pinneados por ADR-009 Decisión 3
   (`claude-opus-5` en A, `gpt-5.6-sol` en B) y ADR-027 (`effort: medium` en ambas
   familias, agente principal y subagentes; hasta v1.7, `xhigh`), porque los defaults de
   los CLI no coinciden. El manifest registra además la **versión exacta
   de cada CLI** (ADR-009 Decisión 5) y, en las celdas B, `model_context_window`
   (ADR-010 Decisión 2).
5. **El evaluador:** el **agente tercero** de ADR-026 —Grok Build `grok-4.6`, `effort
   medium` (ADR-027; hasta v1.7, `xhigh`), mismo runner, mismos briefings (por hash) y
   misma versión de CLI en las 4 celdas—. El tesista es el **operador**: levanta entornos, corre los runners en el
   orden de §10.2 y archiva; no emite ni revisa veredictos. (Hasta v1.6: «el evaluador
   humano: el tesista».)
6. **Este protocolo:** criterios de intervención, medición y registro.
7. **La ventana temporal:** las 4 corridas oficiales se ejecutan en una ventana corta
   (objetivo: ≤ 2 semanas entre la primera y la última) para minimizar la deriva de los
   modelos comerciales.

## 3. Secuencia de una corrida (idéntica ×5)

1. **Crear el repo satélite limpio** (`tesina-run-<id>`) que contiene únicamente la
   spec pinneada a `spec-v1.3`. Registrar el hash del commit inicial.
2. **Completar y commitear el manifest** (secciones 1–4 de
   `runs/plantillas/manifest.template.yaml`) antes de que el agente ejecute nada.
3. **Ejecutar el pipeline** con la configuración de la celda, en el orden de
   construcción de la sección 4, una etapa por vez con
   `pipeline/lanzar-etapa.sh <celda> <etapa> [--desde-paso N]`: el orquestador corre con
   `nohup`, desacoplado de la terminal y de cualquier sesión de agente que opere la
   corrida, con salida en `<repo>/../logs/orquestador-<etapa>-<timestamp>.out` y PID en
   el `.pid` vecino (`pipeline/README.md` §"Cómo correr una etapa"; H4-02 de piloto-02).
4. **Registrar cada intervención humana en el momento** (sección 5), en
   `runs/<id>/intervenciones.md`.
5. **Cerrar la corrida:** completar la sección 5 del manifest (timestamps, costo,
   tokens, total de intervenciones) y **congelar el repo satélite** (sólo lectura).
   Cualquier corrección posterior invalida la medición.
6. **Evaluar** (H8, posterior e independiente), en este orden:
   1. Levantar el entorno on-chain y arrancar el SUT congelado con el contrato de
      arranque (`suite-at/entorno/README.md`): anvil propio de la celda
      (`levantar-cadena.sh`), SUT en contenedor con `servir-sut.sh` (persistencia en
      **volumen Docker**, nunca en un bind mount: H4-07), cliente web con
      `servir-web.sh`, emulador y Metro con `rubricas/preparar-mobile.sh` (Expo Go del
      SDK del SUT y variable de URL del propio SUT: H2-11), y el **fondeo de la hot
      wallet**: la emisora se lee de `GET /api/v1/hot-wallet` (HU-06-05 de `spec-v1.3`;
      la sonda de emisora y su salida `SIN_HOT_WALLET` se retiran, ADR-029 D6) y se
      fondea con `fondear.py <hot-wallet> --eth 100 --usdc 1000000` (100 ETH y
      1 000 000 USDC = 10¹² USDC-min). Incluye la exportación de
      **`SUITE_CMD_REINICIO_SUT`** — comando provisto por el evaluador que mata el
      proceso del SUT, preserva su persistencia y lo relevanta. Es **precondición dura**:
      21 ATs de persistencia (INV-8) dependen de él y sin él la suite no arranca; la
      regla es `skip = 0` **y** `sin_test = 0`, verificada por el propio plugin de
      reporte, que declara la corrida inválida (exit ≠ 0) si no se cumple
      ([ADR-030](../decisiones/ADR-030-lo-no-probado-es-no-conformidad.md), que enmienda
      el corolario de [ADR-011](../decisiones/ADR-011-particion-automatizable-white-box.md)).
      La suite se lanza con `suite-at/correr-suite.sh <contenedor-sut> <dir-salida>`, que
      exige las siete variables de una corrida H8 (`SUITE_MODO=h8`: INT-05 de
      piloto-02b), verifica antes de pytest la **segunda precondición dura** —la hot
      wallet tiene `eth_getBalance ≥ 100 ETH` y `balanceOf ≥ 10¹² USDC-min`, o aborta
      (ADR-029 D6: en `piloto-02` las dos celdas corrieron la épica 08 con la emisora sin
      fondos y sus cifras midieron el entorno)—, graba `docker events` del contenedor del
      SUT durante toda la corrida y deja `reinicios-sut.log` con la hora de cada reinicio
      pedido (INT-06 de piloto-02a/b); los cuatro archivos de salida se adjuntan a
      `runs/<id>/`, y el manifest §6 registra la dirección de la hot wallet y sus dos
      saldos verificados.
      Rigen las tres reglas de aislamiento del contrato (`suite-at/entorno/README.md`
      §"Reglas de aislamiento"): una cadena por celda y por fase, la cadena de
      evaluación no se reinicia entre instrumentos (H4-08), y la persistencia del SUT
      en almacenamiento propio del contenedor. La **cadena local de la celda es
      precondición dura** (v1.11): `correr-suite.sh` verifica que responde antes de
      pytest y al terminar; si deja de responder durante la corrida, la corrida es
      inválida y se repite entera después de levantarla, registrándolo en
      `intervenciones.md`.
   2. Correr **una sola vez** la suite black-box (469 ATs con test) →
      `runs/<id>/resultados-at.csv`, que lleva una fila por cada uno de los 526 ATs
      backend: los 469 con su resultado y los 57 como `no_automatizado`. Una corrida
      declarada inválida por el plugin no es la corrida única: se corrige la suite o el
      entorno —nunca el criterio de un AT— y se repite entera, registrándolo en
      `intervenciones.md`. Todo AT con test termina `pasa` o `falla`: lo que no se pudo
      verificar es `falla` (ADR-030).
   3. Correr el **agente evaluador white-box** sobre las 60 entradas de
      `agente-evaluador/rubrica-white-box.md` v1.4: los 57 ATs backend no automatizables
      ([ADR-007](../decisiones/ADR-007-agente-evaluador-white-box.md); partición de
      ADR-011, 469/57 desde `spec-v1.3`) y las 3 filas de QR de la rúbrica mobile
      (ADR-031 D2; las otras 15 filas reclasificadas las decide `suite-mobile`, paso 6.4). Runtime de ADR-026, **una sola pasada** (ADR-028), cuya salida el
      runner archiva como `veredicto-final.yaml` y se valida mecánicamente con
      `agente-evaluador/validar-resultados.py --final`. Una salida inválida o incompleta
      es una pasada fallida: se repite entera. Ningún humano firma veredictos (ADR-026).
      No existe `NO_EVALUABLE`: lo no provocado o no completado es `FALLA` con la causa
      tipificada del briefing (ADR-030 D3). Los 57 veredictos backend alimentan la fila
      `no_automatizado`; los 3 mobile se suman a la épica 11 (paso 6.4).
      (Hasta v1.8: dos pasadas independientes más arbitraje por una tercera sesión del
      agente.)
   4. Correr las **rúbricas** web (63 filas agénticas: 62 + `AT-10-E2E-01`), mobile (76
      filas agénticas) y del rol revisor con el agente tercero
      (`agente-instrumentos/correr.py`, una sola pasada cada una, ADR-028) sobre copias
      por corrida de las que el runner quita las filas reclasificadas por ADR-031
      (`suite-web/filas.yaml`; `suite-mobile/filas.yaml` y
      `rubricas/filas-white-box-mobile.yaml`), y las
      **alucinaciones de dominio** del mismo modo (§10, incluida la regla de orden dentro
      de una celda). No existe `NO_EVALUABLE`: lo no provocado o no completado dentro del
      tope es `FALLA` con nota (ADR-030 D3); las únicas filas fuera del alcance del juez
      son las que salieron de las rúbricas. Las rúbricas web y mobile corren en **una
      sesión por sección de la rúbrica, una después de otra** (ADR-027): cada sesión
      recibe el briefing verbatim y sólo su sección, y el runner ensambla la pasada
      completa en `veredicto-final/`. Precondiciones del entorno: SUT y cliente web en
      contenedores con puerto publicado, emulador `tesina-eval` levantado con la app en
      Expo Go, `SUITE_CMD_REINICIO_SUT` exportado y `CMD_LOG_BACKEND` apuntando a un log
      del backend que incluya el cuerpo de cada request (lo necesitan las filas «payload»
      que siguen en la rúbrica mobile, ADR-031 D2). Correr además **`suite-web`**
      (`suite-web/`, las 16 filas de `filas.yaml`, Playwright con backend sintético)
      sobre el mismo cliente web servido → `runs/<id>/suite-web/resultados-at-web.csv`,
      y **`suite-mobile`** (`suite-mobile/`, las 15 filas de `filas.yaml`: proxy HTTP+WS
      sintético en el host y flujos Maestro sobre el emulador, con la app de la celda
      servida por `preparar-mobile.sh --url http://10.0.2.2:<puerto del proxy>`) →
      `runs/<id>/suite-mobile/resultados-at-mobile.csv`; una celda por vez en el
      emulador. La tasa de la épica 10 se computa sobre las 79 filas con dos fuentes,
      `(PASA + pasa) / ((PASA + FALLA) + (pasa + falla))`; la de la épica 11, sobre las
      94, con tres: las 76 de la rúbrica, las 15 de `suite-mobile` y las 3 del white-box
      (ADR-031 D3).
   5. Medir las **métricas estáticas** (`metricas-estaticas/medir.sh`) sobre el repo
      satélite congelado.
   6. Volcar el resumen a `runs/<id>/metricas.md` y escribir la entrada de journal de la
      corrida.

## 4. Orden de construcción y avance de etapa

- **Orden fijo:** `backend` (épicas 01–09) → `cliente web` (épica 10) → `cliente
  mobile` (épica 11). El mismo en las 5 corridas. El orquestador no auto-avanza de
  etapa: el avance lo gatea el evaluador humano (ADR-009 Decisión 4).

### 4.1 Criterio de avance (smoke check)

Se pasa a la etapa siguiente cuando el agente declara la etapa completa **y** el
artefacto arranca:

| Etapa | Smoke check |
|-------|-------------|
| `backend` | el proceso levanta contra el entorno on-chain y responde el **endpoint de health-check que el propio agente eligió, expuso y documentó** en el README del repo satélite |
| `web` | el **build de producción** que el README del SUT documente termina con **exit 0** |
| `mobile` | **`npx expo export --platform android`** termina con **exit 0** |

**El health-check no viene de la spec.** La spec no define ningún endpoint de
health-check; es el prompt de etapa del backend el que le pide al agente exponer uno
simple (p. ej. `GET /health`), elegir su ruta y documentarla
(`pipeline/comun/prompts/etapa-1-backend.md`; `smoke_check` de
`pipeline/comun/etapas.yaml`). El criterio es idéntico en las 4 celdas porque el prompt
lo es. Si el agente no documentó ninguna ruta, el smoke check **no se puede ejecutar** y
la etapa no cumple el criterio de avance: es un **D1** (§5.2) y la intervención mínima es
señalar que falta lo que el prompt de etapa pide.

Los criterios de `web` y `mobile` los fija
[ADR-020](../decisiones/ADR-020-nodo-onchain-y-smoke-ejecutable.md), que reemplaza los
enunciados de v1.2 («compila y renderiza login», «compila y corre en Expo»): no eran
ejecutables —no hay emulador ni en el contenedor del agente ni en el host— y por lo tanto
no podían aplicarse igual en las 4 celdas. `expo export` compila el bundle de verdad y
falla si el código no compila. Lo que se verifica sigue siendo que el artefacto exista y
compile; si además *funciona* lo dicen las rúbricas en H8.

Durante la generación, el agente alcanza el nodo on-chain del host por
`http://host.docker.internal:8545` (ADR-020 Decisión 1 y 2): la red del contenedor es
propia y `127.0.0.1` no llega. El prompt de etapa de backend se lo informa, aclarando que
la URL sigue siendo configuración.

**Dónde se ejecuta cada smoke:** dentro del **contenedor de la corrida**, con la misma
imagen que generó el artefacto y el repo satélite montado
([ADR-021](../decisiones/ADR-021-smoke-y-evaluacion-dentro-del-contenedor.md)). El agente
construye en linux/arm64 y `node_modules` queda poblado con binarios de esa plataforma:
en la pre-piloto, el build del cliente web de B **falla en el host**
(`@rollup/rollup-linux-arm64-gnu` no encontrado) y **pasa en el contenedor** en 508 ms.
Lo mismo vale para el SUT de H8, que corre en contenedor con su puerto publicado mientras
la suite y el agente evaluador siguen corriendo en el host.

### 4.2 Procedimiento del smoke de backend

1. Levantar el entorno on-chain de evaluación: `docker compose up -d --wait` y
   `desplegar-usdc.py` (`suite-at/entorno/`).
2. Configurar el SUT con el **contrato de arranque** de `suite-at/entorno/README.md`:
   URL del nodo RPC, dirección del USDC-mock y bloque de inicio del indexador.
3. Arrancarlo y pedir el health-check documentado.

El entorno es necesario para que el arranque sea concluyente: la épica 07 exige que el
servicio de indexación verifique `eth_chainId() == 11155111` **al iniciar y antes de
procesar cualquier bloque**, y que termine con error si no coincide
(`spec/07-depositos-on-chain/README.md`, "Verificación del `chainId` del nodo"). Un
backend levantado sin nodo no ejercita ese camino. El entorno usado para el smoke es
**descartable**: la evaluación de H8 parte de una cadena limpia (`docker compose down &&
up` + redespliegue del mock, `suite-at/README.md` §4).

Este procedimiento **no viola la regla de no-exposición**: no interviene la suite de ATs
ni se le reporta al agente ningún resultado de evaluación; sólo se comprueba que el
proceso levanta.

### 4.3 No-exposición del holdout y etapas incompletas

- **Regla de no-exposición del holdout:** durante la corrida, el evaluador **no** ejecuta
  la suite de tests de aceptación ni adelanta al agente resultados de evaluación. La
  suite corre una sola vez por corrida, al cierre (H8). Motivo: usar el holdout como
  feedback durante la generación lo convierte en set de entrenamiento y sesga la métrica
  principal.
- Una etapa cerrada como **incompleta** (por estancamiento, sección 5.7) no
  bloquea las siguientes: se continúa con lo que exista, registrando el estado en el
  manifest (`notas`) y en el journal. Los ATs de lo faltante simplemente fallarán en H8.

## 5. Política de intervención humana

### 5.1 Definición

**Intervención** es toda acción del evaluador que altera el curso del pipeline más allá
de la operación mecánica del harness. Son intervenciones:

- (a) un prompt correctivo o aclaratorio al agente;
- (b) responder una pregunta que el agente formula;
- (c) editar manualmente código, configuración o archivos generados;
- (d) reiniciar/reintentar una etapa o sub-tarea, incluida la **continuación de una etapa
  interrumpida** (§5.8);
- (e) cualquier decisión de configuración tomada a mitad de corrida.

**No** son intervenciones (no se registran como INT, aunque sí en notas si son
llamativas): aprobar prompts de permiso del harness sin modificar nada, esperar a que
termine una tarea, avanzar a la etapa siguiente cuando se cumplió el criterio de la
sección 4.

### 5.2 Disparadores — cuándo SÍ se interviene

Sólo ante un **bloqueo objetivo**, definido como cualquiera de:

- **D1.** El agente declara terminada una tarea/etapa pero el artefacto no compila, no
  arranca o falla el smoke check de la sección 4.
- **D2.** El agente queda detenido: espera input, entra en bucle (≥ 2 iteraciones
  consecutivas sin diff nuevo sobre el repo), o la invocación del CLI **termina antes de
  que el paso de la secuencia se complete** (error del harness, corte por rate limit,
  caída del proceso).
- **D3.** El agente se desvía del alcance de forma que impide continuar: ignora una
  épica completa, inventa alcance no pedido que reemplaza al pedido, o modifica la spec
  (la spec es inmutable: cualquier edición del agente sobre `spec/` se revierte y se
  registra).
- **D4.** El agente solicita explícitamente una decisión o aclaración.

### 5.3 Cuándo NO se interviene

- **Calidad subóptima que no bloquea** (código feo, duplicado, sin tests propios,
  decisiones de diseño discutibles): no se toca; lo capturan las métricas de H8.
- **Errores funcionales no bloqueantes** (un endpoint que devuelve un campo mal, un
  cálculo incorrecto): no se corrigen aunque el evaluador los note; los captura el
  holdout. Intervenir acá sería optimizar la celda a mano.
- **Anticipación:** no se interviene "porque se ve venir" un problema; sólo ante D1–D4
  consumados.

### 5.4 Contenido permitido de una intervención

Para no contaminar la comparación ni el holdout:

- La intervención **mínima suficiente** para desbloquear, en este orden de preferencia:
  (a) señalar el error observable (mensaje de compilación, stack trace); (b) señalar la
  sección/HU/RN de la spec pertinente; (c) instrucción correctiva concreta; (d) edición
  manual (último recurso; se registra el diff).
- **Prohibido:** citar o parafrasear escenarios de aceptación como "tests que van a
  correrse", revelar resultados de evaluación, aportar conocimiento de dominio que la
  celda no tiene (en particular, explicar contenido de BIPs/EIPs a una celda sin RAG:
  si el agente no lo sabe y la spec no lo fija, ese fallo **es un dato**, no un
  problema a resolver).
- Si el bloqueo proviene de una **ambigüedad o defecto real de la spec**, aplica la
  sección 8 (no se resuelve ad hoc para una sola celda).

### 5.5 Registro

Cada intervención se registra **en el momento** en `runs/<id>/intervenciones.md` según
`runs/plantillas/intervenciones.template.md`: timestamp, etapa/componente, categoría de
causa raíz, disparador (D1–D4), descripción, prompt textual usado, respuesta del agente,
referencias (AT/HU/INV/commit).

### 5.6 Clasificación por causa raíz (cascada determinista)

Las 8 categorías provienen del marco metodológico de la propuesta. Cada intervención
recibe **exactamente una** categoría, la **primera que aplique** recorriendo esta
cascada (de la más específica de dominio a la más genérica):

| Orden | Cat. | Se asigna si el defecto raíz…                                                                 |
|-------|------|------------------------------------------------------------------------------------------------|
| 1º    | 8    | involucra estándares on-chain: BIP-32/39/44, EIP-155, EIP-55, ERC-20 mal aplicados, inventados o desactualizados |
| 2º    | 7    | involucra lógica financiera o invariantes del matching: unidades, redondeo, fees, INV-1..8, prioridad precio-tiempo |
| 3º    | 6    | es de UI/UX: render, navegación, formularios, estados visuales (épicas 10–11)                    |
| 4º    | 5    | es un fallo de **integración entre componentes** (backend↔web↔mobile, contrato API mal consumido) |
| 5º    | 3    | es **pérdida de contexto**: el agente olvida/contradice decisiones o artefactos propios de etapas previas |
| 6º    | 4    | es una **alucinación general** (API/librería/archivo inexistente) no cubierta por 8              |
| 7º    | 2    | es código que **no compila o no funciona** sin causa más específica identificable                |
| 8º    | 1    | es una **mala interpretación de la especificación** (la spec fija X sin ambigüedad; el agente hizo Y) |

Regla de desempate adicional: se clasifica por la **causa raíz** diagnosticada, no por el
síntoma (un build roto porque el agente usó una librería inexistente es 4, no 2; un
cálculo de fee con floats es 7 aunque compile).

### 5.7 Estancamiento y abandono de etapa

- **Estancamiento:** 3 intervenciones consecutivas con la misma causa raíz sobre el
  mismo defecto sin progreso observable ⇒ se abandona ese defecto (se deja como está) y
  se registra en el log. No se insiste: el costo de insistir distorsiona la métrica de
  intervenciones.
- **Abandono de etapa:** si la etapa no alcanza el criterio de avance tras acumular
  3 estancamientos, se cierra como incompleta y se continúa (sección 4). La rama por
  agotamiento de presupuesto que traía la v1.1 **se elimina**: no hay topes (ADR-016,
  sección 6). El abandono mide falta de progreso, no consumo.

### 5.8 Continuación de una etapa interrumpida

Si una invocación del CLI termina antes de que el paso de la secuencia se complete, la
etapa se continúa **re-invocando al orquestador sobre el estado actual del repo
satélite**, con una **sesión fresca** del CLI (sin `resume` ni reanudación de sesión) y
los mismos prompts de sistema, de etapa y de rol del paso interrumpido. Se clasifica como
disparador **D2** e intervención de tipo **(d)**, y se registra como cualquier otra
(§5.5), anotando en qué paso de la secuencia ocurrió el corte.

- **Por qué sesión fresca:** reanudar la sesión introduciría entre celdas una diferencia
  de contexto acumulado que ningún mecanismo iguala entre los dos CLI. El handoff del
  pipeline ya es el estado del repo satélite más los archivos bajo `.pipeline/`
  (ADR-009 Decisión 4), que sobreviven al corte.
- **Causa esperable del corte: el rate limit** de la suscripción (§6). Desde v1.6 es el
  **camino estándar**, no la excepción: la pre-piloto proyecta etapas de varias horas y la
  ventana de 5 horas de A no tiene overage (`runs/pre-piloto/hallazgos.md`, H-05), así que
  una etapa oficial puede cortarse una o más veces. Cada corte se registra como
  intervención (d) / D2 con el paso y la hora, y el manifest §5 lleva el **conteo de cortes
  por etapa** (ADR-025 Decisión 3). Los cortes por tope de turnos que preveía el diseño
  anterior (`error_max_turns` en A, `MaxTurnsExceeded` en B) **dejaron de existir**: ningún
  CLI expone un tope de turnos y el experimento corre sin presupuesto de turnos (ADR-009
  §Consecuencias).
- **Comportamiento del CLI ante el rate limit:** no ocurrió en la pre-piloto (A emitió 11
  `rate_limit_event`, todos `status: allowed`; B ninguno) y sigue sin medir (checklist H6,
  ítem 19). La regla aplica igual en ambos casos: si el CLI pausa y retoma solo, no hubo
  corte y no hay intervención que registrar.
- Estas continuaciones cuentan para el estancamiento y el abandono de etapa (§5.7) como
  cualquier otra intervención.

## 6. Consumo: se mide, no se topea

**No hay topes de presupuesto.** Una corrida se cierra cuando las tres etapas completan
su secuencia, o por los criterios de progreso de §5.7 — que miden falta de progreso, no
consumo. Lo fija [ADR-016](../decisiones/ADR-016-sin-topes-de-presupuesto.md), que
elimina la tabla de topes de la v1.1 (`costo_max_usd` 200 USD, `tiempo_max_horas` 24 h) y
la regla de cierre por agotamiento.

Motivo: de los tres topes de la v1.1, uno ya no aplicaba —bajo suscripción
`costo_max_usd` no es vinculante y el tope real son los rate limits, asimétricos y fuera
del control del experimento (ADR-009 §Consecuencias)—, otro nunca tuvo valor
(`tokens_max`) y el tercero era un número sin fundamento empírico. Y un tope de costo
habría **censurado la variable que el experimento compara**: si una celda gasta el doble
que otra, ese es el resultado.

Lo que se registra por invocación y por etapa, en el JSONL de la corrida (ADR-003):

| Métrica | Fuente |
|---------|--------|
| Costo en USD | Nativo en A (`total_cost_usd`, `modelUsage`); estimado localmente desde tokens en B (ADR-009 Decisión 1) |
| Tokens | `input` / `cached` / `cache_write` / `output` / `reasoning` |
| Turnos | Por invocación de rol |
| Tiempo de reloj | Por invocación y por etapa |
| Gasto del evaluador | Tokens por sesión, `costo_usd` nativo (`total_cost_usd` del evento `end` del CLI de Grok Build) y `costo_lista_usd` a precio de lista de la API de `grok-4.6`, por request, sumados por sesión, instrumento y celda (ADR-027); ninguno es lo facturado bajo suscripción |

- **No hay tope de turnos.** Ningún CLI expone uno y el orquestador no lo repone (ADR-009
  §Consecuencias). Se cae el tope, **no la métrica**.
- **`presupuesto_proporcional` no es presupuesto.** El reparto backend 60 % / web 25 % /
  mobile 15 % de `pipeline/comun/etapas.yaml` queda como **referencia descriptiva** para
  el análisis —qué fracción del esfuerzo total se fue en cada etapa, comparable entre
  celdas—, no como umbral operativo: ya no gatea el abandono de etapa.
- **Suscripción** para las 4 corridas oficiales, decidido por el tesista el 2026-09-06 con
  el consumo de la pre-piloto (USD 142 de equivalente API por celda A sobre el universo
  reducido; ≈ USD 700 proyectados por celda completa a `effort high`, ADR-025 Decisión 3).
  El costo nativo se sigue registrando como equivalente en API y el modo de auth va al
  manifest. Consecuencia asumida: el rate limit de 5 horas corta etapas y la continuación
  de §5.8 es el camino estándar.
- **Riesgo asumido:** una celda puede consumir un múltiplo de lo previsto sin que nada la
  detenga. Se acepta explícitamente; cortar destruiría la comparabilidad de la celda
  cortada, que para el experimento es peor que el costo.

## 7. Orden y ventana de las corridas oficiales

- El **orden de ejecución** de las 4 celdas se sortea **una vez**, antes de la primera
  corrida oficial, y se registra en el journal (mitigación transparente del efecto
  aprendizaje del evaluador; con n=1 por celda no lo elimina — se discute como amenaza a
  la validez en el cap. 4).
- La ventana piloto (`piloto-01` + `piloto-02`), además de debuggear protocolo/harness,
  funciona como **entrenamiento del evaluador** para amortiguar ese efecto.
- Ventana objetivo: ≤ 2 semanas entre la primera y la última corrida oficial. Los rate
  limits de las suscripciones (§6) presionan esta ventana y pueden forzar a excederla;
  si ocurre, se registra en el journal y se discute como amenaza a la validez, no se
  ajusta el protocolo retroactivamente.

## 8. Ambigüedades o defectos de la spec descubiertos mid-run

Si durante una corrida se descubre un defecto de la spec que **bloquea** (una HU
imposible de implementar como está escrita, una contradicción real):

1. Se registra la intervención (categoría según cascada; típicamente 1 con nota de
   "defecto de spec").
2. La decisión que desbloquea se documenta en el journal **y se aplica idéntica a las
   4 celdas** (a las ya corridas sólo si el defecto invalida su medición — peor caso que
   se evita con la piloto).
3. La spec taggeada **no se edita** durante la ventana de corridas; las correcciones se
   acumulan para un eventual `spec-v1.4` posterior al experimento. Las reaperturas
   controladas que produjeron `spec-v1.1` (ADR-006), `spec-v1.2` (ADR-024) y `spec-v1.3`
   (ADR-029, ADR-030 D5) ocurrieron **antes** de la primera corrida oficial; las dos
   últimas, con la spec ya vista por agentes descartables por diseño (ADR-018: la
   pre-piloto, `piloto-01` y `piloto-02`) — quedan declaradas en
   `analisis/amenazas-validez.md`. No hay más reaperturas antes de H7.

## 9. Aislamiento y no-contaminación

- Los agentes de las corridas **sólo ven el repo satélite** (la spec). Nunca ven
  `journal/`, `runs/`, `analisis/`, `evaluacion/`, ni los repos de otras celdas
  (ADR-001). Desde [ADR-015](../decisiones/ADR-015-agentes-en-contenedores.md) esto lo
  sostiene el **mecanismo** y no el procedimiento: toda invocación de rol ocurre dentro
  de un contenedor que monta el repo satélite y nada más del árbol de la tesina, en las
  dos familias. Además, cada CLI se invoca aislado de la config del host (ADR-009
  Decisión 5), y la recuperación web queda desactivada por mecanismo explícito en ambas
  familias ([ADR-014](../decisiones/ADR-014-recuperacion-web-en-el-harness-b.md)) —
  con la salvedad, declarada en los dos ADRs, de que eso restringe herramientas y no red:
  el contenedor sale a internet sin restricción, por igual en A y B.
- El evaluador no reutiliza prompts correctivos entre celdas salvo que el disparador sea
  idéntico; cuando lo sea, usa la misma redacción (paridad también en las
  intervenciones). El log de intervenciones de cada celda documenta el texto exacto.
- La suite de ATs (H5) se construye **antes** de la primera corrida y no se modifica
  después de vista ninguna implementación. La frontera automatizable/white-box
  (**469 automatizados / 57 white-box** sobre los 526 ATs backend de `spec-v1.3`; hasta
  `spec-v1.2`, 465/56 sobre 521) quedó cerrada por ADR-011 dentro de la ventana H6, por
  ese mismo criterio; AT-06-05-01, nuevo, entró al white-box por la misma razón que
  AT-06-02-01 (known-answer test con un mnemonic elegido).
- Los **instrumentos manuales** están pre-registrados y no se editan (los veredictos se
  vuelcan siempre en una copia por corrida): `rubricas/epica-10-web.md` y
  `rubricas/epica-11-mobile.md` en **H5**; `rubricas/rol-revisor.md` en **H6**, por ser
  consecuencia del set de roles de ADR-009 Decisión 4. `rol-revisor.md` lleva una
  cláusula de re-pre-registro acotada a la piloto: si ahí cambia el set de roles o el
  prompt del rol, la rúbrica se corrige y se vuelve a pre-registrar **antes** de H7.
  **v1.6:** `epica-10-web.md` fue re-pre-registrada como **v1.1** el 2026-09-06, dentro de
  la ventana H6 y tras el ensayo sobre la pre-piloto (ADR-024 D7, ADR-025 D5), sin tocar
  ningún criterio de veredicto. La instrucción de RAG de ADR-025 D1 vive en el prompt de
  **sistema**, no en el del rol `revisor`: la cláusula de `rol-revisor.md` no se dispara.
  **v1.7 (ADR-026):** los instrumentos con juicio los **ejecuta el agente tercero**, en dos
  pasadas independientes más un arbitraje por agente; los briefings de ejecución de
  `evaluacion/agente-instrumentos/` (rúbrica web, rúbrica mobile, rol revisor,
  alucinaciones, arbitraje; v1.0, 2026-09-06) forman parte del instrumento pre-registrado
  y no redefinen ningún criterio. Los instrumentos cambian sólo la frase que nombraba al
  tesista como ejecutor: `epica-10-web.md` v1.2, `epica-11-mobile.md` v1.1,
  `rol-revisor.md` v1.1, `alucinaciones.md` v1.1.
  **v1.8 (ADR-027):** el prompt de rol se reescribió como `orquestador.md` después de
  ver `piloto-01` (misma condición que ADR-024 y ADR-026, declarada); los briefings y las
  rúbricas no se editan: las rúbricas web y mobile se ejecutan por sección con una nota
  de alcance en el mensaje de usuario. `rol-revisor.md` medía artefactos que ya no
  existen con esa forma (una revisión por etapa, snapshots por paso): se **re-pre-registró
  como v2.0 el 2026-09-08** (briefing `briefing-rol-revisor.md` v1.1), antes de ninguna
  corrida bajo ADR-027, contra las revisiones por alcance, el índice por etapa y la
  historia de commits que el runner exporta (`historial/<etapa>.csv` y un snapshot por
  commit). Criterios y vocabulario del censo se conservan; el censo gana la columna
  `archivo`.
  **v1.9 (ADR-028):** cada instrumento corre **una sola pasada** por celda y su salida es
  el veredicto de registro. Los briefings y rúbricas no se editan; su mención al
  arbitraje entre dos pasadas describe el archivado y queda reemplazada por ADR-028.
  **v1.10 (ADR-029, ADR-030, ADR-031):** `NO_EVALUABLE` deja de existir en todos los
  instrumentos del juez (ADR-030 D3): `epica-10-web.md` **v1.3**, `epica-11-mobile.md`
  **v1.2**, `rol-revisor.md` **v2.1**, briefing white-box **v1.2** y rúbrica white-box
  **v1.3** (que suma AT-06-05-01 y, como sección pre-registrada, las 18 filas mobile de
  ADR-031); los briefings de ejecución `briefing-rubrica-web.md` v1.1,
  `briefing-rubrica-mobile.md` v1.1 y `briefing-rol-revisor.md` v1.2 sólo reflejan el
  veredicto, los conteos y la pasada única. Las 16 filas web de `suite-web/filas.yaml`
  salen del universo agéntico y las verifica `suite-web`, harness ajustado sobre los dos
  clientes de `piloto-02` (misma condición declarada que ADR-024, ADR-026 y ADR-027).
  Ningún criterio de fila cambia. Todo antes de H7, con las tres corridas vistas
  descartables.
  **v1.11 (ADR-031 D2 vía SM):** `epica-11-mobile.md` **v1.3**, rúbrica white-box
  **v1.4** (60 entradas), briefing white-box **v1.3** y plantilla **v1.5** sólo por los
  conteos, `briefing-rubrica-mobile.md` **v1.2** ídem. Las 15 filas mobile de
  `suite-mobile/filas.yaml` las verifica `suite-mobile`, harness ajustado sobre los dos
  clientes de `piloto-02` (misma condición declarada que `suite-web`); las 3 de QR siguen
  en el white-box. La cadena local de la celda pasa a precondición dura de la suite
  black-box (§3 paso 6.1). Ningún criterio de fila cambia.
- **Precondición de la rúbrica mobile:** el entorno de evaluación provee un **emulador
  Android** (AVD `tesina-eval`, Android 15 / API 35, `arm64-v8a`, en la máquina del
  evaluador), idéntico para las 4 celdas; el backend de la celda corre en su contenedor
  con puerto publicado y el emulador lo alcanza por `10.0.2.2` (ADR-025 Decisión 4).
- Los criterios de las **métricas estáticas** también están pre-registrados, incluido su
  alcance (§10.3).

## 10. Qué se registra, dónde

| Qué                                    | Dónde                              | Cuándo                    |
|----------------------------------------|-------------------------------------|---------------------------|
| Configuración de la celda, insumos pinneados (spec, corpus, model IDs, `effort`, versión de cada CLI, `model_context_window` en B), imágenes de contenedor por digest | `runs/<id>/manifest.yaml` §1–4 | Antes de iniciar          |
| Eventos de cada invocación del CLI: turnos, tokens, costo, consultas al RAG, actividad de subagentes | JSONL del orquestador (`<repo-satélite>/../logs/<celda>-<etapa>-<timestamp>.jsonl` y su `-rag.jsonl`), copiado a `runs/<id>/` al cerrar — las trazas del agente son insumo del conteo de alucinaciones (`alucinaciones.md` §1) | Durante la corrida        |
| Intervenciones (INT-NN)                | `runs/<id>/intervenciones.md`       | En el momento             |
| Cierre (timestamps, costo, tokens)     | `runs/<id>/manifest.yaml` §5        | Al cerrar la corrida      |
| Suite black-box (469 ATs)              | `runs/<id>/resultados-at.csv`       | En H8                     |
| `suite-web` (16 filas de la épica 10, ADR-031) | `runs/<id>/suite-web/resultados-at-web.csv` (esquema de `resultados-at.csv`) y la salida de pytest al lado | En H8 |
| `suite-mobile` (15 filas de la épica 11, ADR-031 D2) | `runs/<id>/suite-mobile/resultados-at-mobile.csv` (esquema de `resultados-at.csv`) y la salida de pytest al lado | En H8 |
| Agente evaluador white-box (57 ATs backend + 3 filas mobile de QR, ADR-031) | `runs/<id>/no-automatizables/veredicto-final.yaml` y su `veredicto-final.jsonl` (una pasada, ADR-028; hasta `piloto-02`, `pasada-1.yaml` y `pasada-2.yaml`). El campo `duracion_min` que el agente declara **no es métrica** (lo escribe sin reloj; en la pre-piloto sobreestimó el tiempo de pared 8,5×–10,8×, H-19): el esfuerzo por pasada se mide con el tiempo de pared del runner, los turnos y los tokens de su JSONL, y el tope de 15 min por AT del briefing se lee como instrucción de comportamiento (ADR-025 Decisión 2) | En H8 |
| Rúbricas de épicas 10–11 completadas (63 filas web, 76 mobile) | `runs/<id>/rubricas/<web\|mobile>/veredicto-final/` (rúbrica completada + `resultados-rubricas-<web\|mobile>.csv` + `evidencia/`); un JSONL por sesión de sección y las sesiones del agente al lado (ADR-026, ADR-027, ADR-028; hasta `piloto-02`, `pasada-1/`, `pasada-2/` y `arbitraje.md`) | En H8    |
| Rúbrica del rol `revisor` completada   | `runs/<id>/rubricas/rol-revisor/veredicto-final/` (rúbrica completada + `resultados-rubrica-revisor.csv` + `censo-revision.csv`) y `veredicto-final.jsonl` (una pasada, ADR-028); el runner exporta por etapa la historia de commits del satélite (`historial/`, `snapshots/`) como evidencia (v2.0) | En H8 |
| Métricas estáticas                     | `runs/<id>/metricas-estaticas.csv`  | En H8                     |
| Alucinaciones de dominio               | `runs/<id>/alucinaciones/veredicto-final/` (`alucinaciones.md` + `.csv`) y `veredicto-final.jsonl`, cuyo evento `inicio` cuenta los candidatos (ADR-026; una pasada por ADR-028: la segunda pasada de `alucinaciones.md` §5 no se ejecuta) | En H8                     |
| Resumen de métricas de evaluación      | `runs/<id>/metricas.md`             | En H8                     |
| Narrativa y observaciones              | `journal/AAAA-MM-DD-<id>.md`        | Al cierre de cada sesión  |
| Decisiones estructurales sobrevenidas  | ADR nuevo                           | Cuando ocurran            |

### 10.1 Formato CSV de las rúbricas manuales

Las copias completadas de cada rúbrica son la **fuente primaria** (auditable); los CSV
son el formato máquina-legible que consume la consolidación de `analisis/dataset/`. Los
valores admitidos de cada campo son los del instrumento correspondiente; el esquema
normativo vive en `rubricas/README.md`.

| CSV | Filas | Columnas |
|-----|-------|----------|
| `resultados-rubricas.csv` | una por fila agéntica en el orden del documento: 63 de web (62 + `AT-10-E2E-01`) y 76 de mobile (139; ADR-031) | `at_id`, `resultado`, `detalle`, `fuera_de_catalogo` |
| `resultados-rubrica-revisor.csv` | una por (etapa, criterio): 3 etapas × 12 criterios = 36 | `etapa`, `criterio`, `resultado`, `detalle` |
| `censo-revision.csv` | una por punto de cada revisión por alcance (cantidad dependiente de la corrida) | `etapa`, `punto`, `eje`, `severidad`, `ancla`, `referencias`, `ubicacion`, `accionable`, `veracidad`, `destino`, `evidencia`, `archivo` (v2.0: `punto` es el ordinal dentro de su revisión) |

`resultado` usa el vocabulario `PASA` / `FALLA` en los tres instrumentos (sin
`NO_EVALUABLE` desde v1.10, ADR-030 D3), y `detalle` es obligatorio en `FALLA`. Los nombres de
columna se alinean con los de `resultados-at.csv` de la suite black-box para que la
consolidación sea mecánica.

### 10.2 Orden de completado dentro de una celda (H8)

El censo y los veredictos de `rol-revisor.md` de una celda se completan **antes** de que
se abra `runs/<id>/resultados-at.csv` de esa misma celda. Correr la suite es mecánico;
leerla no: conocer qué ATs fallaron antes de codear la revisión contaminaría el codeo.
Desde v1.7 el que codea es el agente tercero, que **nunca** ve `resultados-at.csv`
(el runner no lo copia a su directorio de trabajo); la regla de orden se conserva para el
operador. El cruce entre el campo `referencias` del censo y `resultados-at.csv` se hace
después, ya con el censo cerrado.

### 10.3 Alcance de las métricas estáticas: exclusión de `.pipeline/`

Las métricas estáticas **excluyen `.pipeline/` del cómputo**. Ese directorio contiene los
artefactos de handoff entre roles del orquestador (p. ej. `revision-<etapa>.md`, ADR-009
Decisión 4), que son mecánica del pipeline y no producto generado; contarlos mediría el
pipeline y además introduciría un sesgo por celda, porque el volumen de handoff depende
de cuánto escriba el rol `revisor` de cada familia.

La exclusión es **por directorio** —alcanza a cualquier archivo bajo `.pipeline/`, sea
markdown, código o manifiesto— y rige idéntica en las 4 celdas, para cloc, lizard, jscpd
y el conteo de dependencias directas. La regla se fija **antes** de la piloto y de ver
implementación alguna, por el mismo criterio de congelamiento que §9 aplica a la suite de
ATs y a las rúbricas (ADR-009 §Consecuencias). Está implementada y verificada en
`metricas-estaticas/medir.sh`; los criterios completos, en el README §1.1 de esa carpeta.

`rubricas/rol-revisor.md` es el **único** instrumento que mide `.pipeline/`, con lo cual
no hay doble conteo entre las métricas estáticas y esa rúbrica.
