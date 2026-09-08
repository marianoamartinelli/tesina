# Log de intervenciones humanas — piloto-01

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

## INT-01 — Smoke check de avance de la etapa backend

- **Timestamp:** 2026-09-07 23:28 (-03)
- **Etapa/componente:** backend / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (procedimiento del protocolo §4.2, ADR-021)
- **Disparador:** cierre de la etapa backend (3 pasos, exit 0, evento `fin` a las 23:27:31;
  2 h 19 min de pared; 27 commits del agente).
- **Intervención:** en contenedor `tesina/agente-a:piloto-01` con el repo montado y las
  variables que documenta el README del SUT (`RPC_URL=http://host.docker.internal:8545`,
  `USDC_CONTRACT_ADDRESS` del entorno, `START_BLOCK=1`, `WALLET_ENCRYPTION_KEY` generada
  con `openssl rand -hex 32` y conservada fuera del repo, `DB_FILE` en `/tmp`),
  `npm run build && npm start`, puerto publicado 3301.
- **Resultado:** build exit 0; `GET /health` → 200 `{"status":"ok","service":
  "cex-exchange-backend","symbol":"ETH-USDC",…}` a los 2 s; `GET /api/v1/health` → 200;
  log de arranque «escuchando en http://0.0.0.0:3000 (chainId 11155111, par ETH-USDC)»;
  `GET /api/v1/market/ticker` responde con libro vacío. **Criterio de avance cumplido.**
  Contenedor eliminado; `git status` del repo sin residuos (sólo `.pipeline/`, que es el
  handoff).
- **Referencias:** protocolo §4.1/§4.2; ADR-021.

## INT-02 — Corte de la etapa web por límite de la suscripción de Claude (continuación §5.8)

- **Timestamp:** 2026-09-08 00:45:32 (-03)
- **Etapa/componente:** web / paso 2 (`revisor`)
- **Categoría causa raíz:** no aplica — corte por rate limit del proveedor (protocolo §5.8:
  disparador **D2**, intervención tipo **(d)**)
- **Disparador:** a los 8 min del paso 2 (64 turnos del revisor, con subagentes abiertos)
  el stream emitió `rate_limit_event` con `status: rejected`, `rateLimitType: five_hour`,
  `overageDisabledReason: out_of_credits`, `resetsAt` 02:00 (-03); un minuto después seis
  `result` con `is_error: true` y texto «You've hit your session limit · resets 5am (UTC)»
  (el del thread principal con 64 turnos y cinco de subagentes con 1 turno); `claude -p`
  salió con 1. El orquestador tomó el snapshot del paso 2 (229 archivos) y registró
  `corte: codigo_salida_no_cero`. `.pipeline/revision-web.md` no llegó a escribirse. La
  ventana venía al 90 % desde las 00:14 y al 99 % a las 00:42: la sesión del operador
  (esta misma, Claude Code) y el agente comparten la suscripción. Ninguna corrección al
  agente.
- **Intervención:** re-invocar el orquestador con `--etapa web --desde-paso 2` a las
  02:03 (-03), sobre el estado actual del repo satélite, sesión fresca y los mismos prompts
  (el paso 1 queda registrado como `paso_omitido`).
- **Resultado:** la continuación arrancó a las 02:03:35 con sesión fresca (`paso_omitido`
  para el paso 1): revisor completo a las 02:24:04 (224 turnos, `revision-web.md` de
  25 KB) y pase correctivo completo a las 02:49:44 (exit 0, evento `fin`). Etapa web
  **completa** en dos invocaciones del orquestador; 1 corte por rate limit.
- **Referencias:** protocolo §5.8; ADR-025 D3; checklist H6 ítem 19c (primer corte de A
  medido); hallazgo H3-03.

## INT-03 — Smoke check de avance de la etapa web

- **Timestamp:** 2026-09-08 02:50 (-03)
- **Etapa/componente:** web / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (procedimiento del protocolo §4.1, ADR-020/021)
- **Disparador:** cierre de la etapa web (paso 3 exit 0, `fin` a las 02:49:44; 17 commits
  del agente en la etapa, 44 en total).
- **Intervención:** `npm run build` en `web/` dentro del contenedor `tesina/agente-a:piloto-01`
  con el repo montado (el build de producción que documenta `web/README.md`).
- **Resultado:** `✓ 90 modules transformed … ✓ built in 593ms`, exit 0. **Criterio de avance
  cumplido.** Sin residuos en el repo (`dist/` ya existía y está ignorado).
- **Referencias:** protocolo §4.1; ADR-020; ADR-021.

## INT-04 — Smoke check de avance de la etapa mobile

- **Timestamp:** 2026-09-08 04:42 (-03)
- **Etapa/componente:** mobile / procedimiento de avance de etapa
- **Categoría causa raíz:** no aplica (procedimiento del protocolo §4.1, ADR-020/021)
- **Disparador:** cierre de la etapa mobile (3 pasos, exit 0, `fin` a las 04:41:53; 17
  commits del agente en la etapa, 61 en total; árbol de trabajo limpio salvo `.pipeline/`).
- **Intervención:** `npx expo export --platform android` en `mobile/` dentro del contenedor
  `tesina/agente-a:piloto-01` con el repo montado.
- **Resultado:** `Exported: dist` (bundle `entry-….hbc` de 3,6 MB), exit 0. **Criterio de
  avance cumplido.** Fin de la generación: las tres etapas completas.
- **Referencias:** protocolo §4.1; ADR-020; ADR-021.
