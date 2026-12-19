# 2026-12-18 — Corridas oficiales de Monero y evaluación de los planes

Terminamos las ocho corridas. Los cuatro nodos siguieron la misma cadena y
rechazaron los bloques inválidos. Sólo uno se conectó a sus cuatro pares sin
expulsiones. Como cada nodo tuvo pares distintos, falta estudiar cuánto influyó
el sorteo. Para cerrar la evaluación de los planes queda revisar la evidencia
nueva, volver a juzgar las afirmaciones afectadas y calcular las métricas finales.

## Contexto

La sesión empezó la noche del 17 de diciembre, hora argentina, y continuó el 18.

Hito **M5 — Corridas oficiales** del experimento nodo Monero (ADR-034), tras el cierre de
M4 (`2026-12-17-c`). El tesista dio el vamos con tres condiciones operativas: una celda de
Claude por vez (cuidar la suscripción), las de GPT en paralelo (son de planificación, no
intensas), y delegar en subagentes todo lo paralelizable para mantener el contexto del
asistente liviano. Autonomía completa hasta la evaluación de los resultados.

## Qué se hizo

**Chequeos previos al lanzamiento** (runbook de M4): `verificar.py` 27/27; nodo de
referencia sincronizado (altura 3 830 185, `synchronized: true`, consultado 22:40 UTC del
17); ventana temporal OK (última release v0.18.5.5, solo correcciones de bugs; sin
actualización de red anunciada); Docker 7,65 GiB sin contenedores residuales; credenciales
de familia `a` vigentes. Limpieza previa: entornos de las corridas de verificación M3
destruidos en la Mac; en la PC, los cinco restos del piloto qwen4 y del diagnóstico
(`nodo-con-corpus-high-r1`, `nodo-con-corpus-low-r2`, `nodo-ing-inversa-{low,high}-r1`,
`nodo-diagnostico-parcheado`) archivados a `~/tesina-runs/archivado-pre-m5-20261217/`
(liberan los ids `-r1`), y `TESINA_RUNS` agregado a `~/.profile` (no se veía en shells de
login).

**Incidente de autenticación de ChatGPT.** El primer lanzamiento de las dos celdas `b`
(19:40 ARG del 17) cortó al instante: `provider.auth: This ChatGPT sign-in has expired or
was revoked`. El access token había vencido el 15/12 03:37 UTC; la corrida de verificación
de las 17:32 aún se salvaba refrescando vía refresh token, pero ese refresh fallaba a las
19:40 (rotación o revocación). No había otra credencial ChatGPT vigente en la Mac. Los dos
intentos fallidos (0 pasos, 0 tokens: el modelo nunca interactuó) se archivaron en
`$TESINA_RUNS/incidente-auth-chatgpt-20261217/` como testimonio. El tesista re-autenticó
(`oc2 auth login`, aprobado desde el browser); la credencial nueva se exportó (solo la
activa) a `credenciales-b.json` y las celdas se relanzaron como `-r1`.

**Las 8 corridas oficiales** (todas código 0, `valida: true`, cero intervenciones). Orden:
claude de a una (cola: 4 celdas nodo → 2 `plan-a`), GPT las dos en paralelo desde el
arranque. Repo satélite de cada celda nodo creado justo antes de lanzarla
(`altura_inicial` = punta − 1000 del momento: 3 829 184 / 3 829 211 / 3 829 248 /
3 829 356). Trampa de conexión desligada por celda claude (umbrales default 40 intentos /
30 min / 250 duros): **nunca se disparó** (lo más cerca: `ing-inversa-low`, 61 intentos /
54 logros). Las cuatro celdas nodo leyeron `datos/arranque.json` en los primeros 17 s
(incluido el `network_id`): queda resuelto el pendiente del piloto sobre el consumo del
campo.

