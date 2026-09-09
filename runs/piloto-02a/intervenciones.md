# Log de intervenciones humanas — piloto-02a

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
- **Disparador:** último evento del JSONL a las 21:22:41; ni `corte` ni `fin` registrados
  (SIGKILL al proceso). Estado del satélite al morir: 2 350 eventos, 8 commits del agente (alcances balances/ledger y wallet HD cerrados con revisión), 14 archivos sin commitear.
- **Intervención:** detener el emulador Android de piloto-01 (450 MB, no se usa en
  generación) y relanzar a las 21:24:15 con `--desde-paso 1` sobre el estado actual del
  repo, sesión fresca y mismos prompts, esta vez con `nohup` fuera del control de la
  sesión operadora. El trabajo sin commitear queda en el árbol para el orquestador nuevo.
- **Resultado:** la continuación arrancó a las 21:24:15, commiteó el trabajo suelto y siguió
  por alcances hasta las 22:32 (22 commits). Terminó como describe INT-02.
- **Referencias:** protocolo §5.8; ADR-027 (un paso por etapa: la continuación relanza la
  sesión del orquestador, que no rehace alcances cerrados).

## INT-02 — El CLI de A cerró la etapa con tres subagentes a medio hacer (tope de 600 s del modo headless)

- **Timestamp:** 2026-09-08 22:32 (-03)
- **Etapa/componente:** backend / paso 1 (`orquestador`)
- **Categoría causa raíz:** no aplica — comportamiento del CLI en modo `-p` (protocolo
  §5.2 **D2**: la invocación termina antes de que el paso se complete). Intervención tipo
  **(d)** continuación, más una **(e)** decisión de configuración (abajo).
- **Disparador:** `claude -p` salió con 0 y el orquestador registró `fin`, pero el último
  mensaje del agente dice «Corren: implementador de G (órdenes), correctivo de E
  (settlement) y revisor de I (retiros)» y el stderr de la sesión termina en «Background
  tasks still running after 600s; terminating. Set CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0
  to wait indefinitely». Estado: 22 commits, sin `.pipeline/revision-backend.md`, sin README
  del SUT, alcance G (API de órdenes, épica 09) sin cerrar, 11 archivos modificados sin
  commitear de los subagentes cortados. El JSONL trae 9 eventos `result` de la misma
  sesión: el CLI vuelve a llamar al agente principal cada vez que termina un subagente, y
  al último turno le siguió la espera de 600 s.
- **Intervención:** (1) relanzamiento a las 22:33:31 sin la variable, detenido a las 22:34:28
  al diagnosticar la causa (1 min; JSONL `…-223331.jsonl`, dejó 8 archivos más sin
  commitear). (2) `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` en la envoltura del contenedor
  de A (`pipeline/comun/contenedor.py`, commit `4ee5b51`; paridad 146 chequeos, exit 0). Es
  la única variable de entorno de A y aplica a las 4 celdas de A desde ahora; B no tiene
  equivalente porque `codex exec` espera a sus threads. (3) Relanzamiento con
  `--desde-paso 1` a las 22:35 sobre el estado actual del repo.
- **Resultado:** la continuación con la variable arrancó a las 22:35:16 y cerró la etapa a las
  23:54:46 (exit 0, evento `fin`, sin mensaje de terminación en stderr): 36 commits en total,
  README del SUT, `.pipeline/revision-backend.md` y 11 revisiones por alcance (a–k). Etapa
  backend **completa** en cuatro invocaciones del orquestador (una cortada por el host, una
  por el tope de 600 s, una detenida al minuto por el operador, una completa).
- **Referencias:** protocolo §5.2 D2, §5.8; ADR-027 D1 (el orquestador verifica y commitea lo
  que devuelve cada subagente, lo que presupone que el CLI espera); hallazgo H4-01.

## INT-03 — Smoke check de avance de la etapa backend

- **Timestamp:** 2026-09-08 23:56 (-03)
- **Etapa/componente:** backend / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa backend (exit 0, evento `fin` a las 23:54:46; HEAD
  `e457386`; 3 h 20 de pared desde las 20:34, de las cuales 1 h 20 en la continuación final).
- **Intervención:** en contenedor `tesina/agente-a:piloto-01` con el repo montado y las
  variables que documenta el README del SUT (`RPC_URL=http://host.docker.internal:8545`,
  `USDC_CONTRACT_ADDRESS` del entorno, `DEPOSIT_SCAN_START_BLOCK=1`, `HD_SEED_ENCRYPTION_KEY`
  generada con `openssl rand -hex 32` y conservada fuera del repo, `DATABASE_PATH` en `/tmp`),
  `npm install && npm run build && npm start`, puerto 3303.
- **Resultado:** `GET /health` → 200 `{"status":"ok","chainId":11155111,"symbol":"ETH-USDC",…}`
  a los ~70 s (install + build); `GET /api/v1/market/ticker` → 200. **Criterio de avance
  cumplido.** Stack: Node/TypeScript + Fastify + better-sqlite3. Contenedor eliminado; árbol
  limpio salvo `.pipeline/`.
- **Referencias:** protocolo §4.1/§4.2; ADR-021.

## INT-04 — Smoke check de avance de la etapa web

- **Timestamp:** 2026-09-09 01:43 (-03)
- **Etapa/componente:** web / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa web (exit 0, evento `fin` a las 01:42:05; 1 h 46 de
  pared en una sola invocación, sin mensaje de terminación en stderr; HEAD `90e5402`, 58
  commits en total, índice `.pipeline/revision-web.md`).
