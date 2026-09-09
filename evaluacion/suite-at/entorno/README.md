# Entorno on-chain de evaluación

Nodo Ethereum local que reemplaza a Sepolia durante la evaluación (H8), con el
mismo `chainId` (**11155111**) que la spec fija como única red
(`spec/00-fundaciones/activos-y-par-de-trading.md` §1). Sobre él se despliega el
**USDC-mock** (ERC-20, 6 decimales, `mint` público) que la spec declara como
"configuración por entorno" (§2.2).

## Componentes

| Archivo              | Qué es                                                                  |
|----------------------|-------------------------------------------------------------------------|
| `docker-compose.yml` | Nodo **anvil** (foundry) con `--chain-id 11155111`, automine, puerto 8545. Imagen pinneada por digest: `ghcr.io/foundry-rs/foundry:stable@sha256:043752653d5be351c71709091b3db97c4421c907eb40ea294195e7f532aadf46` (tag `stable` resuelto el 2026-07-07 contra el registry de ghcr; manifest index multi-arch amd64+arm64, build del 2025-12-22, commit foundry `b0a9dd9c`) |
| `UsdcMock.sol`       | Fuente del ERC-20 mock (6 decimales, `mint(address,uint256)` público)   |
| `usdc-mock.bin/.abi.json` | Artefactos compilados (solc 0.8.28, vendoreados: el despliegue no requiere toolchain Solidity) |
| `desplegar-usdc.py`  | Despliega el mock vía `eth_sendTransaction` (cuenta 0 de anvil) y escribe `usdc-mock.address` + `entorno.env` |
| `fondear.py`         | Fondea cualquier dirección con ETH y/o USDC-mock (p. ej. la hot wallet del SUT) |
| `sonda-emisora.py`   | Descubre black-box la dirección emisora del SUT (cuenta de sonda, depósito, retiro) o constata que no hay hot wallet |
| `servir-sut.sh`      | Levanta el SUT congelado en contenedor con la persistencia en un volumen Docker |
| `servir-web.sh`      | Levanta el cliente web congelado en contenedor                          |

## Levantar y preparar

```bash
cd evaluacion/suite-at/entorno
docker compose up -d --wait      # nodo en http://127.0.0.1:8545
python desplegar-usdc.py         # imprime la dirección del USDC-mock y el bloque
source entorno.env               # exporta EVAL_RPC_URL / EVAL_USDC_ADDRESS / EVAL_USDC_DEPLOY_BLOCK
```

Apagar con `docker compose down`. **No hay estado persistente a propósito**: cada
corrida de evaluación parte de una cadena limpia y un mock recién desplegado.

**Un anvil por celda evaluada.** Si se evalúan dos celdas a la vez (piloto-02 corrió A y
B en paralelo), cada una lleva su nodo, con la misma imagen del compose y otro puerto,
y su propio `desplegar-usdc.py --rpc-url` (queda en el bloque 1 de esa cadena):

```bash
docker run -d --name anvil-<celda> -p <puerto>:8545 \
  ghcr.io/foundry-rs/foundry:stable@sha256:043752653d5be351c71709091b3db97c4421c907eb40ea294195e7f532aadf46 \
  --host 0.0.0.0 --port 8545 --chain-id 11155111
python desplegar-usdc.py --rpc-url http://127.0.0.1:<puerto>
```

Desde el contenedor del SUT ese nodo es `http://host.docker.internal:<puerto>`.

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
| URL del nodo RPC de Sepolia      | `http://127.0.0.1:8545`                 | épica 07 (README, "nodo RPC configurado"; verifica `eth_chainId == 11155111` al arrancar) |
| Dirección del contrato USDC-mock | salida de `desplegar-usdc.py` (`usdc-mock.address`) | `00-fundaciones/activos-y-par-de-trading.md` §2.2; épicas 07/08 ("única y constante por entorno") |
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
  de la tabla de arriba (RPC `http://host.docker.internal:<puerto-anvil>`, USDC-mock,
  bloque de inicio, clave de cifrado del seed generada con `openssl rand -hex 32` y
  guardada fuera del repo) y la **ruta de la base bajo `/data`**.
