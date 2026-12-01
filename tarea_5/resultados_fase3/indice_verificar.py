#!/usr/bin/env python3
"""Verificación automática de las cifras del índice de la tesis (`INDICE_TESIS.md`).

Uso (desde la raíz del repo, con el Python del entorno de regresión):
    /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/indice_verificar.py
    ... indice_verificar.py --tabla        # además reescribe la tabla generada dentro de INDICE_TESIS.md

Qué hace, para cada fila de FILAS (más abajo):
  1. TEXTO:  comprueba que la cifra, tal como está escrita, aparece en el documento citado, en una línea que contiene
             el ancla (un trozo de texto que ubica la afirmación). Detecta que el índice copió mal.
  2. ORIGEN: lee la cifra del CSV o log de origen (con una operación de posproceso: valor de celda, máximo, media,
             frecuencia del máximo, diferencia entre dos barridos, expresión regular), la redondea a los decimales
             escritos y la compara con la escrita. Detecta que el documento no coincide con sus datos.
No corrige nada y no corre FEM: solo lee archivos rastreados en git. Escribe `indice_verificar_salida.txt`.

Estados de la comprobación de origen:
  COINCIDE           el valor del origen, redondeado a los decimales escritos, es igual a la cifra escrita;
  COINCIDE_TRUNCADO  coincide truncando en lugar de redondear (lo esperable en una cota "≥");
  DISCREPA           no coincide de ninguna de las dos formas (es un hallazgo: no se corrige, se consulta);
  SIN_ORIGEN         la cifra no tiene un archivo tabular o log del que leerse (se dice por qué);
  ERROR              el origen no se pudo leer (archivo, columna o patrón ausente).
"""
import math
import os
import re
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F3 = 'tarea_5/resultados_fase3'
RES = f'{F3}/RESULTADOS.md'
CIE = f'{F3}/cierre/RESULTADOS_CIERRE.md'
CIE2 = f'{F3}/cierre/RESULTADOS_CIERRE2.md'
P8 = f'{F3}/diseno_p8/INFORME_P8_P9.md'
AMP = f'{F3}/ampliacion/RESULTADOS_AMPLIACION.md'
P7 = f'{F3}/p7/RESULTADOS_P7.md'
WM = f'{F3}/wm_cerrada/RESULTADOS_WM.md'
ANI = f'{F3}/anisotropo/RESULTADOS_ANISO.md'
IMP = 'resultados_regenerados/INFORME_IMPACTO.md'
VEL = 'regresion/validacion_elastica/INFORME.md'
RESUMEN = f'{F3}/resumen_casos.csv'
E1 = 'tarea_5/resultados_fase2/resultados_tarea5_permeo_jfm_conectada.csv'

_ARCHIVO_CASO = {}


def caso(nombre, carpeta=f'{F3}/campana'):
    """CSV de resultados de un caso (`<carpeta>/<nombre>/corrida/resultados_*.csv`)."""
    d = os.path.join(RAIZ, carpeta, nombre, 'corrida')
    if not os.path.isdir(d):  # p7/ y anisotropo/ guardan el CSV directamente en la carpeta del caso
        d = os.path.join(RAIZ, carpeta, nombre)
    for a in sorted(os.listdir(d)):
        if a.startswith('resultados_') and a.endswith('.csv'):
            return os.path.relpath(os.path.join(d, a), RAIZ)
    raise FileNotFoundError(d)


def log_caso(nombre, carpeta=f'{F3}/campana'):
    return f'{carpeta}/{nombre}/corrida.log'


# ---------------------------------------------------------------------------------------------------------------
# Operaciones de lectura del origen (todas de posproceso sobre archivos ya guardados)
# ---------------------------------------------------------------------------------------------------------------
_CACHE = {}


def _csv(ruta):
    if ruta not in _CACHE:
        if ruta.startswith('git:'):  # 'git:<commit>:<ruta>': versión antigua de un archivo, leída con git show
            import io
            import subprocess
            _, com, r = ruta.split(':', 2)
            txt = subprocess.run(['git', '-C', RAIZ, 'show', f'{com}:{r}'], capture_output=True, text=True, check=True).stdout
            d = pd.read_csv(io.StringIO(txt))
        else:
            d = pd.read_csv(os.path.join(RAIZ, ruta))
        _CACHE[ruta] = d.rename(columns={'f_Hz': 'f [Hz]'})  # los CSV de fase 2 usan otro nombre de columna
    return _CACHE[ruta]


def _ventana(ruta, fmin, fmax, col_f='f [Hz]'):
    d = _csv(ruta)
    m = np.ones(len(d), bool)
    if fmin is not None:
        m &= d[col_f].values >= fmin - 1e-9
    if fmax is not None:
        m &= d[col_f].values <= fmax + 1e-9
    return d[m]


def o_max(ruta, col='A [-]', fmin=None, fmax=None):
    return float(_ventana(ruta, fmin, fmax)[col].max())


def o_fmax(ruta, col='A [-]', fmin=None, fmax=None):
    d = _ventana(ruta, fmin, fmax)
    return float(d['f [Hz]'].values[int(np.argmax(d[col].values))])


def o_media(ruta, col='A [-]', fmin=None, fmax=None):
    return float(_ventana(ruta, fmin, fmax)[col].mean())


def o_media_sin_pico(ruta, col='A [-]', delta=15.0):
    """Media de A sin los puntos a menos de `delta` Hz de la frecuencia del máximo (definición de resumen_casos.py)."""
    d = _csv(ruta)
    f0 = d['f [Hz]'].values[int(np.argmax(d[col].values))]
    return float(d[col].values[np.abs(d['f [Hz]'].values - f0) > delta].mean())


def o_celda(ruta, fila_col, fila_val, col):
    d = _csv(ruta)
    s = d[d[fila_col].astype(str) == str(fila_val)][col]
    if len(s) != 1:
        raise KeyError(f'{fila_col}={fila_val}: {len(s)} filas')
    v = s.values[0]
    if isinstance(v, str):  # celdas de texto como "0.134 AVISO": se toma el primer número
        v = re.search(r'[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?', v).group(0)
    return float(v)


def o_max_filas(ruta, fila_col, valores, col):
    """Máximo de una columna sobre un conjunto de filas (p. ej. F1 sobre M1–M10)."""
    return max(o_celda(ruta, fila_col, v, col) for v in valores)


def o_maxabs_dif(ruta_a, ruta_b, col='A [-]', fmin=None, fmax=None):
    """max |A_a − A_b| sobre las frecuencias comunes (redondeadas a 1e-6 Hz)."""
    a = _ventana(ruta_a, fmin, fmax)
    b = _ventana(ruta_b, fmin, fmax)
    a = a.assign(_k=np.round(a['f [Hz]'].values, 6)).set_index('_k')[col]
    b = b.assign(_k=np.round(b['f [Hz]'].values, 6)).set_index('_k')[col]
    comun = a.index.intersection(b.index)
    if len(comun) == 0:
        raise ValueError('sin frecuencias comunes')
    return float(np.max(np.abs(a.loc[comun].values - b.loc[comun].values)))


def o_regex(ruta, patron, grupo=1, ultimo=True):
    with open(os.path.join(RAIZ, ruta), encoding='utf-8', errors='replace') as fh:
        t = fh.read()
    m = re.findall(patron, t)
    if not m:
        raise KeyError(f'patrón sin coincidencias: {patron}')
    v = m[-1] if ultimo else m[0]
    if isinstance(v, tuple):
        v = v[grupo - 1]
    return float(v)


def o_celda2(ruta, filtro, col):
    """Celda con un filtro de varias columnas, p. ej. {'caso': 'mixta_wm_e1', 'pico': '197 Hz (1.ª banda)'}."""
    d = _csv(ruta)
    m = np.ones(len(d), bool)
    for k, v in filtro.items():
        m &= d[k].astype(str).values == str(v)
    if m.sum() != 1:
        raise KeyError(f'{filtro}: {m.sum()} filas')
    return float(d[col].values[m][0])


def o_max_col(ruta, col):
    return float(_csv(ruta)[col].max())


def _json(ruta):
    import json
    with open(os.path.join(RAIZ, ruta), encoding='utf-8') as fh:
        return json.load(fh)


def o_json(ruta, clave):
    v = _json(ruta)
    for k in clave.split('.'):
        v = v[k]
    return float(v)


def o_max_filas_json(rutas, clave):
    return max(o_json(r, clave) for r in rutas)


def o_max_de(specs):
    return max(leer(s) for s in specs)


def o_min_de(specs):
    return min(leer(s) for s in specs)


def o_abs(spec):
    return abs(leer(spec))


def o_por(spec, k):
    return leer(spec) * k


def o_dif(a, b):
    """b − a."""
    return leer(b) - leer(a)


def o_cambio_pico(nueva, antigua, col='A [-]'):
    """|A_pico nuevo − A_pico antiguo| / A_pico antiguo (definición de regresion/informe_impacto.py l. 61)."""
    a, n = _csv(antigua)[col].values, _csv(nueva)[col].values
    return abs(n.max() - a.max()) / abs(a.max())


def o_cambio_rel(nueva, antigua, col):
    """máx |nueva − antigua| / máx |antigua| de una columna, fila a fila (informe_impacto.py l. 72–75)."""
    a, n = _csv(antigua), _csv(nueva)
    if not np.allclose(a['f [Hz]'].values, n['f [Hz]'].values, rtol=0, atol=1e-9):
        raise ValueError('las rejillas de frecuencia no coinciden')
    a, n = a[col].to_numpy(float), n[col].to_numpy(float)
    return float(np.abs(n - a).max() / np.abs(a).max())


def o_pct(a, b):
    """Diferencia relativa en %: 100·(b − a)/a. `a` y `b` son especificaciones de origen."""
    va, vb = leer(a), leer(b)
    return 100.0 * (vb - va) / va


def o_factor(a, b):
    return leer(b) / leer(a)


def o_escala(a, num, den):
    """a · num / den (cifra derivada por proporción, p. ej. F5 3/3 recalculado con otro f1)."""
    return leer(a) * leer(num) / leer(den)


OPS = dict(cambio_pico=o_cambio_pico, cambio_rel=o_cambio_rel, celda2=o_celda2, max_col=o_max_col, json=o_json, max_filas_json=o_max_filas_json, max_de=o_max_de,
           min_de=o_min_de, abs=o_abs, por=o_por, dif=o_dif, max_filas=o_max_filas, max=o_max, fmax=o_fmax, media=o_media, media_sin_pico=o_media_sin_pico, celda=o_celda,
           maxabs_dif=o_maxabs_dif, regex=o_regex, pct=o_pct, factor=o_factor, escala=o_escala)


def leer(spec):
    op, *args = spec
    kw = {}
    if args and isinstance(args[-1], dict):
        kw = args.pop()
    return OPS[op](*args, **kw)


def describir(spec):
    """Texto corto del origen para el índice."""
    if spec is None:
        return '—'
    op, *args = spec
    if op in ('pct', 'factor', 'escala', 'dif'):
        return f'{op}(' + '; '.join(describir(a) for a in args) + ')'
    if op in ('max_de', 'min_de'):
        return f'{op} de {len(args[0])}: ' + describir(args[0][0]) + ' …'
    if op in ('abs', 'por'):
        return f'{op}(' + describir(args[0]) + (f' × {args[1]}' if op == 'por' else '') + ')'
    if op == 'max_filas_json':
        return 'max de ' + ', '.join('`' + r + '`' for r in args[0]) + f' [{args[1]}]'
    if op == 'celda2':
        return f'celda2: `{args[0]}` {args[1]} [{args[2]}]'
    kw = args.pop() if args and isinstance(args[-1], dict) else {}
    rutas = [a for a in args if isinstance(a, str) and ('/' in a)]
    if op == 'regex':
        return f'regex en `{args[0]}`: `{args[1]}`'
    if op in ('cambio_pico', 'cambio_rel'):
        return f"{op}: nuevo `{args[0]}` vs antiguo `{args[1]}`" + (f' [{args[2]}]' if len(args) > 2 else '')
    extra = ', '.join(f'{k}={v}' for k, v in kw.items())
    resto = [str(a) for a in args if a not in rutas and op != 'regex']
    s = f"{op}: {' vs '.join('`' + r + '`' for r in rutas)}"
    if resto:
        s += ' [' + ', '.join(resto) + ']'
    if extra:
        s += ' (' + extra + ')'
    return s


# ---------------------------------------------------------------------------------------------------------------
# Comparación de la cifra escrita con el valor del origen
# ---------------------------------------------------------------------------------------------------------------
_NUM = re.compile(r'^[≥≤~≈<>]?\s*([+−-]?\d+(?:\.\d+)?)(?:\s*[e×]\s*([+−-]?\d+))?\s*%?$')


