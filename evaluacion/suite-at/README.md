# suite-at — suite de tests de aceptación black-box (H5)

Harness que verifica los **criterios de aceptación de la spec** (AT-id por AT-id)
contra una implementación del exchange, exclusivamente a través del **contrato
HTTP/WebSocket de la épica 09** (más el estado on-chain del entorno local). Se
escribió **una sola vez, antes de que existiera implementación alguna**, y corre
**idéntica** contra las 4 implementaciones del factorial 2×2 (ADR-004).

Cubre los **526 ATs backend (épicas 01–09)**: 469 con test automatizado (la relación
test↔AT es muchos-a-muchos) + 57 declarados en `no-automatizables.yaml`, que se
evalúan en H8 vía el agente white-box de ADR-007. La partición 465/56 la fija
[ADR-011](../../decisiones/ADR-011-particion-automatizable-white-box.md); `spec-v1.3`
(ADR-029) suma los cinco AT-06-05-* como 4/1 con el mismo criterio.
Los de épicas 10–11 (web/mobile, 172 ATs) se evalúan con las rúbricas de
`../rubricas/`.

## Regla de no-exposición del holdout (obligatoria)

> La suite **NUNCA se corre durante una corrida de generación** (H6/H7), ni se le
> adelantan al agente resultados parciales. Corre **una sola vez por corrida, al
> cierre, en H8** (`../protocolo.md` §4). Usar el holdout como feedback durante
> la generación lo convertiría en set de entrenamiento y sesgaría la métrica
> principal. El smoke check de avance de etapa del protocolo **no** usa esta suite.

## Contenido

| Ruta                     | Qué es                                                        |
|--------------------------|----------------------------------------------------------------|
| `catalogo.py`            | genera `catalogo-at.csv` desde `spec/` (698 ATs, regenerable)  |
| `catalogo-at.csv`        | catálogo: at_id, épica, HU, archivo, título, tipo              |
| `conftest.py`            | fixtures black-box + plugin de reporte por AT-id; con `SUITE_MODO=h8` exige las variables de una corrida H8 y declara inválida la corrida si queda algún `skip` |
| `correr-suite.sh`        | corrida H8: variables obligatorias, `docker events` del SUT y registro de reinicios en `<dir-salida>/` |
| `pytest.ini`             | registro del marker `at`, testpaths                            |
| `helpers/`               | clientes HTTP/WS, cuentas (con registro de sesiones), montos, errores, EIP-55, espera, on-chain, `libro` (deja el orderbook en el estado del Dado) y `modo` (uso parcial vs H8); API documentada en `HELPERS.md` |
| `entorno/`               | anvil local (chainId 11155111) + USDC-mock + fondeo (ver su README: **contrato de arranque del SUT**) |
| `tests/`                 | tests por épica (`test_epNN_*.py`) y helpers compartidos (`comunes_*.py`, incluido `comunes_reinicio.py`); `test_ep09_contrato.py` es la referencia de estilo |
| `test_smoke.py`          | tests del propio harness (sin SUT): siempre deben pasar        |
| `no-automatizables.yaml` | ATs de 01–09 no verificables black-box, con motivo             |
| `HELPERS.md`             | guía para escribir los tests por épica                         |
| `requirements.txt`       | dependencias pinneadas                                         |

## Instalación

```bash
# desde la raíz del repo (usa el venv existente)
.venv/bin/pip install -r evaluacion/suite-at/requirements.txt
```

Verificar el harness (no requiere SUT ni docker):

```bash
cd evaluacion/suite-at
../../.venv/bin/python -m pytest test_smoke.py -q     # debe dar todo verde
```

## Cómo se corre una evaluación (H8)

### 1. Levantar el entorno on-chain

```bash
cd evaluacion/suite-at/entorno
docker compose up -d --wait                  # anvil en :8545, chainId 11155111
../../../.venv/bin/python desplegar-usdc.py  # despliega el USDC-mock
source entorno.env                           # EVAL_RPC_URL, EVAL_USDC_ADDRESS, EVAL_USDC_DEPLOY_BLOCK
```

### 2. Arrancar la implementación evaluada (SUT)

Con el **contrato de arranque** (`entorno/README.md`): `entorno/servir-sut.sh` la sirve
en contenedor con la persistencia en un volumen Docker (H4-07) y las variables que
documenta su README (RPC del anvil de la celda, USDC-mock, bloque de inicio). Después
se lee la hot wallet de `GET /api/v1/hot-wallet` (HU-06-05) y se la fondea con
`entorno/fondear.py <hot-wallet> --eth 100 --usdc 1000000` (100 ETH y 1 000 000 USDC =
10¹² USDC-min); `correr-suite.sh` verifica ese fondeo antes de pytest y aborta si falta
(`entorno/README.md` §"Hot wallet").

