#!/usr/bin/env python3
"""Figura P14b: celda isótropa frente a canales en x (celda WM, wm_polimida, escala 1, eta_p = 0, con D2), cinco picos:
cerrada, 2.ª banda (desde P15: máximos de banda iso 955.25 Hz y x 942.3 Hz, más el máximo iso de 941.3 Hz),
dead_end 713 Hz, mixta 197, 713 y 830 Hz. Los otros cinco picos están en fig_p14a (reparto 5 + 5,
decisión del usuario). Lógica común y fuentes de datos: p14.py.

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_p14b.py
Salida: figuras/fig_p14b.png y .pdf
"""
import p14

A = p14.ANI
A2 = 'anisotropo2/corridas/'
A2T = 'anisotropo2/tabla_picos2.csv'
W = 'wm_cerrada/corridas/'
PICOS = [
    # (a) desde P15 (2026-11-22): la 2.ª banda tiene un máximo bajo 945.5 Hz que P14 no exploró. En x es el máximo de la banda
    # (942.3 Hz); la iso tiene su máximo de banda en 955.25 Hz y otro máximo en 941.3 Hz. Cifras: ANI2-9, ANI2-10 y ANI2-11
    # (ANI-3 y ANI-4 comparaban solo los máximos cerca de 955 Hz; ANI-4 es histórica, superada por ANI2-9).
    dict(titulo='(a) WM cerrada\n2.ª banda', caso='cerrada_wm_e1', tabla=A2T,
         pico='2.ª banda: máximo de la banda (iso 955 Hz de P14, x 942 Hz)', ventana=(938, 960), ticks=[940, 950, 960],
         iso=[A2 + 'cerrada_wm_e1_iso_925-945-41', A2 + 'cerrada_wm_e1_iso_940-943-31',
              W + 'Z_W_cerrada_e1_945.5-963.5-73', W + 'Z_W_cerrada_e1_954.5-956-31'],
         iso_fino=W + 'Z_W_cerrada_e1_954.5-956-31',
         x=[A2 + 'cerrada_wm_e1_x_925-945-41', A2 + 'cerrada_wm_e1_x_941-944-31',
            A + 'cerrada_wm_e1_x_945.5-963.5-73', A + 'cerrada_wm_e1_x_954.5-956-31'],
         x_fino=A2 + 'cerrada_wm_e1_x_941-944-31',
         indice=[('ANI2-9', 'x', '0.8879'), ('ANI2-10', 'dA_pico', '−0.079')],
         extra=[dict(lado='iso', pico='942 Hz (2.ª banda, máximo nuevo bajo 945.5 Hz)', fino=A2 + 'cerrada_wm_e1_iso_940-943-31',
                     indice=[('ANI2-11', 'iso', '0.9197')])]),
    dict(titulo='(b) WM dead_end\n713 Hz', caso='dead_end_wm_e1', pico='713 Hz (agudo)', ventana=(712.5, 713.5),
         ticks=[712.5, 713, 713.5],
         iso=[W + 'Z_W_dead_end_e1_705-727-89', W + 'Z_W_dead_end_e1_712.5-714-31', W + 'Z_W_dead_end_e1_712.98-713.08-51',
              W + 'Z_W_dead_end_e1_713-713.5-51'],
         iso_fino=W + 'Z_W_dead_end_e1_712.98-713.08-51',
         x=[A + 'dead_end_wm_e1_x_705-727-89', A + 'dead_end_wm_e1_x_712.5-714-31', A + 'dead_end_wm_e1_x_712.84-713.14-31',
            A + 'dead_end_wm_e1_x_712.91-712.97-31', A + 'dead_end_wm_e1_x_712.96-713.02-31',
            A + 'dead_end_wm_e1_x_712.98-713.08-51', A + 'dead_end_wm_e1_x_713-713.5-51'],
         x_fino=A + 'dead_end_wm_e1_x_712.91-712.97-31',
         indice=[('WM-4', 'iso', '0.9242')], puntos=True),
    dict(titulo='(c) WM mixta\n197 Hz', caso='mixta_wm_e1', pico='197 Hz (1.ª banda)', ventana=(195, 199), ticks=[195, 197, 199],
         iso=[W + 'Z_W_mixta_e1_191-209-73', W + 'Z_W_mixta_e1_196-197.5-31'],
         iso_fino=W + 'Z_W_mixta_e1_196-197.5-31',
         x=[A + 'mixta_wm_e1_x_191-209-73', A + 'mixta_wm_e1_x_196-197.5-31', A + 'mixta_wm_e1_x_196.98-197.28-31'],
         x_fino=A + 'mixta_wm_e1_x_196.98-197.28-31',
         indice=[('ANI-5', 'iso', '0.724'), ('ANI-6', 'x', '0.821'), ('WM-8', 'iso', '0.7238')]),
    dict(titulo='(d) WM mixta\n713 Hz', caso='mixta_wm_e1', pico='713 Hz (agudo)', ventana=(712.5, 713.5),
         ticks=[712.5, 713, 713.5],
         iso=[W + 'Z_W_mixta_e1_705-727-89', W + 'Z_W_mixta_e1_712.5-714-31', W + 'Z_W_mixta_e1_713-713.5-51',
              W + 'Z_W_mixta_e1_713.11-713.21-51'],
         iso_fino=W + 'Z_W_mixta_e1_713.11-713.21-51',
         x=[A + 'mixta_wm_e1_x_705-727-89', A + 'mixta_wm_e1_x_712.5-714-31', A + 'mixta_wm_e1_x_713-713.5-51',
            A + 'mixta_wm_e1_x_713.11-713.21-51'],
         x_fino=A + 'mixta_wm_e1_x_713.11-713.21-51',
         indice=[('WM-6', 'iso', '0.9776')], puntos=True),
    dict(titulo='(e) WM mixta\n830 Hz', caso='mixta_wm_e1', pico='830 Hz (2.ª banda)', ventana=(818.5, 836.5), ticks=[820, 830],
         iso=[W + 'Z_W_mixta_e1_818.5-836.5-73'], iso_fino=W + 'Z_W_mixta_e1_818.5-836.5-73',
         x=[A + 'mixta_wm_e1_x_818.5-836.5-73', A + 'mixta_wm_e1_x_823.45-824.95-31'],
         x_fino=A + 'mixta_wm_e1_x_823.45-824.95-31',
         indice=[('WM-9', 'iso', '0.8806')]),
]

if __name__ == '__main__':
    p14.dibujar(PICOS, 'fig_p14b')
