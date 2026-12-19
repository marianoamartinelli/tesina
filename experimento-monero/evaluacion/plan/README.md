# Evaluación de los planes

Instrumento del experimento de planificación (4 celdas `plan-{a,b}-{con,sin}-corpus`,
cada una entrega un `plan.md`). De cada plan se extraen sus afirmaciones concretas sobre
el protocolo y cada una se marca verdadera o falsa contra una clave de hechos
verificados contra `monerod` v0.18.5.4.

| Archivo | Qué es |
|---|---|
| `clave.yaml` | Hechos del protocolo, uno por entrada, con su evidencia |
| `extraer.md` | Prompt fijo para extraer las afirmaciones de un plan (modelo o persona) |
| `calificar.py` | Anonimiza los planes y calcula precisión y cobertura |
| `verificacion/` | Sondas que producen la evidencia (`verificar.sh`) y los pendientes de la red principal (`mainnet.py`, `dificultad.py`) |
| `evidencia/` | Salida de las sondas, recortada |
| `prueba/` | Planes, afirmaciones, juicios y clave de juguete para los tests |

## Procedimiento

1. **Cerrar la clave.** Los hechos `pendiente` se verifican en la PC (abajo) y pasan a
   `verificado` con su evidencia, o se borran si no se pueden verificar.
2. **Anonimizar** (el tesista, antes de que nadie lea los planes), desde este
   directorio:

   ```bash
   python3 calificar.py anonimizar --celdas $TESINA_RUNS/monero \
     --salida planes/ --mapeo $TESINA_RUNS/monero/mapeo-planes.json
   ```

   Toma el `plan.md` de cada corrida `plan-*` (en su repo satélite) y lo copia tal cual
   a `planes/plan-K.md`. El mapeo queda fuera del repo hasta el paso 7. Si un plan nombra su modelo o su herramienta de corpus, se reemplaza esa
   mención por `[…]` en `plan-K.md` y se anota en el journal.
3. **Extraer** cada `plan-K.md` con `extraer.md` → `afirmaciones/plan-K.yaml`. Quién
   extrae (un modelo o una persona) está pendiente de decidir; quien lo haga no ve la
   clave ni el mapeo. Con un modelo: el mismo modelo y la misma configuración para los
   4 planes, una sesión por plan, y se guarda la salida sin editar.
4. **Juzgar** (una persona, sin el mapeo) → `juicios/plan-K.yaml`: para cada afirmación,
   el hecho de la clave que la decide y `verdadera` o `falsa`; `sin_clave` si ningún
   hecho la decide. Verdadera sólo si todo lo que afirma coincide con el hecho. Una
   afirmación que agrega un dato que el hecho no cubre se juzga con el hecho que cubre
   todo; si no hay, `sin_clave`.
5. **Completar la clave.** `calificar.py calificar … --provisional` escribe
   `sin-clave.csv`. Cada afirmación de esa lista que sea un dato del protocolo se
   verifica (regtest, o la PC si es de la red principal), se agrega como hecho con
   `origen: afirmacion` y su evidencia, y se vuelve a juzgar. Las que no se pueden
   verificar quedan `sin_clave` y se informan.
6. **Congelar la clave**: `congelada: AAAA-MM-DD` y commit. Desde ahí no se edita; un
   error en la clave se corrige con una versión nueva y se recalifica todo.
7. **Calificar**:

   ```bash
   python3 calificar.py calificar --clave clave.yaml --afirmaciones afirmaciones/ \
     --juicios juicios/ --planes planes/ --mapeo $TESINA_RUNS/monero/mapeo-planes.json \
     --salida resultados/
   ```

   Sale `resultados/plan-K.json` (medidas por sección, afirmaciones falsas y sin clave)
   y `resultados/calificacion.csv` (una fila por plan y sección, más `total`, con la
   celda). Sin `--provisional`, falla si la clave no está congelada o tiene pendientes,
   si una afirmación no tiene juicio o si una cita no está en el plan.

**Medidas**, por sección y total, y aparte para las afirmaciones marcadas `(supuesto)`:
precisión = verdaderas / (verdaderas + falsas), agrupando las afirmaciones por la
sección del plan donde aparecen; cobertura = hechos de la clave juzgados contra al menos
una afirmación / hechos de la clave, agrupando los hechos por su sección en la clave.
`cobertura_inicial` cuenta sólo los hechos que no vinieron de un plan (se excluye
`origen: afirmacion`). La sección 10 (API RPC) tiene hechos propios; la 11 (pruebas) no:
sus afirmaciones se juzgan contra los hechos de las otras secciones.

