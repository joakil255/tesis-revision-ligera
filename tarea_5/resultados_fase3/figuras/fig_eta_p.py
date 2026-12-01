#!/usr/bin/env python3
"""Figura de sensibilidad a eta_p: máximo de A frente al factor de pérdida de la película, picos de ≈ 890 Hz (JFM, jfm_pei)
y ≈ 713 Hz (celda WM, wm_polimida), dead_end y mixta, escala 1.

Solo lee CSV versionados (no corre el FEM). Cada punto es el máximo de `A [-]` de la corrida con el paso más fino de ese eta_p:
- 890 Hz: cierre/campana/<caso>/corrida/ (tabla E de cierre/RESULTADOS_CIERRE2.md); eta_p = 0 con paso 0.002 Hz (DE002, MX002).
- 713 Hz: wm_cerrada/corridas/E_W_<morf>_e1_<eta_p>_<ventana fina>/corrida/ (§7.3 de wm_cerrada/RESULTADOS_WM.md); con eta_p = 0
  el pico no se resuelve ni con 0.002 Hz y se dibuja como cota (WM-4, WM-6).
Comprueba cada máximo contra INDICE_TESIS.md (y, en 713 Hz, contra la columna A_fino de wm_cerrada/eta_p_resumen.csv).
eta_p no tiene valor medido: toda la figura es [SUPUESTO]. La banda gris del panel (a) es el rango 0.60–0.98 que el índice
permite citar (T5-E-rango1, T5-E-rango2).

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_eta_p.py
Salida: figuras/fig_eta_p.png y .pdf
"""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
import comun

X0 = 3e-4  # posición en el eje log donde se dibuja eta_p = 0
CC = 'cierre/campana/{}/corrida/resultados_tarea5_permeo_jfm_{}.csv'
WM = 'wm_cerrada/corridas/{}/corrida/resultados_tarea5_permeo_wm_{}.csv'

# (eta_p, id del índice, cifra, carpeta, estado)
P890 = {
    'dead_end': [(0, 'T5-R51-DE0002', '0.9543', 'DE002', 'resuelto'), (0.001, 'T5-E-DE001', '0.9840', 'EFDE001', 'resuelto'),
                 (0.003, 'T5-E-DE003', '0.8317', 'EFDE003', 'resuelto'), (0.01, 'T5-R51-E1', '0.9224', 'E01DE05', 'resuelto'),
                 (0.03, 'T5-E-DE03', '0.9656', 'EFDE03', 'resuelto'), (0.1, 'T5-E-DE1', '0.6032', 'EFDE1', 'resuelto')],
    'mixta': [(0, 'T5-R51-MX0002', '0.8821', 'MX002', 'resuelto'), (0.001, 'T5-E-MX001', '0.9764', 'EFMX001', 'resuelto'),
              (0.003, 'T5-E-MX003', '0.8149', 'EFMX003', 'resuelto'), (0.01, 'T5-R51-E2', '0.9268', 'E01MX05', 'resuelto'),
              (0.03, 'T5-E-MX03', '0.9596', 'EFMX03', 'resuelto'), (0.1, 'T5-E-MX1', '0.5981', 'EFMX1', 'resuelto')],
}
# id '—' = cifra que no tiene fila propia en el índice; se compara con A_fino de eta_p_resumen.csv
P713 = {
    'dead_end': [(0, 'WM-4', '0.9242', 'Z_W_dead_end_e1_712.98-713.08-51', 'cota'),
                 (0.001, 'WM-E1', '0.987', 'E_W_dead_end_e1_0.001_714.2-714.8-31', 'resuelto'),
                 (0.003, '—', None, 'E_W_dead_end_e1_0.003_711.8-713-31', 'resuelto'),
                 (0.01, 'WM-E3', '0.60', 'E_W_dead_end_e1_0.01_710-716-31', 'resuelto'),
                 (0.03, '—', None, 'E_W_dead_end_e1_0.03_710-716-31', 'resuelto'),
                 (0.1, 'WM-E4', '0.11', 'E_W_dead_end_e1_0.1_715-721-31', 'resuelto')],
    'mixta': [(0, 'WM-6', '0.9776', 'Z_W_mixta_e1_713.11-713.21-51', 'cota'),
              (0.001, 'WM-E2', '0.989', 'E_W_mixta_e1_0.001_714.2-714.8-31', 'resuelto'),
              (0.003, '—', None, 'E_W_mixta_e1_0.003_711.8-713-31', 'resuelto'),
              (0.01, '—', None, 'E_W_mixta_e1_0.01_710-716-31', 'resuelto'),
              (0.03, '—', None, 'E_W_mixta_e1_0.03_711-717-31', 'resuelto'),
              (0.1, 'WM-E5', '0.14', 'E_W_mixta_e1_0.1_718-724-31', 'resuelto')],
}


