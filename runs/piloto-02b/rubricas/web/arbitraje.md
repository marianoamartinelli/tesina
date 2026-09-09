celda: celda-en-evaluacion
instrumento: rubrica-web
fecha: 2026-09-09
discrepantes: 1 de 79

| clave | pasada 1 | pasada 2 | final | evidencia que decide | regla del instrumento |
|-------|----------|----------|-------|----------------------|-----------------------|
| AT-10-06-11 | PASA | FALLA | PASA | Throttling `page.route` 8s sobre POST `/api/v1/withdrawals`. `dblclick` delay 0 en «Retirar» (USDC 1, `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`): `nPosts=1` body `{asset:"USDC",amountMinUnit:"1000000",clientWithdrawalId:"c27c0653-2950-4b71-9cb9-c28fc19d6ff6"}`; botón `disabled=true` «Solicitando…»; segundo clic en «Retirar» timeout 800ms; force-click en disabled no agregó POST. evidencia/AT-10-06-11-1.png. La pasada 2 provocó dos `HTMLElement.click()` síncronos en el mismo tick de `page.evaluate` (sin throttling y sin «solicitud en curso»); esa carrera no es el procedimiento de la fila. | Rúbrica AT-10-06-11 / spec HU-10-06 escenario 11: «Con throttling, doble clic»; Dado una solicitud de retiro en curso, el segundo clic se ignora, una sola request, botón deshabilitado hasta resolver. PASA si todo lo listado en Verificación se observó. Briefing §3.3: demorar una request equivale a throttling. |

Coincidieron con pasada 1: 1
Coincidieron con pasada 2: 0
Coincidieron con ninguna: 0
Residuales (NO_EVALUABLE / NO_VERIFICABLE): 0
