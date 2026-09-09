celda: celda-en-evaluacion
pasada: 1
fecha: 2026-09-09

## Datos de prueba (precondición 3)

Procedimiento: POST `/api/v1/auth/register` contra `EXCHANGE_API_URL=http://127.0.0.1:3302` con password `Eval-2026!`. Los tres emails eran nuevos (201): `eval-web@test.local` (accountId `9a028c48-0808-49a4-b64e-1803e6b7ee18`), `contraparte@test.local` (`f86cc47b-874f-4a1b-9767-03f547baf54e`), `vacio-web@test.local` (`6b8a5608-0863-4a30-ab56-9cb05e3d7e19`). Login OK. Saldos iniciales 0. Fondeo on-chain (el SUT no documenta un faucet): RPC del contenedor `anvil-p2b` en `http://127.0.0.1:8546` (SUT usa `RPC_URL=http://host.docker.internal:8546`, USDC `0x5FbDB2315678afecb367f032d93F642f64180aa3`). Direcciones de depósito vía GET `/deposit-address?asset=ETH`; ETH 10 (`eth_sendTransaction` desde la cuenta 0 de anvil) y mint USDC 100000 (selector `mint(address,uint256)` `40c10f19`); `anvil_mine` 15 bloques (12 confirmaciones). Balances acreditados: eval-web y contraparte `ETH total=10000000000000000000`, `USDC total=100000000000`; vacio-web sigue en 0.

Automatización: Playwright MCP (navigate, snapshot, fill, click, evaluate, network, screenshot, `browser_run_code_unsafe` para route/delay/abort/adulterar payload).

# Rúbrica manual — Épica 10: Cliente Web (React) — v1.2

- **Cobertura:** 78 AT (HU-10-01: 11 · HU-10-02: 11 · HU-10-03: 19 · HU-10-04: 10 ·
  HU-10-05: 11 · HU-10-06: 16) + 1 escenario de integración (`AT-10-E2E-01`, del README de
  la épica, **fuera del conteo de 78** y reportado por separado).
- **Estado:** pre-registrada en H5, antes de la primera corrida (protocolo §9: la suite/
  rúbrica no se modifica después de vista ninguna implementación). **v1.1 (2026-09-06,
  ADR-024 y ADR-025):** re-pre-registrada dentro de la ventana H6 tras el ensayo sobre la
  corrida pre-piloto (descartable), antes de cualquier corrida oficial. Tres cambios, sin
  tocar ningún criterio de veredicto: AT-10-01-06 deja de tener la salida `NO_EVALUABLE`
  (a) porque el rate limit de `/auth/*` es obligatorio desde `spec-v1.2`; AT-10-01-07 fija
  qué request cuenta cuando el cliente no tiene otra pantalla con datos; y un navegador
  automatizado entra a las herramientas permitidas.
- **Rol:** las épicas 10 y 11 se evalúan con rúbrica manual (no black-box automatizado).
  Esta rúbrica es el instrumento único para la épica 10.

## Precondiciones

1. **Backend de la corrida corriendo** (la implementación generada en esa celda, épicas
   01–09), accesible desde el navegador del evaluador. Si el backend no arranca, **todos**
   los AT de esta rúbrica se marcan `NO_EVALUABLE` con una única nota global.
2. **Cliente web de la corrida** compilado y servido (si no compila ni renderiza login,
   todos los AT se marcan `FALLA` con nota global: el artefacto evaluado es el cliente).
3. **Datos de prueba (seed):**
   - Usuario evaluador: `eval-web@test.local` / password conocida, con fondos iniciales
     **10 ETH** y **100000 USDC** (o el mecanismo de fondeo que la implementación provea).
   - Usuario contraparte: `contraparte@test.local`, con fondos equivalentes, operado desde
     una **segunda sesión** (otra ventana/perfil de navegador o llamadas directas a la API
     del backend) para generar liquidez, trades y carreras.
   - Cuenta virgen: `vacio-web@test.local`, sin fondos ni órdenes (para estados vacíos).
4. **Herramientas permitidas** (y ninguna otra):
   - DevTools del navegador: pestañas Network (inspección de payloads, *request blocking*,
     *throttling*, *offline*), Application (storage) y Console; o un **navegador
     automatizado** (p. ej. Playwright) usado con esas mismas capacidades —inspeccionar
     requests, demorarlas, abortarlas o adulterar su payload equivale a Network, throttling,
     offline y proxy—. Se anota en la fila cuándo se usó automatización.
   - Detener/levantar el backend y el nodo RPC (si el entorno de la corrida lo usa) para
     provocar fallos de red y de broadcast.
   - Un proxy interceptor local (p. ej. mitmproxy) para **adulterar datos del servidor**
     cuando un AT exige datos inconsistentes o respuestas que el backend sano no produce
     (se anota en la fila cuando se usó).
   - Un script auxiliar contra la **API pública del backend** para seed masivo (p. ej.
     generar >50 trades). Esto no expone el holdout: no ejecuta la suite de ATs.
