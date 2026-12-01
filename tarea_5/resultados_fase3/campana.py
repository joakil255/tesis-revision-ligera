#!/usr/bin/env python3
"""Lanzador reanudable de la campaña de resultados de tarea_5/Tarea_5.py (fase 3; matriz aprobada en MATRIZ.md).

Uso:
    python3 tarea_5/resultados_fase3/campana.py [M5 M6 ...]   corre los casos indicados (todos si no se indica ninguno), en serie
    python3 tarea_5/resultados_fase3/campana.py --listar
Cada caso corre en resultados_fase3/campana/<caso>/corrida (cwd) con PERMEO_CACHE nuevo y vacío en resultados_fase3/campana/<caso>/cache.
Reanudable (mismo criterio que regresion/casos_tarea5.py): un caso cuyo corrida.log dice "# codigo_salida: 0" se salta; uno interrumpido
(sin log final o con código distinto de 0) se repite desde cero, borrando solo su carpeta y dejando el log anterior como corrida.log.incompleto.
Medición (como calibracion/calib.py): cada línea del log lleva los segundos desde el inicio; al final se escriben codigo_salida, tiempo_s y
memoria_max_MB (ru_maxrss del hijo). Cada caso se ejecuta en un proceso propio (--uno), así la memoria máxima es la del caso.
Solo biblioteca estándar; el intérprete de Tarea_5.py es PYTHON_FX (por defecto el entorno de las referencias).
"""
import os
import sys
import time
import shutil
import subprocess
import resource

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PY = os.environ.get('PYTHON_FX', '/tmp/claude-0/mm/envs/fx_desde_yml/bin/python')
BASE = os.path.join(AQUI, 'campana')
COMUN = dict(NO_SHOW='1', MPLBACKEND='Agg', PYTHONDONTWRITEBYTECODE='1')
ZOOM = dict(FREQ_RANGO='200,320,61', NOVAL='1')
ESC01_ELAS = dict(PERMEO_ESCALA='0.1', PELICULA='elastomero_20um', PERMEO_T='0.01')

# caso -> (variables propias, descripción). Sin FREQ_RANGO = rejilla por defecto linspace(100, 1000, 100); sin NOVAL = con validaciones.
CASOS = {
    'M5': (dict(PERMEO_ESCALA='0.1'), 'escala 0.1, jfm_pei'),
    'M6': (dict(ESC01_ELAS), 'escala 0.1, elastomero_20um con T = 0.01 N/m (mejor candidato de permeo_diseno_verificado.csv)'),
    'M8': (dict(ESC01_ELAS, PERMEO_MALLA_CELDA='0.5'), 'M6 con malla de celda fina (convergencia)'),
    'M7': (dict(ESC01_ELAS, PERMEO_ETA_P='0.1'), 'M6 con eta_p = 0.1 [SUPUESTO]'),
    'M1': (dict(PERMEO_MORF='cerrada'), 'cerrada, celda jfm, jfm_pei, escala 1'),
    'M2': (dict(PERMEO_MORF='dead_end'), 'dead_end, celda jfm, jfm_pei, escala 1'),
    'M3': (dict(PERMEO_MORF='mixta'), 'mixta, celda jfm, jfm_pei, escala 1'),
    'M4': (dict(MATERIAL='permeo_wm', PELICULA='wm_polimida'), 'conectada, celda WM, wm_polimida, escala 1'),
    'Z1': (dict(PERMEO_MORF='cerrada', **ZOOM), 'zoom 200-320 Hz de M1 (sin validaciones)'),
    'Z2': (dict(PERMEO_MORF='dead_end', **ZOOM), 'zoom 200-320 Hz de M2 (sin validaciones)'),
    'Z3': (dict(PERMEO_MORF='mixta', **ZOOM), 'zoom 200-320 Hz de M3 (sin validaciones)'),
    'Z6': (dict(ESC01_ELAS, FREQ_RANGO='300,420,61', NOVAL='1'), 'zoom 300-420 Hz de M6 (sin validaciones)'),
    'Z7': (dict(ESC01_ELAS, PERMEO_ETA_P='0.1', FREQ_RANGO='300,420,61', NOVAL='1'), 'zoom 300-420 Hz de M7 (sin validaciones)'),
    'ZM2': (dict(PERMEO_MORF='dead_end', FREQ_RANGO='860,920,31', NOVAL='1'), 'zoom 860-920 Hz de M2 (sin validaciones)'),
    'ZM4': (dict(MATERIAL='permeo_wm', PELICULA='wm_polimida', FREQ_RANGO='800,860,31', NOVAL='1'), 'zoom 800-860 Hz de M4 (sin validaciones)'),
    # pendientes P1 y P3 de RESULTADOS.md (aprobados en la consulta 5.3)
    'ZW1': (dict(MATERIAL='permeo_wm', PELICULA='wm_polimida', FREQ_RANGO='180,215,36', NOVAL='1'), 'P1: zoom 180-215 Hz de M4, primera banda WM (sin validaciones)'),
    'M9': (dict(PERMEO_ESCALA='0.05', PELICULA='elastomero_10um'), 'P3: escala 0.05, elastomero_10um, T = 0 (fila 5 de permeo_diseno_verificado.csv)'),
    # pendiente P2: zooms finos (0.25 Hz) de los picos con eta_p = 0 (opción aprobada en la consulta 5.3)
    'ZF1': (dict(PERMEO_MORF='cerrada', FREQ_RANGO='244,284,161', NOVAL='1'), 'P2: zoom fino 244-284 Hz de M1 (sin validaciones)'),
    'ZF2': (dict(PERMEO_MORF='dead_end', FREQ_RANGO='888,896,33', NOVAL='1'), 'P2: zoom fino 888-896 Hz de M2 (sin validaciones)'),
    'ZF3': (dict(PERMEO_MORF='mixta', FREQ_RANGO='888,896,33', NOVAL='1'), 'P2: zoom fino 888-896 Hz de M3 (sin validaciones)'),
    'ZF4': (dict(MATERIAL='permeo_wm', PELICULA='wm_polimida', FREQ_RANGO='822,834,49', NOVAL='1'), 'P2: zoom fino 822-834 Hz de M4 (sin validaciones)'),
    # pendientes P2b y P11 de RESULTADOS.md (pedidos por el usuario tras la Etapa 5)
    'ZG1': (dict(PERMEO_MORF='cerrada', FREQ_RANGO='260.5,261.5,21', NOVAL='1'), 'P2b: zoom 0.05 Hz del pico mayor de la cerrada (sin validaciones)'),
    'ZG2': (dict(PERMEO_MORF='dead_end', FREQ_RANGO='890,891,21', NOVAL='1'), 'P2b: zoom 0.05 Hz del pico mayor del dead_end (sin validaciones)'),
    'ZG3': (dict(PERMEO_MORF='mixta', FREQ_RANGO='890.25,891.25,21', NOVAL='1'), 'P2b: zoom 0.05 Hz del pico mayor de la mixta en 891 Hz (sin validaciones)'),
    'M10': (dict(PERMEO_ESCALA='0.05', PELICULA='elastomero_10um', PERMEO_MALLA_CELDA='0.5'), 'P11: M9 con malla de celda 0.5 (convergencia a escala 0.05)'),
}


