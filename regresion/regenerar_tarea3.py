#!/usr/bin/env python3
"""Regenera los datos de tarea_3 con el código y el entorno actuales, reanudable, con un manifiesto por corrida.

Contexto: el 2026-11-11 se corrigió lame() (regresion/diagnostico_p9/INFORME.md, secciones 5 y 8). Este lanzador vuelve a
producir los datos de tarea_3 que usa la tesis, en una carpeta NUEVA (nunca sobrescribe resultados antiguos ni referencias).
No edita ningún script: corre el original (tarea3_rapido.py) o una copia con la línea MATERIAL sustituida, escrita dentro de la
carpeta de resultados (mismo mecanismo que regresion/casos_derivados.py, pero sin tocar ese archivo).

Casos (en este orden, una cadena a la vez):
    tarea3_rapido                  tarea_3/tarea3_rapido.py, EPDM, 3 columnas, 100-1000 Hz (oficial)
    tarea3_materiales_EPDM         tarea_3/tarea3_materiales.py con MATERIAL = 'EPDM' (4 columnas, gap_x = 0.015)
    tarea3_materiales_silicona, ..._poliuretano_elastomero, ..._corcho, ..._resina_epoxi   ídem con ese material

Uso:
    python3 regresion/regenerar_tarea3.py                       todo lo aprobado, en resultados_regenerados/<AAAA-MM-DD>/
    python3 regresion/regenerar_tarea3.py --salida <carpeta>    otra carpeta de resultados (se crea si no existe)
    python3 regresion/regenerar_tarea3.py --solo tarea3_rapido [otro ...]   solo esos casos
    python3 regresion/regenerar_tarea3.py --codigo <carpeta> --commit-codigo <hash> --solo ...
        corre los scripts de <carpeta>/tarea_3/ en lugar de los del repo (p. ej. el código ANTERIOR a una corrección, extraído con
        `git archive <commit> tarea_3 | tar -x -C <carpeta>`); el manifiesto anota la carpeta y el commit indicados.
    python3 regresion/regenerar_tarea3.py --listar              muestra los casos y su estado en la carpeta de resultados
Segundo plano (las corridas largas mueren si se cierra la terminal o se reinicia el contenedor):
    nohup setsid python3 regresion/regenerar_tarea3.py --salida <carpeta> > <carpeta>/lanzador.log 2>&1 &

Reanudación: un caso se da por terminado si su manifiesto.json dice codigo_salida 0 y los md5 de los CSV listados coinciden con
los archivos; entonces se salta. Si no (corrida interrumpida o fallida) se vacía SU carpeta de caso, dentro de la carpeta de
resultados, y se repite. Nunca se toca nada fuera de ella.

Por caso se escribe  <salida>/<caso>/  con los archivos del script, corrida.log y manifiesto.json (commit, ¿árbol limpio?, md5 del
script y de la copia, hash del entorno, variables, comando, inicio, tiempo real, memoria, md5 de cada CSV/PNG/etc.).
Variable PYTHON_FX: intérprete del entorno (por defecto /tmp/claude-0/mm/envs/fx_desde_yml/bin/python, como regresion/correr.py).
Código de salida: 0 si todos los casos pedidos terminaron bien, 1 si alguno falló, 2 si el entorno no existe.
"""
import argparse
import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.environ.get('PYTHON_FX', '/tmp/claude-0/mm/envs/fx_desde_yml/bin/python')
sys.path.insert(0, os.path.join(RAIZ, 'regresion'))
import verificar_entorno  # noqa: E402

CODIGO = RAIZ            # carpeta que contiene tarea_3/ con los scripts a correr (--codigo la cambia)
COMMIT_CODIGO = None     # commit del código si CODIGO no es el repo (--commit-codigo)
LINEA_MATERIAL = "MATERIAL = 'esferas_vidrio_0.5mm'"   # línea completa de tarea3_materiales.py que se sustituye (debe salir 1 vez)
ELASTICOS = ['EPDM', 'silicona', 'poliuretano_elastomero', 'corcho', 'resina_epoxi']
# nombre del caso -> (script del repo, material o None, variables propias del caso)
CASOS = {'tarea3_rapido': ('tarea_3/tarea3_rapido.py', None, {})}
for _m in ELASTICOS:
    CASOS[f'tarea3_materiales_{_m}'] = ('tarea_3/tarea3_materiales.py', _m, {})