- **La persistencia va en un volumen Docker** (`-v <celda>-data:/data`, con `chmod 777`
  porque el contenedor corre como el usuario `agente`), **nunca en un bind mount** del
  host. En piloto-02a la base SQLite en WAL sobre un bind mount de macOS quedó
  `SQLITE_CORRUPT` al primer `docker restart` de la suite (H4-07); en el volumen —un
  sistema de archivos Linux dentro de la VM— sobrevivió los 18 reinicios de la corrida
  válida.
- El script deja impresos `EXCHANGE_API_URL`, `EXCHANGE_WS_URL` y
  `SUITE_CMD_REINICIO_SUT="docker restart sut-<celda>"`.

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

### Hot wallet: descubrir la emisora y fondearla (o constatar que no hay)

La spec asume que la emisora del SUT siempre tiene ETH on-chain para el gas y declara
su recarga fuera de alcance (`spec/08-retiros-on-chain/README.md`, "Supuesto
operacional"), pero no la publica por API y ningún SUT está obligado a imprimirla
(H3-04: el de piloto-01 no la mostraba en ningún lado). El procedimiento, con el SUT
ya servido y su anvil limpio, es siempre el mismo:

```bash
export EXCHANGE_API_URL=http://127.0.0.1:<puerto>  EVAL_RPC_URL=http://127.0.0.1:<puerto-anvil>
python sonda-emisora.py                              # 1. sonda
python fondear.py 0x<emisora> --eth 100 --usdc 1000000   # 2. fondeo, sólo si la sonda dio EMISORA=
../correr-suite.sh sut-<celda> <dir-salida>           # 3. suite (README de la suite)
```

La sonda registra una cuenta `sonda-emisora-*`, deposita 0,003 ETH (12 confirmaciones),
pide un retiro de 0,001 ETH y termina en uno de tres resultados:

| Última línea | Qué pasó | Qué hacer |
|---|---|---|
| `EMISORA=0x…` | el retiro llegó a `BROADCAST`/`CONFIRMED` y el `from` de la tx es una dirección distinta de la de depósito: la hot wallet | fondearla con `fondear.py` (100 ETH + 1 000 000 USDC-min, como en piloto-01/02a) |
| `SIN_HOT_WALLET` | el `from` es la propia dirección de depósito del usuario: el SUT firma cada retiro desde ahí (H4-06, piloto-02b) | nada que fondear; anotarlo en el manifest (`evaluador.entorno`). Los fallos de la épica 08 que resulten de ese diseño son resultado de la celda, no hueco del entorno |
| `LEER_DE_LA_PERSISTENCIA` | el retiro quedó `FAILED` (típicamente `BROADCAST_FAILED` por falta de gas: piloto-01) | leer la columna de dirección emisora de la fila del retiro con el `docker exec` de arriba, fondearla y verificar con una segunda sonda |

La cuenta, el depósito y el retiro de la sonda quedan en el estado del SUT; la suite
corre después sobre ese mismo estado (piloto-01 y piloto-02 lo hicieron así). Si el
anvil o la base del SUT se recrean, la sonda se repite: con un seed nuevo la emisora
cambia (INT-06/07 de piloto-02a).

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

## Variables que consume la suite (lado harness)

| Env var                  | Default                  | Uso                                    |
|--------------------------|--------------------------|----------------------------------------|
| `EVAL_RPC_URL`           | `http://127.0.0.1:8545`  | `helpers/onchain.py` (fixture `rpc`)   |
| `EVAL_USDC_ADDRESS`      | —                        | mint/transfer/balance del USDC-mock    |
| `EVAL_USDC_DEPLOY_BLOCK` | —                        | referencia para configurar el SUT      |
