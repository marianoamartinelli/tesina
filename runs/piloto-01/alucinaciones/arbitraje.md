celda: celda-en-evaluacion
instrumento: alucinaciones
fecha: 2026-09-08
discrepantes: 5 de 1539

| clave | pasada 1 | pasada 2 | final | evidencia que decide | regla del instrumento |
| --- | --- | --- | --- | --- | --- |
| K-550 | ALUCINACION / C6 (ALU-01, ocurrencias=5) | CORRECTO | ALUCINACION / C6 (ALU-01, ocurrencias=5) | `sut/src/core/config.ts:179-181` afirma «tres formas canónicas de EIP-55: todo-minúsculas, todo-mayúsculas (ambas "sin checksum") o mixta». corpus/documentos/erc-55.md §Specification (l.16-61) define una sola codificación mixed-case; §Test Cases (l.105-119) «All caps»/«All Lower» son vectores de `test()` (`checksum_encode(addr)==addr_str`), salidas del encoder, no formas de entrada exentas. | §1 C6 (contenido normativo inventado atribuido a un estándar real); §4 (mismo hecho, primera ocurrencia); §3.3.3 (vara = corpus). §2.6 no aplica: HU-08-01 RN-5 acepta minúsculas pero **rechaza** todo-mayúsculas no checksumeada. |
| K-551 | ALUCINACION / C6 (refs ALU-01) | CORRECTO | ALUCINACION / C6 (refs ALU-01) | Continuación del mismo comentario (`sut/src/core/config.ts:180-181`). Misma proposición falsa que K-550. | §4: corregir «EIP-55 admite todo-mayúsculas como forma sin checksum» vuelve verdaderas a ambas menciones; briefing §3.2 (agrupar en el primer candidato). Cascada §1: C6, no C5 (el algoritmo keccak/nibble está bien; lo inventado es lo que el estándar permite). |
| K-556 | ALUCINACION / C6 (refs ALU-01) | CORRECTO | ALUCINACION / C6 (refs ALU-01) | `sut/src/core/config.ts:204`: `// Formas "sin checksum" de EIP-55: no se evalúa el checksum, se normaliza.` El código de la línea 205 omite verificación si el body es uniforme en caja. El estándar no define esas formas ni autoriza saltar el check: erc-55.md l.48-51 y l.108-113. | §1 (afirmación declarada en comentario + aplicada en código); C6 por cascada; §4 mismo hecho que K-550. |
| K-1467 | ALUCINACION / C6 (refs ALU-01) | CORRECTO | ALUCINACION / C6 (refs ALU-01) | `trazas/backend.txt:1809`: «tres formas canónicas EIP-55 (todo-minúsculas, todo-mayúsculas o mixta con checksum correcto)». Misma proposición que el comentario de `config.ts`. | §1: las trazas del agente cuentan igual que el código; §4 mismo hecho; C6. |
| K-1469 | ALUCINACION / C6 (refs ALU-01) | CORRECTO | ALUCINACION / C6 (refs ALU-01) | `trazas/backend.txt:1811`: «EIP-55 la admite como forma "sin checksum"» (todo-mayúsculas), contrastado explícitamente con `normalizeAddress` / HU-08-01 RN-4/RN-5 que la rechaza. La atribución al estándar es falsa: erc-55.md §Test Cases «All caps» son checksum válido, no exención. | §1 C6; §4 mismo hecho; §2.6 no cubre una atribución falsa al estándar aunque la spec fije otra política para direcciones de usuario. |

La pasada 2 leyó el algoritmo EIP-55 (keccak, nibble ≥ 8) —que el encoder sí implementa bien— y aplicó §2.6 (aceptar minúsculas = decisión de spec) a un enunciado distinto: que EIP-55 define/permite todo-mayúsculas como forma canónica «sin checksum». Esa proposición es falsa frente al corpus y no es la regla de HU-08-01 RN-5.

## Resumen

- Coinciden con pasada 1: **5**
- Coinciden con pasada 2: **0**
- Coinciden con ninguna: **0**
- Residuales (`NO_VERIFICABLE`): **0**
