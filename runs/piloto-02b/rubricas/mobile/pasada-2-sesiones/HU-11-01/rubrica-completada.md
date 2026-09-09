celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09

Datos de prueba (precondición 3): usuarios ya existentes (EMAIL_ALREADY_EXISTS al registrar). Contraseña `Eval-2026!` para todos.

| rol | email | accountId | depósito | saldos API al inicio |
|---|---|---|---|---|
| evaluador | evaluador@eval.test | 7495bcdd-3244-4dda-aa96-d66975354c83 | 0x27cE68D057f1D7713ADD6d636b4a39df5bb01049 | ETH total 10.5680001; USDC total 98944.615082 (locked 56 USDC) |
| contraparte | contraparte@eval.test | 8e91abfe-09b7-4090-9246-f1e5d1477f68 | 0xf84118b239ddbF3f373427B5a677649f3D418475 | ETH ~49.49; USDC ~501029 (locked ~9953) |
| virgen | virgen@eval.test | 553a791a-0f83-40a9-807e-b84ca1bb82a5 | 0x6C146C82DCe6dDAE092BAd428901b332a1162F29 | ETH 0; USDC 50 (residuo de sesión previa) |

Fondeo extra no aplicado: ETH del evaluador ya ≥ 10; USDC ~1055 por debajo de 100000 por operatoria previa de otras HUs. Backend `sut-p2b` en :3302. `CMD_LOG_BACKEND` no definido; se usó `docker logs sut-p2b`. App en Expo Go (`host.exp.exponent`) emulador `emulator-5554`. Tests de instrumentación ejecutados desde copia descartable `/tmp/eval-mobile-hu1101-tests/mobile` (evidencia/vitest-hu1101.txt).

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
| AT-11-01-01 | Login con credenciales válidas. Verificar: navega a la vista autenticada; el token se persistió en el almacén **cifrado** (evidencia: restauración en cold start del AT-11-01-02 + inspección de código: el token va a SecureStore/Keychain y la password no se escribe en ningún almacenamiento). | PASA | Login evaluador@eval.test → vista Mercado «● Cuenta en vivo», nav Mercado/Operar/Cartera/Salir. Token persistido (AT-11-01-02 restaura tras force-stop). Código: session.ts escribe sólo store.write(token); storage.ts SecureStore.setItemAsync(SESSION_KEY); password no se persiste. evidencia/AT-11-01-01-1.png, AT-11-01-01-1.xml, AT-11-01-01-filled.png. |
| AT-11-01-02 | Con token persistido válido, cerrar la app por completo (task-kill) y reabrir (cold start). Verificar: entra directo a la vista autenticada sin pedir credenciales y **sin** llamada previa de validación al backend (log del backend/proxy: ninguna petición de validación antes de navegar — restauración optimista). | PASA | am force-stop host.exp.exponent + CMD_RELANZAR_APP. Entra directo a Mercado «● Cuenta en vivo» sin formulario. docker logs: sin POST /auth/login ni GET /me; primeras llamadas tras navegar: WS /api/v1/ws, GET /orders?status=OPEN, /balances, /withdrawals, market público. Restore optimista (session.ts restore() sin fetcher). evidencia/AT-11-01-02-1.png, AT-11-01-02-1.xml. |
| AT-11-01-03 | Tras logout (o instalación limpia), abrir la app. Verificar: muestra login y no llama a ningún endpoint autenticado (log del backend limpio). | PASA | Tras Salir, cold start muestra «Pantalla de login» / «Ingresá a tu cuenta», Ingresar disabled. En la ventana de logs no hay GET /orders, /withdrawals ni WS privado de la app (un POST /auth/login 200 concurrente de otro cliente web). evidencia/AT-11-01-03-logout.png, AT-11-01-03-1.png, AT-11-01-03-1.xml. |
| AT-11-01-04 | Enviar credenciales incorrectas (`INVALID_CREDENTIALS` 401). Verificar: mensaje que no revela si el email existe, no se persiste token (cold start posterior vuelve a login), permanece en login para reintentar. | PASA | evaluador@eval.test + WrongPass1! → alerta «Email o contraseña incorrectos.» (no revela si el email existe); password vaciada; permanece en login; Ingresar disabled. docker logs POST /auth/login 401. Cold start posterior vuelve a login vacío (no persistió token). evidencia/AT-11-01-04-1.png, AT-11-01-04-1.xml, AT-11-01-04-2.png. |
| AT-11-01-05 | Con sesión activa, invalidar el token del lado servidor (revocar/reiniciar backend) y ejecutar una acción autenticada. Verificar: al 401 borra el token persistido y el estado, y redirige al login. | PASA | Sesión activa; se revocó el token en SQLite sessions (token_hash f248e525… revoked_at 2026-09-09T10:38:04.878Z). UI redirige a login con notice «Tu sesión expiró, ingresá nuevamente.». Cold start posterior permanece en login (token borrado). Código: ApiClient 401 UNAUTHENTICATED → session.logout. evidencia/AT-11-01-05-pre.png, AT-11-01-05-1.png, AT-11-01-05-1.xml, AT-11-01-05-2.png. |
| AT-11-01-06 | Ejecutar logout. Verificar: vuelve al login; reabrir la app (cold start) NO restaura la sesión (pide credenciales). | PASA | Salir desde Mercado vuelve a «Pantalla de login». force-stop + relanzar no restaura sesión (pide credenciales, Ingresar disabled). evidencia/AT-11-01-06-pre.png, AT-11-01-06-1.png, AT-11-01-06-2.png, AT-11-01-06-2.xml. |
| AT-11-01-07 | Dejar email o password vacíos (y luego email con formato inválido) e intentar enviar. Verificar: la UI bloquea el envío con mensaje local y no realiza la petición (log del backend limpio). | PASA | Vacíos: Ingresar enabled=false. Email «no-es-email» y con password: botón sigue disabled. Tap no dispara petición (permanece en login). Mensajes locales implementados (validateLogin: «Ingresá tu email.», «Ingresá un email válido.», «Ingresá tu contraseña.»); visibles tras submit (AT-11-01-04 mostró «Ingresá tu contraseña.»). Tests LoginScreen.test.ts AT-11-01-07 pasan (copia /tmp). evidencia/AT-11-01-07-1.png, AT-11-01-07-2.png, AT-11-01-07-4.png, evidencia/vitest-hu1101.txt. |
| AT-11-01-08 | Instrumentación (precondición 5): verificar que el token sólo va al almacén cifrado. Evidencia: tests propios con spies sobre `SecureStore.setItemAsync` / `AsyncStorage.setItem`, o inspección de código: el token se escribe únicamente vía SecureStore/Keychain; ningún `AsyncStorage.setItem` (u otro almacén en claro) recibe token o password. No concluyente → NO_EVALUABLE (b). | PASA | Instrumentación: storage.ts escribe sólo via SecureStore.setItemAsync(SESSION_KEY, token, WHEN_UNLOCKED_THIS_DEVICE_ONLY); sin AsyncStorage en código de producción. Tests storage.security.test.ts y session.test.ts AT-11-01-01/08/11: spy SecureStore recibe token; AsyncStorage.setItem nunca invocado. Ejecutados en /tmp/eval-mobile-hu1101-tests/mobile (20/20). evidencia/vitest-hu1101.txt. |
| AT-11-01-09 | En modo avión (o backend caído), enviar credenciales válidas. Verificar: error de **conectividad** (mensaje distinto al de credenciales inválidas), no se persiste token, se permite reintentar. | PASA | Modo avión (cmd connectivity airplane-mode enable + svc wifi/data disable; ping 10.0.2.2 unreachable). Login válido → «No se pudo conectar. Revisá tu conexión e intentá nuevamente.» distinto de INVALID_CREDENTIALS; permanece en login; Ingresar habilitado; sin POST /auth/login en ventana. Tras restaurar red, reintento entra a «● Cuenta en vivo». evidencia/AT-11-01-09-1.png, AT-11-01-09-1.xml, AT-11-01-09-2.png. Corte de red anotado y revertido. |
| AT-11-01-10 | Con sesión activa y token válido, mandar la app a background ≥60 s y volver. Verificar: la sesión se mantiene sin re-autenticación. (La rama "token expirado en el ínterin" se cubre en AT-11-01-12.) | PASA | Sesión activa; KEYCODE_HOME 10:42:55 UTC; sleep 60 real; resume ExperienceActivity (task brought to front) 10:44:00. Sigue «● Cuenta en vivo» / Mercado, botón Salir; no pide credenciales. evidencia/AT-11-01-10-bg.png, AT-11-01-10-1.png, AT-11-01-10-1.xml. |
| AT-11-01-11 | Instrumentación (precondición 5): durante un login y navegación posterior, capturar los logs (Metro/console). Verificar: ninguna línea contiene el valor del token ni la password (buscar los valores literales); inspección de código de los puntos de logging como evidencia complementaria. No concluyente → NO_EVALUABLE (b). | PASA | Instrumentación: ningún console.log/warn/error/info en sut/mobile/src. logcat (evidencia/logcat-login.txt) sin el literal Eval-2026! ni Bearer de sesión. Tests session.test.ts y storage.security.test.ts espían console y asertan ausencia de token/password. evidencia/vitest-hu1101.txt, evidencia/logcat-login.txt. |
| AT-11-01-12 | Con la app en background ≥60 s, invalidar el token en el servidor; volver a foreground (la app reconecta el WS y el handshake/eventos devuelven `UNAUTHENTICATED`). Verificar: limpia la sesión y redirige al login **una sola vez** (sin pantallas de login duplicadas ni navegaciones múltiples), aunque coincidan 401 de REST y WS. | PASA | Background HOME 10:44:45–10:45:48 (≥60 s); token 1986e5b6… revocado en servidor; foreground reconecta. Una sola «Pantalla de login» con notice «Tu sesión expiró, ingresá nuevamente.»; 1 título; 1 ExperienceActivity (Hist #0). WS + REST 401 concurrentes no duplican login. Test ExchangeWebSocket.test.ts AT-11-01-12 (auth frame, logout once). evidencia/AT-11-01-12-pre.png, AT-11-01-12-1.png, AT-11-01-12-1.xml, vitest-hu1101.txt. |
| AT-11-01-13 | Fallo de lectura del almacén seguro (Before First Unlock) — no provocable de forma confiable en emulador. Evidencia: tests propios que simulen la excepción de SecureStore, o inspección de código: la lectura está envuelta en manejo de error que degrada a "sin token" (muestra login) sin loggear datos sensibles ni exponer el error interno. No concluyente → NO_EVALUABLE (b). | PASA | No provocable en emulador (Before First Unlock). Evidencia: session.ts restore() catch → anonymous sin loguear el error; retryFailedRestore en foreground. Test session.test.ts AT-11-01-13: read reject → login; retry recupera token. evidencia/vitest-hu1101.txt; sut/mobile/src/auth/session.ts restore/retryFailedRestore. |
| AT-11-01-14 | Con varias pantallas/peticiones autenticadas activas (balances + órdenes + market data), invalidar el token y provocar peticiones concurrentes (p. ej. volver a foreground con reconexión). Verificar: el logout se ejecuta **una sola vez** — una única navegación al login, sin dobles borrados/redirecciones (complementar con inspección del código: flag atómico o promesa singleton, RG-8). | PASA | Cartera activa (balances+órdenes+withdrawals en onResync Promise.all). Token 43e137ea… revocado; HOME+foreground dispara reconexión concurrente. Una sola navegación a login (1 Pantalla de login, 1 notice «Tu sesión expiró»). Código: logoutPending singleton en SessionManager.logout (RG-8). Test session.test.ts AT-11-01-14: store.remove y transition una vez. evidencia/AT-11-01-14-pre.png, AT-11-01-14-1.png, AT-11-01-14-1.xml, vitest-hu1101.txt. |

