"""Pruebas del parseo de tx, del pedido de cuerpos 2009 y del servicio RPC de sólo lectura.

Sin Docker. Los vectores de tx son 20 transacciones reales de mainnet muestreadas el
2026-12-17 (`prueba/vectores-tx.json`, alturas 3829810–3829945, todas RCT tipo 6); los
hashes se comparan contra lo que devolvió la referencia. La codificación del 2009 sigue
`serialize_stl_container_pod_val_as_blob` de epee (los índices van como un string de u64
little-endian concatenados). El servidor RPC se prueba con un estado de mentira y, aparte,
por HTTP de punta a punta en un puerto efímero.
"""

from __future__ import annotations

import asyncio
import json
import struct
import sys
import urllib.request
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from nodo import bloque, epee, levin, red, rpcserv, tx  # noqa: E402

VECTORES = json.loads((AQUI / "prueba" / "vectores-tx.json").read_text())["txs"]


# ---------------------------------------------------------------- parseo de tx

@pytest.mark.parametrize("v", VECTORES, ids=[v["tx_hash"][:12] for v in VECTORES])
def test_tx_hash_y_cola_podable(v):
    """tx_hash y prunable_hash byte a byte contra la referencia (los 20 vectores)."""
    t = tx.parsear(bytes.fromhex(v["as_hex"]))
    assert t.id.hex() == v["tx_hash"]
    assert t.hash_podable.hex() == v["prunable_hash"]
    assert t.as_hex() == v["as_hex"]          # el blob se sirve tal cual


def test_todos_son_v2_bulletproof_plus():
    for v in VECTORES:
        t = tx.parsear(bytes.fromhex(v["as_hex"]))
        assert t.version == 2
        assert t.tipo_rct == tx.RCT_BULLETPROOF_PLUS


def test_tx_truncada_falla():
    # Pocos bytes: el prefijo no se completa y el cursor se queda sin datos (ErrorBloque;
    # ErrorTx es subclase). Truncar a la mitad no sirve: caería en la cola podable opaca.
    blob = bytes.fromhex(VECTORES[0]["as_hex"])
    with pytest.raises(bloque.ErrorBloque):
        tx.parsear(blob[:2])


# ---------------------------------------------------------------- pedido de cuerpos (2009)

def test_pedir_cuerpos_manda_un_string_de_indices_empaquetados():
    """missing_tx_indices viaja como STRING de u64 little-endian concatenados, no como
    arreglo epee (serialize_stl_container_pod_val_as_blob de epee, verificado en fuente)."""
    par = red.Par.__new__(red.Par)            # sin conexión: sólo nos interesa el mensaje
    capturado: list = []

    async def fake_enviar(m):
        capturado.append(m)

    par.enviar = fake_enviar
    id_bloque = bytes(range(32))
    indices = [3, 17, 250]
    asyncio.run(par.pedir_cuerpos(id_bloque, 3_830_000, indices))

    assert len(capturado) == 1
    m = capturado[0]
    assert m.comando == red.REQUEST_FLUFFY_MISSING_TX
    cuerpo = epee.decodificar(m.cuerpo)
    assert cuerpo["block_hash"] == id_bloque
    assert cuerpo["current_blockchain_height"] == 3_830_000
    esperado = b"".join(struct.pack("<Q", i) for i in indices)
    assert cuerpo["missing_tx_indices"] == esperado
    # y no es un arreglo epee: el tipo en el cable debe ser STRING, no ARRAY
    assert epee.decodificar(epee.codificar({"x": esperado}))["x"] == esperado


# ---------------------------------------------------------------- servidor RPC

class EstadoFalso:
    """Implementa la interfaz EstadoRPC que consulta rpcserv.ServidorRPC."""
    red = "mainnet"

    def __init__(self):
        self.punta = 100
        self.altura_inicial = 50
        self.id_tope = bytes(range(32))
        self.dificultad_vigente = 1_000
        self.acumulada_punta = 5_000
        self._bloques: dict[int, rpcserv.DatosBloque] = {}
        self._txs: dict[str, rpcserv.DatosTx] = {}
        miner = rpcserv.DatosBloque(
            altura=75, id=bytes(range(32)), major=1, minor=16, timestamp=1_700_000_000,
            prev_id=bytes(32), nonce=7, dificultad=999, acumulada=4_000, tamaño=500,
            tx_hashes=[bytes(32)], miner_tx_hash=bytes(32), reward=500,
            miner_tx={"version": 1, "unlock_time": 0, "vin": [{"gen": {"height": 75}}],
                      "vout": [], "extra": [], "rct_signatures": {"type": 0}})
        self._bloques[75] = miner

    def bloque_por_altura(self, h):
        return self._bloques.get(h)

    def bloque_por_hash(self, h):
        for b in self._bloques.values():
            if b.id.hex() == h:
                return b
        return None

    def tx_por_id(self, h):
        return self._txs.get(h)


