"""Verificación de la linealización de R y A en las sensibilidades de tarea3_rapido.py y tarea3_materiales.py (P13).

Solo lee CSV y logs. Usa la corrida más reciente de regresion/trabajo/tarea_3/<script>/comparar_*/ (código linealizado), las
referencias de regresion/referencias/tarea_3/ (sensibilidad con R y A evaluados de forma no lineal sobre p + dp) y las copias
EPDM de regresion/trabajo/diagnostico_p9/materiales_epdm/{antes,despues}/ (antes = commit sin linealizar).
  1. R y A de los barridos: deben quedar idénticos.
  2. Cuánto cambia cada columna dA_por_* / dR_abs_por_* (relativo al máximo de la columna) y la incertidumbre total.
  3. tarea3_rapido vs las diferencias finitas de tarea3_diagnostico (mismo modelo) en sus 26 frecuencias, antes y después.
  4. Líneas de validación impresas por los scripts (lineal vs re-resolución con paso 1e-4).
"""
import glob
import os
import re

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRAB = os.path.join(RAIZ, 'regresion', 'trabajo')
REF = os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3')


def ultima(script, csv):
    ds = sorted(d for d in glob.glob(os.path.join(TRAB, 'tarea_3', script, 'comparar_*')) if os.path.exists(os.path.join(d, csv)))
    return ds[-1]


def R(x):
    return x['R_Re [-]'].to_numpy() + 1j * x['R_Im [-]'].to_numpy()


def comparar(nombre, viejo, nuevo):
    assert np.array_equal(viejo['f [Hz]'], nuevo['f [Hz]'])
    print(f'\n== {nombre}')
    print(f'   R y A: máx |dR| = {np.abs(R(nuevo) - R(viejo)).max():.3e}, máx |dA| = {np.abs(nuevo["A [-]"] - viejo["A [-]"]).max():.3e}')
    keys = [m.group(1) for c in viejo.columns if (m := re.fullmatch(r'dA_por_(.+)\(\+1sigma\) \[-\]', c))]
    for k in keys:
        for pre in ('dA_por_', 'dR_abs_por_'):
            c = f'{pre}{k}(+1sigma) [-]'
            a, b = viejo[c].to_numpy(), nuevo[c].to_numpy()
            j = int(np.abs(b - a).argmax())
            print(f'   {c:30s} máx |antes| {np.abs(a).max():.3e} -> máx |después| {np.abs(b).max():.3e};  '
                  f'máx |cambio| / máx |después| = {np.abs(b - a).max() / np.abs(b).max():.2e} (f = {viejo["f [Hz]"][j]:.1f} Hz)')
    for c in ('A_err_std [-]', 'R_abs_err_std [-]'):
        j = int(np.abs(viejo[c]).argmax())
        print(f'   {c:30s} máx antes {viejo[c].max():.3e} (f = {viejo["f [Hz]"][j]:.1f} Hz) -> máx después {nuevo[c].max():.3e}')
    return keys


d_rap = ultima('tarea3_rapido', 'resultados_tarea3.csv')
d_mat = ultima('tarea3_materiales', 'resultados_tarea3_esferas_vidrio_0.5mm.csv')
rap_v = pd.read_csv(os.path.join(REF, 'tarea3_rapido', 'resultados_tarea3.csv'))
rap_n = pd.read_csv(os.path.join(d_rap, 'resultados_tarea3.csv'))
print(f'tarea3_rapido nuevo: {os.path.relpath(d_rap, RAIZ)}; tarea3_materiales nuevo: {os.path.relpath(d_mat, RAIZ)}')
keys = comparar('tarea3_rapido (referencia vs linealizado)', rap_v, rap_n)
i86 = 86
print(f'   fila {i86} ({rap_n["f [Hz]"][i86]:.1f} Hz): dA_por_c0 {rap_v["dA_por_c0(+1sigma) [-]"][i86]:+.3e} -> '
      f'{rap_n["dA_por_c0(+1sigma) [-]"][i86]:+.3e};  A_err_std {rap_v["A_err_std [-]"][i86]:.3e} -> {rap_n["A_err_std [-]"][i86]:.3e};  '
      f'banda A [{rap_v["A_inf [-]"][i86]:.3e}, {rap_v["A_sup [-]"][i86]:.3e}] -> [{rap_n["A_inf [-]"][i86]:.3e}, {rap_n["A_sup [-]"][i86]:.3e}]')

comparar('tarea3_materiales, esferas_vidrio_0.5mm (referencia vs linealizado)',
         pd.read_csv(os.path.join(REF, 'tarea3_materiales', 'resultados_tarea3_esferas_vidrio_0.5mm.csv')),
         pd.read_csv(os.path.join(d_mat, 'resultados_tarea3_esferas_vidrio_0.5mm.csv')))
E = os.path.join(TRAB, 'diagnostico_p9', 'materiales_epdm')
comparar('tarea3_materiales, EPDM (copias en regresion/trabajo/: sin linealizar vs linealizado)',
         pd.read_csv(os.path.join(E, 'antes', 'resultados_tarea3_EPDM.csv')), pd.read_csv(os.path.join(E, 'despues', 'resultados_tarea3_EPDM.csv')))

print('\n== tarea3_rapido frente a las diferencias finitas de tarea3_diagnostico (26 frecuencias; error / máx |diagnostico|)')
dia = pd.read_csv(os.path.join(REF, 'tarea3_diagnostico', 'resultados_tarea3.csv'))
idx = np.unique(np.r_[np.arange(0, len(dia), 4), len(dia) - 1])
for k in keys:
    for pre in ('dA_por_', 'dR_abs_por_'):
        c = f'{pre}{k}(+1sigma) [-]'
        t = dia[c].to_numpy()[idx]
        ev = np.abs(rap_v[c].to_numpy()[idx] - t).max() / np.abs(t).max()
        en = np.abs(rap_n[c].to_numpy()[idx] - t).max() / np.abs(t).max()
        print(f'   {c:30s} antes {ev:.2e}   después {en:.2e}')

print('\n== Líneas de validación (lineal vs re-resolución, paso 1e-4), corridas nuevas')
for d in (d_rap, d_mat):
    et, sc = os.path.basename(d), os.path.basename(os.path.dirname(d))
    with open(os.path.join(RAIZ, 'regresion', 'logs', et, f'tarea_3__{sc}.log'), encoding='utf-8') as fh:
        for linea in fh:
            if 'Validación sensibilidad' in linea:
                print(f'   {sc}: {linea.strip()}')
for v in ('despues',):
    with open(os.path.join(RAIZ, 'regresion', 'logs', 'linealizacion_RA', f'materiales_epdm_{v}.log'), encoding='utf-8') as fh:
        for linea in fh:
            if 'Validación sensibilidad' in linea:
                print(f'   materiales EPDM: {linea.strip()}')
