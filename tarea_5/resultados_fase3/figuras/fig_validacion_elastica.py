#!/usr/bin/env python3
"""Figura de la validación elástica de tarea_3 (regresion/validacion_elastica/): errores frente a referencias independientes,
con λ, μ correctos y con λ↔μ intercambiados (control negativo), en barras con eje log.

Solo lee regresion/validacion_elastica/etapa3_resumen.csv (no corre el FEM). No hay CSV con las curvas R(f), A(f) de la losa:
dibujarlas exigiría correr el FEM, así que la figura muestra los errores máximos sobre las 100 frecuencias (100–1000 Hz).
(a) Prueba A: losa elástica de 0.05 m contra la solución analítica, max_f |dR| y max_f |dA| (malla de producción 1.0).
    Líneas: tolerancias de INFORME.md §2 (|dR| ≤ 1.22e-3, |dA| ≤ 1.16e-4 = error medido con la malla 1.5).
(b) Prueba B2: residuo relativo del balance de potencia con la ley constitutiva escrita aparte, en la losa (1D) y en las tres
    columnas 3D de producción. Línea: tolerancia 1e-9 relativa.
Comprueba cada valor contra la tabla §3.1 de INFORME.md y las filas VEL-B-* de INDICE_TESIS.md (cifras significativas escritas).

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_validacion_elastica.py
Salida: figuras/fig_validacion_elastica.png y .pdf
"""
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import comun

CSV = 'regresion/validacion_elastica/etapa3_resumen.csv'
MATS = ['EPDM', 'silicona', 'corcho']
# (a) cifras de INFORME.md §3.1: material → (|dR|, |dA|, |dR| λ↔μ, |dA| λ↔μ)
TABLA_A = {'EPDM': ('1.16e-3', '6.8e-5', '6.48e-2', '1.21e-1'), 'silicona': ('1.16e-3', '6.0e-5', '8.67e-2', '1.65e-1'),
           'corcho': ('1.16e-3', '2.3e-6', '1.95e-2', '1.17e-2'), 'rigido': ('1.16e-3', '9.0e-12', None, None)}
# (b) filas del índice: caso → (id, cifra)
TABLA_B = {'losa_EPDM': ('VEL-B-losa-EPDM', '3.1e-11'), 'losa_EPDM_inter': ('VEL-B-losa-EPDM-i', '0.42'),
           'losa_silicona': ('VEL-B-losa-silicona', '3.1e-11'), 'losa_silicona_inter': ('VEL-B-losa-silicona-i', '0.47'),
           'losa_corcho': ('VEL-B-losa-corcho', '8.8e-11'), 'losa_corcho_inter': ('VEL-B-losa-corcho-i', '0.50'),
           'col_EPDM': ('VEL-B-col-EPDM', '1.7e-10'), 'col_EPDM_inter': ('VEL-B-col-EPDM-i', '0.56'),
           'col_silicona': ('VEL-B-col-silicona', '1.5e-10'), 'col_silicona_inter': ('VEL-B-col-silicona-i', '0.75'),
           'col_corcho': ('VEL-B-col-corcho', '9.1e-11'), 'col_corcho_inter': ('VEL-B-col-corcho-i', '2.71')}
TOL_DR, TOL_DA, TOL_B2 = '1.22e-3', '1.16e-4', 1e-9


def coincide(valor, cifra):
    """Igualdad a las cifras significativas escritas (p. ej. '6.8e-5' → 2, '0.42' → 2, '2.71' → 3)."""
    mant = cifra.lower().split('e')[0].replace('.', '').lstrip('0')
    n = max(len(mant), 1)
    return float(f'{valor:.{n}g}') == float(cifra)


