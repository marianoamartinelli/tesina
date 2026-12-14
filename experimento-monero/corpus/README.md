# Corpus de la condición `con-corpus`

Lo que indexa la herramienta `consultar_corpus` en las celdas `nodo-con-corpus-*` y
`plan-*-con-corpus`: los 24 archivos de `documentos/`. Este README, `manifest.md`,
`licencias/` y `convertir.py` quedan afuera del índice.

## Criterio

Entra documentación del protocolo de Monero (red P2P, bloques, prueba de trabajo,
dificultad, actualizaciones de red) publicada por quien la escribe. **Nunca código
fuente** de una implementación: la otra condición deduce el protocolo sin código, así que
la diferencia entre condiciones es documentación sí o no. Los fragmentos que traen los
documentos (comandos, JSON de ejemplo, diagramas, `#define` de epee) están listados por
documento en `manifest.md`; el único capítulo con funciones de monerod copiadas
(`pruning.md` del libro de Cuprate) quedó afuera.

Fuentes, de más a menos oficial:

| Origen | Documentos |
|---|---|
| monero-project: `docs/` y README del repositorio, docs.getmonero.org, Moneropedia | `monero-*` (4), `monerodocs-*` (5), `moneropedia-*` (6) |
| Zero to Monero 2.0 (2020, biblioteca de getmonero.org, dominio público) | `zero-to-monero-2.md` |
| RandomX (tevador, autor del algoritmo) | `randomx-specs.md`, `randomx-design.md`, `randomx-readme.md` |
| Estándares CryptoNote (2012–2013, protocolo del que deriva Monero) | `cryptonote-cns003-blockchain.md`, `cryptonote-cns004-transactions.md`, `cryptonote-cns009-technology.md` |
| Libro del protocolo de Cuprate (nodo alternativo en Rust; MIT) | `cuprate-monero-book.md` |
| NIST | `nist-fips-202.md` (Keccak; el mismo archivo del corpus de la wallet) |

El libro de Cuprate es documentación escrita leyendo el código de monerod (cada regla
enlaza la línea de origen; el enlace es sólo una URL). Es lo único que lista los
campos de los mensajes P2P. Si se decide que el corpus debe limitarse a fuentes del
proyecto Monero, alcanza con sacar ese archivo; la tabla de abajo muestra qué se pierde.

## Cobertura por tema

Siglas: **O** monero-project, **Z** Zero to Monero, **R** RandomX, **C** CryptoNote,
**K** Cuprate, **N** FIPS 202.

