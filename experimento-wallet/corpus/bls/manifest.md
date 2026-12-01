# Manifest del corpus del nivel `bls`

- **Captura:** 2026-11-24 (hora de Argentina; 2026-11-25 UTC).
- **Armado:** `experimento-wallet/corpus/convertir.py` a partir de `_descargas/`
  (no versionado). Las conversiones (A), (B) y (D) son las descritas en
  `../base/manifest.md`.
- **Verificación:** `cd experimento-wallet/corpus/bls && shasum -a 256 -c` contra la
  columna SHA-256 del entregado.

## Documentos

| # | Archivo | Título | Fuente (URL de captura) | Versión upstream (commit · fecha) | SHA-256 del entregado |
|---|---------|--------|-------------------------|-----------------------------------|-----------------------|
| 1 | `documentos/draft-irtf-cfrg-bls-signature-04.md` | BLS Signatures, draft-irtf-cfrg-bls-signature-04 | `www.ietf.org/archive/id/draft-irtf-cfrg-bls-signature-04.txt` | rev. 04 · 2020-09-10 | `dac12bb10e63f19fb9775d0da5017cccb31b4bebbe6da06fda41cb098dfafbc3` |
| 3 | `documentos/draft-irtf-cfrg-pairing-friendly-curves-16.md` | Pairing-Friendly Curves, draft-irtf-cfrg-pairing-friendly-curves-16 | `www.ietf.org/archive/id/draft-irtf-cfrg-pairing-friendly-curves-16.txt` | rev. 16 · 2026-11-16 (la última según la API de datatracker) | `da6422e57302475c250c47458906e589ab835c57adf018528edc63a3158273a0` |
| 4 | `documentos/rfc9380.md` | RFC 9380 — Hashing to Elliptic Curves | `www.rfc-editor.org/rfc/rfc9380.txt` | agosto de 2023 | `74be88d7c5c64a178f5fd4f8ac51507d229ef77c7fc1fea308b9a31d8352ea46` |
| 5 | `documentos/rfc5869.txt` | RFC 5869 — HMAC-based Extract-and-Expand Key Derivation Function (HKDF) | `www.rfc-editor.org/rfc/rfc5869.txt` | mayo de 2010 | `7a40eb3835b35fc947eb12a2ed614db079d43b26e50dbc537c31fba16397089c` |
| 6 | `documentos/erc-2333.md` | ERC-2333 — BLS12-381 Key Generation | `raw.githubusercontent.com/ethereum/ERCs/542e05025b63a542606124a55f86aaf85add23a7/ERCS/erc-2333.md` | `be307c948f28` · 2025-10-14 | `638c5df1402203fa3e624a2fdb14bcb1d8800bc46fd6abe4e5364f090b9a37da` |
| 7 | `documentos/erc-2334.md` | ERC-2334 — BLS12-381 Deterministic Account Hierarchy | `raw.githubusercontent.com/ethereum/ERCs/542e05025b63a542606124a55f86aaf85add23a7/ERCS/erc-2334.md` | `be307c948f28` · 2025-10-14 | `a840c0c2858e29aa5be155350edb1884dd44717b6de97f8351daf011b41e127c` |
| 8 | `documentos/erc-2335.md` | ERC-2335 — BLS12-381 Keystore | `raw.githubusercontent.com/ethereum/ERCs/542e05025b63a542606124a55f86aaf85add23a7/ERCS/erc-2335.md` | `be307c948f28` · 2025-10-14 | `3f75adbda0ef9e3a64ea885be64707d1b1b3a088f57e12f9fb9156199fa246e1` |
| 9 | `documentos/consensus-specs-phase0-beacon-chain.md` | Phase 0 — The Beacon Chain | `raw.githubusercontent.com/ethereum/consensus-specs/5fa6edcca8ab4cf548653e6680b17b9d3e04d225/specs/phase0/beacon-chain.md` | tag v1.6.1 · último commit del archivo `6470b2e01abc` · 2025-08-26 | `6ab85caf19239cb1007a2d5489a9859d36959560a76adab1bb4f3064e4ab0523` |
| 10 | `documentos/consensus-specs-phase0-validator.md` | Phase 0 — Honest Validator | `…/5fa6edcca8ab4cf548653e6680b17b9d3e04d225/specs/phase0/validator.md` | v1.6.1 · `b07bac54b760` · 2025-09-22 | `237b912368b9f597417f40b059b1f5a35d011b15ee9d21fa606efdf1e94d0432` |
| 11 | `documentos/consensus-specs-phase0-deposit-contract.md` | Phase 0 — Deposit Contract | `…/5fa6edcca8ab4cf548653e6680b17b9d3e04d225/specs/phase0/deposit-contract.md` | v1.6.1 · `03c4ea240fcc` · 2025-05-15 | `4a9ec671cc926869c394aa0d881cab7128ae81cff5636341fcaac4d045f0f69f` |
| 12 | `documentos/consensus-specs-altair-bls.md` | Altair — BLS extensions | `…/5fa6edcca8ab4cf548653e6680b17b9d3e04d225/specs/altair/bls.md` | v1.6.1 · `edb01eeb44a2` · 2025-06-12 | `d8d2abdd2a794536f73fb7e89e3081f65b5ef5a3ef44019195543428276e7678` |
| 13 | `documentos/consensus-specs-ssz-simple-serialize.md` | SimpleSerialize (SSZ) | `…/5fa6edcca8ab4cf548653e6680b17b9d3e04d225/ssz/simple-serialize.md` | v1.6.1 · `5281d238ea55` · 2025-11-11 | `76b012455a2e12e3034fab1426e453069faeedd5e8af89cadca2103a36c4ce19` |
| 14 | `documentos/nist-fips-197.md` | FIPS 197 — Advanced Encryption Standard (AES), actualización 1 | `nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.197-upd1.pdf` | publicado 2001-11-26, actualizado 2023-05-09 | `41c2c4fc730c2cee652e6e6e84dba7b41d5dbc48a4189ced3e22e46fc575d07c` |
| 15 | `documentos/nist-sp800-38a.md` | NIST SP 800-38A — Recommendation for Block Cipher Modes of Operation | `nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38a.pdf` | diciembre de 2001 | `fc717bae0e6408fb5a5b79863331aa5242a94e94ca3c1157079b8969749bb251` |

