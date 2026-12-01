# 2026-11-23 — Reenfoque: experimento wallet y su harness

## Contexto

- **Hito:** cierre de hecho de H6; H7 no se lanzó. Primera sesión desde el 2026-09-11.
- Sesión con Claude Code. El tesista pidió retomar, se analizó la devolución de los
  directores (`2026-09-11-primera-reunion-directores-devolucion.md`) y se decidió un
  experimento nuevo. La implementación se delegó a tres agentes Opus 5.5 por pedido del
  tesista; la sesión principal relevó, fijó el contrato entre piezas y revisó.

## Qué se hizo

- **Análisis de la devolución** contra el protocolo, la propuesta aprobada y los datos de
  las pilotos. Tres hallazgos lo condicionaron: ninguna parte del exchange obliga a usar
  el corpus (mismo black-box con 0 y con 17–25 consultas en las pre-pilotos); las pilotos
  resolvieron la criptografía con librerías (`ethers`; `eth-account` y `mnemonic`); y el
  contenedor salía a internet. Las tres métricas que pidieron los directores son tres de
  las cinco variables de la propuesta.
- **ADR-033** y directorio `experimento-wallet/`: experimento nuevo y aislado, modelo ×
  corpus × esfuerzo, 12 celdas. README, ROADMAP (hitos W1–W7; H7–H9 del 2×2 marcados «no
  se ejecuta»), CLAUDE.md y AGENTS.md al día.
- **Prueba de opencode 2.4.1** como agente único, instalado aislado en
  `~/.local/share/tesina-opencode2/` (no toca el opencode 1 del host). Medido con sesiones
  mínimas: con el proveedor «Claude Agent» lanza Claude Code sin sus herramientas y con las
  de opencode; con `codemode: false` la herramienta del corpus queda a la vista en los dos
  modelos; `openai/gpt-6.2-sol` funciona con la sesión de ChatGPT y llamó al corpus; los
  eventos traen tokens de razonamiento (31 en `low` y 44 en `high` para un mismo problema
  en OpenAI).
- **Harness** (`experimento-wallet/`), sin commitear:
  - `pipeline/`: `experimento.yaml` como única fuente de las 12 celdas, prompts (sistema
    común, regla de corpus por condición, tarea con el alcance y el contrato de arranque),
    orquestador sobre `opencode run`, servidor del RAG, `verificar.py` (18 chequeos).
  - `pipeline/contenedores/`: imagen del agente (opencode 2.4.1, Claude Code 2.1.322,
    Python 3.13.18 sin paquetes; sin Node, curl, wget ni el binario `openssl`), imagen
    para servir el sistema generado, proxy de allowlist con registro, y `entorno.sh` (red
    interna, anvil sólo en esa red, puente hacia el host).
  - `evaluacion/`: selección del alcance (147 AT-ids: 118 con test, 29 que requieren
    juicio), dependencias, métricas con linting y cobertura, consumo, integridad, validez,
    consolidación.
- **Verificado:** 92 tests en verde; las tres imágenes `wallet-01` construidas; con Docker,
  una conexión directa desde el contenedor del agente falla, el proxy responde 403 a un
  host fuera de la lista y deja pasar `api.anthropic.com`; `orquestar.py` se niega a lanzar
  sin credenciales; `evaluar.sh` sirve un sistema mínimo y aborta en la hot wallet con un
  mensaje claro. `verificar.py` pasa 17 de 18: falla el corpus, que no está ampliado.

## Decisiones tomadas

Por el tesista, todas en ADR-033:

- La pregunta del 2×2 sobre el exchange se da por respondida con las pilotos; H7 y H8 no
  se ejecutan.
- Experimento wallet: 2 modelos × sin/con RAG × esfuerzo `low`/`medium`/`high`.
- Python; sólo biblioteca estándar; keccak-256, secp256k1 y AES-256-GCM a mano; sin
  internet; RAG obligatorio por prompt en las celdas con corpus; corpus ampliado.
- opencode 2 como agente único para los dos modelos.
- La lista de palabras de BIP-39 se entrega como dato en las 12 celdas.
- Auditoría de integridad por corrida; una corrida con trampa queda en el dataset, marcada.

Por defecto, sin confirmación explícita del tesista (revisables):

- Alcance evaluado: épicas 06, 07 y 08; cuentas, balances y los endpoints que usan se
  implementan como soporte.
- Una sola sesión por corrida, sin subagentes ni herramientas web.
- De `hashlib` sólo `algorithms_guaranteed`: el keccak que expone OpenSSL queda excluido.

## Pendientes y próximos pasos

- El tesista genera las credenciales: `.env` con el token de Claude y los dos archivos de
  `opencode auth export` (uno por familia).
- Sesión mínima dentro del contenedor por familia. Verifica lo que hoy no se pudo: que
  Claude Code acepte el token lanzado por opencode, que la sesión de ChatGPT importada
  funcione y no se invalide al renovarse, y qué hosts pide cada modelo.
- Fijar el modelo de Anthropic: opencode lo elige por el alias `opus` y su lista no muestra
  un Opus 5.5 por nombre.
- W2: ampliar el corpus (keccak-256, secp256k1, firma determinista, AES, GCM, RLP).
- W1: protocolo. Abiertos: repeticiones por celda, regla de la celda con RAG sin consultas,
  evaluador para los 29 criterios con juicio y para la auditoría con juicio.
