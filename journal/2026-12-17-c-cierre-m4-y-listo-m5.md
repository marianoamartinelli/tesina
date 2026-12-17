# 2026-12-17 (c) — Cierre de M4 y preparación de M5

## Contexto

Secuela de las entradas (a) y (b) del día. El tesista pidió dejar todo listo para las
corridas oficiales (M5) en una sola pasada, delegando el trabajo paralelizable en
subagentes. Quedaba: los cuatro puntos abiertos del protocolo (M4), la preparación de la
PC para la evaluación, el fallo de `cerrar_datos_opencode` de familia `b` (entrada (b)) y
liberar los ids `-r1` que ocupaban corridas previas.

## Qué se hizo

**Decisiones del protocolo y congelado (M4).** El tesista decidió los cuatro puntos
pendientes, con los datos de la corrida de prueba a la vista (piloto qwen4, M3,
`plan-b-con-corpus-r1`): una repetición por celda (8 corridas), sin tope por sesión, fx
extrae y juzga los planes con revisión del tesista, y el libro de Cuprate se queda en el
corpus. Aplicado: `protocolo.md` congelado en v1 (la tabla de puntos abiertos pasó a
decisiones), **ADR-037** aceptado + índice, `ROADMAP.md` M4 `[x]` y «Estado del proyecto»
del README al día. También se congeló la clave de planes: los 142 hechos de
`evaluacion/plan/clave.yaml` están `verificado` (21 en mainnet contra el nodo de
referencia, 117 en regtest, 4 de documentación+regtest) y `congelada: 2026-12-17` — con
eso el quinto punto («hechos que sólo existen en la red principal») queda cerrado.

**Preparación de la PC para la evaluación** (subagente `pc-evaluacion`).

- Nodo de referencia sincronizado: altura 3 830 159 → 3 830 162 en ~5 min,
  `sincronizado: true`, 100 %, en la punta de la red principal. Raro a anotar: el RPC
  restringido reporta `salientes: 0, entrantes: 0` (la sync está clara de todos modos).
- `~/tesina/.venv` creado (Python 3.14.4) con pytest 9.2.0, PyYAML 6.0.5 y mcp 1.28.1
  (ésta fijada a la versión de la Mac: la última de PyPI cambió el API que usa
  `rag/servidor_mcp.py` y su test falló). Resultados en la PC: `evaluacion` 150 pasan /
  5 saltan; `nodo/test_regtest.py` 2 pasan (tras hacer pull de `python:3.13-slim-trixie`,
  que faltaba); los 3 saltos de `test_nodo_minimo` piden `NODO_MINIMO_LARGO=1` (opcional,
  ~10 min). `pipeline/test_pipeline.py` dio 52 pasan / 1 salta en `c77e976` (el salto era
  `mcp`, ausente) y 57/57 tras el pull del fix de la db y fijar `mcp`: paridad con la Mac.
- Imágenes de evaluación presentes (`monero-nodo:nodo-01`, `monero-captura:02`,
  `monerod:v0.18.5.4`); 670 G libres en disco.
- Procedimiento de la tanda confirmado contra `evaluacion/README.md`: manifiesto desde
  plantilla, `monerod.sh estado`, bloqueos en referencia a punta −720, captura + impostor
  + nodo por red `ev-<tanda>`, T = 2 h + ~30 min de recolección; salida en
  `$TESINA_RUNS/monero/tandas/<tanda>/`. Gap detectado: `TESINA_RUNS` no estaba exportado
  en el entorno de login de la PC → corregido en `~/.bashrc`.

**Fix de `cerrar_datos_opencode`** (subagente `fix-db-opencode`; verificado por el padre).
La copia de la base de sesión de familia `b` fallaba con `unable to open database file`
(entrada (b)). Hipótesis más probable: SQLite no puede abrir en solo-lectura una base WAL
cuando necesita `-shm` y el montaje no lo permite. El fix elimina esa superficie:
`guardar_base_opencode` copia `opencode.db` (+`-wal`/`-shm`) a un directorio temporal,
abre la copia en lectura/escritura (recuperación WAL incluida), sana, vacuum y escribe el
final en `registro/`; `cerrar_datos_opencode` captura cualquier excepción y registra
diagnóstico del directorio fuente (listdir + modo/uid/tamaño/accesos). Esquema del evento,
higiene de credenciales y código de salida sin cambios. Verificación propia: 57 pruebas
(4 nuevas: WAL con conexión viva, caso normal, base inexistente, fuente corrupta) y 27/27
chequeos de `verificar.py`; commit `092152d`.

