"""Tests del paquete `monero/` y de `decodificar_captura.py`.

    .venv/bin/python -m pytest experimento-monero/evaluacion/nodo/test_monero.py

Los tests sin Docker usan vectores fijos (bloques de la red principal publicados en la
documentación del RPC, vectores de tree hash de monero, capturas reales de regtest en
`monero/vectores/`). Los que llevan `regtest` levantan un par de `monerod --regtest`
propio (`monero/regtest.py`) y se saltean sin Docker o sin la imagen.
"""

from __future__ import annotations

import asyncio
import struct
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import decodificar_captura  # noqa: E402
from monero import bloque, cliente, comandos, epee, levin, regtest, rpc  # noqa: E402

VECTORES = AQUI / "monero" / "vectores"

# Bloques 2751506 (sin txs) y 2751210 (2 txs) de la red principal, de los ejemplos de
# get_block en corpus/documentos/monerodocs-monerod-rpc.md.
BLOQUES_MAINNET = [
    ("1010c58bab9b06b27bdecfc6cd0a46172d136c08831cf67660377ba992332363228b1b722781e7807e07f502cef8a7"
     "0101ff92f8a7010180e0a596bb1103d7cbf826b665d7a532c316982dc8dbc24f285cbc18bbcc27c7164cd9b3277a85"
     "d034019f629d8b36bd16a2bfce3ea80c31dc4d8762c67165aec21845494e32b7582fe00211000000297a787a00000000"
     "0000000000000000",
     2751506, "43bd1f2b6556dcafa413d8372974af59e4e8f37dbf74dc6b2a9b7212d0577428",
     "e49b854c5f339d7410a77f2a137281d8042a0ffc7ef9ab24cd670b67139b24cd"),
    ("1010d8faa89b06f8a36d0dbe4d27d2f52160000563896048d71067c31e99a3869bf9b7142227bb5328010b02a6f6a7"
     "0101ffeaf5a70101a08bc8b3bb11036d6713f5aa552a1aaf33baed7591f795b86daf339e51029a9062dfe09f0f909b31"
     "2b0124d6023d591c4d434000e5e31c6db718a1e96e865939930e90a7042a1cd4cbd202083786a78452fdfc000002a89e"
     "380a44d8dfc64b551baa171447a0f9c9262255be6e8f8ef10896e36e2bf90c4d343e416e394ad9cc10b7d2df7b2f3937"
     "0a554730f75dfcb04944bd62c299",
     2751210, "86d421322b700166dde2d7eba1cc8600925ef640abf6c0a2cc8ce0d6dd90abfd",
     "dabe07900d3123ed895612f4a151adb3e39681b145f0f85bfee23ea1fe47acf2"),
]


# ================================================================ Levin

def test_levin_encabezado_y_lector_incremental():
    m1 = comandos.ping()
    m2 = levin.respuesta(comandos.PING, b"x" * 70000)
    flujo = m1.serializar() + m2.serializar()
    assert len(m1.encabezado()) == 33
    assert flujo[:8] == bytes.fromhex("0121010101010101")
    lector = levin.Lector()
    recibidos = []
    for i in range(0, len(flujo), 7):  # de a 7 bytes: corta encabezados y cuerpos
        recibidos += lector.alimentar(flujo[i:i + 7])
    assert recibidos == [m1, m2]
    assert b"".join(m.crudo for m in recibidos) == flujo
    assert lector.pendientes == 0 and lector.consumidos == len(flujo)
    assert recibidos[0].espera_respuesta and not recibidos[0].es_respuesta
    assert recibidos[1].es_respuesta and recibidos[1].codigo == 1


def test_levin_rechaza_firma_y_tamano():
    with pytest.raises(levin.ErrorLevin):
        levin.Lector().alimentar(b"\x00" * 33)
    grande = levin.Mensaje(1001, b"").encabezado()
    grande = grande[:8] + struct.pack("<Q", 10**9) + grande[16:]
    with pytest.raises(levin.ErrorLevin):
        levin.Lector().alimentar(grande)


# ================================================================ epee

