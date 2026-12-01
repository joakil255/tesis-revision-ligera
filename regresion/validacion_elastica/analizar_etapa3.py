#!/usr/bin/env python3
"""Etapa 3: análisis de las corridas de correr_etapa3.py (solo lee archivos; no corre FEM).

1. Métricas de cada caso con HECHO (comparar.metricas) -> regresion/validacion_elastica/etapa3_resumen.csv.
2. Convergencia de A (losa, 20 frecuencias, factores 1.5, 1.0, 0.7): orden observado p = ln(e_g/e_f)/ln(h_g/h_f).
3. Columnas EPDM de la copia contra la referencia de regresión de tarea3_rapido (misma R si la copia es el código de producción).
4. Veredicto con la regla de tolerancia de la Etapa 3 (INFORME.md):
   (i) dR y dA bajan con la malla en los casos correctos (un error de física se estanca). Versión aprobada el 2026-11-13
       (consulta tras el primer análisis, en el que el error de fase del aire cambió de signo entre las mallas 1.5 y 1.0):
       (i-a) orden >= 2 entre las mallas extremas 1.5 y 0.7;
       (i-b) si existen las corridas de la malla 0.5: orden >= 2 en los pares consecutivos 1.0-0.7 y 0.7-0.5.
       Los órdenes por pares 1.5-1.0 se imprimen como información, sin criterio.
   (ii) tolerancia en la malla 1.0 = máximo, sobre los materiales, del error medido con la malla 1.5 (un nivel más gruesa);
   (iii) la tolerancia debe quedar >= 10 veces por debajo del efecto de lambda<->mu (analítico, DERIVACION.md 3.4).
   B1 y B2: tolerancia 1e-9 relativa (la identidad es exacta en el sistema discreto; 1e-9 deja ~3 órdenes sobre el
   residuo medido en la Etapa 2, 1.9e-13 a 5.7e-12, y queda muy por debajo del efecto de lambda<->mu, 0.4).
Uso: $PYTHON_FX regresion/validacion_elastica/analizar_etapa3.py <salida de correr_etapa3.py>
"""
import glob
import os
import sys
import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from comparar import metricas, un_archivo
import referencia_losa as ref

TOL_B = 1e-9
MATS = ('EPDM', 'silicona', 'corcho')
FACS = (1.5, 1.0, 0.7, 0.5)


