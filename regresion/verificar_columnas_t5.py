#!/usr/bin/env python3
"""Etapa 3 de tarea_5/HOJA_DE_RUTA_REFACTOR.md: comprobaciones de los CSV de Tarea_5.py que el comparador no hace.

    python regresion/verificar_columnas_t5.py nombres <pasada> [casos]
        3a. Las cabeceras de resultados_tarea5*.csv son EXACTAMENTE col_nueva(c) de las de la referencia (mismo orden; el comparador
        también acepta el nombre viejo, así que por sí solo no prueba el renombre) y las claves de parametros_tarea5*.csv son param_nuevo(k).
        Con --extra 3b (o una lista separada por comas): exige además esas columnas al final, en ese orden (NUEVAS_3B).
    python regresion/verificar_columnas_t5.py impedancias <pasada> [casos]
        3b. Z_s, z_s, Z_c y k_c recalculados en forma independiente desde el propio CSV:
          Z_s = rho0 c0 (1+R)/(1-R) con R = R_Re + j R_Im, rho0 = 'rho0 (nominal) [kg/m^3]' y c0 = 'c0 [m/s]' del CSV de parámetros;
          z_s = Z_s/(rho0 c0);
          Z_c = sqrt(rho_eq / C_eq) / phi, k_c = 2 pi f sqrt(rho_eq C_eq) con la rama Im k_c <= 0 (elegida aparte de Z_c), con rho_eq, C_eq
          por poro del CSV y phi = 'phi_material [-] ...'.
        Tolerancia: 1e-9 relativo al módulo (los insumos vienen del CSV con 11 cifras). Además: Re Z_c > 0, Im k_c <= 0 y par consistente
        |Z_c k_c / (w rho_eq/phi) - 1| <= 1e-9 (opción b del usuario: k_c = w rho_g / Z_c).
Necesita el Python del entorno (numpy, pandas). Código de salida 0 = pasa.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casos_tarea5 as ct
import comparar_tarea5 as cmp

NUEVAS_3B = ['Zs_Re [Pa.s/m]', 'Zs_Im [Pa.s/m]', 'zs_Re [-]', 'zs_Im [-]', 'Zc_Re [Pa.s/m]', 'Zc_Im [Pa.s/m]', 'kc_Re [1/m]', 'kc_Im [1/m]']
TOL = 1e-9


def csvs(d, prefijo):
    return sorted(glob.glob(os.path.join(d, f'{prefijo}*.csv')))


def nombres(pasada, casos, extra):
    ok = True
    for c in casos:
        dref, dnew = os.path.join(cmp.DREF, c, 'salida'), ct.dir_trabajo(pasada, c)
        for pref in ('resultados_tarea5', 'parametros_tarea5'):
            fr, fn = csvs(dref, pref), csvs(dnew, pref)
            if [os.path.basename(x) for x in fr] != [os.path.basename(x) for x in fn]:
                print(f'{c}: archivos {pref} distintos'); ok = False; continue
            for a, b in zip(fr, fn):
                A, B = pd.read_csv(a), pd.read_csv(b)
                if pref == 'resultados_tarea5':
                    esperado = [cmp.col_nueva(x) for x in A.columns] + extra
                    obtenido = list(B.columns)
                else:
                    esperado = [cmp.param_nuevo(x) for x in A['parametro']]
                    obtenido = list(B['parametro'])
                cambiados = sum(x != y for x, y in zip(A.columns if pref == 'resultados_tarea5' else A['parametro'], esperado))
                bien = esperado == obtenido
                ok &= bien
                print(f'{c} {os.path.basename(b)}: {"OK" if bien else "DISTINTO"} ({len(obtenido)} nombres, {cambiados} renombrados'
                      + (f', {len(extra)} nuevos al final' if extra and pref == 'resultados_tarea5' else '') + ')')
                if not bien:
                    print('   esperado:', esperado); print('   obtenido:', obtenido)
                    print('   diferencias:', [(x, y) for x, y in zip(esperado, obtenido) if x != y], 'largo', len(esperado), len(obtenido))
    return ok


def impedancias(pasada, casos):
    ok = True
    for c in casos:
        d = ct.dir_trabajo(pasada, c)
        for fr, fp in zip(csvs(d, 'resultados_tarea5'), csvs(d, 'parametros_tarea5')):
            R = pd.read_csv(fr)
            P = dict(zip(*pd.read_csv(fp)[['parametro', 'valor']].T.values))
            rho0, c0 = float(P['rho0 (nominal) [kg/m^3]']), float(P['c0 [m/s]'])
            phi = float(P['phi_material [-] (SUPUESTO si no es de la celda)'])
            f = R['f [Hz]'].to_numpy()
            Rc = R['R_Re [-]'].to_numpy() + 1j * R['R_Im [-]'].to_numpy()
            rho = R['rho_eq_Re [kg/m^3]'].to_numpy() + 1j * R['rho_eq_Im [kg/m^3]'].to_numpy()
            C = R['C_eq_Re [1/Pa]'].to_numpy() + 1j * R['C_eq_Im [1/Pa]'].to_numpy()
            ind = {'Zs': rho0 * c0 * (1 + Rc) / (1 - Rc)}
            ind['zs'] = ind['Zs'] / (rho0 * c0)
            ind['Zc'] = np.sqrt(rho / C) / phi
            kc = 2 * np.pi * f * np.sqrt(rho * C)
            ind['kc'] = np.where(kc.imag > 0, -kc, kc)            # rama con Im k_c <= 0 (e^{+jwt}), elegida aparte de Z_c
            u = {'Zs': 'Pa.s/m', 'zs': '-', 'Zc': 'Pa.s/m', 'kc': '1/m'}
            linea = []
            for k, v in ind.items():
                csv = R[f'{k}_Re [{u[k]}]'].to_numpy() + 1j * R[f'{k}_Im [{u[k]}]'].to_numpy()
                e = float(np.max(np.abs(csv - v) / np.maximum(np.abs(v), 1e-300)))
                ok &= e <= TOL
                linea.append(f'{k} {e:.2e}')
            zc = R['Zc_Re [Pa.s/m]'].to_numpy(); kci = R['kc_Im [1/m]'].to_numpy()
            Zc_csv = zc + 1j * R['Zc_Im [Pa.s/m]'].to_numpy(); kc_csv = R['kc_Re [1/m]'].to_numpy() + 1j * kci
            par = float(np.max(np.abs(Zc_csv * kc_csv / (2 * np.pi * f * rho / phi) - 1)))   # par consistente: Z_c k_c = w rho_g
            ramas = bool(np.all(zc > 0) and np.all(kci <= 0))
            ok &= ramas and par <= TOL
            linea.append(f'|Zc kc/(w rho_g) - 1| {par:.2e}')
            print(f'{c} {os.path.basename(fr)}: máx rel CSV vs recálculo: {", ".join(linea)} (tol {TOL:.0e}); '
                  f'Re Zc > 0 e Im kc <= 0: {"OK" if ramas else "NO"}; phi = {phi:.6g}, rho0 c0 = {rho0 * c0:.6g} Pa.s/m')
    return ok


def main():
    a = sys.argv[1:]
    extra = []
    if '--extra' in a:
        i = a.index('--extra'); extra = NUEVAS_3B if a[i + 1] == '3b' else a[i + 1].split(','); del a[i:i + 2]
    modo, pasada, casos = a[0], a[1], a[2:] or ct.CON_CACHE_FIJA
    ok = nombres(pasada, casos, extra) if modo == 'nombres' else impedancias(pasada, casos)
    print('RESULTADO:', 'PASA' if ok else 'FALLA')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
