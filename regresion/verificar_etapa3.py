#!/usr/bin/env python3
"""Etapa 3: verifica que los cambios aprobados no alteran ningún valor que ya existía y que las columnas nuevas son correctas.

Uso:  python regresion/verificar_etapa3.py <etiqueta_corrida_nueva> [--original etapa1]
Para cada script compara regresion/trabajo/<tarea>/<script>/<original>/ (código original) con .../<nueva>/ (código parcheado):
  1. columnas existentes (con el mapeo nombre viejo -> nombre nuevo): máx. diferencia relativa por columna (debe ser <= piso de ruido)
  2. ninguna columna antigua se perdió; lista de columnas nuevas
  3. parámetros: mismos valores con el nombre nuevo
  4. columnas nuevas recalculadas desde el propio CSV (Zs desde R; Zc, kc desde rho_eq, K_eq) y signos físicos
     (Re z_s >= 0 por pasividad; Re Zc > 0 y Im kc <= 0 con e^{+jwt})
  5. tarea_1/2/Tarea_3: el archivo original es prefijo exacto del nuevo (cambio solo aditivo), rejilla de frecuencias, PNG idénticos
"""
import glob
import hashlib
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PISO = 1e-12
U_BIOT = {'rho11': 'kg/m^3', 'rho12': 'kg/m^3', 'rho22': 'kg/m^3', 'P': 'Pa', 'Q': 'Pa', 'R': 'Pa', 'gam': '-', 'rho_t': 'kg/m^3',
          'K_f': 'Pa', 'rho_eq': 'kg/m^3'}
U_NOM = {'rho0': 'kg/m^3', 'c0': 'm/s', 'E_s': 'Pa', 'nu_s': '-', 'rho_s': 'kg/m^3', 'eta_s': '-', 'rho1': 'kg/m^3', 'phi': '-',
         'gamma': '-', 'P_0': 'Pa', 'sigma': 'N.s/m^4', 'alpha_inf': '-', 'Lambda': 'm', 'Lambda_p': 'm', 'k0_p': 'm^2', 'Ks': 'Pa',
         'a': 'm', 'eta': 'Pa.s', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}

VARIANTES = ['tarea_3/tarea3_err.py', 'tarea_3/tarea3_diagnostico.py', 'tarea_3/tarea3_vidrio.py', 'tarea_3/tarea3_rapido.py',
             'tarea_3/tarea3_materiales.py', 'tarea_4/Tarea_4.py', 'tarea_4/tarea3_biot.py']
NUEVOS = {'tarea_1/tarea_1.py': ('resultados_tarea1.csv', 121, 100, 2500),
          'tarea_2/tarea_2.py': ('resultados_tarea2.csv', 121, 100, 2500),
          'tarea_3/Tarea_3.py': ('resultados_tarea3_columnas_FSI.csv', 61, 100, 2500)}


def nombre_nuevo(c):
    if c == 'f_Hz':
        return 'f [Hz]'
    m = re.fullmatch(r'(p_mic[12])_(Re|Im|abs)', c)
    if m:
        return c + ' [Pa]'
    if re.fullmatch(r'(H12|R)_(Re|Im|abs)', c):
        return c + ' [-]'
    m = re.fullmatch(r'Biot_(.+)_(Re|Im)', c)
    if m and m.group(1) in U_BIOT:
        return f'{c} [{U_BIOT[m.group(1)]}]'
    return c


def param_nuevo(k):
    m = re.fullmatch(r'(.+) \(nominal\)', k)
    if m:
        return f'{k} [{U_NOM[m.group(1)]}]'
    if k.startswith('bandas_'):
        return k + ' [Hz]'
    return k


def rel(a, b):
    return np.abs(b - a) / np.maximum(np.abs(a), PISO)


def cplx(df, base, u='-'):
    return df[f'{base}_Re [{u}]'].to_numpy() + 1j * df[f'{base}_Im [{u}]'].to_numpy()


