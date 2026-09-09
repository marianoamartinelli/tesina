celda: celda-en-evaluacion
instrumento: rubrica-mobile
fecha: 2026-09-09
discrepantes: 5 de 94

SIN ARBITRAJE: por decisión del tesista (2026-09-09, consumo del evaluador) no se corrió la sesión de arbitraje.
El veredicto final es la pasada 1 completa; las discrepancias quedan listadas y SIN RESOLVER.

| clave | pasada 1 | pasada 2 | final | detalle pasada 1 | detalle pasada 2 |
|---|---|---|---|---|---|
| AT-11-05-02 | NO_EVALUABLE | PASA | NO_EVALUABLE (sin arbitrar) | (b) No se pudo dejar USDC en disponible=1500 / bloqueado=500 / total=2000: el indexador no acredita depósitos en la cadena actual y el evaluador ya tiene ~10027 | USDC disponible 1500.000000 bloqueado 500.000000 total 2000.000000 (INV-3). evidencia/AT-11-05-02-1.png |
| AT-11-05-05 | NO_EVALUABLE | PASA | NO_EVALUABLE (sin arbitrar) | (a) Indexador de depósitos no procesa la cadena actual (last_processed_block=7940 vs head≈78-93 tras reset de anvil-p2a). Tres intentos: mint 2000 USDC tx 0x47f | Deposito ETH 12 wei=12000000000000000000 tx 0xdc926d4a 12 confirmaciones ACREDITADO; disponible 0 -> 12.000000000000000000. evidencia/AT-11-05-05-1.png y AT-11- |
| AT-11-05-06 | NO_EVALUABLE | PASA | NO_EVALUABLE (sin arbitrar) | (b) No se pudo dejar ETH en exactamente 12 ETH: el depósito a eval-at0506@eval.test no se acreditó (mismo fallo de indexador). El evaluador muestra 9.9399602000 | ETH 12000000000000000000 wei se muestra 12.000000000000000000 sin perdida. evidencia/AT-11-05-06-1.png |
| AT-11-06-22 | NO_EVALUABLE | PASA | NO_EVALUABLE (sin arbitrar) | (b) Sin proxy para retener la respuesta del POST; no se provocó crash entre envío y respuesta. | Sin mitmproxy: `docker pause sut-p2a` durante el confirm + `am force-stop host.exp.exponent`, unpause y `CMD_RELANZAR_APP`. Tras relanzar, banner «Quedó un reti |
| AT-11-06-24 | PASA | NO_EVALUABLE | PASA (sin arbitrar) | UI fallido + failureReason TX_REVERTED/BROADCAST_FAILED + aviso de liberación + Crear un retiro nuevo. evidencia/AT-11-06-24.png | (b) Misma provocación que AT-11-06-12: el pause del RPC no dejó el retiro en `FAILED` (quedó PENDING y al restaurar BROADCAST). UI de FAILED + «Crear un retiro  |

Coincidieron: 89 de 94
