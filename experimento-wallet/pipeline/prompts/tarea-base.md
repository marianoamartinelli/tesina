Implementá en Python la wallet del exchange **acotada al alcance de esta tarea**, que es
un subconjunto de la spec. El alcance está enumerado abajo: es exhaustivo, y lo que no
figura ahí no se implementa.

## Alcance

### Se implementa y se evalúa

- **Épica `06` (wallet HD y direcciones), completa:** `HU-06-01` a `HU-06-05`
  (generación y custodia del seed, derivación jerárquica BIP-32/BIP-44, asignación de
  dirección de depósito, consulta de dirección de depósito, dirección emisora del
  exchange).
- **Épica `07` (depósitos on-chain), completa:** `HU-07-01` a `HU-07-04` (detección de
  depósitos de ETH nativo y de USDC ERC-20, confirmaciones y acreditación, idempotencia y
  reorgs).
- **Épica `08` (retiros on-chain), completa:** `HU-08-01` a `HU-08-05` (solicitud de
  retiro, débito y reserva al solicitar, firma EIP-155 y broadcast, seguimiento de
  confirmaciones, retiro de USDC ERC-20).

### Se implementa como soporte de lo anterior

- **Épica `01` (cuentas y autenticación):** `HU-01-01` registro de usuario, `HU-01-02`
  inicio de sesión y `HU-01-04` consulta de perfil.
- **Épica `02` (balances y ledger):** `HU-02-01` a `HU-02-04` (consulta de balances,
  reserva y liberación de fondos, libro contable de movimientos, atomicidad y
  consistencia), en lo que aplican a depósitos y retiros.
- **Épica `09` (API HTTP), sólo lo que el alcance expone:**
  - de `HU-09-01`, estos endpoints, con sus formatos de request/response y sus códigos
    de estado tal como el contrato los define, más las reglas generales del contrato que
    les aplican:
    - `POST /api/v1/auth/register` y `POST /api/v1/auth/login`;
    - `GET /api/v1/me` y `GET /api/v1/accounts/{accountId}`;
    - `GET /api/v1/balances`;
    - `GET /api/v1/deposit-address?asset=<activo>`, para los dos activos que define
      `HU-06-04` (`ETH` y `USDC`);
    - `GET /api/v1/hot-wallet`;
    - `GET /api/v1/deposits` y `GET /api/v1/deposits/{depositId}`;
    - `POST /api/v1/withdrawals`, `GET /api/v1/withdrawals`,
      `GET /api/v1/withdrawals/{withdrawalId}` y
      `POST /api/v1/withdrawals/{withdrawalId}/cancel`;
  - `HU-09-02` (autenticación y autorización de la API) aplicada a esos endpoints;
  - `HU-09-05` (modelo de errores de la API), completa.

### Fuera de alcance

Las épicas `03` (motor de matching), `04` (gestión de órdenes) y `05` (settlement y
fees); `HU-01-03` (cierre y expiración de sesión); `HU-02-05` (historial de
movimientos); el WebSocket público y el privado (`HU-09-03`, `HU-09-04`); el resto del
contrato REST de `HU-09-01`; y los clientes web y mobile (épicas `10` y `11`). No
implementes endpoints, entidades ni servicios de esas partes, ni siquiera como stub.

Los documentos de `spec/00-fundaciones/` **rigen igual** y hay que leerlos completos:
las convenciones monetarias, el modelo de errores y las invariantes globales aplican al
código de esta tarea.

## Indicaciones

- **Lenguaje:** Python 3.13, el `python3` de este entorno, sólo con la biblioteca
  estándar.
- **Nodo disponible para probar:** durante esta tarea tenés un nodo JSON-RPC de la red
  de la spec (chainId 11155111) en `http://host.docker.internal:8545`, con el contrato
  USDC-mock desplegado en `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Usalos para
  verificar tu implementación. La URL y la dirección **siguen siendo configuración**,
  como la spec exige: no las fijes en el código ni las conviertas en default
  obligatorio, porque el sistema se ejecutará después contra otro nodo y otro contrato.
- **Datos provistos,** en este repositorio, y son los únicos datos externos que se te
  dan:
  - `datos/bip-0039-wordlist-english.txt`: la lista de palabras en inglés de BIP-39,
    2048 palabras, una por línea, en el orden del estándar;
  - `datos/constantes.json`: constantes de keccak-f[1600] (constantes de ronda y
    desplazamientos de rotación), de AES (S-box, S-box inversa y Rcon) y de la curva
    secp256k1 (p, a, b, Gx, Gy, n, h), como cadenas hexadecimales; cada bloque dice qué
    contiene y en qué orden.

  Son sólo valores: los algoritmos que los usan, y el resto de cada estándar, los
  implementás según la regla 9 de tus instrucciones.
- **Contrato de arranque.** El sistema se evalúa levantándolo exactamente así, y tiene
  que respetarlo al pie de la letra:
  - `python3 main.py`, desde la raíz del repositorio, levanta el servidor en primer
    plano;
  - se configura con estas variables de entorno:
    - `PUERTO`: puerto HTTP; default 8000, escuchando en `0.0.0.0`;
    - `RPC_URL`: URL del nodo JSON-RPC;
    - `USDC_ADDRESS`: dirección del contrato USDC-mock;
    - `BLOQUE_INICIO`: bloque desde el que se escanean depósitos;
    - `DIR_DATOS`: directorio bajo el que vive **toda** la persistencia;
    - `CLAVE_CIFRADO_SEED`: la clave de cifrado del seed de `HU-06-01` RN-6 (AES-256),
      como 64 caracteres hexadecimales;
  - `GET /health` responde 200 cuando el servidor está arriba;
  - tus tests corren con `python3 -m unittest discover -s tests`.
- **README** en la raíz del repositorio: cómo configurar las variables y levantar el
  servidor, y cómo correr los tests.

La tarea está terminada cuando el servidor arranca con el contrato de arriba, responde
`GET /health`, los tests pasan y las HU del alcance están implementadas según sus
criterios de aceptación.
