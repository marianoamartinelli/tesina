# Manifest del corpus `con-corpus` (nodo Monero)

- **Captura:** 2026-12-01 (entre 11:58 y 12:10 UTC). Repositorios de GitHub fijados al
  commit indicado; los estándares CryptoNote, desde la copia de archive.org porque
  `cryptonote.org` no respondió (timeout).
- **Armado:** `python3 -I experimento-monero/corpus/convertir.py` a partir de `_descargas/`
  (no versionado; URLs abajo). Determinista: dos corridas dan los mismos bytes.
- **Verificación:** `python3 -I experimento-monero/corpus/convertir.py --hashes` lista bytes
  y SHA-256 de fuentes y entregados para compararlos con estas tablas.
- **Licencias:** los textos BSD-3 y MIT que piden conservar el aviso están en
  `licencias/`.

## Documentos

| # | Archivo (`documentos/`) | Fuente | Versión upstream (commit · fecha) | Bytes | SHA-256 del entregado |
|---|---|---|---|---|---|
| 1 | `monero-levin-protocol.md` | `raw.githubusercontent.com/monero-project/monero/29995d75bf83a67bc8831f8485ad3b98dde3bf7f/docs/LEVIN_PROTOCOL.md` | `f664d96d7d64` · 2026-10-08 | 7957 | `37ebd02e4035df0958a5b26f37e7fc1d4ec5ef7800ec5b09b95f218ac4da7dda` |
| 2 | `monero-portable-storage.md` | ídem, `docs/PORTABLE_STORAGE.md` | `2c327aa32587` · 2026-05-13 | 10768 | `221771f086a2e3593acb1d256d207bed2e41837bac734e2c30ad2134ae31b610` |
| 3 | `monero-anonymity-networks.md` | ídem, `docs/ANONYMITY_NETWORKS.md` | `2c327aa32587` · 2026-05-13 | 15240 | `515fbac54ddc0b3b8a6e9844381a110c683a9e45c9e38d80b28d9cfbbf45780c` |
| 4 | `monero-readme.md` | ídem, `README.md` | `8d836c04174e` · 2026-11-18 | 39752 | `0504b7b83b8524a00e3fef77b48ab3a0584e5f2cb235f7e726f479f920804c17` |
| 5 | `monerodocs-technical-specs.md` | `raw.githubusercontent.com/monero-project/monero-docs/f635b33055d608de6c0d96451f35e4167a1d32a3/docs/en/technical-specs.md` (docs.getmonero.org) | `5b622e0c7e28` · 2026-10-08 | 3446 | `4bad8e835cb67888ca1a5732b673487bb21195a43591b8eba7772a0afcd09b08` |
| 6 | `monerodocs-keccak-256.md` | ídem, `docs/en/cryptography/keccak-256.md` | `5b622e0c7e28` · 2026-10-08 | 1582 | `57c259d7330dc03929ba651dd15d36249bd5c5730ca515aaf9900cec97c61c4d` |
| 7 | `monerodocs-networks.md` | ídem, `docs/en/infrastructure/networks.md` | `8c1c092bd3ef` · 2026-10-15 | 8446 | `fa12f480720d3920eb16c91ca07310c7b4f04bae5566905ff53858892c7dcc7d` |
| 8 | `monerodocs-monerod-rpc.md` | ídem, `docs/en/rpc-library/monerod-rpc.md` | `f635b33055d6` · 2026-11-25 | 135457 | `b4e1754d7048881e7fad9b72f25bef3c04175087b821135b7ad44fce6a8efe40` |
| 9 | `monerodocs-monerod-reference.md` | ídem, `docs/en/interacting/monerod-reference.md` | `e05ada5f239c` · 2026-10-24 | 45528 | `2b3739e3a026d042ad40ebd6790569b9811dd6e6a9bc06647e918b7f924098a7` |
| 10 | `moneropedia-block.md` | `raw.githubusercontent.com/monero-project/monero-site/9fa09908cebb22db1c0c46b9fdf97f7988a13b3a/_i18n/en/resources/moneropedia/block.md` | `4913becbd8ad` · 2021-09-04 | 1026 | `f049a36c2a0031d2ef18e6a226c35d114f85adc4a73a66ae9fe2f280027689c8` |
| 11 | `moneropedia-coinbase.md` | ídem, `coinbase.md` | `30ea6330f7f6` · 2021-09-14 | 443 | `ae466f6873857ee3992bd3d8819469c6d495233a015044fb61afcf95d808497a` |
| 12 | `moneropedia-fluffyblocks.md` | ídem, `fluffyblocks.md` | `607719d37b52` · 2021-09-21 | 791 | `2518c3711bb513229e1d4f168204aea88d608e289c6dd8120a7fcebb1ed21cd5` |
| 13 | `moneropedia-node.md` | ídem, `node.md` | `ca1455b09b63` · 2021-09-26 | 2383 | `5f89ee3b4da8b93229504ce7d18c1e3a353ef95c11f0b9c84c1aa15416e9e643` |
| 14 | `moneropedia-pruning.md` | ídem, `pruning.md` | `4e1d1a8c55dc` · 2021-10-02 | 1560 | `ecbd5c52ffbf259adbf0abf6de2b7ba57de349a654438df1f201929816694889` |
| 15 | `moneropedia-randomx.md` | ídem, `randomx.md` | `ea2ffb81152c` · 2026-08-21 | 934 | `2e115ad9cc3adc227b041bf48741ef92fd0d91184ae330e933860682c6dd91a9` |
| 16 | `randomx-specs.md` | `raw.githubusercontent.com/tevador/RandomX/9d3e606b3b1e3677210a88f35556340939ded527/doc/specs.md` | `489cc7d6ed56` · 2026-10-14 | 50122 | `da6ea6ba3c943a92ff65345c2a152effd80199e5d83746a2ece023aa77afb30c` |
| 17 | `randomx-design.md` | ídem, `doc/design.md` | `7c9521707e85` · 2026-10-08 | 47520 | `583204c35306d2768f6e42bac9566edd51353ebcf7889ec3abf8d8e593924cbd` |
| 18 | `randomx-readme.md` | ídem, `README.md` | `06a7cc1c3346` · 2023-10-20 | 9975 | `8bf300d25cd00e2f61fb843821ec2e1f8f1d81dd405fb64d531b5b7f25513dcd` |
| 19 | `zero-to-monero-2.md` | `raw.githubusercontent.com/UkoeHB/Monero-RCT-report/4544becfdcabb1297c98226d461cf5179c7cad2f/` (`main.tex`, `front/abstract.tex`, `content/*.tex`) | edición 2.0.0; contenido sin cambios desde `daea4df4c73a` · 2020-04-04 | 403576 | `a1144855a0771c10bcb8d4a2554993b934bd1138b0ff01a5ec6e0ea137587a01` |
| 20 | `cuprate-monero-book.md` | `raw.githubusercontent.com/Cuprate/cuprate/ea34d23f53a056b2f19d1498504c335276aab495/books/protocol/src/` (32 de los 33 capítulos de `SUMMARY.md`; publicado en `monero-book.cuprate.org`) | `fd4c3d24ba72` · 2026-08-08 | 110099 | `f9fdec7f6e9bd4e5c21ab7c059f3f0a0435c2c531b49b04b72ea49cd843015d7` |
| 21 | `cryptonote-cns003-blockchain.md` | `web.archive.org/web/20200519221949id_/https://cryptonote.org/cns/cns003.txt` | CNS003, septiembre de 2012 | 15057 | `f684aee09f319ec6d15785f73234ef5c864938891da955190edbf49d58cab870` |
| 22 | `cryptonote-cns004-transactions.md` | `web.archive.org/web/20160514071114id_/https://cryptonote.org/cns/cns004.txt` | CNS004, septiembre de 2012 | 16173 | `95877f4e356e6a66f828d67d7bcaadb53ef585e1aadbd0d26d7cbc7d5c36f2f4` |
| 23 | `cryptonote-cns009-technology.md` | `web.archive.org/web/20160514065659id_/https://cryptonote.org/cns/cns009.txt` | CNS009, agosto de 2013 | 15711 | `2dfa1de609e425a0b50a212f7db574ab765052e31215cc432d1db15fd271a03d` |
| 24 | `nist-fips-202.md` | copia del entregado del corpus de la wallet (`experimento-wallet/corpus/base/manifest.md`, documento 10) | agosto de 2015 | 77624 | `eeb242b0dadc8f9a667041f586b90339fbf99c1fe7cb401c63d087fe3a03d39d` |

