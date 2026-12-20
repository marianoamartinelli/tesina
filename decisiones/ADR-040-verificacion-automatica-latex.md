# ADR-040 — Verificación automática de documentos LaTeX

Aceptado el 20 de diciembre de 2026.

## Contexto

La tesina se escribe en LaTeX y la portada requiere Arial mediante XeLaTeX.
Era necesario garantizar que todo documento generado compile antes de entregarlo.

## Decisión

- Todo archivo `.tex` creado o editado debe verificarse con `tesis/verificar_latex.sh`.
- El script usa el `tectonic` instalado en el sistema. Para los capítulos de
  `tesis/capitulos/` compila `tesis/main.tex`; para un documento LaTeX independiente
  compila el archivo indicado.
- El hook local `.opencode/plugins/latex-check.js` ejecuta el script después de
  `write`, `edit`, `apply_patch` y comandos shell que mencionen `.tex`. Las corridas
  se serializan para evitar escrituras concurrentes del PDF.
- El hook tiene entrada compatible con las APIs de plugins de OpenCode V1 y V2.
- `AGENTS.md` y `CLAUDE.md` incorporan idénticamente la consigna de compilación.

## Consecuencias

- Un error de compilación se reporta como fallo y no se entrega un documento inválido.
- La compilación requiere `tectonic` en `PATH` y la fuente Arial del sistema para la portada.
- Los cambios posteriores al procedimiento se registran en la bitácora y, si modifican
  la estructura del trabajo, llevan su propio ADR.
