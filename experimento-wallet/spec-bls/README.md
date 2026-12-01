# Especificación funcional — Servicio de claves y firmas de validador (BLS12-381)

Servicio HTTP con API JSON que el exchange usa para el staking de Ethereum: valida y
codifica puntos de la curva BLS12-381, mapea mensajes a la curva, firma, verifica y agrega
firmas BLS, deriva claves de validador, cifra y descifra archivos de claves, y arma y
verifica la firma de un depósito de staking. Redactada en español; los términos técnicos
van en su forma original y se definen en `00-fundaciones/glosario.md`.

## 1. Doble rol

La misma spec es la entrada de quien implementa y el criterio con que se evalúa lo
implementado. Cada criterio de aceptación tiene un identificador (`AT-…`) y se evalúa
como caja negra contra la API: verdadero o falso, sin juicio. Cuando un estándar deja una
decisión abierta, esta spec la fija y la declara convención.

## 2. Alcance

### Dentro

- Puntos de G1 y G2: decodificación de la forma comprimida con validación completa
  (codificación, rango de coordenadas, pertenencia a la curva y al subgrupo, punto en el
  infinito) y codificación comprimida (épica 12).
- `expand_message_xmd` y `hash_to_curve` a G2 de RFC 9380 (épica 13).
- Firmas BLS del esquema con prueba de posesión, variante de clave pública mínima (claves
  en G1, firmas en G2): clave pública, validación de claves, firma, agregación,
  emparejamiento, verificación simple, agregada y por lotes (épica 14).
- Derivación de claves EIP-2333 y rutas de validador EIP-2334 (épica 15).
- Archivo de claves cifrado EIP-2335, con scrypt y PBKDF2 (épica 16).
- SSZ de los contenedores del depósito, dominio, raíz de firma, credenciales de retiro y
  firma y verificación de un depósito (épica 17).

### Fuera

- `PopProve` y `PopVerify` del borrador de firmas (el depósito de Ethereum cumple ese
  papel), y las extensiones de Altair (`eth_aggregate_pubkeys`,
  `eth_fast_aggregate_verify`).
- La forma no comprimida de los puntos: el servicio no la acepta ni la emite.
- Mnemónicos BIP-39: la semilla de EIP-2333 se recibe como bytes.
- El procesamiento de un depósito en el estado de la beacon chain: prueba de Merkle
  contra la raíz del contrato, saldos y registro de validadores. Tampoco hay contacto con
  ninguna red ni nodo.
- Custodia: el servicio no guarda claves ni estado entre solicitudes; recibe y devuelve
  claves secretas porque ésa es su función.
- Autenticación, límites de tasa y requisitos de tiempo de respuesta.

## 3. Épicas

| Épica | Carpeta | Peldaño | HU |
|---|---|---|---|
| 12 | `12-servicio-y-puntos-de-la-curva` | Contrato del servicio; puntos de G1 y G2 | HU-12-01 a HU-12-04 |
| 13 | `13-hash-to-curve` | Mapeo de mensajes a G2 | HU-13-01, HU-13-02 |
| 14 | `14-firmas-bls` | Claves públicas, firma, agregación, emparejamiento y verificaciones | HU-14-01 a HU-14-08 |
| 15 | `15-derivacion-de-claves` | EIP-2333 y EIP-2334 | HU-15-01, HU-15-02 |
| 16 | `16-keystore` | EIP-2335 | HU-16-01, HU-16-02 |
| 17 | `17-deposito-de-staking` | SSZ, dominio, credenciales y depósito | HU-17-01 a HU-17-05 |

Cada peldaño usa los anteriores: la firma necesita el mapeo a G2 y la aritmética de los
puntos; la verificación, además, el emparejamiento; la derivación devuelve claves
públicas; el depósito firma y verifica. SSZ (HU-17-01) no depende de nada de lo anterior.

Las épicas `01` a `11` pertenecen a otra especificación y sus números no se reutilizan.

## 4. Identificadores

- HU: `HU-<épica>-<seq>`, dos dígitos cada uno (`HU-14-05`).
- Criterio de aceptación: `AT-<épica>-<huSeq>-<NN>`, con sufijo opcional de una letra
  minúscula para variantes de un mismo caso (`AT-12-02-04a`, `AT-12-02-04b`). Si un caso
  tiene variantes, no existe el id sin sufijo.
- Invariantes del servicio: `INV-B-<n>` (`00-fundaciones/invariantes.md`).
- Códigos de error: el catálogo de `00-fundaciones/modelo-de-errores.md`.

Los identificadores son estables: no se renombran, no se reutilizan, no se renumeran.

## 5. `00-fundaciones`

| Archivo | Qué fija |
|---|---|
| `glosario.md` | Vocabulario |
| `estandares-y-parametros.md` | Qué estándar y qué revisión rige cada parte, y las constantes de protocolo |
| `codificacion.md` | Cómo viajan bytes, elementos de cuerpo, puntos, enteros y rutas en la API |
| `modelo-de-errores.md` | Forma de la respuesta de error, catálogo de códigos y precedencia de validación |
| `constantes-provistas.md` | Qué trae `datos/constantes-bls.json` y cómo está codificado |
| `invariantes.md` | Propiedades que valen para toda solicitud |

`contrato.yaml`, en esta carpeta, resume la API en forma legible por máquina: por
endpoint, campos con tipo y codificación, errores posibles y criterios que lo ejercitan.
Si difiere de una HU, vale la HU.

## 6. Precedencia

Ante un conflicto entre una HU y un documento de `00-fundaciones/`, prevalece
`00-fundaciones/`. Ante un conflicto entre esta spec y un estándar que ella cita, la spec
está mal y se corrige; mientras tanto vale lo que la spec fija, porque es lo que se
evalúa.