«Versión upstream»: último commit que tocó el archivo (o el directorio, para el libro de
Cuprate) al momento de la captura, según la API de GitHub. Commits de cabecera de cada
repositorio: monero `29995d75bf83` (2026-11-30), monero-docs `f635b33055d6`
(2026-11-25), monero-site `9fa09908cebb` (2026-10-27), RandomX `9d3e606b3b1e`
(2026-11-28), Monero-RCT-report `4544becfdcab` (2025-07-24), cuprate `ea34d23f53a0`
(2026-11-30).

## Original, licencia, conversión y fragmentos de código

| # | Original (bytes · SHA-256) | Licencia (lo que declara la fuente) | Conversión | Fragmentos de código o similares |
|---|---|---|---|---|
| 1 | 7035 · `925bcd1c989706ddb0715f7eca210f8c5b937520a8bd15900f479f120b947776` | BSD-3-Clause, `LICENSE` del repositorio monero (© The Monero Project) | Markdown (D) | Diagrama ASCII del encabezado Levin |
| 2 | 10412 · `65652a5f9b84662c86bc25fcaed3f907dd4c74a30ffb88e871fd1b15ff7529b2` | ídem | Markdown (D) | Dos bloques `cpp` con los `#define` de tipos y flag de array de epee; volcado hex comentado de un objeto serializado |
| 3 | 14586 · `c77584e0d7488cbf7dc5dd7ef5e09826a286c0208d94f929fd7667f650917d63` | ídem | Markdown (D) | Líneas de comando de `monerod`/`monero-wallet-rpc` y configuración de Tor/I2P |
| 4 | 38942 · `403dca6434ed6ad08bde42b0afca9f4a0d7dba09ca22333d1f5e6bccc3459eb9` | ídem | Markdown (D) | Comandos de compilación e instalación (shell, Docker) |
| 5 | 3148 · `1609b254892da465c1fb663498f020a246ac0411e658196017da6f872d727f91` | MIT, `LICENSE` de monero-docs («Monerodocs content (The *.md files in the `docs` folder…)») | Markdown (D) | Ninguno |
| 6 | 1514 · `9561e78e606c8cdd80ec6aff177429c52dac79ca29afebc460f05bd72b6d0a45` | ídem | Markdown (D) | Ninguno (enlaza `keccak.c`, no lo copia) |
| 7 | 8330 · `7873c8e68ae8cca2cff00f384b312a0fa8d0a45225e762c97db6b788ae5ed40d` | ídem | Markdown (D) | Líneas de comando de `monerod` |
| 8 | 133921 · `032ccf4565a47b5d8d1460b8c526acfab980f21b11f4c1f7295a896f509cbbb2` | ídem | Markdown (D) | Llamadas `curl` al RPC y respuestas JSON (incluyen blobs hex de bloques y plantillas) |
| 9 | 45089 · `8de7d7bb065801b3bf604a4763c793b2290703256223bcf771026e0fa5491aed` | ídem | Markdown (D) | Líneas de comando de `monerod`; menciona por nombre una función (`get_local_node_data`) sin citar código |
| 10–15 | ver «Fuentes» al final | BSD-3-Clause, `LICENSE` de monero-site (© The Monero Project) | Markdown (D) | Ninguno (front matter YAML y directivas Jekyll del sitio) |
| 16 | 48534 · `8a85b8396668bed28c30324375162f7c8011f3d398ec0f7fd516297e50c40748` | BSD-3-Clause, `LICENSE` de RandomX (© tevador; © The Monero Project) | Markdown (D) | Diagramas ASCII (registros, generadores AES), constantes en hex y fórmulas del algoritmo en prosa y tablas |
| 17 | 46226 · `9cd33dba46559b99deb8b8c9e8b661ca21de905c833e12695075413a6e180a64` | ídem | Markdown (D) | Diagramas ASCII, un fragmento de ensamblador x86 ilustrativo y salidas de pruebas estadísticas (TestU01) |
| 18 | 9597 · `1941287987981a4bce8a41e05ea65c215d0ad0b62a5e45df1f726c81cf9c24a2` | ídem | Markdown (D) | Comandos de compilación (shell) |
| 19 | 13 archivos `.tex` (ver «Fuentes») | «Zero to Monero: Second Edition is released into the public domain» (`main.tex`); README del repositorio: «This repository is public domain» | LaTeX (C) | Volcados `Verbatim` de `monerod` (`print_block`, transacción, génesis) en JSON; 118 `\marginnote` que nombran archivos y funciones de monerod; comentarios LaTeX (`%…`, no visibles en el PDF) que a veces nombran funciones. Ningún fragmento de código fuente |
| 20 | 32 archivos `.md` (ver «Fuentes») | MIT: el `LICENSE` de cuprate dice «All documentation, including the books in the `books/` directory, is licensed under the MIT license» | Markdown concatenado (E) | 3 diagramas `bob` (ASCII), 3 bloques `json` con la estructura del bloque génesis; notas al pie con enlaces (sólo URL) a líneas del código de monerod; fórmulas MathJax |
| 21 | 15950 · `ae0cb483f8eb4043f6e0a8cb335b9945910e425919cd5e93f9e535da4e84b63b` | «Copyright (c) 2012 CryptoNote. This document is available under the Creative Commons Attribution 3.0 License (international)». Atribución: CryptoNote, autores en la cabecera; cambios: los de (B) | Texto estilo RFC (B) | Tablas de campos y figura ASCII del árbol de Merkle |
| 22 | 17100 · `4768c98f44c465369ec0482fdf7b69660bb970dacb8c823befd190c3ccfb05e1` | Igual, © 2012 CryptoNote, CC BY 3.0 | (B) | Tablas de campos |
| 23 | 16584 · `70a79d5920de64e0dfcc900042cf4e390d98d63b445811893090002f57182d64` | Igual, © 2013 CryptoNote, CC BY 3.0 | (B) | Ninguno |
| 24 | PDF · 1459683 · `1592607831ff0908cc590632ce371c6c95e94025bb1a0c8ae90a4d0ec1ed025e` | Publicación del NIST; sin aviso de copyright | Copia del convertido de la wallet (conversión (A) de `experimento-wallet/corpus/base/manifest.md`) | Pseudocódigo de los algoritmos (Keccak-p, sponge) |