### 3. Apuntar la suite y correr (una sola vez)

```bash
cd evaluacion/suite-at
export EXCHANGE_API_URL="http://127.0.0.1:3303"            # URL raíz del SUT (sin /api/v1)
export EXCHANGE_WS_URL="ws://127.0.0.1:3303/api/v1/ws"     # endpoint WS (RG-API-11)
export SUITE_CMD_REINICIO_SUT="docker restart sut-<celda>" # reinicio abrupto del SUT (ver nota)
export EVAL_RPC_URL="http://127.0.0.1:8547"                # anvil de la celda
export EVAL_USDC_ADDRESS="0x…"                             # los tres, de entorno.env
export EVAL_USDC_DEPLOY_BLOCK="1"
./correr-suite.sh sut-<celda> runs/<id>/suite                # fija SUITE_MODO=h8, SUITE_RESULTADOS_AT y SUITE_LOG_REINICIOS
```

`correr-suite.sh <contenedor-sut> <dir-salida> [args de pytest]` hace lo que en
piloto-02 dependía del operador:

- verifica que la **cadena de la celda está arriba** antes que nada
  (`entorno/verificar-cadena.py`: `anvil-<celda>` `running`, `eth_chainId = 11155111`,
  `eth_blockNumber` que responde, USDC-mock desplegado; hasta 60 s de reintentos) y de
  nuevo al terminar pytest; si falla, no corre la suite o la declara inválida
  (`entorno/README.md` §"La cadena es precondición dura");
- exige las **siete variables** de una corrida H8 (las seis de arriba más
  `SUITE_RESULTADOS_AT`, que él mismo fija) exportando `SUITE_MODO=h8`: con ese modo
  `conftest.py` se niega a arrancar si falta alguna, en vez de dejar tests en `skip`;
  un insumo configurado que no responde (nodo RPC caído, WebSocket que no conecta)
  hace **fallar** los tests que lo necesitan, y si aun así el reporte termina con algún
  `skip`, la corrida se declara **inválida** (mensaje final y exit ≠ 0). En piloto-02b
  una corrida completa salió sin `EXCHANGE_WS_URL` y los tests de WebSocket saltaron en
  silencio (INT-05). Sin el modo, nada cambia: `test_smoke.py` y los usos parciales
  siguen saltando solos;
- graba `docker events --filter container=<sut>` durante toda la corrida en
  `<dir-salida>/eventos-<sut>.log`, y el helper de reinicio anota la hora de cada
  reinicio pedido en `<dir-salida>/reinicios-sut.log` (`helpers/reinicios.py`; una línea
  `antes` y una `despues` por reinicio). Un `die` del contenedor sin su `antes` es una
  muerte espontánea: en piloto-02 el SUT murió a mitad de la suite sin rastro (INT-06 de
  las dos celdas) y no había con qué distinguirlo;
- deja `suite.out` (salida completa de pytest, con las variables en el encabezado) y
  `resultados-at.csv`.

`SUITE_CMD_REINICIO_SUT` es un comando de shell provisto por el evaluador que
**termina abruptamente** el proceso del SUT (equivalente a `kill -9`,
HU-03-07 RN-1), preserva su persistencia y lo vuelve a levantar; la suite espera
la readiness por polling de `GET /market/ticker` (timeouts de 90–120 s ya
codificados en los helpers).

Fuera del modo `h8`, sin `EXCHANGE_API_URL`/`EXCHANGE_WS_URL` los tests contra el
SUT **se saltan solos** (y el reporte los marca `skip`): la suite nunca "inventa" un
veredicto. Sin `SUITE_CMD_REINICIO_SUT` quedan `skip` los **21 ATs de persistencia**
(INV-8) que dependen del reinicio — AT-01-01-11, AT-01-03-08, AT-01-03-10,
AT-02-04-06, AT-03-07-01/02/03/05/06/07/08, AT-04-01-11, AT-04-04-12,
AT-04-05-13, AT-06-01-07, AT-06-01-08, AT-06-02-06, AT-06-03-06, AT-07-04-07,
AT-07-04-11 y AT-08-03-08. En una corrida H8 esos mismos casos **fallan** y el
reporte con un `skip` es inválido (ver "Cómo leer `resultados-at.csv`"): el comando es
obligatorio, no opcional.

### 4. Guardar los resultados

Los cuatro archivos de `<dir-salida>` (`resultados-at.csv`, `suite.out`,
`reinicios-sut.log`, `eventos-<sut>.log`) van a `runs/<id>/`, y el resumen a
`runs/<id>/metricas.md`, según el protocolo. Entre implementaciones: anvil nuevo +
redeploy del mock + SUT con volumen nuevo (estado on-chain y persistencia limpios por
celda), y fondeo de la hot wallet otra vez (con seed nuevo, cambia).

