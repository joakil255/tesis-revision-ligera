"""Verificación de la corrección de lame (P9/P11) con las corridas nuevas de regresion/comparar.py --correr (solo lee CSV y logs).

Usa, de cada script, la corrida más reciente en regresion/trabajo/tarea_3/<script>/comparar_*/ (o las carpetas dadas con
--rapido / --diagnostico / --err) y las referencias de regresion/referencias/tarea_3/ (hechas antes de la corrección).
  1. tarea3_rapido corregido vs tarea3_diagnostico (referencia, cuyo barrido principal siempre usó lambda y mu bien): misma
     geometría, malla, rejilla y parámetros, otro código (sistema reducido, formas K/M separadas). Deben coincidir.
  2. tarea3_diagnostico y tarea3_err corregidos: la "verificación" impresa y la columna dif_linea_base_sens_vs_principal_R
     deben quedar en el redondeo; R y A, iguales a la referencia; se informa cuánto cambiaron las columnas de sensibilidad.
  3. Informativo: sensibilidad linealizada de tarea3_rapido (dA por +1 sigma) frente a la de diferencias finitas de
     tarea3_diagnostico, ambas corregidas (métodos distintos: solo deben parecerse a primer orden).
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRAB = os.path.join(RAIZ, 'regresion', 'trabajo', 'tarea_3')
REF = os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3')
CSV = 'resultados_tarea3.csv'


def ultima(script):
    for i, a in enumerate(sys.argv):
        if a == f'--{script.replace("tarea3_", "")}':
            return sys.argv[i + 1]
    ds = sorted(d for d in glob.glob(os.path.join(TRAB, script, 'comparar_*')) if os.path.exists(os.path.join(d, CSV)))
    return ds[-1]


def R(x):
    return x['R_Re [-]'].to_numpy() + 1j * x['R_Im [-]'].to_numpy()


def log_de(d):
    """Log de corrida.py correspondiente a una carpeta de trabajo regresion/trabajo/tarea_3/<script>/<etiqueta>/."""
    et, sc = os.path.basename(d), os.path.basename(os.path.dirname(d))
    return os.path.join(RAIZ, 'regresion', 'logs', et, f'tarea_3__{sc}.log')


d_rap, d_dia, d_err = ultima('tarea3_rapido'), ultima('tarea3_diagnostico'), ultima('tarea3_err')
rap = pd.read_csv(os.path.join(d_rap, CSV))
dia_ref = pd.read_csv(os.path.join(REF, 'tarea3_diagnostico', CSV))
rap_ref = pd.read_csv(os.path.join(REF, 'tarea3_rapido', CSV))
f = rap['f [Hz]'].to_numpy()
assert np.array_equal(f, dia_ref['f [Hz]'].to_numpy())

print(f'1. tarea3_rapido corregido ({os.path.relpath(d_rap, RAIZ)}) vs tarea3_diagnostico (referencia), {len(f)} frecuencias')
dR = np.abs(R(rap) - R(dia_ref)); dA = np.abs(rap['A [-]'] - dia_ref['A [-]']).to_numpy()
print(f'   máx |R_rapido - R_diagnostico| = {dR.max():.3e} (f = {f[dR.argmax()]:g} Hz);  máx |A_rapido - A_diagnostico| = {dA.max():.3e}')
print(f'   antes de la corrección (referencia de tarea3_rapido): máx |dR| = {np.abs(R(rap_ref) - R(dia_ref)).max():.3e}, '
      f'máx |dA| = {np.abs(rap_ref["A [-]"] - dia_ref["A [-]"]).max():.3e}')
print(f'   cambio de tarea3_rapido por la corrección: máx |dR| = {np.abs(R(rap) - R(rap_ref)).max():.3e}, '
      f'máx |dA| = {np.abs(rap["A [-]"] - rap_ref["A [-]"]).max():.3e}')

print('\n2. tarea3_diagnostico y tarea3_err corregidos vs sus referencias')
for sc, d in (('tarea3_diagnostico', d_dia), ('tarea3_err', d_err)):
    n, r = pd.read_csv(os.path.join(d, CSV)), pd.read_csv(os.path.join(REF, sc, CSV))
    print(f'   {sc} ({os.path.relpath(d, RAIZ)})')
    with open(log_de(d), encoding='utf-8') as fh:
        for linea in fh:
            if re.search(r'Verificación del barrido|Diferencia línea base|ADVERTENCIA', linea):
                print('      log: ' + linea.strip())
    c = 'dif_linea_base_sens_vs_principal_R [-]'
    print(f'      {c}: máx {n[c].max():.3e} (referencia: {r[c].max():.3e})')
    print(f'      R: máx |dR| vs referencia = {np.abs(R(n) - R(r)).max():.3e};  A: máx |dA| = {np.abs(n["A [-]"] - r["A [-]"]).max():.3e}')
    cols = [k for k in r.columns if re.search(r'err_std|_inf|_sup|_por_', k)]
    peor = max(((np.abs(n[k] - r[k]) / np.maximum(np.abs(r[k]), 1e-30)).max(), k) for k in cols)
    print(f'      columnas de sensibilidad/incertidumbre ({len(cols)}): máx cambio relativo = {peor[0]:.3e} en "{peor[1]}"')
    for k in ('A_err_std [-]', 'R_abs_err_std [-]'):
        print(f'      {k}: máx antes {r[k].max():.3e} -> después {n[k].max():.3e}')

print('\n3. [informativo] dA por +1 sigma: tarea3_rapido (linealizada) vs tarea3_diagnostico (diferencias finitas), ambos corregidos')
dia = pd.read_csv(os.path.join(d_dia, CSV))
for k in ('E_s', 'nu_s', 'rho_s', 'eta_s', 'rho0', 'c0'):
    c = f'dA_por_{k}(+1sigma) [-]'
    if c in rap.columns and c in dia.columns:
        a, b = rap[c].to_numpy(), dia[c].to_numpy()
        print(f'   {k:6s} máx |dA| rapido {np.abs(a).max():.3e}, diagnostico {np.abs(b).max():.3e}; '
              f'máx |diferencia| / máx |diagnostico| = {np.abs(a - b).max() / np.abs(b).max():.2e}')
