# ADR-028 — Una sola pasada del evaluador por instrumento y por celda: sin segunda pasada ni arbitraje

- **Estado:** **Aceptado** (decidido por el tesista el 2026-09-09)
- **Fecha:** 2026-09-09
- **Contexto:** ventana H6, con `piloto-02a` y `piloto-02b` corridas y evaluadas
  (`runs/piloto-02a/`, `runs/piloto-02b/`), antes de las 4 corridas oficiales (H7).
- **Enmienda a:** [ADR-026](ADR-026-evaluacion-gestionada-por-agentes.md) Decisión 2
  (dos pasadas independientes más arbitraje por agente; concordancia como métrica de
  validez) y Decisión 4 (la doble pasada como mitigación conservada de ADR-007 §3);
  [ADR-027](ADR-027-revisor-como-subagente-effort-medium-y-evaluacion-por-sesiones.md)
  Decisión 3 (el arbitraje como contrato que las sesiones por sección conservan) y
  Decisión 4 (gasto sumado «por pasada»). Ninguno se edita: lo que este ADR no nombra
  sigue vigente. Los briefings y rúbricas congelados tampoco se editan (ver
  Consecuencias).

## Contexto

Lo que costó la evaluación de `piloto-02`, primera con el evaluador de ADR-027 (`effort
medium`, rúbricas por sección), según los manifests §6 (`costo_usd` nativo del CLI de
Grok Build; entre paréntesis, `costo_lista_usd` a precio de lista de la API):

| Celda | Evaluador, total | Segunda pasada + arbitrajes | Rúbrica web, por pasada | Rúbrica mobile, por pasada |
|---|---|---|---|---|
| A (`piloto-02a`) | USD 38,54 (226,73) | 18,26 (107,42): 47 % | 8,49 y 8,13 | 8,03 y 7,78 |
| B (`piloto-02b`) | USD 31,50 (185,30) | 15,69 (92,32): 50 % | 7,47 y 8,32 | 6,82 y 5,43 |

- Las rúbricas web y mobile son el grueso: cada pasada dura entre 114 y 179 min de
  pared en 6 o 7 sesiones y cuesta entre USD 5,43 y 8,49 nativos (31,96 a 49,95 a
  lista). White-box, rol revisor y alucinaciones suman juntos entre USD 1,45 y 3,76 por
  pasada.
- Los arbitrajes que corrieron fueron cortos: rol revisor 9,9 min / USD 0,30 (A) y
  7,0 min / 0,20 (B); rúbrica web de B 5,8 min / 0,29. Lo caro del esquema es la
  segunda pasada, no el arbitraje: con dos pasadas el evaluador costó 1,9 (A) y 2,0 (B)
  veces lo que cuesta una.
- El esquema ya no se cumplió en la práctica. En `piloto-02` el tesista decidió, por
  consumo, no correr 3 de los 10 arbitrajes (web y mobile de A, mobile de B): esos
  veredictos finales son la pasada 1 con las discrepancias listadas sin resolver. En
  `piloto-01` la pasada 2 de las rúbricas nunca corrió: el pool de Grok Build se agotó a
  los 50 min de evaluación (H3-06) y la evaluación se descartó. Bajo suscripción la
  restricción operativa es ese pool, que el proveedor no publica; los USD son la medida.
- Decisión literal del tesista: «no podemos costear 2 corridas + desempate».

Concordancia entre pasadas medida en `piloto-02` (`runs/piloto-02{a,b}/metricas.md`; el
white-box no tiene `arbitraje.md` y se midió comparando `pasada-1.yaml` con
`pasada-2.yaml`, veredicto y causa por AT):

| Instrumento | A | B |
|---|---|---|
| White-box (56 ATs) | 0 discrepancias | 0 |
| Rol revisor (36 criterios + censo) | 24 de 118 | 9 de 68 |
| Alucinaciones | 0 de 1 515 | 0 de 246 |
| Rúbrica web (79 filas) | 2 de 79 | 1 de 79 |
| Rúbrica mobile (94 filas) | 5 de 94 | 2 de 94 |

Donde el arbitraje corrió, decidió así: rol revisor de A, 16 de 24 a favor de la pasada 1
y 8 de la pasada 2; rol revisor de B, las 9 a favor de la pasada 2; rúbrica web de B, 1 de
1 a favor de la pasada 1. Es decir: en white-box y alucinaciones una pasada sola no cambia
nada; en las rúbricas de clientes deja entre 1 y 5 filas por celda (1–5 %) con un
veredicto que otra sesión contradice; el rol revisor es el instrumento menos estable, con
entre 8 y 16 de 118 items (A) y entre 0 y 9 de 68 (B) que el árbitro habría cambiado,
según cuál de las dos pasadas hubiera sido la única.

## Decisión 1 — Una pasada por instrumento y por celda

