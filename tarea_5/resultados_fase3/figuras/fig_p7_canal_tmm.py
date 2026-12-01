#!/usr/bin/env python3
"""Figura P7, Diseño A: A del canal 2D resuelto (N celdas JFM con las películas resueltas) frente a la TMM homogeneizada.

Solo lee CSV/JSON versionados de p7/corridas/ (no corre el FEM):
- A1: escala 0.05, elastomero_10um, T = 0, N = 10 (`A1/comparacion_A1.csv`, `A1/resumen_A1.json`).
- A2: escala 0.1, elastomero_20um, T = 0.01 N/m, N = 5 (`A2/comparacion_A2.csv`, `A2/resumen_A2.json`).
Eje log (A ≤ 0.06). Banda gris: banda del pico [f_g − 35, f_g + 35] Hz (`banda_pico` del JSON), con zoom de 0.5 Hz.
Comprueba contra INDICE_TESIS.md: P7-A4 (28 %), P7-A5 (31 %), P7-A6 (13 %), P7-A7 (0.06), y que el máximo de A_res del CSV es
el `A_res_max` del JSON.

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_p7_canal_tmm.py
Salida: figuras/fig_p7_canal_tmm.png y .pdf
"""
import json
import pandas as pd
import comun

def sci(x):
    m, e = f'{x:.2e}'.split('e')
    return rf'{m} \times 10^{{{int(e)}}}'


CASOS = [('A1', '(a) A1: escala 0.05, elastomero_10um, N = 10'),
         ('A2', '(b) A2: escala 0.1, elastomero_20um, N = 5')]


def main():
    js = {c: json.load(open(comun.ruta(f'p7/corridas/{c}/resumen_{c}.json'))) for c, _ in CASOS}
    # cifras del índice (por ciento redondeado a entero; A redondeada a 2 decimales)
    assert f"{100 * js['A2']['max_rel_fuera']:.0f}" == '28', 'P7-A4'
    assert f"{100 * js['A2']['max_rel']:.0f}" == '31', 'P7-A5'
    assert f"{100 * js['A1']['max_rel']:.0f}" == '13', 'P7-A6'
    assert f"{max(js['A1']['A_res_max'], js['A2']['A_res_max']):.2f}" == '0.06', 'P7-A7'
    print('P7-A4 28 %, P7-A5 31 %, P7-A6 13 %, P7-A7 0.06: coinciden con los JSON')

    fig, axes = comun.figura(alto_cm=7.5, ncols=2, sharey=True)
    s0, s1 = comun.SERIES[0], comun.SERIES[1]
    for ax, (c, titulo) in zip(axes, CASOS):
        j = js[c]
        d = pd.read_csv(comun.ruta(f'p7/corridas/{c}/comparacion_{c}.csv')).sort_values('f [Hz]')
        f, Ar, Ah = d['f [Hz]'], d['A_res [-]'], d['A_hom [-]']
        assert abs(Ar.max() - j['A_res_max']) < 1e-12, f'{c}: máximo de A_res del CSV ≠ JSON'
        print(f"{c}: A_res máx {Ar.max():.4f}, A_hom máx {Ah.max():.4f}; pico {j['A_pico_res']:.4f} a {j['f_pico_res']:.2f} Hz "
              f"(TMM {j['A_pico_hom']:.4f} a {j['f_pico_hom']:.2f} Hz); max|ΔA| fuera {j['max_abs_fuera']:.2e}")
        b0, b1 = j['banda_pico']
        ax.axvspan(b0, b1, color='0.88', lw=0, zorder=0, label='banda del pico (zoom 0.5 Hz)')
        ax.plot(f, Ar, color=s0['color'], ls=s0['ls'], lw=1.1, label='canal resuelto')
        ax.plot(f, Ah, color=s1['color'], ls=s1['ls'], lw=1.1, label='TMM homogeneizada')
        ax.set_yscale('log')
        ax.set_xlim(100, 1000)
        ax.set_ylim(1e-5, 0.1)
        ax.set_xlabel(r'$f$ [Hz]')
        ax.set_title(titulo, loc='left')
        ax.text(0.97, 0.04, f"$|\\Delta A|$ máx. fuera de la banda: ${sci(j['max_abs_fuera'])}$\n"
                f"$|\\Delta A|/A_{{\\mathrm{{TMM}}}}$ máx.: {100 * j['max_rel']:.0f} %",
                transform=ax.transAxes, ha='right', va='bottom', fontsize=9,
                bbox=dict(facecolor='white', edgecolor='none', pad=1.0))
    axes[0].set_ylabel(r'$A$ [-]')
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc='outside lower center', ncol=3)
    comun.guardar(fig, 'fig_p7_canal_tmm')


if __name__ == '__main__':
    main()
