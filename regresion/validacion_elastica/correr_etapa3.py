#!/usr/bin/env python3
"""Etapa 3: lanza, una tras otra, todas las corridas de la validación elástica. Reanudable.

Cada caso va en <salida>/<caso>/: generar_copia.py escribe copia.py y meta.json, la copia corre allí (NOVAL=1, NO_SHOW=1,
MPLBACKEND=Agg) y, si termina con código 0, se escribe HECHO (json con tiempo y código). Un caso con HECHO se salta; uno sin
HECHO (interrumpido) se repite vaciando SOLO su propia carpeta. Nada se escribe en el repo.

Casos (DERIVACION.md; decisiones de las consultas 0.3, 1.2 y de la Etapa 3):
  losa_<mat>, losa_<mat>_inter        100 frecuencias (100-1000 Hz), malla 1.0: A y B, correcto y con lambda<->mu
  losa_rigido                         control R = 1
  col_<mat>, col_<mat>_inter          3 columnas de producción, 100 frecuencias: B en 3D, correcto y con lambda<->mu
  conv_<mat>_m<fac>, conv_rigido_m<fac>   20 frecuencias, factores de malla 1.5, 1.0 y 0.7: convergencia de A
  conv_EPDM_inter_m<fac>              ídem con lambda<->mu: el error no debe tender a 0 (estancamiento)
  conv_<mat|rigido|EPDM_inter>_m0.5   malla 0.5 (régimen asintótico, criterio (i-b))
Uso:  nohup setsid $PYTHON_FX regresion/validacion_elastica/correr_etapa3.py <salida> > <salida>/lanzador.log 2>&1 &
      $PYTHON_FX regresion/validacion_elastica/correr_etapa3.py <salida> --listar
"""
import json
import os
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from generar_copia import generar

MATS = ('EPDM', 'silicona', 'corcho')
F100 = '100,1000,100'
F20 = '100,1000,20'


def casos():
    c = []
    for m in MATS:
        c += [(f'losa_{m}', dict(geometria='losa', nombre_material=m), dict(FREQ_RANGO=F100)),
              (f'losa_{m}_inter', dict(geometria='losa', nombre_material=m, intercambiar=True), dict(FREQ_RANGO=F100))]
    c.append(('losa_rigido', dict(geometria='losa', rigido=True), dict(FREQ_RANGO=F100)))
    for m in MATS:
        c += [(f'col_{m}', dict(geometria='columnas', nombre_material=m), dict(FREQ_RANGO=F100)),
              (f'col_{m}_inter', dict(geometria='columnas', nombre_material=m, intercambiar=True), dict(FREQ_RANGO=F100))]
    for fac in ('1.5', '1.0', '0.7'):
        for m in MATS:
            c.append((f'conv_{m}_m{fac}', dict(geometria='losa', nombre_material=m), dict(FREQ_RANGO=F20, MALLA_FACTOR=fac)))
        c.append((f'conv_rigido_m{fac}', dict(geometria='losa', rigido=True), dict(FREQ_RANGO=F20, MALLA_FACTOR=fac)))
    for fac in ('1.5', '1.0', '0.7'):   # agregado en la Etapa 3: el error con lambda<->mu debe ESTANCARSE al refinar
        c.append((f'conv_EPDM_inter_m{fac}', dict(geometria='losa', nombre_material='EPDM', intercambiar=True),
                  dict(FREQ_RANGO=F20, MALLA_FACTOR=fac)))
    # agregado en la Etapa 3 (opción 2 aprobada el 2026-11-13): malla 0.5 para comprobar el régimen asintótico
    for m in MATS + ('rigido', 'EPDM_inter'):
        opc = dict(geometria='losa', rigido=True) if m == 'rigido' else \
            dict(geometria='losa', nombre_material='EPDM', intercambiar=True) if m == 'EPDM_inter' else dict(geometria='losa', nombre_material=m)
        c.append((f'conv_{m}_m0.5', opc, dict(FREQ_RANGO=F20, MALLA_FACTOR='0.5')))
    return c


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def main():
    salida = os.path.abspath(sys.argv[1]); os.makedirs(salida, exist_ok=True)
    lista = casos()
    if '--listar' in sys.argv:
        for n, g, v in lista: print(n, g, v)
        return 0
    t_total = time.time(); fallos = []
    for i, (nombre, opc_gen, variables) in enumerate(lista, 1):
        d = os.path.join(salida, nombre)
        if os.path.exists(os.path.join(d, 'HECHO')):
            log(f'[{i}/{len(lista)}] {nombre}: ya hecho, se salta'); continue
        if os.path.isdir(d): shutil.rmtree(d)          # interrumpido: se repite desde cero (solo esta carpeta)
        generar(d, **opc_gen)
        env = dict(os.environ, NOVAL='1', NO_SHOW='1', MPLBACKEND='Agg', **variables)
        log(f'[{i}/{len(lista)}] {nombre}: corre {variables}')
        t0 = time.time()
        with open(os.path.join(d, 'corrida.log'), 'w') as fh:
            r = subprocess.run([sys.executable, 'copia.py'], cwd=d, env=env, stdout=fh, stderr=subprocess.STDOUT)
        dt = time.time() - t0
        if r.returncode == 0:
            json.dump(dict(codigo=0, tiempo_s=round(dt, 1), variables=variables), open(os.path.join(d, 'HECHO'), 'w'))
            log(f'[{i}/{len(lista)}] {nombre}: OK en {dt:.0f} s')
        else:
            fallos.append(nombre); log(f'[{i}/{len(lista)}] {nombre}: FALLÓ (código {r.returncode}) en {dt:.0f} s; ver {d}/corrida.log')
    log(f'FIN: {len(lista) - len(fallos)}/{len(lista)} casos OK, {time.time() - t_total:.0f} s en esta sesión; fallos: {fallos or "ninguno"}')
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
