# Hallazgos de piloto-02a / piloto-02b

Numeración `H4-NN` (H3 fue piloto-01). Los de B van en el mismo archivo; se indica la celda.

## H4-01 — En modo headless, el CLI de A mata a los subagentes que sigan corriendo 600 s después del último turno del agente principal

- **Celda:** piloto-02a (A). **Componente:** harness A / ADR-027 D1.
- **Observado:** la etapa backend cerró con exit 0 y evento `fin` a las 22:32 con tres
  subagentes cortados a mitad de alcance; stderr: «Background tasks still running after
  600s; terminating. Set CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 to wait indefinitely»
  (CLI 2.1.241). El agente principal había terminado su turno diciendo que los tres
  «corren»; el CLI re-invoca al principal cuando termina cada subagente (9 `result` en
  una sesión), pero deja de esperar a los 600 s.
- **Por qué importa:** con ADR-027 el orquestador delega todo en subagentes; sin esta
  variable cada etapa de A puede cerrarse «completa» con trabajo cortado, y el orquestador
  de Python no lo distingue (exit 0). piloto-01 no lo sufrió porque el agente principal
  esperaba a sus subagentes dentro del turno.
- **Corrección:** `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` en `contenedor.ENTORNO["a"]`
  (commit `4ee5b51`). Asimetría declarada: es una variable sólo de A, que iguala el
  comportamiento al de B (`codex exec` espera a sus threads).
- **Estado:** corregido en la corrida (INT-02); pendiente ver que la continuación cierre la
  etapa con el índice de revisión.

## H4-02 — La sesión operadora mató a los dos orquestadores por «memoria baja» del host

- **Celdas:** las dos. **Componente:** procedimiento de operación.
- **Observado:** a las 21:22 la sesión de Claude Code que opera la corrida detuvo sus
  procesos en segundo plano (los dos orquestadores) por memoria baja del host; los
  contenedores `--rm` murieron con su cliente. 48 min de trabajo por celda cortados sin
  evento `corte` en el JSONL (SIGKILL).
- **Corrección:** los orquestadores se lanzan con `nohup` fuera del control de la sesión;
  el emulador Android de piloto-01 (450 MB) se detuvo durante la generación.
- **Estado:** corregido (INT-01 de las dos celdas).
