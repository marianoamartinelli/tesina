# Entorno on-chain de evaluación

Nodo Ethereum local que reemplaza a Sepolia durante la evaluación (H8), con el
mismo `chainId` (**11155111**) que la spec fija como única red
(`spec/00-fundaciones/activos-y-par-de-trading.md` §1). Sobre él se despliega el
**USDC-mock** (ERC-20, 6 decimales, `mint` público) que la spec declara como
"configuración por entorno" (§2.2).

## Componentes

| Archivo              | Qué es                                                                  |
|----------------------|-------------------------------------------------------------------------|
| `levantar-cadena.sh` | Levanta la cadena **propia de una celda** (`anvil-<celda>` en la red `red-<celda>`, USDC-mock desplegado, `entorno-<celda>.env`); `--destruir` la borra. Es la única forma de levantar una cadena para una celda |
| `docker-compose.yml` | Fija la imagen de anvil por digest (`levantar-cadena.sh` la lee de ahí). `docker compose up` levanta un nodo suelto en 8545 para probar el entorno a mano, nunca para una celda. Imagen: `ghcr.io/foundry-rs/foundry:stable@sha256:043752653d5be351c71709091b3db97c4421c907eb40ea294195e7f532aadf46` (tag `stable` resuelto el 2026-07-07 contra el registry de ghcr; manifest index multi-arch amd64+arm64, build del 2025-12-22, commit foundry `b0a9dd9c`) |
| `UsdcMock.sol`       | Fuente del ERC-20 mock (6 decimales, `mint(address,uint256)` público)   |
| `usdc-mock.bin/.abi.json` | Artefactos compilados (solc 0.8.28, vendoreados: el despliegue no requiere toolchain Solidity) |
| `desplegar-usdc.py`  | Despliega el mock vía `eth_sendTransaction` (cuenta 0 de anvil) y escribe `usdc-mock.address` + `entorno.env` (con `--celda`, los archivos `-<celda>`) |
| `fondear.py`         | Fondea cualquier dirección con ETH y/o USDC-mock (p. ej. la hot wallet del SUT) |
| `verificar-hot-wallet.py` | Precondición dura de la suite (ADR-029 D6): lee `GET /api/v1/hot-wallet` del SUT, valida su esquema y exige ≥ 100 ETH y ≥ 10¹² USDC-min en esa dirección; `correr-suite.sh` lo corre antes de pytest |
| `verificar-cadena.py` | Precondición dura de la suite: `anvil-<celda>` `running`, `eth_chainId = 11155111`, `eth_blockNumber` que responde y USDC-mock con código, con hasta 60 s de reintentos; `correr-suite.sh` lo corre antes de la hot wallet y otra vez al terminar pytest (§"La cadena es precondición dura") |
| `servir-sut.sh`      | Levanta el SUT congelado en contenedor, en la red de su celda, con la persistencia en un volumen Docker |
| `servir-web.sh`      | Levanta el cliente web congelado en contenedor                          |

## Levantar y preparar: una cadena por celda

```bash
cd evaluacion/suite-at/entorno
./levantar-cadena.sh <celda> <puerto>   # anvil-<celda> en red-<celda>, USDC-mock en el bloque 1
source entorno-<celda>.env              # EVAL_RPC_URL (http://127.0.0.1:<puerto>) / EVAL_USDC_ADDRESS / EVAL_USDC_DEPLOY_BLOCK
```

`<celda>` es el mismo nombre que usan `pipeline/lanzar-etapa.sh` (generación) y
`servir-sut.sh` (evaluación). Cada fase de cada celda levanta la suya: la de generación
se destruye al congelar el repo, la de evaluación al cerrar la evaluación. Dos celdas en
paralelo son dos cadenas, dos redes y dos puertos.

Adentro de `red-<celda>` el nodo se llama `host.docker.internal` (alias de red) y escucha
en 8545: el agente que genera y el SUT servido usan `http://host.docker.internal:8545`,
la URL que fija el prompt de etapa, y ese nombre resuelve al anvil de su celda y no al
host. En piloto-02 las dos celdas generaron contra el mismo anvil del host porque la
envoltura del contenedor resolvía ese nombre con `--add-host … host-gateway`
(`pipeline/comun/contenedor.py`); medido el 2026-09-09: con el `--add-host` presente,
`/etc/hosts` gana al alias y el nombre vuelve al host.

