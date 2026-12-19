"""Compara dos configuraciones de Basalt sin cambiar las guías ni el modelo."""
import argparse
import json
from pathlib import Path
import secrets
import subprocess

import prueba


def leer(path):
    return json.loads(path.read_text())


def generar(out, etapa):
    guias = {f: (prueba.ROOT / f).read_text() for f in prueba.ARCHIVOS}
    if guias['AGENTS.md'] != guias['CLAUDE.md']:
        raise ValueError('Las guías deben coincidir')
    proveedor = leer(Path.home() / '.fx/settings.json')['providers']['monster']
    if proveedor['auth'] != {'type': 'none'} or proveedor['protocol'] != 'openai-chat-completions':
        raise ValueError('Revisar el proveedor local de fx')
    meta = {
        'antes': {'kv': 'nvfp4', 'script_filter': 'off'},
        'después': {'kv': 'int8', 'script_filter': 'auto'},
        'basalt': '0.7.3', 'modelo': 'qwen4-35b', 'preferencia_fx': 'high',
        'fx': subprocess.check_output(['fx', '--version']).decode().strip(),
        'guias': {f: prueba.hash_texto(t) for f, t in guias.items()},
        'padre': prueba.hash_texto(prueba.PADRE),
        'casos': {f.name: prueba.hash_texto(f.read_text()) for f in fuentes},
    }
    if etapa == 'antes' and not out.exists():
        out.mkdir(parents=True)
        prueba.guardar(out / 'manifest.json', meta)
        prueba.guardar(out / 'clave.json', {c['id']: secrets.choice('AB') for c in prueba.CASOS})
        prueba.guardar(out / 'respuestas.json', {})
    if leer(out / 'manifest.json') != meta:
        raise ValueError('Cambió la configuración de la prueba')
    clave = leer(out / 'clave.json')
    respuestas = leer(out / 'respuestas.json')
    if etapa == 'después' and any(k not in respuestas for k in clave):
        raise ValueError('Primero completá la referencia')
    for caso in prueba.CASOS:
        k = caso['id']
        par = respuestas.setdefault(k, {})
        letra = clave[k] if etapa == 'después' else {'A': 'B', 'B': 'A'}[clave[k]]
        if letra not in par:
            par[letra] = prueba.ejecutar(caso, guias, proveedor)
            prueba.guardar(out / 'respuestas.json', respuestas)
            print(k, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('etapa', choices=['antes', 'después', 'leer', 'informe'])
    parser.add_argument('carpeta', type=Path)
    args = parser.parse_args()
    fuentes = [prueba.HERE / f for f in ('casos.json', 'control.json')]
    prueba.CASOS = [caso for f in fuentes for caso in leer(f)]
    if args.etapa == 'leer':
        pares = leer(args.carpeta / 'respuestas.json')
        for caso in prueba.CASOS:
            k = caso['id']
            if set(pares.get(k, {})) != {'A', 'B'}:
                raise ValueError('Falta completar la comparación')
            print(k, caso['pregunta'], caso['criterio'], sep='\n')
            for letra in 'AB':
                print(letra, pares[k][letra])
    elif args.etapa == 'informe':
        prueba.informe(args.carpeta)
    else:
        generar(args.carpeta, args.etapa)