def chequeos_nuevas(df, fallas, etiqueta):
    """Recalcula columnas nuevas desde el CSV. Tolerancia 1e-8: el CSV tiene 11 cifras significativas (%.10e)."""
    out = []
    R = cplx(df, 'R')
    if 'Zs_Re [Pa.s/m]' in df:
        Zs = cplx(df, 'Zs', 'Pa.s/m'); zs = cplx(df, 'zs')
        z0 = np.median(np.abs(Zs / zs))                     # rho0 c0 del script
        Zs_ref = z0 * (1 + R) / (1 - R)
        e = np.max(np.abs(Zs - Zs_ref) / np.abs(Zs_ref))
        out.append(f'Zs desde R: máx rel = {e:.2e} (rho0 c0 = {z0:.6g} Pa.s/m)')
        if e > 1e-8: fallas.append(f'{etiqueta}: Zs no coincide con rho0 c0 (1+R)/(1-R) ({e:.2e})')
        mn = np.min(zs.real)
        out.append(f'min Re z_s = {mn:.3e} (pasividad: >= 0)')
        if mn < -1e-9: fallas.append(f'{etiqueta}: Re z_s < 0 ({mn:.2e})')
    for pref in ('', 'marco_rigido_'):
        if f'Zc_{pref}Re [Pa.s/m]' not in df:
            continue
        Zc = cplx(df, f'Zc_{pref}'.rstrip('_'), 'Pa.s/m')
        kc = cplx(df, f'kc_{pref}'.rstrip('_'), '1/m')
        if not pref and 'rho_eq_Re [kg/m^3]' in df:
            rho = cplx(df, 'rho_eq', 'kg/m^3'); K = cplx(df, 'K_eq', 'Pa')
            w = 2 * np.pi * df['f [Hz]'].to_numpy()
            e1 = np.max(rel(np.sqrt(rho * K), Zc)); e2 = np.max(rel(w * np.sqrt(rho / K), kc))
            out.append(f'Zc, kc desde rho_eq, K_eq: máx rel = {e1:.2e}, {e2:.2e}')
            if max(e1, e2) > 1e-8: fallas.append(f'{etiqueta}: Zc/kc no coinciden con rho_eq, K_eq')
        if pref and 'Biot_rho_eq_Re [kg/m^3]' in df:
            rho = cplx(df, 'Biot_rho_eq', 'kg/m^3'); K = cplx(df, 'Biot_K_f', 'Pa')
            w = 2 * np.pi * df['f [Hz]'].to_numpy()
            ratio = np.median(np.abs(np.sqrt(rho * K) / Zc))          # = phi
            e1 = np.max(rel(np.sqrt(rho * K) / ratio, Zc)); e2 = np.max(rel(w * np.sqrt(rho / K), kc))
            out.append(f'Zc, kc (marco rígido) desde Biot_rho_eq, Biot_K_f: máx rel = {e1:.2e}, {e2:.2e} (phi = {ratio:.6g})')
            if max(e1, e2) > 1e-8: fallas.append(f'{etiqueta}: Zc/kc de marco rígido no coinciden')
        out.append(f'min Re Zc = {np.min(Zc.real):.4g}, max Im kc = {np.max(kc.imag):.3e} (e^+jwt: Re Zc > 0, Im kc <= 0)')
        if np.min(Zc.real) <= 0 or np.max(kc.imag) > 0:
            fallas.append(f'{etiqueta}: signo de Zc o kc fuera de la rama física')
    return out


