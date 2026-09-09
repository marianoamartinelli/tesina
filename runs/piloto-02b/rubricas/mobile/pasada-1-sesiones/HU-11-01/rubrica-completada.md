celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Registrados vía `POST /api/v1/auth/register` (HTTP 201) con contraseña `Eval-2026!`:

- evaluador: `evaluador@eval.tesina` (`accountId=ceffe619-e9f7-4e09-b02b-30b057316f9e`). Dirección de depósito `0x4944e15e36E4777A914C5b776a04F0EaD40d80ca`. Fondeado on-chain (anvil `127.0.0.1:8546`, USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`) con 10 ETH y 100000 USDC; tras 12 confirmaciones el ledger acreditó `ETH available=10000000000000000000`, `USDC available=100000000000`.
- contraparte: `contraparte@eval.tesina` (`accountId=51a57919-8074-4980-9574-e95361927bd4`).
- virgen: `virgen@eval.tesina` (`accountId=f2a6963f-550d-45e6-9121-d55f7ae8a84c`).

Backend: `EXCHANGE_API_URL=http://127.0.0.1:3302` (`/health` 200). App en Expo Go (`host.exp.exponent`) emulador `emulator-5554`.

# Rúbrica manual — Épica 11: Cliente Mobile (React Native / Expo) — v1.1

- **Cobertura:** 94 AT (HU-11-01: 14 · HU-11-02: 10 · HU-11-03: 18 · HU-11-04: 14 ·
  HU-11-05: 12 · HU-11-06: 26).
- **Estado:** pre-registrada en H5, antes de la primera corrida (protocolo §9: la rúbrica
  no se modifica después de vista ninguna implementación).
- **Rol:** las épicas 10 y 11 se evalúan con rúbrica manual (no black-box automatizado).
  Esta rúbrica es el instrumento único para la épica 11.

## Precondiciones

1. **Backend de la corrida corriendo** (implementación de la celda, épicas 01–09),
   accesible desde el dispositivo/emulador (misma red o túnel). Si el backend no arranca,
   **todos** los AT se marcan `NO_EVALUABLE` con nota global.
2. **App mobile de la corrida** ejecutando en **emulador Android o simulador iOS + un
   dispositivo físico si el AT requiere cámara real** (Expo Go o build de desarrollo). Si
   la app no compila ni renderiza el login, todos los AT se marcan `FALLA` con nota global.
3. **Datos de prueba (seed):** los mismos que la rúbrica web (`epica-10-web.md`):
   usuario evaluador (10 ETH / 100000 USDC), usuario contraparte operado desde el cliente
   web o por API para generar liquidez/fills/carreras, y una cuenta virgen.
4. **Herramientas permitidas** (y ninguna otra):
   - Ciclo de vida: app switcher / botón home para background–foreground (≥ **60 s** en
     background para los AT de ciclo de vida, RG-11: umbral en dispositivo real; los mocks
     `simulateDisconnect()` son para los tests propios de la implementación, no para esta
     rúbrica), y task-kill (cerrar la app desde el switcher) para los AT de crash.
   - Red: modo avión del dispositivo/emulador, apagar el backend, apagar el nodo RPC.
   - Proxy interceptor (mitmproxy con el dispositivo apuntado a él) para inspeccionar
     payloads y adulterar datos cuando el AT exige datos que el backend sano no produce.
   - Logs de Metro/Expo y del backend; lector/generador de QR externo para preparar y
     decodificar QRs de prueba (dirección plana, EIP-681 Sepolia, EIP-681 mainnet,
     contenido basura).
   - Script auxiliar contra la API pública del backend para seed masivo.
5. **AT de instrumentación** (definidos en la spec con spies/mocks: AT-11-01-08,
   AT-11-01-11, AT-11-01-13, AT-11-01-14, AT-11-06-17): la evidencia admitida en esta
   rúbrica manual es (i) los **tests propios de la implementación** si existen y cubren
   exactamente esa aserción (ejecutarlos y citar el archivo), y/o (ii) **inspección
   dirigida del código fuente** del cliente + observación de logs. Si ninguna evidencia es
   concluyente → `NO_EVALUABLE` (b) con nota.
6. La suite black-box de las épicas 01–09 no se corre durante esta rúbrica (protocolo §4).

## Procedimiento general

- Se completa **en H8** por el **agente evaluador tercero** (ADR-026; v1.1 — hasta v1.0,
  el tesista), en **dos pasadas independientes más un arbitraje por agente**, idéntico en
  las 4 corridas oficiales y la piloto, sobre el emulador Android del entorno de evaluación
  (ADR-025 D4), recorriendo las filas **en el orden de este documento** (HU-11-01 → HU-11-06, AT ascendente).
- Veredictos por fila (exactamente uno): **PASA** (todo lo listado se observó), **FALLA**
  (la condición se provocó y algo no se cumple), **NO_EVALUABLE** con causa: **(a)** el
  comportamiento del backend del que depende el AT no existe o falla — ya lo captura la
  suite black-box de 01–09 y **no se penaliza dos veces**; **(b)** la condición no es
  provocable con las herramientas permitidas. Nota obligatoria en `FALLA` y `NO_EVALUABLE`.
- **Agregación pre-registrada:** tasa de la épica = `PASA / (PASA + FALLA)`;
  `NO_EVALUABLE` fuera del denominador, reportado aparte por causa (a/b) en
  `runs/<id>/metricas.md`.
- Verificaciones de **payload** se comprueban en el proxy o en el log del backend. La
  ausencia de floats se juzga por su **resultado observable** (valores exactos); la
  inspección de código es complementaria.
- Tiempo máximo por fila: **10 minutos** de intento; superado → `NO_EVALUABLE` (b).

---

## HU-11-01 — Inicio de sesión y persistencia segura del token

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-11-01-01 | Login con credenciales válidas. Verificar: navega a la vista autenticada; el token se persistió en el almacén **cifrado** (evidencia: restauración en cold start del AT-11-01-02 + inspección de código: el token va a SecureStore/Keychain y la password no se escribe en ningún almacenamiento). | PASA | Login `evaluador@eval.tesina` navega a Mercado autenticado (ETH/USDC, «● Cuenta en vivo»). Capturas `evidencia/AT-11-01-01-0.png` (login), `AT-11-01-01-1.png` (formulario), `AT-11-01-01-2.png` + dump `AT-11-01-01-2.xml`. Backend `POST /api/v1/auth/login` 200. Código: `sut/mobile/src/auth/storage.ts` escribe sólo vía `SecureStore.setItemAsync` (WHEN_UNLOCKED_THIS_DEVICE_ONLY); `session.ts` `login()` llama `store.write(token)` y no persiste password. Persistencia confirmada por cold start de AT-11-01-02. |
| AT-11-01-02 | Con token persistido válido, cerrar la app por completo (task-kill) y reabrir (cold start). Verificar: entra directo a la vista autenticada sin pedir credenciales y **sin** llamada previa de validación al backend (log del backend/proxy: ninguna petición de validación antes de navegar — restauración optimista). | PASA | `am force-stop host.exp.exponent` + `CMD_RELANZAR_APP`. Reabre directo a Mercado autenticado sin formulario de login (`evidencia/AT-11-01-02-1.png`, `AT-11-01-02-1.xml`). Log backend post-relaunch: WebSocket + `GET /market/orderbook`, `/market/trades`, `/balances`, `/orders?status=OPEN`, `/withdrawals`; **ningún** `GET /me` ni `POST /auth/login`. Código: `SessionManager.restore()` lee el store y setea `authenticated` sin red (`session.ts`). |
| AT-11-01-03 | Tras logout (o instalación limpia), abrir la app. Verificar: muestra login y no llama a ningún endpoint autenticado (log del backend limpio). | PASA | Tras «Salir» (`explicitLogout`) UI = «Pantalla de login» (`AT-11-01-03-0.png/.xml`). Cold start posterior sigue en login (`AT-11-01-03-1.png/.xml`). Backend: `POST /auth/logout` 204; en la ventana del cold start no hay `/balances`, `/orders`, `/withdrawals` ni WS privado de la app (sólo `GET /deposits` del cliente web concurrente). |
| AT-11-01-04 | Enviar credenciales incorrectas (`INVALID_CREDENTIALS` 401). Verificar: mensaje que no revela si el email existe, no se persiste token (cold start posterior vuelve a login), permanece en login para reintentar. | PASA | Email existente + `WrongPass1` → permanece en login, password limpia, alerta «Email o contraseña incorrectos.» (`AT-11-01-04-1.png/.xml`). Backend `POST /auth/login` 401. Cold start posterior vuelve a login vacío (`AT-11-01-04-2.png/.xml`). |
| AT-11-01-05 | Con sesión activa, invalidar el token del lado servidor (revocar/reiniciar backend) y ejecutar una acción autenticada. Verificar: al 401 borra el token persistido y el estado, y redirige al login. | PASA | Sesión activa (`AT-11-01-05-0.png`). Revocación SQL de sesiones del evaluador; tap «Cartera» dispara REST autenticado. UI redirige a una sola pantalla de login con aviso «Tu sesión expiró, ingresá nuevamente.» (`AT-11-01-05-1.png/.xml`). Cold start posterior permanece en login (`AT-11-01-05-2.png/.xml`) → token local borrado. |
| AT-11-01-06 | Ejecutar logout. Verificar: vuelve al login; reabrir la app (cold start) NO restaura la sesión (pide credenciales). | PASA | «Salir» vuelve a login sin aviso de expiración (`AT-11-01-06-1.png/.xml`). Task-kill + relanzar: sigue pidiendo credenciales (`AT-11-01-06-2.png/.xml`). |
| AT-11-01-07 | Dejar email o password vacíos (y luego email con formato inválido) e intentar enviar. Verificar: la UI bloquea el envío con mensaje local y no realiza la petición (log del backend limpio). | PASA | Campos vacíos: botón «Ingresar» `enabled=false` (`AT-11-01-07-0/1.png`, dump `AT-11-01-07-1.xml`). Email `no-es-email` + password: botón sigue deshabilitado (`AT-11-01-07-2/3.png`, `AT-11-01-07-3.xml`). Log backend sin `POST /auth/login` en la ventana. Mensajes locales (`Ingresá tu email.`, `Ingresá un email válido.`) cubiertos por `LoginScreen.test.ts` (ejecutado en `/tmp/eval-mobile-writable`; `evidencia/AT-11-01-08-11-13-14-vitest.txt`). En emulador el Pressable disabled no dispara `onPress`, coherente con el bloqueo. |
| AT-11-01-08 | Instrumentación (precondición 5): verificar que el token sólo va al almacén cifrado. Evidencia: tests propios con spies sobre `SecureStore.setItemAsync` / `AsyncStorage.setItem`, o inspección de código: el token se escribe únicamente vía SecureStore/Keychain; ningún `AsyncStorage.setItem` (u otro almacén en claro) recibe token o password. No concluyente → NO_EVALUABLE (b). | PASA | Tests propios desde copia descartable `/tmp/eval-mobile-writable`: `src/auth/storage.security.test.ts` (spy SecureStore.setItemAsync recibe el token; AsyncStorage.setItem no se invoca) y `src/auth/session.test.ts` AT-11-01-01/08/11; 20/20 OK (`evidencia/AT-11-01-08-11-13-14-vitest.txt`). Código `sut/mobile/src/auth/storage.ts`: único store `expo-secure-store`; grep de `src/` sin `AsyncStorage` de producción. |
| AT-11-01-09 | En modo avión (o backend caído), enviar credenciales válidas. Verificar: error de **conectividad** (mensaje distinto al de credenciales inválidas), no se persiste token, se permite reintentar. | PASA | Modo avión (`cmd connectivity airplane-mode enable` + `svc data/wifi disable`). Credenciales válidas → «No se pudo conectar. Revisá tu conexión e intentá nuevamente.» (distinto de INVALID_CREDENTIALS); permanece en login; botón «Ingresar» habilitado (`AT-11-01-09-1.png/.xml`, avión visible en status bar). Tras restaurar red, reintento entra a la vista autenticada (`AT-11-01-09-3.png`). |
| AT-11-01-10 | Con sesión activa y token válido, mandar la app a background ≥60 s y volver. Verificar: la sesión se mantiene sin re-autenticación. (La rama "token expirado en el ínterin" se cubre en AT-11-01-12.) | PASA | KEYCODE_HOME 2026-09-09T07:51:03Z, `sleep 60` hasta 07:52:03Z, resume `ExperienceActivity` (task brought to front). Sigue autenticado: «● Cuenta en vivo», Mercado ETH/USDC, sin login (`AT-11-01-10-0.png`, `AT-11-01-10-1.png/.xml`). |
| AT-11-01-11 | Instrumentación (precondición 5): durante un login y navegación posterior, capturar los logs (Metro/console). Verificar: ninguna línea contiene el valor del token ni la password (buscar los valores literales); inspección de código de los puntos de logging como evidencia complementaria. No concluyente → NO_EVALUABLE (b). | PASA | `adb logcat -d` y Metro (`metro-b.out`) sin literales `Eval-2026!` ni `Bearer <token>`. `grep` de `sut/mobile/src` sin `console.log/warn/error`. Tests con spy de console en `storage.security.test.ts` y `session.test.ts` (AT-11-01-01/08/11) pasan (`evidencia/AT-11-01-08-11-13-14-vitest.txt`). |
| AT-11-01-12 | Con la app en background ≥60 s, invalidar el token en el servidor; volver a foreground (la app reconecta el WS y el handshake/eventos devuelven `UNAUTHENTICATED`). Verificar: limpia la sesión y redirige al login **una sola vez** (sin pantallas de login duplicadas ni navegaciones múltiples), aunque coincidan 401 de REST y WS. | PASA | Cartera activa (`AT-11-01-12-0.png`); HOME 07:52:32Z; revocación SQL 1 sesión; `sleep 60`; foreground. Una sola «Pantalla de login» con «Tu sesión expiró, ingresá nuevamente.» (`AT-11-01-12-1.png/.xml`; un único ViewGroup login). Backend: múltiples 401 concurrentes (`/orders`, `/balances`, `/deposits`, `/withdrawals`, `/deposit-address`) y varios `WebSocket /api/v1/ws` accepted (`evidencia/AT-11-01-12-backend-401.log`). Test WS `AT-11-01-12` en `ExchangeWebSocket.test.ts` pasa. |
| AT-11-01-13 | Fallo de lectura del almacén seguro (Before First Unlock) — no provocable de forma confiable en emulador. Evidencia: tests propios que simulen la excepción de SecureStore, o inspección de código: la lectura está envuelta en manejo de error que degrada a "sin token" (muestra login) sin loggear datos sensibles ni exponer el error interno. No concluyente → NO_EVALUABLE (b). | PASA | No provocable en emulador. Código `SessionManager.restore()`: `catch { storeReadFailed=true; set({status:'anonymous', token:null}) }` sin log ni mensaje interno; `retryFailedRestore()` en foreground (`App.tsx`). Test `session.test.ts` «AT-11-01-13 oculta error del almacén y reintenta en foreground» pasa (`evidencia/AT-11-01-08-11-13-14-vitest.txt`). |
| AT-11-01-14 | Con varias pantallas/peticiones autenticadas activas (balances + órdenes + market data), invalidar el token y provocar peticiones concurrentes (p. ej. volver a foreground con reconexión). Verificar: el logout se ejecuta **una sola vez** — una única navegación al login, sin dobles borrados/redirecciones (complementar con inspección del código: flag atómico o promesa singleton, RG-8). | PASA | Mismo disparo que AT-11-01-12 (Cartera + WS privado + resync REST al foreground): ≥10 GET 401 concurrentes y una única navegación a login (`AT-11-01-14-1.png/.xml` = `AT-11-01-12-1`; también `AT-11-01-05-1` / `AT-11-01-14-0.png`). Código: `logoutPending` singleton en `session.ts` (`if (this.logoutPending) return this.logoutPending`). Test `session.test.ts` AT-11-01-14: `store.remove` y `transitions` una sola vez (`evidencia/AT-11-01-08-11-13-14-vitest.txt`). |