El PDF publicado de Zero to Monero (`getmonero.org/library/Zero-to-Monero-2-0-0.pdf`,
1025788 bytes, SHA-256 `a784a342141a6c237bdc1ef1c227e6865fae08b2a1b5f10aa4a47af01929a55a`)
coincide con la suma que publica el README del repositorio; se bajó para confirmar la
edición y no se entrega (ver «Descargado y no incluido»).

### Conversiones (las hace `convertir.py`; el texto de la fuente no se reescribe)

- **(B) Texto estilo RFC (CryptoNote):** se quitan los saltos de página (pie `[Page N]`,
  form feed, cabecera `CRYPTONOTE STANDARD …`) y, antes de cada título en la columna 0 que
  figura en la tabla de contenidos (y de «Abstract», «Copyright and License Notice» y
  «Table of Contents»), se inserta una línea `#` con ese título.
- **(C) LaTeX (Zero to Monero):** cuerpo de `main.tex` desde `\begin{document}` con cada
  `\include{…}` reemplazado por su archivo (`content/transactions` se resuelve a
  `Transactions.tex`). Antes de cada `\part`, `\chapter`, `\section`, `\subsection` y
  `\subsubsection` se inserta una línea `#` con el número que le asigna LaTeX (clase
  `report`: capítulos numerados en todo el libro, subsubsecciones sin número; capítulos
  A–C en `appendices`) y el título sin comandos. La bibliografía (`back/references.bib`)
  no se incluye: las citas quedan como `\cite{…}`. Se usa la fuente y no el PDF porque
  `pdftotext` intercala las notas al margen con el texto y pierde las fórmulas.
