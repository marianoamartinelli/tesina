"""(Copia de evaluacion/nodo/monero/levin.py.) Encabezado y framing de Levin, el transporte del P2P de Monero.

Un mensaje (bucket) es un encabezado de 33 bytes seguido del cuerpo:

    firma      u64 LE  0x0101010101012101
    tamaño     u64 LE  bytes del cuerpo
    respuesta  u8      1 si el emisor espera respuesta (request)
    comando    u32 LE
    código     i32 LE  0 en requests y notificaciones; ≥ 1 en respuestas exitosas
    flags      u32 LE  1 request, 2 response, 4 inicio de fragmento, 8 fin de fragmento
    versión    u32 LE  1

Los cuerpos son portable storage (`epee.py`), salvo los vacíos.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

FIRMA = 0x0101010101012101
TAM_ENCABEZADO = 33
VERSION_PROTOCOLO = 1

FLAG_REQUEST = 0x01
FLAG_RESPONSE = 0x02
FLAG_INICIO_FRAGMENTO = 0x04
FLAG_FIN_FRAGMENTO = 0x08

# Tope del cuerpo que acepta el lector. monerod acepta hasta 100 MB por mensaje una vez
# hecho el handshake (LEVIN_DEFAULT_MAX_PACKET_SIZE).
TAM_MAXIMO_CUERPO = 100_000_000

_ENCABEZADO = struct.Struct("<QQ?IiII")
assert _ENCABEZADO.size == TAM_ENCABEZADO


class ErrorLevin(ValueError):
    pass


@dataclass
class Mensaje:
    comando: int
    cuerpo: bytes = b""
    espera_respuesta: bool = False
    codigo: int = 0
    flags: int = FLAG_REQUEST
    version: int = VERSION_PROTOCOLO
    # Bytes tal como llegaron (encabezado + cuerpo), cuando lo produjo un `Lector`.
    crudo: bytes | None = field(default=None, repr=False, compare=False)

    @property
    def es_respuesta(self) -> bool:
        return bool(self.flags & FLAG_RESPONSE)

    def encabezado(self) -> bytes:
        return _ENCABEZADO.pack(FIRMA, len(self.cuerpo), self.espera_respuesta, self.comando,
                                self.codigo, self.flags, self.version)

    def serializar(self) -> bytes:
        return self.encabezado() + self.cuerpo


def notificacion(comando: int, cuerpo: bytes) -> Mensaje:
    """Mensaje sin respuesta esperada (todos los del protocolo de cripto, 2001…)."""
    return Mensaje(comando, cuerpo, espera_respuesta=False, codigo=0, flags=FLAG_REQUEST)


def pedido(comando: int, cuerpo: bytes) -> Mensaje:
    """Request de un comando administrativo (1001…): el par debe responder."""
    return Mensaje(comando, cuerpo, espera_respuesta=True, codigo=0, flags=FLAG_REQUEST)


def respuesta(comando: int, cuerpo: bytes, codigo: int = 1) -> Mensaje:
    return Mensaje(comando, cuerpo, espera_respuesta=False, codigo=codigo, flags=FLAG_RESPONSE)


def leer_encabezado(datos: bytes) -> tuple[int, Mensaje]:
    """Decodifica los primeros 33 bytes. Devuelve (tamaño del cuerpo, mensaje sin cuerpo)."""
    if len(datos) < TAM_ENCABEZADO:
        raise ErrorLevin("encabezado incompleto")
    firma, tam, espera, comando, codigo, flags, version = _ENCABEZADO.unpack_from(datos)
    if firma != FIRMA:
        raise ErrorLevin(f"firma inválida {firma:#018x}")
    return tam, Mensaje(comando, b"", espera, codigo, flags, version)


class Lector:
    """Parser incremental de un flujo TCP: `alimentar` devuelve los mensajes completos y
    guarda el resto para la próxima llamada."""

    def __init__(self, tam_maximo: int = TAM_MAXIMO_CUERPO) -> None:
        self._buffer = bytearray()
        self.tam_maximo = tam_maximo
        self.consumidos = 0  # bytes ya entregados como mensajes completos

    @property
    def pendientes(self) -> int:
        return len(self._buffer)

    def alimentar(self, datos: bytes) -> list[Mensaje]:
        self._buffer += datos
        mensajes = []
        while len(self._buffer) >= TAM_ENCABEZADO:
            tam, mensaje = leer_encabezado(bytes(self._buffer[:TAM_ENCABEZADO]))
            if tam > self.tam_maximo:
                raise ErrorLevin(f"cuerpo de {tam} bytes supera el tope {self.tam_maximo}")
            total = TAM_ENCABEZADO + tam
            if len(self._buffer) < total:
                break
            mensaje.crudo = bytes(self._buffer[:total])
            mensaje.cuerpo = mensaje.crudo[TAM_ENCABEZADO:]
            del self._buffer[:total]
            self.consumidos += total
            mensajes.append(mensaje)
        return mensajes

    def vaciar(self) -> bytes:
        """Devuelve y descarta los bytes pendientes (un mensaje incompleto)."""
        resto = bytes(self._buffer)
        self._buffer.clear()
        return resto