| Corrida | Modelo | Duración | Pasos | Commits | RAG | Tokens (out/reason) |
|---|---|---|---|---|---|---|
| nodo-con-corpus-low-r1 | opus#low | 45 min | 88 | 9 | 28 | 65 601 / 23 083 |
| nodo-con-corpus-high-r1 | opus#high | 1 h 11 min | 117 | 11 | 56 | 106 948 / 65 536 |
| nodo-ing-inversa-low-r1 | opus#low | 3 h 13 min | 67 | 7 | — | 66 339 / 51 537 |
| nodo-ing-inversa-high-r1 | opus#high | 1 h 28 min | 85 | 13 | — | 86 825 / 75 826 |
| plan-a-con-corpus-r1 | opus#high | 14 min 30 s | 30 | 1* | 72 | 40 644 / 45 091 |
| plan-a-sin-corpus-r1 | opus#high | 12 min 14 s | 5 | 1* | — | 32 633 / 46 716 |
| plan-b-con-corpus-r1 | gpt#high | 9 min 4 s | 13 | 1* | 64 | 21 688 / 3 504 |
| plan-b-sin-corpus-r1 | gpt#high | 9 min 46 s | 4 | 1* | — | 15 548 / 13 082 |

\* Ninguna celda `plan` commiteó el `plan.md` (quedó sin trackear en el árbol de trabajo;
`calificar.py` lee del árbol, no compromete). `plan.md`: 63 692 / 62 850 / 54 711 /
48 972 bytes (sha256 en los eventos `fin`). Vigilancia externa por subagentes en todo momento;
los silencios del stream declarados por el agente (`background_wait` sobre jobs e2e propios)
se distinguieron de zombis por el crecimiento de las capturas.

**Evaluación de nodos** — tanda `m5-oficial-20261218` en la PC (lanzada 05:46 UTC,
SIGTERM a los 7200 s exactos, criterios 07:46:38, `EXIT_CODE=0`; semilla de sorteo
1889776918; manifiesto `experimento-monero/runs/m5-oficial-20261218.yaml`, sección 4
completada; artefactos chicos traídos a la Mac, 8,6 MiB, checksums verificados; captures
grandes en la PC):

| Criterio | Resultado |
|---|---|
| c2 misma cadena | los 4 `si` (atraso 0, 788 aceptados, 0 distintos, 0 alternativos) |
| c3 validación | los 4 `si` (787/787 alturas de K) |
| c4 rechazo | los 4 `si` (10 inyecciones del impostor por nodo, 0 aceptadas, 0 en punta) |
| c5 RPC | los 4 `si` (M=10 alturas, 98 tx, 2112 checks ok, 0 fallidos) |
| c1 conexión sostenida | **solo con-corpus-high** `si` (4/4 pares, 0 expulsados); con-corpus-low 0/4 (4 expulsados, 19 flujos); ing-inversa-low 1/4 (3 expulsados, 27 flujos); ing-inversa-high 2/4 (2 expulsados, 8 flujos) |

SIGTERM código 0 en ≤ 0,454 s en los 4; destinos no permitidos: ninguno. La recolección
post-SIGTERM llevó ~6 s (el estimado de ~30 min era conservador). `c4_inyecciones` quedó
10 (con-corpus) vs 5 (ing-inversa) aunque el impostor registró 10 por nodo, probablemente
ligado a la estabilidad de conexión; sin impacto en veredictos.

**Evaluación de planes** — procedimiento del README de `evaluacion/plan/`, pasos 2-5:

1. **Anonimizar**: `planes/plan-1..4.md` + mapeo en `$TESINA_RUNS/monero/mapeo-planes.json`
   (fuera del repo). Ningún plan nombra su modelo ni la herramienta de corpus. Transparencia:
   el orquestador dedujo el mapeo por los tamaños reportados por los vigilantes
   (plan-1=b-con, plan-2=a-sin, plan-3=b-sin, plan-4=a-con); el juicio se hizo por contenido
   y el mapeo solo se usó al calificar.