| Tema | Dónde está | Qué falta o no coincide |
|---|---|---|
| Encabezado Levin | O `monero-levin-protocol.md` (firma, longitud, expect response, comando, return code, flags, versión); K «Levin Protocol» (valores de bits de los flags, return code `1` en respuestas exitosas) | — |
| Portable storage (epee) | O `monero-portable-storage.md` (varints, encabezado, secciones, tipos, ejemplo en hex); K: los vectores de hashes y de u64 viajan como un solo string | — |
| Handshake (1001) | Campos sólo en K («Admin Messages», «Common P2P Types»: basic node data, core sync data, peer list entry); O da sólo nombre e id | **Ninguno** da el valor del `network_id` de mainnet |
| Timed sync (1002) | K: campos y un pedido cada 60 s; O: nombre e id | O (`monero-anonymity-networks.md`, «Timestamps») dice que el mensaje lleva la hora actual; K no lista ese campo |
| Ping (1003), support flags (1007) | K: campos, `FLUFFY_BLOCKS = 1`; O: nombre e id | — |
| REQUEST_CHAIN (2006) / RESPONSE_CHAIN_ENTRY (2007) | K: campos y flujo (historia compacta: 11 bloques más recientes, luego saltos de potencias de 2, génesis al final; respuesta con menos de 25 000 ids); O: nombre e id | — |
| REQUEST/RESPONSE_GET_OBJECTS (2003/2004) | K: campos, block complete entry, menos de 100 bloques por pedido; O: nombre e id | — |
| NEW_FLUFFY_BLOCK (2008), fluffy missing tx (2009) | K: campos y flujo; O: nombre e id, y la idea en `moneropedia-fluffyblocks.md` | — |
| Formato binario del bloque | C CNS003 §3 (varint) y §4 (encabezado, transacción base, lista de ids); Z §7.4.3 y apéndice B (en JSON); O `monerodocs-monerod-rpc.md` (JSON y blobs hex de ejemplo) | — |
| Transacción de minado | C CNS003 §4.2 y CNS004 (prefijo, `txin_gen` = `0xff`, `txout_to_key` = `0x2`, extra); K «Miner Transaction Rules» (versión 2, un `txin_gen` con la altura, unlock time = altura + 60, RingCT `Null`, salidas `txout_to_tagged_key` desde v16); Z §7.3.6 | **Ninguno** da los bytes de `txout_to_tagged_key` (etiqueta y view tag) ni de la parte RingCT de una transacción v2; sólo su JSON (O RPC, Z apéndice B) |
| Id de la transacción de minado (hoja del Merkle) | Z §7.4.1: hash de tres hashes (prefijo, «TX Stuff», firmas), con el de firmas en 0 para la de minado | No dice qué bytes forman «TX Stuff» en `RCTTypeNull` |
| Id de bloque (hashing blob) | C CNS003 §5: Keccak de varint(tamaño) ‖ encabezado ‖ raíz Merkle ‖ varint(cantidad de tx); Z §7.4; K «Genesis» (id del génesis de mainnet) | Z escribe el id sin el prefijo de tamaño que pone C; K dice que el blob del id es «slightly different» del de la PoW sin decir en qué |
| Árbol de Merkle | C CNS003 §5.1 (algoritmo para cantidades que no son potencia de 2, con figura); Z §7.4.2 | — |
| Keccak (cn_fast_hash) | O `monerodocs-keccak-256.md` (Keccak-256 original, no SHA3-256); N §5.2 (KECCAK[c]) y §6.1 (SHA3 = KECCAK[512](M ‖ 01, 256)) | El nombre `cn_fast_hash` sólo aparece en un comentario LaTeX de Z |
| RandomX: entrada y clave | R `randomx-readme.md` «Proof of work» (clave = hash del bloque clave; cambia cuando altura % 2048 == 64; bloque clave con altura % 2048 == 0; entrada = hashing blob con el nonce); K «RandomX Seed» (seedHeight = (altura − 64 − 1) & ~(2048 − 1), 0 hasta 2048 + 64); R specs §2 (clave de 0–60 bytes, salida de 256 bits); O RPC (campos `seed_hash`, `seed_height`) | Ningún documento de O define la regla |
| Chequeo de la PoW | K «Difficulty» (hash como entero little-endian × dificultad ≤ 2²⁵⁶ − 1); Z §7.4 (la condición, sin orden de bytes) | — |
| Algoritmo de dificultad | Z §7.2.2–7.2.4 (ventana 720, retraso 15, corte 60 por lado, objetivo 120 s, redondeo hacia arriba, reglas de los primeros bloques); K «Difficulty» (735 bloques, recorte a 720, índices `lower`/`upper`, fórmula entera, génesis excluido); O `monerodocs-technical-specs.md` (720 bloques, 20 % de valores extremos) | Dificultad acumulada de 128 bits: K la describe en los mensajes P2P (`cumulative_difficulty` y `cumulative_difficulty_top64`); O sólo la muestra en ejemplos JSON del RPC |
| Versiones de hard fork | O `monero-readme.md` (tabla v2–v16 con alturas y fechas; la próxima, sin determinar); K «Hard Forks» (alturas, versión mayor = hard fork vigente, voto en la versión menor) | — |
| Reglas de timestamp del bloque | K «Blocks» (no menor que la mediana de los últimos 60, no más de 2 h en el futuro) | — |

### Huecos: lo que ningún documento cubre

1. El valor del `network_id` de mainnet que va en el handshake.
2. La codificación binaria de las salidas `txout_to_tagged_key` y de la sección RingCT de
   la transacción de minado, y por lo tanto qué se hashea como «TX Stuff» para su id.
3. Qué conductas llevan a monerod a cortar o banear a un par y en qué plazos: K lista
   algunas comprobaciones y aclara que no son todas.
4. El orden de bytes de la IPv4 en la lista de pares; Tor e I2P figuran como «TODO» en K.

### Lo que sólo cubre documentación de terceros

Sin el libro de Cuprate, el corpus no tiene los campos de ningún mensaje P2P (handshake,
timed sync, ping, cadena, bloques), el formato de la historia compacta ni el orden de
bytes del chequeo de la PoW. La documentación del
proyecto Monero llega hasta el encabezado Levin, epee, los nombres de los comandos y la
tabla de hard forks; el formato del bloque y el id vienen de los estándares CryptoNote
(2012), y la dificultad y el Merkle, de Zero to Monero.

## Armado y prueba

```bash
python3 -I experimento-monero/corpus/convertir.py            # documentos/ desde _descargas/
python3 -I experimento-monero/corpus/convertir.py --hashes   # bytes y SHA-256 para el manifest
```

`_descargas/` no se versiona (`.gitignore` local); las URLs fijadas por commit están en
`manifest.md`. La recuperación se probó con el índice de la wallet
(`experimento-wallet/pipeline/rag/indice.py`, 1080 pasajes): para cada tema de la tabla,
una consulta con sus términos devuelve la sección que lo trata entre los 5 primeros
pasajes.
