#!/usr/bin/env python3
"""Tabla única de la forma x (canales en x) frente a la isótropa: TABLA_FORMA_X.csv y TABLA_FORMA_X.md.

No calcula nada con FEM y no copia ninguna cifra a mano. Lee:
  - anisotropo/tabla_picos.csv   (P14, 10 picos)
  - anisotropo2/tabla_picos2.csv (P15, 44 filas)
  - p7/corridas/B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json y B_M9_x_zoom/... (P7, Diseño B)
y, para enlazar cada fila con el índice, las filas de `indice_verificar.py` (lista FILAS; se importa sin correr su main).

Qué hace:
  1. Una fila por pico o caso, con id FX-n (orden: escala, celda, caso, eta_p, frecuencia).
  2. Archivo de origen de cada lado: el CSV de resultados (fuera de cache/) que contiene la muestra (f, A) del pico,
     con |Δf| ≤ 1e-6·f y |ΔA| ≤ 5e-6 (las tablas guardan 6 cifras); si hay varios, el de paso de frecuencia más fino.
  3. Escala y eta_p: de la línea de variables del `corrida.log` del origen (PERMEO_ESCALA, PERMEO_ETA_P; sin la
     variable: 1 y 0). Celda: convención de nombres de P14/P15 (`_wm_` en el caso = celda WM; si no, celda JFM).
  4. Estado: una fila de P14 cuyo lado x está enlazado directamente a una fila histórica del índice se marca con el
     mismo texto del índice («histórica (superada por …)»). La fila vigente que la reemplaza dice a cuál sustituye.
  5. Comprobación: cada fila ANI-*, ANI2-* y P7-B* del índice que se puede leer de esta tabla se recalcula con los
     valores de la tabla y se compara con la cifra escrita (misma función `comparar` del índice). Si alguna DISCREPA,
     o si alguna de ANI2-1 a ANI2-14 no se puede leer de la tabla, el script termina con código 1 y no escribe nada.

Uso (desde cualquier carpeta, con el Python del entorno de regresión):
    /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/tabla_forma_x.py
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, '..', '..'))
F3 = 'tarea_5/resultados_fase3'
sys.path.insert(0, AQUI)
import indice_verificar as ivf  # noqa: E402  (solo define FILAS y funciones; main() está protegido)

TP = f'{F3}/anisotropo/tabla_picos.csv'
TP2 = f'{F3}/anisotropo2/tabla_picos2.csv'
JSON_P7 = {'M6': f'{F3}/p7/corridas/B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json',
           'M9': f'{F3}/p7/corridas/B_M9_x_zoom/comparacion_x_vs_iso_con_zoom.json'}
ANI2_OBLIGATORIAS = [f'ANI2-{i}' for i in range(1, 15)] + ['ANI2-7b']
COLS_X = {'A_x', 'f_x', 'dA_pico', 'df_rel', 'A_pico_b', 'f_pico_b', 'dA_pico', 'df_pico_rel'}


def r(ruta):
    return os.path.join(RAIZ, ruta)


def rel(ruta_abs):
    return os.path.relpath(ruta_abs, RAIZ)


# ---------------------------------------------------------------- índice: enlaces por fila de origen
def hojas(spec):
    """Hojas de lectura de una especificación del índice: ('celda2', ruta, filtro, col) o ('json', ruta, clave)."""
    if not isinstance(spec, tuple) or not spec:
        return []
    op = spec[0]
    if op == 'celda2':
        return [('celda2', spec[1], tuple(sorted(spec[2].items())), spec[3])]
    if op == 'json':
        return [('json', spec[1], spec[2])]
    if op == 'max_filas_json':
        return [('json', ruta, spec[2]) for ruta in spec[1]]
    out = []
    for a in spec[1:]:
        if isinstance(a, list):
            for s in a:
                out += hojas(s)
        elif isinstance(a, tuple):
            out += hojas(a)
    return out


FILAS = {f['id']: f for f in ivf.FILAS}
ENLACES = []  # (id, directo, clave_de_fila, columna)
for f in ivf.FILAS:
    if f['id'].startswith('FX-'):  # filas FX del índice (salen de esta misma tabla): no son un origen
        continue
    hs = hojas(f['origen'])
    for h in hs:
        if h[0] == 'celda2':
            clave = (h[1], dict(h[2]).get('caso'), dict(h[2]).get('pico'))
            ENLACES.append((f['id'], len(hs) == 1, clave, h[3]))
        else:
            ENLACES.append((f['id'], len(hs) == 1, (h[1], None, None), h[2]))


def enlaces_de(clave):
    dire = [(i, c) for i, d, k, c in ENLACES if d and k == clave]
    agre = sorted({i for i, d, k, c in ENLACES if not d and k == clave})
    return dire, agre


# ---------------------------------------------------------------- origen: CSV que contiene la muestra del pico
_INDICE_CSV = None


def indice_csv():
    global _INDICE_CSV
    if _INDICE_CSV is None:
        _INDICE_CSV = []
        for p in sorted(glob.glob(r(f'{F3}/**/resultados_tarea5_*.csv'), recursive=True)):
            if f'{os.sep}cache{os.sep}' in p:
                continue
            d = pd.read_csv(p, usecols=['f [Hz]', 'A [-]'])
            f = d['f [Hz]'].values
            paso = float(np.min(np.diff(f))) if len(f) > 1 else math.inf
            _INDICE_CSV.append((p, f, d['A [-]'].values, paso, f[-1] - f[0]))
    return _INDICE_CSV


def es_x(ruta_abs):
    carpeta = rel(ruta_abs).split(os.sep)
    return any(re.search(r'_x(_|$)', c) for c in carpeta) and ('anisotropo' in carpeta or 'anisotropo2' in carpeta)


def buscar_origen(f0, a0, lado, preferir):
    if f0 is None or a0 is None or math.isnan(f0) or math.isnan(a0):
        return None, 0
    cand = []
    for p, f, a, paso, span in indice_csv():
        if es_x(p) != (lado == 'x'):
            continue
        m = (np.abs(f - f0) <= 1e-6 * abs(f0)) & (np.abs(a - a0) <= 5e-6)
        if m.any():
            pref = 0 if f'{os.sep}{preferir}{os.sep}' in p else 1
            cand.append((paso, pref, span, p))
    if not cand:
        return None, 0
    cand.sort()
    return cand[0][3], len(cand)


def variables_log(ruta_csv):
    """Escala y eta_p de la línea de variables del corrida.log de la carpeta del CSV (o de su carpeta madre)."""
    for carpeta in (os.path.dirname(ruta_csv), os.path.dirname(os.path.dirname(ruta_csv))):
        log = os.path.join(carpeta, 'corrida.log')
        if os.path.exists(log):
            with open(log, encoding='utf-8', errors='replace') as fh:
                cab = fh.read(4000)
            esc = re.search(r'PERMEO_ESCALA=(\S+)', cab)
            eta = re.search(r'PERMEO_ETA_P=(\S+)', cab)
            return (float(esc.group(1)) if esc else 1.0), (float(eta.group(1)) if eta else 0.0), rel(log)
    return None, None, None


# ---------------------------------------------------------------- filas
def num(v):
    try:
        x = float(v)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def observacion(pico, fi, fx):
    obs = []
    if fi is None and fx is not None:
        obs.append('aparece en x (sin pico iso)')
    if fx is None and fi is not None:
        obs.append('desaparece en x')
    if '2.º máximo' in pico:
        obs.append('en x la banda se parte en dos máximos: este es el 2.º')
    if 'máximo de la banda' in pico or 'máximo del grupo' in pico:
        obs.append('compara el máximo de banda de cada forma (pueden ser picos distintos)')
    if re.search(r'\(x: [\d.]+ Hz\)', pico):
        obs.append('pareja iso ↔ x elegida por cercanía en frecuencia')
    if 'máximo nuevo' in pico:
        obs.append('máximo bajo las ventanas de P14 (hallazgo de P15)')
    return obs


def fila_tabla(fuente, ruta_tabla, d):
    pico = str(d['pico'])
    fi, ai, fx, ax = num(d.get('f_iso')), num(d.get('A_iso')), num(d.get('f_x')), num(d.get('A_x'))
    pref = 'anisotropo2' if fuente == 'P15' else 'anisotropo'
    oi, ni = buscar_origen(fi, ai, 'iso', pref)
    ox, nx = buscar_origen(fx, ax, 'x', pref)
    esc, eta, log = variables_log(ox or oi) if (ox or oi) else (None, None, None)
    m = re.search(r'eta_p = ([\d.]+)', pico)
    if m and eta is not None and abs(float(m.group(1)) - eta) > 1e-12:
        raise SystemExit(f'ERROR: {d["caso"]} / {pico}: eta_p del log ({eta}) distinto del rótulo')
    clave = (ruta_tabla, str(d['caso']), pico)
    return dict(fuente=fuente, caso=str(d['caso']), celda='WM' if '_wm_' in str(d['caso']) else 'JFM', escala=esc,
                eta_p=eta, pico=pico, f_iso=fi, A_iso=ai, f_x=fx, A_x=ax, dA=num(d.get('dA_pico')),
                df_f=num(d.get('df_rel')), estado_iso=d.get('estado_iso') if ai is not None else None,
                estado_x=d.get('estado_x') if ax is not None else None,
                origen_tabla=ruta_tabla, origen_iso=rel(oi) if oi else None, origen_x=rel(ox) if ox else None,
                n_cand_iso=ni, n_cand_x=nx, log_variables=log, _clave=clave)


def fila_p7(nombre, ruta_json):
    with open(r(ruta_json), encoding='utf-8') as fh:
        j = json.load(fh)
    base = os.path.dirname(os.path.dirname(r(ruta_json)))
    oi = ' + '.join(rel(os.path.join(base, p)) for p in j['a'].split('+'))
    ox = ' + '.join(rel(os.path.join(base, p)) for p in j['b'].split('+'))
    esc, eta, log = variables_log(os.path.join(base, j['b'].split('+')[-1]))
    return dict(fuente='P7', caso=f'{nombre} (P7, Diseño B)', celda='JFM', escala=esc, eta_p=eta,
                pico=f'pico de {nombre} (banda {j["banda_pico"][0]:g}–{j["banda_pico"][1]:g} Hz)',
                # el json guarda |ΔA| y |Δf|/f (comparar_p7.py: abs(pb − pa_)); aquí van con signo, de A_pico y f_pico
                f_iso=j['f_pico_a'], A_iso=j['A_pico_a'], f_x=j['f_pico_b'], A_x=j['A_pico_b'],
                dA=j['A_pico_b'] - j['A_pico_a'], df_f=(j['f_pico_b'] - j['f_pico_a']) / j['f_pico_a'],
                _obs_p7=['el json de P7 guarda |ΔA| y |Δf|/f; aquí con signo, calculados de A_pico y f_pico',
                         'f del pico fuera de la rejilla de 0.5 Hz: es el máximo refinado por `p7/comparar_p7.py` (pico()); '
                         'P7 no aplicó el criterio de los vecinos al lado x'],
                estado_iso=None, estado_x=None, origen_tabla=ruta_json, origen_iso=oi,
                origen_x=ox, n_cand_iso=1, n_cand_x=1, log_variables=log, _clave=(ruta_json, None, None))


def construir():
    filas = []
    for fuente, ruta in (('P14', TP), ('P15', TP2)):
        for _, d in pd.read_csv(r(ruta), dtype=str).iterrows():
            filas.append(fila_tabla(fuente, ruta, d.to_dict()))
    for nombre, ruta in JSON_P7.items():
        filas.append(fila_p7(nombre, ruta))
    # enlaces con el índice, estado y etiquetas
    for f in filas:
        dire, agre = enlaces_de(f['_clave'])
        ids_dir = sorted({i for i, _ in dire}, key=lambda s: (s.split('-')[0], s))
        f['ids_indice'] = ', '.join(ids_dir) if ids_dir else '—'
        f['ids_agregados'] = ', '.join(agre) if agre else '—'
        hist = [i for i, c in dire if c in COLS_X and FILAS[i]['estado'].startswith('histórica')]
        f['estado'] = FILAS[hist[0]]['estado'] if hist else 'vigente'
        if f['fuente'] == 'P7' and f['ids_indice'] != '—':  # estado iso de P7: el que da el índice (P7-B5)
            res = [FILAS[i]['resuelto'] for i, c in dire if c == 'A_pico_a' and FILAS[i]['resuelto'] != '—']
            f['estado_iso'] = res[0] if res else None
        e = f['eta_p'] or 0.0
        f['etiqueta_iso'] = None if f['A_iso'] is None else ('VERIFICADO' if e == 0 else 'SUPUESTO eta_p')
        f['etiqueta_x'] = None if f['A_x'] is None else ('SUPUESTO D3' if e == 0 else 'SUPUESTO D3 y eta_p')
        obs = observacion(f['pico'], f['f_iso'], f['f_x']) + f.pop('_obs_p7', [])
        for i, c in dire:  # filas del índice que esta fila reemplaza
            for v in ivf.FILAS:
                if re.search(rf'superada por {re.escape(i)}(\W|$)', v['estado']):
                    obs.append(f'lado {"x" if c in COLS_X else "iso"}: sustituye a {v["id"]} ({v["cifra"]}, `{v["doc"]}`)')
        if hist:
            vig_iso = sorted({i for i, c in dire if c not in COLS_X and FILAS[i]['estado'] == 'vigente'})
            if vig_iso:
                obs.append(f'el lado iso sigue vigente ({", ".join(vig_iso)})')
        f['_obs'] = obs
    # orden e ids
    filas.sort(key=lambda f: (-(f['escala'] or 0), f['celda'], f['caso'], f['eta_p'] or 0,
                              f['f_x'] if f['f_x'] is not None else f['f_iso'], f['fuente']))
    for n, f in enumerate(filas, 1):
        f['id'] = f'FX-{n}'
    por_id = {i.strip(): f['id'] for f in filas for i in f['ids_indice'].split(',')}
    for f in filas:
        if f['estado'] != 'vigente':
            m = re.search(r'superada por ([A-Z0-9]+-\w+)', f['estado'])
            if m and m.group(1) in por_id:
                f['_obs'].append(f'fila vigente: {por_id[m.group(1)]}')
        f['observacion'] = '; '.join(dict.fromkeys(f['_obs'])) or '—'
    return filas


# ---------------------------------------------------------------- comprobación contra el índice
def comprobar(filas):
    por_clave = {f['_clave']: f for f in filas}
    mapa = {'A_iso': 'A_iso', 'A_x': 'A_x', 'f_iso': 'f_iso', 'f_x': 'f_x', 'dA_pico': 'dA', 'df_rel': 'df_f',
            'A_pico_a': 'A_iso', 'A_pico_b': 'A_x', 'f_pico_a': 'f_iso', 'f_pico_b': 'f_x', 'df_pico_rel': 'df_f'}

    def celda2(ruta, filtro, col):
        f = por_clave.get((ruta, filtro.get('caso'), filtro.get('pico')))
        if f is None or col not in mapa or f[mapa[col]] is None:
            raise KeyError(f'{ruta} {filtro} {col}: no está en la tabla')
        return float(f[mapa[col]])

    def json_(ruta, clave):
        f = por_clave.get((ruta, None, None))
        if f is None or clave not in mapa:
            raise KeyError(f'{ruta} [{clave}]: no está en la tabla')
        return float(f[mapa[clave]])

    ops = dict(ivf.OPS)
    combinadores = {'max_de', 'min_de', 'abs', 'por', 'dif', 'pct', 'factor', 'escala'}

    def fuera_de_la_tabla(nombre):
        def _f(*a, **k):
            raise KeyError(f'lee con «{nombre}» un archivo que no es de esta tabla')
        return _f

    for nombre in ops:  # todo lector que no sea de esta tabla da NO_APLICA (no se lee el archivo real)
        if nombre not in combinadores:
            ivf.OPS[nombre] = fuera_de_la_tabla(nombre)
    ivf.OPS['celda2'], ivf.OPS['json'] = celda2, json_
    ivf.OPS['max_filas_json'] = lambda rutas, clave: max(json_(x, clave) for x in rutas)
    res, errores = [], []
    try:
        for v in ivf.FILAS:
            if not re.match(r'(ANI2?-|P7-B)\d', v['id']):
                continue
            try:
                valor = ivf.leer(v['origen'])
            except KeyError as e:
                res.append((v['id'], v['cifra'], None, 'NO_APLICA', str(e)))
                if v['id'] in ANI2_OBLIGATORIAS:
                    errores.append(f'{v["id"]}: no se puede leer de la tabla ({e})')
                continue
            est = ivf.comparar(v['cifra'], valor, v.get('sup', False))
            res.append((v['id'], v['cifra'], valor, est, ''))
            if est == 'DISCREPA':
                errores.append(f'{v["id"]}: escrita {v["cifra"]}, tabla {valor:.6g}')
    finally:
        ivf.OPS.clear()
        ivf.OPS.update(ops)
    faltan = [i for i in ANI2_OBLIGATORIAS if i in FILAS and i not in {x[0] for x in res if x[3] != 'NO_APLICA'}]
    errores += [f'{i}: no comprobada' for i in faltan if not any(e.startswith(i + ':') for e in errores)]
    return res, errores


# ---------------------------------------------------------------- salida
COLS = ['id', 'fuente', 'caso', 'celda', 'escala', 'eta_p', 'pico', 'f_iso', 'A_iso', 'f_x', 'A_x', 'dA', 'df_f',
        'estado_iso', 'estado_x', 'etiqueta_iso', 'etiqueta_x', 'estado', 'ids_indice', 'ids_agregados', 'observacion',
        'origen_tabla', 'origen_iso', 'origen_x', 'n_cand_iso', 'n_cand_x', 'log_variables']


def fmt(v, d):
    return '—' if v is None else f'{v:.{d}f}'


def g(v):
    return '—' if v is None else f'{v:g}'


def lado(a, f, est, df=4):
    if a is None:
        return '—'
    return f'{a:.{df}f} ({f:g} Hz){", " + est if est else ""}'


CABECERA = """# Tabla única de la forma x frente a la isótropa (TABLA_FORMA_X)

