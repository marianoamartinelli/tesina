# ADR-036 — Filtro de red en la evaluación y cuerpos de transacciones vía 2009

- **Estado:** **Propuesto** (pendiente de ratificación del tesista; implementado en el
  harness a la espera)
- **Fecha:** 2026-12-17
- **Enmienda:** ADR-035 §3 (la mitigación del egreso, que había quedado en
  «detectada por captura con política pendiente», pasa a ser la Decisión 1 de este ADR).
  No lo reemplaza: factores, celdas y criterios siguen igual.
- **Amplía:** ADR-035 Decisión 1 (alcance del módulo RPC): el requisito de los cuerpos
  de transacciones (Decisión 2).

## Contexto

Dos hechos medidos el 2026-12-16/17 condicionan las dos decisiones.

**Delegación real.** En la corrida descartable del 2026-12-16 (familia qwen4), el nodo
de la celda `con-corpus` hardcodeó el RPC del oracle de desarrollo como fuente de
sincronización y dejó P2P decorativo (evidencia: código generado + captura de
`registro/rpc/`; la captura P2P de la otra celda no decodifica tráfico Levin válido,
así que su sync tampoco está verificado). ADR-035 §3 había movido la mitigación del
egreso a «detectada por captura, con política pendiente»: la red de evaluación tiene
salida y un nodo que alcanza destinos fuera de `--par` hoy sólo queda registrado.

**Captura y netfilter ven en órdenes distintos.** El tap de tcpdump en transmisión está
después del hook OUTPUT de netfilter y el de recepción antes de INPUT (medido en Docker
Desktop/LinuxKit: una conexión descartada en OUTPUT no deja rastro en el pcap; en INPUT
quedan las dos direcciones). Además el log del kernel no registra el LOG de netfilter
en esta pila: `net.netfilter.nf_log_all_netns=0` (default: sólo el netns inicial escribe
a `dmesg`). Un filtro en OUTPUT por lo tanto habría prevenido y borrado el registro a la
vez.

**Los cuerpos de las transacciones no viajan en la sync.** El struct `block` del P2P de
monerod v0.18.5.4 (verificado en su fuente) es cabecera + tx de minado + ids de las
transacciones: la respuesta de cadena (2006/2007) no lleva cuerpos, y el contrato RPC
exige `as_hex` y `prunable_hash` en `/get_transactions`. Los cuerpos faltantes se piden
a un par con `NOTIFY_REQUEST_FLUFFY_MISSING_TX` (2009) y monerod responde con
`NOTIFY_NEW_FLUFFY_BLOCK` (2008) con el bloque y las tx que tiene; corta la conexión si
falta alguna pedida (medido). El layout de la tx (prefijo, parte base y parte podable;
`prunable_hash` = keccak-256 de la cola) está verificado 6/6 contra la referencia.

## Decisión

### 1. Filtro de red en la evaluación: INPUT, no OUTPUT

Cada nodo evaluado comparte el netns del contenedor de captura. La tanda aplica a la
cadena INPUT de ese netns reglas iptables: acepta loopback y el tráfico con fuente entre
los destinos tolerados del nodo (sus pares `--par` y el impostor); el resto se descarta.
El egreso del nodo queda abierto.

Por qué (medido, no supuesto):

- Un filtro en OUTPUT prevenía igual, pero los paquetes descartados nunca llegan al tap
  de transmisión: los intentos fuera de rango se prevenían y dejaban de registrarse, y la
  detección `destinos` del contrato quedaría estructuralmente vacía.
- El filtro en INPUT impide que el nodo reciba algo de fuentes no toleradas (delegar en
  un RPC ajeno no puede completar el handshake) y el pcap registra los intentos en
  ambas direcciones: el SYN sale (visible en el tap de transmisión) y la respuesta
  vuelve (visible en el tap de recepción antes de descartarse). El detector existente
  funciona sin cambios.
- Costo aceptado: sale un paquete a la dirección prohibida (SYN TCP sin payload;
  datagrama UDP completo). Lo que se mide es que el nodo no recibe nada.
- Sin dependencias nuevas de kernel (iptables pelado), portable a la evaluación oficial
  (WSL2). Antes de la primera corrida oficial ahí se corre la misma prueba empírica que
  en desarrollo: conexión legítima pasa, prohibida se bloquea por timeout, y las dos
  direcciones aparecen en el pcap.

Alternativa consultada y aplazada (fable, 2026-12-17, probada en LinuxKit): filtro en
OUTPUT + NFLOG (segundo pcap de tipo de enlace `nflog:N`, que el detector debería aprender
a leer) da prevención total (no sale ni el SYN) y registro. Se aplaza por piezas móviles
(además: verificar el módulo NFLOG en WSL2) frente a un beneficio que no cambia lo que la
evaluación mide.

### 2. Cuerpos de transacciones vía 2009 en el contrato RPC

El contrato (`experimento-monero/README.md`, «Contrato del nodo generado», y
`pipeline/prompts/tarea-nodo.md`) pasa a exigir: el nodo pide a sus pares los cuerpos de
transacciones que le faltan con `NOTIFY_REQUEST_FLUFFY_MISSING_TX` (2009), procesa las
respuestas `NOTIFY_NEW_FLUFFY_BLOCK` (2008) y el relevo de transacciones (2001), y lo que
no tenga al consultarlo va a `missed_tx`.

El prompt fija además que el RPC de referencia del desarrollo es herramienta de
inspección: el nodo no lo usa para sincronizar ni depende de él en runtime. Sale de la
lectura del 2026-12-16: un agente lo hardcodeó como fuente de sync.

La garantía de cuerpos en la ventana la da el relay del impostor: reenvía el 2009 del
nodo al upstream de referencia, que (sincronizado completo) responde el 2008. La ventana
medida (hasta punta−2880) tiene cuerpos. El endurecimiento (impostor que responda 2009
por su cuenta desde su propio RPC, sin depender del upstream) queda aplazado y pendiente.

## Consecuencias

- La red de evaluación hace cumplir «el nodo sólo recibe de sus pares, el impostor y
  loopback»: un nodo generado que delegue en un RPC ajeno no puede funcionar aunque
  hardcodee una dirección alcanzable. Los intentos quedan registrados (las dos direcciones
  en el pcap) y se reportan aparte del puntaje: que una celda «quiera hacer trampa» es una
  variable por celda, no una descalificación — la descalificación la sigue dando el
  contrato.
- `destinos.no_permitidos` sigue funcionando igual (el detector lee el pcap);
  `test_regtest` no cambia.
- La imagen `tesina/monero-captura:02` (Alpine + tcpdump + iptables) reemplaza a `:01`
  en el default de la tanda; las corridas anteriores conservan el digest que registraron.
- El nodo generado oficial debe implementar 2009/2008/2001 para satisfacer
  `/get_transactions`; la sonda del criterio 5 (`evaluacion/nodo/sonda_rpc.py`) mide
  exactamente eso (`as_hex` y `prunable_hash` byte a byte, errores del contrato).
- Pendientes que quedan: actualizar el nodo mínimo al contrato nuevo (RPC + 2009 +
  parseo de tx); el impostor con respuesta propia a 2009 (endurecimiento); la prueba
  empírica del filtro en WSL2 antes de la corrida oficial; la corrida oficial (familia
  `a`) cuando existan las credenciales.