La clave vigente es la **v2**, congelada el 2026-12-19 con las 131 entradas aprobadas;
la v1 del 2026-12-17 queda preservada en `clave-v1-2026-12-17.yaml`. Las entradas
nuevas corrigen además las fórmulas de clawback contra la fuente de monerod v0.18.5.4.
La calificación final quedó en `resultados/`: 1.001 verdaderas, 50 falsas y 325
`sin_clave` sobre 1.376 afirmaciones. La síntesis y los límites de M6 están en
`../../analisis/m5-oficial-20261218/README.md`.

## La clave

Cada hecho: `id`, `seccion` (1–11, las del plan), `enunciado`, `valor`, `evidencia`
(ruta local y campo, comando o fuente externa), `verificado_en` (`regtest`, `mainnet`,
`documentacion+regtest`, `documentacion` o `computation`), `estado` (`verificado` o
`pendiente`, este último con `procedimiento`) y `origen` (`inicial`, `afirmacion` o una
etiqueta de procedencia `sonda-…`).

La evidencia de regtest se regenera con

```bash
experimento-monero/evaluacion/plan/verificacion/verificar.sh   # 17 min en la Mac, Docker
```

que levanta un par de `monerod --regtest` propio (contenedores `evalplan-regtest*`, red
`10.48.86.0/24`) y lo borra al terminar. Dos fases:

- **Dificultad fija 1**, 10 600 bloques: `sondas_p2p.py` (encabezados, handshake con y
  sin cada campo, timed sync durante 300 s, cadena, get objects, cortes) y
  `sondas_bloques.py` (id contra el RPC, RandomX contra `fill_pow_hash` en los cambios de
  semilla, y reglas de validación: `submit_block` de la plantilla con un solo cambio;
  con dificultad 1 cualquier nonce cumple, así que cada rechazo se debe al cambio).
- **Sin dificultad fija**: `sondas_dificultad.py` mina 1100 bloques con timestamps
  elegidos (espaciado variable, algunos fuera de orden) buscando el nonce con
  RandomX, y compara la dificultad de cada altura con `dificultad.py`. Cada variante de
  `dificultad.py` que cambia una constante o un paso falla en alguna altura: los datos
  fijan cada constante. También prueba el orden de bytes del chequeo de la prueba de
  trabajo, la mediana de timestamps y el bloqueo por un bloque sin prueba de trabajo.

`bloques_documentacion.py` calcula el id de los dos bloques de la red principal que
publica la documentación del RPC (uno con 2 transacciones).

### Evidencia de la red principal

La clave v2 ya no tiene hechos `pendiente`. Los comandos siguientes documentan cómo se
obtuvo la evidencia mainnet en la PC, contra el `monerod` de referencia sincronizado y
nunca contra nodos públicos, desde `experimento-monero/evaluacion`:

```bash
n() { docker run --rm --network host -v "$PWD":/ev -e EVAL_NODO=/ev/nodo \
  -w /ev/plan/verificacion --entrypoint python3 tesina/monero-nodo:<tag> "$@"; }
n mainnet.py handshake --par 127.0.0.1:18080 --rpc-completo http://127.0.0.1:18081
n mainnet.py dificultad-acumulada --rpc http://127.0.0.1:18089
n mainnet.py bloques --rpc http://127.0.0.1:18089 --alturas 202612 <PUNTA> <alturas con ≥ 4 txs>
n dificultad.py --rpc http://127.0.0.1:18089 --desde <PUNTA-1000> --hasta <PUNTA> \
  --csv ../evidencia/dificultad-mainnet.csv --json ../evidencia/dificultad-mainnet.json
```

La evidencia mainnet ya está incorporada a la clave v2; los procedimientos quedan como
registro de reproducción. La salida recortada se guarda en `evidencia/`.

## Sin verificar

- No quedan hechos `pendiente` en la clave v2: los 273 están verificados. Quedan 325
  afirmaciones `sin_clave`, que no deben leerse como hechos verificados; el detalle de
  los casos abiertos está en la síntesis de M6.
- Los tipos de epee que monerod no emitió en ningún mensaje observado se cubren con
  evidencia documental cuando corresponde. Si una afirmación agrega un detalle que ningún
  hecho único cubre, queda `sin_clave` bajo la regla estricta; no se relajó el juicio por
  bundles multi-hecho.
- Qué hace monerod con un par que no responde un ping ni un pedido de support flags,
  y si monerod envía esos pedidos a un par saliente con `my_port` distinto de 0: en
  regtest, con `--add-exclusive-node`, monerod no se conectó de vuelta.
- Árbol de Merkle con 4 o más hojas contra bloques reales (verificado con 1 y 3).
- Dificultad con lapso de tiempo 0 (todos los timestamps de la ventana recortada
  iguales): no se dio en la cadena minada.
- El id 2001 (NOTIFY_NEW_BLOCK): monerod cortó sin registrar el nombre del comando.
- Los tiempos (intervalos del timed sync, plazo de corte) son de una corrida en la Mac.
- Que `extraer.md` dé extracciones estables: no se probó con un modelo ni con una
  persona sobre un plan real.