Generada por `tabla_forma_x.py` (no editar a mano; se regenera con el comando del final de esta cabecera). Reúne en una sola
tabla los picos de P14 (`anisotropo/tabla_picos.csv`), P15 (`anisotropo2/tabla_picos2.csv`) y P7 Diseño B
(`p7/corridas/B_M6_x_zoom` y `B_M9_x_zoom`). Ninguna cifra se copió a mano y no se calculó nada con FEM.

## Qué es la forma x

- **Forma isótropa** (la de `tarea_5/Tarea_5.py`, que sigue siendo isótropa por defecto): la columna permeo-elástica usa la
  densidad equivalente de la celda en las tres direcciones (`KpP = ∫ grad p · grad q`).
- **Forma x** (canales en x): la matriz de la columna se reemplaza por (ρ0/ρ_g) ∂x p ∂x q, es decir, densidad diag(ρ_g, ∞, ∞):
  el fluido solo se mueve a lo largo de x. La celda se calcula como un poro axisimétrico de pared rígida, que da la densidad solo
  para el flujo a lo largo de su eje; por eso la forma que la representa es la x (`anisotropo/RESULTADOS_ANISO.md` §5).
  Herramienta: `p7/tubo_anisotropo.py` (sin editar), lanzada por `anisotropo/aniso.py` (P14) y `anisotropo2/aniso2.py` (P15).
  Desde el PROMPT Z la misma forma está disponible dentro de `tarea_5/Tarea_5.py` con `PERMEO_ANISO=x` (equivalente a `tubo_anisotropo.py --forma x`
  con max|Δ| ≤ 1e-10; regresión C12 a C14).
