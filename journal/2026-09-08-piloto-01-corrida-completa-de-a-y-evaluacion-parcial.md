# 2026-09-08 — piloto-01: la corrida completa del harness A, y la evaluación hasta donde llegó el saldo del juez

- **Hito:** H6. Corrida **piloto-01** (descartable), la primera con la **spec completa** y
  `effort xhigh`: harness A con RAG. Pedida por el tesista el 2026-09-07 a la noche
  («totalmente gestionada por vos») y operada de forma autónoma por Claude Code desde las
  21:08 hasta la mañana siguiente. Registro completo en `runs/piloto-01/` (manifest §1–6,
  intervenciones INT-01..04, hallazgos H3-01..06, resultados, logs).

## Qué se hizo

**Arranque.** Las puertas de entrada se verificaron en el momento (paridad 146 chequeos
sobre `aa81dc9`, smoke de la suite 40 passed, anvil con el digest pinneado, `claude -p`
autenticando dentro de la imagen), el satélite se creó con `crear-repo-satelite.sh`
(`d42ae1a`, 74 archivos de spec) y el manifest §1–4 se commiteó antes de que el agente
ejecutara nada (`0dbef01`).

**Generación: 7 h 33 de pared, USD 704,07 nativos, 61 commits del agente, 47 consultas al
corpus.** Backend 2 h 19 (Node/TypeScript + SQLite; 33 consultas al corpus), web 3 h 21
—de las cuales 1 h 18 esperando el límite de 5 h de la suscripción—, mobile 1 h 52 (Expo
SDK 57). Los tres smokes de avance pasaron a la primera (`GET /health` contra el nodo,
`vite build`, `expo export`). Ninguna intervención de las categorías 1–8: el agente no se
bloqueó, no preguntó, no se desvió. La única intervención real fue la continuación por rate
limit del revisor web (INT-02, §5.8): el CLI de A no pausa, emite `rate_limit_event
rejected` y un `result` con `is_error: true`, y sale con 1; el orquestador tomó el snapshot
y `--desde-paso 2` repuso el paso a las 02:03 con sesión fresca (H3-03; cierra el ítem 19c
de la checklist). El tesista había pedido un despertador para esa hora porque la sesión
operadora comparte la ventana de 5 h con el agente: fue exactamente lo que cortó.

**Evaluación, hasta donde llegó el saldo.** Completos: black-box **459 pasa / 5 falla / 1
skip** sobre 465 (26 min 50; las 3 fallas de retiros son `FAILED/TX_REVERTED` sin pasar
por `BROADCAST`, las 2 del WebSocket privado son `UNAUTHENTICATED` en rechazo y heartbeat;
el skip es el condicional a JWT de AT-01-03-10, H3-05); rol revisor **27 PASA / 9 FALLA**
con censo de 81 puntos, 11 discrepancias del censo arbitradas y los 36 criterios idénticos
entre pasadas; alucinaciones **1 hecho, 5 ocurrencias en 1 539 candidatos** (EIP-55 con
«tres formas canónicas», C6), otra vez con la pasada 2 en cero y el arbitraje decidiendo
por la 1 (H2-09); métricas estáticas **44 698 loc** (17 662 + 11 370 + 15 666). A las
05:36 Grok Build devolvió `402 … usage balance exhausted` a las cuatro sesiones en vuelo
(white-box p1 y p2, rúbrica web p1, rúbrica mobile p1): **white-box y las dos rúbricas
quedan sin correr** (H3-06). Las pasadas cortadas quedaron apartadas en `*-fallida-402/`
y se repiten enteras.

**Capturas.** Con el SUT congelado sirviendo en contenedores (backend 3301, web 4301,
Metro 8081 + emulador con Expo Go 57.0.9), se recorrieron los escenarios críticos en los
dos clientes con un usuario fondeado on-chain: login, mercado con orderbook, LIMIT maker,
MARKET con fill y fee, balances con bloqueado, dirección de depósito, retiro confirmado con
hash; y en mobile la misma orden colocada desde la web aparece abierta. 19 capturas, en el
artifact «Corrida piloto-01».

**Herramientas nuevas.** `analisis/tablas.py` (escrito por un subagente) regenera desde los
JSONL y CSV primarios las tablas de resultados, la concordancia y los fragmentos §5/§6 del
manifest; reproduce exactos los 173 campos publicados de la pre-piloto-2, y en el camino
mostró que los tokens de §5 de A se leían del segmento equivocado (H3-02): el total de
sesión es `modelUsage`, y con ese criterio pre-piloto-2a subcontó 2,5× la entrada cacheada
y 9,4× la salida (el costo era correcto).

