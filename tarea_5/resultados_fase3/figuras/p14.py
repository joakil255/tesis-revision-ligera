"""Funciones comunes de fig_p14a.py y fig_p14b.py (P14: celda isótropa frente a canales en x, un panel por pico).

Solo lee CSV versionados (no corre el FEM).
- Lado isótropo: los zooms originales (ampliacion/, campana/, wm_cerrada/), con el CSV en <carpeta>/corrida/.
- Lado anisótropo (canales en x, orientación D3 [SUPUESTO]): anisotropo/corridas/<caso>_x_<ventana>/, con el CSV en la carpeta.
  El emparejamiento iso ↔ x es el que registra cada corrida.log («caché copiada de: …»), el mismo de anisotropo/analizar_aniso.py.
En cada panel, todos los zooms de un mismo lado se unen en una sola curva ordenada por f (es el mismo modelo muestreado en
rejillas distintas). El marcador es el máximo de la ventana más fina de ese lado, que es la cifra de anisotropo/tabla_picos.csv
(A_iso/f_iso y A_x/f_x): lleno = resuelto, hueco = cota. Cada marcador se comprueba contra la tabla y, si existe, contra la fila
ANI-* de INDICE_TESIS.md.
Opciones por panel (2026-11-22, P15): `tabla` = otra tabla de picos con las mismas columnas (p. ej. anisotropo2/tabla_picos2.csv;
por defecto anisotropo/tabla_picos.csv) y `extra` = marcadores adicionales de otra fila de una tabla, cada uno comprobado contra
su fila igual que el principal, y `nota` = posición del rótulo (x, y, ha, va en coordenadas del eje). Sin esas opciones el resultado es el de antes (fig_p14a sale idéntica byte a byte).
"""
import glob
import os
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
import comun

ANI = 'anisotropo/corridas/'


def csv_de(carpeta):
    for d in (carpeta, os.path.join(carpeta, 'corrida')):
        c = glob.glob(os.path.join(comun.ruta(d), 'resultados_tarea5_*.csv'))
        if c:
            return c[0]
    raise FileNotFoundError(carpeta)


def leer(carpeta):
    d = pd.read_csv(csv_de(carpeta))
    return d['f [Hz]'].to_numpy(), d['A [-]'].to_numpy()


def unir(carpetas):
    f = np.concatenate([leer(c)[0] for c in carpetas])
    A = np.concatenate([leer(c)[1] for c in carpetas])
    f, i = np.unique(np.round(f, 6), return_index=True)
    return f, A[i]


def coincide(valor, cifra):
    cifra = cifra.replace('−', '-')
    dec = len(cifra.split('.')[1]) if '.' in cifra else 0
    return f'{valor:.{dec}f}' == cifra


_TABLAS = {}


def tabla_de(ruta='anisotropo/tabla_picos.csv'):
    if ruta not in _TABLAS:
        _TABLAS[ruta] = pd.read_csv(comun.ruta(ruta))
    return _TABLAS[ruta]


def fila_de(ruta, caso, pico):
    t = tabla_de(ruta)
    m = (t.caso == caso) & (t.pico == pico)
    assert m.sum() == 1, f'{ruta}: {caso} / {pico}: {m.sum()} filas'
    return t[m].iloc[0]


def marcador(ax, s, fino, fila, lado, etiqueta):
    """Máximo de la ventana más fina de un lado, comprobado contra su fila de la tabla (A y f a 5e-6)."""
    ff, Af = leer(fino)
    i = int(np.argmax(Af))
    a, fa = Af[i], ff[i]
    assert abs(a - fila[f'A_{lado}']) < 5e-6 and abs(fa - fila[f'f_{lado}']) < 5e-6, \
        f"{etiqueta} {lado}: CSV {a:.6f} a {fa} ≠ tabla {fila[f'A_{lado}']} a {fila[f'f_{lado}']}"
    estado = fila[f'estado_{lado}']
    ax.plot(fa, a, marker=s['marker'], ls='none', ms=5, color=s['color'],
            mfc=s['color'] if estado == 'resuelto' else 'white', mew=1.0, zorder=5)
    print(f"{etiqueta:24s} {lado:3s}: A_max {a:.4f} a {fa:.3f} Hz, paso {comun.paso(ff):g} Hz, {estado} (tabla: coincide)")


