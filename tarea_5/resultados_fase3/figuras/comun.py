"""Funciones comunes de las figuras de resumen (carpeta figuras/). Solo LEEN CSV/JSON versionados; no corren el FEM.

Uso desde cada script fig_*.py:
    import comun
    fig, ax = comun.figura(alto_cm=7.0)
    f, A, R = comun.leer('campana/ZG1/corrida/resultados_tarea5_permeo_jfm_cerrada.csv')
    comun.guardar(fig, 'fig_p2c_paso')        # escribe fig_p2c_paso.png (300 dpi) y fig_p2c_paso.pdf (vectorial, fuentes incrustadas)

Fuente: por defecto la primera disponible de FUENTES (aquí, Liberation Serif, de métricas iguales a Times New Roman).
Para regenerar con otra: FIGURAS_FUENTE="Times New Roman" python fig_xxx.py
Rutas: relativas a tarea_5/resultados_fase3/ (FASE3) o a la raíz del repositorio (RAIZ).
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

AQUI = os.path.dirname(os.path.abspath(__file__))
FASE3 = os.path.dirname(AQUI)
RAIZ = os.path.dirname(os.path.dirname(FASE3))
CM = 1 / 2.54
ANCHO_CM = 16.5
FUENTES = ['Times New Roman', 'Liberation Serif', 'Tinos', 'STIX Two Text', 'STIXGeneral']

# Series legibles en blanco y negro: color de luminancia distinta + estilo de línea + marcador.
SERIES = [
    dict(color='#000000', ls='-', marker='o'),
    dict(color='#0072B2', ls='--', marker='s'),
    dict(color='#D55E00', ls='-.', marker='^'),
    dict(color='#009E73', ls=':', marker='D'),
    dict(color='#7F7F7F', ls=(0, (5, 1, 1, 1, 1, 1)), marker='v'),
]


def _elegir_fuente():
    pedida = os.environ.get('FIGURAS_FUENTE')
    candidatas = ([pedida] if pedida else []) + [f for f in FUENTES if f != pedida]
    for nombre in candidatas:
        try:
            font_manager.findfont(font_manager.FontProperties(family=nombre), fallback_to_default=False)
            return nombre
        except ValueError:
            if nombre == pedida:
                print(f'AVISO: FIGURAS_FUENTE="{pedida}" no está instalada; uso la siguiente disponible.')
    return 'serif'


plt.style.use(os.path.join(AQUI, 'estilo_tesis.mplstyle'))
FUENTE = _elegir_fuente()
plt.rcParams['font.serif'] = [FUENTE] + [f for f in plt.rcParams['font.serif'] if f != FUENTE]


def figura(alto_cm=7.0, nrows=1, ncols=1, **kw):
    """Figura de 16.5 cm de ancho y alto_cm de alto (6 a 7.5 cm salvo excepción acordada)."""
    return plt.subplots(nrows, ncols, figsize=(ANCHO_CM * CM, alto_cm * CM), **kw)


def ruta(rel, base=None):
    return os.path.join(base or FASE3, rel)


def leer(rel, base=None):
    """Devuelve f [Hz], A [-] y |R| [-] de un CSV de corrida (columnas 'f [Hz]', 'A [-]', 'R_abs [-]')."""
    d = pd.read_csv(ruta(rel, base))
    R = d['R_abs [-]'].to_numpy() if 'R_abs [-]' in d else None
    return d['f [Hz]'].to_numpy(), d['A [-]'].to_numpy(), R


def maximo(f, A, fmin=None, fmax=None):
    """Máximo de A y su frecuencia, en la ventana [fmin, fmax] si se indica (como `max`/`fmax` del índice)."""
    m = np.ones_like(f, dtype=bool)
    if fmin is not None:
        m &= f >= fmin
    if fmax is not None:
        m &= f <= fmax
    i = np.argmax(np.where(m, A, -np.inf))
    return A[i], f[i]


def paso(f):
    """Paso de frecuencia de la rejilla (mediana de las diferencias)."""
    return float(np.median(np.diff(np.sort(f))))


def letra(ax, texto, x=0.015, y=0.97):
    """Letra de panel, p. ej. '(a)', arriba a la izquierda dentro del eje."""
    ax.text(x, y, texto, transform=ax.transAxes, ha='left', va='top',
            bbox=dict(facecolor='white', edgecolor='none', pad=1.0))


def guardar(fig, nombre):
    """Escribe <nombre>.png (300 dpi) y <nombre>.pdf (vectorial, TrueType incrustada) en figuras/. Sin fecha en el PDF."""
    png = os.path.join(AQUI, nombre + '.png')
    pdf = os.path.join(AQUI, nombre + '.pdf')
    fig.savefig(png, dpi=300, metadata={'Software': None})
    fig.savefig(pdf, metadata={'CreationDate': None, 'Creator': None, 'Producer': None})
    plt.close(fig)
    print(f'escrito: {os.path.relpath(png, RAIZ)} y {os.path.basename(pdf)} (fuente: {FUENTE})')
