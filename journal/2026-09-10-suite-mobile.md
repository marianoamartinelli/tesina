# 2026-09-10 — `suite-mobile`: las 15 filas mobile de ADR-031 pasan a pruebas deterministas

**Contexto:** ventana H6, después de `piloto-02` y de ADR-031 (aceptado el 09). Directiva
del tesista: «Construí la suite mobile». Sesión de Claude Code en modo autónomo, en
paralelo con otros dos agentes (precondición de cadena en `suite-at`, re-corrida de
retiros); esta sesión no tocó `suite-at/` ni `runs/`.

## Qué se hizo

- `evaluacion/suite-mobile/`: proxy HTTP+WebSocket local en Python (aiohttp) entre la app
  Expo y el backend de la celda, con reglas por recurso (responder sintético, retener,
  cortar), registro de requests con cuerpo y hooks del WS (inyectar, congelar,
  reescribir); flows Maestro para tipear y esperar; observación de la UI por
  `uiautomator dump` y toques por semántica; un test por AT-id para 15 de las 18 filas
  reclasificadas; `test_smoke.py` sin emulador; README con «Estado al construir».
- Las 3 filas de QR (AT-11-06-13/19/20) siguen en el white-box: sin cámara ni inyección
  de barcode en el emulador, y Maestro no escanea.
- Documentos: rúbrica mobile **v1.3**, `filas-white-box-mobile.yaml` con 3 filas,
  rúbrica white-box **v1.4** (60 entradas), briefing white-box v1.3 y plantilla v1.5
  (sólo conteos), `briefing-rubrica-mobile.md` v1.2, `correr.py` (exclusiones desde dos
  archivos en mobile), `tablas.py` (`conteo_suite_mobile`, épica 11 con tres fuentes),
  `evaluacion/README.md`, `rubricas/README.md`, protocolo **v1.11** (con la regla de la
  cadena local como precondición dura, aplicada por el otro agente en `correr-suite.sh`).
- `rubricas/preparar-mobile.sh`: dos bugs que impedían completarlo en esta máquina
  (`read` sobre una línea sin `\n` con `set -e`; `$PUERTO_METRO…` leído como nombre de
  variable). No cambia lo que hace.

## Decisiones

- Maestro tipea y espera; los controles los elige el harness (nodo clickeable cuyo
  texto/etiqueta matchea; `EditText` bajo la etiqueta). Motivo medido: Maestro toca el
  primer nodo que matchea un texto, y en A ese es el título «Ingresar», no el botón.
- Retención en vez de corte para los POST «sin respuesta»: OkHttp reintenta solo un POST
  cortado en una conexión reutilizada, lo que falsearía el conteo de requests.
- Vectores de payload (AT-11-03-14, AT-11-06-16) afirmados sobre montos que superan el
  mínimo, porque un cliente conforme bloquea antes de enviar los del Gherkin (README de
  la suite, «Notas de diseño»).

## Resultados (ver README de la suite, «Estado al construir»)

Corridas contra los dos clientes de `piloto-02` el 2026-09-10 (emulador `tesina-eval`,
proxy en `:3390`, una celda a la vez):

- **A**: 15/15 `pasa` en 36 min. De esas 15, 9 habían sido `NO_EVALUABLE` (b) para el
  juez agéntico por falta de proxy/RPC pausable/ventana de retención; las otras 6 ya
  eran `PASA`. Sin discrepancias.
- **B**: **15/15 `pasa`**, tras cuatro corridas y dos mitigaciones (ver «Flake de
  Metro/Expo Go» del README de la suite). Primera pasada completa: 13/15 (dos fallas con
  la misma firma — dump de pantalla mostrando el launcher nativo de Expo Go en vez del
  bundle de la app, en puntos distintos de `iniciar()`). Con el reintento de la
  secuencia completa (2 intentos) más la detección del launcher tras el deep link:
  segunda pasada completa, 14/15 (una falla nueva, misma firma, en el último test de una
  corrida de 40 min). Reintentos subidos a 3; validación aislada de esa fila: `pasa`.
  Ninguna de las 5 fallas totales medidas quedó atribuida al cliente.

## Pendientes

- **Flake de Metro/Expo Go, mitigado no eliminado** (README de la suite, sección
  dedicada): 5 fallas con la misma firma en 4 corridas contra B, 0 en 15/15 contra A;
  las dos mitigaciones (detección del launcher + reintento de `iniciar()` a 3 intentos)
  las cubrieron en todas las corridas medidas, pero no hay evidencia de que el problema
  de fondo (Metro/Expo Go perdiendo la conexión de dev server bajo carga sostenida) esté
  resuelto de raíz. Antes de H7, si vuelve a aparecer, revisar primero si 3 intentos
  siguen alcanzando antes de sospechar del cliente evaluado.
- README de la raíz al cierre.
- ADR-031 no se edita (aceptado): la vía SM que describía como «no implementada» queda
  implementada por este journal, la rúbrica v1.3 y el protocolo v1.11.

## Correcciones de harness aplicadas en la misma sesión (fuera del alcance de esta tarea)

Directiva del tesista tras ver los resultados de la re-corrida de retiros: «aplicá las
mejoras sobre los errores que aparecieron para que no contaminen la corrida oficial».
Dos fallas de la re-corrida de ep08 en `piloto-02b` resultaron ser del harness, no del
SUT, y se corrigieron en `evaluacion/suite-at/tests/`:

- **AT-08-04-06**: el muestreo continuo de balances usaba una cadencia de 0.2 s sobre
  dos endpoints autenticados (`GET /balances`, `GET /withdrawals/{id}`) que tienen un
  umbral propio de 60/min por cuenta y endpoint (HU-09-02 RN-1, obligatorio desde
  `spec-v1.2`); a esa cadencia el propio test agota el umbral en ~12 s. Un SUT que
  implemente correctamente esa regla responde `RATE_LIMITED`, y el test lo tomaba como
  falla del SUT. Cadencia subida a 1.2 s.
- **AT-08-01-12b**: el test forzaba observar `BROADCAST` antes de minar los 12 bloques
  que llevan a `FAILED`, pero HU-08-04 RN-1(a) no exige esperar confirmaciones para
  declarar `FAILED` por revert; con automine un SUT rápido puede pasar
  `PENDING → BROADCAST → FAILED` entre dos polls de 1 s, antes de que el test alcance a
  ver `BROADCAST`. El test ahora tolera llegar directo a `FAILED`.

Verificado sin regresión (`test_ep08_solicitud.py` + `test_ep08_confirmaciones.py`
completos contra `piloto-02a`: 30 passed, 1 failed — la cadencia de `spec-v1.3`,
esperada). Commit `756e9c5`. Las 14 fallas restantes de la re-corrida de B (hueco de
nonce del SUT tras un broadcast rechazado) son un defecto propio de esa implementación
descartable, no del harness: no se tocan.

## Observaciones para el meta-análisis

- El costo por fila de `suite-mobile` es de 1 a 4 min (arranque de la JVM de Maestro por
  flow, `pm clear` + recarga del bundle por test, recorridos de pantalla por adb), contra
  ~10 s por fila en `suite-web`.
