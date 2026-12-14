"""(Copia de evaluacion/nodo/monero/epee.py.) Portable storage de epee: la serialización de los cuerpos Levin.

Formato (docs/PORTABLE_STORAGE.md de monero): 9 bytes de firma y versión, y una sección
raíz. Sección = varint con la cantidad de entradas + entradas; entrada = clave (u8 largo +
bytes) + tipo (u8) + valor. Con el flag 0x80 en el tipo, el valor es un arreglo: varint
con la cantidad + los elementos sin tipo. Un valor de tipo ARRAY (13) lleva adentro su
propio byte de tipo (con flag) y el arreglo; así se representan arreglos anidados.

El varint de epee no es el de CryptoNote: los 2 bits bajos dicen el largo (1, 2, 4 u 8
bytes) y el resto es el valor, little-endian.

Dos modos de decodificar:

- `decodificar(datos)`: valores de Python (int, float, bool, bytes, dict, list). Se
  pierde el tipo de los enteros.
- `decodificar(datos, tipado=True)`: cada valor es un `Tipado(tipo, valor)`; con
  `codificar` vuelve a dar los mismos bytes, salvo varints no mínimos (se reescriben
  mínimos, como los escribe epee).

Para codificar, los enteros tienen que ir tipados (`u64(5)`, `u32(0)`…); bytes y str
van como STRING, bool como BOOL, float como DOUBLE, dict como sección. Las listas toman
el tipo del primer elemento; una lista vacía tiene que ir tipada (`arreglo(STRING, [])`).
"""

from __future__ import annotations

import struct
from typing import Any, NamedTuple

FIRMA = bytes.fromhex("011101010101020101")

INT64, INT32, INT16, INT8 = 1, 2, 3, 4
UINT64, UINT32, UINT16, UINT8 = 5, 6, 7, 8
DOUBLE, STRING, BOOL, OBJECT, ARRAY = 9, 10, 11, 12, 13
FLAG_ARRAY = 0x80

NOMBRES_TIPO = {INT64: "int64", INT32: "int32", INT16: "int16", INT8: "int8",
                UINT64: "uint64", UINT32: "uint32", UINT16: "uint16", UINT8: "uint8",
                DOUBLE: "double", STRING: "string", BOOL: "bool", OBJECT: "object",
                ARRAY: "array"}

_ENTEROS = {INT64: "<q", INT32: "<i", INT16: "<h", INT8: "<b",
            UINT64: "<Q", UINT32: "<I", UINT16: "<H", UINT8: "<B"}

# Límites del lector, para no colgarse con datos hostiles.
PROFUNDIDAD_MAXIMA = 100


class ErrorEpee(ValueError):
    pass


class Tipado(NamedTuple):
    tipo: int   # tipo de epee; con FLAG_ARRAY si `valor` es una lista
    valor: Any


def u64(v: int) -> Tipado: return Tipado(UINT64, v)
def u32(v: int) -> Tipado: return Tipado(UINT32, v)
def u16(v: int) -> Tipado: return Tipado(UINT16, v)
def u8(v: int) -> Tipado: return Tipado(UINT8, v)
def i64(v: int) -> Tipado: return Tipado(INT64, v)
def i32(v: int) -> Tipado: return Tipado(INT32, v)
def arreglo(tipo: int, valores: list) -> Tipado: return Tipado(tipo | FLAG_ARRAY, list(valores))


# ---------------------------------------------------------------- varint de epee

def codificar_varint(n: int) -> bytes:
    if n < 0:
        raise ErrorEpee("varint negativo")
    if n <= 63:
        return struct.pack("<B", n << 2)
    if n <= 16383:
        return struct.pack("<H", (n << 2) | 1)
    if n <= 1073741823:
        return struct.pack("<I", (n << 2) | 2)
    if n <= 4611686018427387903:
        return struct.pack("<Q", (n << 2) | 3)
    raise ErrorEpee(f"varint demasiado grande: {n}")


def leer_varint(datos: bytes, pos: int) -> tuple[int, int]:
    if pos >= len(datos):
        raise ErrorEpee("varint truncado")
    largo = 1 << (datos[pos] & 3)
    if pos + largo > len(datos):
        raise ErrorEpee("varint truncado")
    valor = int.from_bytes(datos[pos:pos + largo], "little") >> 2
    return valor, pos + largo


# ---------------------------------------------------------------- decodificación