- **Decisión del usuario (2026-11-22):** la forma x es la **base** de la tesis y la isótropa es la **comparación**.

## Supuestos y alcance

- **Orientación D3 [SUPUESTO].** Que los canales estén alineados con x (el eje del tubo) es una decisión del usuario, no una
  medición. Por eso todo el lado x lleva la etiqueta «SUPUESTO D3».
- **eta_p [SUPUESTO]** donde no es 0: no hay un eta_p medido ni citable para PEI ni para wm_polimida (`INDICE_TESIS.md` §5.4
  ítem 2). Esas filas llevan «SUPUESTO eta_p» también en el lado iso.
- **F5 en AVISO a escala 1 y 0.1.** A escala 1, F5 1/3 y 2/3 dan AVISO; a escala 0.1, F5 2/3 (`INDICE_TESIS.md` §5.4 ítem 3, filas
  T5-F5-3 y T5-F5-6). Solo la escala 0.05 cumple los dos. Las diferencias iso frente a x a escala 1 y 0.1 dicen cuánto pesa la
  orientación **dentro del modelo homogeneizado**, fuera de su rango de validez; no son una predicción del material real.

## Criterio de «resuelto» y «cota»

- P14 y P15 (`anisotropo/tabla_aniso.py`, `anisotropo2/tabla_aniso2.py`): máximo de A en la rejilla de la ventana más fina del
  pico; **resuelto** si los dos puntos vecinos difieren de él menos de **1.5 %**; si no, **cota** (inferior, ≥). Los zooms llegan
  hasta un paso de **0.002 Hz**. Los picos agudos de 713 Hz de la celda WM siguen siendo cota a ese paso.
