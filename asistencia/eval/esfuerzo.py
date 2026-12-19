"""Comparar dos esfuerzos con fx en serie y guardar el tiempo de cada respuesta."""
import argparse
from datetime import datetime
from pathlib import Path
import secrets
import statistics
import time

import prueba
from modelo import FUENTES, configuracion
from motor import leer

CASOS = [c for fuente in FUENTES for c in leer(fuente)]
NIVELES = ('high', 'xhigh')


def generar(out):
    meta, guias, p = configuracion()
    motor = meta.pop('después')
    meta.pop('antes')
    motor.pop('preferencia_fx')
    modelo = motor['modelo']
    if modelo != 'mistral5-nano':
        raise ValueError('Se requiere Mistral 5 Nano')
    niveles = p['model_metadata'][modelo]['reasoning_efforts']
    if any(niveles[n]['reasoning_effort'] != n for n in NIVELES):
        raise ValueError('Revisar los esfuerzos de fx')
    meta.update(motor=motor, antes='high', después='xhigh',
                medida='Segundos desde el comienzo de ejecutar hasta recibir el texto final de fx')
    if not out.exists():
        out.mkdir(parents=True)
        prueba.guardar(out / 'manifest.json', meta)
        prueba.guardar(out / 'clave.json', {c['id']: secrets.choice('AB') for c in CASOS})
        prueba.guardar(out / 'orden.json', {'primero': secrets.choice(NIVELES)})
        prueba.guardar(out / 'mediciones.json', {})
        prueba.guardar(out / 'respuestas.json', {})
    if leer(out / 'manifest.json') != meta:
        raise ValueError('Cambió la configuración de la prueba')
    clave = leer(out / 'clave.json')
    inicio = NIVELES.index(leer(out / 'orden.json')['primero'])
    datos = leer(out / 'mediciones.json')
    pares = {}
    for i, caso in enumerate(CASOS):
        k = caso['id']
        par = datos.setdefault(k, {})
        for j in range(2):
            nivel = NIVELES[(inicio + i + j) % 2]
            letra = clave[k] if nivel == 'xhigh' else ('B' if clave[k] == 'A' else 'A')
            if letra in par:
                continue
            fecha = datetime.now().astimezone().isoformat(timespec='milliseconds')
            t = time.perf_counter()
            texto = prueba.ejecutar(caso, guias, p, modelo, nivel)
            par[letra] = dict(segundos=round(time.perf_counter() - t, 4), inicio=fecha, texto=texto)
            prueba.guardar(out / 'mediciones.json', datos)
        pares[k] = {a: par[a]['texto'] for a in 'AB'}
        prueba.guardar(out / 'respuestas.json', pares)
        print(k, flush=True)


def informe(out):
    prueba.CASOS = CASOS
    prueba.informe(out)
    datos = leer(out / 'mediciones.json')
    pares = leer(out / 'respuestas.json')
    clave = leer(out / 'clave.json')
    inicio = NIVELES.index(leer(out / 'orden.json')['primero'])
    tiempos = {n: [] for n in NIVELES}
    for i, caso in enumerate(CASOS):
        k = caso['id']
        for letra, texto in pares[k].items():
            nivel = 'xhigh' if letra == clave[k] else 'high'
            medida = datos[k][letra]
            if texto != medida['texto'] or medida['segundos'] <= 0:
                raise ValueError(f'Medición inconsistente en {k}')
            tiempos[nivel].append(medida['segundos'])
        primero = min(datos[k], key=lambda a: datos[k][a]['inicio'])
        if (primero == clave[k]) != bool((inicio + i) % 2):
            raise ValueError(f'El orden no coincide en {k}')
        print(k, *(round(t[-1], 2) for t in tiempos.values()))
    for n, t in tiempos.items():
        print(n, 'mediana', round(statistics.median(t), 2), 'media', round(statistics.mean(t), 2),
              'total', round(sum(t), 2), 'máximo', round(max(t), 2))
    diferencias = [x - h for h, x in zip(tiempos['high'], tiempos['xhigh'])]
    print('xhigh más lento', sum(d > 0 for d in diferencias), 'de', len(diferencias),
          'mediana de diferencias', round(statistics.median(diferencias), 2),
          'segundos extra', round(sum(diferencias), 2))
    for j, n in enumerate(NIVELES):
        print(n, 'primero, mediana de diferencias',
              round(statistics.median(diferencias[(inicio + j) % 2::2]), 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('carpeta', type=Path)
    parser.add_argument('--informe', action='store_true')
    args = parser.parse_args()
    if args.informe:
        informe(args.carpeta)
    else:
        generar(args.carpeta)
