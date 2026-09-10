# ADR-029 — Custodia agrupada, hot wallet única y observable, gas y fees: lo que la spec no fija y las RN que lo fijarían en `spec-v1.3`

- **Estado:** **Aceptado** (decidido por el tesista el 2026-09-09; aplicado en `spec-v1.3`)
- **Fecha:** 2026-09-09
- **Contexto:** ventana H6, con `piloto-02a` (A) y `piloto-02b` (B) evaluadas. Sale del
  pedido del tesista del 2026-09-09: «el sistema de B no tiene una billetera propia del
  exchange; suena a que el requerimiento quedó vago». La spec está congelada en
  `spec-v1.2` y **no se edita acá**; ADR-030 (propuesto, por otro motivo) reabre la spec a
  `spec-v1.3` bajo las reglas de
  [ADR-006](ADR-006-reapertura-controlada-spec-v1.1.md); este ADR propone qué sumar a esa
  misma reapertura. No enmienda ningún ADR aceptado.

## Contexto

### Qué fija la spec y qué no (citas)

**a. Desde qué dirección sale un retiro.** La spec nombra una emisora pero no la define.

- `spec/08-retiros-on-chain/HU-08-03-firma-eip155-y-broadcast.md`, «Contexto y alcance»:
  «Supuesto: las transacciones salientes se firman con la clave de una **dirección
  emisora** (hot wallet) controlada por el exchange, derivada por la épica 06 según
  BIP-44 (`m / 44' / 60' / account' / change / address_index` …)». RN-7: «se firma con
  la clave privada de la **dirección emisora** del exchange, provista por la épica 06».
- `spec/00-fundaciones/glosario.md` no tiene entrada «hot wallet» ni «emisora»; sólo
  «Nonce: contador … **por dirección emisora**».
- La épica 06 deriva únicamente direcciones de depósito por cuenta
  (`spec/06-wallet-hd-y-direcciones/README.md`: «`m / 44' / 60' / 0' / 0 / address_index`
  … El índice por usuario es `address_index`») y declara fuera de alcance «Múltiples
  redes, múltiples wallets». Ninguna RN de 06 deriva una dirección del exchange.
- Ninguna RN prohíbe que la emisora sea una dirección de depósito asignada, ni fija su
  path, ni la expone: `HU-09-01` no tiene endpoint para ella. `HU-08-03 RN-14` dice «para
  cada dirección emisora», admitiendo varias.

Tres lecturas caben en ese texto: (i) una EOA del mismo seed fuera del árbol de depósitos
(A: `m/44'/60'/1'/0/0`); (ii) el índice 0 del árbol de depósitos (B: `hot_wallet_index = 0`,
que es también la dirección de depósito de la primera cuenta); (iii) firmar desde la
dirección de depósito de cada usuario. Sólo (iii) contradice la spec, y por dos vías:
`HU-08-03 RN-13` («ETH **real** … independiente de los balances internos de los usuarios»)
y `HU-08-01` (cualquier cuenta con `disponible` suficiente retira: quien compró ETH con USDC
tiene `disponible(ETH) > 0` y 0 ETH en su dirección de depósito). Es decir, la spec
**presupone custodia agrupada** (los balances internos son derechos sobre un pool, no sobre
la dirección propia) y nunca lo dice.

**b. Quién paga el gas y qué es `fee_red`.** Esto sí está fijado y es consistente.

- On-chain lo paga la emisora con ETH ajeno al ledger: `README` de 08, «Supuesto
  operacional»: «El gas on-chain lo paga la **dirección emisora** (hot wallet) con su ETH
  **real** en Sepolia … Se **asume** que la emisora siempre tiene ETH on-chain suficiente
  … (operación/recarga de la hot wallet **fuera de alcance**)». `HU-08-05 RN-2`: «gas
  pagado en ETH por la dirección emisora del exchange».
- Contablemente lo paga el usuario: `HU-08-01 RN-8` («`fee_red_wei = gas_limit ×
  gas_price_wei` … se persiste como **snapshot**»), `HU-08-02 RN-1` (se bloquea en ETH,
  también para retiros USDC), `README` §Previsión («La previsión es un **límite superior**
  exacto»), `HU-08-04 RN-3` (al confirmar se consume `gas_usado_wei` y se libera
  `fee_red_wei − gas_usado_wei`), `README` §Política de fee («**no** se cobra una fee de
  exchange por retiro»).
- El gas consumido sale del sistema, no va a `EX`: `spec/02-balances-y-ledger/README.md`
  §5.1: «El gas consumido integra los `retiros_confirmados(A)` de INV-1 y **no** se carga a
  `EX`». `INV-1` lo contempla con una condición que sobra: «(incluidas las fees on-chain
  … **si se modelan**)»; se modelan.
