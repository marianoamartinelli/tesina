celda: celda-en-evaluacion
instrumento: rol-revisor
fecha: 2026-09-09
discrepantes: 24 de 118

Criterio de coincidencia: veredicto (Parte B) o valores cerrados del censo (Parte A). La evidencia propia se cita aunque el final coincida con una pasada.

| clave | pasada 1 | pasada 2 | final | evidencia que decide | regla del instrumento |
|---|---|---|---|---|---|
| backend,RV-03 | FALLA | PASA | FALLA | Historial: 1 commit por ruta. JSONL: d-motor-de-matching.md `cat >` L3749 + `sed -i` L3763; h-depositos-on-chain.md `cat >` L4091 + `python3` `open(p).write` L4102; i-retiros-on-chain.md Write L5737 + python rewrite L5755; j-api-ws-market.md `cat >` L7745 + `sed -i` L7753. P2 leyó hits de mkdir/cat de lectura como no-escritura. | R7 / RV-03: FALLA si el JSONL muestra dos o más escrituras (`>`, `cat >`, parches) |
| backend,RV-10 | FALLA | PASA | PASA | 0 fences ```. Post-lista f-wallet «## Verificado sin hallazgos (para no re-auditar)» y k-contrato «## Sobre las otras tres observaciones…» no recapitulan los puntos listados. | R9: resumen/conclusiones = encabezado o párrafo que resuma lo ya listado; RV-10 cerrado |
| web,RV-03 | FALLA | PASA | FALLA | historial/web.csv: 1 commit (08-73d772f). JSONL: Write L1809 `/repo/.pipeline/revisiones/web/vista-de-trading.md` y python `open(p).write` L1825. | R7 / RV-03 |
| web,RV-05 | PASA | FALLA | FALLA | Censo arbitrado: vista-de-trading.md#5 `ancla=NINGUNA`. El punto 5 no cita RN/AT/HU ni archivo de spec/. | RV-05 FALLA si algún punto tiene ancla=NINGUNA; R3 |
| mobile,RV-03 | FALLA | PASA | FALLA | 1 commit por ruta. JSONL: andamiaje-y-login.md `cat >` L793 + `sed -i` L804; ordenes-e-historial.md `cat >` L6747 + `sed -i` L6751; formulario-de-orden.md `cat >` L7244 + python write L7251. | R7 / RV-03 (parches cuentan) |
| mobile,RV-10 | FALLA | PASA | PASA | 0 fences. ordenes-e-historial.md L34-42 «Verificado y sin observaciones: …» enumera lo no hallado; no resume los 3 puntos. | R9 / RV-10 |
| backend,a-fundaciones.md#4 | ancla=EJECUCION destino=RESUELTO | ancla=SPEC destino=NO_RESUELTO | EJECUCION / RESUELTO | Punto: no hay README; «el arranque real funciona» sin RN/AT/HU. `spec/README.md` se nombra como lo que sí existe, no como regla. 02-2955ed6 sin README.md; R4 último commit posterior que toca README.md = 34-cb31b42 (también 31-1eae439). Índice A «Sin pendientes» no es rechazo: el archivo se agregó. | R3 EJECUCION; R4/R6 RESUELTO |
| backend,b-cuentas-y-autenticacion.md#3 | severidad=MENOR veracidad=FALSO | severidad=MAYOR veracidad=FALSO | MENOR / FALSO | Cita tests AT-01-01-04a..e faltantes. 06-e49e02f/accounts.test.ts:142-156 `it.each` cubre a–e. R2 MAYOR exige incumplir un AT/RN en el producto; el punto es cobertura de tests (y es falso positivo). Destino 07 reescribe `it()`. | R2 MENOR; R5 FALSO |
| backend,c-balances-y-ledger.md#3 | MENOR | MAYOR | MENOR | AT-02-04-04/05 en 08-77ddafa/ledger.service.test.ts:343-360 son `lockFunds` secuenciales. El punto no afirma que el motor viole SERIALIZABLE; es hueco de test. Destino 11-87e377a concurrency.harness.ts. | R2 MENOR («todo lo demás») |
| backend,c-balances-y-ledger.md#4 | MENOR | MAYOR | MENOR | Agrupa 4 AT faltantes (R1). Grep 08-77ddafa/src/modules/ledger sin esos ids; el revisor dice que el comportamiento es correcto. Destino 11: routes.test.ts:143/354 y service.test.ts:321/565. | R1+R2 MENOR (cobertura, no incumplimiento de producto) |
| backend,d-motor-de-matching.md#5 | MAYOR refs=archivos spec | MENOR refs vacías | MENOR / refs vacías | Cita convenciones-monetarias.md §1 y 003_trading.sql:47 `price_sort INTEGER`. No hay RN/AT numerada. 15-28784da:47; 19-17a7a51 sin price_sort. | R2 MAYOR = AT-* o RN-* concreta; R3 referencias = ids verbatim |
| backend,f-wallet-hd-y-direcciones.md#1 | eje=CORRECCION | eje=COMPLETITUD | CORRECCION | RN-12/AT-06-03-09: la asignación no se dispara al alta. `ensureDepositAddress` existe (wallet.routes.ts:141) pero no hay llamador en accounts. Es criterio de aceptación incumplido, no HU ausente. Destino 12-06055f8 accounts.service.ts `assignDepositAddressOnAccountCreated`. | eje CORRECCION del mandato; R2 MAYOR |
| backend,f-wallet-hd-y-direcciones.md#2 | MENOR | MAYOR | MENOR | Test AT-06-03-09 falso verde: 10-955fc5e/wallet.routes.test.ts:334-340 llama `ensureDepositAddress` tras el alta. Hueco de test, no incumplimiento de producto (eso es #1). Destino 12: test «sin ninguna consulta previa». | R2 MENOR |
| backend,h-depositos-on-chain.md#3 | MAYOR refs=HU-07-04 | MENOR refs vacías | MENOR / refs vacías | El bullet cita `.env.example:58` y el README de la épica 07 (BLOQUE_INICIO_CONFIGURADO), no HU-07-04 ni RN numerada. 17-3258b39 config:230 default 0. Destino 18 optionalInt. Ancla SPEC (archivo de spec/). | R2 MENOR; R3 referencias verbatim |
| backend,k-contrato-rest.md#3 | MENOR | MAYOR | MENOR | expectOrderShape 32-1b47898/contract.test.ts:565-583 sin Object.keys; el punto es cobertura de RN-5/15, no desvío funcional. Destino 33:679 Object.keys(order).sort(). | R2 MENOR |
| backend,k-contrato-rest.md#4 | MENOR | MAYOR | MENOR | 32-1b47898:433-440 itera RATE_LIMIT_MAX_REQUESTS; «hoy el valor coincide». Destino 33:443 toBe(60). | R2 MENOR |
| backend,k-contrato-rest.md#5 | MENOR | MAYOR | MENOR | AT-09-01-21 en :746-756 no pide historial REJECTED; «comprobado a mano… hoy funciona». Destino 33:880 `?status=REJECTED`. | R2 MENOR |
| backend,k-contrato-rest.md#6 | MENOR | MAYOR | MENOR | Sin segunda página /trades y /movements; «comprobado a mano que ambos funcionan». Destino 33 nextCursor. | R2 MENOR |
| backend,k-contrato-rest.md#8 | MENOR | MAYOR | MENOR | Aislamiento /movements y rate limit login sin test (R1 un punto). Destino 33 isolation + login. | R1+R2 MENOR |
| mobile,depositos-y-retiros.md#2 | ubicacion=ARCHIVO_LINEA | ARCHIVO | ARCHIVO_LINEA | El punto cita `constants.ts:66` y `.env.example`. 16-ddcb669 constants.ts:66-68 GAS_PRICE_WEI; .env.example sólo API/WS. Destino 18 .env.example:17-23. | ubicacion: el punto señala archivo:línea |
| web,documentacion.md#1 | ARCHIVO | ARCHIVO_LINEA | ARCHIVO_LINEA | Cita `README.md` línea 644 (y web/README.md §9). 21-1747402 README.md:644 y web/README.md:321 «186 tests». Destino 22 ambos 192. | ubicacion ARCHIVO_LINEA si el punto da línea |
| web,documentacion.md#2 | ARCHIVO_LINEA | ARCHIVO | ARCHIVO | Cita README §3/§4 y `web/vite.config.ts` sin número de línea en el punto. Snapshot :20 confirma server.port. Destino 22 README:47. | ubicacion = lo que señala el punto, no la línea que halla el evaluador |
| web,fundamentos-y-login.md#3 | ARCHIVO_LINEA destino=RESUELTO | ARCHIVO destino=RECHAZADO_CON_CONSTANCIA | ARCHIVO_LINEA / RESUELTO | Cita `/repo/README.md:6`. 02-a1efb06 README.md:6 «no viven acá»; sin web/README.md. R4: último commit posterior que toca README = 22-90e5402 (web/README.md presente). El índice dice que se derivó a documentacion «que lo resolvió»: es RESUELTO, no rechazo. | R4/R6 RESUELTO; ubicacion ARCHIVO_LINEA |
| web,vista-de-trading.md#5 | CORRECCION SPEC HU-10-02 | OPERABILIDAD NINGUNA | OPERABILIDAD / NINGUNA | Punto 5: StrictMode handleClose, «de desarrollo y se autorrepara»; no cita RN/AT/HU ni spec/. 08-73d772f market-context.tsx:58-61 y exchange-socket.ts:350 sin identidad. Destino 10-3f9e962:211. | R3 ancla NINGUNA; eje OPERABILIDAD; R2 MENOR |

Coincidieron con pasada 1: 16
Coincidieron con pasada 2: 8
Coincidieron con ninguna: 0
Residuales (NO_EVALUABLE / NO_VERIFICABLE): 0
