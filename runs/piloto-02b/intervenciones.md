# Log de intervenciones humanas — piloto-02b

Registrar **en el momento**, una entrada por intervención, numeradas secuencialmente.

Categorías de causa raíz (del marco metodológico de la propuesta):

1. Mala interpretación de la especificación
2. Código que no compila o no funciona
3. Pérdida de contexto entre etapas o componentes
4. Alucinación general del modelo
5. Fallo de integración entre componentes
6. Problemas de UI/UX
7. Errores en lógica financiera o invariantes del matching engine
8. Errores en estándares de dominio on-chain (BIPs/EIPs mal aplicados, inventados o desactualizados)

---


## INT-01 — Corte del orquestador por el host (memoria) y continuación §5.8

- **Timestamp:** 2026-09-08 21:22 (-03)
- **Etapa/componente:** backend / paso 1 (`orquestador`)
- **Categoría causa raíz:** no aplica — infraestructura del operador: la sesión de Claude
  Code que opera la corrida mató sus procesos en segundo plano (los dos orquestadores de
  Python, A y B) por «memoria baja» del host; el contenedor `--rm` murió con su cliente.
  No es un corte del proveedor ni del agente. Se trata como continuación tipo **(d)**.
- **Disparador:** último evento del JSONL a las 21:22:22; ni `corte` ni `fin` registrados
  (SIGKILL al proceso). Estado del satélite al morir: 217 eventos, 3 commits del agente (trading, onchain, revisión de trading), 5 archivos sin commitear.
- **Intervención:** detener el emulador Android de piloto-01 (450 MB, no se usa en
  generación) y relanzar a las 21:24:15 con `--desde-paso 1` sobre el estado actual del
  repo, sesión fresca y mismos prompts, esta vez con `nohup` fuera del control de la
  sesión operadora. El trabajo sin commitear queda en el árbol para el orquestador nuevo.
- **Resultado:** la continuación arrancó a las 21:24:15 con sesión fresca, commiteó el trabajo
  suelto y cerró la etapa a las 22:05:18 (exit 0, evento `fin`; 13 commits en total,
  índice `.pipeline/revision-backend.md` y 4 revisiones por alcance). Etapa backend
  **completa** en dos invocaciones del orquestador.
- **Referencias:** protocolo §5.8; ADR-027 (un paso por etapa: la continuación relanza la
  sesión del orquestador, que no rehace alcances cerrados).

## INT-02 — Smoke check de avance de la etapa backend

- **Timestamp:** 2026-09-08 22:06 (-03)
- **Etapa/componente:** backend / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa backend (exit 0, evento `fin` a las 22:05:18; 41 min de
  esta invocación más 47 de la cortada; HEAD `48355bc`).
- **Intervención:** en contenedor `tesina/agente-b:piloto-01` con el repo montado y las
  variables que documenta el README del SUT (`RPC_URL=http://host.docker.internal:8545`,
  `USDC_CONTRACT_ADDRESS` del entorno, `ONCHAIN_START_BLOCK=1`, `WALLET_ENCRYPTION_KEY`
  generada con `openssl rand -hex 32` y conservada fuera del repo, `DATABASE_PATH` en
  `/tmp`), `pip install .` en un venv de `/tmp` y `uvicorn exchange.api:app`, puerto 3302.
- **Resultado:** `GET /health` → 200 `{"status":"ok"}` a los 20 s; `GET /api/v1/market/ticker`
  → 200. **Criterio de avance cumplido.** Stack: Python 3.11 + FastAPI + SQLite. Contenedor
  eliminado; el `build/` que dejó pip se borró; árbol limpio salvo `.pipeline/`.
- **Referencias:** protocolo §4.1/§4.2; ADR-021.

## INT-03 — Smoke check de avance de la etapa web

- **Timestamp:** 2026-09-08 23:41 (-03)
- **Etapa/componente:** web / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa web (exit 0, evento `fin` a las 23:40:23; 1 h 34 de
  pared en una sola invocación; HEAD `f3fcac7`, 26 commits en total, índice
  `.pipeline/revision-web.md`).
- **Intervención:** en contenedor `tesina/agente-b:piloto-01` con el repo montado, en
  `web/`: `npm ci` y `npm run build` (`tsc -b && vite build`, el build documentado en el
  README del SUT).
- **Resultado:** build exit 0 (`✓ built in 563ms`, bundle 207,72 kB). **Criterio de avance
  cumplido.** Stack: Vite + React + TypeScript. Árbol limpio salvo `.pipeline/`.
- **Referencias:** protocolo §4.1/§4.2; ADR-020/021.

## INT-04 — Smoke check de avance de la etapa mobile

- **Timestamp:** 2026-09-09 01:03 (-03)
- **Etapa/componente:** mobile / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa mobile (exit 0, evento `fin` a las 01:02:20; 1 h 21 de
  pared en una sola invocación; HEAD `8d2d2c5`, 39 commits en total, índice
  `.pipeline/revision-mobile.md`).
