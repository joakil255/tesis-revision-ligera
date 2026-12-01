#!/usr/bin/env python3
"""Casos de regresión de tarea_5/Tarea_5.py (refactorización, tarea_5/HOJA_DE_RUTA_REFACTOR.md, Etapa 1) y driver de corridas.

Uso:
    python3 regresion/casos_tarea5.py <pasada> [--cache-fija] [C1 C2 ...]   corre los casos (todos si no se indican) con la etiqueta refactor_t5/<pasada>/<caso>
    --cache-fija: cada corrida lee las tablas de celda congeladas en regresion/referencias_tarea5/<caso>/cache_tablas/ (copiadas a una carpeta
    nueva junto a la de trabajo); sin la opción, PERMEO_CACHE vacío (la celda se recalcula). Decisión del usuario (2026-11-10): la verificación
    principal (C1-C10) usa caché fija y tolerancia 1e-10; C1v y C2v (= C1, C2 con caché vacía) cubren el cálculo de la tabla.
    python3 regresion/casos_tarea5.py --listar
Reanudable: un caso ya terminado con código 0 se salta; uno interrumpido se repite desde cero (borrando solo su carpeta de trabajo).
Cada corrida usa un PERMEO_CACHE vacío y nuevo, dentro de su carpeta de trabajo.
"""
import os
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORTO = {'FREQ_RANGO': '100,1000,19'}

# caso -> (script, variables de entorno, argumentos del script, descripción)
CASOS = {
    'C1':  ('tarea_5/Tarea_5.py', {}, [], 'defecto completo: 100 frec., F1, F3 (3 cierres), F4, F5, sensibilidad'),
    'C2':  ('tarea_5/Tarea_5.py', {'GEOMETRIA': 'capa1d', 'FREQ_RANGO': '100,1000,19', 'COMPARAR_CIERRES': '1'}, [], 'capa1d: F2 (FEM vs TMM), config. de la puerta F'),
    'C3':  ('tarea_5/Tarea_5.py', {'PERMEO_MORF': 'cerrada', **CORTO}, [], 'morfología cerrada'),
    'C4':  ('tarea_5/Tarea_5.py', {'PERMEO_MORF': 'dead_end', **CORTO}, [], 'morfología dead_end'),
    'C5':  ('tarea_5/Tarea_5.py', {'PERMEO_MORF': 'mixta', **CORTO}, [], 'morfología mixta'),
    'C6':  ('tarea_5/Tarea_5.py', {'PERMEO_MOTOR': 'asintotico', 'BASE_POROSA': 'espuma_blanda', **CORTO}, [], 'motor asintótico'),
    'C7':  ('tarea_5/Tarea_5.py', {'MATERIAL': 'permeo_wm', 'NOVAL': '1', **CORTO}, [], 'celda WM'),
    'C8':  ('tarea_5/Tarea_5.py', {'PERMEO_T': '1', 'TERMICO': 'lafarge', 'NMODOS': '6', 'PERMEO_ESCALA': '0.5', 'FREQ_RANGO': '200,320,7', 'NOVAL': '1'}, [],
            'sufijos, térmico Lafarge, NMODOS, escala'),
    'C9':  ('tarea_5/Tarea_5.py', {'NOSUF': '1', 'MALLA_FACTOR': '1.5', 'NFREQ': '3', 'NOVAL': '1'}, [], 'NOSUF, MALLA_FACTOR, NFREQ'),
    'C10': ('tarea_5/Tarea_5.py', {'MPI_N': '2', 'FREQ_RANGO': '200,320,7', 'NOVAL': '1'}, [], 'MPI con 2 procesos (tabla de celda precalculada en serie)'),
    'C11': ('tarea_5/permeo_validar.py', {}, ['--test'], 'suite de validación A–F (110 filas)'),
}
CASOS['C1v'] = (CASOS['C1'][0], dict(CASOS['C1'][1]), [], CASOS['C1'][3] + ' — con caché VACÍA (recalcula la celda)')
CASOS['C2v'] = (CASOS['C2'][0], dict(CASOS['C2'][1]), [], CASOS['C2'][3] + ' — con caché VACÍA (recalcula la celda)')
# PROMPT Z: forma x nativa (PERMEO_ANISO=x, flujo solo en x en la columna; orientación D3 [SUPUESTO]). Las corridas son las de P15
# (tarea_5/resultados_fase3/anisotropo2/corridas/) que con tubo_anisotropo.py dieron los mismos resultados (max|dif| <= 1e-10).
CASOS['C12'] = ('tarea_5/Tarea_5.py', {'PERMEO_ANISO': 'x', 'PELICULA': 'mm_pe', 'PERMEO_ESCALA': '0.05'}, [],
                'forma x nativa: mm_pe, escala 0.05, 100 frec., F1, F3 (3 cierres), F4, sensibilidad')
CASOS['C13'] = ('tarea_5/Tarea_5.py', {'PERMEO_ANISO': 'x', 'FREQ_RANGO': '262.75,264.25,31', 'NOVAL': '1'}, [],
                'forma x nativa: conectada JFM a escala 1, ventana 262.75-264.25 Hz (31 frec.)')
