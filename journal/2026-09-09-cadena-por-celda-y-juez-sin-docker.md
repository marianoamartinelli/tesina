# 2026-09-09 — Una cadena por celda; el juez no toca la infraestructura

**Contexto:** H6 (piloto-02 cerrada), correcciones antes de H7. Sesión con Claude Code a
pedido del tesista: «la blockchain no puede ser compartida entre las dos celdas; debe ser
aislada para cada prueba», y la base del SUT «no puede corromperse al reiniciar;
almacenamiento propio del contenedor».

## Qué pasó en piloto-02 (fuentes)

- Generación: A y B corrieron en paralelo contra el mismo `suite-at-anvil` (:8545) y el
  mismo USDC-mock, porque el prompt de etapa fija `http://host.docker.internal:8545` y la
  envoltura del contenedor resolvía ese nombre al host (`--add-host … host-gateway`).
  Manifests §3 de las dos corridas.
- Evaluación de A: el juez, con `docker` en su sesión, ejecutó `docker stop anvil-p2a`
  (10:48:57 -03) y `docker start anvil-p2a` (10:51:35 -03) en la rúbrica web, pasada 2,
  sección HU-10-06, para simular el «nodo RPC apagado» de AT-10-06-09. anvil guarda el
  estado en memoria: la cadena volvió al bloque 0 con el SUT indexado hasta el 7940, y tres
  filas de la rúbrica mobile quedaron NO_EVALUABLE. Detalle en H4-08 de
  `runs/piloto-02a/hallazgos.md`; `docker inspect anvil-p2a` confirma el `StartedAt`.

## Qué cambió

- `evaluacion/suite-at/entorno/levantar-cadena.sh <celda> <puerto>`: crea `anvil-<celda>`
  en la red `red-<celda>` con alias `host.docker.internal`, despliega el mock
  (`desplegar-usdc.py --celda`) y escribe `entorno-<celda>.env`. Se niega si el contenedor
  existe; sólo `--destruir` lo borra. Si falla a medias, limpia.
- `pipeline/comun/contenedor.py`: la envoltura lleva `--network red-<celda>` y ningún
  `--add-host`; `verificar_cadena` corta antes de invocar al CLI si el anvil de la celda
  no está corriendo en esa red (lo llama `nucleo.ejecutar_paso`). El prompt no cambia.
  `verificar_paridad.py` chequea la nueva forma: 146 chequeos, exit 0.
- `servir-sut.sh` exige `entorno-<celda>.env`, `anvil-<celda>` corriendo y un env del SUT
  que apunte a `host.docker.internal:8545`; el contenedor entra a `red-<celda>`.
  `correr-suite.sh` toma las `EVAL_*` del `.env` de la celda y graba también los eventos
  del anvil: uno solo anula la corrida.
- `evaluacion/runtime_evaluador.py`: `preparar_bin_juez` pone `bin/` al frente del PATH
  con un `docker` que sale 1, `DOCKER_HOST` a un socket inexistente y envolturas para
  `SUITE_CMD_REINICIO_SUT` / `CMD_RELANZAR_APP` / `CMD_LOG_BACKEND` cuando son `docker …`
  (el juez reinicia el SUT y lee su log, nada más). El `inicio` del JSONL registra PATH y
  `DOCKER_HOST`. Briefings web, mobile y white-box: la cadena es de sólo lectura; las filas
  de «nodo RPC apagado» van a otro instrumento (ADR-031, propuesto).
- Contrato del entorno, §«Reglas de aislamiento» (tres reglas); protocolo §3 paso 6.1 las
  remite; plantilla de manifest §3 con `contenedor: anvil-<celda>`; `pipeline/README.md`;
  H4-07 y H4-08 actualizados; `.gitignore` para `entorno*.env` y `usdc-mock*.address`.

## Verificado

- Con contenedores reales (`anvil-prueba-cadena`, `tesina/agente-base:piloto-01` en
  `red-prueba-cadena`): `host.docker.internal` resuelve a la IP del anvil y `eth_chainId`
  da 11155111; con `--add-host … host-gateway` presente, `/etc/hosts` gana y el nombre
  vuelve al host. Segundo `levantar-cadena.sh` se niega; `--destruir` deja todo limpio.
- `correr.py --dry-run` (rubrica-web): PATH empieza por `<dir-trabajo>/bin`,
  `SUITE_CMD_REINICIO_SUT` y `CMD_LOG_BACKEND` apuntan a las envolturas; `docker ps` en ese
  entorno sale 1 con el mensaje; el `docker` real por ruta absoluta falla por el socket.

## Pendientes

- ADR-031 (otro agente): instrumento para las filas de «nodo RPC apagado» (AT-10-06-09,
  AT-11-06-12, AT-11-06-24).
- Los contenedores `*-p2a` / `*-p2b` siguen vivos con el esquema viejo (host-gateway y
  puertos 8547/8546); no se tocaron.
- `anvil-p2b` también tiene un `StartedAt` posterior a su creación; no se investigó quién.

## Observaciones para el meta-análisis

- El juez eligió `pause` en la pasada 1 y `stop`/`start` en la pasada 2 para la misma fila:
  con la infraestructura al alcance, la variabilidad entre pasadas incluye el daño que cada
  una le hace al entorno. Quitar la herramienta es más barato que pedir prudencia en el
  briefing.