- Gas real distinto de la previsión: cubierto por AT-08-04-02 (sobrante liberado),
  AT-08-04-05 y AT-08-05-05 (revert: el gas se consume igual).

**c. A dónde van las fees maker/taker.** Definido: a la cuenta interna `EX`, sin dirección
on-chain (`glosario.md` «Cuenta de fees del exchange … identificador `EX`»; `02/README.md`
§5.1 «cuentas técnicas … `bucket = AVAILABLE`»; `HU-05-02 RN-7`; fórmula de `INV-1`).
Falta sólo decir que `EX` no tiene dirección on-chain ni flujo de retiro (fuera de alcance).

**d. Barrido y fondeo.** No hay barrido: `sweep`/`barrido` aparecen sólo en el matching
(AT-05-01-05, AT-05-03-03). Los depósitos quedan en la dirección derivada (`HU-07-01 RN-1`
detecta por `T.to`; ninguna HU mueve fondos después). La emisora sólo tiene lo que alguien
le pone: la spec asume ETH y no dice nada del **USDC** que un retiro USDC necesita en ella
(`HU-08-04 RN-2`: `Transfer(from = emisora, …)`). Ninguna implementación puede pagar un
retiro con lo que la spec le da; el fondeo externo es parte inevitable del entorno, y la
spec lo llama «fuera de alcance» sin fijar quién, cuánto ni cómo se observa.

**e. Contrato de evaluación.** `evaluacion/suite-at/entorno/README.md` §«Hot wallet» asume
una emisora única, descubrible con un retiro sonda, y clasifica `from == dirección de
depósito del usuario sonda ⇒ SIN_HOT_WALLET` (`sonda-emisora.py`). Ese criterio es falso
bajo la lectura (ii). Además escribe «1 000 000 USDC-min» donde el comando
(`fondear.py … --usdc 1000000`) mintea 1 000 000 USDC (10¹² USDC-min), y nada verifica el
saldo de la emisora antes de correr la suite.

### Lo que pasó en piloto-02 (medido el 2026-09-09)

`resultados-at.csv` tiene la columna `detalle` vacía y `suite.out` no se versiona
(`*.out` en `.gitignore`). La evidencia sale de las bases del SUT, del código de cada
satélite y del anvil de cada celda.

**B (`piloto-02b`).** `exchange/onchain_withdrawals.py` construye
`WithdrawalService(…, hot_wallet_index: int = 0)` y firma con
`self.wallet.derive(self.hot_wallet_index)` (líneas 62 y 184): **hay una emisora única**,
el índice 0 del árbol `m/44'/60'/0'/0/i`, que es también la dirección de depósito de la
primera cuenta. En `tesina-runs/piloto-02b/eval-data/exchange.db`: 88 retiros, 86 con
`sender_address`, todos `0x1aE72fa7…3EC60` = `deposit_addresses.address_index = 0` = cuenta
`sonda.emisora.…@tesina.local`. La sonda vio `from == su propia dirección de depósito`,
dijo `SIN_HOT_WALLET` (H4-06) y la emisora no se fondeó: su único ETH fue el resto del
depósito de 0,003 ETH de la sonda. Ventana de la corrida válida (02:16–03:03 -03,
INT-06): 46 `BROADCAST_FAILED` (26 ETH, 20 USDC), 6 `DROPPED`, 1 `USER_CANCELLED`,
**0 `CONFIRMED`**.

**A (`piloto-02a`).** Hot wallet `m/44'/60'/1'/0/0` (`HD_HOT_WALLET_PATH`, README del
satélite), `0xe9d95cb7…cc9a`, descubierta por sonda y «fondeada» (INT-07). Ventana válida
(06:18–07:05 -03): ETH 41 `CONFIRMED`; USDC 20 retiros y **0 `CONFIRMED`**: 16
`TX_REVERTED` con 24 372 o 24 384 gas, 3 con 22 520 (los stubs de sabotaje de AT-08-05-05,
AT-08-05-10 y AT-08-04-11), 1 `TX_DROPPED`. `debug_traceCall` de `transfer(…, 25 USDC)`
desde una cuenta sin saldo, en el mismo anvil: `failed: true, gas: 24372`, revert
`insufficient balance`. La emisora de A **no tenía USDC durante la suite** (hoy tiene
2 999 991,5 USDC y nonce 97: se fondeó después). Las 3 fallas de A en ep08 son exactamente
los tres tests que exigen un `transfer` exitoso; los demás tests USDC pasan porque esperan
`FAILED` o sólo inspeccionan la transacción en `BROADCAST`.