CASOS['C14'] = ('tarea_5/Tarea_5.py', {'PERMEO_ANISO': 'x', 'GEOMETRIA': 'capa1d', 'FREQ_RANGO': '100,1000,19', 'COMPARAR_CIERRES': '1'}, [],
                'forma x nativa en capa1d: F2 (FEM vs TMM) con la columna x')
CON_CACHE_FIJA = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C12', 'C13', 'C14']
DREF = os.path.join(RAIZ, 'regresion', 'referencias_tarea5')


def terminado(caso, texto_log):
    """Corrida completa: código 0; para C11, la suite terminó su tabla (devuelve 1 si hay algún FAIL: hoy D7, documentado)."""
    if '# codigo_salida: 0' in texto_log:
        return True
    return caso == 'C11' and '# codigo_salida:' in texto_log and 'Tabla en permeo_validacion.csv' in texto_log


def etiqueta(pasada, caso):
    return f'refactor_t5/{pasada}/{caso}'


def dir_trabajo(pasada, caso):
    script = CASOS[caso][0]
    return os.path.join(RAIZ, 'regresion', 'trabajo', os.path.dirname(script), os.path.splitext(os.path.basename(script))[0], etiqueta(pasada, caso))


def ruta_log(pasada, caso):
    script = CASOS[caso][0]
    t, n = os.path.dirname(script), os.path.splitext(os.path.basename(script))[0]
    return os.path.join(RAIZ, 'regresion', 'logs', etiqueta(pasada, caso), f'{t}__{n}.log')


def correr(pasada, caso, cache_fija=False):
    script, variables, args, _ = CASOS[caso]
    log = ruta_log(pasada, caso)
    if os.path.exists(log) and terminado(caso, open(log, encoding='utf-8').read()):
        print(f'{caso} {pasada}: ya completo, se salta', flush=True)
        return 0
    if os.path.exists(log):
        os.replace(log, log + '.incompleto')
    shutil.rmtree(dir_trabajo(pasada, caso), ignore_errors=True)
    cache = 'NUEVO'
    if cache_fija:
        if caso not in CON_CACHE_FIJA:
            raise SystemExit(f'{caso}: no usa caché fija')
        origen = os.path.join(DREF, caso, 'cache_tablas')
        cache = dir_trabajo(pasada, caso) + '_cache_fija'
        shutil.rmtree(cache, ignore_errors=True)
        shutil.copytree(origen, cache)
    elif caso == 'C10':
        # La celda (permeo_celda.py) no funciona con MPI (matriz serial con COMM_WORLD; ver regresion/logs/refactor_t5/C10_mpi_hoy_falla.log).
        # Decisión del usuario: la tabla de celda se calcula antes EN SERIE y la corrida MPI la lee de esa caché.
        pre = dir_trabajo(pasada, caso) + '_cache_serie'
        shutil.rmtree(pre, ignore_errors=True)
        os.makedirs(os.path.join(pre, 'corrida')); os.makedirs(os.path.join(pre, 'cache'))
        env = dict(os.environ, MPLBACKEND='Agg', NO_SHOW='1', PYTHONDONTWRITEBYTECODE='1', PERMEO_CACHE=os.path.join(pre, 'cache'),
                   **{k: v for k, v in variables.items() if k != 'MPI_N'})
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(os.path.join(os.path.dirname(log), 'C10_cache_serie.log'), 'w', encoding='utf-8') as fh:
            r = subprocess.run([os.environ.get('PYTHON_FX', '/tmp/claude-0/mm/envs/fx_desde_yml/bin/python'), os.path.join(RAIZ, script)],
                               cwd=os.path.join(pre, 'corrida'), env=env, stdout=fh, stderr=subprocess.STDOUT)
        if r.returncode != 0:
            print(f'C10 {pasada}: falló el paso en serie que llena la caché (código {r.returncode})', flush=True)
            return r.returncode
        cache = os.path.join(pre, 'cache')
    env_args = [f'{k}={v}' for k, v in variables.items()] + ([] if caso == 'C11' else [f'PERMEO_CACHE={cache}'])   # la suite maneja sus carpetas
    cmd = [sys.executable, os.path.join(RAIZ, 'regresion', 'correr.py'), script, etiqueta(pasada, caso)] + env_args + (['--'] + args if args else [])
    print(f'{caso} {pasada}: {" ".join(cmd[2:])}', flush=True)
    return subprocess.run(cmd).returncode


def main():
    if sys.argv[1:] == ['--listar']:
        for c, (s, v, a, d) in CASOS.items():
            print(f'{c:4s} {s:26s} {" ".join(f"{k}={x}" for k, x in v.items()):70s} {" ".join(a):7s} {d}')
        return 0
    pasada = sys.argv[1]
    fija = '--cache-fija' in sys.argv[2:]
    casos = [c for c in sys.argv[2:] if c != '--cache-fija'] or (CON_CACHE_FIJA if fija else list(CASOS))
    rc = {c: correr(pasada, c, fija) for c in casos}
    print('FIN', ' '.join(f'{c}={r}' for c, r in rc.items()), flush=True)
    return 0 if all(r == 0 for r in rc.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