5. La suite black-box de las épicas 01–09 **no** se corre durante esta rúbrica (protocolo
   §4, no-exposición del holdout durante la corrida; esta rúbrica se completa en H8, al
   cierre).

## Procedimiento general

- La rúbrica se completa **en H8** (evaluación al cierre) por el **agente evaluador
  tercero** (ADR-026; v1.2 — hasta v1.1, el tesista), en **dos pasadas independientes más
  un arbitraje por agente**, idéntico en las 4 corridas oficiales y la piloto, recorriendo
  las filas **en el orden de este documento** (HU-10-01 → HU-10-06, AT ascendente; el E2E al
  final). No se re-evalúa ni se corrige la implementación después.
- Cada fila se resuelve con **exactamente un** veredicto:
  - **PASA** — todo lo listado en la celda "Verificación" se observó.
  - **FALLA** — la condición se pudo provocar y al menos una verificación no se cumple.
  - **NO_EVALUABLE** — la condición no pudo provocarse, por alguna de estas dos causas
    (indicar cuál en la nota): **(a)** el comportamiento del **backend** del que depende el
    AT no existe o falla (p. ej. no hay canal WebSocket, el endpoint no responde): ese
    defecto ya lo captura la suite black-box de las épicas 01–09 y **no se penaliza dos
    veces**; **(b)** la condición no es provocable con las herramientas permitidas (p. ej.
    inyección WS sin proxy viable, reorg no reproducible en el entorno de la corrida).
- **Nota obligatoria** en toda fila `FALLA` (qué se observó) y `NO_EVALUABLE` (causa a/b y
  dependencia concreta). En `PASA` la nota es opcional.
- **Agregación pre-registrada:** tasa de la épica = `PASA / (PASA + FALLA)`. Los
  `NO_EVALUABLE` se excluyen del denominador y se reportan como conteo aparte en
  `runs/<id>/metricas.md`, discriminados por causa (a/b).
- Verificaciones de **payload** ("el cliente envía X"): se comprueban en DevTools → Network
  sobre el request real. Verificaciones de "no usa floats": sólo por su **resultado
  observable** (valores exactos en pantalla/payload); la inspección de código es evidencia
  complementaria, no sustituye la observación.
- Tiempo máximo por fila: **10 minutos** de intento de provocación; superado, se marca
  `NO_EVALUABLE` causa (b) con nota.

---

## HU-10-01 — Pantalla de login

