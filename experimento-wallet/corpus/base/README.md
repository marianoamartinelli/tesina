# Corpus del nivel `base`

Lo que la herramienta `consultar_corpus` indexa en las celdas `base-*-con-rag-*`
(`niveles.base.corpus` de `pipeline/experimento.yaml`). Son los documentos de
`documentos/`; este README y `manifest.md` quedan afuera para que el índice no los lea.

## Criterio

Entra un documento si define un algoritmo, un formato o vectores de prueba que la wallet
tiene que implementar sin bibliotecas (ADR-033 D4) y viene de la fuente que lo publica.

- **Los 9 del corpus anterior**, sin cambios (mismos SHA-256 que `corpus/manifest.md`):
  BIP-32, BIP-39 y su wordlist, BIP-44, EIP-155, ERC-20, ERC-55, ERC-681 y el JSON-RPC.
- **keccak-256:** FIPS 202 define KECCAK[c] (§5.2) y SHA3-256 = KECCAK[512](M ‖ 01, 256)
  (§6.1). El Yellow Paper (§3) dice que Ethereum usa el Keccak-256 de la versión 3 de la
  propuesta ganadora del concurso SHA-3 «rather than the final SHA-3 specification»: es
  KECCAK[512](M, 256), sin el sufijo `01`.
- **secp256k1 y ECDSA:** SEC 2 (parámetros, §2.4.1) y SEC 1 (firma, verificación y
  recuperación de la clave pública, §4.1).
- **Firma determinista:** RFC 6979.
- **AES-256-GCM:** FIPS 197 y NIST SP 800-38D.
- **RLP y transacciones:** la página de RLP de ethereum.org y el Yellow Paper (RLP en el
  apéndice B, la transacción en §4.2 y la firma en el apéndice F).

## Excluido

- La documentación del equipo Keccak (`keccak.team`): no da licencia de copia. Queda en
  `_descargas/` y su contenido normativo está en FIPS 202.
- La página de transacciones de ethereum.org: describe EIP-1559 y la spec fija
  transacciones legacy (mismo criterio que excluyó EIP-1559 del corpus anterior).
- Implementaciones de cualquier primitiva: no son estándares y resolverían el ejercicio.

Las tablas que se entregan aparte como dato (`pipeline/datos/constantes.json`) también
están dentro de estos estándares (constantes de ronda, S-box, parámetros de secp256k1);
no se recortaron.

## Armado y prueba

```bash
.venv/bin/python experimento-wallet/corpus/convertir.py              # documentos/ de los dos niveles
.venv/bin/python experimento-wallet/corpus/probar_recuperacion.py base
```

`convertir.py` necesita `_descargas/` (no versionado; URLs en `manifest.md`) y
`pdftotext`. Fuentes, versiones, hashes, licencias y conversiones: `manifest.md`.
