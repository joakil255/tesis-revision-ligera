#!/usr/bin/env python3
"""Figura de la ampliación P4: películas en la celda JFM (conectada), escala 0.05 y escala 1.

Solo lee CSV versionados de ampliacion/corridas/ (no corre el FEM).
(a) Escala 0.05 (control negativo, eje log): mm_pe, pet_6um y wm_polimida (P4_<película>_e005), paso 9.09 Hz.
(b) Escala 1 (F5 en AVISO: comparación con papers, no resultado de la columna de 15 mm): las 4 películas (P4_<película>_e1,
    paso 9.09 Hz) y, encima, los zooms (Z_P4_*) con el máximo de cada pico: lleno = resuelto, hueco = cota.
P5 (celda WM) no se dibuja: quedó obsoleto por D2 y su versión vigente está en fig_wm_cerrada y fig_p14b (decisión del usuario).
Comprueba los máximos contra INDICE_TESIS.md (AMP-1 a AMP-9).

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_p4_peliculas.py
Salida: figuras/fig_p4_peliculas.png y .pdf
"""
from matplotlib.lines import Line2D
import comun

R = 'ampliacion/corridas/{}/corrida/resultados_tarea5_permeo_jfm_conectada.csv'
E005 = [  # (película, nombre en la leyenda, id, cifra A, id f, cifra f)
    ('mm_pe', 'mm_pe', 'AMP-1', '0.3275', 'AMP-3', '700'),
    ('wm_polimida', 'wm_polimida', None, None, None, None),
    ('pet_6um', 'pet_6um [SUPUESTO]', 'AMP-2', '0.3279', None, None),
]
E1 = [  # (película, leyenda, zoom o None, estado, id A, cifra A, id f, cifra f)
    ('mm_pe', 'mm_pe', 'Z_P4_mm_pe_e1_518.5-536.5-73', 'resuelto', 'AMP-4', '0.7900', 'AMP-5', '522.50'),
    ('wm_polimida', 'wm_polimida', 'Z_P4_wm_polimida_e1_641.5-643.5-41', 'resuelto', 'AMP-6', '0.7279', 'AMP-7', '642.65'),
    ('pet_6um', 'pet_6um [SUPUESTO]', 'Z_P4_pet_6um_e1_736.5-754.5-73', 'cota', 'AMP-8', '0.2828', None, None),
    ('elastomero_10um', 'elastomero_10um [SUPUESTO]', None, '—', 'AMP-9', '0.0101', None, None),
]
ZOOM_GRUESO_WM = 'Z_P4_wm_polimida_e1_627.5-645.5-73'  # contexto del pico de wm_polimida (paso 0.25 Hz)


def coincide(valor, cifra):
    dec = len(cifra.split('.')[1]) if '.' in cifra else 0
    return f'{valor:.{dec}f}' == cifra


def comprobar(a, fa, idA, cA, idf, cf, quien):
    if cA:
        assert coincide(a, cA), f'{idA}: CSV {a:.6f} ≠ índice {cA}'
    if cf:
        assert coincide(fa, cf), f'{idf}: CSV {fa:.4f} ≠ índice {cf}'
    print(f'{quien:45s} A_max {a:.4f} a {fa:.2f} Hz  [{idA or "—"} {cA or ""} {idf or ""} {cf or ""}: coincide]')


def main():
    fig, (a1, a2) = comun.figura(alto_cm=7.5, ncols=2)
    for k, (pel, ley, idA, cA, idf, cf) in enumerate(E005):
        s = comun.SERIES[k]
        f, A, _ = comun.leer(R.format(f'P4_{pel}_e005'))
        a, fa = comun.maximo(f, A)
        comprobar(a, fa, idA, cA, idf, cf, f'escala 0.05 {pel}')
        a1.plot(f, A, color=s['color'], ls=s['ls'], lw=1.2 if k == 0 else 1.0)
    a1.set_yscale('log')
    a1.text(0.97, 0.05, 'mm_pe, wm_polimida y pet_6um\nse superponen (máx. 0.3275–0.3279\na 700 Hz)', transform=a1.transAxes,
             ha='right', va='bottom', fontsize=9)
    a1.set_ylim(1e-3, 1)
    a1.set_xlim(100, 1000)
    a1.set_xlabel(r'$f$ [Hz]')
    a1.set_ylabel(r'$A$ [-]')
    a1.set_title('(a) escala 0.05 (control negativo)', loc='left')

    h = []
    for k, (pel, ley, zoom, estado, idA, cA, idf, cf) in enumerate(E1):
        s = comun.SERIES[k]
        f, A, _ = comun.leer(R.format(f'P4_{pel}_e1'))
        a2.plot(f, A, color=s['color'], ls=s['ls'], lw=1.0)
        if zoom is None:
            a, fa = comun.maximo(f, A)
            comprobar(a, fa, idA, cA, idf, cf, f'escala 1 {pel} (barrido 9.09 Hz)')
            h.append(Line2D([], [], color=s['color'], ls=s['ls'], label=f'{ley} (máx. {a:.4f})'))
            continue
        if pel == 'wm_polimida':
            fg, Ag, _ = comun.leer(R.format(ZOOM_GRUESO_WM))
            a2.plot(fg, Ag, color=s['color'], ls=s['ls'], lw=0.8)
        fz, Az, _ = comun.leer(R.format(zoom))
        a, fa = comun.maximo(fz, Az)
        comprobar(a, fa, idA, cA, idf, cf, f'escala 1 {pel} (zoom {zoom.split("_e1_")[1]})')
        a2.plot(fz, Az, color=s['color'], ls=s['ls'], lw=0.8)
        a2.plot(fa, a, marker=s['marker'], ls='none', ms=5, color=s['color'],
                mfc=s['color'] if estado == 'resuelto' else 'white', mew=1.0)
        h.append(Line2D([], [], color=s['color'], ls=s['ls'], marker=s['marker'],
                        mfc=s['color'] if estado == 'resuelto' else 'white', label=ley))
    a2.set_xlim(100, 1000)
    a2.set_ylim(0, 1.0)
    a2.set_xlabel(r'$f$ [Hz]')
    a2.set_title('(b) escala 1, barrido y zooms', loc='left')
    h += [Line2D([], [], marker='o', ls='none', color='black', mfc='black', label='máx. resuelto'),
          Line2D([], [], marker='o', ls='none', color='black', mfc='white', label='cota inferior')]
    fig.legend(handles=h, loc='outside lower center', ncol=3)
    comun.guardar(fig, 'fig_p4_peliculas')


if __name__ == '__main__':
    main()
