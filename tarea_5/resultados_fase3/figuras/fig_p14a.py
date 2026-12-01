#!/usr/bin/env python3
"""Figura P14a: celda isótropa frente a canales en x (escala 1, eta_p = 0), cinco picos: mm_pe 522 Hz y wm_polimida 640 Hz
(celda JFM, conectada), WM conectada 197 y 830 Hz, WM cerrada 407 Hz. La 2.ª banda de la cerrada (955 Hz) va en fig_p14b
(reparto 5 + 5, decisión del usuario). Lógica común y fuentes de datos: p14.py.

Uso: /tmp/claude-0/mm/envs/fx_desde_yml/bin/python tarea_5/resultados_fase3/figuras/fig_p14a.py
Salida: figuras/fig_p14a.png y .pdf
"""
import p14

A = p14.ANI
PICOS = [
    dict(titulo='(a) mm_pe\n522 Hz', caso='mm_pe_jfm_e1', pico='522 Hz', ventana=(518.5, 536.5), ticks=[520, 530],
         iso=['ampliacion/corridas/Z_P4_mm_pe_e1_518.5-536.5-73'],
         iso_fino='ampliacion/corridas/Z_P4_mm_pe_e1_518.5-536.5-73',
         x=[A + 'mm_pe_jfm_e1_x_518.5-536.5-73', A + 'mm_pe_jfm_e1_x_521.4-522.9-31'],
         x_fino=A + 'mm_pe_jfm_e1_x_521.4-522.9-31'),
    dict(titulo='(b) wm_polimida\n640 Hz', caso='wm_polimida_jfm_e1', pico='640 Hz', ventana=(627.5, 645.5), ticks=[630, 640],
         iso=['ampliacion/corridas/Z_P4_wm_polimida_e1_627.5-645.5-73', 'ampliacion/corridas/Z_P4_wm_polimida_e1_641.5-643.5-41'],
         iso_fino='ampliacion/corridas/Z_P4_wm_polimida_e1_641.5-643.5-41',
         x=[A + 'wm_polimida_jfm_e1_x_627.5-645.5-73', A + 'wm_polimida_jfm_e1_x_635.15-636.65-31',
            A + 'wm_polimida_jfm_e1_x_641.5-643.5-41'],
         x_fino=A + 'wm_polimida_jfm_e1_x_635.15-636.65-31'),
    dict(titulo='(c) WM conectada\n197 Hz', caso='conectada_wm_e1', pico='197 Hz (1.ª banda)', ventana=(195, 199),
         ticks=[195, 197, 199],
         iso=['campana/ZW1', 'ampliacion/corridas/Z_P5_conectada_e1_195-199-17'],
         iso_fino='ampliacion/corridas/Z_P5_conectada_e1_195-199-17',
         x=[A + 'conectada_wm_e1_x_180-215-36', A + 'conectada_wm_e1_x_195-199-17', A + 'conectada_wm_e1_x_196.37-197.87-31',
            A + 'conectada_wm_e1_x_196.98-197.28-31'],
         x_fino=A + 'conectada_wm_e1_x_196.98-197.28-31',
         indice=[('ANI-18', 'iso', '0.6872')]),
    dict(titulo='(d) WM conectada\n830 Hz', caso='conectada_wm_e1', pico='830 Hz (2.ª banda)', ventana=(822, 834),
         ticks=[825, 830],
         iso=['campana/ZM4', 'campana/ZF4'], iso_fino='campana/ZF4',
         x=[A + 'conectada_wm_e1_x_800-860-31', A + 'conectada_wm_e1_x_822-834-49', A + 'conectada_wm_e1_x_823.45-824.95-31'],
         x_fino=A + 'conectada_wm_e1_x_823.45-824.95-31'),
    dict(titulo='(e) WM cerrada\n407 Hz', caso='cerrada_wm_e1', pico='407 Hz (1.ª banda)', ventana=(400, 418), ticks=[400, 410],
         iso=['wm_cerrada/corridas/Z_W_cerrada_e1_400-418-73', 'wm_cerrada/corridas/Z_W_cerrada_e1_406.25-407.75-31'],
         iso_fino='wm_cerrada/corridas/Z_W_cerrada_e1_406.25-407.75-31',
         x=[A + 'cerrada_wm_e1_x_400-418-73', A + 'cerrada_wm_e1_x_402.2-403.7-31', A + 'cerrada_wm_e1_x_402.77-403.07-31',
            A + 'cerrada_wm_e1_x_406.25-407.75-31'],
         x_fino=A + 'cerrada_wm_e1_x_402.77-403.07-31'),
]

if __name__ == '__main__':
    p14.dibujar(PICOS, 'fig_p14a')
