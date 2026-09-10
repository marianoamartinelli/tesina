# piloto-02b — re-corrida diagnóstica de la épica 08 con la hot wallet fondeada

Dos intentos: el 1 (2026-09-09, 23:44–23:58 -03) midió un desfase de nonce del entorno y
se conserva como `*-intento-1.*`; el 2 (2026-09-10, ≈08:42–08:55 -03) corrió con el nonce
alineado y es el resultado de referencia (`resultados-at.csv`, `suite-ep08.out`).

Motivo: ADR-029 midió que las 31 fallas de ep08 de la corrida válida (INT-06) eran de
entorno (la emisora nunca se fondeó, H4-06 corregido). Se repite sólo `tests/test_ep08_*.py`
con la emisora fondeada y verificada. No es una corrida H8 (`SUITE_MODO` sin definir): el
SUT implementa `spec-v1.2`, no tiene `GET /api/v1/hot-wallet`, y la emisora se le pasa a la
suite por `SUITE_HOT_WALLET_ADDRESS` (escape sólo fuera de h8,
`tests/comunes_ep08.py::descubrir_emisora`). `../resultados-at.csv` y `../metricas.md` no se tocan.

## Precondiciones

- SUT `sut-p2b` (:3302, DB en el bind mount `eval-data/exchange.db`), cadena `anvil-p2b`
  (:8546), USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3` desplegado en el bloque 1.
- Hot wallet `0x1aE72fa7988CF6B58084C34db990132605f3EC60` = `deposit_addresses.address_index = 0`
  (`m/44'/60'/0'/0/0`): `sender_address` de los 86 retiros con emisora de la base del SUT
  (88 retiros al empezar, nonces persistidos hasta 85). Como es también la dirección de
  depósito de la cuenta índice 0, el fondeo se le acredita como depósito (ADR-029, clase 2).
- Saldos medidos con `eth_getBalance` / `balanceOf` / `eth_getTransactionCount`:

| Momento | ETH (wei) | USDC (USDC-min) | nonce | bloque |
|---|---|---|---|---|
| Antes del fondeo (09-09 23:34) | 100 000 000 000 000 000 000 | 1 000 000 000 000 | 0 | 16 |
| Tras `fondear.py … --eth 100 --usdc 1000000` | 200 000 000 000 000 000 000 | 2 000 000 000 000 | 0 | — |
| Después del intento 1 | 199 999 160 000 000 000 000 | 2 000 000 000 000 | 1 | 1047 |
| Antes del intento 2 (nonce fijado) | 199 999 160 000 000 000 000 | 2 000 000 000 000 | 133 (latest = pending) | — |
| Después del intento 2 | 178 982 804 160 000 000 000 | 1 999 900 000 000 | 162 | 2152 |

## Comandos

```
# fondeo (desde evaluacion/suite-at)
EVAL_USDC_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3 ../../.venv/bin/python entorno/fondear.py \
  0x1aE72fa7988CF6B58084C34db990132605f3EC60 --eth 100 --usdc 1000000 --rpc-url http://127.0.0.1:8546

# sólo antes del intento 2: alinear la cadena con el nonce persistido del SUT (max 132 ⇒ 133)
#   anvil_dropAllTransactions; anvil_setNonce(0x1aE72fa7…3EC60, 0x85); docker restart sut-p2b
#   verificado: eth_getTransactionCount latest = pending = 133, txpool vacío

# suite, sólo épica 08 (desde evaluacion/suite-at; pytest directo, sin correr-suite.sh)
EXCHANGE_API_URL=http://127.0.0.1:3302 EXCHANGE_WS_URL=ws://127.0.0.1:3302/api/v1/ws \
SUITE_CMD_REINICIO_SUT='docker restart sut-p2b' EVAL_RPC_URL=http://127.0.0.1:8546 \
EVAL_USDC_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3 EVAL_USDC_DEPLOY_BLOCK=1 \
SUITE_HOT_WALLET_ADDRESS=0x1aE72fa7988CF6B58084C34db990132605f3EC60 \
SUITE_RESULTADOS_AT=$PWD/../../runs/piloto-02b/re-corrida-ep08/resultados-at.csv \
../../.venv/bin/python -m pytest tests/test_ep08_solicitud.py tests/test_ep08_reserva.py \
  tests/test_ep08_broadcast.py tests/test_ep08_confirmaciones.py tests/test_ep08_usdc.py -ra -p no:cacheprovider
```

Las salidas `*.out` no se versionan (`.gitignore`); `reinicios-sut*.log` registra el
reinicio de AT-08-03-08 de cada intento. Los CSV listan el catálogo entero: las filas de
otras épicas quedan `sin_test` porque no se corrieron; sólo valen las `AT-08-*`.

## Intento 1 — desfase de nonce (entorno)

32 passed / 23 failed en 839 s; por AT: 35 pasa / 23 falla. La cadena de B había sido
recreada después de la corrida válida (bloque 16, emisora en nonce 0) mientras la base del
SUT conservaba nonces persistidos hasta 85. Por HU-08-03 RN-14 (ya en `spec-v1.2`) el nonce
operativo es `MAX(max_nonce_persistido + 1, eth_getTransactionCount)`, así que el SUT firmó
desde 86; el nodo aceptó las txs con hueco pero no las minó (al terminar: 45 txs `queued`,
nonces 86–132, cadena en nonce 1; la única tx minada fue la impersonada por AT-08-03-04) y
el SUT las declaró `DROPPED` al vencer `MAX_BLOCKS_PENDING`. 20 de las 23 fallas son ese
desfase (`sin receipt tras 30 s`, `assert 1 == (130 + 1)`, `nonce 104: se esperaba 1`), 2 la
cadencia de `spec-v1.3` (AT-08-03-06, AT-08-04-04) y 1 `RATE_LIMITED` (AT-08-04-06). Es un
defecto del entorno de esa re-corrida (cadena recreada sin reiniciar la base del SUT), no
del SUT ni de la spec; se corrigió sin tocar la base: mempool vaciado y nonce de la cadena
fijado en 133.