def terminado(log):
    return os.path.exists(log) and '# codigo_salida: 0' in open(log, encoding='utf-8').read()


def correr_uno(caso):
    d = os.path.join(BASE, caso)
    log = os.path.join(d, 'corrida.log')
    previo = None
    if os.path.exists(log):
        previo = open(log, encoding='utf-8').read()
    elif os.path.exists(log + '.parcial'):
        previo = open(log + '.parcial', encoding='utf-8').read()
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, 'corrida'))
    os.makedirs(os.path.join(d, 'cache'))
    if previo is not None:
        with open(log + '.incompleto', 'w', encoding='utf-8') as fh:
            fh.write(previo)
    var = dict(COMUN, **CASOS[caso][0], PERMEO_CACHE=os.path.join(d, 'cache'))
    t0 = time.time()
    with open(log + '.parcial', 'w', encoding='utf-8') as fh:
        fh.write(f'# caso: {caso} ({CASOS[caso][1]})\n# variables: {" ".join(f"{k}={v}" for k, v in var.items())}\n')
        fh.write(f'# inicio: {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
        p = subprocess.Popen([PY, '-u', os.path.join(RAIZ, 'tarea_5', 'Tarea_5.py')], cwd=os.path.join(d, 'corrida'),
                             env=dict(os.environ, **var), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for linea in p.stdout:
            fh.write(f'{time.time() - t0:8.1f} | {linea}')
            fh.flush()
        rc = p.wait()
        mem = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
        fh.write(f'# codigo_salida: {rc}\n# tiempo_s: {time.time() - t0:.1f}\n# memoria_max_MB: {mem:.0f}\n')
    os.replace(log + '.parcial', log)
    print(f'{caso} rc {rc} {time.time() - t0:.1f} s {mem:.0f} MB {time.strftime("%H:%M:%S")}', flush=True)
    return rc


def main():
    args = sys.argv[1:]
    if args == ['--listar']:
        for c, (v, desc) in CASOS.items():
            print(f'{c:3s} {" ".join(f"{k}={x}" for k, x in v.items()):75s} {desc}')
        return 0
    if args[:1] == ['--uno']:
        return correr_uno(args[1])
    casos = args or list(CASOS)
    desconocidos = [c for c in casos if c not in CASOS]
    if desconocidos:
        raise SystemExit(f'casos desconocidos: {desconocidos}')
    rc = {}
    for c in casos:
        if terminado(os.path.join(BASE, c, 'corrida.log')):
            print(f'{c} ya completo, se salta', flush=True)
            rc[c] = 0
            continue
        rc[c] = subprocess.run([sys.executable, os.path.abspath(__file__), '--uno', c]).returncode
    print('FIN', ' '.join(f'{c}={r}' for c, r in rc.items()), flush=True)
    return 0 if all(r == 0 for r in rc.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
