#!/usr/bin/env python3
"""Mide por HTTP cuánto tarda la referencia en las operaciones caras del nivel bls:
emparejamiento, verificación simple, verificaciones agregadas y las KDF con los
parámetros máximos de HU-16-01 RN-3. Levanta main.py como validar.py y reporta la mediana
y el máximo de varias repeticiones, en segundos, de punta a punta (solicitud y respuesta).

Uso: python3 medir.py [--repeticiones N]
"""

from __future__ import annotations

import argparse
import os
import statistics
import subprocess
import sys
import time

from validar import AQUI, Cliente, _puerto_libre

SK = ["0x%064x" % (1000003 * (i + 1)) for i in range(16)]
MENSAJE = "0x" + "ab" * 32


def cronometrar(cliente: Cliente, ruta: str, cuerpo: dict, repeticiones: int) -> tuple[float, float]:
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        status, respuesta = cliente.post(ruta, cuerpo)
        tiempos.append(time.perf_counter() - inicio)
        if status != 200 or respuesta.get("valid") is False:
            raise SystemExit(f"{ruta}: respuesta inesperada {status} {respuesta}")
    return statistics.median(tiempos), max(tiempos)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repeticiones", type=int, default=5)
    n = parser.parse_args().repeticiones
    puerto = _puerto_libre()
    proceso = subprocess.Popen([sys.executable, str(AQUI / "main.py")],
                               env=os.environ | {"PUERTO": str(puerto)}, cwd=AQUI)
    c = Cliente(f"http://127.0.0.1:{puerto}")
    try:
        for _ in range(300):
            try:
                if c.get("/health")[0] == 200:
                    break
            except OSError:
                time.sleep(0.1)
        pks = [c.post("/v1/sk-to-pk", {"secret_key": sk})[1]["pubkey"] for sk in SK]
        firmas = [c.post("/v1/sign", {"secret_key": sk, "message": MENSAJE})[1]["signature"] for sk in SK]
        mensajes = ["0x%064x" % i for i in range(len(SK))]
        firmas_distintas = [c.post("/v1/sign", {"secret_key": sk, "message": m})[1]["signature"]
                            for sk, m in zip(SK, mensajes)]
        h = c.post("/v1/hash-to-g2", {"message": MENSAJE})[1]["compressed"]

        def agregada(lista):
            return c.post("/v1/aggregate", {"signatures": lista})[1]["signature"]

        casos = [
            ("emparejamiento (pairing)", "/v1/pairing", {"g1": pks[0], "g2": h}),
            ("firma (sign)", "/v1/sign", {"secret_key": SK[0], "message": MENSAJE}),
            ("verificación simple (verify)", "/v1/verify",
             {"pubkey": pks[0], "message": MENSAJE, "signature": firmas[0]}),
        ]
        for k in (3, 16):
            casos.append((f"fast-aggregate-verify, {k} firmantes", "/v1/fast-aggregate-verify",
                          {"pubkeys": pks[:k], "message": MENSAJE, "signature": agregada(firmas[:k])}))
            casos.append((f"aggregate-verify, {k} firmantes y mensajes", "/v1/aggregate-verify",
                          {"pubkeys": pks[:k], "messages": mensajes[:k],
                           "signature": agregada(firmas_distintas[:k])}))
        casos.append(("batch-verify, 3 tripletas", "/v1/batch-verify",
                      {"pubkeys": pks[:3], "messages": mensajes[:3], "signatures": firmas_distintas[:3]}))
        base = {"secret_key": SK[0], "password": "contraseña", "salt": "0x" + "11" * 32,
                "iv": "0x" + "22" * 16, "uuid": "00000000-0000-4000-8000-000000000000"}
        casos += [
            ("keystore scrypt por defecto (n 262144, r 8, p 1)", "/v1/keystore/encrypt",
             base | {"kdf": "scrypt"}),
            ("keystore scrypt máximo (n 262144, r 8, p 16, dklen 64)", "/v1/keystore/encrypt",
             base | {"kdf": "scrypt", "kdf_params": {"dklen": 64, "n": 262144, "r": 8, "p": 16}}),
            ("keystore pbkdf2 máximo (c 1048576, dklen 64)", "/v1/keystore/encrypt",
             base | {"kdf": "pbkdf2", "kdf_params": {"dklen": 64, "c": 1048576}}),
            ("derivación EIP-2333 m/12381/3600/0/0/0", "/v1/derive",
             {"seed": "0x" + "33" * 32, "path": "m/12381/3600/0/0/0"}),
        ]
        print(f"Python {sys.version.split()[0]}, {n} repeticiones, segundos de punta a punta")
        print("| Operación | Mediana | Máximo |\n|---|---|---|")
        for nombre, ruta, cuerpo in casos:
            mediana, maximo = cronometrar(c, ruta, cuerpo, n)
            print(f"| {nombre} | {mediana:.3f} | {maximo:.3f} |")
        return 0
    finally:
        proceso.terminate()
        proceso.wait()


if __name__ == "__main__":
    sys.exit(main())
