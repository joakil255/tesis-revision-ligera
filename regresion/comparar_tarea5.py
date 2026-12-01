#!/usr/bin/env python3
"""Comparador estricto de tarea_5 (refactorización de Tarea_5.py; tarea_5/HOJA_DE_RUTA_REFACTOR.md).

Usos:
    python3 regresion/comparar_tarea5.py piso <pasada_A> <pasada_B> [casos]   piso de ruido A vs B -> regresion/referencias_tarea5/piso_ruido.csv
    python3 regresion/comparar_tarea5.py congelar <pasada> [casos]           copia la pasada como referencia (regresion/referencias_tarea5/<caso>/)
    python3 regresion/comparar_tarea5.py ref <pasada> [casos]                compara una pasada nueva contra las referencias (código 0 = pasa)
    python3 regresion/comparar_tarea5.py ref-dir <dir_ref> <log_ref> <dir_nuevo> <log_nuevo> [--tol-p X --tol-c Y]

Qué compara (salida de una corrida = su carpeta de trabajo + su log):
  1. Nombres de todos los archivos escritos (iguales); md5 de los PNG solo se informa.
  2. TODOS los CSV (resultados, parámetros, tablas de celda de la caché, permeo_validacion.csv), con el mapeo de nombres viejo -> nuevo:
     columnas numéricas: |dif| / max(|ref|, 1e-12) <= tolerancia; celdas de texto: igual "esqueleto" (texto sin números, sin tiempos)
     y números dentro del texto a la misma tolerancia.
  3. Métricas principales en resultados_tarea5*.csv: |R|, fase de R [rad] y A, con la tolerancia principal.
  4. Salida impresa: las líneas de resultado ([F1]..[F5], [E], [F5 datos], [FASE2], [celda], [tabla], ADVERTENCIA, CSV guardados, Resumen, DOFs,
     tabla de la suite) en el mismo orden; se ignoran tiempos, memoria, progreso, mensajes de gmsh y rutas de la carpeta de trabajo.
Tolerancias: principal (|R|, fase, A) = max(1e-10, 10 x piso); demás columnas y números impresos = max(1e-9, 10 x piso).
En números dentro de texto, dos valores con |x| < 1e-10 en ambos lados se consideran iguales (métricas de redondeo como las
identidades de energía de la suite, que varían entre 2.2e-14 y 2.5e-14 entre corridas idénticas); el texto (PASS/FAIL) se compara exacto.
Antes de comparar avisa (sin fallar) si el entorno que corre los casos (PYTHON_FX, el mismo de casos_tarea5.py) no es idéntico a
regresion/entorno_explicito.txt; detalle con  python3 regresion/verificar_entorno.py <prefijo>.
"""
import glob
import hashlib
import json
import os
import re
import shutil
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casos_tarea5 as ct
import verificar_entorno

RAIZ = ct.RAIZ
DREF = os.path.join(RAIZ, 'regresion', 'referencias_tarea5')
PISO_DIV = 1e-12
CERO_TEXTO = 1e-10   # en números dentro de texto (líneas impresas, parámetros, tabla de la suite): |x| < 1e-10 en ambos lados = iguales
NUM = re.compile(r'[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?')
TIEMPO = re.compile(r'\(\s*\d+(?:\.\d+)?\s*s\)|\d+(?:\.\d+)?\s*min\b|\d+(?:\.\d+)?\s*s\b')

# ---------------------------------------------------------------- nombres (Etapa 3: viejo -> nuevo)
U_NOM = {'rho0': 'kg/m^3', 'c0': 'm/s', 'phi': '-', 'gamma': '-', 'P_0': 'Pa', 'eta_aire': 'Pa.s', 'kappa': 'W/(m.K)', 'c_p': 'J/(kg.K)'}


def col_nueva(c):
    if c == 'f_Hz':
        return 'f [Hz]'
    if re.fullmatch(r'p_mic[12]_(Re|Im|abs)', c):
        return c + ' [Pa]'
    if re.fullmatch(r'(H12|R)_(Re|Im|abs)', c):
        return c + ' [-]'
    return c


