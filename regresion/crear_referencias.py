#!/usr/bin/env python3
"""Etapa 4: congela una referencia por script cubierto en regresion/referencias/<tarea>/<script>/.

Copia de la corrida indicada los CSV de resultados y parámetros y el log, y escribe meta.json con: commit, md5 del script,
hash del entorno, variables de entorno, comando, tiempo, memoria, rejilla de frecuencias, piso de ruido y tolerancia.
Uso:  python regresion/crear_referencias.py [script ...]     (sin argumentos: todos los de CUBIERTOS; con argumentos: solo esos)
Ojo: cada referencia se borra antes de copiar; la corrida de origen (regresion/trabajo/...) tiene que existir en esta sesión.
Antes de copiar comprueba que el script no cambió desde el commit registrado (git diff vacío) y que la corrida terminó con código 0.
Los casos derivados (regresion/casos_derivados.py, p. ej. tarea_3/tarea3_materiales_EPDM.py) se tratan igual, con el script base
para git y md5, y el md5 de la copia que se corrió en meta.json ('caso_derivado').
"""
import csv
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'regresion'))
import casos_derivados  # noqa: E402

# script -> (corrida de origen, variables de entorno usadas)
CUBIERTOS = {
    'tarea_1/tarea_1.py': ('etapa3', {}),
    'tarea_2/tarea_2.py': ('etapa3', {}),
    'tarea_3/Tarea_3.py': ('etapa3', {}),
    # tarea3_diagnostico y tarea3_rapido: regeneradas el 2026-11-11 tras corregir lame() (lambda y mu intercambiados,
    # P9/P11, regresion/diagnostico_p9/INFORME.md sección 8, commit ed51c02); antes 'etapa3'.
    # tarea3_err.py se retiró (eta_s = 2000 era un valor de prueba; con 0.12 es tarea3_diagnostico sin el diagnóstico):
    # regresion/diagnostico_eta_s/INFORME.md
    'tarea_3/tarea3_diagnostico.py': ('comparar_20261111T152419Z', {}),
    'tarea_3/tarea3_vidrio.py': ('etapa3', {}),
    # tarea3_rapido y tarea3_materiales: regeneradas otra vez el 2026-11-11 tras linealizar R y A en sus sensibilidades
    # (P13, regresion/diagnostico_c0/INFORME.md sección 6, commit 385bbbc); antes 'comparar_20261111T151825Z' y 'etapa3'
    'tarea_3/tarea3_rapido.py': ('comparar_20261111T175658Z', {}),
    'tarea_3/tarea3_materiales.py': ('comparar_20261111T175803Z', {}),
    # caso derivado (regresion/casos_derivados.py): tarea3_materiales.py con MATERIAL = 'EPDM', camino elástico (lame,
    # fijar_parametros, sens_rhs). Congelada el 2026-11-11 con la aprobación del usuario (rama cobertura-camino-elastico);
    # R y A idénticos a las corridas cobertura_epdm_A/B/C (piso de ruido) y paso4_epdm
    'tarea_3/tarea3_materiales_EPDM.py': ('referencia_epdm', {}),
    'tarea_4/Tarea_4.py': ('etapa3', {}),
    'tarea_4/tarea3_biot.py': ('etapa3', {}),
    # Tarea_5: regenerada en la Etapa 3c de tarea_5/HOJA_DE_RUTA_REFACTOR.md (columnas con unidad y Zs, zs, Zc, kc); antes 'etapa2_A'
    'tarea_5/Tarea_5.py': ('refactor_t5/etapa3/3c/pr14', {'NOVAL': '1', 'FREQ_RANGO': '200,320,13', 'PERMEO_CACHE': 'NUEVO'}),
    # casos con variables de entorno (regresion/casos_derivados.py, rama config-entorno): corren el script original
    'tarea_1/tarea_1_config.py': ('config_A', casos_derivados.variables('tarea_1/tarea_1_config.py')),
    'tarea_2/tarea_2_config.py': ('config_A', casos_derivados.variables('tarea_2/tarea_2_config.py')),
    'tarea_3/Tarea_3_config.py': ('config_A', casos_derivados.variables('tarea_3/Tarea_3_config.py')),
    'tarea_3/tarea3_rapido_config.py': ('config_A', casos_derivados.variables('tarea_3/tarea3_rapido_config.py')),
}


