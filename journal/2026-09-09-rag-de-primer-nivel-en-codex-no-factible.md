# 2026-09-09 — El RAG no puede ser herramienta de primer nivel en B: ADR-032 propuesto

**Contexto.** H6, después de `piloto-02`. Sesión con Claude Code sobre el hallazgo H4-03
(`runs/piloto-02a/hallazgos.md`): B con RAG hizo 0 consultas porque Codex expone la
herramienta MCP sólo dentro de `exec` y diferida. Pedido: ver si un flag de Codex la vuelve
de primer nivel como en A; si no, proponer la corrección por prompt; en cualquier caso,
medir las consultas al cierre de cada etapa.

## Qué se hizo

- **Oráculo sin modelo.** `codex debug prompt-input` devuelve mensajes, no herramientas.
  Se armó un proveedor falso (`-c model_provider=falso -c model_providers.falso.base_url=
  http://127.0.0.1:8765/v1`, servidor HTTP local en el propio contenedor) que captura el
  request que `codex exec` envía con los flags exactos del orquestador y el servidor MCP
  declarado, y responde un mensaje vacío. Cero tokens, cero costo; ninguna llamada real al
  modelo en toda la sesión.
- **Resultado.** Con `gpt-5.6-sol` (`tool_mode: code_mode_only` en el catálogo) el modelo
  recibe `exec`, `wait`, `request_user_input` y `collaboration`; `consultar_corpus` no
  aparece en nada que el modelo vea (sólo en la cabecera `x-codex-turn-metadata`). Ocho
  variantes de flags/`-c` no cambian eso. `-c model_catalog_json` con `tool_mode: "direct"`
  saca a B del code mode pero deja la MCP diferida detrás de `tool_search`
  (`tool_search_always_defer_mcp_tools` está graduada, sin toggle; igual en 0.153.4).
  Claves desconocidas en `-c` se ignoran en silencio.
- **ADR-032 (Propuesto)**: D1 oración común en la regla 6 de `sistema.md` y las reglas 3
  de `orquestador.md` (diff exacto y hashes antes/después en el ADR; los prompts no se
  tocaron); D2 conteo de consultas al cierre; D3 etapa descartable que separa prompt de
  effort. Fila en `decisiones/README.md`.
- **Medición implementada** (`comun/nucleo.py`): `uso_rag` lee el `-rag.jsonl` y los
  eventos `fin` y `corte` llevan `consultas_rag` y `arranques_servidor_rag` (`None` sin
  RAG); `aviso_rag_sin_uso` imprime al operador si una celda con RAG cierra con 0, sin
  cortar. Tests nuevos en `comun/test_nucleo.py` (14 en total con los del índice).
- `harness_b/orquestar.py`: sin cambio de flags; comentario con la evidencia.
  `pipeline/README.md` y H4-03 al día.

## Pendientes

- Decisión del tesista sobre ADR-032; al aceptar, aplicar el diff a los dos prompts,
  correr `verificar_paridad.py` y la etapa descartable de D3 antes de H7.
- `analisis/amenazas-validez.md`: declarar la asimetría de exposición (directa en A,
  vía `ALL_TOOLS` en B) al aceptar el ADR.

## Observaciones para el meta-análisis

- La documentación del CLI (`--help`, `features list`) no alcanza para saber qué ve el
  modelo; el request capturado es la única fuente primaria. Conviene guardar ese oráculo
  (`pipeline/`, no en el repo todavía) para futuras versiones del CLI.
- La asimetría no es de configuración sino de diseño del producto: en Codex las MCP son
  ciudadanos de segunda dentro de un runtime JS. Es un dato para el capítulo de
  discusión sobre «producto contra producto» (ADR-009 D1).