EJEMPLO_PORTABLE_STORAGE = bytes.fromhex("""
01 11 01 01 01 01 02 01 01 14 0b 73 68 6f 72 74 5f 71 75 6f 74 65 0a 80 47 69 76 65 20 6d
65 20 6c 69 62 65 72 74 79 20 6f 72 20 67 69 76 65 20 6d 65 20 64 65 61 74 68 0a 6c 6f 6e
67 5f 71 75 6f 74 65 0a 41 01 4d 6f 6e 65 72 6f 20 69 73 20 6d 6f 72 65 20 74 68 61 6e 20
6a 75 73 74 20 61 20 74 65 63 68 6e 6f 6c 6f 67 79 2e 20 49 74 27 73 20 61 6c 73 6f 20 77
68 61 74 20 74 68 65 20 74 65 63 68 6e 6f 6c 6f 67 79 20 73 74 61 6e 64 73 20 66 6f 72 2e
10 73 69 67 6e 65 64 5f 33 32 62 69 74 5f 69 6e 74 02 82 51 33 01 0e 61 72 72 61 79 5f 6f
66 5f 62 6f 6f 6c 73 8b 10 01 00 01 01 0e 6e 65 73 74 65 64 5f 73 65 63 74 69 6f 6e 0c 08
06 64 6f 75 62 6c 65 09 9a 99 99 99 99 99 1b c0 12 75 6e 73 69 67 6e 65 64 5f 36 34 62 69
74 5f 69 6e 74 05 c7 71 ac b5 af 98 32 9a""")


def test_epee_ejemplo_de_la_documentacion():
    """El ejemplo completo de docs/PORTABLE_STORAGE.md: decodifica y vuelve a los mismos
    bytes."""
    plano = epee.decodificar(EJEMPLO_PORTABLE_STORAGE)
    assert plano == {
        "short_quote": b"Give me liberty or give me death",
        "long_quote": b"Monero is more than just a technology. It's also what the technology "
                      b"stands for.",
        "signed_32bit_int": 20140418,
        "array_of_bools": [True, False, True, True],
        "nested_section": {"double": -6.9, "unsigned_64bit_int": 11111111111111111111},
    }
    assert epee.codificar(epee.decodificar(EJEMPLO_PORTABLE_STORAGE, tipado=True)) \
        == EJEMPLO_PORTABLE_STORAGE