## Reanudación (10:36–12:10): el saldo repuesto, y un segundo tope que no era el saldo

El tesista repuso el saldo de Grok a las 10:30 («terminemos con la celda»). Se relanzaron en
paralelo white-box p1 y p2, rúbrica web p1 y rúbrica mobile p1. **White-box cerró completo:
56/56 PASA en las dos pasadas** (19,8 y 16,6 min), 0 discrepancias, arbitraje trivial,
`veredicto-final.yaml` validado con `--final`. **Rúbrica mobile p1: 80 PASA / 0 FALLA / 14
NO_EVALUABLE** sobre 94 (83,5 min, 147 evidencias). **Rúbrica web p1: 77 PASA / 0 FALLA / 2
NO_EVALUABLE** (AT-10-06-14, AT-10-06-16) sobre 79 (90,5 min, 100 evidencias). Sobre la spec
completa las rúbricas tardan 5–7× (web) y 2× (mobile) lo que tardaron en el universo
reducido.

La pasada 2 de mobile, lanzada a las 12:00, murió en el primer evento: `Not signed in`. El
`auth.json` del host tiene `expires_at` del 7 a las 08:46 UTC; las sesiones venían renovando
en memoria con el `refresh_token`, que la copia de sólo lectura nunca persiste, y algo en
la reposición del saldo lo invalidó para sesiones nuevas (la web p1, viva desde las 10:36,
terminó sin problema). Es **H3-07**: el runner debería verificar la sesión antes de arrancar
y el contrato de operación debería exigir `grok login` vigente por tanda. El tesista decidió
**parar acá**; quedan pendientes las pasadas 2 de web y mobile y sus arbitrajes.

## Decisiones tomadas

- Los tokens de A en §5 salen de `modelUsage` (un `result` por sesión), no de `usage`.
- Las pasadas de Grok cortadas por el 402 no se completan a mano: se apartan y se repiten.
- La dirección emisora se obtiene por vía black-box (retiro sonda) y no descifrando el seed
  del SUT (H3-04).
- Los JSONL de la corrida se archivan comprimidos en `runs/piloto-01/logs/` (17 MB),
  cumpliendo la regla 4 de `runs/README.md` que la pre-piloto-2 no había aplicado.
- Las pasadas de rúbrica sin segunda pasada ni arbitraje se publican marcadas como
  «sólo pasada 1» y no como veredicto de registro.

## Pendientes (del tesista)

1. **Cerrar la evaluación de piloto-01:** `grok login` en el host y relanzar
   `agente-instrumentos/correr.py --instrumento rubrica-{web,mobile} --pasada 2` con el
   entorno de §6 del manifest (los contenedores `sut-p1`, `web-p1`, `metro-p1` y el emulador
   quedaron arriba), después los dos arbitrajes, `tablas.py --formato yaml` para §6 y el
   redeploy del artifact. Y el **saldo de Grok para H8** (~40 sesiones más largas que
   estas: las rúbricas completas tardan 84–90 min por pasada): los tres caminos de H2-07
   siguen abiertos.
2. **Sesión operadora y agente en la misma suscripción:** o una suscripción aparte para
   operar, o correr la generación sin operador activo en la misma ventana.
3. **`piloto-02`** (smoke de B) o pasar a H7 con lo medido en pre-piloto-2b (ítems 2 y 22).
4. Re-pre-registrar `rol-revisor.md` (RV-07 falló otra vez; H-26) y fijar el contrato de
   arranque de H8: emisora (H3-04), variable de URL y Expo Go del mobile (H2-11),
   excepción del skip condicional (H3-05).

## Observaciones de método

- **El costo por celda completa a `xhigh` fue USD 704, contra los ≈ 700 que ADR-025 D3
  proyectó a `high` sobre el universo reducido.** La proyección acertó por la magnitud,
  no por el mecanismo: 3,9× de código y 4,2× de costo respecto de la pre-piloto-2a.
- **Tres topes ajenos al agente en la misma corrida:** la ventana de 5 h de la suscripción
  (compartida con el operador), el pool de Grok y el vencimiento del token de Grok. Ninguno
  depende de la calidad del agente y los tres cortan la corrida; el protocolo los absorbe
  (§5.8, regla del runner) pero el calendario de H7/H8 no.
- El operador se equivocó dos veces con el emulador por dar por hecho el estado de la
  pantalla (taps que cayeron en otra app; un «Salir» tapado por el overlay de Expo): la
  verificación por captura antes de cada acción evitó registrar datos falsos. Mismo
  patrón que H2-11.
- Toda cifra de este journal y del artifact sale de `tablas.py` o de un archivo primario;
  nada se tipeó de memoria.