def sh(*a):
    return subprocess.run(a, cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()


def md5(ruta):
    with open(ruta, 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def main():
    commit = sh('git', 'rev-parse', 'HEAD')
    with open(os.path.join(RAIZ, 'regresion', 'entorno.txt'), encoding='utf-8') as fh:
        hash_entorno = re.search(r'hash_entorno.*: ([0-9a-f]{64})', fh.read()).group(1)
    piso = {r['script']: r for r in csv.DictReader(open(os.path.join(RAIZ, 'regresion', 'piso_ruido.csv'), encoding='utf-8'))}
    solo = sys.argv[1:]
    desconocidos = [s for s in solo if s not in CUBIERTOS]
    if desconocidos:
        raise SystemExit(f'no están en CUBIERTOS: {desconocidos}')
    for script, (corrida, variables) in CUBIERTOS.items():
        if solo and script not in solo:
            continue
        if corrida is None:
            if solo:
                raise SystemExit(f'{script}: sin corrida de origen en CUBIERTOS (referencia pendiente de aprobación)')
            print(f'{script}: sin corrida de origen en CUBIERTOS, se salta')
            continue
        base = casos_derivados.script_base(script)
        for s in sorted({base, 'regresion/casos_derivados.py'} if casos_derivados.es_caso(script) else {base}):
            if sh('git', 'status', '--porcelain', '--', s):
                raise SystemExit(f'{script}: {s} tiene cambios sin commit; la referencia no correspondería al commit {commit[:8]}')
        t, n = os.path.dirname(script), os.path.splitext(os.path.basename(script))[0]
        dtrab = os.path.join(RAIZ, 'regresion', 'trabajo', t, n, corrida)
        log = os.path.join(RAIZ, 'regresion', 'logs', corrida, f'{t}__{n}.log')
        texto_log = open(log, encoding='utf-8').read()
        if '# codigo_salida: 0' not in texto_log:
            raise SystemExit(f'{script}: la corrida {corrida} no terminó con código 0')
        # el script de la corrida es el del commit: para tarea_5 (sin cambios desde main) y para los parcheados (sin cambios desde la Etapa 3)
        ult_cambio = sh('git', 'log', '-1', '--format=%H', '--', base)
        dref = os.path.join(RAIZ, 'regresion', 'referencias', t, n)
        if os.path.exists(dref):
            shutil.rmtree(dref)
        os.makedirs(dref)
        resultados = sorted(os.path.basename(p) for p in glob.glob(os.path.join(dtrab, 'resultados*.csv')))
        parametros = sorted(os.path.basename(p) for p in glob.glob(os.path.join(dtrab, 'parametros*.csv')))
        for f in resultados + parametros:
            shutil.copy2(os.path.join(dtrab, f), dref)
        shutil.copy2(log, os.path.join(dref, 'corrida.log'))
        df = pd.read_csv(os.path.join(dref, resultados[0]))
        fcol = 'f [Hz]' if 'f [Hz]' in df.columns else 'f_Hz'
        f = df[fcol].to_numpy()
        p = piso[script]
        meta = {
            'script': script, 'commit': commit, 'commit_ultimo_cambio_del_script': ult_cambio, 'md5_script': md5(os.path.join(RAIZ, base)),
            'hash_entorno': hash_entorno, 'entorno': 'environment.yml (regresion/entorno.txt, regresion/entorno_explicito.txt)',
            'corrida_origen': corrida, 'variables': variables,
            'comando': f'python3 regresion/correr.py {script} <etiqueta> ' + ' '.join(f'{k}={v}' for k, v in variables.items()),
            'variables_fijas_de_correr_py': {'MPLBACKEND': 'Agg', 'NO_SHOW': '1', 'PYTHONDONTWRITEBYTECODE': '1'},
            'tiempo_s': float(re.search(r'# tiempo_s: ([0-9.]+)', texto_log).group(1)),
            'memoria_max_GB': float(re.search(r'# memoria_max_GB: ([0-9.]+)', texto_log).group(1)),
            'resultados': resultados, 'parametros': parametros, 'columnas': list(df.columns),
            'frecuencias': {'n': int(len(f)), 'f_min_Hz': float(f[0]), 'f_max_Hz': float(f[-1])},
            'piso_ruido': {k: v for k, v in p.items() if k not in ('script', 'tolerancia [-]') and v != ''},
            'tolerancia': float(p['tolerancia [-]']),
            'regla_tolerancia': 'max(1e-10, 10 x piso de ruido medido en |R|, A (o |p_fondo|)); se aplica a |R| (rel), fase de R [rad] y A (rel)',
        }
        if casos_derivados.es_caso(script):
            c = casos_derivados.CASOS[script]
            meta['caso_derivado'] = {'script_base': base, 'sustituciones': [list(x) for x in c['sustituciones']],
                                     'md5_copia': casos_derivados.md5_texto(script),
                                     'nota': 'md5_script es el del script base; la copia se genera con regresion/casos_derivados.py'}
            if not casos_derivados.es_copia(script):
                meta['caso_derivado'] = {'script_base': base, 'sustituciones': [], 'variables': casos_derivados.variables(script),
                                         'nota': 'caso solo con variables de entorno: se corre el script original (md5_script)'}
            elif f'md5 {meta["caso_derivado"]["md5_copia"]}' not in texto_log:
                raise SystemExit(f'{script}: la copia que corrió {corrida} no es la que generaría hoy casos_derivados.py')
        with open(os.path.join(dref, 'meta.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, indent=2, ensure_ascii=False)
        print(f'{script}: {len(resultados)} CSV de resultados, {len(parametros)} de parámetros, {len(f)} frecuencias, '
              f'tolerancia {meta["tolerancia"]:.0e}, corrida {corrida} ({meta["tiempo_s"]:.0f} s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