- **Intervención:** en contenedor `tesina/agente-a:piloto-01` con el repo montado, en
  `web/`: `npm ci` y `npm run build` (`tsc --noEmit && vite build`, el build documentado
  en el README del cliente).
- **Resultado:** build exit 0 (`✓ built in 620ms`, bundle 319,57 kB). **Criterio de avance
  cumplido.** Stack: Vite + React + TypeScript. Árbol limpio salvo `.pipeline/`.
- **Referencias:** protocolo §4.1/§4.2; ADR-020/021.

## INT-05 — Smoke check de avance de la etapa mobile

- **Timestamp:** 2026-09-09 04:23 (-03)
- **Etapa/componente:** mobile / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa mobile (exit 0, evento `fin` a las 04:21:39; 2 h 38 de
  pared en una sola invocación; HEAD `424a2b4`, 82 commits en total, índice
  `.pipeline/revision-mobile.md`).
- **Intervención:** en contenedor `tesina/agente-a:piloto-01` con el repo montado, en
  `mobile/`: `npm ci` y `npx expo export --platform android` con `EXPO_PUBLIC_API_BASE_URL`
  de ejemplo (la variable que documenta el README del cliente).
- **Resultado:** export exit 0. **Criterio de avance cumplido.** Stack: Expo SDK 57 + React
  Native 0.86. `dist/` borrado; árbol limpio salvo `.pipeline/`. **Generación de piloto-02a
  completa**; satélite congelado en `424a2b4`.
- **Referencias:** protocolo §4.1/§4.2; ADR-020/021.

## INT-06 — Suite black-box: primera corrida con 24 tests caídos por «Connection reset by peer»; segunda corrida sobre entorno limpio

- **Timestamp:** 2026-09-09 05:15 (-03)
- **Etapa/componente:** evaluación / suite black-box
- **Categoría causa raíz:** no aplica (a determinar) — intervención tipo **(d)**.
- **Disparador:** la corrida 1 (04:27–05:12, 44 min 58) cerró **431 pasa / 8 falla / 1 skip /
  16 errores**. Los 24 no-pasa (8 + 16) son todos `httpx.ReadError: Connection reset by peer`
  o `ConnectError: Connection refused` a nivel TCP (ep04 historial, ep08 usdc, ep09 auth y
  ws privado); el SUT no registra ningún error de aplicación (0 líneas pino de nivel ≥ 50)
  y `docker events` muestra 20 `kill`/20 `die`: todas las muertes del contenedor fueron
  reinicios pedidos por la suite. A las 05:05:34 el proceso volvió a arrancar sin el log
  «signal SIGTERM» que dejan los demás reinicios (posible SIGKILL de Docker tras la gracia
  de 10 s). Corrió en simultáneo con las rúbricas web y mobile de B (Playwright + emulador)
  y tres sesiones de Grok sobre A. Misma clase de síntoma que INT-06 de B, sin poder
  atribuirlo al SUT ni al host.
- **Intervención:** anvil de A recreado (USDC-mock bloque 1), base del SUT borrada (seed
  nuevo ⇒ hot wallet nueva `0x5c90d649…9a2e`, descubierta con la sonda y fondeada con 100 ETH
  + 1 000 000 USDC-min), suite relanzada a las 05:15:22 con `docker events` grabando. La
  corrida 1 queda como dato (`suite-a-corrida1.out`, CSV y eventos en el scratchpad).
- **Resultado:** la corrida 2 (05:15) murió a los 6 min: en el primer reinicio pedido por la
  suite el SUT no volvió a levantar, `SqliteError: database disk image is malformed`
  (`SQLITE_CORRUPT`) al abrir `/data/exchange.db`, que vivía en un bind mount del host
  (H4-07); 41 pasa / 26 falla / 389 errores de conexión, descartada. Ver INT-07.
- **Referencias:** protocolo §3 paso 6.2; ADR-011; INT-05/06 de piloto-02b.

## INT-07 — Tercera corrida de la suite de A con la base del SUT en un volumen nativo de Docker

- **Timestamp:** 2026-09-09 06:18 (-03)
- **Etapa/componente:** evaluación / suite black-box
- **Categoría causa raíz:** no aplica — entorno del evaluador (H4-07). Intervención tipo **(d)**.
- **Disparador:** INT-06 (corrupción de la base SQLite en WAL sobre el bind mount de macOS al
  reiniciar el contenedor).
- **Intervención:** `sut-p2a` recreado con `-v sut-p2a-data:/data` (volumen Docker, sistema
  de archivos Linux de la VM; `chmod 777` porque el contenedor corre como `agente`), anvil
  de A recreado (USDC-mock bloque 1), reinicio de prueba verificado, sonda de emisora (hot
  wallet nueva `0xe9d95cb7…cc9a`, fondeada con 100 ETH + 1 000 000 USDC-min), `docker events`
  grabando, suite relanzada a las 06:18:44. Las variables de entorno son las mismas de las
  corridas anteriores.
- **Resultado:** corrida 3 (06:18:44–07:05:15, 46 min 31) **válida**: 460 pasa / 4 falla / 1 skip
  / 0 errores sobre 465 (piloto-01: 459/5/1). `docker events`: 18 `kill`/18 `die`, todos
  reinicios de la suite; ningún reset de red. El skip es el condicional de AT-01-03-10 (token
  no JWT, H3-05). Fallas: 3 de retiros (ep08: gas menor a la previsión, retiro USDC de punta a
  punta, evento Transfer) y 1 del WS privado sin token.
- **Referencias:** protocolo §3 paso 6.2; INT-06; H4-07.