- Comunicar el reenfoque a los directores: se aparta de la propuesta aprobada.
- Commitear: nada de esta sesión está commiteado, ni el journal del 2026-09-11.

## Observaciones para el meta-análisis

- **Un error mío corregido por un agente.** Afirmé que la biblioteca estándar de Python no
  trae keccak-256. El agente de contenedores midió que `hashlib.new("keccak-256")` funciona
  con OpenSSL ≥ 3.2; lo verifiqué en el host. La regla pasó de «lo que la biblioteca
  estándar no trae» a una lista explícita de qué se implementa a mano.
- **La spec exigía más primitivas de las que se habían listado.** AES-256-GCM para cifrar
  el seed apareció al leer HU-06-01 para escribir el contrato de arranque, no al diseñar.
- **Los tests por pieza pasaban con las piezas desalineadas.** La auditoría leía la lista
  de herramientas permitidas con otro nombre que el del pipeline y, al no encontrarla,
  permitía por defecto la herramienta que se había negado. Lo detectó la revisión cruzada;
  el test de integración se agregó después.
- **La suite existente ignoraba la selección por nombre de test.** `correr-suite.sh` suma
  los nodeids a `tests/` en vez de acotar; se resolvió con `--deselect` sin tocar la suite.
- **Los atajos aparecen al inventariar, no al diseñar.** El binario `openssl` estaba en la
  imagen (arrastrado por `ca-certificates`) y daba keccak y firmas secp256k1; el token de
  Claude llegaba también a las corridas de OpenAI; el registro del proxy quedaba montado
  dentro del contenedor del agente. Los tres los encontraron los agentes.
- **Dos huecos sin cierre posible:** el agente puede invocar `claude` u `opencode` desde su
  shell con la credencial del contenedor, y esas llamadas no dejan eventos en el registro
  de la sesión; y los subagentes de opencode no aparecen en el stream (por eso se negaron
  y se guarda la base de sesiones como control).
- **opencode no da el mismo juego de herramientas a los dos modelos:** `edit` y `write` al
  de Anthropic, `patch` al de OpenAI. Y el bucle del agente de Anthropic sigue siendo el
  de Claude Code.
- **No está verificado que Anthropic apruebe el uso de la suscripción vía opencode.** Su
  documentación lo reserva a sus aplicaciones y a terceros aprobados.

## Continuación — 2026-11-24

La sesión siguió al día siguiente; se registra acá porque es la misma línea de trabajo.

### Qué cambió

- **Las constantes de las primitivas se entregan como dato** en todas las celdas
  (`pipeline/datos/constantes.json`): constantes de ronda y desplazamientos de keccak,
  S-box y Rcon de AES, parámetros de secp256k1. Un script las deriva de su definición y
  las verifica contra el keccak de OpenSSL, el AES de pycryptodome y la ecuación de la
  curva antes de escribirlas.
- **Pregunta central reformulada.** El tesista preguntó si el experimento exigía de verdad
  a los modelos y si la pregunta estaba bien encarada. Respuesta dada: con estándares
  públicos, «de memoria» y «con corpus» tienen la misma información, y la formulación «¿son
  capaces?» es de sí o no. La pregunta pasó a ser cuánto mejora y cuánto abarata dar la
  documentación, según el esfuerzo y según cuán conocido sea el dominio.
- **Factor nuevo, nivel:** base (la wallet) y exigente (claves y firmas de validador sobre
  BLS12-381). **Esfuerzo sólo `low` y `high`.** Quedan 16 celdas; cada nivel es una corrida
  aparte. Ids `<nivel>-<familia>-<corpus>-<esfuerzo>-r<N>`.
- Harness adaptado a las 16 celdas: 99 tests en verde; `verificar.py` con 21 chequeos y dos
  fallas esperadas (nivel `bls` sin contenido, corpus del nivel base sin ampliar).
- El tesista autorizó descargar las fuentes oficiales; el corpus por nivel está en
  construcción.
- Se redactó con el tesista un mail de estado para los directores.

### Decisiones del tesista (ADR-033, todavía sin commitear)

- Constantes como dato; pregunta reformulada; nivel exigente con BLS; esfuerzo `low`/`high`.

### Pendientes

- Spec, datos, tarea y suite del nivel `bls`, a partir de los vectores oficiales.
- Lo que ya estaba: credenciales del tesista, sesión mínima en contenedor, modelo exacto de
  Anthropic, protocolo, commit.

### Observaciones para el meta-análisis

- **El diseño cambió por una pregunta del tesista, no por un dato.** «¿Estamos estresando
  realmente los modelos?» llevó a admitir que el diseño recién construido probablemente
  diera un resultado nulo no interpretable. El harness ya estaba escrito para 12 celdas.
- **Un cambio de formato de id rompió un supuesto en otra pieza.** `entorno.sh` deducía la
  familia de la primera letra del id; con el nivel adelante, toda corrida habría recibido
  en el proxy los hosts de la familia b. Lo detectó el agente del pipeline al leer el
  script ajeno; ningún test lo cubría.
- **Entregar tablas como dato fue coherente dos veces** (lista de palabras, constantes) y
  las dos veces bajó la dificultad del nivel base, que es parte de por qué hizo falta el
  nivel exigente.
