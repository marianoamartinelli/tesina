"""Consenso mínimo y estado de la cadena: dificultad, clave de RandomX, prueba de trabajo,
punta por trabajo acumulado y reorganizaciones.

Reglas (libro de Cuprate, capítulos «Difficulty» y «PoW», en el corpus):

- Dificultad del bloque de altura h: con los bloques de altura max(1, h − 735) … h − 1
  (génesis no cuenta), se toman los 720 más viejos (los 15 últimos quedan afuera), se
  ordenan los timestamps y, si hay más de 600, se cortan los extremos para dejar 600.
  dificultad = ⌈(trabajo · 120) / lapso⌉, con lapso ≥ 1; con ≤ 1 bloque, 1.
- Prueba de trabajo: RandomX(clave = id del bloque de la altura de semilla, hashing blob),
  leído como entero little-endian; válida si hash · dificultad < 2²⁵⁶.
- Altura de semilla: 0 si h ≤ 2048 + 64; si no, (h − 64 − 1) & ~(2048 − 1).
"""

from __future__ import annotations

import time
from collections import OrderedDict
from dataclasses import dataclass

from . import bloque

VENTANA, CORTE, RETRASO, OBJETIVO_S = 720, 60, 15, 120
BLOQUES_DIFICULTAD = VENTANA + RETRASO
EPOCA_SEMILLA, RETRASO_SEMILLA = 2048, 64
VERSION_RANDOMX = 12
VMS_EN_CACHE = 2


def siguiente_dificultad(timestamps: list[int], acumuladas: list[int],
                         objetivo: int = OBJETIVO_S) -> int:
    """`timestamps` y `acumuladas` de los bloques anteriores, en orden de altura (como
    mucho los 735 últimos, sin génesis)."""
    timestamps, acumuladas = timestamps[:VENTANA], acumuladas[:VENTANA]
    n = len(timestamps)
    if n <= 1:
        return 1
    ts = sorted(timestamps)
    util = VENTANA - 2 * CORTE
    if n <= util:
        lo, hi = 0, n
    else:
        lo = (n - util + 1) // 2
        hi = lo + util
    lapso = max(ts[hi - 1] - ts[lo], 1)
    trabajo = acumuladas[hi - 1] - acumuladas[lo]
    return (trabajo * objetivo + lapso - 1) // lapso


def altura_semilla(h: int) -> int:
    if h <= EPOCA_SEMILLA + RETRASO_SEMILLA:
        return 0
    return (h - RETRASO_SEMILLA - 1) & ~(EPOCA_SEMILLA - 1)


def cumple_pow(hash_pow: bytes, dificultad: int) -> bool:
    return int.from_bytes(hash_pow, "little") * dificultad < 1 << 256


class HasherRandomX:
    """Un VM de RandomX (modo light) por clave, con los últimos VMS_EN_CACHE."""

    def __init__(self) -> None:
        self._vms: OrderedDict[bytes, object] = OrderedDict()

    def __call__(self, clave: bytes, datos: bytes) -> bytes:
        vm = self._vms.get(clave)
        if vm is None:
            import randomx_native  # sólo existe en la imagen del nodo
            vm = self._vms[clave] = randomx_native.RandomX(clave)
            while len(self._vms) > VMS_EN_CACHE:
                self._vms.popitem(last=False)
        else:
            self._vms.move_to_end(clave)
        return vm.calculate_hash(datos)


@dataclass
class Info:
    altura: int
    id: bytes
    prev: bytes | None
    timestamp: int
    acumulada: int
    dificultad: int | None = None
    version: int | None = None


