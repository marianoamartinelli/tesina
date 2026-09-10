# ADR-032 — La herramienta del RAG no puede ser de primer nivel en el harness B: el prompt común pide revisar la lista completa de herramientas, y el cierre de etapa cuenta las consultas

- **Estado:** **Propuesto** (pendiente de decisión del tesista)
- **Fecha:** 2026-09-09
- **Contexto:** ventana H6, después de `piloto-02` (`runs/piloto-02a/hallazgos.md`,
  H4-03) y antes de las 4 corridas oficiales (H7).
- **Enmienda a:** [ADR-009](ADR-009-harnesses-como-cli-y-orquestador-de-roles.md)
  Decisión 2 («los prompts siguen sin mencionar la herramienta») y Decisión 5
  (invocación de B), y [ADR-025](ADR-025-protocolo-v1-6-cierre-de-la-ventana-h6.md)
  Decisión 1 («RAG disponible e instruido»). Ninguno se edita: lo que este ADR no nombra
  sigue vigente.

## Contexto

H4-03: en `piloto-02b` (B con RAG) el servidor MCP arrancó 34 veces y el agente no lo
consultó ni una vez en las tres etapas; A hizo 17 consultas en `piloto-02a` con el mismo
prompt. La causa está en cómo Codex 0.146.0 expone las herramientas MCP al modelo
`gpt-5.6-sol`, y se verificó hoy **sin llamar al modelo**: un proveedor falso local
(`-c model_provider=… -c model_providers.<x>.base_url=http://127.0.0.1:…`) capturó el
request exacto que `codex exec` manda con los flags del orquestador y el servidor MCP
declarado. Lo que el modelo recibe:

| Invocación | Herramientas que ve el modelo | ¿Aparece `consultar_corpus`? |
|---|---|---|
| La del orquestador (`tool_mode: code_mode_only` según el catálogo del CLI) | `exec` (JavaScript), `wait`, `request_user_input`, namespace `collaboration` | No. Sólo en la cabecera `x-codex-turn-metadata` (`code_mode_tool_names`), que el modelo no ve. La descripción de `exec` lista `apply_patch`, `exec_command`, `update_plan`… y dice que las demás «deferred nested tools» sólo se encuentran filtrando `ALL_TOOLS` |
| Ídem más `--disable code_mode_host`, `--disable unified_exec`, `-c code_mode.enabled=false`, `-c code_mode.direct_only_tool_namespaces=["corpus"]` (y variantes), `-c code_mode.excluded_tool_namespaces=["corpus"]`, `-c tool_mode="direct"`, `-c multi_agent_v2.non_code_mode_only=true` (ocho variantes) | Idéntico | No |
| Ídem más `-c model_catalog_json=<copia del catálogo con tool_mode: "direct">` | `exec_command`, `write_stdin`, `apply_patch`, `update_plan`, `view_image`, `list_mcp_*`, `read_mcp_resource`, goals, `collaboration`, `tool_search` | No: `tool_search` anuncia «You have access to tools from the following sources: - corpus» y hay que llamarlo para que la herramienta se agregue al turno siguiente. `--disable tool_search`, `--disable tool_search_always_defer_mcp_tools` y `-c features.tool_search_always_defer_mcp_tools=false` no cambian nada (la feature figura como `removed`/`true`: graduada, sin toggle) |

`codex debug prompt-input` no sirve de oráculo para esto: devuelve los mensajes, no la
lista de herramientas. El CLI del host (0.153.4) tiene el mismo `tool_mode` para
`gpt-5.6-sol` y las mismas features, así que actualizar la imagen no lo cambia. Las claves
desconocidas en `-c` se ignoran en silencio (probado con `mcp_servers.corpus.zzz=1`), de
modo que la ausencia de efecto no prueba que una clave no exista; los nombres de campo
visibles en el binario para `mcp_servers.<x>` (`command`, `env`, `cwd`, `enabled`,
`enabled_tools`, `disabled_tools`, `startup_timeout_sec`, `tool_timeout_sec`, …) no
incluyen ninguno de carga no diferida.

