#!/usr/bin/env python3
"""Prueba cruzada entre implementaciones: tarea3_rapido.py frente a tarea3_diagnostico.py (solo lee CSV, no corre nada).

Las dos variantes resuelven la misma física (FSI u-p, EPDM, eta_s = 0.12, 3 columnas, 100 frecuencias de 100 a 1000 Hz) con
códigos distintos: sistema reducido, formas K/M separadas y lame() en fijar_parametros (rapido) frente a formas monolíticas con
lmbda_s y mu_s compilados (diagnostico). Una referencia de regresión solo dice que un script no cambió; esta prueba dice que
dos implementaciones independientes siguen de acuerdo. Así se habría detectado el error de lame() (lambda y mu intercambiados
en tarea3_rapido: |dR| hasta 7.96e-3, regresion/diagnostico_p9/INFORME.md), que la regresión congeló como referencia.

Comprueba, con tolerancia absoluta TOL = 1e-10 (hoy: |dR| = 1.0e-11 y |dA| = 1.5e-13, las 11 cifras del CSV):
  1. misma rejilla de frecuencias y mismos parámetros físicos y de geometría (parametros_tarea3.csv, claves comunes);
  2. máx |R_rapido - R_diagnostico| (complejo) y máx |A_rapido - A_diagnostico| <= TOL en todas las frecuencias;
  3. columna 'dif_linea_base_sens_vs_principal_R [-]' de diagnostico <= TOL: su forma con fem.Constant (lame() en
     barrido_sens) reproduce su barrido principal (hoy 2.4e-13; con el error eran 7.75e-3).
Con --materiales <dir> compara además una corrida del caso derivado tarea_3/tarea3_materiales_EPDM_3col.py
(tarea3_materiales.py con EPDM y la geometría de 3 columnas, regresion/casos_derivados.py) con tarea3_rapido: mismos
parámetros y máx |dR|, |dA| <= TOL (hoy 0: idénticos bit a bit). Es el camino elástico de tarea3_materiales.py
(fijar_parametros, lame()), que con su geometría propia (4 columnas) no tiene con qué compararse.
Uso:  python3 regresion/cruzada_rapido_diagnostico.py [--rapido <dir>] [--diagnostico <dir>] [--materiales <dir>]
      sin opciones, las carpetas de referencia regresion/referencias/tarea_3/{tarea3_rapido,tarea3_diagnostico}/; con ellas,
      cualquier carpeta con resultados_tarea3*.csv y parametros_tarea3*.csv (p. ej. una corrida de regresion/trabajo/).
      Para correr el caso de 3 columnas:  python3 regresion/correr.py tarea_3/tarea3_materiales_EPDM_3col.py <etiqueta>
      (≈ 70 s); la carpeta queda en regresion/trabajo/tarea_3/tarea3_materiales_EPDM_3col/<etiqueta>/.
Código de salida: 0 pasa, 1 falla, 2 faltan archivos.
"""
import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3')
TOL = 1e-10
NO_FISICOS = {'PASO_FREQ_SENS [-]', 'procesos_MPI [-]'}     # opciones de ejecución, no de modelo


def R(x):
    return x['R_Re [-]'].to_numpy() + 1j * x['R_Im [-]'].to_numpy()


def leer(d, patron):
    rutas = sorted(glob.glob(os.path.join(d, patron)))
    if len(rutas) != 1:
        raise FileNotFoundError(f'{os.path.join(d, patron)} ({len(rutas)} archivos)')
    return pd.read_csv(rutas[0])


def parametros(d):
    """Parámetros numéricos (los de texto, como 'material' en tarea3_materiales, se descartan)."""
    p = leer(d, 'parametros_tarea3*.csv').set_index('parametro')['valor']
    return pd.to_numeric(p, errors='coerce').dropna()


def comparar_parametros(pa, pb, na, nb, salida):
    comunes = [k for k in pa.index if k in pb.index and k not in NO_FISICOS]
    distintos = [k for k in comunes if pa[k] != pb[k]]
    salida(f'   parámetros {na}/{nb}: {len(comunes)} comunes, {len(distintos)} distintos')
    if distintos:
        return ['parámetros distintos (las variantes ya no modelan lo mismo): '
                + ', '.join(f'{k} = {pa[k]:g} ({na}) / {pb[k]:g} ({nb})' for k in distintos)]
    return []


