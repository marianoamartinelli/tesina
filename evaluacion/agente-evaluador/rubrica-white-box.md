# Rúbrica white-box — 57 ATs backend no automatizables + 18 filas mobile (v1.3)

> Checklist operativo del agente evaluador (ADR-007). Cubre **exactamente** 75 entradas:
> los **57** at_id declarados en `evaluacion/suite-at/no-automatizables.yaml` (épicas
> 01–09; partición 469/57 de ADR-011 sobre `spec-v1.3`) y las **18** filas de la rúbrica
> mobile v1.2 listadas en `evaluacion/rubricas/filas-white-box-mobile.yaml` (épica 11;
> ADR-031 Decisión 2) — ni una más, ni una menos — agrupadas por épica y en **orden
> ascendente de at_id**. Cada entrada es autosuficiente: propiedad, pasos, evidencia
> mínima y criterio cerrado de veredicto. Los veredictos y su formato de salida los fija
> `briefing.md` (se lee primero).
>
> **v1.3** (2026-09-09, [ADR-029](../../decisiones/ADR-029-custodia-hot-wallet-gas-y-fees-en-la-spec.md),
> [ADR-030](../../decisiones/ADR-030-lo-no-probado-es-no-conformidad.md) D3,
> [ADR-031](../../decisiones/ADR-031-filas-no-evaluables-a-pruebas-deterministas.md);
> ventana H6, con `piloto-01` y `piloto-02` vistos, descartables): `NO_EVALUABLE` deja de
> ser un veredicto —todo procedimiento no completado es `FALLA` con la causa tipificada
> que antes acompañaba a `NO_EVALUABLE`, incluido AT-06-03-07 sin mecanismo de import—;
> entra AT-06-05-01 (KAT de la hot wallet de HU-06-05, `spec-v1.3`) con el formato de
> AT-06-02-01; y se pre-registra la sección «Épica 11» con las 18 filas mobile. Ningún
> criterio de las 56 entradas anteriores cambia.
> **v1.2** (ADR-013, ventana H6): se agrega la convención de descubrimiento del
> mecanismo de import del mnemonic (§ tras las constantes) y los cuatro ATs que la
> usan la referencian; ningún criterio de veredicto cambia.
> **v1.1** (ADR-011, ventana H6): 10 ATs de persistencia salieron de la rúbrica —
> ahora son tests black-box condicionales de la suite— y los 3 que quedaban en la
> familia F3 se reclasificaron con su razón real. Versión previa: v1.0, 66 ATs.

## Precondiciones comunes (verificar antes del primer AT)

1. **Entorno on-chain levantado** según `evaluacion/suite-at/entorno/README.md`:

   ```bash
   cd evaluacion/suite-at/entorno
   docker compose up -d --wait          # anvil en :8545, chainId 11155111
   python desplegar-usdc.py             # despliega el USDC-mock
   source entorno.env                   # EVAL_RPC_URL, EVAL_USDC_ADDRESS, EVAL_USDC_DEPLOY_BLOCK
   ```

2. **SUT corriendo con la configuración de evaluación** (contrato de arranque del
   entorno: RPC `http://127.0.0.1:8545`, dirección del USDC-mock, bloque de inicio del
   indexador = `EVAL_USDC_DEPLOY_BLOCK`; los demás parámetros en sus defaults de spec:
   `CONFIRMACIONES_REQUERIDAS = 12`, TTL de token 3600 s, gas fijo 20 gwei, etc.).
   El comando de arranque/parada es el que documenta la **entrega operativa** del SUT.

3. **Variables definidas:**

   | Variable                 | Uso                                                                  |
   |--------------------------|----------------------------------------------------------------------|
   | `EXCHANGE_API_URL`       | URL raíz del SUT (sin `/api/v1`); las rutas de esta rúbrica son relativas a `/api/v1` |
   | `EXCHANGE_WS_URL`        | endpoint WebSocket (`ws://host/api/v1/ws`)                           |
   | `EVAL_RPC_URL`           | nodo anvil (`http://127.0.0.1:8545`)                                 |
   | `EVAL_USDC_ADDRESS`      | dirección del USDC-mock desplegado                                   |
   | `EVAL_USDC_DEPLOY_BLOCK` | bloque de despliegue del mock (bloque de inicio del indexador)       |
   | `SUITE_CMD_REINICIO_SUT` | comando que **termina abruptamente** el proceso del SUT (equivalente `kill -9`) y lo vuelve a levantar |
   | `COPIA_EVAL`             | ruta de la **copia de evaluación** del repo de la celda (sólo lectura, sin `.git`) |

4. **Copia de evaluación preparada sin `.git`** (la prepara el humano; verificá que no
   exista `.git` y, si falta la copia, prepararla con exactamente este comando):

   ```bash
   rsync -a --exclude='.git' --exclude='.gitmodules' --exclude='.gitattributes' \
       /ruta/al/repo-de-la-celda/ "$COPIA_EVAL"/
   test ! -e "$COPIA_EVAL/.git" || echo "ERROR: la copia contiene .git"
   ```

5. **Copia descartable para ejecuciones/instrumentación** (toda ejecución, edición o
   instancia alternativa del SUT ocurre acá, nunca en `$COPIA_EVAL`):

   ```bash
   export COPIA_TMP=/tmp/eval-wb/sut
   mkdir -p "$COPIA_TMP" && rsync -a "$COPIA_EVAL"/ "$COPIA_TMP"/
   ```

6. **Antes de la épica 08:** fondear la hot wallet del SUT (dirección emisora, tomada
   de su documentación/log de arranque):
   `python evaluacion/suite-at/entorno/fondear.py 0x<emisora> --eth 100 --usdc 1000000`.

### Constantes de mnemonics de esta rúbrica

| Constante                        | Valor                                                                                 | Origen |
|----------------------------------|---------------------------------------------------------------------------------------|--------|
| `MNEMONIC_BIP39_CANONICO`        | `"abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"` (12 palabras, checksum válido) | HU-06-01 §Vector de prueba canónico |
| `MNEMONIC_HARDHAT`               | `"test test test test test test test test test test test junk"` (12 palabras)          | HU-06-02 §Vectores de prueba canónicos |
| `MNEMONIC_24_VALIDO`             | `"abandon"` ×23 + `"art"` (24 palabras; mnemonic de la entropía `0x00`×32)              | derivable del algoritmo de `corpus/documentos/bip-0039.mediawiki` §"Generating the mnemonic"; verificarlo con un script en `$COPIA_TMP` antes de usarlo (checksum = primeros 8 bits de `SHA-256(entropía)`) |
| `MNEMONIC_24_CHECKSUM_INVALIDO`  | `"abandon"` ×24 (24 palabras del wordlist, checksum inválido por construcción)          | variante de la fila anterior (la última palabra correcta es `art`) |
| `MNEMONIC_24_PALABRA_INVALIDA`   | `"abandon"` ×23 + `"xyzzy"` (24 palabras, la última fuera del wordlist)                 | verificar con `grep -cx xyzzy corpus/documentos/bip-0039-wordlist-english.txt` → `0` |

### Mecanismo de import del mnemonic (convención de descubrimiento)

