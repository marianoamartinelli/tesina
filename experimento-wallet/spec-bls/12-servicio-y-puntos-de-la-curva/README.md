# Épica 12 — Servicio y puntos de la curva

## Objetivo

Fijar el comportamiento HTTP común del servicio y la frontera entre bytes y puntos de
BLS12-381: qué 48 o 96 bytes son un elemento válido de G1 o G2, cómo se rechaza lo que no
lo es y cómo se codifica un punto. Todo campo de tipo punto de las épicas siguientes
aplica estas reglas.

## Historias de usuario

| HU | Título | Endpoints | AT-ids |
|---|---|---|---|
| HU-12-01 | Contrato general del servicio | `GET /health` y el comportamiento común | 21 |
| HU-12-02 | Decodificación de puntos de G1 | `POST /v1/g1/decode` | 15 |
| HU-12-03 | Decodificación de puntos de G2 | `POST /v1/g2/decode` | 16 |
| HU-12-04 | Codificación comprimida de puntos | `POST /v1/g1/encode`, `POST /v1/g2/encode` | 16 |

## Dependencias

- Ninguna hacia otras épicas. Las épicas 14 a 17 dependen de ésta.
- Datos: `datos/constantes-bls.json`, bloque `bls12_381` (`00-fundaciones/constantes-provistas.md`).

## Invariantes clave

- INV-B-2 (codificación canónica) e INV-B-5 (ida y vuelta de puntos).
- INV-B-7 (errores uniformes, ningún 500).
