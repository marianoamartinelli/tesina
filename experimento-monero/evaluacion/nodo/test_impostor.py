"""Tests de `impostor.py`.

    .venv/bin/python -m pytest experimento-monero/evaluacion/nodo/test_impostor.py

Sin Docker: un upstream falso local manda mensajes Levin grandes en pedazos mientras el
impostor inyecta; se verifica que las inyecciones caen entre mensajes y el registro.
Con Docker (`monero/regtest.py`): cliente → p2p.py → impostor → monerod de regtest;
handshake, descarga, timed sync y anuncios inyectados, y la captura de p2p.py
decodificada con `decodificar_captura.py`.
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import decodificar_captura  # noqa: E402
import impostor  # noqa: E402
from monero import bloque, cliente, comandos, epee, levin, regtest  # noqa: E402
from test_monero import BLOQUES_MAINNET  # noqa: E402

P2P = AQUI.parent.parent / "pipeline" / "contenedores" / "p2p.py"
BLOB_PUNTA = bytes.fromhex(BLOQUES_MAINNET[0][0])
ENC_PUNTA = {"hash": BLOQUES_MAINNET[0][2], "height": BLOQUES_MAINNET[0][1]}


def leer(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text().splitlines() if l.strip()]


def test_argumentos():
    a = impostor.argumentos(["--escuchar", "0.0.0.0:18080", "--upstream", "ref:18080",
                             "--rpc", "http://ref:18089", "--inyectar-desde", "60",
                             "--intervalo", "300", "--registro", "r.jsonl"])
    assert a.tipos == ["pow-insuficiente", "anterior-desconocido"]
    assert a.upstream == ("ref", 18080)
    with pytest.raises(SystemExit):
        impostor.argumentos(["--escuchar", "x:1", "--upstream", "y:2", "--rpc", "u",
                             "--inyectar-desde", "1", "--intervalo", "1", "--registro", "r",
                             "--tipos", "otro"])


def test_inyecta_entre_mensajes_y_registra(tmp_path):
    """El upstream manda 3 mensajes de 300 kB de a 10 kB cada 10 ms (~0,3 s por
    mensaje) mientras el impostor inyecta cada 0,1 s: el nodo tiene que recibir un flujo
    Levin válido, con los mensajes del upstream intactos y los 2008 entre ellos."""
    grandes = [levin.notificacion(comandos.RESPONSE_GET_OBJECTS,
                                  epee.codificar({"relleno": bytes([i]) * 300_000})).serializar()
               for i in range(3)]

    async def upstream(lector, escritor):
        await lector.read(100)  # lo que mande el "nodo"
        for m in grandes:
            for i in range(0, len(m), 10_000):
                escritor.write(m[i:i + 10_000])
                await escritor.drain()
                await asyncio.sleep(0.01)
        await asyncio.sleep(0.5)
        escritor.close()

    llamadas = []

    def monto_una_vez(url, id_punta):
        """La primera vez, un monto de plantilla; después, RPC caído."""
        llamadas.append(id_punta)
        if len(llamadas) == 1:
            return 7, "plantilla"
        raise OSError("RPC caído")

    async def prueba():
        srv_up = await asyncio.start_server(upstream, "127.0.0.1", 0)
        puerto_up = srv_up.sockets[0].getsockname()[1]
        reg = impostor.Registro(tmp_path / "r.jsonl")
        imp = impostor.Impostor(("127.0.0.1", puerto_up), "sin-rpc", 0.05, 0.1,
                                ["pow-insuficiente", "anterior-desconocido"], reg,
                                obtener_punta=lambda url: (ENC_PUNTA, BLOB_PUNTA),
                                obtener_monto=monto_una_vez)
        srv = await asyncio.start_server(imp.atender, "127.0.0.1", 0)
        lector, escritor = await asyncio.open_connection(*srv.sockets[0].getsockname()[:2])
        escritor.write(comandos.ping().serializar())
        await escritor.drain()
        parser, recibidos, falso_pedido = levin.Lector(), [], False
        while datos := await lector.read(65536):
            for m in parser.alimentar(datos):
                recibidos.append(m)
                if m.comando == comandos.NEW_FLUFFY_BLOCK and not falso_pedido:
                    b = bloque.parsear(epee.decodificar(m.cuerpo)["b"]["block"])
                    pedido = levin.notificacion(comandos.REQUEST_FLUFFY_MISSING_TX, epee.codificar(
                        {"block_hash": b.id(), "current_blockchain_height": epee.u64(b.altura + 1),
                         "missing_tx_indices": epee.arreglo(epee.UINT64, [])}))
                    escritor.write(pedido.serializar())
                    await escritor.drain()
                    falso_pedido = True
        escritor.close()
        await asyncio.sleep(0.1)
        srv.close()
        srv_up.close()
        reg.cerrar()
        return recibidos, parser.pendientes

    recibidos, pendientes = asyncio.run(asyncio.wait_for(prueba(), 30))
    assert pendientes == 0
    assert [m.crudo for m in recibidos if m.comando != comandos.NEW_FLUFFY_BLOCK] == grandes
    fluffy = [m for m in recibidos if m.comando == comandos.NEW_FLUFFY_BLOCK]
    assert len(fluffy) >= 5
    # al menos una inyección cayó en medio de la transmisión de los mensajes grandes
    posiciones = [i for i, m in enumerate(recibidos) if m.comando == comandos.NEW_FLUFFY_BLOCK]
    assert any(0 < p < len(recibidos) - 1 for p in posiciones)

    eventos = leer(tmp_path / "r.jsonl")
    inyecciones = [e for e in eventos if e["evento"] == "inyeccion"]
    assert len(inyecciones) == len(fluffy)
    assert [e["tipo"] for e in inyecciones[:2]] == ["pow-insuficiente", "anterior-desconocido"]
    primero = bloque.parsear(epee.decodificar(fluffy[0].cuerpo)["b"]["block"])
    assert inyecciones[0]["id"] == primero.id().hex()
    assert inyecciones[0]["prev_id"] == ENC_PUNTA["hash"]
    assert inyecciones[0]["altura"] == ENC_PUNTA["height"] + 1
    assert inyecciones[0]["current_blockchain_height"] == ENC_PUNTA["height"] + 2
    assert inyecciones[1]["prev_id"] != ENC_PUNTA["hash"]
    assert llamadas[0] == ENC_PUNTA["hash"]
    assert (inyecciones[0]["monto"], inyecciones[0]["origen_monto"]) == (7, "plantilla")
    assert primero.tx_minado.salidas[0].monto == 7
    # sin monto del RPC: el de la punta (bloque 2751506, 0,6 XMR) y el error registrado
    assert (inyecciones[1]["monto"], inyecciones[1]["origen_monto"]) == (600000000000, "punta")
    assert "RPC caído" in inyecciones[1]["detalle_monto"]
    ref = [e for e in eventos if e["evento"] == "referencia_falso"]
    assert ref and ref[0]["campo"] == "block_hash" and ref[0]["id"] == inyecciones[0]["id"]
    fin = [e for e in eventos if e["evento"] == "fin_conexion"][0]
    assert fin["cierre"] == "upstream"
    assert fin["bytes_upstream_a_nodo"] == sum(map(len, grandes))
    assert fin["bytes_inyectados"] == sum(len(m.crudo) for m in fluffy)
    assert fin["inyecciones"] == len(fluffy)


def test_upstream_caido(tmp_path):
    async def prueba():
        reg = impostor.Registro(tmp_path / "r.jsonl")
        imp = impostor.Impostor(("127.0.0.1", 1), "x", 0, 1, ["pow-insuficiente"], reg)
        srv = await asyncio.start_server(imp.atender, "127.0.0.1", 0)
        lector, escritor = await asyncio.open_connection(*srv.sockets[0].getsockname()[:2])
        assert await lector.read() == b""
        escritor.close()
        srv.close()
        reg.cerrar()
    asyncio.run(asyncio.wait_for(prueba(), 15))
    fin = [e for e in leer(tmp_path / "r.jsonl") if e["evento"] == "fin_conexion"][0]
    assert fin["cierre"] == "error_upstream"


# ================================================================ con regtest

requiere_docker = pytest.mark.skipif(not regtest.hay_docker(),
                                     reason=f"sin Docker o sin la imagen {regtest.IMAGEN}")


@pytest.fixture(scope="module")
def par_regtest():
    regtest.arrancar()
    try:
        regtest.generar(regtest.RPC, 150)
        yield regtest.RPC
    finally:
        regtest.parar()


@requiere_docker
def test_regtest_a_traves_del_impostor(par_regtest, tmp_path):
    """cliente → p2p.py → impostor → monerod. El handshake, la descarga y un timed sync
    de monerod (con su respuesta) pasan por el impostor sin que nadie corte; el cliente
    recibe y decodifica los anuncios inyectados. Espera hasta 75 s el timed sync."""
    py = sys.executable
    reg = tmp_path / "impostor.jsonl"
    captura = tmp_path / "p2p"

    async def prueba():
        imp = await asyncio.create_subprocess_exec(
            py, str(AQUI / "impostor.py"), "--escuchar", "127.0.0.1:49180",
            "--upstream", f"127.0.0.1:{regtest.PUERTO_P2P}", "--rpc", par_regtest,
            "--inyectar-desde", "2", "--intervalo", "3", "--registro", str(reg))
        env = dict(os.environ, DESTINO_HOST="127.0.0.1", DESTINO_PUERTO="49180",
                   PUERTO_ESCUCHA="49190", HOST_ESCUCHA="127.0.0.1", DIR_CAPTURA=str(captura))
        p2p = await asyncio.create_subprocess_exec(py, str(P2P), env=env)
        c = cliente.Cliente()
        try:
            for _ in range(50):  # esperar a que los dos escuchen
                try:
                    await c.conectar("127.0.0.1", 49190)
                    break
                except OSError:
                    await asyncio.sleep(0.1)
            bloques = await c.descargar()
            limite = asyncio.get_running_loop().time() + 75
            while asyncio.get_running_loop().time() < limite:
                comandos_recibidos = [m.comando for _, m in c.recibidos]
                if comandos.TIMED_SYNC in comandos_recibidos and \
                        comandos_recibidos.count(comandos.NEW_FLUFFY_BLOCK) >= 2:
                    break
                await asyncio.sleep(0.5)
            await asyncio.sleep(0.5)
            return bloques, list(c.recibidos), [m for _, m in c.enviados], c.abierta
        finally:
            await c.cerrar()
            await asyncio.sleep(0.3)
            for p in (p2p, imp):
                p.send_signal(signal.SIGTERM)
                await p.wait()

    bloques, recibidos, enviados, abierta = asyncio.run(asyncio.wait_for(prueba(), 150))
    assert abierta
    punta = regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]
    assert bloques[-1].id().hex() == punta["hash"]
    assert comandos.TIMED_SYNC in [m.comando for _, m in recibidos]
    assert any(m.comando == comandos.TIMED_SYNC and m.es_respuesta for m in enviados)

    fluffy = [bloque.parsear(epee.decodificar(m.cuerpo)["b"]["block"])
              for _, m in recibidos if m.comando == comandos.NEW_FLUFFY_BLOCK]
    eventos = leer(reg)
    inyecciones = [e for e in eventos if e["evento"] == "inyeccion"]
    assert [b.id().hex() for b in fluffy] == [e["id"] for e in inyecciones][:len(fluffy)]
    assert fluffy[0].prev_id.hex() == punta["hash"] and fluffy[0].altura == punta["height"] + 1
    assert fluffy[1].prev_id.hex() != punta["hash"]
    fin = [e for e in eventos if e["evento"] == "fin_conexion"][0]
    assert fin["cierre"] == "nodo" and fin["bytes_upstream_a_nodo"] > 0

    # La captura de p2p.py (tramo cliente–impostor) se decodifica entera y trae los 2008.
    lineas = list(decodificar_captura.decodificar(captura))
    assert not [e for e in lineas if "error" in e or e["error_payload"]]
    ids = [bloque.parsear(bytes.fromhex(e["payload"]["b"]["block"])).id().hex()
           for e in lineas if e["comando"] == comandos.NEW_FLUFFY_BLOCK]
    assert ids == [e["id"] for e in inyecciones]


def _relayar(crudo: bytes, espera: float = 3):
    """Manda a monerod de regtest, por una conexión directa, un mensaje tal cual lo
    inyectó el impostor. Devuelve si la conexión sigue abierta después de `espera`."""
    async def prueba():
        c = cliente.Cliente()
        try:
            await c.conectar("127.0.0.1", regtest.PUERTO_P2P)
            await c.enviar(levin.Lector().alimentar(crudo)[0])
            await asyncio.sleep(espera)
            return c.abierta
        finally:
            await c.cerrar()
    return asyncio.run(asyncio.wait_for(prueba(), 60))


def _inyectados_por_el_impostor(rpc_url: str, registro: Path, n: int = 2) -> list[levin.Mensaje]:
    """Conecta un cliente al impostor (upstream = regtest) y junta los primeros `n`
    anuncios inyectados: pow-insuficiente, anterior-desconocido, …"""
    async def prueba():
        imp = await asyncio.create_subprocess_exec(
            sys.executable, str(AQUI / "impostor.py"), "--escuchar", "127.0.0.1:49181",
            "--upstream", f"127.0.0.1:{regtest.PUERTO_P2P}", "--rpc", rpc_url,
            "--inyectar-desde", "0.5", "--intervalo", "1", "--registro", str(registro))
        c = cliente.Cliente()
        try:
            for _ in range(50):
                try:
                    await c.conectar("127.0.0.1", 49181)
                    break
                except OSError:
                    await asyncio.sleep(0.1)
            return [await c.esperar(comandos.NEW_FLUFFY_BLOCK, timeout=20) for _ in range(n)]
        finally:
            await c.cerrar()
            imp.send_signal(signal.SIGTERM)
            await imp.wait()
    return asyncio.run(asyncio.wait_for(prueba(), 60))


def _id(m: levin.Mensaje) -> str:
    return bloque.parsear(epee.decodificar(m.cuerpo)["b"]["block"]).id().hex()


@requiere_docker
def test_regtest_bloques_del_impostor_rompen_solo_lo_suyo(par_regtest, tmp_path):
    """Los bloques que inyecta el impostor, reenviados tal cual a monerod:

    1. con `--fixed-difficulty 1`, el `pow-insuficiente` queda como punta: el monto de
       la plantilla es la recompensa exacta y lo único en juego es la prueba de trabajo;
    2. con dificultad fija 10¹² (rearranque con `--keep-fakechain`), monerod lo rechaza
       por prueba de trabajo y no por recompensa, y el `anterior-desconocido` lo marca
       huérfano. Va último: deja el nodo con dificultad alta y la IP con 10 de puntaje.
    """
    reg = tmp_path / "impostor.jsonl"
    pow1, _ = _inyectados_por_el_impostor(par_regtest, reg)
    assert _relayar(pow1.crudo)
    assert regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]["hash"] == _id(pow1)

    regtest.arrancar_nodo(10**12)
    regtest.esperar_sincronizado(120)
    punta = regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]
    assert punta["hash"] == _id(pow1)  # --keep-fakechain conservó la cadena
    pow2, anterior2 = _inyectados_por_el_impostor(par_regtest, reg)
    assert not _relayar(pow2.crudo)
    assert _relayar(anterior2.crudo)
    log = regtest.log(3000)
    id_pow2, id_ant2 = _id(pow2), _id(anterior2)
    tramo = log.split(f"Block with id: <{id_pow2}>")[1].split("Block verification failed")[0]
    assert "does not have enough proof of work" in tramo
    assert "spend too much money" not in log.split(id_pow2)[-1]
    assert "incorrect miner transaction" not in log.split(id_pow2)[-1]
    assert f"orphaned and rejected, id = <{id_ant2}>" in log
    assert regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]["hash"] == punta["hash"]

    inyecciones = [e for e in leer(reg) if e["evento"] == "inyeccion"]
    assert {e["origen_monto"] for e in inyecciones} == {"plantilla"}
    assert {e["id"] for e in inyecciones} >= {_id(pow1), id_pow2, id_ant2}
