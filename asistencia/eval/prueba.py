"""Ejecutar desde cualquier carpeta con Python 3.10+ y fx configurado para Qwen."""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import statistics
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = 'd8538df668339bb1855a62c2c9fb686eb962698b'

ARCHIVOS = ['AGENTS.md', 'CLAUDE.md', 'journal/README.md']
PADRE = """# Rules
- Be direct and concise
- Skip unnecessary analysis
- Act immediately instead of explaining what you're about to do
- No preamble, no summaries
- Write code first, explain only if asked
"""


def guardar(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def hash_texto(texto):
    return hashlib.sha256(texto.encode()).hexdigest()


def ejecutar(caso, archivos, proveedor, modelo='qwen4-35b', esfuerzo=None):
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        repo = home / 'projects/tesina'
        (repo / '.git').mkdir(parents=True)
        (repo.parent / 'AGENTS.md').write_text(PADRE)
        for nombre in ARCHIVOS[:2]:
            (repo / nombre).write_text(archivos[nombre])
        (home / '.fx').mkdir()
        guardar(home / '.fx/settings.json', {'providers': {'monster': proveedor},
                'provider': 'monster', 'models': {'monster': modelo}, 'effort': esfuerzo or 'high'})
        prompt = ('Respondé al último pedido en su contexto histórico. Usá sólo los datos '
                  'de este mensaje, sin herramientas ni cambios de archivos.\n')
        if caso['id'] == 'F6':
            prompt += '\nGuía de bitácora vigente:\n' + archivos['journal/README.md']
        prompt += '\nContexto:\n' + caso['contexto'] + '\n\nPedido:\n' + caso['pregunta']
        cmd = [shutil.which('fx'), 'ask', '--no-save', '--ask', '--json',
               '--provider', 'monster', '--model', modelo]
        if esfuerzo:
            cmd.extend(['--effort', esfuerzo])
        cmd.extend(['--', prompt])
        r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=240,
                           env={'HOME': temp, 'PATH': '/usr/bin:/bin', 'TERM': 'dumb'})
        if r.returncode:
            raise RuntimeError(r.stderr[:300] or str(json.loads(r.stdout).get('error', 'falló fx'))[:300])
        obj = json.loads(r.stdout)
        if obj.get('tool_calls') or not obj.get('final_output') or obj.get('partial'):
            raise RuntimeError('Respuesta inválida o uso de herramientas')
        return obj['final_output'].strip()


def generar(out, guia=None):
    s = json.loads((Path.home() / '.fx/settings.json').read_text())
    p = s['providers']['monster']
    if p['auth'] != {'type': 'none'} or p['protocol'] != 'openai-chat-completions':
        raise ValueError('Revisar la configuración local del proveedor monster')
    versiones = {
        'antes': {f: subprocess.check_output(['git', 'show', BASE + ':' + f],
                                              cwd=ROOT).decode() for f in ARCHIVOS},
        'después': {f: (ROOT / f).read_text() for f in ARCHIVOS}}
    if versiones['después']['AGENTS.md'] != versiones['después']['CLAUDE.md']:
        raise ValueError('Las dos guías deben coincidir')
    if guia:
        for f in ARCHIVOS[:2]:
            versiones['después'][f] = guia.read_text()
    meta = {'base': BASE, 'fx': subprocess.check_output(['fx', '--version']).decode().strip(),
            'modelo': 'qwen4-35b', 'preferencia_fx': 'high',
            'casos': hash_texto(archivo.read_text()),
            'padre': hash_texto(PADRE),
            'guias': {v: {f: hash_texto(t) for f, t in a.items()} for v, a in versiones.items()}}
    if not out.exists():
        out.mkdir(parents=True)
        guardar(out / 'manifest.json', meta)
        guardar(out / 'clave.json', {c['id']: secrets.choice('AB') for c in CASOS})
        guardar(out / 'respuestas.json', {})
    if json.loads((out / 'manifest.json').read_text()) != meta:
        raise ValueError('Cambió la configuración. Usá una carpeta nueva.')
    clave = json.loads((out / 'clave.json').read_text())  # letra de la versión nueva
    respuestas = json.loads((out / 'respuestas.json').read_text())
    for caso in CASOS:
        k = caso['id']
        par = respuestas.setdefault(k, {})
        for letra in 'AB':
            if letra not in par:
                v = 'después' if letra == clave[k] else 'antes'
                par[letra] = ejecutar(caso, versiones[v], p)
                guardar(out / 'respuestas.json', respuestas)
                print(k, letra, flush=True)


def informe(out):
    respuestas = json.loads((out / 'respuestas.json').read_text())
    filas = [l.split(maxsplit=3) for l in (out / 'juicios.txt').read_text().splitlines() if l.strip()]
    if (sorted(f[0] for f in filas) != sorted(c['id'] for c in CASOS)
            or any(len(f) != 4 or any(len(x) != 5 or set(x) - set('01') for x in f[1:3])
                   for f in filas)):
        raise ValueError('Falta un juicio completo por caso')
    clave = json.loads((out / 'clave.json').read_text())
    if any(clave.get(c['id']) not in ('A', 'B') or set(respuestas.get(c['id'], {})) != {'A', 'B'}
           for c in CASOS):
        raise ValueError('Faltan respuestas o correspondencias')
    for grupo in ['F', 'C', '']:
        datos = {'antes': [], 'después': []}
        for k, a, b, _ in filas:
            if not k.startswith(grupo):
                continue
            for letra, nota in [('A', a), ('B', b)]:
                v = 'después' if letra == clave[k] else 'antes'
                datos[v].append(([int(x) for x in nota], len(respuestas[k][letra].split())))
            if not grupo:
                print(k, *[(sum(d[-1][0]), d[-1][1]) for d in datos.values()])
        if not grupo:
            cambios = [sum(b[0]) - sum(a[0]) for a, b in zip(datos['antes'], datos['después'])]
            print('Mejoran', sum(x > 0 for x in cambios), 'empatan', cambios.count(0),
                  'empeoran', sum(x < 0 for x in cambios))
        for v, d in datos.items():
            puntos = [sum(xs) for xs in zip(*(nota for nota, _ in d))]
            print(grupo or 'Todos', v, puntos, sum(puntos), '/', len(d)*5,
                  'media', round(sum(puntos)/len(d), 2),
                  'mediana', statistics.median(n for _, n in d))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('accion', choices=['generar', 'informe'])
    parser.add_argument('carpeta', type=Path)
    parser.add_argument('--guia', type=Path, help='Versión candidata en lugar de la actual')
    parser.add_argument('--control', action='store_true', help='Usar los seis casos adicionales')
    args = parser.parse_args()
    archivo = HERE / ('control.json' if args.control else 'casos.json')
    CASOS = json.loads(archivo.read_text())
    if args.accion == 'generar':
        generar(args.carpeta, args.guia)
    else:
        informe(args.carpeta)