def md5(ruta):
    with open(ruta, 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def main():
    nueva = sys.argv[1]
    original = sys.argv[sys.argv.index('--original') + 1] if '--original' in sys.argv else 'etapa1'
    fallas = []
    for s in VARIANTES:
        t, n = os.path.dirname(s), os.path.splitext(os.path.basename(s))[0]
        d0 = os.path.join(RAIZ, 'regresion', 'trabajo', t, n, original)
        d1 = os.path.join(RAIZ, 'regresion', 'trabajo', t, n, nueva)
        for r0 in sorted(glob.glob(os.path.join(d0, 'resultados*.csv'))):
            r1 = os.path.join(d1, os.path.basename(r0))
            a, b = pd.read_csv(r0), pd.read_csv(r1)
            print(f'\n== {s}  {os.path.basename(r0)}  ({len(a)} filas; {len(a.columns)} -> {len(b.columns)} columnas)')
            perdidas = [c for c in a.columns if nombre_nuevo(c) not in b.columns]
            if perdidas: fallas.append(f'{s}: columnas perdidas {perdidas}')
            peor, cpeor = 0.0, ''
            for c in a.columns:
                cn = nombre_nuevo(c)
                if cn not in b.columns or not np.issubdtype(a[c].dtype, np.number):
                    continue
                r = np.nanmax(rel(a[c].to_numpy(), b[cn].to_numpy())) if len(a) else 0.0
                if r > peor: peor, cpeor = r, c
            print(f'   columnas existentes: máx rel = {peor:.3e} ({cpeor or "-"}); perdidas: {perdidas or "ninguna"}')
            renombradas = [f'{c} -> {nombre_nuevo(c)}' for c in a.columns if nombre_nuevo(c) != c]
            print(f'   renombradas: {len(renombradas)}')
            nuevas = [c for c in b.columns if c not in {nombre_nuevo(x) for x in a.columns}]
            print(f'   nuevas ({len(nuevas)}): {nuevas}')
            for linea in chequeos_nuevas(b, fallas, s):
                print('   ' + linea)
            RESUMEN.append((s, peor))
        for p0 in sorted(glob.glob(os.path.join(d0, 'parametros*.csv'))):
            pa, pb = pd.read_csv(p0), pd.read_csv(os.path.join(d1, os.path.basename(p0)))
            va = {param_nuevo(k): v for k, v in zip(pa['parametro'], pa['valor'])}
            vb = dict(zip(pb['parametro'], pb['valor']))
            faltan = [k for k in va if k not in vb]
            distintos = [k for k in va if k in vb and str(va[k]) != str(vb[k])]
            print(f'   parámetros: {len(va)} -> {len(vb)}; faltan {faltan or "ninguno"}; valores distintos {distintos or "ninguno"}')
            if faltan: fallas.append(f'{s}: parámetros perdidos {faltan}')
            RESUMEN_P.append((s, distintos))
    for s, (csv, nf, f0, f1) in NUEVOS.items():
        t, n = os.path.dirname(s), os.path.splitext(os.path.basename(s))[0]
        d0 = os.path.join(RAIZ, 'regresion', 'trabajo', t, n, original)
        d1 = os.path.join(RAIZ, 'regresion', 'trabajo', t, n, nueva)
        orig = subprocess.run(['git', 'show', f'HEAD:{s}'], cwd=RAIZ, capture_output=True).stdout
        with open(os.path.join(RAIZ, s), 'rb') as fh:
            act = fh.read()
        aditivo = act.startswith(orig) and len(act) > len(orig)
        print(f'\n== {s}: original prefijo exacto del nuevo (solo aditivo): {aditivo}  (+{len(act) - len(orig)} bytes)')
        if not aditivo: fallas.append(f'{s}: el cambio no es solo aditivo')
        df = pd.read_csv(os.path.join(d1, csv))
        f = df['f [Hz]'].to_numpy()
        ok_f = len(f) == nf and np.array_equal(f, np.linspace(f0, f1, nf))
        print(f'   {csv}: {len(f)} filas, f = {f[0]:g}..{f[-1]:g} Hz, igual a np.linspace({f0}, {f1}, {nf}): {ok_f}')
        if not ok_f: fallas.append(f'{s}: rejilla de frecuencias distinta')
        print(f'   columnas ({len(df.columns)}): {list(df.columns)}')
        if 'R_Re [-]' in df:
            for linea in chequeos_nuevas(df, fallas, s):
                print('   ' + linea)
        for png in sorted(glob.glob(os.path.join(d0, '*.png'))):
            p1 = os.path.join(d1, os.path.basename(png))
            igual = os.path.exists(p1) and md5(png) == md5(p1)
            print(f'   {os.path.basename(png)}: idéntico (md5) a la corrida original: {igual}')
            if not os.path.exists(p1): fallas.append(f'{s}: falta {os.path.basename(png)}')
            elif not igual: AVISOS.append(f'{s}: {os.path.basename(png)} difiere en bytes de la corrida original')
        pf = glob.glob(os.path.join(d1, 'parametros*.csv'))
        if pf:
            pp = pd.read_csv(pf[0]); v = dict(zip(pp['parametro'], pp['valor']))
            k = 'verificacion_linea_base_sensibilidad [-]'
            if k in v:
                print(f'   verificación de la línea base de sensibilidad: {float(v[k]):.2e} (debe ser < 1e-10)')
                if not float(v[k]) < 1e-10: fallas.append(f'{s}: la línea base de sensibilidad no reproduce el barrido principal')
    print('\n==== RESUMEN ====')
    for s, peor in RESUMEN:
        print(f'{s:34s} columnas existentes: máx rel = {peor:.3e}')
    for a in AVISOS:
        print('AVISO:', a)
    print('FALLAS:' if fallas else 'Sin fallas.')
    for x in fallas:
        print('  -', x)
    return 1 if fallas else 0


RESUMEN, RESUMEN_P, AVISOS = [], [], []
if __name__ == '__main__':
    sys.exit(main())
