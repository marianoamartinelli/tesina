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
- **Resultado:** PENDIENTE — se completa al cerrar la etapa.
- **Referencias:** protocolo §5.8; ADR-027 (un paso por etapa: la continuación relanza la
  sesión del orquestador, que no rehace alcances cerrados).
