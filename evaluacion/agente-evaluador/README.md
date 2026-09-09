# Agente evaluador white-box

Framework de evaluación de los **56 ATs no automatizables** black-box de las épicas
01–09 ([ADR-007](../../decisiones/ADR-007-agente-evaluador-white-box.md); la partición
465/56 la fija [ADR-011](../../decisiones/ADR-011-particion-automatizable-white-box.md)).
El agente es un **instrumento** que desde
[ADR-026](../../decisiones/ADR-026-evaluacion-gestionada-por-agentes.md) ejecuta un tercer
proveedor (Grok Build); el tesista opera y no emite veredictos. Desde
[ADR-028](../../decisiones/ADR-028-evaluador-una-sola-pasada-por-instrumento.md) corre
una sola pasada por celda y su salida es el veredicto final.

## Archivos

| Archivo | Qué es |
|---------|--------|
| `briefing.md` | Instrucciones **congeladas**; se pasan verbatim en las 4 celdas y en cada pasada. Sin prompts ad hoc. |
| `rubrica-white-box.md` | Checklist operativo: familia, propiedad, pasos, evidencia mínima y criterio cerrado, AT por AT, en orden ascendente de at_id. |
| `plantilla-resultados.yaml` | Formato de salida obligatorio: metadatos + 56 items. |
| `validar-resultados.py` | Validación mecánica de la salida (`--final`) antes de darla por veredicto final. |

## Ejecución

- **Modelo de registro:** Grok Build `grok-4.6`, `effort medium` (`--runtime grok`,
  default; ADR-026, ADR-027). `claude-opus-5` (ADR-010 D3) queda como `--runtime claude`
  para reproducir la pre-piloto; el espejo `gpt-5.6-sol` se retiró (ADR-026 D4).
- **Runtime:** `grok -p` headless (`evaluacion/runtime_evaluador.py`; hasta ADR-026,
  `claude -p`), con lectura de archivos y bash — las únicas herramientas que la
  evaluación white-box necesita. Los flags concretos los fija **`correr.py`**, escrito en
  la pre-piloto (ADR-018), que cierra el `PENDIENTE-ARRANQUE` que este README tenía:

  ```bash
  .venv/bin/python evaluacion/agente-evaluador/correr.py \
      --sut <repo-congelado> --salida runs/<id>/no-automatizables [--dry-run]
  ```

  Sin `--pasada` la pasada es única y su salida queda como `veredicto-final.yaml`
  (ADR-028); `--pasada 1|2` sólo reproduce pre-piloto-2, piloto-01 y piloto-02.

  Lo que decide, y por qué está acá y no en el briefing (que es texto congelado):

  - **Aislamiento de insumos por mecanismo:** arma un directorio de trabajo bajo `/tmp`
    con **sólo** lo que el briefing §2 permite —briefing, rúbrica, plantilla, `spec/`,
    `corpus/` y la copia del SUT sin `.git`— y corre el CLI ahí. El agente no ve el árbol
    de la tesina, así que la prohibición de mirar `suite-at/`, `runs/`, `journal/` y
    `analisis/` no depende de que la respete: es el criterio de ADR-015 aplicado al
    evaluador.
  - **Aislamiento de la config del host:** `--setting-sources ""` y `--strict-mcp-config`,
    como en la generación (ADR-009 D5). El evaluador **no** usa el servidor MCP del RAG:
    el briefing lo manda leer el corpus como archivos y citar documento y sección.
  - **Sin recuperación web:** `--disallowed-tools WebSearch,WebFetch`. Acá el motivo es
    más fuerte que en la generación — la regla de oro del briefing obliga a que toda
    referencia normativa salga del corpus congelado.
  - **Registro:** JSONL con el mismo formato que el pipeline (`comun/nucleo.py`), con los
    SHA-256 del briefing y de la rúbrica en el evento inicial.
  - **No corre en contenedor**, a diferencia de la generación: necesita hablar con el SUT
    y el nodo on-chain que corren en el host, y no hay paridad entre celdas que preservar
    (es el mismo instrumento, corrido igual las 8 veces).
  - `--effort`: con `--runtime grok` (el de registro) lo fija `runtime_evaluador.EFFORT`,
    `medium` desde ADR-027; el `xhigh` de este archivo sólo aplica a `--runtime claude`.
- **Sesión fresca por celda**, sin memoria de las anteriores y sin `resume`; una sola
  pasada por celda (ADR-028; hasta `piloto-02`, dos independientes, ADR-007 §3 punto 3).
- **Insumos permitidos y prohibidos:** los enumera el briefing §2 (spec `spec-v1.1`, que desde ADR-024 se lee `spec-v1.2`;
  corpus congelado de H3, copia de evaluación sin `.git`, entorno levantado; prohibidos
  los resultados de la suite black-box, otras celdas y la otra pasada).

## Salida

La salida se archiva como `runs/<id>/no-automatizables/veredicto-final.yaml` y se valida
antes de darla por final; si no cumple el contrato, la pasada se repite entera:

```bash
.venv/bin/python evaluacion/agente-evaluador/validar-resultados.py \
    --final runs/<id>/no-automatizables/veredicto-final.yaml
```

Estos veredictos
alimentan **sólo** la fila `no_automatizado` del dataset de H8: nunca se suman a los
`pasa`/`falla` de `evaluacion/suite-at/resultados-at.csv` ni entran en la métrica
principal `pasa / (pasa + falla)`.
