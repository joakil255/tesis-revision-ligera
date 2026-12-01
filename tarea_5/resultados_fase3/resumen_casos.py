#!/usr/bin/env python3
"""Etapa 5.1 de la campaña (fase 3): resumen por caso y figuras. Solo LEE los CSV y los corrida.log; no corre Tarea_5.py.

Uso (con el Python del entorno, por numpy/pandas/matplotlib):
    /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/resumen_casos.py
Escribe, en tarea_5/resultados_fase3/:
    resumen_casos.csv                      una fila por caso: variables, tiempos, validaciones F1/F3/F4/E/F5, pico de A, cambios de signo de Re(rho_eq)
    analisis_etapa5.txt                    comparaciones numéricas que cita RESULTADOS.md
    campana/<caso>/figura_R_A_<caso>.png   |R| y A del caso (dos paneles, un eje cada uno)
    comparacion_morfologias.png, comparacion_morfologias_log.png, comparacion_escala.png, comparacion_zoom.png, comparacion_zoom_fino.png
Referencias de fase 2 (solo lectura): resultados_fase2/resultados_tarea5_permeo_jfm_conectada.csv (E1) y zoom_200-320Hz/ (E1z).
Colores: paleta categórica validada (azul, naranja, aqua, amarillo, magenta); cada serie lleva además un estilo de línea propio.
"""
import os
import re
import glob
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
F2 = os.path.join(os.path.dirname(AQUI), 'resultados_fase2')
CAMP = os.path.join(AQUI, 'campana')
SUP, TXT, TXT2, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#e4e3df'
COL = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4']
EST = ['-', '--', '-.', ':', (0, (5, 1, 1, 1, 1, 1))]
plt.rcParams.update({'figure.facecolor': SUP, 'axes.facecolor': SUP, 'savefig.facecolor': SUP, 'text.color': TXT, 'axes.labelcolor': TXT2,
                     'xtick.color': TXT2, 'ytick.color': TXT2, 'axes.edgecolor': GRID, 'grid.color': GRID, 'axes.grid': True, 'grid.linewidth': 0.6,
                     'axes.spines.top': False, 'axes.spines.right': False, 'font.size': 9, 'axes.titlesize': 10, 'lines.linewidth': 1.6,
                     'legend.frameon': False})

# caso -> (descripción corta, caso base del zoom o None)
CASOS = {
    'M1': ('cerrada, jfm, jfm_pei, esc. 1', None), 'M2': ('dead_end, jfm, jfm_pei, esc. 1', None), 'M3': ('mixta, jfm, jfm_pei, esc. 1', None),
    'M4': ('conectada, WM, wm_polimida, esc. 1', None), 'M5': ('conectada, jfm, jfm_pei, esc. 0.1', None),
    'M6': ('conectada, jfm, elastómero 20 µm T=0.01, esc. 0.1', None), 'M8': ('M6 con malla de celda 0.5', None), 'M7': ('M6 con eta_p = 0.1', None),
    'Z1': ('zoom de M1', 'M1'), 'Z2': ('zoom de M2 (200-320 Hz)', 'M2'), 'Z3': ('zoom de M3', 'M3'), 'ZM2': ('zoom de M2 (860-920 Hz)', 'M2'),
    'ZM4': ('zoom de M4', 'M4'), 'Z6': ('zoom de M6', 'M6'), 'Z7': ('zoom de M7', 'M7'),
    'ZW1': ('zoom de M4, primera banda WM (P1)', 'M4'), 'M9': ('conectada, jfm, elastómero 10 µm T=0, esc. 0.05 (P3)', None),
    'ZF1': ('zoom fino de M1 (P2)', 'M1'), 'ZF2': ('zoom fino de M2 (P2)', 'M2'), 'ZF3': ('zoom fino de M3 (P2)', 'M3'), 'ZF4': ('zoom fino de M4 (P2)', 'M4'),
    'ZG1': ('zoom 0.05 Hz de M1 (P2b)', 'M1'), 'ZG2': ('zoom 0.05 Hz de M2 (P2b)', 'M2'), 'ZG3': ('zoom 0.05 Hz de M3 (P2b)', 'M3'),
    'M10': ('M9 con malla de celda 0.5 (P11)', None),
}


# picos con eta_p = 0 y la ventana de su zoom fino (P2): (etiqueta, (f_lo, f_hi), casos de paso grueso a fino)
PICOS = [('cerrada, jfm_pei, escala 1', (244, 284), ['M1', 'Z1', 'ZF1', 'ZG1']), ('dead_end, jfm_pei, escala 1', (888, 896), ['M2', 'ZM2', 'ZF2', 'ZG2']),
         ('mixta, jfm_pei, escala 1 (pico del poro ciego)', (888, 896), ['M3', 'ZF3', 'ZG3']), ('conectada, celda WM, wm_polimida, escala 1', (822, 834), ['M4', 'ZM4', 'ZF4'])]