### Clasificación de las fallas

| Celda / grupo | Fallas | Clase | Detalle |
|---|---|---|---|
| B, ep08 | 31 | **3** — el test asume una emisora fondeada; el entorno no la fondeó | Los 31 tests necesitan al menos un `BROADCAST` o `CONFIRMED` real (AT-08-01-12b; AT-08-03-01..-08; AT-08-04-01..-12; AT-08-05-01, -02, -05..-10). Con ~0,0016 ETH y 0 USDC en la emisora, ninguno podía pasar. |
| B, ep08 (de los 31) | 6 | **1** latente — B viola una regla explícita | `failureReason` `DROPPED`/`REVERTED` en vez de `TX_DROPPED`/`TX_REVERTED` (`HU-09-01 RN-18`); AT-08-04-05, -08b, -11 y AT-08-05-05, -06, -10 fallarían aun con fondeo. |
| B, diseño | — | **2** — la spec admite la lectura | Emisora = índice 0 del árbol de depósitos. La spec no lo prohíbe, pero todo ETH/USDC que se le envíe se acredita como depósito de la cuenta del índice 0 (`HU-07-01 RN-1`, `HU-07-02 RN-4`): la reserva del exchange queda retirable por un usuario. |
| B, ep07 | 14 | fuera de (a)–(d) | Ningún test de ep07 toca la emisora (reorgs, reproceso, `to = null`, atribución, checkpoint/reinicio). Causa no registrada; no es de este ADR. |
| A, ep08 | 3 | **3** — el entorno no fondeó USDC | AT-08-04-02, AT-08-05-01, AT-08-05-07. |
| A, ep09 | 1 | fuera de (a)–(d) | AT-09-04-02 (WS privado sin token). |

Conteo pedido: clase 1 = 0 directas (6 latentes en B); clase 2 = 0 fallas (es la clase del
diseño de B); clase 3 = 34 (31 de B + 3 de A); fuera de la pregunta = 15 (14 ep07 de B +
1 ep09 de A). Nadie implementó la lectura (iii); H4-06 la infirió de una sonda mal
discriminada. Las cifras de ep08 de las dos celdas de piloto-02 miden el entorno, no la
implementación.

## Decisión (propuesta)

Sumar a la reapertura de ADR-030 las siguientes RN, con AT-ids, códigos de error e
`INV-*` intactos. Toda redacción abajo es texto normativo propuesto, en el estilo de las HU.

**D1 — Glosario (`00-fundaciones/glosario.md`, sección On-chain / wallet), dos entradas nuevas.**

> - **Custodia agrupada (pooled custody):** los balances internos son derechos sobre el
>   conjunto de fondos que el exchange controla on-chain (todas las direcciones de depósito
>   más la hot wallet), no sobre la dirección de depósito propia. Un retiro se paga desde
>   la hot wallet, cualquiera sea la dirección por la que entraron los fondos.
> - **Hot wallet (dirección emisora):** la **única** EOA desde la que el exchange firma y
>   emite retiros (ETH y USDC). Se deriva del mismo seed que las direcciones de depósito,
>   en un path disjunto del de éstas (HU-06-05). No es dirección de depósito de ninguna
>   cuenta. Su saldo on-chain (ETH para gas y principal, USDC para principal) es **reserva
>   operativa** del exchange: no forma parte del ledger ni de INV-1, y su recarga es una
>   operación externa a la API (ver épica 08).

**D2 — Épica 06, HU nueva `HU-06-05 — Dirección emisora del exchange (hot wallet)`.**
Actor: Sistema; dependencias: HU-06-01, HU-06-02; consumida por 07 y 08.

