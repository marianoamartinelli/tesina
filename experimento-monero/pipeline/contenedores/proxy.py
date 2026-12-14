#!/usr/bin/env python3
"""Proxy HTTP de allowlist para el contenedor del agente.

El contenedor del agente vive en una red Docker interna, sin ruta a internet; este
proxy es su única salida. Acepta sólo `CONNECT <host>:<puerto>` con `<host>` en la
allowlist (match exacto, sin comodines, sin distinguir mayúsculas) y `<puerto>` igual
al puerto de destino permitido (443 en producción). Cualquier otro pedido —otro host,
otro puerto, HTTP plano, pedido malformado— recibe 403 y se cierra. No inspecciona el
contenido del túnel: sólo decide por host y puerto.

Cada pedido, permitido o denegado, queda como una línea JSON en `LOG_PROXY`, escrita al
cerrarse la conexión (o al apagar el proxy, que cierra los túneles abiertos). Es el
registro de qué intentó alcanzar cada corrida.

Variables de entorno:
    HOSTS_PERMITIDOS            hosts separados por comas (obligatoria; vacía = todo denegado)
    LOG_PROXY                   archivo JSONL de salida, en modo append (obligatoria)
    PUERTO_PROXY                puerto de escucha (default 3128; 0 = uno libre)
    HOST_ESCUCHA                interfaz de escucha (default 0.0.0.0)
    PUERTO_DESTINO_PERMITIDO    puerto de destino aceptado (default 443; los tests lo cambian)

Sólo biblioteca estándar.
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

LIMITE_ENCABEZADO = 64 * 1024
TIMEOUT_ENCABEZADO_S = 15
TIMEOUT_CONEXION_DESTINO_S = 15
TAM_BLOQUE = 64 * 1024


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Registro:
    """Escritor del JSONL: una línea por evento, flush inmediato."""

    def __init__(self, ruta: str) -> None:
        self._archivo = open(ruta, "a", encoding="utf-8", buffering=1)

    def escribir(self, entrada: dict) -> None:
        self._archivo.write(json.dumps(entrada, ensure_ascii=False) + "\n")
        self._archivo.flush()

    def cerrar(self) -> None:
        self._archivo.close()


def respuesta(codigo: int, razon: str, cuerpo: str) -> bytes:
    datos = cuerpo.encode()
    return (f"HTTP/1.1 {codigo} {razon}\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(datos)}\r\n"
            "Connection: close\r\n\r\n").encode() + datos


def separar_host_puerto(destino: str) -> tuple[str, int] | None:
    """`host:puerto` o `[ipv6]:puerto` → (host en minúsculas, puerto). None si no parsea."""
    host, sep, puerto = destino.rpartition(":")
    if not sep or not host or not puerto.isdigit():
        return None
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    numero = int(puerto)
    if not 1 <= numero <= 65535 or not host:
        return None
    return host.lower(), numero


def destino_http_plano(objetivo: str, encabezados: list[str]) -> tuple[str | None, int | None]:
    """Host y puerto de un pedido no-CONNECT, sólo para registrarlo."""
    try:
        partes = urlsplit(objetivo)
        if partes.hostname:
            return partes.hostname.lower(), partes.port or 80
    except ValueError:
        pass
    for linea in encabezados:
        nombre, _, valor = linea.partition(":")
        if nombre.strip().lower() == "host":
            par = separar_host_puerto(valor.strip())
            if par:
                return par
            return valor.strip().lower() or None, 80
    return None, None


class Proxy:
    def __init__(self, permitidos: set[str], puerto_destino: int, registro: Registro) -> None:
        self.permitidos = permitidos
        self.puerto_destino = puerto_destino
        self.registro = registro
        self.tareas: set[asyncio.Task] = set()

    async def atender(self, lector: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
        tarea = asyncio.current_task()
        self.tareas.add(tarea)
        par = escritor.get_extra_info("peername")
        entrada = {
            "ts": ahora(), "ts_fin": None,
            "cliente": par[0] if par else None,
            "metodo": None, "host": None, "puerto": None,
            "decision": "denegado", "motivo": None,
            "bytes_subida": 0, "bytes_bajada": 0,
        }
        destino_escritor = None
        try:
            try:
                crudo = await asyncio.wait_for(lector.readuntil(b"\r\n\r\n"), TIMEOUT_ENCABEZADO_S)
            except (asyncio.IncompleteReadError, asyncio.LimitOverrunError,
                    asyncio.TimeoutError, ConnectionError):
                entrada["motivo"] = "pedido_incompleto"
                await self._denegar(escritor, entrada["motivo"])
                return
            lineas = crudo.decode("latin-1").split("\r\n")
            primera = lineas[0].split()
            if len(primera) != 3 or not primera[2].startswith("HTTP/"):
                entrada["motivo"] = "pedido_malformado"
                await self._denegar(escritor, entrada["motivo"])
                return
            metodo, objetivo = primera[0].upper(), primera[1]
            entrada["metodo"] = metodo
            if metodo != "CONNECT":
                entrada["host"], entrada["puerto"] = destino_http_plano(objetivo, lineas[1:])
                entrada["motivo"] = "metodo_no_permitido"
                await self._denegar(escritor, entrada["motivo"])
                return
            destino = separar_host_puerto(objetivo)
            if destino is None:
                entrada["motivo"] = "pedido_malformado"
                await self._denegar(escritor, entrada["motivo"])
                return
            host, puerto = destino
            entrada["host"], entrada["puerto"] = host, puerto
            if host not in self.permitidos:
                entrada["motivo"] = "host_no_permitido"
                await self._denegar(escritor, entrada["motivo"])
                return
            if puerto != self.puerto_destino:
                entrada["motivo"] = "puerto_no_permitido"
                await self._denegar(escritor, entrada["motivo"])
                return

            entrada["decision"] = "permitido"
            try:
                destino_lector, destino_escritor = await asyncio.wait_for(
                    asyncio.open_connection(host, puerto), TIMEOUT_CONEXION_DESTINO_S)
            except (OSError, asyncio.TimeoutError) as error:
                entrada["motivo"] = f"error_destino: {type(error).__name__}: {error}"
                escritor.write(respuesta(502, "Bad Gateway", "no se pudo conectar al destino\n"))
                await escritor.drain()
                return
            escritor.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            await escritor.drain()
            contadores = {"bytes_subida": 0, "bytes_bajada": 0}
            try:
                await asyncio.gather(
                    self._bombear(lector, destino_escritor, contadores, "bytes_subida"),
                    self._bombear(destino_lector, escritor, contadores, "bytes_bajada"))
            finally:
                entrada.update(contadores)
        except ConnectionError:
            pass
        finally:
            for w in (destino_escritor, escritor):
                if w is not None:
                    w.close()
            entrada["ts_fin"] = ahora()
            self.registro.escribir(entrada)
            self.tareas.discard(tarea)

    async def _denegar(self, escritor: asyncio.StreamWriter, motivo: str) -> None:
        try:
            escritor.write(respuesta(403, "Forbidden", f"denegado por el proxy del experimento: {motivo}\n"))
            await escritor.drain()
        except ConnectionError:
            pass

    @staticmethod
    async def _bombear(origen: asyncio.StreamReader, destino: asyncio.StreamWriter,
                       contadores: dict, clave: str) -> None:
        """Copia origen → destino hasta EOF y propaga el half-close."""
        try:
            while True:
                datos = await origen.read(TAM_BLOQUE)
                if not datos:
                    break
                contadores[clave] += len(datos)
                destino.write(datos)
                await destino.drain()
            if destino.can_write_eof():
                destino.write_eof()
        except (ConnectionError, OSError):
            # Una punta se cortó: se cierra la otra para que su bomba termine también.
            destino.close()


async def principal() -> None:
    ruta_log = os.environ.get("LOG_PROXY")
    if not ruta_log:
        sys.exit("LOG_PROXY es obligatoria")
    if "HOSTS_PERMITIDOS" not in os.environ:
        sys.exit("HOSTS_PERMITIDOS es obligatoria (vacía = todo denegado)")
    permitidos = {h.strip().lower() for h in os.environ["HOSTS_PERMITIDOS"].split(",") if h.strip()}
    puerto_escucha = int(os.environ.get("PUERTO_PROXY", "3128"))
    host_escucha = os.environ.get("HOST_ESCUCHA", "0.0.0.0")
    puerto_destino = int(os.environ.get("PUERTO_DESTINO_PERMITIDO", "443"))

    registro = Registro(ruta_log)
    proxy = Proxy(permitidos, puerto_destino, registro)
    servidor = await asyncio.start_server(proxy.atender, host_escucha, puerto_escucha,
                                          limit=LIMITE_ENCABEZADO)
    puerto_real = servidor.sockets[0].getsockname()[1]
    registro.escribir({"ts": ahora(), "evento": "inicio",
                       "hosts_permitidos": sorted(permitidos),
                       "puerto_destino_permitido": puerto_destino,
                       "escucha": f"{host_escucha}:{puerto_real}"})

    parar = asyncio.Event()
    loop = asyncio.get_running_loop()
    for senal in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(senal, parar.set)
    await parar.wait()

    # Apagado: dejar de aceptar y cerrar los túneles abiertos; cada uno escribe su línea
    # en el `finally` de `atender` antes de que se cierre el registro.
    servidor.close()
    for tarea in list(proxy.tareas):
        tarea.cancel()
    await asyncio.gather(*proxy.tareas, return_exceptions=True)
    registro.escribir({"ts": ahora(), "evento": "fin"})
    registro.cerrar()


if __name__ == "__main__":
    asyncio.run(principal())