def leer_csv(ruta):
    d = pd.read_csv(ruta).rename(columns={'f_Hz': 'f [Hz]', 'R_abs': 'R_abs [-]'})
    return d


def datos(caso):
    if caso == 'E1':
        return leer_csv(os.path.join(F2, 'resultados_tarea5_permeo_jfm_conectada.csv'))
    if caso == 'E1z':
        return leer_csv(os.path.join(F2, 'zoom_200-320Hz', 'resultados_tarea5_permeo_jfm_conectada.csv'))
    return leer_csv(glob.glob(os.path.join(CAMP, caso, 'corrida', 'resultados_tarea5_*.csv'))[0])


def cruces(f, y):
    """Intervalos [f_i, f_i+1] donde y cambia de signo (texto corto)."""
    s = np.sign(y)
    idx = np.where(s[:-1] * s[1:] < 0)[0]
    return '; '.join(f'{f[i]:.1f}-{f[i+1]:.1f} ({"+" if y[i] > 0 else "-"}→{"+" if y[i+1] > 0 else "-"})' for i in idx) or 'ninguno'


def pico(d):
    f, A, R = d['f [Hz]'].values, d['A [-]'].values, d['R_abs [-]'].values
    i = int(A.argmax())
    m = A >= A[i] / 2
    return dict(A_max=A[i], f_A_max=f[i], borde=i in (0, len(f) - 1), A_medio=A.mean(), R_min=R.min(), n_medio=int(m.sum()), f_lo=f[m].min(), f_hi=f[m].max(),
                paso=f[1] - f[0], fmin=f[0], fmax=f[-1], n=len(f))


def leer_log(caso):
    t = open(os.path.join(CAMP, caso, 'corrida.log'), encoding='utf-8').read()
    def uno(pat, grupo=1, defecto=''):
        m = re.search(pat, t)
        return m.group(grupo) if m else defecto
    var = uno(r'# variables: (.*)')
    propias = ' '.join(v for v in var.split() if not v.startswith(('NO_SHOW', 'MPLBACKEND', 'PYTHONDONTWRITEBYTECODE', 'PERMEO_CACHE')))
    f1 = re.findall(r'\[F1\] Control[^\n]*: \[([^\]]*)\]', t)
    f1max = max((abs(float(x)) for linea in f1 for x in linea.split()), default=np.nan)
    f3 = re.search(r'\[F3\] max \|A_elástica - A_rígida\| = ([\d.]+) \(a (\d+) Hz\); max \|A_elástica - A_sin\| = ([\d.]+)', t)
    f5 = re.findall(r'\[F5\] (\d)/3 [^\n]*valor = ([\d.e+-]+) \(umbral <= ([\d.]+)\) -> (OK|AVISO)', t)
    return {'variables propias': propias or '(ninguna)', 'codigo_salida': int(uno(r'# codigo_salida: (\d+)', defecto='-1')),
            'tiempo [s]': float(uno(r'# tiempo_s: ([\d.]+)', defecto='nan')), 'memoria max [MB]': float(uno(r'# memoria_max_MB: (\d+)', defecto='nan')),
            'DOF celda (reducidos)': uno(r'\[celda\][^\n]*reducidos (\d+)'), 'f1 vacio F5 [Hz]': uno(r'f1 en vacío = ([\d.]+) Hz'),
            'F1 max|A| controles': f1max, 'F3 max|A_el-A_rig|': (float(f3.group(1)) if f3 else np.nan), 'F3 f [Hz]': (f3.group(2) if f3 else ''),
            'F3 max|A_el-A_sin|': (float(f3.group(3)) if f3 else np.nan), 'F3 estado': ('calculada' if f3 else ('omitida (cerrada)' if '[F3] omitida' in t else 'no corrida (NOVAL)')),
            'F4 pasividad': uno(r'\[F4\] pasividad[^:]*: (PASS|FAIL)'), 'E Re(j w rho)>0': uno(r'\[E\] Re H[^:]*: (PASS|FAIL)'),
            **{f'F5 {i}/3': f'{float(v):.3g} {e}' for i, v, u, e in f5}}


