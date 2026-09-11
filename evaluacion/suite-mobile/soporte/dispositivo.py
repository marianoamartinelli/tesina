"""Emulador Android por `adb`: ciclo de vida de la app (Expo Go) y observación de la UI.

La observación se hace con `uiautomator dump` (texto y content-desc de lo que está en
pantalla), sin selectores por celda: es el equivalente de `cuerpo(page)`/`aparecio` de
suite-web. Como las pantallas mobile son un scroll, `escanear` recorre la vista hacia
abajo y vuelve arriba; el gesto de volver arriba dispara el pull-to-refresh de la vista
(refetch del backend sintético), que ningún test cuenta como acción del cliente.
"""

from __future__ import annotations

import html
import os
import sys
import re
import subprocess
import time
from dataclasses import dataclass

ANDROID_HOME = (os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
                or "/opt/homebrew/share/android-commandlinetools")
ADB = os.environ.get("ADB") or os.path.join(ANDROID_HOME, "platform-tools", "adb")
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
APP_ID = os.environ.get("SUITE_MOBILE_APP_ID", "host.exp.exponent")
METRO_URL = os.environ.get("SUITE_MOBILE_METRO_URL", "exp://10.0.2.2:8081")
DEBUG = os.environ.get("SUITE_MOBILE_DEBUG", "") == "1"   # traza los recorridos de pantalla en stderr

RE_NODO = re.compile(r"<node ([^>]*?)/?>")


def _compilar(regex):
    """Los textos de la UI se comparan sin distinguir mayúsculas (un cliente puede
    renderizar etiquetas con textTransform)."""
    return re.compile(regex, re.I) if isinstance(regex, str) else regex


_TAMANO: tuple[int, int] | None = None


def adb(*args: str, timeout: int = 60, check: bool = True) -> str:
    r = subprocess.run([ADB, "-s", SERIAL, *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args)} falló ({r.returncode}): {r.stderr.strip()[:300]}")
    return r.stdout


def conectado() -> bool:
    try:
        return adb("get-state", check=False, timeout=10).strip() == "device"
    except (OSError, subprocess.TimeoutExpired):
        return False


def limpiar_app() -> None:
    """Estado de fábrica de la app (token, intents persistidos, bundle cacheado)."""
    adb("shell", "pm", "clear", APP_ID)


def matar_app() -> None:
    """Task-kill: el SO termina el proceso; el almacén persistido sobrevive."""
    adb("shell", "am", "force-stop", APP_ID)
    time.sleep(1.5)


def en_primer_plano() -> bool:
    salida = adb("shell", "dumpsys", "activity", "activities", check=False, timeout=30)
    m = re.search(r"(mResumedActivity|topResumedActivity|ResumedActivity)[^\n]*", salida)
    return bool(m and APP_ID in m.group(0))


def _en_launcher_de_expo_go() -> bool:
    """El deep link a veces deja Expo Go en su propia pantalla de inicio (proyectos
    recientes / "Development servers") en vez de abrir el bundle de la app: `en_primer_
    plano()` no lo distingue porque el paquete en primer plano es el mismo. Medido
    flaky (2/15 y 2/7 en corridas de suite-mobile del 2026-09-10)."""
    return visible(r"Development servers|Enter URL manually", completo=False)


def abrir_app(intentos: int = 3) -> None:
    """Deep link a la app; si no queda en primer plano (un `am start` inmediato tras un
    force-stop puede perderse y dejar el launcher) o si Expo Go abre su propia pantalla
    de inicio en vez del bundle, lo reintenta."""
    for _ in range(intentos):
        adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", METRO_URL)
        time.sleep(4)
        if en_primer_plano() and not _en_launcher_de_expo_go():
            return
    raise RuntimeError(f"{APP_ID} no quedó en el bundle de la app (¿launcher de Expo Go?) "
                       f"tras {intentos} deep links a {METRO_URL}")