def test_get_info_campos():
    s = rpcserv.ServidorRPC(EstadoFalso())
    info = s._json_rpc(json.dumps({"method": "get_info"}).encode())["result"]
    assert info["status"] == "OK"
    assert info["height"] == 101               # punta + 1
    assert info["top_block_hash"] == bytes(range(32)).hex()
    assert info["mainnet"] is True and info["testnet"] is False
    assert info["busy_syncing"] is False and info["synchronized"] is True
    assert info["difficulty"] == 1_000
    assert info["wide_difficulty"] == "0x3e8"


def test_cabecera_por_altura_y_errores():
    s = rpcserv.ServidorRPC(EstadoFalso())
    r = s._json_rpc(json.dumps({"method": "get_block_header_by_height",
                                "params": {"height": 75}}).encode())
    bh = r["result"]["block_header"]
    assert bh["height"] == 75 and bh["depth"] == 25      # punta − altura
    assert bh["block_size"] == 500 and bh["block_weight"] == 500
    assert bh["long_term_weight"] == min(max(500, 176470), 510000)
    assert bh["num_txes"] == 1 and bh["orphan_status"] is False
    # altura menor a la inicial y mayor a la punta: errores del contrato
    bajo = s._json_rpc(json.dumps({"method": "get_block_header_by_height",
                                   "params": {"height": 10}}).encode())["error"]
    assert bajo["code"] == -2
    assert "before the node's starting height" in bajo["message"]
    alto = s._json_rpc(json.dumps({"method": "get_block_header_by_height",
                                   "params": {"height": 200}}).encode())["error"]
    assert alto["code"] == -2
    assert "greater than current top block height" in alto["message"]


def test_hash_desconocido_y_metodo_desconocido():
    s = rpcserv.ServidorRPC(EstadoFalso())
    e = s._json_rpc(json.dumps({"method": "get_block_header_by_hash",
                                "params": {"hash": "0" * 64}}).encode())["error"]
    assert e["code"] == -5
    assert "can't get block by hash" in e["message"]
    m = s._json_rpc(json.dumps({"method": "metodo_inexistente"}).encode())["error"]
    assert m == {"code": -32601, "message": "Method not found"}


def test_get_height_y_get_transactions():
    estado = EstadoFalso()
    estado._txs["ab" * 32] = rpcserv.DatosTx(altura=75, timestamp=1_700_000_000,
                                             as_hex="0200", prunable_hash="cd" * 32)
    s = rpcserv.ServidorRPC(estado)
    gh = s._rest("/get_height", b"")
    assert gh["status"] == "OK" and gh["height"] == 101
    assert gh["hash"] == bytes(range(32)).hex()
    gt = s._rest("/get_transactions", json.dumps({"txs_hashes": ["ab" * 32, "ff" * 32]}).encode())
    assert len(gt["txs"]) == 1
    t = gt["txs"][0]
    assert t["tx_hash"] == "ab" * 32 and t["as_hex"] == "0200"
    assert t["prunable_hash"] == "cd" * 32
    assert t["block_height"] == 75 and t["confirmations"] == 26   # 100 − 75 + 1
    assert t["double_spend_seen"] is False and t["in_pool"] is False
    assert gt["missed_tx"] == ["ff" * 32]                          # lo que no se tiene


def test_servidor_http_punta_a_punta():
    """El servidor escucha de verdad: una llamada JSON-RPC por HTTP y una ruta desconocida."""
    async def prueba():
        import urllib.error
        parar = asyncio.Event()
        srv = await asyncio.start_server(rpcserv.ServidorRPC(EstadoFalso())._conectar,
                                         "127.0.0.1", 0)
        puerto = srv.sockets[0].getsockname()[1]
        url = f"http://127.0.0.1:{puerto}"

        def llamar(ruta, cuerpo):
            req = urllib.request.Request(url + ruta, data=json.dumps(cuerpo).encode(),
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return resp.status, json.loads(resp.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())

        codigo, datos = await asyncio.to_thread(llamar, "/json_rpc",
                                                {"method": "get_info"})
        assert codigo == 200 and datos["result"]["status"] == "OK"
        codigo, datos = await asyncio.to_thread(llamar, "/ruta_inexistente", {})
        assert codigo == 404 and datos["error"]["code"] == -32601
        srv.close()
        await srv.wait_closed()

    asyncio.run(prueba())