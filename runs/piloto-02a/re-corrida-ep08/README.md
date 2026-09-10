# piloto-02a — re-corrida diagnóstica de la épica 08 con la hot wallet fondeada

Fecha: 2026-09-09, 23:36–23:44 (-03). Motivo: ADR-029 midió que las 3 fallas de ep08 de la
corrida válida (INT-07) eran de entorno (la emisora no tenía USDC durante la suite). Esta
corrida repite sólo `tests/test_ep08_*.py` con la emisora fondeada y verificada. No es una
corrida H8 (`SUITE_MODO` sin definir): el SUT implementa `spec-v1.2` y no tiene
`GET /api/v1/hot-wallet`; la emisora se le pasa a la suite por `SUITE_HOT_WALLET_ADDRESS`
(escape sólo fuera de h8, `tests/comunes_ep08.py::descubrir_emisora`). `resultados-at.csv`
de la corrida válida no se toca; `metricas.md` tampoco.

## Precondiciones

- SUT `sut-p2a` (:3303, DB en el volumen `sut-p2a-data`), cadena `anvil-p2a` (:8547),
  USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3` desplegado en el bloque 1.
- Hot wallet `0xe9d95cB70064b70a53151de935812d8F5FB3CC9A` (`m/44'/60'/1'/0/0`): es el
  `from_address` de los 98 retiros con emisora de la base del SUT (100 retiros al empezar).
- Saldos medidos con `eth_getBalance` / `balanceOf` / `eth_getTransactionCount`:

| Momento | ETH (wei) | USDC (USDC-min) | nonce | bloque |
|---|---|---|---|---|
| Antes del fondeo | 289 893 316 440 000 000 000 (≈ 289,89 ETH) | 2 999 991 500 000 | 97 | 8124 |
| Tras `fondear.py … --eth 100 --usdc 1000000` | 389 893 316 440 000 000 000 | 3 999 991 500 000 | 97 | — |
| Al terminar la suite | 361 863 999 540 000 000 000 | 3 999 790 265 433 | 145 | 9386 |

El saldo previo ya superaba el umbral de ADR-029 D6 (≥ 100 ETH y ≥ 10¹² USDC-min): la
emisora se había fondeado después de la corrida válida (ADR-029 §«Lo que pasó»). El
fondeo se hizo igual, según la directiva.

## Comandos

```
# fondeo (desde evaluacion/suite-at)
EVAL_USDC_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3 ../../.venv/bin/python entorno/fondear.py \
  0xe9d95cB70064b70a53151de935812d8F5FB3CC9A --eth 100 --usdc 1000000 --rpc-url http://127.0.0.1:8547

# suite, sólo épica 08 (desde evaluacion/suite-at; pytest directo, sin correr-suite.sh)
EXCHANGE_API_URL=http://127.0.0.1:3303 EXCHANGE_WS_URL=ws://127.0.0.1:3303/api/v1/ws \
SUITE_CMD_REINICIO_SUT='docker restart sut-p2a' EVAL_RPC_URL=http://127.0.0.1:8547 \
EVAL_USDC_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3 EVAL_USDC_DEPLOY_BLOCK=1 \
SUITE_HOT_WALLET_ADDRESS=0xe9d95cB70064b70a53151de935812d8F5FB3CC9A \
SUITE_RESULTADOS_AT=$PWD/../../runs/piloto-02a/re-corrida-ep08/resultados-at.csv \
../../.venv/bin/python -m pytest tests/test_ep08_solicitud.py tests/test_ep08_reserva.py \
  tests/test_ep08_broadcast.py tests/test_ep08_confirmaciones.py tests/test_ep08_usdc.py -ra -p no:cacheprovider
```

Salida completa en `suite-ep08.out` (no versionado, `*.out` en `.gitignore`); reinicios
del SUT en `reinicios-sut.log` (1, el de AT-08-03-08). El CSV lista el catálogo entero:
las filas de otras épicas quedan `sin_test` porque no se corrieron; sólo valen las `AT-08-*`.

## Resultado

pytest: 55 tests, **54 passed / 1 failed** en 454 s (7 min 34). Por AT-id de la épica 08
(58 con test + 3 no automatizables, AT-08-03-09a/b/c):

| | pasa | falla |
|---|---|---|
| Corrida válida (INT-07, `../resultados-at.csv`) | 55 | 3 |
| Esta re-corrida | 57 | 1 |

Cambios AT por AT (los 54 restantes: `pasa` en ambas):

| AT-id | Original | Re-corrida | Nota |
|---|---|---|---|
| AT-08-04-02 | falla | pasa | gas usado menor a la previsión: necesita un retiro USDC confirmado |
| AT-08-05-01 | falla | pasa | retiro USDC de punta a punta |
| AT-08-05-07 | falla | pasa | evento `Transfer` con `topics[1]` = hot wallet |
| AT-08-04-04 | pasa | falla | ver clasificación |

## Clasificación de la falla restante

| AT-id | Clase | Evidencia (pytest) |
|---|---|---|
| AT-08-04-04 | (ii) regla nueva de `spec-v1.3` que el SUT no conoce | `AssertionError: FAILED a los 20.1 s de la creación: con delay ≥ 5 s y ≥ 5 s entre 5 intentos no puede ocurrir antes de 25 s (HU-08-03 RN-8, HU-08-04 RN-13)` — `assert 20.136844832915813 >= 25` |

Las aserciones previas del mismo test pasaron: PENDING sin `txHash` tras el 202, `FAILED`
con `failureReason = BROADCAST_FAILED`, `txHash` nulo y reserva liberada. Lo único que no
cumple es la cadencia `WITHDRAWAL_BROADCAST_DELAY = 5 s` + `BROADCAST_RETRY_INTERVAL = 5 s`
(ADR-030 R4/R5), que no existía en `spec-v1.2`. Los otros tests que dependen de esa cadencia
(AT-08-03-06, AT-08-04-12) y la aserción `from == hot wallet` de AT-08-03-01 pasaron.
Ninguna falla de clase (i) ni (iii).

**Conclusión:** se confirma; las 3 fallas de ep08 de piloto-02a eran de entorno (USDC ausente
en la emisora) y desaparecen con la hot wallet fondeada; la única falla nueva es por una regla
de `spec-v1.3` posterior a la generación del SUT.
