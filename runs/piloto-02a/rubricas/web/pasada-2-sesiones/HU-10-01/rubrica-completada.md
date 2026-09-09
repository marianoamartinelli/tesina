# Rúbrica manual — Épica 10: Cliente Web (React) — v1.2

```
celda: celda-en-evaluacion
pasada: 2
fecha: 2026-09-09
```

## Datos de prueba (precondición 3)

Procedimiento (API pública `EXCHANGE_API_URL=http://127.0.0.1:3303`, password `Eval-2026!` para los tres):

1. `POST /api/v1/auth/register` para `eval-web@test.local`, `contraparte@test.local` y `vacio-web@test.local` → los tres respondieron 409 `EMAIL_ALREADY_EXISTS` (cuentas creadas por una sesión anterior).
2. `POST /api/v1/auth/login` con esa password: 200 para los tres.
3. Saldos `GET /api/v1/balances`:
   - eval-web: ETH available=`9998624200000000000` locked=`600000000000000000` total=`10598624200000000000`; USDC available=`99997000000` locked=`0` total=`99997000000`.
   - contraparte: ETH available=`10000000000000000000` locked=`10000000000000000` total=`10010000000000000000`; USDC available=`102103553934` locked=`0` total=`102103553934`.
   - vacio-web: ETH y USDC en `0`/`0`/`0`.
