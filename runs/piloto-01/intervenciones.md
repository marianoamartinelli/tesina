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