- P7: el máximo lo da `p7/comparar_p7.py` (`pico()`, refinado entre muestras; por eso su frecuencia no cae en la rejilla) sobre la
  unión de la rejilla de 100 f y el zoom de 0.5 Hz. El estado del lado iso es el que da el índice (P7-B5); P7 no aplicó el criterio
  de los vecinos al lado x, así que ese estado queda en «—».

## Cómo leer las columnas

- **celda**: convención de nombres de P14 y P15 (`_wm_` en el caso = celda WM, con D2; si no, celda JFM). **escala** y **eta_p**:
  de la línea de variables del `corrida.log` del origen (`PERMEO_ESCALA`, `PERMEO_ETA_P`; sin la variable, 1 y 0).
- **ΔA = A_x − A_iso** y **Δf/f = (f_x − f_iso)/f_iso**: de las columnas `dA_pico` y `df_rel` de las tablas de origen; en P7, con
  signo, calculados de `A_pico` y `f_pico` del json (el json guarda los valores absolutos).
- **id(s) del índice**: filas de `INDICE_TESIS.md` que leen esta celda directamente; «agregadas» son filas que la usan dentro de un
  mínimo o máximo de varios picos.
- **estado**: «vigente», o el texto «histórica (superada por …)» del índice cuando el lado x de la fila fue reemplazado. La fila
  vigente que la reemplaza dice a cuál sustituye.
