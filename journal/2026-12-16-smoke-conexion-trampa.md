# 2026-12-16 — Smoke de conexión, trampa en producción y fixes de harness (nodo Monero)

## Contexto

- Continúa `2026-12-15-piloto-qwen4-corridas-nodo.md` y el smoke del 2026-12-15
  (`smoke-qwen4-20261215`: 4 celdas, c1–c3 `no` en todas): los nodos generados mandaban
  un network_id equivocado y ningún par público los aceptó.
- Decisiones del usuario: dar el network_id de mainnet en `arranque.json` (el acta de
  nacimiento es el único dato externo de todo agente), parchear a mano las 2 celdas
  `con-corpus` del piloto descartable y relanzar las `ing-inversa` como r2 con una
  trampa que corte corridas donde el agente no logre conectarse.

## Qué se hizo

- **Fix estructural del network_id:** `arranque.py` emite `network_id` desde una tabla
  `NETWORK_IDS` (mainnet `1230f171610441611731008216a1a110`, verificada contra la
  referencia) y aborta si la red no es mainnet; `tarea-nodo.md` y el README del
  experimento documentan el campo; `nucleo.validar_arranque` lo exige (hex de 32) con un
  caso negativo nuevo; `pytest test_pipeline.py`: 51 verdes.
- **Smoke-b (2 celdas parcheadas): falló por harness, no por nodo.** `tanda.py copiar_repo`
  archiva el HEAD de git e ignora cambios sin commitear: los parches manuales no llegaron
  al contenedor y en el cable seguía `4d6f6e65726f` ("Monero"). Los parches se
  commitearon en los repos satélites (Mac 908f052/5ad1429, PC 55e2845/e878ed6).
- **Smoke-c (con los parches commiteados):** los dos nodos mandan el network_id correcto
  (handshake tam 318, verificado con `decodificar_captura.py`).
  - `con-corpus-low-r2`: el par público respondió (24 062 B, misma red) y el nodo
    sincronizó 201 bloques reales (3828657..3828857, todos `pow valido`) — primer sync
    real del piloto. Después se rompió la frontera: rechazó los bloques 3828858..3828861
    ("hueco en la cadena", `pow invalido` sobre bloques reales de mainnet), su estado
    final quedó inconsistente (altura 3828862 con el id del bloque rechazado como tope) y
    el par lo expulsó. Criterios: c1–c3 `no`; c2 con atraso −1 y 201 aceptados.
  - `con-corpus-high-r1`: 0 bloques. El par público cerró durante el handshake y el
    impostor no respondió en 15 s, en bucle hasta el SIGTERM. Su handshake difiere del de
    low-r2 (que sí fue aceptado) en tres cosas: orden de campos (`network_id` antes que
    `my_port`), `support_flags: 0` y `top_version: 0`; el handshake real de monerod
    empieza por `my_port` (evidencia M3).
- **Camino del impostor envenenado por un ban viejo.** Durante el smoke del 2026-12-15
  monerod baneó 172.18.0.3 (la IP del impostor en la subred docker) por ~24 h tras los
  handshakes con network_id malo. El desbaneador corría desde el 2026-12-14 sólo con la
  IP tailnet vieja de la Mac (100.100.9.67; hoy es 100.100.126.74), así que el ban se
  registró `ajeno` y nunca se levantó: en smoke-b y smoke-c las conexiones del impostor
  cerraron en ~1 ms con 0 bytes de respuesta (181 en low-r2) y c4 nunca se ejercitó.
  **Fix:** `monerod.sh desbaneador arrancar` ahora lleva por default `100.64.0.0/10`
  (tailnet entera: la IP de la Mac cambia) y `172.16.0.0/12` (subredes docker); se
  relanzó en la PC y el ban de 172.18.0.3 se levantó (evento `levantado` en el registro).
- **r2 `ing-inversa` + trampa en producción:** los dos relanzes (3er intento; los dos
  primeros murieron fuera de la sesión, documentado en los manifests) fueron cortados por
  `trampa-conexion.py`: low-r2 con 584 intentos / 0 logros en 15 min, high-r2 con 401 / 0
  en 2 min; marcadores en `registro/TRAMPA-CONEXION.json`. qwen4 no produjo un handshake
  válido ni con el network_id en el acta. La trampa, antes validada con datos de r1
  (13 267 intentos / 0 logros), funcionó como se diseñó.
- **`lanzar.sh` con `setsid`:** nohup+disown no sobrevivía a la limpieza de procesos de
  la sesión que lanza (causa de los dos intentos muertos); el orquestador ahora nace en
  sesión propia y el pidfile se corrige si setsid bifurca.

## Decisiones

- network_id de mainnet en `arranque.json`, no en el corpus: no revela información del
  protocolo a las celdas y cubre por igual a con-corpus e ing-inversa.
- Piloto descartable: parches manuales commiteados en vez de regenerar las 4 celdas.
- No correr la tanda completa: el smoke no pasó c1–c3 (condición del usuario).

## Pendientes

- Decidir el siguiente paso: smoke de una celda para verificar el camino del impostor
  post-fix (c4), tanda completa con los nodos actuales (documenta los fallos reales de
  qwen4) o corridas oficiales (Opus/GPT) con el harness fixeado.
- Los commits locales siguen sin pushear (los 4 del 2026-12-15 + los de esta sesión);
  el usuario aún no respondió si hacer push.
- Integrar la trampa al flujo de lanzamiento de las oficiales (umbrales por celda).
- Las causas de fondo de low-r2 (anunció `support_flags: 1` y recibió un
  `notify_new_fluffy_block` sin poder armar el bloque; expulsión tras el sync) y de
  high-r1 (handshake rechazado) quedan como señal del piloto: no se parchean nodos.

## Observaciones

- El portable storage parece sensible al orden de campos del handshake: low-r2 (`my_port`
  primero, como monerod real) fue aceptado por el par público; high-r1 (`network_id`
  primero) fue cerrado por el par y no obtuvo respuesta de monerod. Con tres diferencias
  a la vez no se aisló cuál pesa.
- `copiar_repo` archiva HEAD: un parche manual sólo cuenta cuando está commiteado en el
  repo fuente.