def param_nuevo(k):
    m = re.fullmatch(r'(.+) \(nominal\)', k)
    return f'{k} [{U_NOM[m.group(1)]}]' if m and m.group(1) in U_NOM else k


def buscar_col(df, c):
    for n in (c, col_nueva(c)):
        if n in df.columns:
            return n
    return None


# ---------------------------------------------------------------- utilidades
def md5(ruta):
    with open(ruta, 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def archivos(d):
    return sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs)


def esqueleto(texto):
    """(texto sin números, lista de números) de una celda o línea, sin tiempos."""
    t = TIEMPO.sub('<t>', str(texto))
    t = ' '.join(t.split())        # espacios: el relleno de las tablas impresas cambia con el ancho de los tiempos
    return NUM.sub('#', t), [float(x) for x in NUM.findall(t)]


def comparar_texto(a, b, tol):
    ea, na = esqueleto(a); eb, nb = esqueleto(b)
    if ea != eb or len(na) != len(nb):
        return float('inf')
    if not na:
        return 0.0
    na, nb = np.array(na), np.array(nb)
    r = np.abs(nb - na) / np.maximum(np.abs(na), PISO_DIV)
    r[(np.abs(na) < CERO_TEXTO) & (np.abs(nb) < CERO_TEXTO)] = 0.0   # ambos al nivel del redondeo de máquina ("~0")
    return float(np.max(r))


def lineas_resultado(ruta_log):
    """Líneas de resultado del log de correr.py, sin cabecera, tiempos, progreso, gmsh ni rutas."""
    txt = open(ruta_log, encoding='utf-8', errors='replace').read()
    cwd = re.search(r'^# cwd: (.*)$', txt, flags=re.M).group(1)
    cuerpo = txt.split('\n#\n', 1)[1].split('\n# ===== RESUMEN =====')[0]
    out = []
    for ln in cuerpo.split('\n'):
        s = ln.rstrip()
        if not s.strip():
            continue
        if re.match(r'^(Info|Warning|WARNING!|There (is|are)|Option left|\s*\[\d+/\d+\]|\[[^\]]+\] \[\d+/\d+\])', s.strip()):
            continue
        if any(x in s for x in ('[memoria]', 'Tiempo del barrido', 'ensambladas en')):
            continue
        out.append(s.replace(cwd, '<CWD>'))
    return out


