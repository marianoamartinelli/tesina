# 2026-12-01 — Harness del experimento nodo Monero

## Contexto

- **Hito:** M1 (harness) del experimento de ADR-034.
- Sesión con Claude. La sesión principal fijó el diseño y el contrato del nodo
  (`experimento-monero/README.md`) y repartió la implementación entre agentes Opus 5.5:
  nodo de referencia y RandomX, pipeline del agente, corpus, librería del protocolo con
  el impostor, orquestación y criterios, nodo mínimo de prueba, evaluación de planes, y
  consumo con integridad.

## Qué se hizo

- `experimento-monero/` completo: pipeline sobre opencode 2 con 8 celdas, red de
  desarrollo que captura el tráfico hacia el nodo de referencia, `monerod` v0.18.5.4
  oficial verificado por firma, corpus de 24 documentos, evaluación de nodos en tandas
  paralelas con captura e impostor, clave de 123 hechos para evaluar planes, consumo e
  integridad, borrador del protocolo.
- 189 tests en verde y `verificar.py` con 27 de 27 chequeos, todo en la Mac contra
  regtest. No se tocó la red principal: el tesista no autorizó descargar la cadena.
- Un nodo mínimo que cumple el contrato (627 líneas propias) pasa los 4 criterios en una
  tanda completa de prueba. Muestra que la tarea se puede hacer con Python, la biblioteca
  estándar y la librería de RandomX.

## Decisiones tomadas

Del tesista, en la sesión:

- Modelo del experimento de codificación: Opus 5.5.
- Planificación sin acceso al nodo; se evalúa marcando como verdaderas o falsas sus
  afirmaciones concretas sobre el protocolo.
- Nodo de referencia y evaluación en la PC de escritorio (Windows + WSL2, x86-64); las
  sesiones del agente, en la Mac.
- Se autorizó bajar `monerod` y la librería de RandomX; la cadena la sincroniza el
  tesista.

De la sesión, a revisar por el tesista:

- RandomX: `openssl-encrypt-randomx` 1.0.0 (módulo `randomx_native`). Las otras
  candidatas no compilan o no importan en arm64.
- `arranque.json` da al nodo una cadena de confianza de 4096 bloques con dificultad
  acumulada: sin ella la dificultad no se puede validar sin bajar la cadena desde el
  génesis.
- keccak-256 de `hashlib` permitido (en la wallet estaba prohibido).
- Valores de evaluación: N = 4 pares públicos por nodo, T = 2 h, K desde punta − 720
  hasta punta − 1, impostor a los 1800 s y cada 600 s.
- Planificación con esfuerzo `high` fijo.

## Pendientes

- Sincronizar el nodo de referencia en la PC y exponer 18080 y 18089 a la Mac
  (`experimento-monero/referencia/README.md`).
- Verificar en la red principal lo que regtest no cubre: dificultad real, 7 hechos de la
  clave, una sesión del agente en su contenedor por familia.
- Corrida de prueba; con ella, repeticiones y tope por sesión. Congelar el protocolo.
- Decidir si el libro de Cuprate queda en el corpus y quién extrae y juzga las
  afirmaciones de los planes.

## Observaciones para el meta-análisis

- **La documentación del proyecto Monero no alcanza para la tarea.** Los campos de los
  mensajes P2P sólo están en el libro de Cuprate; la regla de la semilla de RandomX y el
  algoritmo de dificultad, en fuentes externas (RandomX, Zero to Monero). Ningún documento
  da el `network_id` de la red principal ni el formato binario de la parte RingCT de la
  transacción de minado.
- **Los bans de `monerod` condicionan el harness.** Un segundo bloque sin prueba de
  trabajo bloquea la IP 24 h, y detrás de NAT todas las corridas comparten IP: hizo
  falta un desbaneador.
- **Hay una actualización de red en el horizonte.** El plan de trabajo de FCMP++ apunta a
  fines de abril de 2027 y cambiaría la prueba de trabajo; las corridas tienen que
  terminar antes.