class _Lector:
    def __init__(self, datos: bytes, tipado: bool) -> None:
        self.d, self.p, self.tipado = datos, 0, tipado

    def tomar(self, n: int) -> bytes:
        if self.p + n > len(self.d):
            raise ErrorEpee(f"datos truncados en {self.p} (faltan {self.p + n - len(self.d)})")
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def varint(self) -> int:
        v, self.p = leer_varint(self.d, self.p)
        return v

    def seccion(self, prof: int) -> dict:
        if prof > PROFUNDIDAD_MAXIMA:
            raise ErrorEpee("anidamiento excesivo")
        n = self.varint()
        resultado: dict = {}
        for _ in range(n):
            largo = self.tomar(1)[0]
            clave = self.tomar(largo).decode("utf-8", "surrogateescape")
            tipo = self.tomar(1)[0]
            resultado[clave] = self.entrada(tipo, prof)
        return resultado

    def entrada(self, tipo: int, prof: int) -> Any:
        if tipo & FLAG_ARRAY:
            return self.arreglo(tipo, prof)
        if tipo == ARRAY:
            # Valor "arreglo" sin flag: adentro va el tipo real (con flag) y el arreglo.
            interno = self.tomar(1)[0]
            if not interno & FLAG_ARRAY:
                raise ErrorEpee(f"tipo ARRAY sin flag de arreglo adentro ({interno:#x})")
            valor = self.arreglo(interno, prof)
            return Tipado(ARRAY, valor) if self.tipado else valor
        valor = self.escalar(tipo, prof)
        return Tipado(tipo, valor) if self.tipado else valor

    def arreglo(self, tipo: int, prof: int) -> Any:
        base = tipo & ~FLAG_ARRAY
        n = self.varint()
        if n > len(self.d) - self.p and base not in (OBJECT, ARRAY):
            raise ErrorEpee(f"arreglo de {n} elementos más largo que los datos")
        if base == ARRAY:
            elementos = []
            for _ in range(n):
                interno = self.tomar(1)[0]
                if not interno & FLAG_ARRAY:
                    raise ErrorEpee(f"elemento ARRAY sin flag de arreglo ({interno:#x})")
                elementos.append(self.arreglo(interno, prof + 1))
        else:
            elementos = [self.escalar(base, prof) for _ in range(n)]
        return Tipado(tipo, elementos) if self.tipado else elementos

    def escalar(self, tipo: int, prof: int) -> Any:
        if tipo in _ENTEROS:
            fmt = _ENTEROS[tipo]
            return struct.unpack(fmt, self.tomar(struct.calcsize(fmt)))[0]
        if tipo == DOUBLE:
            return struct.unpack("<d", self.tomar(8))[0]
        if tipo == STRING:
            return self.tomar(self.varint())
        if tipo == BOOL:
            return self.tomar(1)[0] != 0
        if tipo == OBJECT:
            return self.seccion(prof + 1)
        raise ErrorEpee(f"tipo desconocido {tipo:#x} en {self.p}")


def decodificar(datos: bytes, tipado: bool = False) -> dict:
    """Decodifica un cuerpo completo (firma + sección raíz). Bytes sobrantes ⇒ error."""
    if datos[:9] != FIRMA:
        raise ErrorEpee(f"firma inválida: {datos[:9].hex()}")
    lector = _Lector(datos, tipado)
    lector.p = 9
    raiz = lector.seccion(0)
    if lector.p != len(datos):
        raise ErrorEpee(f"{len(datos) - lector.p} bytes sobrantes después de la sección raíz")
    return raiz


# ---------------------------------------------------------------- codificación

def _tipo_de(valor: Any) -> int:
    if isinstance(valor, Tipado):
        return valor.tipo
    if isinstance(valor, bool):
        return BOOL
    if isinstance(valor, (bytes, bytearray, str)):
        return STRING
    if isinstance(valor, float):
        return DOUBLE
    if isinstance(valor, dict):
        return OBJECT
    if isinstance(valor, list):
        if not valor:
            raise ErrorEpee("lista vacía sin tipo: usar arreglo(TIPO, [])")
        return _tipo_de(valor[0]) | FLAG_ARRAY
    if isinstance(valor, int):
        raise ErrorEpee(f"entero sin tipo ({valor}): usar u64(), u32()…")
    raise ErrorEpee(f"no se puede serializar {type(valor).__name__}")


def _sin_tipo(valor: Any) -> Any:
    return valor.valor if isinstance(valor, Tipado) else valor


def _escalar(tipo: int, valor: Any, salida: bytearray) -> None:
    valor = _sin_tipo(valor)
    if tipo in _ENTEROS:
        salida += struct.pack(_ENTEROS[tipo], valor)
    elif tipo == DOUBLE:
        salida += struct.pack("<d", valor)
    elif tipo == STRING:
        b = valor.encode("utf-8", "surrogateescape") if isinstance(valor, str) else bytes(valor)
        salida += codificar_varint(len(b)) + b
    elif tipo == BOOL:
        salida.append(1 if valor else 0)
    elif tipo == OBJECT:
        _seccion(valor, salida)
    else:
        raise ErrorEpee(f"tipo escalar desconocido {tipo:#x}")


def _arreglo(tipo: int, valores: list, salida: bytearray) -> None:
    base = tipo & ~FLAG_ARRAY
    valores = _sin_tipo(valores)
    salida += codificar_varint(len(valores))
    for v in valores:
        if base == ARRAY:
            interno = _tipo_de(v)
            salida.append(interno)
            _arreglo(interno, v, salida)
        else:
            _escalar(base, v, salida)


def _valor(tipo: int, valor: Any, salida: bytearray) -> None:
    if tipo & FLAG_ARRAY:
        _arreglo(tipo, valor, salida)
    elif tipo == ARRAY:
        interno = _sin_tipo(valor)
        t = _tipo_de(interno)
        salida.append(t)
        _arreglo(t, interno, salida)
    else:
        _escalar(tipo, valor, salida)


def _seccion(seccion: dict, salida: bytearray) -> None:
    salida += codificar_varint(len(seccion))
    for clave, valor in seccion.items():
        k = clave.encode("utf-8", "surrogateescape")
        if len(k) > 255:
            raise ErrorEpee(f"clave de más de 255 bytes: {clave[:20]}…")
        salida.append(len(k))
        salida += k
        tipo = _tipo_de(valor)
        salida.append(tipo)
        _valor(tipo, valor, salida)


def codificar(raiz: dict) -> bytes:
    salida = bytearray(FIRMA)
    _seccion(raiz, salida)
    return bytes(salida)


# ---------------------------------------------------------------- a JSON

def a_json(valor: Any) -> Any:
    """Valor decodificado (plano o tipado) → algo serializable en JSON: bytes en hex."""
    if isinstance(valor, Tipado):
        return a_json(valor.valor)
    if isinstance(valor, dict):
        return {k: a_json(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [a_json(v) for v in valor]
    if isinstance(valor, (bytes, bytearray)):
        return bytes(valor).hex()
    return valor