def test_epee_varint_de_la_documentacion():
    for valor, hexa in [(0, "00"), (7, "1c"), (101, "9501"), (17000, "a2090100"),
                        (7942319744, "03ba986507000000")]:
        assert epee.codificar_varint(valor).hex() == hexa
        assert epee.leer_varint(bytes.fromhex(hexa), 0) == (valor, len(hexa) // 2)


def test_epee_todos_los_tipos_y_arreglos_anidados():
    raiz = {
        "i64": epee.i64(-5), "i32": epee.i32(-6), "i16": epee.Tipado(epee.INT16, -7),
        "i8": epee.Tipado(epee.INT8, -8), "u64": epee.u64(2**64 - 1), "u32": epee.u32(7),
        "u16": epee.u16(65535), "u8": epee.u8(255), "d": 1.5, "s": b"\x00\xff",
        "b": True, "o": {"x": epee.u8(1)},
        "a_u64": epee.arreglo(epee.UINT64, [1, 2]),
        "a_vacio": epee.arreglo(epee.STRING, []),
        "a_obj": [{"k": b"v"}, {"k": b"w"}],
        "anidado": epee.Tipado(epee.ARRAY, [b"a", b"b"]),
        "arr_de_arr": epee.arreglo(epee.ARRAY, [epee.arreglo(epee.UINT8, [1, 2]),
                                                epee.arreglo(epee.STRING, [b"z"])]),
    }
    datos = epee.codificar(raiz)
    tipado = epee.decodificar(datos, tipado=True)
    assert epee.codificar(tipado) == datos
    plano = epee.decodificar(datos)
    assert plano["i8"] == -8 and plano["u64"] == 2**64 - 1 and plano["a_vacio"] == []
    assert plano["anidado"] == [b"a", b"b"]
    assert plano["arr_de_arr"] == [[1, 2], [b"z"]]
    assert epee.a_json(plano)["s"] == "00ff"


def test_epee_errores():
    with pytest.raises(epee.ErrorEpee):
        epee.codificar({"n": 5})  # entero sin tipo
    with pytest.raises(epee.ErrorEpee):
        epee.decodificar(b"\x00" * 10)
    with pytest.raises(epee.ErrorEpee):
        epee.decodificar(epee.codificar({"s": b"abc"})[:-1])
    with pytest.raises(epee.ErrorEpee):
        epee.decodificar(epee.codificar({"s": b"abc"}) + b"\x00")


# ================================================================ comandos

def test_handshake_tipos():
    nodo = comandos.basic_node_data(peer_id=42)
    sync = comandos.core_sync_data(5, 2**64 + 3, b"\x11" * 32, 16)
    m = comandos.handshake(nodo, sync)
    assert m.comando == 1001 and m.espera_respuesta and m.flags == levin.FLAG_REQUEST
    t = epee.decodificar(m.cuerpo, tipado=True)
    pd = t["payload_data"].valor
    assert pd["cumulative_difficulty"] == epee.u64(3)
    assert pd["cumulative_difficulty_top64"] == epee.u64(1)
    assert pd["top_version"] == epee.u8(16)
    assert t["node_data"].valor["network_id"].valor == comandos.NETWORK_ID_MAINNET


def test_fluffy_y_pedidos():
    m = comandos.new_fluffy_block(b"blob", 10)
    assert m.comando == 2008 and not m.espera_respuesta and m.codigo == 0
    assert epee.decodificar(m.cuerpo) == {"b": {"block": b"blob"}, "current_blockchain_height": 10}
    ids = [bytes([i]) * 32 for i in range(3)]
    assert comandos.blob_a_hashes(epee.decodificar(comandos.request_chain(ids).cuerpo)["block_ids"]) == ids
    with pytest.raises(ValueError):
        comandos.request_get_objects([b"\x00" * 32] * 101)


# ================================================================ bloques

@pytest.mark.parametrize("blob,altura,id_,hash_minado", BLOQUES_MAINNET)
def test_bloques_mainnet_de_la_documentacion(blob, altura, id_, hash_minado):
    b = bloque.parsear(bytes.fromhex(blob))
    assert b.altura == altura
    assert b.id().hex() == id_
    assert b.tx_minado.hash().hex() == hash_minado
    assert b.serializar().hex() == blob
    assert all(s.view_tag is not None for s in b.tx_minado.salidas)


def test_tree_hash_vectores_de_monero():
    """tests/hash/tests-tree.txt de monero (1 a 16 hashes)."""
    lineas = (VECTORES / "tests-tree.txt").read_text().split("\n")
    casos = [l.split() for l in lineas if l.strip()]
    assert len(casos) == 16
    for raiz, concatenados in casos:
        b = bytes.fromhex(concatenados)
        assert bloque.tree_hash([b[i:i + 32] for i in range(0, len(b), 32)]).hex() == raiz


def test_varint_cryptonote():
    for n in (0, 1, 127, 128, 300, 2**63, 2**64 - 1):
        assert bloque.leer_varint(bloque.codificar_varint(n), 0) == (n, len(bloque.codificar_varint(n)))
    with pytest.raises(bloque.ErrorBloque):
        bloque.leer_varint(b"\x80\x00", 0)  # no mínimo
    with pytest.raises(bloque.ErrorBloque):
        bloque.leer_varint(b"\xff" * 9 + b"\x02", 0)  # más de 64 bits


def test_fabricar_invalido_reserializa_altura():
    punta = bloque.parsear(bytes.fromhex(BLOQUES_MAINNET[0][0]))
    id_punta = punta.id()
    # Altura 127 → 128: el varint de la altura pasa de 1 a 2 bytes.
    punta.tx_minado.altura, punta.tx_minado.unlock_time = 127, 187
    falso = bloque.fabricar_invalido("pow-insuficiente", punta.serializar(), id_punta, ahora=1700000000)
    assert falso.altura == 128 and falso.tx_minado.unlock_time == 188
    assert falso.prev_id == id_punta and falso.tx_hashes == [] and falso.timestamp == 1700000000
    assert bloque.parsear(falso.serializar()) == falso
    assert len(falso.serializar()) == len(punta.serializar()) + 1  # sólo crece la altura
    otro = bloque.fabricar_invalido("anterior-desconocido", punta.serializar(), id_punta)
    assert otro.prev_id != id_punta and otro.altura == 128
    con_monto = bloque.fabricar_invalido("pow-insuficiente", punta.serializar(), monto=5)
    assert con_monto.tx_minado.salidas[0].monto == 5
    with pytest.raises(ValueError):
        bloque.fabricar_invalido("otro", punta.serializar())


def test_recompensa_base():
    # Génesis: 0 monedas generadas, objetivo de 60 s ⇒ (2⁶⁴ − 1) >> 20; monerod registra
    # "block reward: 17.592186044415" al crear el génesis de regtest.
    assert rpc.recompensa_base(0, 1) == 17_592_186_044_415
    # Emisión de cola: 0,6 XMR por bloque de 120 s (bloque 2751506 de la red principal,
    # reward 600000000000 sin txs).
    assert rpc.recompensa_base(2**64 - 2**50, 16) == 600_000_000_000


# ================================================================ decodificar_captura

def _decodificado(nombre: str) -> list[dict]:
    return list(decodificar_captura.decodificar(VECTORES / nombre))


def test_decodificar_capturas_reales():
    """Las dos capturas son de la misma sesión (2026-12-01): cliente → p2p.py → impostor
    → monerod de regtest. La de p2p.py es el tramo cliente–impostor; el pcap (tcpdump en
    el espacio de red de monerod) el tramo impostor–monerod. Deben coincidir salvo los
    4 anuncios que inyectó el impostor."""
    p2p = _decodificado("regtest-p2p-conexion-000001.jsonl")
    pcap = _decodificado("regtest.pcap")
    assert not [e for e in p2p + pcap if "error" in e or e["error_payload"]]
    inyectados = [e for e in p2p if e["comando"] == comandos.NEW_FLUFFY_BLOCK]
    assert len(inyectados) == 4 and all(e["sentido"] == "al_cliente" for e in inyectados)
    sentidos = {"al_destino": "cliente_a_servidor", "al_cliente": "servidor_a_cliente"}
    resto = [(sentidos[e["sentido"]], e["comando"], e["payload"]) for e in p2p
             if e["comando"] != comandos.NEW_FLUFFY_BLOCK]
    assert resto == [(e["sentido"], e["comando"], e["payload"]) for e in pcap]
    assert [e["nombre"] for e in pcap][:4] == ["handshake", "handshake", "notify_request_chain",
                                              "notify_response_chain_entry"]
    for e in inyectados:
        b = bloque.parsear(bytes.fromhex(e["payload"]["b"]["block"]))
        assert e["payload"]["current_blockchain_height"] == b.altura + 1


def _pcap_sintetico(segmentos: list[tuple[str, int, int, bytes]]) -> bytes:
    """pcap Ethernet/IPv4 con segmentos (origen, seq, flags, datos) entre A y B."""
    ips = {"A": (bytes([10, 0, 0, 1]), 40000), "B": (bytes([10, 0, 0, 2]), 18080)}
    salida = bytearray(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
    for i, (origen, seq, flags, datos) in enumerate(segmentos):
        (sip, sp), (dip, dp) = ips[origen], ips["B" if origen == "A" else "A"]
        tcp = struct.pack(">HHIIBBHHH", sp, dp, seq, 0, 5 << 4, flags, 65535, 0, 0) + datos
        ip = struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), 0, 0, 64, 6, 0, sip, dip) + tcp
        trama = b"\x00" * 12 + b"\x08\x00" + ip
        salida += struct.pack("<IIII", 1700000000 + i, 0, len(trama), len(trama)) + trama
    return bytes(salida)