# Variables que fija este lanzador (las mismas que regresion/correr.py): sin ventanas y sin bytecode en las carpetas del repo.
FIJAS = {'MPLBACKEND': 'Agg', 'NO_SHOW': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
# Extensiones que se consideran datos versionables (el resto: PNG, .msh... queda en la carpeta pero git lo ignora).
DATOS = ('.csv', '.json', '.log')


def md5(ruta):
    h = hashlib.md5()
    with open(ruta, 'rb') as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b''):
            h.update(bloque)
    return h.hexdigest()


def git(*args):
    r = subprocess.run(['git', '-C', RAIZ, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def texto_copia(script, material):
    """Script base con la línea MATERIAL sustituida; falla si la línea no aparece exactamente una vez."""
    with open(os.path.join(CODIGO, script), encoding='utf-8') as fh:
        lineas = fh.read().split('\n')
    idx = [i for i, l in enumerate(lineas) if l == LINEA_MATERIAL]
    if len(idx) != 1:
        raise SystemExit(f'{script}: la línea {LINEA_MATERIAL!r} aparece {len(idx)} veces (se esperaba 1); no se puede derivar el caso')
    lineas[idx[0]] = f"MATERIAL = '{material}'"
    return '\n'.join(lineas)


def archivos_de(carpeta):
    return sorted(os.path.relpath(os.path.join(d, f), carpeta) for d, _, fs in os.walk(carpeta) for f in fs
                  if f not in ('manifiesto.json',))


def terminado(carpeta):
    """True si el manifiesto dice código 0 y todos los archivos listados existen con el mismo md5."""
    ruta = os.path.join(carpeta, 'manifiesto.json')
    if not os.path.isfile(ruta):
        return False
    try:
        with open(ruta, encoding='utf-8') as fh:
            m = json.load(fh)
        return m.get('codigo_salida') == 0 and bool(m.get('archivos_md5')) and all(
            os.path.isfile(os.path.join(carpeta, a)) and md5(os.path.join(carpeta, a)) == h for a, h in m['archivos_md5'].items())
    except (OSError, ValueError):
        return False


def info_entorno():
    prefijo = verificar_entorno.prefijo_de_python(PY)
    difs, res = verificar_entorno.diferencias(prefijo)
    return {'prefijo': res['prefijo'], 'hash_entorno': res['hash_entorno'], 'hash_lista': res['hash_lista'],
            'identico_a_entorno_explicito': not difs, 'n_diferencias': len(difs),
            'version_python': subprocess.run([PY, '-c', 'import sys;print(sys.version.split()[0])'], capture_output=True, text=True).stdout.strip()}


def correr_caso(caso, salida, entorno):
    script, material, vars_caso = CASOS[caso]
    carpeta = os.path.join(salida, caso)
    if os.path.isdir(carpeta):
        shutil.rmtree(carpeta)            # solo la carpeta de ESTE caso dentro de la carpeta de resultados: corrida previa incompleta
    os.makedirs(carpeta)
    ruta_script = os.path.join(CODIGO, script)
    md5_base = md5(ruta_script)
    md5_copia = None
    if material:
        ruta_script = os.path.join(carpeta, os.path.basename(script))
        with open(ruta_script, 'w', encoding='utf-8') as fh:
            fh.write(texto_copia(script, material))
        md5_copia = md5(ruta_script)
    env = dict(os.environ)
    env.update(FIJAS)
    env.update(vars_caso)
    comando = [PY, ruta_script]
    inicio = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    ru0 = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    t0 = time.time()
    ruta_log = os.path.join(carpeta, 'corrida.log')
    with open(ruta_log, 'w', encoding='utf-8') as flog:
        flog.write(f'# caso: {caso}\n# script: {script}' + (f" (copia con MATERIAL = '{material}')" if material else '') +
                   f'\n# inicio: {inicio}\n# cwd: {carpeta}\n# python: {PY}\n# comando: {" ".join(comando)}\n#\n')
        flog.flush()
        r = subprocess.run(comando, cwd=carpeta, env=env, stdout=flog, stderr=subprocess.STDOUT)
    dt = time.time() - t0
    ru1 = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    archivos = archivos_de(carpeta)
    arbol_sucio = None if COMMIT_CODIGO else git('status', '--porcelain', '--', 'tarea_3', 'comun')
    manifiesto = {
        'caso': caso, 'script': script, 'material': material,
        'script_corrido': os.path.basename(ruta_script) if material else script,
        'md5_script_base': md5_base, 'md5_copia': md5_copia,
        'commit': COMMIT_CODIGO or git('rev-parse', 'HEAD'), 'rama': None if COMMIT_CODIGO else git('branch', '--show-current'),
        'carpeta_codigo': CODIGO, 'commit_del_lanzador': git('rev-parse', 'HEAD'),
        'scripts_sin_confirmar_en_git': arbol_sucio.splitlines() if arbol_sucio else [],
        'entorno': entorno,
        'variables': {**FIJAS, **vars_caso}, 'comando': ' '.join(comando),
        'nproc': os.cpu_count(), 'inicio_utc': inicio, 'tiempo_s': round(dt, 1),
        'memoria_max_GB': round(max(ru1, ru0) / 1e6, 2), 'codigo_salida': r.returncode,
        'archivos_md5': {a: md5(os.path.join(carpeta, a)) for a in archivos},
        'archivos_versionables': [a for a in archivos if a.endswith(DATOS)],
    }
    with open(os.path.join(carpeta, 'manifiesto.json'), 'w', encoding='utf-8') as fh:
        json.dump(manifiesto, fh, indent=2, ensure_ascii=False)
    # 'corrida.log' se creó antes del manifiesto y ya está en archivos_md5 (su md5 no cambia después)
    return r.returncode, dt


def main():
    ap = argparse.ArgumentParser(description='Regenera los datos de tarea_3 (reanudable, con manifiesto).')
    ap.add_argument('--salida', default=os.path.join(RAIZ, 'resultados_regenerados', datetime.now().strftime('%Y-%m-%d')))
    ap.add_argument('--solo', nargs='+', choices=list(CASOS), help='casos a correr (por defecto todos)')
    ap.add_argument('--listar', action='store_true')
    ap.add_argument('--codigo', help='carpeta con tarea_3/ de la que se corren los scripts (por defecto el repo)')
    ap.add_argument('--commit-codigo', help='commit del que sale --codigo (obligatorio con --codigo)')
    a = ap.parse_args()
    global CODIGO, COMMIT_CODIGO
    if a.codigo:
        if not a.commit_codigo:
            ap.error('--codigo requiere --commit-codigo')
        CODIGO, COMMIT_CODIGO = os.path.abspath(a.codigo), a.commit_codigo
    salida = os.path.abspath(a.salida)
    casos = a.solo or list(CASOS)
    if a.listar:
        for c in CASOS:
            print(f'{c:42s} {"TERMINADO" if terminado(os.path.join(salida, c)) else "pendiente"}')
        return 0
    if not os.path.isfile(PY):
        print(f'ERROR: no existe el intérprete del entorno: {PY} (ver regresion/README.md, sección del entorno)')
        return 2
    os.makedirs(salida, exist_ok=True)
    entorno = info_entorno()
    print(f'salida: {salida}\nentorno: {entorno["prefijo"]} hash {entorno["hash_entorno"][:12]}… idéntico a la lista: {entorno["identico_a_entorno_explicito"]}')
    fallos = 0
    for c in casos:
        if terminado(os.path.join(salida, c)):
            print(f'[{c}] ya terminado: se salta')
            continue
        print(f'[{c}] corriendo… ({datetime.now().strftime("%H:%M:%S")})', flush=True)
        rc, dt = correr_caso(c, salida, entorno)
        print(f'[{c}] código {rc}, {dt:.1f} s', flush=True)
        fallos += rc != 0
    print('FIN:', 'todo bien' if not fallos else f'{fallos} caso(s) fallaron')
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