def numero_escrito(cifra):
    """Devuelve (valor, función_redondeo) de una cifra escrita como '0.9543', '≥ 0.93', '2.047e-4', '+0.07 %'."""
    c = cifra.replace('−', '-').replace(' ', '')
    c = c.replace('10^', 'e').replace('×e', 'e')
    m = _NUM.match(c)
    if not m:
        raise ValueError(f'cifra no numérica: {cifra}')
    mant, exp = m.group(1), m.group(2)
    dec = len(mant.split('.')[1]) if '.' in mant else 0
    if exp is None:
        return float(mant), dec, None
    return float(mant) * 10 ** int(exp), dec, int(exp)


def comparar(cifra, valor, sup=False):
    escrita, dec, exp = numero_escrito(cifra)
    if exp is None:
        red = round(valor, dec)
        trunc = math.floor(abs(valor) * 10 ** dec) / 10 ** dec * (1 if valor >= 0 else -1)
        tol = 0.5 * 10 ** -(dec + 6)
    else:
        esc = 10 ** exp
        red = round(valor / esc, dec) * esc
        trunc = math.floor(abs(valor) / esc * 10 ** dec) / 10 ** dec * esc * (1 if valor >= 0 else -1)
        tol = 0.5 * esc * 10 ** -(dec + 6)
    # el documento puede escribir el valor absoluto (p. ej. "difieren un 1.1 %")
    for v_red, v_tr in ((red, trunc), (abs(red), abs(trunc))):
        if abs(v_red - escrita) <= tol:
            return 'COINCIDE'
        if abs(v_tr - escrita) <= tol:
            return 'COINCIDE_TRUNCADO'
    if sup:  # cota superior "≤ x": se acepta el redondeo hacia arriba
        c = math.ceil(valor * 10 ** dec) / 10 ** dec if exp is None else math.ceil(valor / 10 ** exp * 10 ** dec) / 10 ** dec * 10 ** exp
        if abs(c - escrita) <= tol:
            return 'COINCIDE_COTA_SUP'
    return 'DISCREPA'


def en_texto(doc, ancla, cifra):
    """¿Aparece la cifra en una línea del documento que contiene el ancla? Devuelve (estado, n.º de línea)."""
    with open(os.path.join(RAIZ, doc), encoding='utf-8') as fh:
        lineas = fh.read().split('\n')
    pat = re.compile(r'(?<![\d.])' + re.escape(cifra) + r'(?![\d])')
    con_ancla = [i for i, l in enumerate(lineas, 1) if ancla in l]
    if not con_ancla:
        return 'ANCLA_AUSENTE', None
    for i in con_ancla:
        if pat.search(lineas[i - 1]):
            return 'TEXTO_OK', i
    return 'TEXTO_AUSENTE', con_ancla[0]


# ---------------------------------------------------------------------------------------------------------------
# Filas del índice
# Campos: id, afirmacion, cifra (tal como está escrita), unidad, doc, seccion, ancla, origen (spec o None),
#         etiqueta, resuelto ('resuelto' | 'cota' | '—'), validacion, limite, figura, estado
#         ('vigente' | 'superada por <id>' | 'histórica'), y sin_origen (motivo, si origen es None).
# ---------------------------------------------------------------------------------------------------------------
FILAS = []


def fila(id, afirmacion, cifra, unidad, doc, seccion, ancla, origen, etiqueta='VERIFICADO', resuelto='—',
         validacion='—', limite='—', figura='no', estado='vigente', sin_origen='', tambien=(), sup=False):
    FILAS.append(dict(id=id, afirmacion=afirmacion, cifra=cifra, unidad=unidad, doc=doc, seccion=seccion, ancla=ancla,
                      origen=origen, etiqueta=etiqueta, resuelto=resuelto, validacion=validacion, limite=limite,
                      figura=figura, estado=estado, sin_origen=sin_origen, tambien=list(tambien), sup=sup))


# ---- RESULTADOS.md §1 y §5.2: absorción media a escala 1 (100–1000 Hz, paso 9.09 Hz) --------------------------
_LIM_MEDIA = 'depende de dónde cayó la rejilla de 9.09 Hz (§5.1)'
for i, (c, ruta, cif, morf) in enumerate([('M1', caso('M1'), '0.0093', 'cerrada'), ('M2', caso('M2'), '0.0154', 'dead_end'),
                                          ('E1', E1, '0.0160', 'conectada'), ('M3', caso('M3'), '0.0168', 'mixta')], 1):
    fila(f'T5-MED-{i}', f'A medio 100–1000 Hz, {morf} JFM jfm_pei escala 1 ({c})', cif, '-', RES, '§5.2 ítem 5',
         'Promedio de banda', ('media', ruta), validacion='F1, F4, E', limite=_LIM_MEDIA, figura='comparacion_morfologias.png')
for i, (c, ruta, cif, morf) in enumerate([('M1', caso('M1'), '0.0044', 'cerrada'), ('M2', caso('M2'), '0.0118', 'dead_end'),
                                          ('E1', E1, '0.0102', 'conectada'), ('M3', caso('M3'), '0.0110', 'mixta')], 1):
    fila(f'T5-MSP-{i}', f'A medio sin ±15 Hz del máximo, {morf} ({c})', cif, '-', RES, '§5.2 ítem 5', '15 Hz del máximo:',
         ('media_sin_pico', ruta), validacion='F1, F4, E', limite=_LIM_MEDIA, figura='no')
fila('T5-MED-5', 'A medio 100–1000 Hz más alto de los cinco casos a escala 1 (WM, M4): extremo superior del rango 0.009–0.019',
     '0.019', '-', RES, '§1 ítem 1', 'entre 0.009 y 0.019', ('media', caso('M4')), limite=_LIM_MEDIA,
     figura='comparacion_morfologias.png')
fila('T5-MED-6', 'A medio 100–1000 Hz más bajo a escala 1 (cerrada, M1): extremo inferior del rango 0.009–0.019',
     '0.009', '-', RES, '§1 ítem 1', 'entre 0.009 y 0.019', ('media', caso('M1')), limite=_LIM_MEDIA,
     figura='comparacion_morfologias.png')

# ---- RESULTADOS.md §1 ítem 4: absorción media frente a escala --------------------------------------------------
fila('T5-ESC-1', 'A medio a escala 1 (conectada, E1)', '0.016', '-', RES, '§1 ítem 4', 'la absorción media sube',
     ('media', E1), limite=_LIM_MEDIA, figura='comparacion_escala.png')
fila('T5-ESC-2', 'A medio a escala 0.1, extremo inferior (M6, jfm_pei 0.1)', '0.13', '-', RES, '§1 ítem 4',
     'la absorción media sube', ('media', caso('M6')), figura='comparacion_escala.png',
     limite='F5 2/3 en AVISO a escala 0.1')
fila('T5-ESC-3', 'A medio a escala 0.1, extremo superior (M7, elastómero, eta_p = 0.1)', '0.14', '-', RES, '§1 ítem 4',
     'la absorción media sube', ('media', caso('M7')), etiqueta='SUPUESTO (película y eta_p)', figura='comparacion_escala.png',
     limite='F5 2/3 en AVISO a escala 0.1')
fila('T5-ESC-4', 'A medio a escala 0.05 (M9)', '0.24', '-', RES, '§1 ítem 4', 'la absorción media sube',
     ('media', caso('M9')), figura='comparacion_escala.png', validacion='malla convergida (M9 vs M10)')
fila('T5-ESC-5', 'Pico del elastómero supuesto a escala 0.1 (Z6, zoom 2 Hz)', '0.89', '-', RES, '§1 ítem 4', 'a 358 Hz',
     ('max', caso('Z6')), etiqueta='SUPUESTO (película)', resuelto='cota', figura='comparacion_escala.png',
     limite='cota "≥"; F5 2/3 en AVISO')
fila('T5-ESC-6', 'Frecuencia de ese pico (Z6)', '358', 'Hz', RES, '§1 ítem 4', 'a 358 Hz', ('fmax', caso('Z6')),
     etiqueta='SUPUESTO (película)')
fila('T5-ESC-7', 'Pico del elastómero a escala 0.05 (M9, 9.09 Hz)', '0.92', '-', RES, '§1 ítem 4', 'a 645 Hz',
     ('max', caso('M9')), etiqueta='SUPUESTO (película)', resuelto='resuelto (ancho 73 Hz)', figura='comparacion_escala.png',
     validacion='F5 1/3 y 2/3 OK; malla convergida')
fila('T5-ESC-8', 'Frecuencia de ese pico (M9)', '645', 'Hz', RES, '§1 ítem 4', 'a 645 Hz', ('fmax', caso('M9')),
     etiqueta='SUPUESTO (película)')

# ---- RESULTADOS.md §4: validaciones -----------------------------------------------------------------------------
fila('T5-VAL-1', 'F1: máx |A| de los controles en M1–M10', '8.9e-12', '-', RES, '§4', 'F1 |',
     ('max_filas', RESUMEN, 'caso', [f'M{i}' for i in range(1, 11)], 'F1 max|A| controles'), validacion='F1')
fila('T5-VAL-2', 'Malla de la celda convergida a escala 0.1: máx |ΔA| M6 frente a M8', '7.0e-5', '-', RES, '§4',
     'convergida', ('maxabs_dif', caso('M6'), caso('M8')), validacion='convergencia de malla')
fila('T5-VAL-3', 'Malla de la celda convergida a escala 0.05: máx |ΔA| M9 frente a M10', '1.2e-4', '-', RES, '§4',
     'convergida', ('maxabs_dif', caso('M9'), caso('M10')), validacion='convergencia de malla')
for i, (col, c, cif, ancla) in enumerate([('F5 1/3', 'M1', '0.134', 'F5 1/3'), ('F5 1/3', 'M6', '0.0134', 'F5 1/3'),
                                           ('F5 1/3', 'M9', '0.0067', 'F5 1/3'), ('F5 2/3', 'M1', '3.07', 'F5 2/3'),
                                           ('F5 2/3', 'M6', '0.307', 'F5 2/3'), ('F5 2/3', 'M9', '0.153', 'F5 2/3'),
                                           ('F5 3/3', 'M5', '0.036', 'F5 3/3')], 1):
    fila(f'T5-F5-{i}', f'{col} en {c}', cif, '-', RES, '§4', ancla, ('celda', RESUMEN, 'caso', c, col),
         etiqueta='SUPUESTO (umbral del usuario)', validacion='F5')
for i, (c, cif, ancla) in enumerate([('F2CE', '2.047e-4', 'F2 |'), ('F2DEp', '5.887e-5', 'F2 |'), ('F2MXp', '4.315e-5', 'F2 |'),
                                     ('F2DE', '4.683e-2', 'F2 |'), ('F2MX', '3.800e-2', 'F2 |')], 1):
    est = {'F2DE': 'histórica (TMM sin corregir; superada por T5-F2-2, P12)',
           'F2MX': 'histórica (TMM sin corregir; superada por T5-F2-3, P12)'}.get(c, 'vigente')
    fila(f'T5-F2-{i}', f'F2 = máx |A_FEM − A_TMM| ({c})', cif, '-', RES, '§4', ancla,
         ('regex', log_caso(c, f'{F3}/cierre/campana'), r'\[F2\] max \|A_FEM - A_TMM\| = ([0-9.e+-]+)'),
         validacion='F2 (ensamblaje, no física)', limite='FEM y TMM comparten el fluido equivalente', estado=est)



# ---- RESULTADOS.md §5.1: resolución de los picos con eta_p = 0 ---------------------------------------------
C2 = f'{F3}/cierre/campana'
_RES = 'dos pasos sucesivos con diferencia < 1.5 % (criterio de §5.1)'
_COTA = 'con eta_p = 0, un máximo medido con paso mayor que el ancho del pico es cota inferior'
for id, afirm, cif, spec, res, est in [
    ('T5-R51-1', 'cerrada, pico mayor 244–284 Hz, paso 9.09 Hz (M1)', '0.270', ('max', caso('M1'), {'fmin': 244, 'fmax': 284}), 'cota', 'histórica (superada por T5-R51-4)'),
    ('T5-R51-2', 'cerrada, paso 2 Hz (Z1)', '0.214', ('max', caso('Z1'), {'fmin': 244, 'fmax': 284}), 'cota', 'histórica (superada por T5-R51-4)'),
    ('T5-R51-3', 'cerrada, paso 0.25 Hz (ZF1)', '0.943', ('max', caso('ZF1')), 'cota', 'histórica (superada por T5-R51-4)'),
    ('T5-R51-4', 'cerrada, pico mayor resuelto, paso 0.05 Hz (ZG1)', '0.953', ('max', caso('ZG1')), 'resuelto', 'vigente'),
    ('T5-R51-5', 'frecuencia del pico mayor de la cerrada (ZG1)', '260.95', ('fmax', caso('ZG1')), 'resuelto', 'vigente'),
    ('T5-R51-6', 'diferencia 0.25 → 0.05 Hz en la cerrada', '1.1 %', ('pct', ('max', caso('ZF1')), ('max', caso('ZG1'))), 'resuelto', 'vigente'),
]:
    fila(id, afirm, cif, '-' if 'frecuencia' not in afirm else 'Hz', RES, '§5.1', 'cerrada, pico mayor', spec, resuelto=res,
         validacion=_RES, limite=_COTA if res == 'cota' else 'otros picos de la cerrada ≥ 0.86 sin resolver',
         figura='comparacion_zoom_fino.png', estado=est)
