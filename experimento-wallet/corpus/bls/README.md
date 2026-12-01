# Corpus del nivel `bls`

Lo que la herramienta `consultar_corpus` indexa en las celdas `bls-*-con-rag-*`
(`niveles.bls.corpus` de `pipeline/experimento.yaml`). Son los documentos de
`documentos/`; este README y `manifest.md` quedan afuera para que el índice no los lea.

## Criterio

Entra un documento si define un algoritmo, un formato o vectores de prueba de las claves
y firmas de validador de Ethereum que hay que implementar sin bibliotecas, o algo que
esos estándares exigen y la biblioteca estándar de Python no trae.

- **Firmas BLS:** `draft-irtf-cfrg-bls-signature-04`, la revisión que citan las consensus
  specs («IETF BLS signature draft standard v4») y la que fija la spec del nivel
  (`experimento-wallet/spec-bls/`). Los vectores oficiales de Ethereum siguen esa revisión.
- **Curva, pairing y serialización:** `draft-irtf-cfrg-pairing-friendly-curves` (el
  borrador de firmas lo remite para las primitivas de la curva, §1.3): parámetros de
  BLS12-381, el optimal ate pairing (apéndice A), la serialización y deserialización de
  puntos (§5) y sus vectores (apéndices C y D).
- **Hash to curve:** RFC 9380, con `expand_message_xmd`, SSWU, las isogenias, el
  cofactor y la suite `BLS12381G2_XMD:SHA-256_SSWU_RO_`, con sus vectores (apéndice J).
- **HKDF:** RFC 5869, que usan `KeyGen` del borrador y EIP-2333.
- **Derivación, rutas y keystore:** EIP-2333, EIP-2334 y EIP-2335 (repositorio
  `ethereum/ERCs`), con sus casos de prueba.
- **Lo de Ethereum:** de `ethereum/consensus-specs` v1.6.1, la beacon chain de phase 0
  (funciones BLS, dominios, `compute_signing_root`, depósitos), el validador honesto
  (credenciales de retiro y armado del depósito), el contrato de depósito, las
  extensiones BLS de Altair y SSZ con su merkleización.
- **AES-128-CTR de EIP-2335:** FIPS 197 y NIST SP 800-38A (modo CTR y sus vectores).
  SHA-256, HMAC, PBKDF2 (`hashlib.pbkdf2_hmac`), scrypt (`hashlib.scrypt`, que depende
  de OpenSSL) y la normalización NFKD están en la biblioteca estándar. El tesista decidió
  el 2026-11-24 que en este nivel valen `hashlib.scrypt` y `hashlib.pbkdf2_hmac` con un
  hash garantizado, así que la especificación de scrypt (RFC 7914) no hace falta.

## Excluido

- `draft-irtf-cfrg-bls-signature-07` (la vigente en datatracker): retirado el 2026-11-24.
  Difiere de la 04 en lo que un agente implementaría (en la 07, `KeyGen` recibe la sal
  como parámetro y `CoreAggregateVerify` agrupa las claves públicas por mensaje antes del
  pairing); con las dos, el corpus daba dos versiones contradictorias de las mismas
  funciones. Sigue en `_descargas/ietf/`; su fila en `manifest.md` se quitó con una nota.
- Las specs de los forks posteriores a Altair: no se bajaron ni se revisó si cambian la
  firma del depósito, que se define en phase 0.
- `ssz/merkle-proofs.md`: los índices generalizados no hacen falta para firmar un
  depósito.
- Los vectores oficiales (`ethereum/bls12-381-tests`, `consensus-spec-tests`): son el
  holdout de la evaluación y están en `evaluacion/niveles/bls/vectores/`. Los que
  publican los propios estándares (apéndices de RFC 9380 y del borrador de curvas, casos
  de EIP-2333 y EIP-2335) se quedan: son parte del documento. Qué vectores del holdout
  coinciden con alguno publicado acá: `evaluacion/niveles/bls/vectores/coincidencias-con-corpus.md`.

## Armado y prueba

```bash
.venv/bin/python experimento-wallet/corpus/convertir.py              # documentos/ de los dos niveles
.venv/bin/python experimento-wallet/corpus/probar_recuperacion.py bls
```

Fuentes, versiones, hashes, licencias y conversiones: `manifest.md`.
