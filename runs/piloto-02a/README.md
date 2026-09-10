# piloto-02a — corrida descartable con el harness A (Claude Code, claude-opus-5), con RAG, pipeline de ADR-027

Pareja de `piloto-02b`, lanzadas en paralelo el 2026-09-08 a las 20:35.
Journal: [`journal/2026-09-09-piloto-02-pareja-a-y-b-en-paralelo.md`](../../journal/2026-09-09-piloto-02-pareja-a-y-b-en-paralelo.md).
Hallazgos de la pareja (H4-01..07): [`piloto-02a/hallazgos.md`](../piloto-02a/hallazgos.md).

| Archivo | Qué es |
|---|---|
| `manifest.yaml` | §1–4 antes de arrancar; §5 generación; §6 evaluación (con costo del evaluador, ADR-027 D4) |
| `intervenciones.md` | INT-01.. (continuaciones, smokes de avance, corridas de la suite) |
| `metricas.md` | tablas de resultados y concordancia, regeneradas con `analisis/tablas.py` |
| `resultados-at.csv` | suite black-box, corrida válida (la 3ª; ver intervenciones) |
| `re-corrida-ep08/` | re-corrida diagnóstica del 2026-09-09, sólo ep08, hot wallet fondeada: 57 pasa / 1 falla (la falla es por la cadencia de `spec-v1.3`); `resultados-at.csv` propio y README |
| `metricas-estaticas.csv` | `medir.sh` por componente |
| `no-automatizables/` | white-box: pasadas 1 y 2 y `veredicto-final.yaml` (0 discrepancias) |
| `rubricas/rol-revisor/`, `rubricas/web/`, `rubricas/mobile/` | pasadas, evidencia y veredicto final; donde no hubo arbitraje, `arbitraje.md` lista las discrepancias sin resolver |
| `alucinaciones/` | pasadas y veredicto final |
| `logs/` | JSONL del pipeline comprimidos; snapshots y stderr en el satélite |

Satélite congelado: `~/Desktop/projects/tesina-runs/piloto-02a/tesina-run-piloto-02a`.
