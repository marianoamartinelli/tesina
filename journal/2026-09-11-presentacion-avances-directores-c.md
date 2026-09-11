# 2026-09-11 — Ampliación de la explicación del RAG en la presentación

## Contexto

- **Hito:** H7, preparación de la presentación de avances previa a las corridas
  oficiales.
- El deck explicaba el flujo básico del RAG, pero no justificaba la elección de BM25 ni
  indicaba qué aporta cada documento del corpus.

## Qué se hizo

- Se amplió la diapositiva del RAG con su flujo efectivo: consulta, división por
  secciones de hasta 400 tokens, ranking BM25 y devolución de hasta seis pasajes con
  documento y sección.
- Se agregó una diapositiva sobre la elección de BM25 frente a embeddings y búsqueda
  web. La explicación conserva los motivos de ADR-005, ADR-008 y ADR-009: no introducir
  un tercer modelo, mantener una herramienta equivalente y obtener resultados
  deterministas.
- Se agregó una diapositiva que explica la función de los nueve documentos del corpus:
  BIP-39, su wordlist inglesa, BIP-32, BIP-44, EIP-155, ERC-20, EIP-55, ERC-681 y la
  documentación de Ethereum JSON-RPC.
- Se actualizó en el README la descripción del Site, que pasa de 16 a 18 diapositivas.

## Decisiones tomadas

- El contenido se separó en tres diapositivas: funcionamiento, decisión de arquitectura
  y mapa del corpus. Mezclar las tres capas en una sola pantalla hacía difícil distinguir
  cómo funciona de por qué se eligió.
- Los documentos se describen por la regla concreta que aportan al exchange; no se
  resumen sus especificaciones completas.
- No se formalizó una decisión estructural nueva: el deck comunica decisiones ya
  registradas en ADR-005, ADR-008, ADR-009 y en `corpus/manifest.md`.

## Pendientes y próximos pasos

- Usar la presentación con los directores y registrar si la distinción entre
  disponibilidad y uso efectivo del RAG resulta clara sin explicación adicional.
- Resolver antes de las corridas oficiales el tratamiento propuesto en ADR-032 para la
  visibilidad de la herramienta en la familia B.

## Observaciones para el meta-análisis

- La decisión de usar una recuperación simple es metodológica, no sólo técnica: un
  buscador más sofisticado habría agregado una variable difícil de separar del modelo.
- El corpus es pequeño, normativo y cargado de identificadores exactos; esa forma del
  conocimiento favorece una búsqueda léxica reproducible.
