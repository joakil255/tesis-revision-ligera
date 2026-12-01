"""Sensibilidades de tarea_3/tarea3_rapido.py: ¿qué columnas son confiables? (las 6 ramas de sens_rhs, 26 frecuencias)

Como e1_pico_c0.py (ejecuta sin modificar el texto de tarea3_rapido.py hasta "nF = len(freq)"), en las 26 frecuencias `idx`
en que tarea3_diagnostico.py calcula sus sensibilidades por diferencias finitas (cada 4 y la última), para cada parámetro:
  dR script    calc_R_1(p1 + d1, p2 + d2) - R0, con (d1, d2) la sensibilidad linealizada de p a +1 sigma (lo que hace el script)
  dR lineal    (dR/dH) dH, dH = (d2 p1 - p2 d1) / p1^2   (misma sensibilidad de p, R linealizado)
  dR completo  R(theta + sigma) - R0 volviendo a resolver (la definición de tarea3_diagnostico: Y(theta + sigma) - Y(theta))
y para A:  dA script = (1 - |R0 + dR_script|^2) - A0 (lo que hace el script),  dA lineal = -2 Re(conj(R0) dR_lineal),
dA completo = A(theta + sigma) - A0.  También compara dR_abs y dA "completos" con las columnas dR_abs_por_* / dA_por_* de la
referencia de tarea3_diagnostico (mismo modelo, mismas frecuencias, otro código).
Uso: python e2_todas_las_ramas.py
"""
import hashlib
import os
import sys
import time

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(RAIZ, 'tarea_3', 'tarea3_rapido.py')
REF_DIAG = os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3', 'tarea3_diagnostico', 'resultados_tarea3.csv')
MARCA = '\nnF = len(freq)\n'
TRABAJO = os.path.join(RAIZ, 'regresion', 'trabajo', 'diagnostico_c0', 'e2')

t0 = time.time()
with open(SCRIPT, encoding='utf-8') as fh:
    fuente = fh.read()
os.makedirs(TRABAJO, exist_ok=True)
os.chdir(TRABAJO)
ns = {'__name__': 'rapido_prefijo', '__file__': SCRIPT}
exec(compile(fuente[:fuente.index(MARCA)], SCRIPT, 'exec'), ns)
print(f'# tarea3_rapido.py md5 {hashlib.md5(fuente.encode()).hexdigest()}; carga {time.time() - t0:.0f} s')

nominal, incert, freq = ns['nominal'], ns['incert'], ns['freq']
wh, dwh = ns['wh'], ns['dwh']
sep, x1, c0 = ns['sep_mic'], ns['x_1'], ns['c0']
idx = np.unique(np.r_[np.arange(0, len(freq), 4), len(freq) - 1])
diag = pd.read_csv(REF_DIAG)


def resolver(par, f):
    w = 2 * np.pi * f
    b = ns['ensamblar_sistema'](par, w)
    ksp = ns['nuevo_ksp']()
    ns['resolver'](ksp, b, wh.x.petsc_vec)
    p1, p2 = ns['leer_mics'](wh)
    return w, b, ksp, p1, p2


def dR_dH(H, f):
    k = 2 * np.pi * f / c0
    e, ei = np.exp(1j * k * sep), np.exp(-1j * k * sep)
    return (e - ei) / (e - H) ** 2 * np.exp(2j * k * x1)


res = {k: {m: [] for m in ('dR_s', 'dR_l', 'dR_c', 'dA_s', 'dA_l', 'dA_c', 'dRabs_c', 'dp_rel')} for k in incert}
for i in idx:
    f = freq[i]
    w, b, ksp, p1, p2 = resolver(nominal, f)
    R0 = ns['calc_R_1'](p1, p2, f)
    A0 = 1 - abs(R0) ** 2
    wh.x.scatter_forward()
    y = tuple(ns['vec_forma'](fm) for fm in (ns['f_ymu'], ns['f_ylam'], ns['f_yMs'], ns['f_yMf'], ns['f_yC2']))
    lin = {}
    for key, rel in incert.items():
        r = ns['sens_rhs'](key, rel, w, b, y)
        ns['resolver'](ksp, r, dwh.x.petsc_vec)
        lin[key] = ns['leer_mics'](dwh)
        r.destroy()
    for v in y:
        v.destroy()
    b.destroy()
    for key, rel in incert.items():
        d1, d2 = lin[key]
        dRs = ns['calc_R_1'](p1 + d1, p2 + d2, f) - R0
        dRl = dR_dH(p2 / p1, f) * (d2 * p1 - p2 * d1) / p1 ** 2
        par = dict(nominal); par[key] = nominal[key] * (1 + rel)
        _, b2, _, q1, q2 = resolver(par, f)
        b2.destroy()
        Rc = ns['calc_R_1'](q1, q2, f)
        g = res[key]
        g['dR_s'].append(dRs); g['dR_l'].append(dRl); g['dR_c'].append(Rc - R0)
        g['dA_s'].append((1 - abs(R0 + dRs) ** 2) - A0); g['dA_l'].append(-2 * (np.conj(R0) * dRl).real)
        g['dA_c'].append((1 - abs(Rc) ** 2) - A0); g['dRabs_c'].append(abs(Rc) - abs(R0))
        g['dp_rel'].append(max(abs(d1) / abs(p1), abs(d2) / abs(p2)))

print(f'\n{len(idx)} frecuencias ({freq[idx[0]]:.0f}–{freq[idx[-1]]:.0f} Hz). Errores relativos al máximo de la columna "completo" del parámetro.')
print('param  sigma  máx|dp|/|p| | máx|dR_c|   err dR script  err dR lineal | máx|dA_c|   err dA script  err dA lineal | '
      'completo vs diagnostico: dR_abs, dA')
for key, rel in incert.items():
    g = {m: np.asarray(v) for m, v in res[key].items()}
    nR, nA = np.abs(g['dR_c']).max(), np.abs(g['dA_c']).max()
    eRs, eRl = np.abs(g['dR_s'] - g['dR_c']).max() / nR, np.abs(g['dR_l'] - g['dR_c']).max() / nR
    eAs, eAl = np.abs(g['dA_s'] - g['dA_c']).max() / nA, np.abs(g['dA_l'] - g['dA_c']).max() / nA
    dd = diag[f'dR_abs_por_{key}(+1sigma) [-]'].to_numpy()[idx]
    da = diag[f'dA_por_{key}(+1sigma) [-]'].to_numpy()[idx]
    vR = np.abs(g['dRabs_c'] - dd).max() / np.abs(dd).max()
    vA = np.abs(g['dA_c'] - da).max() / np.abs(da).max()
    print(f'{key:6s} {rel:5.3f}  {g["dp_rel"].max():10.3e} | {nR:9.3e}   {eRs:12.3e}  {eRl:12.3e} | {nA:9.3e}   {eAs:12.3e}  {eAl:12.3e} | '
          f'{vR:.2e}, {vA:.2e}')
print(f'# tiempo total {time.time() - t0:.0f} s')