for pref, mor, ancla, cs in [('DE', 'dead_end', '| dead_end, 888–896 Hz', ('M2', 'ZM2', 'ZF2', 'ZG2', 'DE01', 'DE002')),
                             ('MX', 'mixta', '| mixta, 888–896 Hz', ('M3', None, 'ZF3', 'ZG3', 'MX01', 'MX002'))]:
    c91, c2, c025, c005, c001, c0002 = cs
    if pref == 'DE':
        cif = dict(c91='0.355', c2='0.278', c025='0.476', c005='0.933', c001='0.9537', c0002='0.9543', f='890.558', d1='0.07 %', d2='2.23 %')
    else:
        cif = dict(c91='0.083', c025='0.583', c005='0.769', c001='0.8796', c0002='0.8821', f='890.718', d1='0.29 %', d2='14.32 %')
    w = {'fmin': 888, 'fmax': 896}
    filas_p = [('91', f'{mor}, paso 9.09 Hz ({c91})', 'c91', ('max', caso(c91), w), 'cota'),
               ('025', f'{mor}, paso 0.25 Hz ({c025})', 'c025', ('max', caso(c025)), 'cota'),
               ('005', f'{mor}, paso 0.05 Hz ({c005})', 'c005', ('max', caso(c005)), 'cota'),
               ('001', f'{mor}, paso 0.01 Hz ({c001})', 'c001', ('max', caso(c001, C2)), 'cota'),
               ('0002', f'{mor}, pico resuelto a 0.002 Hz ({c0002}) (P2c)', 'c0002', ('max', caso(c0002, C2)), 'resuelto'),
               ('f', f'frecuencia del pico de {mor} ({c0002})', 'f', ('fmax', caso(c0002, C2)), 'resuelto'),
               ('d1', f'diferencia 0.01 → 0.002 Hz, {mor}', 'd1', ('pct', ('max', caso(c001, C2)), ('max', caso(c0002, C2))), 'resuelto'),
               ('d2', f'diferencia 0.05 → 0.01 Hz, {mor} (no resuelto a 0.01 Hz)', 'd2', ('pct', ('max', caso(c005)), ('max', caso(c001, C2))), 'cota')]
    if c2:
        filas_p.insert(1, ('2', f'{mor}, paso 2 Hz ({c2})', 'c2', ('max', caso(c2), w), 'cota'))
    for suf, afirm, k, spec, res in filas_p:
        vig = suf in ('0002', 'f', 'd1', 'd2')
        tamb = []
        if suf in ('0002', 'f', 'd1', 'd2'):
            tamb = [(CIE, '**0.9543' if pref == 'DE' else '**0.8821'), (CIE, f'| {mor} |')]
        fila(f'T5-R51-{pref}{suf}', afirm, cif[k], 'Hz' if suf == 'f' else '-', RES, '§5.1', ancla, spec, resuelto=res,
             validacion=_RES, limite=_COTA if res == 'cota' else 'pico de ≈ 0.1 Hz de ancho con eta_p = 0 (sin pérdida)',
             figura='no' if suf in ('001', '0002', 'f', 'd1', 'd2') else 'comparacion_zoom_fino.png',
             estado='vigente' if vig else f'histórica (superada por T5-R51-{pref}0002)', tambien=tamb)
for id, afirm, cif, spec, res, est in [
    ('T5-R51-WM1', 'WM 822–834 Hz, paso 9.09 Hz (M4)', '0.770', ('max', caso('M4'), {'fmin': 822, 'fmax': 834}), 'cota', 'histórica (superada por T5-R51-WM3)'),
    ('T5-R51-WM2', 'WM, paso 2 Hz (ZM4)', '0.868', ('max', caso('ZM4')), 'resuelto', 'vigente'),
    ('T5-R51-WM3', 'WM, pico resuelto a 0.25 Hz (ZF4)', '0.881', ('max', caso('ZF4')), 'resuelto', 'vigente'),
    ('T5-R51-WM4', 'frecuencia del pico WM (ZF4)', '830.25', ('fmax', caso('ZF4')), 'resuelto', 'vigente'),
    ('T5-R51-WM5', 'diferencia 2 → 0.25 Hz en WM', '1.5 %', ('pct', ('max', caso('ZM4')), ('max', caso('ZF4'))), 'resuelto', 'vigente'),
]:
    fila(id, afirm, cif, 'Hz' if 'frecuencia' in afirm else '-', RES, '§5.1', '| WM, 822–834 Hz', spec, resuelto=res,
         validacion=_RES, limite='película [PAPER] en celda [PAPER] sin valor publicado de absorción para comparar',
         figura='comparacion_zoom_fino.png', estado=est)
fila('T5-R51-C1', 'conectada JFM 262 Hz, paso 0.25 Hz (fase 2, zoom fino)', '0.972', '-', RES, '§5.1', '| conectada JFM, 262 Hz',
     ('celda', 'tarea_5/resultados_fase2/permeo_perdida_zoom_fino.csv', 'eta_p [-]', '0.0', 'A_max [-]'), resuelto='cota',
     limite='no comprobado: no hay paso más fino que 0.25 Hz', figura='no')
for id, cif, c in [('T5-R51-E1', '0.9224', 'E01DE05'), ('T5-R51-E2', '0.9268', 'E01MX05')]:
    fila(id, f'pico con eta_p = 0.01, paso 0.05 Hz en 887.5–889 Hz ({c})', cif, '-', RES, '§5.1',
         'Con eta_p = 0.01 [SUPUESTO: película y eta_p] el pico', ('max', caso(c, C2)), etiqueta='SUPUESTO (eta_p)',
         resuelto='resuelto', validacion='1 y 0.05 Hz difieren 0.01 %', limite='eta_p no medido', tambien=[(CIE, 'eta_p = 0.01 [SUPUESTO]')])

# ---- RESULTADOS.md §5.2: morfologías a escala 1 -----------------------------------------------------------------
fila('T5-M52-1', 'mixta coincide con la conectada en 200–320 Hz: máx |ΔA| (Z3 frente a E1z)', '2.5e-4', '-', RES, '§5.2 ítem 2',
     'máx |ΔA| = 2.5e-4', ('maxabs_dif', caso('Z3'), 'tarea_5/resultados_fase2/zoom_200-320Hz/resultados_tarea5_permeo_jfm_conectada.csv'))
fila('T5-M52-2', 'dead_end sin pico en 200–320 Hz: máx A en Z2', '0.006', '-', RES, '§5.2 ítem 3', 'A ≤ 0.006', ('max', caso('Z2')),
     resuelto='COINCIDE_TRUNCADO esperable: cota superior "≤"')
fila('T5-M52-3', 'F3 del dead_end: la película elástica cambia A respecto de la rígida', '0.340', '-', RES, '§5.2 ítem 3',
     'cambia A en 0.340', ('celda', RESUMEN, 'caso', 'M2', 'F3 max|A_el-A_rig|'), validacion='F3')
fila('T5-M52-4', 'cerrada: A a 100 Hz (M1)', '2.6e-7', '-', RES, '§5.2 ítem 4', 'A = 2.6e-7 a 100 Hz', ('max', caso('M1'), {'fmin': 100, 'fmax': 100}))

# ---- cierre: P6 con la malla y con pérdida (RESULTADOS_CIERRE2 §B y §C) ------------------------------------------
_F2 = r'\[F2\] max \|A_FEM - A_TMM\| = ([0-9.e+-]+)'
for id, c, cif, ancla, sec in [('T5-F2M-1', 'F2CEM2', '2.315e-3', '| max abs(A_FEM', '§B'), ('T5-F2M-2', 'F2CEM05', '1.514e-5', '| max abs(A_FEM', '§B'),
                               ('T5-F2M-3', 'F2CEM025', '1.106e-6', '| max abs(A_FEM', '§B'),
                               ('T5-F2E-1', 'F2CEe', '4.197e-4', '| cerrada |', '§C'), ('T5-F2E-2', 'F2DEe', '1.410e-4', '| dead_end |', '§C'),
                               ('T5-F2E-3', 'F2MXe', '1.340e-4', '| mixta |', '§C')]:
    fila(id, f'F2 de {c} (' + ('MALLA_FACTOR ' + {'F2CEM2': '2', 'F2CEM05': '0.5', 'F2CEM025': '0.25'}[c] if sec == '§B' else 'eta_p = 0.01') + ')',
         cif, '-', CIE2, sec, ancla, ('regex', log_caso(c, C2), _F2), etiqueta='VERIFICADO' if sec == '§B' else 'SUPUESTO (eta_p)',
         validacion='F2 (ensamblaje)', limite='FEM y TMM comparten el fluido equivalente')

# ---- cierre 2 §E: sensibilidad del pico de ≈ 890 Hz a eta_p [SUPUESTO] -----------------------------------------
for eta, cde, cmx, vde, vmx, fde, fmx in [('0.001', 'EFDE001', 'EFMX001', '0.9840', '0.9764', '889.75', '889.95'),
                                          ('0.003', 'EFDE003', 'EFMX003', '0.8317', '0.8149', '889.80', '889.95'),
                                          ('0.03', 'EFDE03', 'EFMX03', '0.9656', '0.9596', '888.1', '888.2'),
                                          ('0.1', 'EFDE1', 'EFMX1', '0.6032', '0.5981', '892.2', '892.4')]:
    for mor, c, v, f in (('dead_end', cde, vde, fde), ('mixta', cmx, vmx, fmx)):
        k = f"T5-E-{'DE' if mor == 'dead_end' else 'MX'}{eta.replace('0.', '')}"
        fila(k, f'pico de 890 Hz con eta_p = {eta}, {mor} ({c})', v, '-', CIE2, '§E', f'| {eta} |', ('max', caso(c, C2)),
             etiqueta='SUPUESTO (eta_p)', resuelto='resuelto', validacion='dos pasos < 1.5 %', limite='eta_p no medido para PEI')
        fila(k + 'f', f'frecuencia de ese pico ({c})', f, 'Hz', CIE2, '§E', f'| {eta} |', ('fmax', caso(c, C2)), etiqueta='SUPUESTO (eta_p)')
fila('T5-E-dif', 'diferencia entre pasos con eta_p = 0.001, dead_end (ESDE001 → EFDE001)', '+0.74 %', '-', CIE2, '§E', '| 0.001 |',
     ('pct', ('max', caso('ESDE001', C2)), ('max', caso('EFDE001', C2))), etiqueta='SUPUESTO (eta_p)')
fila('T5-E-rango1', 'rango de la altura del pico según eta_p: mínimo (EFMX1)', '0.60', '-', CIE2, '§E', 'varía entre 0.60 y 0.98',
     ('max', caso('EFMX1', C2)), etiqueta='SUPUESTO (eta_p)', limite='la altura del pico de 890 Hz no es citable sin eta_p medido')
fila('T5-E-rango2', 'rango de la altura del pico según eta_p: máximo (EFDE001)', '0.98', '-', CIE2, '§E', 'varía entre 0.60 y 0.98',
     ('max', caso('EFDE001', C2)), etiqueta='SUPUESTO (eta_p)', limite='la altura del pico de 890 Hz no es citable sin eta_p medido')


# ---- RESULTADOS.md §5.3: celda WM con wm_polimida, escala 1 -------------------------------------------------------
fila('T5-WM-1', 'WM, 1.ª banda: pico (ZW1, paso 1 Hz)', '0.470', '-', RES, '§5.3 ítem 2', 'Su pico de absorción es ≥ 0.470',
     ('max', caso('ZW1')), resuelto='cota', limite='2 frecuencias sobre la mitad del máximo con paso de 1 Hz',
     estado='histórica (superada por ANI-18: ≥ 0.6872 a 196.75 Hz con paso 0.25 Hz)')
fila('T5-WM-2', 'WM, 1.ª banda: frecuencia del pico (ZW1)', '197', 'Hz', RES, '§5.3 ítem 2', 'Su pico de absorción es ≥ 0.470',
     ('fmax', caso('ZW1')), resuelto='cota')
fila('T5-WM-3', 'WM, F3 elástica − rígida', '0.756', '-', RES, '§5.3 ítem 3', 'F3: 0.756 a 827 Hz',
     ('celda', RESUMEN, 'caso', 'M4', 'F3 max|A_el-A_rig|'), validacion='F3')

# ---- RESULTADOS.md §5.4 y §5.5: escala de la celda ----------------------------------------------------------------
_ESC01 = 'F5 2/3 en AVISO a escala 0.1'
fila('T5-E54-1', 'jfm_pei a escala 0.1 (M5): máximo de A', '0.200', '-', RES, '§5.4 ítem 2', 'máximo 0.200 a 636 Hz', ('max', caso('M5')),
     limite=_ESC01, figura='comparacion_escala.png')