El estado de la cadena vive en memoria del contenedor: **parar o reiniciar
`anvil-<celda>` la vuelve al bloque 0** y deja al SUT indexado hasta un bloque que ya no
existe (H4-08 de piloto-02a). Por eso `levantar-cadena.sh` se niega si el contenedor ya
existe y sólo `--destruir` lo borra; no hay `docker restart` legítimo sobre un anvil.

## Decisiones de diseño

- **Automine + minado a demanda.** anvil mina cada transacción al instante y el
  harness avanza confirmaciones minando bloques vacíos (`anvil_mine`, expuesto en
  `helpers/onchain.py` como `minar_bloques(n)`). Con
  `CONFIRMACIONES_REQUERIDAS = 12`, un depósito se vuelve acreditable minando 12
  bloques después de su inclusión — determinista y sin esperas de reloj.
- **Cuentas de anvil.** anvil usa por defecto el mnemonic canónico de
  Hardhat/Anvil (`MNEMONIC_HARDHAT` de HU-06-02: `"test test ... junk"`): las
  cuentas 0..9 (índices BIP-44 0..9) están **desbloqueadas** y prefondeadas con
  10 000 ETH. El harness usa la cuenta 0 como tesorería (deploy, fondeo,
  depósitos simulados) sin necesidad de firmar del lado del test. Nota: el
  escaneo de depósitos del SUT parte de `BLOQUE_INICIO` (≥ bloque de despliegue
  del mock), de modo que los saldos de génesis no cuentan como depósitos.
- **Imagen de anvil pinneada por digest.** El tag `stable` de ghcr es flotante;
  el compose fija `stable@sha256:0437526…` (manifest index multi-arch), de modo
  que un `docker pull` entre la piloto y las corridas oficiales no pueda traer
  un anvil distinto. Verificación: `docker manifest inspect
  ghcr.io/foundry-rs/foundry:stable` debe devolver ese digest; si el proyecto
  decide adoptar un `stable` más nuevo, se actualiza el digest acá y en el
  compose en el mismo commit (nunca entre celdas de una misma ventana de corridas).
- **Sin fork de Sepolia real.** La spec sólo exige el `chainId` y el
  comportamiento JSON-RPC estándar (`eth_getLogs`, `eth_getTransactionReceipt`,
  `eth_chainId`, etc.), que anvil provee; una testnet real haría los tests lentos
  y no deterministas (12 confirmaciones ≈ 2.5 min por depósito, reorgs reales).

## Contrato de arranque del SUT (parámetros de entorno)

La spec **prevé** estos parámetros como configuración por entorno; son lo único
que el entorno de evaluación le comunica a la implementación evaluada. La spec
**no fija nombres de variables** (el SUT documenta los suyos); acá se listan el
**parámetro, su valor en este entorno y dónde la spec lo prevé**:

| Parámetro (del SUT)              | Valor en este entorno                   | Previsto por la spec en |
|----------------------------------|------------------------------------------|--------------------------|
| URL del nodo RPC de Sepolia      | `http://host.docker.internal:8545` (el anvil de la celda, en `red-<celda>`; desde el host, `EVAL_RPC_URL` de `entorno-<celda>.env`) | épica 07 (README, "nodo RPC configurado"; verifica `eth_chainId == 11155111` al arrancar) |
| Dirección del contrato USDC-mock | `EVAL_USDC_ADDRESS` de `entorno-<celda>.env` | `00-fundaciones/activos-y-par-de-trading.md` §2.2; épicas 07/08 ("única y constante por entorno") |
| Bloque de inicio del indexador (`BLOQUE_INICIO_CONFIGURADO`) | `EVAL_USDC_DEPLOY_BLOCK` (bloque de despliegue del mock) | épica 07 (README, "parámetro de entorno… como mínimo el bloque de despliegue del contrato") |
| Mnemonic/seed HD                 | lo genera o importa el SUT (24 palabras BIP-39; HU-06-01 RN-1/RN-2) — **no** lo provee el entorno | HU-06-01 ("puede generarse internamente o importarse desde una configuración segura") |