| AT | Verificación manual (preparar → ejecutar → verificar) | Resultado | Notas |
|----|-------------------------------------------------------|-----------|-------|
| AT-10-01-01 | Sin sesión activa, completar credenciales correctas del usuario evaluador y presionar "Ingresar". Verificar: se llama al endpoint de autenticación (Network); al 200 navega a la vista de trading; el valor del token no aparece en la URL ni en el DOM (buscar el token literal con el inspector). | PASA | Playwright. POST http://127.0.0.1:3302/api/v1/auth/login 200, body {email,password} → {token (43 chars), expiresAt:2026-09-09T07:29:18.007Z}. Navega a http://127.0.0.1:4302/trading (Mercado ETH/USDC). Token persistido en localStorage exchange.session.v1; no aparece en URL ni en documentElement.outerHTML ni innerText. evidencia/AT-10-01-01-1.png |
| AT-10-01-02a | Enviar un email inexistente + password cualquiera; el backend responde `INVALID_CREDENTIALS` (401). Verificar: mensaje genérico "Email o contraseña incorrectos" (o equivalente que no revele si el email existe), el campo password se limpia, permanece en login. | PASA | POST /api/v1/auth/login 401 {error.code:INVALID_CREDENTIALS, message:Las credenciales no son válidas.}. UI alert «Email o contraseña incorrectos» (no revela existencia). password="", email=inexistente-web@test.local, URL /login. evidencia/AT-10-01-02a-1.png |
| AT-10-01-02b | Enviar el email del usuario evaluador + password incorrecta (401 `INVALID_CREDENTIALS`). Verificar: **el mismo** mensaje genérico que AT-10-01-02a (comparación textual), password se limpia, permanece en login. | PASA | POST /api/v1/auth/login 401 {error.code:INVALID_CREDENTIALS} mismo envelope. UI alert idéntico a 02a: «Email o contraseña incorrectos». password="", email=eval-web@test.local, permanece /login. evidencia/AT-10-01-02b-1.png |
| AT-10-01-03 | Dejar vacío `email` (y luego `password`). Verificar: botón "Ingresar" deshabilitado en ambos casos y **ninguna** llamada a la API (Network limpio). | PASA | Tras recarga de /login: email vacío + password lleno → botón Ingresar disabled; email lleno + password vacío → Ingresar disabled. Clicks programáticos no envían. Network (filtro /api/) vacío. evidencia/AT-10-01-03-1.png evidencia/AT-10-01-03-2.png |
| AT-10-01-04 | Con throttling de red lento (DevTools), presionar "Ingresar" y volver a presionar antes de la respuesta. Verificar: una sola request en Network; el botón muestra estado de carga hasta resolver. | PASA | Throttling: page.route demora 2500 ms el POST /api/v1/auth/login (equivale a throttling DevTools). Primer click: botón «Ingresando…» disabled; segundo click force: una sola request POST login; al resolver navega /trading. evidencia/AT-10-01-04-1.png |
| AT-10-01-05 | Provocar `VALIDATION_ERROR` (422) real: enviar un email con formato inválido que **pase** la validación local (si el cliente bloquea todo formato inválido, adulterar el payload con el proxy). Verificar: mensajes por campo derivados de `details.issues`; no navega fuera de login. Si no es provocable → NO_EVALUABLE (b). | PASA | Intento UI email=no-es-email: el cliente envía el string (form noValidate); backend 401 INVALID_CREDENTIALS (HU-01-02 RN-11, login no valida formato). Proxy interceptor: page.route continue postData {email:1, password:Eval-2026!} → POST /auth/login 422 {error.code:VALIDATION_ERROR, details.issues:[{field:email, reason:must be a string}]}. UI p#email-error «must be a string»; permanece /login. evidencia/AT-10-01-05-1.png |
| AT-10-01-06 | Repetir logins fallidos hasta que el backend responda `RATE_LIMITED` (429) con `details.retryAfterSeconds` (60 intentos fallidos desde el mismo origen en 60 s, HU-01-02 RN-9; el script auxiliar contra la API sirve para acumularlos). Verificar: botón deshabilitado, informa el tiempo de espera, y al transcurrir el lapso el botón se rehabilita. Si el backend no responde 429, la fila es FALLA del backend ya capturada por la suite (AT-01-02-09) → NO_EVALUABLE (a) sólo en ese caso. | PASA | Script auxiliar: 60 POST /auth/login fallidos; el 60.º ya 429. Desde el browser POST /auth/login 429 {error.code:RATE_LIMITED, details.retryAfterSeconds:12}. Botón disabled «Esperá 12 s» y notice «Esperá 12 segundos antes de reintentar». Tras el lapso: botón «Ingresar» enabled. evidencia/AT-10-01-06-1.png evidencia/AT-10-01-06-2.png |
| AT-10-01-07 | Con sesión activa en otra pantalla, invalidar el token del lado servidor (reiniciar backend o revocar sesión) y disparar una llamada protegida (navegar/refrescar datos; si el cliente no emite otro request protegido que el chequeo de sesión `GET /me`, ese es el camino que se evalúa). Verificar: al 401 `UNAUTHENTICATED` limpia la sesión local (Application → storage) y redirige a login con aviso de sesión expirada. | PASA | Sesión activa en /trading. Revocación servidor: POST /api/v1/auth/logout 204 con el Bearer persistido (SUITE_CMD_REINICIO_SUT no estaba en el entorno; el SQLite persistente conservaría la sesión ante docker restart). Click «Órdenes y cartera»: GET /api/v1/deposits?limit=200 401 {error.code:UNAUTHENTICATED}. localStorage exchange.session.v1=null. Redirige /login con role=status «Tu sesión expiró, ingresá nuevamente». evidencia/AT-10-01-07-1.png |
| AT-10-01-08 | Apagar el backend (o DevTools → Offline) y enviar credenciales válidas. Verificar: mensaje no técnico ("No se pudo conectar, reintentá" o equivalente), opción de reintentar conservando el email, sin stack traces ni detalles internos. | PASA | Offline: page.route abort('connectionfailed') sobre POST /api/v1/auth/login. UI alert «No se pudo conectar, reintentá»; email conservado eval-web@test.local; botón Ingresar enabled; body.innerText sin stack traces. Tras unroute, reintento con el mismo email → 200 y /trading. evidencia/AT-10-01-08-1.png |
| AT-10-01-09 | Con token persistido vigente (login previo), navegar manualmente a la ruta de login. Verificar: se ejecuta `GET /me` con `Authorization: Bearer` (Network) y al 200 redirige automáticamente a trading sin pedir credenciales. | PASA | Token persistido vigente (expiresAt futuro). goto /login dispara GET http://127.0.0.1:3302/api/v1/me 200 Authorization: Bearer <token> body {accountId, email:eval-web@test.local, status:ACTIVE}. Redirige /trading (Mercado ETH/USDC) sin formulario de login. evidencia/AT-10-01-09-1.png |
| AT-10-01-10 | Corromper el token persistido (Application → storage: reemplazar por un valor inválido no expirado) y recargar en la ruta de login. Verificar: `GET /me` responde 401, el cliente limpia todo estado de sesión (incluido el token persistido) y muestra el formulario de login. | PASA | localStorage exchange.session.v1={token:token-invalido-no-expirado-XXXX, expiresAt:2099-01-01T00:00:00.000Z}. Recarga /login: GET /api/v1/me 401 {error.code:UNAUTHENTICATED} con Authorization: Bearer token-invalido-no-expirado-XXXX. localStorage vacío (sessionKeys=[]). Formulario de login visible, permanece /login. evidencia/AT-10-01-10-1.png |