# ---------------------------------------------------------------- comparación de una corrida
def comparar(dir_ref, log_ref, dir_new, log_new, tol_p, tol_c):
    """Devuelve (fallas, informe, metricas) donde metricas = {'principal': máx, 'columnas': máx, 'impreso': máx}."""
    fallas, inf = [], []
    met = {'principal': 0.0, 'columnas': 0.0, 'impreso': 0.0}
    fa, fb = archivos(dir_ref), archivos(dir_new)
    if fa != fb:
        fallas.append(f'archivos distintos: solo en ref {sorted(set(fa) - set(fb))}, solo en nueva {sorted(set(fb) - set(fa))}')
    pngs = [f for f in fa if f.endswith('.png') and f in fb]
    distintos = [f for f in pngs if md5(os.path.join(dir_ref, f)) != md5(os.path.join(dir_new, f))]
    inf.append(f'archivos: {len(fa)}; PNG idénticos (md5): {len(pngs) - len(distintos)}/{len(pngs)} [informativo]')
    for rel in [f for f in fa if f.endswith('.csv') and f in fb]:
        a, b = pd.read_csv(os.path.join(dir_ref, rel)), pd.read_csv(os.path.join(dir_new, rel))
        if len(a) != len(b):
            fallas.append(f'{rel}: {len(a)} vs {len(b)} filas'); continue
        es_param = list(a.columns) == ['parametro', 'valor']
        if es_param:
            va = {param_nuevo(k): v for k, v in zip(a['parametro'], a['valor'])}
            vb = {param_nuevo(k): v for k, v in zip(b['parametro'], b['valor'])}   # mismo mapeo en los dos lados
            if set(va) != set(vb):
                fallas.append(f'{rel}: parámetros distintos {sorted(set(va) ^ set(vb))}')
            peor = max([comparar_texto(va[k], vb[k], tol_c) for k in va if k in vb] or [0.0])
            met['columnas'] = max(met['columnas'], peor)
            if peor > tol_c:
                malos = [k for k in va if k in vb and comparar_texto(va[k], vb[k], tol_c) > tol_c]
                fallas.append(f'{rel}: valores de parámetros distintos {malos}')
            continue
        peor, cpeor, fila = 0.0, '', -1
        for c in a.columns:
            cn = buscar_col(b, c)
            if cn is None:
                fallas.append(f'{rel}: falta la columna "{c}"'); continue
            xa, xb = a[c], b[cn]
            if pd.api.types.is_numeric_dtype(xa) and pd.api.types.is_numeric_dtype(xb):
                r = np.abs(xb.to_numpy() - xa.to_numpy()) / np.maximum(np.abs(xa.to_numpy()), PISO_DIV)
                r = np.where(np.isnan(xa.to_numpy()) & np.isnan(xb.to_numpy()), 0.0, r)
            else:
                r = np.array([comparar_texto(x, y, tol_c) for x, y in zip(xa, xb)])
            if len(r) and np.nanmax(r) > peor:
                peor, cpeor, fila = float(np.nanmax(r)), c, int(np.nanargmax(r))
        extra = [c for c in b.columns if c not in {buscar_col(b, x) for x in a.columns}]
        met['columnas'] = max(met['columnas'], peor)
        if peor > tol_c:
            fallas.append(f'{rel}: columna "{cpeor}" máx rel = {peor:.3e} > {tol_c:.1e} en la fila {fila}')
        inf.append(f'{rel}: {len(a)} filas, {len(a.columns)} columnas; máx rel = {peor:.3e} ({cpeor or "-"})'
                   + (f'; columnas nuevas: {extra}' if extra else ''))
        if os.path.basename(rel).startswith('resultados_tarea5'):
            f = a[buscar_col(a, 'f_Hz')].to_numpy()
            Ra = a[buscar_col(a, 'R_Re')].to_numpy() + 1j * a[buscar_col(a, 'R_Im')].to_numpy()
            Rb = b[buscar_col(b, 'R_Re')].to_numpy() + 1j * b[buscar_col(b, 'R_Im')].to_numpy()
            Aa, Ab = a['A [-]'].to_numpy(), b['A [-]'].to_numpy()
            d = np.angle(Rb) - np.angle(Ra)
            m = {'|R| (rel)': np.abs(np.abs(Rb) - np.abs(Ra)) / np.maximum(np.abs(Ra), PISO_DIV),
                 'fase R [rad]': np.abs((d + np.pi) % (2 * np.pi) - np.pi),
                 'A (rel)': np.abs(Ab - Aa) / np.maximum(np.abs(Aa), PISO_DIV)}
            for k, v in m.items():
                i = int(np.argmax(v)); met['principal'] = max(met['principal'], float(v[i]))
                inf.append(f'   {k:13s} máx = {v[i]:.3e} (fila {i}, f = {f[i]:g} Hz)')
                if v[i] > tol_p:
                    fallas.append(f'{rel}: {k} = {v[i]:.3e} > {tol_p:.1e} en la fila {i} (f = {f[i]:g} Hz)')
    la, lb = lineas_resultado(log_ref), lineas_resultado(log_new)
    if len(la) != len(lb):
        fallas.append(f'salida impresa: {len(la)} vs {len(lb)} líneas de resultado')
    peor_l, malas = 0.0, []
    for i, (x, y) in enumerate(zip(la, lb)):
        r = comparar_texto(x, y, tol_c)
        peor_l = max(peor_l, r)
        if r > tol_c:
            malas.append((i, x, y))
    met['impreso'] = peor_l
    for i, x, y in malas[:5]:
        fallas.append(f'línea impresa {i} distinta:\n        ref:   {x}\n        nueva: {y}')
    inf.append(f'salida impresa: {len(la)} líneas de resultado; máx rel en números = {peor_l:.3e}')
    return fallas, inf, met


