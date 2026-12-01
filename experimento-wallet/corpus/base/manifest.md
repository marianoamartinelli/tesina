# Manifest del corpus del nivel `base`

- **Captura:** 2026-11-24 (hora de Argentina; 2026-11-25 UTC). Los documentos 1–9 se
  copiaron de `corpus/documentos/` (captura del 2026-07-05, ver `corpus/manifest.md`).
- **Armado:** `experimento-wallet/corpus/convertir.py` a partir de `_descargas/`
  (no versionado). La columna «Conversión» dice qué hizo con cada fuente.
- **Verificación:** `cd experimento-wallet/corpus/base && shasum -a 256 -c` contra la
  columna SHA-256 del entregado.

## Documentos

| # | Archivo | Título | Fuente (URL de captura) | Versión upstream (commit · fecha) | SHA-256 del entregado |
|---|---------|--------|-------------------------|-----------------------------------|-----------------------|
| 1 | `documentos/bip-0032.mediawiki` | BIP-32 — Hierarchical Deterministic Wallets | ver `corpus/manifest.md` | `c0644a054fd1` · 2026-03-05 | `e5e00a8289db2f681052cf24a745320afc225e66b25d1e489a7c884d2fc7f11f` |
| 2 | `documentos/bip-0039.mediawiki` | BIP-39 — Mnemonic code for generating deterministic keys | ver `corpus/manifest.md` | `24e96e870fff` · 2026-01-12 | `964f3adf5f7dc18d2515606ef73a2ca599c04519f90ac2fa5b5ddcec25295f76` |
| 3 | `documentos/bip-0039-wordlist-english.txt` | BIP-39 — wordlist inglés | ver `corpus/manifest.md` | `ce1862ac6bcf` · 2014-02-07 | `2f5eed53a4727b4bf8880d8f3f199efc90e58503646d9ff8eff3a2ed3b24dbda` |
| 4 | `documentos/bip-0044.mediawiki` | BIP-44 — Multi-Account Hierarchy for Deterministic Wallets | ver `corpus/manifest.md` | `53dac1ba297a` · 2026-02-27 | `6a541c79f94077ac529941a8cbd373ce077a5d6e97b6dd8209b45ac10f737eaf` |
| 5 | `documentos/eip-155.md` | EIP-155 — Simple replay attack protection | ver `corpus/manifest.md` | `15f61ed0fda8` · 2020-09-30 | `3c208813585d8fca67a92d908ece47402f87a18a14f1b20ee5ebcb3e702dcc9c` |
| 6 | `documentos/erc-20.md` | ERC-20 — Token Standard | ver `corpus/manifest.md` | `8358b94b5ed4` · 2023-12-13 | `50d0bdc535ed8987ac5c124cb5f9c39606806c97e909aae66ef4b747dd9c93dd` |
| 7 | `documentos/erc-55.md` | ERC-55 — Mixed-case checksum address encoding | ver `corpus/manifest.md` | `8dd085d159cb` · 2023-10-25 | `54a9b25ffcd12966c60d6abd6584734d2793734f266fbe41118e6ee52b05dc9e` |
| 8 | `documentos/erc-681.md` | ERC-681 — URL Format for Transaction Requests | ver `corpus/manifest.md` | `8dd085d159cb` · 2023-10-25 | `46320fe4a95d17703817c6addd945f86d94e9d27d431efe8623e03d86b5457c0` |
| 9 | `documentos/ethereum-json-rpc.md` | Ethereum JSON-RPC API (ethereum.org) | ver `corpus/manifest.md` | `461488e093c8` · 2026-06-28 | `849abb0a4240a2f8ee9c249ceecfd120a908b08aaa0f5f7fc63055e704fc6cbd` |
| 10 | `documentos/nist-fips-202.md` | FIPS 202 — SHA-3 Standard: Permutation-Based Hash and Extendable-Output Functions | `nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.202.pdf` | agosto de 2015 | `eeb242b0dadc8f9a667041f586b90339fbf99c1fe7cb401c63d087fe3a03d39d` |
| 11 | `documentos/ethereum-yellowpaper.md` | Ethereum: A Secure Decentralised Generalised Transaction Ledger (Yellow Paper), Shanghai Version | `raw.githubusercontent.com/ethereum/yellowpaper/master/Paper.tex` | `efc5f9a1f356` · 2025-02-04 | `f9ebe79fd708d27141ef7a86644a95e8484ffa8f27f6affcc90236e80cc2424c` |
| 12 | `documentos/ethereum-rlp.md` | Recursive-length prefix (RLP) serialization (ethereum.org) | `raw.githubusercontent.com/ethereum/ethereum-org-website/0899bcb4dcb12040ccf46bea0053a422812bf913/public/content/developers/docs/data-structures-and-encoding/rlp/index.md` | `0899bcb4dcb1` · 2026-04-15 | `cf2e17923b3fee2a60aede82c4f29d2f691f0f905c89ea573275a9de8e56d3ef` |
| 13 | `documentos/secg-sec1-v2.md` | SEC 1: Elliptic Curve Cryptography, versión 2.0 | `www.secg.org/sec1-v2.pdf` | 2.0 · 2009-05-21 | `6ee2538da50d804535bf057c4c406086e925316a71242f4d54e194bda30ec47b` |
| 14 | `documentos/secg-sec2-v2.md` | SEC 2: Recommended Elliptic Curve Domain Parameters, versión 2.0 | `www.secg.org/sec2-v2.pdf` | 2.0 · 2010-01-27 | `e989d72bdd797def480615150265a7280ea9b37c738001306ce5c1db1f596fb7` |
| 15 | `documentos/rfc6979.md` | RFC 6979 — Deterministic Usage of DSA and ECDSA | `www.rfc-editor.org/rfc/rfc6979.txt` | agosto de 2013 | `7bba386b165000c8c3d34889b60c7532d150e98c973477ad51387ed56cad8911` |
| 16 | `documentos/nist-fips-197.md` | FIPS 197 — Advanced Encryption Standard (AES), actualización 1 | `nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.197-upd1.pdf` | publicado 2001-11-26, actualizado 2023-05-09 | `41c2c4fc730c2cee652e6e6e84dba7b41d5dbc48a4189ced3e22e46fc575d07c` |
| 17 | `documentos/nist-sp800-38d.md` | NIST SP 800-38D — GCM and GMAC | `nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf` | noviembre de 2007 | `9d3d4680c7575dcf3da7f9ff0be19d966a2043f156a37499c89dd0969e375822` |