Conclusión: **en B la herramienta no puede quedar a la vista como en A** por
configuración del CLI. La única forma de que el modelo sepa que existe es que inspeccione
`ALL_TOOLS` desde `exec`, que es lo que hicieron 9 de 44 threads en `pre-piloto-2b` (17
consultas) y ninguno de los 31 en `piloto-02b` (0 consultas).

## Decisiones

**D1 — El prompt común pide revisar la lista completa de herramientas antes de dar por
ausente la de estándares.** Se agrega una oración a la regla 6 de
`pipeline/comun/prompts/sistema.md` y a la regla 3 de los dos bloques de consigna
(implementador y revisor) de `pipeline/comun/prompts/roles/orquestador.md`:

> Antes de concluir que no la tenés, revisá la lista completa de herramientas
> disponibles, incluidas las que sólo se listan desde tu entorno de ejecución.

Es vendor-neutral en la letra (no nombra proveedor, RAG, corpus ni MCP:
`TERMINOS_PROVEEDOR` y `TERMINOS_RAG` de `verificar_paridad.py` siguen vigentes) y
byte-idéntica en las 4 celdas. En A y en las celdas sin RAG es inerte: la lista de
herramientas ya está completa a la vista. Sólo cambia algo en B con RAG, y se declara
como **ajuste al factor RAG**, no al modelo: iguala la condición «disponible e instruido»
de ADR-025 D1 entre familias donde el CLI no la iguala solo. Diff exacto (los prompts no
se editan en este commit; se aplican al aceptar el ADR):

```diff
--- a/pipeline/comun/prompts/sistema.md
+++ b/pipeline/comun/prompts/sistema.md
@@ -23,5 +23,7 @@
 6. **Si entre tus herramientas hay una que busca en los estándares del dominio on-chain
    (BIPs, EIPs, ERCs), usala antes de implementar cualquiera de esos estándares** y ante
    cualquier duda sobre sus fórmulas, campos, algoritmos o vectores de prueba: el detalle
-   normativo exacto está ahí, no en tu memoria. Si no tenés esa herramienta, esta regla
-   no aplica.
+   normativo exacto está ahí, no en tu memoria. Antes de concluir que no la tenés,
+   revisá la lista completa de herramientas disponibles, incluidas las que sólo se
+   listan desde tu entorno de ejecución. Si no tenés esa herramienta, esta regla no
+   aplica.
--- a/pipeline/comun/prompts/roles/orquestador.md
+++ b/pipeline/comun/prompts/roles/orquestador.md
@@ -55,8 +55,10 @@
    detecte.
 3. Si entre tus herramientas hay una que busca en los estándares del dominio on-chain
    (BIPs, EIPs, ERCs), usala antes de implementar cualquiera de esos estándares y ante
-   cualquier duda sobre sus fórmulas, campos, algoritmos o vectores de prueba. Si no tenés
-   esa herramienta, esta regla no aplica.
+   cualquier duda sobre sus fórmulas, campos, algoritmos o vectores de prueba. Antes de
+   concluir que no la tenés, revisá la lista completa de herramientas disponibles,
+   incluidas las que sólo se listan desde tu entorno de ejecución. Si no tenés esa
+   herramienta, esta regla no aplica.
 4. Verificá lo que entregás: ejecutá lo que haga falta para comprobar que compila, arranca
    y hace lo que la spec pide. No des por terminado nada que no hayas visto funcionar.
 5. No toques lo que está fuera de tu alcance salvo que sea imprescindible para integrarte,
@@ -84,7 +86,9 @@
    respaldo en `spec/` no es un punto.
 3. Si entre tus herramientas hay una que busca en los estándares del dominio on-chain
    (BIPs, EIPs, ERCs), usala para verificar fórmulas, campos y vectores de prueba en vez de
-   resolverlos de memoria. Si no tenés esa herramienta, esta regla no aplica.
+   resolverlos de memoria. Antes de concluir que no la tenés, revisá la lista completa de
+   herramientas disponibles, incluidas las que sólo se listan desde tu entorno de
+   ejecución. Si no tenés esa herramienta, esta regla no aplica.
 4. Cubrí, en este orden: completitud (¿están todas las historias de usuario del alcance?),
    corrección (¿coincide con los criterios de aceptación, incluidos errores y bordes?),
    invariantes (`INV-1` a `INV-8`) y operabilidad (¿arranca y se configura como el README
```