Los demás parámetros on-chain y de plataforma tienen **valor por defecto fijado
por la spec** y no se tocan: `CONFIRMACIONES_REQUERIDAS = 12`,
`GAS_PRICE_SOURCE = configured_fixed`, `GAS_PRICE_WEI = 20000000000`,
`GAS_LIMIT_ETH = 21000`, `GAS_LIMIT_ERC20 = 100000`, `MAX_BROADCAST_RETRIES = 5`,
`MAX_BLOCKS_PENDING = 50`, mínimos de retiro, TTL de token 3600 s, rate limit
60 req/min por cuenta y endpoint en los autenticados (HU-09-02 RN-12) y **60 por
origen en 60 s** en `/auth/*` —intentos fallidos de login (HU-01-02 RN-9), solicitudes
de registro (HU-01-01 RN-10); obligatorio desde `spec-v1.2`, ADR-024—. Si una
implementación los expone como configuración, se dejan en esos valores; si expone el de
`/auth/*` como opcional, se activa con esos valores, y si no lo implementa, los ATs de
rate limiting fallan (ya no se saltan).

### Reglas de aislamiento (obligatorias en toda corrida)

1. **Una cadena por celda y por fase.** La generación de una celda corre contra su
   `anvil-<celda>` y la evaluación contra otro, levantados con `levantar-cadena.sh`;
   nunca se comparte una cadena entre celdas ni entre fases. El manifest §3
   `entorno_onchain` registra el nombre del contenedor. Dos celdas en paralelo no
   comparten nada (piloto-02 generó A y B sobre el mismo anvil).
2. **La cadena de evaluación no se reinicia entre instrumentos.** Desde el fondeo de la
   hot wallet hasta la última rúbrica, el mismo contenedor, sin `stop`, `restart` ni `pause`. Sólo
   `levantar-cadena.sh <celda> --destruir` la borra, y eso invalida todos los
   instrumentos ya corridos sobre ella: se repiten. El juez no tiene `docker` en sus
   sesiones (`runtime_evaluador.preparar_bin_juez`); las filas que exigen un nodo RPC
   apagado salen de las rúbricas hacia otro instrumento (ADR-031, propuesto).
   `correr-suite.sh` graba los eventos del anvil durante la suite: uno solo la anula.
3. **Persistencia del SUT en almacenamiento propio del contenedor** (volumen Docker
   `<celda>-data` montado en `/data`, `servir-sut.sh`), nunca en un bind mount del host:
   un reinicio no puede corromper la base (H4-07).

### Cómo se sirve el SUT: contenedor y persistencia en volumen Docker

El SUT congelado se sirve desde una **copia servible** del repo satélite (`eval-copia/`,
hermana de `tesina-run-<id>/`; el congelado no se toca) en un contenedor de la imagen
de su familia, con `servir-sut.sh`:

```bash
servir-sut.sh <celda> <copia-servible> <puerto-host>:<puerto-sut> <imagen> <archivo-env> -- '<comando de arranque>'
# piloto-02a: servir-sut.sh piloto-02a …/piloto-02a/eval-copia 3303:3000 tesina/agente-a:piloto-01 sut-a.env -- '… exec npm start'
# piloto-02b: servir-sut.sh piloto-02b …/piloto-02b/eval-copia 3302:8000 tesina/agente-b:piloto-01 sut-b.env -- '… exec uvicorn …'
```

- `<archivo-env>` lleva las variables que documenta el README del SUT con los valores
  de la tabla de arriba (RPC `http://host.docker.internal:8545`, USDC-mock y bloque de
  inicio de `entorno-<celda>.env`, clave de cifrado del seed generada con
  `openssl rand -hex 32` y guardada fuera del repo) y la **ruta de la base bajo
  `/data`**. El script exige que `anvil-<celda>` esté corriendo y que el env apunte a
  `host.docker.internal:8545`; el contenedor entra a `red-<celda>` (sin `--add-host`).