En los documentos del 10 al 17 la versión es la fecha que trae el propio documento; en
los de GitHub, el último commit que tocó el archivo al momento de la captura (API de
GitHub).

## Original, licencia y conversión (documentos 10–17)

| # | Original descargado (bytes · SHA-256) | Licencia | Conversión |
|---|---------------------------------------|----------|------------|
| 10 | PDF · 1459683 · `1592607831ff0908cc590632ce371c6c95e94025bb1a0c8ae90a4d0ec1ed025e` | Publicación del NIST (gobierno de EE.UU.); el documento no trae aviso de copyright | PDF → texto (A) |
| 11 | LaTeX · 239633 · `e24873bc2edc6f41fad1c319299f2ceff4e21b243a0fba83a61cfed4a11eb618` | CC BY-SA 4.0 (licencia del repositorio `ethereum/yellowpaper`). El entregado es una adaptación: va bajo la misma licencia y con esta nota de cambios | LaTeX → LaTeX con líneas `#` (C) |
| 12 | Markdown · 10364 · `e2865853a06328520da3f849346e41f4987776ee31010f9fb35e132718d35a35` | MIT (licencia del repositorio `ethereum/ethereum-org-website`) | Markdown (D) |
| 13 | PDF · 970457 · `54687189af3de645756a30a801b596fd14c6566992c13bfd58eede399f324a89` | «License to copy this document is granted provided it is identified as "Standards for Efficient Cryptography 1 (SEC 1)"» (© 2009 Certicom Corp.) | PDF → texto (A) |
| 14 | PDF · 306784 · `87b8f3703364ed5b21ba8582e411cc0cbf477bcaa3f4f45e0d6580d1c00d9952` | Misma cláusula que SEC 1, con «SEC 2» (© 2010 Certicom Corp.) | PDF → texto (A) |
| 15 | texto · 140386 · `456e8f17558fdbd206f968b96fc6f1b4a71ea331ab30ad17f711ab3adaa7d701` | IETF Trust Legal Provisions (BCP 78). Corriente Independent Submission: por TLP §8.c.iii la licencia de §3.a incluye modificar y redistribuir | RFC → texto con líneas `#` (B) |
| 16 | PDF · 1184436 · `62c86eb567f13edb8f71826e985da870b04ef6381634f303cdb16e84d47becd1` | Publicación del NIST (gobierno de EE.UU.); el documento no trae aviso de copyright | PDF → texto (A) |
| 17 | PDF · 271960 · `d99f3921ccebca049e7522426553aba071dae14ec3d5b6041e8c111a6cb57bba` | «not subject to copyright» (dice el propio documento) | PDF → texto (A) |

