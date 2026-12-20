# 2026-12-20 — Temario y portada de la tesina

Queríamos empezar la redacción con un temario que presente el experimento original
del exchange como antecedente y el diseño de un nodo Monero como caso central.
Revisamos la propuesta original, el Formulario 4 y los esqueletos de LaTeX; actualizamos
la estructura y dejamos una portada compilable con Arial. Queda pendiente la
búsqueda bibliográfica del estado del arte.

## Qué se hizo

- Agregamos `tesis/capitulos/00-portada.tex` con los campos del Formulario 4, el título
  de la propuesta original, la carrera y diciembre de 2026. Los directores quedaron
  confirmados; el asesor profesional no consta en la propuesta.
- Reorganizamos los ocho capítulos en `tesis/capitulos/`: introducción, estado del arte,
  experimento original del exchange, diseño experimental, infraestructura y evaluación,
  resultados, análisis y conclusiones. El exchange conserva alcance, entregables y
  limitaciones; Monero pasa a tener diseño, protocolo, infraestructura y resultados
  propios.
- Actualizamos `tesis/main.tex` para XeLaTeX y `fontspec`, e incorporamos la portada.
  La bibliografía queda inactiva hasta que el estado del arte tenga citas.
- Actualizamos `tesis/README.md` con la compilación y el estado de cada capítulo.

## Decisión de portada

- Corrección del tesista: Claudia Pons y Matías Urbieta son directores.
  `DIRECTOR/A` los nombra a ambos; `CODIRECTOR/A` se consigna «No aplica».
- El tesista indicó que `ASESOR/A PROFESIONAL` debe figurar «No aplica» y que
  `MES Y AÑO` quede vacío.

- El tesista pidió que `AUTORES` figure «Mariano Martinelli».

## Verificación

Compiló correctamente con:

```sh
tectonic -o build main.tex
```

El PDF queda en `tesis/build/main.pdf`. No quedaron errores de LaTeX ni de BibTeX;
la fuente Arial se resuelve desde la instalación del sistema.

## Verificación LaTeX y hook automático

- Verifiqué la portada con Tectonic 0.17.0 del sistema, también desde una salida
  limpia: compiló correctamente.
- Agregué `tesis/verificar_latex.sh` y el hook `.opencode/plugins/latex-check.js`.
  El script compila la tesina o un `.tex` independiente y devuelve error si LaTeX falla.
- Probé el script con un documento válido y uno inválido, y ambos hooks con eventos
  simulados. Una edición real de la portada disparó la compilación desde OpenCode.
- Actualicé `AGENTS.md` y `CLAUDE.md` de forma idéntica y el README de la tesina.
- Registré la decisión estructural en ADR-040.

## Ajuste visual de la portada

- Reconstruí la portada con la plantilla de la Facultad: escudos UNLP/Facultad,
  banda roja, título, bloque gris con los campos del Formulario 4 y formas rojo
  y gris en el bloque y el pie.
- Los escudos quedan en `tesis/figs/escudos-unlp.png`; las formas se dibujan con
  TikZ para que el documento siga siendo editable en LaTeX.
- Verifiqué el render de la primera página y la presencia de todos los campos.

- Incorporé también las secciones preimpresas de la plantilla y verifiqué el render final de la portada.

## Pendientes

- El listado de ejemplos de portadas mencionado no llegó adjunto; únicamente llegó el
  Formulario 4.
- Hacer la búsqueda bibliográfica del capítulo 2 y redactar después los capítulos con
  las salvedades de M6: casos `sin_clave`, control cruzado de tokens y costos USD no
  verificados.