def comprobar(d_rapido, d_diag, tol=TOL, salida=print, d_mat=None):
    """Devuelve (pasa, lista de fallas). Imprime cada métrica con la frecuencia del máximo."""
    q, d = leer(d_rapido, 'resultados_tarea3.csv'), leer(d_diag, 'resultados_tarea3.csv')
    pq = parametros(d_rapido)
    salida(f'prueba cruzada tarea3_rapido vs tarea3_diagnostico, tolerancia absoluta {tol:.0e}')
    salida(f'   rapido:      {d_rapido}')
    salida(f'   diagnostico: {d_diag}')
    fallas = comparar_parametros(pq, parametros(d_diag), 'rapido', 'diagnostico', salida)
    f = q['f [Hz]'].to_numpy()
    if len(q) != len(d) or not np.array_equal(f, d['f [Hz]'].to_numpy()):
        fallas.append(f'rejilla de frecuencias distinta ({len(q)} vs {len(d)} filas)')
        return False, fallas

    def medir(nombre, v, explicacion):
        i = int(np.argmax(v))
        ok = v[i] <= tol
        salida(f'   {nombre:44s} máx = {v[i]:.3e}  (f = {f[i]:g} Hz)  {"ok" if ok else "FALLA"}')
        if not ok:
            fallas.append(f'{nombre} = {v[i]:.3e} > {tol:.0e} en f = {f[i]:g} Hz: {explicacion}')

    porque = ('tarea3_rapido y tarea3_diagnostico ya no calculan lo mismo; revisar el camino elástico (lame(), orden de '
              'lambda y mu, fijar_parametros) antes de aceptar o regenerar cualquiera de las dos referencias')
    medir('|R_rapido - R_diagnostico| (complejo)', np.abs(R(q) - R(d)), porque)
    medir('|A_rapido - A_diagnostico|', np.abs(q['A [-]'].to_numpy() - d['A [-]'].to_numpy()), porque)
    col = 'dif_linea_base_sens_vs_principal_R [-]'
    if col in d.columns:
        v = d[col].to_numpy()
        v = np.where(np.isfinite(v), v, 0.0)      # solo las frecuencias de la sensibilidad tienen valor
        medir('diagnostico: línea base sens vs principal', v,
              'la forma de sensibilidad de tarea3_diagnostico (fem.Constant, lame() en barrido_sens) no reproduce su '
              'barrido principal; revisar el orden de lambda y mu')
    else:
        fallas.append(f'falta la columna {col!r} en tarea3_diagnostico')
    if d_mat is not None:
        m = leer(d_mat, 'resultados_tarea3_EPDM.csv')
        salida(f'   materiales (EPDM, 3 columnas): {d_mat}')
        fallas += comparar_parametros(pq, parametros(d_mat), 'rapido', 'materiales', salida)
        if len(m) != len(q) or not np.array_equal(f, m['f [Hz]'].to_numpy()):
            fallas.append(f'rejilla de frecuencias distinta en materiales ({len(m)} vs {len(q)} filas)')
        else:
            porque_m = ('el camino elástico de tarea3_materiales.py ya no coincide con tarea3_rapido.py con la misma geometría; '
                        'revisar lame(), el orden de lambda y mu y fijar_parametros en las dos (y que tarea_4/tarea3_materiales.py '
                        'siga siendo copia idéntica)')
            medir('|R_materiales - R_rapido| (complejo)', np.abs(R(m) - R(q)), porque_m)
            medir('|A_materiales - A_rapido|', np.abs(m['A [-]'].to_numpy() - q['A [-]'].to_numpy()), porque_m)
    return not fallas, fallas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rapido', default=os.path.join(REF, 'tarea3_rapido'))
    ap.add_argument('--diagnostico', default=os.path.join(REF, 'tarea3_diagnostico'))
    ap.add_argument('--materiales', default=None, help='corrida de tarea_3/tarea3_materiales_EPDM_3col.py')
    a = ap.parse_args()
    try:
        ok, fallas = comprobar(a.rapido, a.diagnostico, d_mat=a.materiales)
    except FileNotFoundError as e:
        print(f'FALTA: {e}')
        return 2
    for x in fallas:
        print(f'   FALLA: {x}')
    print(f'   RESULTADO: {"PASA" if ok else "FALLA"}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
