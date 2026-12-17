# ADR-037 — Cierre de M4: repeticiones, tope, evaluación de planes y congelado

- **Estado:** **Aceptado** (decisiones del tesista el 2026-12-17)
- **Fecha:** 2026-12-17

## Contexto

M4 fija la corrida de prueba (descartable) y congela el protocolo antes de las corridas
oficiales (M5). La corrida de prueba existe y está medida: el piloto qwen4 (planes el
14/12; las 4 celdas nodo el 15/12, todas con `fin`, código 0 y `valida: true`; duraciones
de 1 h 51 m a 4 h 32 m con 4 sesiones compartiendo la PC) y las verificaciones M3 con las
familias oficiales del 17/12 (`nodo-con-corpus-low` con opus#low: 28 min aislado;
`plan-b-con-corpus` con gpt-6.2-sol#high: 9 min 40 s). Quedaban cinco puntos abiertos en
`experimento-monero/protocolo.md`: repeticiones por celda, tope por sesión, quién extrae
y juzga las afirmaciones de los planes, los hechos de la clave que sólo existen en la red
principal y el libro de Cuprate en el corpus.

## Decisión

El tesista decidió el 2026-12-17, con esos datos a la vista:

### 1. Una repetición por celda

M5 son 8 corridas (4 de codificación `nodo-{con-corpus,ing-inversa}-{low,high}` con
`claude-agent/opus` + 4 de planificación `plan-{a,b}-{con-corpus,sin-corpus}` en esfuerzo
`high`), una sesión cada una, ids `-r1`. El opus#high nodo no quedó medido (el high del
piloto era qwen4); se acepta ese riesgo con el peor caso del piloto como referencia
(4 h 32 m compartido).

### 2. Sin tope por sesión

Ni de duración ni de costo. El orquestador no corta por tiempo (no cambia) y el
monitoreo es externo: watcher desligado + chequeos periódicos de eventos. Precedente del
piloto: una corrida estancada se corta y se relanza como intento nuevo, con el corte
conservado como testimonio (`low-r1` → `low-r2`).

### 3. fx extrae y juzga las afirmaciones de los planes; el tesista revisa

fx anonimiza los planes (`plan-1..4`), aplica `evaluacion/plan/extraer.md` y juzga cada
afirmación contra la clave congelada; las sin clave se verifican contra el nodo de
referencia y se propone su adición a la clave con evidencia. El tesista revisa el
resultado antes de calcular métricas.

### 4. El libro de Cuprate se queda en el corpus

Son 24 documentos (`corpus/documentos/`, hashes de `corpus/manifest.md` sin cambios). Se
acepta el riesgo ya anotado en el protocolo: es documentación de un nodo alternativo
(Cuprate), sin código; a cambio, las celdas con corpus conservan su detalle de protocolo.

### 5. Protocolo y clave congelados

`experimento-monero/protocolo.md` pasa de borrador v0 a congelado (v1) con los cinco
puntos cerrados. `evaluacion/plan/clave.yaml` quedó congelada el 2026-12-17 con los 142
hechos `verificado` (21 en mainnet contra el nodo de referencia, 117 en regtest, 4 de
documentación+regtest); desde ahí no se edita, salvo la adición con evidencia del paso 4
del procedimiento de evaluación de planes.

## Consecuencias

- M5 se lanza con el protocolo congelado: 8 corridas `-r1` desde la Mac (las 4 de
  codificación a la vez, cada una con su repo satélite y su red de desarrollo) y
  evaluación en tanda en la PC (T = 2 h + ~30 min por tanda).
- Antes de cada tanda rige la ventana temporal del protocolo: revisar el README y las
  releases de monero-project/monero. Verificado el 2026-12-17: la última release es
  v0.18.5.5 (correcciones de bugs, recomendada), sin actualización de red anunciada;
  FCMP++ apunta a la semana 17 de 2027. La referencia sigue en la versión pinada del
  experimento (v0.18.5.4).
- Sin tope, una sesión desbocada consume hasta que el monitoreo la corte; la detección
  depende del watcher y de los chequeos periódicos, como en el incidente zombi del piloto
  (~1 h hasta la detección externa).
- Los ids `-r1` de M5 requerían liberar los que ocupaban corridas previas: el piloto
  qwen4 y la verificación `plan-b-con-corpus-r1` se archivaron en
  `$TESINA_RUNS/piloto-qwen4-20261215/` y `$TESINA_RUNS/verificacion-m3-20261217/`
  (nada borrado). Además, el glob `plan-*/` de `calificar.py` habría tomado los `plan-q-*`
  del piloto como candidatos a calificación.