Las licencias de los documentos 1–9 no se registraron en la captura de julio. Lo que
declara cada uno: BIP-32, BSD-2-Clause; BIP-39, MIT; ERC-20 y ERC-681, CC0. BIP-44,
EIP-155, ERC-55 y la wordlist no declaran licencia en el archivo (sin verificar en sus
repositorios). El JSON-RPC viene del mismo repositorio que el documento 12 (MIT).

### Conversiones (las hace `convertir.py`; el texto de la fuente no se reescribe)

- **(A) PDF → texto:** `pdftotext -layout -enc UTF-8` (poppler 26.07.0 del host). Se
  quitan la cabecera y el pie de cada página (patrones por documento en `convertir.py`) y,
  antes de cada línea que es el título de una sección listada en la tabla de contenidos
  del PDF, se inserta una línea `#` con ese título. En FIPS 202 los glifos de la fuente
  Symbol que pdftotext deja en U+F0xx se pasan a su carácter (−, ⊕, •, ⎡, ⎤).
  **Limitación:** la matemática de los PDF hechos con TeX (SEC 1, SEC 2, FIPS 197) sale
  con los símbolos de la fuente como letras: `d…e` es ⌈…⌉, `6=` es ≠, `k` entre octetos
  es la concatenación ‖, y subíndices y exponentes quedan pegados (`0216 kX` es 02₁₆ ‖ X;
  `2256 − 232` es 2²⁵⁶ − 2³²). La extracción también pierde la ligadura «fi» en FIPS 197
  («specifed»). No se corrigió a mano.
- **(B) RFC:** se quitan los saltos de página (pie, form feed y cabecera) y, antes de
  cada título de sección en la columna 0 que figura en la tabla de contenidos (o es
  subsección de uno que figura), se inserta una línea `#`.
- **(C) Yellow Paper:** antes de cada `\section`, `\subsection` y `\subsubsection` se
  inserta una línea `#` con el número que le asigna LaTeX (letras tras `\appendix`) y el
  título. Se usa la fuente LaTeX y no el PDF porque la extracción del PDF a dos columnas
  pierde las fórmulas.
- **(D) Markdown:** después de cada encabezado se repite su texto (el índice no indexa
  el texto de los encabezados) y, dentro de los bloques de código, `# comentario` pasa a
  `#comentario` para que el índice no lo tome como encabezado.
- En (A), (B) y (C), una línea de texto que empieza con `# ` pasa a `#…` por la misma
  razón.

## Descargado y no incluido

| Archivo en `_descargas/` | URL | Bytes · SHA-256 | Motivo |
|---|---|---|---|
| `keccak/keccak_specs_summary.html` | `keccak.team/keccak_specs_summary.html` | 23283 · `902d1d352e5d7184dcd2752f1779c886624b61f5099db61e04da115a83b1b966` | **No redistribuible, local.** «© 2008-2026» de los autores, sin licencia de copia. Alternativa en el corpus: FIPS 202 §5.2 y §6.1 más la nota del Yellow Paper (§3) |
| `keccak/Keccak-reference-3.0.pdf` | `keccak.team/files/Keccak-reference-3.0.pdf` | 1015838 · `834e74ed4b917b43a5f9cee932166161e09246a0cb90544539a0c81a04d748a5` | **No redistribuible, local.** Sin licencia de copia en el documento; además pdftotext pierde la palabra «Keccak» (fuente de versalitas). Misma alternativa |
| `yellowpaper/paper.pdf` | `ethereum.github.io/yellowpaper/paper.pdf` | 597589 · `d67c009c5d5a0542c8288aee3c4d470b3e2dbe6e664f72f00011543608477fa9` | Sólo para confirmar versión (`efc5f9a – 2025-02-04`); se entrega la fuente LaTeX |
| `ethereum-org/transactions-index.md` | `raw.githubusercontent.com/ethereum/ethereum-org-website/23c0a0d3408eab7dea7ae9ed6b8f510f7eea7dd2/public/content/developers/docs/transactions/index.md` | 15918 · `6f94f8a58aab567f2466786a26a8ec53ce8a7f745d20d7861b46cd3757f24be1` | Describe transacciones EIP-1559; la spec fija transacciones legacy (criterio 5 de `corpus/manifest.md`) |