> 1. **RN-1 (path fijo):** la hot wallet se deriva del seed de HU-06-01 con el path
>    `m / 44' / 60' / 0' / 1 / 0` (BIP-44: `change = 1`, cadena interna; `address_index = 0`),
>    con la misma función de derivación de HU-06-02. No existe otra dirección emisora.
> 2. **RN-2 (disjunción con los depósitos):** el path de RN-1 está fuera de la cadena externa
>    `m/44'/60'/0'/0/i` de HU-06-03; la hot wallet **nunca** figura en el mapeo cuenta →
>    `address_index` ni se devuelve por `GET /api/v1/deposit-address`.
> 3. **RN-3 (known-answer test):** para `MNEMONIC_HARDHAT` con passphrase vacía, la hot wallet
>    es `0x4b39F7b0624b9dB86AD293686bc38B903142dbBc`.
> 4. **RN-4 (consulta pública):** `GET /api/v1/hot-wallet` (sin autenticación, misma política
>    que `/market/*`) devuelve `{ address, derivationPath, chainId }` con `address` en checksum
>    EIP-55, `derivationPath = "m/44'/60'/0'/1/0"` y `chainId = "11155111"` (string, como en
>    HU-06-04). Es la única superficie que expone la emisora; nunca expone clave privada,
>    seed ni mnemonic (HU-06-01 RN-5).
> 5. **RN-5 (estabilidad):** la dirección es la misma en toda la vida del despliegue y tras
>    reinicios (INV-8); el smoke test de integridad de HU-06-01 RN-10 la incluye.
> 6. **RN-6 (transferencias entrantes):** una transferencia de ETH o USDC hacia la hot wallet
>    **no** es un depósito de ningún usuario y no genera asiento (`HU-07-01 RN-7`,
>    `HU-07-02 RN-11`): es recarga de la reserva operativa.

Escenarios propuestos (AT-ids nuevos, no reutilizados): AT-06-05-01 KAT de RN-3;
AT-06-05-02 `GET /hot-wallet` con el esquema de RN-4 y `address ∉` direcciones de depósito
de N cuentas; AT-06-05-03 misma dirección tras reinicio; AT-06-05-04 un depósito a la hot
wallet no acredita a nadie (con centinela, como AT-07-01-06); AT-06-05-05 sin campos
secretos en la respuesta.

*Alternativa considerada:* `m/44'/60'/1'/0/0` (la elección de A; KAT
`0x8C8d35429F74ec245F8Ef2f4Fd1e551cFF97d650`). Se prefiere `change = 1` porque queda bajo la
misma `account'` y es el uso que BIP-44 da a la cadena interna. Ambos KAT se calcularon con
`ethers` v6 sobre `MNEMONIC_HARDHAT`, reproduciendo antes los dos vectores ya publicados en
HU-06-02 (índices 0 y 1); al reabrir, verificarlos con una segunda implementación.

**D3 — Épica 07.** `HU-07-01 RN-7` y `HU-07-02 RN-11`: tras «no asignada a ninguna cuenta»,
agregar «(en particular, la hot wallet de HU-06-05)». AT-07-01-06 y AT-07-02-09 pueden usar
la hot wallet real como la dirección «controlada pero no asignada»; el criterio no cambia.

**D4 — Épica 08.** Reemplazar en el `README` el bloque «Supuesto operacional — ETH on-chain
de la dirección emisora» por:

> **Modelo de custodia y fondeo (custodia agrupada).** Todo retiro se firma y emite desde
> la hot wallet de HU-06-05, cualquiera sea la cuenta que retira. La hot wallet paga con su
> saldo on-chain el principal (ETH o USDC) y el gas (ETH); ese saldo es reserva operativa
> fuera del ledger. **No hay barrido:** los depósitos permanecen en las direcciones de
> depósito. La recarga de la hot wallet es una operación del operador externa a la API
> (transferencia on-chain a la dirección de `GET /api/v1/hot-wallet`); la spec no fija monto
> ni frecuencia. Si el nodo rechaza el broadcast por saldo insuficiente de la hot wallet, el
> caso es `BROADCAST_FAILED` (HU-08-03 RN-8): el retiro queda `PENDING` y, agotados
> `MAX_BROADCAST_RETRIES`, transiciona a `FAILED`. Un `transfer` ERC-20 que revierte por USDC
> insuficiente en la hot wallet es `TX_REVERTED` (HU-08-04 RN-5): el gas se consume y el
> principal se reacredita.

Y en las HU:

> - `HU-08-03`, «Contexto y alcance» y RN-7: «dirección emisora» pasa a «la hot wallet
>   (HU-06-05)», en singular. RN-13 se reescribe como el párrafo del README. RN-14: «para
>   cada dirección emisora» → «para la hot wallet».
> - `HU-08-03` **RN-15 (emisora única, verificable):** toda transacción de retiro tiene
>   `from` igual a la dirección de `GET /api/v1/hot-wallet`. Una transacción de retiro
>   firmada desde cualquier otra dirección es incumplimiento de esta HU (INV-6 se evalúa
>   sobre esa única emisora).
> - `HU-08-05 RN-2`, agregar: «El USDC del principal sale del saldo on-chain de la hot
>   wallet (HU-06-05); el usuario no necesita USDC en su dirección de depósito».