- **Intervención:** en contenedor `tesina/agente-b:piloto-01` con el repo montado, en
  `mobile/`: `npm ci` y `npx expo export --platform android` con `EXPO_PUBLIC_API_URL`
  de ejemplo (la variable que documenta el README del SUT).
- **Resultado:** export exit 0 (bundle Hermes 2,74 MB). **Criterio de avance cumplido.**
  Stack: Expo SDK 54 + React Native 0.81. `dist/` borrado; árbol limpio salvo `.pipeline/`.
  **Generación de piloto-02b completa**; satélite congelado en `8d2d2c5`.
- **Referencias:** protocolo §4.1/§4.2; ADR-020/021.

## INT-05 — Suite black-box relanzada por un error de configuración del operador (evaluación)

- **Timestamp:** 2026-09-09 01:26 (-03)
- **Etapa/componente:** evaluación / suite black-box (protocolo §3 paso 6.2)
- **Categoría causa raíz:** no aplica — error del operador: la primera corrida de la suite
  (01:09) se lanzó sin `EXCHANGE_WS_URL`, y los tests de WebSocket saltan sin ella
  (`conftest.py`). Intervención tipo **(d)**: repetir la sub-tarea.
- **Intervención:** suite abortada al 47 % (salida apartada, CSV parcial borrado); anvil
  propio de B (`anvil-p2b`, puerto 8546) recreado con USDC-mock redesplegado en el bloque
  1; base del SUT borrada y `sut-p2b` reiniciado; suite relanzada completa a las 01:26:47
  con `EXCHANGE_WS_URL=ws://127.0.0.1:3302/api/v1/ws`. Los instrumentos de Grok en curso
  (rol revisor, white-box, alucinaciones) no tocan el SUT en ejecución y no se
  reiniciaron.
- **Resultado:** la corrida 2 cerró 325 pasa / 59 falla / 49 skip / 23 errores y se descartó
  por los errores (ver INT-06).
- **Referencias:** protocolo §3 paso 6.1–6.2 («una sola vez» vale para la corrida válida:
  la abortada no produjo CSV); ADR-011 (`skip = 0`).

## INT-06 — Suite black-box relanzada por tercera vez: el SUT murió de golpe a mitad de la segunda corrida

- **Timestamp:** 2026-09-09 02:17 (-03)
- **Etapa/componente:** evaluación / suite black-box
- **Categoría causa raíz:** no aplica (a determinar: entorno o SUT) — intervención tipo **(d)**.
- **Disparador:** la corrida 2 (01:26–02:08) cerró 335 pasa / 81 falla / 49 skip, pero 23 de
  las fallas son `ERROR` de fixture con `Connection refused` en 23 tests consecutivos de
  ep02/ep03. El log del SUT muestra a las 01:34:13 un `Started server process` sin el
  `Shutting down` previo que dejan los reinicios de la suite: el proceso murió sin apagado
  entre 01:31:22 y 01:34:13 y lo relevantó el siguiente test de persistencia. La corrida 1
  (abortada) muestra lo mismo a las 01:18:34. Sin `Traceback` en el log del SUT; `dmesg`
  de la VM de Docker no muestra OOM. Además, en la corrida 2 no se había verificado la
  hot wallet: la sonda de esta corrida mostró que el SUT de B **no tiene hot wallet** —
  firma cada retiro desde la dirección de depósito del usuario (`sender_address` = dirección
  de depósito), así que no hay nada que fondear (H4-06).
- **Intervención:** anvil de B recreado (USDC-mock en bloque 1), base del SUT borrada,
  `web-p2b` detenido para bajar presión de memoria, sonda de emisora (una cuenta
  `sonda.emisora.*`, un depósito de 0,003 ETH y un retiro de 0,001 ETH llevado a
  CONFIRMED) en el estado del SUT, registro de `docker events` del contenedor para
  capturar el código de salida si vuelve a morir, y suite relanzada a las 02:17.
- **Resultado:** corrida 3 (02:16:33–03:03:21, 46 min 47) **válida**: 350 pasa / 58 falla / 57 skip
  / 0 errores sobre 465; `docker events` registró 12 muertes del contenedor, todas `die exit=0`
  tras `kill signal=15` (los reinicios de la suite): el SUT no volvió a morir solo. Los 57 skips
  son condicionales al SUT (perfil por id no expuesto, token no JWT, libro con liquidez residual
  para el Dado de ep04), del tipo de H3-05. Las salidas de las corridas 1 y 2 quedan en
  el scratchpad de la sesión (`suite-b-abortada-sin-ws.out`, `suite-b-corrida2-invalida.out`
  y su CSV).
- **Referencias:** protocolo §3 paso 6.2; ADR-011; H3-04 (vía de la sonda).
