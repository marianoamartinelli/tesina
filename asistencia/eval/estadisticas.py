"""Resumen pareado. Las repeticiones se agrupan por pedido antes de inferir."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

from motor import leer
from repetir import BASE, CASOS, RONDAS
from prueba import guardar

IDS = [c['id'] for c in CASOS]
NIVELES = ('high', 'xhigh')


def juicios(d):
    filas = [l.split(maxsplit=3) for l in (d / 'juicios.txt').read_text().splitlines() if l.strip()]
    if (sorted(f[0] for f in filas) != sorted(IDS)
            or any(len(f) != 4 or any(len(x) != 5 or set(x) - set('01') for x in f[1:3])
                   for f in filas)):
        raise ValueError(f'Faltan juicios completos en {d}')
    return {k: {'A': a, 'B': b} for k, a, b, _ in filas}


def leer_tanda(d, notas):
    if leer(d / 'manifest.json') != leer(BASE / 'manifest.json'):
        raise ValueError(f'Cambiaron las condiciones en {d}')
    clave = leer(d / 'clave.json')
    tiempos = leer(d / 'mediciones.json')
    textos = leer(d / 'respuestas.json')
    primero = leer(d / 'orden.json')['primero']
    filas = {}
    for i, k in enumerate(textos):
        par = {}
        for a in 'AB':
            nivel = 'xhigh' if a == clave[k] else 'high'
            m = tiempos[k][a]
            if m['texto'] != textos[k][a] or m['segundos'] <= 0:
                raise ValueError(f'Medición inválida en {d} {k}')
            par[nivel] = dict(nota=notas[k][a], puntos=notas[k][a].count('1'),
                              segundos=m['segundos'], palabras=len(m['texto'].split()),
                              inicio=m['inicio'])
        sale = min(NIVELES, key=lambda n: par[n]['inicio'])
        if (sale == primero) != (i % 2 == 0):
            raise ValueError(f'Orden inesperado en {d} {k}')
        par['primero'] = sale
        filas[k] = par
    if sorted(filas) != sorted(IDS):
        raise ValueError('Faltan casos')
    return filas


def p_bilateral(deltas):
    # Sumas enteras por pedido. Un cero no afecta el cambio de signo.
    xs = [x for x in deltas if x]
    corte = abs(sum(xs))
    if not corte:
        return 1.0
    extremos = sum(abs(sum(fila)) >= corte for fila in product(*[(x, -x) for x in xs]))
    return extremos / (2 ** len(xs))


def intervalo(deltas):
    # Remuestrear pedidos dentro de cada procedencia y conservar ambos niveles.
    rng = Random(20261219)
    fuentes = [[x for k, x in deltas.items() if k.startswith(f)] for f in 'FC']
    medias = [sum(sum(rng.choices(g, k=len(g))) for g in fuentes) / len(deltas)
              for _ in range(50000)]
    q = quantiles(medias, n=1000, method='inclusive')
    return [round(q[i], 4) for i in (24, 974)]


def resumen(pares):
    salida = {}
    for n in NIVELES:
        t = [p[n]['segundos'] for p in pares]
        salida[n] = dict(n=len(t), puntos=sum(p[n]['puntos'] for p in pares),
                         promedio=round(mean(p[n]['puntos'] for p in pares), 4),
                         criterios=[sum(map(int, bits)) for bits in zip(*(p[n]['nota'] for p in pares))],
                         palabras_mediana=median(p[n]['palabras'] for p in pares),
                         segundos_media=round(mean(t), 4), segundos_mediana=round(median(t), 4),
                         segundos_total=round(sum(t), 4))
    for campo in ('puntos', 'segundos'):
        xs = [p['high'][campo] - p['xhigh'][campo] for p in pares]
        if campo == 'segundos':
            xs = [-x for x in xs]
        salida[campo] = dict(high_mejor=sum(x > 0 for x in xs), empates=xs.count(0),
                             xhigh_mejor=sum(x < 0 for x in xs))
    return salida


def comparar(rondas):
    pares = [r[k] for r in rondas for k in IDS]
    salida = resumen(pares)
    salida['procedencia'] = {f: resumen([r[k] for r in rondas for k in IDS if k.startswith(f)])
                             for f in 'FC'}
    salida['primero'] = {n: resumen([p for p in pares if p['primero'] == n]) for n in NIVELES}
    pruebas = {}
    for campo, escala in [('puntos', 1), ('segundos', 10000)]:
        a, b = NIVELES if campo == 'puntos' else NIVELES[::-1]
        dif = {k: sum(round(r[k][a][campo]*escala) - round(r[k][b][campo]*escala)
                      for r in rondas) for k in IDS}
        casos = {k: x / (escala * len(rondas)) for k, x in dif.items()}
        pruebas[campo] = dict(diferencia=round(mean(casos.values()), 4),
                              ic95=intervalo(casos), p=p_bilateral(dif.values()),
                              por_pedido={k: round(x, 5) for k, x in casos.items()})
    menor, mayor = sorted(pruebas.values(), key=lambda prueba: prueba['p'])
    menor['p_holm'] = min(1., 2 * menor['p'])
    mayor['p_holm'] = max(menor['p_holm'], mayor['p'])
    salida['ventaja_high'] = pruebas
    return salida


def analizar(out):
    carpetas = [out / f'r{i}' for i in RONDAS]
    notas = [juicios(d) for d in carpetas]  # validar todas antes de consultar la clave
    nuevas = [leer_tanda(d, n) for d, n in zip(carpetas, notas)]
    plan = leer(out / 'plan.json')
    if [list(r) for r in nuevas] != plan['ordenes']:
        raise ValueError('Las tandas no siguen el plan')
    for k in IDS:
        if Counter(r[k]['primero'] for r in nuevas) != {'high': 2, 'xhigh': 2}:
            raise ValueError(f'Orden desequilibrado en {k}')
    tandas = [leer_tanda(BASE, juicios(BASE)), *nuevas]
    resultado = {'nuevas': comparar(nuevas), 'con_anterior': comparar(tandas),
                 'por_tanda': [resumen(list(r.values())) for r in tandas]}
    guardar(out / 'resultado.json', resultado)
    tabla = ['# Resultados por pedido', '',
             'Cuatro tandas nuevas. Cada celda compara **high / xhigh**, en ese orden.',
             'Se indican el promedio sobre cinco, las respuestas precisas sobre cuatro',
             'y el tiempo medio en segundos hasta recibir el texto completo.', '',
             '| Caso | Pedido | Puntos | Precisas | Segundos |',
             '|---|---|---:|---:|---:|']
    for c in CASOS:
        k = c['id']
        s = resumen([r[k] for r in nuevas])
        columnas = [k, c['pregunta'].replace('|', '\\|')]
        for campo in ['promedio', 'criterios', 'segundos_media']:
            valores = [s[n][campo] for n in NIVELES]
            columnas.append(' / '.join(str(x[2]) if campo == 'criterios'
                                       else f'{x:.2f}'.replace('.', ',') for x in valores))
        tabla.append('| ' + ' | '.join(columnas) + ' |')
    (out / 'pedidos.md').write_text('\n'.join(tabla) + '\n')
    for grupo in ['nuevas', 'con_anterior']:
        print(grupo)
        for n in NIVELES:
            print(n, resultado[grupo][n])
        for medida, datos in resultado[grupo]['ventaja_high'].items():
            print(medida, {k: v for k, v in datos.items() if k != 'por_pedido'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('carpeta', type=Path)
    analizar(parser.parse_args().carpeta)
