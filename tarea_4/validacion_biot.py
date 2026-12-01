# Validaciones 6b, 6c y 6f de tarea3_biot.py. Lanza tarea3_biot.py (y tarea3_materiales.py) como subprocesos en un directorio de trabajo.
#   python validacion_biot.py 1d  <dir>     6b: FEM (capa 1D, deslizamiento lateral, pared rígida) vs. matriz de transferencia de Allard cap. 6.6
#   python validacion_biot.py granular <dir> 6c: E -> infinito (Biot) vs. modo 'granular' de tarea3_materiales.py (mismo R y A)
#   python validacion_biot.py malla <dir> [factores] [n_freq]   6f: convergencia de malla (columnas)
import os, sys, subprocess, time
import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import biot_coeficientes as bc

def correr(script, directorio, env_extra, timeout=1500):
    os.makedirs(directorio, exist_ok=True)
    env = dict(os.environ); env.update(env_extra); env['NO_SHOW'] = '1'; env.setdefault('MPLBACKEND', 'Agg')
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(AQUI, script)], cwd=directorio, env=env, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit(f'{script} falló')
    return time.time() - t0, r.stdout

def columna(df, *nombres):   # [regresión] acepta los nombres nuevos (con unidad) y los antiguos
    for n in nombres:
        if n in df.columns:
            return df[n].values
    raise KeyError(f'ninguna de las columnas {nombres} está en el CSV')

def leer_nominal(csv_param):
    d = pd.read_csv(csv_param)
    v = dict(zip(d['parametro'], d['valor']))
    v = {(k.split(' (nominal)')[0] + ' (nominal)' if ' (nominal)' in k else k): x for k, x in v.items()}   # [regresión] quita la unidad
    par = {}
    for k in ('phi', 'sigma', 'alpha_inf', 'Lambda', 'Lambda_p', 'k0_p', 'rho1', 'E_s', 'nu_s', 'eta_s', 'rho0', 'eta_aire', 'kappa', 'c_p', 'gamma', 'P_0'):
        par[k] = float(v[f'{k} (nominal)'])
    par['Ks'] = None if str(v['Ks (nominal)']) == 'inf' else float(v['Ks (nominal)'])
    return par, float(v['c0 [m/s]'])

def metricas(a, b):
    return np.max(np.abs(a - b)), np.sqrt(np.mean(np.abs(a - b)**2))

def val_1d(d):
    casos = [('esferas_vidrio_resina_biot', 1e7), ('esferas_vidrio_resina_biot', 1e8), ('esferas_vidrio_resina_biot', 1e9), ('espuma_blanda_biot', None)]
    filas = []
    for mat, E in casos:
        env = dict(MATERIAL=mat, GEOMETRIA='capa1d', NOVAL='1')
        if E: env['BIOT_E_S'] = str(E)
        t, _ = correr('tarea3_biot.py', d, env)
        suf = f'_{mat}' + (f'_E{E:.0e}' if E else '') + '_capa1d'
        res = pd.read_csv(os.path.join(d, f'resultados_tarea3{suf}.csv'))
        par, c0 = leer_nominal(os.path.join(d, f'parametros_tarea3{suf}.csv'))
        f = columna(res, 'f [Hz]', 'f_Hz')
        R_fem = columna(res, 'R_Re [-]', 'R_Re') + 1j * columna(res, 'R_Im [-]', 'R_Im')
        R_tmm = np.array([bc.R_de_Z(bc.impedancia_capa_biot(2 * np.pi * fi, par, 0.05), par['rho0'], c0) for fi in f])
        R_rig = np.array([bc.R_de_Z(bc.impedancia_capa_rigida(2 * np.pi * fi, par, 0.05), par['rho0'], c0) for fi in f])
        A_fem, A_tmm = 1 - np.abs(R_fem)**2, 1 - np.abs(R_tmm)**2
        mR, rR = metricas(R_fem, R_tmm); mA, _ = metricas(A_fem, A_tmm)
        # cuánto se aleja el marco rígido del Biot completo (para saber si la prueba discrimina)
        dif_rig = np.max(np.abs(R_tmm - R_rig))
        filas.append((mat, E, t, mR, rR, mA, dif_rig, np.max(A_tmm)))
        print(f'{mat:28s} E={E!s:>8}  max|R_fem-R_tmm|={mR:.2e} rms={rR:.2e}  max|A_fem-A_tmm|={mA:.2e}  '
              f'[max|R_tmm-R_rigido|={dif_rig:.2e}, A_max={np.max(A_tmm):.3f}]  ({t:.0f} s)', flush=True)
    return filas

def val_granular(d):
    t1, _ = correr('tarea3_materiales.py', os.path.join(d, 'granular'), {})
    g = pd.read_csv(os.path.join(d, 'granular', 'resultados_tarea3_esferas_vidrio_0.5mm.csv'))
    Rg = columna(g, 'R_Re [-]', 'R_Re') + 1j * columna(g, 'R_Im [-]', 'R_Im')
    print(f'referencia granular lista ({t1:.0f} s)', flush=True)
    for E in (1e9, 1e11, 1e13):
        t, _ = correr('tarea3_biot.py', os.path.join(d, f'biot_E{E:.0e}'), dict(BIOT_E_S=str(E), NOVAL='1'))
        b = pd.read_csv(os.path.join(d, f'biot_E{E:.0e}', f'resultados_tarea3_esferas_vidrio_resina_biot_E{E:.0e}.csv'))
        Rb = columna(b, 'R_Re [-]', 'R_Re') + 1j * columna(b, 'R_Im [-]', 'R_Im')
        mR, rR = metricas(Rb, Rg); mA = np.max(np.abs((1 - np.abs(Rb)**2) - g['A [-]'].values))
        print(f'E={E:.0e}: max|R_biot-R_granular|={mR:.2e} rms={rR:.2e}  max|A_biot-A_granular|={mA:.2e}  (A_max granular={g["A [-]"].max():.3f}) ({t:.0f} s)', flush=True)

def val_malla(d, factores, nf):
    MAT = os.environ.get('MATERIAL', 'esferas_vidrio_resina_biot')
    f_ref = None; res = {}
    for fac in factores:
        t, out = correr('tarea3_biot.py', os.path.join(d, f'm{fac}'), dict(MATERIAL=MAT, MALLA_FACTOR=str(fac), NOVAL='1', FREQ_RANGO=f'100,1000,{nf}'))
        suf = f'_{MAT}' + (f'_malla{fac:g}' if fac != 1.0 else '')
        r = pd.read_csv(os.path.join(d, f'm{fac}', f'resultados_tarea3{suf}.csv'))
        res[fac] = columna(r, 'R_Re [-]', 'R_Re') + 1j * columna(r, 'R_Im [-]', 'R_Im')
        import re; dof = re.search(r'p:1 por nodo P2\): (\d+)', out).group(1)
        print(f'malla x{fac}: DOF={dof}, {t:.0f} s', flush=True)
    fmin = min(factores)
    for fac in factores:
        if fac != fmin:
            print(f'  max|R(x{fac}) - R(x{fmin})| = {np.max(np.abs(res[fac] - res[fmin])):.3e}   max|A diff| = {np.max(np.abs((1-np.abs(res[fac])**2)-(1-np.abs(res[fmin])**2))):.3e}')

if __name__ == '__main__':
    modo, d = sys.argv[1], sys.argv[2]
    if modo == '1d': val_1d(d)
    elif modo == 'granular': val_granular(d)
    elif modo == 'malla':
        val_malla(d, [float(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '1.5,1.0,0.8').split(',')], int(sys.argv[4]) if len(sys.argv) > 4 else 10)