def codigo_salida(log):
    m = re.search(r'^# codigo_salida: (-?\d+)', open(log, encoding='utf-8').read(), flags=re.M)
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------- modos
def modo_piso(pa, pb, casos):
    filas = []
    for c in casos:
        fa, inf, met = comparar(ct.dir_trabajo(pa, c), ct.ruta_log(pa, c), ct.dir_trabajo(pb, c), ct.ruta_log(pb, c), float('inf'), float('inf'))
        print(f'\n== {c} ({pa} vs {pb})'); [print('   ' + x) for x in inf]; [print('   FALLA estructural: ' + x) for x in fa]
        filas.append({'caso': c, 'pasadas': f'{pa}|{pb}', 'piso_principal [-]': met['principal'], 'piso_columnas [-]': met['columnas'],
                      'piso_impreso [-]': met['impreso'], 'diferencias_estructurales': len(fa),
                      'tol_principal [-]': max(1e-10, 10 * met['principal']), 'tol_columnas [-]': max(1e-9, 10 * max(met['columnas'], met['impreso']))})
    os.makedirs(DREF, exist_ok=True)
    ruta = os.path.join(DREF, 'piso_ruido.csv')
    previo = pd.read_csv(ruta) if os.path.exists(ruta) else pd.DataFrame()
    nuevo = pd.DataFrame(filas)
    if len(previo):
        previo = previo[~previo['caso'].isin(nuevo['caso'])]
    orden = {c: i for i, c in enumerate(ct.CASOS)}
    pd.concat([previo, nuevo]).sort_values('caso', key=lambda s: s.map(orden)).to_csv(ruta, index=False)
    print('\n' + nuevo.to_string(index=False))
    return 0 if all(f['diferencias_estructurales'] == 0 for f in filas) else 1