def tamano() -> tuple[int, int]:
    global _TAMANO
    if _TAMANO is None:
        m = re.search(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
        _TAMANO = (int(m.group(1)), int(m.group(2))) if m else (1080, 2400)
    return _TAMANO


@dataclass
class Nodo:
    clase: str
    texto: str
    desc: str
    id: str
    clickable: bool
    bounds: tuple[int, int, int, int]

    @property
    def etiqueta(self) -> str:
        return self.texto or self.desc

    @property
    def centro(self) -> tuple[int, int]:
        x1, y1, x2, y2 = self.bounds
        return (x1 + x2) // 2, (y1 + y2) // 2


def _atributo(nodo: str, nombre: str) -> str:
    m = re.search(rf' {nombre}="([^"]*)"', nodo)
    return html.unescape(m.group(1)) if m else ""


def jerarquia(intentos: int = 4) -> list[Nodo]:
    """Nodos visibles (uiautomator dump)."""
    for _ in range(intentos):
        salida = adb("exec-out", "uiautomator", "dump", "/dev/tty", check=False, timeout=40)
        inicio = salida.find("<?xml")
        if inicio >= 0 and "<node" in salida:
            nodos = []
            for m in RE_NODO.finditer(salida[inicio:]):
                n = m.group(1)
                b = re.findall(r"\d+", _atributo(n, "bounds"))
                bounds = tuple(int(v) for v in b[:4]) if len(b) >= 4 else (0, 0, 0, 0)
                nodos.append(Nodo(clase=_atributo(n, "class"), texto=_atributo(n, "text"),
                                  desc=_atributo(n, "content-desc"), id=_atributo(n, "resource-id"),
                                  clickable=_atributo(n, "clickable") == "true", bounds=bounds))
            return nodos
        time.sleep(0.6)
    raise RuntimeError("uiautomator dump no devolvió la jerarquía")


def etiquetas() -> list[str]:
    """Texto y content-desc de cada nodo visible (los dos, si difieren)."""
    salida: list[str] = []
    for n in jerarquia():
        if n.texto:
            salida.append(n.texto)
        if n.desc and n.desc != n.texto:
            salida.append(n.desc)
    return salida


def pantalla() -> str:
    """Texto visible (textos y content-desc), una etiqueta por línea."""
    return "\n".join(etiquetas())


def _swipe(y1: int, y2: int, ms: int = 350) -> None:
    ancho, _ = tamano()
    adb("shell", "input", "swipe", str(ancho // 2), str(y1), str(ancho // 2), str(y2), str(ms))


def bajar() -> None:
    _, alto = tamano()
    _swipe(int(alto * 0.85), int(alto * 0.22))
    time.sleep(0.6)


def volver_arriba(veces: int = 6) -> None:
    _, alto = tamano()
    for _ in range(veces):
        _swipe(int(alto * 0.30), int(alto * 0.85), 250)
        time.sleep(0.25)
    time.sleep(0.6)


def escanear(condicion, max_scrolls: int = 8):
    """Evalúa `condicion(etiquetas)` en la pantalla actual y, si es falsa, va bajando
    hasta que sea verdadera o la vista no cambie. Vuelve arriba al terminar. Devuelve el
    valor verdadero de la condición o None."""
    previo, sin_cambio = None, 0
    for i in range(max_scrolls + 1):
        actual = etiquetas()
        if DEBUG:
            print(f"[escanear {i}] {len(actual)} etiquetas: {' | '.join(actual)[:160]} … {' | '.join(actual)[-100:]}", file=sys.stderr)
        resultado = condicion(actual)
        if resultado:
            if i > 0:
                volver_arriba()
            return resultado
        sin_cambio = sin_cambio + 1 if actual == previo else 0
        if sin_cambio >= 2:      # un swipe puede perderse durante una animación: se exige dos veces
            break
        previo = actual
        bajar()
    volver_arriba()
    return None


def texto_completo(max_scrolls: int = 8) -> str:
    """Todo el texto de la vista (recorriéndola hacia abajo); vuelve arriba al terminar."""
    partes: list[str] = []
    previo, sin_cambio = None, 0
    for _ in range(max_scrolls + 1):
        actual = etiquetas()
        sin_cambio = sin_cambio + 1 if actual == previo else 0
        if sin_cambio >= 2:
            break
        if actual != previo:
            partes.extend(actual)
        previo = actual
        bajar()
    volver_arriba()
    return "\n".join(partes)


def buscar(regex, etiquetas_: list[str] | None = None) -> list[str]:
    """Etiquetas cuyo texto completo matchea `regex` (fullmatch)."""
    patron = _compilar(regex)
    return [e for e in (etiquetas_ if etiquetas_ is not None else etiquetas()) if patron.fullmatch(e)]


def contiene(regex, etiquetas_: list[str] | None = None) -> list[str]:
    """Etiquetas que contienen `regex` (search)."""
    patron = _compilar(regex)
    return [e for e in (etiquetas_ if etiquetas_ is not None else etiquetas()) if patron.search(e)]


def esperar_texto(regex, timeout: float = 20.0, completo: bool = True, nuevo_respecto: set | None = None,
                  entero: bool = False) -> str:
    """Espera una etiqueta que contenga `regex` (o que lo matchee entera, con `entero`);
    con `completo` recorre la vista si no está en pantalla; con `nuevo_respecto` exige que
    la etiqueta no estuviera en ese conjunto (para distinguir un mensaje nuevo de un texto
    fijo de la vista). Devuelve la etiqueta."""
    patron = _compilar(regex)
    limite = time.monotonic() + timeout
    coincide = patron.fullmatch if entero else patron.search

    def condicion(etq):
        for e in etq:
            if coincide(e) and (nuevo_respecto is None or e not in nuevo_respecto):
                return e
        return None

    while True:
        resultado = escanear(condicion) if completo else condicion(etiquetas())
        if resultado:
            return resultado
        if time.monotonic() > limite:
            raise AssertionError(f"no apareció texto que matchee {patron.pattern!r} en {timeout:.0f} s; "
                                 f"pantalla: {' | '.join(etiquetas())[:600]}")
        time.sleep(0.5)


def visible(regex, completo: bool = False) -> bool:
    patron = _compilar(regex)
    if completo:
        return bool(escanear(lambda etq: any(patron.search(e) for e in etq)))
    return any(patron.search(e) for e in etiquetas())


def teclado_visible() -> bool:
    salida = adb("shell", "dumpsys", "input_method", check=False, timeout=30)
    return "mInputShown=true" in salida or "mIsInputViewShown=true" in salida or "mWindowVisible=true" in salida


def ocultar_teclado() -> None:
    """Cierra el teclado si está abierto (KEYCODE_ESCAPE no navega hacia atrás). Sustituye
    al `hideKeyboard` de Maestro, que falla de forma intermitente en Expo Go."""
    for _ in range(3):
        if not teclado_visible():
            return
        adb("shell", "input", "keyevent", "111")
        time.sleep(0.5)


def cursor_al_final() -> None:
    """KEYCODE_MOVE_END en el campo enfocado: un borrado posterior arranca del final."""
    adb("shell", "input", "keyevent", "123")
    time.sleep(0.2)


def entero_en_pantalla(nodo: Nodo, minimo: int = 30) -> bool:
    """Un control recortado por otra vista (p. ej. bajo la barra de navegación) aparece con
    bounds invertidos o muy bajos: tocar su centro caería en la vista que lo tapa."""
    x1, y1, x2, y2 = nodo.bounds
    _, alto = tamano()
    return (y2 - y1) >= minimo and (x2 - x1) >= minimo and y2 <= alto


def tocar(nodo: Nodo) -> None:
    x, y = nodo.centro
    adb("shell", "input", "tap", str(x), str(y))
    time.sleep(0.4)


def _matchea(patron, nodo: Nodo) -> bool:
    """fullmatch sobre el texto o el content-desc del nodo, o sobre alguno de sus segmentos
    separados por coma (un tab de React Navigation se describe como "⏷, Operar")."""
    for etiqueta in (nodo.texto, nodo.desc):
        if not etiqueta:
            continue
        if patron.fullmatch(etiqueta):
            return True
        if "," in etiqueta and any(patron.fullmatch(parte.strip()) for parte in etiqueta.split(",")):
            return True
    return False


def tocar_texto(regex, cerca_de: str | None = None, max_scrolls: int = 8) -> Nodo:
    """Toca el control cuyo texto/desc matchea `regex` (fullmatch): primero entre los nodos
    clickeables; si ninguno lo es, el nodo de texto que matchea (el toque cae en su
    contenedor). Con varios candidatos y `cerca_de`, el más cercano verticalmente al nodo
    de referencia; si no, el primero. Baja por la vista hasta encontrarlo."""
    patron = _compilar(regex)
    if cerca_de:
        # primero con la referencia en pantalla; si nunca comparten pantalla, sin ella
        try:
            return _tocar_texto(patron, _compilar(cerca_de), max_scrolls)
        except AssertionError:
            volver_arriba()
    return _tocar_texto(patron, None, max_scrolls)


def _tocar_texto(patron, ref, max_scrolls: int) -> Nodo:
    previo = None
    for _ in range(max_scrolls + 1):
        nodos = jerarquia()
        coincidentes = [n for n in nodos if _matchea(patron, n)]
        candidatos = [n for n in coincidentes if n.clickable] or coincidentes
        referencias = [n for n in nodos if _matchea(ref, n)] if ref is not None else []
        if candidatos and (ref is None or referencias):
            elegido = candidatos[0]
            if referencias:
                y_ref = referencias[0].centro[1]
                elegido = min(candidatos, key=lambda n: abs(n.centro[1] - y_ref))
            if entero_en_pantalla(elegido):
                tocar(elegido)
                return elegido
            _swipe(int(tamano()[1] * 0.6), int(tamano()[1] * 0.3))   # traerlo entero a la vista
            time.sleep(0.6)
            continue
        firma = [n.etiqueta for n in nodos]
        if firma == previo:
            break
        previo = firma
        bajar()
    raise AssertionError(f"no hay control tocable que matchee {patron.pattern!r}")


def tocar_input(regex, max_scrolls: int = 8) -> Nodo:
    """Enfoca un campo de texto: el `EditText` cuyo placeholder, etiqueta accesible o id
    matchea `regex` (fullmatch); si ninguno, el `EditText` más cercano por debajo de la
    etiqueta que matchea. Baja por la vista hasta encontrarlo."""
    patron = _compilar(regex)
    previo = None
    for _ in range(max_scrolls + 1):
        nodos = jerarquia()
        inputs = [n for n in nodos if n.clase.endswith("EditText")]
        directos = [n for n in inputs if patron.fullmatch(n.texto) or patron.fullmatch(n.desc) or patron.fullmatch(n.id)]
        if directos:
            if not entero_en_pantalla(directos[0]):
                _swipe(int(tamano()[1] * 0.6), int(tamano()[1] * 0.3))
                time.sleep(0.6)
                continue
            tocar(directos[0])
            return directos[0]
        etiquetas_ = [n for n in nodos if _matchea(patron, n)]
        for etiqueta in etiquetas_:
            debajo = [n for n in inputs if n.centro[1] > etiqueta.centro[1]]
            if debajo:
                elegido = min(debajo, key=lambda n: n.centro[1] - etiqueta.centro[1])
                tocar(elegido)
                return elegido
        firma = [n.etiqueta for n in nodos]
        if firma == previo:
            break
        previo = firma
        bajar()
    raise AssertionError(f"no hay campo de texto que matchee {patron.pattern!r}")