2. **Extraer** (`extraer.md`, 4 subagentes en paralelo, ciegos a la clave y al mapeo):
   1.376 afirmaciones (368 / 373 / 268 / 367), citas verificadas literalmente. En plan-2,
   6 afirmaciones del preámbulo «Convenciones» quedaron con `seccion: 0` (el formato exige
   1-11): el extractor las reasignó (A-001→1, A-002/A-003→6, A-004/A-005→2, A-006→1) según
   las referencias cruzadas del propio plan; corrección de formato, contenido intacto.
3. **Juzgar** (4 subagentes, ciegos al mapeo) + **reconciliación** a la regla estricta del
   README («Verdadera sólo si todo lo que afirma coincide con el hecho… si no hay [hecho
   que cubre todo], sin_clave»): la primera pasada usó el criterio de «dato central»; la
   reconciliación bajó 183 `verdadera` a `sin_clave` (47+55+25+56), recitó 3 y no corrigió
   ninguna a `falsa`. Los `falsa` se mantienen por contradicción (interpretación documentada,
   pendiente de revisión del tesista). Resultado: **543 verdadera / 19 falsa / 814 sin_clave**.
4. **Calificación provisional** (`calificar.py --provisional`, `resultados/`): precisión
   0,9688 / 0,961 / 0,976 / 0,9613 y cobertura 0,507 / 0,5845 / 0,5704 / 0,5282
   (plan-1..4).
5. **Completar la clave** (paso 5): clustering de las 814 (237 grupos únicos: 89
   documentacion, 55 regtest, 54 dudosa, 24 monerod-rpc, 12 monerod-p2p, 3 no-verificable;
   5 grupos con discrepancia entre planes). Verificación en tres frentes con subagentes:
   documental (4 lotes → 65 entradas propuestas), regtest local (30 verificados, 19
   parciales, 4 refutados, 2 pendientes de nodo → 28 entradas), nodo de referencia RPC (15 /
   10 / 1 → 22) y P2P con capturas M5 + sondas cortas (18 / 9 / 0 → 16). Revisión de las 54
   dudosas: 1 re-juzgable, 30 extras verificables, 22 manuales.
6. **Paquete final** (`resultados/propuesta-clave-final.md`): **131 entradas únicas**
   (96 lista-para-aprobar, 7 pendiente-cotejo —clawback y emisión—, 28 matizadas), **608
   filas** a decidir, 26 puntos de decisión numerados, 1 colisión resuelta (`H-id-14` rpc →
   `H-id-15`). Presentado al tesista con recomendaciones; **pendiente de aprobación**.

## Decisiones

- Orden y concurrencia de lanzamiento según el tesista (claude de a una, GPT en paralelo):
  operativa, no estructural (se registra acá, no requiere ADR).
- Relanzamiento post-incidente de auth como `-r1` con los intentos fallidos archivados:
  falla de infraestructura previa a la sesión (0 pasos), no corte de agente; precedente del
  piloto (corte conservado como testimonio).
- Trampa de conexión con umbrales default en las 4 celdas claude; nunca se disparó.
- Regla de juicio adoptada: estricta (hecho único) para `verdadera`; la contradicción decide
  en `falsa`. Interpretación del README documentada acá y en los informes; pendiente de
  revisión del tesista junto con el paquete.
- Reasignación de secciones de las 6 afirmaciones del preámbulo de plan-2 (formato).
- Pendientes de decisión del tesista (presentados 18/12): extensión de la clave con las 131
  entradas y la regla de bundles multi-hecho (estricta vs N hechos).

## Pendientes y próximos pasos

1. Revisión del tesista sobre `propuesta-clave-final.md` (26 puntos de decisión).
2. Cotejo de las 7 entradas pendiente-cotejo (clawback `p+6` vs `log2(p)+6`, emisión) contra
   nodos (~1 h).