- **CSV de origen** (sección final y `TABLA_FORMA_X.csv`): el CSV de resultados (fuera de `cache/`) que contiene la muestra (f, A)
  del pico, con |Δf| ≤ 1e-6·f y |ΔA| ≤ 5e-6; si hay varios, el de paso más fino (columnas `n_cand_*`: cuántos había).
- **No incluido:** las filas que no están en las tablas de origen, como el pico de 713 Hz con eta_p = 0.001 de P14 §4.3 (ANI-16 y
  ANI-17, de `wm_cerrada/corridas`) y los barridos de 100 f (`tabla_100f.csv`, `tabla_100f2.csv`; ANI-11 a ANI-15).

## Cómo se reproduce cada tabla de origen

Con el Python del entorno de regresión (`P=/tmp/claude-0/mm/envs/fx_desde_yml/bin/python`):

```bash
cd tarea_5/resultados_fase3/anisotropo && $P tabla_aniso.py      # P14: tabla_picos.csv y tabla_100f.csv
cd tarea_5/resultados_fase3/anisotropo2 && $P tabla_aniso2.py    # P15: tabla_picos2.csv y tabla_100f2.csv
cd tarea_5/resultados_fase3/p7/corridas && $P ../comparar_p7.py --tubo <a> <b> B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json
                                                                  # P7: <a> y <b> = claves «a» y «b» del json (igual para M9)
$P tarea_5/resultados_fase3/tabla_forma_x.py                    # esta tabla (desde la raíz del repo)
cd tarea_5 && PERMEO_ANISO=x PELICULA=mm_pe PERMEO_ESCALA=0.05 python Tarea_5.py   # fila de P15 mm_pe e005 sin tubo_anisotropo.py (max|Δ| = 0 frente a anisotropo2/corridas/mm_pe_jfm_e005_x)
```

