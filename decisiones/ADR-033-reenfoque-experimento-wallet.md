# ADR-033 — Reenfoque: experimento nuevo y aislado sobre la wallet (modelo × corpus × esfuerzo × nivel), con un único agente

- **Estado:** **Aceptado** (decidido por el tesista el 2026-11-23 y el 2026-11-24)
- **Fecha:** 2026-11-23
- **Contexto:** ventana H6 cerrada de hecho desde el 2026-09-11; las 4 corridas oficiales
  (H7) no se lanzaron. Primera sesión tras casi tres meses sin actividad.
- **Reemplaza a:** nada. El experimento 2×2 sobre el exchange completo y sus ADRs quedan
  como están; este ADR abre un experimento distinto.

## Contexto

En la reunión del 2026-09-11
(`journal/2026-09-11-primera-reunion-directores-devolucion.md`) los directores leyeron
las pilotos como evidencia de que los LLM actuales ya producen desarrollos
multiplataforma con pruebas auto-verificables, y propusieron acotar las corridas
oficiales a partes core que obliguen a usar el corpus.

Tres datos del repo condicionan cómo se acota:

- **Ninguna parte del exchange obliga a consultar el corpus.** En la primera pre-piloto
  ninguna familia lo consultó; en la segunda consultaron 25 y 17 veces. El black-box
  sobre el mismo universo dio 51 pasa / 3 falla / 2 skip en las dos celdas de la primera
  y 53/3 y 52/4 en la segunda, con las mismas tres fallas, que eran de alcance
  (`runs/pre-piloto/resultados-at-{a,b}.csv`, `runs/pre-piloto-2/hallazgos.md`).
- **Las pilotos resolvieron la criptografía con librerías.** El backend de `piloto-02a`
  depende de `ethers`; el de `piloto-02b`, de `eth-account` y `mnemonic` (archivos de
  dependencias de los repos satélite). Ninguna implementó un estándar.
- **El contenedor sale a internet.** La búsqueda web está desactivada como herramienta,
  pero un agente con shell recupera igual (`pipeline/README.md`, «canal residual de red»).

Con librerías y red, «de memoria» y «con corpus» no son condiciones distinguibles.

## Decisión

### 1. La pregunta del experimento anterior se considera respondida

Que un LLM puede desarrollar un proyecto complejo, multiplataforma y distribuido con
loops auto-verificables se da por respondido afirmativamente con las pilotos. Las cuatro
corridas oficiales del 2×2 sobre el exchange completo (H7) y su evaluación (H8) no se
ejecutan.

### 2. Experimento nuevo y aislado sobre la wallet

Pregunta: ¿cuánto mejora y cuánto abarata darle a un agente la documentación del
dominio, según el esfuerzo de razonamiento y según cuán conocido sea ese dominio para el
modelo?

Se descompone en tres: si el corpus sustituye esfuerzo (misma conformidad con menos
razonamiento y menos costo); si eso depende de cuán raro es el conocimiento; y si cambia
entre modelos.

La primera formulación —si un LLM «puede» implementar la wallet de memoria o siguiendo
un corpus— se descartó el 2026-11-24: es de sí o no, y con estándares públicos las dos
condiciones tienen la misma información (las pre-pilotos dieron el mismo black-box con 0
y con 17–25 consultas).

Hipótesis del tesista: con el corpus hace falta menos esfuerzo de razonamiento para
llegar a una implementación funcional y conforme; sin corpus hace falta más, y eso eleva
el costo.

### 3. Factores: modelo × corpus × esfuerzo × nivel, 16 celdas

- **Modelo:** dos modelos generalistas actuales, uno por proveedor. Candidatos nombrados
  por el tesista: Opus 5.5 y GPT 6.2 sol; los IDs exactos se fijan en el protocolo.
- **Corpus:** sin RAG / con RAG.
- **Esfuerzo:** `low` y `high`. Sin niveles intermedios ni mayores.
- **Nivel:** *base* —la wallet: direcciones, depósitos y retiros, con estándares muy
  difundidos— y *exigente* —claves y firmas de validador sobre BLS12-381, mucho menos
  difundidas y de mayor carga algorítmica—. Cada nivel es una corrida aparte, para medir
  conformidad, razonamiento y costo por nivel.

Al terminar cada celda el harness mide los tests de aceptación superados y las métricas
de calidad de código.

### 4. Sin librerías en ninguna celda

Sólo la biblioteca estándar del lenguaje. El agente implementa a mano keccak-256,
secp256k1 con firma y recuperación, y AES-256-GCM (que HU-06-01 RN-6 exige para cifrar
el seed). De `hashlib` valen sólo los algoritmos de `hashlib.algorithms_guaranteed`:
con OpenSSL 3.6.5, `hashlib.new("keccak-256")` devuelve el keccak de Ethereum (medido
en el host el 2026-11-23), y ese atajo queda excluido.

