celda: celda-en-evaluacion
instrumento: rubrica-mobile
fecha: 2026-09-09
discrepantes: 2 de 94

SIN ARBITRAJE: por decisión del tesista (2026-09-09, consumo del evaluador) no se corrió la sesión de arbitraje.
El veredicto final es la pasada 1 completa; las discrepancias quedan listadas y SIN RESOLVER.

| clave | pasada 1 | pasada 2 | final | detalle pasada 1 | detalle pasada 2 |
|---|---|---|---|---|---|
| AT-11-06-16 | NO_EVALUABLE | PASA | NO_EVALUABLE (sin arbitrar) | (b) CMD_LOG_BACKEND no está definido y `docker logs sut-p2b` no incluye el body. 0.5 USDC está bajo MIN_WITHDRAWAL_USDC=1, el cliente bloquea antes de enviar. S | fromHuman/withdrawalMinor('0.5', USDC) = '500000' (string entero; domain.test.ts «AT-11-06-07/08/09/16», ejecutado en /tmp/eval-mobile-hu1106-tests). La UI no e |
| AT-11-06-21 | FALLA | PASA | FALLA (sin arbitrar) | virgen@eval.test: ETH 0 / USDC 50. Modal USDC 2: activo, monto, destino, `Red: Sepolia (11155111)`, `Fee estimada: 0.0001 ETH` (100000×1 gwei del default EXPO_P | Usuario gasless@eval.test: USDC 100 / ETH 0. Modal USDC 2, destino, Red Sepolia (11155111), Fee estimada 0.0001 ETH y advertencia «El gas siempre se paga en ETH |

Coincidieron: 92 de 94
