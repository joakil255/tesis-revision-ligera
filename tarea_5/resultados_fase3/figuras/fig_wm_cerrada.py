#!/usr/bin/env python3
"""Figura de la cerrada con celda WM (wm_polimida, escala 1, eta_p = 0, con D2): A frente a f con las dos bandas resueltas.

Solo lee CSV versionados de wm_cerrada/corridas/ (no corre el FEM):
- W_cerrada_e1: barrido de 100 a 1000 Hz con paso 9.09 Hz (panel a).
- Z_W_cerrada_e1_400-418-73 y _406.25-407.75-31: zooms de la 1.ª banda con pasos 0.25 y 0.05 Hz (panel b).
- Z_W_cerrada_e1_945.5-963.5-73 y _954.5-956-31: zooms de la 2.ª banda con pasos 0.25 y 0.05 Hz (panel c).
Comprueba los máximos contra INDICE_TESIS.md (WM-1, WM-2, WM-3, WM-3f).

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_wm_cerrada.py
Salida: figuras/fig_wm_cerrada.png y .pdf
"""
import comun

R = 'wm_cerrada/corridas/{}/corrida/resultados_tarea5_permeo_wm_cerrada.csv'
BARRIDO = 'W_cerrada_e1'
BANDAS = [  # (panel, zoom grueso, zoom fino, (id A, cifra A), (id f, cifra f))
    ('(b) 1.ª banda', 'Z_W_cerrada_e1_400-418-73', 'Z_W_cerrada_e1_406.25-407.75-31', ('WM-1', '0.7163'), ('WM-2', '407.00')),
    ('(c) 2.ª banda', 'Z_W_cerrada_e1_945.5-963.5-73', 'Z_W_cerrada_e1_954.5-956-31', ('WM-3', '0.9665'), ('WM-3f', '955.25')),
]


def coincide(valor, cifra):
    dec = len(cifra.split('.')[1]) if '.' in cifra else 0
    return f'{valor:.{dec}f}' == cifra


def main():
    fig = comun.plt.figure(figsize=(comun.ANCHO_CM * comun.CM, 7.0 * comun.CM))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.6, 1, 1])
    a0 = fig.add_subplot(gs[0])
    paneles = [fig.add_subplot(gs[1]), fig.add_subplot(gs[2])]
    s0, s1, s2 = comun.SERIES[:3]

    f, A, _ = comun.leer(R.format(BARRIDO))
    a0.plot(f, A, color=s0['color'], ls=s0['ls'], lw=0.9, label=f'{comun.paso(f):.2f} Hz')
    for titulo, gru, fin, (idA, cA), (idf, cf) in BANDAS:
        fg, Ag, _ = comun.leer(R.format(gru))
        a0.plot(fg, Ag, color=s1['color'], ls=s1['ls'], lw=0.9,
                label='0.25 Hz (zoom)' if gru == BANDAS[0][1] else None)
    a0.set_xlim(100, 1000)
    a0.set_ylim(0, 1.05)
    a0.set_xlabel(r'$f$ [Hz]')
    a0.set_ylabel(r'$A$ [-]')
    a0.set_title('(a) 100 a 1000 Hz', loc='left')

    for ax, (titulo, gru, fin, (idA, cA), (idf, cf)) in zip(paneles, BANDAS):
        fg, Ag, _ = comun.leer(R.format(gru))
        ff, Af, _ = comun.leer(R.format(fin))
        a, fa = comun.maximo(ff, Af)
        assert coincide(a, cA), f'{idA}: CSV {a:.6f} ≠ índice {cA}'
        assert coincide(fa, cf), f'{idf}: CSV {fa:.4f} ≠ índice {cf}'
        print(f'{titulo}: A_max {a:.4f} a {fa:.2f} Hz (paso {comun.paso(ff):.2f} Hz) [{idA} {cA}, {idf} {cf}: coincide]')
        ax.plot(fg, Ag, color=s1['color'], ls=s1['ls'], lw=0.9)
        ax.plot(ff, Af, color=s2['color'], ls=s2['ls'], lw=1.1)
        ax.plot(fa, a, marker='o', color='black', mfc='black', ls='none', ms=4)
        ax.annotate(f'{a:.4f}\n{fa:.2f} Hz', (fa, a), xytext=(6, -4), textcoords='offset points', ha='left', va='top',
                    fontsize=9)
        ax.set_xlim(fg.min(), fg.max())
        ax.set_ylim(0, 1.05)
        ax.set_xlabel(r'$f$ [Hz]')
        ax.set_title(titulo, loc='left')
        ax.tick_params(labelleft=False)
    from matplotlib.lines import Line2D
    h, _ = a0.get_legend_handles_labels()
    h += [Line2D([], [], color=s2['color'], ls=s2['ls'], lw=1.1, label='0.05 Hz (zoom)'),
          Line2D([], [], marker='o', color='black', ls='none', ms=4, label='máximo resuelto')]
    a0.legend(handles=h, title='Paso de la rejilla', loc='upper left', bbox_to_anchor=(0.38, 0.99))
    comun.guardar(fig, 'fig_wm_cerrada')


if __name__ == '__main__':
    main()