class Cadena:
    """Bloques conocidos (`info`, válidos o de confianza), cadena principal por altura y
    salida de `bloques.jsonl` por medio de `escribir(dict)`."""

    def __init__(self, arranque: dict, escribir, hasher=None, dificultad_fija: int | None = None,
                 espera_huerfano_s: float = 60) -> None:
        self.escribir_linea = escribir
        self.hasher = hasher or HasherRandomX()
        self.dificultad_fija = dificultad_fija
        self.espera_huerfano_s = espera_huerfano_s
        self.id_genesis = bytes.fromhex(arranque["id_genesis"])
        bloques = arranque["bloques"]
        if not bloques or bloques[-1]["altura"] != arranque["altura_inicial"] - 1:
            raise ValueError("arranque.json: `bloques` tiene que terminar en altura_inicial − 1")
        self.base = bloques[0]["altura"]
        self.info: dict[bytes, Info] = {}
        self.principal: list[bytes] = []
        prev = None
        for b in bloques:
            if b["altura"] != self.base + len(self.principal):
                raise ValueError(f"arranque.json: altura {b['altura']} fuera de orden")
            i = Info(b["altura"], bytes.fromhex(b["id"]), prev, int(b["timestamp"]),
                     int(b["dificultad_acumulada"]))
            self.info[i.id] = i
            self.principal.append(i.id)
            prev = i.id
        self.lateral: set[bytes] = set()      # válidos fuera de la principal, sin línea todavía
        self.huerfanos: dict[bytes, tuple[bloque.Bloque, float]] = {}
        self.con_linea: set[bytes] = set()
        self.vencidos: set[bytes] = set()     # rechazados sólo por anterior desconocido
        self.ms_validacion: list[float] = []
        self.parsed: dict[bytes, bloque.Bloque] = {}   # todo bloque evaluado, para el RPC

    # ------------------------------------------------------------ consultas

    @property
    def tope(self) -> Info:
        return self.info[self.principal[-1]]

    def en_principal(self, i: Info) -> bool:
        k = i.altura - self.base
        return 0 <= k < len(self.principal) and self.principal[k] == i.id

    def falta(self, id_: bytes) -> bool:
        """¿Hay que bajar este bloque? No, si ya es válido, está esperando a su anterior o
        se rechazó por inválido."""
        return not (id_ in self.info or id_ in self.huerfanos
                    or (id_ in self.con_linea and id_ not in self.vencidos))

    def version_tope(self) -> int:
        t = self.tope
        # Bloques de arranque.json: no se tiene el blob; la red principal está en v16 desde
        # la altura 2689608 y regtest desde la 1.
        return t.version if t.version is not None else (1 if t.altura == 0 else 16)

    def historia(self) -> list[bytes]:
        """Ids para NOTIFY_REQUEST_CHAIN: los 10 últimos, después a saltos que se duplican,
        y génesis al final."""
        ids, paso, k = [], 1, len(self.principal) - 1
        while k >= 0:
            ids.append(self.principal[k])
            if len(ids) >= 10:
                paso *= 2
            k -= paso
        if ids[-1] != self.principal[0]:
            ids.append(self.principal[0])
        if self.id_genesis not in ids:
            ids.append(self.id_genesis)
        return ids

    def _ancestros(self, padre: Info, n: int) -> list[Info]:
        """Hasta `n` ancestros desde `padre` inclusive, de altura ≥ 1, en orden de altura."""
        salida: list[Info] = []
        x: Info | None = padre
        while x is not None and len(salida) < n and x.altura >= 1:
            if self.en_principal(x):
                k = x.altura - self.base
                desde = max(k - (n - len(salida)) + 1, 1 - self.base, 0)
                salida.extend(self.info[i] for i in reversed(self.principal[desde:k + 1]))
                break
            salida.append(x)
            x = self.info.get(x.prev) if x.prev else None
        salida.reverse()
        return salida

    def _id_en_altura(self, padre: Info, h: int) -> bytes | None:
        x: Info | None = padre
        while x is not None and x.altura > h and not self.en_principal(x):
            x = self.info.get(x.prev) if x.prev else None
        if x is None:
            return None
        if x.altura == h:
            return x.id
        k = h - self.base
        if h == 0 and self.base > 0:
            return self.id_genesis
        return self.principal[k] if 0 <= k < len(self.principal) else None

    def dificultad_para(self, padre: Info) -> int:
        if self.dificultad_fija is not None:
            return self.dificultad_fija
        anteriores = self._ancestros(padre, BLOQUES_DIFICULTAD)
        return siguiente_dificultad([a.timestamp for a in anteriores], [a.acumulada for a in anteriores])

    # ------------------------------------------------------------ evaluación

    def _linea(self, altura: int, id_: bytes, dificultad: int | None, pow_ok: bool,
               aceptado: bool, motivo: str | None) -> None:
        self.con_linea.add(id_)
        self.escribir_linea({"altura": altura, "id": id_.hex(),
                             "dificultad": str(dificultad if dificultad is not None else 0),
                             "pow": "valido" if pow_ok else "invalido",
                             "aceptado": aceptado, "motivo": motivo})

    def evaluar(self, b: bloque.Bloque, ahora: float | None = None) -> str:
        """'aceptado' | 'lateral' | 'rechazado' | 'huerfano' | 'repetido'."""
        bid = b.id()
        if not self.falta(bid):
            return "repetido"
        self.parsed[bid] = b
        padre = self.info.get(b.prev_id)
        if padre is None:
            self.huerfanos[bid] = (b, time.monotonic() if ahora is None else ahora)
            return "huerfano"
        t0 = time.perf_counter()
        altura = padre.altura + 1
        dificultad = self.dificultad_para(padre)
        motivo, pow_ok = None, False
        if b.major < VERSION_RANDOMX:
            motivo = f"versión {b.major}: sólo se valida la prueba de trabajo RandomX (≥ {VERSION_RANDOMX})"
        else:
            clave = self._id_en_altura(padre, altura_semilla(altura))
            if clave is None:
                motivo = f"sin el bloque de la altura de semilla {altura_semilla(altura)}"
            else:
                pow_ok = cumple_pow(self.hasher(clave, b.hashing_blob()), dificultad)
                if not pow_ok:
                    motivo = f"prueba de trabajo insuficiente para la dificultad {dificultad}"
        if motivo is None and b.altura != altura:
            motivo = f"la tx de minado dice altura {b.altura}; el anterior es de la {padre.altura}"
        self.ms_validacion.append((time.perf_counter() - t0) * 1000)
        if motivo is not None:
            self._linea(altura, bid, dificultad, pow_ok, False, motivo)
            return "rechazado"
        self.vencidos.discard(bid)
        nuevo = Info(altura, bid, b.prev_id, b.timestamp, padre.acumulada + dificultad, dificultad, b.major)
        self.info[bid] = nuevo
        if padre.id == self.principal[-1]:
            self.principal.append(bid)
            self._linea(altura, bid, dificultad, True, True, None)
            resultado = "aceptado"
        elif nuevo.acumulada > self.tope.acumulada:
            self._reorganizar(nuevo)
            resultado = "aceptado"
        else:
            self.lateral.add(bid)
            resultado = "lateral"
        self._conectar_huerfanos(bid, ahora)
        return resultado

    def _reorganizar(self, nuevo_tope: Info) -> None:
        camino: list[Info] = []
        x: Info | None = nuevo_tope
        while x is not None and not self.en_principal(x):
            camino.append(x)
            x = self.info.get(x.prev) if x.prev else None
        if x is None:
            raise RuntimeError("rama sin ancestro en la cadena principal")
        del self.principal[x.altura - self.base + 1:]
        for i in reversed(camino):
            self.principal.append(i.id)
            self.lateral.discard(i.id)
            if i.id not in self.con_linea:
                self._linea(i.altura, i.id, i.dificultad, True, True, None)

    def _conectar_huerfanos(self, padre_id: bytes, ahora: float | None) -> None:
        hijos = [b for b, _ in self.huerfanos.values() if b.prev_id == padre_id]
        for b in hijos:
            self.huerfanos.pop(b.id(), None)
            self.evaluar(b, ahora)

    def vencer_huerfanos(self, ahora: float | None = None, todos: bool = False) -> int:
        ahora = time.monotonic() if ahora is None else ahora
        vencidos = [(i, b) for i, (b, t) in self.huerfanos.items()
                    if todos or ahora - t >= self.espera_huerfano_s]
        for i, b in vencidos:
            del self.huerfanos[i]
            if i not in self.con_linea:
                self.vencidos.add(i)
                self._linea(b.altura, i, None, False, False,
                            "anterior desconocido: no está en la cadena que se pudo descargar")
        return len(vencidos)

    def cerrar(self) -> None:
        """Al terminar: líneas para los bloques que quedaron sin decidir."""
        for i in sorted(self.lateral, key=lambda x: self.info[x].altura):
            inf = self.info[i]
            self._linea(inf.altura, i, inf.dificultad, True, False,
                        "rama alternativa con menos trabajo acumulado que la principal")
        self.lateral.clear()
        self.vencer_huerfanos(todos=True)