def modo_congelar(pasada, casos):
    piso = pd.read_csv(os.path.join(DREF, 'piso_ruido.csv')).set_index('caso')
    commit = os.popen(f'git -C {RAIZ} rev-parse HEAD').read().strip()
    hash_ent = re.search(r'([0-9a-f]{64})', open(os.path.join(RAIZ, 'regresion', 'entorno.txt'), encoding='utf-8').read()).group(1)
    for c in casos:
        src, log = ct.dir_trabajo(pasada, c), ct.ruta_log(pasada, c)
        if not ct.terminado(c, open(log, encoding='utf-8').read()):
            raise SystemExit(f'{c}: la pasada {pasada} no terminó')
        dst = os.path.join(DREF, c)
        shutil.rmtree(os.path.join(dst, 'salida'), ignore_errors=True)        # cache_tablas/ (caché fija) se conserva
        os.makedirs(dst, exist_ok=True)
        shutil.copytree(src, os.path.join(dst, 'salida'), ignore=shutil.ignore_patterns('*.msh', '*.png', '*.h5', '*.xdmf', '*.bp'))
        modo_cache = 'fija' if os.path.isdir(src + '_cache_fija') else ('no aplica' if c == 'C11' else 'vacia')
        # los nombres y md5 de los archivos no copiados (malla, figuras) quedan en meta.json para comparar la lista de archivos
        script = ct.CASOS[c][0]
        meta = {'caso': c, 'descripcion': ct.CASOS[c][3], 'script': script, 'variables': ct.CASOS[c][1], 'argumentos': ct.CASOS[c][2],
                'pasada_origen': pasada, 'cache': modo_cache, 'codigo_salida': codigo_salida(log), 'commit': commit, 'md5_script': md5(os.path.join(RAIZ, script)), 'hash_entorno': hash_ent,
                'archivos': archivos(src), 'md5_png': {f: md5(os.path.join(src, f)) for f in archivos(src) if f.endswith('.png')},
                'tol_principal': float(piso.loc[c, 'tol_principal [-]']), 'tol_columnas': float(piso.loc[c, 'tol_columnas [-]']),
                'piso': {k: float(piso.loc[c, k]) for k in ('piso_principal [-]', 'piso_columnas [-]', 'piso_impreso [-]')},
                'tiempo_s': float(re.search(r'# tiempo_s: ([0-9.]+)', open(log, encoding='utf-8').read()).group(1))}
        shutil.copy2(log, os.path.join(dst, 'corrida.log'))
        with open(os.path.join(dst, 'meta.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, indent=2, ensure_ascii=False)
        print(f'{c}: referencia congelada desde {pasada} ({len(meta["archivos"])} archivos, tol {meta["tol_principal"]:.0e} / {meta["tol_columnas"]:.0e})')
    return 0


def modo_ref(pasada, casos):
    resumen = {}
    for c in casos:
        dref = os.path.join(DREF, c)
        meta = json.load(open(os.path.join(dref, 'meta.json'), encoding='utf-8'))
        log = ct.ruta_log(pasada, c)
        rc = codigo_salida(log) if os.path.exists(log) else None
        print(f'\n== {c} ({meta["descripcion"]}) — {pasada} vs referencia {meta["pasada_origen"]} @ {meta["commit"][:8]}')
        if rc != meta['codigo_salida']:
            print(f'   FALLA: la corrida terminó con código {rc} (referencia: {meta["codigo_salida"]})'); resumen[c] = False; continue
        dnew = ct.dir_trabajo(pasada, c)
        fallas, inf, met = comparar(os.path.join(dref, 'salida'), os.path.join(dref, 'corrida.log'), dnew, log, meta['tol_principal'], meta['tol_columnas'])
        # lista completa de archivos (incluidos los no copiados a la referencia)
        if archivos(dnew) != meta['archivos']:
            fallas = [x for x in fallas if not x.startswith('archivos distintos')]
            fallas.append(f'archivos distintos de la referencia: faltan {sorted(set(meta["archivos"]) - set(archivos(dnew)))}, '
                          f'sobran {sorted(set(archivos(dnew)) - set(meta["archivos"]))}')
        else:
            fallas = [x for x in fallas if not x.startswith('archivos distintos')]
            igual_png = sum(md5(os.path.join(dnew, f)) == h for f, h in meta['md5_png'].items())
            inf.insert(0, f'archivos: {len(meta["archivos"])} (iguales a la referencia); PNG idénticos (md5): {igual_png}/{len(meta["md5_png"])} [informativo]')
        [print('   ' + x) for x in inf if not x.startswith('archivos: ') or 'referencia' in x]
        [print('   FALLA: ' + x) for x in fallas]
        resumen[c] = not fallas
        print(f'   RESULTADO: {"PASA" if not fallas else "FALLA"}')
    print('\n==== RESUMEN ====')
    for c, ok in resumen.items():
        print(f'{c:4s} {"PASA" if ok else "FALLA"}')
    return 0 if all(resumen.values()) else 1


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return 2
    if a[0] in ('piso', 'congelar', 'ref', 'ref-dir'):
        py_fx = os.environ.get('PYTHON_FX', '/tmp/claude-0/mm/envs/fx_desde_yml/bin/python')   # el mismo que usa casos_tarea5.py
        verificar_entorno.aviso_entorno(verificar_entorno.prefijo_de_python(py_fx), 'PYTHON_FX')
    if a[0] == 'piso':
        return modo_piso(a[1], a[2], a[3:] or list(ct.CASOS))
    if a[0] == 'congelar':
        return modo_congelar(a[1], a[2:] or list(ct.CASOS))
    if a[0] == 'ref':
        return modo_ref(a[1], a[2:] or list(ct.CASOS))
    if a[0] == 'ref-dir':
        tp = float(a[a.index('--tol-p') + 1]) if '--tol-p' in a else 1e-10
        tc = float(a[a.index('--tol-c') + 1]) if '--tol-c' in a else 1e-9
        fallas, inf, _ = comparar(a[1], a[2], a[3], a[4], tp, tc)
        [print('   ' + x) for x in inf]; [print('   FALLA: ' + x) for x in fallas]
        print('RESULTADO:', 'PASA' if not fallas else 'FALLA')
        return 0 if not fallas else 1
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main())