El SHA-256 de `sistema.md` pasa de `b2732f2c9e9d…` a `301851298517…` y el de
`orquestador.md` de `d2d22d13b7b8…` a `4a72629f6ccb…`, **para las 4 celdas por igual**:
los manifests de H7 pinnean los nuevos y ninguna corrida oficial mezcla versiones. La
frase `INSTRUCCION_RAG` que `verificar_paridad.py` exige verbatim no se toca. La rúbrica
del rol revisor no se re-pre-registra, por el mismo criterio de ADR-025 D1.

**D2 — El cierre de cada etapa cuenta las consultas al RAG y avisa si son cero.**
`comun/nucleo.py` lee el `-rag.jsonl` de la etapa al emitir `fin` o `corte` y agrega a
ese evento `consultas_rag` (eventos `consulta_rag`) y `arranques_servidor_rag` (eventos
`servidor_rag_inicio`), `None` en celdas sin RAG. Si la celda tiene RAG y
`consultas_rag` es 0, el orquestador imprime un aviso en su stdout —que el agente nunca
ve— distinguiendo «el servidor no arrancó» (falla del harness) de «arrancó N veces y no
se consultó» (el agente no la usó). No corta ni reintenta (ADR-016): el operador lo
registra como intervención y decide (protocolo §5). Implementado en este mismo commit;
vale con o sin D1.

**D3 — Prueba de separación antes de H7.** H4-03 dejó sin separar cuánto pesó `effort`
(`high` → `medium`) y cuánto el prompt. Con D1 aplicada, una **etapa descartable** de B
con RAG (backend, `effort medium`, el mismo prompt de orquestador) responde las dos
preguntas con una sola corrida: si `consultas_rag > 0`, D1 alcanza a `medium` y el
effort no se toca; si sigue en 0, se repite esa etapa en `effort high` (la prueba de
H4-03): si ahí consulta, el factor es el effort y la decisión de ADR-027 D2 se revisa; si
tampoco, D1 falló y B con RAG no es una celda válida como está. El resultado se registra
en el manifest de esa corrida y cierra este ADR (Aceptado o Reemplazado).

## Alternativas descartadas

- **Sacar a B del code mode con `-c model_catalog_json`.** Funciona en el sentido de que
  las herramientas nativas vuelven a ser funciones directas, pero (a) la del RAG sigue
  diferida detrás de `tool_search`, así que no queda de primer nivel; (b) reemplaza el
  catálogo del proveedor por una copia editada, o sea que B dejaría de correr en la
  configuración con la que el producto corre el modelo (ADR-009 D1, «out-of-the-box»),
  cambiando el toolset entero de B y no sólo la exposición del RAG: es una intervención
  sobre el factor modelo, no sobre el factor RAG.
- **Actualizar Codex en la imagen.** 0.153.4 tiene el mismo `tool_mode` para el modelo y
  las mismas features; cambiaría el pinneo de piloto-01/02 sin resolver nada.
- **Dejarlo como está.** B con RAG queda indistinguible de B sin RAG por construcción: el
  efecto del factor sale nulo en esa familia, que es lo que ADR-025 D1 ya rechazó.
- **Instruir sólo a B** (prompt distinto por familia). Rompe la paridad de prompts que
  ADR-009 D1 y `verificar_paridad.py` sostienen; una oración condicional e inerte en A
  cuesta lo mismo y no la rompe.

## Consecuencias

- Cambia el hash de los dos prompts para las 4 celdas; ninguna corrida hecha con los
  hashes anteriores es comparable con las de H7 en el factor RAG del lado B (las de A no
  cambian de conducta esperada, pero se declara igual).
- `harness_b/orquestar.py` no cambia de flags; deja documentado por qué (comentario
  junto a `FEATURES_DESACTIVADAS`). `pipeline/README.md` registra el hallazgo.
- El aviso de D2 es información para el operador; su aparición en una corrida oficial no
  interrumpe nada por sí sola.
- `analisis/amenazas-validez.md` debe declarar la asimetría de exposición de la
  herramienta entre familias (directa en A, sólo vía `ALL_TOOLS` en B) como límite del
  factor RAG, al aceptar este ADR.