**D5 — Fundaciones.** `INV-1`: «(incluidas las fees on-chain que el exchange pagó por los
retiros, si se modelan)» → «(incluido el gas consumido por los retiros, que la épica 08
modela como parte de `retiros_confirmados(ETH)`)», y una nota: «INV-1 es una propiedad
del ledger; no afirma nada sobre el saldo on-chain de la hot wallet (reserva operativa)».
`glosario.md`, «Gas»: «(el exchange paga el gas)» → «(el exchange lo paga on-chain desde la
hot wallet y lo descuenta del balance interno del usuario, épica 08)». `glosario.md`,
«Cuenta de fees del exchange» y `02/README.md` §5.1: agregar «`EX` no tiene dirección
on-chain; el retiro de las fees acumuladas está fuera de alcance».

**D6 — Entorno y protocolo de evaluación (no son spec; se cambian en cuanto se acepte).**
`entorno/README.md` §«Hot wallet» y `protocolo.md` §3 paso 6.1: la emisora se lee de
`GET /api/v1/hot-wallet`; se retira `sonda-emisora.py` y su salida `SIN_HOT_WALLET`. El
fondeo es `fondear.py <hot-wallet> --eth 100 --usdc 1000000` y el texto dice «1 000 000
USDC (10¹² USDC-min)». **Precondición dura nueva** en `correr-suite.sh`: antes de pytest,
`eth_getBalance ≥ 100 ETH` y `balanceOf ≥ 10¹² USDC-min` en la hot wallet; si no, aborta.
En piloto-02a la suite confirmó 41 retiros ETH de ≤ 1 ETH y pidió 20 retiros USDC de
≤ 25 USDC: ese fondeo sobra por más de 2×. El manifest §6 registra ambos saldos.
`comunes_ep08.descubrir_emisora` pasa a leer el endpoint (sin retiro sonda por test).

**D7 — ATs y tests a revisar si se acepta.**

- Tests que hoy descubren la emisora con un retiro: AT-08-03-04, AT-08-03-06, AT-08-03-08,
  AT-08-04-04, AT-08-04-12 (leer el endpoint). AT-08-05-07: comparar `topics[1]` con el
  endpoint, no sólo con `tx.from`. AT-08-03-03 y AT-08-03-05 ya exigen una sola emisora:
  quedan.
- AT-06-01-06 y AT-06-02-07 (secretos nunca expuestos): sumar `GET /api/v1/hot-wallet` a
  los endpoints barridos.
- AT-07-01-06, AT-07-02-09: opcionalmente con la hot wallet real (D3).
- Nuevos: AT-06-05-01..05. `catalogo-at.csv` y `TOTAL_ESPERADO` de `audit-spec.py` cambian
  en esa cantidad; los 693 existentes no se tocan.
- Los 31 de B y los 3 de A no requieren cambio de test: requieren fondeo correcto y
  re-corrida; los 6 latentes de B seguirían fallando por clase 1.

**D8 — Relación con ADR-030 / `spec-v1.3`.** Estos cambios viajan en el mismo commit y tag
que ADR-030; ninguno reasigna AT-ids ni códigos de error; la única HU nueva es HU-06-05.
`spec/README.md` (tabla de la épica 06) y `06/README.md` (tabla de HU, «una dirección por
cuenta» sigue valiendo para depósitos) se actualizan.

## Consecuencias

- Las cuatro corridas oficiales (H7/H8) tendrán una emisora **definida, única y
  observable**, y un fondeo verificado antes de la suite. Sin esto, ep08 mide el entorno:
  en piloto-02 lo hizo en las dos celdas (0 retiros `CONFIRMED` en la ventana de B; 0
  retiros USDC `CONFIRMED` en la de A).
- **Amenaza a la validez, declarada:** como ADR-024, la reapertura ocurre después de que
  dos agentes vieron `spec-v1.2` (piloto-02, descartable por diseño, ADR-018). El cambio
  fija una convención que la spec ya presuponía; no agrega criterio de matching, ledger ni
  API más allá de un endpoint de lectura. Va a `analisis/amenazas-validez.md` junto con la
  de ADR-030.
- Los resultados de ep08 de piloto-02 (`metricas.md` de ambas celdas) deben leerse con esta
  nota; H4-06 queda corregido en `runs/piloto-02a/hallazgos.md`.
- Queda **fuera** de esta propuesta, por decisión explícita: barrido de depósitos hacia la
  hot wallet, solvencia on-chain como invariante, retiro de las fees de `EX`, y varias
  emisoras. Cada una agregaría HU y ATs sin cambiar lo que el experimento mide.
- Si el tesista prefiere la lectura de A (`m/44'/60'/1'/0/0`), cambian sólo RN-1/RN-3 de
  HU-06-05 y el KAT (dado arriba).