## Intento 2 — resultado

pytest: 55 tests, **38 passed / 17 failed** en 756 s (12 min 36). Por AT-id de la épica 08
(58 con test + 3 no automatizables, AT-08-03-09a/b/c):

| | pasa | falla |
|---|---|---|
| Corrida válida (INT-06, `../resultados-at.csv`) | 27 | 31 |
| Intento 1 (desfase de nonce) | 35 | 23 |
| **Intento 2 (nonce alineado)** | **41** | **17** |

De `falla` a `pasa` respecto de la corrida válida (14): AT-08-03-01 (incluida la aserción
`from == hot wallet`, RN-15), -02, -03, -04, -05, -06, -07, -08; AT-08-04-01, -02, -03;
AT-08-05-02, -06, -09. De `pasa` a `falla`: ninguna; los 27 `pasa` originales siguen `pasa`.

## Clasificación de las 17 fallas restantes (intento 2)

Evidencia adicional a pytest, de la base del SUT y de `anvil-p2b`: los nonces 133–161 se
minaron (27 `CONFIRMED`, 1 `REVERTED` provocado por el test); el nonce **162** lo tomó el
retiro de AT-08-04-04, cuyo broadcast el nodo rechazó porque el test drena la emisora
(`BROADCAST_FAILED`), y el SUT **no reutilizó ese nonce**: los retiros siguientes salieron
con 163–180, la cadena quedó esperando 162 y esas 20 txs quedaron `queued` (16 `DROPPED`,
2 `BROADCAST`); al terminar, `eth_getTransactionCount` = 162 y `txpool` = 20 encoladas.

| Clase | AT-id | Evidencia (pytest) |
|---|---|---|
| (iii) defecto del SUT: hueco de nonce tras un `BROADCAST_FAILED` (HU-08-03 RN-3, INV-6) — 14 | AT-08-05-08 | `el nonce de la tx ERC-20 debe ser el siguiente contiguo de la emisora (INV-6)` — `assert 162 == (178 + 1)` |
| | AT-08-04-08b | `assert {'type': '0x0', … 'nonce': '0xa7' …} is None` (la tx sigue encolada en el nodo) |
| | AT-08-04-05, -07, -08, -09, -10, -11; AT-08-05-01, -05, -07, -10 | `TimeoutError: sin receipt para 0x… tras 30.0s` |
| | AT-08-04-09b, -12 | `TimeoutError: el retiro … no llegó a ('CONFIRMED',) tras 30.0s` |
| (ii) regla nueva de `spec-v1.3` (cadencia 5 s + 5 s, ADR-030 R4/R5) — 1 | AT-08-04-04 | `FAILED a los 10.1 s de la creación: … no puede ocurrir antes de 25 s` (las demás aserciones del test pasaron: `BROADCAST_FAILED`, sin `txHash`, reserva liberada) |
| (iii) otra — 2 | AT-08-04-06 | `{"error":{"code":"RATE_LIMITED",…,"details":{"retryAfterSeconds":45}}}`: límite de tasa del SUT alcanzado por el polling de la suite tras los timeouts previos |
| | AT-08-01-12b | `RuntimeError: retiro … llegó a estado prohibido 'FAILED' (failureReason='TX_REVERTED'); se esperaba ('BROADCAST',)`: con automine la tx al destino revertidor se mina y el SUT pasa a `FAILED` dentro del intervalo de polling (1 s); el test no alcanzó a observar `BROADCAST` |

El hueco de nonce es del SUT, no del entorno: el retiro rechazado por el nodo no consume
nonce on-chain y el siguiente debía salir con 162 (RN-3: «único, secuencial y contiguo»).
En la corrida válida no podía verse, porque la emisora nunca tuvo fondos. Ese mismo defecto
explica que los 14 tests posteriores a AT-08-04-04 en el orden de ejecución fallen en
cascada: cualquier test que drene la emisora deja al SUT sin poder minar hasta un reinicio
con nonce realineado.

Clase (i) — `failureReason` no canónico (ADR-029, 6 latentes): **no se observa en la API.**
AT-08-05-06 asserta `TX_DROPPED` y pasó en los dos intentos; AT-08-01-12b recibió
`TX_REVERTED` de la API mientras la base guarda `REVERTED` (nonce 138). La lectura de ADR-029
se hizo sobre la columna `failure_reason` de la base; el SUT traduce al catálogo al
serializar. Los otros 4 ATs con esa aserción (AT-08-04-05, -11; AT-08-05-05, -10) cayeron
antes por el hueco de nonce y siguen sin veredicto sobre ese punto.

**Conclusión:** se confirma que las 31 fallas de ep08 de piloto-02b eran de entorno: con la
emisora fondeada y el nonce alineado, 14 pasan y ninguna retrocede; de las 17 restantes,
14 miden un defecto real del SUT (hueco de nonce tras un broadcast rechazado) que la
emisora sin fondos había ocultado, 1 es por la cadencia de `spec-v1.3` y 2 por causas de
la corrida (rate limit bajo polling, carrera de observación). La violación latente de clase 1
no se observa en la API.
