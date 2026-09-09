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
- **Resultado:** PENDIENTE — se completa al cerrar la etapa.
- **Referencias:** protocolo §5.2 D2, §5.8; ADR-027 D1 (el orquestador verifica y commitea lo
  que devuelve cada subagente, lo que presupone que el CLI espera); hallazgo H4-01.
