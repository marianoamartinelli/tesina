# 2026-12-15 — Cierre de M2: nodo de referencia sincronizado

## Contexto

- **Hito:** M2 (nodo de referencia sincronizado en la PC), experimento de ADR-034.
- Continúa la entrada del 2026-12-14 (configuración del nodo en la PC). Sesión de
  asistencia con fx (Mac): monitoreo de la sincronización hasta el cierre y verificación.

## Qué se hizo

- La sincronización de mainnet cerró el 2026-12-15 cerca de las 09:49 UTC: esa es la
  hora de la última línea de progreso `Synced` del log de monerod (el log no registra una
  línea del 100 %). Arrancó el 2026-12-14 19:56 UTC (`Pruning blockchain...`): duración
  ~13 h 53 min, con un reinicio intermedio por el cambio de RAM de la VM (entrada del
  2026-12-14); la reanudación desde el volumen no perdió altura.
- Estado final verificado: altura 3 828 508 = objetivo, `sincronizado: true`, tope
  `6fb84e97b30ceabb6ddea12cdc96f18eb778959188fb0aeff4d809bee1ba5518`, BD
  118 111 600 640 bytes, pruning activo, monerod en reposo (~0 % de CPU, 1.9 GiB RAM).
- Los 4 contenedores llevan ~17 h sin reinicios desde el cambio de RAM.
- Ritmo: ~16 700 bloques/min en los primeros minutos y ~2 500-3 200 bloques/min el resto
  (142 815 líneas `Synced` en el log); promedio ~3 200/min en el tramo observado por el
  watcher (32.5 % → 100 %).
- Desbaneador: 4 bloqueos `ajeno` de pares públicos (172.105.43.85, 45.159.144.211,
  138.197.46.235, 217.20.120.47; 24 h cada uno, último 04:14 UTC); ninguno de la IP de
  la Mac (100.100.9.67).
- Documentación al día: M2 marcado `[x]` en el ROADMAP; «Estado del proyecto» del README
  y sección «Estado» de `experimento-monero/README.md` actualizados.

## Decisiones tomadas

- Ninguna estructural. La combinación `RED_MONEROD=host` + desbaneador con la IP de
  tailnet de la Mac quedó verificada en la entrada del 2026-12-14.

## Pendientes

- M3: dificultad real contra la referencia, los 7 hechos pendientes de la clave de
  planes y una sesión mínima del agente por familia en su contenedor.
- Para el harness: `MONERO_REF_P2P=100.100.126.74:18080`.
- Corregir el mapeo del campo `podada` en `monerod.sh estado` (ver observaciones).

## Observaciones para el meta-análisis

- La sync de mainnet podada llevó ~14 h, mucho más que la estimación inicial (2.5-4 h):
  el ritmo cayó del orden de 16 700 a ~2 500 bloques/min durante la noche. Para
  planificar: presupuestar ~un día por sincronización completa. Un reinicio de la VM
  reanuda desde el volumen sin perder altura.
- Tailscale SSH entró en modo check (~23:44 UTC del 14): todas las conexiones SSH nuevas
  desde la Mac quedaron esperando re-autenticación y el monitoreo por SSH se cortó ~8 h
  (se restableció el 15 ~13:29 UTC, tras re-autenticar el tesista). El RPC restringido
  por tailnet (18089) no depende de SSH y permitió seguir midiendo: el watcher se cambió
  a consultas HTTP. Lección: el monitoreo del nodo no debería depender de SSH.
- El campo `podada` de `monerod.sh estado` siempre da `null`: `get_info` no expone un
  campo que el script mapee. El pruning está activo (lo confirma el log), pero ese dato
  del script no sirve.
- El log avisa cada hora «No incoming connections»: esperable sin reenvío de puertos.
  Con el harness corriendo habría conexiones entrantes (las corridas salen de la Mac).
- La Mac durmiéndose congela el monitoreo local; el nodo de la PC no se enteró en ningún
  momento. Memoria justa al convivir basalt + monerod: 26 de 31 Gi en uso, 678 Mi de swap.