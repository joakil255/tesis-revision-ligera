"""(d) Confirmación directa: ¿la diferencia de P9/P11 es el intercambio de los parámetros de Lamé en barrido_sens?

En tarea_3/tarea3_diagnostico.py y tarea3_err.py,  lame()  devuelve (lambda, mu)  pero  barrido_sens  hace
    mu_, lm_ = lame(...);  mu_c.value = mu_;  lm_c.value = lm_
es decir, la forma con fem.Constant se ensambla con mu y lambda intercambiados. Este script, en las 26 frecuencias `idx` del
script (las de la sensibilidad), compara:
  L0  barrido_sens(nominal) del script, tal cual (las constantes quedan como las deja el script)
  P   forma principal (constantes compiladas), como el barrido principal
  Px  forma principal con mu_s <-> lmbda_s compiladas intercambiadas
  Sc  forma con fem.Constant fijadas en el orden correcto (mu_c = mu, lm_c = lambda)
Si la causa es el intercambio:  |R(L0) - R(P)| reproduce la columna dif_linea_base_sens_vs_principal_R de la referencia,
|R(L0) - R(Px)| ~ 1e-12 o menos, y |R(Sc) - R(P)| ~ 1e-12 o menos.
También repite la "verificación" del script (p_mic1 a 100 Hz) con Sc.
Uso: python e4_confirmar_lame.py <diagnostico|err>        (con el Python del entorno; escribe solo en regresion/trabajo/)
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402

var = sys.argv[1]
M.log_cabecera(f'e4_confirmar_lame.py {var}')
t0 = time.time()
ns = M.cargar(var, os.path.join(M.RAIZ, 'regresion', 'trabajo', 'diagnostico_p9', f'e4_{var}'))
print(f'# md5 del script de producción: {ns["_md5_script"]}; carga {time.time() - t0:.0f} s')
freq, idx, nominal = ns['freq'], ns['idx'], ns['nominal']
ref = M.leer_referencia(var)
col = ref['dif_linea_base_sens_vs_principal_R [-]'].to_numpy()

lam, mu = ns['lame'](nominal['E_s'], nominal['nu_s'], nominal['eta_s'])
print(f'lame(nominal) = ({lam:.6e}, {mu:.6e})   (lambda, mu)')
print(f'lmbda_s, mu_s compiladas en a_form = ({ns["lmbda_s"]:.6e}, {ns["mu_s"]:.6e})')
print(f'barrido_sens fija mu_c = primer valor de lame = {lam:.6e} (= lambda) y lm_c = {mu:.6e} (= mu)  -> INTERCAMBIADOS')

# L0: el barrido de sensibilidad del script, tal cual
q1, q2 = ns['barrido_sens'](nominal, idx)
R_L0 = ns['calc_R'](q1, q2, freq[idx])
print(f'después de barrido_sens: mu_c = {complex(ns["mu_c"].value):.6e}, lm_c = {complex(ns["lm_c"].value):.6e}')

a_px = M.forma_principal_intercambiada(ns)
from dolfinx.fem import petsc as fem_petsc  # noqa: E402
A_px = fem_petsc.create_matrix(a_px)
filas = []
for i in idx:
    f = freq[i]
    P = M.resolver_en(ns, 'principal', f)
    Px = M.resolver_en(ns, (a_px, ns['L_form'], A_px), f)
    M.fijar_constantes(ns, nominal, como_el_script=False)
    Sc = M.resolver_en(ns, 'sens', f)
    j = list(idx).index(i)
    filas.append((f, col[i], abs(R_L0[j] - P['R']), abs(R_L0[j] - Px['R']), abs(Sc['R'] - P['R']),
                  abs(q1[j] - Px['p1']) / abs(Px['p1']), abs(Sc['p1'] - P['p1']) / abs(P['p1']), P['residuo'], Px['residuo']))
    for o in (P, Px, Sc):
        for k in ('_x', '_b'):
            o[k].destroy()

print('\n  f [Hz]   ref: |R_sens-R_ppal|   |R(L0)-R(P)|    |R(L0)-R(Px)|   |R(Sc)-R(P)|   p1 rel L0-Px   p1 rel Sc-P   residuo P   residuo Px')
for fl in filas:
    print(f'{fl[0]:8.2f}   {fl[1]:18.10e}   {fl[2]:13.6e}   {fl[3]:13.6e}   {fl[4]:13.6e}   {fl[5]:11.3e}   {fl[6]:11.3e}   {fl[7]:9.2e}   {fl[8]:9.2e}')
a = np.array([fl[1:] for fl in filas])
rel_col = np.max(np.abs(a[:, 1] - a[:, 0]) / a[:, 0])
print(f'\nmáx |R(L0)-R(P)| = {a[:, 1].max():.6e}   (log de referencia: {a[:, 0].max():.2e});  '
      f'máx diferencia relativa con la columna de la referencia = {rel_col:.2e} (la columna tiene 11 cifras)')
print(f'máx |R(L0)-R(Px)| = {a[:, 2].max():.3e}   <- la línea base del script ES la forma principal con lambda y mu intercambiados')
print(f'máx |R(Sc)-R(P)|  = {a[:, 3].max():.3e}   <- con las constantes en el orden correcto, fem.Constant reproduce el barrido principal')

# La "verificación" del script (p_mic1 a 100 Hz), con las constantes en el orden correcto
M.fijar_constantes(ns, nominal, como_el_script=False)
o = M.resolver_en(ns, 'sens', freq[idx[0]])
p_ref = ref['p_mic1_Re [Pa]'][idx[0]] + 1j * ref['p_mic1_Im [Pa]'][idx[0]]
print(f'verificación del script con el orden correcto: diferencia relativa en p_mic1 (100 Hz) = '
      f'{abs(o["p1"] - p_ref) / abs(p_ref):.2e}  (contra el CSV de referencia, que tiene 11 cifras; el script imprimió '
      f'{"6.62e-05" if var == "diagnostico" else "2.59e-08"})')
print(f'# tiempo total {time.time() - t0:.0f} s')
