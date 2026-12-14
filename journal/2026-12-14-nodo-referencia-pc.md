# 2026-12-14 — Nodo de referencia en la PC (M2)

## Contexto

- **Hito:** M2 (nodo de referencia sincronizado en la PC), experimento de ADR-034.
- Sesión de asistencia con fx (Mac). Se pidió dejar la PC configurada para que corra el
  nodo de referencia.

## Qué se hizo

- **Acceso:** la PC (`monster`, Windows) no tenía SSH habilitado (22/3389/5985 cerrados,
  sólo 445 abierto). El equipo de trabajo es `wsl2-ubuntu`, un nodo de tailnet que es el
  WSL2 de la misma PC (100.100.126.74), alcanzable por SSH con clave desde la Mac.
  Tailscale SSH no sirve como servidor en Windows (sólo Linux y macOS).
- **Repo en la PC:** clonado por HTTPS (el repo es público) + rsync del trabajo sin
  commitear (`experimento-monero/`, journal del 2026-12-01, README/ROADMAP modificados);
  el árbol quedó idéntico al de la Mac.
- **Imagen:** `PLATAFORMAS=linux/amd64 construir-monerod.sh` en la PC →
  `tesina/monerod:v0.18.5.4` (sha256:a6a70170…); firma de binaryFate verificada y
  SHA-256 de los tarballs coincidente con el `hashes.txt` firmado.
- **Nodo:** `monerod-mainnet` con `RED_MONEROD=host`, `--prune-blockchain
  --sync-pruned-blocks`, `--restart unless-stopped`, volumen `monerod-mainnet-datos`.
  P2P `0.0.0.0:18080`, RPC restringido `0.0.0.0:18089`, RPC completo sólo
  `127.0.0.1:18081`.
- **Desbaneador:** corriendo con `IPS_DESBANEAR=100.100.9.67` (IP de tailnet de la Mac);
  registro en `~/monero-referencia/registro/monerod-mainnet-desbaneador.jsonl`.
- **Verificado desde la Mac:** 18080 y 18089 alcanzan por tailnet, 18081 cerrado desde
  afuera, y `rpcmonero.py estado` responde.
- **IP de origen medida:** en modo `puertos` (default), Docker NAT-ea toda conexión
  entrante a `172.17.0.1` (gateway del bridge); en modo `host`, monerod ve `100.100.9.67`
  (la IP real de la Mac). El nodo se reinició en modo `host` y retomó la sincronización
  desde la altura 87 197 sin perder datos.
- **Sincronización:** 89 000 de 3 827 966 bloques (~2 %) a los 5 min de arrancar, con
  ~11 pares salientes en sincronía.

## Decisiones tomadas

- El equipo de la PC para los workloads es `wsl2-ubuntu` en la tailnet (decisión del
  tesista). La Mac lo alcanza directo: no hicieron falta los pasos de red espejada,
  portproxy ni firewall de Windows del README para el acceso de la Mac. Los nodos
  públicos no alcanzan la PC (sin reenvío de puertos): el experimento no lo necesita.
- `RED_MONEROD=host` para el nodo de referencia en la PC: monerod ve la IP de origen
  real, que es la que desbanea el desbaneador.

## Pendientes

- Esperar que termine la sincronización (cierra M2).
- M3: verificar en la red principal lo que regtest no cubre (dificultad real, los 7
  hechos pendientes de la clave de planes, una sesión del agente por familia en su
  contenedor).
- Para el harness: `MONERO_REF_P2P=100.100.126.74:18080`.
- Si cambia la IP de tailnet de la Mac, actualizar `IPS_DESBANEAR` del desbaneador.
- Memoria: `basalt` (Qwen4-35B) ocupa ~19 de 23 GB en la misma máquina; monerod pasó de
  220 a 417 MiB en los primeros minutos de sincronización. Si aprieta, decidir si se
  para `basalt` durante la sync o se sube el swap (hay 6 GB).

## Observaciones para el meta-análisis

- El NAT de los puertos publicados de Docker esconde la IP de origen real: en modo
  `puertos`, todas las conexiones entrantes (incluidas las de la tailnet) llegan a
  monerod como `172.17.0.1`, y un bloqueo de esa IP afectaría a todas las corridas a la
  vez. El README ya advertía del caso NAT, pero no contemplaba la tailnet como camino de
  entrada; se resolvió con red de host.
- `estado` informaba `salientes: 0, entrantes: 0` mientras el log y `get_connections`
  mostraban la sincronización activa con ~11 pares: los campos del RPC parecen no
  contar lo que se espera (o llegan tarde); para medir conectividad conviene
  `get_connections`.