fila('T5-E54-2', 'jfm_pei a escala 0.1 (M5): A medio 100–1000 Hz', '0.136', '-', RES, '§5.4 ítem 2', 'media 0.136', ('media', caso('M5')),
     limite=_ESC01, figura='comparacion_escala.png')
fila('T5-E54-3', 'factor de la media M5 frente a escala 1 (E1)', '8.5', '-', RES, '§5.4 ítem 2', '8.5 veces',
     ('factor', ('media', E1), ('media', caso('M5'))), limite=_ESC01)
fila('T5-E54-4', 'jfm_pei a escala 0.1 (M5): F3 elástica − rígida', '0.000', '-', RES, '§5.4 ítem 2', 'F3 elástica−rígida = 0.000',
     ('celda', RESUMEN, 'caso', 'M5', 'F3 max|A_el-A_rig|'), validacion='F3')
fila('T5-E54-5', 'elastómero 20 µm a escala 0.1 (Z6): pico', '0.891', '-', RES, '§5.4 ítem 3', 'Pico ≥ 0.891 a 358 Hz', ('max', caso('Z6')),
     etiqueta='SUPUESTO (película)', resuelto='cota', limite=_ESC01, tambien=[(RES, 'de ≥ 0.891 (cota')])
fila('T5-E54-6', 'escala 0.05 (M9): pico resuelto', '0.918', '-', RES, '§5.4 ítem 5', 'Pico ancho y resuelto', ('max', caso('M9')),
     etiqueta='SUPUESTO (película)', resuelto='resuelto', validacion='F5 1/3 y 2/3 OK; malla convergida; F1, F4, E',
     figura='comparacion_escala.png', tambien=[(RES, 'da el mismo pico (0.918')])
fila('T5-E54-7', 'escala 0.05 (M9): frecuencia del pico', '645.5', 'Hz', RES, '§5.4 ítem 5', 'Pico ancho y resuelto', ('fmax', caso('M9')),
     etiqueta='SUPUESTO (película)', resuelto='resuelto')
fila('T5-E54-8', 'escala 0.05 (M9): A medio 100–1000 Hz', '0.236', '-', RES, '§5.4 ítem 5', 'A medio de 100 a 1000 Hz = 0.236',
     ('media', caso('M9')), etiqueta='SUPUESTO (película)', figura='comparacion_escala.png')
fila('T5-E54-9', 'escala 0.05 (M9): F3 elástica − rígida', '0.595', '-', RES, '§5.4 ítem 5', 'F3: elástica−rígida 0.595',
     ('celda', RESUMEN, 'caso', 'M9', 'F3 max|A_el-A_rig|'), etiqueta='SUPUESTO (película)', validacion='F3')
fila('T5-E55-1', 'eta_p = 0.1 [SUPUESTO] a escala 0.1: pico (Z7)', '0.398', '-', RES, '§5.5', 'a 0.398 (54 Hz; Z7)', ('max', caso('Z7')),
     etiqueta='SUPUESTO (película y eta_p)', resuelto='resuelto', limite=_ESC01)
fila('T5-E55-2', 'eta_p = 0.1: la media sube de M6 a M7', '0.133', '-', RES, '§5.5', 'sube de 0.133 (M6)', ('media', caso('M6')),
     etiqueta='SUPUESTO (película)')
fila('T5-E55-3', 'eta_p = 0.1: media de M7', '0.143', '-', RES, '§5.5', 'sube de 0.133 (M6)', ('media', caso('M7')),
     etiqueta='SUPUESTO (película y eta_p)')
fila('T5-E55-4', 'aumento relativo de la media M6 → M7', '7 %', '-', RES, '§5.5', 'sube de 0.133 (M6)',
     ('pct', ('media', caso('M6')), ('media', caso('M7'))), etiqueta='SUPUESTO (película y eta_p)')
fila('T5-E55-5', 'fase 2, jfm_pei escala 1, eta_p = 0.1: pico en el zoom fino', '0.226', '-', RES, '§5.5', '0.226 con eta_p = 0.1',
     ('celda', 'tarea_5/resultados_fase2/permeo_perdida_zoom_fino.csv', 'eta_p [-]', '0.1', 'A_max [-]'), etiqueta='SUPUESTO (eta_p)')

# ---- P8/P9 (INFORME_P8_P9.md) --------------------------------------------------------------------------------------
_P8L = f'{F3}/diseno_p8/logs'
fila('T5-P8-1', 'P8: 2.º modo axisimétrico de la película en vacío (dentro de 100–1000 Hz)', '862.48', 'Hz', P8, '§3',
     'Modos de la película en vacío', ('regex', f'{_P8L}/fase_A.log', r'en vacío \(numéricos, nel=300\) \[Hz\]: \[\s*[0-9.]+\s+([0-9.]+)'),
     validacion='reproducción exacta del CSV del diseño (< 1e-6 Hz)')
fila('T5-P8-2', 'P8, rama 1: mínimo de |K|', '198.50', 'Hz', P8, '§3', 'Rama 1:',
     ('regex', f'{_P8L}/analisis_B_C.txt', r'ventana 199\.0: mín \|K\| = [0-9.e+-]+ en ([0-9.]+) Hz'))
fila('T5-P8-3', 'P8, rama 2: mínimo de |K| (artefacto: el que elige detectar_fa_fg)', '791.25', 'Hz', P8, '§3', 'Rama 2:',
     ('regex', f'{_P8L}/analisis_B_C.txt', r'ventana 791\.0: mín \|K\| = [0-9.e+-]+ en ([0-9.]+) Hz'))
fila('T5-P8-4', 'P8, rama 1: cruce de Re(ρ) (f_g de la primera banda)', '262.4', 'Hz', P8, '§3', 'Rama 1:',
     ('regex', f'{_P8L}/analisis_B_C.txt', r'- -> \+ en \[([0-9.]+)'))
_P9L = f'{_P8L}/p9_prueba_dirigida.log'
fila('T5-P9-1', 'P9: f1 con T = 0.01 N/m, t = 20 µm (código actual)', '392.0', 'Hz', P8, '§5', 'T = 0.01: f1',
     ('regex', _P9L, r'T = 0\.01, elastomero_20um.*ahora \(impreso\) = ([0-9.]+) Hz'), validacion='C1–C10 PASA (p9_final)',
     tambien=[(RES, '355.3 a 392.0 Hz')])
fila('T5-P9-2', 'P9: f1 antes (sin T) — histórica', '355.27', 'Hz', P8, '§5', 'T = 0.01: f1',
     ('regex', _P9L, r'T = 0\.01, elastomero_20um, escala 0\.1: f1 antes = ([0-9.]+) Hz'), estado='histórica (superada por T5-P9-1)')
fila('T5-P9-3', 'F5 3/3 de M6, M7, M8 con el código actual', '2.90', '-', P8, '§5 (cifras históricas)', 'Con el código actual serían',
     ('regex', _P9L, r'T = 0\.01, elastomero_20um.*ahora = ([0-9.]+)'), etiqueta='SUPUESTO (umbral del usuario)',
     limite='no recalculado en los registros de la campaña; sigue en AVISO', tambien=[(RES, 'F5 3/3 de 3.20 a 2.90')])
fila('T5-P9-4', 'F5 3/3 de M6, M7, M8 en la campaña (código anterior a P9) — histórica', '3.20', '-', P8, '§5 (cifras históricas)',
     '"F5 3/3 = 3.20"', ('regex', log_caso('M6'), r'\[F5\] 3/3 .*?valor = ([0-9.]+)'), estado='histórica (superada por T5-P9-3)',
     tambien=[(RES, 'F5 3/3 de 3.20 a 2.90')])
fila('T5-P9-5', 'F5 3/3 de Z6 y Z7 en la campaña (banda hasta 420 Hz) — histórica', '1.343', '-', P8, '§5 (cifras históricas)',
     'con banda hasta 420 Hz, 1.343', ('regex', log_caso('Z6'), r'\[F5\] 3/3 .*?valor = ([0-9.]+)'), estado='histórica (superada por T5-P9-6)')
fila('T5-P9-6', 'F5 3/3 de Z6 y Z7 con el código actual (1.3434 × 2.89856/3.19858; no hay registro recalculado)', '1.22', '-', P8,
     '§5 (cifras históricas)', 'Con el código actual serían',
     ('escala', ('regex', log_caso('Z6'), r'\[F5\] 3/3 .*?valor = ([0-9.]+)'),
      ('regex', _P9L, r'T = 0\.01, elastomero_20um.*ahora = ([0-9.]+)'),
      ('regex', _P9L, r'T = 0\.01, elastomero_20um.*F5 3/3 antes = ([0-9.]+)')),
     limite='derivada: F5 3/3 ∝ 1/f1; no hay corrida que la imprima', tambien=[(f'{F3}/ESCALA.md', 'pasarían de 1.34 a 1.22')])


# ---- Ampliación P4 y P5 (RESULTADOS_AMPLIACION.md §1) ----------------------------------------------------------
CA = f'{F3}/ampliacion/corridas'
_F5E1 = 'a escala 1, F5 en AVISO en los tres criterios: comparación con papers, no diseño válido'
for id, afirm, cif, spec, ancla, extra in [
    ('AMP-1', 'escala 0.05, celda JFM: máximo con mm_pe (igual con wm_polimida)', '0.3275', ('max', caso('P4_mm_pe_e005', CA)),
     'dan el mismo máximo de absorción', dict(validacion='F5 1/3 y 2/3 OK; F3 ≤ 0.001 (película rígida en la práctica)')),
    ('AMP-2', 'escala 0.05, celda JFM: máximo con pet_6um', '0.3279', ('max', caso('P4_pet_6um_e005', CA)), 'dan el mismo máximo de absorción', {}),
    ('AMP-3', 'escala 0.05, celda JFM: frecuencia del máximo', '700', ('fmax', caso('P4_mm_pe_e005', CA)), 'dan el mismo máximo de absorción', {}),
    ('AMP-4', 'escala 1, celda JFM, mm_pe: pico resuelto (zoom)', '0.7900', ('max', caso('Z_P4_mm_pe_e1_518.5-536.5-73', CA)),
     'A escala 1 (F5 en AVISO)', dict(resuelto='resuelto', limite=_F5E1)),
    ('AMP-5', 'escala 1, celda JFM, mm_pe: frecuencia', '522.50', ('fmax', caso('Z_P4_mm_pe_e1_518.5-536.5-73', CA)), 'A escala 1 (F5 en AVISO)', {}),
    ('AMP-6', 'escala 1, celda JFM, wm_polimida: pico resuelto (zoom)', '0.7279', ('max', caso('Z_P4_wm_polimida_e1_641.5-643.5-41', CA)),
     'A escala 1 (F5 en AVISO)', dict(resuelto='resuelto', limite=_F5E1)),
    ('AMP-7', 'escala 1, celda JFM, wm_polimida: frecuencia', '642.65', ('fmax', caso('Z_P4_wm_polimida_e1_641.5-643.5-41', CA)), 'A escala 1 (F5 en AVISO)', {}),
    ('AMP-8', 'escala 1, celda JFM, pet_6um: pico (resuelto con 0.25 Hz)', '0.2828', ('max', caso('Z_P4_pet_6um_e1_736.5-754.5-73', CA)),
     'A escala 1 (F5 en AVISO)', dict(resuelto='resuelto', etiqueta='SUPUESTO (película sin paper)', limite=_F5E1,
     validacion='vecinos < 0.6 % (§5.3 l. 61) y 0.41 % (P15): resuelto')),
    ('AMP-9', 'escala 1, celda JFM, elastomero_10um: máximo (casi no absorbe)', '0.0101', ('max', caso('P4_elastomero_10um_e1', CA)),
     'A escala 1 (F5 en AVISO)', dict(etiqueta='SUPUESTO (película sin paper)', limite=_F5E1)),
    ('AMP-10', 'celda WM, mixta, 2.ª banda (l_DE = 20 mm)', '0.8806', ('max', caso('Z_P5_mixta_e1_818.5-836.5-73', CA)),
     'la mixta absorbe casi toda la energía', dict(resuelto='resuelto', limite=_F5E1, tambien=[(WM, 'Las otras bandas de la mixta')])),
    ('AMP-11', 'celda WM, mixta, 1.ª banda (l_DE = 20 mm)', '0.7237', ('max', caso('Z_P5_mixta_e1_196-197.5-31', CA)),
     'la mixta absorbe casi toda la energía', dict(resuelto='resuelto', limite=_F5E1, estado='vigente (con D2: 0.7238, WM-8)')),
    ('AMP-12', 'celda WM, mixta, pico agudo (l_DE = 20 mm, antes de D2)', '0.9911', ('max', caso('Z_P5_mixta_e1_692.27-692.37-51', CA)),
     'la mixta absorbe casi toda la energía', dict(resuelto='cota', estado='histórica (obsoleta por D2; superada por WM-6)')),
    ('AMP-13', 'frecuencia de ese pico (antes de D2)', '692.32', ('fmax', caso('Z_P5_mixta_e1_692.27-692.37-51', CA)),
     'la mixta absorbe casi toda la energía', dict(resuelto='cota', estado='histórica (obsoleta por D2; superada por WM-7)')),
    ('AMP-14', 'celda WM, dead_end, pico agudo (antes de D2)', '0.9419', ('max', caso('Z_P5_dead_end_e1_692.04-692.14-51', CA)),
     'La dead_end da ≥ 0.9419', dict(resuelto='cota', estado='histórica (obsoleta por D2; superada por WM-4)')),
    ('AMP-15', 'frecuencia de ese pico (antes de D2)', '692.094', ('fmax', caso('Z_P5_dead_end_e1_692.04-692.14-51', CA)),
     'La dead_end da ≥ 0.9419', dict(resuelto='cota', estado='histórica (obsoleta por D2; superada por WM-5)')),
    ('AMP-16', 'celda WM, dead_end: A fuera del pico agudo (máximo del barrido de 100 f, antes de D2)', '0.043',
     ('max', caso('P5_dead_end_e1', CA)), 'La dead_end da ≥ 0.9419', dict(sup=True, estado='histórica (obsoleta por D2; superada por WM-12)')),
    ('AMP-17', 'escala 0.05, celda WM (dead_end y mixta, l_DE = 1 mm): máximo', '0.3525', ('max', caso('P5_dead_end_e005', CA)),
     'Escala 0.05 con la celda WM', dict(estado='histórica (superada por WM-10, l_DE = 0.75 mm: 0.3528)')),
    ('AMP-18', 'todas las corridas de la ampliación: F1 máximo', '8.93e-12',
     ('max_col', f'{F3}/ampliacion/resumen_ampliacion.csv', 'F1_max'), 'Todas las corridas pasaron F1', dict(validacion='F1')),
]:
    kw = dict(dict(unidad='Hz' if 'frecuencia' in afirm or id == 'AMP-3' else '-'), **extra)
    un = kw.pop('unidad')
    fila(id, afirm, cif, un, AMP, '§1', ancla, spec, **kw)

