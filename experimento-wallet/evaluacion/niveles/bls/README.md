# Nivel `bls`

Claves y firmas de validador sobre BLS12-381. Los vectores oficiales que van a sostener
la suite están en [`vectores/`](vectores/manifest.md) (holdout: no van a ningún corpus).
La spec está en [`../../../spec-bls/`](../../../spec-bls/README.md), con el contrato de
la API (`contrato.yaml`) y la tabla AT-id → categoría de vectores (`trazabilidad.md`).
Todavía no tiene suite: `evaluar.sh` sobre una corrida `bls-…` corre el paso 0 (consumo,
dependencias, integridad) y termina avisando que falta la suite.

Para enchufarla, este directorio necesita lo mismo que `../base/`:

- `alcance.yaml` con `nivel: bls`, `suite:` (ruta de la suite, relativa a la raíz de la
  tesina), `hus_evaluadas` y `hus_implementadas_sin_evaluar`;
- los archivos que genera `seleccionar.py --nivel bls`: `nodeids.txt`, `deselect.txt`,
  `ats-evaluados.txt` y `ats-white-box.txt`.

La suite tiene que aceptar la misma invocación que `evaluacion/suite-at/correr-suite.sh`
(`<contenedor-sut> <dir-salida> [args de pytest]`, `resultados-at.csv` con `at_id` y
`resultado`), o `evaluar.sh` necesita un paso propio para este nivel.
