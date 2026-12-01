#!/usr/bin/env python3
"""Compara una corrida de la copia generada (generar_copia.py) con las referencias independientes (DERIVACION.md).

Lee <carpeta>/meta.json, resultados_tarea3*.csv y balance*.csv y calcula:
  A   (solo geometria=losa)  máx |R_FEM - R_ref| y máx |A_FEM - A_ref|, con R_ref de referencia_losa.R_losa (lambda y mu
      CORRECTOS siempre: en el control negativo la diferencia debe ser grande). Con --rigido, R_ref = 1.
  B1  máx |P_entrada - P_dis(sigma del código)| / P_entrada     (identidad discreta exacta: acople)
  B2  máx |P_entrada - P_dis,ref(lambda, mu de lame_ref)| / P_entrada   (identidad exacta si la ley ensamblada es correcta)
  B3  máx |A_FEM - P_entrada/P_incidente|   (informativa: no es exacta en el sistema discreto)
  P_entrada = ½ v_n Re ∫p ds(entrada);  P_dis = (w/2) Im ∫sigma:conj(eps);  P_incidente = h² |P|² / (2 rho0 c0),
  con P = p1 / (e^{jk x1} + R e^{-jk x1}) (onda de DERIVACION.md 1.1).
Imprime una línea 'METRICAS {json}' para que la recoja el orquestador. Solo lee archivos; no corre nada.
Uso: $PYTHON_FX regresion/validacion_elastica/comparar.py <carpeta>
"""
import glob
import json
import os
import sys
import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import referencia_losa as ref

H_TUBO = 6.7e-2   # m, h_tube de tarea3_rapido.py


def un_archivo(carpeta, patron):
    a = sorted(glob.glob(os.path.join(carpeta, patron)))
    if len(a) != 1: raise SystemExit(f'ERROR: {patron} en {carpeta}: {len(a)} archivos (debe haber 1)')
    return a[0]


def metricas(carpeta):
    meta = json.load(open(os.path.join(carpeta, 'meta.json'), encoding='utf-8'))
    r = pd.read_csv(un_archivo(carpeta, 'resultados_tarea3*.csv'))
    b = pd.read_csv(un_archivo(carpeta, 'balance*.csv'))
    f = r['f [Hz]'].values; w = 2 * np.pi * f
    assert np.allclose(b['f [Hz]'].values, f)
    R = r['R_Re [-]'].values + 1j * r['R_Im [-]'].values
    A = r['A [-]'].values
    p1 = r['p_mic1_Re [Pa]'].values + 1j * r['p_mic1_Im [Pa]'].values
    m = meta['parametros']
    out = dict(caso=os.path.basename(os.path.normpath(carpeta)), geometria=meta['geometria'], material=meta['material'],
               intercambiar=meta['intercambiar'], rigido=meta['rigido'], n_frec=len(f), f_min=f.min(), f_max=f.max())
    # A
    if meta['geometria'] == 'losa':
        R_ref = np.ones_like(R) if meta['rigido'] else ref.R_losa(f, m['E_s'], m['nu_s'], m['rho_s'], m['eta_s'])
        A_ref = 1 - np.abs(R_ref)**2
        out.update(max_dR=float(np.max(np.abs(R - R_ref))), max_dA=float(np.max(np.abs(A - A_ref))),
                   f_peor_dR=float(f[np.argmax(np.abs(R - R_ref))]), A_ref_max=float(A_ref.max()))
    # B
    v_n = b['v_n [m/s]'].values
    P_in = 0.5 * v_n * b['int_p_entrada_Re'].values
    P_dis = 0.5 * w * b['int_sigma_eps_Im'].values
    P_ref = ref.potencia_disipada_ref(w, m['E_s'], m['nu_s'], m['eta_s'], b['I_dev_Re'].values, b['I_vol_Re'].values)
    k = w / ref.C0
    P_amp = p1 / (np.exp(1j * k * ref.X1) + R * np.exp(-1j * k * ref.X1))
    P_inc = H_TUBO**2 * np.abs(P_amp)**2 / (2 * ref.RHO0 * ref.C0)
    if not meta['rigido']:
        out.update(B1=float(np.max(np.abs(P_in - P_dis) / P_in)), B2=float(np.max(np.abs(P_in - P_ref) / P_in)),
                   B2_cociente_min=float(np.min(P_ref / P_in)), B2_cociente_max=float(np.max(P_ref / P_in)),
                   B3=float(np.max(np.abs(A - P_in / P_inc))),
                   I_vol_sobre_I_dev=float(np.median(b['I_vol_Re'].values / b['I_dev_Re'].values)))
    else:
        out.update(P_in_sobre_P_inc_max=float(np.max(np.abs(P_in / P_inc))))
    return out


if __name__ == '__main__':
    o = metricas(sys.argv[1])
    for k_, v_ in o.items():
        print(f'{k_:22s} {v_:.3e}' if isinstance(v_, float) else f'{k_:22s} {v_}')
    print('METRICAS ' + json.dumps(o))