def comprobar_indice(entradas, fila):
    """entradas = [(id, lado o columna, cifra)]: lado 'iso'/'x' = columna A_iso/A_x; si no, el nombre de la columna."""
    for fid, lado, cifra in entradas:
        col = f'A_{lado}' if lado in ('iso', 'x') else lado
        assert coincide(fila[col], cifra), f'{fid}: {fila[col]} ≠ índice {cifra}'
        print(f"    {fid} ({col}) {cifra}: coincide")


def dibujar(picos, nombre, alto_cm=7.5):
    """picos: lista de dicts con titulo, caso, pico (como en tabla_picos.csv), ventana, iso, x (listas de carpetas),
    iso_fino, x_fino (carpeta de la que sale el máximo) y, opcionales, indice = [(id, lado, cifra)] y puntos=True
    (dibuja solo las muestras, para picos más angostos que el paso más fino)."""
    fig, axes = comun.figura(alto_cm=alto_cm, ncols=len(picos), sharey=True)
    s_iso, s_x = comun.SERIES[0], comun.SERIES[2]
    for ax, p in zip(axes, picos):
        fila = fila_de(p.get('tabla', 'anisotropo/tabla_picos.csv'), p['caso'], p['pico'])
        etiqueta = p['titulo'].replace(chr(10), ' ')
        f0, f1 = p['ventana']
        for lado, carpetas, fino, s in (('iso', p['iso'], p['iso_fino'], s_iso), ('x', p['x'], p['x_fino'], s_x)):
            f, A = unir(carpetas)
            m = (f >= f0) & (f <= f1)
            if p.get('puntos'):  # pico más angosto que el paso más fino: solo muestras, sin unir (unirlas inventa la forma)
                ax.plot(f[m], A[m], color=s['color'], ls='none', marker='.', ms=2.0)
            else:
                ax.plot(f[m], A[m], color=s['color'], ls=s['ls'], lw=0.9)
            marcador(ax, s, fino, fila, lado, etiqueta)
        comprobar_indice(p.get('indice', []), fila)
        for e in p.get('extra', []):  # marcadores de otra fila (p. ej. un 2.º máximo de la banda)
            fe = fila_de(e.get('tabla', p.get('tabla', 'anisotropo/tabla_picos.csv')), p['caso'], e['pico'])
            marcador(ax, s_iso if e['lado'] == 'iso' else s_x, e['fino'], fe, e['lado'], etiqueta + ' (extra)')
            comprobar_indice(e.get('indice', []), fe)
        nx, ny, nha, nva = p.get('nota', (0.5, 0.03, 'center', 'bottom'))  # posición del rótulo (opcional)
        ax.text(nx, ny, f"iso {fila['A_iso']:.3f}\nx {fila['A_x']:.3f}", transform=ax.transAxes,
                ha=nha, va=nva, fontsize=9, bbox=dict(facecolor='white', edgecolor='none', pad=0.5))
        ax.set_xlim(f0, f1)
        ax.set_ylim(0, 1.05)
        ax.set_xticks(p['ticks'])
        ax.set_xticklabels([f'{t:g}' for t in p['ticks']])
        ax.set_title(p['titulo'], loc='left', fontsize=9)
        ax.set_xlabel(r'$f$ [Hz]')
    axes[0].set_ylabel(r'$A$ [-]')
    h = [Line2D([], [], color=s_iso['color'], ls=s_iso['ls'], marker=s_iso['marker'], label='isótropa'),
         Line2D([], [], color=s_x['color'], ls=s_x['ls'], marker=s_x['marker'], label='canales en x [SUPUESTO]'),
         Line2D([], [], marker='o', ls='none', color='black', mfc='black', label='máximo resuelto'),
         Line2D([], [], marker='o', ls='none', color='black', mfc='white', label='cota inferior')]
    fig.legend(handles=h, loc='outside lower center', ncol=4)
    comun.guardar(fig, nombre)
