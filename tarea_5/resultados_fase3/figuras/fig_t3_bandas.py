#!/usr/bin/env python3
"""Figura de las bandas de sensibilidad de tarea_3 con el código corregido (lame() corregida y R, A linealizadas, P13):
A frente a f con la banda ±1σ de primer orden, seis casos (tarea3_rapido = EPDM de referencia, y tarea3_materiales_*).

Solo lee CSV versionados de resultados_regenerados/2026-11-12/<caso>/ (no corre el FEM): columnas `A [-]`, `A_inf [-]`,
`A_sup [-]` (A ∓ σ_A, recortadas a [0, 1] por el propio tarea3_rapido.py). Eje log porque A < 0.1 en los seis casos; donde
A_inf = 0 (recorte), la banda baja hasta el borde inferior del panel. Rehace al estilo de tesis la figura automática
`tarea3_absorcion_columnas*.png` que pedía INFORME_IMPACTO.md («figura de bandas: sí» en los 6 casos).
Comprueba el máximo y su frecuencia contra INDICE_TESIS.md (T3-<caso>-A y T3-<caso>-f).

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_t3_bandas.py
Salida: figuras/fig_t3_bandas.png y .pdf
"""
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import LogLocator, NullFormatter
import comun

BASE = 'resultados_regenerados/2026-11-12/'
# (carpeta, CSV, título, id del índice, cifra A, cifra f)
CASOS = [
    ('tarea3_rapido', 'resultados_tarea3.csv', '(a) tarea3_rapido (EPDM)', 'T3-rapido', '4.3181e-03', '754.5'),
    ('tarea3_materiales_EPDM', 'resultados_tarea3_EPDM.csv', '(b) EPDM', 'T3-EPDM', '5.4765e-03', '345.5'),
    ('tarea3_materiales_silicona', 'resultados_tarea3_silicona.csv', '(c) silicona', 'T3-silicona', '2.9487e-03', '409.1'),
    ('tarea3_materiales_poliuretano_elastomero', 'resultados_tarea3_poliuretano_elastomero.csv', '(d) poliuretano elastómero',
     'T3-poliuretano_elastomero', '4.6048e-03', '445.5'),
    ('tarea3_materiales_corcho', 'resultados_tarea3_corcho.csv', '(e) corcho', 'T3-corcho', '3.0709e-02', '290.9'),
    ('tarea3_materiales_resina_epoxi', 'resultados_tarea3_resina_epoxi.csv', '(f) resina epoxi', 'T3-resina_epoxi',
     '5.5655e-05', '1000.0'),
]


def coincide_sig(valor, cifra):
    """Igualdad a las cifras significativas escritas ('4.3181e-03' → 5)."""
    n = len(cifra.lower().split('e')[0].replace('.', '').lstrip('0'))
    return float(f'{valor:.{n}g}') == float(cifra)


def coincide_dec(valor, cifra):
    dec = len(cifra.split('.')[1]) if '.' in cifra else 0
    return f'{valor:.{dec}f}' == cifra


def main():
    fig, axes = comun.figura(alto_cm=7.5, nrows=2, ncols=3, sharex=True)
    s = comun.SERIES[0]
    for ax, (carpeta, arch, titulo, fid, cA, cf) in zip(axes.flat, CASOS):
        d = pd.read_csv(comun.ruta(BASE + carpeta + '/' + arch, comun.RAIZ))
        f, A, Ai, As = (d[c].to_numpy() for c in ('f [Hz]', 'A [-]', 'A_inf [-]', 'A_sup [-]'))
        a, fa = comun.maximo(f, A)
        assert coincide_sig(a, cA), f'{fid}-A: CSV {a:.6g} ≠ índice {cA}'
        assert coincide_dec(fa, cf), f'{fid}-f: CSV {fa} ≠ índice {cf}'
        piso = 10 ** np.floor(np.log10(np.min(A[A > 0]) / 3))
        print(f'{fid:28s} A_max {a:.5g} a {fa:.1f} Hz [{fid}-A {cA}, {fid}-f {cf}: coinciden]; '
              f'A_inf = 0 en {int(np.sum(Ai <= 0))} de {len(f)} frecuencias')
        ax.fill_between(f, np.maximum(Ai, piso), As, color='0.80', lw=0)
        ax.plot(f, A, color=s['color'], ls=s['ls'], lw=1.0)
        ax.set_yscale('log')
        ax.set_ylim(piso, 10 ** np.ceil(np.log10(As.max())))
        ax.set_xlim(100, 1000)
        ax.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
        ax.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10), numticks=12))
        ax.yaxis.set_minor_formatter(NullFormatter())
        ax.set_title(titulo, loc='left', fontsize=9, pad=6)
    for ax in axes[1]:
        ax.set_xlabel(r'$f$ [Hz]')
    for ax in axes[:, 0]:
        ax.set_ylabel(r'$A$ [-]')
    h = [Line2D([], [], color=s['color'], ls=s['ls'], label=r'$A$ simulada (código corregido)'),
         Patch(facecolor='0.80', label=r'banda $\pm 1\sigma$ (sensibilidad de primer orden)')]
    fig.legend(handles=h, loc='outside lower center', ncol=2)
    comun.guardar(fig, 'fig_t3_bandas')


if __name__ == '__main__':
    main()