# ---- Cerrada WM y D1/D2 (RESULTADOS_WM.md §1 y §7) -------------------------------------------------------------
CW = f'{F3}/wm_cerrada/corridas'
_W = 'sin comparación publicada; F5 en AVISO a escala 1'
for id, afirm, cif, spec, ancla, extra in [
    ('WM-1', 'cerrada WM, 1.ª banda (D1), paso 0.05 Hz', '0.7163', ('max', caso('Z_W_cerrada_e1_406.25-407.75-31', CW)), 'Cerrada WM a escala 1',
     dict(resuelto='resuelto', tambien=[(RES, 'cerrada 0.7163')])),
    ('WM-2', 'frecuencia de la 1.ª banda de la cerrada WM', '407.00', ('fmax', caso('Z_W_cerrada_e1_406.25-407.75-31', CW)), 'Cerrada WM a escala 1', dict(resuelto='resuelto')),
    ('WM-3', 'cerrada WM, 2.ª banda, paso 0.05 Hz', '0.9665', ('max', caso('Z_W_cerrada_e1_954.5-956-31', CW)), 'Cerrada WM a escala 1',
     dict(resuelto='resuelto', tambien=[(RES, 'cerrada 0.7163')], limite=_W + '; P14: con canales en x baja a 0.753')),
    ('WM-3f', 'frecuencia de la 2.ª banda de la cerrada WM', '955.25', ('fmax', caso('Z_W_cerrada_e1_954.5-956-31', CW)), 'Cerrada WM a escala 1', dict(resuelto='resuelto')),
    ('WM-4', 'dead_end WM, pico agudo con D2 (cota, eta_p = 0)', '0.9242', ('max', caso('Z_W_dead_end_e1_712.98-713.08-51', CW)), 'se mueve de 692 a 713 Hz',
     dict(resuelto='cota', tambien=[(RES, 'cotas ≥ 0.9242')], limite='más angosto que 0.002 Hz: cota inferior')),
    ('WM-5', 'frecuencia del pico agudo de dead_end WM', '713.032', ('fmax', caso('Z_W_dead_end_e1_712.98-713.08-51', CW)), 'se mueve de 692 a 713 Hz', dict(resuelto='cota')),
    ('WM-6', 'mixta WM, pico agudo con D2 (cota, eta_p = 0)', '0.9776', ('max', caso('Z_W_mixta_e1_713.11-713.21-51', CW)), 'se mueve de 692 a 713 Hz',
     dict(resuelto='cota', tambien=[(RES, 'cotas ≥ 0.9242')], limite='más angosto que 0.002 Hz: cota inferior')),
    ('WM-7', 'frecuencia del pico agudo de mixta WM', '713.166', ('fmax', caso('Z_W_mixta_e1_713.11-713.21-51', CW)), 'se mueve de 692 a 713 Hz', dict(resuelto='cota')),
    ('WM-8', 'mixta WM, 1.ª banda con D2', '0.7238', ('max', caso('Z_W_mixta_e1_196-197.5-31', CW)), 'se mueve de 692 a 713 Hz', dict(resuelto='resuelto (al límite)')),
    ('WM-9', 'mixta WM, 2.ª banda con D2', '0.8806', ('max', caso('Z_W_mixta_e1_818.5-836.5-73', CW)), 'se mueve de 692 a 713 Hz', dict(resuelto='resuelto (al límite)')),
    ('WM-10', 'escala 0.05, celda WM, l_DE = 0.75 mm: máximo (control negativo)', '0.3528', ('max', caso('W_dead_end_e005', CW)), '| A máximo (dead_end y mixta)',
     dict(resuelto='resuelto', validacion='F5 1/3 y 2/3 OK', sec='§7.4')),
    ('WM-11', 'escala 0.05, celda WM: A medio', '0.2356', ('media', caso('W_dead_end_e005', CW)), '| A medio |', dict(sec='§7.4')),
    ('WM-12', 'dead_end WM a escala 1 con D2: máximo del barrido de 100 f', '0.0180', ('max', caso('W_dead_end_e1', CW)), '| dead_end, máximo del barrido', dict(sec='§7.2')),
    ('WM-E1', 'pico de 713 Hz con eta_p = 0.001, dead_end', '0.987', ('max', caso('E_W_dead_end_e1_0.001_714.2-714.8-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto', limite='no hay eta_p citable para wm_polimida')),
    ('WM-E2', 'pico de 713 Hz con eta_p = 0.001, mixta', '0.989', ('max', caso('E_W_mixta_e1_0.001_714.2-714.8-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto')),
    ('WM-E3', 'pico de 713 Hz con eta_p = 0.01 (dead_end)', '0.60', ('max', caso('E_W_dead_end_e1_0.01_710-716-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto')),
    ('WM-E4', 'pico de 713 Hz con eta_p = 0.1, dead_end (extremo inferior)', '0.11', ('max', caso('E_W_dead_end_e1_0.1_715-721-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto')),
    ('WM-E5', 'pico de 713 Hz con eta_p = 0.1, mixta (extremo superior)', '0.14', ('max', caso('E_W_mixta_e1_0.1_718-724-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto')),
    ('WM-E6', 'cerrada WM, 1.ª banda, máximo en eta_p = 0.01', '0.9985', ('max', caso('E_W_cerrada_e1_0.01_403-406-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto')),
    ('WM-E7', 'cerrada WM, 2.ª banda, máximo en eta_p = 0.01', '0.9826', ('max', caso('E_W_cerrada_e1_0.01_950-953-31', CW)), 'Con pérdida en la película (eta_p de 0.001 a 0.1)',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto', estado='histórica (superada por WM-E7b: el máximo de la 2.ª banda frente a eta_p está en eta_p = 0.001, a 941.3 Hz)')),
    ('WM-E7b', 'cerrada WM, 2.ª banda, máximo de la banda con eta_p = 0.001 (941.3 Hz, bajo las ventanas originales; P15)', '0.9994',
     ('max', caso('cerrada_wm_e1_etap0.001_iso_940-943-31', f'{F3}/anisotropo2/corridas')), '- eta_p = 0.001: **0.9994 a 941.3 Hz**',
     dict(etiqueta='SUPUESTO (eta_p)', resuelto='resuelto', sec='§7.3')),
]:
    sec = extra.pop('sec', '§1')
    un = 'Hz' if 'frecuencia' in afirm else '-'
    extra.setdefault('limite', _W)
    fila(id, afirm, cif, un, WM, sec, ancla, spec, **extra)

# ---- P7: validación de la homogeneización (RESULTADOS_P7.md) -----------------------------------------------------
CP = f'{F3}/p7/corridas'
_JA1, _JA2 = f'{CP}/A1/resumen_A1.json', f'{CP}/A2/resumen_A2.json'
_JM6, _JM9 = f'{CP}/B_M6_x_zoom/comparacion_x_vs_iso_con_zoom.json', f'{CP}/B_M9_x_zoom/comparacion_x_vs_iso_con_zoom.json'
_PA = 'canal 2D resuelto frente a la TMM; el canal absorbe poco (A ≤ 0.06): umbrales absolutos exigen poco'
_PB = 'columna con canales en x frente a la isótropa; orientación D3 [SUPUESTO]'
for id, afirm, cif, spec, ancla, sec, extra in [
    ('P7-A1', 'Diseño A: máx |ΔA| fuera del pico, peor de A1 y A2 (≤ 0.01)', '0.006', ('max_filas_json', [_JA1, _JA2], 'max_abs_fuera'),
     'difiere ≤ 0.006 fuera del pico', '§1', dict(validacion='P7 Diseño A: PASA', limite=_PA, tambien=[(RES, '\\|ΔA\\| ≤ 0.006')])),
    ('P7-A2', 'Diseño A: |Δf_pico|/f_pico, peor de A1 y A2 (≤ 1 %)', '0.13 %', ('por', ('max_filas_json', [_JA1, _JA2], 'df_pico_rel'), 100),
     'sale en la misma frecuencia (≤ 0.13 %)', '§1', dict(validacion='P7 Diseño A: PASA', limite=_PA, tambien=[(RES, '\\|Δf_pico\\| ≤ 0.13 %')])),
    ('P7-A3', 'Diseño A: |ΔA_pico|, peor de A1 y A2 (≤ 0.03)', '0.004', ('max_filas_json', [_JA1, _JA2], 'dA_pico'),
     '≤ 0.004 en el pico', '§1', dict(validacion='P7 Diseño A: PASA', limite=_PA, tambien=[(RES, '\\|ΔA_pico\\| ≤ 0.004')])),
    ('P7-A4', 'Diseño A: error relativo con 5 celdas (A2), extremo inferior', '28', ('por', ('json', _JA2, 'max_rel_fuera'), 100),
     'el error **relativo** es de 28–31 %', '§1', dict(limite=_PA)),
    ('P7-A5', 'Diseño A: error relativo con 5 celdas (A2), extremo superior', '31', ('por', ('json', _JA2, 'max_rel'), 100),
     'el error **relativo** es de 28–31 %', '§1', dict(limite=_PA)),
    ('P7-A6', 'Diseño A: error relativo con 10 celdas (A1)', '13', ('por', ('json', _JA1, 'max_rel'), 100),
     '(5 celdas) y 13 % (10 celdas)', '§1', dict(limite=_PA)),
    ('P7-A7', 'Diseño A: absorción máxima del canal resuelto', '0.06', ('max_filas_json', [_JA1, _JA2], 'A_res_max'),
     'el canal absorbe poco (A ≤ 0.06)', '§1', dict(sup=True)),
    ('P7-B1', 'Diseño B: |ΔA_pico| en M6 (≤ 0.03)', '0.042', ('json', _JM6, 'dA_pico'), 'la altura del pico cambia 0.042', '§1',
     dict(validacion='P7 Diseño B: NO PASA', limite=_PB, tambien=[(RES, '\\|ΔA_pico\\| = 0.042')])),
    ('P7-B2', 'Diseño B: |ΔA_pico| en M9 (≤ 0.03)', '0.047', ('json', _JM9, 'dA_pico'), 'la altura del pico cambia 0.042', '§1',
     dict(validacion='P7 Diseño B: NO PASA', limite=_PB)),
    ('P7-B3', 'Diseño B: máx |ΔA| fuera de la banda en M9 (≤ 0.01)', '0.022', ('json', _JM9, 'max_abs_fuera'), 'fuera de la banda del pico (0.022)', '§1',
     dict(validacion='P7 Diseño B: NO PASA', limite=_PB)),
    ('P7-B4', 'Diseño B: corrimiento de la frecuencia del pico (peor de M6 y M9)', '0.22 %', ('por', ('max_filas_json', [_JM6, _JM9], 'df_pico_rel'), 100),
     'La frecuencia del pico casi no cambia', '§1', dict(validacion='P7 Diseño B: PASA en frecuencia', limite=_PB)),
    ('P7-B5', 'M6 isótropo, pico con zoom', '0.893', ('json', _JM6, 'A_pico_a'), 'Con solo 100 f el pico isótropo de M6', '§4',
     dict(resuelto='resuelto', limite=_PB)),
    ('P7-B6', 'M6 isótropo, pico interpolado con solo 100 f — histórica', '0.687', ('json', f'{CP}/B_M6_x/comparacion_x_vs_iso.json', 'A_pico_a'),
     'Con solo 100 f el pico isótropo de M6', '§4', dict(resuelto='cota', estado='histórica (superada por P7-B5)',
     limite='es el pico interpolado de la rejilla de 100 f; el máximo de la rejilla es 0.683')),
]:
    fila(id, afirm, cif, '%' if id in ('P7-A4', 'P7-A5', 'P7-A6') else '-', P7, sec, ancla, spec, **extra)

# ---- P14: columna isótropa frente a anisótropa (RESULTADOS_ANISO.md) ---------------------------------------------
_TP, _T100 = f'{F3}/anisotropo/tabla_picos.csv', f'{F3}/anisotropo/tabla_100f.csv'
CN = f'{F3}/anisotropo/corridas'
_AN = 'a escala 1 F5 en AVISO: diferencias del modelo homogeneizado fuera de su rango de validez; orientación D3 [SUPUESTO]'
_RES8 = [('mm_pe_jfm_e1', '522 Hz'), ('wm_polimida_jfm_e1', '640 Hz'), ('conectada_wm_e1', '197 Hz (1.ª banda)'),
         ('conectada_wm_e1', '830 Hz (2.ª banda)'), ('cerrada_wm_e1', '407 Hz (1.ª banda)'), ('cerrada_wm_e1', '955 Hz (2.ª banda)'),
         ('mixta_wm_e1', '197 Hz (1.ª banda)'), ('mixta_wm_e1', '830 Hz (2.ª banda)')]
_DA8 = [('abs', ('celda2', _TP, {'caso': c, 'pico': p}, 'dA_pico')) for c, p in _RES8]
for id, afirm, cif, spec, ancla, extra in [
    ('ANI-1', '|ΔA_pico| en los 8 picos comparables: mínimo', '0.06', ('min_de', _DA8), 'está entre 0.06 y 0.21', dict(validacion='umbral 0.03 de P7: NO PASA')),
    ('ANI-2', '|ΔA_pico| en los 8 picos comparables: máximo', '0.21', ('max_de', _DA8), 'está entre 0.06 y 0.21', dict(validacion='umbral 0.03 de P7: NO PASA')),
    ('ANI-3', 'cerrada WM 955 Hz, forma isótropa', '0.967', ('celda2', _TP, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda)'}, 'A_iso'),
     'El mayor cambio es el de la cerrada WM', dict(resuelto='resuelto', tambien=[(RES, '0.967 → 0.753')])),
    ('ANI-4', 'cerrada WM 955 Hz, forma anisótropa (canales en x)', '0.753', ('celda2', _TP, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda)'}, 'A_x'),
     'El mayor cambio es el de la cerrada WM', dict(resuelto='resuelto', etiqueta='SUPUESTO (orientación D3)', tambien=[(RES, '0.967 → 0.753')])),
    ('ANI-5', 'mixta WM 197 Hz, isótropa', '0.724', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '197 Hz (1.ª banda)'}, 'A_iso'), '0.724 → 0.821', dict(resuelto='resuelto')),
    ('ANI-6', 'mixta WM 197 Hz, anisótropa (sube)', '0.821', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '197 Hz (1.ª banda)'}, 'A_x'), '0.724 → 0.821',
     dict(resuelto='resuelto', etiqueta='SUPUESTO (orientación D3)')),
    ('ANI-7', 'mixta WM 197 Hz: aumento con canales en x', '0.10', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '197 Hz (1.ª banda)'}, 'dA_pico'), '0.724 → 0.821', {}),
    ('ANI-8', 'corrimiento de frecuencia, peor de los 8 picos que PASAN el 1 %', '0.73 %',
     ('por', ('max_de', [('abs', ('celda2', _TP, {'caso': c, 'pico': p}, 'df_rel')) for c, p in _RES8 + [('dead_end_wm_e1', '713 Hz (agudo)'), ('mixta_wm_e1', '713 Hz (agudo)')]
                         if (c, p) not in (('wm_polimida_jfm_e1', '640 Hz'), ('cerrada_wm_e1', '407 Hz (1.ª banda)'))]), 100),
     'Se corre ≤ 0.73 %', dict(validacion='umbral 1 % de P7: PASA')),
    ('ANI-9', 'corrimiento de frecuencia, wm_polimida celda JFM', '−1.05 %', ('por', ('celda2', _TP, {'caso': 'wm_polimida_jfm_e1', 'pico': '640 Hz'}, 'df_rel'), 100),
     'Se corre ≤ 0.73 %', dict(validacion='umbral 1 %: NO PASA')),
    ('ANI-10', 'corrimiento de frecuencia, cerrada WM 1.ª banda', '−1.00 %', ('por', ('celda2', _TP, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda)'}, 'df_rel'), 100),
     'banda de la cerrada WM (−1.00 %', dict(validacion='umbral 1 %: NO PASA (al límite)')),
    ('ANI-11', 'fuera de todos los picos (±35 Hz), máx |ΔA| en los casos WM', '0.007',
     ('max_de', [('celda', _T100, 'caso', c, 'max_dA_fuera_de_todos_los_picos') for c in ('conectada_wm_e1', 'cerrada_wm_e1', 'dead_end_wm_e1', 'mixta_wm_e1')]),
     'max|ΔA| ≤ 0.007 en los casos WM', dict(validacion='umbral 0.01: PASA')),
    ('ANI-12', 'fuera de los picos, mm_pe celda JFM', '0.011', ('celda', _T100, 'caso', 'mm_pe_jfm_e1', 'max_dA_fuera_de_todos_los_picos'),
     'y en wm_polimida con celda JFM es de 0.011 y 0.023', dict(validacion='umbral 0.01: NO PASA (al límite)')),
    ('ANI-13', 'fuera de los picos, wm_polimida celda JFM', '0.023', ('celda', _T100, 'caso', 'wm_polimida_jfm_e1', 'max_dA_fuera_de_todos_los_picos'),
     'y en wm_polimida con celda JFM es de 0.011 y 0.023', dict(validacion='umbral 0.01: NO PASA')),
    ('ANI-14', 'A medio baja con canales en x: extremo inferior (wm_polimida JFM)', '3 %',
     ('pct', ('celda', _T100, 'caso', 'wm_polimida_jfm_e1', 'A_medio_iso'), ('celda', _T100, 'caso', 'wm_polimida_jfm_e1', 'A_medio_x')), 'baja entre un 3 %', {}),
    ('ANI-15', 'A medio baja con canales en x: extremo superior (cerrada WM)', '23 %',
     ('pct', ('celda', _T100, 'caso', 'cerrada_wm_e1', 'A_medio_iso'), ('celda', _T100, 'caso', 'cerrada_wm_e1', 'A_medio_x')), 'en dead_end no cambia', {}),
    ('ANI-16', 'eta_p = 0.001, dead_end 713 Hz: ΔA_pico x − iso', '+0.0006',
     ('dif', ('max', caso('E_W_dead_end_e1_0.001_714.2-714.8-31', CW)), ('max', caso('dead_end_wm_e1_etap0.001_x_714.2-714.8-31', CN))),
     '| dead_end WM, eta_p = 0.001', dict(etiqueta='SUPUESTO (eta_p y orientación)', resuelto='resuelto', validacion='umbral 0.03: PASA', sec='§4.3')),
    ('ANI-17', 'eta_p = 0.001, dead_end 713 Hz: Δf/f', '−0.008 %',
     ('pct', ('fmax', caso('E_W_dead_end_e1_0.001_714.2-714.8-31', CW)), ('fmax', caso('dead_end_wm_e1_etap0.001_x_714.2-714.8-31', CN))),
     '| dead_end WM, eta_p = 0.001', dict(etiqueta='SUPUESTO (eta_p y orientación)', resuelto='resuelto', validacion='umbral 1 %: PASA', sec='§4.3')),
]:
    sec = extra.pop('sec', '§1')
    extra.setdefault('limite', _AN)
    fila(id, afirm, cif, '%' if '%' in cif else '-', ANI, sec, ancla, spec, **extra)
fila('ANI-18', 'conectada WM, 1.ª banda (197 Hz), forma isótropa: cota con paso 0.25 Hz', '0.6872', '-', ANI, '§4.1', '| conectada WM | 1.ª banda',
     ('celda2', _TP, {'caso': 'conectada_wm_e1', 'pico': '197 Hz (1.ª banda)'}, 'A_iso'), resuelto='cota', limite=_AN,
     validacion='31.6 % frente al paso anterior: no resuelto')

# ---- P15: forma x en los casos que P14 no cubrió (anisotropo2/RESULTADOS_ANISO2.md; aplicado con aprobación del usuario, 2026-11-22) ----
ANI2 = f'{F3}/anisotropo2/RESULTADOS_ANISO2.md'
_TP2 = f'{F3}/anisotropo2/tabla_picos2.csv'
_c2 = lambda caso, pico, col: ('celda2', _TP2, {'caso': caso, 'pico': pico}, col)
_ETA2 = [(m, f'890 Hz, eta_p = {e} [SUPUESTO]') for m in ('dead_end_jfm_e1', 'mixta_jfm_e1') for e in ('0.001', '0.003', '0.01', '0.03', '0.1')]
_ESC2 = [('M5_e01', '636 Hz (pico ancho; rejilla de 100 f)'), ('M7_e01', '358 Hz, eta_p = 0.1 [SUPUESTO]')] + \
        [(c, '700 Hz (pico ancho; rejilla de 100 f)') for c in ('mm_pe_jfm_e005', 'pet_6um_jfm_e005', 'wm_polimida_jfm_e005')] + \
        [('pet_6um_jfm_e1', f'{q} Hz') for q in ('538', '748', '993')]
_BANDA_WM = '2.ª banda: máximo de la banda (iso 955 Hz de P14, x 942 Hz)'
_SD3, _SED3 = 'SUPUESTO (orientación D3)', 'SUPUESTO (eta_p y orientación)'
for id, afirm, cif, spec, extra in [
    ('ANI2-1', 'conectada JFM 262 Hz, forma x', '0.9439', _c2('conectada_jfm_e1', '262 Hz', 'A_x'), dict(resuelto='resuelto', etiqueta=_SD3)),
    ('ANI2-2', 'conectada JFM 262 Hz, isótropa, resuelto con 0.05 Hz', '0.9805', _c2('conectada_jfm_e1', '262 Hz', 'A_iso'), dict(resuelto='resuelto')),
    ('ANI2-3', 'mixta JFM 262 Hz, forma x', '0.9441', _c2('mixta_jfm_e1', '262 Hz', 'A_x'), dict(resuelto='resuelto', etiqueta=_SD3)),
    ('ANI2-4', 'cerrada JFM, máximo del grupo 245–281 Hz, forma x (249.33 Hz)', '0.9992',
     _c2('cerrada_jfm_e1', 'grupo 245–281 Hz: máximo del grupo', 'A_x'), dict(resuelto='resuelto', etiqueta=_SD3)),
    ('ANI2-5', 'dead_end JFM 890 Hz, eta_p = 0, forma x (891.710 Hz)', '0.9945',
     _c2('dead_end_jfm_e1', '890 Hz: máximo de la banda', 'A_x'), dict(resuelto='resuelto', etiqueta=_SD3)),
    ('ANI2-6', 'mixta JFM 890 Hz, eta_p = 0, forma x (890.384 Hz)', '0.9884',
     _c2('mixta_jfm_e1', '890 Hz: máximo de la banda', 'A_x'), dict(resuelto='resuelto', etiqueta=_SD3)),
    ('ANI2-7', '890 Hz con eta_p 0.001–0.1, forma x: mínimo', '0.603', ('min_de', [_c2(c, q, 'A_x') for c, q in _ETA2]),
     dict(resuelto='resuelto', etiqueta=_SED3)),
    ('ANI2-7b', '890 Hz con eta_p 0.001–0.1, forma x: máximo', '0.986', ('max_de', [_c2(c, q, 'A_x') for c, q in _ETA2]),
     dict(resuelto='resuelto', etiqueta=_SED3)),
    ('ANI2-8', '890 Hz con pérdida: max |ΔA| x − iso', '0.016', ('max_de', [('abs', _c2(c, q, 'dA_pico')) for c, q in _ETA2]),
     dict(etiqueta=_SED3, validacion='umbral 0.03 de P7: PASA')),
    ('ANI2-9', 'cerrada WM, 2.ª banda, eta_p = 0: máximo x (942.3 Hz)', '0.8879', _c2('cerrada_wm_e1', _BANDA_WM, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3)),
    ('ANI2-10', 'cerrada WM, 2.ª banda: ΔA entre los máximos de banda (x 942.3 Hz − iso 955.25 Hz)', '−0.079', _c2('cerrada_wm_e1', _BANDA_WM, 'dA_pico'),
     dict(etiqueta=_SD3, validacion='umbral 0.03 de P7: NO PASA')),
    ('ANI2-11', 'cerrada WM, 2.ª banda, eta_p = 0, isótropa bajo 945.5 Hz (941.3 Hz)', '0.9197',
     _c2('cerrada_wm_e1', '942 Hz (2.ª banda, máximo nuevo bajo 945.5 Hz)', 'A_iso'), dict(resuelto='resuelto')),
    ('ANI2-12', 'escalas 0.1 y 0.05 y pet_6um e1: max |ΔA| de pico', '0.008', ('max_de', [('abs', _c2(c, q, 'dA_pico')) for c, q in _ESC2]),
     dict(resuelto='resuelto', etiqueta=_SD3, validacion='umbral 0.03 de P7: PASA')),
    ('ANI2-13', 'cerrada JFM 261 Hz, isótropa, resuelto con 0.01 Hz', '0.9596', _c2('cerrada_jfm_e1', '261 Hz (solo iso: desaparece en x)', 'A_iso'),
     dict(resuelto='resuelto')),
    ('ANI2-14', '|ΔA_pico| máximo de los 8 picos de P14, con la 2.ª banda WM comparada por su máximo de banda', '0.17',
     ('max_de', [d for d in _DA8 if d[1][2] != {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda)'}] + [('abs', _c2('cerrada_wm_e1', _BANDA_WM, 'dA_pico'))]),
     dict(validacion='umbral 0.03 de P7: NO PASA')),
]:
    extra.setdefault('limite', _AN)
    fila(id, afirm, cif, '-', ANI2, '§6', f'| {id} |', spec, **extra)
for _r in FILAS:
    _r['estado'] = {'ANI-2': 'histórica (superada por ANI2-14: la 2.ª banda WM comparada por su máximo de banda, en 942.3 Hz en la forma x)',
                    'ANI-4': 'histórica (superada por ANI2-9: el máximo x de la 2.ª banda WM está en 942.3 Hz, bajo las ventanas de P14)',
                    'T5-R51-C1': 'histórica (superada por ANI2-2: resuelto con 0.05 Hz en P15)'}.get(_r['id'], _r['estado'])


# ---- empaquetado (2026-11-23): filas FX de TABLA_FORMA_X.md sin fila propia en el índice (proponer_filas_fx.py) ----
_TFX = f'{F3}/TABLA_FORMA_X.md'
for id, afirm, cif, spec, extra in [
    ('FX-1', 'forma x: cerrada_jfm_e1, 245 Hz (P15), A del máximo', '0.3726', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '245 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-3', 'forma x: cerrada_jfm_e1, 251 Hz (x: 249 Hz) (P15), A del máximo', '0.9992', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '251 Hz (x: 249 Hz)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-4', 'forma x: cerrada_jfm_e1, 255 Hz (solo x: aparece) (P15), A del máximo', '0.8215', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '255 Hz (solo x: aparece)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-6', 'forma x: cerrada_jfm_e1, 281 Hz (x: 279 Hz) (P15), A del máximo', '0.2144', ('celda2', _TP2, {'caso': 'cerrada_jfm_e1', 'pico': '281 Hz (x: 279 Hz)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-8', 'forma x: dead_end_jfm_e1, 890.2 Hz (solo x: 2.º máximo) (P15), A del máximo', '0.9490', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890.2 Hz (solo x: 2.º máximo)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-10', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.9858', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-11', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.8464', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-12', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9246', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-13', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.9669', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-14', 'forma x: dead_end_jfm_e1, 890 Hz, eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.6089', ('celda2', _TP2, {'caso': 'dead_end_jfm_e1', 'pico': '890 Hz, eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-17', 'forma x: mixta_jfm_e1, 891.5 Hz (solo x: 2.º máximo) (P15), A del máximo', '0.8716', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '891.5 Hz (solo x: 2.º máximo)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p15.png')),
    ('FX-18', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.9776', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-19', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.8307', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-20', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9291', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-21', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.9606', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-22', 'forma x: mixta_jfm_e1, 890 Hz, eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.6025', ('celda2', _TP2, {'caso': 'mixta_jfm_e1', 'pico': '890 Hz, eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-23', 'forma x: mm_pe_jfm_e1, 522 Hz (P14), A del máximo', '0.7069', ('celda2', _TP, {'caso': 'mm_pe_jfm_e1', 'pico': '522 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p14a.png')),
    ('FX-24', 'forma x: pet_6um_jfm_e1, 538 Hz (P15), A del máximo', '0.2455', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e1', 'pico': '538 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-25', 'forma x: pet_6um_jfm_e1, 748 Hz (P15), A del máximo', '0.2851', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e1', 'pico': '748 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-26', 'forma x: pet_6um_jfm_e1, 993 Hz (P15), A del máximo', '0.2342', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e1', 'pico': '993 Hz'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-32', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.5564', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-33', 'forma x: cerrada_wm_e1, 942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.9987', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-34', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda, máximo original), eta_p = 0.001 [SUPUESTO] (P15), A del máximo', '0.7495', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda, máximo original), eta_p = 0.001 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-35', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.7552', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-36', 'forma x: cerrada_wm_e1, 942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.9339', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '942 Hz (2.ª banda, máximo nuevo bajo 943 Hz), eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-37', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda, máximo original), eta_p = 0.003 [SUPUESTO] (P15), A del máximo', '0.8989', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda, máximo original), eta_p = 0.003 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-38', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9925', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-39', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda), eta_p = 0.01 [SUPUESTO] (P15), A del máximo', '0.9922', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda), eta_p = 0.01 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-40', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.8538', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-41', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda), eta_p = 0.03 [SUPUESTO] (P15), A del máximo', '0.7717', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda), eta_p = 0.03 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-42', 'forma x: cerrada_wm_e1, 407 Hz (1.ª banda), eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.4388', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '407 Hz (1.ª banda), eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-43', 'forma x: cerrada_wm_e1, 955 Hz (2.ª banda), eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.3827', ('celda2', _TP2, {'caso': 'cerrada_wm_e1', 'pico': '955 Hz (2.ª banda), eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-45', 'forma x: conectada_wm_e1, 830 Hz (2.ª banda) (P14), A del máximo', '0.8214', ('celda2', _TP, {'caso': 'conectada_wm_e1', 'pico': '830 Hz (2.ª banda)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p14a.png')),
    ('FX-46', 'forma x: dead_end_wm_e1, 713 Hz (agudo) (P14), A del máximo', '0.9876', ('celda2', _TP, {'caso': 'dead_end_wm_e1', 'pico': '713 Hz (agudo)'}, 'A_x'),
     dict(resuelto='cota', etiqueta=_SD3, figura='figuras/fig_p14b.png')),
    ('FX-48', 'forma x: mixta_wm_e1, 713 Hz (agudo) (P14), A del máximo', '0.9469', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '713 Hz (agudo)'}, 'A_x'),
     dict(resuelto='cota', etiqueta=_SD3, figura='figuras/fig_p14b.png')),
    ('FX-49', 'forma x: mixta_wm_e1, 830 Hz (2.ª banda) (P14), A del máximo', '0.8162', ('celda2', _TP, {'caso': 'mixta_wm_e1', 'pico': '830 Hz (2.ª banda)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='figuras/fig_p14b.png')),
    ('FX-50', 'forma x: M5_e01, 636 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.2009', ('celda2', _TP2, {'caso': 'M5_e01', 'pico': '636 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-52', 'forma x: M7_e01, 358 Hz, eta_p = 0.1 [SUPUESTO] (P15), A del máximo', '0.4067', ('celda2', _TP2, {'caso': 'M7_e01', 'pico': '358 Hz, eta_p = 0.1 [SUPUESTO]'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SED3, figura='no')),
    ('FX-54', 'forma x: mm_pe_jfm_e005, 700 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.3259', ('celda2', _TP2, {'caso': 'mm_pe_jfm_e005', 'pico': '700 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-55', 'forma x: pet_6um_jfm_e005, 700 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.3262', ('celda2', _TP2, {'caso': 'pet_6um_jfm_e005', 'pico': '700 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
    ('FX-56', 'forma x: wm_polimida_jfm_e005, 700 Hz (pico ancho; rejilla de 100 f) (P15), A del máximo', '0.3259', ('celda2', _TP2, {'caso': 'wm_polimida_jfm_e005', 'pico': '700 Hz (pico ancho; rejilla de 100 f)'}, 'A_x'),
     dict(resuelto='resuelto', etiqueta=_SD3, figura='no')),
]:
    fila(id, afirm, cif, '-', _TFX, 'tabla principal', f'| {id} |', spec, **extra)


# ---- tarea_3: impacto de la corrección de lame() (resultados_regenerados/INFORME_IMPACTO.md) ----------------------
_RN, _RA = 'resultados_regenerados/2026-11-12', 'resultados_regenerados/2026-11-12_codigo_previo_lame'
_LAME = 'R y A: solo cambia lame(); sensibilidades: mezclan lame() y la linealización P13 (no separables)'
_T3 = [('tarea3_rapido', '4.3181e-03', '754.5', '1.5901e-02', '900.0', '72.8 %', 'dA_por_eta_s(+1sigma)', '117 %'),
       ('tarea3_materiales_EPDM', '5.4765e-03', '345.5', '1.8358e-02', '972.7', '70.2 %', 'dA_por_eta_s(+1sigma)', '116 %'),
       ('tarea3_materiales_silicona', '2.9487e-03', '409.1', '1.7630e-02', '845.5', '83.3 %', 'dA_por_eta_s(+1sigma)', '106 %'),
       ('tarea3_materiales_poliuretano_elastomero', '4.6048e-03', '445.5', '5.5749e-03', '363.6', '17.4 %', 'dA_por_nu_s(+1sigma)', '425 %'),
       ('tarea3_materiales_corcho', '3.0709e-02', '290.9', '5.6899e-02', '800.0', '46 %', 'dA_por_eta_s(+1sigma)', '101 %'),
       ('tarea3_materiales_resina_epoxi', '5.5655e-05', '1000.0', '1.6114e-05', '1000.0', '245 %', 'dR_abs_por_nu_s(+1sigma)', '1.02e+03 %')]
for c, An, fn, Aa, fa, cp, colS, cS in _T3:
    if c == 'tarea3_rapido':
        nue, ant, anc = f'{_RN}/{c}/resultados_tarea3.csv', 'git:7108232^:regresion/referencias/tarea_3/tarea3_rapido/resultados_tarea3.csv', f'| {c} | git'
    else:
        m = c.replace('tarea3_materiales_', '')
        nue, ant, anc = f'{_RN}/{c}/resultados_tarea3_{m}.csv', f'{_RA}/{c}/resultados_tarea3_{m}.csv', f'| {c} | recalculado'
    k = c.replace('tarea3_materiales_', '').replace('tarea3_', '')
    lim = 'A del orden de 1e-5: el % es grande pero la diferencia absoluta es inapreciable' if 'epoxi' in c else _LAME
    fila(f'T3-{k}-A', f'{c}: pico de A con el código corregido', An, '-', IMP, 'R y A', anc, ('max', nue), limite=lim,
         figura='rehacer: sí (criterio aprobado)')
    fila(f'T3-{k}-f', f'{c}: frecuencia de ese pico', fn, 'Hz', IMP, 'R y A', anc, ('fmax', nue), limite=lim)
    fila(f'T3-{k}-Aa', f'{c}: pico de A con lame() mal leído — histórica', Aa, '-', IMP, 'R y A', anc, ('max', ant),
         estado=f'histórica (superada por T3-{k}-A)')
    fila(f'T3-{k}-fa', f'{c}: frecuencia del pico antiguo — histórica', fa, 'Hz', IMP, 'R y A', anc, ('fmax', ant),
         estado=f'histórica (superada por T3-{k}-f)')
    fila(f'T3-{k}-cp', f'{c}: cambio relativo del pico de A', cp, '%', IMP, 'R y A', anc, ('por', ('cambio_pico', nue, ant), 100), limite=lim)
    fila(f'T3-{k}-cS', f'{c}: mayor cambio en sensibilidades ({colS}); las sensibilidades antiguas quedan superadas', cS, '%', IMP,
         'Sensibilidad e incertidumbre', f'| {c} | `', ('por', ('cambio_rel', nue, ant, colS + ' [-]'), 100),
         limite=_LAME, estado='las sensibilidades antiguas de tarea_3 son históricas', figura='figura de bandas: rehacer')


# ---- tarea_3: validación independiente del camino elástico (regresion/validacion_elastica/INFORME.md) -----------
_VR = 'regresion/validacion_elastica/etapa3_resumen.csv'
_VA = 'valida tarea3_rapido.py en losa 1D y en las 3 columnas de producción; no cubre lo listado en INFORME.md §5'
for mat, dR, dA, dRi, dAi in [('EPDM', '1.16e-3', '6.8e-5', '6.48e-2', '1.21e-1'), ('silicona', '1.16e-3', '6.0e-5', '8.67e-2', '1.65e-1'),
                              ('corcho', '1.16e-3', '2.3e-6', '1.95e-2', '1.17e-2')]:
    anc = f'| {mat} ('
    for suf, col, cif, caso_, est in [('dR', 'max_dR', dR, f'losa_{mat}', 'vigente'), ('dA', 'max_dA', dA, f'losa_{mat}', 'vigente'),
                                      ('dRi', 'max_dR', dRi, f'losa_{mat}_inter', 'control negativo (λ↔μ, el error de 2026-11)'),
                                      ('dAi', 'max_dA', dAi, f'losa_{mat}_inter', 'control negativo (λ↔μ, el error de 2026-11)')]:
        fila(f'VEL-A-{mat}-{suf}', f'A, losa {mat}: {col.replace("max_", "máx |")}| frente a la solución analítica ({caso_})', cif, '-', VEL, '§3.1', anc,
             ('celda', _VR, 'caso', caso_, col), validacion='A: losa contra solución analítica (pasa con λ, μ correctos; falla con λ↔μ)',
             limite=_VA, estado=est)
fila('VEL-A-rig', 'A, control rígido: |dA| (R = 1 exacto)', '9.0e-12', '-', VEL, '§3.1', '| control rígido', ('celda', _VR, 'caso', 'losa_rigido', 'max_dA'), limite=_VA)
fila('VEL-A-conv', 'convergencia: |dR| EPDM con la malla 0.5', '1.5e-5', '-', VEL, '§3.2', 'coinciden hasta |dR| = 1.5e-5',
     ('celda', _VR, 'caso', 'conv_EPDM_m0.5', 'max_dR'), validacion='el error baja al afinar; con λ↔μ se estanca', limite=_VA)
fila('VEL-A-convi', 'convergencia: |dA| EPDM con λ↔μ se estanca (malla 0.5)', '1.01e-1', '-', VEL, '§3.2', '| \\|dA\\| EPDM con λ↔μ',
     ('celda', _VR, 'caso', 'conv_EPDM_inter_m0.5', 'max_dA'), estado='control negativo', limite=_VA)
for geo, mat, B2, B2i, coc, iv in [('losa', 'EPDM', '3.1e-11', '0.42', '0.5789', None), ('losa', 'silicona', '3.1e-11', '0.47', '0.5306', None),
                                   ('losa', 'corcho', '8.8e-11', '0.50', '1.5000', None), ('col', 'EPDM', '1.7e-10', '0.56', None, '0.111'),
                                   ('col', 'silicona', '1.5e-10', '0.75', None, '0.038'), ('col', 'corcho', '9.1e-11', '2.71', None, '1.422')]:
    anc = f"| {'losa' if geo == 'losa' else '3 columnas'} | {mat} |"
    fila(f'VEL-B-{geo}-{mat}', f'B2 (balance de potencia), {geo} {mat}', B2, '-', VEL, '§3.3', anc, ('celda', _VR, 'caso', f'{geo}_{mat}', 'B2'),
         validacion='B: conservación de la energía del sistema discreto', limite=_VA)
    fila(f'VEL-B-{geo}-{mat}-i', f'B2 con λ↔μ, {geo} {mat} (debe fallar)', B2i, '-', VEL, '§3.3', anc, ('celda', _VR, 'caso', f'{geo}_{mat}_inter', 'B2'),
         estado='control negativo', limite=_VA)
    if coc:
        fila(f'VEL-B-{geo}-{mat}-c', f'P_ref/P_entrada con λ↔μ, losa {mat} (= M/M′ de DERIVACION.md 4.2)', coc, '-', VEL, '§3.3', anc,
             ('celda', _VR, 'caso', f'{geo}_{mat}_inter', 'B2_cociente_min'), estado='control negativo', limite=_VA)
    if iv:
        fila(f'VEL-B-{geo}-{mat}-I', f'∫|tr ε|²/∫ε:ε̄, columnas {mat}', iv, '-', VEL, '§3.3', anc, ('celda', _VR, 'caso', f'{geo}_{mat}', 'I_vol_sobre_I_dev'), limite=_VA)
fila('VEL-C-1', 'C: control con la línea del error histórico `mu_, lm_ = lame(...)` (debe fallar)', '23', '-', VEL, '§3.4', 'línea del error histórico',
     None, estado='control negativo', sin_origen='lo imprime prueba_ley_constitutiva.py (~10 s, sin FEM); no hay log rastreado')


# ---- decisiones del usuario sobre las discrepancias (consulta de cierre de la Etapa 1, 2026-11-16) --------------
for _r in FILAS:
    if _r['id'] == 'T5-R51-MX91':
        _r['limite'] = ('DISCREPA por doble redondeo (0.082471 → 0.0825 → 0.083). Decisión del usuario: el valor correcto es 0.082; '
                        'RESULTADOS.md no se cambia')


# ---- textos agregados en la Etapa 3 (aprobados por el usuario, 2026-11-16): sus cifras se verifican aquí ----------
_E3 = {'T5-R51-MX0002': [(RES, 'resuelto a 0.002 Hz: 0.8821')], 'T5-R51-MXf': [(RES, 'resuelto a 0.002 Hz: 0.8821')],
       'T5-R51-DE0002': [(RES, 'resuelto a 0.002 Hz: 0.9543')], 'T5-R51-DEf': [(RES, 'resuelto a 0.002 Hz: 0.9543')],
       'ANI-18': [(RES, 'la cota sube a ≥ 0.6872')], 'WM-4': [(AMP, 'con l_DE = 15 mm el pico pasa a 713 Hz')],
       'WM-6': [(AMP, 'con l_DE = 15 mm el pico pasa a 713 Hz')]}
for _i in ('AMP-1', 'AMP-2', 'AMP-3', 'AMP-4', 'AMP-5', 'AMP-6', 'AMP-7', 'AMP-8', 'AMP-9'):
    _E3[_i] = [(RES, '~~P4~~ **hecho**')]
for _r in FILAS:
    _r['tambien'] += _E3.get(_r['id'], [])


# ---------------------------------------------------------------------------------------------------------------
def figura_de_caso(r):
    """Si la fila no tiene figura y su origen es un caso de la campaña con `figura_R_A_<caso>.png`, la devuelve."""
    if r['figura'] != 'no' or r['origen'] is None:
        return r['figura']
    for m in re.finditer(r'resultados_fase3/campana/([A-Z0-9]+)/corrida/', repr(r['origen'])):
        png = f'{F3}/campana/{m.group(1)}/figura_R_A_{m.group(1)}.png'
        if os.path.exists(os.path.join(RAIZ, png)):
            return f'campana/{m.group(1)}/figura_R_A_{m.group(1)}.png'
    return 'no'


def verificar():
    filas = []
    for r in FILAS:
        t_estado, t_linea = en_texto(r['doc'], r['ancla'], r['cifra'])
        if r['origen'] is None:
            o_estado, valor = 'SIN_ORIGEN', None
        else:
            try:
                valor = leer(r['origen'])
                o_estado = comparar(r['cifra'], valor, r['sup'])
            except Exception as e:  # noqa: BLE001 - se reporta, no se oculta
                o_estado, valor = f'ERROR ({type(e).__name__}: {e})', None
        otros = []
        for d2, a2 in r['tambien']:
            e2, l2 = en_texto(d2, a2, r['cifra'])
            otros.append((d2, a2, e2, l2))
        filas.append(dict(r, texto=t_estado, linea=t_linea, valor=valor, verif=o_estado, otros=otros, figura=figura_de_caso(r)))
    return filas


def informe(filas):
    out = []
    p = out.append
    p('Salida de indice_verificar.py (no editar a mano: se regenera)')
    p(f'Filas: {len(filas)}')
    cuenta = {}
    for r in filas:
        k = r['verif'].split(' ')[0]
        cuenta[k] = cuenta.get(k, 0) + 1
    p('Origen: ' + ', '.join(f'{k} {v}' for k, v in sorted(cuenta.items())))
    ct = {}
    for r in filas:
        ct[r['texto']] = ct.get(r['texto'], 0) + 1
    p('Texto:  ' + ', '.join(f'{k} {v}' for k, v in sorted(ct.items())))
    p('')
    p('== Discrepancias y errores (no se corrigen: se consultan) ==')
    for r in filas:
        if r['verif'].startswith(('DISCREPA', 'ERROR')) or r['texto'] != 'TEXTO_OK':
            v = 'None' if r['valor'] is None else f"{r['valor']:.6g}"
            p(f"{r['id']}: escrita {r['cifra']} | origen {v} | {r['verif']} | {r['texto']} ({r['doc']} l. {r['linea']})")
    p('')
    p('== La misma cifra en otros documentos (campo tambien) ==')
    for r in filas:
        for d2, a2, e2, l2 in r['otros']:
            p(f"{r['id']}: {r['cifra']} en {d2} (ancla {a2!r}) -> {e2} l. {l2}")
    p('')
    p('== Todas las filas ==')
    for r in filas:
        v = '—' if r['valor'] is None else f"{r['valor']:.6g}"
        p(f"{r['id']:<12} {r['cifra']:>10} {v:>12}  {r['verif']:<18} {r['texto']:<14} {r['doc']} l. {r['linea']}")
    return '\n'.join(out) + '\n'


def tabla_md(filas):
    cab = ['id', 'afirmación', 'cifra', 'unidad', 'origen (documento, sección, línea)', 'CSV o log', 'etiqueta',
           'resuelto o cota', 'validación', 'límite', 'figura', 'estado', 'verificación']
    cuenta = {}
    for r in filas:
        k = r['verif'].split(' ')[0]
        cuenta[k] = cuenta.get(k, 0) + 1
    n_txt = sum(r['texto'] == 'TEXTO_OK' for r in filas)
    n_hist = sum(r['estado'].startswith('histórica') for r in filas)
    L = [f'{len(filas)} filas ({n_hist} históricas). Origen: ' + ', '.join(f'{k} {v}' for k, v in sorted(cuenta.items()))
         + f'. Texto: {n_txt} de {len(filas)} encontradas junto a su ancla. (Tabla generada por `indice_verificar.py --tabla`.)', '',
         '| ' + ' | '.join(cab) + ' |', '|' + '---|' * len(cab)]
    for r in filas:
        org = describir(r['origen']) if r['origen'] else f"sin origen: {r['sin_origen']}"
        ver = r['verif'].split(' (')[0] + ('' if r['texto'] == 'TEXTO_OK' else f" / {r['texto']}")
        celdas = [r['id'], r['afirmacion'], r['cifra'], r['unidad'],
                  f"`{os.path.basename(r['doc'])}` {r['seccion']}, l. {r['linea']}", org, r['etiqueta'], r['resuelto'],
                  r['validacion'], r['limite'], r['figura'], r['estado'], ver]
        L.append('| ' + ' | '.join(str(c).replace('|', '\\|') for c in celdas) + ' |')
    return '\n'.join(L)


def tabla_historicas(filas):
    """Cifras superadas: la vieja, por qué y la que la reemplaza (cuando el estado nombra una fila del índice)."""
    por_id = {r['id']: r for r in filas}
    L = ['| id (cifra superada) | documento | cifra vieja | verificación de la vieja | superada por | cifra vigente |',
         '|---|---|---|---|---|---|']
    for r in filas:
        if not r['estado'].startswith('histórica'):
            continue
        ids = [i for i in re.findall(r'[A-Z][A-Z0-9]*(?:-[A-Za-z0-9_]+)+', r['estado']) if i in por_id]
        nuevo = ', '.join(f"{i}: {por_id[i]['cifra']}" for i in ids) if ids else '—'
        motivo = r['estado'].replace('|', '\\|')
        L.append(f"| {r['id']} | `{os.path.basename(r['doc'])}` l. {r['linea']} | {r['cifra']} | {r['verif'].split(' (')[0]} | {motivo} | {nuevo} |")
    return '\n'.join(L)


def main():
    filas = verificar()
    txt = informe(filas)
    with open(os.path.join(RAIZ, F3, 'indice_verificar_salida.txt'), 'w', encoding='utf-8') as fh:
        fh.write(txt)
    print('\n'.join(txt.split('\n')[:3]))
    if '--tabla' in sys.argv:
        ruta = os.path.join(RAIZ, F3, 'INDICE_TESIS.md')
        with open(ruta, encoding='utf-8') as fh:
            doc = fh.read()
        ini, fin = '<!-- TABLA GENERADA: INICIO -->', '<!-- TABLA GENERADA: FIN -->'
        a, b = doc.index(ini) + len(ini), doc.index(fin)
        doc = doc[:a] + '\n' + tabla_md(filas) + '\n' + doc[b:]
        ini, fin = '<!-- HISTORICAS GENERADA: INICIO -->', '<!-- HISTORICAS GENERADA: FIN -->'
        if ini in doc:
            a, b = doc.index(ini) + len(ini), doc.index(fin)
            doc = doc[:a] + '\n' + tabla_historicas(filas) + '\n' + doc[b:]
        with open(ruta, 'w', encoding='utf-8') as fh:
            fh.write(doc)
    return 0


if __name__ == '__main__':
    sys.exit(main())