- **(D) Markdown:** después de cada encabezado se repite su texto sin `#` (el índice no
  indexa los encabezados) y, dentro de los bloques de código, `# texto` pasa a `#texto`.
- **(E) Libro de Cuprate:** (D) sobre cada capítulo, concatenados en el orden de
  `SUMMARY.md`. Se omite `pruning.md`: copia funciones de C++ de monerod textualmente y
  trata la poda, fuera del alcance del nodo. Los enlaces relativos entre capítulos quedan
  rotos.
- En (B) y (C), una línea que empieza con `# ` pasa a `#…`.

## Descargado y no incluido

| Archivo en `_descargas/` | Bytes · SHA-256 | Motivo |
|---|---|---|
| `cuprate-monero-book/src/pruning.md` | 17913 · `6028e9b614bee70d4fecf8ba40dda00f13e3337569442eb33733ac0d6d668de0` | Trae funciones de monerod copiadas en C++ (código fuente de una implementación); tema fuera de alcance |
| `randomx/design_v2.md` | 6003 · `223409e1dd3188d5c6f2038eba2240639de3aac27dda1c3fdc373d8bc0dbfc91` | Describe RandomX v2, que no está activo en la red principal (llegaría con la próxima actualización, ver `README.md`). `specs.md` ya marca las diferencias v1/v2 en línea |
| `randomx/configuration.md` | 10581 · `cc079f0f3fc012c99d67b806faf940b55016353fae05039cf4203361908ec8d5` | Guía de parámetros para otras criptomonedas; no describe el uso de Monero |
| `monerodocs/proof-of-work/random-x.md` | 127 · `bfe9cc7822eda4eb9bb589b8da3d311f8aa14b24b82bf47fd5497a82a53cf02a` | Una línea con un enlace externo; sin contenido |
| `moneropedia/blockchain.md`, `consensus.md`, `daemon.md`, `mining.md` | 1143, 448, 1262, 1246 (SHA-256 con `convertir.py --hashes`) | Definiciones generales sin datos del protocolo; `mining.md` además dice que Monero usa CryptoNight (desactualizado desde 2019) |
| `zero-to-monero/Zero-to-Monero-2-0-0.pdf` | 1025788 · `a784a342…a55a` | Se entrega la fuente LaTeX de la misma edición |
| `zero-to-monero/latex/back/references.bib` | 59755 · `95eb18b41b9bd8453a90cb3716a2378f05857eb6ff159fb42022c7d94b982304` | Bibliografía; no aporta al protocolo |

