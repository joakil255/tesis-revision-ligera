#!/usr/bin/env python3
"""Figura P2c: máximo de A de cada pico frente al paso de frecuencia de la rejilla (eta_p = 0).

Solo lee CSV versionados de campana/ y cierre/campana/ (no corre el FEM). Cada punto es el máximo de la columna `A [-]`
de una corrida (en la ventana que usa el índice cuando la cita con fmin/fmax); el paso sale del propio CSV.
Símbolo lleno = resuelto (dos pasos sucesivos difieren < 1.5 %); hueco = cota inferior del pico del modelo.
Comprueba cada máximo contra la cifra de INDICE_TESIS.md (id de la fila) y falla si no coincide al redondeo citado.

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_p2c_paso.py
Salida: figuras/fig_p2c_paso.png y .pdf
"""
import comun

C = 'corrida/resultados_tarea5_permeo_'
# (id del índice, cifra del índice, carpeta, archivo, ventana fmin-fmax o None, estado)
PICOS = {
    'cerrada JFM, ≈ 261 Hz': [
        ('T5-R51-1', '0.270', 'campana/M1/', 'jfm_cerrada', (244, 284), 'cota'),
        ('T5-R51-2', '0.214', 'campana/Z1/', 'jfm_cerrada', (244, 284), 'cota'),
        ('T5-R51-3', '0.943', 'campana/ZF1/', 'jfm_cerrada', None, 'cota'),
        ('T5-R51-4', '0.953', 'campana/ZG1/', 'jfm_cerrada', None, 'resuelto'),
    ],
    'dead_end JFM, ≈ 890 Hz': [
        ('T5-R51-DE91', '0.355', 'campana/M2/', 'jfm_dead_end', (888, 896), 'cota'),
        ('T5-R51-DE2', '0.278', 'campana/ZM2/', 'jfm_dead_end', (888, 896), 'cota'),
        ('T5-R51-DE025', '0.476', 'campana/ZF2/', 'jfm_dead_end', None, 'cota'),
        ('T5-R51-DE005', '0.933', 'campana/ZG2/', 'jfm_dead_end', None, 'cota'),
        ('T5-R51-DE001', '0.9537', 'cierre/campana/DE01/', 'jfm_dead_end', None, 'cota'),
        ('T5-R51-DE0002', '0.9543', 'cierre/campana/DE002/', 'jfm_dead_end', None, 'resuelto'),
    ],
    'mixta JFM, ≈ 890 Hz': [
        # T5-R51-MX91: el índice escribe 0.083 y la marca DISCREPA por doble redondeo (0.082471 → 0.0825 → 0.083);
        # decisión previa del usuario: el valor correcto es 0.082. Se compara con 0.082 (la figura dibuja el CSV).
        ('T5-R51-MX91', '0.082', 'campana/M3/', 'jfm_mixta', (888, 896), 'cota'),
        ('T5-R51-MX025', '0.583', 'campana/ZF3/', 'jfm_mixta', None, 'cota'),
        ('T5-R51-MX005', '0.769', 'campana/ZG3/', 'jfm_mixta', None, 'cota'),
        ('T5-R51-MX001', '0.8796', 'cierre/campana/MX01/', 'jfm_mixta', None, 'cota'),
        ('T5-R51-MX0002', '0.8821', 'cierre/campana/MX002/', 'jfm_mixta', None, 'resuelto'),
    ],
    'conectada WM, ≈ 830 Hz': [
        ('T5-R51-WM1', '0.770', 'campana/M4/', 'wm_conectada', (822, 834), 'cota'),
        ('T5-R51-WM2', '0.868', 'campana/ZM4/', 'wm_conectada', None, 'resuelto'),
        ('T5-R51-WM3', '0.881', 'campana/ZF4/', 'wm_conectada', None, 'resuelto'),
    ],
}


def coincide(valor, cifra):
    dec = len(cifra.split('.')[1])
    return f'{valor:.{dec}f}' == cifra


def main():
    fig, ax = comun.figura(alto_cm=7.0)
    for k, (nombre, filas) in enumerate(PICOS.items()):
        s = comun.SERIES[k]
        pasos, maxs, estados = [], [], []
        for fid, cifra, carpeta, arch, ventana, estado in filas:
            f, A, _ = comun.leer(carpeta + C + arch + '.csv')
            a, fa = comun.maximo(f, A, *(ventana or (None, None)))
            assert coincide(a, cifra), f'{fid}: CSV da {a:.6f}, el índice dice {cifra}'
            p = comun.paso(f)
            print(f'{fid:15s} paso {p:8.4f} Hz  A_max {a:.4f} a {fa:.3f} Hz  ({estado}; índice {cifra}: coincide)')
            pasos.append(p); maxs.append(a); estados.append(estado)
        ax.plot(pasos, maxs, color=s['color'], ls=s['ls'], lw=1.0, label=nombre)
        for p, a, e in zip(pasos, maxs, estados):
            ax.plot(p, a, marker=s['marker'], ls='none', ms=5, color=s['color'],
                    mfc=s['color'] if e == 'resuelto' else 'white', mew=1.0)
    ax.set_xscale('log')
    ax.invert_xaxis()
    ax.set_xlabel('Paso de frecuencia de la rejilla [Hz] (más fino hacia la derecha)')
    ax.set_ylabel(r'Máximo de $A$ [-]')
    ax.set_ylim(0, 1.0)
    ax.set_xticks([10, 1, 0.1, 0.01, 0.001])
    ax.set_xticklabels(['10', '1', '0.1', '0.01', '0.001'])
    # leyenda: series + significado del relleno
    from matplotlib.lines import Line2D
    extra = [Line2D([], [], marker='o', ls='none', color='black', mfc='black', label='resuelto'),
             Line2D([], [], marker='o', ls='none', color='black', mfc='white', label='cota inferior')]
    h, l = ax.get_legend_handles_labels()
    ax.legend(h + extra, l + [e.get_label() for e in extra], loc='lower right', ncol=2)
    comun.guardar(fig, 'fig_p2c_paso')


if __name__ == '__main__':
    main()