Cada uno de los cinco instrumentos con juicio (white-box, rol revisor, alucinaciones,
rúbrica web, rúbrica mobile) se ejecuta **una sola vez** por celda. La salida de esa
sesión —o de sus sesiones por sección, ADR-027 D3— **es el veredicto final**: el runner
la archiva directamente como `runs/<id>/no-automatizables/veredicto-final.yaml` o
`runs/<id>/<instrumento>/veredicto-final/`. No hay pasada 2 ni sesión de arbitraje.
Reemplaza a ADR-026 D2 puntos 1 a 3.

## Decisión 2 — Lo que se conserva

Sesión fresca por celda e instrumento; briefing verbatim pre-registrado, por hash en el
evento `inicio`; directorio de trabajo aislado con sólo los insumos permitidos; evidencia
obligatoria por fila; validación mecánica del white-box con
`agente-evaluador/validar-resultados.py --final` antes de darlo por final. Una salida
incompleta o inválida es una pasada fallida: se repite entera y nunca se completa a mano
(regla de H2-07). `effort medium`, rúbricas por sección y gasto contabilizado siguen como
en ADR-027. Misma regla, mismo runner y mismos briefings para las 4 celdas.

## Decisión 3 — La concordancia entre pasadas deja de medirse por celda

ADR-026 D2 punto 4 (tasa de concordancia y conteo de arbitrajes como métrica de validez
del instrumento) queda sin efecto para las corridas oficiales. La única estimación de la
estabilidad del juez con la configuración de H7 (mismo modelo, effort, briefings y runner)
es la tabla de `piloto-02` de arriba, dos celdas y cinco instrumentos, y así se cita en el
cap. 4. `pre-piloto-2` y `piloto-01` corrieron el evaluador en `xhigh` y no son
comparables.

## Decisión 4 — Registro

Por instrumento y celda: un JSONL `veredicto-final.jsonl` (rúbricas por sección: uno
`veredicto-final-<sección>.jsonl` por sesión más el resumen), las sesiones del CLI al
lado, y en el manifest §6 una sola entrada `pasada_unica` con sesiones, minutos, tokens y
los dos costos. `analisis/tablas.py` escribe «una pasada (ADR-028)» donde escribía las
discrepancias. Las corridas anteriores no se tocan: `--pasada 1|2` y `--arbitraje` siguen
en los runners sólo para reproducir pre-piloto-2, piloto-01 y piloto-02.

## Consecuencias

- `evaluacion/protocolo.md` pasa a **v1.9**: §3 pasos 6.3 y 6.4, §9 (instrumentos
  ejecutados por agente) y §10 (qué se registra).
- `agente-evaluador/correr.py` y `agente-instrumentos/correr.py` corren la pasada única
  por defecto (sin `--pasada`); `briefing-arbitraje.md` queda en el árbol, sin uso en
  H7. `analisis/tablas.py` lee las dos formas de archivo. `rubricas/README.md`,
  `agente-evaluador/README.md`, `evaluacion/README.md`, la plantilla de manifest §6 y
  `analisis/amenazas-validez.md` lo reflejan.
- **Los briefings y las rúbricas no se editan** (misma práctica que ADR-026 y ADR-027:
  el instrumento pre-registrado se identifica por hash). Siguen diciendo que el
  veredicto de registro «sale del arbitraje entre las dos pasadas»
  (`briefing-rubrica-web.md`, `-mobile.md`, `-rol-revisor.md`, `-alucinaciones.md`,
  `agente-evaluador/briefing.md`, `plantilla-resultados.yaml`, `alucinaciones.md` §5,
  `epica-10-web.md`, `epica-11-mobile.md`, `rol-revisor.md`). Esa frase describe qué
  hace el operador con la salida, no un criterio de veredicto, y este ADR la reemplaza.
  El agente sigue rotulando su salida `pasada: 1`, como pide cada briefing; el runner la
  archiva como final.
- De las mitigaciones de ADR-007 §3 quedan la 1 (copia sin `.git`) y la 2 (criterios
  evidence-gated); la 3 (doble pasada) se retira.
- **Amenazas a la validez, declaradas:** (a) sin segunda pasada no hay medida de
  concordancia intra-evaluador por celda: cada veredicto es la salida de una sesión
  estocástica, y `piloto-02` muestra cuánto puede diferir de otra sesión (arriba). Lo que
  sostiene el veredicto es el briefing pre-registrado, la evidencia por fila y la sesión
  archivada, auditables después; no una repetición. (b) El sesgo sistemático del juez
  (ADR-026, amenaza b) sigue siendo simétrico entre celdas: se pierde estabilidad, no
  simetría. (c) La decisión se toma después de ver `piloto-02`, misma condición que
  ADR-024, ADR-026 y ADR-027, y antes de H7.
- Lo que este ADR **no** decide: una segunda pasada muestreada sobre un subconjunto de
  filas (propuesta en ADR-027 y no adoptada), que daría una medida de concordancia sin
  duplicar el gasto. Queda como opción para H8 si el pool lo permite.
