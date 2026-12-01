#!/usr/bin/env python3
"""Prueba de regresión: compara la salida de un script, fila por fila, contra su referencia congelada.

Uso:
    python3 regresion/comparar.py <tarea_N/script.py> --correr            corre el script (correr.py, carpeta aislada) y compara
    python3 regresion/comparar.py <tarea_N/script.py> --nueva <dir>       compara una salida ya existente en <dir>
    python3 regresion/comparar.py --todos --correr                        todos los scripts con referencia
Referencia: regresion/referencias/<tarea>/<script>/ (CSV + meta.json con tolerancia, variables de entorno y archivos).
<script> también puede ser un caso derivado de regresion/casos_derivados.py (copia de un script con líneas sustituidas, p. ej.
tarea_3/tarea3_materiales_EPDM.py = tarea3_materiales.py con MATERIAL = 'EPDM'); --todos lo incluye cuando tiene referencia.
--todos agrega al final la prueba cruzada entre las referencias de tarea3_rapido y tarea3_diagnostico
(regresion/cruzada_rapido_diagnostico.py: solo lee CSV) y la cuenta en el resultado.
Métricas por archivo de resultados (decisión D3), con la fila y la frecuencia donde ocurre el máximo:
    |R|   : |  |R|_nueva - |R|_ref | / max(|R|_ref, 1e-12)
    fase R: |angle(R_nueva) - angle(R_ref)| envuelta a [0, pi]  [rad]
    A     : | A_nueva - A_ref | / max(|A_ref|, 1e-12)
    (tarea_1: |p_fondo| y fase de p_fondo en lugar de R y A)
PASA si las tres métricas son <= tolerancia del script (max(1e-10, 10 x piso de ruido), en meta.json), la rejilla de frecuencias es
idéntica y no falta ninguna columna de la referencia. El resto de columnas se informa (máx. relativo), pero no decide.
Código de salida: 0 si pasa todo, 1 si algo falla, 2 si falta la referencia.
Antes de comparar avisa (sin fallar) si el entorno que corre los scripts (PYTHON_FX, el mismo de correr.py) no es idéntico a
regresion/entorno_explicito.txt; detalle con  python3 regresion/verificar_entorno.py <prefijo>.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PISO = 1e-12
PY_FX = os.environ.get('PYTHON_FX', '/tmp/claude-0/mm/envs/fx_desde_yml/bin/python')   # el mismo que usa correr.py

sys.path.insert(0, os.path.join(RAIZ, 'regresion'))
import verificar_entorno  # noqa: E402
import cruzada_rapido_diagnostico  # noqa: E402


def cplx(df, base, u):
    """Columna compleja; acepta el nombre con unidad y el antiguo sin unidad (Tarea_5.py no se modificó)."""
    for re_, im_ in ((f'{base}_Re [{u}]', f'{base}_Im [{u}]'), (f'{base}_Re', f'{base}_Im')):
        if re_ in df.columns:
            return df[re_].to_numpy() + 1j * df[im_].to_numpy()
    raise KeyError(base)


def col_f(df):
    for c in ('f [Hz]', 'f_Hz'):
        if c in df.columns:
            return df[c].to_numpy()
    raise KeyError('sin columna de frecuencia')


def dfase(za, zb):
    """|angle(zb) - angle(za)| envuelta a [0, pi]: exactamente 0 si los valores son idénticos."""
    d = np.angle(zb) - np.angle(za)
    return np.abs((d + np.pi) % (2 * np.pi) - np.pi)


def maximo(v, f):
    i = int(np.nanargmax(v))
    return float(v[i]), i, float(f[i])


def comparar_csv(ref, nueva, tol):
    a, b = pd.read_csv(ref), pd.read_csv(nueva)
    fa = col_f(a)
    res = {'archivo': os.path.basename(ref), 'filas': len(a), 'fallas': [], 'metricas': {}, 'otras': None}
    if len(a) != len(b) or not np.array_equal(fa, col_f(b)):
        res['fallas'].append(f'rejilla de frecuencias distinta ({len(a)} vs {len(b)} filas)')
        return res
    faltan = [c for c in a.columns if c not in b.columns]
    if faltan:
        res['fallas'].append(f'faltan columnas de la referencia: {faltan}')
    if 'R_Re [-]' in a.columns or 'R_Re' in a.columns:
        Ra, Rb = cplx(a, 'R', '-'), cplx(b, 'R', '-')
        Aa, Ab = a['A [-]'].to_numpy(), b['A [-]'].to_numpy()
        m = {'|R| (rel)': maximo(np.abs(np.abs(Rb) - np.abs(Ra)) / np.maximum(np.abs(Ra), PISO), fa),
             'fase R [rad]': maximo(dfase(Ra, Rb), fa),
             'A (rel)': maximo(np.abs(Ab - Aa) / np.maximum(np.abs(Aa), PISO), fa)}
    elif 'p_fondo_Re [Pa]' in a.columns:
        pa, pb = cplx(a, 'p_fondo', 'Pa'), cplx(b, 'p_fondo', 'Pa')
        m = {'|p_fondo| (rel)': maximo(np.abs(np.abs(pb) - np.abs(pa)) / np.maximum(np.abs(pa), PISO), fa),
             'fase p_fondo [rad]': maximo(dfase(pa, pb), fa)}
    else:
        res['fallas'].append('el CSV no tiene R ni p_fondo')
        return res
    res['metricas'] = m
    for k, (v, i, fr) in m.items():
        if not v <= tol:
            res['fallas'].append(f'{k} = {v:.3e} > tolerancia {tol:.1e} en la fila {i} (f = {fr:g} Hz)')
    peor = (0.0, '', -1, float('nan'))
    for c in a.columns:
        if c in faltan or not np.issubdtype(a[c].dtype, np.number):
            continue
        r = np.abs(b[c].to_numpy() - a[c].to_numpy()) / np.maximum(np.abs(a[c].to_numpy()), PISO)
        if np.any(np.isfinite(r)):
            v, i, fr = maximo(r, fa)
            if v > peor[0]:
                peor = (v, c, i, fr)
    res['otras'] = peor
    return res


def correr(script, meta):
    etiqueta = 'comparar_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    env_args = [f'{k}={v}' for k, v in meta.get('variables', {}).items()]
    r = subprocess.run([sys.executable, os.path.join(RAIZ, 'regresion', 'correr.py'), script, etiqueta] + env_args)
    t, n = os.path.dirname(script), os.path.splitext(os.path.basename(script))[0]
    return r.returncode, os.path.join(RAIZ, 'regresion', 'trabajo', t, n, etiqueta)


def comparar_script(script, nueva=None, ejecutar=False):
    t, n = os.path.dirname(script), os.path.splitext(os.path.basename(script))[0]
    dref = os.path.join(RAIZ, 'regresion', 'referencias', t, n)
    ruta_meta = os.path.join(dref, 'meta.json')
    if not os.path.exists(ruta_meta):
        print(f'{script}: no hay referencia en {dref}')
        return 2
    with open(ruta_meta, encoding='utf-8') as fh:
        meta = json.load(fh)
    tol = float(meta['tolerancia'])
    if ejecutar:
        rc, nueva = correr(script, meta)
        if rc != 0:
            print(f'{script}: FALLA (el script terminó con código {rc})')
            return 1
    print(f'\n== {script}  referencia: commit {meta["commit"][:8]}, entorno {meta["hash_entorno"][:12]}, tolerancia {tol:.1e}')
    print(f'   salida nueva: {nueva}')
    ok = True
    for ref in meta['resultados']:
        r = comparar_csv(os.path.join(dref, ref), os.path.join(nueva, ref), tol)
        print(f'   {r["archivo"]} ({r["filas"]} filas)')
        for k, (v, i, fr) in r['metricas'].items():
            print(f'      {k:20s} máx = {v:.3e}  (fila {i}, f = {fr:g} Hz)')
        if r['otras'] and r['otras'][1]:
            v, c, i, fr = r['otras']
            print(f'      [informativo] otras columnas: máx rel = {v:.3e} en "{c}" (fila {i}, f = {fr:g} Hz)')
        for x in r['fallas']:
            print(f'      FALLA: {x}')
        ok = ok and not r['fallas']
    print(f'   RESULTADO: {"PASA" if ok else "FALLA"}')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script', nargs='?')
    ap.add_argument('--nueva'); ap.add_argument('--correr', action='store_true'); ap.add_argument('--todos', action='store_true')
    a = ap.parse_args()
    if a.todos or (a.script and (a.nueva or a.correr)):
        verificar_entorno.aviso_entorno(verificar_entorno.prefijo_de_python(PY_FX), 'PYTHON_FX')
    if a.todos:
        scripts = sorted(os.path.relpath(os.path.dirname(m), os.path.join(RAIZ, 'regresion', 'referencias')) + '.py'
                         for m in glob.glob(os.path.join(RAIZ, 'regresion', 'referencias', '*', '*', 'meta.json')))
        codigos = {s: comparar_script(s, ejecutar=a.correr) for s in scripts}
        print()
        ok, fallas = cruzada_rapido_diagnostico.comprobar(*(os.path.join(RAIZ, 'regresion', 'referencias', 'tarea_3', n)
                                                            for n in ('tarea3_rapido', 'tarea3_diagnostico')))
        for x in fallas:
            print(f'   FALLA: {x}')
        codigos['cruzada rapido/diagnostico (refs)'] = 0 if ok else 1
        print('\n==== RESUMEN ====')
        for s, c in codigos.items():
            print(f'{s:34s} {"PASA" if c == 0 else "FALLA"}')
        return 0 if all(c == 0 for c in codigos.values()) else 1
    if not a.script or (not a.nueva and not a.correr):
        ap.print_help(); return 2
    return comparar_script(a.script, a.nueva, a.correr)


if __name__ == '__main__':
    sys.exit(main())
