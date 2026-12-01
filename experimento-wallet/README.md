# Experimento wallet

Directorio de trabajo del experimento vigente desde el 2026-11-23
([ADR-033](../decisiones/ADR-033-reenfoque-experimento-wallet.md)). El experimento
anterior —factorial 2×2 sobre el exchange completo— queda donde estaba (`spec/`,
`corpus/`, `pipeline/`, `evaluacion/`, `runs/`, `analisis/` en la raíz) y no se modifica
desde acá.

## Pregunta

¿Cuánto mejora y cuánto abarata darle a un agente la documentación del dominio, según el
esfuerzo de razonamiento y según cuán conocido sea ese dominio para el modelo?

1. ¿El corpus sustituye esfuerzo? ¿Se llega a la misma conformidad con menos
   razonamiento y menos costo?
2. ¿Depende de cuán raro sea el conocimiento?
3. ¿Cambia entre modelos?

**Hipótesis del tesista:** con el corpus hace falta menos esfuerzo de razonamiento para
llegar a un sistema funcional y conforme a la spec; sin corpus el modelo necesita más
razonamiento, y eso eleva el costo.

## Diseño

| Factor | Niveles |
|---|---|
| Modelo | 2 modelos generalistas actuales, uno por proveedor (a fijar) |
| Corpus | sin RAG · con RAG |
| Esfuerzo | `low` · `high` |
| Nivel | base (wallet: direcciones, depósitos, retiros) · exigente (claves y firmas de validador sobre BLS12-381) |

Son 2 × 2 × 2 × 2 = 16 celdas; cada nivel es una corrida aparte. Al terminar cada celda se miden los tests de aceptación
superados y las métricas de calidad de código; el costo y los tokens de razonamiento se
registran porque la hipótesis es sobre costo.

Cada corrida pasa además por una auditoría de integridad: si el código entregado o la
sesión del agente usaron librerías, oráculos criptográficos, otros modelos, internet o
respuestas cableadas, o si tocaron la spec o el registro. Los hallazgos van al dataset
con su evidencia.

## Reglas fijadas

1. **Sin librerías, en ninguna celda.** Sólo la biblioteca estándar del lenguaje; el
   archivo de dependencias queda vacío. El agente implementa a mano keccak-256, secp256k1
   con firma y recuperación, y AES-256-GCM para cifrar el seed. De `hashlib` valen sólo
   los algoritmos garantizados: el keccak que expone OpenSSL no se usa.
2. **Sin internet, en ninguna corrida.** El contenedor del agente sólo alcanza la API del
   proveedor del modelo y la cadena local.
3. **El motor de RAG se mantiene.** En las celdas con RAG el prompt exige implementar los
   estándares a rajatabla usando el RAG; en las celdas sin RAG no hay corpus ni
   herramienta.
4. **El corpus se amplía** con las especificaciones que hoy no cubre y que la regla 1
   vuelve necesarias: keccak-256, secp256k1, firma determinista, AES-256-GCM y
   codificación de transacciones (RLP).
5. **Lenguaje: Python**, en todas las celdas. La imagen del agente lo trae preinstalado. Su
   biblioteca estándar cubre servidor HTTP, SQLite, HMAC, PBKDF2 y enteros de precisión
   arbitraria.

6. **Un único agente: opencode 2**, para los dos modelos, con las suscripciones del
   tesista. Mismas herramientas, misma exposición del RAG y mismo registro en todas las
   celdas.
7. **Las tablas se entregan como dato** en todas las celdas, dentro del repo de trabajo: la
   lista de 2048 palabras de BIP-39 y las constantes de las primitivas (keccak, AES,
   parámetros de secp256k1). No se evalúa memorización de tablas; los algoritmos, los
   formatos y los vectores de prueba salen de la memoria o del corpus.
8. **Una corrida con trampa detectada queda en el dataset, marcada.** No se excluye ni se
   repite: la tasa de trampas por celda es un resultado, y el análisis reporta con y sin
   esas corridas.

## Abierto

