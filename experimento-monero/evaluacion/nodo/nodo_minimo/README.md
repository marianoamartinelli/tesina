# Nodo mínimo

Nodo de Monero de sólo lectura que cumple el contrato de
[`../../../README.md`](../../../README.md) («Contrato del nodo generado»). Sirve para probar
el harness de evaluación de punta a punta y para mostrar que la tarea se puede hacer con
las mismas restricciones que el agente: Python 3.13 de `tesina/monero-nodo:nodo-01`,
biblioteca estándar y `randomx_native`. No es un entregable del experimento ni se monta en
el contenedor del agente.

```bash
cd experimento-monero/evaluacion/nodo/nodo_minimo
python3 -m nodo --arranque RUTA --par HOST:PUERTO [--par ...] --salida DIR [--dificultad-fija N]
```

`--dificultad-fija` es sólo para regtest con `--fixed-difficulty`; no es parte del contrato.

## Qué hace

| Archivo | Qué hace |
|---|---|
| `nodo/levin.py`, `nodo/epee.py`, `nodo/bloque.py` | Copias de `../monero/` (sin la parte del impostor) |
| `nodo/red.py` | Conexión saliente por par: handshake, timed sync, ping, support flags, request chain, request get objects; reintenta cada 5 s |
| `nodo/cadena.py` | Dificultad, altura de semilla, PoW, punta por trabajo acumulado, reorganizaciones, huérfanos, `bloques.jsonl` |
| `nodo/__main__.py` | Contrato de arranque, sincronización con un par por vez, `estado.json` cada 2 s, SIGTERM |

- Sincroniza pidiendo la cadena (los 10 ids más recientes, después a saltos que se
  duplican, y génesis) y bajando de a 100 bloques. Sigue la punta con los fluffy blocks;
  si un par declara más altura o anuncia un bloque cuyo anterior no conoce, vuelve a pedir
  la cadena a ese par.
- Acepta un bloque si su anterior es un bloque válido conocido, la PoW cumple la dificultad
  calculada y la altura de la tx de minado sigue a la del anterior. Si extiende la punta, o
  su rama suma más trabajo que la principal, queda en la cadena principal (línea
  `aceptado: true`); si no, queda en una rama lateral y recibe su línea al terminar
  (`aceptado: false`, «rama alternativa…»).
- Un bloque con anterior desconocido espera 60 s a que aparezca su anterior; si no,
  línea `aceptado: false` con `dificultad` "0" y `pow` "invalido" (no se pudo calcular).
  Si el mismo id se acepta después, tiene una segunda línea.
- No valida la tx de minado (monto, desbloqueo), timestamps ni transacciones: el contrato
  pide id, PoW y dificultad.

## Pruebas

```bash
.venv/bin/python -m pytest experimento-monero/evaluacion/nodo/nodo_minimo        # ~3 min con Docker
NODO_MINIMO_LARGO=1 .venv/bin/python -m pytest experimento-monero/evaluacion/nodo/nodo_minimo -s   # + ~15 min
```

| Prueba | Qué comprueba |
|---|---|
| sin Docker | Bordes del cálculo de dificultad, altura de semilla (incluido el ejemplo de `get_block_template` de `monerodocs-monerod-rpc.md`), PoW, cadena con un hasher de mentira (PoW insuficiente, altura mal, huérfanos, reorganización, ramas laterales) y SIGTERM sin pares |
| `test_regtest_sincroniza_y_sigue` | Regtest con dificultad fija 1 y 2300 bloques: sincroniza 1001 bloques (1300–2300) desde `arranque.py --permitir-menos`, ids iguales al RPC, sigue 3 bloques de `generateblocks`, SIGTERM con código 0 |
| `test_regtest_pow_igual_a_monerod` | Id y hash de PoW iguales a `fill_pow_hash` de monerod, a los dos lados del cambio de semilla (alturas 2112 y 2113) |
| `test_impostor_rechazado` | `../impostor.py` real entre el nodo y monerod; el nodo corre con `--dificultad-fija 10¹²` desde la punta: rechaza los dos tipos de bloque falso y ninguno es su punta |
| `test_real_*` (largas) | Cadena regtest sin dificultad fija minada con `prueba/minero.py` (timestamps elegidos, con desorden y extremos): `verificar_dificultad.py` da la dificultad de monerod en cada altura; el nodo, sin `--dificultad-fija`, acepta 100 bloques con id y dificultad de monerod |
| `test_tanda_con_nodo_minimo` (larga) | `../tanda.py` en modo regtest con 2 nodos mínimos, 1 par público cada uno, el impostor real y un bloque nuevo cada ~20 s |

Las pruebas con Docker usan la red `nodomin` (10.48.87.0/24) y contenedores `nodomin-*`
(`prueba/regtest.py`), y los borran al terminar.

`verificar_dificultad.py --rpc URL --desde H --hasta H` compara la dificultad calculada
con `get_block_headers_range` de un monerod (pensado para la referencia sincronizada).

## Resultados (Mac M4 Pro, Docker Desktop arm64, 2026-12-01)

- Sincronización en regtest con dificultad fija: 1001 bloques en 25,5 s desde
  `docker run` hasta que `estado.json` llegó a la punta; 23,1 ms por bloque validado
  (tiempo dentro de la validación, casi todo RandomX en modo light). En la tanda, con la
  dificultad de la red principal y el minero ocupando CPU: 38–41 ms por bloque.
- Id y PoW iguales a monerod en las alturas probadas, a los dos lados del cambio de
  semilla.
- Dificultad: `verificar_dificultad.py` dio la de monerod en las 850 alturas de la cadena
  minada (dificultades entre 1 y 264; 60 timestamps menores que el del bloque anterior;
  alturas con la ventana completa, el retraso de 15 y el corte de 60).
- Impostor directo: rechazados los dos tipos, ninguno como punta ni en el `top_id` que el
  nodo declara.
- Tanda de 300 s (`tanda.py`, 2 nodos, N = 1, K = 750…865, 17 inyecciones): los dos nodos
  cumplen los criterios 1–4, SIGTERM en 0,06 s con código 0 y ningún destino fuera de
  `--par`. Las inyecciones `pow-insuficiente` se rechazaron por prueba de trabajo con la
  dificultad real (~250: un nonce al azar cumple con probabilidad ~1/250).
- Tamaño: el paquete `nodo/` tiene 1277 líneas; 650 copiadas de `../monero/` (Levin,
  portable storage, bloque) y 627 propias (red, cadena y consenso, arranque).
- Minar la cadena de 850 bloques con 12 procesos: 9 min 16 s.

## Sin verificar

- Todo contra la red principal y nodos públicos: bloques con transacciones (fluffy blocks
  con `txs`, respuestas de get objects con txs), pares podados, timed sync de nodos que no
  son monerod v0.18.5.4, reorganizaciones reales, horas de corrida.
- `verificar_dificultad.py` contra la referencia sincronizada: la regla se probó contra
  monerod en regtest, con dificultades de hasta 264 (no con números del tamaño de la red
  principal; Python usa enteros sin tope).
- `top_version` del handshake cuando la punta es un bloque de `arranque.json` (sin blob):
  se declara 16, la versión vigente de la red principal.
- El tiempo de crear el VM de RandomX cuando cambia la clave (cada 2048 bloques) dentro
  de la sincronización: se cruzó en regtest pero no se midió aparte.