def coincide(valor, cifra):
    dec = len(cifra.split('.')[1])
    return f'{valor:.{dec}f}' == cifra


def recoger(tabla, ruta_de, resumen=None, clave=None):
    out = {}
    for morf, filas in tabla.items():
        pts = []
        for eta, fid, cifra, carpeta, estado in filas:
            f, A, _ = comun.leer(ruta_de(carpeta, morf))
            a, fa = comun.maximo(f, A)
            if cifra is not None:
                assert coincide(a, cifra), f'{fid}: CSV da {a:.6f}, el índice dice {cifra}'
            if resumen is not None and eta > 0:
                r = resumen[(resumen.pico == clave[morf]) & np.isclose(resumen.eta_p, eta)]
                assert f'{a:.4f}' == f'{r.A_fino.iloc[0]:.4f}', f'{carpeta}: CSV {a:.4f} ≠ eta_p_resumen {r.A_fino.iloc[0]:.4f}'
            print(f'{morf:9s} eta_p={eta:<6g} A_max {a:.4f} a {fa:.3f} Hz  [{fid} {cifra or "(eta_p_resumen.csv)"}: coincide; {estado}]')
            pts.append((eta, a, estado))
        out[morf] = pts
    return out


def dibujar(ax, datos):
    for k, (morf, pts) in enumerate(datos.items()):
        s = comun.SERIES[k]
        x = [X0 if e == 0 else e for e, _, _ in pts]
        y = [a for _, a, _ in pts]
        ax.plot(x[1:], y[1:], color=s['color'], ls=s['ls'], lw=1.0)
        ax.plot(x[:2], y[:2], color=s['color'], ls=':', lw=0.8)  # tramo hasta eta_p = 0 (eje partido)
        for xi, (e, a, est) in zip(x, pts):
            ax.plot(xi, a, marker=s['marker'], ls='none', ms=5, color=s['color'],
                    mfc=s['color'] if est == 'resuelto' else 'white', mew=1.0)
    ax.set_xscale('log')
    ax.set_xlim(2e-4, 0.15)
    ax.set_xticks([X0, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1])
    ax.set_xticklabels(['0', '0.001', '0.003', '0.01', '0.03', '0.1'])
    ax.minorticks_off()
    ax.axvline(6e-4, color='0.4', lw=0.6, ls=(0, (2, 2)))  # separa eta_p = 0 del eje logarítmico
    ax.set_ylim(0, 1.05)
    ax.set_xlabel(r'Factor de pérdida de la película $\eta_p$ [-]')


def main():
    resumen = pd.read_csv(comun.ruta('wm_cerrada/eta_p_resumen.csv'))
    d890 = recoger(P890, lambda c, m: CC.format(c, m))
    d713 = recoger(P713, lambda c, m: WM.format(c, m), resumen, {'dead_end': 'DE713', 'mixta': 'MX713'})
    fig, (a1, a2) = comun.figura(alto_cm=7.0, ncols=2, sharey=True)
    a1.axhspan(0.60, 0.98, color='0.88', lw=0, zorder=0)
    a1.text(1.1e-3, 0.62, 'rango citable 0.60–0.98\n[SUPUESTO]', ha='left', va='bottom', fontsize=9)
    dibujar(a1, d890)
    dibujar(a2, d713)
    a1.set_ylabel(r'Máximo de $A$ [-]')
    a1.set_title(r'(a) JFM, jfm_pei, $\approx$ 890 Hz', loc='left')
    a2.set_title(r'(b) WM, wm_polimida, $\approx$ 713 Hz', loc='left')
    h = [Line2D([], [], color=s['color'], ls=s['ls'], marker=s['marker'], label=m)
         for s, m in zip(comun.SERIES, ['dead_end', 'mixta'])]
    h += [Line2D([], [], marker='o', ls='none', color='black', mfc='black', label='resuelto'),
          Line2D([], [], marker='o', ls='none', color='black', mfc='white', label='cota inferior')]
    a2.legend(handles=h, loc='upper right', ncol=1)
    comun.guardar(fig, 'fig_eta_p')


if __name__ == '__main__':
    main()