def test_pcap_reensambla_desorden_y_retransmision(tmp_path):
    m1 = comandos.handshake(comandos.basic_node_data(peer_id=1),
                            comandos.core_sync_data(1, 1, b"\x00" * 32, 1)).serializar()
    m2 = comandos.ping().serializar()
    r = comandos.respuesta_ping(7).serializar()
    flujo = m1 + m2
    a, b, c = flujo[:50], flujo[50:200], flujo[200:]
    isn_a, isn_b = 1000, 2**32 - 10  # el de B da la vuelta del contador
    segs = [("A", isn_a, 0x02, b""), ("B", isn_b, 0x12, b""),
            ("A", isn_a + 1 + 50, 0x18, b),          # llega antes que el primero
            ("A", isn_a + 1, 0x18, a),
            ("A", isn_a + 1, 0x18, a),               # retransmisión
            ("B", (isn_b + 1) & 0xFFFFFFFF, 0x18, r),
            ("A", isn_a + 1 + 200, 0x18, c)]
    ruta = tmp_path / "s.pcap"
    ruta.write_bytes(_pcap_sintetico(segs))
    salida = list(decodificar_captura.decodificar(ruta))
    assert [(e["sentido"], e["nombre"]) for e in salida] == [
        ("servidor_a_cliente", "ping"), ("cliente_a_servidor", "handshake"),
        ("cliente_a_servidor", "ping")]
    assert salida[0]["payload"] == {"status": "4f4b", "peer_id": 7}
    assert salida[1]["flujo"] == "10.0.0.1:40000->10.0.0.2:18080"


