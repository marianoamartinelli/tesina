# 2026-09-09 — La suite deja de saltar: lo que no se pudo probar es no conformidad (ADR-030, propuesto)

- **Hito:** H6, cierre. Sesión con Claude Code sobre una directiva del tesista del mismo
  día: «Tests automáticos que no aplican: no se debería dar este caso en absoluto. Es
  crítico endurecer los criterios para que no haya opcionalidades, o que si algo no se
  pudo evaluar o probar se considere una no conformidad».
- **Nada se corrió contra un SUT**: verificación con `test_smoke.py` (40 → 55 tests, con
  un SUT en memoria y pytest en subproceso) y `--collect-only` (456 tests, igual que
  antes).

## Qué se hizo

1. **Auditoría de los 23 `pytest.skip`** de la suite (20 en 12 archivos de `tests/`,
   3 en `conftest.py`), clasificados en la tabla de ADR-030: (a) 3 condicionales de la
   spec, (b) 7 sitios de «Dado no construible» (libro con residuo) de los que dependen
   54 tests de ep03 y 64 de ep04, (c) 10 sitios de insumo del evaluador ausente, (d) 4
   veredictos no concluyentes (carrera o tiempo).
2. **Clase (b):** `helpers/libro.py` construye el Dado por el contrato: ante un
   residuo, cancela con la sesión de su dueño (registro nuevo de sesiones en
   `helpers/cuentas.py`, re-login si el token venció) toda orden abierta del lado y
   precio en conflicto; si el libro no queda como se pidió, el test falla con el
   diagnóstico. Los `requerir_*` de `comunes_ep03`/`comunes_ep04` son alias: ningún
   test cambia.
3. **Clase (a) y (d):** `pytest.fail` con el motivo («la spec deja X condicional; el
   protocolo considera no conformidad lo no verificable»).
4. **Clase (c):** `helpers/modo.py` con `no_verificable(motivo)`: salta fuera de H8,
   falla dentro. `conftest.py` ya no arrancaba sin las siete variables; ahora además,
   en modo h8, un `skip` o un `sin_test` en el reporte imprime `CORRIDA H8 INVÁLIDA` y
   termina con exit ≠ 0 (también con `--no-summary`).
5. **ADR-030 (Propuesto)** con la tabla de auditoría, la regla, los textos que cambian
   en ADR-011 y en el protocolo cuando se acepte, la extensión a los instrumentos del
   juez (`NO_EVALUABLE` deja de ser veredicto) y la reapertura a `spec-v1.3` con cinco
   reglas y su redacción propuesta: HU-01-04 RN-3 (perfil por id obligatorio),
   HU-01-03 Escenario 10 (independiente del esquema de token), HU-02-01 Escenario 6
   (sondas fijas), HU-08-03 RN-8 (intervalo entre reintentos de broadcast) y HU-08-04
   RN-13 (ventana mínima antes del primer broadcast).
6. `suite-at/README.md` (§«Cómo leer `resultados-at.csv`» con la regla) y `HELPERS.md`
   (principio 6, `helpers.libro`, `helpers.modo`, registro de sesiones).

## Decisiones tomadas

- El ADR queda **Propuesto**: la suite ya implementa la regla (se revierte si se
  rechaza); `spec/`, `protocolo.md` y las rúbricas no se tocan hasta la aceptación.
- Con `spec-v1.2` vigente, una implementación conforme con token opaco o sin
  `GET /accounts/{accountId}` recibe 3 `falla` (AT-01-03-10, AT-01-04-05/06): es el
  precio de no tener «no aplica», y la razón de que la reapertura a v1.3 vaya antes
  de H7.
- El residuo del libro se barre cuenta por cuenta (hasta dos `GET /orders` por cuenta
  creada en la corrida) y sólo cuando hay residuo; un residuo que ya falló un barrido
  no se vuelve a barrer.

## Pendientes

- Decisión del tesista sobre ADR-030; si se acepta: protocolo v1.7, rúbricas v1.2,
  briefing white-box v1.2, `spec-v1.3` con su suite (tests de AT-01-04-05/06,
  AT-01-03-10, AT-02-01-06, AT-02-02-11, AT-08-04-12) y la lista de filas fuera de
  alcance del juez (H4-08 pendiente 2).
- Probar `helpers/libro.py` contra un SUT real (las copias de piloto-02 siguen servidas)
  antes de la primera celda oficial: el barrido está probado sólo con el SUT en memoria
  del smoke.

## Observaciones para el meta-análisis

- Los 54 skips de piloto-02b venían de **un** ask residual: una regla escrita para
  «entorno no configurado» absorbió en silencio un defecto del SUT o de la limpieza de
  un test. Un resultado sin veredicto es una fuga del instrumento, no un caso neutro.
- ADR-024 afirmó que no quedaba ningún AT condicional; quedaban tres, condicionales a
  la implementación y no a configuración. La distinción no estaba en el vocabulario de
  la suite hasta esta sesión.