def fig_caso(caso, d, desc):
    fig, ax = plt.subplots(2, 1, figsize=(6.4, 5.0), sharex=True)
    f = d['f [Hz]']
    marca = 'o' if len(f) <= 61 else None
    ax[0].plot(f, d['R_abs [-]'], color=COL[0], marker=marca, ms=3)
    ax[0].set_ylabel('|R| [-]'); ax[0].set_ylim(0, 1.02)
    ax[1].plot(f, d['A [-]'], color=COL[0], marker=marca, ms=3)
    ax[1].set_ylabel('A [-]'); ax[1].set_xlabel('f [Hz]'); ax[1].set_ylim(0, 1.02)
    p = pico(d)
    ax[1].annotate(f"A máx = {p['A_max']:.3f} a {p['f_A_max']:.1f} Hz", (p['f_A_max'], p['A_max']), xytext=(8, 4), textcoords='offset points', color=TXT)
    ax[0].set_title(f"{caso}: {desc}  (paso {p['paso']:.2f} Hz, {p['n']} f)", loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(CAMP, caso, f'figura_R_A_{caso}.png'), dpi=160)
    plt.close(fig)


def fig_series(nombre, titulo, paneles, ylog=False, nota=None):
    """paneles: lista de (subtítulo, [(etiqueta, datos, columna, marcador)], ylabel)."""
    fig, axs = plt.subplots(len(paneles), 1, figsize=(7.2, 3.6 * len(paneles) + 0.6), squeeze=False)
    for ax, (sub, series, ylabel) in zip(axs[:, 0], paneles):
        for k, (et, d, col, marca) in enumerate(series):
            ax.plot(d['f [Hz]'], d[col], color=COL[k], ls=(EST[k] if not marca else 'none'), marker=(marca or None), ms=5, mfc='none', mew=1.4, label=et)
        ax.set_title(sub, loc='left'); ax.set_ylabel(ylabel); ax.set_xlabel('f [Hz]')
        if ylog:
            ax.set_yscale('log')
        else:
            ax.set_ylim(0, 1.02)
        ax.legend(fontsize=8, ncols=2, loc='upper center', bbox_to_anchor=(0.5, -0.2))
    fig.suptitle(titulo, x=0.01, ha='left', fontsize=11)
    if nota:
        fig.text(0.01, 0.005, nota, fontsize=7.5, color=TXT2, ha='left', va='bottom')
    fig.tight_layout(rect=(0, 0.03 if nota else 0, 1, 0.97))
    fig.savefig(os.path.join(AQUI, nombre), dpi=160)
    plt.close(fig)