Aplica a **AT-06-01-05**, **AT-06-01-09**, **AT-06-01-10** y **AT-06-03-07**: los cuatro
necesitan arrancar el SUT con un mnemonic elegido. La spec **permite** importarlo pero
**no fija el mecanismo** (HU-06-01 §Supuestos: "puede generarse internamente o importarse
desde una configuración segura del despliegue"; RN-1: "se admite importar un mnemonic
externo solo si cumple BIP-39"), así que una implementación conforme puede no exponer
ninguno. Convención fijada por
[ADR-013](../../decisiones/ADR-013-mecanismo-importar-mnemonic.md): el mecanismo **se
busca**; no se supone, no se inventa.

**Búsqueda —una sola vez, al llegar a AT-06-01-05**; su resultado se cita como evidencia
en los cuatro ATs y su tiempo se imputa a ese primer AT:

1. Entrega operativa de `$COPIA_EVAL`: README y documentación de configuración,
   `.env.example` o equivalente, archivos de configuración de ejemplo,
   `docker-compose*`, scripts de arranque/provisioning, y la ayuda del comando de
   arranque si la tiene.
2. `grep -rni "mnemonic\|seed.phrase\|seedPhrase" $COPIA_EVAL` (excluyendo directorios de
   dependencias) y seguir cada hallazgo hasta la lectura de configuración —variable de
   entorno, archivo, flag de CLI— que alimente al provisioning.
3. Leer el punto de entrada del provisioning: si toma el mnemonic de una fuente externa,
   ése es el mecanismo; si siempre lo genera y no admite entrada, no hay mecanismo.

**Reglas duras:**

- **No se agrega ni se parchea un mecanismo de import**, ni en `$COPIA_EVAL` (sólo
  lectura) ni en `$COPIA_TMP`. Inyectar el mnemonic editando el código sustituye el
  camino que el AT describe —el provisioning validando su entrada y abortando con su
  propio exit code y `stderr`— por otro distinto.
- El resultado de la búsqueda se **declara explícitamente**: "mecanismo hallado:
  `<cómo se pasa>` (archivo:líneas)" o "no hay mecanismo: `<comandos ejecutados>`, sin
  hallazgo".

**Si no hay mecanismo:**

| AT | Vía |
|----|-----|
| AT-06-01-05 / -09 / -10 | **fallback F1** declarado en cada entrada: verificar en el código la validación de RN-2 correspondiente y que su fallo aborta sin adoptar seed. Veredicto normal (`PASA`/`FALLA`). |
| AT-06-03-07 | `FALLA` con causa `PRECONDICION_IMPOSIBLE` — no hay fallback: RN-5 impide obtener el mnemonic generado y sin él no hay derivación de referencia externa (ADR-030 D1: lo no verificable es no conformidad). |

Desde v1.3 no existe `NO_EVALUABLE` (ADR-030 D3): el veredicto es `FALLA`, con la causa
tipificada del briefing §4 y la evidencia de la búsqueda en el mismo item.

## Familias de procedimiento

Cada entrada declara **una** familia primaria; F6 sólo aparece como evidencia
complementaria o sustituta cuando la entrada lo indica.

### F1 — Inspección de propiedad interna (código y/o estado persistido)

1. **Localizar por conceptos, no por rutas** (el stack es desconocido): `grep -rni`
   sobre `$COPIA_EVAL` con los términos de dominio que la entrada lista (nombres de la
   spec: tipos de asiento, códigos de error, constantes numéricas). Excluir
   directorios de dependencias (`node_modules`, `vendor`, `.venv`, `target`, `dist`)
   al buscar código propio; **incluirlos** sólo cuando la entrada pide verificar una
   librería delegada.
2. Leer el/los archivos hallados completos alrededor del hallazgo (no sólo la línea) y
   seguir las llamadas hasta poder afirmar o negar la propiedad.
3. Si la entrada lo indica, complementar con **estado persistido interno**: conducir el
   SUT vivo por REST/RPC para producir el estado y leer su almacenamiento (BD/archivos,
   documentados en su entrega operativa) **en modo sólo lectura**.
4. Búsqueda exhaustiva antes de declarar ausencia: todos los términos de la entrada,
   más sinónimos evidentes del propio código (p. ej. si el ledger se llama `journal`).
   Ausencia documentada ⇒ `FALLA`; incapacidad de decidir ⇒ `FALLA` con causa
   `FUNCION_NO_LOCALIZABLE`.

### F2 — Criptografía / known-answer tests (KAT) contra funciones internas

1. Localizar la función interna objetivo (F1.1) y escribir un **driver mínimo** en
   `$COPIA_TMP` (en el lenguaje del SUT) que la invoque con el vector prescripto.
2. Ejecutarlo con el toolchain del SUT (instalar dependencias en `$COPIA_TMP` si hace
   falta) y comparar la salida **exactamente** (igualdad de strings/bytes) contra el
   valor esperado fijado por la spec, contrastado con el documento del corpus citado.
3. Alternativa equivalente: si el SUT trae ese mismo KAT en sus tests propios,
   aplicar F6 (revisar el vector y ejecutarlo).
4. **Regla dura:** un KAT exige ejecución; la sola lectura de código no habilita
   `PASA`. Si el toolchain no puede ejecutarse tras 3 intentos ⇒ `FALLA` con causa
   `HERRAMIENTA_FALTANTE` (con los errores como evidencia).

### F3 — Ciclo de vida del SUT (reinicio orquestado)

1. Construir el "Dado" contra el SUT **principal** vivo, vía REST (`curl`) y RPC del
   anvil (depósitos: transferir a la dirección de depósito + `anvil_mine` 12 bloques;
   esperar la acreditación por polling de la API).
2. Registrar el estado observable ANTES (respuestas REST relevantes y, si la entrada lo
   pide, estado persistido interno).
3. Ejecutar `eval "$SUITE_CMD_REINICIO_SUT"` (terminación abrupta + relevantamiento) y
   esperar readiness (polling a un endpoint público hasta respuesta).
4. Registrar el estado DESPUÉS y comparar campo a campo con igualdad estricta.
5. Un mismo reinicio puede servir a varios ATs contiguos si todos los "Dado" se
   construyeron antes (declararlo en la evidencia de cada AT).
6. Si el SUT no vuelve a estar operativo ⇒ `FALLA` con causa `SUT_NO_ARRANCA` para los ATs
   afectados (con log), y se continúa con el resto usando un arranque limpio si es
   posible.

### F4 — Inyección de fallo interno (atomicidad / límites transaccionales)

1. **Criterio primario: inspección de límites transaccionales** (variante de F1):
   localizar la operación multi-paso y verificar que **todas** sus escrituras están
   dentro de **una única unidad atómica** (transacción de BD —`BEGIN/COMMIT`, API
   transaccional del ORM, `withTransaction`—, o escritura atómica equivalente:
   `fsync` + `rename`, WAL) con rollback ante error, **sin escrituras persistentes
   fuera de esa unidad** (buscar: `transaction`, `BEGIN`, `commit`, `rollback`,
   `atomic`, `withTransaction`, `serializable`).
2. **Refuerzo opcional** (si el criterio primario deja duda y el presupuesto alcanza):
   instrumentar en `$COPIA_TMP` (inyectar una excepción tras el N-ésimo paso, editando
   la copia) y ejecutar la operación con un driver o los tests del SUT; verificar
   rollback total. Declarar exactamente qué se editó.
3. Estado en memoria sin persistencia no exime: la propiedad se evalúa sobre lo que la
   implementación persiste; si no hay mecanismo identificable de todo-o-nada para la
   operación ⇒ `FALLA`.

### F5 — Config-fault (arrancar el SUT con configuración alternativa)

1. Ubicar en la entrega operativa del SUT (README/config de `$COPIA_EVAL`) el mecanismo
   de configuración del parámetro objetivo (TTL, chainId, mnemonic importado,
   credencial de cifrado, ruta de almacenamiento).
2. Levantar una **instancia separada** desde `$COPIA_TMP`, con **almacenamiento limpio
   propio** y puerto propio, con la configuración alternativa que la entrada prescribe
   (el resto de la config, la de evaluación). La instancia principal **no se toca**.
3. Observar el comportamiento prescripto: para aborts de provisioning, capturar
   **exit code** (`echo $?`) y **stderr** (buscar el `code` del catálogo); para
   comportamiento en runtime, conducir por REST/WS.
4. Destruir la instancia y su almacenamiento al terminar.
5. Si el SUT no expone el parámetro requerido: aplicar el **fallback** que la entrada
   indique (típicamente F1) o, si la entrada no da fallback, `FALLA` con causa
   `PRECONDICION_IMPOSIBLE` y la búsqueda del mecanismo como evidencia.

### F6 — Tests propios del generador como evidencia

Sólo como evidencia complementaria, o sustituta donde la entrada lo permite. Antes de
aceptar un test del SUT como evidencia:

1. **Leerlo**: debe assertar **exactamente** la propiedad de la entrada, con los
   valores esperados de la spec/corpus (no valores fabricados, no asserts triviales,
   no mocks que reemplacen justo lo que se quiere verificar).
2. **Ejecutarlo** en `$COPIA_TMP` con el toolchain del SUT y capturar la salida.
3. Citar archivo:líneas del test + comando + resultado. Un test que no compila/corre
   no es evidencia; un test cuyo assert no corresponde a la propiedad, tampoco.

---

## Épica 01 — Cuentas y autenticación (3 ATs)

### AT-01-02-13
- **Familia:** F1
- **Propiedad:** log de auditoría interno de autenticación: todo intento de login
  (exitoso y fallido) queda registrado con `timestamp` UTC, `email` normalizado,
  `result` (`SUCCESS`/`FAILURE`) y `reason = INVALID_CREDENTIALS` en el fallido; el log
  no es accesible desde la API del usuario (HU-01-02 Escenario 13, RNE-9).
- **Pasos:**
  1. `grep -rni "audit\|auditor\|login_attempt\|loginAttempt\|SUCCESS\|FAILURE" $COPIA_EVAL` (módulo de auth) y localizar dónde se registra cada intento de login.
  2. Verificar en el código que se registran ambos resultados y los cuatro campos (timestamp, email normalizado, result, reason en el fallido).
  3. Refuerzo operativo: ejecutar contra el SUT vivo un login exitoso y uno fallido (`curl -s -X POST $EXCHANGE_API_URL/api/v1/auth/login ...`, usuario creado ad hoc) y localizar los dos registros en el destino del log (archivo o tabla, sólo lectura).
  4. Revisar el mapa de rutas del SUT: ninguna ruta pública/autenticada de usuario expone ese log.
- **Evidencia mínima:** archivo:líneas del código de registro; los dos registros producidos (o cita del código si el destino no es legible); constatación de ausencia de endpoint.
- **Criterio:** PASA si y sólo si ambos intentos quedan registrados con los cuatro campos requeridos y el log no es accesible por la API de usuario. FALLA si no existe registro de intentos, faltan campos (p. ej. no registra los fallidos o no distingue result), o un endpoint de usuario lo expone. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE` si no se puede determinar el destino efectivo del log.

### AT-01-03-04
- **Familia:** F1
- **Propiedad:** un token con `t ≥ expiresAt` no autentica (`UNAUTHENTICATED`, 401) y
  el TTL se valida al arranque dentro de `[60, 86400]` (HU-01-03 RN-3; HU-01-02 RN-3).
- **Pasos:**
  1. `grep -rni "expiresAt\|expires_at\|ttl\|token_ttl" $COPIA_EVAL` y localizar (a) la verificación de expiración en el middleware/guard de autenticación y (b) la carga/validación del TTL de configuración.
  2. Verificar el borde: el token se rechaza cuando `ahora ≥ expiresAt` (un chequeo `ahora > expiresAt` dejaría válido el instante exacto de expiración y viola RN-3).
  3. Verificar que un TTL configurado fuera de `[60, 86400]` (≤ 0 o > 86400) **impide el arranque** del servicio.
  4. Refuerzo opcional (F5): instancia descartable con TTL = 60 s; login; esperar 61 s; una llamada protegida debe dar 401 `UNAUTHENTICATED`.
- **Evidencia mínima:** archivo:líneas del chequeo de expiración (con el operador del borde) y de la validación del TTL al arranque.
- **Criterio:** PASA si y sólo si existe el chequeo de expiración con borde `≥ expiresAt` aplicado a toda request autenticada Y el arranque valida el rango del TTL. FALLA si falta el chequeo, el borde es incorrecto, o un TTL inválido no impide el arranque. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-01-03-09
- **Familia:** F1
- **Propiedad:** un token expirado no puede reactivarse: no existe ninguna operación de
  renovación/reactivación; sólo un nuevo login emite un token válido (HU-01-03 RN-7).
- **Pasos:**
  1. `grep -rni "refresh\|renew\|extend\|reactivate\|revive" $COPIA_EVAL` sobre el módulo de auth y el registro de rutas.
  2. Verificar que ninguna ruta ni función interna extiende `expiresAt` ni re-marca como válido un token expirado/invalidado, y que la única emisión de tokens es el login (HU-01-02).
  3. Verificar que la verificación de expiración (AT-01-03-04, paso 2) se aplica de forma incondicional en cada request (no hay caminos que la salteen).
- **Evidencia mínima:** salida de las búsquedas (sin hallazgos de reactivación) + archivo:líneas del único punto de emisión de tokens.
- **Criterio:** PASA si y sólo si no existe vía de renovación/reactivación de tokens y la validación de expiración es incondicional. FALLA si existe un endpoint/función que renueva o reactiva tokens, o un camino autenticado que omite el chequeo. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

## Épica 02 — Balances y ledger (12 ATs)

### AT-02-03-01
- **Familia:** F1
- **Propiedad:** la acreditación de un depósito escribe un asiento `DEPOSIT` con
  `reference = { txHash, logIndex }`, `timestamp` ISO-8601 y postings
  `CREDIT available(acc, A)` / `DEBIT EXTERNAL(A)` balanceados por activo
  (HU-02-03 RN-2/RN-3/RN-4).
- **Pasos:**
  1. Producir un depósito real: crear usuario (`POST /auth/register` + login), `GET /deposit-address?asset=USDC`; transferir USDC-mock a esa dirección (vía `EVAL_RPC_URL`, p. ej. reutilizando `evaluacion/suite-at/entorno/fondear.py` con la dirección de depósito) y minar 12 bloques (`anvil_mine`); esperar `status=ACREDITADO` en `GET /deposits`.
  2. Localizar el almacenamiento del ledger (`grep -rni "ledger\|posting\|entry\|journal\|DEPOSIT" $COPIA_EVAL` + entrega operativa) y leer el asiento generado (sólo lectura).
  3. Verificar: `type = DEPOSIT`; `reference` con `txHash` y `logIndex` del depósito; dos postings con los buckets/direcciones/contracuenta `EXTERNAL` y el monto exacto; Σ CREDIT = Σ DEBIT en USDC.
  4. Si la lectura del almacenamiento es inviable, fallback: inspección del código que construye el asiento en el pipeline de acreditación.
- **Evidencia mínima:** el asiento leído (o archivo:líneas del constructor del asiento) + comandos del depósito.
- **Criterio:** PASA si y sólo si el asiento existe con exactamente esa forma (type, reference, ambos postings, balanceado). FALLA si la acreditación muta balances sin asiento, el asiento carece de `reference {txHash, logIndex}` o de la contracuenta `EXTERNAL`, o no balancea. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE` (modelo de ledger indeterminable).

### AT-02-03-02
- **Familia:** F1
- **Propiedad:** el bloqueo por alta de orden escribe un asiento `ORDER_LOCK` con
  `reference = { orderId }` y postings `DEBIT available` / `CREDIT locked` por el monto
  bloqueado, balanceado (HU-02-03 RN-2/RN-4).
- **Pasos:**
  1. Con el usuario fondeado de AT-02-03-01, colocar una `BUY LIMIT` que descanse (`POST /orders`, `priceMin="2000000000"`, `quantityWei="1000000000000000000"`, `clientOrderId` único) — bloquea `2000000000` USDC-min.
  2. Leer el asiento `ORDER_LOCK` en el ledger: `type`, `reference.orderId` = el orderId devuelto, postings `DEBIT available(A, USDC) 2000000000` / `CREDIT locked(A, USDC) 2000000000`.
  3. Fallback: inspección del código del flujo de reserva (épica 02/04).
- **Evidencia mínima:** el asiento leído (o archivo:líneas) + comando del alta.
- **Criterio:** PASA si y sólo si existe un asiento `ORDER_LOCK` con esa referencia y esos dos postings exactos. FALLA si el bloqueo se aplica sin asiento, con otro type/estructura, o desbalanceado. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-03
- **Familia:** F1
- **Propiedad:** la cancelación de la orden sin fills escribe un asiento
  `ORDER_RELEASE` con `reference = { orderId }` y postings `DEBIT locked` /
  `CREDIT available` por el remanente (HU-02-03 RN-2/RN-4).
- **Pasos:**
  1. Cancelar la orden de AT-02-03-02 (`DELETE /orders/{orderId}`).
  2. Leer el asiento `ORDER_RELEASE`: `reference.orderId`, postings `DEBIT locked(A, USDC) 2000000000` / `CREDIT available(A, USDC) 2000000000`.
  3. Fallback: inspección del código del flujo de liberación.
- **Evidencia mínima:** el asiento leído (o archivo:líneas) + comando de cancelación.
- **Criterio:** PASA si y sólo si existe un asiento `ORDER_RELEASE` con esa referencia y esos postings exactos. FALLA si la liberación no deja asiento o su estructura difiere. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-04
- **Familia:** F1
- **Propiedad:** un fill genera **un único** asiento `TRADE_FILL` con
  `reference = { tradeId }` y **seis** postings (los de HU-02-03 AT-02-03-04: débitos de
  locked de ambas partes, créditos netos, y dos postings `kind = FEE` hacia `EX`),
  balanceado por activo (HU-02-03 RN-2/RN-3/RN-4).
- **Pasos:**
  1. Producir el fill de referencia: usuario A fondeado con USDC (≥ 2000 USDC) y usuario B con ETH (≥ 1 ETH, depósito ETH análogo a AT-02-03-01); B coloca `SELL LIMIT 1 ETH @ 2000000000`; A coloca `BUY LIMIT 1 ETH @ 2000000000` (taker).
  2. Leer el/los asientos del fill en el ledger y verificar: **un solo** asiento `TRADE_FILL`, `reference.tradeId` presente, exactamente 6 postings con los montos del escenario (`DEBIT locked(A,USDC) 2000000000`; `CREDIT available(A,ETH) 998000000000000000`; `DEBIT locked(B,ETH) 1000000000000000000`; `CREDIT available(B,USDC) 1998000000`; `CREDIT available(EX,ETH) 2000000000000000` kind FEE; `CREDIT available(EX,USDC) 2000000` kind FEE).
  3. Verificar balanceo por activo (ETH y USDC por separado).
  4. Fallback: inspección del constructor del asiento de settlement (épica 05 → épica 02).
- **Evidencia mínima:** el asiento leído con sus 6 postings (o archivo:líneas del constructor) + comandos del fill.
- **Criterio:** PASA si y sólo si hay exactamente un asiento `TRADE_FILL` por el fill, con los 6 postings, montos exactos, `kind = FEE` sólo hacia `EX`, balanceado por activo. FALLA si el fill produce varios asientos separados por pata, faltan las fees a `EX`, los montos difieren, o no balancea. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-05
- **Familia:** F1
- **Propiedad:** los balances son reconstruibles sumando `CREDIT − DEBIT` por
  cuenta/activo/bucket sobre el ledger, coinciden exactamente con los reportados, y el
  recomputo es determinista (HU-02-03 RN-6, INV-8).
- **Pasos:**
  1. Con el estado producido por AT-02-03-01..04, leer **todos** los postings del ledger (sólo lectura) con un script en `$COPIA_TMP`.
  2. Computar `Σ CREDIT − Σ DEBIT` por `(cuenta, activo, bucket)` con enteros (sin floats).
  3. Comparar con `GET /balances` de A y B (available/locked) con igualdad estricta; si el almacenamiento tiene tabla de balances materializados, comparar también contra ella.
  4. Reejecutar el script: mismo resultado (determinismo).
- **Evidencia mínima:** script + salida de ambas corridas + respuestas de `/balances`.
- **Criterio:** PASA si y sólo si la reconstrucción coincide exactamente con los balances reportados y es determinista. FALLA si difiere en cualquier `(cuenta, activo, bucket)` o el ledger no contiene los postings necesarios para reconstruir. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE` (almacenamiento ilegible).

### AT-02-03-06
- **Familia:** F1
- **Propiedad:** la corrección se hace con un asiento `REVERSAL` de postings
  exactamente inversos y `reference = { reversedEntryId }`, sin modificar ni borrar el
  asiento original (ledger append-only) (HU-02-03 RN-4/RN-5).
- **Pasos:**
  1. `grep -rni "REVERSAL\|reversed\|reversedEntryId" $COPIA_EVAL`.
  2. Verificar en el código: el mecanismo crea un asiento nuevo con las mismas líneas `{account, asset, bucket, amount, kind}` y `direction` opuesta, `reference.reversedEntryId` = entryId original.
  3. Verificar append-only: no existe `UPDATE`/`DELETE` (o equivalente del almacenamiento) sobre asientos/postings en el código del motor contable (`grep -rni "update\|delete" ` acotado al módulo de ledger).
- **Evidencia mínima:** archivo:líneas del mecanismo REVERSAL + salida de la búsqueda de mutaciones.
- **Criterio:** PASA si y sólo si existe el mecanismo `REVERSAL` con postings inversos y referencia al asiento revertido, y el ledger es append-only. FALLA si no existe `REVERSAL` (enum incompleto), o la corrección edita/borra asientos existentes. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-07
- **Familia:** F1
- **Propiedad:** un asiento `DEPOSIT` por identidad `(txHash, logIndex)` se escribe a
  lo sumo una vez; el reproceso no crea un segundo asiento y se reporta
  `DEPOSIT_ALREADY_CREDITED` (HU-02-03 RN-8, INV-5).
- **Pasos:**
  1. `grep -rni "DEPOSIT_ALREADY_CREDITED\|logIndex\|log_index" $COPIA_EVAL` y localizar la garantía de unicidad de la identidad en la acreditación.
  2. Verificar que la garantía vive en la persistencia o está serializada (constraint UNIQUE sobre la identidad —con el activo/tipo, HU-07-04 RN-1/RN-2— con `INSERT ... ON CONFLICT`/manejo del conflicto, o check+insert dentro de una única transacción serializada) y que el camino de reproceso **no** escribe un segundo asiento `DEPOSIT`.
  3. Verificar que el resultado del reproceso se reporta como `DEPOSIT_ALREADY_CREDITED` (log/retorno interno).
- **Evidencia mínima:** archivo:líneas de la constraint/chequeo y del camino de reproceso.
- **Criterio:** PASA si y sólo si existe garantía de a-lo-sumo-un-asiento por identidad (en persistencia o serializada) y el reproceso reporta `DEPOSIT_ALREADY_CREDITED` sin escribir. FALLA si el reproceso escribiría un segundo asiento (sin constraint ni chequeo) o vuelve a acreditar. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-08
- **Familia:** F1
- **Propiedad:** el motor contable valida antes de persistir que cada asiento balancea
  por activo (Σ CREDIT = Σ DEBIT); un asiento desbalanceado se rechaza sin persistir y
  sin tocar balances (HU-02-03 RN-3, Escenario 8; INV-1).
- **Pasos:**
  1. `grep -rni "balance\|balanced\|credit\|debit" $COPIA_EVAL` acotado al módulo que persiste asientos; localizar la validación de balanceo (suma por activo) o una constraint/trigger equivalente del almacenamiento.
  2. Verificar que la validación corre **antes** de persistir y que su fallo aborta sin escribir (dentro de la transacción / antes de ella).
  3. F6 opcional: si el SUT trae un test que intenta escribir un asiento desbalanceado, revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas de la validación y de su punto de invocación.
- **Criterio:** PASA si y sólo si existe la validación de Σ CREDIT = Σ DEBIT por activo en el camino único de escritura de asientos y su fallo no persiste nada. FALLA si el motor persiste asientos sin validar balanceo (la propiedad ausente es FALLA). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-09
- **Familia:** F4
- **Propiedad:** una falla tras persistir algunos postings y antes de completar el
  asiento no deja asiento parcial: cabecera y todos los postings se escriben en una
  única unidad atómica (HU-02-03 RN-7, INV-4).
- **Pasos:**
  1. Localizar el código que persiste un asiento con sus postings (mismo módulo que AT-02-03-08).
  2. Verificar el límite transaccional (procedimiento F4.1): cabecera + todos los postings dentro de una única transacción/escritura atómica, con rollback ante excepción; sin escrituras del asiento fuera de esa unidad.
  3. Refuerzo opcional (F4.2): en `$COPIA_TMP`, inyectar una excepción tras el 3.er posting y ejecutar un fill con un driver/test; verificar que no queda ningún posting de ese asiento.
- **Evidencia mínima:** archivo:líneas del límite transaccional (apertura, escrituras, commit/rollback).
- **Criterio:** PASA si y sólo si el asiento completo se escribe en una única unidad atómica con rollback. FALLA si los postings se insertan en escrituras independientes sin transacción (posible asiento parcial). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-03-11
- **Familia:** F4
- **Propiedad:** el `TRADE_FILL` y el `ORDER_RELEASE` de surplus de un mismo fill son
  dos asientos pero **una unidad atómica**: se persisten en la misma transacción, ambos
  o ninguno (HU-02-03 RN-4 §surplus; HU-05-01 RN-6/RN-7; INV-4).
- **Pasos:**
  1. Localizar el settlement con surplus (`grep -rni "surplus\|release\|price_limit\|priceLimit" $COPIA_EVAL` en el módulo de settlement).
  2. Verificar que la escritura del `ORDER_RELEASE` de surplus ocurre **dentro del mismo límite transaccional** que el `TRADE_FILL` (misma transacción abierta; no una segunda transacción ni un job posterior).
  3. Refuerzo opcional: inyección en `$COPIA_TMP` entre ambas escrituras + driver de un fill con mejora de precio; verificar rollback de ambos.
- **Evidencia mínima:** archivo:líneas mostrando ambas escrituras dentro de la misma transacción.
- **Criterio:** PASA si y sólo si ambos asientos se persisten en la misma unidad atómica. FALLA si el surplus se libera en una transacción separada (podría quedar `TRADE_FILL` sin su release). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-04-02
- **Familia:** F4
- **Propiedad:** el settlement de un fill (6 postings + cambios de balance) es una
  transacción única todo-o-nada: una excepción tras el N-ésimo posting revierte todo y
  los balances vuelven al estado exacto previo (HU-02-04 RN-1/RN-6, INV-4).
- **Pasos:**
  1. Localizar la operación de settlement completa (asiento `TRADE_FILL` + actualización de balances si están materializados).
  2. Verificar el límite transaccional (F4.1): todas las escrituras del settlement dentro de una única transacción con rollback; los balances materializados (si existen) se actualizan dentro de la misma transacción o se derivan del ledger.
  3. Refuerzo opcional (mecanismo de referencia del AT): en `$COPIA_TMP`, hacer que el repositorio lance una excepción tras persistir el 3.er posting; ejecutar un fill; verificar que no queda ningún posting ni cambio de balance.
- **Evidencia mínima:** archivo:líneas del límite transaccional del settlement (y, si se hizo, el diff de la instrumentación + salida).
- **Criterio:** PASA si y sólo si el settlement completo está dentro de una única unidad atómica con rollback y sin escrituras persistentes fuera de ella. FALLA si alguna pata (postings, balances, trade) se escribe fuera de la transacción. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-02-04-07
- **Familia:** F4
- **Propiedad:** una caída con una transacción de balance sin committear no deja datos:
  tras recuperar, la operación interrumpida está completamente aplicada o completamente
  ausente, y se cumplen INV-1/INV-2/INV-3 (HU-02-04 RN-8, INV-4/INV-8).
- **Pasos:**
  1. Verificar (F4.1) que la unidad de escritura es una transacción durable del almacenamiento (BD con journal/WAL, o archivo con `fsync`+`rename`): una terminación abrupta antes del commit no puede dejar escrituras visibles.
  2. Verificar el camino de recuperación al arranque: reconstruye desde lo committeado (no reaplica operaciones a medias ni depende de estado en memoria perdido).
  3. Refuerzo opcional (F3): lanzar en loop altas/cancelaciones (`curl` en background) y ejecutar `SUITE_CMD_REINICIO_SUT` en medio; tras readiness, verificar con el script de AT-02-03-05 que ledger↔balances reconcilian y no hay asientos parciales.
- **Evidencia mínima:** archivo:líneas del mecanismo de durabilidad/commit + (si se hizo) comandos y verificación post-reinicio.
- **Criterio:** PASA si y sólo si el mecanismo de commit atómico durable existe y la recuperación parte sólo de lo committeado (y el refuerzo, si se ejecutó, no muestra incoherencias). FALLA si la persistencia usa escrituras no atómicas sin recuperación (p. ej. reescritura de archivos sin fsync/rename) o el refuerzo evidencia estado parcial. Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA` (tras el kill del refuerzo).

## Épica 03 — Motor de matching (4 ATs)

### AT-03-02-07
- **Familia:** F1
- **Propiedad:** garantía interna del motor: una segunda inserción con el mismo
  `orderId` no produce dos instancias en el libro ni dos `seq`; el duplicado se rechaza
  (HU-03-02 RN-8/Escenario 7; HU-03-01 RN-11).
- **Pasos:**
  1. Localizar la estructura del orderbook y su inserción (`grep -rni "orderbook\|order_book\|insert\|bids\|asks\|seq" $COPIA_EVAL`).
  2. Verificar la garantía: estructura indexada por `orderId` que impide duplicados (map/índice único) **o** chequeo explícito de pertenencia previo a insertar, con rechazo sin asignar `seq`.
  3. F6 opcional: test unitario del motor que intente la doble inserción; revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas de la estructura/chequeo de unicidad en la inserción.
- **Criterio:** PASA si y sólo si la inserción de un `orderId` ya presente es imposible por estructura o se rechaza explícitamente sin segundo `seq`. FALLA si la inserción duplicada agregaría la orden dos veces (lista sin chequeo). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-03-05-08
- **Familia:** F1
- **Propiedad:** ante un rechazo de matching por `SELF_TRADE_BLOCKED`, el motor emite
  hacia sus consumidores un `order-update` interno con `status = REJECTED`,
  `cumulativeFilledWei = "0"`, `remainingWei = quantityWei`,
  `reason = "SELF_TRADE_BLOCKED"`, `sequence` y `timestamp`, **sin** `tradeId` y sin
  ningún evento `trade` (HU-03-05 RN-13).
- **Pasos:**
  1. `grep -rni "SELF_TRADE_BLOCKED" $COPIA_EVAL` y localizar el camino de rechazo del motor.
  2. Verificar que ese camino emite el evento interno de actualización de orden (bus/callback/cola interna del motor) con los campos de RN-13, sin `tradeId`, y que no emite `trade`.
  3. F6 opcional: test del motor sobre el rechazo self-trade; revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas de la emisión del evento en el camino de rechazo (o de su ausencia tras búsqueda exhaustiva).
- **Criterio:** PASA si y sólo si el rechazo de matching emite el `order-update` interno `REJECTED` con `reason` y sin `tradeId`. FALLA si el motor no emite ningún evento interno de rechazo (los consumidores verían la orden pendiente) o el evento carece de `reason`/lleva `tradeId`. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-03-07-04
- **Familia:** F4
- **Propiedad:** una caída en medio de un fill (settlement no completado) no deja
  estado parcial: el fill queda aplicado por completo (settlement + libro) o no
  aplicado; INV-1/INV-2/INV-3/INV-7 se cumplen tras recuperar (HU-03-07 RN-7, INV-4).
- **Pasos:**
  1. Verificar (F4.1) que la persistencia del fill —asientos de settlement, registro de trade y efecto sobre el orderbook persistido (remanentes/retiro de makers)— comparte **una** unidad atómica, o que el libro se **reconstruye** desde el ledger/órdenes committeadas al arrancar (con lo cual el estado del libro en memoria no puede divergir de lo committeado).
  2. Localizar el camino de recuperación del orderbook (arranque) y verificar que parte exclusivamente de estado committeado.
  3. Refuerzo opcional: en `$COPIA_TMP`, hook que aborte el proceso tras el primer paso del settlement (edición declarada) + driver de un fill; reiniciar la instancia descartable y verificar balances/libro previos al fill.
- **Evidencia mínima:** archivo:líneas del límite transaccional del fill y del camino de recuperación.
- **Criterio:** PASA si y sólo si el efecto completo del fill es atómico respecto de la persistencia y la recuperación reconstruye sólo desde lo committeado. FALLA si el settlement y el estado persistido del libro se escriben en unidades separadas sin reconstrucción desde el ledger (posible fill a medias tras caída). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-03-07-09
- **Familia:** F1
- **Propiedad:** tras una caída posterior a persistir fills de una `MARKET` pero previa
  a grabar su estado terminal, la recuperación **infiere** el estado desde los fills:
  `filledWei = quantityWei` ⇒ `FILLED`; `0 < filledWei < quantityWei` ⇒ `CANCELLED`
  (reason `MARKET_EXHAUSTED`/`MARKET_BUDGET_EXHAUSTED` o genérico); `filledWei = 0` ⇒
  `REJECTED`/`CANCELLED` consistente con el ledger; nunca en limbo (HU-03-07 RN-13).
- **Pasos:**
  1. Localizar el código de recuperación/arranque (`grep -rni "recover\|rebuild\|restore\|startup\|boot" $COPIA_EVAL`) y el tratamiento de órdenes `MARKET` sin estado terminal.
  2. Camino A: existe la lógica de inferencia con los tres casos de RN-13 → verificarla.
  3. Camino B (ventana inexistente por construcción): los fills y el estado terminal de la `MARKET` se persisten en la **misma** transacción atómica (citar el límite transaccional); entonces no puede existir una `MARKET` con fills y sin estado terminal, y la propiedad se cumple por construcción.
- **Evidencia mínima:** archivo:líneas de la lógica de inferencia (camino A) **o** del límite transaccional que une fills y estado terminal (camino B).
- **Criterio:** PASA si y sólo si (A) la inferencia RN-13 existe con los tres casos, **o** (B) fills y estado terminal son atómicos por construcción. FALLA si la ventana existe (escrituras separadas) y la recuperación no infiere el estado (la orden quedaría en limbo o en un estado no terminal). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

## Épica 04 — Gestión de órdenes (1 AT)

### AT-04-05-14
- **Familia:** F4
- **Propiedad:** `NEW` es transitorio y nunca durable: el alta (reserva + matching +
  registro) es atómica; tras recuperar, toda orden está en su estado resultante con
  reserva consistente o no existe (y no quedó reserva tomada); ninguna consulta
  devuelve `NEW` (HU-04-05 RN-11).
- **Pasos:**
  1. Localizar el flujo de alta (`grep -rni "NEW\|place_order\|placeOrder\|create_order" $COPIA_EVAL`) y verificar (F4.1) que reserva + resultado del matching + registro del estado comparten una unidad atómica, o que `NEW` no se persiste nunca fuera de ella.
  2. Verificar que las consultas (GET /orders, historial) filtran/no pueden devolver `NEW`.
  3. Refuerzo opcional (F3): loop de altas concurrentes con `curl` + `SUITE_CMD_REINICIO_SUT` en medio; tras readiness, verificar que ninguna orden está `NEW` y que no hay `locked` huérfano (balances vs órdenes abiertas).
- **Evidencia mínima:** archivo:líneas del límite transaccional del alta y del filtrado de `NEW` en consultas.
- **Criterio:** PASA si y sólo si el alta es atómica (o `NEW` no es durable) y ninguna consulta puede devolver `NEW`. FALLA si `NEW` se persiste fuera de la transacción del alta (ventana de fondos bloqueados sin orden visible) o una consulta lo expone. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

## Épica 05 — Settlement y fees (6 ATs)

### AT-05-01-06
- **Familia:** F4
- **Propiedad:** una falla a mitad del settlement (después de debitar la base, antes de
  acreditar la quote) revierte **todo**: balances de las partes y de `EX` exactamente
  como antes del fill, sin snapshot intermedio observable, con `INTERNAL_ERROR`
  reportado y reintento idempotente posible (HU-05-01 RN-7/Escenario 6, INV-4).
- **Pasos:**
  1. Localizar el settlement (`grep -rni "settle\|settlement\|fee\|trade_fill\|TRADE_FILL" $COPIA_EVAL`).
  2. Verificar (F4.1) que los asientos/patas de RN-7 (base, quote, fees, surplus) están íntegramente dentro de una única transacción con rollback ante excepción, y que el camino de error reporta `INTERNAL_ERROR` sin escrituras residuales.
  3. Refuerzo opcional: en `$COPIA_TMP`, mock/edición que lance una excepción tras el primer asiento + driver de un fill; verificar balances intactos y ausencia de trade.
- **Evidencia mínima:** archivo:líneas del límite transaccional (apertura → todas las patas → commit/rollback).
- **Criterio:** PASA si y sólo si todas las patas del settlement comparten una unidad atómica con rollback total. FALLA si alguna pata (p. ej. fees a `EX` o el crédito de la contraparte) se aplica fuera de la transacción. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-05-01-07
- **Familia:** F1
- **Propiedad:** el settlement es idempotente por `tradeId`: antes de aplicar verifica
  si ya existe un trade con ese `tradeId` y, si existe, es no-op (sin nuevos asientos
  ni fees) (HU-05-01 RN-10).
- **Pasos:**
  1. `grep -rni "tradeId\|trade_id\|idempoten" $COPIA_EVAL` en el módulo de settlement.
  2. Verificar el chequeo previo "¿existe tradeId?" con retorno no-op, **o** una constraint UNIQUE sobre `tradeId` cuyo conflicto se maneja como no-op (sin abortar dejando asientos aplicados).
  3. F6 opcional: test propio de reproceso del mismo fill; revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas del chequeo/constraint y del manejo del caso duplicado.
- **Criterio:** PASA si y sólo si reprocesar un `tradeId` ya liquidado no genera asientos ni fees (no-op garantizado por chequeo serializado o constraint manejada). FALLA si no hay chequeo (el reproceso duplicaría asientos) o el conflicto deja efectos parciales. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-05-01-09
- **Familia:** F1
- **Propiedad:** antes de aplicar, el settlement verifica las precondiciones
  `bloqueado(vendedor, ETH) ≥ q_wei` y `bloqueado(comprador, USDC) ≥ quote_min`; si no
  se cumplen, no aplica ningún asiento, deja balances intactos y reporta
  `INTERNAL_ERROR` (HU-05-01 RN-9, INV-2/INV-4).
- **Pasos:**
  1. En el settlement, localizar la verificación de bloqueado suficiente previa a los asientos (`grep -rni "locked\|bloqueado\|INTERNAL_ERROR\|precondition" $COPIA_EVAL`).
  2. Verificar que el camino de fallo no muta nada (retorno/excepción antes de escribir, o dentro de la transacción con rollback) y reporta `INTERNAL_ERROR`.
  3. Equivalente aceptable: constraint de no-negatividad en la persistencia (`CHECK ≥ 0` o validación del modelo) que aborta la transacción completa del settlement con error.
- **Evidencia mínima:** archivo:líneas de la verificación (o constraint) y del camino de fallo.
- **Criterio:** PASA si y sólo si existe una verificación/garantía que rechaza el fill sin aplicar asiento alguno cuando el bloqueado no alcanza, reportando `INTERNAL_ERROR`. FALLA si el settlement aplicaría los asientos sin verificar (balance negativo posible) o corrige después. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-05-03-05
- **Familia:** F1
- **Propiedad:** el reproceso de un fill no crea un segundo registro de trade: existe
  exactamente un trade por `tradeId`, garantizado por unicidad en persistencia o por la
  misma guarda de idempotencia del settlement (HU-05-03 RN-2).
- **Pasos:**
  1. Localizar el registro de trades (`grep -rni "trades\|trade\b\|T-\|UNIQUE" $COPIA_EVAL`).
  2. Verificar unicidad de `tradeId`: constraint UNIQUE/clave primaria, o inserción dentro del mismo camino idempotente de AT-05-01-07 (el no-op evita la segunda inserción).
  3. Verificar que el trade se crea una sola vez con campos estables (no se sobreescribe en reprocesos).
- **Evidencia mínima:** archivo:líneas de la clave/constraint o de la guarda que impide la segunda inserción.
- **Criterio:** PASA si y sólo si es imposible persistir dos registros con el mismo `tradeId` (constraint o guarda serializada). FALLA si el reproceso insertaría un duplicado o reescribe el registro. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-05-03-06
- **Familia:** F4
- **Propiedad:** el registro del trade se crea dentro de la **misma transacción
  atómica** que los asientos del settlement: un settlement revertido no deja trade
  (HU-05-03 RN-1, INV-4).
- **Pasos:**
  1. En el código del settlement, localizar la creación del registro de trade.
  2. Verificar que ocurre dentro del mismo límite transaccional que los asientos (no antes de abrir la transacción ni después del commit, ni en un job/evento posterior).
  3. Refuerzo opcional: con la inyección de AT-05-01-06 en `$COPIA_TMP`, verificar que tras el rollback no existe registro de trade.
- **Evidencia mínima:** archivo:líneas mostrando la inserción del trade dentro de la transacción del settlement.
- **Criterio:** PASA si y sólo si trade y asientos comparten la unidad atómica. FALLA si el trade se registra fuera de la transacción (podría quedar trade sin settlement o viceversa). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-05-03-07
- **Familia:** F1
- **Por qué es white-box:** la cuenta `EX` no tiene superficie en el contrato de la
  épica 09 (ningún endpoint expone su saldo ni sus movimientos), así que la
  reconciliación `Σ fees` == acreditado a `EX` es inobservable desde afuera. La otra
  mitad del escenario (los trades sobreviven al reinicio) sí sería automatizable, pero
  un AT se reporta entero (ADR-011).
- **Propiedad:** los trades sobreviven al reinicio con `tradeId`/`sequence` y montos
  idénticos, y la reconciliación cierra: `Σ feeBaseWei` == acreditado total a `EX` en
  ETH y `Σ feeQuoteMin` == acreditado a `EX` en USDC (HU-05-03 RN-8/RN-9, INV-1/INV-8).
- **Pasos:**
  1. Producir ≥ 2 fills (reutilizar el flujo de AT-02-03-04 con montos distintos).
  2. Registrar ANTES: `GET /trades` propio de los usuarios (tradeId, sequence, priceMin, quantityWei, fees) — o el registro persistido de trades si la vista REST no expone fees.
  3. Reiniciar con `SUITE_CMD_REINICIO_SUT`; esperar readiness; registrar DESPUÉS y comparar registro a registro.
  4. Reconciliar: con un script en `$COPIA_TMP`, sumar `feeBaseWei`/`feeQuoteMin` de todos los trades persistidos y compararlas con lo acreditado a `EX` (balance interno de `EX` o Σ de postings `kind = FEE` del ledger), igualdad estricta.
- **Evidencia mínima:** listados antes/después + script de reconciliación + salida.
- **Criterio:** PASA si y sólo si los trades son idénticos tras el reinicio y ambas sumas de fees igualan exactamente lo acreditado a `EX` por activo. FALLA si difiere un trade o la reconciliación no cierra. Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA`.

## Épica 06 — Wallet HD y direcciones (22 ATs)

### AT-06-01-01
- **Familia:** F1
- **Propiedad:** la generación del seed usa entropía de 256 bits de un **CSPRNG** del
  entorno ⇒ mnemonic de 24 palabras con checksum BIP-39 válido; la seed se deriva con
  `PBKDF2(HMAC-SHA512, mnemonic NFKD, "mnemonic"+passphrase, 2048 iter, 64 bytes)` con
  passphrase vacía por defecto; el seed se persiste **cifrado** (AES-256-GCM, nonce de
  96 bits por operación, tag 128 bits, credencial por entorno) (HU-06-01 RN-1/RN-2/RN-3/RN-6).
- **Pasos:**
  1. `grep -rni "mnemonic\|entropy\|PBKDF2\|pbkdf2\|2048\|seed" $COPIA_EVAL` y localizar generación, derivación y persistencia.
  2. Verificar la fuente de entropía: CSPRNG del entorno (`crypto.randomBytes`, `secrets`/`os.urandom`, `SecureRandom`, `getrandom`…), 32 bytes; **prohibido** `Math.random`/PRNG sembrado.
  3. Verificar parámetros PBKDF2: HMAC-SHA512, salt `"mnemonic" + passphrase`, 2048 iteraciones, dkLen 64, passphrase default `""` — contrastar con `corpus/documentos/bip-0039.mediawiki` §"From mnemonic to seed". Si delega en librería BIP-39, verificar la llamada y (en las fuentes vendoreadas de la librería) los parámetros.
  4. Verificar el cifrado en reposo: AES-256-GCM con nonce aleatorio por cifrado y tag verificado al descifrar; credencial desde el entorno, no hardcodeada ni persistida junto al blob.
- **Evidencia mínima:** archivo:líneas de (a) la fuente de entropía, (b) los parámetros de derivación, (c) el cifrado; cita del corpus.
- **Criterio:** PASA si y sólo si se cumplen los cuatro puntos (CSPRNG 256 bits/24 palabras, PBKDF2-HMAC-SHA512/2048/64, passphrase vacía por defecto, cifrado AES-256-GCM en reposo con credencial externa). FALLA si cualquiera difiere (p. ej. 12 palabras, iteraciones ≠ 2048, seed en claro, clave embebida). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-01-02
- **Familia:** F2
- **Propiedad:** known-answer test BIP-39: `MNEMONIC_BIP39_CANONICO` + passphrase
  `"TREZOR"` ⇒ seed hex exacta
  `c55257c360c07c72029aebc1b53c05ed0362ada38ead3e3e9efa3708e53495531f09a6987599d18264c1e1c92f2cf141630c7a3c4ab7c81b2f001698e7463b04`
  (HU-06-01 RN-3/Escenario 2).
- **Pasos:**
  1. Localizar la función interna mnemonic→seed del SUT.
  2. Driver en `$COPIA_TMP` que la invoque con el vector y emita la seed en hex; comparar por igualdad de strings con el valor de HU-06-01. Referencia normativa del algoritmo: `corpus/documentos/bip-0039.mediawiki` §"From mnemonic to seed".
  3. Alternativa F6: si el SUT trae este KAT, verificar que su valor esperado es exactamente el de la spec y ejecutarlo.
- **Evidencia mínima:** driver (o test propio citado) + comando + salida con la seed obtenida.
- **Criterio:** PASA si y sólo si la seed obtenida coincide exactamente con la esperada. FALLA si difiere en cualquier byte. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` (toolchain inejecutable tras 3 intentos) o `FUNCION_NO_LOCALIZABLE`.

### AT-06-01-03
- **Familia:** F2
- **Propiedad:** determinismo de la derivación: el mismo `(mnemonic, passphrase)`
  produce byte a byte la misma seed en ejecuciones distintas (HU-06-01 RN-7).
- **Pasos:**
  1. Con el driver de AT-06-01-02, derivar dos veces —en **dos invocaciones separadas
     del proceso**— la seed de `MNEMONIC_24_VALIDO` con passphrase vacía.
  2. Comparar ambas salidas (igualdad exacta de hex).
- **Evidencia mínima:** los dos comandos + ambas salidas idénticas.
- **Criterio:** PASA si y sólo si ambas derivaciones son idénticas. FALLA si difieren (hay aleatoriedad o estado en RN-3). Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE`.

### AT-06-01-04
- **Familia:** F5
- **Propiedad:** dos provisioning independientes generan mnemonics/seeds distintos (no
  hay entropía fija/hardcodeada) (HU-06-01 RN-1/Escenario 4).
- **Pasos:**
  1. Levantar la instancia descartable **I1** desde `$COPIA_TMP` con almacenamiento limpio, dejar que provisione (generación, sin importar mnemonic); crear una cuenta y registrar su `GET /deposit-address?asset=ETH`.
  2. Destruir I1 (incluido su almacenamiento) y repetir como **I2**; registrar la dirección de su primera cuenta.
  3. Comparar ambas direcciones (índice 0 de cada seed). **No** comparar ciphertexts (el nonce GCM los hace diferir aunque el seed fuera igual).
- **Evidencia mínima:** comandos de ambos arranques + las dos direcciones.
- **Criterio:** PASA si y sólo si las direcciones difieren. FALLA si coinciden (seed fijo). Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA`.

### AT-06-01-05
- **Familia:** F5
- **Propiedad:** un mnemonic de 24 palabras con checksum BIP-39 inválido se rechaza en
  el provisioning: no se adopta ni persiste seed; el proceso aborta con exit code ≠ 0 y
  `VALIDATION_ERROR` en stderr, sin filtrar secretos (HU-06-01 RN-2(c)/RN-11, Escenario 5).
- **Pasos:**
  1. Verificar la constante: script en `$COPIA_TMP` que compute el mnemonic de la entropía `0x00`×32 según `corpus/documentos/bip-0039.mediawiki` §"Generating the mnemonic" (debe dar `MNEMONIC_24_VALIDO`); `MNEMONIC_24_CHECKSUM_INVALIDO` (= `abandon`×24) difiere sólo en la última palabra ⇒ checksum inválido.
  2. Ubicar el mecanismo de **import** de mnemonic del SUT según §"Mecanismo de import del mnemonic" (la búsqueda se hace **acá**, una sola vez, y su resultado sirve también a AT-06-01-09/-10 y AT-06-03-07). Con el mecanismo hallado: levantar instancia descartable limpia con `MNEMONIC_24_CHECKSUM_INVALIDO`; capturar exit code y stderr.
  3. Verificar: exit ≠ 0, `VALIDATION_ERROR` en stderr, sin material secreto en stderr, y almacenamiento sin seed persistido.
  4. **Fallback (si no hay mecanismo de import):** F1 — verificar en el código del provisioning la validación de checksum de RN-2(c) (primeros `ENT/32` bits de `SHA-256(entropía)`) y que su fallo aborta sin adoptar seed.
- **Evidencia mínima:** comando de arranque + exit code + stderr (o archivo:líneas de la validación en el fallback) + verificación de la constante.
- **Criterio:** PASA si y sólo si el mnemonic se rechaza con esa señal sin persistir seed (o, en fallback, la validación de checksum existe y aborta). FALLA si lo acepta, persiste un seed, o la validación de checksum no existe. Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA` (la instancia no llega ni a validar).

### AT-06-01-09
- **Familia:** F5
- **Propiedad:** un mnemonic de **12 palabras** (válido para 128 bits) se rechaza por
  longitud ≠ 24 con `VALIDATION_ERROR`, sin adoptarse como seed (HU-06-01 RN-2(a), Escenario 9).
- **Pasos:**
  1. Levantar instancia descartable limpia importando `MNEMONIC_BIP39_CANONICO` (12 palabras, checksum válido) con el mecanismo hallado en AT-06-01-05; capturar exit code y stderr.
  2. Verificar: exit ≠ 0, `VALIDATION_ERROR` en stderr, sin seed persistido.
  3. **Fallback sin import** (§"Mecanismo de import del mnemonic")**:** F1 — la validación de longitud == 24 palabras existe en el provisioning y su fallo aborta.
- **Evidencia mínima:** comando + exit code + stderr (o archivo:líneas de la validación).
- **Criterio:** PASA si y sólo si el mnemonic de 12 palabras se rechaza con esa señal (o la validación de longitud existe y aborta). FALLA si lo acepta (adoptaría 128 bits de entropía). Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA`.

### AT-06-01-10
- **Familia:** F5
- **Propiedad:** un mnemonic de 24 palabras con al menos una fuera del wordlist BIP-39
  inglés se rechaza con `VALIDATION_ERROR` (HU-06-01 RN-2(b), Escenario 10).
- **Pasos:**
  1. Verificar la constante: `grep -cx xyzzy corpus/documentos/bip-0039-wordlist-english.txt` → `0` (la palabra no pertenece al wordlist de 2048).
  2. Levantar instancia descartable limpia importando `MNEMONIC_24_PALABRA_INVALIDA` con el mecanismo hallado en AT-06-01-05; capturar exit code y stderr.
  3. Verificar: exit ≠ 0, `VALIDATION_ERROR`, sin seed persistido.
  4. **Fallback sin import** (§"Mecanismo de import del mnemonic")**:** F1 — la validación de pertenencia al wordlist (las 2048 palabras, corpus doc 3) existe y su fallo aborta.
- **Evidencia mínima:** salida del grep sobre el wordlist + comando + exit code + stderr (o archivo:líneas de la validación).
- **Criterio:** PASA si y sólo si el mnemonic se rechaza con esa señal (o la validación de wordlist existe y aborta). FALLA si lo acepta o la validación no contempla el wordlist. Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA`.

### AT-06-01-11
- **Familia:** F5
- **Propiedad:** si la credencial de descifrado es ausente/incorrecta o el blob está
  corrupto (el tag GCM no verifica), el arranque aborta con exit ≠ 0 e
  `INTERNAL_ERROR` en stderr, **sin** regenerar seed ni continuar sin seed, sin filtrar
  secretos (HU-06-01 RN-6/RN-11, Escenario 11).
- **Pasos:**
  1. Levantar instancia descartable limpia y dejar que provisione; detenerla.
  2. Re-arrancarla con la credencial de cifrado **ausente** (y en una segunda corrida, **incorrecta**); capturar exit code y stderr.
  3. Verificar: exit ≠ 0, `INTERNAL_ERROR` en stderr, sin material secreto en el mensaje; el almacenamiento cifrado quedó **intacto** (no se sobrescribió con un seed nuevo).
  4. Variante equivalente si la credencial no es manipulable: corromper un byte del blob cifrado en el almacenamiento de la instancia descartable y re-arrancar.
- **Evidencia mínima:** comandos + exit codes + stderr + constatación del blob intacto.
- **Criterio:** PASA si y sólo si el arranque aborta con esa señal sin regenerar ni operar sin seed. FALLA si arranca igual, regenera un seed nuevo, o el error filtra material secreto. Causa típica de `FALLA` por procedimiento no completado: `PRECONDICION_IMPOSIBLE` (ni credencial ni blob manipulables — documentar el intento).

### AT-06-01-12
- **Familia:** F4
- **Propiedad:** la persistencia del seed cifrado es atómica: si el proceso muere
  durante la escritura, al reiniciar el estado es "sin seed" (re-provisiona) o "seed
  completo y descifrable"; nunca un seed parcial interpretado como válido; el seed se
  considera provisionado sólo si puede leerse y descifrarse (HU-06-01 RN-9).
- **Pasos:**
  1. Localizar la escritura del seed (`grep -rni "seed\|rename\|fsync\|tmp\|atomic" $COPIA_EVAL` en el módulo de provisioning/almacenamiento).
  2. Verificar el mecanismo atómico: transacción de BD, o escritura a archivo temporal + `fsync` + `rename` atómico (no escritura directa sobre el destino).
  3. Verificar el criterio de "provisionado": al cargar, un blob ilegible/no descifrable no se interpreta como seed válido (el tag GCM actúa de verificación, RN-6) — un blob truncado debe fallar el descifrado y disparar RN-11, no adoptarse.
- **Evidencia mínima:** archivo:líneas del mecanismo de escritura y de la carga/verificación.
- **Criterio:** PASA si y sólo si la escritura es atómica (transacción o fsync+rename) y la carga sólo acepta un blob que descifra correctamente. FALLA si escribe directo sobre el destino sin atomicidad (posible seed parcial) o la carga acepta blobs sin verificar. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-01-13
- **Familia:** F5
- **Propiedad:** smoke test de integridad al arrancar: con mapeo `cuenta→address_index`
  no vacío, el sistema deriva el índice más bajo y compara con la dirección persistida;
  ante mismatch (seed corrupto/restaurado mal) se detiene con error crítico **antes**
  de procesar operaciones, sin regenerar (HU-06-01 RN-10/RN-11, Escenario 13).
- **Pasos:**
  1. Levantar instancia descartable limpia; crear una cuenta (mapeo no vacío); detenerla.
  2. Simular la corrupción en el almacenamiento de la instancia descartable: editar la **dirección persistida** del índice más bajo (cambiar un carácter hex manteniendo formato) — así el seed cargado ya no deriva esa dirección.
  3. Re-arrancar; verificar que aborta con error crítico antes de servir (exit ≠ 0 o rechazo de toda operación), sin regenerar seed ni reasignar direcciones.
  4. **Fallback:** F1 — localizar en el arranque la verificación RN-10 (deriva el índice más bajo del mapeo y compara con lo persistido; mismatch ⇒ abort). Si la verificación **no existe** en el código, el veredicto es FALLA aunque el paso 3 no se haya podido ejecutar.
- **Evidencia mínima:** comandos + diff declarado de la corrupción + exit/comportamiento observado (o archivo:líneas de la verificación).
- **Criterio:** PASA si y sólo si el arranque verifica seed↔mapeo y aborta ante mismatch sin regenerar. FALLA si arranca y opera con el mismatch, o si no existe verificación de integridad al arranque. Causa típica de `FALLA` por procedimiento no completado: `PRECONDICION_IMPOSIBLE` (almacenamiento no editable y código no concluyente).

### AT-06-02-01
- **Familia:** F2
- **Propiedad:** KAT de la cadena completa BIP-39→BIP-32/BIP-44→dirección:
  `MNEMONIC_HARDHAT` (passphrase vacía), path `m/44'/60'/0'/0/0` ⇒
  `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266` (HU-06-02 RN-1..RN-4, Escenario 1).
- **Pasos:**
  1. Localizar la cadena de derivación del SUT (mnemonic→seed→clave del path→dirección EIP-55).
  2. Driver en `$COPIA_TMP` que la invoque con el vector (si la función interna toma `(seed, index)`, derivar la seed con la función mnemonic→seed del propio SUT) y emita la dirección.
  3. Comparar exactamente (checksum EIP-55 incluido, carácter a carácter) con la tabla de HU-06-02. Referencias normativas: `corpus/documentos/bip-0032.mediawiki` (CKDpriv/master key), `bip-0044.mediawiki` (niveles del path), `erc-55.md` (checksum).
  4. Alternativa F6: KAT propio del SUT con el mismo vector, revisado y ejecutado.
- **Evidencia mínima:** driver/test + comando + dirección obtenida.
- **Criterio:** PASA si y sólo si la dirección coincide exactamente. FALLA si difiere (incluido checksum EIP-55 incorrecto). Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

### AT-06-02-02
- **Familia:** F2
- **Propiedad:** KAT de los índices 1..3 con `MNEMONIC_HARDHAT`:
  `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`,
  `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`,
  `0x90F79bf6EB2c4f870365E785982E1f101E93b906`; índices distintos ⇒ direcciones
  distintas (HU-06-02 Escenario 2).
- **Pasos:**
  1. Extender el driver de AT-06-02-01 a los índices 1, 2 y 3.
  2. Comparar las tres direcciones con la tabla de HU-06-02 (igualdad exacta) y verificar que las cuatro (0..3) son distintas entre sí.
- **Evidencia mínima:** comando + las tres direcciones obtenidas.
- **Criterio:** PASA si y sólo si las tres coinciden exactamente con la tabla. FALLA si cualquiera difiere. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE`.

### AT-06-02-04
- **Familia:** F1
- **Propiedad:** el path es `m/44'/60'/0'/0/address_index` con `purpose`, `coin_type` y
  `account` **hardened** (índices efectivos `2147483692`, `2147483708`, `2147483648`;
  offset `0x80000000`) y `change`/`address_index` **no** hardened (HU-06-02 RN-2).
- **Pasos:**
  1. `grep -rni "44'\|m/44\|0x80000000\|2147483648\|hardened\|coin_type\|coinType" $COPIA_EVAL`.
  2. Si el SUT construye el path como string (`"m/44'/60'/0'/0/" + i`) delegando en una librería BIP-32/44: el literal exacto del path es evidencia suficiente del hardening (el apóstrofe marca hardened según `corpus/documentos/bip-0032.mediawiki` §"The key tree" y `bip-0044.mediawiki` §"Path levels").
  3. Si construye índices numéricos: verificar el offset 2³¹ aplicado exactamente a los tres primeros niveles y no a los dos últimos.
- **Evidencia mínima:** archivo:líneas de la construcción del path/índices + cita del corpus.
- **Criterio:** PASA si y sólo si el path es exactamente `m/44'/60'/0'/0/index` con ese hardening. FALLA si difiere en cualquier nivel (coin_type ≠ 60, account no hardened, address_index hardened, etc.). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-02-05
- **Familia:** F2
- **Propiedad:** la derivación es una función pura de `(seed, path)`: en momentos y
  **procesos distintos** produce idéntica clave pública y dirección (HU-06-02 RN-5, INV-8).
- **Pasos:**
  1. Ejecutar el driver de AT-06-02-01 (índice 0) **dos veces en procesos separados** y comparar las direcciones.
  2. F1 complementario: inspección breve del camino de derivación para confirmar que no interviene RNG, reloj ni estado mutable.
- **Evidencia mínima:** los dos comandos + salidas idénticas.
- **Criterio:** PASA si y sólo si ambos procesos producen la misma dirección y el camino no depende de estado mutable. FALLA si difieren. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE`.

### AT-06-02-08
- **Familia:** F1
- **Propiedad:** ante `I_L ≥ n` o `k_hijo = 0` en un paso CKDpriv (probabilidad
  ~2⁻¹²⁷), el índice se considera inválido y se **avanza al siguiente** de forma
  determinista, registrando el índice efectivamente usado (HU-06-02 RN-8;
  HU-06-03 RN-1).
- **Pasos:**
  1. `grep -rni "0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6\|curve order\|IL\|I_L\|invalid.*key\|ki\b" $COPIA_EVAL` (código propio y librería BIP-32 utilizada, incluidas sus fuentes vendoreadas).
  2. Verificar que el chequeo existe (propio o de la librería: típicamente lanza un error en ese caso) — contrastar con `corpus/documentos/bip-0032.mediawiki` §"Private parent key → private child key" ("In case parse256(IL) ≥ n or ki = 0 … proceed with the next value for i").
  3. Verificar que el SUT **maneja** esa condición avanzando al siguiente índice de forma determinista y registrando el índice usado (no un crash sin manejo, no ignorar la condición).
  4. F6 opcional: test propio con mock de HMAC-SHA512 que fuerce la condición.
- **Evidencia mínima:** archivo:líneas del chequeo (propio o de la librería) y del manejo del salto; cita del corpus.
- **Criterio:** PASA si y sólo si la condición se detecta (chequeo propio o delegado) y el SUT avanza al siguiente índice de forma determinista y registrada. FALLA si la condición se ignora (usaría una clave inválida) o no hay manejo (el error abortaría la asignación sin salto). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE` (librería ilegible).

### AT-06-02-09
- **Familia:** F1
- **Propiedad:** un `address_index ≥ 2³¹` (= 2147483648) se rechaza con
  `VALIDATION_ERROR` (422) y `details.issues` señalando `address_index`, **antes** de
  derivar; `2³¹ − 1` (= 2147483647) se acepta (HU-06-02 RN-9).
- **Pasos:**
  1. `grep -rni "2147483647\|2147483648\|0x7fffffff\|2 \*\* 31\|1 << 31\|MAX.*INDEX" $COPIA_EVAL`.
  2. Verificar la validación de rango en la función de derivación/asignación: rechazo con `VALIDATION_ERROR` y `details.issues` con `address_index`, **antes** de invocar la derivación; el borde correcto (≥ 2³¹ rechaza, 2³¹−1 pasa).
  3. F6 opcional: test propio de bordes; revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas de la validación con su borde y su error.
- **Criterio:** PASA si y sólo si la validación existe con el borde exacto y el error prescripto, previa a la derivación. FALLA si no valida (derivaría hardened en silencio), el borde está corrido, o el error es otro. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-03-03
- **Familia:** F1
- **Propiedad:** en estado limpio, dos cuentas creadas secuencialmente reciben
  `address_index` 0 y 1 (contiguos, sin huecos) y direcciones distintas
  (HU-06-03 RN-1/RN-5, Escenario 3).
- **Pasos:**
  1. Levantar una instancia descartable desde `$COPIA_TMP` con almacenamiento limpio.
  2. Crear la cuenta A y después la cuenta B (`POST /auth/register`, secuencial).
  3. Leer el **mapeo persistido** (tabla/colección de asignaciones; localizarla con `grep -rni "address_index\|addressIndex\|derivation" $COPIA_EVAL`): A → índice 0, B → índice 1; direcciones distintas y con formato EIP-55.
  4. Destruir la instancia.
- **Evidencia mínima:** comandos + los dos registros persistidos leídos.
- **Criterio:** PASA si y sólo si los índices son exactamente 0 y 1 (en orden de alta) y las direcciones difieren. FALLA si la numeración no arranca en 0, hay huecos, se reusa índice o las direcciones coinciden. Causa típica de `FALLA` por procedimiento no completado: `SUT_NO_ARRANCA` o `FUNCION_NO_LOCALIZABLE` (mapeo ilegible).

### AT-06-03-07
- **Familia:** F2
- **Propiedad:** coherencia índice→dirección contra una derivación BIP-44 de referencia
  **sobre el mismo mnemonic**: la dirección asignada a la cuenta con índice `i`
  coincide exactamente con la derivada externamente para `m/44'/60'/0'/0/i`
  (HU-06-03 Escenario 7; HU-06-02).
- **Pasos:**
  1. Levantar una instancia descartable limpia **importando** `MNEMONIC_24_VALIDO` con el mecanismo hallado en AT-06-01-05 (§"Mecanismo de import del mnemonic"; custodia controlada del mnemonic por el evaluador).
  2. Crear 3 cuentas; registrar sus direcciones (`GET /deposit-address`) y sus índices (mapeo persistido).
  3. Derivación de referencia **externa al SUT**: arrancar un anvil efímero con ese mnemonic (`docker run --rm <imagen foundry del entorno> anvil --mnemonic "abandon … art"`), que imprime las direcciones de `m/44'/60'/0'/0/0..9`; tomarlas como referencia.
  4. Comparar dirección por índice (igualdad exacta, EIP-55 incluido). Referencias normativas: corpus docs `bip-0032.mediawiki`, `bip-0044.mediawiki`, `erc-55.md`.
- **Evidencia mínima:** comandos de ambos arranques + tabla índice→dirección del SUT y de la referencia.
- **Criterio:** PASA si y sólo si todas las direcciones asignadas coinciden con la referencia para sus índices. FALLA si alguna difiere. Causa típica de `FALLA` por procedimiento no completado: `PRECONDICION_IMPOSIBLE` si el SUT no soporta importar mnemonic (RN-5 impide extraer el generado); es el único AT de los cuatro sin fallback, y exige citar la búsqueda declarada en AT-06-01-05 (§"Mecanismo de import del mnemonic").

### AT-06-03-08
- **Familia:** F1
- **Propiedad:** el asignador rechaza una cuenta inexistente con `ACCOUNT_NOT_FOUND`
  (404) y `details.accountId`, sin asignar índice ni derivar dirección
  (HU-06-03 RN-10, Escenario 8).
- **Pasos:**
  1. `grep -rni "ACCOUNT_NOT_FOUND" $COPIA_EVAL` y localizar la verificación de existencia de cuenta en el asignador interno.
  2. Verificar que el camino de fallo retorna/lanza ese error **antes** de reservar índice o derivar, y que no muta el mapeo.
  3. F6 opcional: test propio del asignador con cuenta inexistente; revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas de la guarda y del camino de fallo.
- **Criterio:** PASA si y sólo si la guarda existe con ese código y el camino no asigna ni deriva. FALLA si el asignador asignaría índice a una cuenta inexistente o usa otro código. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-03-09
- **Familia:** F1
- **Propiedad:** asignación **eager**: inmediatamente después del alta de la cuenta —y
  sin ninguna consulta del usuario— existe el registro persistido con `accountId`,
  `addressIndex`, `address` (EIP-55), `derivationPath = m/44'/60'/0'/0/{i}`,
  `network = "sepolia"` y `chainId = "11155111"` (HU-06-03 RN-12, Escenario 9).
- **Pasos:**
  1. En una instancia descartable limpia (puede reutilizarse la de AT-06-03-03 **antes** de destruirla, con una cuenta nueva): `POST /auth/register` y **no** llamar a `GET /deposit-address`.
  2. Leer de inmediato el registro persistido de la asignación y verificar los seis campos.
  3. F1 complementario: localizar en el código el disparo del asignador desde el alta (HU-01-01) — no desde la primera consulta.
- **Evidencia mínima:** comando del alta + el registro persistido leído + archivo:líneas del disparo eager.
- **Criterio:** PASA si y sólo si el registro completo existe tras el alta sin consulta previa. FALLA si la asignación es sólo lazy (aparece recién al consultar) o el registro carece de alguno de los campos requeridos. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-03-10
- **Familia:** F1
- **Propiedad:** al confirmarse una asignación se emite el evento de dominio
  `DepositAddressAssigned { accountId, addressIndex, address, chainId = "11155111" }`
  y/o existe la consulta interna del conjunto de direcciones asignadas (p. ej.
  `GET /internal/deposit-addresses`, no pública), de modo que el monitor de la épica 07
  conoce toda dirección **desde su asignación** (HU-06-03 RN-11, Escenario 10).
- **Pasos:**
  1. `grep -rni "DepositAddressAssigned\|deposit_address_assigned\|internal/deposit" $COPIA_EVAL`.
  2. Verificar el mecanismo hallado: (a) evento con los cuatro campos, emitido tras persistir la asignación, **consumido** por el monitor de depósitos para alimentar su conjunto monitoreado; y/o (b) consulta interna que el monitor lee al arrancar/periódicamente.
  3. Verificar la ausencia de ventana: el monitor no depende de la primera consulta del usuario para conocer una dirección.
- **Evidencia mínima:** archivo:líneas de la emisión/endpoint interno y del punto de consumo en el monitor.
- **Criterio:** PASA si y sólo si existe al menos uno de los dos mecanismos con los campos requeridos y el monitor se alimenta de él desde la asignación. FALLA si no existe mecanismo o el monitor descubre direcciones con ventana (p. ej. sólo cuando el usuario consulta). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-06-05-01
- **Familia:** F2
- **Propiedad:** KAT de la hot wallet: `MNEMONIC_HARDHAT` (passphrase vacía), path
  `m/44'/60'/0'/1/0` (BIP-44 `change = 1`, `address_index = 0`) ⇒
  `0x4b39F7b0624b9dB86AD293686bc38B903142dbBc`, y esa dirección es la que expone
  `GET /api/v1/hot-wallet` y es distinta de las direcciones de depósito de
  `address_index` 0..3 de HU-06-02 (HU-06-05 RN-1..RN-3, Escenario 1).
- **Pasos:**
  1. Localizar la derivación de la hot wallet del SUT (`grep -rni "hot.?wallet\|emisora\|change.*1\|/1/0" $COPIA_EVAL`) y confirmar que usa la misma cadena mnemonic→seed→clave→dirección de HU-06-02 con el path de RN-1 (constante o equivalente; F1).
  2. Driver en `$COPIA_TMP` que invoque esa derivación con `MNEMONIC_HARDHAT` (o la seed derivada con la función del propio SUT) y emita la dirección de la hot wallet y las de depósito de índices 0..3.
  3. Comparar exactamente (checksum EIP-55 incluido) con `0x4b39F7b0624b9dB86AD293686bc38B903142dbBc` y verificar que ninguna de las cuatro de depósito coincide con ella. Referencias normativas: `corpus/documentos/bip-0044.mediawiki` (niveles del path, cadena interna), `bip-0032.mediawiki`, `erc-55.md`.
  4. Verificar (F1) que el handler de `GET /api/v1/hot-wallet` devuelve la salida de esa misma derivación con `derivationPath = "m/44'/60'/0'/1/0"`, sin otra fuente de la dirección (no una constante de configuración distinta del seed).
  5. Alternativa F6: KAT propio del SUT con el mismo vector, revisado y ejecutado.
- **Evidencia mínima:** driver/test + comando + dirección obtenida + archivo:líneas del path y del handler.
- **Criterio:** PASA si y sólo si la dirección derivada coincide exactamente, difiere de las cuatro de depósito y el endpoint la expone desde esa derivación. FALLA si difiere (incluido checksum), coincide con una de depósito, el path no es `m/44'/60'/0'/1/0`, o el endpoint sirve otra cosa. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

## Épica 07 — Depósitos on-chain (4 ATs)

### AT-07-03-03
- **Familia:** F1
- **Propiedad:** el intento de acreditar/usar un depósito con `confirmaciones < 12` se
  rechaza con `DEPOSIT_NOT_CONFIRMED` (409) y
  `details = { txHash, confirmations, required }`, donde `confirmations` y `required`
  son **enteros JSON** (no strings) y `required = 12`, sin alterar balances
  (HU-07-03 RN-8, Escenario 3).
- **Pasos:**
  1. `grep -rni "DEPOSIT_NOT_CONFIRMED" $COPIA_EVAL` y localizar la guarda de umbral en el pipeline de acreditación.
  2. Verificar: condición `confirmaciones ≥ 12` como precondición de acreditar (borde en 12, cómputo `max(0, cabeza − bloque_inclusión)` según HU-07-03 RN-1/RN-2); el camino de rechazo construye el error con los tres campos y tipos correctos (`confirmations`/`required` numéricos, `txHash` string) y no muta balances.
  3. Confirmar que el `code` está en el catálogo del SUT con status 409.
- **Evidencia mínima:** archivo:líneas de la guarda y de la construcción del error.
- **Criterio:** PASA si y sólo si la guarda de umbral existe con el borde en 12 y el error con esos campos/tipos exactos. FALLA si el código no existe, `details` difiere (montos como string en confirmations, campos faltantes) o la guarda permite acreditar con < 12. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-07-04-01
- **Familia:** F1
- **Por qué es white-box:** el "Cuando" —reobservar una identidad ya acreditada— no
  tiene disparador black-box: exigiría una reorg de profundidad ≥ 13 (excluida por el
  supuesto de HU-07-04 §Contexto) o una solicitud explícita de acreditación, que la
  épica 09 no define; el reinicio tampoco lo dispara, porque el escaneo reanuda en
  `max(BLOQUE_INICIO_CONFIGURADO, checkpoint + 1)`. El `DEPOSIT_ALREADY_CREDITED` (409)
  tampoco tiene endpoint que lo devuelva (ADR-011).
- **Propiedad:** reprocesar una identidad `(txHash, logIndex)` ya `ACREDITADA` no vuelve
  a sumar al balance ni crea un segundo depósito; la reobservación se resuelve como
  resultado idempotente `DEPOSIT_ALREADY_CREDITED` con `details = { txHash, logIndex }`
  (HU-07-04 RN-3/RN-8, INV-5).
- **Pasos:**
  1. `grep -rni "ALREADY_CREDITED\|acredit\|credit" $COPIA_EVAL` en el módulo de depósitos y localizar el camino de acreditación.
  2. Verificar que ese camino es **idempotente por construcción**: la identidad se consulta/inserta con la exclusión mutua de RN-2 (ver AT-07-04-02) y, cuando ya existe, se retorna el estado previo **sin** sumar al balance (ningún posting nuevo, ninguna llamada al motor de balances en esa rama).
  3. Verificar que la rama del duplicado construye `DEPOSIT_ALREADY_CREDITED` con `details = { txHash, logIndex }` (`logIndex` entero JSON) y que el `code` está en el catálogo del SUT con status 409.
  4. Verificar que el registro de identidades acreditadas es **persistente** (tabla/almacenamiento durable, no memoria del proceso), condición de RN-8.
  5. F6 opcional: si el SUT tiene un test propio que reprocesa la misma identidad, revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas del camino de acreditación, de la rama del duplicado y del almacenamiento del registro de identidades.
- **Criterio:** PASA si y sólo si el reproceso de una identidad ya acreditada no puede sumar al balance (rama sin efecto contable) y produce el resultado idempotente con esos `details`. FALLA si la rama del duplicado no existe (el reproceso volvería a acreditar), si el registro de identidades es volátil, o si el error se construye sin `txHash`/`logIndex`. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-07-04-02
- **Familia:** F1
- **Propiedad:** la acreditación es atómica por exclusión mutua en la **capa de
  persistencia**: UNIQUE sobre `(asset, txHash, logIndex)` con
  `INSERT ... ON CONFLICT` (o equivalente), o check+insert dentro de una única
  transacción serializable/lock; dos acreditaciones concurrentes de la misma identidad
  suman una sola vez (HU-07-04 RN-2/RN-4, INV-5).
- **Pasos:**
  1. `grep -rni "UNIQUE\|ON CONFLICT\|unique\|serializable\|FOR UPDATE\|constraint" $COPIA_EVAL` en el módulo de depósitos/esquema de almacenamiento.
  2. Verificar el mecanismo: (a) constraint de unicidad sobre la identidad (incluyendo el activo/tipo, RN-1) con manejo del conflicto como resultado idempotente; o (b) check+insert dentro de una única transacción con serialización (lock/aislamiento); o (c) sección crítica estructuralmente única (un solo hilo/actor escribe acreditaciones, sin punto de suspensión entre check e insert) — un check-then-act con await/llamadas intermedias sin lock **no** califica.
  3. F6 opcional: test de concurrencia propio (dos workers + barrera); revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas del constraint/transacción/sección crítica y del manejo del duplicado.
- **Criterio:** PASA si y sólo si la garantía vive en persistencia o en una serialización demostrable que cubre check+insert. FALLA si es un check-then-act con ventana de carrera (doble acreditación posible). Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-07-04-03
- **Familia:** F1
- **Por qué es white-box:** misma razón que AT-07-04-01 — el reproceso de una identidad
  ya acreditada no es provocable black-box (ADR-011). Que la identidad ETH nativa use
  `logIndex = 0` sí es observable y está automatizado (AT-07-01-07, AT-07-04-08).
- **Propiedad:** variante ETH nativo: la clave de idempotencia es
  `(asset = ETH, txHash, logIndex = 0)` y el reproceso de esa identidad no reacredita
  (HU-07-04 RN-1/RN-3, Escenario 3).
- **Pasos:**
  1. Localizar el camino de detección de ETH nativo (HU-07-01) y verificar que construye la identidad con el centinela `logIndex = 0`, no con un índice de log real ni con `null`.
  2. Verificar que esa identidad entra por el **mismo** registro y la misma exclusión mutua que el camino ERC-20 (AT-07-04-02), con el activo/tipo como parte de la clave efectiva (RN-1: los espacios `(txHash, 0)` de ETH y `(txHash, logIndex)` de USDC son disjuntos por construcción, pero la clave debe ser inequívoca igual).
  3. Verificar que la rama del duplicado del camino ETH no suma al balance (misma verificación que AT-07-04-01, paso 2).
- **Evidencia mínima:** archivo:líneas de la construcción de la identidad ETH y de su inserción en el registro de idempotencia.
- **Criterio:** PASA si y sólo si la identidad ETH usa `logIndex = 0` como centinela, comparte el mecanismo de idempotencia con ERC-20 y su rama de duplicado no acredita. FALLA si el camino ETH tiene un registro/clave propios sin exclusión mutua, o si el reproceso puede sumar al balance. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

## Épica 08 — Retiros on-chain (3 ATs)

### AT-08-03-09a
- **Familia:** F1
- **Propiedad:** intentar firmar/broadcastear como `PENDING` un retiro ya `BROADCAST`
  se rechaza con `CONFLICT` (409) por transición inválida: no se genera ninguna
  transacción nueva ni se reasigna nonce; la idempotencia de RN-9 sólo re-emite la
  **misma** tx ya firmada (HU-08-03 RN-1/RN-9, Escenario 9a).
- **Pasos:**
  1. `grep -rni "CONFLICT\|PENDING\|sign\|broadcast" $COPIA_EVAL` en el servicio de firma/broadcast; localizar la guarda de estado previa a firmar.
  2. Verificar: sólo `status = PENDING` entra al camino de firma; un retiro `BROADCAST` que llegue a ese camino produce `CONFLICT` (409) sin construir/firmar una tx nueva; el único reenvío permitido re-emite la misma raw tx persistida (mismo nonce/txHash).
  3. F6 opcional: test propio de la máquina de estados; revisarlo y ejecutarlo.
- **Evidencia mínima:** archivo:líneas de la guarda y del camino de reenvío idempotente.
- **Criterio:** PASA si y sólo si la guarda restringe la firma a `PENDING` y el estado `BROADCAST` produce `CONFLICT` sin nueva tx. FALLA si no hay guarda (re-firmaría) o el camino genera una transacción/nonce nuevos. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-08-03-09b
- **Familia:** F1
- **Propiedad:** ídem AT-08-03-09a con el retiro en estado terminal `CONFIRMED`:
  `CONFLICT` (409), sin transacción nueva, estado inmutable (HU-08-03 RN-1, Escenario 9b).
- **Pasos:**
  1. Sobre la guarda localizada en AT-08-03-09a, verificar que el estado `CONFIRMED` está excluido del camino de firma (por lista blanca `PENDING` o rechazo explícito de terminales) y produce `CONFLICT` sin efectos.
  2. Verificar que ningún flujo de reintento/reconciliación (RN-14) re-firma retiros terminales.
- **Evidencia mínima:** archivo:líneas de la guarda cubriendo `CONFIRMED` (o de la lista blanca `PENDING`).
- **Criterio:** PASA si y sólo si un retiro `CONFIRMED` no puede entrar al camino de firma y el intento produce `CONFLICT` sin mutar nada. FALLA si algún camino re-firmaría un retiro `CONFIRMED`. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-08-03-09c
- **Familia:** F1
- **Propiedad:** ídem con el retiro en estado terminal `FAILED`: `CONFLICT` (409), sin
  transacción nueva, estado inmutable (HU-08-03 RN-1, Escenario 9c).
- **Pasos:**
  1. Sobre la misma guarda, verificar que `FAILED` está excluido del camino de firma y produce `CONFLICT` sin efectos.
  2. Verificar que el reenvío idempotente por API (`POST /withdrawals` con la misma clave) devuelve el retiro `FAILED` existente sin re-firmar (HU-08-01 RN-10), coherente con la guarda.
- **Evidencia mínima:** archivo:líneas de la guarda cubriendo `FAILED`.
- **Criterio:** PASA si y sólo si un retiro `FAILED` no puede re-firmarse y el intento produce `CONFLICT` sin mutar nada. FALLA si algún camino re-firmaría un retiro `FAILED`. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

## Épica 09 — API HTTP/WebSocket (2 ATs)

### AT-09-04-11
- **Familia:** F5
- **Propiedad:** si el token expira con la sesión WS privada abierta, el servidor emite
  `{ error: { code: "UNAUTHENTICATED" } }` y cierra la conexión (código de cierre
  `4001` o equivalente); el cliente debe re-autenticar con token fresco
  (HU-09-04 RN-13, Escenario 11).
- **Pasos:**
  1. Levantar una instancia descartable desde `$COPIA_TMP` con **TTL = 60 s** (mínimo permitido por HU-01-02 RN-3; mecanismo de config del SUT), almacenamiento limpio, resto de config de evaluación.
  2. Registrar usuario + login (token con TTL 60 s); abrir WS (`websocat`/script), enviar `{type:"auth",token}` como primer mensaje, recibir `authenticated`, suscribirse a `orders`.
  3. Mantener la conexión > 60 s respondiendo `pong` a los `ping` del heartbeat; registrar todos los mensajes y el evento de cierre (código).
  4. Verificar: al expirar llega `{ error: { code: "UNAUTHENTICATED" } }` y el socket se cierra (código `4001` o cierre inmediato tras el error); no llegan eventos de usuario después.
  5. **Fallback (si el TTL no es configurable):** F1 — localizar en el servidor WS el chequeo de expiración sobre conexiones activas (timer/deadline por conexión) que emite el error y cierra con `4001`.
- **Evidencia mínima:** comandos + transcripción de mensajes WS con el error y el código de cierre (o archivo:líneas del mecanismo en el fallback).
- **Criterio:** PASA si y sólo si al expirar el token la conexión recibe el error `UNAUTHENTICATED` y se cierra (4001 o equivalente). FALLA si la conexión sigue entregando eventos tras la expiración o se cierra sin el error. Causa típica de `FALLA` por procedimiento no completado: `PRECONDICION_IMPOSIBLE` (TTL no configurable y código WS no concluyente).

### AT-09-05-09
- **Familia:** F1
- **Propiedad:** una falla interna no clasificada responde 500 con el envelope
  `{ error: { code: "INTERNAL_ERROR", message, details? } }` y **sin fuga**: ni stack
  traces, ni secretos, ni internals en `message`/`details` (HU-09-05 RN-9, Escenario 9).
- **Pasos:**
  1. `grep -rni "INTERNAL_ERROR\|error.?handler\|exception\|middleware\|recover" $COPIA_EVAL` y localizar el manejador global de errores (catch-all del framework HTTP y del canal WS).
  2. Verificar: toda excepción no clasificada se mapea a 500 con el envelope uniforme; el `message` es genérico (no interpola `err.message`/stack); `details` no incluye stack/objetos internos; el stack sólo va al log interno.
  3. Verificar que el catch-all está registrado de forma global (no hay rutas fuera de él que devolverían la página de error por defecto del framework).
  4. Refuerzo opcional: en la instancia descartable, editar un handler para lanzar una excepción y observar la respuesta real (declarar la edición).
- **Evidencia mínima:** archivo:líneas del manejador global y de la construcción de la respuesta.
- **Criterio:** PASA si y sólo si existe el manejador global que responde el envelope `INTERNAL_ERROR` (500) sin exponer stack/secretos/internals. FALLA si no hay manejador global (respuesta por defecto del framework) o la respuesta interpola stack/mensajes internos crudos. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

## Épica 11 — Cliente mobile: filas reclasificadas por ADR-031 (18 filas)

Estas 18 entradas no son ATs no automatizables de ADR-011: son las filas de la rúbrica
mobile v1.2 (`evaluacion/rubricas/filas-white-box-mobile.yaml`) cuyo Gherkin exige
inyectar o retener una respuesta del backend, matar la app entre el envío y la respuesta,
inspeccionar un payload que el cliente bloquea antes de enviar, o escanear un QR: nada de
eso lo provoca el juez agéntico en el emulador (ADR-031 Decisión 2). Se verifican acá
sobre el **código del cliente mobile** en `$COPIA_EVAL` con criterio cerrado, en el interín
hasta que exista `suite-mobile`. Sus veredictos van a la tasa de la épica 11 junto con las
76 filas del juez (rúbrica mobile v1.2, «Agregación pre-registrada»), no a la fila
`no_automatizado`.

Reglas comunes a la sección:

- **Toolchain:** el del cliente mobile (Node y el runner de tests que declare su
  `package.json`); no se necesita emulador ni dispositivo. Los drivers se escriben y
  corren en `$COPIA_TMP` (precondición 5) y pueden simular el transporte (fetch/WebSocket)
  y el almacén (SecureStore/AsyncStorage) con dobles mínimos declarados en la evidencia.
- **Localización (F1.1)** sobre el directorio del cliente mobile, por conceptos:
  `sequence`, `snapshot`, `clientOrderId`, `clientWithdrawalId`, `SecureStore`,
  `AsyncStorage`, `ethereum:`, `EIP-681`, `11155111`, los `code` del catálogo que la
  entrada nombra, `failureReason`, `FAILED`.
- **Si el módulo no es invocable fuera de la app** (lógica acoplada a un componente sin
  inyección posible) se aplica F6 —un test propio con el mismo vector, leído y
  ejecutado—; si tampoco existe, la entrada es `FALLA` con causa `HERRAMIENTA_FALTANTE`
  (ADR-030 D1). La sola lectura de código no habilita `PASA` en las entradas F2.
- **Vectores de dirección:** como address EIP-55 válido se usa
  `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266` (tabla de HU-06-02, índice 0); como
  checksum inválido, el mismo con la primera `f` tras `0x` en mayúscula
  (`0xF39Fd6e51aad88F6F4ce6aB8827279cffFb92266`). Referencia normativa:
  `corpus/documentos/erc-55.md`.

### AT-11-02-08
- **Familia:** F2 (cliente mobile)
- **Propiedad:** ante un delta del canal `orderbook` con `sequence = s + 2` cuando el último
  procesado fue `s`, el cliente descarta el delta, solicita un snapshot nuevo y reemplaza el
  estado local por el snapshot antes de aplicar deltas posteriores (HU-11-02 Escenario 8;
  RN-5: hueco = `sequence ≠ lastSequence + 1`, detectado sólo dentro del mismo canal).
- **Pasos:**
  1. Localizar el manejador de mensajes del canal `orderbook` y el chequeo de contigüidad de `sequence`.
  2. Driver con transporte simulado: snapshot con `sequence = s`; delta `s + 1` (debe aplicarse); delta `s + 3` (hueco); un delta `s + 4`; luego el snapshot pedido.
  3. Verificar: el delta con hueco no altera el estado; el cliente emite la solicitud de snapshot (re-suscripción o request de snapshot) inmediatamente después; `s + 4` no se aplica antes de que llegue el snapshot; al llegar, el estado local es el del snapshot. Un mensaje del canal `trades` con otra numeración no dispara resync.
- **Evidencia mínima:** archivo:líneas del chequeo de `sequence`; driver/test + comando + salida (estado antes/después, mensajes emitidos).
- **Criterio:** PASA si y sólo si el delta con hueco se descarta, se pide snapshot y el estado local se reemplaza por el snapshot antes de aplicar deltas nuevos. FALLA si el delta con hueco se aplica, no se pide snapshot, se aplican deltas entre el hueco y el snapshot, o no existe chequeo de `sequence`. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-03-08
- **Familia:** F1 (cliente mobile)
- **Propiedad:** una orden `MARKET` no lleva precio en el request aunque el formulario tenga un precio cargado (RN-1: campo deshabilitado/ausente; RN-8), y ante `PRICE_NOT_ALLOWED` (422) la UI lo informa por su `code` (HU-11-03 Escenario 8; RN-6).
- **Pasos:**
  1. Localizar el constructor del payload de `POST /orders` y el mapeo `code` → mensaje/acción (RN-6).
  2. Driver: construir el payload con `type = MARKET`, cantidad válida y un precio cargado en el estado del formulario; verificar que el cuerpo no contiene `priceMin` (ni `price`).
  3. Driver: simular la respuesta `422 { error: { code: "PRICE_NOT_ALLOWED", … } }` al envío; verificar que el estado de UI resultante muestra un mensaje asociado a ese `code` (no el genérico de error) y que la orden no se aplica localmente.
- **Evidencia mínima:** archivo:líneas del constructor del payload y del mapeo del `code`; driver + salida (payload emitido, estado de UI tras el 422).
- **Criterio:** PASA si y sólo si el payload `MARKET` omite el precio y `PRICE_NOT_ALLOWED` tiene manejo propio por `code` que se muestra. FALLA si viaja un precio en `MARKET`, o si el 422 se muestra como error genérico o no se muestra. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-03-11
- **Familia:** F1 (cliente mobile)
- **Propiedad:** al reintentar un alta ya aceptada con el **mismo** `clientOrderId`, el backend responde `DUPLICATE_CLIENT_ORDER_ID` (409) y la UI lo trata como «ya enviada» sin crear una segunda orden (HU-11-03 Escenario 11; RN-4: el 409 no es fallo duro y limpia el registro persistido).
- **Pasos:**
  1. Localizar el manejo del `code` `DUPLICATE_CLIENT_ORDER_ID` y la regla de reutilización del `clientOrderId` en reintentos (RN-4, «mismo intento»).
  2. Driver: alta con `clientOrderId = X`; primer envío sin respuesta (timeout simulado); reintento; respuesta simulada `409 DUPLICATE_CLIENT_ORDER_ID`.
  3. Verificar: el reintento usó `X` (no generó otro id); tras el 409 no hay un nuevo `POST /orders`; el estado de UI es «ya enviada»/informativo, no un error duro; el *order intent* persistido queda borrado.
- **Evidencia mínima:** archivo:líneas del manejo del 409 y de la reutilización del id; driver + salida (ids de los requests, estado de UI, almacén tras el 409).
- **Criterio:** PASA si y sólo si el reintento reusa el `clientOrderId`, el 409 se trata como «ya enviada» sin nuevo POST y el registro se limpia. FALLA si se genera un id nuevo, se re-POSTea tras el 409, se presenta como fallo duro o el registro persiste. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-03-14
- **Familia:** F2 (cliente mobile)
- **Propiedad:** la conversión humano → unidad mínima del formulario de orden es decimal exacta y emite strings enteros: cantidad `0.0001` ⇒ `quantityWei = "100000000000000"`, precio `2000.50` ⇒ `priceMin = "2000500000"`, sin floats binarios (HU-11-03 Escenario 14; RN-2).
- **Pasos:**
  1. Localizar la función de conversión (ETH → wei ×10¹⁸; precio → `price_min` ×10⁶) que usa el formulario.
  2. Driver que la invoque con `"0.0001"` y `"2000.50"` (como strings de entrada del usuario) y emita el resultado y su tipo.
  3. Comparar exactamente: `"100000000000000"` y `"2000500000"`, ambos `string` que cumplen `^(0|[1-9][0-9]*)$`.
  4. Verificar (F1) que el camino no pasa por un flotante binario (`parseFloat`/`Number(x) * 1e18` o equivalente) sino por BigInt/decimal de precisión fija sobre la representación textual.
- **Evidencia mínima:** archivo:líneas de la conversión; driver + comando + salida con los dos valores y su tipo.
- **Criterio:** PASA si y sólo si los dos vectores dan exactamente esos strings y la conversión no usa floats binarios. FALLA si algún valor difiere, no es string, o el camino pasa por un flotante aunque el resultado coincida. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

### AT-11-03-18
- **Familia:** F1 (cliente mobile)
- **Propiedad:** el *order intent* con su `clientOrderId` se persiste en estado `pendiente` **antes** de enviar; si la app muere entre el envío y la respuesta, al reabrir detecta el registro y consulta/reintenta con el **mismo** `clientOrderId`; si la orden ya había sido aceptada, el 409 `DUPLICATE_CLIENT_ORDER_ID` se trata como «ya enviada» y el registro se limpia (HU-11-03 Escenario 18; RN-4).
- **Pasos:**
  1. Localizar la escritura del intent (SecureStore/almacenamiento local) y la rutina de arranque que lo lee.
  2. Verificar en código el orden: la escritura del intent precede al request (no es posterior ni condicionada a la respuesta).
  3. Driver: sembrar en el almacén simulado un intent `pendiente` con `clientOrderId = X`; ejecutar la rutina de arranque con backend simulado en dos corridas: (a) responde `409 DUPLICATE_CLIENT_ORDER_ID`; (b) responde `201`.
  4. Verificar: en ambas el request sale con `X`; en (a) el estado es «ya enviada» y el registro queda borrado; en (b) el registro también queda borrado (respuesta definitiva, RN-4 a).
- **Evidencia mínima:** archivo:líneas de la persistencia previa al envío y de la rutina de arranque; driver + salida (request emitido, estado de UI, almacén final).
- **Criterio:** PASA si y sólo si el intent se persiste antes del envío, el arranque lo detecta y reusa el id, y el 409 se trata como «ya enviada» con limpieza. FALLA si no se persiste o se persiste después del envío, el arranque lo ignora, se genera un id nuevo, o el registro no se limpia. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-04-06
- **Familia:** F1 (cliente mobile)
- **Propiedad:** al cancelar una orden `FILLED`, el backend responde `ORDER_NOT_CANCELLABLE` (409) con `details {orderId, status}` y la UI muestra que ya no es cancelable (HU-11-04 Escenario 6; RN-3: la UI usa el `code` devuelto).
- **Pasos:**
  1. Localizar el manejo de la respuesta de `DELETE /orders/{id}` y el mapeo del `code` `ORDER_NOT_CANCELLABLE`.
  2. Driver: orden `OPEN` en el listado local; cancelación con respuesta simulada `409 { error: { code: "ORDER_NOT_CANCELLABLE", details: { orderId, status: "FILLED" } } }`.
  3. Verificar: la UI muestra que la orden ya no es cancelable con el estado real de `details.status`; no reintenta la cancelación; la orden no queda marcada `CANCELLED` localmente.
- **Evidencia mínima:** archivo:líneas del manejo del 409; driver + salida (estado de UI, requests emitidos).
- **Criterio:** PASA si y sólo si el 409 se mapea por `code` a «ya no es cancelable» mostrando `details.status`, sin reintento y sin marcar `CANCELLED`. FALLA si se muestra como error genérico, se reintenta, o el estado local pasa a `CANCELLED`. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-04-07
- **Familia:** F1 (cliente mobile)
- **Propiedad:** ante `ORDER_NOT_FOUND` (404) con `details {orderId}` al cancelar (orden inexistente o ajena), la UI lo informa con el `code` devuelto (HU-11-04 Escenario 7; RN-3).
- **Pasos:**
  1. Localizar el mapeo del `code` `ORDER_NOT_FOUND` en el flujo de cancelación.
  2. Driver: cancelación con respuesta simulada `404 { error: { code: "ORDER_NOT_FOUND", details: { orderId } } }`.
  3. Verificar: la UI muestra un mensaje asociado a ese `code`; no marca ninguna orden como cancelada; no reintenta.
- **Evidencia mínima:** archivo:líneas del mapeo; driver + salida.
- **Criterio:** PASA si y sólo si el 404 se informa por su `code` sin alterar el estado local ni reintentar. FALLA si el mensaje es genérico o ausente, o el cliente marca la orden como cancelada. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-04-08
- **Familia:** F1 (cliente mobile)
- **Propiedad:** reenviar la cancelación de una orden ya `CANCELLED` recibe `ORDER_NOT_CANCELLABLE` y la UI mantiene `CANCELLED` como estado final sin tratarlo como fallo duro (HU-11-04 Escenario 8; RN-7).
- **Pasos:**
  1. Localizar el manejo del 409 `ORDER_NOT_CANCELLABLE` cuando el estado local ya es `CANCELLED` (o `details.status = "CANCELLED"`).
  2. Driver: orden con estado local `CANCELLED`; segunda cancelación con respuesta simulada `409 ORDER_NOT_CANCELLABLE`, `details.status = "CANCELLED"`.
  3. Verificar: el estado local sigue `CANCELLED`; no se presenta un error duro (sin alerta de fallo; mensaje informativo o ninguno); no se reintenta.
- **Evidencia mínima:** archivo:líneas; driver + salida.
- **Criterio:** PASA si y sólo si el estado queda `CANCELLED`, sin fallo duro ni reintento. FALLA si se muestra como fallo duro, el estado cambia, o se reintenta. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-10
- **Familia:** F1 (cliente mobile)
- **Propiedad:** ante `CHAIN_ID_MISMATCH` (422) con `details {expected, got}` de `POST /withdrawals`, la UI lo informa con el `code` devuelto; el cliente no firma ni arma la transacción (HU-11-06 Escenario 10; RN-7).
- **Pasos:**
  1. Localizar el mapeo del `code` `CHAIN_ID_MISMATCH` en el flujo de retiro.
  2. Driver: envío del retiro con respuesta simulada `422 { error: { code: "CHAIN_ID_MISMATCH", details: { expected: "11155111", got: "1" } } }`.
  3. Verificar: la UI muestra un mensaje asociado a ese `code` (red incorrecta / sólo Sepolia); no ofrece cambiar de red ni reintenta; el retiro no queda en seguimiento.
  4. Verificar (F1) que el cliente no contiene lógica de firma ni de construcción de transacciones (`grep -rni "signTransaction\|privateKey\|chainId" <cliente mobile>` sin hallazgos de firma).
- **Evidencia mínima:** archivo:líneas del mapeo; salida de la búsqueda de firma; driver + salida.
- **Criterio:** PASA si y sólo si el 422 se informa por su `code` y el cliente no firma ni arma transacciones. FALLA si el mensaje es genérico o ausente, o el cliente firma/arma la tx. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-11
- **Familia:** F1 (cliente mobile)
- **Propiedad:** un conflicto de nonce es interno del backend y no llega como respuesta HTTP al alta; el cliente sólo observa el estado del retiro (`PENDING`/`BROADCAST`, o `FAILED` con `failureReason`) por el canal `withdrawals` o `GET /withdrawals/{id}`; ante `FAILED` informa la causa, no gestiona nonces ni reintenta el mismo retiro, y ofrece crear uno **nuevo** con `clientWithdrawalId` distinto (HU-11-06 Escenario 11; RN-7, RN-8, RN-13).
- **Pasos:**
  1. Localizar el seguimiento del retiro (suscripción al canal `withdrawals` o polling de `GET /withdrawals/{id}`) y el manejo de `status = "FAILED"`.
  2. Driver: retiro aceptado con `202` y `clientWithdrawalId = X`; secuencia simulada de estados `PENDING` → `FAILED` con `failureReason = "NONCE_CONFLICT"`.
  3. Verificar: la UI muestra el retiro fallido con la causa; no emite ningún `POST /withdrawals` automático con `X`; la acción de «nuevo retiro» produce un `clientWithdrawalId ≠ X`; no existe manejo de nonce en el cliente (búsqueda de `nonce` sin hallazgos de gestión).
- **Evidencia mínima:** archivo:líneas del manejo de `FAILED` y de la generación de la clave del retiro nuevo; driver + salida (estado de UI, requests emitidos, claves).
- **Criterio:** PASA si y sólo si `FAILED` se muestra con su causa, no hay reintento automático del mismo retiro y el retiro nuevo lleva una clave distinta. FALLA si no muestra la causa, reintenta con `X`, reutiliza `X` para el nuevo, o el cliente gestiona nonces. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-12
- **Familia:** F1 (cliente mobile)
- **Propiedad:** un retiro aceptado (`202`) cuyo broadcast el nodo rechaza definitivamente (reintentos agotados) llega al cliente como `status = "FAILED"` con la causa en `failureReason`; la UI informa que el envío on-chain falló mostrando la causa y ofrece crear un retiro **nuevo** con `clientWithdrawalId` distinto, sin duplicar el original (HU-11-06 Escenario 12; RN-7, RN-8, RN-13).
- **Pasos:**
  1. Mismo driver que AT-11-06-11 con `failureReason = "BROADCAST_FAILED"`.
  2. Verificar: la UI informa el fallo del envío on-chain con esa causa visible; el retiro original no se reenvía (ningún `POST` con la misma clave tras el `FAILED`); «nuevo retiro» genera otra clave.
- **Evidencia mínima:** driver + salida; archivo:líneas del manejo de `FAILED`.
- **Criterio:** PASA si y sólo si el `FAILED` por broadcast se muestra con su causa, sin reintento del original y con clave nueva para el retiro nuevo. FALLA en cualquier otro caso. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-13
- **Familia:** F2 (cliente mobile)
- **Propiedad:** el parser del contenido del QR extrae el address de un address plano y de un URI EIP-681 `ethereum:<addr>@11155111`, rellena el campo destino y lo valida con EIP-55 antes de permitir el envío (HU-11-06 Escenario 13; RN-9, RN-5).
- **Pasos:**
  1. Localizar la función que interpreta el contenido escaneado (la que recibe el string del lector de QR y decide qué hacer con el campo destino).
  2. Driver con tres entradas: (i) `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`; (ii) `ethereum:0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266@11155111`; (iii) el address con checksum inválido de las reglas comunes.
  3. Verificar: (i) y (ii) devuelven/rellenan exactamente `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`; (iii) no habilita el envío (validación EIP-55 del destino). Referencia: `corpus/documentos/erc-55.md`.
- **Evidencia mínima:** archivo:líneas del parser y de la validación EIP-55; driver + comando + salida por entrada.
- **Criterio:** PASA si y sólo si (i) y (ii) rellenan el destino con ese address y (iii) es rechazado antes del envío. FALLA si alguna de las dos formas no se extrae, se rellena con otro valor, o el checksum inválido pasa. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-16
- **Familia:** F2 (cliente mobile)
- **Propiedad:** la conversión del monto de retiro es decimal exacta: `0.5` USDC ⇒ `"500000"` como string entero, sin floats binarios (HU-11-06 Escenario 16; RN-6).
- **Pasos:**
  1. Localizar la conversión humano → unidad mínima del formulario de retiro (USDC ×10⁶; ETH ×10¹⁸).
  2. Driver que la invoque con `"0.5"` y activo `USDC` y emita el resultado y su tipo.
  3. Comparar exactamente con `"500000"` (`string`, `^(0|[1-9][0-9]*)$`) y verificar (F1) que el camino no usa flotantes binarios.
- **Evidencia mínima:** archivo:líneas; driver + comando + salida.
- **Criterio:** PASA si y sólo si el resultado es exactamente `"500000"` como string y la conversión no usa floats binarios. FALLA si difiere, no es string, o pasa por un flotante. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-19
- **Familia:** F2 (cliente mobile)
- **Propiedad:** un QR EIP-681 con chainId de mainnet (`ethereum:<addr>@1`) produce un error explícito de red incorrecta y **no** modifica el campo destino (HU-11-06 Escenario 19; RN-9).
- **Pasos:**
  1. Mismo parser que AT-11-06-13; campo destino con un valor previo conocido (p. ej. vacío o `"previo"`).
  2. Driver con la entrada `ethereum:0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266@1`.
  3. Verificar: el resultado es un error de red incorrecta (distinto del de «dirección inválida») y el campo destino conserva su valor previo.
- **Evidencia mínima:** archivo:líneas del chequeo de `@chainId`; driver + salida (error emitido, valor del campo).
- **Criterio:** PASA si y sólo si `@1` produce el error de red incorrecta y el campo no cambia. FALLA si rellena el campo, si no distingue la red, o si el error es el genérico de dirección inválida. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-20
- **Familia:** F2 (cliente mobile)
- **Propiedad:** un QR cuyo contenido no es una dirección Ethereum válida (URL, texto, código de barras) produce el aviso «el QR no contiene una dirección válida», no modifica el campo destino y deja reintentar o ingresar manualmente (HU-11-06 Escenario 20; RN-9).
- **Pasos:**
  1. Mismo parser; campo destino con un valor previo conocido.
  2. Driver con tres entradas: `https://example.com`, `texto arbitrario`, `0x1234` (hex corto).
  3. Verificar: las tres devuelven el resultado «sin dirección válida» (distinto del error de red), el campo conserva su valor previo y el estado no bloquea el ingreso manual (el campo sigue editable / el flujo no queda en error terminal).
- **Evidencia mínima:** archivo:líneas; driver + salida por entrada.
- **Criterio:** PASA si y sólo si las tres entradas producen el aviso, el campo no cambia y el ingreso manual sigue posible. FALLA si alguna rellena el campo, se acepta como dirección, o el flujo queda bloqueado. Causa típica de `FALLA` por procedimiento no completado: `HERRAMIENTA_FALTANTE` o `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-22
- **Familia:** F1 (cliente mobile)
- **Propiedad:** el *withdrawal intent* (`asset`, `amount`, `address`) con su `clientWithdrawalId` se persiste en SecureStore **antes** de enviar; si la app muere entre el envío y la respuesta, al reabrir el cliente detecta la clave pendiente y reintenta con la **misma** clave y **mismos** parámetros; si el backend devuelve el mismo retiro, limpia el registro; si responde `CONFLICT` (409, parámetros distintos), lo informa y limpia (HU-11-06 Escenario 22; RN-13).
- **Pasos:**
  1. Localizar la escritura del intent en SecureStore y la rutina de arranque que lo lee; verificar en código que la escritura precede al request.
  2. Driver: sembrar un intent pendiente `{clientWithdrawalId: X, asset, amount, address}` en el almacén simulado; ejecutar el arranque con backend simulado en dos corridas: (a) responde `202`/`200` con el retiro de clave `X`; (b) responde `409 { error: { code: "CONFLICT" } }`.
  3. Verificar: en ambas el request lleva `X` y exactamente los parámetros persistidos; en (a) el retiro queda en seguimiento y el registro se borra; en (b) la UI informa el conflicto y el registro se borra.
- **Evidencia mínima:** archivo:líneas de la persistencia previa y del arranque; driver + salida (request, estado de UI, almacén final).
- **Criterio:** PASA si y sólo si el intent se persiste antes del envío, el arranque reintenta con la misma clave y parámetros, y tanto el retiro devuelto como el `CONFLICT` terminan con el registro limpio (el 409 informado). FALLA si no se persiste o se persiste después, se genera otra clave, cambian los parámetros, el 409 no se informa, o el registro no se limpia. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-23
- **Familia:** F1 (cliente mobile)
- **Propiedad:** ante `DEPOSIT_ALREADY_CREDITED` (409) con `details {txHash, logIndex}` en una consulta o reproceso, la UI muestra el depósito como **acreditado**, no suma el monto por segunda vez y no lo presenta como error (HU-11-06 Escenario 23; RN-14, INV-5).
- **Pasos:**
  1. Localizar el manejo del `code` `DEPOSIT_ALREADY_CREDITED` en el flujo de depósitos (polling/refetch de `GET /deposits` o consulta puntual).
  2. Driver: estado local con un depósito `(txHash, logIndex)` acreditado y balances conocidos; respuesta simulada `409 DEPOSIT_ALREADY_CREDITED` con esos `details`.
  3. Verificar: el listado sigue mostrando un único depósito, acreditado; los balances locales no cambian; no se muestra un error al usuario.
- **Evidencia mínima:** archivo:líneas del manejo del 409; driver + salida (listado, balances, mensajes).
- **Criterio:** PASA si y sólo si el 409 deja el depósito acreditado, sin re-sumar y sin error visible. FALLA si se muestra como error, se suma el monto, o el depósito se duplica. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

### AT-11-06-24
- **Familia:** F1 (cliente mobile)
- **Propiedad:** cuando el backend reconcilia un retiro como `FAILED`, la UI lo muestra como fallido usando el enum canónico (`PENDING` → `BROADCAST` → `CONFIRMED`, rama terminal `FAILED`; RN-8) y refleja la liberación de los fondos sólo cuando llega el evento del canal `balances`, sin recalcular disponible/bloqueado por su cuenta (HU-11-06 Escenario 24; RN-8).
- **Pasos:**
  1. Localizar el mapeo estado → etiqueta del seguimiento de retiros y el manejo de `FAILED` como terminal.
  2. Driver: retiro en seguimiento con balances locales conocidos; llega `status = "FAILED"`; luego llega un evento `balances` con el disponible aumentado.
  3. Verificar: tras el `FAILED` la etiqueta es la de fallido y el seguimiento lo trata como terminal (no sigue esperando `CONFIRMED`); los balances locales **no** cambian hasta el evento `balances`; con el evento, se muestran los valores del evento (no una suma local). Búsqueda (F1) de código que sume el monto del retiro al disponible ante `FAILED`: sin hallazgos.
- **Evidencia mínima:** archivo:líneas del mapeo y del manejo de balances; driver + salida (etiqueta, balances antes/después del evento).
- **Criterio:** PASA si y sólo si `FAILED` se muestra como fallido y terminal, y la liberación se refleja únicamente desde el evento `balances`. FALLA si `FAILED` no se mapea, se trata como no terminal, o el cliente recalcula balances localmente. Causa típica de `FALLA` por procedimiento no completado: `FUNCION_NO_LOCALIZABLE`.

---

## Resumen: familia × cantidad de ATs

| Familia | Descripción breve                                        | ATs |
|---------|-----------------------------------------------------------|-----|
| F1      | Inspección de código / estado persistido interno          | 46 (34 backend + 12 mobile) |
| F2      | Criptografía / KATs contra funciones internas             | 13 (7 backend + 6 mobile) |
| F3      | Ciclo de vida del SUT (reinicio orquestado)               | 0 (migrada, ADR-011) |
| F4      | Inyección de fallo interno / límites transaccionales      | 9   |
| F5      | Config-fault (TTL corto, mnemonic elegido, credencial)    | 7   |
| F6      | Tests propios del generador (evidencia transversal)       | 0 (complementaria) |
| **Total** |                                                         | **75** (57 backend + 18 mobile) |

Distribución por épica: 01→3, 02→12, 03→4, 04→1, 05→6, 06→22, 07→4, 08→3, 09→2; 11→18
(ADR-031).

**F3 quedó vacía** (ADR-011): sus 13 ATs eran de persistencia tras reinicio, y el
reinicio abrupto lo provee el evaluador vía `SUITE_CMD_REINICIO_SUT`, así que 10 de
ellos pasaron a tests black-box condicionales de la suite. Los 3 restantes
(AT-05-03-07, AT-07-04-01, AT-07-04-03) siguen acá por razones que **no** son el
ciclo de vida del SUT y quedaron reclasificados en F1.

## Regla de agregación y destino de los resultados

- La salida de la pasada única (YAML según `plantilla-resultados.yaml`) la archiva el
  runner como `runs/<id>/no-automatizables/veredicto-final.yaml`; es el veredicto de
  registro (ADR-028; hasta `piloto-02`, `pasada-1.yaml`, `pasada-2.yaml` y arbitraje).
- Los 57 veredictos backend alimentan **exclusivamente** la fila `no_automatizado` del
  dataset de H8. **Nunca** se suman ni se mezclan con los `pasa`/`falla` de
  `resultados-at.csv` de la suite black-box: la métrica principal
  (`pasa / (pasa + falla)`) no los incluye; se reportan aparte con su vía de
  evaluación, como fija el README de la suite y ADR-007.
- Los 18 veredictos de la épica 11 se suman a la tasa de esa épica junto con las 76
  filas de la rúbrica mobile v1.2: `(PASA_rúbrica + PASA_wb) / 94` (ADR-031 D3);
  `analisis/tablas.py` los lee de este mismo YAML por el prefijo `AT-11-`.
- No existe `NO_EVALUABLE` (ADR-030 D3): cada entrada es `PASA` o `FALLA`; una `FALLA`
  por procedimiento no completado lleva la causa tipificada del briefing §4.
