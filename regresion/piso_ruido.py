#!/usr/bin/env python3
"""Etapa 2: piso de ruido. Compara fila por fila las salidas CSV de dos corridas idénticas de un mismo script.

Uso:
    python regresion/piso_ruido.py <dir_corrida_A> <dir_corrida_B> [--csv salida.csv --script nombre]
Compara cada resultados*.csv presente en A con el homónimo de B. Métricas (decisión D3):
    rel(x) = |x_B - x_A| / max(|x_A|, 1e-12)        por fila, para |R| y A
    fase   = |angle(R_B) - angle(R_A)| envuelta a (-pi, pi]   [rad]
    todas  = máx. rel sobre todas las columnas numéricas (incluye sensibilidades)
Se informa también la diferencia absoluta y la frecuencia donde ocurre cada máximo.
"""
import argparse
import csv
import glob
import os
import sys

import numpy as np
import pandas as pd

PISO = 1e-12


def col(df, *nombres):
    for n in nombres:
        if n in df.columns:
            return df[n].to_numpy()
    return None


def comparar_df(a, b):
    """Devuelve dict de métricas. a = corrida de referencia, b = corrida nueva."""
    fcol = next(c for c in ('f_Hz', 'f [Hz]') if c in a.columns)
    f = a[fcol].to_numpy()
    out = {'n_filas': len(a), 'f_iguales': bool(len(a) == len(b) and np.array_equal(f, b[fcol].to_numpy()))}
    if not out['f_iguales']:
        return out
    def m_rel(xa, xb):
        d = np.abs(xb - xa)
        r = d / np.maximum(np.abs(xa), PISO)
        i = int(np.argmax(r))
        return float(r[i]), float(d[i]), float(f[i]), float(np.max(d))
    Rre_a, Rim_a = col(a, 'R_Re', 'R_Re [-]'), col(a, 'R_Im', 'R_Im [-]')
    if Rre_a is not None:
        Ra = Rre_a + 1j * Rim_a
        Rb = col(b, 'R_Re', 'R_Re [-]') + 1j * col(b, 'R_Im', 'R_Im [-]')
        out['R_abs'] = m_rel(np.abs(Ra), np.abs(Rb))
        dfase = np.abs(np.angle(np.exp(1j * (np.angle(Rb) - np.angle(Ra)))))
        i = int(np.argmax(dfase))
        out['R_fase'] = (float(dfase[i]), float(dfase[i]), float(f[i]), float(dfase[i]))
    Aa = col(a, 'A [-]')
    if Aa is not None:
        out['A'] = m_rel(Aa, col(b, 'A [-]'))
    pre, pim = col(a, 'p_fondo_Re [Pa]'), col(a, 'p_fondo_Im [Pa]')
    if pre is not None:
        pa = pre + 1j * pim
        pb = col(b, 'p_fondo_Re [Pa]') + 1j * col(b, 'p_fondo_Im [Pa]')
        out['p_abs'] = m_rel(np.abs(pa), np.abs(pb))
        dfase = np.abs(np.angle(pb / pa))
        i = int(np.argmax(dfase))
        out['p_fase'] = (float(dfase[i]), float(dfase[i]), float(f[i]), float(dfase[i]))
    peor = (0.0, 0.0, float('nan'), '')
    faltan = [c for c in a.columns if c not in b.columns]
    for c in a.columns:
        if c == fcol or c in faltan or not np.issubdtype(a[c].dtype, np.number):
            continue
        xa, xb = a[c].to_numpy(), b[c].to_numpy()
        r = np.abs(xb - xa) / np.maximum(np.abs(xa), PISO)
        i = int(np.nanargmax(r)) if np.any(np.isfinite(r)) else 0
        if np.isfinite(r[i]) and r[i] > peor[0]:
            peor = (float(r[i]), float(abs(xb[i] - xa[i])), float(f[i]), c)
    out['todas'] = peor
    out['columnas_faltantes'] = faltan
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir_a'); ap.add_argument('dir_b')
    ap.add_argument('--csv', default=None); ap.add_argument('--script', default='')
    args = ap.parse_args()
    archivos = sorted(glob.glob(os.path.join(args.dir_a, 'resultados*.csv')))
    if not archivos:
        print(f'sin resultados*.csv en {args.dir_a}')
        return 1
    filas = []
    for ra in archivos:
        nombre = os.path.basename(ra)
        rb = os.path.join(args.dir_b, nombre)
        if not os.path.exists(rb):
            print(f'FALTA en B: {nombre}'); return 1
        m = comparar_df(pd.read_csv(ra), pd.read_csv(rb))
        print(f'== {args.script} {nombre}: {m["n_filas"]} filas, frecuencias iguales: {m["f_iguales"]}')
        if not m['f_iguales']:
            return 1
        for k in ('R_abs', 'R_fase', 'A', 'p_abs', 'p_fase'):
            if k in m:
                r, d, fr, dmax = m[k]
                unidad = ' rad' if 'fase' in k else ''
                print(f'   {k:7s} máx rel = {r:.3e}  (abs = {d:.3e}{unidad}, en f = {fr:g} Hz; máx abs = {dmax:.3e}{unidad})')
        r, d, fr, c = m['todas']
        print(f'   todas   máx rel = {r:.3e}  (abs = {d:.3e}, columna "{c}", f = {fr:g} Hz)')
        if m['columnas_faltantes']:
            print(f'   columnas de A que faltan en B: {m["columnas_faltantes"]}')
        fila = {'script': args.script, 'archivo': nombre, 'n_filas': m['n_filas']}
        for k in ('R_abs', 'A', 'p_abs'):
            fila[f'{k}_max_rel [-]'] = m[k][0] if k in m else ''
            fila[f'{k}_f [Hz]'] = m[k][2] if k in m else ''
        for k in ('R_fase', 'p_fase'):
            fila[f'{k}_max_abs [rad]'] = m[k][0] if k in m else ''
        fila['todas_max_rel [-]'] = m['todas'][0]; fila['todas_columna'] = m['todas'][3]
        filas.append(fila)
    if args.csv:
        nuevo = not os.path.exists(args.csv)
        with open(args.csv, 'a', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
            if nuevo:
                w.writeheader()
            w.writerows(filas)
    return 0


if __name__ == '__main__':
    sys.exit(main())
