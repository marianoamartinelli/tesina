# Invariantes del servicio

Propiedades que valen para toda solicitud, además de los criterios de cada HU. Violar una
es un defecto aunque ningún escenario individual lo detecte. Cada una se puede comprobar
como caja negra contra la API.

| Id | Invariante | Cómo se comprueba |
|---|---|---|
| INV-B-1 | **Determinismo.** La respuesta es función de la solicitud. La única excepción son los valores aleatorios de HU-16-01 cuando la solicitud no los fija (`salt`, `iv`, `uuid`) | La misma solicitud dos veces, también tras reiniciar el servicio, da la misma respuesta byte a byte |
| INV-B-2 | **Codificación canónica.** Todo punto que el servicio emite es la codificación comprimida de `codificacion.md` §3; todo byte emitido va en minúsculas y con la longitud de su tipo | Decodificar (HU-12-02, HU-12-03) cualquier punto emitido tiene éxito, y codificarlo de nuevo (HU-12-04) devuelve los mismos bytes |
| INV-B-3 | **Pertenencia.** Todo punto emitido pertenece a G1 o a G2 según su tipo; toda clave pública emitida pasa `KeyValidate` | `key-validate` sobre cada clave pública emitida da `true`; la decodificación de cada firma emitida no da error |
| INV-B-4 | **Coherencia entre operaciones.** Para toda clave secreta válida `sk` y todo mensaje `m`: `verify(sk-to-pk(sk), m, sign(sk, m))` es `true`; para claves `sk_1..sk_n` válidas, `fast-aggregate-verify` de sus claves públicas, `m` y `aggregate` de sus firmas sobre `m` es `true` | Con claves y mensajes elegidos por la suite |
| INV-B-5 | **Ida y vuelta.** Codificar y decodificar un punto devuelve el punto; deserializar lo serializado en SSZ devuelve el valor; descifrar con la contraseña correcta lo cifrado en un archivo de claves devuelve la clave secreta | Con valores elegidos por la suite |
| INV-B-6 | **Sin estado.** El resultado de una solicitud no depende de solicitudes anteriores | Intercalar solicitudes distintas no cambia ninguna respuesta |
| INV-B-7 | **Errores uniformes y robustez.** Toda respuesta con status distinto de 200 tiene la forma de `modelo-de-errores.md` §1 y un `code` del catálogo. Ninguna solicitud, por mal formada que esté, produce un status 500, deja de responder o cierra la conexión sin respuesta | Solicitudes con cuerpos y valores arbitrarios |
| INV-B-8 | **Sin red.** El servicio no abre conexiones salientes | Ejecución en un entorno sin red: todas las respuestas son las mismas que con red |
