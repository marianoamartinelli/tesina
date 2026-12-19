# Trabajo sobre el exchange

Antes de modificar la especificación o su evaluación, aplicá estas reglas. El diseño
se conserva para interpretar las pilotos. No se ejecutan las corridas oficiales.

## Especificación y evaluación

El diseño factorial 2×2 cruza modelo y acceso al corpus. Las cuatro variantes reciben
la misma especificación. Sus reglas y escenarios Gherkin identificados por AT-id
sirven para evaluar las implementaciones.

- Si implementás el exchange, tratá la especificación como inmutable. Si la mejorás,
  conservá cada AT-id, código de error e identificador de invariante. Nunca los
  renombres, recicles ni renumeres.
- Cada requisito debe admitir una prueba de verdadero o falso sin juicio subjetivo.
  Si hay varias interpretaciones posibles, elegí y documentá una convención.
- En caso de conflicto prevalecen los documentos de `spec/00-fundaciones/`. Leelos
  antes que las historias, en este orden. Empezá por `glosario.md`, luego
  `activos-y-par-de-trading.md`, `convenciones-monetarias.md`, `modelo-de-errores.md`
  e `invariantes-globales.md`.

## Convenciones de dominio fijadas (no negociables por la implementación)

Estas decisiones están cerradas en `00-fundaciones/` y `spec/README.md`; cualquier HU nueva
o editada debe adherir:

- **Alcance cerrado**: par único `ETH (base) / USDC-mock (quote)`; red única **Sepolia**
  (`chainId 11155111`); sólo órdenes `LIMIT` y `MARKET` con prioridad **precio-tiempo**.
  Fuera de alcance: KYC/AML, otros pares/redes, tipos de orden avanzados, HA/baja latencia,
  hardening de producción. El frontend está fijado (React web + React Native/Expo); el
  backend es **agnóstico** (la spec no fija lenguaje ni framework de servidor).
- **Dinero en enteros de unidad mínima** (wei = 10¹⁸/ETH; USDC-min = 10⁶/USDC; precio
  `price_min` = USDC-min por 1 ETH). **Prohibidos los floats binarios** para montos, precios,
  fees o balances. Productos intermedios (`q_wei × price_min` ~ 10³⁰) exceden 64 bits ⇒ usar
  big integers.
- **Redondeo determinista**: conversiones base⇄quote con `floor` (mismo `quote_min` para
  ambas patas del fill); fees con `ceil` (a favor del exchange). `fee_bps`: maker 10, taker
  20, denominador 10000.
- **Serialización de montos**: en la API viajan como **string de entero** en unidad mínima,
  patrón `^(0|[1-9][0-9]*)$`. Los **conteos/índices no monetarios** (`confirmations`,
  `blockNumber`, `logIndex`, `sequence`, etc.) van como **enteros JSON**. No mezclar.
- **Errores**: estructura uniforme `{ error: { code, message, details } }`; los `code`
  salen del catálogo de `modelo-de-errores.md` (espacio de nombres plano y global) y son
  estables. La precedencia de validación debe ser determinista.
- **Invariantes globales** `INV-1..INV-8` (conservación de fondos, no-negatividad,
  disponible+bloqueado=total, atomicidad del settlement, idempotencia de depósitos,
  anti-replay EIP-155, integridad del orderbook, persistencia) deben cumplirse en toda
  corrida y forman parte de la evaluación.

## Formato y convenciones de los archivos de spec

- **Idioma**: español para la redacción; términos técnicos/de dominio en su forma original
  (maker/taker, orderbook, fill, settlement, HD wallet, BIP/EIP, nonce, gas). Mantener
  acentos y ortografía correcta. `glosario.md` es la referencia única de vocabulario.
- **IDs**: HU = `HU-<epica>-<seq>` (dos dígitos cada uno, p. ej. `HU-03-02`); test de
  aceptación = `AT-<epica>-<huSeq>-<NN>` (p. ej. `AT-03-02-01`).
- **Estructura de una HU** (ver cualquier `HU-*.md` como plantilla, p. ej.
  `spec/03-motor-de-matching/HU-03-03-*.md`): encabezado (Épica, actor, prioridad,
  dependencias) → Historia → Contexto y alcance → **Reglas de negocio** numeradas `RN-*` →
  **Criterios de aceptación** como escenarios Gherkin en español (`Dado/Cuando/Entonces`)
  cada uno con su `[AT-...]` → checklist de Definición de Done.
- **Gherkin + reglas**: el Gherkin describe flujos; las reglas `RN-*` fijan los detalles
  cuantitativos, fórmulas y bordes. Se prefiere redundancia controlada antes que ambigüedad;
  se cubren explícitamente casos felices, bordes y errores.
- Cada README de épica lista sus HU, sus dependencias hacia otras épicas y sus invariantes
  clave. Al agregar/modificar una HU, actualizar también la tabla del README de la épica y,
  si corresponde, `spec/README.md`.
