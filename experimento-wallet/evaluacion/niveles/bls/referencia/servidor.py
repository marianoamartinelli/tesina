"""Servidor HTTP: ruteo, lectura del cuerpo y forma de las respuestas
(HU-12-01; modelo-de-errores.md §1 y §4, pasos 1 y 2)."""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from endpoints import RUTAS
from errores import ErrorApi

# Un entero JSON de más de 4300 dígitos no debe terminar en un 500: se lo deja convertir y
# el chequeo de rango lo rechaza.
sys.set_int_max_str_digits(0)


def _rechazar_constante(texto: str):
    raise ValueError(f"constante no admitida en JSON: {texto}")


def atender(metodo: str, ruta: str, cuerpo: bytes) -> tuple[int, dict]:
    """Toda la lógica de una solicitud, sin HTTP: devuelve (status, objeto JSON)."""
    try:
        if ruta not in RUTAS:
            raise ErrorApi("NOT_FOUND", path=ruta)
        permitido, funcion = RUTAS[ruta]
        if metodo != permitido:
            raise ErrorApi("METHOD_NOT_ALLOWED", method=metodo, allowed=[permitido])
        if permitido == "GET":
            return 200, funcion()
        try:
            objeto = json.loads(cuerpo.decode("utf-8"), parse_constant=_rechazar_constante)
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise ErrorApi("MALFORMED_JSON") from None
        if not isinstance(objeto, dict):
            raise ErrorApi("MALFORMED_JSON")
        return 200, funcion(objeto)
    except ErrorApi as error:
        return error.status, error.cuerpo()
    except Exception:  # noqa: BLE001 — INV-B-7: nunca una respuesta sin la forma del error
        error = ErrorApi("INTERNAL_ERROR")
        return error.status, error.cuerpo()


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "bls-referencia"

    def _leer_cuerpo(self) -> bytes:
        if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
            partes = []
            while True:
                linea = self.rfile.readline().strip().split(b";")[0]
                largo = int(linea, 16) if linea else 0
                if largo == 0:
                    while self.rfile.readline() not in (b"\r\n", b"\n", b""):
                        pass
                    return b"".join(partes)
                partes.append(self.rfile.read(largo))
                self.rfile.readline()
        largo = self.headers.get("Content-Length")
        try:
            largo = int(largo) if largo else 0
        except ValueError:
            largo = 0
        return self.rfile.read(largo) if largo > 0 else b""

    def _atender(self):
        try:
            cuerpo = self._leer_cuerpo()
        except (ValueError, OSError):
            cuerpo = b""
            self.close_connection = True
        status, objeto = atender(self.command, urlsplit(self.path).path, cuerpo)
        datos = json.dumps(objeto).encode("ascii")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(datos)

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _atender

    def log_message(self, formato, *args):
        pass


def servir(puerto: int) -> None:
    servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Manejador)
    servidor.daemon_threads = True
    servidor.serve_forever()