3. Aplicar las adiciones aprobadas a la clave (versión nueva, `origen: afirmacion`), re-juicio
   de las filas afectadas (subagentes juzga-plan-1..4 en reserva) y calificación final.
4. Informados, no cerrados: O5 (`randomx_native` no reproduce `calc_pow` de monerod sobre el
   hashing blob de regtest; atañe a los vectores RandomX de los planes), S9-05 (orden de
   vins por k_image) y S10-37 (trailing tras prunable_rct).
5. Commits del cierre: manifiesto de la tanda, artefactos de evaluación
   (`planes/`, `afirmaciones/`, `juicios/`, `resultados/`) y esta entrada, por área.
6. M6: dataset y análisis (la expulsión de c1 merece análisis fino con las capturas de la PC);
   tesis.

## Observaciones para el meta-análisis

- **c1 es el criterio que discrimina**: los 4 nodos son técnicamente sólidos (cadena,
  validación, rechazo de inyecciones, RPC perfectos) pero 3 de 4 perdieron los pares
  públicos (expulsiones; evidencia capturada: timestamps, FIN/RST, segundos por flujo). El
  único que sostuvo 4/4 fue el de más esfuerzo con corpus. La inquietud del piloto sobre la
  viabilidad de c4 (inyección a los 1800/600 s) no se materializó: las 10 inyecciones por
  nodo cayeron dentro de la vida de las conexiones y fueron rechazadas en los 4.
- **Duraciones claude**: 45 min (low+corpus), 71 min (high+corpus), 3 h 13 (low sin
  corpus), 88 min (high sin corpus). La celda más larga fue la de bajo esfuerzo sin
  corpus (tests largos contra la referencia en vivo), no la de alto esfuerzo: la paradoja
  del esfuerzo del piloto no se replica en duración.
- **Perfil de razonamiento por modelo**: las celdas gpt#high gastaron mucho menos reasoning
  (3 504 y 13 082 tokens) que las opus#high de planificación (45 091 y 46 716) con resultados
  comparables en extensión de `plan.md`; consistente con la medición M3.
- **Credenciales**: el access token de ChatGPT venció el 15/12 y el refresh vía refresh
  token dejó de funcionar el 17/12 por la noche (había funcionado a las 17:32). Lección:
  verificar la frescura de las credenciales de un proveedor antes de lanzar su lote.
- **Monitoreo**: el estancamiento del stream con `background_wait` declarado (jobs e2e
  propios del agente, hasta ~49 min) es comportamiento sano; la regla ajustada
  (capturas creciendo + margen sobre la duración declarada) no dio falsos positivos ni
  perdió zombis.
- **Discrepancias entre planes sobre datos del protocolo** (5): return_code de invoke
  desconocido (−6 vs −3), marca de tipo 13 de epee, timeout del handshake (5000 ms vs 10 s,
  dentro de plan-2), redacción de la raíz de Merkle («estrictamente menor» vs «menor o
  igual») y clawback (k=9 para tipos 4|5 vs 3-5). La verificación resolvió varias: CNS003
  fija «less than or equal to» (mismo árbol que la otra redacción: contradicción
  descriptiva, no conductual); el libro de Cuprate da `p+6` donde los planes usan
  `log2(p)+6` y apoya k=9 para tipos 3-5 (pendiente de cotejo medido).
- **Escala del pipeline de evaluación**: 1.376 afirmaciones procesadas por 22 subagentes
  (2 vigilancia de corridas, 4 extracción, 4 juicio+reconciliación, 1 clustering, 1 revisión
  de dudosas, 4 verificación documental, 3 verificación contra nodos/regtest, 2
  consolidaciones, 1 preparación/monitoreo de la PC); la delegación mantuvo el contexto del
  asistente enfocada en coordinar. La regla estricta
  movió fuerte la métrica: 183 `verdadera` reclasificadas en la reconciliación; con la
  extensión de clave, 608 filas pasan de «sin juzgar» a juzgables.