def main():
    salida = sys.argv[1]
    filas = [metricas(os.path.dirname(h)) for h in sorted(glob.glob(os.path.join(salida, '*', 'HECHO')))]
    df = pd.DataFrame(filas).set_index('caso')
    destino = os.path.join(AQUI, 'etapa3_resumen.csv')
    df.to_csv(destino, float_format='%.4e')
    print(f'{len(df)} casos -> {os.path.relpath(destino, RAIZ)}\n')
    g = lambda caso, col: df.loc[caso, col] if caso in df.index else np.nan
    ok = True

    print('== A: losa, 100 frecuencias, malla 1.0 (con lambda y mu correctos / intercambiados)')
    f = np.linspace(100, 1000, 100)
    efecto = {}
    for m in MATS:
        p = ref.MATERIALES[m]
        Rc = ref.R_losa(f, p['E_s'], p['nu_s'], p['rho_s'], p['eta_s'])
        Ri = ref.R_losa(f, p['E_s'], p['nu_s'], p['rho_s'], p['eta_s'], intercambiar=True)
        efecto[m] = (np.max(np.abs(Rc - Ri)), np.max(np.abs(np.abs(Rc)**2 - np.abs(Ri)**2)))
        print(f"  {m:9s} correcto |dR|={g(f'losa_{m}', 'max_dR'):.2e} |dA|={g(f'losa_{m}', 'max_dA'):.2e} | "
              f"intercambiado |dR|={g(f'losa_{m}_inter', 'max_dR'):.2e} |dA|={g(f'losa_{m}_inter', 'max_dA'):.2e} | "
              f"efecto analítico |dR|={efecto[m][0]:.2e} |dA|={efecto[m][1]:.2e}")
    print(f"  control rígido (R=1): |dR|={g('losa_rigido', 'max_dR'):.2e} |dA|={g('losa_rigido', 'max_dA'):.2e}")

    print('\n== Convergencia (losa, 20 frecuencias): error por factor de malla y orden observado')
    orden = lambda e, a, b: np.log(e[a] / e[b]) / np.log(a / b)
    hay_05 = all(f'conv_{m}_m0.5' in df.index for m in MATS)
    print(f"  (i-a) orden entre x1.5 y x0.7 >= 2; (i-b) {'orden >= 2 en x1.0-x0.7 y x0.7-x0.5' if hay_05 else 'sin corridas x0.5: no se evalúa'}")
    tol = {}
    for col in ('max_dR', 'max_dA'):
        for m in MATS + ('rigido', 'EPDM_inter'):
            e = {fac: g(f'conv_{m}_m{fac}', col) for fac in FACS}
            pares = [(1.5, 1.0), (1.0, 0.7)] + ([(0.7, 0.5)] if not np.isnan(e[0.5]) else [])
            print(f"  {col:6s} {m:10s} " + '  '.join(f'x{fac}: {x:.2e}' for fac, x in e.items() if not np.isnan(x))
                  + '   orden ' + ', '.join(f'{a}-{b}: {orden(e, a, b):.2f}' for a, b in pares)
                  + f'   extremos 1.5-0.7: {orden(e, 1.5, 0.7):.2f}')
            if m in MATS:
                if not orden(e, 1.5, 0.7) >= 2: ok = False; print(f'    FALLA (i-a): {col} de {m}')
                if hay_05 and not (orden(e, 1.0, 0.7) >= 2 and orden(e, 0.7, 0.5) >= 2):
                    ok = False; print(f'    FALLA (i-b): {col} de {m}')
        tol[col] = max(g(f'conv_{m}_m1.5', col) for m in MATS)

    print('\n== Veredicto A (regla (i)-(iii))')
    for col, k in (('max_dR', 0), ('max_dA', 1)):
        margen = min(efecto[m][k] for m in MATS) / tol[col]
        print(f"  tolerancia {col} = {tol[col]:.2e} (error de la malla 1.5); efecto mínimo de lambda<->mu / tolerancia = {margen:.0f}"
              + ('' if margen >= 10 else '  -> FALLA (iii)'))
        if margen < 10: ok = False
        for m in MATS:
            for suf, debe in (('', True), ('_inter', False)):
                v = g(f'losa_{m}{suf}', col); pasa = v <= tol[col]
                print(f"    losa_{m}{suf:6s} {v:.2e} -> {'PASA' if pasa else 'FALLA'}"
                      + ('' if pasa == debe else '   <-- INESPERADO'))
                if pasa != debe: ok = False

    print(f'\n== Veredicto B (tolerancia {TOL_B:.0e} relativa)')
    for geo in ('losa', 'col'):
        for m in MATS:
            for suf, debe_b2 in (('', True), ('_inter', False)):
                c = f'{geo}_{m}{suf}'
                b1, b2 = g(c, 'B1'), g(c, 'B2')
                p1, p2 = b1 <= TOL_B, b2 <= TOL_B
                inesperado = (not p1) or (p2 != debe_b2)
                print(f"  {c:20s} B1={b1:.2e} ({'PASA' if p1 else 'FALLA'})  B2={b2:.2e} ({'PASA' if p2 else 'FALLA'}) "
                      f"cociente P_ref/P_ent {g(c, 'B2_cociente_min'):.4f}-{g(c, 'B2_cociente_max'):.4f}  "
                      f"I_vol/I_dev={g(c, 'I_vol_sobre_I_dev'):.3f}  B3={g(c, 'B3'):.1e}" + ('   <-- INESPERADO' if inesperado else ''))
                if inesperado: ok = False

    print('\n== La copia de columnas (EPDM) reproduce la referencia de regresión de tarea3_rapido')
    r_ref = pd.read_csv(os.path.join(RAIZ, 'regresion/referencias/tarea_3/tarea3_rapido/resultados_tarea3.csv'))
    r_cop = pd.read_csv(un_archivo(os.path.join(salida, 'col_EPDM'), 'resultados_tarea3*.csv'))
    dR = np.max(np.abs((r_ref['R_Re [-]'] + 1j * r_ref['R_Im [-]']).values - (r_cop['R_Re [-]'] + 1j * r_cop['R_Im [-]']).values))
    df_ = np.max(np.abs(r_ref['f [Hz]'].values - r_cop['f [Hz]'].values))
    print(f'  máx |R_copia - R_referencia| = {dR:.2e} (misma rejilla: máx |df| = {df_:.1e} Hz); tolerancia de la regresión 1e-10')
    if not dR <= 1e-10: ok = False

    print('\nRESULTADO:', 'TODO COMO SE ESPERABA' if ok else 'HAY RESULTADOS INESPERADOS (ver arriba)')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