def main():
    d = pd.read_csv(comun.ruta(CSV, comun.RAIZ)).set_index('caso')
    # tolerancias de A: error de la malla 1.5 (máximo entre materiales y control rígido), como en INFORME.md §2
    m15 = d.loc[[c for c in d.index if c.startswith('conv_') and c.endswith('_m1.5') and 'inter' not in c]]
    assert coincide(m15.max_dR.max(), TOL_DR) and coincide(m15.max_dA.max(), TOL_DA), 'tolerancias de A'
    print(f'tolerancias A (malla 1.5): |dR| {m15.max_dR.max():.4g} → {TOL_DR}, |dA| {m15.max_dA.max():.4g} → {TOL_DA}: coinciden')

    fig, (a1, a2) = comun.figura(alto_cm=7.5, ncols=2, gridspec_kw=dict(width_ratios=[1.1, 1]))
    colores = ['white', '0.6', 'white', '0.6']  # blanco = |ΔR| (y B2), gris = |ΔA|; rayado = λ↔μ
    rayas = ['', '', '////', '////']
    grupos = MATS + ['rigido']
    w = 0.2
    for g, mat in enumerate(grupos):
        valores = [d.loc[f'losa_{mat}', 'max_dR'], d.loc[f'losa_{mat}', 'max_dA']]
        valores += ([d.loc[f'losa_{mat}_inter', 'max_dR'], d.loc[f'losa_{mat}_inter', 'max_dA']] if mat != 'rigido' else [None, None])
        for k, (v, cifra) in enumerate(zip(valores, TABLA_A[mat])):
            if v is None:
                continue
            assert coincide(v, cifra), f'A {mat} [{k}]: CSV {v:.4g} ≠ INFORME {cifra}'
            a1.bar(g + (k - 1.5) * w, v, w, color=colores[k], hatch=rayas[k], edgecolor='black', lw=0.6)
        print(f'A {mat:9s}: ' + ', '.join(f'{v:.3g}' for v in valores if v is not None) + ' (INFORME §3.1: coinciden)')
    a1.axhline(float(TOL_DR), color='black', ls='--', lw=0.9)
    a1.axhline(float(TOL_DA), color='black', ls=':', lw=0.9)
    a1.text(4.55, float(TOL_DR) * 1.4, r'tolerancia $|\Delta R|$', ha='right', va='bottom', fontsize=9)
    a1.text(4.55, float(TOL_DA) * 1.4, r'tolerancia $|\Delta A|$', ha='right', va='bottom', fontsize=9)
    a1.set_yscale('log')
    a1.set_xlim(-0.6, 4.6)
    a1.set_ylim(1e-12, 1)
    a1.set_xticks(range(len(grupos)))
    a1.set_xticklabels(['EPDM', 'silicona', 'corcho', 'rígido'])
    a1.set_ylabel('Error máximo en 100–1000 Hz [-]')
    a1.set_title('(a) A: losa frente a la solución analítica', loc='left')
    a1.grid(axis='x', visible=False)

    casos = [f'losa_{m}' for m in MATS] + [f'col_{m}' for m in MATS]
    for g, caso in enumerate(casos):
        for k, suf in enumerate(['', '_inter']):
            fid, cifra = TABLA_B[caso + suf]
            v = d.loc[caso + suf, 'B2']
            assert coincide(v, cifra), f'{fid}: CSV {v:.4g} ≠ índice {cifra}'
            print(f'{fid:22s} B2 {v:.4g} (índice {cifra}: coincide)')
            a2.bar(g + (k - 0.5) * 0.35, v, 0.35, color='white', hatch='' if k == 0 else '////',
                   edgecolor='black', lw=0.6)
    a2.axhline(TOL_B2, color='black', ls='--', lw=0.9)
    a2.text(5.5, TOL_B2 * 1.6, r'tolerancia $10^{-9}$', ha='right', va='bottom', fontsize=9,
            bbox=dict(facecolor='white', edgecolor='none', pad=0.5))
    a2.set_yscale('log')
    a2.set_ylim(1e-12, 10)
    a2.set_xticks(range(len(casos)))
    a2.set_xticklabels(['EPDM', 'sil.', 'corcho', 'EPDM', 'sil.', 'corcho'], fontsize=9)
    a2.axvline(2.5, color='0.4', lw=0.6)
    a2.text(1.0, 2.5, 'losa', ha='center', fontsize=9)
    a2.text(4.0, 2.5, 'columnas', ha='center', fontsize=9)
    a2.set_ylabel('Residuo relativo B2 [-]')
    a2.set_title('(b) B2: ley constitutiva ensamblada', loc='left')
    a2.grid(axis='x', visible=False)

    h = [Patch(facecolor='white', edgecolor='black', label=r'$|\Delta R|$ en (a); B2 en (b)'),
         Patch(facecolor='0.6', edgecolor='black', label=r'$|\Delta A|$ en (a)'),
         Patch(facecolor='white', edgecolor='black', label=r'$\lambda,\mu$ correctos'),
         Patch(facecolor='white', hatch='////', edgecolor='black', label=r'$\lambda\leftrightarrow\mu$ (control negativo)')]
    fig.legend(handles=h, loc='outside lower center', ncol=4, handlelength=1.5, columnspacing=1.0)
    comun.guardar(fig, 'fig_validacion_elastica')


if __name__ == '__main__':
    main()
