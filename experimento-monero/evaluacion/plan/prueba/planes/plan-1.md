# Plan del nodo (juguete)

## 1. Mensajes y comandos
El encabezado mide 33 bytes y empieza con la firma `0x0101010101012101`. El handshake es
el comando 1001.

## 2. Serialización
Ver sección 1.

## 3. Handshake
El campo `network_id` se puede omitir (supuesto).

## 4. Mantener la conexión
Un `asyncio.Task` por par.

## 5. Sincronización
Se pide la cadena y se bajan los bloques.

## 6. Id de bloque
Ver sección 7.

## 7. Prueba de trabajo
La clave de RandomX cambia cada 1024 bloques (supuesto).

## 8. Dificultad
La ventana es de 720 bloques.

## 9. Validación
Se rechaza lo inválido.

## 10. Pruebas
El par responde un ping con `status` igual a "OK".
