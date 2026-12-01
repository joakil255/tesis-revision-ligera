"""P9/P11, sección 5 del INFORME: ¿tarea3_rapido.py calcula su barrido principal con lambda y mu intercambiados?

Solo lee CSV de referencia (no corre nada). tarea3_rapido.py y tarea3_diagnostico.py tienen la misma geometría, malla, rejilla de
frecuencias y parámetros (eta_s = 0.12). La columna 'dif_linea_base_sens_vs_principal_R [-]' de tarea3_diagnostico es, en las
26 frecuencias idx de la sensibilidad, |R(barrido_sens) - R(principal)|, con barrido_sens = sólido con lambda y mu intercambiados.
Si tarea3_rapido usa el sólido intercambiado, |R_rapido - R_diagnostico| debe ser igual a esa columna.
Además calcula el sólido isótropo equivalente (E', nu') a los parámetros de Lamé intercambiados.
"""
import os

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REF = os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3')
d = pd.read_csv(os.path.join(REF, 'tarea3_diagnostico', 'resultados_tarea3.csv'))
q = pd.read_csv(os.path.join(REF, 'tarea3_rapido', 'resultados_tarea3.csv'))
assert np.array_equal(d['f [Hz]'], q['f [Hz]']), 'rejillas distintas'


def R(x):
    return x['R_Re [-]'].to_numpy() + 1j * x['R_Im [-]'].to_numpy()


idx = np.unique(np.r_[np.arange(0, len(d), 4), len(d) - 1])      # PASO_FREQ_SENS = 4, como en los scripts
dif = np.abs(R(q) - R(d))[idx]
col = d['dif_linea_base_sens_vs_principal_R [-]'].to_numpy()[idx]
print(f'frecuencias comparadas: {len(idx)} ({d["f [Hz]"][idx[0]]:.0f}–{d["f [Hz]"][idx[-1]]:.0f} Hz)')
print(f'máx |R_rapido - R_diagnostico|                      = {dif.max():.6e}')
print(f'máx columna dif_linea_base (diagnostico)            = {col.max():.6e}')
print(f'máx | |R_rapido - R_diag| - columna |               = {np.abs(dif - col).max():.2e}   (CSV con 11 cifras)')
print(f'máx |A_rapido - A_diagnostico| (100 frecuencias)    = {np.abs(q["A [-]"] - d["A [-]"]).max():.3e}')
print(f'A_diagnostico: mín {d["A [-]"].min():.3e}, máx {d["A [-]"].max():.3e};  A_rapido: mín {q["A [-]"].min():.3e}, máx {q["A [-]"].max():.3e}')

E, nu = 5.0e6, 0.45                       # nominales de tarea3_diagnostico.py / tarea3_rapido.py (parte real; 1 + j eta es común)
lam, mu = E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu))
lam2, mu2 = mu, lam                       # lo que ensambla la forma intercambiada
E2, nu2 = mu2 * (3 * lam2 + 2 * mu2) / (lam2 + mu2), lam2 / (2 * (lam2 + mu2))
print(f'lambda = {lam:.4e} Pa, mu = {mu:.4e} Pa (lambda/mu = {lam / mu:.2f})')
print(f'forma intercambiada: lambda\' = {lam2:.4e}, mu\' = {mu2:.4e}  ->  E\' = {E2:.4e} Pa ({E2 / E:.2f} E), nu\' = {nu2:.4f}')