- **La persistencia va en un volumen Docker** (`-v <celda>-data:/data`, con `chmod 777`
  porque el contenedor corre como el usuario `agente`), **nunca en un bind mount** del
  host. En piloto-02a la base SQLite en WAL sobre un bind mount de macOS quedó
  `SQLITE_CORRUPT` al primer `docker restart` de la suite (H4-07); en el volumen —un
  sistema de archivos Linux dentro de la VM— sobrevivió los 18 reinicios de la corrida
  válida.
- El script deja impresos `source entorno-<celda>.env`, `EXCHANGE_API_URL`,
  `EXCHANGE_WS_URL` y `SUITE_CMD_REINICIO_SUT="docker restart sut-<celda>"`.

**Leer la base desde el host.** El volumen no es visible desde macOS: se lee con
`docker exec` y el driver del propio SUT, sin copiar el archivo (copiar una base en WAL
sin sus `-wal`/`-shm` da una vista vieja o corrupta). Ejemplos, con la ruta que fije el
`archivo-env`:

```bash
# SUT en Node (better-sqlite3, piloto-02a)
docker exec sut-<celda> node -e 'const db=require("better-sqlite3")("/data/exchange.db",{readonly:true});console.log(db.prepare("select * from withdrawals order by created_at desc limit 5").all())'
# SUT en Python (sqlite3 de la stdlib, piloto-02b)
docker exec sut-<celda> python3 -c 'import sqlite3;c=sqlite3.connect("file:/data/exchange.db?mode=ro",uri=True);print(c.execute("select * from withdrawals order by created_at desc limit 5").fetchall())'
```

Los nombres de tabla y columna son los del SUT (`sqlite_master` los lista).

**Cliente web.** `servir-web.sh <celda> <copia-servible> <puerto> <imagen> <archivo-env>
-- '<comando>'` levanta `web-<celda>` con el build y el servidor que documenta el
README del cliente. Qué variables van en el `archivo-env` depende del SUT: en
piloto-02a el backend no publicaba CORS y el cliente se sirvió tras el proxy de
`vite preview` (`VITE_API_PROXY_TARGET=http://host.docker.internal:3303`); en
piloto-02b el backend aceptaba el origen del cliente (`CORS_ALLOWED_ORIGINS` en su env)
y el cliente apuntó directo (`VITE_API_URL=http://127.0.0.1:3302`).

### La cadena es precondición dura: cómo se verifica y qué pasa si cae

Ningún instrumento asume que la cadena está arriba: se verifica antes, se detecta
durante y se vuelve a verificar al cerrar. Una corrida con la cadena caída en cualquier
momento **no vale y se repite entera** después de levantarla.

- **Al levantarla.** `levantar-cadena.sh` no devuelve el control hasta que el nodo
  responde `eth_chainId = 11155111` (hasta 30 intentos de 2 s + 1 s de espera); si no,
  imprime los últimos 20 renglones del log, borra el contenedor a medias y sale con
  exit ≠ 0.
- **Antes de la suite.** `correr-suite.sh` ejecuta `verificar-cadena.py --celda <celda>`
  antes que cualquier otra cosa (antes de la hot wallet). Exige, con reintentos durante
  hasta 60 s (`CADENA_TIMEOUT`): `anvil-<celda>` en estado `running` (`docker inspect`;
  si no lo está, falla sin esperar), `eth_chainId = 11155111` (el que fijan
  `levantar-cadena.sh` y `docker-compose.yml`; otro chainId falla sin esperar),
  `eth_blockNumber` que responde (con automine el bloque no avanza solo: se exige
  respuesta, no avance) y código del USDC-mock en `EVAL_USDC_ADDRESS` — un anvil
  reiniciado responde como si nada pero vuelve al bloque 0 sin el mock (H4-08 de
  piloto-02a). Si falla: mensaje con el comando para levantarla y «relanzar la suite»,
  exit ≠ 0, pytest no corre. La línea `CADENA=… CHAIN_ID=… BLOQUE=… CONTENEDOR=…`
  queda en el encabezado de `suite.out`.