**Liberación de ids oficiales.** El piloto qwen4 y la verificación `plan-b-con-corpus-r1`
ocupaban los ids `-r1` que M5 necesita, y los `plan-q-*` chocaban con el glob `plan-*/`
que usa `calificar.py`. Se movieron a `$TESINA_RUNS/piloto-qwen4-20261215/` y
`$TESINA_RUNS/verificacion-m3-20261217/` (nada borrado; `nodo-con-corpus-low-r3` queda en
`monero/`, lo cita el cierre de M3). `monero/` dejó sólo esa corrida y el análisis de los
cortes 1002 del 16/12.

**Limpieza de la Mac y ventana de red.** Contenedores sobrantes de M3 y `plan-b` detenidos
(Docker Desktop tiene 7.7 GiB en total; hacen falta para 4 corridas concurrentes).
Releases revisadas según la ventana temporal del protocolo: la última es v0.18.5.5
(recomendada, correcciones de bugs; la referencia sigue en la v0.18.5.4 pinada del
experimento), sin actualización de red anunciada; FCMP++ apunta a la semana 17 de 2027.

**Cierre versionado.** Todo lo de esta sesión quedó commiteado por área y pusheado a
`origin/main`; la PC hizo pull: Mac y PC sincronizadas, árboles limpios.

## Decisiones

- Las cuatro decisiones de protocolo de arriba (ADR-037), más el orden de lanzamiento de
  M5 como operativa: las 4 de codificación a la vez (protocolo, «Corridas de codificación»
  #2) y las 4 de planificación cuando cierren las de codificación — con 7.7 GiB de Docker,
  8 sesiones concurrentes arriesgan OOM y las de planificación tardan ~10 min cada una.
- Archivar (no borrar) las corridas previas a M5, para liberar ids y evitar el glob de
  calificación de planes.

## Runbook de M5 (cuando el tesista dé el vamos)

1. Antes de lanzar: revisar el README y las releases de monero-project/monero (ventana
   temporal) y confirmar la sync de la referencia en la PC (`monerod.sh estado`:
   `sincronizado: true`).
2. Crear los 8 repos satélites con `experimento-monero/pipeline/crear-repo.sh`:
   `nodo-{con-corpus,ing-inversa}-{low,high}-r1` y `plan-{a,b}-{con-corpus,sin-corpus}-r1`.
3. Lanzar las 4 corridas de codificación a la vez desde la Mac (`lanzar.sh <id>`), con
   watcher desligado y chequeos periódicos de eventos (sin tope: el monitoreo es externo).
4. Cuando cierren las de codificación, lanzar las 4 de planificación.
5. Evaluación: copiar los repos satélites a la PC (`rsync -a` a `~/tesina-runs/monero/`),
   una tanda `evaluar.sh` para los 4 nodos (T + ~30 min) y la evaluación de planes con la
   clave congelada (fx extrae y juzga; el tesista revisa).

## Pendientes y próximos pasos

1. Lanzar M5 (el vamos del tesista; runbook arriba).
2. Tanda de evaluación de nodos en la PC + evaluación de planes con la clave congelada.
3. Opcional: correr `NODO_MINIMO_LARGO=1` en la PC (~10 min, minado con dificultad real)
   para cerrar los 3 saltos de `test_nodo_minimo`.

## Observaciones para el meta-análisis

- Sin tope, la detección de una sesión desbocada depende del monitoreo externo: en el
  piloto el incidente zombi tardó ~1 h en detectarse (estancamiento de eventos + sin
  tráfico). El watcher y los chequeos periódicos son la red de seguridad de M5.
- La memoria de Docker en la Mac (7.7 GiB) es la restricción práctica de concurrencia:
  el piloto corrió 4 sesiones en una PC de 24 GiB (4.3 GiB libres) compartiendo basalt;
  M5 lanza por lotes (4 codificación + 4 planificación) por el mismo motivo.
- El glob `plan-*/` de `calificar.py` toma todo directorio `plan-*` del árbol de corridas
  como candidato a calificación: archivar los `plan-q-*` del piloto no fue sólo limpieza,
  fue necesario para no contaminar la evaluación de planes de M5.