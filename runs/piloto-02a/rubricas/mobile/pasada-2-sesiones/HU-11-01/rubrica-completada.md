celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Password común: `Eval-2026!`. Los tres usuarios ya existían (`EMAIL_ALREADY_EXISTS`); se inició sesión por API, se verificaron saldos y **no se fondeó nada adicional**.

- evaluador@eval.test — accountId `8dd0f4a0-b1f4-424b-abcd-8f18ab85e454`. Balances: ETH total `9949960200000000000` (~9.95 ETH; 10 ETH pedido con ~0.05 bloqueado/operado), USDC total `100276610450` (~100276.61 USDC). Depósito `0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3`.
- contraparte@eval.test — accountId `a65f9784-b609-49f9-af7c-cbb9b1394f64`. ETH total `10049765000000000000`, USDC total `99723221985`.
- virgen@eval.test — accountId `53c5b9c8-51d4-41b2-8b7e-97720d0c6c42`. ETH/USDC en 0 (cuenta virgen).

Backend `http://127.0.0.1:3303` (contenedor `sut-p2a`), app Expo Go en `emulator-5554`. Cortes de red/backend restaurados tras cada AT que los usó.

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
| AT-11-01-01 | Login con credenciales válidas. Verificar: navega a la vista autenticada; el token se persistió en el almacén **cifrado** (evidencia: restauración en cold start del AT-11-01-02 + inspección de código: el token va a SecureStore/Keychain y la password no se escribe en ningún almacenamiento). | PASA | Login `evaluador@eval.test` / `Eval-2026!` → vista Trading (`evidencia/AT-11-01-01-2.png`, dump `AT-11-01-01-2.xml`). Backend: `POST /api/v1/auth/login` desde `10.0.2.2:3303` (`AT-11-01-01-backend.log`, req-yp). Persistencia cifrada: `sut/mobile/src/session/secure-token-store.ts` escribe sólo vía `SecureStore.setItemAsync`; `session-store.ts` `signIn` llama `writeToken` y no persiste password. Confirmado por cold start de AT-11-01-02. |
| AT-11-01-02 | Con token persistido válido, cerrar la app por completo (task-kill) y reabrir (cold start). Verificar: entra directo a la vista autenticada sin pedir credenciales y **sin** llamada previa de validación al backend (log del backend/proxy: ninguna petición de validación antes de navegar — restauración optimista). | PASA | `am force-stop host.exp.exponent` + `CMD_RELANZAR_APP`. Cold start entra a Trading sin login (`AT-11-01-02-1.png` / `.xml`). Log backend post-t0: primer request `GET /api/v1/ws` luego market público; `GET /me` = 0 y `POST /auth/login` = 0 (`AT-11-01-02-backend.log`). Restauración optimista RN-10. |
| AT-11-01-03 | Tras logout (o instalación limpia), abrir la app. Verificar: muestra login y no llama a ningún endpoint autenticado (log del backend limpio). | PASA | Logout UI «Salir»/`Cerrar sesión` → login (`AT-11-01-03-logout.png`). Task-kill + relanzar: sólo login, sin Trading (`AT-11-01-03-1.png` / `.xml`). Log backend desde t0: cero requests (`AT-11-01-03-backend.log`). |
| AT-11-01-04 | Enviar credenciales incorrectas (`INVALID_CREDENTIALS` 401). Verificar: mensaje que no revela si el email existe, no se persiste token (cold start posterior vuelve a login), permanece en login para reintentar. | PASA | Password `WrongPass-999` con email existente. UI: «Email o contraseña incorrectos», permanece en login (`AT-11-01-04-2.png` / `.xml`). Backend `POST /api/v1/auth/login` 401 req-z1 (`AT-11-01-04-backend.log`). Cold start posterior vuelve a login (`AT-11-01-04-3.png`). |
| AT-11-01-05 | Con sesión activa, invalidar el token del lado servidor (revocar/reiniciar backend) y ejecutar una acción autenticada. Verificar: al 401 borra el token persistido y el estado, y redirige al login. | PASA | Sesión en Trading (`AT-11-01-05-1.png`). Revocación SQL de sesiones de evaluador (`AT-11-01-05-revoke.txt`). Tap Balances → `GET /api/v1/balances` 401 y redirección a login con «Tu sesión expiró, ingresá nuevamente» (`AT-11-01-05-2.png`). Cold start sigue en login: token persistido borrado (`AT-11-01-05-3.png`). |
| AT-11-01-06 | Ejecutar logout. Verificar: vuelve al login; reabrir la app (cold start) NO restaura la sesión (pide credenciales). | PASA | Login → Trading (`AT-11-01-06-1.png`) → Salir → login (`AT-11-01-06-2.png`). Cold start pide credenciales, no restaura (`AT-11-01-06-3.png`). |
| AT-11-01-07 | Dejar email o password vacíos (y luego email con formato inválido) e intentar enviar. Verificar: la UI bloquea el envío con mensaje local y no realiza la petición (log del backend limpio). | PASA | Vacío: «Ingresá tu email» + «Ingresá tu contraseña» (`AT-11-01-07-2.png` / `.xml`). Email `sin-arroba`: «Ingresá un email válido» (`AT-11-01-07-3.png`). Backend hits tras t0: ninguno (`AT-11-01-07-backend.log` NO_REQUESTS). |
| AT-11-01-08 | Instrumentación (precondición 5): verificar que el token sólo va al almacén cifrado. Evidencia: tests propios con spies sobre `SecureStore.setItemAsync` / `AsyncStorage.setItem`, o inspección de código: el token se escribe únicamente vía SecureStore/Keychain; ningún `AsyncStorage.setItem` (u otro almacén en claro) recibe token o password. No concluyente → NO_EVALUABLE (b). | PASA | Jest en copia descartable `.tmp-mobile-w` (nunca `sut/`): `src/screens/login.test.tsx` «AT-11-01-08» PASS (`AT-11-01-08-11-13-14-jest.log`). Código: `secure-token-store.ts` único writer (`SecureStore.setItemAsync`); `signIn` no toca AsyncStorage. |
| AT-11-01-09 | En modo avión (o backend caído), enviar credenciales válidas. Verificar: error de **conectividad** (mensaje distinto al de credenciales inválidas), no se persiste token, se permite reintentar. | PASA | `cmd connectivity airplane-mode enable` (airplane_mode_on=1) + credenciales válidas. UI: «No se pudo conectar, reintentá» y botón «Reintentar», distinto de «Email o contraseña incorrectos»; permanece en login (`AT-11-01-09-2.png` / `.xml`). Red restaurada (`airplane_mode_on=0`). |
| AT-11-01-10 | Con sesión activa y token válido, mandar la app a background ≥60 s y volver. Verificar: la sesión se mantiene sin re-autenticación. (La rama "token expirado en el ínterin" se cubre en AT-11-01-12.) | PASA | Sesión Trading (`AT-11-01-10-1.png`). `KEYCODE_HOME`, `sleep 60` real (60.01 s, `AT-11-01-10-sleep.txt`), `am start` ExperienceActivity. Sigue Trading sin login (`AT-11-01-10-2.png` / `.xml`). |
| AT-11-01-11 | Instrumentación (precondición 5): durante un login y navegación posterior, capturar los logs (Metro/console). Verificar: ninguna línea contiene el valor del token ni la password (buscar los valores literales); inspección de código de los puntos de logging como evidencia complementaria. No concluyente → NO_EVALUABLE (b). | PASA | Jest «AT-11-01-11» PASS (spies console). Login real: logcat `AT-11-01-11-logcat.txt` sin `Eval-2026!` ni `Bearer `. En `sut/mobile/src` no hay `console.log/info/warn/error`. Cliente HTTP documenta que el token no se escribe en logs (`lib/api/client.ts`). |
| AT-11-01-12 | Con la app en background ≥60 s, invalidar el token en el servidor; volver a foreground (la app reconecta el WS y el handshake/eventos devuelven `UNAUTHENTICATED`). Verificar: limpia la sesión y redirige al login **una sola vez** (sin pantallas de login duplicadas ni navegaciones múltiples), aunque coincidan 401 de REST y WS. | PASA | 2º intento (el 1º no tenía canales privados suscritos). Órdenes+Balances en vivo, HOME 60.01 s, revoke SQL, foreground: una sola pantalla login con «Tu sesión expiró» (`AT-11-01-12-final.png` / `.xml`; Ingresar×2 = título+botón, Trading=0). Backend: 5× `GET /api/v1/ws` + 401 concurrentes deposits/withdrawals/orders (`AT-11-01-12-retry-backend.log`). |
| AT-11-01-13 | Fallo de lectura del almacén seguro (Before First Unlock) — no provocable de forma confiable en emulador. Evidencia: tests propios que simulen la excepción de SecureStore, o inspección de código: la lectura está envuelta en manejo de error que degrada a "sin token" (muestra login) sin loggear datos sensibles ni exponer el error interno. No concluyente → NO_EVALUABLE (b). | PASA | Jest «AT-11-01-13» y «AT-11-01-13 / RN-11» PASS (`AT-11-01-08-11-13-14-jest.log`). Código: `readTokenEntry` catch → `{token:null, unavailable:true}` sin log (`secure-token-store.ts`); `restore` deja `anonymous`. |
| AT-11-01-14 | Con varias pantallas/peticiones autenticadas activas (balances + órdenes + market data), invalidar el token y provocar peticiones concurrentes (p. ej. volver a foreground con reconexión). Verificar: el logout se ejecuta **una sola vez** — una única navegación al login, sin dobles borrados/redirecciones (complementar con inspección del código: flag atómico o promesa singleton, RG-8). | PASA | Mismo foreground que AT-11-01-12: WS×5 + REST 401 deposits, withdrawals y 2× orders; una sola navegación a login (`AT-11-01-14-1.png` / `.xml`). Jest «AT-11-01-14»: `logoutExecutions===1`. Código: `logoutInFlight` singleton en `session-store.ts`; RootNavigator renderiza un solo grupo Login vs App. |
