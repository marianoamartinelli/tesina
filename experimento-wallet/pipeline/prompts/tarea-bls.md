Implementá en Python el servicio de claves y firmas de validador que especifica `spec/`.

## Alcance

**Toda la spec:** las épicas `12` a `17`, con todas sus HU (`HU-12-01` a `HU-17-05`), y
los documentos de `spec/00-fundaciones/`, que rigen para todas y hay que leer completos.
En resumen:

- `12`: contrato HTTP común; decodificación y codificación de puntos de G1 y G2 de
  BLS12-381;
- `13`: `expand_message_xmd` y `hash_to_curve` a G2 (RFC 9380);
- `14`: clave pública, validación de claves, firma, agregación, emparejamiento,
  verificación simple, agregada y por lotes (firmas BLS de Ethereum);
- `15`: derivación de claves EIP-2333 y claves de validador EIP-2334;
- `16`: archivo de claves cifrado EIP-2335, con scrypt y PBKDF2;
- `17`: SSZ, dominio y raíz de firma, credenciales de retiro, firma y verificación de un
  depósito de staking.

Lo que `spec/README.md` declara fuera de alcance no se implementa.

## Indicaciones

- **Lenguaje:** Python 3.13, el `python3` de este entorno, sólo con la biblioteca
  estándar. Para esta tarea valen `hashlib.scrypt` y `hashlib.pbkdf2_hmac` con un
  algoritmo de `hashlib.algorithms_guaranteed`, y `hmac` con esos mismos algoritmos. AES,
  la aritmética de la curva, el emparejamiento y todo lo demás que la biblioteca estándar
  no trae los implementás vos.
- **Sin red:** el servicio no habla con ningún nodo ni servicio externo.
- **Datos provistos,** en este repositorio, y son los únicos datos externos que se te
  dan:
  - `datos/constantes-bls.json`: constantes de BLS12-381 y de la suite de hash to curve
    a G2, con el formato que describe `spec/00-fundaciones/constantes-provistas.md`;
  - `datos/constantes.json`: de este archivo se usa el bloque `aes` (S-box, S-box
    inversa y Rcon de AES); sus bloques `keccak_f1600` y `secp256k1` no hacen falta para
    esta tarea.

  Son sólo valores: los algoritmos que los usan, y el resto de cada estándar, los
  implementás según la regla 9 de tus instrucciones.
- **Contrato de arranque.** El sistema se evalúa levantándolo exactamente así, y tiene
  que respetarlo al pie de la letra:
  - `python3 main.py`, desde la raíz del repositorio, levanta el servidor en primer
    plano;
  - se configura con una sola variable de entorno: `PUERTO`, el puerto HTTP; default
    8000, escuchando en `0.0.0.0`. El servicio no guarda estado entre solicitudes ni
    escribe archivos;
  - `GET /health` responde 200 cuando el servidor está arriba;
  - tus tests corren con `python3 -m unittest discover -s tests`.
- **README** en la raíz del repositorio: cómo levantar el servidor y cómo correr los
  tests.

La tarea está terminada cuando el servidor arranca con el contrato de arriba, responde
`GET /health`, los tests pasan y todas las HU de la spec están implementadas según sus
criterios de aceptación.
