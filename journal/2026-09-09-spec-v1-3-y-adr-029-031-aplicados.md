# 2026-09-09 — ADR-029, ADR-030 y ADR-031 aceptados y aplicados: re-freeze `spec-v1.3`, protocolo v1.10

- **Hito:** H6, cierre; antes de H7. Sesión con Claude Code: el tesista aceptó los tres
  ADRs y pidió aplicarlos con subagentes y dejar todo commiteado.
- **Método:** cuatro subagentes en paralelo sobre archivos disjuntos (spec ADR-029; spec
  ADR-030 R1–R3 y tests ep01/02; entorno y tests ep06/ep08; documentos de evaluación),
  sin commits propios; integración, verificaciones, tag y commits desde la sesión
  principal. Nada se corrió contra un SUT.

## Qué se hizo

1. **`spec-v1.3`** (reglas de ADR-006: 693 AT-ids previos intactos, catálogo de errores
   intacto, `audit-spec.py` sin problemas mecánicos).
   - ADR-029: glosario («custodia agrupada», «hot wallet»), INV-1 sin el «si se
     modelan», `EX` sin dirección on-chain, **HU-06-05 nueva** (hot wallet única en
     `m/44'/60'/0'/1/0`, `GET /api/v1/hot-wallet`, AT-06-05-01..05), HU-07-01/07-02
     (transferencias a la hot wallet no son depósitos), README de 08 con el modelo de
     custodia y fondeo, HU-08-03 (emisora única, RN-15), HU-08-05 RN-2, HU-09-01 y
     HU-09-02 (endpoint público nuevo), HU-06-01 RN-10 (el smoke test incluye la hot
     wallet). KAT `0x4b39F7b0624b9dB86AD293686bc38B903142dbBc` verificado con `ethers`
     v6 y `eth-account`, reproduciendo antes los vectores de HU-06-02; la alternativa
     `m/44'/60'/1'/0/0` da `0x8C8d35429F74ec245F8Ef2f4Fd1e551cFF97d650`, como decía el ADR.
   - ADR-030 D5: HU-01-04 RN-3 (perfil por id obligatorio), HU-01-03 Escenario 10
     (cualquier esquema de token), HU-02-01 Escenario 6 (sondas fijas), HU-08-03 RN-8
     (`BROADCAST_RETRY_INTERVAL = 5 s`), HU-08-04 RN-13 (`WITHDRAWAL_BROADCAST_DELAY = 5 s`).
   - Total: 58 HUs, 698 AT-ids (backend 526, web 78, mobile 94).
2. **Suite black-box.** Partición 469/57: AT-06-05-01 (KAT con mnemonic elegido) es
   no automatizable por la misma razón que AT-06-02-01; los otros cuatro tienen test.
   La emisora se lee del endpoint (sin retiro sonda; `sonda-emisora.py` eliminado);
   `correr-suite.sh` exige antes de pytest `≥ 100 ETH` y `≥ 10¹² USDC-min` en la hot
   wallet (`entorno/verificar-hot-wallet.py`). Los tests de AT-01-04-05/06, AT-01-03-10,
   AT-02-01-06, AT-02-02-11, AT-08-04-04 y AT-08-04-12 verifican el texto nuevo; ningún
   `pytest.skip` en `tests/`. `test_smoke.py` 55/55; 460 tests recolectados.
   `suite-web`: sin `WEB_URL`/`EXCHANGE_API_URL` falla en `SUITE_MODO=h8` (antes saltaba).
3. **Instrumentos del juez** (ADR-030 D3/D4, ADR-031): protocolo **v1.10**; rúbrica web
   **v1.3** (63 filas agénticas + 16 en `suite-web`), mobile **v1.2** (76 + 18 a white-box,
   `rubricas/filas-white-box-mobile.yaml`), rol revisor v2.1, briefing white-box v1.2,
   rúbrica white-box v1.3 (57 backend + 18 mobile = 75 entradas). `NO_EVALUABLE` deja
   de existir: es `FALLA` con nota. `agente-instrumentos/correr.py` recorta las filas
   excluidas; `validar-resultados.py` exige 75 items y veredictos `{PASA, FALLA}`;
   `analisis/tablas.py` suma `suite-web` y la tasa combinada. Contrato de arranque:
   `CMD_LOG_BACKEND` con cuerpo de request (seis filas «payload» de mobile).