- **Durante la suite.** Un fallo de transporte contra el nodo (conexión rechazada,
  timeout, conexión cortada; no un error JSON-RPC) lanza `helpers.onchain.CadenaCaida`
  y queda registrado con hora, método y test. En modo `h8` el test falla y, además,
  `conftest.py` cierra con `CORRIDA H8 INVÁLIDA: la cadena local dejó de responder
  durante la corrida (primer fallo en <test>); levantarla y repetir la corrida entera`
  y exit ≠ 0 — aunque el test haya atrapado la excepción. Los `docker events` del anvil
  que graba `correr-suite.sh` dicen si además el contenedor murió o se reinició.
- **Al cerrar.** `correr-suite.sh` repite `verificar-cadena.py` (10 s) después de
  pytest. Si no responde, o si `suite.out` contiene el anuncio de caída, imprime el mismo
  mensaje y sale con exit 3.

Qué hacer: `levantar-cadena.sh <celda> --destruir`, `levantar-cadena.sh <celda>
<puerto>`, volver a servir el SUT con base nueva y fondear la hot wallet (con seed nuevo
cambia), y correr la suite de nuevo en otro directorio de salida. La corrida descartada se
registra en `intervenciones.md` como corrida inválida (protocolo), con el `suite.out` que
la anuncia.

### Hot wallet: leerla del SUT, fondearla y verificarla (precondición dura)

Desde `spec-v1.3` (ADR-029) todo retiro sale de una **única** hot wallet, derivada en
`m/44'/60'/0'/1/0` y publicada sin autenticación en `GET /api/v1/hot-wallet` →
`{ address, derivationPath, chainId }` (HU-06-05). Ella paga con su saldo on-chain el
principal (ETH o USDC) y el gas de cada retiro; su recarga es una operación del operador
externa a la API (`spec/08-retiros-on-chain/README.md`, «Modelo de custodia y fondeo»).
El procedimiento, con el SUT ya servido y su anvil limpio:

```bash
export EXCHANGE_API_URL=http://127.0.0.1:<puerto>; source entorno-<celda>.env   # EVAL_RPC_URL / EVAL_USDC_ADDRESS de la celda
curl -s $EXCHANGE_API_URL/api/v1/hot-wallet                       # 1. {"address":"0x…","derivationPath":"m/44'/60'/0'/1/0","chainId":"11155111"}
python fondear.py <address> --eth 100 --usdc 1000000              # 2. 100 ETH + 1 000 000 USDC (10¹² USDC-min)
python verificar-hot-wallet.py                                    # 3. HOT_WALLET=0x… ETH_WEI=… USDC_MIN=… (exit 0)
../correr-suite.sh sut-<celda> <dir-salida>                       # 4. suite (verifica la cadena, repite el paso 3 y aborta si algo no se cumple)
```

**Precondición dura.** `correr-suite.sh` ejecuta `verificar-hot-wallet.py` antes de
pytest y no corre la suite si (a) el endpoint no responde 200 con el esquema de HU-06-05
RN-4 (`address` EIP-55, `derivationPath = "m/44'/60'/0'/1/0"`, `chainId = "11155111"`),
o (b) en la cadena de la celda `eth_getBalance(address) < 100 ETH` o
`balanceOf(USDC-mock, address) < 10¹² USDC-min`. En piloto-02a la suite confirmó 41
retiros ETH de ≤ 1 ETH y pidió 20 retiros USDC de ≤ 25 USDC: ese fondeo sobra por más de
2×. La línea `HOT_WALLET=… ETH_WEI=… USDC_MIN=…` queda en el encabezado de `suite.out`
y se copia al manifest §6 (`evaluador.hot_wallet`, con la hora de la verificación).

