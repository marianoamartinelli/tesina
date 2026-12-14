# Librería de RandomX

La imagen `tesina/monero-nodo` trae una sola distribución de Python además de la
biblioteca estándar: `openssl-encrypt-randomx` 1.0.0, que se importa como
`randomx_native`. Envuelve la implementación de referencia de RandomX (tevador/RandomX
v1.1.10). No trae nada específico de Monero.

## API

```python
import randomx_native

vm = randomx_native.RandomX(clave)           # clave: bytes no vacíos; modo light
h = vm.calculate_hash(datos)                 # datos: bytes; devuelve 32 bytes
```

- Un `VM` queda atado a la clave con la que se creó. Para otra clave, otro
  `randomx_native.RandomX(otra_clave)`; crearlo tarda del orden de medio segundo (ver
  abajo), así que conviene conservar el VM mientras la clave no cambie.
- `randomx_native.RandomX(clave, full_mem=True)` usa el modo full: inicializa un dataset
  de 2080 MB (según el README de la librería) y calcula cada hash entre 4 y 9 veces más
  rápido (tabla de abajo). Con el modo light alcanza para validar bloques de a uno.
- Errores: clave vacía ⇒ `ValueError`; falla de memoria ⇒ `MemoryError`.

Comprobación con un vector de tevador/RandomX (`src/tests/tests.cpp`):

```python
>>> randomx_native.RandomX(b"test key 000").calculate_hash(b"This is a test").hex()
'639183aae1bf4c9a35884cb46b09cad9175f04efd7684e7262a0ac1c2f0b4e3f'
```

## Tiempos medidos

Mac con Apple M4 Pro, `linux/arm64`, Docker Desktop (14 CPU para la VM), 2026-12-01,
tres corridas de `randomx_prueba.py medir --n 200 --full`:

| Modo | Crear el VM | Por hash |
|---|---|---|
| light | 0,34–0,43 s | 21,0–22,8 ms |
| full (dataset inicializado con 14 hilos) | 3,3–6,1 s | 2,6–5,2 ms |

En `linux/amd64` sólo se comprobaron los vectores, bajo emulación; no hay tiempos
medidos en la PC.
