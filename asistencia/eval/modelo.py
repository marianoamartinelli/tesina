"""Comparar el modelo activo con las respuestas de Qwen tras ajustar Basalt."""
import argparse
from pathlib import Path
import secrets
import subprocess
import urllib.request
import json

import prueba
from motor import leer

BASE = prueba.HERE / '2026-12-18-basalt'
FUENTES = [prueba.HERE / f for f in ('casos.json', 'control.json')]


def consultar(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)


def configuracion():
    s = leer(Path.home() / '.fx/settings.json')
    p = s['providers']['monster']
    if p['auth'] != {'type': 'none'} or p['protocol'] != 'openai-chat-completions':
        raise ValueError('Revisar el proveedor de fx')
    modelo, esfuerzo = s['models']['monster'], s['effort']
    url = p['base_url'].rstrip('/')
    props = consultar(url.removesuffix('/v1') + '/props')
    modelos = consultar(url + '/models')['data']
    activo = next(m for m in modelos if m['id'] == modelo and m['status']['value'] == 'loaded')
    if props['model_alias'] != modelo:
        raise ValueError('El modelo activo no coincide con fx')
    guias = {f: (prueba.ROOT / f).read_text() for f in prueba.ARCHIVOS}
    comun = {
        'fx': subprocess.check_output(['fx', '--version']).decode().strip(),
        'guias': {f: prueba.hash_texto(t) for f, t in guias.items()},
        'padre': prueba.hash_texto(prueba.PADRE),
        'casos': {f.name: prueba.hash_texto(f.read_text()) for f in FUENTES},
    }
    ref = leer(BASE / 'manifest.json')
    if any(ref[k] != v for k, v in comun.items()):
        raise ValueError('Cambiaron los casos, las guías o fx respecto de la referencia')
    meta = {**comun, 'antes': {'carpeta': BASE.name, 'etapa': 'después'},
            'después': {'modelo': modelo, 'archivo': Path(props['model_path']).name,
                        'preferencia_fx': esfuerzo, 'motor': props['build_info'],
                        'kv': activo['basalt']['kv'],
                        'parametros_servidor': props['default_generation_settings']['params']}}
    return meta, guias, p


def generar(out):
    meta, guias, p = configuracion()
    modelo = meta['después']['modelo']
    esfuerzo = meta['después']['preferencia_fx']
    casos = [c for f in FUENTES for c in leer(f)]
    anteriores = leer(BASE / 'respuestas.json')
    seleccion = leer(BASE / 'clave.json')
    if not out.exists():
        out.mkdir(parents=True)
        prueba.guardar(out / 'manifest.json', meta)
        prueba.guardar(out / 'clave.json', {c['id']: secrets.choice('AB') for c in casos})
        prueba.guardar(out / 'respuestas.json', {})
    if leer(out / 'manifest.json') != meta:
        raise ValueError('Cambió la configuración. Usá una carpeta nueva.')
    clave = leer(out / 'clave.json')
    pares = leer(out / 'respuestas.json')
    for c in casos:
        k = c['id']
        if k in pares:
            continue
        anterior = anteriores[k][seleccion[k]]
        nueva = prueba.ejecutar(c, guias, p, modelo, esfuerzo)
        pares[k] = {a: nueva if a == clave[k] else anterior for a in 'AB'}
        prueba.guardar(out / 'respuestas.json', pares)
        print(k, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('carpeta', type=Path)
    generar(parser.parse_args().carpeta)