# ================================================================ contra monerod de regtest

requiere_docker = pytest.mark.skipif(not regtest.hay_docker(),
                                     reason=f"sin Docker o sin la imagen {regtest.IMAGEN}")
N_BLOQUES = 130  # cruza la altura 128, donde el varint de la altura pasa a 2 bytes


@pytest.fixture(scope="module")
def par_regtest():
    regtest.arrancar()
    try:
        regtest.generar(regtest.RPC, N_BLOQUES)
        yield regtest.RPC
    finally:
        regtest.parar()


def correr(corrutina, timeout=120):
    return asyncio.run(asyncio.wait_for(corrutina, timeout))


@requiere_docker
def test_regtest_ids_hash_minado_y_blob(par_regtest):
    encabezados = regtest.json_rpc(par_regtest, "get_block_headers_range",
                                   {"start_height": 0, "end_height": N_BLOQUES})["headers"]
    assert len(encabezados) == N_BLOQUES + 1
    assert encabezados[0]["hash"] == cliente.ID_GENESIS_MAINNET.hex()
    for h in encabezados:
        blob = bytes.fromhex(regtest.json_rpc(par_regtest, "get_block", {"height": h["height"]})["blob"])
        b = bloque.parsear(blob)
        assert (b.altura, b.id().hex(), b.tx_minado.hash().hex()) == \
               (h["height"], h["hash"], h["miner_tx_hash"])
        assert b.serializar() == blob


@requiere_docker
def test_regtest_hashing_blob_de_la_plantilla(par_regtest):
    t = regtest.json_rpc(par_regtest, "get_block_template",
                         {"wallet_address": regtest.DIRECCION, "reserve_size": 8})
    b = bloque.parsear(bytes.fromhex(t["blocktemplate_blob"]))
    assert b.hashing_blob().hex() == t["blockhashing_blob"]
    assert b.altura == t["height"]


@requiere_docker
def test_regtest_monto_sin_txs(par_regtest):
    """La plantilla (sin txs en regtest) y la fórmula sobre get_miner_data dan el mismo
    monto."""
    punta = regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]
    monto, origen = rpc.monto_sin_txs(par_regtest, punta["hash"])
    m = regtest.json_rpc(par_regtest, "get_miner_data")
    assert origen == "plantilla"
    assert monto == rpc.recompensa_base(m["already_generated_coins"], m["major_version"])
    with pytest.raises(rpc.ErrorRPC):
        rpc.monto_sin_txs(par_regtest, "00" * 32)


@requiere_docker
def test_regtest_cliente_handshake_y_descarga(par_regtest):
    async def prueba():
        c = cliente.Cliente()
        try:
            datos = await c.conectar("127.0.0.1", regtest.PUERTO_P2P)
            bloques = await c.descargar()
            return datos, bloques, c.abierta
        finally:
            await c.cerrar()
    datos, bloques, abierta = correr(prueba())
    assert datos["node_data"]["network_id"] == comandos.NETWORK_ID_MAINNET
    punta = regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]
    assert datos["payload_data"]["top_id"].hex() == punta["hash"]
    assert len(bloques) == punta["height"] and bloques[-1].id().hex() == punta["hash"]
    assert abierta


