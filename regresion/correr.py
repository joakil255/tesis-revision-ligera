#!/usr/bin/env python3
"""Lanza un script de cálculo del repo en una carpeta de trabajo aislada y registra tiempo, memoria y salida.

No modifica el script: lo ejecuta como  <python del entorno> <repo>/<tarea>/<script>.py  con cwd = carpeta de trabajo
(decisión D1 de regresion/HOJA_DE_RUTA_REFERENCIAS.md). Python pone la carpeta del script en sys.path, así que los
imports de vecinos funcionan igual que al correrlo desde su carpeta.
Un caso derivado de regresion/casos_derivados.py (p. ej. tarea_3/tarea3_materiales_EPDM.py) se corre como una copia del
script base con sus sustituciones, escrita en la carpeta de trabajo; la copia no tiene imports de vecinos.

Uso:
    python3 regresion/correr.py <tarea_N/script.py> <etiqueta_corrida> [VAR=valor ...] [-- argumentos del script]
    Variable especial MPI_N=<n>: lanza con  <entorno>/bin/mpirun -n <n>  (no se pasa al script).
    La etiqueta puede tener subcarpetas (p. ej. refactor_t5/A/C1).
Variables:
    PYTHON_FX   intérprete del entorno (por defecto /tmp/claude-0/mm/envs/fx_desde_yml/bin/python)
Salidas:
    regresion/trabajo/<tarea>/<script>/<etiqueta>/        archivos que escribe el script (ignorado por git)
    regresion/logs/<etiqueta>/<tarea>__<script>.log       stdout+stderr del script + resumen (tiempo, memoria, archivos)
    regresion/logs/<etiqueta>/resumen.csv                 una fila por corrida
"""
import csv
import os
import resource
import subprocess
import sys
import time
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.environ.get('PYTHON_FX', '/tmp/claude-0/mm/envs/fx_desde_yml/bin/python')

sys.path.insert(0, os.path.join(RAIZ, 'regresion'))
import casos_derivados  # noqa: E402


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    rel, etiqueta = sys.argv[1], sys.argv[2]
    resto = sys.argv[3:]
    args_script = resto[resto.index('--') + 1:] if '--' in resto else []
    resto = resto[:resto.index('--')] if '--' in resto else resto
    extra = dict(a.split('=', 1) for a in resto)
    for k, v in casos_derivados.variables(rel).items():   # variables propias del caso (las dadas en la línea de comandos mandan)
        extra.setdefault(k, v)
    mpi_n = extra.pop('MPI_N', None)
    script = os.path.join(RAIZ, rel)
    tarea, nombre = os.path.dirname(rel), os.path.splitext(os.path.basename(rel))[0]
    trabajo = os.path.join(RAIZ, 'regresion', 'trabajo', tarea, nombre, etiqueta)
    if os.path.exists(trabajo) and os.listdir(trabajo):
        print(f'ERROR: la carpeta de trabajo ya existe y no está vacía: {trabajo}')
        return 2
    os.makedirs(trabajo, exist_ok=True)
    if casos_derivados.es_copia(rel):
        script = casos_derivados.escribir(rel, trabajo)
    elif casos_derivados.es_caso(rel):   # solo variables: se corre el script original
        script = os.path.join(RAIZ, casos_derivados.script_base(rel))
    dlog = os.path.join(RAIZ, 'regresion', 'logs', etiqueta)
    os.makedirs(dlog, exist_ok=True)
    ruta_log = os.path.join(dlog, f'{tarea}__{nombre}.log')
    comando = ([os.path.join(os.path.dirname(PY), 'mpirun'), '-n', mpi_n] if mpi_n else []) + [PY, script] + args_script

    env = dict(os.environ)
    env['MPLBACKEND'] = 'Agg'      # plt.show() no bloquea; las figuras se guardan igual
    env['NO_SHOW'] = '1'           # solo lo leen Tarea_4/tarea3_biot/Tarea_5; los demás lo ignoran
    env['PYTHONDONTWRITEBYTECODE'] = '1'   # no dejar __pycache__ dentro de las carpetas del repo
    if 'PERMEO_CACHE' in extra and extra['PERMEO_CACHE'] == 'NUEVO':
        extra['PERMEO_CACHE'] = os.path.join(trabajo, 'cache_vacio')
        os.makedirs(extra['PERMEO_CACHE'])
    env.update(extra)

    inicio = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    t0 = time.time()
    with open(ruta_log, 'w', encoding='utf-8') as flog:
        flog.write(f'# script: {rel}\n' + (f'# caso derivado de {casos_derivados.script_base(rel)} (copia: {script}, md5 '
                                              f'{casos_derivados.md5_texto(rel)})\n' if casos_derivados.es_copia(rel) else
                                              f'# caso con variables de {casos_derivados.script_base(rel)} (script original)\n' if casos_derivados.es_caso(rel) else '')
                   + f'# etiqueta: {etiqueta}\n# inicio: {inicio}\n# cwd: {trabajo}\n# python: {PY}\n')
        flog.write(f'# variables: MPLBACKEND=Agg NO_SHOW=1 ' + ' '.join(f'{k}={v}' for k, v in extra.items()) + '\n')
        flog.write(f'# comando: {" ".join(comando)}\n')
        flog.write(f'# OMP_NUM_THREADS={env.get("OMP_NUM_THREADS", "<sin definir>")} '
                   f'OPENBLAS_NUM_THREADS={env.get("OPENBLAS_NUM_THREADS", "<sin definir>")}\n#\n')
        flog.flush()
        r = subprocess.run(comando, cwd=trabajo, env=env, stdout=flog, stderr=subprocess.STDOUT)
    dt = time.time() - t0
    rss_gb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1e6   # KB -> GB (máx. de los hijos)
    archivos = sorted(os.path.relpath(os.path.join(d, f), trabajo) for d, _, fs in os.walk(trabajo) for f in fs)
    with open(ruta_log, 'a', encoding='utf-8') as flog:
        flog.write(f'\n# ===== RESUMEN =====\n# codigo_salida: {r.returncode}\n# tiempo_s: {dt:.1f}\n'
                   f'# memoria_max_GB: {rss_gb:.2f}\n# archivos_escritos: {len(archivos)}\n')
        for a in archivos:
            flog.write(f'#   {a}\n')
    ruta_res = os.path.join(dlog, 'resumen.csv')
    nuevo = not os.path.exists(ruta_res)
    with open(ruta_res, 'a', newline='', encoding='utf-8') as fres:
        w = csv.writer(fres)
        if nuevo:
            w.writerow(['script', 'etiqueta', 'inicio_utc', 'codigo_salida', 'tiempo [s]', 'memoria_max [GB]', 'n_archivos', 'variables'])
        w.writerow([rel, etiqueta, inicio, r.returncode, f'{dt:.1f}', f'{rss_gb:.2f}', len(archivos),
                    ' '.join(f'{k}={v}' for k, v in extra.items()) + (f' MPI_N={mpi_n}' if mpi_n else '') + (' -- ' + ' '.join(args_script) if args_script else '')])
    print(f'{rel}: código {r.returncode}, {dt:.1f} s, {rss_gb:.2f} GB, {len(archivos)} archivos -> {ruta_log}')
    return r.returncode


if __name__ == '__main__':
    sys.exit(main())