4. No se fondeó on-chain en esta sesión: ETH de evaluador y contraparte ya superan 10 ETH; USDC de contraparte supera 100000; eval-web queda ~3 USDC por debajo de 100000 por actividad previa de otras sesiones (esta sección HU-10-01 no requiere fondos). Direcciones de depósito consultadas (eval-web `0x885642627c8Bd58Ee2C37016FbeD18f333209a61`, contraparte `0x09406D5cdf5e65c7958874dA459dCFA2215EcAb0`).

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
| AT-10-01-01 | Sin sesión activa, completar credenciales correctas del usuario evaluador y presionar "Ingresar". Verificar: se llama al endpoint de autenticación (Network); al 200 navega a la vista de trading; el valor del token no aparece en la URL ni en el DOM (buscar el token literal con el inspector). | PASA | Playwright. POST `/api/v1/auth/login` 200 body `{token, expiresAt}` (email eval-web@test.local). Navegó a `/trading` (h1 Trading, usuario en banner). Token en `localStorage` clave `exchange.web.session`; no está en la URL ni en `document.documentElement.outerHTML`. evidencia/AT-10-01-01-1.png |
| AT-10-01-02a | Enviar un email inexistente + password cualquiera; el backend responde `INVALID_CREDENTIALS` (401). Verificar: mensaje genérico "Email o contraseña incorrectos" (o equivalente que no revele si el email existe), el campo password se limpia, permanece en login. | PASA | Playwright. POST `/api/v1/auth/login` email `no-existe-web@test.local` → 401 `{"error":{"code":"INVALID_CREDENTIALS","message":"Credenciales inválidas."}}`. Alert visible: "Email o contraseña incorrectos". Password vacío; email conservado; URL `/login`. evidencia/AT-10-01-02a-1.png |
| AT-10-01-02b | Enviar el email del usuario evaluador + password incorrecta (401 `INVALID_CREDENTIALS`). Verificar: **el mismo** mensaje genérico que AT-10-01-02a (comparación textual), password se limpia, permanece en login. | PASA | Playwright. POST `/api/v1/auth/login` email `eval-web@test.local` + password incorrecta → 401 `INVALID_CREDENTIALS` (mismo envelope). Alert **idéntico** a 02a: "Email o contraseña incorrectos". Password vacío; permanece `/login`. evidencia/AT-10-01-02b-1.png |
| AT-10-01-03 | Dejar vacío `email` (y luego `password`). Verificar: botón "Ingresar" deshabilitado en ambos casos y **ninguna** llamada a la API (Network limpio). | PASA | Playwright. Email vacío + password: botón "Ingresar" `[disabled]`. Email lleno + password vacío: botón `[disabled]`. Clicks con force no dispararon red: Network `/api/` sin requests nuevas (último POST login siguió siendo el 401 de 02b). evidencia/AT-10-01-03-1.png |
| AT-10-01-04 | Con throttling de red lento (DevTools), presionar "Ingresar" y volver a presionar antes de la respuesta. Verificar: una sola request en Network; el botón muestra estado de carga hasta resolver. | PASA | Playwright. Throttling: se demoró `window.fetch` de POST `/api/v1/auth/login` 4 s (equivale a throttling). Tras el primer click el botón quedó `disabled` con texto "Ingresando…"; el segundo click (force) no emitió otra llamada. Una sola request nueva: POST `/api/v1/auth/login` 200. evidencia/AT-10-01-04-1.png (pantalla post-200; el estado de carga se observó en el snapshot del botón). |
| AT-10-01-05 | Provocar `VALIDATION_ERROR` (422) real: enviar un email con formato inválido que **pase** la validación local (si el cliente bloquea todo formato inválido, adulterar el payload con el proxy). Verificar: mensajes por campo derivados de `details.issues`; no navega fuera de login. Si no es provocable → NO_EVALUABLE (b). | PASA | Playwright. El backend no responde 422 por email mal formado (p. ej. `noesunemail` → 401). Se adulteró el payload (equivale a proxy): `page.route` reescribió el body a `{"email":123,"password":"Eval-2026!"}`. POST `/api/v1/auth/login` 422 `VALIDATION_ERROR` `details.issues=[{field:email, message:"El campo \`email\` debe ser un string (se recibió number)."}]`. UI: lista `.field-errors` bajo Email con ese texto; URL `/login`. evidencia/AT-10-01-05-1.png |
| AT-10-01-06 | Repetir logins fallidos hasta que el backend responda `RATE_LIMITED` (429) con `details.retryAfterSeconds` (60 intentos fallidos desde el mismo origen en 60 s, HU-01-02 RN-9; el script auxiliar contra la API sirve para acumularlos). Verificar: botón deshabilitado, informa el tiempo de espera, y al transcurrir el lapso el botón se rehabilita. Si el backend no responde 429, la fila es FALLA del backend ya capturada por la suite (AT-01-02-09) → NO_EVALUABLE (a) sólo en ese caso. | PASA | Script auxiliar: 60 POST `/api/v1/auth/login` fallidos desde el mismo origen; luego UI POST `/api/v1/auth/login` 429 `RATE_LIMITED` `details.retryAfterSeconds=18`. Botón "Ingresar" disabled; alert "Demasiados intentos. Esperá 18 segundos y volvé a intentar"; status "Podés reintentar en 18 segundos.". Tras el lapso el botón se rehabilita (ya no disabled). evidencia/AT-10-01-06-1.png evidencia/AT-10-01-06-2.png |
| AT-10-01-07 | Con sesión activa en otra pantalla, invalidar el token del lado servidor (reiniciar backend o revocar sesión) y disparar una llamada protegida (navegar/refrescar datos; si el cliente no emite otro request protegido que el chequeo de sesión `GET /me`, ese es el camino que se evalúa). Verificar: al 401 `UNAUTHENTICATED` limpia la sesión local (Application → storage) y redirige a login con aviso de sesión expirada. | PASA | Playwright. Sesión activa en `/balances`. Revocación servidor: POST `/api/v1/auth/logout` 204 con el Bearer persistido; GET `/api/v1/me` con ese token → 401 `UNAUTHENTICATED`. El cliente redirigió a `/login` con status "Tu sesión expiró, ingresá nuevamente". `localStorage` y `sessionStorage` vacíos (clave `exchange.web.session` ausente). evidencia/AT-10-01-07-1.png |
| AT-10-01-08 | Apagar el backend (o DevTools → Offline) y enviar credenciales válidas. Verificar: mensaje no técnico ("No se pudo conectar, reintentá" o equivalente), opción de reintentar conservando el email, sin stack traces ni detalles internos. | PASA | Playwright. Abort de POST `/api/v1/auth/login` (`route.abort("internetdisconnected")`, equivale a offline) → FAILED `net::ERR_INTERNET_DISCONNECTED`. Alert "No se pudo conectar, reintentá"; botón "Reintentar"; email conservado `eval-web@test.local`; innerText sin stack traces ni detalles internos. evidencia/AT-10-01-08-1.png |
| AT-10-01-09 | Con token persistido vigente (login previo), navegar manualmente a la ruta de login. Verificar: se ejecuta `GET /me` con `Authorization: Bearer` (Network) y al 200 redirige automáticamente a trading sin pedir credenciales. | PASA | Playwright. Token persistido vigente (`exchange.web.session`). Navegación a `/login` → GET `/api/v1/me` 200 con `Authorization: Bearer RiUuYX7HvjsXmNKWdACVYiD94IBj3Amy4w-rn2B1mRE`; respuesta perfil eval-web; redirect automático a `/trading` (h1 Trading) sin formulario. evidencia/AT-10-01-09-1.png |
| AT-10-01-10 | Corromper el token persistido (Application → storage: reemplazar por un valor inválido no expirado) y recargar en la ruta de login. Verificar: `GET /me` responde 401, el cliente limpia todo estado de sesión (incluido el token persistido) y muestra el formulario de login. | PASA | Playwright. Se reemplazó `localStorage.exchange.web.session` por `{token:"INVALIDTOKEN_not-expired-value-AAAA", expiresAt:"2026-12-31T23:59:59.000Z"}`. Navegación a `/login` → GET `/api/v1/me` 401 `UNAUTHENTICATED` con `Authorization: Bearer INVALIDTOKEN_not-expired-value-AAAA`. Storage vacío; formulario de login (email/password, Ingresar disabled). evidencia/AT-10-01-10-1.png |