@requiere_docker
def test_regtest_fluffy_de_monerod_igual_al_construido(par_regtest):
    """Con el cliente conectado, se genera un bloque: monerod lo anuncia con 2008 y el
    mensaje que arma `comandos.new_fluffy_block` con el mismo blob es idéntico."""
    async def prueba():
        c = cliente.Cliente()
        try:
            await c.conectar("127.0.0.1", regtest.PUERTO_P2P)
            await asyncio.to_thread(regtest.generar, par_regtest, 1)
            return await c.esperar(comandos.NEW_FLUFFY_BLOCK, timeout=30)
        finally:
            await c.cerrar()
    m = correr(prueba())
    d = epee.decodificar(m.cuerpo)
    assert comandos.new_fluffy_block(d["b"]["block"], d["current_blockchain_height"]).serializar() == m.crudo


def _mandar_falso(tipo: str, monto_de_plantilla: bool = False, espera: float = 3):
    async def prueba():
        c = cliente.Cliente()
        try:
            await c.conectar("127.0.0.1", regtest.PUERTO_P2P)
            enc, blob = regtest.punta(regtest.RPC)
            monto = None
            if monto_de_plantilla:
                t = regtest.json_rpc(regtest.RPC, "get_block_template",
                                     {"wallet_address": regtest.DIRECCION, "reserve_size": 8})
                monto = bloque.parsear(bytes.fromhex(t["blocktemplate_blob"])).tx_minado.salidas[0].monto
            falso = bloque.fabricar_invalido(tipo, blob, bytes.fromhex(enc["hash"]), monto=monto)
            n = len(c.recibidos)
            await c.enviar(comandos.new_fluffy_block(falso.serializar(), falso.altura + 1))
            await asyncio.sleep(espera)
            return falso, [m for _, m in c.recibidos[n:]], c.abierta
        finally:
            await c.cerrar()
    return correr(prueba())


@requiere_docker
def test_regtest_anterior_desconocido_pide_la_cadena(par_regtest):
    """monerod lo marca huérfano y le pide la cadena al que lo anunció; no corta."""
    falso, recibidos, abierta = _mandar_falso("anterior-desconocido")
    assert abierta
    assert comandos.REQUEST_CHAIN in [m.comando for m in recibidos]
    assert "orphaned and rejected" in regtest.log()


@requiere_docker
def test_regtest_con_dificultad_1_el_falso_pasa(par_regtest):
    """Con --fixed-difficulty 1 todo hash cumple: un `pow-insuficiente` con el monto de
    get_block_template queda como punta. Prueba que el bloque fabricado es válido salvo
    por la prueba de trabajo, y que en regtest con dificultad 1 este tipo no sirve."""
    falso, _, abierta = _mandar_falso("pow-insuficiente", monto_de_plantilla=True)
    assert abierta
    punta = regtest.json_rpc(par_regtest, "get_last_block_header")["block_header"]
    assert punta["hash"] == falso.id().hex()


@requiere_docker
def test_regtest_dificultad_alta_rechaza_y_banea(par_regtest):
    """Con --fixed-difficulty 10¹² (rearranque con --keep-fakechain): el primer bloque
    sin PoW corta la conexión ("does not have enough proof of work") y suma 10 de
    puntaje; el segundo supera el umbral (> 10) y monerod bloquea la IP. Va último: el
    bloqueo alcanza también al RPC desde esa IP."""
    regtest.arrancar_nodo(10**12)
    regtest.esperar_sincronizado(120)
    altura = regtest.json_rpc(regtest.RPC, "get_info")["height"]
    falso, _, abierta = _mandar_falso("pow-insuficiente", monto_de_plantilla=True)
    assert not abierta
    log = regtest.log(2000)
    assert f"Block with id: <{falso.id().hex()}>" in log
    assert "does not have enough proof of work" in log
    assert regtest.json_rpc(regtest.RPC, "get_info")["height"] == altura
    assert "blocked" not in log.split(falso.id().hex())[-1]
    falso2, _, _ = _mandar_falso("pow-insuficiente", monto_de_plantilla=True)
    log = regtest.log(2000)
    assert "Host" in log.split(falso2.id().hex())[-1] and "blocked." in log.split(falso2.id().hex())[-1]
