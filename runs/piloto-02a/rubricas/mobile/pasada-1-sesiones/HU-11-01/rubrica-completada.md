celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Registrados contra `POST /api/v1/auth/register` (password `Eval-2026!` para todos). Backend vivo: contenedor `sut-p2a` (`EXCHANGE_API_URL=http://127.0.0.1:3303`; RPC del SUT `http://host.docker.internal:8547` / host `127.0.0.1:8547`). USDC-mock `0x5FbDB2315678afecb367f032d93F642f64180aa3`.

| Rol | Email | accountId | Dirección de depósito | Saldos ledger |
|-----|-------|-----------|------------------------|---------------|
| evaluador | evaluador@eval.test | 8dd0f4a0-b1f4-424b-abcd-8f18ab85e454 | 0xE7eF1d71b7D2dc8420a84F4F7C64DC985cb3c0C3 | 10 ETH / 100000 USDC (fondeo on-chain + `anvil_mine` 13 bloques) |
| contraparte | contraparte@eval.test | a65f9784-b609-49f9-af7c-cbb9b1394f64 | 0xF4Dc95849c7427695e945eB937f24DeDedD20B45 | 10 ETH / 100000 USDC (mismo fondeo) |
| virgen | virgen@eval.test | 53c5b9c8-51d4-41b2-8b7e-97720d0c6c42 | no fondeada | 0 / 0 |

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
| AT-11-01-01 | Login con credenciales válidas. Verificar: navega a la vista autenticada; el token se persistió en el almacén **cifrado** (evidencia: restauración en cold start del AT-11-01-02 + inspección de código: el token va a SecureStore/Keychain y la password no se escribe en ningún almacenamiento). | PASA | Login `evaluador@eval.test` / `Eval-2026!` → vista Trading (tabs autenticados, botón Salir). Capturas `evidencia/AT-11-01-01-1.png` (formulario) y `AT-11-01-01-2.png` (Trading); dumps `AT-11-01-01-1.xml` / `AT-11-01-01-2.xml`. Backend: `POST /api/v1/auth/login` host `10.0.2.2:3303` status 200 (req-35w), sin `GET /me`. Código: `sut/mobile/src/session/secure-token-store.ts` escribe sólo vía `SecureStore.setItemAsync`; la password vive en estado del form (`LoginScreen.tsx`) y se limpia al éxito. Persistencia confirmada por cold start de AT-11-01-02. |
| AT-11-01-02 | Con token persistido válido, cerrar la app por completo (task-kill) y reabrir (cold start). Verificar: entra directo a la vista autenticada sin pedir credenciales y **sin** llamada previa de validación al backend (log del backend/proxy: ninguna petición de validación antes de navegar — restauración optimista). | PASA | `am force-stop host.exp.exponent` + `CMD_RELANZAR_APP`. Reabre en Trading sin login (`evidencia/AT-11-01-02-1.png` / `.xml`). Log backend emulador tras el cold start: `GET /api/v1/ws`, `GET /api/v1/market/orderbook`, `GET /api/v1/market/trades` (req-36e..36i); **ningún** `GET /me` ni `POST /auth/login`. Restauración optimista RN-10. |
| AT-11-01-03 | Tras logout (o instalación limpia), abrir la app. Verificar: muestra login y no llama a ningún endpoint autenticado (log del backend limpio). | PASA | Logout UI → login (`AT-11-01-03-0.png`). Task-kill + relanzar → login de nuevo (`AT-11-01-03-1.png` / `.xml`, `login-submit` presente, sin `trading-screen`). Tras el `POST /auth/logout` (req-36j, 204) **no** hubo nuevas requests del emulador (`10.0.2.2`) al reabrir. |
| AT-11-01-04 | Enviar credenciales incorrectas (`INVALID_CREDENTIALS` 401). Verificar: mensaje que no revela si el email existe, no se persiste token (cold start posterior vuelve a login), permanece en login para reintentar. | PASA | Password `wrong-pass-99` sobre email existente. UI: `login-error` = "Email o contraseña incorrectos" (no menciona existencia). Sigue en login. Backend req-36k `POST /auth/login` **401**. Cold start posterior: login vacío (`AT-11-01-04-2.png`, `AT-11-01-04-3.png`). |
| AT-11-01-05 | Con sesión activa, invalidar el token del lado servidor (revocar/reiniciar backend) y ejecutar una acción autenticada. Verificar: al 401 borra el token persistido y el estado, y redirige al login. | PASA | Sesión en Trading (`AT-11-01-05-0.png`). Revocación SQL `UPDATE sessions SET revoked_at=datetime("now")` en `/data/exchange.db` del SUT. Al disparar acción autenticada la UI muestra login + aviso "Tu sesión expiró, ingresá nuevamente" (`login-notice`, `AT-11-01-05-2.png` / `AT-11-01-05-3.png`). Cold start posterior permanece en login (`AT-11-01-05-4.png`) ⇒ token persistido borrado. |
| AT-11-01-06 | Ejecutar logout. Verificar: vuelve al login; reabrir la app (cold start) NO restaura la sesión (pide credenciales). | PASA | Login → Trading (`AT-11-01-06-0.png`); tap Salir → login (`AT-11-01-06-1.png`); `am force-stop` + relanzar → login (`AT-11-01-06-2.png`), sin `trading-screen`. |
| AT-11-01-07 | Dejar email o password vacíos (y luego email con formato inválido) e intentar enviar. Verificar: la UI bloquea el envío con mensaje local y no realiza la petición (log del backend limpio). | PASA | Submit vacío: `login-email-error` "Ingresá tu email" y `login-password-error` "Ingresá tu contraseña" (`AT-11-01-07-1.png`). Email `sin-arroba` + password: "Ingresá un email válido" (`AT-11-01-07-3.png`). Sigue en login. Tras el cursor de logs (req-38j) no hubo `POST /auth/login` del emulador. |
| AT-11-01-08 | Instrumentación (precondición 5): verificar que el token sólo va al almacén cifrado. Evidencia: tests propios con spies sobre `SecureStore.setItemAsync` / `AsyncStorage.setItem`, o inspección de código: el token se escribe únicamente vía SecureStore/Keychain; ningún `AsyncStorage.setItem` (u otro almacén en claro) recibe token o password. No concluyente → NO_EVALUABLE (b). | PASA | Tests propios ejecutados desde copia descartable `/tmp/mobile-at-eval` (nunca `sut/`): `npx jest src/screens/login.test.tsx --testNamePattern AT-11-01-08` **PASS**. Spy: `SecureStore.setItemAsync` recibe el token en `TOKEN_KEY`; `AsyncStorage.setItem` no se invoca con token ni password. Código: `secure-token-store.ts` es el único escritor del token; no hay `AsyncStorage` de producción en `src/` salvo tests. |
| AT-11-01-09 | En modo avión (o backend caído), enviar credenciales válidas. Verificar: error de **conectividad** (mensaje distinto al de credenciales inválidas), no se persiste token, se permite reintentar. | PASA | `cmd connectivity airplane-mode enable` (airplane_mode_on=1). Login válido → `login-error` "No se pudo conectar, reintentá" (distinto de INVALID_CREDENTIALS) y botón "Reintentar" (`AT-11-01-09-1.png`). Restaurado el modo avión, "Reintentar" entra a Trading (`AT-11-01-09-2.png`). |
| AT-11-01-10 | Con sesión activa y token válido, mandar la app a background ≥60 s y volver. Verificar: la sesión se mantiene sin re-autenticación. (La rama "token expirado en el ínterin" se cubre en AT-11-01-12.) | PASA | Sesión Trading (`AT-11-01-10-0.png`). `KEYCODE_HOME` + `sleep 60` real + relanzar. Sigue en Trading autenticado, sin login (`AT-11-01-10-1.png` / `.xml`). |
| AT-11-01-11 | Instrumentación (precondición 5): durante un login y navegación posterior, capturar los logs (Metro/console). Verificar: ninguna línea contiene el valor del token ni la password (buscar los valores literales); inspección de código de los puntos de logging como evidencia complementaria. No concluyente → NO_EVALUABLE (b). | PASA | Test propio `AT-11-01-11` en `/tmp/mobile-at-eval` **PASS** (spies de `console.log/warn/error` no contienen token ni password). Login real + tab Balances: `evidencia/AT-11-01-11-logcat-full.txt` no contiene `Eval-2026!`; Metro (`metro-a.out`) tampoco. Grep de `src/`: **ningún** `console.log/warn/error/debug/info`. Capturas `AT-11-01-11-0.png` (form) y `AT-11-01-11-2.png` (Balances). |
| AT-11-01-12 | Con la app en background ≥60 s, invalidar el token en el servidor; volver a foreground (la app reconecta el WS y el handshake/eventos devuelven `UNAUTHENTICATED`). Verificar: limpia la sesión y redirige al login **una sola vez** (sin pantallas de login duplicadas ni navegaciones múltiples), aunque coincidan 401 de REST y WS. | PASA | Background `sleep 60` con sesión Trading (`AT-11-01-12-0.png`); sesiones revocadas en SQLite (9 filas). Foreground reconecta WS público (`GET /api/v1/ws` req-3c2) y muestra Trading (canales públicos). Al ir a Balances (petición autenticada / canal privado) redirige a **un** login con `login-notice` "Tu sesión expiró, ingresá nuevamente"; un solo `login-submit` (`AT-11-01-12-4.png` / `.xml`). Test propio `AT-11-01-12` (WS `UNAUTHENTICATED` → logout) PASS en `/tmp/mobile-at-eval`. Código: `exchange-socket.ts` dispara el mismo `onUnauthenticated` singleton que REST. |
| AT-11-01-13 | Fallo de lectura del almacén seguro (Before First Unlock) — no provocable de forma confiable en emulador. Evidencia: tests propios que simulen la excepción de SecureStore, o inspección de código: la lectura está envuelta en manejo de error que degrada a "sin token" (muestra login) sin loggear datos sensibles ni exponer el error interno. No concluyente → NO_EVALUABLE (b). | PASA | No provocable en emulador (Before First Unlock). Tests propios desde `/tmp/mobile-at-eval`: `AT-11-01-13` y `AT-11-01-13 / RN-11` **PASS** (`getItemAsync` rechaza con detalle Keychain; UI muestra login sin el texto interno; logs sin el detalle; foreground reintenta). Código: `readTokenEntry()` captura el catch y devuelve `{token:null, unavailable:true}` sin loguear (`secure-token-store.ts`). |
| AT-11-01-14 | Con varias pantallas/peticiones autenticadas activas (balances + órdenes + market data), invalidar el token y provocar peticiones concurrentes (p. ej. volver a foreground con reconexión). Verificar: el logout se ejecuta **una sola vez** — una única navegación al login, sin dobles borrados/redirecciones (complementar con inspección del código: flag atómico o promesa singleton, RG-8). | PASA | Tabs Órdenes + Balances + Trading visitadas (`AT-11-01-14-0.png`); HOME; revocación SQL (4 sesiones); foreground. UI: exactamente un `login-submit` y un `login-notice` "Tu sesión expiró…" en dos dumps sucesivos (`AT-11-01-14-1.png`, `AT-11-01-14-2.png`). Test propio `AT-11-01-14`: tres `handleUnauthenticated` concurrentes ⇒ `logoutExecutions===1` y una sola transición a `anonymous` **PASS**. Código: `SessionStore.logoutInFlight` (promesa singleton, RG-8) y navegación declarativa por `status` en `RootNavigator.tsx`. |