Considerados y no descargados: los estándares CryptoNote 001, 002, 006 y 007 (firmas,
claves y direcciones) y 008 (CryptoNight, PoW anterior a RandomX), fuera del alcance; el
artículo de RandomX que enlaza Moneropedia (`archive.is/v9K1h`), copia de archivo de un
artículo sin licencia declarada; el libro de arquitectura de Cuprate, que documenta esa
implementación y no el protocolo.

## Fuentes de los documentos compuestos

**Moneropedia (10–15), original (bytes · SHA-256):** `block.md` 1015 ·
`62c8a93ac2011c372bf09a5a36da19806a592e59b49fa50ec3957030196255d6`; `coinbase.md` 432 ·
`8e40369f726586e802e04347eeeb0e5e243ce01a75c210b17ded6c2079ecf419`; `fluffyblocks.md`
771 · `b135f85f8a610d9203bfa2a240a858d202d2696e2ed392b20eb5fb7ab9ad671a`; `node.md` 2339
· `bc8e897cfccd84c773afc2dc6244da73d6c9d42867aa69838e0bec0dd76c448e`; `pruning.md` 1560 ·
`ecbd5c52ffbf259adbf0abf6de2b7ba57de349a654438df1f201929816694889`; `randomx.md` 934 ·
`2e115ad9cc3adc227b041bf48741ef92fd0d91184ae330e933860682c6dd91a9`.

**Zero to Monero (19):** `main.tex`, `front/abstract.tex` y, en orden,
`content/{introduction, basicConcepts, advancedSchnorr, addresses, commitments,
Transactions, blockchain, txKnowledgeProofs, multisig, escrowedMarket, txTangle,
appendix}.tex`. Bytes y SHA-256 de cada uno: `convertir.py --hashes`.

**Libro de Cuprate (20):** los 33 capítulos que lista `src/SUMMARY.md` menos
`pruning.md`. Bytes y SHA-256 de cada uno: `convertir.py --hashes`.
