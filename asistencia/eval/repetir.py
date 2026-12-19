"""Cuatro repeticiones nuevas por pedido y nivel, con orden contrabalanceado."""
import argparse
from pathlib import Path
import secrets

import esfuerzo
import prueba
from motor import leer

BASE = prueba.HERE / '2026-12-19-esfuerzo'
RONDAS = range(1, 5)
CASOS = list(esfuerzo.CASOS)


def plan():
    # Cada caso sale primero dos veces por nivel. Cada ronda queda 9 a 9.
    azar = secrets.SystemRandom()
    ordenes = []
    for _ in range(2):
        casos = CASOS.copy()
        azar.shuffle(casos)
        ordenes.append([c['id'] for c in casos])
        pares, impares = casos[::2], casos[1::2]
        azar.shuffle(pares)
        azar.shuffle(impares)
        ordenes.append([c['id'] for par in zip(impares, pares) for c in par])
    return {'primero': azar.choice(esfuerzo.NIVELES), 'ordenes': ordenes}


def generar(out):
    meta = leer(BASE / 'manifest.json')
    if not out.exists():
        out.mkdir(parents=True)
        prueba.guardar(out / 'plan.json', plan())
    p = leer(out / 'plan.json')
    casos = {c['id']: c for c in CASOS}
    for i in RONDAS:
        d = out / f'r{i}'
        if not d.exists():
            d.mkdir()
            prueba.guardar(d / 'manifest.json', meta)
            prueba.guardar(d / 'clave.json', {k: secrets.choice('AB') for k in casos})
            prueba.guardar(d / 'orden.json', {'primero': p['primero']})
            prueba.guardar(d / 'mediciones.json', {})
            prueba.guardar(d / 'respuestas.json', {})
        esfuerzo.CASOS = [casos[k] for k in p['ordenes'][i - 1]]
        print('Tanda', i, flush=True)
        esfuerzo.generar(d)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('carpeta', type=Path)
    generar(parser.parse_args().carpeta)
