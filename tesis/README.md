# Tesis — documento final (LaTeX)

Un archivo por capítulo en `capitulos/`; bibliografía en `bibliografia.bib` (BibTeX).
Ver ADR-002. Si la Facultad exige plantilla propia, se adapta el preámbulo de
`main.tex` manteniendo la separación por capítulos.

## Compilar

El documento usa XeLaTeX porque la portada requiere Arial (`fontspec`):

```sh
tectonic -o build main.tex
```

Alternativa con TeX Live: `latexmk -pdfxe -output-directory=build main.tex`.

## Verificación automática

```sh
tesis/verificar_latex.sh [archivo.tex]
```

El hook local `.opencode/plugins/latex-check.js` ejecuta este script después de
`write`, `edit`, `apply_patch` y comandos shell que mencionen `.tex`. Los capítulos
de `tesis/capitulos/` se compilan mediante `main.tex`; un `.tex` independiente se
compila por sí mismo. Las corridas se serializan.

La portada combina los escudos de `figs/escudos-unlp.png` con formas vectoriales
TikZ y reproduce las secciones preimpresas de la plantilla; no utiliza una imagen
plana del documento de referencia.

## Estado de capítulos

| Cap. | Archivo | Contenido | Estado |
|------|---------|-----------|--------|
| Portada | `capitulos/00-portada.tex` | Formulario 4; directores confirmados; asesor no aplica; mes y año vacío | borrador |
| 1 | `capitulos/01-introduccion.tex` | Motivación, preguntas, alcance y estructura | esqueleto |
| 2 | `capitulos/02-estado-del-arte.tex` | Agentes, RAG, esfuerzo y protocolos blockchain | esqueleto; requiere búsqueda bibliográfica |
| 3 | `capitulos/03-caso-de-estudio.tex` | Experimento original del exchange: alcance, entregables y limitaciones | esqueleto |
| 4 | `capitulos/04-diseno-experimental.tex` | Diseño del nodo Monero, celdas, protocolo y validez | esqueleto |
| 5 | `capitulos/05-infraestructura.tex` | Corpus, harness, red de referencia y evaluación | esqueleto |
| 6 | `capitulos/06-resultados.tex` | Antecedentes del exchange y resultados de Monero | esqueleto |
| 7 | `capitulos/07-analisis-y-discusion.tex` | Análisis comparativo y limitaciones | esqueleto |
| 8 | `capitulos/08-conclusiones.tex` | Conclusiones y trabajo futuro | esqueleto |

La portada conserva el título de la propuesta original. Claudia Pons y Matías
Urbieta figuran como directores; el asesor profesional no aplica y MES Y AÑO queda vacío.