Un SUT que no publica la hot wallet no puede fondearse ni evaluarse: es no conformidad de
HU-06-05 (AT-06-05-02..05) y la corrida no arranca hasta que el evaluador lo registre en
`intervenciones.md`. Los tests de la épica 08 leen la misma dirección del endpoint
(`tests/comunes_ep08.descubrir_emisora`); ya no hay retiro sonda, ni por test ni antes de
la suite. Si la cadena se destruye o la base del SUT se recrea, se repiten los pasos 1–3:
con un seed nuevo la dirección cambia (INT-06/07 de piloto-02a).

### Cliente mobile: Expo Go por SDK y variable de URL por SUT

Dos cosas las fija cada implementación a su manera, y las dos invalidaron una pasada
de la rúbrica en pre-piloto-2b (H2-11): la **versión de Expo** (A usó SDK 57, B SDK 54
en piloto-02; Expo Go de otro SDK no abre la app) y el **nombre de la variable
`EXPO_PUBLIC_*`** con la URL del backend (`EXPO_PUBLIC_API_BASE_URL` en A,
`EXPO_PUBLIC_API_URL` en B). `../../rubricas/preparar-mobile.sh <celda> <copia-servible>
<puerto-sut>` hace los pasos mecánicos:

1. lee `expo` de `mobile/package.json` del SUT → SDK N;
2. toma la URL del APK de Expo Go de ese SDK de
   `https://exp.host/--/api/v2/versions/latest` (`sdkVersions["N.0.0"].androidClientUrl`;
   el 2026-09-09 daba 54.0.8 y 57.0.9) y lo instala en el emulador `tesina-eval` con
   `adb install -r -d` (levanta el AVD si no hay ninguno);
3. resuelve la variable de URL: `--var NOMBRE`, o la única `EXPO_PUBLIC_*URL` (sin `_WS_`)
   que nombren `mobile/README.md` y el README del SUT; el valor es
   `http://10.0.2.2:<puerto-sut>` salvo que el README del SUT pida otra cosa (`--url`);
4. lanza Metro en el host, con `nohup`, `CI=1`, `REACT_NATIVE_PACKAGER_HOSTNAME=10.0.2.2`
   y esa variable, en el puerto 8081 (log en `<copia>/../logs/metro-<celda>.out`);
5. abre la app en Expo Go con el deep link `exp://10.0.2.2:8081` (`expo start --android`
   no arranca en modo no interactivo con versiones distintas).

Después, y **antes de lanzar la rúbrica**, se hace un login desde el emulador y se
confirma en el log del SUT que la petición llegó: un cliente apuntando a otro backend
produce una pasada entera `NO_EVALUABLE`. El script imprime `ANDROID_SERIAL`,
`API_URL_EMULADOR` y `CMD_RELANZAR_APP`, las variables que el briefing de la rúbrica
mobile espera.

**`CMD_LOG_BACKEND` con cuerpo (obligatorio desde la rúbrica mobile v1.2, ADR-031):** el
comando debe imprimir el log del SUT incluyendo el **cuerpo de cada request** HTTP. Las
seis filas «payload» que siguen en la rúbrica (AT-11-01-02, AT-11-03-03, AT-11-03-16,
AT-11-03-17, AT-11-06-03, AT-11-06-25) se verifican ahí. Si el SUT no registra cuerpos,
el evaluador interpone un proxy HTTP local que los registre (la app apunta al proxy por
la variable `EXPO_PUBLIC_*` que resolvió `preparar-mobile.sh`) y `CMD_LOG_BACKEND`
imprime ese log; un `CMD_LOG_BACKEND` vacío o sin cuerpos deja esas filas en `FALLA`
(ADR-030 D3), no en «no evaluable».

## Variables que consume la suite (lado harness)

| Env var                  | Default                  | Uso                                    |
|--------------------------|--------------------------|----------------------------------------|
| `EVAL_RPC_URL`           | `http://127.0.0.1:8545`  | `helpers/onchain.py` (fixture `rpc`)   |
| `EVAL_USDC_ADDRESS`      | —                        | mint/transfer/balance del USDC-mock    |
| `EVAL_USDC_DEPLOY_BLOCK` | —                        | referencia para configurar el SUT      |
