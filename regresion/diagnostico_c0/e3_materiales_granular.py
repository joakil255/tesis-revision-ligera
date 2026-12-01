"""Linealización de R y A en tarea3_materiales.py, camino de fluido equivalente (material por defecto esferas_vidrio_0.5mm):
¿la sensibilidad nueva se acerca más a la re-resolución con el parámetro desplazado que la anterior?

Hace una COPIA de tarea_3/tarea3_materiales.py en regresion/trabajo/diagnostico_c0/e3/ (el original no se toca) con dos cambios:
  1. VALIDAR = False (su re-ensamblado reescribe la matriz compartida A y no debe interferir);
  2. en cada frecuencia, después de las sensibilidades del script, para los 8 parámetros: sensibilidad lineal de p a +1 sigma
     (con la factorización nominal, ANTES de re-ensamblar) y luego re-resolución con el parámetro a +1 sigma.
Guarda por (frecuencia, parámetro): R0, dR "no lineal" = calc_R_1(p1 + d1, p2 + d2) - R0 (la versión anterior),
dR "lineal" = dR_lineal(p1, p2, d1, d2) (la actual) y dR "completo" = R(theta + sigma) - R0. Compara dA y d|R|:
  anterior: dA = (1 - |R0 + dR_nl|^2) - A0,  d|R| = |R0 + dR_nl| - |R0|
  actual:   dA = -2 Re(conj(R0) dR_l),       d|R| = Re(conj(R0) dR_l) / |R0|
  completo: dA = A(theta + sigma) - A0,      d|R| = |R(theta + sigma)| - |R0|
Uso: python e3_materiales_granular.py   (con el Python del entorno de las referencias)
"""
import os
import subprocess
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORIG = os.path.join(RAIZ, 'tarea_3', 'tarea3_materiales.py')
TRAB = os.path.join(RAIZ, 'regresion', 'trabajo', 'diagnostico_c0', 'e3')
CSV_REF = os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3', 'tarea3_materiales', 'resultados_tarea3_esferas_vidrio_0.5mm.csv')

BLOQUE = '''
            # [verificación P13, solo en la copia de regresion/trabajo/] lineal primero (factorización nominal), después completo
            _lin = {}
            for key, rel in incert.items():
                r_ = rhs_sens(nominal, key, rel, w_, b, y, cf0)
                ksp.solve(r_, dwh_f.x.petsc_vec); _lin[key] = leer_mics_f(dwh_f); r_.destroy()
            for key, rel in incert.items():
                d1, d2 = _lin[key]
                par2 = dict(nominal); par2[key] = nominal[key] * (1 + rel)
                b2 = ensamblar_f(par2, w_)
                ksp2 = nuevo_ksp(); ksp2.solve(b2, dwh_f.x.petsc_vec)
                q1, q2 = leer_mics_f(dwh_f); ksp2.destroy(); b2.destroy()
                _VERIF.append((f, key, R0, calc_R_1(p1 + d1, p2 + d2, f) - R0, dR_lineal(p1, p2, d1, d2, f),
                               calc_R_1(q1, q2, f) - R0, max(abs(d1) / abs(p1), abs(d2) / abs(p2))))
'''
FINAL = '''
import pandas as _pd   # [verificación P13]
_pd.DataFrame([dict(f=v[0], key=v[1], R0_re=v[2].real, R0_im=v[2].imag, dRnl_re=v[3].real, dRnl_im=v[3].imag,
                    dRl_re=v[4].real, dRl_im=v[4].imag, dRc_re=v[5].real, dRc_im=v[5].imag, dp_rel=v[6]) for v in _VERIF]
              ).to_csv('verif_p13.csv', index=False, float_format='%.12e')
'''


def preparar():
    s = open(ORIG, encoding='utf-8').read()
    reemplazos = [("VALIDAR = True ", "VALIDAR = False"), ("import os\n", "import os\n_VERIF = []\n")]
    for a, b in reemplazos:
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    marca = "            t_sens += time.time() - t0\n"
    assert s.count(marca) == 2, 'esperaba dos caminos (elástico y fluido)'
    i = s.index(marca, s.index(marca) + 1) + len(marca)      # segundo: camino de fluido equivalente
    s = s[:i] + BLOQUE + s[i:] + FINAL
    os.makedirs(TRAB, exist_ok=True)
    with open(os.path.join(TRAB, 'tarea3_materiales_verif.py'), 'w', encoding='utf-8') as fh:
        fh.write(s)


def correr():
    env = dict(os.environ, MPLBACKEND='Agg', NO_SHOW='1', PYTHONDONTWRITEBYTECODE='1')
    with open(os.path.join(TRAB, 'corrida.log'), 'w', encoding='utf-8') as fh:
        r = subprocess.run([sys.executable, 'tarea3_materiales_verif.py'], cwd=TRAB, env=env, stdout=fh, stderr=subprocess.STDOUT)
    return r.returncode


def analizar():
    d = pd.read_csv(os.path.join(TRAB, 'verif_p13.csv'))
    ref = pd.read_csv(CSV_REF)
    nuevo = pd.read_csv(os.path.join(TRAB, 'resultados_tarea3_esferas_vidrio_0.5mm.csv'))
    print(f'copia: R y A iguales a la referencia: máx |dA| = {np.abs(nuevo["A [-]"] - ref["A [-]"]).max():.1e}')
    print(f'{d["f"].nunique()} frecuencias. Error = máx |método - completo| / máx |completo|, por parámetro')
    print('param   máx|dp|/|p| | máx|dA_c|  err dA anterior  err dA actual | máx|d|R|_c|  err anterior  err actual | '
          'CSV de la copia = "actual"')
    for key in d['key'].unique():
        g = d[d['key'] == key]
        R0 = g['R0_re'].to_numpy() + 1j * g['R0_im'].to_numpy()
        nl, li, co = (g[f'{m}_re'].to_numpy() + 1j * g[f'{m}_im'].to_numpy() for m in ('dRnl', 'dRl', 'dRc'))
        A0 = 1 - np.abs(R0) ** 2
        dA = {'ant': (1 - np.abs(R0 + nl) ** 2) - A0, 'act': -2 * (np.conj(R0) * li).real, 'com': (1 - np.abs(R0 + co) ** 2) - A0}
        dRa = {'ant': np.abs(R0 + nl) - np.abs(R0), 'act': (np.conj(R0) * li).real / np.abs(R0), 'com': np.abs(R0 + co) - np.abs(R0)}
        nA, nR = np.abs(dA['com']).max(), np.abs(dRa['com']).max()
        csv = nuevo[f'dA_por_{key}(+1sigma) [-]'].to_numpy()
        print(f'{key:7s} {g["dp_rel"].max():10.3e} | {nA:9.3e}   {np.abs(dA["ant"] - dA["com"]).max() / nA:13.3e}  '
              f'{np.abs(dA["act"] - dA["com"]).max() / nA:12.3e} | {nR:10.3e}  {np.abs(dRa["ant"] - dRa["com"]).max() / nR:12.3e}  '
              f'{np.abs(dRa["act"] - dRa["com"]).max() / nR:10.3e} | máx |CSV - actual| = {np.abs(csv - dA["act"]).max():.1e}')


if __name__ == '__main__':
    preparar()
    rc = correr()
    print(f'# corrida de la copia: código {rc} (log en {os.path.relpath(os.path.join(TRAB, "corrida.log"), RAIZ)})')
    analizar()