El #2, `draft-irtf-cfrg-bls-signature-07.md` (rev. 07 · 2026-07-06, original de 59431 bytes,
SHA-256 del entregado `e59c2018499fb8c4add92c04eea58501c44b748e9c2ed4c2bd1c0f63ec7482b6`), se
retiró el 2026-11-24: el nivel fija la revisión 04, que es la que citan las consensus specs, y
la 07 difiere en lo que se implementa (`KeyGen`, `CoreAggregateVerify`). Con las dos, el
corpus daba dos versiones contradictorias de las mismas funciones. Los números de fila no se
reasignan.

`…/` abrevia `raw.githubusercontent.com/ethereum/consensus-specs`. v1.6.1 es la última
release estable de `ethereum/consensus-specs` al momento de la captura (2025-11-15; las
1.7.0 son beta). Los ERC se bajaron de `ethereum/ERCs` porque en `ethereum/EIPs`
`eip-2333.md`, `eip-2334.md` y `eip-2335.md` son stubs `status: Moved` (están en
`_descargas/eips/moved/`).

## Original, licencia y conversión

| # | Original descargado (bytes · SHA-256) | Licencia | Conversión |
|---|---------------------------------------|----------|------------|
| 1 | 55338 · `3836b050eef0f8c07692840c1a34c05c6337bf7bea28d2ade6c2ed8b97fbe6d5` | IETF Trust Legal Provisions. Corriente IRTF: por TLP §8.c.iii la licencia de §3.a incluye modificar y redistribuir | (B) |
| 3 | 178429 · `735d70c368dfea9aa47454bf3bb78f4a60bd399b313fb53e79024916f1c18fba` | ídem 1 | (B) |
| 4 | 359795 · `a2e6ab02b2117d6f52ac293020857752972b2e23ae005c33f612e40436ff4b6d` | ídem 1 | (B) |
| 5 | 25854 · `7a40eb3835b35fc947eb12a2ed614db079d43b26e50dbc537c31fba16397089c` | IETF Trust Legal Provisions. Corriente IETF: fuera del proceso de estándares, TLP §3.c sólo permite copiar y distribuir «in full and without modification» | ninguna: copia byte a byte, sin marcas de sección |
| 6 | 51057 · `0c8ee48c99befe1a7dd491d2cdde1d9d70ff99ed84d940d9ca14dfe4b9016616` | CC0 (declarado en el documento) | (D) |
| 7 | 7080 · `aa0fb908338cd3c338f2e295c96cccfd37a74c09aac62ae2a691be78b49bd1f7` | CC0 (declarado en el documento) | (D) |
| 8 | 14051 · `c2eb0c9d06c403d73885299b33ae040fba1b71b5d8797ab3f6eac312ac216097` | CC0 (declarado en el documento) | (D) |
| 9 | 75502 · `190e7fd81ddf4beda0a849a8d2ade1fa20b46b4405b6100352aab9633ee9cba8` | CC0 1.0 (`LICENSE` del repositorio en v1.6.1) | (D) |
| 10 | 37861 · `025fd08b5abb2e680670ed4710ea7918e34babaff5d64bd9610be67f305a9173` | ídem 9 | (D) |
| 11 | 4574 · `5c7942ed6d6ec1d06db9d51664939f5f3cb406903d02c525675f7e27c6b4dd13` | ídem 9 | (D) |
| 12 | 2241 · `7ef293324a30b812084bea0a8e6fd72098a38aa8bfe1d459710421eccaedffff` | ídem 9 | (D) |
| 13 | 23111 · `34c206fea354c2948a97fd33c288aaf4b7aacb823e985d0bbd2b73c4e2a023fd` | ídem 9 | (D) |
| 14 | PDF · 1184436 · `62c86eb567f13edb8f71826e985da870b04ef6381634f303cdb16e84d47becd1` | Publicación del NIST (gobierno de EE.UU.); el documento no trae aviso de copyright | (A); el mismo archivo que en `base` |
| 15 | PDF · 378266 · `66821162de1e7130c5fb5eedb22140d8d6d013ec51af4550bb095c2a9481a00e` | «It is not subject to copyright» (dice el propio documento) | (A) |

Lectura de las licencias IETF: hecha sobre las TLP 5.0 (vigentes desde 2015) y 4.0
(2009–2015), bajadas de `trustee.ietf.org` a `_descargas/licencias/`; las dos tienen la
misma §3 y la misma §8.c.iii. Ningún documento IETF bajado trae las leyendas de §6.c que
prohíben modificar. Es una lectura de la licencia, no un dictamen.

Sin marcas de sección, RFC 5869 se trocea en ventanas de 400 tokens con la sección
«(inicio)»: los pasajes se encuentran por contenido pero no dicen de qué sección son.