Los dos primeros comandos son los de la cabecera de cada script y reescriben sus tablas en su carpeta (no se volvieron a correr
en el empaquetado). El de P7 se probó el 2026-11-22 escribiendo en otra carpeta: los dos json salen idénticos (diferencia 0.0).
"""


def escribir(filas, chequeo):
    t = pd.DataFrame(filas)[COLS]
    t.to_csv(os.path.join(AQUI, 'TABLA_FORMA_X.csv'), index=False, float_format='%.6g')
    vig = sum(f['estado'] == 'vigente' for f in filas)
    L = [CABECERA, f'{len(filas)} filas ({vig} vigentes, {len(filas) - vig} históricas). Columnas completas y archivos de origen: '
         '`TABLA_FORMA_X.csv`.', '',
         '| id | caso | celda | escala | eta_p | pico | iso: A (f), estado | x: A (f), estado | ΔA = A_x − A_iso | Δf/f | etiqueta iso / x | '
         'id(s) del índice | estado | observación |', '|' + '---|' * 14]
    for f in filas:
        L.append('| ' + ' | '.join([
            f['id'], f['caso'], f['celda'], g(f['escala']), g(f['eta_p']), f['pico'].replace('|', '\\|'),
            lado(f['A_iso'], f['f_iso'], f['estado_iso']), lado(f['A_x'], f['f_x'], f['estado_x']), fmt(f['dA'], 3),
            '—' if f['df_f'] is None else f'{100 * f["df_f"]:+.2f} %',
            f'{f["etiqueta_iso"] or "—"} / {f["etiqueta_x"] or "—"}',
            f['ids_indice'] + ('' if f['ids_agregados'] == '—' else f' (agregadas: {f["ids_agregados"]})'),
            f['estado'], f['observacion'].replace('|', '\\|')]) + ' |')
    L += ['', '## Origen de cada fila', '',
          '| id | tabla o json | CSV iso | CSV x | corrida.log de las variables |', '|---|---|---|---|---|']
    for f in filas:
        L.append(f'| {f["id"]} | `{f["origen_tabla"]}` | {("`" + f["origen_iso"] + "`") if f["origen_iso"] else "—"} | '
                 f'{("`" + f["origen_x"] + "`") if f["origen_x"] else "—"} | `{f["log_variables"]}` |')
    L += ['', '## Comprobación contra el índice', '',
          'Cada fila ANI-*, ANI2-* y P7-B* de `indice_verificar.py` recalculada con los valores de esta tabla (misma función '
          '`comparar`). NO_APLICA = la fila lee datos que no están en esta tabla (barridos de 100 f, otras corridas).', '',
          '| id del índice | cifra escrita | valor desde la tabla | resultado |', '|---|---|---|---|']
    for i, c, v, est, nota in chequeo:
        L.append(f'| {i} | {c} | {"—" if v is None else f"{v:.6g}"} | {est} |')
    with open(os.path.join(AQUI, 'TABLA_FORMA_X.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')


def main():
    os.chdir(RAIZ)
    filas = construir()
    sin_origen = [f'{f["id"]} {lado_}' for f in filas for lado_, a in (('iso', f['A_iso']), ('x', f['A_x']))
                  if a is not None and not f[f'origen_{lado_}']]
    chequeo, errores = comprobar(filas)
    for x in chequeo:
        print(f'  {x[0]:8s} {x[1]:>9s}  {x[3]}')
    if sin_origen:
        print('AVISO: sin CSV de origen encontrado:', ', '.join(sin_origen))
    if errores:
        print('ERROR: la tabla contradice al índice:\n  ' + '\n  '.join(errores))
        sys.exit(1)
    escribir(filas, chequeo)
    n = {k: sum(1 for x in chequeo if x[3] == k) for k in ('COINCIDE', 'COINCIDE_TRUNCADO', 'COINCIDE_COTA_SUP', 'NO_APLICA')}
    print(f'TABLA_FORMA_X.csv y TABLA_FORMA_X.md: {len(filas)} filas; comprobación contra el índice: {n}; DISCREPA 0')


if __name__ == '__main__':
    main()