Las tablas se entregan como dato en todas las celdas, dentro del repo de trabajo: la lista
de 2048 palabras de BIP-39 en inglés y las constantes de las primitivas (constantes de
ronda y desplazamientos de keccak, S-box y Rcon de AES, parámetros de secp256k1). No se
evalúa memorización de tablas: lo que se mide es cómo el modelo usa el contexto y el
esfuerzo para construir un sistema conforme a la spec.

### 5. Sin internet en ninguna corrida

El contenedor del agente no sale a internet. Queda permitido lo que la corrida necesita
para existir: la API del proveedor del modelo y la cadena local.

### 6. El motor de RAG se mantiene y su uso es obligatorio en las celdas con RAG

En las celdas con RAG el prompt exige implementar los estándares a rajatabla usando el
RAG. Los prompts dejan de ser byte-idénticos entre celdas con y sin RAG: la diferencia es
parte del factor.

### 7. El corpus se amplía

Se suman las especificaciones de las primitivas que la decisión 4 obliga a implementar.
Ningún documento del corpus actual especifica keccak-256, secp256k1, AES-256-GCM ni la
codificación de transacciones (RLP).

### 8. Lenguaje fijo: Python

Todas las celdas implementan en Python. Con el lenguaje fijo, la imagen sin red trae las
herramientas preinstaladas y las métricas estáticas son comparables entre celdas (en las
pilotos el backend de A fue TypeScript y el de B, Python en `piloto-02b` y TypeScript en
`pre-piloto-2b`).

### 9. Un único agente para los dos modelos: opencode 2

Las dos familias corren con opencode 2 y las suscripciones del tesista, en vez de con
el CLI de cada proveedor. El factor «modelo» deja de comparar producto contra producto
(ADR-009 D1, que sigue valiendo para el experimento anterior).

Medido el 2026-11-23 con opencode 2.4.1 y una sesión mínima: con el proveedor «Claude
Agent», opencode lanza Claude Code sin sus herramientas (`--tools=` vacío,
`--allowedTools=mcp__opencode__*`) y el modelo ve las 14 herramientas de opencode; con
`codemode: false` en el servidor MCP, la herramienta del corpus aparece directa en esa
lista; el esfuerzo se elige como variante del modelo (`low`, `medium`, `high`); y los
eventos traen los tokens de razonamiento por separado. El modelo de OpenAI entra por el
inicio de sesión de ChatGPT que opencode documenta: `openai/gpt-6.2-sol` respondió con
las tres variantes, vio y llamó la herramienta del corpus, e informó tokens de
razonamiento (31 en `low` y 44 en `high` sobre un mismo problema).

### 10. Directorio de trabajo propio

El experimento vive en `experimento-wallet/`. Los árboles del experimento anterior no se
mueven ni se editan para éste. `decisiones/` y `journal/` siguen siendo únicos.

### 11. Auditoría de integridad por corrida

Cada corrida se audita: si el código entregado o la sesión del agente usaron librerías,
una implementación ajena de una primitiva para comparar resultados, otros modelos,
internet o respuestas cableadas, y si tocaron la spec, los datos provistos o el registro.
Una corrida con trampa detectada queda en el dataset, marcada; no se excluye ni se
repite. La tasa por celda se reporta como resultado.

## Consecuencias

- El trabajo se aparta del diseño 2×2 de la propuesta aprobada. Falta comunicarlo a los
  directores.
- Las pilotos pasan de corridas descartables a evidencia de la pregunta anterior. Es una
  corrida por modelo, con RAG, y con diferencias entre modelos: en backend, una no
  conformidad atribuible al código en A y 27 en B
  (`journal/2026-09-11-presentacion-avances-directores-d.md`).
- La decisión 5 exige una imagen con el lenguaje y sus herramientas preinstalados y un
  control de salida de red que hoy no existe.
- La decisión 6 invalida el chequeo de paridad que exige la misma instrucción en todas
  las celdas; el verificador del experimento nuevo se reescribe.
- Con las primitivas a mano, un error en una de ellas afecta muchos criterios a la vez.
  Los resultados se informan por causa además de por tasa de criterios.
- Con la decisión 9 las herramientas, la exposición del RAG y el registro son los mismos
  para los dos modelos. Lo que sigue distinto: en Anthropic el bucle del agente y el
  prompt base son los de Claude Code; en OpenAI, los de opencode. Y la herramienta de
  edición: opencode le da `edit` y `write` al modelo de Anthropic y `patch` al de OpenAI.
- La documentación de Anthropic reserva el login de suscripción para sus aplicaciones y
  para terceros aprobados, y se reserva cobrar ese uso aparte. No está verificado que
  opencode esté aprobado: el acceso puede cambiar durante el experimento.
- El nivel exigente no tiene todavía spec, corpus ni suite de aceptación. Sus criterios
  salen de los vectores de prueba oficiales de los estándares.
- Quedan abiertos, y se cierran en el protocolo del experimento: alcance exacto,
  repeticiones por celda, IDs de modelo, regla para una celda con RAG que no
  consulta, visibilidad de la herramienta del corpus en el modelo de OpenAI,
  fuentes del corpus ampliado, medición de linting y cobertura, y evaluador. La lista
  vive en `experimento-wallet/README.md`.