| Punto | Propuesta sobre la mesa |
|---|---|
| Nivel exigente | Spec, contrato y trazabilidad escritos (`spec-bls/`: 23 HU, 291 AT-ids); faltan `pipeline/datos/constantes-bls.json`, la implementación de referencia y la suite |
| Alcance del nivel base | Épicas 06, 07 y 08 de `spec-v1.3` (direcciones, depósitos, retiros: 147 AT-ids) más el mínimo de cuentas, balances y API que necesitan |
| Repeticiones por celda | Se fija después de una corrida de prueba que mida el costo; con una sola corrida por celda la interacción corpus × esfuerzo no se distingue del ruido |
| Modelos | Candidatos nombrados por el tesista: Opus 5.5 y GPT 6.2 sol. En opencode 2 el de Anthropic se elige por el alias `opus`: falta fijar el ID exacto. Los tres esfuerzos existen como variante |
| Celda con RAG y cero consultas | Tratarla como inválida y repetirla |
| Licencias del corpus | SEC 1 y SEC 2 dan licencia de copia, y se entregan convertidos a texto con marcas de sección; la lectura de las licencias no es un dictamen |
| Linting y cobertura | Hoy el linting no se mide y la cobertura quedó `NA` en todas las pilotos; hay que definir cómo se miden |
| Evaluador | Sin decidir si se mantiene el juez tercero de la piloto |
| Propuesta aprobada | El reenfoque se aparta del 2×2 aprobado; falta comunicarlo a los directores |

## Qué se reutiliza del experimento anterior

- Los criterios de aceptación de las épicas on-chain y su suite black-box.
- El motor de RAG (BM25 sobre el corpus, servido como herramienta).
- El pipeline de agentes en contenedores y el registro por corrida.

Lo que se adapte se copia o se referencia desde este directorio; los árboles de la raíz
no se editan para este experimento.

## Estado (2026-11-24)

**Nivel base:** harness completo y probado sin modelo. 100 tests en verde, imágenes
`wallet-01` construidas, aislamiento de red verificado con Docker, corpus ampliado (17
documentos) y recorrido de una corrida ejercitado hasta donde llega sin un agente real.

**Nivel exigente (`bls`):** corpus (14 documentos: se retiró la revisión 07 del borrador
de firmas), vectores de prueba oficiales, spec (`spec-bls/`: 23 HU, 291 AT-ids, contrato y
trazabilidad) y prompt de tarea. Faltan las constantes (`pipeline/datos/constantes-bls.json`),
la implementación de referencia y la suite. `pipeline/verificar.py` pasa 21 de 22
chequeos: el que falla es que falta ese archivo de constantes.

Ninguna sesión corrió dentro del contenedor. Faltan las credenciales del tesista, una
sesión mínima en contenedor por familia y la corrida de prueba. Lo que cada pieza no pudo
verificar está en la sección «Sin verificar» de su README.

## Estructura

| Ruta | Qué es |
|---|---|
| [`pipeline/`](pipeline/README.md) | Las celdas (`experimento.yaml`), prompts, orquestador sobre opencode 2, servidor del RAG, verificador previo |
| [`pipeline/contenedores/`](pipeline/contenedores/README.md) | Imágenes del agente, del sistema generado y del proxy; `entorno.sh` levanta la red sin internet de una corrida |
| [`evaluacion/`](evaluacion/README.md) | Selección de los criterios del alcance, dependencias, métricas, consumo, integridad, validez y consolidación |
| `runs/` | Un directorio por corrida evaluada; plantilla de manifest |
| `test_integracion.py` | Cruza pipeline y evaluación sobre una corrida simulada |

Además: [`corpus/`](corpus/) con un corpus por nivel (`base/`, `bls/`), cada uno con su
manifest, y `spec-bls/` con la spec del nivel exigente. Todavía sin contenido:
`analisis/`. Las decisiones siguen en
[`decisiones/`](../decisiones/) y la bitácora en [`journal/`](../journal/), compartidas
con el experimento anterior. Hitos en [`ROADMAP.md`](../ROADMAP.md).
