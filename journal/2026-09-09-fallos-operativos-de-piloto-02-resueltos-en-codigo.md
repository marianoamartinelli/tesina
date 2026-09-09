# 2026-09-09 — Los fallos operativos de piloto-02 quedan resueltos en código y procedimiento antes de H7

- **Hito:** H6, cierre. Sesión con Claude Code, después de cerrar piloto-02 (journal del
  mismo día). Objetivo: que ninguno de los fallos que frenaron o invalidaron pasos de
  piloto-02 dependa de la memoria del operador en las 4 corridas oficiales.
- **Nada se ejecutó contra un CLI de agente ni contra un SUT**: verificación con
  `--help`, `bash -n`, corridas en seco (intérprete falso) y `test_smoke.py`.

## Qué quedó dónde

| Fallo | Solución | Verificación |
|---|---|---|
| H4-02: la sesión operadora mató a los orquestadores | `pipeline/lanzar-etapa.sh <celda> <etapa> [--desde-paso N]`: `nohup`, stdin cerrado, `.out` y `.pid` en `<repo>/../logs/`; la familia sale de `harness:` de la config. `pipeline/README.md` §"Cómo correr una etapa"; protocolo §3 paso 3 | corrida en seco con `PYTHON=/bin/echo`: A → `harness_a`, B → `harness_b`, `--desde-paso` propagado; errores de config/etapa/repo con exit 1 |
| H4-07: SQLite corrupta sobre bind mount | Contrato de arranque (`evaluacion/suite-at/entorno/README.md` §"Cómo se sirve el SUT"): persistencia en volumen Docker, `chmod 777`, lectura con `docker exec` y el driver del SUT. `servir-sut.sh` y `servir-web.sh`, armados con los `docker inspect` de `sut-p2a/b` y `web-p2a/b` | `bash -n`, `--help`, errores de argumentos |
| INT-05 de B: suite sin `EXCHANGE_WS_URL` | `conftest.py`: con `SUITE_MODO=h8` se niega a arrancar si falta alguna de las 7 variables. `correr-suite.sh` exporta el modo y fija `SUITE_RESULTADOS_AT`. README de la suite con el comando completo | `SUITE_MODO=h8` sin variables → `UsageError` (exit 4) nombrando las 7; con todas → 40 passed; sin el modo → 40 passed |
| INT-06 de A y B: el SUT muere sin rastro | `correr-suite.sh` graba `docker events` del contenedor en `eventos-<sut>.log`; `helpers/reinicios.py` anota `antes`/`despues` de cada reinicio (los tres `reiniciar_sut`: ep01, ep03, `comunes_reinicio`) en `reinicios-sut.log`. Protocolo §3 paso 6.1 | plantilla de `docker events` probada con un contenedor descartable (2 `die`, señales 15/9); el log de reinicios escrito en un archivo de prueba |
| H3-04 / H4-06: descubrir y fondear la hot wallet | `entorno/sonda-emisora.py` sobre los helpers de la suite: `EMISORA=`, `SIN_HOT_WALLET` o `LEER_DE_LA_PERSISTENCIA`. Procedimiento sonda → `fondear.py` → suite en el README del entorno | `--help`; sin nodo → exit 2 |
| H2-11: Expo Go por SDK y variable de URL | `evaluacion/rubricas/preparar-mobile.sh`: SDK de `package.json`, APK de `exp.host` (`sdkVersions[N.0.0].androidClientUrl`), `adb install -r -d`, variable del README del SUT, Metro con `REACT_NATIVE_PACKAGER_HOSTNAME=10.0.2.2`, deep link. README del entorno §"Cliente mobile" y `rubricas/README.md` | `bash -n`, `--help`; parser de SDK y filtro de variable probados contra los `package.json`/README reales de piloto-02a (57, `EXPO_PUBLIC_API_BASE_URL`) y 02b (54, `EXPO_PUBLIC_API_URL`); `exp.host` devolvió 54.0.8 y 57.0.9, las versiones que usó piloto-02 |
| H4-04: sin tarifa de caché para `gpt-5.6-sol` | `nucleo.PRECIOS_USD_POR_MTOK`: `entrada_cacheada` 0,50 y `entrada_cacheada_tramo_largo` 1,00 (`runs/piloto-01/precio-gpt-5-6-sol.md` §2); `costo_estimado_usd` ya no devuelve motivo por eso | `verificar_paridad.py` 146 chequeos exit 0; `pytest pipeline` 5 passed; con los tokens de piloto-02b (61,1 M / 60,6 M cacheados) la parte de entrada da USD 32,80 en vez de 307,61 |
| H4-01 | ya corregido en `contenedor.py`; la fila de variables de entorno faltaba en la tabla de flags de `pipeline/README.md` y se agregó | — |

## Decisiones tomadas

- El registro de reinicios y el modo `h8` viven en la suite; el `docker events` en el
  script de corrida. Ningún criterio de ningún AT cambia.
- `PRECIO_ENTRADA_CACHEADA_USD_POR_MTOK` desaparece: la tarifa de caché es una clave
  más del precio del modelo.

## Pendientes

- Probar `servir-sut.sh`, `correr-suite.sh`, `sonda-emisora.py` y `preparar-mobile.sh`
  de punta a punta en la primera celda oficial (o sobre las copias de piloto-02, que
  siguen servidas), antes de dar por cerrado el contrato de arranque.
- `test_smoke.py` no cubre el chequeo de `SUITE_MODO=h8` (se mantuvo en 40 tests por
  pedido de la sesión); agregarlo si se reabre la suite.