4. **Documentos derivados:** `amenazas-validez.md` (tres filas nuevas), H4-06 corregido
   en `runs/piloto-02a/hallazgos.md` (B sí tenía emisora única, índice 0 del árbol de
   depósitos; la sonda la confundió), nota en `metricas.md` de piloto-02a/b (ep08 mide
   el entorno), manifest template §6 con la hot wallet, `crear-repo-satelite.sh` y
   `pipeline/README.md` con `spec-v1.3` por default, README y ROADMAP al día.

## Decisiones tomadas

- Los tres ADRs pasan a **Aceptado** (2026-09-09); índice de `decisiones/` actualizado.
- Path de la hot wallet: el de RN-1 del ADR (`change = 1`), no la alternativa de A.
- AT-11-03-08 sale entero de la rúbrica mobile (el ADR decía «sólo la rama 422» pero
  contaba 18 → 76); la entrada white-box cubre ambas ramas.
- `validar-resultados.py` queda estricto: el `veredicto-final.yaml` de piloto-02a (56
  items con `NO_EVALUABLE`) ya no valida. Las corridas piloto no se recomputan.

## Pendientes

- **Las dos decisiones que ADR-031 dejó al tesista, tomadas en la misma sesión:**
  (1) el retiro reintentado tras un corte de red: la historia del cliente web decía
  que un 409 significa «retiro ya registrado, mostralo»; la API dice que 409 es «misma
  clave con parámetros distintos, ningún retiro asociado» y la historia mobile ya
  seguía a la API. Se corrigió HU-10-06 RN-13 y Escenario 15 (mismo AT-id) para que
  coincidan; el test de `suite-web` sigue el texto nuevo (reintento con misma clave ⇒
  202 con el mismo retiro; 409 ⇒ error informado, sin retiro asociado, sin reenvío con
  la misma clave) y pasa contra los dos clientes de piloto-02 (antes B fallaba por
  seguir la lectura correcta). El tag `spec-v1.3` se movió al commit con esta
  corrección (no se había publicado ni lo usó ninguna corrida). (2) «Nodo RPC
  inalcanzable»: el tesista fijó que las pruebas automatizadas no dependen de la
  cadena; ese caso queda para la evaluación manual o dirigida por agentes (las filas
  «apagar el nodo» de las rúbricas web y mobile), sin test en `suite-at` y sin regla
  nueva en la spec. Nota: la suite automatizada ya corre contra una cadena local
  simulada (anvil en Docker por celda), no contra Sepolia.
- `suite-mobile` no se construyó: las 18 filas mobile van al white-box en H7.
- Los 31 tests de ep08 de B y los 3 de A necesitan re-corrida con fondeo verificado;
  los 6 latentes de B (`failureReason` no canónico) seguirían fallando.
- ADR-032 sigue propuesto.

## Observaciones para el meta-análisis

- El ADR-030 se redactó con el protocolo en v1.6 y decía «→ v1.7»; al aplicarlo había
  llegado a v1.9 por ADR-027/028. Los ADRs propuestos en paralelo envejecen entre sí:
  al aceptarlos hay que reconciliar versiones, no copiar.
- Dos subagentes agregaron el mismo bloque `hot_wallet` al manifest template desde
  ADRs distintos (D6 de 029 y la consecuencia documental en el protocolo); el reparto
  por archivos evita conflictos de edición pero no de responsabilidad.
- Un AT nuevo (AT-06-05-01) resultó no automatizable recién al escribir el test: la
  partición 465/56 de ADR-011 no es un número fijo sino un criterio que se aplica a
  cada AT nuevo.