## Cómo leer `resultados-at.csv`

Una fila por **cada** AT backend del catálogo (526), ordenadas por at_id:

| Columna              | Contenido                                                     |
|----------------------|----------------------------------------------------------------|
| `at_id`              | ID estable del criterio (p. ej. `AT-03-02-01`)                 |
| `resultado`          | ver tabla de categorías                                        |
| `test`               | nodeid(s) pytest que lo verifican, separados por `;`           |
| `duracion_segundos`  | suma de duraciones de esos tests                               |
| `detalle`            | motivo (para `no_automatizado` / `sin_test`)                   |

| `resultado`       | Significado                                                            |
|-------------------|-------------------------------------------------------------------------|
| `pasa`            | todos sus tests pasaron (≥ 1)                                          |
| `falla`           | al menos un test falló (incluye errores de fixture y **todo lo que no se pudo verificar**: Dado no construible sobre el SUT, condicional de la spec que el SUT no expone, veredicto no concluyente) |
| `skip`            | tiene tests pero se saltaron; sólo ocurre fuera del modo `h8` (SUT/entorno no configurado) |
| `no_automatizado` | declarado en `no-automatizables.yaml`; se evalúa por otra vía (H8)     |
| `sin_test`        | hueco de **cobertura de la suite** (no dice nada del SUT; debe tender a 0 antes de la primera evaluación) |

La métrica principal del experimento (tasa de ATs superados) se computa sobre
`pasa / (pasa + falla)` por épica y total; `no_automatizado` se reporta aparte (con su
vía de evaluación).

**Regla: lo que no se pudo probar es no conformidad** (ADR-030, que endurece el
`skip = 0` de ADR-011). En una corrida H8 (`SUITE_MODO=h8`) ningún test se salta:

- si el "Dado" exige un libro vacío o sin niveles cruzables, la suite lo construye por
  el contrato (`helpers/libro.py`: cancela con la sesión de su dueño toda orden
  residual de otro test) y, si el SUT no permite dejarlo así, el test falla — eso es
  una no conformidad de la cancelación o del libro. En piloto-02b, 54 de los 57 `skip`
  fueron un solo ask residual de 1 ETH @ 1990.00 (H4-08);
- la spec no deja casos condicionales a lo que la implementación exponga: `spec-v1.3`
  (ADR-030 D5) fijó perfil por id, token tras reinicio, sondas de balances ajenos y
  las ventanas de broadcast; lo que antes se saltaba ahora se verifica o falla;
- si el veredicto no fue concluyente (61 requests que no entran en la ventana del rate
  limit, retiro broadcasteado antes de poder cancelarlo), el test falla;
- si falta un insumo del evaluador, `conftest.py` no arranca (variables) o el test
  falla (`helpers.modo.no_verificable`: insumo configurado que no responde).

Si a pesar de eso el reporte termina con un `skip` o un `sin_test`, `conftest.py`
imprime `CORRIDA H8 INVÁLIDA` con los AT-ids y termina con exit ≠ 0: el CSV se escribe
igual, pero no vale como evaluación y hay que corregir la suite o el entorno y repetir.

Tercera causa de invalidez: **cadena caída**. Si en cualquier momento de la corrida el
nodo de la celda deja de responder por transporte (`helpers.onchain.CadenaCaida`: conexión
rechazada, timeout), `conftest.py` imprime `CORRIDA H8 INVÁLIDA: la cadena local dejó de
responder durante la corrida (primer fallo en <test>); levantarla y repetir la corrida
entera` y termina con exit ≠ 0; `correr-suite.sh` vuelve a verificar la cadena al terminar
y sale con exit 3 en ese caso. Los `falla`/`skip` posteriores al primer fallo no dicen
nada del SUT: el CSV entero se descarta, la corrida se anota como inválida en
`intervenciones.md` y se repite entera después de levantar la cadena (`entorno/README.md`
§"La cadena es precondición dura").

## Mantenimiento

- **Regenerar el catálogo** (sólo si la spec congelada cambiara, cosa que no
  debería pasar fuera de la ventana del piloto): `python catalogo.py` — falla si
  el total difiere de 698.
- **Escribir tests de una épica**: leer `HELPERS.md` (convenciones, fixtures,
  ejemplo completo) y usar `tests/test_ep09_contrato.py` como referencia de estilo.
- **Tests del harness**: cualquier cambio en `helpers/` o en el plugin de reporte
  debe mantener `test_smoke.py` en verde y, si agrega comportamiento, cubrirlo ahí.