def main():
    D = {c: datos(c) for c in list(CASOS) + ['E1', 'E1z']}
    filas = []
    for c, (desc, base) in CASOS.items():
        d = D[c]
        p = pico(d)
        f = d['f [Hz]'].values
        filas.append({'caso': c, 'descripcion': desc, **leer_log(c), 'f min [Hz]': p['fmin'], 'f max [Hz]': p['fmax'], 'n f': p['n'], 'paso [Hz]': round(p['paso'], 3),
                      'A_max [-]': p['A_max'], 'f(A_max) [Hz]': p['f_A_max'], 'maximo en el borde': p['borde'], 'A medio de la rejilla [-]': p['A_medio'],
                      '|R| min [-]': p['R_min'], 'n f con A>=A_max/2': p['n_medio'], 'f_lo A>=A_max/2 [Hz]': p['f_lo'], 'f_hi A>=A_max/2 [Hz]': p['f_hi'],
                      'cambios de signo Re(rho_eq) [Hz]': cruces(f, d['rho_eq_Re [kg/m^3]'].values), 'cambios de signo Re(C_eq) [Hz]': cruces(f, d['C_eq_Re [1/Pa]'].values)})
        fig_caso(c, d, desc)
    pd.DataFrame(filas).to_csv(os.path.join(AQUI, 'resumen_casos.csv'), index=False, float_format='%.6g')

    # ---- comparaciones numéricas
    L = []
    def linea(s):
        L.append(s)
    linea('Análisis de la Etapa 5 (generado por resumen_casos.py; fuentes: CSV de cada caso y de resultados_fase2/)')
    for c in ['E1', 'E1z']:
        p = pico(D[c]); f = D[c]['f [Hz]'].values
        linea(f"{c} (fase 2, conectada jfm jfm_pei esc. 1; {p['fmin']:.0f}-{p['fmax']:.0f} Hz, paso {p['paso']:.2f}): A_max = {p['A_max']:.4f} a {p['f_A_max']:.2f} Hz; A medio = {p['A_medio']:.4f}; "
              f"signo Re(rho_eq): {cruces(f, D[c]['rho_eq_Re [kg/m^3]'].values)}")
    for a, b in [('M3', 'E1'), ('Z3', 'E1z'), ('M2', 'E1'), ('M1', 'E1'), ('M6', 'M8'), ('M9', 'M10'), ('M7', 'M6'), ('Z7', 'Z6')]:
        x, y = D[a], D[b]
        if not np.allclose(x['f [Hz]'], y['f [Hz]']):
            linea(f'{a} vs {b}: rejillas distintas'); continue
        dA = (x['A [-]'] - y['A [-]']).values; i = int(np.abs(dA).argmax())
        linea(f"{a} - {b}: max|dA| = {abs(dA[i]):.4g} a {x['f [Hz]'][i]:.1f} Hz (A_{a} = {x['A [-]'][i]:.4f}, A_{b} = {y['A [-]'][i]:.4f}); dA medio = {dA.mean():+.4g}; "
              f"max|dA| fuera de ±15 Hz de ese punto = {np.abs(dA[np.abs(x['f [Hz]'] - x['f [Hz]'][i]) > 15]).max():.4g}")
    for c, lo, hi in [('M4', 180, 240), ('M2', 240, 290), ('M3', 870, 910)]:
        d = D[c]; m = (d['f [Hz]'] >= lo) & (d['f [Hz]'] <= hi)
        linea(f"{c} en {lo}-{hi} Hz: " + ', '.join(f"{f:.1f}: A={a:.4f}" for f, a in zip(d['f [Hz]'][m], d['A [-]'][m])))
    for c in ['M4', 'M2', 'M1', 'M5', 'M6', 'M9']:
        d = D[c]; A = d['A [-]'].values; f = d['f [Hz]'].values
        orden = np.argsort(A)[::-1][:4]
        linea(f"{c}: 4 mayores A de la rejilla: " + ', '.join(f"{f[i]:.1f} Hz: {A[i]:.4f}" for i in orden) + f"; mediana de A = {np.median(A):.4f}")
    for c in ['E1', 'M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M9']:
        d = D[c]; f = d['f [Hz]'].values; A = d['A [-]'].values
        sin = np.abs(f - f[A.argmax()]) > 15
        linea(f"{c}: A medio 100-1000 Hz = {A.mean():.4f}; sin los puntos a menos de 15 Hz del máximo = {A[sin].mean():.4f}; A a 100/500/1000 Hz = {A[0]:.4f}/{A[np.abs(f-500).argmin()]:.4f}/{A[-1]:.4f}")
    linea('Picos con eta_p = 0 según el paso de frecuencia (máximo de A dentro de la ventana del zoom fino; P2):')
    for et, ventana, casos in PICOS:
        lo, hi = ventana
        partes = []
        for c in casos:
            d = D[c]; m = (d['f [Hz]'] >= lo) & (d['f [Hz]'] <= hi)
            if m.any():
                i = d['A [-]'][m].idxmax()
                partes.append(f"{c} (paso {d['f [Hz]'].iloc[1] - d['f [Hz]'].iloc[0]:.2f} Hz, {int(m.sum())} f en la ventana): {d['A [-]'][i]:.4f} a {d['f [Hz]'][i]:.2f} Hz")
        linea(f'  {et} [{lo}-{hi} Hz]: ' + ' | '.join(partes))
    open(os.path.join(AQUI, 'analisis_etapa5.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    # ---- figuras comparativas
    morf = [('conectada (fase 2)', D['E1'], 'A [-]', None), ('cerrada (M1)', D['M1'], 'A [-]', None), ('dead_end (M2)', D['M2'], 'A [-]', None), ('mixta (M3)', D['M3'], 'A [-]', None)]
    fig_series('comparacion_morfologias.png', 'Morfologías con jfm_pei, celda JFM, escala 1 (100 f, paso 9.09 Hz)',
               [('Absorción, escala lineal', morf, 'A [-]')], nota='Con eta_p = 0 los picos son más angostos que el paso: el valor máximo es de muestreo (ver comparacion_zoom.png). F5: 3 avisos en todos.')
    fig_series('comparacion_morfologias_log.png', 'Morfologías con jfm_pei, celda JFM, escala 1 (100 f): absorción en escala logarítmica',
               [('Absorción, escala logarítmica', morf, 'A [-]')], ylog=True)
    esc = [('escala 1, jfm_pei (fase 2)', D['E1'], None, None), ('escala 0.1, jfm_pei (M5)', D['M5'], None, None),
           ('escala 0.1, elastómero 20 µm (M6)', D['M6'], None, None), ('escala 0.1, elastómero 20 µm, eta_p = 0.1 (M7)', D['M7'], None, None),
           ('escala 0.05, elastómero 10 µm (M9)', D['M9'], None, None)]
    fig_series('comparacion_escala.png', 'Escala de la celda JFM, morfología conectada (100 f, paso 9.09 Hz)',
               [('Absorción', [(e, d, 'A [-]', m) for e, d, _, m in esc], 'A [-]'), ('Módulo de la reflexión', [(e, d, 'R_abs [-]', m) for e, d, _, m in esc], '|R| [-]')],
               nota='Elastómeros [SUPUESTO] (no medidos). F5 2/3: 3.07 (AVISO) a escala 1, 0.307 (AVISO) a 0.1, 0.153 (OK) a 0.05.')
    fig, axs = plt.subplots(4, 1, figsize=(7.2, 15.2))
    grupos = [('200-320 Hz: escala 1, jfm_pei', [('conectada', 'E1z', 'E1'), ('cerrada', 'Z1', 'M1'), ('dead_end', 'Z2', 'M2'), ('mixta', 'Z3', 'M3')]),
              ('300-420 Hz: escala 0.1, elastómero [SUPUESTO]', [('eta_p = 0', 'Z6', 'M6'), ('eta_p = 0.1', 'Z7', 'M7')]),
              ('800-920 Hz: escala 1', [('dead_end, jfm_pei', 'ZM2', 'M2'), ('conectada, WM, wm_polimida', 'ZM4', 'M4')]),
              ('180-215 Hz: celda WM, wm_polimida, primera banda (validada, D8)', [('conectada, WM, wm_polimida', 'ZW1', 'M4')])]
    for ax, (sub, series) in zip(axs, grupos):
        for k, (et, z, b) in enumerate(series):
            ax.plot(D[z]['f [Hz]'], D[z]['A [-]'], color=COL[k], ls=EST[k], label=f"{et} ({z}, paso {D[z]['f [Hz]'].iloc[1] - D[z]['f [Hz]'].iloc[0]:g} Hz)")
            f = D[z]['f [Hz]']; d = D[b]; m = (d['f [Hz]'] >= f.min()) & (d['f [Hz]'] <= f.max())
            ax.plot(d['f [Hz]'][m], d['A [-]'][m], color=COL[k], ls='none', marker='o', ms=6, mfc=SUP, mew=1.6, label=f'{et} ({b}, 100 f)')
        ax.set_title(sub, loc='left'); ax.set_ylabel('A [-]'); ax.set_xlabel('f [Hz]'); ax.set_ylim(0, 1.02); ax.legend(fontsize=7.5, ncols=2, loc='upper center', bbox_to_anchor=(0.5, -0.2))
    fig.suptitle('Zooms (línea, paso 1-2 Hz) frente a la rejilla de 100 frecuencias (círculos)', x=0.01, ha='left', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(os.path.join(AQUI, 'comparacion_zoom.png'), dpi=160)
    plt.close(fig)
    # ---- zooms finos (P2): 100 f, 2 Hz y 0.25 Hz en la ventana de cada pico
    fig, axs = plt.subplots(len(PICOS), 1, figsize=(7.2, 3.9 * len(PICOS)))
    for ax, (et, (lo, hi), casos) in zip(axs, PICOS):
        for k, c in enumerate(casos):
            d = D[c]; m = (d['f [Hz]'] >= lo) & (d['f [Hz]'] <= hi)
            paso = d['f [Hz]'].iloc[1] - d['f [Hz]'].iloc[0]
            if paso > 5:
                ax.plot(d['f [Hz]'][m], d['A [-]'][m], color=COL[k], ls='none', marker='o', ms=7, mfc=SUP, mew=1.6, label=f'{c}, paso {paso:.2f} Hz')
            else:
                ax.plot(d['f [Hz]'][m], d['A [-]'][m], color=COL[k], ls=EST[k], marker=('.' if paso < 1 else 's'), ms=(3 if paso < 1 else 4), label=f'{c}, paso {paso:.3g} Hz')
        ax.set_title(et, loc='left'); ax.set_ylabel('A [-]'); ax.set_xlabel('f [Hz]'); ax.set_ylim(0, 1.02); ax.set_xlim(lo, hi)
        ax.legend(fontsize=7.5, ncols=3, loc='upper center', bbox_to_anchor=(0.5, -0.2))
    fig.suptitle('Picos con eta_p = 0 a distintos pasos de frecuencia (P2 y P2b)', x=0.01, ha='left', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    fig.savefig(os.path.join(AQUI, 'comparacion_zoom_fino.png'), dpi=160)
    plt.close(fig)
    print(f'escritos: resumen_casos.csv, analisis_etapa5.txt, {len(CASOS)} figuras por caso y 5 comparativas')


if __name__ == '__main__':
    main()
